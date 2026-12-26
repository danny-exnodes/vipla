"""Kiểm độc lập cả robot VPII (296 loại mảnh, 510 khối, 283 bước lắp). Mô hình trên máy, chưa in mảnh nào.

    "$VIPLA_PY" docs/vipla/tools/lower-body/check_whole.py self       tự thử: cố ý gây va chạm, cố ý cho đường sai; phải bắt được hết
    ... check_whole.py solids | static | single | combo | arms | edge | hunt | steps | legsteps | risk [số giây]     một bước kiểm; hết giờ thì dừng, chạy lại là làm tiếp
    ... check_whole.py report         gộp, phân loại, ghi docs/vipla/armors/Tusker/whole-robot/check/whole.json

Mỗi lệnh dùng 2 tiến trình, ưu tiên thấp. Bộ nhớ tạm: env/cache/whole-robot/check/<mã mô hình>/<bước>-<mã cách đo>.jsonl; đổi mô hình hay đổi cách đo thì tự đo lại.

Động học tự viết từ kinematics.json: chân lấy công thức đóng của check_motion.py, thân trên là chuỗi khớp quay. Không dùng mã kiểm của researcher.
Tên khối: L: bên trái, M: ở giữa, R: bên phải (ảnh gương x -> -x). Góc theo limits_deg. Số bước lắp đếm từ 0, đúng chỉ số trong 'order' của build-order.json."""
import collections
import hashlib
import inspect
import json
import os
import pathlib
import re
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

import manifold3d as m3
import numba
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

import check_motion as cm

ROOT = cm.ROOT
WR = ROOT / "docs/vipla/armors/Tusker/vpii-modular/whole-robot"
OLD = ROOT / "docs/vipla/armors/Tusker/vpii-modular/lower-body"
OUT = ROOT / "docs/vipla/armors/Tusker/whole-robot/check/whole.json"
CACHE = ROOT / "env/cache/whole-robot/check"
rd = lambda f: json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
MANIFEST, K, BO = rd(WR / "manifest.json"), rd(WR / "kinematics.json"), rd(WR / "build-order.json")
MAN, ORDER = {p["name"]: p for p in MANIFEST["parts"]}, BO["order"]
TWIN = {n for n, p in MAN.items() if p["copies"] == 2}                       # có bản bên phải
BODY = {p: b for b, v in K["bodies"].items() for p in v["parts"]}
LIM = {k: tuple(v["range"]) for k, v in K["limits_deg"].items() if isinstance(v, dict)}
TOUCH, HIT = cm.TOUCH, cm.HIT                                                # mm³: ghi lại từ 0,005; tính là va chạm từ 0,05
FIRST_NEW = 138                                                             # bước đầu tiên của thân trên
INST = [f"{s}:{n}" for n in MAN for s in (("L", "R") if n in TWIN else ("M",))]
base = lambda i: i.split(":")[1]


# ---------------------------------------------------------------- khối
def model_hash():
    h = hashlib.sha256()
    for f in [*sorted((WR / "stl").glob("*.stl")), WR / "manifest.json", WR / "kinematics.json", WR / "build-order.json"]:
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()[:12]


def home():
    """Thư mục tạm của mô hình này. Tiến trình con lấy từ biến môi trường, khỏi đọc lại 400 MB STL."""
    if "WHOLE_HASH" not in os.environ:
        os.environ["WHOLE_HASH"] = model_hash()
    d = CACHE / os.environ["WHOLE_HASH"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def stl(n):
    """Tam giác của tệp STL nhị phân: (đỉnh đã gộp, mặt)."""
    raw = np.fromfile(WR / "stl" / f"{n}.stl", dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)
    V, i = np.unique(raw["v"].reshape(-1, 3), axis=0, return_inverse=True)
    return V, i.reshape(-1, 3).astype(np.uint32)


def arrays(n):
    f = home() / "mesh" / f"{n}.npz"
    if not f.exists():
        f.parent.mkdir(exist_ok=True)
        V, F = stl(n)
        t = f.with_name(f"{n}.{os.getpid()}.npz")
        np.savez(t, V=V, F=F)
        t.replace(f)
    z = np.load(f)
    return z["V"], z["F"]


_S, _H = {}, {}


def solid(i):
    """Khối manifold ở tư thế thẳng."""
    if i not in _S:
        s, n = i.split(":")
        if s == "R":
            _S[i] = solid("L:" + n).mirror((1, 0, 0))
        else:
            V, F = arrays(n)
            g = m3.Manifold(m3.Mesh(vert_properties=V.astype(np.float32), tri_verts=F))
            assert g.status() == m3.Error.NoError and g.volume() > 0, n
            _S[i] = g
    return _S[i]


def hull(i):
    """Đỉnh bao lồi, đã bỏ bớt đỉnh lệch dưới 0,01 mm (box_pairs nới 0,03 mm để bù)."""
    if i not in _H:
        s, n = i.split(":")
        _H[i] = hull("L:" + n) * [-1, 1, 1] if s == "R" else np.asarray(solid(i).hull().simplify(0.01).to_mesh().vert_properties, float)[:, :3]
    return _H[i]


# ---------------------------------------------------------------- động học
ONCE = {"waist_yaw", "crunch", "neck_yaw", "neck_pitch"}
LEGJ = dict(hip_pitch="fwd", hip_roll="out", knee="knee", ankle_pitch="toe", ankle_roll="roll")      # tên khớp trong limits_deg -> tên trong check_motion.leg
ARMJ = ("shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")
JOINTS = [*sorted(ONCE), *(f"{s}.{j}" for s in "LR" for j in (*LEGJ, *ARMJ))]
CAP = K["limits_deg"]["shoulder_roll"]["drives"]["cap_lift"]                 # nắp vai quay theo tay: 0,68 x shoulder_roll
# mỗi khâu là một dãy khớp nối tiếp từ xương chậu: (tên khớp nối, các góc làm nó đổi). Hai khâu chỉ đổi vị trí với nhau theo các góc nằm sau đoạn chung.
_leg = [("yoke", "hip_roll"), ("thigh", "hip_pitch"), ("knee_block", "knee"), ("shin", "knee"), ("ankle_cross", "ankle_pitch"), ("foot", "ankle_roll")]
_arm = [("shoulder", "shoulder_pitch"), ("upper_arm", "shoulder_roll"), ("arm_lower", "arm_twist"), ("forearm", "elbow"), ("hand", "wrist")]
_mid = [("abdomen", "waist_yaw"), ("chest", "crunch"), ("neck", "neck_yaw"), ("head", "neck_pitch")]
CHAIN = {"pelvis": []}
for _c, _pre in ((_leg, []), (_mid, []), (_arm, _mid[:2])):
    for _k in range(len(_c)):
        CHAIN[_c[_k][0]] = _pre + _c[:_k + 1]
for _b, _at, _j in (("roll_horn", "pelvis", "hip_roll"), ("roll_link", "pelvis", "hip_roll"), ("pitch_horn", "yoke", "hip_pitch"), ("pitch_link", "yoke", "hip_pitch"), ("horn_knee", "thigh", "knee"), ("rod_knee", "thigh", "knee"), ("front_slide", "thigh", "knee"),
                    ("slide_wire", "thigh", "knee"), ("cap", "shoulder", "shoulder_roll"), *((f"{p}_ankle_{w}", "shin", "ankle_pitch ankle_roll") for p in ("horn", "rod") for w in ("upper", "lower"))):
    CHAIN[_b] = CHAIN[_at] + [(_b, _j)]
MIDDLE = {"pelvis", "abdomen", "chest", "neck", "head"}


def tag(i):
    """Khâu cứng chứa khối, kèm bên: L:shin, M:chest."""
    s, n = i.split(":")
    b = cm.RIGID.get(BODY[n], BODY[n])
    return f"M:{b}" if b in MIDDLE else f"{s}:{b}"


def links(t):
    s, b = t.split(":")
    return [((x if x in MIDDLE else f"{s}:{x}"), tuple(j if j in ONCE else f"{s}.{j}" for j in js.split())) for x, js in CHAIN[b]]


def dofs(t, u):
    """Các góc làm vị trí của khâu u so với khâu t thay đổi."""
    a, b = links(t), links(u)
    while a and b and a[0][0] == b[0][0]:
        a, b = a[1:], b[1:]
    return {j for _, js in (*a, *b) for j in js}


def spin(j, deg):
    """Quay quanh trục khớp j của kinematics.json, quy tắc bàn tay phải."""
    p, u = (np.array(K["joints"][j][k], float) for k in ("point", "axis"))
    X = np.eye(4)
    X[:3, :3] = Rotation.from_rotvec(np.radians(deg) * u / np.linalg.norm(u)).as_matrix()
    X[:3, 3] = p - X[:3, :3] @ p
    return X


def world(q):
    """{khâu: 4x4} của cả robot ở tư thế q = {khớp: độ}; góc không ghi là 0."""
    g = lambda j: float(q.get(j, 0.0))
    T = {"M:pelvis": np.eye(4), "M:abdomen": spin("waist_yaw", g("waist_yaw"))}
    T["M:chest"] = T["M:abdomen"] @ spin("crunch", g("crunch"))
    T["M:neck"] = T["M:chest"] @ spin("neck_yaw", g("neck_yaw"))
    T["M:head"] = T["M:neck"] @ spin("neck_pitch", g("neck_pitch"))
    for s in "LR":
        W = {b: X for b, X in cm.leg({v: g(f"{s}.{k}") for k, v in LEGJ.items()})[0].items() if b != "pelvis"}
        A = {"shoulder": spin("shoulder_pitch", g(s + ".shoulder_pitch"))}
        A["cap"] = A["shoulder"] @ spin("cap_lift", CAP * g(s + ".shoulder_roll"))
        for a, b in zip(_arm, _arm[1:]):
            A[b[0]] = A[a[0]] @ spin(b[1], g(f"{s}.{b[1]}"))
        for b, X in W.items():
            T[f"{s}:{b}"] = cm.MIRROR @ X @ cm.MIRROR if s == "R" else X
        for b, X in A.items():
            T[f"{s}:{b}"] = T["M:chest"] @ (cm.MIRROR @ X @ cm.MIRROR if s == "R" else X)
    return T


# ---------------------------------------------------------------- quy tắc tư thế
def least(row, v):
    """Bảng least_angle: giữa hai mục lấy số lớn hơn."""
    A, L = row["at"], row["least"]
    lo, hi = max((a for a in A if a <= v), default=A[0]), min((a for a in A if a >= v), default=A[-1])
    return max(L[A.index(lo)], L[A.index(hi)])


def broken_rule(q):
    """Quy tắc đầu tiên mà tư thế q phạm, hoặc None. Hộp 'avoid' tính riêng cho từng bên: tay trái với chân trái, tay phải với chân phải."""
    for j, v in q.items():
        lo, hi = LIM[j.split(".")[-1]]
        if not lo - 1e-9 <= v <= hi + 1e-9:
            return f"giới hạn {j}"
    for s in "LR":
        g = lambda j: float(q.get(j if j in ONCE else f"{s}.{j}", 0.0))
        for k, a in enumerate(K["avoid"]):
            if all(lo <= g(j) <= hi for j, (lo, hi) in a["pose"].items()):
                return f"avoid {k} bên {s}"
        for k, r in enumerate(K["least_angle"]):
            if g(r["joint"]) < least(r, g(r["against"])) - 1e-9:
                return f"least_angle {k} bên {s}"
        if g("hip_roll") < cm.rule({v: g(k) for k, v in LEGJ.items()}) - 1e-9:
            return f"own_side_smallest_roll bên {s}"
    return None


def reach(j):
    """Tầm thật của khớp j: giới hạn, trừ phần mà least_angle cấm ở mọi tư thế."""
    lo, hi = LIM[j]
    return max([lo, *(min(r["least"]) for r in K["least_angle"] if r["joint"] == j)]), hi


# ---------------------------------------------------------------- đo chồng lấn
def box_pairs(names, T, want):
    """Các cặp có thể chạm (bao lồi không tách được theo 43 hướng), lọc theo want[tag a][tag b]."""
    tg = [tag(i) for i in names]
    P = [hull(i) @ T[t][:3, :3].T @ cm.DIRS.T + cm.DIRS @ T[t][:3, 3] for i, t in zip(names, tg)]
    lo, hi = np.array([p.min(0) for p in P]), np.array([p.max(0) for p in P])
    ok = np.triu(~((lo[:, None] > hi[None] + 0.03) | (lo[None] > hi[:, None] + 0.03)).any(-1), 1)
    return [(names[a], names[b]) for a, b in zip(*np.nonzero(ok)) if want(tg[a], tg[b])]


def common(a, b, T):
    """Phần giao của hai khối; đưa khối ít tam giác về hệ của khối kia cho nhanh. Trả về (khối giao, tag của hệ)."""
    if solid(a).num_tri() < solid(b).num_tri():
        a, b = b, a
    X = np.linalg.inv(T[tag(a)]) @ T[tag(b)]
    return solid(a) ^ solid(b).transform(X[:3]), tag(a)


ZERO = collections.defaultdict(lambda: np.eye(4))
_R = {}


def rest(a, b):
    """Thể tích đã chồng sẵn ở tư thế thẳng."""
    if (a, b) not in _R:
        _R[a, b] = float(common(a, b, ZERO)[0].volume())
    return _R[a, b]


def hits(q, want, names=INST):
    """[(mm³ chồng thêm so với tư thế thẳng, mm³ sẵn có, a, b, tâm chỗ chạm trong toạ độ thế giới)]"""
    T, o = world(q), []
    for a, b in box_pairs(names, T, want):
        g, t = common(a, b, T)
        v = float(g.volume())
        if v > TOUCH and v - rest(a, b) > TOUCH:
            c = np.array(g.bounding_box()).reshape(2, 3).mean(0)
            o.append((round(v - rest(a, b), 4), round(rest(a, b), 4), a, b, np.round(cm.on(T[t], c), 1).tolist()))
    return sorted(o, reverse=True)


FAR = ("arm_lower", "forearm", "hand")
ARM = (*FAR, "upper_arm", "shoulder", "cap")


def arm_pair(a, b):
    """Cẳng tay hay bàn tay với mọi thứ không thuộc chính cánh tay đó (kể cả tay kia)."""
    return (a[2:] in FAR or b[2:] in FAR) and not (a[0] == b[0] and a[2:] in ARM and b[2:] in ARM)


# ---------------------------------------------------------------- bước lắp 138-291
def exact(d):
    """way_out_world bị làm tròn: nếu trùng một trục của khớp hay khung toạ độ thì lấy đúng trục đó."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    A = [*np.eye(3), *(np.array(j["axis"], float) for j in K["joints"].values()), *(c for F in K["frames"].values() if isinstance(F, list) for c in np.array(F, float)[:3, :3].T)]
    for a in A:
        a = a / np.linalg.norm(a)
        for v in (a, -a):
            if np.abs(v - d).max() < 0.0006:
                return v
    return d


def screw(A, B, k):
    """k vị trí đều nhau từ A (không kể) tới B, đi theo đường xoắn: quay quanh một trục cố định và trượt dọc trục đó."""
    D = B @ np.linalg.inv(A)
    w, t = Rotation.from_matrix(D[:3, :3]).as_rotvec(), D[:3, 3]
    a = np.linalg.norm(w)
    o = []
    for x in np.arange(1, k + 1) / k:
        X = np.eye(4)
        if a < 1e-6:
            X[:3, 3] = x * t
        else:
            u = w / a
            s = u * (t @ u)
            c = np.linalg.lstsq(np.eye(3) - D[:3, :3], t - s, rcond=None)[0]
            X[:3, :3] = Rotation.from_rotvec(x * w).as_matrix()
            X[:3, 3] = c - X[:3, :3] @ c + x * s
        o.append(X @ A)
    return o


def box_of(gs):
    b = np.array([np.array(g.bounding_box()).reshape(2, 3) for g in gs])
    return b[:, 0].min(0), b[:, 1].max(0)


def way(s, mine, them, reverse=False):
    """[(nhãn, 4x4)] từ chỗ cuối ra ngoài cho tới khi hộp bao của nhóm đi rời khỏi mọi vật cản. Bước có 'path' thì đi đúng các mốc trong file, sau mốc cuối đi tiếp thẳng (nhãn 'nối')."""
    import check_assembly as ca
    (lo, hi), (LO, HI) = box_of(mine), box_of(them)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    at = lambda M: corners @ M[:3, :3].T + M[:3, 3]

    def clear(M, d, room):
        p = at(M)
        return min(((HI[k] - p[:, k].min()) / d[k] if d[k] > 1e-6 else (LO[k] - p[:, k].max()) / d[k] if d[k] < -1e-6 else 1e9) for k in range(3)) if room is None else room
    if "path" not in s:
        d = exact(s["way_out_world"]) * (-1 if reverse else 1)
        return [(f"{x:g} mm", ca.shift(x * d)) for x in ca.track(clear(np.eye(4), d, None))]
    P, o, run = [np.array(M, float) for M in s["path"]], [], 0.0
    if np.abs(P[0] - np.eye(4)).max() > 1e-6:
        raise ValueError("đường không bắt đầu từ chỗ cuối")
    for j, (A, B) in enumerate(zip(P, P[1:])):
        far = np.linalg.norm(at(B) - at(A), axis=1).max()
        if far < 1e-6:
            continue
        k = int(np.ceil(far / (0.1 if run < 8 else 0.4 if run < 30 else 1.0) - 1e-6))
        o += [(f"mốc {j}+{x / k:.2f}", M) for x, M in enumerate(screw(A, B, k), 1)]
        run += far
    d = at(P[-1]).mean(0) - at(next(M for M in P[::-1] if np.linalg.norm(at(M).mean(0) - at(P[-1]).mean(0)) > 1e-3)).mean(0)
    d /= np.linalg.norm(d)
    p = at(P[-1])
    if ((p.max(0) > LO) & (p.min(0) < HI)).all():
        o += [(f"nối {x:g} mm", ca.shift(x * d) @ P[-1]) for x in np.arange(1.0, min(clear(P[-1], d, None), 400) + 1, 1.0)]
    return o


HOME = dict(torso="t_chest_core", arm="a_yoke", head="h_skull")             # cụm chính trên bàn của từng nhóm bước


def units():
    """Lần theo thứ tự lắp: bước nào ghép mảnh vào cụm nào. Cụm nhận = cụm của các mảnh ghi ở 'against', hoặc của mảnh mà ngàm, gân ép bám vào, hoặc cụm chính của nhóm.
    Trả về (danh sách vật cản theo tên mảnh của từng bước mới, chỗ thứ tự không khớp, cụm cuối)."""
    U, odd, fixed = {n: frozenset([n]) for n in MAN}, [], {}
    for n in {n for s in ORDER[:FIRST_NEW] for n in s["parts"]} | {"pelvis_frame", "thigh_bone", "shin_bone"}:
        U[n] = None
    low_unit = frozenset(n for n in U if U[n] is None or MAN[n]["module"] not in ("torso", "arm", "head"))
    seen = {n for s in ORDER[:FIRST_NEW] for n in s["parts"]}
    never = sorted(n for n in low_unit if n not in seen)
    low_unit = low_unit - set(BO["parts_not_placed"]) - {n for s in ORDER[FIRST_NEW:] for n in s["parts"]}      # waist_horn: nay lắp cùng thân trên
    for n in low_unit:
        U[n] = low_unit
    U.update({n: frozenset([n]) for n in MAN if U[n] is None})
    for i, s in enumerate(ORDER[FIRST_NEW:], FIRST_NEW):
        P = set(s["parts"])
        ag = [n.removeprefix("R_") for n in s.get("against") or []]
        hold = [n for h in s.get("snap") or [] for p in h.get("overlap_between") or [] for n in p] + [n for p in s.get("press_fit") or [] for n in p]
        to = [n for n in ag if n not in P] or [n for n in hold if n not in P] or [HOME[s["group"].split(":")[0]]]
        if s.get("plug_in"):
            to = ["pelvis_frame"]
        R = frozenset().union(*(U[n] for n in to))
        mine = frozenset().union(*(U[n] for n in P))
        if R & P:
            odd.append(dict(step=i, what="mảnh đã nằm trong cụm nhận mà vẫn đi", parts=sorted(R & P)))
        if mine - P - R:
            odd.append(dict(step=i, what="mảnh đã gắn vào nhóm đi nhưng bước không kể tới", parts=sorted(mine - P)))
        left_out = sorted(R - set(ag) - P) if ag else []
        fixed[i] = dict(parts=sorted(R - P), to=to[0], against_leaves_out=left_out)
        new = R | mine | P
        for n in new:
            U[n] = new
    return fixed, odd, U, never


def replay(i, side="L", reverse=False, drop_turn=False):
    """Một bước lắp của thân trên. side R: cùng bước ở bên phải (đường soi gương), vật cản là phần giữa thật và nửa kia."""
    import check_assembly as ca
    s, F = ORDER[i], units()[0][i]
    P = s["parts"]
    middle = any(n not in TWIN for n in (*P, *F["parts"]))
    lead = all(n in TWIN for n in P)                                         # nhóm đi chỉ gồm mảnh có hai bên
    name = lambda n, r: ("R:" if r else "L:") + n if n in TWIN else "M:" + n
    mine = [name(n, side == "R") for n in P] + ([] if lead else [name(n, True) for n in P if n in TWIN])
    them = [name(n, side == "R") for n in F["parts"]] + ([name(n, side != "R") for n in F["parts"] if n in TWIN] if middle else []) + ([name(n, side != "R") for n in P] if middle and lead else [])
    q = {(j if j in ONCE else f"{t}.{j}"): v for j, v in (s.get("pose_deg") or {}).items() for t in "LR"}
    T = world(q) if q else ZERO
    G = {n: solid(n).transform(T[tag(n)][:3]) if q else solid(n) for n in (*mine, *them)}
    z = dict(s, path=[s["path"][0], s["path"][-1]]) if drop_turn else s
    if side == "R":
        S = cm.MIRROR
        z = dict(z, **({"path": [(S @ np.array(M, float) @ S).tolist() for M in z["path"]]} if "path" in z else {"way_out_world": [-z["way_out_world"][0], *z["way_out_world"][1:]]}))
    if drop_turn:
        c, A = np.mean([ca.bb(G[n]).mean(0) for n in mine], 0), np.array(z["path"][-1], float)
        A[:3, 3], A[:3, :3] = A[:3, :3] @ c + A[:3, 3] - c, np.eye(3)
        z["path"] = [np.eye(4).tolist(), A.tolist()]
    W = way(z, [G[n] for n in mine], [G[n] for n in them], reverse)
    hooks = {n for n in (*mine, *them) if base(n) in {h["part"] for h in s.get("snap") or []}}
    C, R = ca.measure([(t, {n: M for n in mine}) for t, M in W], mine, them, G, hooks)
    for c in C:
        c.pop("region", None)
    return dict(step=i, side=side, positions=len(W), moving=len(mine), obstacles=len(them), contacts=C, rest={"|".join(k): [round(v, 3), round(t, 3)] for k, (v, t) in R.items()})


def explain(s, r):
    """(loại chỗ chạm, có giải thích được không). Ngàm được lấn sâu tới độ uốn đã khai + 0,06 mm, gân ép tới 0,15 mm."""
    p, d = frozenset(map(base, r["pair"])), r.get("depth_mm")
    if r.get("small"):
        return "dưới ngưỡng 0,05 mm³", True
    if d is not None and d < 0.02:
        return "mặt trụ đa giác lăn lên nhau (lấn dưới 0,02 mm)", True
    H = [h for h in s.get("snap") or [] if h["part"] in p]
    N = [h for h in H if not h.get("overlap_between") or p in map(frozenset, h["overlap_between"])]
    if N:
        bend = max(h["bend_mm"] for h in N) + 0.06
        deep = sum(c["mm3"] for c in r["spots"] if c["depth_mm"] > bend)     # chỗ lấn sâu hơn ngàm uốn được: cộng lại dưới ngưỡng thì chỉ ghi chú
        if deep <= HIT:
            return ("ngàm có tên trong bước" if any(h.get("overlap_between") for h in N) else "ngàm có tên, bước không ghi nó bám mảnh nào") + (", kèm vết rất nhỏ sâu hơn độ uốn" if d > bend else ""), True
    if p in map(frozenset, s.get("press_fit") or []) and d <= 0.15:
        return "gân ép có tên trong bước", True
    if r["extra_mm3"] < 0.1 and d < 0.1:
        return "chạm rất nhẹ, chưa khai (dưới 0,1 mm³ và lấn dưới 0,1 mm)", True
    return "ngàm lấn sâu hơn độ uốn đã khai" if N else "không có trong hồ sơ", False


def old_assembly():
    """check_assembly.py (bộ kiểm thân dưới) nhưng đọc STL và 138 bước của cả robot; không sửa file cũ, chỉ thay đường dẫn trong bộ nhớ."""
    import check_assembly as ca
    if ca.LB != WR:
        new = ORDER[:FIRST_NEW]
        assert [(s["step"], s["parts"]) for s in new] == [(s["step"], s["parts"]) for s in ca.ORDER], "138 bước đầu khác bộ cũ"
        assert all(K["joints"][j] == v for j, v in ca.KIN["joints"].items() if j != "waist_yaw") and K["rods"] == ca.KIN["rods"] and K["sliders"] == ca.KIN["sliders"] and K["frames"] == ca.KIN["frames"], "khớp chân khác bộ cũ"
        ca.STEPS[:FIRST_NEW] = new
        ca.LB, ca.TMP = WR, home() / "legsteps"
        ca.TMP.mkdir(exist_ok=True)
        ca.solid = lambda n: solid("R:" + n[2:] if n.startswith("R_") else ("L:" if n in TWIN else "M:") + n)
    return ca


# ---------------------------------------------------------------- rủi ro khi in
@numba.njit(cache=False)
def _crossings(V, F, lo, h, D):
    """Cộng dấu tại chỗ mỗi cột z cắt mặt lưới; cộng dồn theo z cho biết điểm nằm trong hay ngoài khối."""
    nx, ny, nz = D.shape
    for f in range(len(F)):
        a, b, c = V[F[f, 0]], V[F[f, 1]], V[F[f, 2]]
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if area == 0.0:
            continue
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        for i in range(max(0, int(np.ceil((x0 - lo[0]) / h))), min(nx - 1, int(np.floor((x1 - lo[0]) / h))) + 1):
            x = lo[0] + i * h
            for j in range(max(0, int(np.ceil((y0 - lo[1]) / h))), min(ny - 1, int(np.floor((y1 - lo[1]) / h))) + 1):
                y = lo[1] + j * h
                u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / area
                v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / area
                w = 1.0 - u - v
                if u < 0 or v < 0 or w < 0:
                    continue
                k = int(np.ceil((u * a[2] + v * b[2] + w * c[2] - lo[2]) / h))
                if k < nz:
                    D[i, j, max(k, 0)] += -1 if area > 0 else 1


def pockets(n, probe=0.6, cap=20e6):
    """Hốc mà viên bi đường kính `probe` mm nằm lọt bên trong nhưng không chui ra ngoài được: resin lỏng khó thoát. Lưới ô vuông, sai số cỡ một ô."""
    V, F = arrays(n)
    V = V.astype(np.float64)
    lo, hi = V.min(0), V.max(0)
    h = float(max(0.12, (np.prod(hi - lo + 3) / cap) ** (1 / 3)))
    lo = lo - 1.2 + np.array([0.00137, 0.00211, 0.00073])                      # lệch lẻ để cột không đi đúng qua cạnh lưới
    D = np.zeros(tuple(np.ceil((hi - lo + 1.2) / h).astype(int) + 1), np.int8)
    _crossings(V, F, lo, h, D)
    air = np.cumsum(D, axis=2, dtype=np.int16) <= 0
    del D
    d = ndimage.distance_transform_edt(air).astype(np.float32) * h
    room = d >= probe / 2 + h / 2
    lab, k = ndimage.label(room)
    outside = lab[0, 0, 0]
    o = []
    for t, sl in enumerate(ndimage.find_objects(lab), 1):
        if t == outside or sl is None:
            continue
        pad = int(np.ceil(probe / 2 / h)) + 2
        sl = tuple(slice(max(0, q.start - pad), q.stop + pad) for q in sl)
        m = lab[sl] == t
        fill = (ndimage.distance_transform_edt(~m) * h <= probe / 2 + h / 2) & air[sl]
        v = float(fill.sum() * h ** 3)
        if v >= 0.5:
            c = np.array([(np.nonzero(m)[a].mean() + sl[a].start) * h + lo[a] for a in range(3)])
            o.append(dict(mm3=round(v, 1), at=np.round(c, 1).tolist(), widest_ball_mm=round(float(2 * d[sl][m].max() - h), 2)))
    return dict(cell_mm=round(h, 3), solid_mm3=round(float((~air).sum() * h ** 3), 1), pockets=sorted(o, key=lambda c: -c["mm3"])[:8])


# ---------------------------------------------------------------- tự thử
def self_test(x):
    """Mỗi phép thử trả về (đạt, số đo). Phép 'cố ý sai' đạt khi bộ kiểm báo lỗi."""
    every = lambda a, b: a != b
    said = lambda m, **v: (m, {"crunch": -25, **{f"{s}.{j}": x for s in "LR" for j, x in v.items()}})
    if x == "hai khối hộp chồng 0,06 mm³":
        a, b = m3.Manifold.cube((1, 1, 1)), m3.Manifold.cube((1, 1, 1)).translate((0.94, 0, 0))
        v = float((a ^ b).volume())
        return abs(v - 0.06) < 1e-4, v
    if x == "bảng góc theo khâu đúng":                                       # khâu không phụ thuộc góc nào thì đổi góc đó vị trí với nhau phải y nguyên
        rng = np.random.default_rng(1)
        tags, bad = sorted({tag(i) for i in INST}), []
        T0 = {j: v for j, v in zip(JOINTS, rng.uniform(1, 9, len(JOINTS)))}
        A = world(T0)
        for j in JOINTS:
            B = world({**T0, j: T0[j] + 3})
            for a in tags:
                for b in tags:
                    moved = not np.allclose(np.linalg.inv(A[a]) @ A[b], np.linalg.inv(B[a]) @ B[b], atol=1e-9)
                    if moved and j not in dofs(a, b):
                        bad.append((j, a, b))
        return not bad, bad[:3]
    if x == "tư thế quen thuộc thông":                                        # hai tay ra trước, chân bước, đầu quay
        q = {"L.shoulder_pitch": 60, "R.shoulder_pitch": 70, "L.elbow": 30, "R.elbow": 20, "L.shoulder_roll": 15, "R.shoulder_roll": 20, "L.hip_pitch": 20, "R.hip_pitch": -5, "L.knee": 30, "R.knee": 10, "neck_yaw": 20, "waist_yaw": 5}
        h = [c for c in hits(q, every) if c[0] > HIT]
        return broken_rule(q) is None and not h, h
    if x.startswith("tư thế cấm phải chạm"):                                 # số mm³ ghi trong lời của quy tắc, đo trên bản cũ hơn nên không trùng hẳn
        m, q = {"cúi, tay xoay vào": said(1013, shoulder_pitch=20, arm_twist=-45, elbow=5), "nhấc chân, cúi": said(122, hip_pitch=45, elbow=70, arm_twist=-5, shoulder_pitch=-20)}[x.split(": ")[1]]
        h = hits(q, lambda a, b: len(dofs(a, b)) > 1)
        return broken_rule(q) is not None and bool(h) and h[0][0] > 1, dict(rule=broken_rule(q), said_mm3=m, worst=h[:2])
    if x == "cài va chạm tĩnh 0,4 mm":                                       # đẩy má khuỷu 0,4 mm vào cẳng tay
        T = {**{tag(i): np.eye(4) for i in INST}}
        a, b = "L:a_elbow_cheek", "L:a_forearm"
        u = np.array(K["joints"]["elbow"]["axis"], float)
        v = [float((solid(a).translate((k * u).tolist()) ^ solid(b)).volume()) for k in (0, -0.4)]
        return v[0] < HIT < v[1], v
    i, kw = {"đường ngược chiều: khoá vai": (199, dict(reverse=True)), "đường đúng: khoá vai": (199, {}), "bỏ phần xoay của vòng khoá eo": (191, dict(drop_turn=True)), "đường đúng: vòng khoá eo": (191, {})}[x]
    r = replay(i, **kw)
    bad = [(c["pair"], c["extra_mm3"], c["depth_mm"]) for c in r["contacts"] if not explain(ORDER[i], c)[1]]
    return bool(bad) == bool(kw), sorted(bad, key=lambda c: -c[1])[:2]


SELF = ["hai khối hộp chồng 0,06 mm³", "bảng góc theo khâu đúng", "tư thế quen thuộc thông", "tư thế cấm phải chạm: cúi, tay xoay vào", "tư thế cấm phải chạm: nhấc chân, cúi", "cài va chạm tĩnh 0,4 mm",
        "đường đúng: khoá vai", "đường ngược chiều: khoá vai", "đường đúng: vòng khoá eo", "bỏ phần xoay của vòng khoá eo"]


# ---------------------------------------------------------------- việc cho từng tiến trình
def part(n):
    V, F = stl(n)
    A = V.astype(np.float64)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    key, back = e[:, 0] * len(V) + e[:, 1], e[:, 1] * len(V) + e[:, 0]
    k, c = np.unique(key, return_counts=True)
    kb, cb = np.unique(back, return_counts=True)
    closed = np.array_equal(k, kb) and np.array_equal(c, cb)                  # mỗi cạnh đi bao nhiêu lần thì về bấy nhiêu lần: kín và cùng chiều
    lab = cm.connected_components(cm.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2), directed=False)[1][F[:, 0]]
    six = np.einsum("ij,ij->i", A[F[:, 0]], np.cross(A[F[:, 1]], A[F[:, 2]])) / 6
    vols = np.bincount(lab, six)
    g = solid(("L:" if n in TWIN else "M:") + n)
    D = [float(d.volume()) for d in g.decompose()]
    return dict(triangles=len(F), closed=bool(closed), edges_over_2=int((c > 1).sum()), shells=len(vols), inner_voids=[round(float(v), 4) for v in vols if v < 0], bodies=len(D), body_mm3=sorted((round(v, 4) for v in D), reverse=True)[:4], volume=round(float(six.sum()), 2))


def do(job):
    kind, *x = job
    if kind == "self":
        ok, seen = self_test(x[0])
        return [bool(ok), seen]
    if kind == "part":
        return part(x[0])
    if kind == "static":
        o = []
        for a, b in x[0]:
            g, _ = common(a, b, ZERO)
            if (v := float(g.volume())) > TOUCH:
                o.append((round(v, 4), a, b, round(2 * v / g.surface_area(), 3), np.round(np.array(g.bounding_box()).reshape(2, 3).mean(0), 1).tolist()))
        return o
    if kind == "single":                                                    # một khớp; cặp chỉ phụ thuộc khớp này thì tính mọi góc, cặp khác chỉ tính khi tư thế không bị cấm
        j, A = x
        o = []
        for v in A:
            q = {j: v}
            rule = broken_rule(q)
            for h in hits(q, lambda a, b: j in dofs(a, b) and (rule is None or dofs(a, b) == {j})):
                o.append((v, rule, *h))
        return o
    if kind == "pose":
        return hits(x[0], lambda a, b: len(dofs(a, b)) > 1)
    if kind == "arms":                                                      # nhiều tư thế một lượt, chỉ cẳng tay, bàn tay với mọi thứ ngoài cánh tay đó
        return [(k, *h) for k, q in x[0] for h in hits(q, arm_pair)]
    if kind == "hunt":
        return hunt(*x)
    if kind == "step":
        return replay(*x)
    if kind == "legstep":
        ca, i = old_assembly(), x[0]
        ca.run(i)
        r = rd(ca.TMP / f"step-{i:03d}.json")
        for c in r["contacts"]:
            c["kind"] = ("dưới ngưỡng 0,05 mm³", True) if c.get("small") else ca.kind(i, c)
        r["sunk"] = ca.sunk(r)
        return r
    if kind == "wall":
        import trimesh
        n = x[0]
        V, F = arrays(n)
        d, flat, p, nn, C, each, thick = cm.thin(trimesh.Trimesh(V, F.astype(np.int64), process=False), solid(("L:" if n in TWIN else "M:") + n), 12000)
        L = [cm.place(d, p, q, each, thick) for q in C if len(q) > 2]
        return dict(p1=round(float(np.nanpercentile(d, 1)), 3), thin_03_mm2=round(float(((d < 0.3) & flat).sum() * each), 2), thin_05_mm2=round(float(((d < 0.5) & flat).sum() * each), 2), places=sorted(L, key=lambda c: (c["median"] > 0.3, -c["area_mm2"]))[:4], ray_mm2=round(each, 3))
    if kind == "pocket":
        return pockets(x[0])


def code_table():
    return dict(self=(self_test, hits, common, world, broken_rule, replay, way, explain), part=(part,), static=(common, box_pairs), single=(hits, common, world, broken_rule, dofs, box_pairs), combo=(hits, common, world, box_pairs, dofs, poses), arms=(hits, common, world, box_pairs, dofs, arm_pair, poses, step_edge),
            step=(replay, way, units, exact, screw, world), legstep=(old_assembly,), hunt=(hits, common, world, box_pairs, arm_pair, cloud, nearness, hunt, reach, broken_rule), wall=(cm.thin, cm.depth, cm.place), pocket=(pockets,))



def code(*F):
    """Mã của cách đo: đổi mã nguồn của các hàm này thì đo lại."""
    return hashlib.sha256("".join(inspect.getsource(f) for f in F).encode()).hexdigest()[:8]


def begin():
    cm.setup()


def run(step, jobs, seconds=1e9):
    """Chạy các việc {khóa: việc}, mỗi kết quả một dòng; có rồi thì bỏ qua, hết giờ thì thôi nhận việc mới. Trả về các việc đã có."""
    h = code(*code_table()[step])
    f = home() / f"{step}-{h}.jsonl"
    R = dict(json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()) if f.exists() else {}
    todo = [(k, j) for k, j in jobs.items() if k not in R]
    if todo and seconds > 0:
        t0, n = time.time(), len(todo)
        for p in MAN:                                                       # ghi đủ tệp lưới trước khi chia việc: trên Windows, hai tiến trình con vừa ghi vừa đọc một tệp thì bị từ chối
            if not (home() / "mesh" / f"{p}.npz").exists():
                arrays(p)
        with ProcessPoolExecutor(2, initializer=begin) as ex, f.open("a", encoding="utf-8") as o:
            F, todo = {}, todo[::-1]
            while F or todo and time.time() - t0 < seconds:
                while todo and len(F) < 4 and time.time() - t0 < seconds:
                    k, j = todo.pop()
                    F[ex.submit(do, j)] = k
                for x in wait(F, return_when=FIRST_COMPLETED)[0]:
                    k = F.pop(x)
                    R[k] = json.loads(json.dumps(x.result(), ensure_ascii=False))
                    o.write(json.dumps([k, R[k]], ensure_ascii=False) + "\n")
                    o.flush()
        print(f"{step}: {len(jobs)} việc, vừa chạy {n - len(todo)}, còn {len(todo)}, {time.time() - t0:.0f} giây", flush=True)
    return {k: R[k] for k in jobs if k in R}


# ---------------------------------------------------------------- các bước
def step_self(t=0):
    return run("self", {x: ("self", x) for x in SELF}, t)


def step_solids(t=0):
    return run("part", {n: ("part", n) for n in MAN}, t)


PARTED = {frozenset(("stand_plug", "stand_tube"))}                            # hai khối dùng thay nhau


def step_static(t=0):
    f = home() / "static-pairs.json"
    if not f.exists():
        f.write_text(json.dumps([p for p in box_pairs(INST, ZERO, lambda a, b: True)]), encoding="utf-8")
    P = rd(f)
    return run("static", {str(i): ("static", P[i::40]) for i in range(40)}, t), len(P)


def step_single(t=0):
    J = {}
    for j in JOINTS:
        lo, hi = reach(j.split(".")[-1])
        A = sorted({float(v) for v in np.arange(np.ceil(lo), hi + 1e-9)} | {float(lo), float(hi)} - {0.0})
        for k in range(0, len(A), 12):
            J[f"{j} {A[k]:g}..{A[min(k + 11, len(A) - 1)]:g}"] = ("single", j, A[k:k + 12])
    return run("single", J, t)


def poses(n, seed, push):
    """n tư thế được phép, hạt giống cố định. push: từ một tư thế được phép, đẩy từng khớp tới sát ranh giới của vùng được phép."""
    f = home() / f"poses-{n}-{seed}-{push:d}-{code(poses, broken_rule, least, reach)}.json"      # bốc mất vài phút nên ghi lại
    if f.exists():
        return rd(f)
    rng, o = np.random.default_rng(seed), []
    R = {j: reach(j.split(".")[-1]) for j in JOINTS}
    while len(o) < n:
        q = {j: float(rng.uniform(*R[j])) for j in JOINTS}
        for s in "LR":                                                      # cho mỗi bên một cơ hội: chân và tay bên đó bốc lại tới khi hợp quy tắc
            for _ in range(60):
                if broken_rule({j: v for j, v in q.items() if j in ONCE or j[0] == s}) is None:
                    break
                q.update({j: float(rng.uniform(*R[j])) for j in JOINTS if j[0] == s and j not in ONCE})
        if broken_rule(q):
            continue
        if push:
            for j in rng.permutation(JOINTS)[:12]:
                e = R[j][int(rng.integers(2))]
                lo, hi = 0.0, 1.0
                if broken_rule({**q, j: e}):
                    for k in np.arange(0.1, 1.001, 0.1):                    # dừng ở ranh giới đầu tiên gặp trên đường
                        if broken_rule({**q, j: q[j] + k * (e - q[j])}):
                            lo, hi = k - 0.1, k
                            break
                    for _ in range(9):
                        m = (lo + hi) / 2
                        lo, hi = (lo, m) if broken_rule({**q, j: q[j] + m * (e - q[j])}) else (m, hi)
                    e = q[j] + lo * (e - q[j])
                q[j] = float(e)
        q = {j: round(v, 3) for j, v in q.items()}
        if broken_rule(q) is None:
            o.append(q)
    f.write_text(json.dumps(o), encoding="utf-8")
    return o


GAP_POSE = {"L.hip_pitch": 45, "L.hip_roll": 20, "crunch": 15, "waist_yaw": -10.99, "L.shoulder_roll": 5, "L.arm_twist": -0.9, "L.elbow": -17.9}      # lỗ hổng quy tắc researcher đã biết; họ ghi 'waist 11' cho tay phải, tức -11 cho tay trái, và không ghi shoulder_roll (quy tắc đòi ít nhất 5)
LEAN_POSE = {"waist_yaw": 8.344, "crunch": 15.0, "R.hip_pitch": -0.618, "R.hip_roll": 0.999, "R.knee": 17.797, "R.shoulder_pitch": 9.772, "R.arm_twist": 7.923, "R.elbow": -57.537, "R.wrist": 8.592}      # ngả ra sau; dò thấy chiều 24/12 với bộ 24 hộp: chân gần thẳng lọt giữa các hộp 11, 12, 13, 23
BOW_POSE = {"waist_yaw": -1.062, "crunch": -25.0, "L.hip_pitch": -1.125, "L.hip_roll": 0.904, "L.knee": 3.99, "L.shoulder_pitch": -19.997, "L.arm_twist": -1.983, "L.elbow": 63.458, "L.wrist": 3.374}      # cúi ra trước, tay đưa hết ra sau; dò thấy cùng lúc với LEAN_POSE. Giữ đủ số lẻ: làm tròn arm_twist thành -2 là rơi vào hộp 3 cũ, phép thử mất nghĩa
KNEE_POSE = {"waist_yaw": -8.511, "crunch": -25.0, "L.hip_pitch": 45.0, "L.hip_roll": 20.0, "L.knee": -1.0, "L.shoulder_pitch": 62.004, "L.shoulder_roll": 5.0, "L.arm_twist": -0.983, "L.elbow": -29.998, "L.wrist": 18.371}      # tay chạm knee_cap ngay trên biên 62 cũ của hộp 10; dò thấy tối 24/12
UPRIGHT_POSE = {"waist_yaw": -3.985, "crunch": -4.969, "L.hip_pitch": 44.965, "L.hip_roll": 0.997, "L.knee": 5.651, "L.shoulder_pitch": -20, "L.arm_twist": -0.994, "L.elbow": 44.49, "L.wrist": -21.014}      # người gần thẳng, chân nhấc, tay ra sau: hở lại nếu hộp 24 chỉ cấm khi cúi
mirrored = lambda q: {(j if j in ONCE else ("R" if j[0] == "L" else "L") + j[1:]): -v if j in ("waist_yaw", "neck_yaw") else v for j, v in q.items()}


def step_combo(t=0):
    Q = {f"đều {i}": q for i, q in enumerate(poses(400, 11, False))} | {f"đẩy {i}": q for i, q in enumerate(poses(400, 12, True))} | {"lỗ hổng đã biết, tay trái": GAP_POSE, "lỗ hổng đã biết, tay phải": mirrored(GAP_POSE), "lỗ hổng ngả người, chân thẳng": LEAN_POSE, "lỗ hổng cúi người, tay ra sau": BOW_POSE, "lỗ hổng tay chạm nắp gối": KNEE_POSE, "lỗ hổng người thẳng, chân nhấc": UPRIGHT_POSE}
    return run("combo", {k: ("pose", q) for k, q in Q.items()}, t), Q


def step_arms(t=0, n=6000):
    Q = poses(n, 13, True)
    return run("arms", {f"{i}": ("arms", [(k, Q[k]) for k in range(i, min(i + 50, n))]) for i in range(0, n, 50)}, t), Q


def step_edge(t=0, n=3000):
    """Quanh lỗ hổng đã biết: nhấc chân, tay thả, khuỷu từ -18 tới 6 độ, eo quay ngược về phía tay. Cho biết quy tắc phải nới tới đâu."""
    rng, Q = np.random.default_rng(15), []
    while len(Q) < n:
        q = {k: float(rng.uniform(*v)) for k, v in {"L.hip_pitch": (0, 45), "L.hip_roll": (-5, 20), "L.knee": (0, 90), "L.elbow": (-18, 6), "L.shoulder_pitch": (-20, 60), "L.shoulder_roll": (0, 30), "L.arm_twist": (-2, 20), "L.wrist": (-90, 90), "crunch": (-5, 15), "waist_yaw": (-11, 11)}.items()}
        for k in rng.permutation(["L.hip_pitch", "L.hip_roll", "crunch", "waist_yaw", "L.arm_twist", "L.shoulder_roll"])[:3]:      # đẩy ba góc ra biên
            q[k] = {"L.hip_pitch": 45.0, "L.hip_roll": 20.0, "crunch": 15.0, "waist_yaw": -10.99, "L.arm_twist": -0.99, "L.shoulder_roll": 0.0}[k]
        q = {k: round(v, 3) for k, v in q.items()}
        if broken_rule(q) is None:
            Q.append(q)
    return run("arms", {f"edge {i}": ("arms", [(k, Q[k]) for k in range(i, min(i + 50, n))]) for i in range(0, n, 50)}, t), Q


OLD_RULES = ROOT / "docs/R&D/upper-body/snapshots/5-cap-spine-blade/kinematics.json"      # 20 hộp 'avoid' trước khi vá chiều 24/12, dùng để thử chính phép dò
_C = {}


def cloud(t):
    """Điểm rải đều trên mặt của mọi mảnh thuộc khâu t (toạ độ tư thế thẳng) và cây tìm điểm gần nhất. Khâu xa của tay 1.200 điểm, khâu khác khoảng 1 điểm mỗi 1,5 mm²."""
    if t not in _C:
        rng, o = np.random.default_rng(5), []
        for i in (i for i in INST if tag(i) == t):
            V, F = arrays(base(i))
            A = V[F].astype(float) * ([-1, 1, 1] if i[0] == "R" else 1)
            s = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2
            k = rng.choice(len(F), max(20, int(s.sum() / 1.5)), p=s / s.sum())
            u, v = np.sqrt(rng.random(len(k))), rng.random(len(k))
            o.append(A[k, 0] * (1 - u)[:, None] + A[k, 1] * (u * (1 - v))[:, None] + A[k, 2] * (u * v)[:, None])
        P = np.vstack(o)
        _C[t] = P[rng.permutation(len(P))[:1200]] if t[2:] in FAR else P, cKDTree(P), P.min(0), P.max(0)
    return _C[t]


# mỗi lượt dò nhắm một đích, nếu không thì lượt nào cũng dừng ở chỗ vốn đã gần (cẳng tay với hông)
AIM = [("thigh",), ("knee_block", "horn_knee", "rod_knee", "front_slide"), ("thigh",), ("shin",), ("pelvis", "yoke"), ("knee_block", "front_slide"), ("abdomen", "chest"), ("thigh",)]


def nearness(q, s, aim, far=160.0):
    """Trung bình 15 khoảng cách nhỏ nhất (mm) từ cẳng tay, bàn tay bên s tới các khâu đích (cả hai bên)."""
    T, D = world(q), [np.full(15, far)]
    for b in FAR:
        P = cloud(f"{s}:{b}")[0] @ T[f"{s}:{b}"][:3, :3].T + T[f"{s}:{b}"][:3, 3]
        for t in T:
            if t[2:] not in aim:
                continue
            _, tree, lo, hi = cloud(t)
            X = (P - T[t][:3, 3]) @ T[t][:3, :3]
            X = X[((X > lo - far) & (X < hi + far)).all(1)]
            if len(X):
                d = tree.query(X, distance_upper_bound=far)[0]
                D.append(np.sort(d[np.isfinite(d)])[:15])
    return float(np.sort(np.concatenate(D))[:15].mean())


def hunt(seed, old=False, evals=400):
    """Từ một tư thế được phép bốc ngẫu nhiên, nhích dần các góc để tay lại gần thân, chân nhất mà vẫn trong quy tắc; cuối cùng đo chồng lấn thật."""
    keep = K["avoid"]
    try:
        if old:
            K["avoid"] = rd(OLD_RULES)["avoid"]
        rng, s = np.random.default_rng(1000 + seed), "LR"[seed % 2]
        J = ["waist_yaw", "crunch", *(f"{s}.{j}" for j in ("hip_pitch", "hip_roll", "knee", *ARMJ))]
        R = np.array([reach(j.split(".")[-1]) for j in J], float)
        q = lambda x: {j: round(float(v), 3) for j, v in zip(J, x)}
        aim, S = AIM[seed // 2 % len(AIM)], []
        while len(S) < 25:
            x = rng.uniform(*R.T)
            if broken_rule(q(x)) is None:
                S.append((nearness(q(x), s, aim), *x))
        best, *x = min(S)
        x, step, first = np.array(x), 0.15, best
        for _ in range(evals):
            for _ in range(50):                                             # bốc hướng nhích tới khi hợp quy tắc; không tính là một lần đo
                m = rng.random(len(J)) < 0.4
                y = np.clip(x + m * rng.normal(0, step, len(J)) * (R[:, 1] - R[:, 0]), *R.T)
                if m.any() and broken_rule(q(y)) is None:
                    break
            else:
                step = max(step * 0.7, 0.002)
                continue
            d = nearness(q(y), s, aim, best + 3)
            x, best, step = (y, d, min(step * 1.5, 0.3)) if d < best else (x, best, max(step * 0.93, 0.002))
        return dict(side=s, aim=aim, pose=q(x), start_mm=round(first, 2), end_mm=round(best, 2), contacts=hits(q(x), arm_pair))
    finally:
        K["avoid"] = keep


def step_hunt(t=0, n=800, m=64):
    return run("hunt", {f"mới {i}": ("hunt", i, False) for i in range(n)} | {f"cũ {i}": ("hunt", i, True) for i in range(m)}, t)


def step_steps(t=0):
    F = units()[0]
    J = {}
    for i in range(FIRST_NEW, len(ORDER)):
        J[f"{i}L"] = ("step", i, "L")
        if all(n in TWIN for n in ORDER[i]["parts"]) and any(n not in TWIN for n in F[i]["parts"]):
            J[f"{i}R"] = ("step", i, "R")                                    # phần giữa không đối xứng nên bên phải phải thử riêng
    return run("step", J, t)


def step_legsteps(t=0):
    return run("legstep", {str(i): ("legstep", i) for i in range(FIRST_NEW + 4)}, t)


PRINTED = [n for n, p in MAN.items() if "resin" in p["what"]]


def step_risk(t=0):
    a = run("wall", {n: ("wall", n) for n in PRINTED}, t)
    return a, run("pocket", {n: ("pocket", n) for n in PRINTED}, t)


AXES = dict(waist_yaw="waist_horn", crunch="t_crunch_horn", neck_yaw="h_neck_disc", neck_pitch="h_pitch_disc", shoulder_pitch="t_shoulder_horn", shoulder_roll="a_roll_horn", elbow="a_elbow_disc", wrist="a_wrist_post", cap_lift="a_cap_pin_front",
            hip_roll="roll_shaft", hip_pitch="pitch_shaft", knee_upper="knee_pin_upper", knee_lower="knee_pin_lower", ankle_pitch="ankle_pin_pitch", ankle_roll="ankle_pin_roll")      # khớp -> mảnh tròn xoay quanh trục của nó


def axis_error(j):
    """Trục khớp ghi trong kinematics.json lệch bao nhiêu so với trục đo trên STL của chốt hay đĩa."""
    import trimesh
    V, F = arrays(AXES[j])
    m = trimesh.Trimesh(V, F.astype(np.int64), process=False)
    w, U = np.linalg.eigh(m.moment_inertia)
    p, u = (np.array(K["joints"][j][k], float) for k in ("point", "axis"))
    u /= np.linalg.norm(u)
    return dict(part=AXES[j], off_mm=round(float(np.linalg.norm(np.cross(m.center_mass - p, u))), 3), tilt_deg=round(float(np.degrees(np.arccos(min(1.0, abs(U[:, 0 if w[1] - w[0] > w[2] - w[1] else 2] @ u))))), 2))


BAN = re.compile(r"\b(thread|screw|glue|nut|bolt|cement|adhesive|epoxy|tapped|ốc|vít|keo|ren)\w*|\bM\d(\.\d)?\b", re.I)


# ---------------------------------------------------------------- gộp
def motion_reason(q, rule, more, a, b):
    """Lý do cho phép của một chỗ chạm khi cử động, hoặc None."""
    p = frozenset((base(a), base(b)))
    w = cm.WHY.get(p)
    if w and more <= max(w[1], HIT) and more <= 0.06:
        return w[0]
    for j, v in K["joints"].items():
        c = v.get("catch")
        if c and p == frozenset(c["parts"]) and a[0] == b[0] and 0 < q.get(f"{a[0]}.{j}", 0) <= c["until_deg"]:
            return f"ngàm của khớp {j} cọ trong rãnh, đã khai ở 'catch' (uốn {c['bend_mm']} mm)"
    return None


def report():
    need = dict(self=step_self(-1), solids=step_solids(-1), static=step_static(-1)[0], single=step_single(-1), combo=step_combo(-1)[0], arms=step_arms(-1)[0], edge=step_edge(-1)[0], hunt=step_hunt(-1), steps=step_steps(-1), legsteps=step_legsteps(-1), wall=step_risk(-1)[0], pocket=step_risk(-1)[1])
    want = dict(self=len(SELF), solids=len(MAN), static=40, single=None, combo=806, arms=120, edge=60, hunt=864, steps=None, legsteps=FIRST_NEW + 4, wall=len(PRINTED), pocket=len(PRINTED))
    lack = {k: (len(v), want[k]) for k, v in need.items() if want[k] and len(v) < want[k] or not v}
    if lack:
        print("CHƯA ĐỦ, kết quả dưới đây chỉ là tạm:", lack)
    N = need
    changed = sorted(n for n in (p["name"] for p in rd(OLD / "manifest.json")["parts"]) if (OLD / "stl" / f"{n}.stl").read_bytes() != (WR / "stl" / f"{n}.stl").read_bytes())

    # 1. khối
    P = N["solids"]
    fixed, odd, U, never = units()
    robot = U["pelvis_frame"]
    in_body = collections.Counter(p for v in K["bodies"].values() for p in v["parts"])
    vol = {n: dict(stl=P[n]["volume"], manifest=MAN[n]["volume_mm3"]) for n in P if "volume_mm3" in MAN[n] and abs(P[n]["volume"] - MAN[n]["volume_mm3"]) > max(0.05, 0.001 * P[n]["volume"])}
    words = [n for n, p in MAN.items() if BAN.search(n.replace("_", " ") + " | " + p["what"])] + [f"bước {i}" for i, s in enumerate(ORDER) if BAN.search(json.dumps(s, ensure_ascii=False))]
    wires = sorted(n for n, r in P.items() if r["bodies"] == 4 and n.endswith("_wires"))
    solids = dict(part_types=len(P), solids=sum(p["copies"] for p in MAN.values()), stl_files=len(list((WR / "stl").glob("*.stl"))), not_closed=[n for n, r in P.items() if not r["closed"]], not_positive=[n for n, r in P.items() if r["volume"] <= 0],
                  more_than_one_body={n: P[n]["bodies"] for n in P if P[n]["bodies"] != 1 and n not in wires}, four_wires_in_one_file=wires, inner_voids_mm3={n: r["inner_voids"] for n, r in P.items() if r["inner_voids"]}, edges_with_more_than_two_triangles={n: r["edges_over_2"] for n, r in P.items() if r["edges_over_2"]},
                  volume_differs_from_manifest=vol, no_volume_in_manifest=sum("volume_mm3" not in p for p in MAN.values()), files_without_manifest_row=sorted({f.stem for f in (WR / "stl").glob("*.stl")} - set(MAN)), parts_not_in_exactly_one_body=sorted(n for n in MAN if in_body[n] != 1), bodies_name_unknown_parts=sorted(set(in_body) - set(MAN)),
                  mounted_in_robot=len(robot), not_mounted=sorted(set(MAN) - robot), named_in_no_step=never, order_faults=odd, unknown_names_in_steps=sorted({n for s in ORDER for n in s["parts"]} - set(MAN)), forbidden_words=words, axes={j: axis_error(j) for j in AXES})
    solids["passed"] = not (solids["not_closed"] or solids["not_positive"] or solids["more_than_one_body"] or solids["files_without_manifest_row"] or solids["parts_not_in_exactly_one_body"] or odd or words or solids["unknown_names_in_steps"]) and solids["not_mounted"] == ["stand_plug"] and all(a["off_mm"] < 0.05 for a in solids["axes"].values())

    # 2. tĩnh
    press = {frozenset(p[:2]): p[2] for p in MANIFEST["press_fits"]}
    rows, bad = [], []
    for v, a, b, t, c in sorted((h for r in N["static"].values() for h in r), reverse=True):
        p = frozenset((base(a), base(b)))
        w = cm.WHY.get(p, (None, 0, 0))
        why = "manifest press_fits" if p in press else "press_fit trong build-order" if any(p in map(frozenset, s.get("press_fit") or []) for s in ORDER) else w[0]
        ok = v <= HIT or why and (v <= press[p] * 1.05 + 0.01 if p in press else v <= w[1] and t <= w[2])
        e = dict(a=a, b=b, mm3=v, thick_mm=t, at=c, declared=why, **({"manifest_mm3": press[p]} if p in press else {}))
        if v > HIT:
            rows.append(e)
        if not ok:
            bad.append(e)
    small = [dict(a=a, b=b, mm3=v, thick_mm=t, at=c) for r in N["static"].values() for v, a, b, t, c in r if v <= HIT]
    static = dict(passed=not bad, solids=len(INST), pairs_near=len(rd(home() / "static-pairs.json")), over_limit=len(rows), declared_press_fits=[e for e in rows if e["declared"] and not e["declared"].startswith("hai khối")], bought_or_exchanged=[e for e in rows if e["declared"] and e["declared"].startswith("hai khối")], undeclared=bad,
                  under_limit_undeclared=[e for e in small if not any(frozenset((base(e["a"]), base(e["b"]))) in q for q in (press, cm.WHY)) and not any(frozenset((base(e["a"]), base(e["b"]))) in map(frozenset, s.get("press_fit") or []) for s in ORDER)])

    # 3. chuyển động
    def group(H):
        """[(nơi, tư thế, quy tắc, mm³ thêm, mm³ sẵn, a, b, chỗ)] -> gộp theo cặp"""
        g = {}
        for where, q, rule, more, r0, a, b, c in H:
            if more <= HIT:
                continue
            e = g.setdefault((a, b), dict(a=a, b=b, times=0, worst_mm3=0.0))
            e["times"] += 1
            if more > e["worst_mm3"]:
                e.update(worst_mm3=round(more, 3), at=c, pose={k: v for k, v in q.items() if v}, where=where, reason=motion_reason(q, rule, more, a, b))
            elif motion_reason(q, rule, more, a, b) is None:
                e["reason"] = None
        return sorted(g.values(), key=lambda e: -e["worst_mm3"])
    single = group([(k.split()[0], {k.split()[0]: v}, rule, *h) for k, r in N["single"].items() for v, rule, *h in r])
    Q = step_combo(-1)[1]
    gap = {k: [h for h in N["combo"].get(k, []) if h[0] > HIT] for k in Q if k.startswith("lỗ hổng")}
    combo = group([(k, Q[k], None, *h) for k, r in N["combo"].items() if not k.startswith("lỗ hổng") for h in r])
    A, E = step_arms(-1)[1], step_edge(-1)[1]
    arms = group([(f"arms {k}", A[k], None, *h) for r in N["arms"].values() for k, *h in r])
    edge = group([(f"edge {k}", E[k], None, *h) for r in N["edge"].values() for k, *h in r])
    touched = {k for r in N["edge"].values() for k, more, *_ in r if more > HIT}
    span = {j: [round(min(E[k][j] for k in touched), 1), round(max(E[k][j] for k in touched), 1)] for j in E[0]} if touched else {}
    def hunted(kind):
        H = {k: r for k, r in N["hunt"].items() if k.startswith(kind)}
        L = group([(f"dò {k}", r["pose"], None, *h) for k, r in H.items() for h in r["contacts"]])
        return dict(searches=len(H), touching=sum(any(h[0] > HIT for h in r["contacts"]) for r in H.values()), closest_mm=sorted(r["end_mm"] for r in H.values())[:5], contacts=L)
    found, control = hunted("mới"), hunted("cũ")
    unexplained = [e for L in (single, combo, arms, edge, found["contacts"]) for e in L if not e["reason"]]
    motion = dict(passed=not unexplained and control["touching"] > 0 and not any(gap[k] and broken_rule(Q[k]) is None for k in gap), what="mm³ là phần chồng THÊM so với tư thế thẳng; cặp có 'reason' là chỗ cọ đã khai hoặc sai số lưới đa giác",
                  single_joint=dict(joints=len(JOINTS), angles=sum(len(range(int(np.ceil(reach(j.split(".")[-1])[0])), int(reach(j.split(".")[-1])[1]) + 1)) for j in JOINTS), step_deg=1, contacts=single),
                  combined=dict(poses=sum(not k.startswith("lỗ hổng") for k in N["combo"]), seeds=[11, 12], half="nửa bốc đều, nửa đẩy từng khớp ra sát ranh giới quy tắc", pairs="mọi cặp khối mà vị trí với nhau phụ thuộc từ hai góc trở lên; cặp chỉ phụ thuộc một góc đã quét hết ở single_joint", contacts=combo),
                  arms_pushed=dict(poses=sum(len(range(i, min(i + 50, 6000))) for i in range(0, 6000, 50) if str(i) in N["arms"]), seed=13, pairs="cẳng tay, bàn tay với mọi khối ngoài cánh tay đó", contacts=arms),
                  known_gap=dict(pose=GAP_POSE, allowed_by_rules=broken_rule(GAP_POSE) is None, lean_pose=LEAN_POSE, lean_pose_allowed_by_rules=broken_rule(LEAN_POSE) is None, bow_pose=BOW_POSE, bow_pose_allowed_by_rules=broken_rule(BOW_POSE) is None, contacts=gap, around=dict(poses=len(E), seed=15, touching=len(touched), range_of_angles_when_touching=span, contacts=edge)),
                  downhill_search=dict(how="Mỗi lượt bốc 25 tư thế được phép, lấy tư thế gần nhất rồi nhích các góc 400 lần để cẳng tay, bàn tay lại gần một đích (đùi, gối, ống chân, hông, thân) mà vẫn trong quy tắc; tư thế cuối đo chồng lấn thật.", rules_now=found, old_rules_as_control=dict(meaning="Dò y như vậy với 20 hộp avoid cũ: phải tìm ra chỗ chạm, nếu không thì phép dò vô nghĩa.", source=OLD_RULES.relative_to(ROOT).as_posix(), **control)))

    # 4. lắp
    def told(i, c):
        return explain(ORDER[i], c)
    S, block, idle = [], [], []
    for k, r in N["steps"].items():
        i = r["step"]
        C = [dict(pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"], at=c["at"], kind=told(i, c)[0]) for c in r["contacts"] if not c.get("small")]
        b = [c for c, d in zip(C, [d for d in r["contacts"] if not d.get("small")]) if not told(i, d)[1]]
        block += [dict(step=i, side=r["side"], name=ORDER[i]["step"], **c) for c in b]
        for h in ORDER[i].get("snap") or []:
            if not any(h["part"] in map(base, c["pair"]) for c in r["contacts"]):
                idle.append(dict(step=i, side=r["side"], part=h["part"], hook=h["hook"]))
        S.append(dict(step=i, side=r["side"], name=ORDER[i]["step"], onto=fixed[i]["to"], positions=r["positions"], moving=r["moving"], obstacles=r["obstacles"], result="KHÔNG giải thích được" if b else "chạm, giải thích được" if C else "thông", contacts=C, **({"mounted_but_missing_in_against": fixed[i]["against_leaves_out"]} if 0 < len(fixed[i]["against_leaves_out"]) < 20 else {})))
    before = {q["step"]: q for q in rd(ROOT / "docs/vipla/armors/Tusker/lower-body/check/assembly.json")["steps"]}
    LS, lblock = [], []
    import check_assembly as ca
    for k, r in N["legsteps"].items():
        i = int(k)
        C = [dict(pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"], at=c["at"], kind=c["kind"][0]) for c in r["contacts"] if not c.get("small")]
        b = [d for d, c in zip(C, [c for c in r["contacts"] if not c.get("small")]) if not c["kind"][1]] + r["sunk"]
        p0 = {tuple(sorted(c["pair"])): c["extra_mm3"] for c in before[i]["contacts"]}
        p1 = {tuple(sorted(c["pair"])): c["extra_mm3"] for c in C}
        new = {" x ".join(p): dict(before=p0.get(p, 0), now=p1.get(p, 0)) for p in p0.keys() | p1.keys() if abs(p0.get(p, 0) - p1.get(p, 0)) > 0.02}
        name = ca.STEPS[i]["step"]
        lblock += [dict(step=i, name=name, **(d if "pair" in d else {"sunk": d})) for d in b]
        LS.append(dict(step=i, name=name, changed_parts=sorted(set(ca.STEPS[i]["parts"]) & set(changed)), result="KHÔNG giải thích được" if b else "chạm, giải thích được" if C else "thông", contacts=C, **({"differs_from_old_model": new} if new else {})))
    assembly = dict(passed=not block and not lblock, rule="đạt = thông, hoặc chỗ chạm nằm trong độ uốn ngàm / gân ép đã khai của bước", numbering="số bước đếm từ 0",
                    upper=dict(steps=f"{FIRST_NEW} đến {len(ORDER) - 1}", steps_replayed=len({q["step"] for q in S}), right_side_replayed_too=sum(q["side"] == "R" for q in S), clear=sum(q["result"] == "thông" for q in S), explained=sum(q["result"].startswith("chạm") for q in S), blocked=block, snap_named_but_nothing_bends=idle, by_kind=dict(collections.Counter(c["kind"] for q in S for c in q["contacts"])), light_undeclared=[dict(step=q["step"], side=q["side"], **c) for q in S for c in q["contacts"] if "chưa khai" in c["kind"]],
                               snap_without_partner=[dict(step=q["step"], side=q["side"], pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"]) for q in S for c in q["contacts"] if "không ghi" in c["kind"]], detail=S),
                    lower=dict(steps=f"0 đến {FIRST_NEW - 1}, cộng 3 bước tháo servo cổ chân và nút đế ({FIRST_NEW} đến {FIRST_NEW + 3} trong bảng này)", changed_parts=changed, steps_with_changed_parts=sorted(q["step"] for q in LS if q["changed_parts"]), clear=sum(q["result"] == "thông" for q in LS), explained=sum(q["result"].startswith("chạm") for q in LS), blocked=lblock, by_kind=dict(collections.Counter(c["kind"] for q in LS for c in q["contacts"])), detail=LS))

    # 5. in
    W, H = N["wall"], N["pocket"]
    thin = sorted((dict(part=n, **c) for n, r in W.items() for c in r["places"] if c["median"] < 0.3 and c["area_mm2"] >= 1), key=lambda c: -c["area_mm2"])
    trap = sorted((dict(part=n, cell_mm=r["cell_mm"], **c) for n, r in H.items() for c in r["pockets"] if c["mm3"] >= 2), key=lambda c: -c["mm3"])
    risk = dict(printed_part_types=len(PRINTED), walls=dict(how="12000 tia mỗi mảnh, bắn từ mặt vào trong; chỗ mỏng = hai mặt gần song song cách nhau dưới 0,3 mm, vùng từ 1 mm² trở lên", places_under_03=thin, thin_05_mm2_by_part=dict(sorted(((n, r["thin_05_mm2"]) for n, r in W.items() if r["thin_05_mm2"] >= 5), key=lambda x: -x[1]))),
                trapped_resin=dict(how="hốc mà bi 0,6 mm nằm lọt nhưng không ra ngoài được; lưới ô vuông 0,12 mm trở lên (cell_mm), hốc dưới 2 mm³ bỏ qua", pockets=trap), named_in_letter=dict(h_skull=H.get("h_skull"), sole_outsole=H.get("sole_outsole")))

    R = dict(what=f"Kiểm độc lập cả robot VPII trên bản giao 25/12/2026 lúc 00:45, đầu theo phương án A, quy tắc avoid {len(K['avoid'])} hộp, pelvis_frame có lỗ luồn dây ({len(MAN)} loại, {sum(p['copies'] for p in MAN.values())} khối, {len(ORDER)} bước). Tính trên máy, chưa in mảnh nào.", tool="docs/vipla/tools/lower-body/check_whole.py", input="docs/vipla/armors/Tusker/vpii-modular/whole-robot", input_sha256_12=home().name, complete=not lack,
             passed={"solids": solids["passed"], "static": static["passed"], "motion": motion["passed"], "assembly": assembly["passed"], "self_tests": all(v[0] for v in N["self"].values())}, limits_mm3=dict(recorded_from=TOUCH, contact_from=HIT),
             rerun='cd D:/Projects/Danny/en-gunpla; source env/activate.sh; export PYTHONIOENCODING=utf-8; for k in self solids static single combo arms edge hunt steps legsteps risk report; do "$VIPLA_PY" docs/vipla/tools/lower-body/check_whole.py $k; done',
             zero_pose="Tư thế thẳng do mục static xét: mọi chỗ chồng trên 0,05 mm³ đều đã khai. Phép tự thử chỉ xét một tư thế đi bộ quen thuộc.",
             self_tests={k: dict(passed=v[0], seen=v[1]) for k, v in N["self"].items()}, solids=solids, static=static, motion=motion, assembly=assembly, printing_risk=risk, not_checked=NOT_CHECKED)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print(R["passed"])


NOT_CHECKED = [f"Thể tích {sum('volume_mm3' not in p for p in MAN.values())} loại mảnh thân trên: manifest không ghi nên không có số để so.", "Khe hẹp dưới 0,6 mm giữ resin (ví dụ khe ở sole_outsole trong thư): cách đo dùng bi 0,6 mm nên không thấy.", "Khi nhiều góc cùng đổi chỉ bốc ngẫu nhiên có đẩy ra biên, không chứng minh được là hết va chạm.",
               "Chỗ cho ngón tay và dụng cụ, lực bấm, độ bền, sai số in, co ngót, độ rơ.", "Ngàm uốn thật: chỉ so độ lấn đo được với độ uốn đã khai.", "Dây điện; ống đế kéo dài ra sau (chỉ có đoạn ống trong mẫu); đế trưng bày.", "Đường đi từ tư thế này sang tư thế khác: chỉ thử từng tư thế, không thử quãng ở giữa.",
               "Tải của servo.", "Độ dư khi nắp vai có độ rơ: chỉ thử nắp vai đúng góc 0,68 x shoulder_roll.", "Mảnh đã lắp có tự rơi ra không (phép 'hold' cũ chỉ có cho thân dưới bản 140 loại)."]


STEP = dict(self=step_self, solids=step_solids, static=step_static, single=step_single, combo=step_combo, arms=step_arms, edge=step_edge, hunt=step_hunt, steps=step_steps, legsteps=step_legsteps, risk=step_risk)

if __name__ == "__main__":
    cm.low()
    a = sys.argv[1:]
    if a[:1] == ["report"]:
        report()
    elif a and a[0] in STEP:
        STEP[a[0]](float(a[1]) if len(a) > 1 else 1e9)
    else:
        sys.exit(__doc__)

"""Kiểm độc lập thân dưới VPII (271 khối): khối kín, chồng lấn tĩnh, thành mỏng, và va chạm khi các khớp cử động.
Tự giải động học từ kinematics.json (công thức đóng, không dò nghiệm); không đọc kết quả của researcher.

    check_motion.py static|wall|kin|single|combo|legs|gaps|waist    chạy một bước (dừng giữa chừng thì chạy lại, làm tiếp phần còn thiếu)
    check_motion.py report                                     gộp thành check/motion.json

Góc trong file này theo limits_deg: fwd chân ra trước +, out bàn chân ra ngoài +, knee gập +, toe mũi chân lên +, roll theo chiều dương của trục.
Tên khối: L: chân trái, M: phần giữa, R: chân phải (ảnh gương x -> -x)."""
import collections
import hashlib
import inspect
import itertools
import json
import os
import pathlib
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import manifold3d as m3
import numpy as np
import psutil
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.stats import qmc

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "docs/vipla/tools/legs"))
from parts import low  # noqa: E402

LB = ROOT / "docs/vipla/armors/Tusker/vpii-modular/lower-body"
OUT = ROOT / "docs/vipla/armors/Tusker/lower-body/check"
OLD = ROOT / "env/cache/lower-body/before-140"                              # bộ 139 loại khối và kết quả kiểm cũ của nó, để so trước/sau
CHANGES = json.loads((LB / "changes.json").read_text(encoding="utf-8"))
CHANGED = CHANGES["changed"] + CHANGES["new"]
MAN = {p["name"]: p for p in json.loads((LB / "manifest.json").read_text(encoding="utf-8"))["parts"]}
K = json.loads((LB / "kinematics.json").read_text(encoding="utf-8"))
ORDER = json.loads((LB / "build-order.json").read_text(encoding="utf-8"))["order"]
J, RODS, LIM = K["joints"], K["rods"], {k: v["range"] for k, v in K["limits_deg"].items() if isinstance(v, dict)}
MID = set(K["sides"]["middle"])
BODY = {p: b for b, v in K["bodies"].items() for p in v["parts"]} | {"rear_plate_arm": "pelvis"}      # khối ảo: riêng tay lò xo của rear_plate
RIGID = {"flange": "thigh", "servo_knee": "thigh", "servo_ankle_upper": "shin", "servo_ankle_lower": "shin"}       # các khâu gắn cứng vào nhau
INST = [f"{s}:{n}" for n in MAN for s in (("M",) if n in MID else ("L", "R"))]
AX = ("fwd", "out", "knee", "toe", "roll")
RANGE = dict(fwd=LIM["hip_pitch"], out=LIM["hip_roll"], knee=LIM["knee"], toe=LIM["ankle_pitch"], roll=LIM["ankle_roll"])
TOUCH, HIT = 0.005, 0.05                                                    # mm³: ghi lại từ TOUCH, tính là va chạm từ HIT
MIRROR = np.diag([-1.0, 1, 1, 1])


# ---------------------------------------------------------------- khối
_S = {}


def mesh(f):
    """(lưới trimesh, khối manifold) của một tệp STL."""
    m = trimesh.load(f)
    m.merge_vertices()
    return m, m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


def solid(i):
    """(khối manifold, đỉnh bao lồi) của một khối ở tư thế thẳng."""
    if i not in _S:
        s, n = i.split(":")
        if s == "R":
            a, h = solid("L:" + n)
            _S[i] = a.mirror((1, 0, 0)), h * [-1, 1, 1]
        else:
            if n == "rear_plate_arm":                                          # hộp bao vùng sơn rear_plate_arm (số 2 trong STL)
                m = trimesh.load(LB / "stl/rear_plate.stl")
                p = m.triangles[m.face_attributes["stl"] == list(MAN["rear_plate"]["paint"]).index(n)].reshape(-1, 3)
                a = solid("M:rear_plate")[0] ^ m3.Manifold.cube((p.max(0) - p.min(0)).tolist()).translate(p.min(0).tolist())
            else:
                a = mesh(LB / "stl" / f"{n}.stl")[1]
            _S[i] = a, np.asarray(a.hull().to_mesh().vert_properties, float)[:, :3]
    return _S[i]


def tag(i):
    """Khâu cứng chứa khối, kèm bên: L:shin, R:thigh, M:pelvis."""
    s, n = i.split(":")
    b = RIGID.get(BODY[n], BODY[n])
    return "M:pelvis" if b == "pelvis" else f"{s}:{b}"


_g = np.arange(40) + 0.5                                                    # 40 hướng rải đều nửa cầu + 3 trục: lọc cặp chắc chắn rời nhau
DIRS = np.vstack([np.eye(3), np.c_[np.sqrt(1 - (_g / 40) ** 2) * np.cos(2.39996 * _g), np.sqrt(1 - (_g / 40) ** 2) * np.sin(2.39996 * _g), _g / 40]])


def near(names, T, want, pad=0.0):
    """Các cặp khối có thể chạm (bao lồi không tách được theo hướng nào), lọc bằng want(tag a, tag b)."""
    P = [solid(i)[1] @ T[tag(i)][:3, :3].T @ DIRS.T + DIRS @ T[tag(i)][:3, 3] for i in names]
    lo, hi = np.array([p.min(0) for p in P]), np.array([p.max(0) for p in P])
    ok = ~((lo[:, None] > hi[None] + pad) | (lo[None] > hi[:, None] + pad)).any(-1)
    return [(names[a], names[b]) for a, b in zip(*np.nonzero(np.triu(ok, 1))) if want(tag(names[a]), tag(names[b]))]


_V = {}


def overlap(a, b, T, gap=None):
    """Thể tích giao, hoặc khe nhỏ nhất (tìm tới gap mm). Chỉ phụ thuộc vị trí tương đối nên nhớ lại được."""
    X = np.linalg.inv(T[tag(a)]) @ T[tag(b)]
    k = a, b, gap, tuple(np.round(X[:3].ravel(), 7))
    if k not in _V:
        B = solid(b)[0].transform(X[:3].tolist())
        _V[k] = float(solid(a)[0].min_gap(B, gap)) if gap else float((solid(a)[0] ^ B).volume())
    return _V[k]


# ---------------------------------------------------------------- động học
def rot(j, deg):
    """Quay quanh trục khớp j, quy tắc bàn tay phải."""
    u, c, t = np.array(J[j]["axis"], float), np.array(J[j]["point"], float), np.radians(deg)
    u /= np.linalg.norm(u)
    X = np.eye(4)
    U = np.cross(np.eye(3), u)
    X[:3, :3] = np.eye(3) + np.sin(t) * U + (1 - np.cos(t)) * U @ U
    X[:3, 3] = c - X[:3, :3] @ c
    return X


def on(X, p):
    return X[:3, :3] @ np.asarray(p, float) + X[:3, 3]


def turn(a, b, p, q, about=None):
    """Ma trận đưa đoạn a–b tới p–q; about: quay quanh trục này (thanh phẳng), nếu không thì quay ngắn nhất."""
    a, b, p, q = (np.asarray(x, float) for x in (a, b, p, q))
    u, v = b - a, q - p
    if about is not None:
        k = np.array(J[about]["axis"], float) / np.linalg.norm(J[about]["axis"])
        u, v = u - k * (u @ k), v - k * (v @ k)
        t = np.arctan2(k @ np.cross(u, v), u @ v)
    else:
        w = np.cross(u, v)
        t = np.arctan2(np.linalg.norm(w), u @ v)
        k = w / np.linalg.norm(w) if np.linalg.norm(w) > 1e-12 else np.array([0, 0, 1.0])
    U, X = np.cross(np.eye(3), k), np.eye(4)
    X[:3, :3] = np.eye(3) + np.sin(t) * U + (1 - np.cos(t)) * U @ U
    X[:3, 3] = p - X[:3, :3] @ a
    return X


def crank(shaft, a, b, q):
    """Góc tay quay (độ) để chốt a trên tay quay cách điểm q đúng bằng a–b. |R(t)a - q|² = L² là A cos t + B sin t = C: giải thẳng, giữ nhánh có t = 0 ở tư thế thẳng."""
    c, u = np.array(J[shaft]["point"], float), np.array(J[shaft]["axis"], float)
    u /= np.linalg.norm(u)
    a, b = np.array(a, float), np.array(b, float)
    r = a - c - u * ((a - c) @ u)
    h, L2 = c + u * ((a - c) @ u), (a - b) @ (a - b)

    def both(q):
        w = q - h
        A, B, C = r @ w, np.cross(u, r) @ w, (r @ r + w @ w - L2) / 2
        n = np.hypot(A, B)
        if abs(C) > n:
            return None
        f, d = np.arctan2(B, A), np.arccos(C / n)
        return [np.degrees(np.arctan2(np.sin(x), np.cos(x))) for x in (f - d, f + d)]
    s = both(q)
    return None if s is None else s[int(np.argmin(np.abs(both(b))))]


def leg(q):
    """Ma trận mọi khâu chân trái và góc servo ở tư thế q; ném ValueError nếu cơ cấu không với tới."""
    q = dict(dict.fromkeys(AX, 0.0), **q)
    T, S = {"pelvis": np.eye(4)}, {}
    T["yoke"] = rot("hip_roll", q["out"])
    T["thigh"] = T["yoke"] @ rot("hip_pitch", -q["fwd"])
    up = rot("knee_upper", q["knee"] / 2)
    T["knee_block"] = T["thigh"] @ up
    T["shin"] = T["knee_block"] @ rot("knee_lower", q["knee"] / 2)
    cr = rot("ankle_pitch", -q["toe"])
    ft = cr @ rot("ankle_roll", q["roll"])
    T["ankle_cross"], T["foot"] = T["shin"] @ cr, T["shin"] @ ft

    def drive(key, shaft, base, horn, rod, a, b, moved, planar):
        t = crank(shaft, a, b, on(moved, b))
        if t is None:
            raise ValueError(f"{key} không với tới")
        S[key], H = t, rot(shaft, t)
        T[horn], T[rod] = base @ H, base @ turn(a, b, on(H, a), on(moved, b), shaft if planar else None)
    r = RODS
    drive("roll", "roll_servo_shaft", T["pelvis"], "roll_horn", "roll_link", r["roll_link"]["on_horn"], r["roll_link"]["on_yoke"], T["yoke"], True)
    drive("pitch", "pitch_servo_shaft", T["yoke"], "pitch_horn", "pitch_link", r["pitch_link"]["on_horn"], r["pitch_link"]["on_flange"], rot("hip_pitch", -q["fwd"]), True)
    drive("knee", "knee_servo_shaft", T["thigh"], "horn_knee", "rod_knee", r["knee_link"]["on_horn"], r["knee_link"]["on_block"], up, True)
    for w in ("upper", "lower"):
        drive("ankle_" + w, f"ankle_servo_{w}_shaft", T["shin"], "horn_ankle_" + w, "rod_ankle_" + w, r["ankle_rod_" + w]["ball_on_horn"], r["ankle_rod_" + w]["ball_on_foot"], ft, False)
    z = K["sliders"]["front_slide"]                                          # tấm trượt: dây dài không đổi, chốt trên tấm chỉ chạy dọc direction
    a, b, d = (np.array(z[k], float) for k in ("pin_on_block", "pin_on_slider", "direction"))
    d, p = d / np.linalg.norm(d), on(up, a)
    e, L2 = b - p, (a - b) @ (a - b)
    k = (e @ d) ** 2 - e @ e + L2
    if k < 0:
        raise ValueError("tấm trượt không với tới")
    s = -(e @ d) + np.sign((b - a) @ d) * k ** 0.5
    S["slide_mm"], X = s, np.eye(4)
    X[:3, 3] = s * d
    T["front_slide"], T["slide_wire"] = T["thigh"] @ X, T["thigh"] @ turn(a, b, p, b + s * d, "knee_upper")
    return T, S


def world(ql, qr=None):
    """Ma trận theo tag cho chân trái, xương chậu và (nếu có qr) chân phải."""
    A = leg(ql)[0]
    T = {("M:" if b == "pelvis" else "L:") + b: X for b, X in A.items()}
    if qr is not None:
        T |= {"R:" + b: MIRROR @ X @ MIRROR for b, X in leg(qr)[0].items() if b != "pelvis"}
    return T


_H = {}


def far(q):
    """(x lớn nhất của cả chân trái, điểm y z ở đó): mặt giữa là x = 0. Chỗ xa nhất của khối luôn là một đỉnh bao lồi nên số này đúng tuyệt đối."""
    if not _H:
        for i in INST:
            if i[0] == "L" and BODY[i[2:]] != "pelvis":
                _H.setdefault(tag(i), []).append(solid(i)[1])
        for t, h in _H.items():
            _H[t] = np.asarray(m3.Manifold.hull_points(np.vstack(h)).to_mesh().vert_properties, float)[:, :3]
    T, best = world(q), (-1e9, None)
    for t, h in _H.items():
        x = h @ T[t][0, :3] + T[t][0, 3]
        i = int(x.argmax())
        if x[i] > best[0]:
            best = float(x[i]), on(T[t], h[i])[1:].tolist()
    return best


# ---------------------------------------------------------------- quy tắc hai chân
RULE = K["own_side_smallest_roll"]


def rule(q):
    """Góc out nhỏ nhất của một chân theo gối, hông và cổ chân của chính nó: nội suy tuyến tính giữa bốn mục quanh tư thế; gối âm lấy hàng 0."""
    R = RULE["any_ankle" if q.get("toe") or q.get("roll") else "ankles_at_0"]
    ks = sorted(map(int, R["smallest_roll"]))
    return float(np.interp(q["knee"], ks, [np.interp(q["fwd"], R["hip_pitch"], R["smallest_roll"][str(k)]) for k in ks]))


def at_rule(q, more=0.0):
    return {**q, "out": rule(q) + more}


# ---------------------------------------------------------------- cặp được phép lồng nhau
NO = float("inf")
PRESS = (0.5, 0.08)                                                         # gân ép: đo được tới 0,35 mm³, dày trung bình 0,05 mm; quá mức này là khối bị lún, không phải ép


def reasons():
    """{cặp tên khối: (lý do, mm³ tối đa, bề dày trung bình tối đa mm)}. Ngàm không có ở đây: khi đã lắp, ngàm nằm trong hốc và không được lồng vào khối nào."""
    R = {}
    for o in ORDER:
        for p in o.get("press_fit") or []:
            R[frozenset(p)] = "ép (press_fit)", *PRESS
    for a, b in itertools.permutations(MAN, 2):                                # chỉ manifest ghi là ép, build-order.json không ghi
        if re.search(rf"press[^;]*\b(in|into) {b}\b", MAN[a]["what"]):
            R.setdefault(frozenset((a, b)), ("ép, chỉ manifest ghi", *PRESS))
    for w, n in itertools.product(("pitch_out", "pitch_in", "roll_rear", "roll_front"), ("pitch_shaft", "roll_shaft")):
        if n[:4] == w[:4]:
            R[frozenset(("bearing_" + w, n))] = "trục 4 trong lỗ vòng bi 4: hai mặt trùng nhau, khi quay lưới 48 cạnh chồng sâu tối đa 0,004 mm", 0.06, 0.01
    for r in ("pitch", "roll"):
        for n in ("arm", "crank"):
            R[frozenset((r + "_link", f"{r}_{n}_pin"))] = "chốt trong lỗ thanh kéo cùng đường kính: chỉ là sai số lưới đa giác", HIT, 0.01
        R[frozenset((r + "_servo", r + "_horn"))] = SHAFT
    R[frozenset(("waist_servo", "waist_horn"))] = SHAFT
    R[frozenset(("stand_tube", "stand_plug"))] = "hai khối dùng thay nhau, không lắp cùng lúc", NO, NO
    return R


SHAFT = "hai khối mua vẽ chồng 0,1 mm dọc trục: mặt tay quay lún vào vai tròn bán kính 3,6 của servo; khoảng cách thật là ?", 4.2, 0.11
WHY = reasons()


def why(a, b):
    (s, m), (t, n) = a.split(":"), b.split(":")
    return None if {s, t} == {"L", "R"} else WHY.get(frozenset((m, n)), (None,))[0]


def fault(v, a, b, thick=0.0):
    """Phần giao v mm³ (dày trung bình thick) là lỗi: không có lý do, hoặc có lý do nhưng lớn hơn mức của lý do đó."""
    if v <= HIT:
        return False
    if not why(a, b):
        return True
    _, vol, th = WHY[frozenset((a[2:], b[2:]))]
    return v > vol or thick > th


# ---------------------------------------------------------------- việc cho từng tiến trình
CONTROL = "CONTROL_2_deg_under_the_rule"                                    # nhóm cố ý phá quy tắc: phải chạm, không tính vào passed
LEFT = [i for i in INST if i[0] == "L" or BODY[i[2:]] == "pelvis"]          # chân trái + toàn bộ xương chậu (cả giáp hai bên)
LEGS = [i for i in INST if BODY[i[2:]] != "pelvis"]


def depth(s, p, n, inside=0.005):
    """Tia từ trong mặt 0,005 mm bắn vào khối: (chiều dày tại từng điểm, hai mặt có gần song song không)."""
    d, flat = np.full(len(p), np.nan), np.zeros(len(p), bool)
    for i, (o, e) in enumerate(zip(p - n * inside, p - n * 60)):
        h = s.ray_cast(o.tolist(), e.tolist())
        if h:
            d[i] = np.linalg.norm(np.asarray(h[0].position) - o) + inside
            flat[i] = abs(np.asarray(h[0].normal) @ n[i]) > 0.94              # < 20 độ: thành thật, không phải mép vát
    return d, flat


def thin(m, s, rays):
    """Các chỗ mỏng dưới 0,5 mm giữa hai mặt gần song song. Trả về (d, flat, p, n, [chỉ số điểm của từng chỗ], mm² mỗi tia, cây điểm dày)."""
    p, f = trimesh.sample.sample_surface(m, rays, seed=1)
    n = m.face_normals[f]
    d, flat = depth(s, p, n)
    w = np.nonzero((d < 0.5) & flat)[0]
    C = []
    if len(w) > 1:                                                          # gom điểm mỏng thành từng chỗ, cách nhau quá 1,5 mm là chỗ khác
        e = cKDTree(p[w]).query_pairs(1.5, output_type="ndarray")
        g = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(w),) * 2), directed=False)[1]
        C = [w[g == c] for c in range(g.max() + 1)]
    return d, flat, p, n, C, m.area / len(p), cKDTree(p[~(d < 0.5)])


def place(d, p, q, each, thick):
    """Tóm tắt một chỗ mỏng (q: chỉ số điểm)."""
    return dict(area_mm2=round(float(len(q) * each), 2), median=round(float(np.median(d[q])), 3), min=round(float(d[q].min()), 3), reach_mm=round(float(np.percentile(thick.query(p[q])[0], 95)), 2), at=np.round(p[q].mean(0), 1).tolist(), size=np.round(np.ptp(p[q], axis=0), 1).tolist())


def same_spot(s, p, n):
    """Chiều dày của khối s tại đúng các điểm p; nan nếu s không còn (hoặc chưa có) mặt ở đó, sai lệch cho phép 0,02 mm."""
    d = np.full(len(p), np.nan)
    for i, (o, e) in enumerate(zip(p + n * 0.05, p - n * 60)):
        h = s.ray_cast(o.tolist(), e.tolist())
        x = [float(np.linalg.norm(np.asarray(y.position) - o)) for y in h[:2]]
        if len(x) == 2 and abs(x[0] - 0.05) < 0.02:
            d[i] = x[1] - x[0]
    return d


ARM = "M:rear_plate_arm"
FOCUS = {ARM, "L:thigh_spear", "L:roll_cover", "M:stand_plug"}


def hits(names, T, want, least=TOUCH):
    h = [(round(v, 6 if least < TOUCH else 3), a, b) for a, b in near(names, T, want) if (v := overlap(a, b, T)) > least]
    return sorted(h, reverse=True)


def do(job):
    kind, x = job
    if kind == "part":
        m = trimesh.load(LB / "stl" / f"{x}.stl")
        m.merge_vertices()
        s = solid(("M:" if x in MID else "L:") + x)[0]
        return dict(watertight=bool(m.is_watertight), winding=bool(m.is_winding_consistent), shells=int(m.body_count), bodies=len(s.decompose()), volume=round(float(m.volume), 2), manifold=s.status() == m3.Error.NoError)
    if kind == "static":
        T = collections.defaultdict(lambda: np.eye(4))
        return [(round(v, 3), a, b, round(2 * v / (solid(a)[0] ^ solid(b)[0]).surface_area(), 3)) for a, b in x if (v := overlap(a, b, T)) > TOUCH]
    if kind == "wall":                                                      # bắn tia từ mặt vào trong, 12000 điểm rải theo diện tích
        d, flat, p, n, C, each, thick = thin(*mesh(LB / "stl" / f"{x}.stl"), 12000)
        return dict(p1=round(float(np.nanpercentile(d, 1)), 3), below_05_pct=round(float(np.nanmean(d < 0.5) * 100), 2), thin_walls=sorted((place(d, p, q, each, thick) for q in C), key=lambda c: -c["area_mm2"])[:4], rays_missed=int(np.isnan(d).sum()))
    if kind == "before_after":                                              # khối đã đổi: 20 tia mỗi mm², đo cả bản cũ, rồi soi từng chỗ mỏng ở đúng điểm đó trong bản kia
        A, r = {}, {}
        for w, folder in (("before", OLD / "model-139/stl"), ("after", LB / "stl")):
            if (folder / f"{x}.stl").exists():
                m, s = mesh(folder / f"{x}.stl")
                A[w] = s, thin(m, s, max(12000, int(20 * m.area)))
                d, flat, _, _, C, each, _ = A[w][1]
                r[w] = dict(volume_mm3=round(float(m.volume), 2), p1=round(float(np.nanpercentile(d, 1)), 3), thin_05_mm2=round(float(((d < 0.5) & flat).sum() * each), 2), thin_03_mm2=round(float(((d < 0.3) & flat).sum() * each), 2), under_03_with_edges_mm2=round(float((d < 0.3).sum() * each), 2), places=len(C))
        for w, o, out in (("before", "after", "old_places"), ("after", "before", "places_now")):
            if w in A:
                d, _, p, n, C, each, thick = A[w][1]
                L = []
                for q in C:
                    if len(q) > 2:                                              # 1–2 tia (dưới 0,15 mm²) thì bỏ qua
                        c = place(d, p, q, each, thick)
                        if o in A:
                            z = same_spot(A[o][0], p[q], n[q])
                            c["thin_there_in_other_mm2"] = round(float((z < 0.5).sum() * each), 2)
                            c["median_there_in_other"] = None if np.isnan(z).all() else round(float(np.nanmedian(z)), 3)
                            c["surface_kept_pct"] = round(float((~np.isnan(z)).mean() * 100))
                        L.append(c)
                r[out] = sorted(L, key=lambda c: -c["area_mm2"])
        return r
    if kind == "leg":                                                       # một chân + xương chậu
        return hits(LEFT, world(x), lambda a, b: a != b)
    if kind == "touch":                                                     # góc đầu tiên hai mặt chạm nhau (giao > 1e-5 mm³), chia đôi từ giới hạn tới quá 6 độ
        a, s = x
        lim = RANGE[a][(s + 1) // 2]
        see = lambda v: [h for h in hits(LEFT, world({a: v}), lambda a, b: a != b, 1e-5) if not why(h[1], h[2])]
        lo, hi, H = lim, lim + 6.0 * s, see(lim + 6.0 * s)
        if not H or see(lim):
            return dict(limit=lim, first_touch=lim if H else None, pairs=H[:3])
        while abs(hi - lo) > 0.05:
            m = (lo + hi) / 2
            h = see(m)
            lo, hi, H = (lo, m, h) if h else (m, hi, H)
        return dict(limit=lim, first_touch=round(hi, 1), margin_deg=round(abs(hi - lim), 1), pairs=[dict(a=p, b=q, gap_at_limit_mm=round(overlap(p, q, world({a: lim}), 5.0), 3)) for _, p, q in H[:3]])
    if kind == "legs":                                                      # chỉ chân trái với chân phải; hai chân ở hẳn hai bên thì khe >= tổng khoảng cách tới mặt giữa
        T, mid = world(*x), [-far(q)[0] for q in x]
        gap = None
        if sum(mid) < 3 or min(mid) < 0:
            g = [(overlap(a, b, T, 3.0), a, b) for a, b in near(LEGS, T, lambda a, b: a[0] != b[0], 3.0)]
            v = min(g, default=(3.0,))
            gap = [round(v[0], 3), *v[1:]] if v[0] < 3 else None
        return dict(hits=hits(LEGS, T, lambda a, b: a[0] != b[0]), mid=[round(v, 3) for v in mid], gap=gap)
    if kind == "plane":                                                     # một chân đúng trên quy tắc, gối cố định, lưới dày hông và cổ chân, rồi dò quanh chỗ sát mặt giữa nhất
        r, rng = {}, np.random.default_rng(5)
        F = np.arange(RANGE["fwd"][0], RANGE["fwd"][1] + 0.1, 2.5)
        for t, ank in (("any_ankle", [(a, b) for a in np.linspace(*RANGE["toe"], 5) for b in np.linspace(*RANGE["roll"], 5) if a or b]), ("ankles_at_0", [(0.0, 0.0)])):
            see = lambda q: (-far(at_rule(q))[0], at_rule(q))
            L = sorted((see(dict(fwd=float(f), knee=x, toe=float(a), roll=float(b))) for f in F for a, b in ank), key=lambda v: v[0])
            n, best = len(L), L[:4]
            for step in (1.0, 0.4, 0.15):
                new = []
                for _, q in best:
                    for u in rng.uniform(-step, step, (25, 4)):
                        z = {a: float(np.clip(q[a] + h * v, *RANGE[a])) for a, h, v in zip(("fwd", "knee", "toe", "roll"), (2.5, 2.5, 9, 4.5), u)}
                        new.append(see(z if t == "any_ankle" else {**z, "toe": 0.0, "roll": 0.0}))
                n += len(new)
                best = sorted(best + new, key=lambda v: v[0])[:4]
            r[t] = dict(poses=n, grid_mm=round(L[0][0], 3), min_mm=round(best[0][0], 3), at=best[0][1])
        return r
    if kind == "around":                                                    # khe từ vài khối tới mọi khâu khác, tìm tới 2 mm; bốn khối nhỏ trong FOCUS tới 5 mm
        parts, q = x
        T = world(q)
        g = sorted(set(LEFT) | set(parts))
        L = [(round(overlap(a, b, T, r), 3), r, a, b) for a, b in near(g, T, lambda a, b: a != b, 5.0) if a in parts or b in parts for r in (5.0 if FOCUS & {a, b} else 2.0,)]
        return sorted((v, a, b) for v, r, a, b in L if v < r)
    if kind == "beside":                                                    # khối trong cùng khâu, tư thế thẳng: khe tới 1 mm, và phần giao
        T = collections.defaultdict(lambda: np.eye(4))
        return sorted((round(overlap(a, b, T, 1.0), 3), round(overlap(a, b, T), 3), a, b) for a, b in near(sorted(set(LEFT) | {x}), T, lambda a, b: True, 1.0) if x in (a, b) and not (x == ARM and "M:rear_plate" in (a, b)))
    if kind == "gaps":                                                      # khe nhỏ nhất tới 3 mm giữa giáp gối, ống chân, cổ chân, bàn chân và mọi khâu khác của chân
        T = world(x)
        g = [i for i in LEFT if tag(i) in ("L:thigh", "L:knee_block", "L:shin", "L:ankle_cross", "L:foot", "L:front_slide")]
        ar = lambda i: MAN[i[2:]]["kind"] == "shell" and tag(i) not in ("L:thigh", "L:front_slide")
        return sorted((round(overlap(a, b, T, 3.0), 3), a, b) for a, b in near(g, T, lambda a, b: a != b, 3.0) if ar(a) or ar(b))[:25]


def setup():
    psutil.Process().cpu_affinity(list(range(psutil.cpu_count()))[-12:-4])  # manifold3d tự mở nhiều luồng: giữ cả hai tiến trình trong 8 luồng CPU
    low()


def cache():
    h = hashlib.sha256()
    for f in sorted((LB / "stl").glob("*.stl")) + [LB / "kinematics.json", LB / "build-order.json", LB / "manifest.json"]:
        h.update(f.name.encode() + f.read_bytes())
    for f in (mesh, solid, tag, near, overlap, rot, turn, crank, leg, world, far, rule, at_rule, reasons, depth, thin, place, same_spot, hits, do):      # đổi cách đo thì phải đo lại
        h.update(inspect.getsource(f).encode())
    d = ROOT / "env/cache/lower-body/check-motion" / h.hexdigest()[:12]
    d.mkdir(parents=True, exist_ok=True)
    return d


def run(step, jobs):
    """Chạy các việc {khóa: việc}, mỗi kết quả một dòng trong <step>.jsonl; việc đã có thì bỏ qua."""
    f = cache() / f"{step}.jsonl"
    R = dict(json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()) if f.exists() else {}
    todo = {k: j for k, j in jobs.items() if k not in R}
    if todo:
        with ProcessPoolExecutor(2, initializer=setup) as ex, f.open("a", encoding="utf-8") as o:
            F = {ex.submit(do, j): k for k, j in todo.items()}
            for x in as_completed(F):
                R[F[x]] = x.result()
                o.write(json.dumps([F[x], R[F[x]]], ensure_ascii=False) + "\n")
                o.flush()
    print(step, len(jobs), "việc, vừa chạy", len(todo), flush=True)
    return {k: R[k] for k in jobs}


def key(*q):
    return " | ".join(" ".join(f"{a}{x[a]:+.4g}" for a in AX if x.get(a)) or "thẳng" for x in q)


# ---------------------------------------------------------------- các bước
def step_static():
    T = collections.defaultdict(lambda: np.eye(4))
    P = near(INST, T, lambda a, b: True)
    R = run("static", {str(i): ("static", P[i::60]) for i in range(60)})
    return len(P), sorted((tuple(h) for r in R.values() for h in r), reverse=True)


def step_part():
    return run("part", {n: ("part", n) for n in MAN})


PRINTED = [n for n in MAN if "resin" in MAN[n]["what"]]


def step_wall():
    return run("wall", {n: ("wall", n) for n in PRINTED})


def step_before_after():
    """Chỗ mỏng của các khối đã đổi, trước và sau (link_dowel là chốt thép nên bỏ qua)."""
    return run("before_after", {n: ("before_after", n) for n in CHANGED if n in PRINTED})


def axis_of(n):
    """Tâm và trục của một chốt tròn, đo từ STL: tâm khối, và trục quán tính khác hai trục kia."""
    m = trimesh.load(LB / "stl" / f"{n}.stl")
    m.merge_vertices()
    w, V = np.linalg.eigh(m.moment_inertia)
    i = 0 if w[1] - w[0] > w[2] - w[1] else 2
    return np.asarray(m.center_mass), V[:, i]


def ball_of(n, c):
    """Tâm bi 3 mm gần điểm c, đo từ STL (khớp mặt cầu qua các đỉnh cách c 1,5 mm)."""
    v = solid("L:" + n)[0].to_mesh().vert_properties[:, :3].astype(float)
    v = v[np.abs(np.linalg.norm(v - c, axis=1) - 1.5) < 0.1]
    x = np.linalg.lstsq(np.c_[2 * v, np.ones(len(v))], (v ** 2).sum(1), rcond=None)[0]
    return x[:3], len(v)


def step_kin():
    r = dict(axes={}, points={}, signs={}, wrong_signs=[], tables={}, reach={})
    for j, n in dict(hip_roll="roll_shaft", hip_pitch="pitch_shaft", knee_upper="knee_pin_upper", knee_lower="knee_pin_lower", ankle_pitch="ankle_pin_pitch", ankle_roll="ankle_pin_roll", roll_servo_shaft="roll_horn", pitch_servo_shaft="pitch_horn", waist_yaw="waist_horn").items():
        c, u = axis_of(n)
        k = np.array(J[j]["axis"], float) / np.linalg.norm(J[j]["axis"])
        r["axes"][j] = dict(part=n, off_mm=round(float(np.linalg.norm(np.cross(c - J[j]["point"], k))), 3), tilt_deg=round(float(np.degrees(np.arcsin(min(1, np.linalg.norm(np.cross(u, k)))))), 3))
    for rod, end, n, j in (("knee_link", "on_horn", "link_pin", "knee_servo_shaft"), ("knee_link", "on_block", "link_dowel", "knee_upper"), ("pitch_link", "on_horn", "pitch_crank_pin", "hip_pitch"), ("pitch_link", "on_flange", "pitch_arm_pin", "hip_pitch"), ("roll_link", "on_horn", "roll_crank_pin", "hip_roll"), ("roll_link", "on_yoke", "roll_arm_pin", "hip_roll")):
        c, u = axis_of(n)
        k = np.array(J[j]["axis"], float) / np.linalg.norm(J[j]["axis"])
        r["points"][f"{rod}.{end}"] = dict(part=n, off_mm=round(float(np.linalg.norm(np.cross(c - RODS[rod][end], k))), 3))
    for w, s in (("upper", "up"), ("lower", "lo")):
        for end, n in (("ball_on_horn", "ankle_ball_pin_" + w), ("ball_on_foot", "ball_stud_" + s)):
            c, k = ball_of(n, RODS["ankle_rod_" + w][end])
            r["points"][f"ankle_rod_{w}.{end}"] = dict(part=n, off_mm=round(float(np.linalg.norm(c - RODS["ankle_rod_" + w][end])), 3), vertices=k)
    r["lengths"] = {n: dict(stated=x["length"], measured=round(float(np.linalg.norm(np.subtract(*[x[k] for k in x if k.startswith(("on_", "ball_on"))]))), 3)) for n, x in RODS.items()}
    z = K["sliders"]["front_slide"]
    r["lengths"]["slide_wire"] = dict(stated=z["wire_length"], measured=round(float(np.linalg.norm(np.subtract(z["pin_on_block"], z["pin_on_slider"]))), 3))
    heel, toe, ank = solid("L:sole_outsole")[1], solid("L:toe_cap")[1].mean(0), np.array(J["ankle_pitch"]["point"])
    for a, v, p, i, g, what in (("fwd", 30, ank, 1, 1, "cổ chân ra trước (+y)"), ("out", 15, ank, 0, -1, "cổ chân ra ngoài (-x)"), ("knee", 60, ank, 1, -1, "cổ chân ra sau (-y)"), ("toe", 15, toe, 2, 1, "mũi chân lên (+z)"), ("roll", 8, heel.mean(0), 0, -1, "đế ra ngoài (-x)")):
        X = leg({a: v})[0]["foot" if a in ("toe", "roll") else "shin"]
        r["signs"][f"{a}{v:+d}"] = f"{what}: {on(X, p)[i] - p[i]:+.1f} mm"
        if g * (on(X, p)[i] - p[i]) <= 0:
            r["wrong_signs"].append(f"{a}{v:+d}")
    for t, a, s in (("pitch_forward_to_servo", "fwd", "pitch"), ("roll_outward_to_servo", "out", "roll")):
        T = [(x, y, leg({a: x})[1][s]) for x, y in K["servo_table"][t]]
        g = np.sign(sum(y * m for _, y, m in T))
        r["tables"][t] = dict(rows=[(x, y, round(g * m, 2)) for x, y, m in T], sign=int(g), worst_deg=round(max(abs(y - g * m) for _, y, m in T), 3))
    B = np.arange(-15, 62.6, 0.25)                                             # khối gối: bảng ghi theo góc tay quay, nên nội suy ngược lời giải của mình
    H = np.array([leg({"knee": 2 * b})[1]["knee"] for b in B])
    rows = [(float(h), b) for h, b in K["knee_drive"]["horn_deg_to_block_deg"].items() if -100 < float(h) <= 40]
    g = np.sign(H[-1])
    mine = [float(np.interp(-h, g * H, B)) for h, _ in rows]
    r["tables"]["knee_horn_to_block"] = dict(rows=[(h, b, round(-m, 2)) for (h, b), m in zip(rows, mine)], monotonic=bool((np.diff(g * H) > 0).all()), worst_deg=round(max(abs(b + m) for (_, b), m in zip(rows, mine)), 3))
    ends = {k: leg(q)[1] for k, q in {**{f"{a}{v:+g}": {a: v} for a in AX for v in RANGE[a]}, **{f"toe{t:+g} roll{o:+g}": dict(toe=t, roll=o) for t in RANGE["toe"] for o in RANGE["roll"]}}.items()}
    r["reach"] = {k: {a: round(float(x), 2) for a, x in s.items() if abs(x) > 0.01} for k, s in ends.items()}
    err = 0.0                                                                  # sai số khép kín của mọi thanh trên 256 tư thế
    for q in sample(256, 7):
        T, _ = leg(q)
        for rod, x in RODS.items():
            h, b = [k for k in x if k.startswith(("on_", "ball_on"))]
            R = T[x["body"]]
            horn = {"knee_link": "horn_knee", "pitch_link": "pitch_horn", "roll_link": "roll_horn", "ankle_rod_upper": "horn_ankle_upper", "ankle_rod_lower": "horn_ankle_lower"}[rod]
            far = {"knee_link": "knee_block", "pitch_link": "thigh", "roll_link": "yoke"}.get(rod, "foot")
            err = max(err, np.linalg.norm(on(R, x[h]) - on(T[horn], x[h])), np.linalg.norm(on(R, x[b]) - on(T[far], x[b])))
        err = max(err, np.linalg.norm(on(T["slide_wire"], z["pin_on_block"]) - on(T["knee_block"], z["pin_on_block"])), np.linalg.norm(on(T["slide_wire"], z["pin_on_slider"]) - on(T["front_slide"], z["pin_on_slider"])))
    r["closure_error_mm"] = round(float(err), 5)
    r["faults"] = [f"dấu {x}" for x in r["wrong_signs"]] + [f"trục {j}" for j, x in r["axes"].items() if x["off_mm"] > 0.06 or x["tilt_deg"] > 0.05] + [f"điểm {j}" for j, x in r["points"].items() if x["off_mm"] > 0.06] + [f"dài {j}" for j, x in r["lengths"].items() if abs(x["stated"] - x["measured"]) > 0.01] + [f"bảng {j}" for j, x in r["tables"].items() if x["worst_deg"] > 0.05] + (["khép kín"] if err > 0.001 else [])
    return r


def step_waist():
    """Tay quay servo eo quay trong tầm waist_yaw (bước 5 độ) với mọi khối còn lại; chưa có bụng nên chỉ kiểm được riêng tay quay."""
    a, o = solid("M:waist_horn")[0], []
    for d in np.arange(LIM["waist_yaw"][0], LIM["waist_yaw"][1] + 1, 5):
        g = a.transform(rot("waist_yaw", float(d))[:3].tolist())
        o += [(round(v, 3), int(d), b) for b in INST if b != "M:waist_horn" and (v := float((g ^ solid(b)[0]).volume())) > TOUCH]
    return dict(range=LIM["waist_yaw"], overlaps=sorted(o, reverse=True)[:5], contacts=[x for x in o if fault(x[0], "M:waist_horn", x[2])])


def sample(n, seed, **part):
    """n tư thế rải đều (dãy Sobol) trong mọi giới hạn của một chân; part: thu hẹp tầm của vài khớp."""
    lo, hi = np.array([part.get(a, RANGE[a]) for a in AX], float).T
    return [dict(zip(AX, map(float, x))) for x in qmc.scale(qmc.Sobol(5, seed=seed).random(n), lo, hi).round(2)]


def bad(h):
    """Các va chạm không có lý do trong một danh sách giao."""
    return [x for x in h if fault(*x)]


def step_single():
    """Từng khớp một, các khớp khác ở 0: bước 0,5 độ tới quá giới hạn 6 độ; và góc chạm đầu tiên ở mỗi đầu tầm."""
    Q = {key({a: v}): {a: float(v)} for a in AX for v in np.arange(RANGE[a][0] - 6, RANGE[a][1] + 6.01, 0.5)}
    R = run("single", {k: ("leg", q) for k, q in Q.items()})
    F = run("touch", {f"{a}{'+' if s > 0 else '-'}": ("touch", (a, s)) for a in AX for s in (-1, 1)})
    for f in F:
        a, s = f[:-1], 1 if f[-1] == "+" else -1
        F[f]["overlap_2deg_beyond"] = bad(R[key({a: RANGE[a][(s + 1) // 2] + 2.0 * s})])
    inside = {k: b for k, q in Q.items() if all(RANGE[a][0] <= x <= RANGE[a][1] for a, x in q.items()) and (b := bad(R[k]))}
    return dict(poses=len(R), poses_inside_limits=sum(all(RANGE[a][0] <= x <= RANGE[a][1] for a, x in q.items()) for q in Q.values()), first_contact=F, contacts_inside_limits=inside), R


def step_combo():
    """Một chân với chính nó và xương chậu: 512 tư thế rải đều trong giới hạn, 32 góc của miền giới hạn, 256 tư thế ở chỗ sát nhất."""
    Q = sample(512, 1) + [dict(zip(AX, map(float, c))) for c in itertools.product(*(RANGE[a] for a in AX))]
    Q += sample(256, 8, out=(-5, -4), knee=(80, 90))                         # dày thêm ở hai chỗ sát nhất: hông vào trong hết và gối gập hết
    Q = {key(q): q for q in Q}
    return Q, run("combo", {k: ("leg", q) for k, q in Q.items()})


CORNER = [dict(toe=float(t), roll=float(o)) for t in (-18, 0, 18) for o in (-9, 0, 9) if t or o]


def worst(q):
    """Tư thế q đúng trên quy tắc, cổ chân ở góc hoặc cạnh của tầm mà chân lại gần mặt giữa nhất."""
    return max((at_rule({**q, **a}) for a in CORNER), key=lambda x: far(x)[0])


def old_contacts():
    """Mọi cặp tư thế mà lần kiểm bộ 139 báo hai chân chạm nhau; đọc lại từ khóa "fwd-10 knee+60 | ..."."""
    r = json.loads((OLD / "check-139/motion.json").read_text(encoding="utf-8"))["two_legs"]
    read = lambda s: dict(dict.fromkeys(AX, 0.0), **{a: float(v) for a, v in re.findall(r"([a-z]+)([+-][0-9.]+)", s)})
    return [tuple(map(read, c["pose_left_right"].split(" | "))) for g in r.values() for c in g["contacts"]]


def closest(n):
    """n cặp tư thế độc lập đúng trên quy tắc mà hai chân lại gần nhau nhất: rải 8192 tư thế, lấy các chân sát mặt giữa, ghép chân có chỗ sát ở cùng y, z."""
    Q, rng = sample(8192, 9), np.random.default_rng(9)
    for q, u in zip(Q, rng.random(len(Q))):
        if u < 0.25:
            q["toe"] = q["roll"] = 0.0
        elif u < 0.6:
            q["toe"], q["roll"] = float(rng.choice([-18, 18])), float(rng.choice([-9, 9]))
    Q = [at_rule(q) for q in Q]
    F = [far(q) for q in Q]
    I = sorted(range(len(Q)), key=lambda i: -F[i][0])[:1500]
    x, p = np.array([-F[i][0] for i in I]), np.array([F[i][1] for i in I])
    D = x[:, None] + x[None] + np.linalg.norm(p[:, None] - p[None], axis=-1) + np.where(np.eye(len(I)) > 0, 1e9, 0)
    G, used = [], collections.Counter()
    for a, b in zip(*np.unravel_index(np.argsort(D, axis=None), D.shape)):
        if used[a] < 4 and used[b] < 4 and a < b:                              # mỗi tư thế dùng tối đa 4 lần, để cặp đa dạng
            G.append((Q[I[a]], Q[I[b]]))
            used[a] += 1
            used[b] += 1
            if len(G) == n:
                return G


def step_legs():
    """Chân trái với chân phải, mỗi chân tự theo quy tắc của mình. Trả về {nhóm: {khóa: (tư thế trái, phải)}} và kết quả."""
    H, KN = RULE["any_ankle"]["hip_pitch"], sorted(map(int, RULE["any_ankle"]["smallest_roll"]))
    E = [dict(fwd=float(f), knee=float(k), toe=0.0, roll=0.0) for k in KN for f in H]
    clip = lambda a, v: float(np.clip(v, *RANGE[a]))
    rng = np.random.default_rng(3)

    def shifted(q):                                                            # chân kia lệch 5..15 độ ở gối, ở hông, hoặc ở cả hai
        d, w = rng.uniform(5, 15, 2) * rng.choice([-1, 1], 2), rng.integers(3)
        return {**q, "knee": clip("knee", q["knee"] + d[0] * (w != 1)), "fwd": clip("fwd", q["fwd"] + d[1] * (w != 0))}
    B, C, Z, U, W = sample(256, 2), sample(256, 3), sample(256, 4), sample(256, 5), sample(256, 6)
    zero = lambda q: at_rule({**q, "toe": 0.0, "roll": 0.0})
    inside = lambda q: {**q, "out": rule(q) + (RANGE["out"][1] - rule(q)) * (q["out"] - RANGE["out"][0]) / (RANGE["out"][1] - RANGE["out"][0])}
    G = {
        "entries_alike_every_ankle_corner": [(x, x) for q in E for a in [{}] + CORNER for x in [at_rule({**q, **a})]],
        "between_entries_alike_worst_ankle": [(x, x) for q in B for x in [worst(q)]],
        "nearly_alike_5_to_15_deg_worst_ankle": [(worst(q), worst(shifted(q))) for q in C],
        "nearly_alike_5_to_15_deg_random_ankle": [(at_rule(q), at_rule({**shifted(q), "toe": z["toe"], "roll": z["roll"]})) for q, z in zip(Z, U)],
        "closest_of_8192_independent": closest(384),
        "between_entries_alike_ankle_0": [(x, x) for q in B for x in [zero(q)]],
        "nearly_alike_ankle_0": [(zero(q), zero(shifted(q))) for q in C],
        "independent_on_rule": [(at_rule(a), at_rule(b)) for a, b in zip(U, W)],
        "independent_above_rule": [(inside(a), inside(b)) for a, b in zip(U, W)],
        "one_bent_one_straight": [(worst(dict(fwd=float(f), knee=float(k))), worst(dict(fwd=float(g), knee=float(j)))) for k in (30, 60, 90) for j in (-1, 0) for f in (-10, 0, 20, 45) for g in (-10, 0, 20, 45)],
        "contacts_of_the_139_check_raised_to_rule": [tuple({**q, "out": max(q["out"], rule(q))} for q in x) for x in old_contacts()],
        CONTROL: [(x, x) for q in E + B[:64] for w in [worst(q)] if w["out"] - 2 >= RANGE["out"][0] for x in [{**w, "out": w["out"] - 2}]],
    }
    G = {g: {key(*x): x for x in L} for g, L in G.items()}
    return G, run("legs", {k: ("legs", x) for L in G.values() for k, x in L.items()})


def step_plane():
    """Một chân đúng trên quy tắc: khoảng cách nhỏ nhất tới mặt giữa. Khoảng này > 0 cho mọi tư thế thì hai chân không thể chạm, dù chân kia ở đâu."""
    R = run("plane", {f"knee{k:+g}": ("plane", float(k)) for k in [-1, *np.arange(0, 90.1, 2.5)]})
    r = {}
    for t in ("any_ankle", "ankles_at_0"):
        b = min((x[t] for x in R.values()), key=lambda v: v["min_mm"])
        r[t] = dict(poses=sum(x[t]["poses"] for x in R.values()), min_mm=b["min_mm"], at=key(b["at"]), stated_mm=RULE[t]["smallest_distance_from_the_middle_plane_mm"], min_mm_by_knee={k: x[t]["min_mm"] for k, x in R.items()})
    return r


def own_side():
    """Góc out nhỏ nhất (lưới 0,5 độ) để cả chân trái ở hẳn bên mình, tự tính lại để so với bảng của researcher.
    Cổ chân 0 và cổ chân bất kỳ trong giới hạn (lưới 3 x 3)."""
    O = np.arange(RANGE["out"][0], RANGE["out"][1] + 0.1, 0.5)

    def least(k, f, A):                                                     # nghiêng càng ra ngoài càng xa mặt giữa: chia đôi
        ok = lambda i: max(far(dict(fwd=float(f), out=float(O[i]), knee=float(k), toe=t, roll=r))[0] for t, r in A) < 0
        lo, hi = -1, len(O) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (lo, m) if ok(m) else (m, hi)
        return float(O[hi]) if ok(hi) else None
    ank = {"ankles_at_0": [(0.0, 0.0)], "any_ankle": [(0.0, 0.0)] + [(a["toe"], a["roll"]) for a in CORNER]}
    r = {}
    for n, A in ank.items():
        t = {k: [least(k, f, A) for f in RULE[n]["hip_pitch"]] for k in RULE[n]["smallest_roll"]}
        d = [g - m for k in t for g, m in zip(RULE[n]["smallest_roll"][k], t[k])]
        r[n] = dict(mine=t, given_minus_mine_deg=[min(d), max(d)])
    return r


# khối đã đổi hoặc mới, chia theo khớp làm nó nhúc nhích: hông (thân chậu, yoke, vỏ đùi) và gối
HIP = [("M:" if n in MID else "L:") + n for n in CHANGED if BODY[n] in ("pelvis", "yoke") or n.startswith("thigh")] + [ARM]
KNEE = ["L:" + n for n in CHANGED if BODY[n] in ("thigh", "knee_block", "shin")]
SPEAR = ["L:thigh_spear"]


def step_around():
    """Khe quanh các khối đã đổi khi khớp hông (lưới fwd x out) và gối chạy (thigh_spear từng độ tới 96; các khối khác từng 5 độ, dày hơn ở hai đầu tầm); và khe tới khối cùng khâu ở tư thế thẳng."""
    Q = [(HIP, dict(fwd=float(f), out=float(o), knee=float(k))) for f in (-10, -5, 0, 10, 20, 30, 45) for o in ((-7, -6.5, -6, -5.5) if f == 0 else ()) + (-5, -4, -2.5, 0, 5, 10, 15, 20) for k in ((0, 90) if f == -10 else (0,))]
    Q += [(KNEE, dict(knee=float(k))) for k in (-6, -4, -2, -1, *range(0, 81, 5), 82, 84, 86, 88, 89, 90, 91, 92, 94, 96)] + [(SPEAR, dict(knee=float(k))) for k in range(-6, 97)]
    Q = {{id(HIP): "hông: ", id(KNEE): "gối: ", id(SPEAR): "nẹp đùi, gối: "}[id(p)] + key(q): (p, q) for p, q in Q}
    R = run("around", {k: ("around", x) for k, x in Q.items()})
    S = run("beside", {n: ("beside", n) for n in dict.fromkeys(HIP + KNEE)})
    P = {}
    for n in dict.fromkeys(HIP + KNEE):
        best, touch = {}, {}
        for k, (parts, q) in Q.items():
            for v, a, b in R[k] if n in parts else []:
                o = b if a == n else a
                if n in (a, b) and o != ARM:
                    if all(RANGE[a][0] <= x <= RANGE[a][1] for a, x in q.items()):
                        if v < best.get(o, (9,))[0]:
                            best[o] = v, k
                    elif v == 0 and not why(a, b):
                        touch.setdefault(o, []).append(k)
        P[n] = dict(moving=[dict(other=o, gap_mm=v, at=k) for o, (v, k) in sorted(best.items(), key=lambda x: x[1][0])[:8]], touches_beyond_limits={o: k for o, k in touch.items()}, same_body=[dict(other=b if a == n else a, gap_mm=g, overlap_mm3=v, reason=why(a, b)) for g, v, a, b in S[n]][:10])
    curve = {str(q["knee"]): next((v for v, a, b in R[k] if {a, b} == {"L:thigh_spear", "L:calf_spear"}), ">5") for k, (p, q) in Q.items() if p is SPEAR and q["knee"] >= 70}
    rear = {str(q["out"]): next((v for v, a, b in R[k] if {a, b} == {"L:buttock_shell", "M:rear_plate"}), ">2") for k, (p, q) in Q.items() if p is HIP and not q["fwd"]}
    return dict(poses=len(Q), reach_mm="2; 5 cho " + ", ".join(sorted(FOCUS)), parts=P, thigh_spear_to_calf_spear_by_knee=curve, rear_plate_to_buttock_shell_by_out=rear)


def step_gaps():
    """Khe thật giữa giáp ống chân, cổ chân, gối và các khâu khác, dọc tầm gối và ở mọi giới hạn cổ chân."""
    Q = [dict(knee=float(k)) for k in (-1, 0, 5, 10, 20, 30, 40, 50, 60, 70, 80, 85, 90)]
    Q += [dict(toe=float(t), roll=float(o)) for t in (-18, 0, 18) for o in (-9, 0, 9) if t or o] + [dict(knee=90.0, toe=float(t), roll=float(o)) for t in (-18, 18) for o in (-9, 9)]
    Q = {key(q): q for q in Q}
    return Q, run("gaps", {k: ("gaps", q) for k, q in Q.items()})


def pair_table(R, keep):
    """Gộp giao theo cặp: thể tích lớn nhất, tư thế nặng nhất, số tư thế."""
    D = {}
    for k, h in R.items():
        for v, a, b in h:
            if keep(v, a, b):
                d = D.setdefault((a, b), [0.0, None, 0])
                d[2] += 1
                if v > d[0]:
                    d[:2] = v, k
    return [dict(a=a, b=b, max_mm3=v, at=k, poses=n, reason=why(a, b)) for (a, b), (v, k, n) in sorted(D.items(), key=lambda x: -x[1][0])]


def report():
    part = step_part()
    broken = {n: r for n, r in part.items() if not (r["watertight"] and r["winding"] and r["shells"] == 1 and r["bodies"] == 1 and r["volume"] > 0 and r["manifold"])}
    near_n, H = step_static()
    static = [dict(a=a, b=b, mm3=v, thick_mm=t, reason=why(a, b)) for v, a, b, t in H]
    unexplained = [x for x in static if fault(x["mm3"], x["a"], x["b"], x["thick_mm"])]
    T = collections.defaultdict(lambda: np.eye(4))
    drawn = {frozenset((a, b)) for _, a, b, _ in H}
    loose = []                                                              # ghi là ép nhưng hai khối trong bản vẽ không lồng nhau
    for f, (w, _, _) in WHY.items():
        m, n = sorted(f)
        a, b = (("M:" if x in MID else "L:") + x for x in (m, n))
        if w.startswith("ép") and frozenset((a, b)) not in drawn and (g := overlap(a, b, T, 1.0)) < 1.0:
            loose.append(dict(a=m, b=n, gap_mm=round(g, 3), source=w))
    wall, before_after = step_wall(), step_before_after()
    single, RS = step_single()
    QC, RC = step_combo()
    G, RL = step_legs()
    _, RG = step_gaps()
    combo = {k: b for k, h in RC.items() if (b := bad(h))}
    kin, waist = step_kin(), step_waist()
    legs = {}
    for g, L in G.items():
        B = {k: b for k in L if (b := bad(RL[k]["hits"]))}
        gap = min(((RL[k]["gap"][0], k, RL[k]["gap"][1:]) for k in L if RL[k]["gap"]), default=None)
        legs[g] = dict(poses=len(L), poses_with_contact=len(B), smallest_distance_to_mid_plane_mm=min(min(RL[k]["mid"]) for k in L), poses_closer_than_3_mm=sum(bool(RL[k]["gap"]) for k in L), smallest_gap_between_legs_mm=gap and gap[0], smallest_gap_at=gap and gap[1], smallest_gap_parts=gap and gap[2], contacts=[dict(pose_left_right=k, worst=b[0], pairs=len(b)) for k, b in sorted(B.items(), key=lambda x: -x[1][0][0])][:60])
    plane, around = step_plane(), step_around()
    gap = {}
    for k, L in RG.items():
        for v, a, b in L:
            if v < gap.get((a, b), (9,))[0]:
                gap[a, b] = v, k
    gap = [dict(a=a, b=b, gap_mm=v, at=k, both_armour=MAN[a[2:]]["kind"] == MAN[b[2:]]["kind"] == "shell") for (a, b), (v, k) in sorted(gap.items(), key=lambda x: x[1][0])]
    inside = [g for g in legs if g not in (CONTROL,)]
    bad_legs = {g: legs[g]["poses_with_contact"] for g in inside if legs[g]["poses_with_contact"]}
    r = dict(
        tool="docs/vipla/tools/lower-body/check_motion.py", input=str(LB.relative_to(ROOT)).replace("\\", "/"), input_sha256_12=cache().name,
        passed=not (broken or unexplained or kin["faults"] or single["contacts_inside_limits"] or combo or waist["contacts"] or bad_legs or min(p["min_mm"] for p in plane.values()) <= 0),
        threshold_mm3=HIT, touch_recorded_from_mm3=TOUCH, limits_deg=RANGE,
        why_not_passed=dict(broken_parts=list(broken), static_unexplained=len(unexplained), kinematics=kin["faults"], waist=len(waist["contacts"]), single_joint=len(single["contacts_inside_limits"]), one_leg_combined=len(combo), two_legs=bad_legs, leg_over_middle_plane=[t for t, p in plane.items() if p["min_mm"] <= 0]),
        static=dict(parts=len(INST), part_types=len(MAN), broken=broken, pairs_near=near_n, overlaps=static, unexplained=unexplained, press_fit_without_interference=sorted(loose, key=lambda x: x["a"])),
        wall=dict(method="12000 tia mỗi khối; p1 = chiều dày của 1 % mỏng nhất (tính cả mép vát, móc, gân ép); thin_walls = chỗ hai mặt gần song song mà dày dưới 0,5 mm; reach_mm = chỗ mỏng vươn xa phần dày bao nhiêu (tia cách nhau khoảng 0,3 mm nên số này hơi lớn): khoảng 0,6 trở xuống chỉ là gờ ở mép, không phải màng", printed_part_types=len(PRINTED), p1_below_05={n: w["p1"] for n, w in sorted(wall.items(), key=lambda x: x[1]["p1"]) if w["p1"] < 0.5}, thin_walls={n: w["thin_walls"] for n, w in wall.items() if w["thin_walls"]}, parts=wall),
        changed_parts=dict(what="13 khối đã đổi + thigh_spear, so với bộ 139", thin_places=dict(method="20 tia mỗi mm², cùng cách đo cho bản cũ và bản mới; thin_05/03 = diện tích có hai mặt gần song song mà dày dưới 0,5/0,3 mm (tính cả hai mặt); old_places: chỗ mỏng của bản cũ, thin_there_in_other_mm2 = phần còn mỏng ở đúng chỗ đó trong bản mới; places_now: chỗ mỏng của bản mới, thin_there_in_other_mm2 = phần đã mỏng sẵn trong bản cũ (0 là chỗ mới). reach_mm khoảng 0,6 trở xuống chỉ là gờ ở mép", parts=before_after), gaps=around),
        kinematics=kin, waist_horn=waist, single_joint=single,
        one_leg_combined=dict(poses=len(QC), sampled="512 tư thế Sobol trong giới hạn + 32 góc của miền giới hạn + 256 tư thế có out -5..-4, gối 80..90", poses_with_contact=len(combo), contacts={k: b[:5] for k, b in sorted(combo.items(), key=lambda x: -x[1][0][0])}, pairs=pair_table(RC, fault), light_touch=pair_table(RC, lambda v, a, b: v <= HIT and not why(a, b)), intended=pair_table(RC, lambda v, a, b: bool(why(a, b)))),
        two_legs=legs, rule=dict(source="kinematics.json own_side_smallest_roll, nội suy tuyến tính theo gối và hông", distance_to_middle_plane_on_the_rule=plane, own_table=dict(what="góc nhỏ nhất tự tính (bước 0,5 độ, khe 0 mm) để cả chân ở bên mình; given_minus_mine_deg >= 0 nghĩa là bảng của researcher không thiếu", **own_side())), smallest_gaps=gap[:60],
        not_checked=["chân phải với khối giữa: chỉ quay chân trái, coi khối giữa là đối xứng; front_cover lệch hai bên khoảng 40 mm³ (đo rời 21 tư thế: khe của chân phải không nhỏ hơn chân trái)", "dung sai in, độ rơ của ổ và bánh răng, biến dạng của nhựa khi chịu lực", "dây điện servo", "thân trên và khớp eo: chỉ có tay quay servo eo, chưa có bụng", "độ xoay tự do của thanh đẩy cổ chân quanh trục của nó: lấy đường quay ngắn nhất", "đường đi giữa hai tư thế: chỉ kiểm từng tư thế; đi thẳng từ tư thế này sang tư thế kia có thể xuống dưới quy tắc, phần mềm phải nâng hông trước", "độ rơ khi lắp (researcher đo tới 0,5 mm) không được trừ vào các khe", "hai chân cùng tì sàn", "trụ đỡ phía sau y = -60 (stand_tube chỉ vẽ tới đó; bàn chân lùi tới y = -166 khi hông -10, gối 90)"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "motion.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print("passed:", r["passed"], r["why_not_passed"])


if __name__ == "__main__":
    setup()
    a = sys.argv[1]
    if a == "static":
        R = step_part()
        print("khối lỗi:", {n: r for n, r in R.items() if not (r["watertight"] and r["winding"] and r["bodies"] == 1 and r["shells"] == 1 and r["volume"] > 0 and r["manifold"])})
        n, H = step_static()
        print(len(INST), "khối,", n, "cặp gần nhau; có giao:", len(H))
        for v, x, y, t in H:
            print(f"{v:9.3f} dày {t:.3f}", x, y, "|", why(x, y), "| LỖI" if fault(v, x, y, t) else "")
    if a == "wall":
        for n, r in sorted(step_wall().items(), key=lambda x: x[1]["p1"]):
            print(n, r)
        for n, r in step_before_after().items():
            print(n, json.dumps(r, ensure_ascii=False))
    if a == "kin":
        r = step_kin()
        for k, v in r.items():
            print(k, json.dumps(v, ensure_ascii=False))
    if a == "waist":
        print(step_waist())
    if a == "single":
        r = step_single()[0]
        print(json.dumps(r, ensure_ascii=False, indent=1))
    if a == "combo":
        Q, R = step_combo()
        B = {k: b for k, h in R.items() if (b := bad(h))}
        print(len(Q), "tư thế; có va chạm:", len(B), collections.Counter((x, y) for b in B.values() for _, x, y in b).most_common(30))
        print("lớn nhất:", sorted((b[0][0], k, b[0][1:]) for k, b in B.items())[-12:])
    if a == "legs":
        G, R = step_legs()
        for g, L in G.items():
            B = {k: b for k in L if (b := bad(R[k]["hits"]))}
            print(g, len(L), "tư thế; va chạm:", len(B), "| tới mặt giữa nhỏ nhất:", min(min(R[k]["mid"]) for k in L), "| khe hai chân nhỏ nhất:", min((R[k]["gap"] for k in L if R[k]["gap"]), default=None))
            for k, b in sorted(B.items(), key=lambda x: -x[1][0][0])[:6]:
                print("    ", k, b[:2])
        print(json.dumps(step_plane(), ensure_ascii=False, indent=1))
    if a == "gaps":
        Q, R = step_gaps()
        for k, g in R.items():
            print(k, g[:5])
        print(json.dumps(step_around(), ensure_ascii=False, indent=1))
    if a == "report":
        report()

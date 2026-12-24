"""Kiểm độc lập thứ tự lắp thân dưới VPII: phát lại mọi bước của build-order.json, ba bước tháo servo cổ chân và nút đế trên STL như in ra (ngàm KHÔNG uốn sẵn).

    "$VIPLA_PY" docs/vipla/tools/lower-body/check_assembly.py steps [i j ...]   phát lại từng bước, ghi env/cache/lower-body/check-assembly/<mã>/step-*.json (có rồi thì bỏ qua)
    ... check_assembly.py hold       hướng rời của mọi mảnh trong robot đã lắp xong, ghi hold-*.json (cần chạy steps trước)
    ... check_assembly.py extra      các mối ghép trên bàn không có bước riêng, thứ tự luồn thanh đẩy, chuyển tư thế; ghi extra-*.json (cần chạy hold trước)
    ... check_assembly.py dodge i j  chỗ chạm không phải ngàm: lệch ngang hay nghiêng nhẹ bao nhiêu thì thông; ghi dodge-*.json
    ... check_assembly.py            gộp, phân loại, ghi docs/vipla/armors/Tusker/lower-body/check/assembly.json

Đường đi, cụm nhận, ghi chú tra theo LỜI của bước (NAMED, RECEIVER), không theo số thứ tự: lời không thấy hoặc hợp hai bước thì dừng, báo rõ.
<mã> tính từ STL, các tệp JSON và mã đo: đổi mô hình hay đổi cách đo thì tự đo lại từ đầu. Mỗi lệnh dùng 2 tiến trình, ưu tiên thấp.

Cách đo: nhóm mảnh đi ngược từ chỗ cuối ra ngoài; mỗi vị trí đo thể tích giao với mọi mảnh đã lắp, trừ phần giao sẵn ở chỗ cuối (chốt ép).
Vì STL có ngàm ở trạng thái in, ngàm phải chạm: khi đó đo thêm chỗ chạm nằm đâu trên mảnh có ngàm và lấn sâu bao nhiêu mm, so với độ uốn bước đó khai.
Đường đi của các bước chỉ ghi "positions" không có trong JSON; số đo lấy từ lời của bước và RESULT-researcher.md, chỗ nào thiếu thì lấy hằng số trong docs/R&D (ghi ở PATH_SOURCE)."""
import functools
import hashlib
import heapq
import inspect
import json
import pathlib
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import manifold3d as m3
import numpy as np
import trimesh
from scipy.optimize import brentq

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.append(str(ROOT / "docs/vipla/tools/legs"))
from parts import low  # noqa: E402
from check_motion import WHY  # noqa: E402

LB = ROOT / "docs/vipla/armors/Tusker/vpii-modular/lower-body"
OUT = ROOT / "docs/vipla/armors/Tusker/lower-body/check/assembly.json"
CACHE = ROOT / "env/cache/lower-body/check-assembly"                                # TMP, SUB, EXT (thư mục con theo mã) đặt ở cuối phần đo
LIMIT = 0.05                                                                        # mm³
MAN = {p["name"]: p for p in json.loads((LB / "manifest.json").read_text(encoding="utf-8"))["parts"]}
KIN = json.loads((LB / "kinematics.json").read_text(encoding="utf-8"))
BO = json.loads((LB / "build-order.json").read_text(encoding="utf-8"))
ORDER = BO["order"]
MID = {n for n, p in MAN.items() if p["side"] == "middle"}
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}
FR = {k: np.array(v) for k, v in KIN["frames"].items() if k != "note"}              # cột 0 ra ngoài, 1 ra trước, 2 lên trên
SIDE = [*BO["ankle_servo_service"], *BO["stand_plug_when_off_the_stand"]]              # làm ngoài thứ tự lắp: số bước nối tiếp sau ORDER
STEPS = [*ORDER, *SIDE]


def find(text, L=STEPS):
    """Số thứ tự của bước duy nhất có đoạn chữ text trong lời của nó."""
    h = [i for i, s in enumerate(L) if text in s["step"]]
    if len(h) != 1:
        sys.exit(f"DỪNG: '{text}' " + (f"hợp {len(h)} bước {h}" if h else "không có trong bước nào") + " của build-order.json: sửa bảng NAMED / RECEIVER trong check_assembly.py")
    return h[0]


# tên ngắn dùng trong mã này: (đoạn chữ trong lời của bước, nguồn của đường đi nếu bước không có way_out_world)
NAMED = {
    "servo-lock": ("servo lock over the case", "lời của bước"), "lower-crank": ("lower crank with its rod along the shaft", "lời của bước"), "wire-lever": ("wire of the front plate fed into the lever", "docs/R&D/leg-snap/build/snap_upper.py THREAD"),
    "hub-out": ("hub out from above", "build_order.py (7,35 mm)"), "hub-in": ("hub in from above", "build_order.py (7,35 mm)"),
    **{k: (t, "lời của bước (4 / 3,9 / 2,25 mm); tay quay tự giải") for k, t in {"ankle-low": "ankle unit from below until", "ankle-aside": "both rods 2.25 mm aside", "upper-aside": "upper rod pushed sideways onto its ball", "lower-aside": "lower rod pushed sideways onto its ball", "ankle-up": "ankle unit lifted into its place"}.items()},
    "upper-ball": ("upper rod: cup over its ball", None), "lower-ball": ("lower rod: cup over its ball", None),
    **{f"sole-pin-{k}": (f"steel pin {k}: into its groove", "build_order.py (5 mm), chiều tự tìm") for k in (1, 2, 3)},
    "leg-join": ("whole lower leg into the thigh", None), "wire-eye": ("upper end of the wire springs into the eye", "lời của bước; dây tự uốn"),
    "roll-26": ("yoke held by hand at 26 deg", "lời của bước (26 độ)"), "roll-back": ("yoke turned back to 0 deg", "lời của bước"), "buttock-rim": ("buttock carrier, yoke held 15 deg", "lời của bước + hướng (0,6; -1; -0,5) của build_order.py"),
    "belt-gold": ("gold belt on its carrier", "lời của bước + hướng (-1; 0; 0,3)"), "leg-on-hip": ("whole leg up beside the flange", "RESULT-researcher.md mục Leg off"), "hip-lock": ("lock ring from outside, a quarter turn", "lời của bước"),
    "rod-yoke": ("upper rod through the yoke from above", None), "rod-foot-cup": ("upper rod: foot cup clipped on the wire", None), "rod-crank": ("upper rod snapped on its crank", None), "yoke-in": ("yoke, upper crank and its rod as one group", None), "clamp-top": ("top clamp: its two tongues snap", None),
    "barrel": ("barrel (bench)", None), "front-carbon": ("front carbon, knee bent", None), "inner-shell": ("inner white shell with its half", None), "outer-shell": ("outer white shell with hip collar", None), "spear": ("spear from behind, over the joint of the two white shells", None), "shin-half-out": ("outer shin half with its collar half", None),
    "roll-cover": ("cover over the roll servo", None), "rear-plate": ("rear plate: pegs through both belt carriers", None), "service-yoke": ("yoke with upper crank and rod off", None), "service-upper": ("upper servo out, lower servo stays", None), "service-lower": ("lower servo out after that", None), "stand-plug": ("trapezoid plug into the empty socket", None)}
NO = {k: find(t) for k, (t, _) in NAMED.items()}                                       # tên ngắn -> số bước
NAME = {i: k for k, i in NO.items()}
PATH_SOURCE = {NO[k]: q for k, (_, q) in NAMED.items() if q}
if len(NAME) != len(NO):
    sys.exit(f"DỪNG: hai tên trong NAMED cùng chỉ một bước: {sorted(k for k, i in NO.items() if NAME[i] != k)}")
if h := [i for i, s in enumerate(STEPS) if ("way_out_world" in s) == (i in PATH_SOURCE)]:
    sys.exit(f"DỪNG: bước {h} không có way_out_world mà cũng không có đường riêng trong path(), hoặc có cả hai")


# ---------------------------------------------------------------- khối
_S = {}


def solid(n):
    """Khối của mảnh n; R_n = ảnh gương bên phải."""
    if n not in _S:
        if n.startswith("R_"):
            _S[n] = solid(n[2:]).mirror((1, 0, 0))
        else:
            m = trimesh.load(LB / f"stl/{n}.stl")
            m.merge_vertices()
            g = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
            assert g.status() == m3.Error.NoError and g.volume() > 0, n
            _S[n] = g
    return _S[n]


bb = lambda g: np.array(g.bounding_box()).reshape(2, 3)
box = lambda lo, hi: m3.Manifold.cube(np.maximum(np.subtract(hi, lo), 1e-3).tolist()).translate(np.asarray(lo, float).tolist())
meet = lambda p, q, e=0.0: bool((p[0] - e < q[1]).all() and (q[0] - e < p[1]).all())
move = lambda g, M: g.transform(np.asarray(M)[:3])
vol = lambda g: float(g.volume())


# ---------------------------------------------------------------- động học (tự viết)
def rot(k, deg):
    k, t = np.asarray(k, float) / np.linalg.norm(k), np.radians(deg)
    S = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * S + (1 - np.cos(t)) * S @ S


def turn(c, k, deg):
    M = np.eye(4)
    M[:3, :3] = rot(k, deg)
    M[:3, 3] = np.asarray(c) - M[:3, :3] @ np.asarray(c)
    return M


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


joint = lambda j, deg: turn(KIN["joints"][j]["point"], KIN["joints"][j]["axis"], deg)
at = lambda M, p: M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


def align(a, b, p, q):
    """Đưa đoạn a-b vào p-q (cùng dài), không tự xoắn."""
    u, v = np.subtract(b, a), np.subtract(q, p)
    u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
    w = np.cross(u, v)
    M = np.eye(4)
    if np.linalg.norm(w) > 1e-9:
        M[:3, :3] = rot(w, np.degrees(np.arctan2(np.linalg.norm(w), u @ v)))
    M[:3, 3] = p - M[:3, :3] @ np.asarray(a, float)
    return M


def crank(shaft, a, b, q):
    """Tay quay mang đầu a của thanh a-b; đầu kia phải tới q. Trả về góc và (tay quay, thanh)."""
    a, b, q = (np.asarray(v, float) for v in (a, b, q))
    L = np.linalg.norm(b - a)
    f = lambda t: np.linalg.norm(at(joint(shaft, t), a) - q) - L
    x = np.arange(-120.5, 121)
    s = [brentq(f, u, v) for u, v in zip(x[:-1], x[1:]) if f(u) * f(v) < 0]
    t = min(s, key=abs)
    H = joint(shaft, t)
    return t, H, align(a, b, at(H, a), q)


def rod(s, q, foot=np.eye(4)):
    """Thanh đẩy cổ chân s có đầu dưới ở điểm q: ma trận tay quay và thanh; thanh tự xoắn nửa đường giữa chốt trên tay quay và chốt trên bàn chân."""
    r = KIN["rods"][f"ankle_rod_{s}"]
    t, H, M = crank(f"ankle_servo_{s}_shaft", r["ball_on_horn"], r["ball_on_foot"], q)
    u = np.asarray(q) - at(H, r["ball_on_horn"])
    u /= np.linalg.norm(u)
    tw = []
    for d, R in ((KIN["joints"][f"ankle_servo_{s}_shaft"]["axis"], H), (FR["foot"][:3, 0], foot)):
        c, e = (v - u * (v @ u) for v in (M[:3, :3] @ np.asarray(d), R[:3, :3] @ np.asarray(d)))
        tw.append(np.degrees(np.arctan2(np.cross(c, e) @ u, c @ e)))
    return t, H, turn(q, u, sum(tw) / 2) @ M


def pose(knee=0.0, ankle_pitch=0.0, ankle_roll=0.0, hip_roll=0.0):
    """{khâu: 4x4} so với đùi (chân) hoặc chậu (hông). ankle_pitch theo limits_deg: dương = mũi chân lên, nên quay trục ngược dấu."""
    T = {b: np.eye(4) for b in KIN["bodies"]}
    blk = joint("knee_upper", knee / 2)
    sh = blk @ joint("knee_lower", knee / 2)
    cr = joint("ankle_pitch", -ankle_pitch)
    ft = cr @ joint("ankle_roll", ankle_roll)
    T.update(knee_block=blk, shin=sh, servo_ankle_upper=sh, servo_ankle_lower=sh, ankle_cross=sh @ cr, foot=sh @ ft)
    r = KIN["rods"]["knee_link"]
    _, T["horn_knee"], T["rod_knee"] = crank("knee_servo_shaft", r["on_horn"], r["on_block"], at(blk, r["on_block"]))
    for s in ("upper", "lower"):
        _, H, M = rod(s, at(ft, KIN["rods"][f"ankle_rod_{s}"]["ball_on_foot"]), ft)
        T[f"horn_ankle_{s}"], T[f"rod_ankle_{s}"] = sh @ H, sh @ M
    z = KIN["sliders"]["front_slide"]
    a, b, d = (np.array(z[k]) for k in ("pin_on_block", "pin_on_slider", "direction"))
    p = at(blk, a)
    e = b - p
    x = min(np.roots([1, 2 * (e @ d), e @ e - np.linalg.norm(b - a) ** 2]).real, key=abs)
    T["front_slide"], T["slide_wire"] = shift(x * d), align(a, b, p, b + x * d)
    if hip_roll:
        r = KIN["rods"]["roll_link"]
        y = joint("hip_roll", hip_roll)
        _, T["roll_horn"], T["roll_link"] = crank("roll_servo_shaft", r["on_horn"], r["on_yoke"], at(y, r["on_yoke"]))
        for b in ("yoke", "pitch_horn", "pitch_link", "flange"):
            T[b] = y
    return T


# ---------------------------------------------------------------- mỗi bước ghép vào cụm có mảnh gốc nào: theo nhóm, trừ các bước kể riêng
GROUP = {"T thigh": "thigh_bone", "S shin": "shin_bone", "K knee": "knee_block", "A ankle, foot": "shin_bone", "E joining": "thigh_bone", "G thigh armour": "thigh_bone", "N knee sides": "thigh_bone", "F shin armour": "thigh_bone", "C foot armour": "thigh_bone",
         "H hip module": "pelvis_frame", "P pelvis armour": "pelvis_frame", "J leg on the hip": "pelvis_frame", "service": "shin_bone", "stand plug": "pelvis_frame"}
RECEIVER = {
    "ankle_horn_upper": ["ball pin pressed into the upper crank", "upper rod snapped on its crank"], "ankle_rod_upper": ["upper rod: horn cup clipped", "upper rod: foot cup clipped"], "servo_clamp_mid": ["upper rod through the yoke from above"],
    "ankle_horn_lower": ["ball pin pressed into the lower crank", "lower rod snapped on its crank"], "ankle_rod_lower": ["lower rod: horn cup clipped", "lower rod: foot cup clipped"],
    "knee_block": ["barrel carrier (bench)", "barrel (bench)", "link bar (bench)", "outer rear sleeve (bench)", "wire of the front plate fed into the lever"], "shin_bone": ["knee block into the shin fork", "lower knee pin", "knee skirt"],
    "ankle_cross": ["riser on the cross", "roll pin through riser and cross", "ball_stud_up pressed", "ball_stud_lo pressed", "hub out from above", "hub in from above"], "foot_core": ["base plate under the foot core", "foot_disc_out (bench)", "foot_disc_in (bench)", "foot_strap (bench)", "instep_plate (bench)", "heel_shell (bench)"],
    "thigh_shell_outer": ["arch_side_out onto the split pegs", "inlay tray into the outer white shell"], "thigh_shell_inner": ["arch_side_in onto the split pegs"], "carrier_in": ["inner rear sleeve pressed into its carrier"],
    "shin_half_out": ["button hole of the outer shin half"], "shin_half_inn": ["button hole of the inner shin half"],
    "hip_yoke": ["bearing_pitch_out into", "spacer_pitch into", "bearing_pitch_in into", "bearing_roll_rear into", "spacer_roll into", "bearing_roll_front into", "flange over the yoke tube", "flange_pin_3 pressed", "flange_pin_2 pressed", "pitch_shaft pressed", "pitch servo with horn", "arm pin through the pitch link", "cover over the pitch servo"]}
_own = [(find(t), b) for b, L in RECEIVER.items() for t in L]
if len(dict(_own)) != len(_own):
    sys.exit(f"DỪNG: hai đoạn chữ trong RECEIVER cùng chỉ một bước: {sorted(i for i, _ in _own if [j for j, _ in _own].count(i) > 1)}")
if h := [(i, s["group"]) for i, s in enumerate(STEPS) if i not in dict(_own) and ("(bench)" in s["step"] or s["group"] not in GROUP)]:
    sys.exit(f"DỪNG: chưa biết các bước này ghép vào cụm nào, thêm vào RECEIVER hoặc GROUP: {h}")
BASE = {i: GROUP.get(s["group"]) for i, s in enumerate(STEPS)} | dict(_own)
PAIR_ONLY = {NO["upper-ball"]: ["ball_stud_up"], NO["lower-ball"]: ["ball_stud_lo"]}  # chỉ thử cặp chén - bi; đường thật nằm ở bước upper-aside, lower-aside
AGAIN = {NO[k] for k in ("wire-eye", "ankle-aside", "upper-ball", "upper-aside", "lower-ball", "lower-aside", "ankle-up", "roll-26", "roll-back", "buttock-rim")}      # chuyển động tiếp của cụm đã đưa vào


def replay():
    """Lần theo thứ tự: cụm nào đang gồm mảnh nào. Trả về vật cản của từng bước, chỗ thứ tự không khớp, và các cụm cuối cùng."""
    unit, odd, fixed = {n: frozenset([n]) for n in MAN}, [], []
    for i, s in enumerate(ORDER):
        P, base = set(s["parts"]), unit[BASE[i]]
        fixed.append(sorted(PAIR_ONLY.get(i, base - P)))
        new = P - base
        twice = set() if i in AGAIN else P & base
        if i == NO["ankle-low"]:                                                    # cụm bàn chân vào; chỉ tay quay và hai thanh đẩy được có sẵn trong ống chân mà vẫn cử động
            twice = {q for q in twice if not BODY[q].startswith(("horn_ankle", "rod_ankle"))}
        if twice:
            odd.append(dict(step=i, what="mảnh đã nằm trong cụm nhận mà vẫn đi", parts=sorted(twice)))
        left = set().union(*(unit[n] for n in new)) - P if new else set()
        if left:
            odd.append(dict(step=i, what="mảnh đã gắn vào nhóm đi nhưng bước không kể tới", parts=sorted(left)))
        u = frozenset(base | P | left)
        for n in u:
            unit[n] = u
    grp, low_rod = (set(STEPS[NO[k]]["parts"]) for k in ("service-yoke", "lower-crank"))      # tháo servo cổ chân: giáp, cẳng chân, cụm cổ chân, kẹp trên đã gỡ; servo dưới chỉ ra khi tay quay dưới đã gỡ (ngược bước lower-crank)
    S = {*fixed[NO["yoke-in"]], *STEPS[NO["yoke-in"]]["parts"]}
    fixed += [sorted(S - grp), sorted(S - grp - {"ankle_servo_upper"}), sorted(S - grp - low_rod - {"ankle_servo_upper", "ankle_servo_lower"}), sorted(unit["pelvis_frame"] - {"stand_tube"})]
    return fixed, odd, unit


FIXED, ODD, UNITS = replay()
if [NAME.get(i) for i in range(len(ORDER), len(STEPS))] != ["service-yoke", "service-upper", "service-lower", "stand-plug"]:
    sys.exit("DỪNG: ba bước tháo servo và nút đế không còn đúng như FIXED giả định")


def obstacles(i):
    """Mảnh đứng yên ở bước i. Từ khi có chậu, nửa phải đứng đó đủ như nửa trái sau bước này."""
    F = [n for n in FIXED[i] if n not in STEPS[i]["parts"]]
    if BASE[i] == "pelvis_frame":
        F += ["R_" + n for n in sorted({*FIXED[i], *STEPS[i]["parts"]}) if n not in MID]
    return F


# ---------------------------------------------------------------- đường đi: danh sách (nhãn, {mảnh: 4x4}) từ chỗ cuối ra ngoài
def exact(d):
    """way_out_world chỉ có 3 số lẻ: nếu trùng một trục của khung toạ độ thì lấy trục đó."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    for F in (np.eye(4), *FR.values()):
        for c in F[:3, :3].T:
            for s in (1, -1):
                if s * c @ d > 1 - 2e-6:
                    return s * c / np.linalg.norm(c)
    return d


def track(end):
    return np.r_[np.arange(0.1, 6.01, 0.1), np.arange(6.25, 12.01, 0.25), np.arange(12.5, 20.01, 0.5), np.arange(21, max(end, 21) + 1, 1.0)]


def along(P, points):
    """Đường gãy: từ chỗ cuối qua các điểm, 0,1 mm trong 8 mm đầu, sau đó 0,5 rồi 1 mm."""
    o, p, run = [], np.zeros(3), 0.0
    for q in points:
        q = np.asarray(q, float)
        L = np.linalg.norm(q - p)
        s = 0.0
        while s < L - 1e-6:
            s = min(L, s + (0.1 if run < 8 else 0.5 if run < 25 else 1.0))
            run += 0.1 if run < 8 else 0.5 if run < 25 else 1.0
            o.append((f"{np.round(p + (q - p) * s / L, 2).tolist()}", {n: shift(p + (q - p) * s / L) for n in P}))
        p = q
    return o


WIRE = None


def wire_bend(x):
    """slide_wire có đầu trên bị đẩy ra ngoài x mm (dầm công-xon từ khuyên dưới)."""
    z = KIN["sliders"]["front_slide"]
    a, b, X = np.array(z["pin_on_block"]), np.array(z["pin_on_slider"]), FR["knee"][:3, 0]
    L = np.linalg.norm(b - a)

    def f(v):
        v = np.array(v)
        s = np.clip((v - a) @ (b - a) / L / L, 0, None)
        return v + np.outer(x * np.where(s < 1, s * s * (3 - s) / 2, 1 + 1.5 * (s - 1)), X)
    return solid("slide_wire").refine_to_length(0.5).warp_batch(f)


def path(i):
    """Đường của các bước có dạng riêng; None = đi thẳng theo way_out_world."""
    P, z, w = STEPS[i]["parts"], np.array([0, 0, 1.0]), NAME.get(i)
    if i not in PATH_SOURCE:
        return None
    X, Y, Z = FR["knee"][:3, :3].T
    if w == "servo-lock":
        return along(P, [-2.4 * Z, -2.4 * Z + 60 * X])
    if w == "lower-crank":
        k = KIN["joints"]["ankle_servo_lower_shaft"]
        n, r = np.array(k["axis"]), KIN["rods"]["ankle_rod_lower"]
        o = []
        for h, d in [(-t, 0) for t in range(1, 21)] + [(-20, d) for d in track(60)]:
            H = joint("ankle_servo_lower_shaft", h)
            o.append((f"quay {h} độ, ra {d} mm", {q: shift(d * n) @ (H if "rod" not in q and "cup" not in q else shift(at(H, r["ball_on_horn"]) - r["ball_on_horn"])) for q in P}))
        return o
    if w == "wire-lever":                                                                    # khung gối: trục dài của dây W, đuôi luồn dọc X qua lỗ
        s, F = KIN["sliders"]["front_slide"], FR["knee"]
        a, b = (at(np.linalg.inv(F), s[k]) for k in ("pin_on_block", "pin_on_slider"))
        W = np.r_[0, (b - a)[1:]]
        W /= np.linalg.norm(W)
        c, tail = np.r_[2.1, a[1:]], np.array([0, -W[2], W[1]])
        sg = min((1, -1), key=lambda e: (rot(W, 90 * e) @ tail)[0])
        o = [(f"xoay {90 * t:.0f} độ, khuỷu {2.1 + 2.8 * t:.2f}", F @ shift([2.8 * t, 0, 0]) @ turn(c, W, sg * 90 * t) @ np.linalg.inv(F)) for t in np.arange(1, 91) / 90]
        o += [(f"xoay 90 độ, khuỷu {e:.2f}", F @ shift([e - 2.1, 0, 0]) @ turn(c, W, sg * 90) @ np.linalg.inv(F)) for e in np.arange(5.1, 25, 0.2)]
        return [(t, {"slide_wire": M}) for t, M in o]
    if w in ("hub-out", "hub-in"):
        s, A = (-1 if w == "hub-out" else 1), FR["ankle"][:3, :3].T
        return along(P, [s * 7.35 * A[0], s * 7.35 * A[0] + 60 * A[2]])
    if w in ("ankle-low", "ankle-aside", "upper-aside", "lower-aside", "ankle-up"):
        U = ["ankle_cross", "foot_riser", "ankle_pin_roll", "ball_stud_up", "ball_stud_lo", "ankle_hub_out", "ankle_hub_in"]
        side = {s: exact(STEPS[NO[s + "-ball"]]["way_out_world"]) for s in ("upper", "lower")}      # chén rời bi về phía này

        def place(rod_low, unit_low, up, lo):
            o = {n: shift(-unit_low * z) for n in U}
            for s, off in (("upper", up), ("lower", lo)):
                _, H, M = rod(s, np.array(KIN["rods"][f"ankle_rod_{s}"]["ball_on_foot"]) - rod_low * z + off * side[s])
                o.update({f"ankle_horn_{s}": H, f"ankle_ball_pin_{s}": H, **{n: M for n in (f"ankle_rod_{s}", f"ankle_cup_{s}_horn", f"ankle_cup_{s}_foot")}})
            return o
        S = {"ankle-up": [(h, h, 0, 0) for h in np.arange(0.1, 4.01, 0.1)], "lower-aside": [(4, 4, 0, o) for o in np.arange(0.1, 2.26, 0.1)] + [(4, 4, 0, 2.25)], "upper-aside": [(4, 4, o, 2.25) for o in np.arange(0.1, 2.26, 0.1)] + [(4, 4, 2.25, 2.25)],
             "ankle-aside": [(4, h, 2.25, 2.25) for h in np.arange(4.1, 7.91, 0.1)] + [(4, 7.9, o, o) for o in np.arange(2.2, -0.01, -0.1)], "ankle-low": [(4, h, 0, 0) for h in (*np.arange(7.9, 14, 0.25), *np.arange(14, 110, 1.0))]}[w]
        return [("cần thấp {:.1f}, cụm thấp {:.1f}, lệch {:.2f} / {:.2f}".format(*map(float, q)), place(*q)) for q in S]
    if w.startswith("sole-pin"):
        F = FR["foot"][:3, :3].T
        return {k: along(P, [k * 5 * F[1], k * 5 * F[1] - 40 * z]) for k in (1, -1)}
    if w in ("roll-26", "roll-back"):
        o = []
        for r, out in ([(r, 0) for r in range(1, 27)] if w == "roll-back" else [(26, d) for d in track(30)]):
            T = pose(hip_roll=float(r))
            o.append((f"nghiêng {r} độ, chốt ra {out} mm", {n: (shift([0, -out, 0]) if n == "roll_arm_pin" else np.eye(4)) @ T[BODY[n]] for n in P}))
        return o
    H, o = FR["hip"][:3, :3].T, []
    if w == "buttock-rim":
        T = pose(hip_roll=15.0)
        for t, M in along(["buttock_rim"], [2.6 * H[2], 2.6 * H[2] - 8 * H[1], 2.6 * H[2] - 8 * H[1] + 45 * (0.6 * H[0] - H[1] - 0.5 * H[2])]):
            o.append((t, {n: T[BODY[n]] @ (M[n] if n in M else np.eye(4)) for n in P}))
        return [("chỗ cuối, nghiêng 15 độ", {n: T[BODY[n]] for n in P})] + o
    if w == "belt-gold":
        return along(P, [(-4, 0, 0), np.array([-4, 0, 0]) + 70 * np.array([-1, 0, 0.3]) / 1.044])
    if w == "leg-on-hip":
        a = 4.9 * H[0]
        return along(P, [a, a - 18 * H[2], a + 1.5 * H[0] - 24 * H[2], a + 1.5 * H[0] - 290 * H[2]])
    if w == "hip-lock":
        c = FR["hip"][:3, 3]
        return [(f"quay {t} độ", {"hip_lock": turn(c, H[0], s * t)}) for s in (1,) for t in range(1, 91)] + [(f"quay 90 độ, ra {d} mm", {"hip_lock": shift(d * H[0]) @ turn(c, H[0], 90)}) for d in track(30)]
    sys.exit(f"DỪNG: path() chưa có đường cho '{w}'")


# ---------------------------------------------------------------- đo
def depth(I, A, B):
    """Lấn sâu (mm) tại các đỉnh của phần giao: khoảng cách tới mặt gần nhất của A và của B, lấy số lớn. Trả về đỉnh và độ sâu."""
    V = np.asarray(I.to_mesh().vert_properties)[:, :3]
    if not len(V):
        return V, np.zeros(0)
    V = V[np.linspace(0, len(V) - 1, min(len(V), 200)).astype(int)]
    w, b = np.zeros(len(V)), bb(I)
    for G in (A, B):
        m = (G ^ box(b[0] - 2, b[1] + 2)).to_mesh()
        t = np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)]
        lo, hi = t.min(1), t.max(1)
        t = t[((lo < b[1] + 1.2) & (hi > b[0] - 1.2)).all(1)]
        if not len(t):
            continue
        d = np.full(len(V), 9.0)
        for q in range(0, len(t), 400):
            c = t[q:q + 400]
            x = np.repeat(V, len(c), 0)
            y = np.tile(c, (len(V), 1, 1))
            d = np.minimum(d, np.linalg.norm(trimesh.triangles.closest_point(y, x) - x, axis=1).reshape(len(V), -1).min(1))
        w = np.maximum(w, d)
    return V, w


def spots(g, D, gap=1.0):
    """Các chỗ chạm rời nhau của vùng g: tâm, cỡ, thể tích, lấn sâu; D = [(đỉnh, độ sâu)] của depth()."""
    B = [bb(q) for q in g.decompose() if vol(q) > 1e-4]
    o = []
    for b in B:
        near = [q for q in o if meet(q, b, gap)]
        o = [q for q in o if not any(q is r for r in near)] + [np.array([np.min([b[0], *(q[0] for q in near)], 0), np.max([b[1], *(q[1] for q in near)], 0)])]
    V, d = (np.concatenate([q[k] for q in D]) for k in (0, 1))
    return [dict(centre=np.round(b.mean(0), 1).tolist(), size=np.round(b[1] - b[0], 2).tolist(), mm3=round(vol(g ^ box(b[0], b[1])), 3), depth_mm=round(float(np.max(d[((V > b[0] - 0.01) & (V < b[1] + 0.01)).all(1)], initial=0)), 3)) for b in o]


def measure(states, moving, fixed, G, hooks=()):
    """states: [(nhãn, {mảnh: 4x4})]; G: khối ở tư thế của bước. Trả về danh sách cặp chạm quá LIMIT, mỗi cặp có vùng chạm trong toạ độ mảnh có ngàm."""
    B = {n: bb(G[n]) for n in (*moving, *fixed)}
    R, rec = {}, {}
    same = lambda S, x, y: y in S and np.allclose(S[x], S[y])
    for k, (tag, S) in enumerate(states):
        g, b = {}, {}
        for n, M in S.items():
            if np.allclose(M[:3, :3], np.eye(3)):
                b[n] = B[n] + M[:3, 3]
            else:
                c = np.array([[B[n][p, 0], B[n][q, 1], B[n][r, 2]] for p in (0, 1) for q in (0, 1) for r in (0, 1)]) @ M[:3, :3].T + M[:3, 3]
                b[n] = np.array([c.min(0), c.max(0)])
        L = list(S)
        for j, x in enumerate(L):
            for y in (*L[j + 1:], *fixed):
                if y in S and L.index(y) < j or same(S, x, y):
                    continue
                q = b.get(y, B[y])
                if not meet(b[x], q):
                    continue
                for n in (x, y):
                    if n in S and n not in g:
                        g[n] = move(G[n], S[n])
                gx, gy = g[x], g.get(y, G[y])
                if (x, y) not in R:
                    R[x, y] = vol(G[x] ^ G[y]) if meet(B[x], B[y]) else 0.0
                I = gx ^ gy
                e = vol(I) - R[x, y]
                if e > 0.005:
                    r = rec.setdefault((x, y), dict(max=0.0, series=[], cut=[]))
                    r["series"].append((k, round(e, 4)))
                    if e > r["max"]:
                        r["max"], r["at"] = e, tag
                    if e > 0.01:
                        h = y if y in hooks and x not in hooks else x                  # toạ độ của mảnh có ngàm, không thì của mảnh đi
                        r["on"] = h
                        r["cut"].append((k, move(I, np.linalg.inv(S[h])) if h in S else I, move(gy if h == x else gx, np.linalg.inv(S[h])) if h in S else (gx if h == y else gy)))
    o = []
    for (x, y), r in rec.items():
        if r["max"] <= LIMIT:
            C = sorted(r["cut"], key=lambda c: -vol(c[1]))[:4]
            o.append(dict(pair=[x, y], extra_mm3=round(r["max"], 3), at=r["at"], depth_mm=round(max([float(depth(c, G[r["on"]], f)[1].max(initial=0)) for _, c, f in C], default=0), 3), small=True))
            continue
        U = m3.Manifold.batch_boolean([c for _, c, _ in r["cut"]], m3.OpType.Add)
        if R[x, y] > 0.001 and x not in states[0][1]:
            U = U - (G[x] ^ G[y])
        C = r["cut"]
        C = [C[q] for q in sorted({*np.linspace(0, len(C) - 1, min(len(C), 14)).astype(int)})]
        D = [depth(c, G[r["on"]], f) for _, c, f in C]
        o.append(dict(pair=[x, y], extra_mm3=round(r["max"], 3), at=r["at"], rest_mm3=round(R[x, y], 3), on=r["on"], depth_mm=round(max(float(q[1].max(initial=0)) for q in D), 3),
                      first_state=r["series"][0][0], last_state=r["series"][-1][0], positions=len(r["series"]), spots=spots(U, D), region=U))
    return o, {k: (v, 2 * v / (G[k[0]] ^ G[k[1]]).surface_area()) for k, v in R.items() if v > LIMIT}


def setup(i):
    """Khối của mọi mảnh ở tư thế của bước i (mảnh đi đứng yên ở chỗ cuối)."""
    s, F = STEPS[i], obstacles(i)
    G = {n: solid(n) for n in (*s["parts"], *F)}
    if q := s.get("pose_deg"):
        T = pose(**q)
        ref = np.linalg.inv(T[BODY[s["parts"][0]]])
        for n in F:
            M = ref @ T[BODY[n]]
            if not np.allclose(M, np.eye(4)):
                G[n] = move(G[n], M)
    if NAME.get(i) == "leg-join":
        G["slide_wire"] = wire_bend(1.7)
    return G, F


def straight(P, F, G, d):
    a, b = np.array([bb(G[n]) for n in P]), np.array([bb(G[n]) for n in F])
    lo, hi = b[:, 0].min(0), b[:, 1].max(0)
    ways = [min((hi[k] - q[0][k]) / d[k] if d[k] > 1e-6 else (lo[k] - q[1][k]) / d[k] if d[k] < -1e-6 else 1e9 for k in range(3)) for q in a]
    return [(f"{s:g} mm", {n: shift(s * d) for n in P}) for s in track(max(ways))]


def run(i):
    low()
    f = TMP / f"step-{i:03d}.json"
    if f.exists():
        return i, "có sẵn"
    s = STEPS[i]
    P = s["parts"]
    G, F = setup(i)
    hooks = {q["part"] for q in s.get("snap", [])}
    if NAME.get(i) == "wire-eye":                                                                    # dây bật vào khuyên: mỗi vị trí một khối dây uốn khác nhau
        o = []
        for x in np.arange(0.1, 1.71, 0.1):
            w = wire_bend(x)
            o += [(round(vol(w ^ G[n]) - vol(G["slide_wire"] ^ G[n]), 3), n, round(float(x), 1)) for n in F if meet(bb(w), bb(G[n]))]
        top = {}
        for v, n, x in o:
            if v > 0.005 and v > top.get(n, (0,))[0]:
                top[n] = (v, x)
        res, rest, n = [dict(pair=["slide_wire", k], extra_mm3=v, at=f"lệch {x} mm", small=v <= LIMIT) for k, (v, x) in top.items()], {}, 17
        for r in res:
            r.update(on="slide_wire", depth_mm=None, spots=[])
    else:
        W = path(i)
        if isinstance(W, dict):                                                    # chốt đế: thử hai chiều, giữ chiều thông
            T = {k: measure(w, P, F, G, hooks) for k, w in W.items()}
            k = min(T, key=lambda k: sum(r["extra_mm3"] for r in T[k][0]))
            (res, rest), W, note = T[k], W[k], f"chiều rút dọc bàn chân: {'trước' if k > 0 else 'sau'}"
        else:
            W = W or straight(P, F, G, exact(s["way_out_world"]))
            (res, rest), note = measure(W, P, F, G, hooks), None
        n = len(W)
    reg = {}
    for r in res:
        if "region" in r:
            m = r.pop("region").to_mesh()
            reg["|".join(r["pair"]) + "|v"], reg["|".join(r["pair"]) + "|t"] = np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)
    if reg:
        np.savez_compressed(TMP / f"region-{i:03d}.npz", **reg)
    f.write_text(json.dumps(dict(i=i, positions=n, obstacles=len(F), contacts=res, rest={"|".join(k): [round(v, 3), round(t, 3)] for k, (v, t) in rest.items()}, note=None if NAME.get(i) == "wire-eye" else note), ensure_ascii=False), encoding="utf-8")
    return i, [(r["pair"], r["extra_mm3"], r.get("depth_mm"), len(r.get("spots", []))) for r in res if not r.get("small")]


def dodge(i):
    """Chỗ chạm không phải ngàm: ở mỗi vị trí còn chạm, thử lệch ngang và nghiêng nhẹ xem có vị trí nào thông không (tay người không đi đúng một đường thẳng). Trả về độ lệch nhỏ nhất đủ thông."""
    low()
    f = SUB / f"dodge-{i:03d}.json"
    if f.exists():
        return i, json.loads(f.read_text(encoding="utf-8"))
    s, (G, F) = STEPS[i], setup(i)
    P, d = s["parts"], exact(s["way_out_world"])
    H = {q["part"] for q in s.get("snap", [])}
    res = [r for r in json.loads((TMP / f"step-{i:03d}.json").read_text(encoding="utf-8"))["contacts"] if not r.get("small")]
    bad = [r["pair"] for r in res if not kind(i, r)[0].startswith(("ngàm", "gân", "mặt"))]
    hooked = {frozenset(r["pair"]) for r in res} - {frozenset(p) for p in bad}
    u = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    c = np.mean([bb(G[n]).mean(0) for n in P], 0)
    B = {n: bb(G[n]) for n in F}
    rest = {(a, b): vol(G[a] ^ G[b]) if meet(bb(G[a]), B[b]) else 0.0 for a in P for b in F}
    fit = {frozenset(p) for p in s.get("press_fit", [])}

    def extra_at(M, stop=LIMIT):
        top = 0.0
        for a in P:
            g = move(G[a], M)
            q = bb(g)
            for b in F:
                if frozenset((a, b)) not in hooked and meet(q, B[b]):
                    e = vol(g ^ G[b]) - rest[a, b]
                    top = max(top, e / 3 if frozenset((a, b)) in fit else e)       # gân ép được phép bẹp thêm chút ít
                    if top > stop:
                        return top
        return top
    need, stuck = [], []
    for x in np.arange(0.1, 8.01, 0.1):
        if extra_at(shift(x * d)) <= LIMIT:
            continue
        ok = None
        for r in (0.05, 0.1, 0.15, 0.2, 0.3):
            for t in np.radians(np.arange(0, 360, 45)):
                if extra_at(shift(x * d + r * (np.cos(t) * u + np.sin(t) * w))) <= LIMIT:
                    ok = dict(shift_mm=r)
                    break
            if ok:
                break
            for k in (u, w, d):
                for a in (0.5, -0.5, 1, -1):
                    if extra_at(shift(x * d) @ turn(c, k, a * r / 0.15)) <= LIMIT:
                        ok = dict(tilt_deg=round(abs(a * r / 0.15), 2))
                        break
                if ok:
                    break
            if ok:
                break
        if ok:
            need.append(dict(at_mm=round(float(x), 1), **ok))
        else:                                                                       # còn chạm: phần còn lại nhỏ nhất khi lệch 0-0,15 mm
            left = min(extra_at(shift(x * d + r * (np.cos(t) * u + np.sin(t) * w)), 9) for r in (0, 0.05, 0.1, 0.15) for t in np.radians(np.arange(0, 360, 45) if r else [0]))
            stuck.append(dict(at_mm=round(float(x), 1), left_mm3=round(left, 3)))
    r = dict(step=i, pairs=bad, touching_positions=len(need) + len(stuck), free_with=need, still_touching=stuck)
    f.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    return i, r


def kind(i, r):
    """Xếp loại một chỗ chạm quá LIMIT: (loại, có giải thích được không)."""
    s, p = STEPS[i], frozenset(r["pair"])
    H = [q for q in s.get("snap", []) if q["part"] == r["on"]]
    if r["depth_mm"] is not None and r["depth_mm"] < 0.02:
        return "mặt trụ đa giác của STL lăn lên nhau (lấn dưới 0,02 mm)", True
    if not s["ok"] and any(p == frozenset(c[:2]) and r["extra_mm3"] <= c[2] + 0.03 for c in s["contacts"]):
        return "chạm nhẹ researcher đã khai", True
    rib = p in map(frozenset, s.get("press_fit", []))
    if H and all(p in map(frozenset, q["overlap_between"]) for q in H if "overlap_between" in q) and r["depth_mm"] <= max(q["bend_mm"] for q in H) + 0.06 and not (rib and sum(c["depth_mm"] > 0.15 for c in r["spots"]) > len(H)):      # cặp vừa có ngàm vừa có gân ép: chỉ được sâu quá mức gân ở đúng số ngàm đã kể
        return "ngàm có tên trong bước", True
    if rib and (r["depth_mm"] or 0) <= 0.15:
        return "gân ép có tên trong bước", True
    if r["extra_mm3"] < 0.1 and r["depth_mm"] is not None and r["depth_mm"] < 0.1:
        return "chạm rất nhẹ, chưa ai khai (dưới 0,1 mm³ và lấn dưới 0,1 mm)", True
    return "không có trong hồ sơ", False


def sunk(q):
    """Cặp chồng sẵn ở chỗ cuối của một bước mà không phải chốt ép: không có tên trong danh sách ép, hoặc chồng nhiều hơn mức của ép (mảnh nằm sai chỗ)."""
    o = []
    for k, (v, t) in q["rest"].items():
        _, vmax, tmax = WHY.get(frozenset(k.split("|")), (None, 0, 0))
        if v > vmax or t > tmax:
            o.append(dict(pair=k.split("|"), in_place_mm3=v, thick_mm=t))
    return o


# ---------------------------------------------------------------- hướng rời của từng mảnh khi đã lắp xong
BONES = {"pelvis_frame", "hip_yoke", "thigh_bone", "knee_block", "shin_bone", "ankle_cross", "foot_riser"}      # xương: mảnh nào bị xương chặn (trực tiếp hoặc qua mảnh khác) thì không rời được
FRAME = dict(thigh="knee", knee_block="knee", shin="leg", ankle_cross="ankle", foot="foot", yoke="hip", flange="hip", pitch_horn="hip", pitch_link="hip", front_slide="knee", slide_wire="knee", servo_knee="knee", horn_knee="knee", rod_knee="knee",
             **{f"{a}_ankle_{b}": "leg" for a in ("servo", "horn", "rod") for b in ("upper", "lower")})
WAYS = ("ra ngoài", "vào trong", "ra trước", "ra sau", "lên", "xuống")
PLAY = (0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.4)
FULL = [n for n in MAN if n != "stand_plug"] + ["R_" + n for n, p in MAN.items() if p["module"] != "leg" and n not in MID]
full = lambda n: [m for m in FULL if m != "stand_tube"] + [n] if n == "stand_plug" else FULL      # nút đế chỉ có khi robot rời đế
first_step = lambda n: next((i for i, s in enumerate(STEPS) if n in s["parts"]), None)
SPLINE = {"knee_horn", "waist_horn", "roll_horn", "pitch_horn", "ankle_horn_upper", "ankle_horn_lower"}      # đĩa servo vẽ đặc ở lỗ trục: hướng ngang không đo được


def way_out(n):
    i = first_step(n)
    if i is None:
        return None
    if "way_out_world" in STEPS[i]:
        return exact(STEPS[i]["way_out_world"])
    H = FR["hip"][:3, :3].T
    return dict(buttock_rim=H[2], belt_gold=np.array([-1.0, 0, 0]), hip_lock=H[0]).get(n)


@functools.cache
def snaps():
    """{cặp mảnh: (mảnh có ngàm, vùng ngàm chạm trên đường lắp)} của mọi bước có ngàm; toạ độ chỗ cuối."""
    o = {}
    for i, s in enumerate(STEPS):
        f = TMP / f"region-{i:03d}.npz"
        H = {q["part"] for q in s.get("snap", [])}
        if not H or not f.exists():
            continue
        z = np.load(f)
        for c in json.loads((TMP / f"step-{i:03d}.json").read_text(encoding="utf-8"))["contacts"]:
            if not c.get("small") and c["on"] in H and NAME.get(i) not in ("upper-aside", "lower-aside") and s["group"] != "service":
                k = "|".join(c["pair"])
                o[frozenset(c["pair"])] = (c["on"], m3.Manifold(m3.Mesh(z[k + "|v"].astype(np.float32), z[k + "|t"].astype(np.uint32))))
    return o


@functools.cache
def snags():
    """[(cặp, mảnh đi, hướng rời)] của các chỗ chạm nhẹ: khi kéo theo đúng hướng đó, chỗ này không được tính là vật giữ."""
    o = []
    for i, s in enumerate(ORDER):
        for c in json.loads((TMP / f"step-{i:03d}.json").read_text(encoding="utf-8"))["contacts"]:
            if not c.get("small") and not kind(i, c)[0].startswith(("ngàm", "gân", "mặt")):
                o.append((frozenset(c["pair"]), next(p for p in c["pair"] if p in s["parts"]), exact(s["way_out_world"])))
    return o


def crop(A, C):
    """Phần của A và C có thể chạm nhau khi A đi tối đa 1,4 mm về bất kỳ hướng nào, và phần giao sẵn (mm³)."""
    p, q = bb(A), bb(C)
    c = box(np.maximum(p[0], q[0]) - 1.6, np.minimum(p[1], q[1]) + 1.6)
    x, y = A ^ c, C ^ c
    return x, y, vol(x ^ y)


near = functools.lru_cache(400)(lambda a, b: crop(solid(a), solid(b)))


def hold(n):
    """Sáu hướng của khung toạ độ mảnh và đường rời: cái gì chặn n; lần theo chuỗi mảnh phải đi cùng cho tới khi gặp xương. Lần 1 như in ra, lần 2 bỏ mọi ngàm mà n tham gia."""
    low()
    SN, SG = snaps(), snags()
    cut = {}
    for k, (h, U) in SN.items():
        if n in k:
            cut[h] = cut[h] + U if h in cut else U
    plain = {h: solid(h) - U for h, U in cut.items()}
    ALL = full(n)
    B = {m: bb(solid(m)) for m in ALL}
    R = FR.get(FRAME.get(BODY[n], ""), np.array([[-1.0, 0, 0], [0, 1, 0], [0, 0, 1]]))[:3, :3].T
    D = {w: s * R[k] for k in range(3) for w, s in ((WAYS[2 * k], 1), (WAYS[2 * k + 1], -1))}
    if (v := way_out(n)) is not None:
        D["đường rời"] = v
    out, bare = {}, {}                                                              # bare: cặp đã bỏ ngàm, dùng lại cho mọi hướng
    for w, d in D.items():
        r = []
        for G in ({}, plain):
            def pair(a, b):
                if a not in G and b not in G:
                    return near(a, b)
                if (a, b) not in bare:
                    bare[a, b] = crop(G.get(a) or solid(a), G.get(b) or solid(b))
                return bare[a, b]

            def stops(a):
                """{mảnh chặn a: đi được bao nhiêu mm}"""
                o = {}
                for b in ALL:
                    if b != a and any(p == {a, b} and (w if a == m else -w) @ d > 0.97 for p, m, w in SG):
                        continue
                    if b == a or not meet(np.array([np.minimum(B[a][0], B[a][0] + 1.4 * d), np.maximum(B[a][1], B[a][1] + 1.4 * d)]), B[b]):
                        continue
                    x, y, e = pair(a, b)
                    for s in PLAY:
                        if vol(x.translate((s * d).tolist()) ^ y) - e > 0.02:
                            o[b] = s
                            break
                return o
            S = stops(n)
            seen, todo, bone, by = {n}, [n], None, {}
            while todo and not bone:
                a = todo.pop(0)
                T = S if a == n else stops(a)
                bone = next((b for b in T if b.removeprefix("R_") in BONES), None)
                for b in [bone] if bone else T:
                    if b not in seen:
                        seen.add(b)
                        by[b] = a
                        todo.append(b)
            chain = [bone] if bone else []                                          # n <- ... <- xương
            while chain and chain[0] in by:
                chain.insert(0, by[chain[0]])
            r.append(dict(held=bool(bone), chain=chain, stopped_by=dict(sorted(S.items(), key=lambda q: q[1])), moves_with=None if bone else sorted(seen - {n})))
        out[w] = dict(by="hình khối" if r[1]["held"] else "ngàm" if r[0]["held"] else "ma sát", printed=r[0], without_snaps=r[1])
    return n, out


def run_hold(n):
    f = SUB / f"hold-{n}.json"
    if not f.exists():
        f.write_text(json.dumps(hold(n)[1], ensure_ascii=False), encoding="utf-8")
    return n, {w: q["by"] for w, q in json.loads(f.read_text(encoding="utf-8")).items() if q["by"] != "hình khối"}


# ---------------------------------------------------------------- phép thử thêm
def worst(P, F, W, G=None):
    G = G or {n: solid(n) for n in (*P, *F)}
    return [dict(pair=r["pair"], extra_mm3=r["extra_mm3"], at=r["at"], depth_mm=r.get("depth_mm")) for r in measure(W, P, F, G)[0] if not r.get("small")]


def travel(P, F, d, far=3.0, tol=LIMIT):
    """Nhóm P (ngàm như in ra) đi theo hướng d được bao nhiêu mm thì vướng F, và vướng cái gì."""
    G = {n: solid(n) for n in (*P, *F)}
    B = {n: bb(g) for n, g in G.items()}
    near = [(a, b, vol(G[a] ^ G[b]) if meet(B[a], B[b]) else 0.0) for a in P for b in F if meet(np.array([np.minimum(B[a][0], B[a][0] + far * d), np.maximum(B[a][1], B[a][1] + far * d)]), B[b])]
    for s in np.arange(0.05, far + 0.01, 0.05):
        for a, b, v in near:
            if meet(B[a] + s * d, B[b]) and vol(G[a].translate((s * d).tolist()) ^ G[b]) - v > tol:
                return dict(free_mm=round(float(s) - 0.05, 2), stopped_by=[a, b])
    return dict(free_mm=f"quá {far:g}", stopped_by=None)


def escape(P, step=0.05, deg=0.25, out=2.5, cap=60000):
    """Loang từ chỗ cuối trên lưới 6 chiều (0,05 mm; 0,25 độ quanh tâm nhóm), xa trước: P có ra khỏi robot đã xong mà không uốn ngàm không? Vị trí trống = mọi cặp chồng thêm không quá LIMIT (cặp gân ép: gấp ba)."""
    E = [n for n in full(P[0]) if n not in P]
    B = {n: bb(solid(n)) for n in (*P, *E)}
    fit, pairs = {frozenset(p) for s in STEPS for p in s.get("press_fit", [])}, []
    c = np.mean([B[n].mean(0) for n in P], 0)
    for a in P:
        for b in E:
            if meet(B[a], B[b], out + 0.5):
                x = solid(a) ^ box(B[b][0] - out - 0.5, B[b][1] + out + 0.5)
                y = solid(b) ^ box(B[a][0] - out - 0.5, B[a][1] + out + 0.5)
                if vol(x) > 0 and vol(y) > 0 and x.min_gap(y, out) < out:
                    x, y = x.simplify(0.003), y.simplify(0.003)
                    pairs.append([a, b, x, y, vol(x ^ y), LIMIT * (3 if frozenset((a, b)) in fit else 1)])
    turns = {}

    def block(q):
        M = shift(np.array(q[:3]) * step)
        if any(q[3:]):
            if q[3:] not in turns:
                turns[q[3:]] = turn(c, [1, 0, 0], q[3] * deg) @ turn(c, [0, 1, 0], q[4] * deg) @ turn(c, [0, 0, 1], q[5] * deg)
            M = M @ turns[q[3:]]
        for k, (a, b, x, y, v, t) in enumerate(pairs):
            if vol(move(x, M) ^ y) - v > t:
                pairs.insert(0, pairs.pop(k))                                       # cặp hay chặn nhất hỏi trước
                return b
        return None
    o = (0,) * 6
    seen, heap, best, by, turned = {o}, [(0.0, o)], (0.0, o), {}, 0
    ways = [tuple(s if j == k else 0 for j in range(6)) for k in range(6) for s in (1, -1)]
    while heap and len(seen) < cap:
        _, k = heapq.heappop(heap)
        for m in ways:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen:
                continue
            seen.add(q)
            if b := block(q):
                by[b] = by.get(b, 0) + 1
                continue
            d = float(np.linalg.norm(q[:3])) * step
            best, turned = max(best, (d, q)), max(turned, *map(abs, q[3:]))
            if d >= out:
                return dict(parts=P, out=True, shift_mm=np.round(np.array(q[:3]) * step, 2).tolist(), turn_deg=(np.array(q[3:]) * deg).tolist(), positions=len(seen))
            heapq.heappush(heap, (-d, q))
    return dict(parts=P, out=False, every_way_tried=not heap, largest_shift_mm=round(best[0], 2), largest_turn_deg=turned * deg, positions=len(seen), stopped_by=sorted(by, key=by.get, reverse=True)[:5])


def sweep(parts, q0, q1, n):
    """Đổi tư thế với các mảnh đã lắp: phần giao thêm giữa các khâu so với tư thế thẳng."""
    top = {}
    P = [p for p in parts if p in BODY]
    B0 = {p: bb(solid(p)) for p in P}
    rest = {}
    for t in np.linspace(0, 1, n):
        q = {k: q0.get(k, 0) + (q1.get(k, 0) - q0.get(k, 0)) * t for k in {*q0, *q1}}
        T = pose(**q)
        G = {p: move(solid(p), T[BODY[p]]) for p in P}
        B = {p: bb(g) for p, g in G.items()}
        for a in range(len(P)):
            for b in range(a):
                x, y = P[a], P[b]
                if BODY[x] == BODY[y] or not meet(B[x], B[y]) or np.allclose(T[BODY[x]], T[BODY[y]]):
                    continue
                if (x, y) not in rest:
                    rest[x, y] = vol(solid(x) ^ solid(y)) if meet(B0[x], B0[y]) else 0.0
                I = G[x] ^ G[y]
                e = vol(I) - rest[x, y]
                if e > LIMIT and depth(I, G[x], G[y])[1].max() >= 0.02 and e > top.get((x, y), (0,))[0]:
                    top[x, y] = (round(e, 3), {k: round(float(v), 1) for k, v in q.items()})
    return [dict(pair=list(k), extra_mm3=v[0], at=v[1]) for k, v in top.items()]


def extra(k):
    low()
    f = EXT / f"extra-{k}.json"
    if f.exists():
        return k, json.loads(f.read_text(encoding="utf-8"))
    if k.startswith("ban"):                                                        # mối ghép không có bước riêng: tìm hướng rời thông nhất trong sáu hướng
        P, F, fr = {"ban-hip_well": (["hip_well"], ["thigh_shell_outer", "arch_side_out", "thigh_slot"], "hip"), "ban-waist_horn": (["waist_horn"], ["waist_servo"], None),
                    "ban-roll_horn": (["roll_horn"], ["roll_servo"], None), "ban-roll_crank_pin": (["roll_crank_pin"], ["roll_horn", "roll_servo"], None), "ban-roll_link": (["roll_link"], ["roll_horn", "roll_crank_pin", "roll_servo"], None),
                    "ban-pitch_horn": (["pitch_horn"], ["pitch_servo"], "hip"), "ban-pitch_crank_pin": (["pitch_crank_pin"], ["pitch_horn", "pitch_servo"], "hip"), "ban-pitch_link": (["pitch_link"], ["pitch_horn", "pitch_crank_pin", "pitch_servo"], "hip")}[k]
        R = (FR[fr] if fr else np.diag([-1.0, 1, 1, 1]))[:3, :3].T
        o = {w: worst(P, F, straight(P, F, {n: solid(n) for n in (*P, *F)}, s * R[j])) for j in range(3) for w, s in ((WAYS[2 * j], 1), (WAYS[2 * j + 1], -1))}
        w = min(o, key=lambda w: sum(c["extra_mm3"] for c in o[w]))
        r = dict(part=P[0], best_way=w, contacts=o[w], ok=not o[w])
    elif k == "khoa-hong":                                                         # vòng khoá hông: giữ dọc trục, giữ quay, đĩa hông chỉ vào được khi đã khoá
        H, c = FR["hip"][:3, 0], FR["hip"][:3, 3]
        L = lambda t, x=0.0: move(solid("hip_lock"), shift(x * H) @ turn(c, H, t))
        v = lambda g, n: round(vol(g ^ solid(n)), 3)
        r = dict(locked_pull_0_2mm=v(L(0, 0.2), "hip_flange"), open_pull_0_2mm=v(L(90, 0.2), "hip_flange"), locked_axial_play_mm=round(max(float(x) for x in np.arange(0, 0.31, 0.01) if v(L(0, x), "hip_flange") <= 0.02), 2),
                 bump_over_plate_mm3={t: v(L(t), "thigh_bone") for t in (2, 5, 10, 45, 90, 120, -45, -90, -120)}, disc_against_open_ring=v(L(90), "hip_disc"), disc_lets_ring_turn_deg=max(t for t in np.arange(0, 5.1, 0.25).tolist() if v(L(t), "hip_disc") <= 0.02))
    elif k == "doi-chung":                                                         # bỏ tư thế mà bước yêu cầu: công cụ phải báo chạm, nếu không thì phép đo không nhạy
        r = {}
        for i in (NO["front-carbon"], NO["shin-half-out"]):
            P, F = STEPS[i]["parts"], obstacles(i)
            G = {n: solid(n) for n in (*P, *F)}
            r[f"bước {i} ở tư thế thẳng"] = [dict(pair=c["pair"], extra_mm3=c["extra_mm3"], at=c["at"]) for c in measure(straight(P, F, G, exact(STEPS[i]["way_out_world"])), P, F, G)[0] if not c.get("small")]
    elif k == "ma-sat":                                                            # mảnh không có gì chặn: đi được bao xa mới chạm vật khác, và có độ dôi nào giữ không
        r = {}
        for n in MAN:
            f0 = SUB / f"hold-{n}.json"
            if not f0.exists():
                continue
            for w, q in json.loads(f0.read_text(encoding="utf-8")).items():
                if q["by"] != "ma sát" or w == "đường rời" or (n in SPLINE and w != "lên"):
                    continue
                P = [n, *q["printed"]["moves_with"]]
                R = FR.get(FRAME.get(BODY[n], ""), np.array([[-1.0, 0, 0], [0, 1, 0], [0, 0, 1]]))[:3, :3].T
                d = R[WAYS.index(w) // 2] * (1 if WAYS.index(w) % 2 == 0 else -1)
                F, far, by = [m for m in full(n) if m not in P], None, None
                G = {m: solid(m) for m in (*P, *F)}
                B = {m: bb(G[m]) for m in (*P, *F)}
                rest = {}
                for x in np.arange(0, 40.1, 0.5):
                    for a in P:
                        for b in F:
                            if meet(B[a] + x * d, B[b], 0.001):
                                v = vol(G[a].translate((x * d).tolist()) ^ G[b])
                                if x == 0:
                                    rest[a, b] = v
                                elif v - rest.get((a, b), 0) > 0.05 and not far:
                                    far, by = float(x), b
                    if far:
                        break
                r.setdefault(n, []).append(dict(way=w, moves_with=q["printed"]["moves_with"], free_travel_mm=far, then_stopped_by=by, press_in_place_mm3=round(sum(v for v in rest.values()), 3),
                                                gap_mm=round(min(float(G[a].min_gap(G[b], 1.0)) for a in P for b in F if meet(B[a], B[b], 1.0)), 3)))
    elif k == "luon-thanh":                                                        # ách treo trên thanh đẩy trên: trượt được từ đâu tới đâu, các bước sau có làm được ở mọi chỗ treo không
        a, b = (np.array(KIN["rods"]["ankle_rod_upper"][q]) for q in ("ball_on_horn", "ball_on_foot"))
        up, Y, C = (a - b) / np.linalg.norm(a - b), "servo_clamp_mid", ["ankle_horn_upper", "ankle_ball_pin_upper"]
        rd, cup = ["ankle_rod_upper", "ankle_cup_upper_horn"], "ankle_cup_upper_foot"
        go = lambda F, s: worst([Y], F, [(f"{t:g} mm", {Y: shift(t * up)}) for t in np.arange(s * 0.25, s * 90, s * 0.25)])
        free = lambda F, s: next((float(t - s * 0.25) for t in np.arange(s * 0.25, s * 90, s * 0.25) if any(vol(solid(Y).translate((t * up).tolist()) ^ solid(n)) - vol(solid(Y) ^ solid(n)) > LIMIT for n in F)), None)
        lo, hi = free([*rd, cup], -1), free([*rd, cup], 1)
        r = dict(note="0 = chỗ cuối của ách; số âm = ách tụt xuống phía chén bàn chân (mm dọc thanh)", yoke_free_mm=[lo, hi], stopped_below_by=go([*rd, cup], -1)[:2], stopped_above_by=go([*rd, cup], 1)[:2])
        for name, P, F, d, far in (("foot_cup_clip", [cup], [*rd, Y], exact(STEPS[NO["rod-foot-cup"]]["way_out_world"]), 40), ("rod_on_crank", [*rd, cup, Y], C, exact(STEPS[NO["rod-crank"]]["way_out_world"]), 30)):
            H, o = {q["part"] for q in STEPS[NO["rod-foot-cup" if P == [cup] else "rod-crank"]]["snap"]}, {}
            for t in sorted({lo, *np.arange(np.ceil(lo), hi + 0.01, 2.0).tolist(), 0.0, hi}):
                G = {n: solid(n) for n in (*P, *F)}
                G[Y] = G[Y].translate((t * up).tolist())
                hit, rest = measure([(f"{s:g} mm", {n: shift(s * d) for n in P}) for s in track(far)], P, F, G, H)
                o[f"{t:g}"] = [(c["pair"], c["extra_mm3"], c["depth_mm"]) for c in hit if not c.get("small") and Y in c["pair"]] + [(list(k), round(v, 3), "chồng sẵn ở chỗ cuối") for k, (v, _) in rest.items() if Y in k]
            r[name] = dict(what="chạm của ách khi ách treo ở từng chỗ; rỗng = thông", touching={t: b for t, b in o.items() if b}, tried=list(o))
        e1 = np.cross(up, [1, 0, 0]) / np.linalg.norm(np.cross(up, [1, 0, 0]))
        e2, touch = np.cross(up, e1), []
        over = lambda s, v: max(vol(solid(n).translate((s * up + v).tolist()) ^ solid(Y)) for n in rd)
        for s in np.arange(0.25, 95, 0.25):
            if (v := over(s, 0 * up)) > 0.001:
                q = next(((q, t) for q in (0.05, 0.1, 0.15, 0.2, 0.3, 0.4) for t in range(0, 360, 30) if over(s, q * (np.cos(np.radians(t)) * e1 + np.sin(np.radians(t)) * e2)) <= 0.001), None)
                touch.append(dict(at_mm=float(s), mm3=round(v, 3), free_when_moved_aside_mm=q and q[0], towards_deg=q and q[1]))
        r["bare_rod_through_yoke"] = dict(what="bước rod-yoke, đo tới 0,001 mm³: chỗ nào chạm, lệch ngang bao nhiêu thì hết chạm", touching=touch)
        r["back_to_place_with_crank"] = worst([Y], [*rd, cup, *C], [(f"{t:g} mm", {Y: shift(t * up)}) for t in np.arange(lo, hi + 0.01, 0.25)])
        both = [*rd, cup]
        r["old_order_both_cups_first"] = worst(both, [Y], [(f"{s:g} mm", {n: shift(s * up) for n in both}) for s in np.arange(0.25, 100, 0.25)])
    elif k == "thao-servo":                                                        # tháo servo khi gối và đùi còn lắp cả giáp; giáp ống chân, cổ chân, bàn chân đã gỡ: để nguyên nắp và váy gối, rồi gỡ hai mảnh đó trước
        frame = {*FIXED[NO["yoke-in"]], *STEPS[NO["yoke-in"]]["parts"], "servo_clamp_top"}
        foot = set().union(*(s["parts"] for s in ORDER if s["group"] == "A ankle, foot")) - frame
        have, low_rod = {*FIXED[NO["shin-half-out"]]} - foot, STEPS[NO["lower-crank"]]["parts"]
        assert frame <= have
        off = [(q, NO[q], STEPS[NO[q]]["parts"], None) for q in ("clamp-top", "service-yoke", "service-upper")] + [("service-lower, crank and rod still on it", NO["service-lower"], ["ankle_servo_lower", *low_rod], None), ("lower-crank", NO["lower-crank"], low_rod, None), ("service-lower", NO["service-lower"], ["ankle_servo_lower"], None)]
        r = dict(still_mounted=sorted(have - frame))
        for case, L in (("cap_and_skirt_left_on", off), ("cap_then_skirt_off_first", [(n, first_step(n), [n], FR["knee"][:3, 1]) for n in ("knee_cap", "knee_skirt")] + off)):
            o, gone = {}, set()
            for name, i, P, d in L:
                F = [n for n in have if n not in gone and n not in P]
                G = {n: solid(n) for n in (*P, *F)}
                W = straight(P, F, G, d) if d is not None else path(i) or straight(P, F, G, exact(STEPS[i]["way_out_world"]))
                o[name] = [dict(pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"], at=c["at"], kind=kind(i, c)[0], explained=kind(i, c)[1]) for c in measure(W, P, F, G, {q["part"] for q in STEPS[i].get("snap", [])})[0] if not c.get("small")]
                if "still on it" not in name:                                       # phép thử cùng tay quay chỉ là cách khác, không gỡ thật
                    gone |= set(P)
            r[case] = dict(works=all(c["explained"] for v in o.values() for c in v), steps=o)
    elif k == "giap-dui":                                                          # thigh_spear: ra được trước tiên khi robot đã xong; có khoá hai vỏ đùi với nhau không
        S, O, N = ["thigh_spear"], STEPS[NO["outer-shell"]]["parts"], STEPS[NO["inner-shell"]]["parts"]
        F = [n for n in FULL if n not in S] + ["R_" + n for n in MAN if MAN[n]["module"] == "leg"]
        d = {q: exact(STEPS[NO[q]]["way_out_world"]) for q in ("spear", "outer-shell", "inner-shell")}
        G = {n: solid(n) for n in (*S, *F)}
        C = [c for c in measure(straight(S, F, G, d["spear"]), S, F, G, set(S))[0]]
        r = dict(spear_off_finished_robot=[dict(pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"], small=c.get("small", False), spots=c.get("spots")) for c in C])
        R = FR["knee"][:3, :3].T
        W = {w: s * R[j] for j in range(3) for w, s in ((WAYS[2 * j], 1), (WAYS[2 * j + 1], -1))}
        for name, P, Q, own in (("outer_shell_from_inner", O, N, "outer-shell"), ("inner_shell_from_outer", N, O, "inner-shell")):
            r[name] = {w: dict(with_spear=travel(P, [*Q, *S], v), without_spear=travel(P, Q, v)) for w, v in {**W, "đường rời": d[own]}.items()}
        T = [n for n in (*FIXED[NO["spear"]],) if n not in O]
        r["outer_shell_off_the_thigh"] = dict(with_spear=travel(O, [*T, *S], d["outer-shell"], tol=0.3), without_spear=travel(O, T, d["outer-shell"], tol=0.3), note="ngưỡng 0,3 mm³ để bỏ qua chỗ chạm nhẹ đã khai của bước này")
    elif k.startswith("thoat-"):                                                   # tìm mọi đường thoát ngàm trong 6 chiều (đi và xoay)
        r = escape(ESCAPE[k[6:]])
    else:
        i, q0, q1, n = POSES[k]
        r = dict(after_step=i, start=q0, end=q1, positions=n, contacts=sweep(sorted({*FIXED[i], *STEPS[i]["parts"]}), q0, q1, n))
        r["ok"] = not r["contacts"]
    f.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    return k, r


def poses():
    """Đổi tư thế giữa hai bước liền nhau (pose_deg khác nhau) và quanh bước buttock-rim (tự nghiêng hông 15 độ): {tên: (sau bước nào, từ, tới, số vị trí)}."""
    q = [s.get("pose_deg", {}) for s in ORDER]
    J = [(i - 1, q[i - 1], q[i]) for i in range(1, len(ORDER)) if q[i] != q[i - 1]]
    b = NO["buttock-rim"]
    J += [(b - 1, {}, dict(hip_roll=15)), (b, dict(hip_roll=15), {})]
    return {f"tu-the-sau-{i}": (i, u, v, 13 if "knee" in {*u, *v} else 10) for i, u, v in J}


POSES = poses()
ESCAPE = {"spear": ["thigh_spear"], "vo-ngoai": STEPS[NO["outer-shell"]]["parts"], "vo-trong": STEPS[NO["inner-shell"]]["parts"], "roll_cover": ["roll_cover"], "rear_plate": ["rear_plate"], "stand_plug": ["stand_plug"], "knee_barrel": ["knee_barrel"]}
EXTRA = [f"ban-{n}" for n in ("hip_well", "waist_horn", "roll_horn", "roll_crank_pin", "roll_link", "pitch_horn", "pitch_crank_pin", "pitch_link")] + ["luon-thanh", "thao-servo", "giap-dui", "khoa-hong", "doi-chung", "ma-sat", *POSES, *(f"thoat-{n}" for n in ESCAPE)]


def tmp():
    """Thư mục số đo của các bước; trong đó thư mục của hold, dodge; trong đó thư mục của extra."""
    h = hashlib.sha256(json.dumps([FIXED, PATH_SOURCE], ensure_ascii=False).encode())
    for f in sorted((LB / "stl").glob("*.stl")) + [LB / n for n in ("kinematics.json", "build-order.json", "manifest.json")]:
        h.update(f.name.encode() + f.read_bytes())
    for f in (solid, exact, pose, rod, crank, obstacles, track, along, wire_bend, path, depth, spots, measure, setup, straight, run):
        h.update(inspect.getsource(f).encode())
    D = [CACHE / h.hexdigest()[:12]]
    for L in ((kind, dodge, way_out, snaps, snags, crop, hold), (travel, escape, sweep, poses, extra)):
        for f in L:
            h.update(inspect.getsource(f).encode())
        D.append(D[-1] / h.hexdigest()[:12])
    return D


TMP, SUB, EXT = tmp()


def pool(f, todo):
    low()
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(f, todo):
            print(*r, flush=True)


def merge():
    at_ = lambda n: dict(step=TMP, hold=SUB, extra=EXT)[n.split("-")[0]] / f"{n}.json"
    rd = lambda n: json.loads(at_(n).read_text(encoding="utf-8"))
    HELD = [n for n in MAN if n not in BONES]
    lack = [n for n in (*(f"step-{i:03d}" for i in range(len(STEPS))), *(f"hold-{n}" for n in HELD), *(f"extra-{k}" for k in EXTRA)) if not at_(n).exists()]
    if lack:
        sys.exit(f"DỪNG: còn {len(lack)} phép đo chưa chạy, chưa gộp: {lack[:12]}")
    J = [rd(f"step-{i:03d}") for i in range(len(STEPS))]
    ST, hooks, light, bad, deep, under = [], [], [], [], [], []
    for i, (s, q) in enumerate(zip(STEPS, J)):
        C = []
        deep += [dict(step=i, **d) for d in sunk(q)]
        for c in q["contacts"]:
            if c.get("small"):
                under.append(dict(step=i, pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"], named_by_researcher=set(c["pair"]) == set(s["between"] or []) or any(h["part"] in c["pair"] for h in s.get("snap", []))))
                continue
            k, ok = kind(i, c)
            sp = [p for p in c["spots"] if p["mm3"] > 0.005 and p["depth_mm"] >= 0.02]
            e = dict(pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"], at=c["at"], kind=k, places=len(sp), place_centres=[p["centre"] for p in sp], place_depths_mm=[p["depth_mm"] for p in sp])
            if k.startswith("ngàm"):
                B = [h for h in s["snap"] if h["part"] == c["on"]]
                e.update(hook_on=c["on"], bend_named_mm=max(h["bend_mm"] for h in B))
                hooks.append(dict(step=i, pair=c["pair"], places=len(sp), hooks_named=len(B), depth_mm=c["depth_mm"], bend_named_mm=e["bend_named_mm"]))
            if k.startswith("chạm") or not ok:
                f = SUB / f"dodge-{i:03d}.json"
                e["dodge"] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
                light.append(dict(step=i, name=s["step"], in_researcher_file=k.startswith("chạm nhẹ"), **{x: e[x] for x in ("pair", "extra_mm3", "depth_mm", "at", "dodge")}))
            if not ok:
                bad.append(dict(step=i, pair=c["pair"], extra_mm3=c["extra_mm3"], depth_mm=c["depth_mm"]))
            C.append(e)
        res = "không làm được theo đúng số thứ tự" if any(o["step"] == i for o in ODD) else "thông" if not C else "chạm, giải thích được" if all(kind(i, c)[1] for c in q["contacts"] if not c.get("small")) else "chạm, KHÔNG có trong hồ sơ"
        res = "mảnh nằm chồng lên mảnh khác ở chỗ cuối" if sunk(q) else res
        note = NOTES.get(NAME.get(i)) or q["note"]
        ST.append(dict(step=i, group=s["group"], name=s["step"], onto=BASE[i], obstacles=q["obstacles"], positions=q["positions"], path=PATH_SOURCE.get(i, "way_out_world"), result=res,
                       researcher=dict(ok=s["ok"], worst_overlap_mm3=s["worst_overlap_mm3"], between=s["between"]), contacts=C, small_mm3=max([c["extra_mm3"] for c in q["contacts"] if c.get("small")], default=0), overlap_in_place={k: v for k, (v, _) in q["rest"].items()}, **({"note": note} if note else {})))
    HD = {n: rd(f"hold-{n}") for n in HELD}
    zone = lambda n: "ống chân" if BODY[n] == "shin" and MAN[n]["kind"] == "shell" else "vòng cổ chân" if n.startswith("ankle_ring") else "đùi" if n.startswith(("thigh_", "arch_", "hip_well")) else "chậu" if MAN[n]["module"] != "leg" and MAN[n]["kind"] == "shell" or n == "roll_cover" else None
    row = lambda n: {w: q["by"] + ("" if q["by"] == "ma sát" else " (" + " <- ".join((q["without_snaps"] if q["by"] == "hình khối" else q["printed"])["chain"][1:]) + ")") for w, q in HD[n].items()}
    armour = {z: {n: row(n) for n in HD if zone(n) == z} for z in ("đùi", "ống chân", "vòng cổ chân", "chậu")}
    loose = {n: dict(ways=v, what=MAN[n]["what"]) for n, v in rd("extra-ma-sat").items()}
    free = [n for n, v in loose.items() if any(w["free_travel_mm"] is None or w["free_travel_mm"] > 2 for w in v["ways"]) and MAN[n]["kind"] == "shell"]
    snap_only = {n: [w for w, q in HD[n].items() if q["by"] == "ngàm"] for n in HD if any(q["by"] == "ngàm" for q in HD[n].values())}

    pat = re.compile(r"screw|glue|tapp|thread|filler|\bnuts?\b|\bM\d(\.\d)?\b|epoxy|adhesive|cement", re.I)
    ban = [n for n, p in MAN.items() if pat.search(n + " " + p["what"])] + [i for i, s in enumerate(STEPS) if pat.search(s["step"])]
    X = {k: rd(f"extra-{k}") for k in EXTRA}
    first = {n: next((i for i, s in enumerate(ORDER) if n in s["parts"] or BASE[i] == n), None) for n in MAN}
    main_unit = UNITS["pelvis_frame"]
    order = dict(part_types=len(MAN), parts_in_robot=sum(p["copies"] for p in MAN.values()), stl_files=len(list((LB / "stl").glob("*.stl"))), types_in_finished_unit=len(main_unit), not_placed=sorted(set(MAN) - main_unit), mounted_twice=[o for o in ODD if o["what"].startswith("mảnh đã nằm")],
                 names_unknown=sorted({n for s in STEPS for n in s["parts"]} - set(MAN)), order_faults=[o for o in ODD if not o["what"].startswith("mảnh đã nằm")], never_named_in_a_step=[n for n in MAN if not any(n in s["parts"] for s in ORDER)], first_step=first, words_for_screw_or_glue=ban)
    turned = {k: X[k] for k in POSES}
    main, side = ST[:len(ORDER)], ST[len(ORDER):]
    L = [q for q in light if q["step"] < len(ORDER)]
    count = dict(steps=len(main), order_faults=len(ODD), clear=sum(s["result"] == "thông" for s in main), with_named_snap=len({h["step"] for h in hooks if h["step"] < len(ORDER)}), press_rib_only=sum(bool(q["contacts"]) and all(c["kind"].startswith("gân") for c in q["contacts"]) for q in main), polygon_only=sum(bool(q["contacts"]) and all(c["kind"].startswith("mặt") for c in q["contacts"]) for q in main),
                 light_contacts_declared=len({q["step"] for q in L if q["in_researcher_file"]}), notes_undeclared_tiny=len(L) - sum(q["in_researcher_file"] for q in L) - sum(b["step"] < len(ORDER) for b in bad), unexplained=len({b["step"] for b in bad}), sunk_in_place=len(deep), extra_steps=len(side), extra_steps_clear_or_explained=sum(q["result"] in ("thông", "chạm, giải thích được") for q in side))
    R = dict(what=f"Phát lại độc lập {len(ORDER)} bước lắp thân dưới VPII, ba bước tháo servo cổ chân và nút đế, trên STL như in ra (ngàm không uốn sẵn)", tool="docs/vipla/tools/lower-body/check_assembly.py", input_sha256_12=TMP.name, numbering="số bước đếm từ 0, đúng chỉ số trong 'order' của build-order.json; đếm từ 1 thì cộng thêm 1. Sau bước cuối là ankle_servo_service (3 bước) và stand_plug_when_off_the_stand (1 bước)",
             passed=not bad and not deep and not order["order_faults"] and order["not_placed"] == ["stand_plug"] and not ban and not order["mounted_twice"] and not order["names_unknown"] and all(v["ok"] for v in turned.values()),
             rule="đạt = mọi bước thông, hoặc chỗ chạm là ngàm / gân ép có tên trong bước, hoặc chạm nhẹ researcher đã khai; chạm chưa ai khai mà dưới 0,1 mm³ và lấn dưới 0,1 mm chỉ là ghi chú (notes_undeclared)", limit_mm3=LIMIT, counts=count, unexplained=bad, sunk_in_place=deep, notes_undeclared=[{k: q[k] for k in ("step", "name", "pair", "extra_mm3", "depth_mm", "at")} for q in light if not q["in_researcher_file"] and dict(step=q["step"], pair=q["pair"], extra_mm3=q["extra_mm3"], depth_mm=q["depth_mm"]) not in bad],
             under_limit=dict(what=f"chồng thêm 0,005-{LIMIT} mm³: dưới ngưỡng đo, bước vẫn tính là thông; deep = lấn từ 0,1 mm trở lên; named_by_researcher = cặp này có trong bước (chỗ chồng lớn nhất, hoặc mảnh có ngàm)", deep=[u for u in under if (u["depth_mm"] or 0) >= 0.1], all=under),
             reported_ok_but_over_limit=[dict(step=q["step"], part=STEPS[q["step"]]["parts"][0], researcher_mm3=q["researcher"]["worst_overlap_mm3"], extra_mm3=max([c["extra_mm3"] for c in q["contacts"]], default=0), depth_mm=max([c["depth_mm"] for c in q["contacts"]], default=0),
                                              press_already_in_place_mm3=q["overlap_in_place"], kind=sorted({c["kind"] for c in q["contacts"]}) or ["chỉ là gân ép có sẵn ở chỗ cuối, trên đường không thêm"]) for q in ST if q["researcher"]["ok"] and (q["researcher"]["worst_overlap_mm3"] or 0) > LIMIT],
             light_contacts=light, hooks=hooks, order=order, rod_through_yoke=X["luon-thanh"], thigh_spear=X["giap-dui"], ankle_servo_service=dict(steps=side[:3], with_other_parts_still_mounted=X["thao-servo"]), stand_plug=side[3], hip_lock=X["khoa-hong"], control=X["doi-chung"], joins_without_own_step={k[4:]: v for k, v in X.items() if k.startswith("ban-")}, pose_changes=turned,
             escape=dict(how="loang từ chỗ cuối trên lưới 0,05 mm và 0,25 độ, 6 chiều, ngàm như in ra, robot đã xong; out = ra xa 2,5 mm; every_way_tried = đã thử hết, không còn chỗ trống nào khác", **{k[6:]: v for k, v in X.items() if k.startswith("thoat-")}),
             hold=dict(how="mỗi mảnh đẩy tối đa 1,4 mm theo sáu hướng của khung toạ độ khâu và theo đường rời; 'hình khối' = còn bị chặn khi đã bỏ mọi ngàm của mảnh đó, 'ngàm' = chỉ ngàm chặn, 'ma sát' = không gì chặn (trong ngoặc: chuỗi mảnh chặn, tới xương)", armour=armour, friction_only_can_leave=free, friction_only=loose, snap_only_ways=snap_only,
                       no_way_out_blocked_only_by_snap=[n for n in HD if "đường rời" in HD[n] and HD[n]["đường rời"]["by"] == "hình khối"]), not_checked=NOT_CHECKED, steps=ST)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    print(R["passed"], count, bad, {k: v for k, v in order.items() if k != "first_step"}, free, sep="\n")


NOTES = {"rod-yoke": "Thanh trần (mới có chén tay quay) cọ ách khi gần ra hết; lệch ngang bao nhiêu thì hết chạm: rod_through_yoke.bare_rod_through_yoke.", "rod-foot-cup": "Ách trượt tự do trên thanh: giữ ách cách đầu dưới của thanh, nếu không ách chắn chén bàn chân (rod_through_yoke.foot_cup_clip).",
         "service-yoke": "Lời của bước không nói phải gỡ gì trước. Chân còn lắp gối thì phải gỡ knee_cap, rồi knee_skirt, rồi servo_clamp_top; để nguyên thì vướng (ankle_servo_service.with_other_parts_still_mounted).", "service-lower": "Ra được khi tay quay dưới đã gỡ, và cả khi tay quay với thanh còn nằm trên servo (ankle_servo_service.with_other_parts_still_mounted)."}      # theo tên ngắn trong NAMED
NOT_CHECKED = ["Chỗ cho ngón tay và dụng cụ, lực bấm, độ bền, dây điện, sai số in, co ngót.", "Ngàm uốn thật: chỉ so độ lấn đo được với độ uốn researcher khai, không tính lại biến dạng.", "Mảnh rời ra theo đường chéo hoặc vừa trượt vừa xoay: chỉ tìm cho các mảnh ở mục escape, các mảnh khác thì chưa.",
               "Hai bên gối và hai cổ chân chuyển động sau khi lắp: thuộc phép kiểm chuyển động."]


if __name__ == "__main__":
    EXT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["steps"]:
        pool(run, [int(x) for x in sys.argv[2:]] or range(len(STEPS)))
    elif sys.argv[1:2] == ["hold"]:
        pool(run_hold, sys.argv[2:] or [n for n in MAN if n not in BONES])
    elif sys.argv[1:2] == ["extra"]:
        pool(extra, sys.argv[2:] or EXTRA)
    elif sys.argv[1:2] == ["dodge"]:
        pool(dodge, [int(x) for x in sys.argv[2:]])
    else:
        merge()

"""Tập 3 "The Body": trạng thái của mọi mảnh, máy quay, đèn ở từng khung hình. Chỉ dùng numpy, chạy ngoài Blender được để soát.
Mọi mốc viết bằng giây của bài "Người gác thành phố" (120 BPM). Đổi nhạc thì chỉ đổi T() bằng tệp mốc: {"neo": [[giây kịch bản, giây bài mới], ...]}.

    env/venv/Scripts/python.exe -X utf8 docs/vipla/tools/body/plan.py      in bảng cú khớp và soát"""
import json
import os
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[4]
CACHE, EP = ROOT / "env/cache/whole-robot/drawings", ROOT / "env/cache/ep3"
FPS, END = 30, 116.0
_neo = json.loads(pathlib.Path(os.environ["EP3_MOC"]).read_text(encoding="utf-8"))["neo"] if os.environ.get("EP3_MOC") else [[0, 0], [1, 1]]
_a, _b = np.array(_neo, float).T


def T(t):
    """Giây kịch bản -> giây phim."""
    i = min(max(np.searchsorted(_a, t, "right") - 1, 0), len(_a) - 2)
    return _b[i] + (t - _a[i]) * (_b[i + 1] - _b[i]) / (_a[i + 1] - _a[i])


fr = lambda t: int(round(T(t) * FPS))                                # khung 0 = giây 0
NF = fr(END)
PT = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))
MOD = {p["name"]: p["module"] for p in json.loads((ROOT / "docs/vipla/armors/Tusker/vpii-modular/whole-robot/manifest.json").read_text(encoding="utf-8"))["parts"]}
J = json.loads((EP / "poses.json").read_text(encoding="utf-8"))
BODY, EX = J["body"], json.loads((EP / "exits.json").read_text(encoding="utf-8"))
NAMES = [n for n in PT if n != "stand_tube"]
OBJ = [(s, n) for n in NAMES for s in (("L", "R") if PT[n]["copies"] == 2 else ("L",))]
IX = {k: i for i, k in enumerate(OBJ)}
MIR = np.diag([-1.0, 1, 1, 1])
rng = np.random.default_rng(7)
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def tr(v):
    X = np.eye(4)
    X[:3, 3] = v
    return X


def rot(v, deg, c=(0, 0, 0)):
    v = np.array(v, float) / np.linalg.norm(v)
    a, K = np.radians(deg), np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    X = np.eye(4)
    X[:3, :3] += np.sin(a) * K + (1 - np.cos(a)) * K @ K
    return tr(c) @ X @ tr(-np.array(c, float))


# ---------------------------------------------------------------- hình học
_pts = EP / "pts.npz"
if not _pts.exists():                                                 # điểm mẫu của từng khối, để soát khung hình và xếp chỗ chờ
    o = {}
    for n in PT:
        v = np.load(CACHE / f"mesh/{n}.npz")["v"].astype(float)
        o[n] = np.concatenate([v[:: max(1, len(v) // 240)], [v.min(0), v.max(0)]]).astype(np.float32)
    np.savez(_pts, **o)
_z = np.load(_pts)
PTS = {n: _z[n][:-2].astype(float) for n in PT}
LO, HI = {n: _z[n][-2].astype(float) for n in PT}, {n: _z[n][-1].astype(float) for n in PT}
MID = {n: (LO[n] + HI[n]) / 2 for n in PT}
SIZE = {n: float((HI[n] - LO[n]).max()) for n in PT}

# ---------------------------------------------------------------- cụm lắp: (giây khớp, các mảnh, tuỳ chọn). Mảnh có hai bản thì hai bên cùng khớp, trừ tay.
HIP = [(28.5, "pelvis_frame"), (28.75, "waist_servo waist_horn"), (28.875, "waist_key"), (29.0, "roll_servo roll_horn roll_crank_pin roll_link"), (29.125, "roll_cover"),
       (29.375, "hip_yoke bearing_pitch_out bearing_pitch_in spacer_pitch bearing_roll_rear bearing_roll_front spacer_roll roll_arm_pin"), (29.5, "roll_shaft roll_key"), (29.625, "pitch_servo pitch_horn pitch_crank_pin pitch_link"),
       (29.75, "pitch_cover"), (29.875, "pitch_shaft pitch_arm_pin"), (30.0, "hip_flange flange_pin_3 flange_pin_2"), (30.25, "hip_drum"), (30.375, "belt_liner"),
       (30.5, "buttock_rim buttock_shell"), (30.75, "rear_plate stand_plug"), (30.875, "front_cover"), (31.0, "crotch_strut crotch_plate"), (31.5, "belt_white"), (31.75, "belt_gold")]
LEG = [("L", 34.0, "hip_lock", dict(turn=90)), ("L", 35.5, "hip_disc", {}), ("R", 37.0, "hip_lock", dict(turn=90)), ("R", 37.5, "hip_disc", {})]
TOR = [(38.25, "t_waist_ring"), (38.5, "t_chest_core"), (38.75, "t_neck_yaw_servo t_neck_flange"), (38.875, "t_neck_key"), (39.0, "t_shoulder_pitch_servo t_shoulder_horn t_shoulder_wires t_shoulder_flange"), (39.125, "t_shoulder_key"), (39.25, "t_drum"),
       (39.5, "t_abdomen_core t_crunch_servo t_side_rod t_side_piston t_crunch_horn t_crunch_flange t_crunch_wires t_crunch_pin_3 t_crunch_pin_2"), (39.75, "t_crunch_lock_ring t_crunch_cover_disc"), (39.875, "t_crunch_pin t_crunch_pin_key t_crunch_key"),
       (40.0, "t_waist_flange t_waist_wires t_waist_pin_3 t_waist_pin_2"), (40.25, "t_neck_strut_l1 t_neck_strut_r1 t_neck_strut_l2 t_neck_strut_r2 t_neck_sleeve"), (40.5, "t_abdomen_side"), (40.75, "t_waist_filler"), (41.0, "t_waist_hose t_hose_sleeve"), (41.25, "t_arch_lip"), (41.5, "t_lower"),
       (42.75, "t_spine_cover"), (43.25, "t_spine_lower"), (43.75, "t_spine_screen"), (44.25, "t_spine_upper"), (45.5, "t_spine_wire"), (46.5, "t_back"),
       (48.0, "t_breast"), (48.5, "t_collar"), (48.75, "t_cheek t_cheek_disc"), (49.0, "t_belly_1"), (49.125, "t_shoulder_label t_side_badge"), (49.25, "t_sternum t_sternum_pin t_sternum_sleeve t_sternum_sleeve_low"),
       (50.5, "t_waist_lock_ring t_waist_cover_disc"), (51.0, "t_belly_3"), (51.5, "t_belly_2")]
ARM = [(52.5, "a_yoke a_shoulder_pin_3 a_shoulder_pin_2"), (52.75, "a_shoulder_roll_servo a_roll_horn a_roll_wires a_roll_flange a_roll_key"), (53.0, "a_upper_arm a_roll_pin_3 a_roll_pin_2"), (53.125, "a_roll_ring a_roll_disc"),
       (53.25, "a_arm_lower a_elbow_servo a_elbow_key a_elbow_flange"), (53.5, "a_forearm a_elbow_pin_3 a_elbow_pin_2 a_wrist_servo a_wrist_key a_elbow_cheek"), (53.625, "a_elbow_ring a_elbow_disc"), (53.75, "a_twist_clip a_upper_rear"), (53.875, "a_wrist_post a_hand"),
       (54.0, "a_elbow_drum a_elbow_back"), (54.125, "a_fore_piston a_fore_rod_1 a_fore_rod_2"), (54.25, "a_fore_inner"), (54.25, "a_fore_outer"), (54.375, "a_cuff a_elbow_ring_out a_elbow_ring_in"), (54.5, "a_fore_front"), (54.625, "a_fore_strip a_fore_vent"), (54.75, "a_elbow_hose"), (54.875, "a_shoulder_cover"),
       (55.0, "a_blade_low"), (55.125, "a_uarm_front"), (55.125, "a_uarm_rear"), (55.25, "a_uarm_gold a_uarm_cylinder a_hand_back a_knuckle_plate"), (56.5, "a_cap a_cap_lid a_cap_roller a_cap_pin_front a_cap_pin_rear a_cap_groove_pin"), (64.0, "a_blade_tip")]
_arm = {k: q for k, q in enumerate(q for _, q in ARM)}
_join = lambda *k: " ".join(_arm[i] for i in k)
ARM_R = [(68.5, _join(0, 1, 2, 3)), (69.0, _join(4, 5, 6, 7)), (69.5, _join(8, 9, 10)), (70.0, _join(11, 14)), (70.0, _join(12, 13, 15, 16)), (70.5, _join(17, 19)), (70.5, _join(20, 21)), (71.0, _join(22)), (72.0, _join(18, 23))]
HEAD = [(76.75, "h_neck_post h_neck_pin_3 h_neck_pin_2 h_pitch_flange h_pitch_pin_3 h_pitch_pin_2"), (77.5, "h_skull h_neck_pitch_servo h_pitch_key"), (78.0, "h_pitch_ring h_pitch_disc"), (78.5, "h_neck_cheek"), (79.0, "h_neck_rear h_neck_hose_l h_neck_hose_r"),
        (80.5, "h_visor"), (82.0, "h_helmet"), (82.5, "h_side_panel_l h_neck_plate"), (82.5, "h_side_panel_r"), (83.0, "h_rear_panel h_rear_vent"), (83.25, "h_rear_band_l"), (83.25, "h_rear_band_r"), (83.5, "h_ear_disc_l"), (83.5, "h_ear_disc_r"), (84.0, "h_crown_strip"),
        (85.5, "h_neck_ring h_neck_disc"), (86.0, "h_neck_front"), (86.25, "h_jaw h_jaw_lip h_chin_plate"), (86.5, "h_jaw_cap_l"), (90.0, "h_jaw_cap_r")]
SHOULDER = [(74.5, "a_shoulder_ring a_shoulder_disc")]
# hướng rút của cụm (mặc định: của mảnh lớn nhất trong cụm)
WAY = {"pelvis_frame": (0, 0, 1), "hip_yoke": (0, 0, -1), "hip_flange": (-1, -0.1, 0.2), "t_chest_core": (0, 0, 1), "t_waist_ring": (0, 0, 1), "t_abdomen_core": (0, 1, 0), "t_neck_sleeve": (0, 0, 1), "a_yoke": (-1, 0, 0), "h_neck_post": (0, 0, 1), "h_skull": (0, 0, 1), "h_jaw": (0, 0.9, -0.5), "t_sternum": (0, 1, 0), "a_forearm": (-0.9, -0.1, 0.3), "a_arm_lower": (-0.3, -0.2, -0.9), "a_blade_low": (0.02, -0.41, 0.91)}


def _units():
    U = []
    add = lambda sides, t, q, ch, **k: U.append(dict(sides=sides, t=t, parts=[p for p in q.split() if p in PT], ch=ch, **k))
    for t, q in HIP + TOR + HEAD:
        q_ = q.split()
        two = [p for p in q_ if PT[p]["copies"] == 2]
        ch = {"h": "hip", "t": "torso"}.get("t" if q_[0].startswith("t_") else "h", "hip") if not q_[0].startswith("h_") else "head"
        if len(two) == len(q_):                                       # cả cụm có hai bản: hai bên là hai cụm riêng, cùng khớp
            add("L", t, q, ch)
            add("R", t, q, ch)
        else:                                                         # cụm có mảnh giữa: đi chung một khối
            add("LR", t, q, ch)
    for s, t, q, k in LEG:
        add(s, t, q, "leg", **k)
    for t, q in ARM:
        add("L", t, q, "arm")
    for t, q in ARM_R:
        add("R", t, q, "arm2")
    for t, q in SHOULDER:
        add("L", t, q, "arm2")
        add("R", t, q, "arm2")
    return U


UNITS = _units()
DOCK = {}
for u in UNITS:
    u["keys"] = [(s, p) for p in u["parts"] for s in u["sides"] if (s, p) in IX]
    u["big"] = max(u["parts"], key=lambda p: SIZE[p] if p not in WAY else 1e3 + SIZE[p])
    d = np.array(WAY.get(u["big"], EX.get(u["big"], (0, 0, 1))), float)
    u["d"] = d / np.linalg.norm(d)
    for k in u["keys"]:
        assert k not in DOCK, ("mảnh có trong hai cụm", k)
        DOCK[k] = u
_miss = [k for k in OBJ if k not in DOCK and MOD[k[1]] != "leg"]
assert not _miss, ("mảnh chưa có chỗ trong lịch lắp", _miss)

# ---------------------------------------------------------------- tư thế theo giây: (giây, {khớp: độ}) ; L, R là tay; eo, đầu dùng chung
BREATH = 0.6
Q = {  # giây: eo, đầu, tay trái (vai trước, vai dang, khuỷu), tay phải
    0: (0, 0, (0, 0, 0), (0, 0, 0)), 57.9: (0, 0, (0, 0, 0), (0, 0, 0)), 59.0: (0, 0, (0, 55, 8), (0, 0, 0)), 60.4: (0, 0, (0, 55, 8), (0, 0, 0)), 61.4: (0, 0, (0, 0, 0), (0, 0, 0)),
    90.5: (0, 0, (0, 0, 0), (0, 0, 0)), 92.5: (0, -24, (0, 6, 0), (0, 6, 0)), 99.0: (0, -24, (0, 6, 0), (0, 6, 0)), 99.9: (0, 26, (0, 6, 0), (0, 6, 0)),
    100.5: (0, 26, (0, 6, 0), (0, 6, 0)), 101.5: (28, 6, (0, 14, 6), (0, 14, 6)), 102.0: (28, 6, (0, 14, 6), (0, 14, 6)), 103.5: (-26, 40, (0, 14, 6), (0, 14, 6)), 104.0: (-26, 40, (0, 14, 6), (0, 14, 6)),
    105.0: (0, 22, (0, 55, 8), (0, 55, 8)), 106.5: (0, 22, (0, 55, 8), (0, 55, 8)), 107.5: (0, 22, (0, 20, 8), (0, 30, 20)), 108.5: (0, 20, (90, 10, 0), (0, 30, 20)), 110.0: (0, 20, (90, 10, 0), (0, 30, 20)),
    111.6: (12, 14, (60, 20, 60), (0, 30, 20)), 116.0: (12, 14, (60, 20, 60), (0, 30, 20))}


def joints(t):
    """Góc khớp ở giây kịch bản t: ({khớp} bên trái, {khớp} bên phải). Mẫu bên phải là gương nên eo và đầu đổi dấu."""
    K = sorted(Q)
    i = min(max(int(np.searchsorted(K, t, "right")) - 1, 0), len(K) - 2)
    u = float(ease((t - K[i]) / (K[i + 1] - K[i])))
    a, b = (np.concatenate([[Q[k][0], Q[k][1]], Q[k][2], Q[k][3]]) for k in (K[i], K[i + 1]))
    w, n, lp, lr, le, rp, rr, re = a + (b - a) * u
    if t > 112:
        lr, rr = lr + BREATH * np.sin((t - 112) * 1.6), rr + BREATH * np.sin((t - 112) * 1.6)
    q = lambda s, p, r, e: dict(waist_yaw=s * w, neck_yaw=s * n, shoulder_pitch=p, shoulder_roll=r, elbow=e)
    return q(1, lp, lr, le), q(-1, rp, rr, re)


# ---------------------------------------------------------------- chỗ đứng tạm của từng cụm lớn, mm (hệ bên trái)
def key(t, K):
    """Nội suy êm giữa các khoá (giây kịch bản, giá trị...)."""
    K = np.array(K, float)
    i = min(max(int(np.searchsorted(K[:, 0], t, "right")) - 1, 0), len(K) - 2)
    return K[i, 1:] + (K[i + 1, 1:] - K[i, 1:]) * ease((t - K[i, 0]) / max(K[i + 1, 0] - K[i, 0], 1e-6))


def slam(t, a, b):
    """0 -> 1, nhanh dần rồi dừng khựng ở b."""
    return float(np.clip((t - a) / (b - a), 0, 1) ** 2.4)


UP_T, UP_H, OUT_A, OUT_L = 62.0, 46.0, 74.0, 44.0


def carrier(s, n, t):
    m = MOD[n]
    if m == "leg":
        a = 32.5 if s == "L" else 36.5
        return np.array([-OUT_L * ease((t - 27.3) / 0.9) * (1 - slam(t, a - 0.4, a)), 0, 0]) if t > 27 else np.zeros(3)
    if t < 37.2 or t > 92 or m == "hip" or BODY[n] == "pelvis":
        return np.zeros(3)
    k = float(ease((t - 37.2) / 0.9))
    up = UP_T * k * (1 - slam(t, 49.55, 50.0))                        # cả thân treo trên eo, hạ xuống ở giây 50
    if m == "arm":
        return np.array([-OUT_A * k * (1 - slam(t, 73.5, 74.0)), 0, up])
    return np.array([0, 0, up + (UP_H * k * (1 - slam(t, 84.5, 85.0)) if m == "head" else 0)])


# ---------------------------------------------------------------- máy quay: cảnh = [(giây, tâm x, y, z, bề cao mm, góc, nâng, lệch phải)]
LENS, SENSOR, ASP = 60.0, 36.0, 16 / 9
SHOTS = [
    [(0, 0, 0, 238, 575, 33, 5, .155), (12, 0, 0, 238, 548, 30, 5, .155), (13.6, 0, 0, 240, 545, 29, 5, .155), (14.5, 0, 0, 306, 850, 27, 5, .145), (26.4, 0, 0, 304, 815, 14, 6, .145), (28.2, 0, 0, 212, 350, 28, 8, .15), (31.9, 0, 0, 212, 335, 29, 8, .15), (33.2, -14, 0, 214, 300, 36, 8, .15), (35.8, -14, 0, 214, 292, 37, 8, .15), (36.4, 14, 0, 214, 300, -30, 8, .175), (37.55, 12, 0, 215, 302, -29, 8, .175), (38.45, 0, 5, 365, 345, 30, 6, .15), (42.0, 0, 5, 365, 330, 33, 6, .15)],
    [(42.0, 0, -10, 385, 330, 170, 5, .15), (47.5, 0, -10, 385, 300, 158, 6, .15)],
    [(47.5, 0, 10, 372, 340, 34, 6, .15), (49.5, 0, 10, 372, 330, 33, 6, .15), (50.3, 0, 8, 322, 330, 31, 6, .15), (51.9, 0, 5, 318, 318, 30, 6, .15), (53.0, -105, 0, 312, 385, 21, 5, .12), (57.6, -105, 0, 312, 372, 23, 5, .12), (58.8, -130, 0, 318, 410, 23, 5, .10), (61.4, -130, 0, 318, 400, 24, 5, .10), (62.8, -168, -20, 322, 290, 40, 4, .18), (66.0, -168, -20, 322, 278, 46, 4, .18), (68.3, 0, 0, 330, 455, 6, 5, .145), (75.6, 0, 0, 330, 440, 1, 5, .145),
     (77.0, 0, 6, 462, 215, 34, 5, .15), (79.4, 0, 6, 462, 208, 32, 5, .15), (80.4, 0, 14, 466, 128, 30, 2, .16), (81.5, 0, 14, 466, 122, 28, 2, .16), (82.4, 0, 6, 462, 200, 28, 5, .15), (84.4, 0, 6, 460, 196, 27, 5, .15), (85.4, 0, 8, 428, 165, 20, 4, .16), (87.0, 4, 10, 425, 150, -26, 3, .20), (89.6, 4, 10, 425, 140, -30, 3, .20), (90.4, 4, 10, 425, 150, -29, 3, .20), (92.0, 0, 0, 242, 580, -14, 4, .15)],
    [(92.0, 0, 0, 240, 560, 27, 4, .155), (100.0, 0, 0, 243, 540, 26, 3, .155)],
    [(100.0, 0, 0, 246, 640, 22, 4, .13), (104.2, 0, 0, 248, 655, 18, 4, .125), (107.0, 0, 0, 248, 640, 24, 3, .125), (111.0, 0, 0, 246, 610, 27, 3, .145), (116.0, 0, 0, 246, 572, 26, 3, .15)],
]
CUTS = [q[0][0] for q in SHOTS[1:]]


def view(az, el):
    a, e = np.radians(az), np.radians(el)
    c, r = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]), np.array([-np.cos(a), -np.sin(a), 0])
    return np.stack([r, np.cross(c, r), c])


def cam(t):
    """(R: phải, lên, về phía mắt; vị trí mắt mm; tâm; bề cao; góc)."""
    q = next(s for s in reversed(SHOTS) if t >= s[0][0] - 1e-6)
    x, y, z, h, az, el, sh = key(t, q)
    az += 0.35 * np.sin(t * 0.9)                                      # tay máy thở nhẹ
    R, D, c = view(az, el), h * ASP * LENS / SENSOR, np.array([x, y, z])
    return R, c - R[0] * sh * h * ASP + R[2] * D, c, h, az


def project(P, t):
    """Điểm mm -> toạ độ khung hình (0..1, gốc trên trái)."""
    R, eye, *_ = cam(t)
    q = (np.asarray(P) - eye) @ R.T
    k = LENS / SENSOR / np.maximum(-q[..., 2], 1)
    return np.stack([0.5 + q[..., 0] * k, 0.5 - q[..., 1] * k * ASP], -1)


# ---------------------------------------------------------------- xếp chỗ chờ: sau lưng, không che nhau, tránh cột chữ
COL = 0.335


def slots(units, t0, solid):
    """Mỗi cụm một chỗ trên khung hình ở giây t0, đặt xa hơn vật chính. solid: điểm mm của những gì đang đứng trong hình."""
    from scipy.ndimage import binary_dilation
    R, eye, c, h, _ = cam(t0)
    G = np.zeros((192, 108), bool)
    q = project(solid, t0)
    ij = np.floor(q * [192, 108]).astype(int)
    ok = ((ij >= 0) & (ij < [192, 108])).all(1)
    G[tuple(ij[ok].T)] = True
    core = binary_dilation(G, iterations=4)
    used = np.zeros_like(core)
    X, Y = np.meshgrid((np.arange(192) + .5) / 192, (np.arange(108) + .5) / 108, indexing="ij")
    D = np.linalg.norm(eye - c)
    for u in sorted(units, key=lambda u: -max(SIZE[p] for p in u["parts"])):
        dep = rng.uniform(70, 170)                                    # mm phía sau
        P = np.concatenate([PTS[p] * ([1, 1, 1] if s == "L" else [-1, 1, 1]) for s, p in u["keys"]])
        m = (P.min(0) + P.max(0)) / 2
        u["mid"] = m
        k = LENS / SENSOR / (D + dep)
        w, hh = np.ptp((P - m) @ R[0]) * k * 1.12 + .008, np.ptp((P - m) @ R[1]) * k * ASP * 1.12 + .014
        a, b = max(1, int(np.ceil(w * 96))), max(1, int(np.ceil(hh * 54)))
        S = np.pad((core * 1 + used * 3).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        i0, i1 = np.clip(np.arange(192) - a, 0, 192), np.clip(np.arange(192) + a + 1, 0, 192)
        j0, j1 = np.clip(np.arange(108) - b, 0, 108), np.clip(np.arange(108) + b + 1, 0, 108)
        hit = (S[np.ix_(i1, j1)] - S[np.ix_(i0, j1)] - S[np.ix_(i1, j0)] + S[np.ix_(i0, j0)]) / ((2 * a + 1) * (2 * b + 1))
        g = project(m + u["at"] + u["d"] * [1 if u["sides"] != "R" else -1, 1, 1] * 40, t0)
        cost = np.hypot((X - g[0]) * ASP, Y - g[1]) * .8 + 9 * hit + 1e3 * ((X - w / 2 < COL) | (X + w / 2 > .985) | (Y - hh / 2 < .07) | (Y + hh / 2 > .97))
        i, j = np.unravel_index(cost.argmin(), cost.shape)
        used[max(0, i - a):i + a + 1, max(0, j - b):j + b + 1] = True
        v = np.array([(X[i, j] - .5) / k, -(Y[i, j] - .5) / ASP / k, -(D + dep)])
        u["slot"] = eye + v @ R
        u["che"] = float(hit[i, j])


CHAP = {"hip": 28.0, "leg": 28.0, "torso": 38.0, "arm": 52.0, "arm2": 68.0, "head": 76.0}
CH_CAM = {"hip": 29.5, "leg": 31.5, "torso": 39.6, "back": 43.0, "front": 48.2, "arm": 54.0, "arm2": 70.0, "head": 80.0, "shoulder": 73.0, "jaw": 86.0, "late": 50.4}
FLY, SLAM = 0.5, 0.17                                                 # giây bay, giây đóng


def build():
    """Mảng trạng thái: M [vật, khung, 4, 4] mm (hệ bên trái, bên phải nhân gương sau), S cỡ, C màu loé (rgb, alpha 1 = tắt), G bản vẽ còn hiện."""
    sys.path.insert(0, str(ROOT / "docs/vipla/tools/lower-body"))
    import pose as K
    N, ts = len(OBJ), (np.arange(NF + 1) / FPS)
    inv = np.interp(ts, [T(x) for x in np.arange(0, END + .01, .05)], np.arange(0, END + .01, .05))      # giây phim -> giây kịch bản
    M = np.empty((N, NF + 1, 4, 4), np.float32)
    S, C, G = np.ones((N, NF + 1), np.float32), np.ones((N, NF + 1, 4), np.float32), np.ones((N, NF + 1), np.float32)
    parts_by = {}
    for i, (s, n) in enumerate(OBJ):
        parts_by.setdefault((s, BODY[n]), []).append(i)
    last, X = None, None
    for f, t in enumerate(inv):
        q = joints(t)
        sig = tuple(round(v, 4) for d in q for v in d.values())
        if sig != last:
            X = [K.pose(q[0]), K.pose(q[1])]
            last = sig
        for (s, b), I in parts_by.items():
            M[I, f] = X[s == "R"][b]
    for i, (s, n) in enumerate(OBJ):
        M[i, :, :3, 3] += np.array([carrier(s, n, t) for t in inv], np.float32)
    rest = M.copy()                                                   # chỗ của mảnh khi đã lắp, cũng là chỗ của bản vẽ
    # --- bung ra ở giây 14, dừng hình, rồi tan
    f0, f1, f2 = fr(14.0), fr(26.45), fr(27.0)
    u = np.zeros(NF + 1)
    a = np.arange(f0, f2 + 1)
    x = (a - f0) / FPS
    u[a] = (1 - np.exp(-x / 0.26)) * (1 + 0.012 * x)
    back = np.clip((a - f1) / (f2 - f1), 0, 1) ** 2.2
    for i, (s, n) in enumerate(OBJ):
        m, g = MID[n], PT[n]["group"]
        c, k, shift = {"leg": ((-60, 0, 115), .30, (24, 0, 14)), "hip": ((0, 0, 225), .34, (0, 0, 24)), "torso": ((0, 0, 320), .40, (0, 0, 66)), "arm": ((-75, 0, 300), .28, (-70, 0, 66)), "head": ((0, 0, 430), .55, (0, 0, 118))}[MOD[n]]
        v = (m - c) * [1, 1.5, .28 if MOD[n] == "leg" else .75]
        e = v * k + np.array(shift, float) * [-1 if MOD[n] == "leg" else 1, 1, 1] + v / max(np.linalg.norm(v), 1) * 36 * {"G": 1, "H": .8, "A": .25, "S": .4, "CK": .55}[g]
        spin = rng.normal(size=3)
        w = u[a] * (1 - back if MOD[n] == "leg" else 1 + 2.6 * back)
        ang = 9 * u[a] * (.4 + .10 * x) * (1 - back if MOD[n] == "leg" else 1 + 3 * back)
        cc = rest[i, a[0], :3, :3] @ m + rest[i, a[0], :3, 3]
        for j, ff in enumerate(a):
            M[i, ff] = tr(e * w[j]) @ rot(spin, ang[j], cc) @ rest[i, ff]
        if MOD[n] != "leg":
            S[i, a] *= 1 - ease((back - .25) / .75)
    # --- ai hiện lúc nào
    leg = np.array([MOD[n] == "leg" for _, n in OBJ])
    S[~leg, : fr(12.0)] = 0
    S[~leg, f2:] = 0
    G[leg] = 0
    for i, (s, n) in enumerate(OBJ):                                  # sau cú bung, nét vẽ của cụm nào chỉ hiện từ chương của cụm đó
        if not leg[i]:
            G[i, fr(12.0): fr({"hip": 27.3, "torso": 37.4, "head": 75.4}.get(MOD[n], 51.6 if s == "L" else 67.2))] = 0
    ICE, HOT, GOLD = (.10, .50, 1.0), (1.0, .42, .08), (1.0, .62, .16)

    def flash(i, f, col, a, n):
        """Loé rồi tắt dần trong n khung. a: 0 mạnh nhất."""
        g = np.arange(max(0, f), min(NF, f + n) + 1)
        k = 1 - (1 - a) * (1 - (g - f) / n) ** 1.6
        q = k < C[i, g, 3]
        C[i, g[q], :3], C[i, g[q], 3] = col, k[q]
    for i, (s, n) in enumerate(OBJ):
        if not leg[i]:
            flash(i, fr(12.0), ICE, .1, 26)
        flash(i, fr(14.0) - 1, ICE, .35, 16)
        if leg[i]:
            flash(i, fr(27.0), HOT, .55, 12)
    # --- từng cụm: hiện ở chỗ chờ, bay, đóng
    ev = []

    def pts_at(I, t):
        f = fr(t)
        return np.concatenate([(PTS[OBJ[i][1]] @ rest[i, f, :3, :3].T + rest[i, f, :3, 3]) * ([1, 1, 1] if OBJ[i][0] == "L" else [-1, 1, 1]) for i in I])
    groups = {}
    for u_ in UNITS:
        t, ch = u_["t"], u_["ch"]
        g = ch if ch != "torso" else "torso" if t < 42 else "back" if t < 47 else "front" if t < 50 else "late"
        g = "shoulder" if t == 74.5 else "jaw" if ch == "head" and t > 85 else g
        groups.setdefault(g, []).append(u_)
    for g, us in groups.items():
        tc = CH_CAM[g]
        born = {"hip": 27.6, "leg": 28.4, "torso": 38.0, "back": 42.0, "front": 47.5, "late": 48.6, "arm": 52.0, "arm2": 68.0, "shoulder": 72.6, "head": 76.2, "jaw": 84.0}[g]
        for u_ in us:
            s0, n0 = u_["keys"][0]
            u_["at"] = carrier(s0, u_["big"], tc) * [1 if s0 == "L" else -1, 1, 1]
        done = [i for i, k in enumerate(OBJ) if leg[i] and k not in DOCK or k in DOCK and DOCK[k]["t"] < tc + 1.2]
        slots(us, tc, pts_at(done, tc))
        for u_ in us:
            sgn = np.array([1 if u_["sides"] != "R" else -1, 1, 1.0])
            d, tt = u_["d"] * sgn, u_["t"]
            m = u_["mid"]                                             # tâm cụm, hệ thế giới thật (đã gương)
            fd, fs, fl = fr(tt), fr(tt - SLAM), fr(tt - SLAM - FLY)
            fb = min(fr(born) + int(rng.integers(0, 9)), fl - 4)
            big = max(SIZE[p] for p in u_["parts"])
            reach = 15 + .25 * big
            sp, ph, sw = rng.normal(size=3), rng.uniform(0, 6), rng.uniform(8, 17)
            cur = lambda f: np.array([1 if u_["sides"] != "R" else -1, 1, 1]) * carrier("L" if u_["sides"] != "R" else "R", u_["big"], inv[f])
            r_ = [rest[IX[k]] for k in u_["keys"]]
            A = np.empty((fd + 1 - fb, 4, 4))
            hold = u_["parts"] == ["h_jaw_cap_r"]
            for j, f in enumerate(range(fb, fd + 1)):
                goal = m + cur(f)                                     # tâm cụm khi lắp xong
                if f >= fs:
                    p, a_ = goal + d * reach * (1 - ((f - fs) / max(fd - fs, 1)) ** 2.4), 0.0
                else:
                    y = f / FPS
                    p0 = u_["slot"] + np.array([0, 0, 1.6 * np.sin(y * 1.7 + ph)])
                    if hold:                                          # mảnh cuối: lơ lửng ngay cạnh hàm, xoay chậm
                        x_ = ease((f - fr(86.6)) / 14)
                        p0 = p0 * (1 - x_) + (goal + d * 24 + [0, 9, 1.2 * np.sin(y * 2)]) * x_
                    v = float(ease((f - fl) / max(fs - fl, 1)))
                    p1 = goal + d * reach
                    pm = (p0 + p1) / 2 + d * 18 + [0, 0, 10]
                    p = (1 - v) ** 2 * p0 + 2 * v * (1 - v) * pm + v * v * p1
                    a_ = (sw + 5 * np.sin(y * 1.1 + ph) + (28 * np.sin(y * 1.3) if hold else 0)) * (1 - v)
                A[j] = tr(p - goal) @ rot(sp, a_, goal)
                if u_.get("turn") and f >= fs - 2:
                    A[j] = A[j] @ rot(d, -90 * 1.0, goal)
            fe = fd
            if u_.get("turn"):                                        # vòng khoá: vào rồi mới xoay một phần tư vòng
                fe = fd + 9
                E_ = [rot(d, -90 * (1 - ease(j / 9)), m + cur(fd + j)) for j in range(1, 10)]
                A = np.concatenate([A, E_])
            for k in u_["keys"]:
                i, X_ = IX[k], MIR if k[0] == "R" else np.eye(4)
                rg = np.arange(fb, fe + 1)
                M[i, rg] = X_ @ A @ X_ @ rest[i, rg].astype(float)
                S[i, fb:] = 1
                S[i, fb: fb + 8] = np.interp(np.arange(8), [0, 5, 7], [.02, 1.06, 1])
                flash(i, fb, ICE, .1, 14)
                flash(i, fe, GOLD if k[1] == "t_spine_wire" else HOT, .25 if k[1] in ("t_spine_wire", "h_jaw_cap_r") else .70 if PT[k[1]]["group"] == "G" else .58, 60 if k[1] == "t_spine_wire" else 14)
                G[i, fr(tt - .05):] = 0
            f_ = fr(tt)
            ev.append(dict(t=round(T(tt), 3), kich_ban=tt, ch=u_["ch"], ben=u_["sides"], ten=u_["big"], manh=len(u_["keys"]), co=round(big, 1), vat=PT[u_["big"]]["group"], p=(m + cur(f_)).round(1).tolist(), d=d.round(3).tolist(), che=round(u_["che"], 2)))
    # đếm mảnh: mảnh chân có sẵn, trừ vòng khoá và đĩa hông
    cnt = np.full(NF + 1, sum(1 for k in OBJ if MOD[k[1]] == "leg" and k not in DOCK))
    for e in ev:
        cnt[fr(e["kich_ban"]):] += e["manh"]
    # điểm nhấn lúc dừng hình
    for t, q, col in ((16.0, "t_breast t_lower", ICE), (18.0, "a_blade_tip a_blade_low", ICE), (20.0, "a_cap", ICE), (22.0, "h_visor h_helmet", ICE), (24.0, "belt_gold a_uarm_gold h_crown_strip t_spine_wire", GOLD)):
        for n in q.split():
            for s in "LR":
                if (s, n) in IX:
                    flash(IX[s, n], fr(t), col, .35, 34)
    for s, t in (("L", 64.35), ("R", 72.2)):                          # vệt sáng chạy dọc kiếm
        flash(IX[s, "a_blade_low"], fr(t - .3), GOLD, .45, 24)
        flash(IX[s, "a_blade_tip"], fr(t), GOLD, .35, 30)
    return dict(M=M, S=S, C=C, G=G, rest=rest, cnt=cnt, ev=sorted(ev, key=lambda e: e["t"]), inv=inv)


# ---------------------------------------------------------------- đèn: (lệch phải, về phía mắt, cao), (rộng, cao), công suất
LIGHTS = [((-150, 450, 950), (900, 500), 520), ((-800, 500, 250), (240, 1300), 370), ((800, 350, 200), (180, 1300), 250), ((100, 1300, 350), (1000, 900), 150), ((-600, -650, 250), (160, 1200), 380), ((600, -650, 250), (160, 1200), 380),
          ((-700, -300, 330), (120, 1100), 760), ((700, -300, 330), (120, 1100), 760)]      # hai đèn cuối: viền sáng của cảnh bức tượng


def light(t):
    """Hệ số công suất của tám đèn."""
    k = np.ones(8)
    k[6:] = 0
    up = float(ease((t - 0.2) / 2.2))
    k *= up
    if t < 12:
        k[:6] *= .48
    if 90.8 < t < 100:
        d = ease((t - 90.8) / 1.6)
        k[:6] *= 1 - d
        k[6:] = d
    if t >= 100:
        k *= 1 + .5 * np.exp(-(t - 100) * 3)
        k[6:] = .5
    return k


SWEEP = [(0.0, -10, 0), (0.6, 0, 0), (1.2, 12, 1), (4.8, 222, 1), (5.6, 226, .55), (6.6, 226, 0), (50.6, 300, 0), (50.9, 300, 1), (51.9, 400, 1), (52.2, 410, 0), (116, 410, 0)]      # dải sáng: giây, cao mm, độ sáng
GLINT = [(0, -1, 0), (80.4, -1, 0), (80.7, -.8, 1), (82.0, .9, 1), (82.3, 1, 0), (98.8, -1, 0), (99.3, -.7, 1), (100.2, .5, 1), (101, .9, 0), (116, .9, 0)]           # vệt lướt trên mặt kính: giây, vị trí ngang, độ sáng


def aim(a, t):
    """Đèn đặt ở a (mm), chiếu về t."""
    z = (np.asarray(a, float) - t) / np.linalg.norm(np.asarray(a, float) - t)
    x = np.cross([0, 0, 1.0], z)
    x /= np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a
    return M


def stage(inv):
    """Máy quay và đèn của từng khung: ma trận (mm) và công suất. Đèn 0–7 theo máy quay, 8 dải sáng, 9 vệt trên kính."""
    F = len(inv)
    Mc, H, Az, Ml, El = np.empty((F, 4, 4)), np.empty(F), np.empty(F), np.empty((10, F, 4, 4)), np.empty((10, F))
    for f, t in enumerate(inv):
        R, eye, c, h, az = cam(t)
        Mc[f] = np.eye(4)
        Mc[f, :3, :3], Mc[f, :3, 3], H[f], Az[f] = R.T, eye, h, az
        g, k = np.array([R[2][0], R[2][1], 0]) / np.linalg.norm(R[2][:2]), light(t)
        base = c * [1, 1, 0]
        for i, ((side, back, up), _, e) in enumerate(LIGHTS):
            Ml[i, f], El[i, f] = aim(base + R[0] * side + g * back + [0, 0, up], base + [0, 0, c[2] * .8]), e * k[i]
        z, e = key(t, SWEEP)
        Ml[8, f], El[8, f] = aim(base + g * 210 + [0, 0, z + 4], base + [0, 0, z]), 34 * e
        head = np.array([0, 27, 420.0 + (carrier("L", "h_skull", t)[2])])
        x, e = key(t, GLINT)
        Ml[9, f], El[9, f] = aim(head + g * 330 + R[0] * x * 260 + [0, 0, 60], head), 9 * e
    return Mc, H, Az, Ml, El


def quats(M):
    from scipy.spatial.transform import Rotation
    q = Rotation.from_matrix(M[..., :3, :3].reshape(-1, 3, 3)).as_quat()[:, [3, 0, 1, 2]].reshape(*M.shape[:2], 4)
    d = np.sign((q[:, 1:] * q[:, :-1]).sum(-1))
    d[d == 0] = 1
    q[:, 1:] *= np.cumprod(d, 1)[..., None]                            # dấu liên tục: nội suy không quay vòng
    return q.astype(np.float32)


if __name__ == "__main__":
    import time
    t0 = time.time()
    A = build()
    n_ = lambda t: int(A["cnt"][fr(t)])
    print(len(OBJ), "vật,", NF, "khung,", len(A["ev"]), "cú khớp; số mảnh ở giây 38, 52, 68, 76, 89, cuối:", n_(37.9), n_(51.9), n_(67), n_(75), n_(89), int(A["cnt"][-1]))
    assert [n_(37.9), n_(51.9), n_(67), n_(75), n_(89), n_(116)] == [270, 354, 412, 474, 508, 509] or print("LƯU Ý: bộ đếm khác kịch bản")
    print("cụm chờ bị che nhiều:", [(e["ten"], e["ben"], e["che"]) for e in A["ev"] if e["che"] > .35])
    mid = np.array([MID[n] for _, n in OBJ])
    at = lambda M: (np.einsum("nfij,nj->nfi", M[..., :3, :3], mid) + M[..., :3, 3]).astype(np.float32)
    Mc, H, Az, Ml, El = stage(A["inv"])
    np.savez(EP / "state.npz", loc=at(A["M"]), quat=quats(A["M"]), rloc=at(A["rest"]), rquat=quats(A["rest"]), S=A["S"], C=A["C"], G=A["G"], cnt=A["cnt"], inv=A["inv"], cam=Mc, cam_h=H, cam_az=Az, lm=Ml, le=El)
    (EP / "events.json").write_text(json.dumps(dict(fps=FPS, frames=NF, cuts=[fr(c) for c in CUTS], obj=OBJ, mid=mid.tolist(), lights=[l[1] for l in LIGHTS], ev=A["ev"]), ensure_ascii=False, indent=0), encoding="utf-8")
    print("đã ghi", EP / "state.npz", round(time.time() - t0, 1), "giây")

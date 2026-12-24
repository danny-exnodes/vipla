"""3D positions of concept features: rays of two pictures, or a picture and the mirrored other side. Writes points.json (robot LEFT side, x < 0)."""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from project import CAM
M = np.diag([-1, 1, 1.])
def ray(v, p):
    P = np.array(CAM["views"][v]["P"]); I = np.linalg.inv(P[:, :3]); d = I @ np.array([*p, 1.])
    d *= np.sign(P[2, :3] @ d); return -I @ P[:, 3], d / np.linalg.norm(d)
SHIFT = np.array([11.6, 0, -2.1])      # fit_yaw.py: where the pelvis stands in "full" relative to the legs (stance "view")
LEG_SIDE = ("hip_drum", "hip_piston", "hip_piston_eye", "hip_rod_front")      # judged with the leg cameras, no shift
def tri(obs, shift=(0, 0, 0)):
    A, b, L = np.zeros((3, 3)), np.zeros(3), []
    for v, p, side in obs:
        o, d = ray(v, p)
        if v == "full": o = o - shift
        if side == "R": o, d = M @ o, M @ d
        Q = np.eye(3) - np.outer(d, d); A += Q; b += Q @ o; L.append((o, Q))
    x = np.linalg.solve(A, b)
    return x, [round(float(np.linalg.norm(Q @ (x - o))), 2) for o, Q in L]
def centre(v, p, shift=(0, 0, 0)):
    o, d = ray(v, p); o = o - shift if v == "full" else o; return o - o[0] / d[0] * d
T = {"belt_cap_low_front": ("belt_white", [("full", (567, 617), "R"), ("side2", (485.5, 614), "L")]),
     "belt_cap_up_front": ("belt_white", [("full", (584, 590), "R"), ("side2", (479, 585), "L")]),
     "belt_cap_low_front_LR": ("belt_white", [("full", (567, 617), "R"), ("full", (687, 619), "L")]),
     "gold_front_low": ("belt_gold", [("full", (563, 613), "R"), ("side2", (487, 614), "L")]),
     "strut_low_outer": ("crotch_strut", [("full", (590, 641), "R"), ("side2", (479, 638), "L")]),
     "strut_up_inner": ("crotch_strut", [("full", (586, 599), "R"), ("side2", (479, 600), "L")]),
     "strut_low_outer_LR": ("crotch_strut", [("full", (590, 641), "R"), ("full", (675.5, 647), "L")]),
     "horn_LR": ("crotch_upper", [("full", (609, 618), "R"), ("full", (662, 621), "L")]),
     "horn_side2": ("crotch_upper", [("full", (609, 618), "R"), ("side2", (473, 621), "L")]),
     "plate_low_corner_LR": ("crotch_lower", [("full", (608, 662), "R"), ("full", (661, 663), "L")]),
     "plate_low_corner_side2": ("crotch_lower", [("full", (608, 662), "R"), ("side2", (476, 650), "L")]),
     "plate_top_corner_LR": ("crotch_lower", [("full", (624, 647), "R"), ("full", (653, 649.5), "L")]),
     "drum_front_LR": ("hip_drum", [("full", (537, 645), "R"), ("full", (697, 643), "L")]),
     "drum_low_LR": ("hip_drum", [("full", (541, 680), "R"), ("full", (703, 692), "L")]),
     "rod_front_up_side2": ("hip_rod_front", [("full", (552, 625), "R"), ("side2", (508, 622), "L")]),
     "rod_front_low_side2": ("hip_rod_front", [("full", (548, 690), "R"), ("side2", (500, 676), "L")]),
     "rod_front_up_LR": ("hip_rod_front", [("full", (552, 625), "R"), ("full", (688, 634), "L")]),
     "piston_up": ("hip_piston", [("full", (585, 679), "R"), ("full", (663, 672), "L")]),
     "piston_eye_LR": ("hip_piston_eye", [("full", (563, 713), "R"), ("full", (673, 725), "L")])}
R = {}
for k, (part, o) in T.items():
    x0, e0 = tri(o); x, e = (x0, e0) if part in LEG_SIDE else tri(o, SHIFT)
    R[k] = dict(part=part, xyz=np.round(x, 1).tolist(), miss_mm=e, ok=max(e) < 1.6, xyz_no_shift=np.round(x0, 1).tolist(), miss_no_shift=e0, seen=[[v, *p, s] for v, p, s in o])
for k, v, p in [("crotch_upper_top_centre", "full", (640, 629.5)), ("crotch_groove_centre", "full", (638, 648)), ("crotch_low_edge", "full", (616, 730)), ("crotch_tip", "full", (582, 739))]:
    R[k] = dict(part="crotch_upper" if "upper" in k else "crotch_lower", xyz=np.round(centre(v, p, SHIFT), 1).tolist(), xyz_no_shift=np.round(centre(v, p), 1).tolist(), miss_mm=None, ok=True, seen=[[v, *p, "C"]], note="ray cut with the symmetry plane x = 0")
if __name__ == "__main__":
    json.dump(R, open(HERE / "points.json", "w"), indent=1)
    for k, r in R.items(): print(f"{k:26s}{r['xyz']} miss {r['miss_mm']}   without shift {r['xyz_no_shift']} {'' if r['ok'] else 'NO MATCH'}")

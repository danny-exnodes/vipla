"""Does the pelvis stand square to the legs in each picture? Fits a yaw and shift of the pelvis in 'full' (side2 and back fixed) from named points."""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from project import CAM
P = {v: np.array(CAM["views"][v]["P"]) for v in ("full", "side2", "back")}
F = {"cap_low": [("full", (567, 617), "R"), ("full", (687.5, 621), "L"), ("side2", (485.5, 614), "L")],
     "strut_low": [("full", (590, 641), "R"), ("full", (675.5, 647), "L"), ("side2", (479, 638), "L")],
     "strut_up": [("full", (586, 599), "R"), ("full", (677, 600), "L"), ("side2", (479, 600), "L")],
     "horn": [("full", (609, 618), "R"), ("full", (662, 621), "L"), ("side2", (473, 621), "L")],
     "plate_low": [("full", (608, 662), "R"), ("full", (661, 663), "L"), ("side2", (476, 650), "L")],
     "groove_centre": [("full", (638.5, 648), "C"), ("side2", (461.5, 648), "C")],
     "arm_line": [("back", (521, 571), "L"), ("back", (610, 571), "R")]}
N = list(F)
def pix(v, p): q = P[v] @ np.r_[p, 1]; return q[:2] / q[2]
def T(par, p, about=(0, 5)):
    a = np.radians(par[0]); x, y = p[0] - about[0], p[1] - about[1]
    return np.array([x * np.cos(a) - y * np.sin(a) + about[0] + par[1], x * np.sin(a) + y * np.cos(a) + about[1], p[2] + par[2]])
def res(q, on):
    par = np.where(on, q[:3], 0); X = q[3:].reshape(-1, 3); r = []
    for n, x in zip(N, X):
        for v, o, s in F[n]:
            p = np.array([{"L": x[0], "R": -x[0], "C": 0}[s], x[1], x[2]])
            r += list((pix(v, T(par, p) if v == "full" else p) - o) / 2.88)
    r += [0.01 * (X[-1][1] + 30), 0.001 * X[5][0]]
    return np.array(r)
out = {}
for name, on in (("square", (0, 0, 0)), ("shift", (0, 1, 1)), ("yaw", (1, 0, 1)), ("yaw+shift", (1, 1, 1))):
    q0 = np.r_[0, 0, 0, np.tile([-20, 30, 260.], len(N))]
    s = least_squares(res, q0, args=(np.array(on),), loss="soft_l1", f_scale=1.0)
    r = res(s.x, np.array(on))[:-2]
    out[name] = dict(yaw_deg=round(float(s.x[0] * on[0]), 2), shift_x=round(float(s.x[1] * on[1]), 2), shift_z=round(float(s.x[2] * on[2]), 2), rms_mm=round(float(np.sqrt((r ** 2).mean())), 2), max_mm=round(float(abs(r).max()), 2),
                     points={n: np.round(x, 1).tolist() for n, x in zip(N, s.x[3:].reshape(-1, 3))})
    print(name, json.dumps(out[name]))
json.dump(out, open(HERE / "fit-yaw.json", "w"), indent=1)

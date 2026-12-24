"""toan-sg90.py <seed> [poses]: all 22 servos are SG90 (9 g). Signed weight torque about every joint over allowed random poses, and what is left on the servo when
(a) the servo uses 150 degrees of its own turn for the whole range of the joint (gear or lever), (b) a soft spring also takes the middle of the load. Writes out/sg90-<seed>.json
Weight only: no friction, no acceleration, gears without loss. Model, not a measurement."""
import json, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parents[4]; UB = R / "docs/R&D/upper-body"; sys.path.insert(0, str(UB / "tools"))
import numpy as np
from wb import load
from wb.checks import forbidden
from wb.kin import Mechanism, NoSolution
from wb.model import Model
seed, goal, t0 = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 400, time.time(); rng = np.random.default_rng(seed)
load.SERVO_G.update(STS3032=9.0, SCS0009=9.0); m = Model.load(UB / "snapshots/5-cap-spine-blade"); mech = Mechanism(m.kin); W = load.bodies(m)
lim = {k: v["range"] for k, v in m.kin["limits_deg"].items() if isinstance(v, dict)}
SIDE = ("hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll", "shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist"); MID = ("waist_yaw", "crunch", "neck_yaw", "neck_pitch")
def banned(q): return any(all(lo <= q.get(f"{s}.{j}", q.get(j, 0)) <= hi for j, (lo, hi) in a["pose"].items()) for a in m.kin["avoid"] for s in "LR") or forbidden(m.kin, q)
pick = lambda k: float(rng.choice(lim[k])) if rng.random() < .4 else float(rng.uniform(*lim[k]))
T, n = {}, 0
while n < goal and time.time() - t0 < 75:
    both = {k: pick(k) for k in SIDE}; q = {f"{s}.{k}": v for s in "LR" for k, v in both.items()}
    if n % 2: q.update({f"{s}.{k}": 0.0 for s in "LR" for k in ("hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll")})                 # arms and body, legs straight
    else: q.update({f"{s}.{k}": 0.0 for s in "LR" for k in ("shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")})                  # legs, arms down
    q.update({k: pick(k) if n % 2 else 0.0 for k in MID})
    if banned(q): continue
    try: r = load.torques(m, mech, q, W)
    except NoSolution: continue
    n += 1
    for s, t in r.items():
        if not s.startswith("R."): T.setdefault(s.removeprefix("L."), []).append((t["kgcm"], t["servo_kgcm"]))
out = {}
for s, v in T.items():
    a = np.array(v); lo, hi = a[:, 0].min(), a[:, 0].max(); name = s if s in lim else "ankle_pitch"; turn = lim[name][1] - lim[name][0]; k = max(1.0, 150 / turn)
    out[s] = dict(joint_turn=turn, joint_kgcm=[round(float(lo), 2), round(float(hi), 2)], servo_now=round(float(a[:, 1].max()), 2), gear=round(k, 2), servo_geared=round(float(max(-lo, hi) / k), 2), servo_geared_spring=round(float((hi - lo) / 2 / k), 2))
res = dict(seed=seed, poses=n, whole_g=round(float(sum(g for g, _ in W.values()))), servos=out)
(R / f"docs/R&D/servo-re/out/sg90-{seed}.json").write_text(json.dumps(res, indent=1), encoding="utf-8"); print(n, res["whole_g"], round(time.time() - t0), "s"); [print(f"{s:16s}", d) for s, d in out.items()]

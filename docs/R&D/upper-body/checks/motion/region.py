"""where inside the rules does the hand still meet the leg? 6000 poses of the left arm, waist, crunch and left leg"""
from core import *; from sampler import *; import time
low_priority(); W = World(); g = np.random.default_rng(9); arm = np.array([W.body[i] in ("hand", "forearm") or W.body[k] in ("hand", "forearm") for i, k in zip(W.I, W.K)])
m = W.moving & (W.nb > 1) & ~W.legonly & arm; t = time.time(); n = 0; H = []
while time.time() - t < 38:
    q = random_pose(g, n % 2 == 1); q = {k: v for k, v in q.items() if k[:2] == "L." or k in ("waist_yaw", "crunch")}; q["R.shoulder_roll"] = 40.0
    if n % 4 > 1: q["crunch"] = float(g.uniform(-25, -8)); q["L.shoulder_pitch"] = float(g.uniform(19.05, 45))
    if broken(q): continue
    n += 1; r = [x for x in W.test(q, m, .002) if not (x[0] + x[1]).count("R_a_")]
    if r: H.append((sum(x[2] for x in r), q, max(r, key=lambda x: x[2])))
print(n, "poses,", len(H), "with contact of the left hand or forearm")
A = [h for h in H if h[1].get("L.hip_pitch", 0) <= 1]; B = [h for h in H if h[1].get("L.hip_pitch", 0) > 1]
for nm, X in (("leg not raised", A), ("leg raised", B)):
    if X: print(nm, len(X), {j: (round(min(h[1].get(j, 0) for h in X), 1), round(max(h[1].get(j, 0) for h in X), 1)) for j in ("waist_yaw", "crunch", "L.hip_roll", "L.hip_pitch", "L.knee", "L.shoulder_pitch", "L.shoulder_roll", "L.arm_twist", "L.elbow")}, "worst", max(X, key=lambda h: h[0])[0], max(X, key=lambda h: h[0])[2]); 
    out = [h for h in X if not (h[1].get("crunch", 0) <= -8 and h[1].get("L.arm_twist", 0) <= -10)]
    print("   not in crunch <= -8 with twist <= -10:", len(out), [({j: round(v, 1) for j, v in h[1].items() if v and j[:2] != "R."}, h[2]) for h in out[:3]])

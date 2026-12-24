"""would these extra boxes remove the contacts? same sampler, pushed to the new borders too"""
import core, time
NEW = [{"shoulder_pitch": [-20, 40], "crunch": [-25, -5], "arm_twist": [-45, -6]}, {"hip_pitch": [1, 45], "shoulder_pitch": [-20, 62], "crunch": [-25, -5]},
       {"hip_roll": [3, 20], "shoulder_pitch": [-20, 60], "elbow": [-90, -18]}, {"hip_pitch": [1, 45], "shoulder_pitch": [-20, 60], "elbow": [-90, -18]}, {"knee": [30, 90], "shoulder_pitch": [-20, 60], "elbow": [-90, -18]},
       {"shoulder_pitch": [-20, 50], "shoulder_roll": [55, 81], "elbow": [-68, -3]}, {"shoulder_pitch": [-20, 19], "elbow": [-26, 70], "arm_twist": [-45, -6]}]
core.KIN["avoid"] += [{"pose": p, "why": "proposal"} for p in NEW]
from core import *; from sampler import *
low_priority(); g = np.random.default_rng(21); ok = sum(not broken({j: g.uniform(*LIM[j.split(".")[-1]]) for j in ALLJ}) for _ in range(20000)); print("share of the box left with the proposal", ok / 200, "%")
W = World(); m = W.moving & (W.nb > 1) & ~W.legonly; t = time.time(); n = 0; bad = []
while time.time() - t < 45:
    q = random_pose(g, n % 4 != 0); n += 1; r = W.test(q, m, .002)
    if r: bad.append((max(r, key=lambda x: x[2]), {j: round(v, 1) for j, v in q.items()}))
print(n, "poses,", len(bad), "with contact"); [print(b) for b in sorted(bad, key=lambda b: -b[0][2])[:6]]

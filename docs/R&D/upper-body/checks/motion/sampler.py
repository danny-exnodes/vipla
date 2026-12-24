"""random poses inside the rules; half pushed to limits and borders of the rules"""
from core import *
EDGE = {}                                           # interesting values per joint: limits and rule borders
for j, (lo, hi) in LIM.items(): EDGE.setdefault(j, []).extend([lo, hi, lo, hi])
for r in KIN["avoid"]:
    for j, (a, b) in r["pose"].items(): EDGE[j] += [x for x in (a - .05, b + .05) if LIM[j][0] <= x <= LIM[j][1]]
for r in KIN["least_angle"]: EDGE[r["joint"]] += r["least"]; EDGE[r["against"]] += r["at"]
def repair(q, g):
    """moves a pose that breaks a rule just out of it; None if that fails"""
    for _ in range(40):
        b = broken(q)
        if not b: return q
        w = b[g.integers(len(b))].split(); 
        if w[0] == "limit": q[w[1]] = float(np.clip(q[w[1]], *LIM[w[1].split(".")[-1]])); continue
        s = w[0] if w[0] in "LR" else None; key = lambda j: j if j in ONCE else f"{s}.{j}"
        if w[-1] == "own_side_roll": q[key("hip_roll")] = interp(KIN["own_side_smallest_roll"]["any_ankle"], q.get(key("knee"), 0), q.get(key("hip_pitch"), 0)) + 1e-4
        elif "least" in w:
            r = KIN["least_angle"][int(w[w.index("least") + 1])]; q[key(r["joint"])] = step_least(r["at"], r["least"], q.get(key(r["against"]), 0.0))
        else:
            box = KIN["avoid"][int(w[-1])]["pose"]; j = list(box)[g.integers(len(box))]; a, b2 = box[j]
            c = [x for x in (a - .05, b2 + .05) if LIM[j][0] <= x <= LIM[j][1]]
            if c: q[key(j)] = float(c[g.integers(len(c))])
    return None
def random_pose(g, pushed):
    while True:
        q = {}
        for j in ALLJ:
            n = j.split(".")[-1]; lo, hi = LIM[n]
            q[j] = float(EDGE[n][g.integers(len(EDGE[n]))]) if pushed and g.random() < .6 else float(g.uniform(lo, hi))
        if pushed: q = repair(q, g)
        if q is not None and not broken(q): return {j: round(v, 3) if not pushed else v for j, v in q.items()}
        if not pushed:                               # plain rejection is slow: repair the rejected pose too
            q = repair(q, g) if q else None
            if q and not broken(q): return q

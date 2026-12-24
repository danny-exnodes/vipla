"""ROBOT=whole/out  hunt.py <seed> <seconds> [rules.json]: goes downhill from random allowed poses, always inside the pose rules, left forearm and hand against the left leg.
The distance between surface points leads the way, the exact volume of the solids decides. rules.json: another list 'avoid', for example the one before a change: the control, the search must find its known contacts.
Why: 6,000 to 12,000 random poses pushed to the borders of the rules did not find the contacts of 24 Dec afternoon, about 60 searches did. First run makes the meshes (14 s with mesh.py, else about 1 minute)."""
import collections, json, sys, time
import core; from core import *; from scipy.spatial import cKDTree
seed, sec = int(sys.argv[1]), float(sys.argv[2])
if len(sys.argv) > 3: core.KIN["avoid"] = json.load(open(sys.argv[3], encoding="utf8"))["avoid"]
low_priority(); g = np.random.default_rng(seed); W = World(0.01); LEG = ("thigh", "knee_block", "shin", "front_slide", "foot"); ARM = ("forearm", "hand")
def cloud(body, step, cap=None):
    out = []
    for n, b, f, mir in PARTS:
        if b != body or mir: continue
        t = W.D[n][0]; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); k = max(10, int(a.sum() / 2 / step**2)); i = g.choice(len(t), k, p=a / a.sum()); u = g.random((k, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
        out.append(t[i, 0] + u[:, :1] * (t[i, 1] - t[i, 0]) + u[:, 1:] * (t[i, 2] - t[i, 0]))
    v = np.vstack(out); return v if cap is None or len(v) <= cap else v[g.choice(len(v), cap, replace=False)]
TREE = {b: cKDTree(cloud(b, 1.0)) for b in LEG}; PT = {"forearm": cloud("forearm", 2.0, 1500), "hand": cloud("hand", 2.0, 900)}
mask = np.array([{"leg" if W.body[z] in LEG else "arm" if W.body[z] in ARM else "" for z in (i, k)} == {"leg", "arm"} for i, k in zip(W.I, W.K)])
JS = ["waist_yaw", "crunch"] + ["L." + j for j in ("hip_roll", "hip_pitch", "knee", "shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")]
BOX = dict(hip_roll=(-5, 20), hip_pitch=(-10, 45), knee=(0, 90), shoulder_pitch=(-20, 90), shoulder_roll=(0, 25), arm_twist=(-5, 30), elbow=(-60, 70), wrist=(-90, 90), waist_yaw=(-30, 30), crunch=(-12, 15))
clip = lambda j, x: float(np.clip(x, *LIM[j.split(".")[-1]]))
def start():
    """random; often close to the pose in which contacts were found: upright, legs nearly closed, arm hanging"""
    q = {j: g.uniform(*BOX[j.split(".")[-1]]) for j in JS}
    if g.random() < .5:
        for k, z, lo, hi in (("L.hip_roll", .7, -5, 1), ("waist_yaw", .5, -4, 4), ("L.hip_pitch", .3, -1, 1), ("L.hip_pitch", .3, 30, 45), ("L.shoulder_roll", .5, 0, 3), ("L.elbow", .3, -80, -18), ("L.shoulder_roll", .1, 12, 14), ("crunch", .3, 5, 15)):
            if g.random() < z: q[k] = g.uniform(lo, hi)
    return {**{j: clip(j, x) for j, x in q.items()}, "R.hip_roll": 10.0, "R.shoulder_roll": 20.0}                      # the right side out of the way
def cheap(q, cut):
    T = pose(q); best = cut
    for a in ARM:
        w = PT[a] @ T[a][:3, :3].T + T[a][:3, 3]
        for b in LEG: best = min(best, TREE[b].query((w - T[b][:3, 3]) @ T[b][:3, :3], distance_upper_bound=best)[0].min())
    return best
t0 = time.time(); n = 0; hits = []; ends = []
while time.time() - t0 < sec:
    q = start()
    if broken(q): continue
    n += 1; best = cheap(q, 80.0); size = 8.0
    for _ in range(220):
        p = {j: clip(j, x + g.normal() * size) if j in JS and g.random() < .5 else x for j, x in q.items()}
        if broken(p): size = max(size * .99, .1); continue
        v = cheap(p, best)
        if v < best: best, q = v, p; size = min(size * 1.3, 12)
        else: size = max(size * .96, .1)
        if best < .35: break
    ends.append(best)
    if best > 2.5: continue
    top = (0, None, None); p = q
    for z in range(25):                                      # exact: volume uphill round the end of the search
        if not broken(p):
            for a, b, v, _ in W.test(p, mask, .002):
                if v > top[0]: top = (v, a + "/" + b, p)
        p = {j: clip(j, x + g.normal() * 1.5) if j in JS and g.random() < .5 else x for j, x in (top[2] or q).items()}
    if top[1]: hits.append((round(top[0], 2), top[1], {j: round(x, 2) for j, x in top[2].items()}))
hits.sort(key=lambda h: -h[0]); print("seed", seed, "searches", n, "| nearer than 2.5 mm", sum(e < 2.5 for e in ends), "| contacts", len(hits), collections.Counter(h[1] for h in hits).most_common(5)); [print("  ", h) for h in hits[:3]]

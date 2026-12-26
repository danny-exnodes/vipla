"""ROBOT=whole/out  hunt.py <seed> <seconds> [rules.json] [--gaps]: goes downhill from random allowed poses, always inside the pose rules, forearm and hand of one side (even seed left, odd seed right) against both legs, hips, pelvis and abdomen.
The distance between surface points leads the way, the exact volume of the solids decides. rules.json: another list 'avoid', for example the one before a change: the control, the search must find its known contacts.
--gaps: starts near the poses of gaps.json, contacts that older rules allowed.
Why: 6,000 to 12,000 random poses pushed to the borders of the rules did not find the contacts of 24 Dec afternoon, about 60 searches did.
Why the whole range of every joint: until 24 Dec 19:00 the starts left out crunch under -12, arm_twist beyond -5 and 30, elbow under -60 and shoulder_roll over 25; the builder's search found two gaps just there (gaps.json).
First run makes the meshes of the limbs (about 20 s)."""
import collections, hashlib, json, os, sys, time
import core; from core import *; from scipy.spatial import cKDTree
GAPS = "--gaps" in sys.argv; A = [a for a in sys.argv[1:] if a != "--gaps"]; seed, sec = int(A[0]), float(A[1])
if len(A) > 2: core.KIN["avoid"] = json.load(open(A[2], encoding="utf8"))["avoid"]
LEG = ("thigh", "knee_block", "shin", "front_slide", "foot"); HIP = ("yoke", "flange"); MIDDLE = ("pelvis", "abdomen"); ARM = ("forearm", "hand")
PARTS[:] = [p for p in PARTS if p[1].replace("R_", "") in LEG + HIP + MIDDLE + ARM]; NAME[:] = [p[0] for p in PARTS]; IDX.clear(); IDX.update({n: i for i, n in enumerate(NAME)})
core.CACHE += "limbs-" + hashlib.md5(b"".join(open(SNAP + "stl/" + f, "rb").read() for f in sorted({p[2] for p in PARTS}))).hexdigest()[:10] + "/"; os.makedirs(core.CACHE, exist_ok=True)       # another shape, another cache
low_priority(); g = np.random.default_rng(seed); W = World(0.01); S, O = "LR"[seed % 2], "RL"[seed % 2]; P_ = lambda s: "R_" if s == "R" else ""
def cloud(body, step, cap=None):
    out = []
    for n, b, f, mir in PARTS:
        if b != body: continue
        t = W.D[n][0]; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); k = max(10, int(a.sum() / 2 / step**2)); i = g.choice(len(t), k, p=a / a.sum()); u = g.random((k, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
        out.append(t[i, 0] + u[:, :1] * (t[i, 1] - t[i, 0]) + u[:, 1:] * (t[i, 2] - t[i, 0]))
    v = np.vstack(out); return v if cap is None or len(v) <= cap else v[g.choice(len(v), cap, replace=False)]
OWN, FAR, MID_ = [P_(S) + b for b in LEG], [P_(O) + b for b in LEG], [P_(S) + b for b in HIP] + list(MIDDLE); ARMS = [P_(S) + b for b in ARM]
TREE = {b: cKDTree(cloud(b, 1.0)) for b in OWN + FAR + MID_}; PT = {ARMS[0]: cloud(ARMS[0], 2.0, 1500), ARMS[1]: cloud(ARMS[1], 2.0, 900)}
mask = np.array([(W.body[i] in ARMS and W.body[k] in TREE) or (W.body[k] in ARMS and W.body[i] in TREE) for i, k in zip(W.I, W.K)])
JS = ["waist_yaw", "crunch"] + [S + "." + j for j in ("hip_roll", "hip_pitch", "knee", "shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")] + [O + "." + j for j in ("hip_roll", "hip_pitch", "knee")]
clip = lambda j, x: float(np.clip(x, *LIM[j.split(".")[-1]]))
NEAR = json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/gaps.json", encoding="utf8"))["poses"]
def start():
    """the whole range of every joint; half of them close to the pose in which contacts were found: upright, legs nearly closed, arm hanging"""
    if GAPS:                                                  # a known contact, seen from this side (mirror image: the waist turns the other way), moved a little
        k = NEAR[g.integers(len(NEAR))]; aim = MID_ if k.get("against") == "hip" else OWN; q = {j: x + g.normal() * 4 for j, x in k["pose"].items()}; q["waist_yaw"] *= 1 if k["side"] == S else -1
        q = {(j if j in ONCE else S + "." + j): x for j, x in q.items()}; q.update({j: 0.0 for j in JS if j not in q})
    else: aim = (OWN, OWN, OWN, FAR, MID_)[g.integers(5)]; q = {j: g.uniform(*LIM[j.split(".")[-1]]) for j in JS}
    if not GAPS and g.random() < .5:
        for j, z, lo, hi in ((S + ".hip_roll", .7, -5, 1), ("waist_yaw", .5, -4, 4), (S + ".hip_pitch", .3, -1, 1), (S + ".hip_pitch", .3, 30, 45), (S + ".shoulder_roll", .7, 0, 3), (S + ".elbow", .3, -80, -18), (S + ".elbow", .3, 30, 70), (S + ".shoulder_roll", .1, 12, 14), (S + ".arm_twist", .5, -3, 10), ("crunch", .3, 5, 15), ("crunch", .3, -25, -5)):
            if g.random() < z: q[j] = g.uniform(lo, hi)
    if not GAPS and g.random() < .6: q.update({O + ".hip_roll": 10.0, O + ".hip_pitch": 0.0, O + ".knee": 0.0})
    return aim, {**{j: clip(j, x) for j, x in q.items()}, O + ".shoulder_pitch": 80.0, O + ".shoulder_roll": 20.0}                      # the other arm out of the way
def cheap(q, aim, cut):
    T = pose(q); best = cut
    for a in ARMS:
        w = PT[a] @ T[a][:3, :3].T + T[a][:3, 3]
        for b in aim: best = min(best, TREE[b].query((w - T[b][:3, 3]) @ T[b][:3, :3], distance_upper_bound=best)[0].min())
    return best
t0 = time.time(); n = 0; hits = []; ends = []
while time.time() - t0 < sec:
    aim, q = start()
    if broken(q): continue
    n += 1; best = cheap(q, aim, 80.0); size = 8.0
    for _ in range(220):
        p = {j: clip(j, x + g.normal() * size) if j in JS and g.random() < .5 else x for j, x in q.items()}
        if broken(p): size = max(size * .99, .1); continue
        v = cheap(p, aim, best)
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
hits.sort(key=lambda h: -h[0]); print("seed", seed, S, "searches", n, "| nearer than 2.5 mm", sum(e < 2.5 for e in ends), "| contacts", len(hits), collections.Counter(h[1] for h in hits).most_common(5)); [print("  ", h) for h in hits[:3]]
if "HUNT_OUT" in os.environ: json.dump(hits, open(os.environ["HUNT_OUT"] + f"-{seed}.json", "w"))                   # all contacts, to see where they lie

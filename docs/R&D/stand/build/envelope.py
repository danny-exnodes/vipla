"""envelope.py: where the moving robot reaches, how heavy it is, where its centre of mass goes. Input for the stand. Writes out/envelope.json and a height map in env/cache."""
import itertools, json, pathlib, sys, time
import numpy as np
R = pathlib.Path(__file__).resolve().parents[4]; UB = R / "docs/R&D/upper-body"; sys.path.insert(0, str(UB / "tools"))
from wb import load
from wb.kin import Mechanism, NoSolution
from wb.model import Model
t0 = time.time(); rng = np.random.default_rng(5)
m = Model.load(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else UB / "snapshots/5-cap-spine-blade"); mech = Mechanism(m.kin); W = load.bodies(m)
P = {}
for n, s in m.solids.items():                                # points on every surface, about 3 mm apart
    if m.parts[n.removeprefix("R_") if n not in m.parts else n].module == "stand" or n == "stand_plug": continue
    M = s.to_mesh(); V = np.asarray(M.vert_properties)[:, :3].astype(float); T = V[np.asarray(M.tri_verts)]
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; k = max(20, int(a.sum() / 9))
    i = rng.choice(len(T), k, p=a / a.sum()); u = rng.random((k, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
    Q = np.vstack([T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0]), V[::7]])
    P.setdefault(m.body_of(n), []).append(Q)
P = {b: np.vstack(q) for b, q in P.items()}
print("bodies", len(P), "points", sum(map(len, P.values())), round(time.time() - t0, 1), "s")
lim = {k: v["range"] for k, v in m.kin["limits_deg"].items() if isinstance(v, dict)}
legs = {b for b in P if b.removeprefix("R_").removeprefix("L.") in ("yoke", "thigh", "knee_block", "shin", "ankle_cross", "foot", "flange") or "ankle" in b or "knee" in b or "horn" in b or "cover" in b}
low = np.full((400, 400), 999.0)                             # lowest point over (x, y), 1 mm cells, x and y from -200
near = np.full((400, 700), 999.0)                            # smallest |x| over (y, z), y from -250, z from -100
com, high = [], 0.0
def add(q):
    global high
    try: T, _ = mech.solve(q)
    except NoSolution: return
    g = sum(w for w, _ in W.values()); c = sum(w * (T[b][:3, :3] @ x + T[b][:3, 3]) for b, (w, x) in W.items()) / g; com.append([*c, *[q.get(k, 0) for k in ("L.hip_pitch", "L.shoulder_pitch", "crunch")]])
    for b, p in P.items():
        if b not in T: continue
        v = p @ T[b][:3, :3].T + T[b][:3, 3]; high = max(high, v[:, 2].max())
        i = np.floor(v[:, :2] + 200).astype(int); k = ((i >= 0) & (i < 400)).all(1); np.minimum.at(low, tuple(i[k].T), v[k, 2])
        i = np.floor(v[:, 1:] + (250, 100)).astype(int); k = ((i >= 0) & (i < (400, 700))).all(1); np.minimum.at(near, tuple(i[k].T), abs(v[k, 0]))
both = lambda **q: {f"{s}.{k}": v for k, v in q.items() for s in "LR"}
add({}); rest = (low.copy(), near.copy()); c0 = com[0][:3]
corners = [np.linspace(*lim[k], n) for k, n in (("hip_pitch", 5), ("hip_roll", 3), ("knee", 7), ("ankle_pitch", 3), ("ankle_roll", 3))]
for a in itertools.product(*corners): add(both(**dict(zip(("hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll"), map(float, a)))))
n1 = len(com); print("leg poses", n1, round(time.time() - t0, 1), "s")
arm = ("shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist"); mid = ("waist_yaw", "crunch", "neck_yaw", "neck_pitch")
def pick(k): a, b = lim[k]; return float(rng.choice([a, b]) if rng.random() < .4 else rng.uniform(a, b))
for _ in range(1500): add({**both(**{k: pick(k) for k in arm}), **{k: pick(k) for k in mid}})
print("all poses", len(com), round(time.time() - t0, 1), "s")
C = np.array(com); mass = sum(w for w, _ in W.values())
np.savez_compressed(R / "env/cache/upper-body/stand/envelope.npz", low=low, near=near, low0=rest[0], near0=rest[1], com=C)
out = dict(robot_g=round(float(mass), 1), top_mm=round(float(high), 1), com_straight=np.round(c0, 1).tolist(), com_min=C[:, :3].min(0).round(1).tolist(), com_max=C[:, :3].max(0).round(1).tolist(), lowest_straight=round(float(rest[0].min()), 1), lowest=round(float(low.min()), 1),
    foot_box_straight=[[int(i.min() - 200), int(i.max() - 199)] for i in np.where(rest[0] < 12)], poses=len(com))
free = {}
for half in (6, 8, 10, 12):                                  # a post of this half width at x = 0: rearmost y of anything closer than half + 3, per height band
    hit = near < half + 3; free[half] = {f"{z}..{z+50}": (int(np.where(hit[:, z + 100:z + 150].any(1))[0].min() - 250) if hit[:, z + 100:z + 150].any() else None) for z in range(-50, 500, 50)}
out["rearmost_y_near_middle"] = free
out["rearmost_y_any"] = {f"{z}..{z+50}": int(np.where((near[:, z + 100:z + 150] < 900).any(1))[0].min() - 250) for z in range(-50, 500, 50) if (near[:, z + 100:z + 150] < 900).any()}
(R / "docs/R&D/stand/out/envelope.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1)); print(round(time.time() - t0, 1), "s")

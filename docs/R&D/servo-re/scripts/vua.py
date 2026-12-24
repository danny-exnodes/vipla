"""vua.py: do cheap servos fit in the places of the servos in the model? Every bought servo of the model is found by its shape, a block model of the cheap one is put there
with its shaft end (spline tip) and axis at the same place, and what it cuts at rest is measured. Writes out/vua.json. Shop and maker sizes, not measured on a servo."""
import itertools, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[4]; UB = R / "docs/R&D/upper-body"; sys.path[:0] = [str(UB / "tools"), str(UB / "common")]
import manifold3d as mf, numpy as np, trimesh
import joints
from wb.model import Model
box = lambda a, b: mf.Manifold.cube(tuple(np.subtract(b, a))).translate(a)
# maker table (towerpro.com.tw): total height, body length, height with gear tower, width, length over the ears, bottom to underside of the ears. Ear 2.5 thick and case top = ears + 4 are assumed.
NEW = {"SG90": (30.3, 22.7, 27.0, 12.2, 32.3, 17.0), "MG90S": (32.5, 22.8, 28.4, 12.4, 32.1, 18.5), "MG92B": (35.0, 22.6, 31.0, 12.0, 31.5, 22.8)}
EAR, SHAFT = 2.5, 5.9                                        # thickness of the ears; middle of the shaft from the near end of the case (assumed, as STS3032 and SCS0009: 5.7 to 5.95)
def cheap(n, ears=True):
    a, b, c, d, e, f = NEW[n]; z0 = -SHAFT; top = f + 6.0; s = box((-a, -d / 2, z0), (top - a, d / 2, z0 + b))
    if ears: s += box((f - a, -d / 2, z0 + b / 2 - e / 2), (f - a + EAR, d / 2, z0 + b / 2 + e / 2))
    return s + mf.Manifold.cylinder(c - top + .1, SHAFT, SHAFT, 48).rotate((0, 90, 0)).translate((top - a - .1, 0, 0)) + mf.Manifold.cylinder(a - top, 2.2, 2.2, 32).rotate((0, 90, 0)).translate((top - a, 0, 0))
def pts(s): return np.asarray(s.to_mesh().vert_properties)[:, :3].astype(float)
ROT = [np.array(p)[:, None] * 0 + np.eye(3)[list(p)] * np.array(g)[:, None] for p in itertools.permutations(range(3)) for g in itertools.product((1, -1), repeat=3)]
ROT = [r for r in ROT if np.linalg.det(r) > 0]
def place(solid, kind):
    """4x4 of the local frame of common/joints.py (x = shaft, 0 = spline tip) in the robot"""
    v = pts(solid); T, _ = trimesh.bounds.oriented_bounds(v); inv = np.linalg.inv(T); best = (0, None)
    for ears in (True, False):
        ref = joints.servo(kind, ears); rv = pts(ref)
        for r in ROT:
            A = inv[:3, :3] @ r
            if np.linalg.det(A) < 0: continue
            q = rv @ A.T
            for corner in itertools.product((0, 1), repeat=3) if False else ((0, 0, 0),):
                loc = v @ A; t = A @ ((loc.min(0) + loc.max(0)) / 2 - (rv.min(0) + rv.max(0)) / 2)
                for dx in (0.0,):
                    s = ref.transform(np.c_[A, t]); f = (s ^ solid).volume() * 2 / (s.volume() + solid.volume())
                    if f > best[0]: best = (f, np.c_[A, t])
    return best
if __name__ == "__main__":
    m = Model.load(UB / "snapshots/5-cap-spine-blade"); out = {}; B = {n: np.array(s.bounding_box()) for n, s in m.solids.items()}
    servos = [n for n, p in m.parts.items() if "eetech" in p.what]
    for n in servos:
        kind = "STS3032" if "STS3032" in m.parts[n].what else "SCS0009"; f, T = place(m.solids[n], kind); row = dict(now=kind, match=round(f, 3), new={})
        for c in (("MG92B", "MG90S", "SG90") if kind == "STS3032" else ("SG90", "MG90S")):
            s = cheap(c, True).transform(T); b = np.array(s.bounding_box()); hits = {}
            for o, q in m.solids.items():
                if o == n or m.parts[o.removeprefix("R_") if o not in m.parts else o].module == "stand" or (B[o][:3] > b[3:]).any() or (B[o][3:] < b[:3]).any(): continue
                v = (s ^ q).volume() - (m.solids[n] ^ q).volume()
                if v > .5: hits[o] = round(v, 1)
            row["new"][c] = dict(sorted(hits.items(), key=lambda x: -x[1]))
        out[n] = row; print(n, kind, row["match"]); [print("   ", c, h) for c, h in row["new"].items()]
    (R / "docs/R&D/servo-re/out/vua.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

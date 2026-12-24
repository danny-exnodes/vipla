"""Known answers: nothing -> 0; the envelope in one colour; the envelope painted by back-projection (what one surface can reach); 5 mm shift must cost score."""
import sys, pathlib, json
import numpy as np, trimesh
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "build")]
import kit, score, score_pelvis as sp
from kit import CAM
m = trimesh.load(HERE / "envelope.stl"); m.merge_vertices(); V, T = np.asarray(m.vertices), np.asarray(m.faces)
K = lambda v, t, n, c, link="pelvis": kit.Mesh(v, t, 1, name=n, colour=c, zone="thigh", link=link, ref=n)
leg = kit.load(sp.LEG); out = {}
tiny = K(V[T[0]] * 0 + [[0, 0, 250], [0.01, 0, 250], [0, 0.01, 250]], np.array([[0, 1, 2]]), "nothing_", "black")
out["empty"] = sp.run({"n": tiny}, leg=leg, quiet=True)["mean"]
one = K(V, T, "all", "white"); out["one white body"] = sp.run({"all": one}, leg=leg, quiet=True)["mean"]
votes = np.zeros((len(T), 32)); L = [q for q in leg.values() if q.v[:, 2].max() > 150]
for v, wt in (("full", 1.5), ("side2", 1), ("back", .8)):
    P = np.array(CAM["views"][v]["P"]); D = np.eye(4); D[:3, 3] = sp.SHIFT if v == "full" else 0
    ib, zb = score._raster(V.astype(float), T.astype(np.int32), P @ D, 0, 0, 1104, 1472)
    zl = np.max([sp._draw(L, kit.camera(k)[0], (0, 0, 1104, 1472))[1] for k in sp.VIEWS[v]], 0)
    R = np.array(sp.Image.open(HERE / f"part-{v}.png")).astype(int); g = (ib >= 0) & (zb > zl) & (R > 0) & (R < 200); np.add.at(votes, (ib[g], R[g]), wt)
c = V[T].mean(1); has = votes.any(1); best = votes.argmax(1); from scipy.spatial import cKDTree
best[~has] = best[has][cKDTree(c[has]).query(c[~has])[1]]
col = {p["index"]: p["colour"] for p in sp.REF["parts"]}
P_ = {sp.NAME[i]: K(V, T[best == i], sp.NAME[i], col[i]) for i in np.unique(best)}
r = sp.run(P_, leg=leg, out=HERE / "selftest.png"); out["painted envelope, view"] = r["mean"]; out["painted envelope, view, per view"] = {v: {k: q[k] for k in ("sil", "colour", "dark")} for v, q in r["views"].items()}
out["painted envelope, mean stance"] = sp.run(P_, stance="mean", leg=leg, quiet=True)["mean"]
out["painted envelope 5 mm forward"] = sp.run({n: K(q.v + [0, 5, 0], q.t, n, q.colour) for n, q in P_.items()}, leg=leg, quiet=True)["mean"]
for k, q in out.items(): print(k, q)
json.dump(out, open(HERE / "selftest.json", "w"), indent=1)

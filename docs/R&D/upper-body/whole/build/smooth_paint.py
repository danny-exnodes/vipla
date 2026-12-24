"""smooth_paint.py <part.stl> <out.stl> [sigma mm]: smooth line between the last paint area (the black inside, made by tools/inside.py) and the others. The label of the triangles is blurred over the surface and triangles are split where it crosses one half; the shape stays.
Used for a_uarm_front and a_uarm_rear, whose rims show at the elbow when the arm is raised. Run after tools/inside.py; inside.py run again makes the ragged line again."""
import pathlib, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools"))
from wb.model import load_solid
STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def smooth(src, out, sigma=.3):
    raw = pathlib.Path(src).read_bytes(); d = np.frombuffer(raw, STL, offset=84); T = d["v"]; lab = d["a"].astype(int); top = lab.max(); dark = lab == top
    V, i = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True); t = i.reshape(-1, 3); W = V.astype(float); n = np.cross(W[t[:, 1]] - W[t[:, 0]], W[t[:, 2]] - W[t[:, 0]]); area = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(2 * area, 1e-12)[:, None]; c = W[t].mean(1)
    edge = np.unique(t[dark]); edge = edge[np.isin(edge, np.unique(t[~dark]))]; near = cKDTree(W[edge]); nt = np.nonzero(near.query(c, distance_upper_bound=5 * sigma)[0] < 9)[0]; nv = np.nonzero(near.query(W, distance_upper_bound=3 * sigma)[0] < 9)[0]      # only a band beside the present line changes
    vn = np.zeros_like(W); [np.add.at(vn, t[:, k], n * area[:, None]) for k in range(3)]; vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    val = np.zeros(len(V)); val[np.unique(t[dark])] = 1; tree = cKDTree(c[nt]); hits = tree.query_ball_point(W[nv], 3 * sigma)
    for v, h in zip(nv, hits):
        j = nt[h]; g = area[j] * np.exp(-((c[j] - W[v]) ** 2).sum(1) / (2 * sigma ** 2)) * (n[j] @ vn[v] > -.3); val[v] = (g @ dark[j]) / g.sum() if g.sum() > 0 else val[v]      # the other side of a thin wall does not count
    band = np.isin(t, nv).all(1); f = val - .5; f[abs(f) < 1e-4] = 1e-4; g = f > 0; m = g[t].any(1) & ~g[t].all(1); new = lab.copy(); old = np.where(dark, 0, lab); pure = band & ~m; new[pure] = np.where(g[t[pure]].all(1), top, old[pure])
    k = t[m]; q = g[k].sum(1); lone = np.where(q == 1, np.argmax(g[k], 1), np.argmin(g[k], 1)); a, b, e = (k[np.arange(len(k)), (lone + s) % 3] for s in range(3))
    def cross(x, y): lo, hi = np.minimum(x, y), np.maximum(x, y); w = np.clip(f[lo] / (f[lo] - f[hi]), .05, .95)[:, None]; return (W[lo] * (1 - w) + W[hi] * w).astype(np.float32)
    A, B, C, ab, ac = V[a], V[b], V[e], cross(a, b), cross(a, e); s = lambda *z: np.stack(z, 1); o = old[m]; one, two = np.where(g[a], top, o), np.where(g[a], o, top)
    R = np.concatenate([T[~m], s(A, ab, ac), s(ab, B, C), s(ab, C, ac)]); r = np.zeros(len(R), STL); r["v"] = R; r["a"] = np.concatenate([new[~m], one, two, two]); x = np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]); r["n"] = x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    pathlib.Path(out).write_bytes(raw[:80] + np.uint32(len(r)).tobytes() + r.tobytes()); (_, p, z), (_, p0, _) = load_solid(pathlib.Path(out)), load_solid(pathlib.Path(src)); w = lambda y, l: round(float((np.linalg.norm(np.cross(y[:, 1] - y[:, 0], y[:, 2] - y[:, 0]), axis=1) / 2)[l].sum()), 1)
    print(pathlib.Path(src).name, "triangles", len(T), "->", len(R), "split", int(m.sum()), "black mm2", w(T, dark), "->", w(R, r["a"] == top), "closed:", p is not None and not z, z or "", "volume", round(p0.volume(), 3), "->", round(p.volume(), 3))


if __name__ == "__main__": smooth(sys.argv[1], sys.argv[2], *(float(x) for x in sys.argv[3:4]))

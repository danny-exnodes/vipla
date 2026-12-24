"""Base surfaces and border curves for build.py: smooth tables of ../../ref/outer.stl, fitted skins, closed outlines drawn on them. Left half, x < 0."""
import os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[1]
sys.path[:0] = [str(UB / "tools"), str(UB / "contract")]
os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import lib                                                                    # sets low priority and 2 threads for manifold3d
import numpy as np, scipy.ndimage as nd
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.spatial import cKDTree
import kit
from kit import X, Y, Z, atan2d, clip, ev, fair, hypot, lift, lookup2, poly_table, smax, sqrt, vmax, vmin
from geo import Tab, grid3
TMP = UB.parents[2] / "env/cache/upper-body/skin-torso"; TMP.mkdir(parents=True, exist_ok=True)
LO, H, N, RAD = np.array([-64., -58, 280]), 0.5, (142, 230, 292), np.pi / 180


def table(stl, name):
    """Signed distance of a mesh on a grid of 0.5 mm, mean of both halves (about 2 minutes, then from the cache)."""
    f = TMP / f"{name}.npy"
    if f.exists() and f.stat().st_mtime > stl.stat().st_mtime: return np.load(f)
    t = lib.trimesh.load(stl); v, n = np.asarray(t.vertices), np.asarray(t.vertex_normals); k = (np.abs(v[:, 0]) < 72) & (v[:, 2] > 272) & (v[:, 2] < 432)
    T = cKDTree(v[k]); v, n = v[k], n[k]; g = np.stack(np.meshgrid(*[LO[i] + H * np.arange(N[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3); o = 0
    for s in (1, -1):
        q = g * [s, 1, 1]; d, j = T.query(q, k=6, workers=2); w = 1 / (d + .2) ** 2; e = np.einsum("nkc,nkc->nk", q[:, None] - v[j], n[j]); e = (e * w).sum(1) / w.sum(1)
        far = d[:, 0] > 4; e[far] = np.sign(e[far]) * d[far, 0]; o = o + e / 2
    o = np.clip(o, -14, 14).reshape(N).astype(np.float32); np.save(f, o); return o


def headroom(gap=.5):
    """Height under the head block of the contract in all its poses (yaw +-60, pitch +-20), smooth, both sides alike, with a gap square to the surface: parts of the chest stay below it."""
    f, src = TMP / "headroom.npy", UB / "contract/territory-head.stl"
    if f.exists() and f.stat().st_mtime > src.stat().st_mtime: D = np.load(f)
    else:
        import gate
        q = gate.world()["head"].to_mesh(); p = lib.trimesh.sample.sample_surface(lib.trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False), 600000, seed=1)[0]; p = p[p[:, 2] < 440]; D = np.full((161, 161), 430.)
        for y in range(-60, 61, 4):
            for t in range(-20, 21, 4):
                M = gate.fk(gate.J, {"neck_yaw": y, "neck_pitch": t})["head"]; v = p @ M[:3, :3].T + M[:3, 3]; i = np.round((v[:, :2] + 40) / .5).astype(int); k = ((i >= 0) & (i < 161)).all(1) & (v[:, 2] < 430); np.minimum.at(D, (i[k, 0], i[k, 1]), v[k, 2])
        np.save(f, D)
    x, y = np.meshgrid(*[-40 + .5 * np.arange(161)] * 2, indexing="ij"); well = np.where(np.hypot(x, y) < 19.5, np.interp(y, [-16, -8, 0, 8], [430, 405, 398, 391]), 430)      # no spikes in the neck well
    D = np.minimum(np.minimum(D, D[::-1]), well); g = nd.gaussian_filter(nd.minimum_filter(D, 3), 1.6); g -= np.maximum(0, nd.gaussian_filter(nd.maximum_filter(np.maximum(0, g - D), 7), 2)); print(f"head room: smooth surface at most {(g - D).max():.2f} mm above the exact one")
    g = np.pad(g, 40, mode="edge"); u, v = np.gradient(g, .5); T = lambda D: lookup2(X, Y, Tab((-60., -60.), (.5, .5), D.astype(np.float32)))
    return (Z - T(g)) * T(nd.gaussian_filter(1 / np.sqrt(1 + u * u + v * v), 1)) + gap


def sm(D, s):
    """Gauss of s mm without its shrinking of round shapes."""
    a = nd.gaussian_filter(D, s / H, mode="nearest"); return 2 * a - nd.gaussian_filter(a, s / H, mode="nearest")


def field(D): return grid3(-abs(X), Y, Z, Tab(LO, (H,) * 3, D))


S0 = sm(table(UB / "ref/outer.stl", "outer"), 1.2)


def sample(D, p):
    p = np.array(p, float); p[..., 0] = -np.abs(p[..., 0]); return nd.map_coordinates(D, ((p - LO) / H).reshape(-1, 3).T, order=1, mode="nearest").reshape(p.shape[:-1])


def ball(c, area, lam, step=3, lat=(-72, 81), out=1e-4):
    """Skin as radius over direction seen from the point c, fitted to outer.stl where area(x, y, z of the hit points) is true, free and calm elsewhere.
    lam: the larger, the calmer. Returns (expression, rms and largest miss in mm)."""
    c = np.array(c, float); lo, la = np.arange(-180, 180, step), np.arange(lat[0], lat[1] + .1, step); A, B = np.meshgrid(lo * RAD, la * RAD, indexing="ij")
    d = np.stack([np.cos(B) * np.cos(A), np.cos(B) * np.sin(A), np.sin(B)], -1); r = np.arange(6, 78, .4); v = sample(S0, c + d[..., None, :] * r[:, None]); k = np.where((v > 0).any(-1), np.argmax(v > 0, -1), len(r) - 1).clip(1)
    a, b = (np.take_along_axis(v, i[..., None], -1)[..., 0] for i in (k - 1, k)); raw = r[k - 1] + .4 * np.clip(a / np.where(a == b, 1, a - b), 0, 1); use = area(*np.moveaxis(c + d * raw[..., None], -1, 0))
    i = nd.distance_transform_edt(np.pad(~use, ((40, 40), (0, 0)), mode="wrap"), return_indices=True)[1][:, 40:-40]; R = fair(raw[(i[0] - 40) % len(lo), i[1]], use, lam, out)
    R = (R + R[np.round((180 - lo - lo[0]) / step).astype(int) % len(lo)]) / 2; miss = (R - raw)[use]
    s = RectBivariateSpline(np.arange(-180 - 6 * step, 180 + 6 * step + 1, step), la, np.r_[R[-6:], R, R[:7]]); fl, fa = np.arange(-180, 180.1, .75), np.arange(la[0], la[-1] + .01, .75)
    Q = s(fl, fa); q = np.sqrt(1 + (s(fl, fa, dy=1) / RAD / Q) ** 2 + (s(fl, fa, dx=1) / RAD / Q / np.cos(fa * RAD)) ** 2)
    u, v, w = X - c[0], Y - c[1], Z - c[2]; h = hypot(u, v); a, b = atan2d(v, u), atan2d(w, h + 1e-6); g = lambda D: lookup2(a, b, Tab((-180., float(la[0])), (.75, .75), D.astype(np.float32)))
    return (sqrt(u * u + v * v + w * w) - g(Q)) / g(q), (round(float(miss.std()), 2), round(float(np.abs(miss).max()), 2))


def on(e, *pts):
    """Points on the skin e, x < 0. Each one ('full' | 'side2' | 'back', u, v) = picture pixel, ('F', x, z) from the front, ('K', x, z) from behind, ('S', y, z) from
    the side, ('T', x, y) from above, or a plain (x, y, z)."""
    o = []; t = np.arange(75, -5, -.2)
    for p in pts:
        if not isinstance(p[0], str): o.append(p); continue
        k, a, b = p
        if k in ("full", "side2", "back"): q = lift(k, [(a, b)], e)[0][0]; o.append((-abs(q[0]), q[1], q[2])); continue
        f = np.full_like(t, 1); q = {"F": np.c_[a * f, t - 2, b * f], "S": np.c_[-t, a * f, b * f], "K": np.c_[a * f, 2 - t, b * f], "T": np.c_[a * f, b * f, t + 355]}[k]; v = ev(e, q); i = int(np.argmax(v <= 0)) if (v <= 0).any() else int(v.argmin()); o.append(q[i])
    return np.array(o, float)


def outline(*pieces, n=12):
    """Closed outline from pieces (point lists); each is one smooth curve, corners lie where pieces meet."""
    o = []
    for p in pieces:
        p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .6)]; o.append(p if len(p) < 3 else CubicSpline(s, p)(np.linspace(0, s[-1], n * (len(p) - 1) + 1)))
    q = np.concatenate(o); return q[np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > .02]]


def region(P, c, n, r=1.0):
    """Region inside the closed 3D outline P, seen from the point c (mm, negative inside, walls point to c). n: middle direction; r rounds the corners."""
    from shapely.geometry import Polygon
    c = np.asarray(c, float); n = np.asarray(n, float) / np.linalg.norm(n); a = np.cross([0, 0, 1.], n) if abs(n[2]) < .9 else np.cross([0, 1., 0], n); a /= np.linalg.norm(a); b = np.cross(n, a)
    d = P - c; m = float(np.median(np.linalg.norm(d, axis=1))); d = d / np.linalg.norm(d, axis=1)[:, None]; g = Polygon(2 * m * np.c_[d @ a, d @ b] / (1 + d @ n)[:, None]).buffer(0)          # conformal: true lengths
    if g.geom_type != "Polygon": g = max(g.geoms, key=lambda k: k.area)
    if r: g = g.buffer(-r).buffer(2 * r, 16).buffer(-r, 16)
    q = np.array(g.exterior.coords)[:-1]; u, v, w = X - c[0], Y - c[1], Z - c[2]; R = sqrt(u * u + v * v + w * w) + 1e-4; f = lambda e: (u * float(e[0]) + v * float(e[1]) + w * float(e[2])) / R
    k = vmax(1 + f(n), .08); return lookup2(f(a) * 2 * m / k, f(b) * 2 * m / k, poly_table([q], h=.12, margin=30, smooth=.2)) * R * k / (2 * m)

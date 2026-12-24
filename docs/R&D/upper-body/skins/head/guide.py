"""Guide surface of the head: one smooth, mirror-symmetric star-shaped skin r(direction) through the soft solid and the picture outlines.
    "$VIPLA_PY" guide.py      -> guide.npz (signed distance table), rectified concept pictures in the cache folder"""
import math, os, sys, pathlib
os.environ["NUMBA_NUM_THREADS"] = "2"
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[1]; TMP = UB.parents[2] / "env/cache/upper-body/step7-head"
sys.path[:0] = [str(UB / "tools"), str(UB / "contract")]
import numpy as np, kit, score
import scipy.ndimage as nd
from PIL import Image

C0 = np.array([0.0, 12.0, 436.0]); L = 12
EAR = (23.8, 6.95, 436.0)                      # outer face and centre of the ear disc, from side2 and back
MAIN = ("helmet", "crown_strip", "rear_panel", "jaw", "visor", "jaw_lip", "jaw_bolt", "chin_plate", "side_panel")     # their outer edge is the guide


def basis(d):
    """Real spherical harmonics, only those even in x (cos m th, th = 0 at the front), by recurrence. Returns (n, terms) and the ridge weight of each term."""
    th, z = np.arctan2(d[:, 0], d[:, 1]), np.clip(d[:, 2], -1, 1); s = np.sqrt(1 - z * z); P = {(0, 0): np.ones(len(z))}
    for m in range(1, L + 1): P[m, m] = s * P[m - 1, m - 1] * math.sqrt((2 * m + 1) / (2 * m))
    for m in range(L): P[m + 1, m] = z * math.sqrt(2 * m + 3) * P[m, m]
    for m in range(L + 1):
        for l in range(m + 2, L + 1): a = math.sqrt((4 * l * l - 1) / (l * l - m * m)); P[l, m] = a * (z * P[l - 1, m] - math.sqrt(((l - 1) ** 2 - m * m) / (4 * (l - 1) ** 2 - 1)) * P[l - 2, m])
    c = [np.cos(m * th) for m in range(L + 1)]; K = [(l, m) for l in range(L + 1) for m in range(l + 1)]
    return np.stack([P[k] * c[k[1]] for k in K], 1), np.array([(l * (l + 1.)) ** 2 for l, m in K])


def outline_rays(ids=MAIN):
    """Pixels where the guide itself meets the background: (view, px)."""
    out = {}
    for v in ("full", "side2", "back"):
        Q = score.ref(v); m = np.isin(Q, [kit.PARTS[i]["index"] for i in ids]); bg = Q == 0; y, x = np.nonzero(m); P = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = bg[y + dy, x + dx] & bg[y + 3 * dy, x + 3 * dx]; P.append(np.c_[x[k] + .5 * dx, y[k] + .5 * dy])
        out[v] = np.concatenate(P)
    return out


def fit(lam=1.5e-5, rounds=8, ids=MAIN, zmin=400, views=dict(full=1.0, side2=1.0, back=1.0)):
    v, t = kit.read_stl(UB / "ref/outer.stl"); c, a = v[t].mean(1), np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
    ear = np.hypot(c[:, 1] - 3, c[:, 2] - 436) < 13.5; kn = (abs(c[:, 0]) > 12) & (c[:, 1] < 0) & (c[:, 2] > 444)
    k = (c[:, 2] > zmin) & (np.linalg.norm(c - C0, axis=1) < 45) & ~(ear & (abs(c[:, 0]) > 14)) & ~kn & ~((c[:, 1] < 8) & (c[:, 2] < 420)) & ~((c[:, 2] < 412) & (c[:, 1] < 26))
    k = np.nonzero(k)[0][::4]; p, W = c[k], a[k]
    u, w = np.meshgrid(np.linspace(-9, 9, 19), np.linspace(-9, 9, 19)); g = np.hypot(u, w) < 9.5; e = np.c_[np.full(g.sum(), EAR[0] - 3.4), EAR[1] + u[g], EAR[2] + w[g]]     # skin under the ear disc
    p, W = np.r_[p, e, e * [-1, 1, 1]] - C0, np.r_[W, np.full(2 * len(e), 1.0)]; r = np.linalg.norm(p, axis=1); B, w = basis(p / r[:, None]); A = (B * W[:, None]).T @ B; b = (B * W[:, None]).T @ r; q = np.linalg.solve(A / W.sum() + lam * np.diag(w), b / W.sum())
    R = outline_rays(ids)
    for _ in range(rounds):
        A2, b2 = np.zeros_like(A), np.zeros_like(b); miss = {}
        for vw, px in R.items():
            o, d = kit.ray(vw, px); s0 = (C0 - o) @ d.T; s = np.arange(-40, 40.1, 1.0); P = o + d[:, None] * (s0[:, None] + s[None])[..., None] - C0; n = np.linalg.norm(P, axis=2)
            f = n - (basis((P / n[..., None]).reshape(-1, 3))[0] @ q).reshape(n.shape); i = f.argmin(1); j = np.arange(len(i)); g = f[j, i]; ok = abs(g) < 6; miss[vw] = np.round([g[ok].mean(), abs(g[ok]).mean(), np.percentile(abs(g[ok]), 95)], 2).tolist()
            B2 = basis((P[j, i] / n[j, i, None])[ok])[0]; w2 = views[vw] / ok.sum(); A2 += w2 * B2.T @ B2; b2 += w2 * B2.T @ n[j, i][ok]
        q = np.linalg.solve(A / W.sum() + 1.0 * A2 + lam * np.diag(w), b / W.sum() + 1.0 * b2)
    print("outline miss mm (mean, abs, p95)", miss, "soft solid rms", round(float(np.sqrt(np.average((B @ q - r) ** 2, weights=W))), 2)); return q


def radius(q, p):
    p = p - C0; n = np.linalg.norm(p, axis=1) + 1e-9; o = np.empty(len(p))
    for i in range(0, len(p), 200000): o[i:i + 200000] = basis(p[i:i + 200000] / n[i:i + 200000, None])[0] @ q
    return o, n


def table(q, h=0.5):
    """Signed distance of the guide on a grid (first-order: value / gradient)."""
    lo, hi = np.array([-32., -30, 392]), np.array([32., 54, 476]); g = [np.arange(lo[i], hi[i] + h, h) for i in range(3)]; P = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3); r, n = radius(q, P)
    F = (n - r).reshape([len(x) for x in g]); G = np.sqrt(sum(d ** 2 for d in np.gradient(F, h))); return lo, h, F / np.clip(G, 1, 3)


def sample(T, P):
    lo, h, F = T; return nd.map_coordinates(F, ((P - lo) / h).T, order=1, mode="nearest")


def hits(T, o, d, s1=80, n=161):
    """First hit of rays (o + s d) with the guide -> points, ok"""
    s = np.linspace(0, s1, n); P = np.empty((len(o), 3)); ok = np.zeros(len(o), bool)
    for c in range(0, len(o), 50000):
        a, e = o[c:c + 50000], d[c:c + 50000]; f = sample(T, (a[:, None] + e[:, None] * s[None, :, None]).reshape(-1, 3)).reshape(len(a), n); k = (f <= 0).argmax(1); ok[c:c + 50000] = (f <= 0).any(1) & (k > 0); i = np.arange(len(a)); k = k.clip(1); x, y = f[i, k - 1], f[i, k]
        P[c:c + 50000] = a + e * (s[k - 1] + (s[k] - s[k - 1]) * x / np.where(x == y, 1, x - y))[:, None]
    return P, ok


def rectify(T, view, axis, k=12):
    """Orthographic picture (concept, part index) seen along an axis: side_L, side_R (mirrored to look like the left), front, back, top."""
    if axis.startswith("side"): u, v = np.arange(-30, 50, 1 / k), np.arange(472, 398, -1 / k); s = -1 if axis[-1] == "L" else 1; U, V = np.meshgrid(u, v); o = np.stack([np.full(U.shape, s * 40.), U, V], -1); d = np.array([-s, 0, 0.])
    elif axis == "top": u, v = np.arange(-30, 30, 1 / k), np.arange(50, -30, -1 / k); U, V = np.meshgrid(u, v); o = np.stack([U, V, np.full(U.shape, 480.)], -1); d = np.array([0, 0, -1.])
    else: s = 1 if axis == "front" else -1; u, v = np.arange(-30, 30, 1 / k), np.arange(472, 398, -1 / k); U, V = np.meshgrid(u, v); o = np.stack([U, np.full(U.shape, 12 + 45. * s), V], -1); d = np.array([0, -s, 0.])
    o = o.reshape(-1, 3); P, ok = hits(T, o, np.broadcast_to(d, o.shape)); N = np.stack([sample(T, P + np.eye(3)[i] * .6) - sample(T, P - np.eye(3)[i] * .6) for i in range(3)], 1)
    cam = kit.ray(view, [0, 0])[0]; ok &= ((cam - P) * N).sum(1) > 0; p = kit.uv(view, P); x, y = (np.clip(np.rint(p[:, i]).astype(int), 0, (score.W, score.H)[i] - 1) for i in (0, 1))
    im = np.array(Image.open(kit.ROOT / kit.REF["views"][view]["image"]).convert("RGB")); Q = score.ref(view); shp = (len(v), len(u))
    a = np.where(ok[:, None], im[y, x], 60).reshape(*shp, 3).astype(np.uint8); b = np.where(ok, Q[y, x], 0).reshape(shp); return u, v, a, b


if __name__ == "__main__":
    TMP.mkdir(parents=True, exist_ok=True); q = fit(); lo, h, F = table(q)
    d = fit(3e-3, 8, ("helmet", "crown_strip", "rear_panel", "side_panel"), 424, dict(full=1.6, side2=2.0, back=1.0)); D = table(d)[2]; z = lo[2] + h * np.arange(F.shape[2])       # the dome alone, much smoother
    w = np.clip((z - 416) / 14, 0, 1); w = w * w * (3 - 2 * w); F = F * (1 - w) + D * w; np.savez(HERE / "guide.tmp.npz", q=q, lo=lo, h=h, F=F.astype(np.float32)); os.replace(HERE / "guide.tmp.npz", HERE / "guide.npz")
    from PIL import ImageDraw
    for view, axis in (("side2", "side_L"), ("full", "side_R"), ("full", "front"), ("back", "back"), ("full", "top"), ("back", "top")):
        u, v, a, b = rectify((lo, h, F), view, axis); np.savez(TMP / f"rect-{view}-{axis}.npz", u=u, v=v, a=a, b=b); g = (np.minimum(255, (a / 255.) ** .6 * 280)).astype(np.uint8); e = np.zeros(b.shape, bool); e[1:] |= b[1:] != b[:-1]; e[:, 1:] |= b[:, 1:] != b[:, :-1]; g[e] = (255, 40, 40); i = Image.fromarray(g); D = ImageDraw.Draw(i)
        for x in range(int(u[0]), int(u[-1]) + 1, 5): j = (x - u[0]) * 12; D.line([(j, 0), (j, i.height)], fill=(0, 120, 200) if x % 10 == 0 else (0, 60, 90)); D.text((j + 1, 1), str(x), fill=(255, 255, 0))
        for z in range(int(v[-1]), int(v[0]) + 1, 5): j = (v[0] - z) * 12; D.line([(0, j), (i.width, j)], fill=(0, 120, 200) if z % 10 == 0 else (0, 60, 90)); D.text((1, j + 1), str(z), fill=(255, 255, 0))
        i.save(TMP / f"rect-{view}-{axis}.png")

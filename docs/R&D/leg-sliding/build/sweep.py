"""Room for moving parts: distance fields of solids, the space a part sweeps, cutters, and simple shapes. Frame K = F_knee (X outer, Y front, Z up), mm.
Used by knee_slide.py; nothing in here knows a part name, so it can serve another joint as well."""
import math

import manifold3d as mf
import numba as nb
import numpy as np
import scipy.ndimage as nd
from scipy.spatial import cKDTree

H = 0.28                                                     # grid of the swept fields, mm


def ap(M, p):
    return np.asarray(p) @ M[:3, :3].T + M[:3, 3]


def vt(m):
    q = m.to_mesh()
    return np.asarray(q.vert_properties)[:, :3].astype(np.float64), np.asarray(q.tri_verts).astype(np.int32)


def box(m):
    b = np.array(m.bounding_box())
    return b[:3], b[3:]


def bits(m):
    return sorted(m.decompose(), key=lambda q: -q.volume())


# ------------------------------------------------------------------ distance fields
class Field:
    """Signed distance to a list of solids on a regular grid, capped at band."""
    def __init__(s, solids, lo, hi, h=H, band=1.2):
        s.lo, s.h, s.band = np.array(lo, float), h, band
        n = np.ceil((np.array(hi, float) - s.lo) / h).astype(int) + 1
        s.D = np.full(n, band, np.float32)
        for m in solids:
            a, b = box(m)
            p, q = np.maximum(a - band, s.lo), np.minimum(b + band, s.lo + h * (n - 1))
            if (p >= q).any():
                continue
            i0 = np.maximum(np.floor((p - s.lo) / h).astype(int), 0)
            i1 = np.minimum(np.ceil((q - s.lo) / h).astype(int) + 1, n)
            V, T = vt(m)
            lo_ = s.lo + i0 * h
            occ = _fill(V + [1.3e-4, 2.7e-4, 0], T, lo_, h, *map(int, i1 - i0)) > 0
            near = nd.binary_dilation(occ) & ~nd.binary_erosion(occ)
            k = (nd.distance_transform_edt(~near) * h < band + h).ravel()
            g = np.stack(np.meshgrid(*[lo_[j] + h * np.arange(i1[j] - i0[j]) for j in range(3)], indexing="ij"), -1).reshape(-1, 3)
            d = np.full(len(g), band, np.float32)
            d[k] = np.minimum(cKDTree(_sample(V, T, h * 0.45, lo_ - band, lo_ + h * (i1 - i0) + band)).query(g[k], distance_upper_bound=band * 1.8, workers=6)[0], band)
            sl = tuple(slice(a_, b_) for a_, b_ in zip(i0, i1))
            s.D[sl] = np.minimum(s.D[sl], np.where(occ.ravel(), -d, d).reshape(occ.shape))

    def at(s, P):
        return _tri(s.D, s.lo, s.h, np.asarray(P, float).reshape(-1, 3), s.band)


def grid(lo, h, D, band=2.0):
    s = Field.__new__(Field)
    s.lo, s.h, s.D, s.band = np.array(lo, float), h, np.asarray(D, np.float32), band
    return s


def _sample(V, T, step, lo, hi):
    """Points on the surface at most 'step' apart, inside a box."""
    P = V[T]
    T = T[((P.max(1) > lo) & (P.min(1) < hi)).all(1)]
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.maximum(1, np.ceil(np.maximum.reduce([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)]) / step).astype(int))
    out = [V[np.unique(T)]]
    for k in np.unique(n):
        i = n == k
        u = np.array([(x / k, y / k) for x in range(k + 1) for y in range(k + 1 - x)])
        out.append((a[i][:, None] + (b - a)[i][:, None] * u[None, :, :1] + (c - a)[i][:, None] * u[None, :, 1:]).reshape(-1, 3))
    return np.concatenate(out)


@nb.njit(parallel=True, cache=True)
def _tri(D, lo, h, P, out):
    r = np.empty(len(P), np.float32)
    n0, n1, n2 = D.shape
    for i in nb.prange(len(P)):
        x, y, z = (P[i, 0] - lo[0]) / h, (P[i, 1] - lo[1]) / h, (P[i, 2] - lo[2]) / h
        if x < 0 or y < 0 or z < 0 or x >= n0 - 1 or y >= n1 - 1 or z >= n2 - 1:
            r[i] = out
            continue
        a, b, c = int(x), int(y), int(z)
        u, v, w = x - a, y - b, z - c
        r[i] = ((D[a, b, c] * (1 - w) + D[a, b, c + 1] * w) * (1 - v) + (D[a, b + 1, c] * (1 - w) + D[a, b + 1, c + 1] * w) * v) * (1 - u) + \
               ((D[a + 1, b, c] * (1 - w) + D[a + 1, b, c + 1] * w) * (1 - v) + (D[a + 1, b + 1, c] * (1 - w) + D[a + 1, b + 1, c + 1] * w) * v) * u
    return r


@nb.njit(cache=True)
def _fill(V, T, lo, h, nx, ny, nz):
    """Occupancy of a closed mesh: crossings of vertical rays."""
    o = np.zeros((nx, ny, nz), np.int8)
    for t in range(len(T)):
        a, b, c = V[T[t, 0]], V[T[t, 1]], V[T[t, 2]]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if ar == 0:
            continue
        s = 1 if ar > 0 else -1
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        for i in range(max(0, int(np.ceil((x0 - lo[0]) / h))), min(nx - 1, int(np.floor((x1 - lo[0]) / h))) + 1):
            for j in range(max(0, int(np.ceil((y0 - lo[1]) / h))), min(ny - 1, int(np.floor((y1 - lo[1]) / h))) + 1):
                x, y = lo[0] + i * h, lo[1] + j * h
                u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / ar
                v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / ar
                w = 1 - u - v
                if u >= 0 and v >= 0 and w >= 0:
                    k = int(np.ceil((u * a[2] + v * b[2] + w * c[2] - lo[2]) / h))
                    if k < nz:
                        o[i, j, max(k, 0)] -= s
    for i in range(nx):
        for j in range(ny):
            n = 0
            for k in range(nz):
                n += o[i, j, k]
                o[i, j, k] = 1 if n > 0 else 0
    return o


@nb.njit(parallel=True, cache=True)
def _sweep(D, lo, h, band, glo, gh, n0, n1, n2, M):
    out = np.full((n0, n1, n2), band, np.float32)
    m0, m1, m2 = D.shape
    for i in nb.prange(n0):
        for j in range(n1):
            for l in range(n2):
                px, py, pz = glo[0] + i * gh, glo[1] + j * gh, glo[2] + l * gh
                best = band
                for k in range(len(M)):
                    x = (M[k, 0, 0] * px + M[k, 0, 1] * py + M[k, 0, 2] * pz + M[k, 0, 3] - lo[0]) / h
                    y = (M[k, 1, 0] * px + M[k, 1, 1] * py + M[k, 1, 2] * pz + M[k, 1, 3] - lo[1]) / h
                    z = (M[k, 2, 0] * px + M[k, 2, 1] * py + M[k, 2, 2] * pz + M[k, 2, 3] - lo[2]) / h
                    if x < 0 or y < 0 or z < 0 or x >= m0 - 1 or y >= m1 - 1 or z >= m2 - 1:
                        continue
                    a, b, c = int(x), int(y), int(z)
                    u, v, w = x - a, y - b, z - c
                    r = ((D[a, b, c] * (1 - w) + D[a, b, c + 1] * w) * (1 - v) + (D[a, b + 1, c] * (1 - w) + D[a, b + 1, c + 1] * w) * v) * (1 - u) + \
                        ((D[a + 1, b, c] * (1 - w) + D[a + 1, b, c + 1] * w) * (1 - v) + (D[a + 1, b + 1, c] * (1 - w) + D[a + 1, b + 1, c + 1] * w) * v) * u
                    if r < best:
                        best = r
                out[i, j, l] = best
    return out


def swept(field, rel, lo, hi, h=H):
    """Smallest distance to the field over all poses. rel: matrices target body -> body of the field."""
    lo = np.array(lo, float)
    n = np.ceil((np.array(hi, float) - lo) / h).astype(int) + 1
    return grid(lo, h, _sweep(field.D, field.lo, field.h, field.band, lo, h, *map(int, n), np.asarray(rel, float)), field.band)


def solid(g, level=0.0):
    """Closed solid {field < level} of a grid; a touch of smoothing if the cubes give a pinched mesh."""
    from skimage.measure import marching_cubes
    for sm in (0, .35, .5, .7):
        D = np.pad(nd.gaussian_filter(g.D, sm) if sm else g.D, 1, constant_values=max(g.band, level + 1))
        if D.min() >= level:
            return mf.Manifold()
        v, t, _, _ = marching_cubes(D, level)
        v = ((v - 1) * g.h + g.lo).astype(np.float32)
        for u in (t, t[:, ::-1]):
            m = mf.Manifold(mf.Mesh(v, u.astype(np.uint32)))
            if m.status() == mf.Error.NoError and m.volume() > 0:
                return m.simplify(0.02)
    raise SystemExit("no closed mesh")


# ------------------------------------------------------------------ shapes in K
def cube(lo, hi):
    return mf.Manifold.cube(np.subtract(hi, lo).tolist()).translate(list(map(float, lo)))


def section(p):
    p = np.asarray(p, float)
    a = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return mf.CrossSection([p if a > 0 else p[::-1]])


def prism(poly, x0, x1):
    """Polygon in (y, z), extruded along x."""
    return section(poly).extrude(x1 - x0).transform(np.array([[0, 0, 1.0, x0], [1, 0, 0, 0], [0, 1, 0, 0]]))


def bar(p, q, r, n=32):
    """Round bar from p to q."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    l = np.linalg.norm(d)
    z = d / l
    x = np.cross([0.3, 1, 0.1], z)
    x /= np.linalg.norm(x)
    return mf.Manifold.cylinder(l, r, r, n).transform(np.c_[x, np.cross(z, x), z, p])


def block(c, u, v, half):
    """Box with centre c, first side along u, second in the plane of u and v."""
    u = np.array(u, float) / np.linalg.norm(u)
    v = np.array(v, float) - u * (np.array(v, float) @ u)
    v /= np.linalg.norm(v)
    return mf.Manifold.cube([2 * h for h in half], True).transform(np.c_[u, v, np.cross(u, v), np.array(c, float)])


def ring(c, r0, r1, a0, a1, x0, x1, n=60):
    """Ring sector about the axis through (y, z) = c parallel to X; angles in degrees from the front (+Y) towards up."""
    a = np.radians(np.linspace(a0, a1, n))
    arc = lambda r: np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]
    return prism(np.r_[arc(r1), arc(r0)[::-1]], x0, x1)


def turned(c, xs, r0, r1, a0, a1, n=64):
    """Sector of a turned body: radius r0(x) ... r1(x) about the axis through c, closed solid."""
    a, sec = np.radians(np.linspace(a0, a1, n)), np.r_[np.c_[xs, r1], np.c_[xs, r0][::-1]]
    m, h = len(sec), len(xs)
    V = np.stack([np.tile(sec[:, 0], (n, 1)), c[0] + sec[None, :, 1] * np.cos(a)[:, None], c[1] + sec[None, :, 1] * np.sin(a)[:, None]], -1).reshape(-1, 3)
    T = []
    for i in range(n - 1):
        for j in range(m):
            k = (j + 1) % m
            T += [[i * m + j, (i + 1) * m + j, (i + 1) * m + k], [i * m + j, (i + 1) * m + k, i * m + k]]
    for e, flip in ((0, 0), ((n - 1) * m, 1)):
        for j in range(h - 1):
            q = [[e + j, e + j + 1, e + m - 2 - j], [e + j, e + m - 2 - j, e + m - 1 - j]]
            T += [t[::-1] for t in q] if flip else q
    T = np.array(T, np.uint32)
    M = mf.Manifold(mf.Mesh(V.astype(np.float32), T))
    if M.status() != mf.Error.NoError or M.volume() < 0:
        M = mf.Manifold(mf.Mesh(V.astype(np.float32), T[:, ::-1]))
    assert M.status() == mf.Error.NoError, M.status()
    return M


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def add(L):
    return mf.Manifold.batch_boolean(list(L), mf.OpType.Add)

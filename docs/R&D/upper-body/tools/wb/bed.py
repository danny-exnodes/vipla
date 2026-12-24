"""Print bed: thin places, faces that look down, which way up, and packing on plates. Lengths in mm. Which supports and drain holes a part needs is decided in the slicer, not here.

Thickness: from evenly spread points of the surface a ray goes straight in; the way to the far side is the thickness there. Alone that is wrong at sharp edges, corners and tips:
on the lower body of 23 Dec 2026 (89 printed parts, 965,974 samples) 14,533 rays were shorter than 0.6 mm, 12,852 of them (88 %) at such places, and 81 parts would have been named instead of 44.
So a short ray counts only if the material goes on around it, see _is_wall."""
import re

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull, QhullError, cKDTree

from .load import METAL

LIMIT = 0.6                                                  # thinnest wall that is allowed
NOISE = 0.01                                                 # a wall of exactly the limit measures up to this much less, from circles drawn with corners
DENSITY, LEAST, MOST = 4.0, 4000, 100_000                    # samples per mm2, and per part
REACH = 1.5                                                  # a wall goes on for at least this many times its thickness, to all sides of the sample
OPPOSITE = 0.9                                               # cosine: the two faces of a narrow strip look away from each other within 26 degrees
TOGETHER = 1.0                                               # thin samples nearer than this are one spot
SKIN = 1e-3                                                  # the ray starts this deep under the surface
SIDES = [(np.cos(a), np.sin(a)) for a in np.arange(16) * np.pi / 8]
FLAT = 0.05                                                  # a face this near to the lowest point lies on the bed
FIT = 1e-6


def material(what):
    """'printed', 'bought' or 'unknown', from 'what' in the manifest as in load.py: 'tough resin; or brass' is printed, 'steel pin' is not."""
    first = what.split(";")[0]
    if re.match(r"(bought|Feetech)\b", what):
        return "bought"
    return "printed" if "resin" in first else "bought" if METAL.search(first) else "unknown"


def mesh_of(solid):
    m = solid.to_mesh()
    return np.asarray(m.vert_properties, float)[:, :3], np.asarray(m.tri_verts)


def _faces(V, T):
    """Area and outward unit normal of every triangle."""
    P = V[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    l = np.linalg.norm(n, axis=1)
    return l / 2, n / np.where(l > 0, l, 1)[:, None]


# ------------------------------------------------------------------ thickness
def _samples(solid):
    """Points spread evenly over the surface, always the same ones, with the outward normal. -> (points, normals, distance from one to the next)"""
    V, T = mesh_of(solid)
    a, N = _faces(V, T)
    n = int(np.clip(a.sum() * DENSITY, LEAST, MOST))
    c = np.cumsum(a)
    i = np.minimum(np.searchsorted(c, (np.arange(n) + 0.5) / n * c[-1]), len(a) - 1)
    k = np.arange(1, n + 1)
    u, v = k * 0.7548776662466927 % 1, k * 0.5698402909980532 % 1                        # R2 sequence: fills a large triangle without clumps
    out = u + v > 1
    u[out], v[out] = 1 - u[out], 1 - v[out]
    P = V[T[i]]
    return P[:, 0] + u[:, None] * (P[:, 1] - P[:, 0]) + v[:, None] * (P[:, 2] - P[:, 0]), N[i], float(np.sqrt(a.sum() / n))


def _way_through(solid, x, n, reach):
    """From the surface point x against its normal n: (thickness, normal of the far side), or None if it is more than reach."""
    start = x - SKIN * n
    for h in solid.ray_cast(tuple(start), tuple(start - reach * n)):
        if np.dot(h.normal, n) < 0:
            return SKIN + float(np.dot(start - h.position, n)), np.array(h.normal)
    return None


def _is_wall(solid, x, n, mm, far):
    """Is the material around this short ray thin as well? Looks to 16 sides from the middle of the ray.
    It goes on everywhere: a wall, or a web of any shape. It ends on both sides but goes on lengthwise: a strip or a rod, if its two faces are opposite.
    Otherwise it is an edge, a tip, or a rib lower than 1.5 times its width."""
    x = x - n * mm / 2
    a = np.cross(np.eye(3)[np.argmin(np.abs(n))], n)
    a /= np.linalg.norm(a)
    b, r = np.cross(n, a), REACH * mm
    ends = np.array([bool(solid.ray_cast(tuple(x), tuple(x + r * (c * a + s * b)))) for c, s in SIDES])
    if not ends.any():
        return True
    return -np.dot(far, n) > OPPOSITE and bool((~ends & ~np.roll(ends, 8) & np.roll(ends, 4) & np.roll(ends, -4)).any())


def thickness(solid, limit=LIMIT):
    """-> {samples, spacing, edges, spots}. edges: samples with a short ray that are no wall. spots: [{point, mm}], thinnest first, one for each place; point lies on the surface.
    A thinner place between two samples is possible."""
    X, N, spacing = _samples(solid)
    edges, thin = 0, []
    for x, n in zip(X, N):
        if (hit := _way_through(solid, x, n, limit)) and hit[0] < limit - NOISE:
            if _is_wall(solid, x, n, *hit):
                thin.append((hit[0], *x, *(x - n * hit[0] / 2)))
            else:
                edges += 1
    spots = []
    if thin:
        A = np.array(thin)
        near = cKDTree(A[:, 4:]).query_pairs(TOGETHER, output_type="ndarray")            # by the middle of the wall: both sides are one place
        k, group = connected_components(coo_matrix((np.ones(len(near)), near.T), shape=(len(A),) * 2), directed=False)
        best = [A[group == g][np.argmin(A[group == g, 0])] for g in range(k)]
        spots = [dict(point=b[1:4].tolist(), mm=round(float(b[0]), 3)) for b in sorted(best, key=lambda b: b[0])]
    return dict(samples=len(X), spacing=spacing, edges=edges, spots=spots)


def thin_spots(solid, limit=LIMIT):
    return thickness(solid, limit)["spots"]


# ------------------------------------------------------------------ which way up
def hanging(V, T, R, angle=45, normals=None):
    """Mask of the triangles that look down, less than `angle` degrees from flat, and do not lie on the bed. R turns the part, z is up."""
    n = _faces(V, T)[1] if normals is None else normals
    z = V @ R[2]
    return (n @ R[2] < -np.cos(np.radians(angle)) - 1e-9) & (z[T].max(1) > z.min() + FLAT)


def overhang(solid, R, angle=45):
    """mm2 that look down and hang in the air."""
    V, T = mesh_of(solid)
    return float(_faces(V, T)[0][hanging(V, T, np.asarray(R, float), angle)].sum())


def _yaw(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def _down(n, P):
    """The turn that points n down, with the smallest rectangle around the outline of the points P, long side along x."""
    x = np.cross(np.eye(3)[np.argmin(np.abs(n))], n)
    x /= np.linalg.norm(x)
    R = np.array([x, np.cross(-n, x), -n])
    Q = (P @ R.T)[:, :2]
    try:
        Q = Q[ConvexHull(Q).vertices]
    except QhullError:                                       # no area
        return R
    e = np.roll(Q, -1, axis=0) - Q
    a = np.arctan2(e[:, 1], e[:, 0])                         # the smallest rectangle lies along one side of the outline
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    w, d = np.ptp(c * Q[:, 0] + s * Q[:, 1], axis=1), np.ptp(c * Q[:, 1] - s * Q[:, 0], axis=1)
    k = np.argmin(w * d)
    return _yaw(-a[k] + (0 if w[k] >= d[k] else np.pi / 2)) @ R


def turns(solid):
    """[{R, size, overhang, corners}], least overhang first, then lowest: the part on its 12 largest sides, on the 6 sides of its coordinates, and on the 6 of its own long, middle and short axis."""
    V, T = mesh_of(solid)
    H, F = mesh_of(solid.hull())
    a, n = _faces(H, F)
    side = np.unique(np.round(n, 2), axis=0, return_inverse=True)[1].ravel()
    flat = [n[side == k][np.argmax(a[side == k])] for k in np.argsort(-np.bincount(side, a))[:12]]
    own = np.linalg.eigh(np.cov(H.T))[1].T
    ways = []
    for d in [*flat, *np.eye(3), *-np.eye(3), *own, *-own]:
        d = d / np.linalg.norm(d)
        if all(d @ w < np.cos(np.radians(5)) for w in ways):
            ways.append(d)
    area, normals = _faces(V, T)
    out = []
    for d in ways:
        R = _down(d, H)
        out.append(dict(R=R, size=tuple(np.ptp(H @ R.T, axis=0).tolist()), overhang=float(area[hanging(V, T, R, normals=normals)].sum()), corners=H))
    return sorted(out, key=lambda t: (round(t["overhang"]), t["size"][2]))


def suggest(solid):
    return [t["R"] for t in turns(solid)]


def fits(size, bed):
    (w, d, h), (W, D, H) = size, bed
    return h <= H + FIT and min(w, d) <= min(W, D) + FIT and max(w, d) <= max(W, D) + FIT


def place(turns, bed, only=None):
    """The first turn that fits on the bed, as {turn, R, size}; `only` = number of the one that must be used. None: none fits. If the rectangle is too long, slantwise is tried too."""
    for i, t in enumerate(turns):
        if only not in (None, i) or t["size"][2] > bed[2] + FIT:
            continue
        for a in (0, *range(5, 180, 5)):
            R = _yaw(np.radians(a)) @ t["R"]
            size = tuple(np.ptp(t["corners"] @ R.T, axis=0).tolist())
            if fits(size, bed):
                return dict(turn=i, R=R, size=size)
    return None


# ------------------------------------------------------------------ packing
def pack(parts, bed, gap=3.0):
    """parts = {name: (width, depth, height)}, bed = (width, depth, height) -> plates, each a list of {name, x, y, w, d, quarter}: rectangle from (x, y), quarter = turned by 90 degrees.
    In rows, the deepest parts first. A part that does not fit is an error that names it: nobody may take it for packed."""
    if large := [n for n, s in parts.items() if not fits(s, bed)]:
        raise ValueError(f"larger than the bed: {', '.join(large)}")
    W, D = bed[:2]
    todo = []
    for n, (w, d, _) in parts.items():
        long, short = max(w, d), min(w, d)
        a, b = (long, short) if long <= W + FIT and short <= D + FIT else (short, long)
        todo.append((-b, -a, n, a != w))
    plates, rows, free = [], [], []                          # rows: [plate, y, depth, next x]; free: next y of each plate
    for b, a, n, quarter in sorted(todo):
        a, b = -a, -b
        row = next((r for r in rows if b <= r[2] and r[3] + a <= W + FIT), None)
        if row is None:
            k = next((k for k, y in enumerate(free) if y + b <= D + FIT), None)
            if k is None:
                k = len(plates)
                plates.append([])
                free.append(0.0)
            row = [k, free[k], b, 0.0]
            rows.append(row)
            free[k] += b + gap
        plates[row[0]].append(dict(name=n, x=row[3], y=row[1], w=a, d=b, quarter=quarter))
        row[3] += a + gap
    return plates

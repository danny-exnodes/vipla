"""POST /api/bore {solid, points: three clicks in mm of the body, reach: mm a click may lie beside the wall} -> the round wall that was meant, fitted to the corners of the shape.

A circle through the clicks is not the hole: they land on the rounded edge, on the near or the far rim, or a little beside it. So the walls near the clicks are looked for in the mesh:
facets parallel to one axis, joined by small angles, with their corners on one circle. Shapes may be clean or remeshed. Answer:
  {found: true, diameter, hole: true | false = pin, centre, axis, off_mm: farthest click from the wall, others: diameters of other walls that near}  or  {found: false, reason}"""
import itertools

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from trimesh.triangles import closest_point

from .model import read_mesh
from .server import ApiError, finite

SMOOTH = np.radians(35)                                      # between two facets of a round wall; more is an edge, so a hexagon is not round
FLAT = 0.1                                                   # |normal . axis| of a wall parallel to the axis; a remeshed wall is uneven by some degrees
ROUND = 0.02                                                 # mm, the corners of a wall may lie this far off its circle
ARC = np.radians(60)                                         # a shorter piece of a circle is just a curved surface
RIM = 0.5                                                    # mm, a rounded edge: the wall begins this much deeper than what is clicked
TRIES = 300                                                  # directions that are compared, 4 of each kind are followed


def _circles(P):
    """Centres and radii through n x 3 points of the plane; not finite for points in a line."""
    a, u, v = P[:, 0], P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    d, uu, vv = 2 * (u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), (u * u).sum(1), (v * v).sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.c_[v[:, 1] * uu - u[:, 1] * vv, u[:, 0] * vv - v[:, 0] * uu] / d[:, None]
    return a + c, np.linalg.norm(c, axis=1)


def _fit(p):
    """Least squares circle through m x 2 points -> (centre, radius)"""
    m = p.mean(0)
    x = np.linalg.lstsq(np.c_[2 * (p - m), np.ones(len(p))], ((p - m) ** 2).sum(1), rcond=None)[0]
    return x[:2] + m, float(np.sqrt(max(x[2] + x[:2] @ x[:2], 0)))


def _best(D, near, w):
    """The four directions of D (unit) that most of the weight w agrees with. near(D) -> D x w: does it agree?"""
    out, hit, w = [], near(D), w.copy()
    for _ in range(4):
        v = hit @ w
        i = int(np.argmax(v))
        if v[i] <= 0:
            break
        out.append(D[i])
        w[hit[i]] = 0
    return out


def _axes(n, area, close, e, long):
    """Where the axis may point: along the edges between neighbouring facets of a clean round wall (e, long), square to a flat face, or square to most of what lies close to the clicks."""
    dice, out = np.random.default_rng(1), []
    def some(w):
        return dice.choice(len(w), min(TRIES, np.count_nonzero(w)), replace=False, p=w / w.sum())
    if len(e):
        out += _best(e[some(long)], lambda D: np.abs(D @ e.T) > 0.9998, long)
    out += _best(n[some(area)], lambda D: np.abs(D @ n.T) > 0.999, area)
    k = np.flatnonzero(close)
    if len(k) > 2:
        w = area[k] / area[k].sum()
        x = np.cross(n[dice.choice(k, TRIES, p=w)], n[dice.choice(k, TRIES, p=w)])
        l = np.linalg.norm(x, axis=1)
        if (l > 0.3).any():
            out += _best(x[l > 0.3] / l[l > 0.3, None], lambda D: np.abs(D @ n[k].T) < FLAT / 2, w)
    return out


def walls(V, T, P, reach):
    """Round walls that all three points P are near to: rows (rms distance, largest distance, diameter, hole, centre, axis), the nearest first."""
    mid, size = P.mean(0), np.linalg.norm(P - P.mean(0), axis=1).max()
    X = V[T].astype(float)
    far = 3 * (size + reach) + 1
    X = X[(X.min(1) < mid + far).all(1) & (X.max(1) > mid - far).all(1)]
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    l = np.linalg.norm(n, axis=1)
    X, n, area = X[l > 1e-9], n[l > 1e-9] / l[l > 1e-9, None], l[l > 1e-9]
    away = np.array([np.linalg.norm(closest_point(X, np.broadcast_to(p, (len(X), 3))) - p, axis=1) for p in P]) if len(X) else np.empty((3, 0))
    if len(X) < 6 or away.min(1).max() > reach + RIM:
        return []
    ids = np.unique(np.round(X.reshape(-1, 3), 5), axis=0, return_inverse=True)[1].reshape(-1, 3)
    E = np.sort(np.concatenate([ids[:, [0, 1]], ids[:, [1, 2]], ids[:, [2, 0]]]), 1)
    ends, tri = np.concatenate([X[:, [0, 1]], X[:, [1, 2]], X[:, [2, 0]]]), np.tile(np.arange(len(X)), 3)
    o = np.lexsort(E.T)
    same = (E[o][1:] == E[o][:-1]).all(1)
    i, j, edge = tri[o][:-1][same], tri[o][1:][same], ends[o][:-1][same]
    turn = np.arccos(np.clip((n[i] * n[j]).sum(1), -1, 1))
    d = edge[:, 1] - edge[:, 0]
    long, joined = np.linalg.norm(d, axis=1), turn < SMOOTH
    bent = joined & (turn > np.radians(0.5)) & (long > 1e-3)

    def along(axis):
        side = np.abs(n @ axis) < FLAT
        k = joined & side[i] & side[j]
        label = connected_components(coo_matrix((np.ones(k.sum()), (i[k], j[k])), shape=(len(X), len(X))), directed=False)[1]
        near = [set(label[side & (r <= reach + RIM)]) for r in away]
        for c in set.intersection(*near):
            wall = np.flatnonzero((label == c) & side)
            yield wall

    found = []
    for axis in _axes(n, area, (away <= reach + 2 * RIM).any(0), d[bent] / long[bent, None], long[bent]):
        for wall in along(axis):
            w = _wall(X[wall], n[wall], area[wall], away[:, wall], P, axis, reach)
            if w is None:
                continue
            for better in along(w[5]):                       # once more along the axis of the wall itself
                if v := _wall(X[better], n[better], area[better], away[:, better], P, w[5], reach):
                    found.append(v)
    found.sort(key=lambda w: w[0])
    return found


def _wall(X, n, area, away, P, axis, reach):
    """One joined group of facets: the circle that most corners near the clicks lie on, or None."""
    x = np.cross(np.eye(3)[np.argmin(np.abs(axis))], axis)
    x /= np.linalg.norm(x)
    B = np.stack([x, np.cross(axis, x)])
    F, N = X @ B.T, n @ B.T                                  # facets seen along the axis
    corners = np.unique(np.round(F.reshape(-1, 2), 4), axis=0)
    if len(corners) < 5:
        return None
    pick = [np.argsort(np.linalg.norm(corners - F[f].mean(0), axis=1))[:8] for f in away.argmin(1)]
    three = np.unique(np.sort(np.array(list(itertools.product(*pick))), 1), axis=0)
    C, R = _circles(corners[three])
    good = np.isfinite(R) & (R < 1e3)
    if not good.any():
        return None
    on = np.abs(np.linalg.norm(corners[None] - C[good][:, None], axis=2) - R[good][:, None]) < ROUND
    on = on[np.argmax(on.sum(1))]
    for _ in range(4):                                       # from the corners near the clicks to the whole wall
        if on.sum() < 4:
            return None
        c, r = _fit(corners[on])
        on = np.abs(np.linalg.norm(corners - c, axis=1) - r) < ROUND
    off = F.mean(1) - c
    radial = (off * N).sum(1) / np.maximum(np.linalg.norm(off, axis=1), 1e-9)
    mine = (np.abs(np.linalg.norm(F - c, axis=2) - r) < ROUND).all(1) & (np.abs(radial) > 0.9)
    if mine.sum() < 6:
        return None
    far = away[:, mine].min(1)
    if (far > away.min(1) + 0.1).any():                      # a click belongs to a flat piece, or to another circle, of the same group
        return None
    c, r = _fit(np.unique(np.round(F[mine].reshape(-1, 2), 4), axis=0))
    way = np.sort(np.arctan2(*(F[mine].reshape(-1, 2) - c).T))
    arc = 2 * np.pi - np.diff(np.r_[way, way[0] + 2 * np.pi]).max()
    if arc < ARC or far.max() > RIM + min(reach, 0.6 * r):
        return None
    if far.max() > 0.1:                                      # not on the wall itself: then they must at least lie round it
        t = np.sort(np.arctan2(*((P @ B.T) - c).T))
        if np.diff(np.r_[t, t[0] + 2 * np.pi]).max() > np.radians(240):
            return None
    own = np.linalg.eigh((n[mine] * area[mine, None]).T @ n[mine])[1][:, 0]       # square to all normals of the wall
    h = X[mine] @ axis
    height = np.clip((P @ axis).mean(), h.min(), h.max())
    return float(np.sqrt((far ** 2).mean())), float(far.max()), 2 * r, bool(np.median(radial[mine]) < 0), c @ B + height * axis, own * np.sign(own @ axis)


def bore(app, req):
    d, m = req.json(), app.model
    solid, P, reach = d.get("solid"), d.get("points"), d.get("reach")
    part = solid if solid in m.parts else solid.removeprefix("R_") if isinstance(solid, str) else None
    if part not in m.parts or solid != part and m.parts[part].copies != 2 or not m.parts[part].sha:
        raise ApiError(400, "không có mảnh này trong cụm")
    if not isinstance(P, list) or len(P) != 3 or not all(isinstance(p, list) and len(p) == 3 and all(map(finite, p)) for p in P):
        raise ApiError(400, "points phải là ba điểm, mỗi điểm ba số")
    if not finite(reach) or not 0 <= reach <= 100:
        raise ApiError(400, "reach phải là số mm")
    V, T, _ = read_mesh(m.parts[part].sha, m.cache)
    side = np.array([1 if solid == part else -1, 1, 1])      # the right copy is the mirror image
    found = walls(V, T, np.array(P, float) * side, float(reach))
    if not found:
        return dict(found=False, reason="Ba điểm không nằm trên cùng một thành tròn, hoặc mặt cong ở đó quá thô để đo. Thử ba điểm khác, xa hai đầu của thành hơn.")
    _, off, D, hole, centre, axis = found[0]
    others = sorted({round(w[2], 2) for w in found[1:] if abs(w[2] - D) > ROUND})
    return dict(found=True, diameter=round(D, 4), hole=hole, centre=(centre * side).tolist(), axis=(axis * side).tolist(), off_mm=round(off, 3), others=others)


ROUTES = [("POST", "/api/bore", bore)]

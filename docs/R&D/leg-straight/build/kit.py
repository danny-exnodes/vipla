"""Shape kit for the straight-leg prototype. Everything is built in WORLD mm of the LEFT leg, mean concept stance.

    from kit import *            # also brings in geo.py: X, Y, Z, allof, anyof, smax, vmax, sqrt, hypot, ...

A shape is an expression in X, Y, Z (negative = inside). Write it in a limb frame (X = w outer +, Y = front, Z = up) and give
the frame to Part(F=...), or turn it into a world expression with put(e, F). See README.md for examples and pitfalls."""
import hashlib
import json
import math
import os
import pathlib
import sys
import time

import numba as nb
import numpy as np
import scipy.ndimage as nd
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
LS = HERE.parent
ROOT = LS.parents[2]
sys.path[:0] = [str(ROOT / "docs/vipla/tools/armor-modules")]
_keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True              # docs/vipla is read-only for us
import geo  # noqa: E402
sys.dont_write_bytecode = _keep
from geo import *  # noqa: E402,F403
from geo import E, Tab, X, Y, Z, allof, at, atan2d, clip, compile_, cos, hypot, interp, lookup2, num, sin, smax, sqrt, vmax, vmin  # noqa: E402

CACHE = pathlib.Path(os.environ.get("LSB_CACHE", "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/tools/cache"))
CACHE_MB = 1500
CAM = json.loads((LS / "cameras.json").read_text(encoding="utf-8"))
REF = json.loads((HERE / "ref/parts-ref.json").read_text(encoding="utf-8"))
PARTS = {p["id"]: p for p in REF["parts"]}
CLASSES = ["background", "white", "carbon", "mesh", "black", "gunmetal", "light", "gold"]
COLOURS = {"white": (232, 235, 237), "carbon": (52, 58, 70), "mesh": (74, 82, 84), "black": (22, 22, 24), "gunmetal": (124, 118, 110),
           "light": (178, 184, 180), "gold": (176, 128, 52)}
ZONES = ["thigh", "knee", "shin", "foot"]
VIEWS = {"full_R": ("full", "R"), "full_L": ("full", "L"), "side2": ("side2", "L"), "side2_far": ("side2", "R"),
         "back_L": ("back", "L"), "back_R": ("back", "R"), "close_R": ("e8001", "R"), "close_L": ("e8001", "L")}
RAD = math.pi / 180


# ------------------------------------------------------------------ frames (4x4, local -> world, LEFT leg)
def _unit(v):
    return v / np.linalg.norm(v)


def _frame(o, w, up):
    """w = outer axis, z = 'up' made square to it, y = front. Determinant -1 on the left leg (see README)."""
    w = _unit(np.asarray(w, float))
    z = _unit(up - (up @ w) * w)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = w, np.cross(w, z), z, o
    return M


def _axis(k):
    a = CAM["disc_axis_deg"][k]
    az, el = a["azimuth"] * RAD, a["elevation"] * RAD
    return np.array([-math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])      # mirrored to the left leg


def pt(F, p):
    """Local -> world points."""
    return np.asarray(p, float) @ F[:3, :3].T + F[:3, 3]


def loc(F, p):
    """World -> local points."""
    return (np.asarray(p, float) - F[:3, 3]) @ np.linalg.inv(F[:3, :3]).T


F_leg = np.array(CAM["stance"]["mean"]["L"])                 # leg frame of leg2.py and critic-sections.json
F_thigh = F_shin = F_leg
_LP = {k: np.array(v) for k, v in CAM["concept_points_leg"].items()}
_up = np.array([0, 0, 1.0])
F_knee = _frame(pt(F_leg, _LP["kn"]), _axis("kn"), F_leg[:3, 2])          # disc faces at x = +-18.6
F_ankle = _frame(pt(F_leg, _LP["an"]), _axis("an"), _up)                  # disc faces at x = +-12.6
F_hip = _frame(pt(F_leg, _LP["hp"]), _axis("hp"), F_leg[:3, 2])           # origin on the OUTER face of the hip disc
_g = CAM["sole_right_leg"]["toe_out_deg"] * RAD
F_foot = _frame([*pt(F_leg, _LP["an"])[:2], 0.0], [-math.cos(_g), -math.sin(_g), 0], _up)            # floor under the ankle, y to the toe
FRAMES = {"leg": F_leg, "thigh": F_thigh, "knee": F_knee, "shin": F_shin, "ankle": F_ankle, "foot": F_foot, "hip": F_hip}
BOX = {"thigh": (F_leg, [-38, -44, -6], [34, 40, 128]), "knee": (F_leg, [-26, -40, -36], [28, 34, 36]),
       "shin": (F_leg, [-28, -52, -118], [30, 12, 4]), "foot": (F_foot, [-26, -34, -1], [26, 64, 62])}
SOLE = {k: dict(centre=loc(F_foot, [-v["centre"][0], v["centre"][1], 0])[:2], half_len=v["half_len"], half_wid=v["half_wid"])
        for k, v in CAM["sole_right_leg"].items() if k != "toe_out_deg"}


def local(F):
    """World expressions of the local coordinates (w, y, z) of a frame."""
    I = np.linalg.inv(F)
    return tuple(X * float(I[i, 0]) + Y * float(I[i, 1]) + Z * float(I[i, 2]) + float(I[i, 3]) for i in range(3))


def put(e, F):
    """Local expression -> world expression."""
    return at(e, local(F))


def wbox(F, lo, hi):
    """World box around a local box."""
    c = pt(F, np.array([[(lo, hi)[i >> k & 1][k] for k in range(3)] for i in range(8)]))
    return c.min(0), c.max(0)


# ------------------------------------------------------------------ cameras: mean-stance left-leg world -> pixels
_AF = {v: np.array(REF["views"][v]["full_from_close"]) for v in ("close_R", "close_L")}


def camera(view, stance="view"):
    """(3x4 matrix, focal length in px). stance 'view': the leg is moved by the small per-view correction of cameras.json; 'mean': not."""
    cam, sd = VIEWS[view]
    f = CAM["views"]["full" if cam == "e8001" else cam]["K"][0][0]
    if cam == "e8001":          # close-up through the per-leg affine of map-thigh.json (0.76 px) instead of the global similarity (2.8 px)
        A = np.linalg.inv(_AF[view])
        P = A @ np.array(CAM["views"]["full"]["P"])
        f *= math.sqrt(abs(np.linalg.det(A[:2, :2])))
        cam = "full"
    else:
        P = np.array(CAM["views"][cam]["P"])
    return P @ np.array(CAM["stance"][cam if stance == "view" else "mean"][sd]) @ np.linalg.inv(F_leg), f


def uv(view, p, stance="view"):
    """World points -> pixels (n, 2)."""
    M, _ = camera(view, stance)
    q = np.atleast_2d(p) @ M[:, :3].T + M[:, 3]
    return q[:, :2] / q[:, 2:]


def px_mm(view, p=None, stance="view"):
    """Pixels per mm at a world point (default: knee centre)."""
    M, f = camera(view, stance)
    return f / float((F_knee[:3, 3] if p is None else np.asarray(p, float)) @ M[2, :3] + M[2, 3])


def ray(view, px, stance="view"):
    """Camera centre and unit directions through pixels, in the build world."""
    M, _ = camera(view, stance)
    I = np.linalg.inv(M[:, :3])
    q = np.atleast_2d(np.asarray(px, float))
    d = np.c_[q, np.ones(len(q))] @ I.T
    d *= np.sign(d @ M[2, :3])[:, None]
    return -I @ M[:, 3], d / np.linalg.norm(d, axis=1, keepdims=True)


def triangulate(obs, stance="view"):
    """3D point closest to several image points. obs: [(view, (u, v)), ...]. Returns (world point, miss of each ray in mm)."""
    A, b, L = np.zeros((3, 3)), np.zeros(3), []
    for v, q in obs:
        o, d = ray(v, q, stance)
        Q = np.eye(3) - np.outer(d[0], d[0])
        A += Q
        b += Q @ o
        L.append((o, Q))
    p = np.linalg.solve(A, b)
    return p, [round(float(np.linalg.norm(Q @ (p - o))), 2) for o, Q in L]


# ------------------------------------------------------------------ 2D signed distance tables
@nb.njit(parallel=True, cache=True, fastmath=True)
def _poly_sdf(P, S, gx, gy):
    """P: segments (n, 4); S: 1 = segment of a closed ring, 0 = of an open line."""
    o = np.empty((len(gx), len(gy)), np.float32)
    for i in nb.prange(len(gx)):
        for j in range(len(gy)):
            x, y, m, c = gx[i], gy[j], 1e18, 0
            for k in range(len(P)):
                ax, ay, bx, by = P[k, 0], P[k, 1], P[k, 2], P[k, 3]
                ux, uy = bx - ax, by - ay
                L = ux * ux + uy * uy
                t = ((x - ax) * ux + (y - ay) * uy) / L if L > 0 else 0.0
                t = min(1.0, max(0.0, t))
                dx, dy = x - ax - t * ux, y - ay - t * uy
                m = min(m, dx * dx + dy * dy)
                if S[k] and (ay > y) != (by > y) and x < ux * (y - ay) / uy + ax:
                    c ^= 1
            o[i, j] = -math.sqrt(m) if c else math.sqrt(m)
    return o


def poly_table(polys, closed=True, h=0.1, margin=8.0, smooth=0.0):
    """Table of the signed distance to a list of polygons (closed) or the plain distance to polylines, in the units of the points."""
    polys = [np.asarray(p, float) for p in polys]
    seg = [np.c_[p, np.roll(p, -1, 0)] if closed else np.c_[p[:-1], p[1:]] for p in polys]
    q = np.concatenate(polys)
    lo, hi = q.min(0) - margin, q.max(0) + margin
    h = max(h, float((hi - lo).max()) / 1200)
    g = [lo[k] + h * np.arange(int((hi[k] - lo[k]) / h) + 2) for k in (0, 1)]
    if closed:
        D = np.min([_poly_sdf(s, np.ones(len(s), np.uint8), *g) for s in seg], 0)
    else:
        s = np.concatenate(seg)
        D = _poly_sdf(s, np.zeros(len(s), np.uint8), *g)
    return Tab(lo, (h, h), nd.gaussian_filter(D, smooth / h) if smooth else D)


def polygon(pts, a=Y, b=Z, r=0.0, h=0.1, smooth=0.0):
    """Extruded polygon, points (a, b) in mm. r rounds the convex corners. For a hole use vmax(outer, -hole)."""
    if r:
        from shapely.geometry import Polygon
        q = Polygon(pts).buffer(0).buffer(-r).buffer(r, 24)
        assert q.geom_type == "Polygon", "corner radius too large for this outline"
        pts = np.array(q.exterior.coords)[:-1]
    return lookup2(a, b, poly_table([pts], h=h, smooth=smooth))


def curve(pts, a=Y, b=Z, h=0.1):
    """Distance to an open polyline (a, b) in mm."""
    return lookup2(a, b, poly_table([pts], False, h))


# ------------------------------------------------------------------ solids in a local frame
def revolve(profile, r=0.0, h=0.06):
    """Turned part about the local X axis. profile: closed polygon of (x along the axis, radius); points on the axis have radius 0."""
    p = np.asarray(profile, float).copy()
    p[p[:, 1] <= 0, 1] = -4.0                                # close the outline below the axis so that no rounding appears at the centre
    return polygon(p, X, hypot(Y, Z), r=r, h=h)


def stepped_disc(face, back, rings, r=0.35):
    """Turned disc about X with a stepped face looking to +x. rings from the rim inwards: [(outer radius, x of the face there relative to 'face')].
    For the inner side of the leg use at(e, (-X, Y, Z))."""
    p = [(back, 0.0), (back, rings[0][0])]
    for i, (R, dx) in enumerate(rings):
        p += [(face + dx, R), (face + dx, rings[i + 1][0] if i + 1 < len(rings) else 0.0)]
    return revolve(p, r)


def lathe(profile, F, r=0.0, n=240, centre=(0.0, 0.0, 0.0), scale=1.0, flip=False):
    """Turned part as an exact mesh (trimesh, world) for Part(shape): rings stay clean at any pitch. profile as in revolve(); r rounds its convex corners.
    centre: where its axis lies in frame F; scale: factor on the radius; flip: turned to look to -x."""
    import trimesh
    from shapely.geometry import Polygon
    from shapely.geometry import box as rect
    p = np.asarray(profile, float).copy()
    solid = (p[:, 1] <= 0).any()
    p[p[:, 1] <= 0, 1] = -4.0
    q = Polygon(p).buffer(0).buffer(-r).buffer(r, 5) if r else Polygon(p).buffer(0)
    q = q.intersection(rect(-1e3, 0 if solid else 1e-3, 1e3, 1e3))
    c = np.array(q.exterior.coords)[:-1]
    c = c[np.r_[True, np.linalg.norm(np.diff(c, axis=0), axis=1) > 1e-4]]
    on = c[:, 1] < 1e-6
    if solid:                                                # open path from pole to pole
        k = next(i for i in range(len(c)) if on[i] and not on[(i + 1) % len(c)])
        c = np.roll(c, -k, 0)
        c = c[:next(i for i in range(1, len(c)) if c[i, 1] < 1e-6) + 1]
    m, a = len(c), np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.stack([np.repeat(c[:, :1], n, 1), c[:, 1:] * np.cos(a) * scale, c[:, 1:] * np.sin(a) * scale], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(m - 1 if solid else m), np.arange(n), indexing="ij")
    i, j, i2, j2 = i.ravel(), j.ravel(), (i.ravel() + 1) % m, (j.ravel() + 1) % n
    T = np.r_[np.c_[i * n + j, i2 * n + j, i2 * n + j2], np.c_[i * n + j, i2 * n + j2, i * n + j2]]
    if solid:                                                # one vertex at each pole
        T[T < n] = 0
        T[T >= (m - 1) * n] = (m - 1) * n
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    if flip:
        V[:, 0] *= -1
    t = trimesh.Trimesh(pt(F, V + np.asarray(centre, float)), T, process=False)
    t.remove_unreferenced_vertices()
    if t.volume < 0:
        t.invert()
    assert t.is_watertight, "lathe: open mesh"
    return t


def fair(S, area, lam, out=0.02):
    """Takes the ripples out of a coefficient table S[angle (periodic), height]: smallest fourth differences that stay near S. area: True where the
    surface is used; elsewhere it may move freely (weight out). lam 0.01-1: the larger, the calmer the reflections and the further from the outlines."""
    import scipy.sparse as sp
    from scipy.sparse.linalg import spsolve
    n, m = S.shape
    k = lambda c, r: sp.diags([np.full(r, float(v)) for v in c], range(len(c)), shape=(r, r + len(c) - 1))
    A = sp.diags([1.0, 1.0, -2.0, 1.0, 1.0], [1 - n, -1, 0, 1, n - 1], shape=(n, n)).tocsr()
    a, b, c = sp.kron(A @ A, sp.eye(m)), sp.kron(sp.eye(n), k((1, -4, 6, -4, 1), m - 4)), sp.kron(A, k((1, -2, 1), m - 2))
    w = np.where(area, 1.0, out).ravel()
    return spsolve((sp.diags(w) + lam * (a.T @ a + b.T @ b + 2 * c.T @ c)).tocsc(), w * S.ravel()).reshape(n, m)


def box(c, half, r=0.5):
    """Rounded box, centre c, half sizes."""
    q = [abs(v - float(c[i])) - (float(half[i]) - r) for i, v in enumerate((X, Y, Z))]
    return sqrt(sum(vmax(v, 0) ** 2 for v in q)) + vmin(vmax(*q), 0) - r


def rod(p, q, r):
    """Round rod from p to q with ball ends."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d, V = q - p, (X, Y, Z)
    t = clip(sum((V[i] - float(p[i])) * float(d[i]) for i in range(3)) / float(d @ d), 0, 1)
    return sqrt(sum((V[i] - float(p[i]) - t * float(d[i])) ** 2 for i in range(3))) - r


def loft(rows, smooth=2.0, cap=False):
    """Skin through (super)ellipse sections. rows: (z, centre_w, centre_y, half_w, half_y[, rot_deg[, n]]) in the local frame.
    n = 2 is an ellipse, 2.5-4 is squarer (one n per loft: the mean). The rows are smoothed along z (Gauss, mm). Open-ended unless cap."""
    T = np.array([[*r, *[0.0, 2.0][len(r) - 5:]] for r in rows], float)
    T = T[np.argsort(T[:, 0])]
    zz = np.linspace(T[0, 0], T[-1, 0], 400)
    cw, cy, a, b, rot = (float(T[0, k]) if np.ptp(T[:, k]) == 0 else interp(Z, zz, np.interp(zz, T[:, 0], T[:, k]), smooth) for k in range(1, 6))
    w, y, n = X - cw, Y - cy, float(T[:, 6].mean())
    s, k = (math.sin(rot * RAD), math.cos(rot * RAD)) if num(rot) else (sin(rot * RAD), cos(rot * RAD))
    u, v = (w * k + y * s) / a, (y * k - w * s) / b
    if n == 2:
        k0 = hypot(u, v) + 1e-4
        e = k0 * (k0 - 1) / (hypot(u / a, v / b) + 1e-4 / a)
    else:
        u, v = abs(u) + 1e-3, abs(v) + 1e-3
        g = (u ** n + v ** n) ** (1 / n)
        e = (g - 1) * g ** (n - 1) / hypot(u ** (n - 1) / a, v ** (n - 1) / b)
    return allof(e, Z - float(T[-1, 0]), float(T[0, 0]) - Z) if cap else e


def critic(zone, mode="view"):
    """Ellipse rows of critic-sections.json ('shin' or 'thigh') for loft(), frame F_leg. 'view' belongs to the default score stance."""
    d = json.loads((LS / "critic-sections.json").read_text(encoding="utf-8"))[zone]
    return [(r["z"], *(r[mode][k] for k in ("centre_w", "centre_y", "half_w_axis", "half_y_axis", "rot_deg"))) for r in d]


def polar(th, z, R, c=(0.0, -8.0), smooth=(0, 0)):
    """Star-shaped skin from a radius table R[len(th), len(z)] around the vertical line (w, y) = c, local frame.
    th: degrees in equal steps from -180 to 180 (0 = outer, 90 = front). smooth: Gauss in table cells (angle, height)."""
    R = np.asarray(R, float)[:-1]
    if any(smooth):
        R = nd.gaussian_filter(R, smooth, mode=("wrap", "nearest"))
    R = np.r_[R, R[:1]]
    dt, dz = float(th[1] - th[0]), float(z[1] - z[0])
    gt = np.gradient(np.r_[R[-2:-1], R, R[1:2]], dt * RAD, axis=0)[1:-1] / R
    q = np.sqrt(1 + gt ** 2 + np.gradient(R, dz, axis=1) ** 2)
    w, y = X - float(c[0]), Y - float(c[1])
    t = atan2d(y, w)
    r, q = (lookup2(t, Z, Tab((float(th[0]), float(z[0])), (dt, dz), D)) for D in (R, q))
    return (hypot(w, y) - r) / q


def polar_from(e, F, z, c=(0.0, -8.0), nth=181, rmax=60.0):
    """Radius table of a WORLD expression seen from the vertical axis c of frame F: (th, z, R) for polar(). Use it to smooth or edit a hull."""
    th, z, r = np.linspace(-180, 180, nth), np.asarray(z, float), np.arange(0.5, rmax, 0.5)
    T, H, Q = np.meshgrid(th * RAD, z, r, indexing="ij")
    v = ev(e, pt(F, np.stack([c[0] + Q * np.cos(T), c[1] + Q * np.sin(T), H], -1).reshape(-1, 3))).reshape(T.shape)
    k = np.where((v > 0).any(2), np.argmax(v > 0, 2), len(r) - 1).clip(1)
    a, b = (np.take_along_axis(v, i[..., None], 2)[..., 0] for i in (k - 1, k))
    return th, z, r[k - 1] + 0.5 * np.clip(a / np.where(a == b, 1, a - b), 0, 1)


def shell(outer, area=None, t=1.5, lip=2.0, lip_w=1.6, lip_r=0.8, inner_r=0.3):
    """Skin of thickness t under 'outer', kept where area < 0. Its edge gets an outer lip of radius lip_r and thickens inward to 'lip' over lip_w mm."""
    if area is None:
        return vmax(outer, -(outer + t))
    s = clip(area / lip_w + 1, 0, 1)
    d = t + (lip - t) * s * s * (3 - 2 * s)
    return smax(smax(outer, area, 1.17 * lip_r), -(outer + d), 1.17 * inner_r)


def groove(solid, outer, line, width=0.65, depth=0.4, r=0.2):
    """Engrave 'solid' along line = distance to a curve (curve, image_line, wrap(line=True)), depth measured from the skin 'outer'."""
    return smax(solid, -vmax(line - width / 2, -(outer + depth)), 1.17 * r)


# ------------------------------------------------------------------ expression values at points, camera rays on a surface
def ev(e, P):
    """Value of an expression at points (n, 3), in numpy."""
    P = np.atleast_2d(np.asarray(P, float))
    code, imm, nr, tabs = compile_(e)
    r = [None] * max(nr, 1)

    def tab(t, *a):
        c = [np.clip((v - t.lo[i]) / t.h[i], 0, t.n[i] - 1) for i, v in enumerate(a)]
        return nd.map_coordinates(t.d.reshape(t.n[:len(a)]), c, order=1)
    with np.errstate(all="ignore"):
        for (op, d, i, j, l), k in zip(code.tolist(), map(float, imm)):
            a, b, c = r[i], r[j] if j < len(r) else None, r[l] if l < len(r) else None
            if op == 0: o = np.full(len(P), k)
            elif op <= 3: o = P[:, op - 1]
            elif op == 4: o = a + b
            elif op == 5: o = a - b
            elif op == 6: o = a * b
            elif op == 7: o = a / b
            elif op == 8: o = -a
            elif op == 9: o = np.abs(a)
            elif op == 10: o = np.minimum(a, b)
            elif op == 11: o = np.maximum(a, b)
            elif op == 12: o = np.maximum(a, b) + np.maximum(k - np.abs(a - b), 0) ** 2 / k * 0.25
            elif op == 13: o = np.sqrt(np.maximum(a, 0))
            elif op == 14: o = np.sin(a)
            elif op == 15: o = np.cos(a)
            elif op == 16: o = np.degrees(np.arctan2(a, b))
            elif op == 17: o = np.hypot(a, b)
            elif op == 18: o = np.where(a < 0, b, c)
            elif op == 19: o = tab(tabs[j], a)
            elif op == 20: o = tab(tabs[l], a, b)
            elif op == 21: o = tab(tabs[int(k)], a, b, c)
            elif op == 22: o = np.maximum(a, 0) ** k
            elif op == 23: o = a + k
            elif op == 24: o = a * k
            elif op == 25: o = np.maximum(a, k)
            elif op == 26: o = np.minimum(a, k)
            elif op == 27: o = np.mod(a, k)
            elif op == 28: o = np.exp(a)
            else: o = np.log(a)
            r[d] = o
    return r[0]


def lift(view, px, surf, stance="view", span=90.0, step=0.4):
    """First hits of the camera rays through pixels on a WORLD expression. Returns (points (n, 3), miss in mm): a ray that passes beside the
    surface gives its closest point and how far off it was, so outline points still land on the silhouette."""
    o, d = ray(view, px, stance)
    t0 = float(np.median(d @ (F_leg[:3, 3] - o)))
    t = np.arange(t0 - span, t0 + span, step)
    v = ev(surf, (o + d[:, None] * t[None, :, None]).reshape(-1, 3)).reshape(len(d), -1)
    hit = (v[:, 1:] <= 0) & (v[:, :-1] > 0)
    has = hit.any(1)
    k, i = np.where(has, hit.argmax(1), v.argmin(1).clip(0, len(t) - 2)), np.arange(len(d))
    a, b = v[i, k], v[i, k + 1]
    s = np.where(has, a / np.where(a == b, 1, a - b), 0)
    return o + d * (t[k] + s * step)[:, None], np.where(has, 0, v.min(1))


# ------------------------------------------------------------------ cutting with map outlines
def ref_polys(view, *ids):
    """Pixel polygons of parts-ref.json parts in a view."""
    return [np.array(p) for i in ids for p in PARTS[i]["views"].get(view, [])]


def ref_line(view, part, name):
    """Polylines of a named line of parts-ref.json, e.g. ref_line('side2', 'shin_shell', 'shin_groove')."""
    return [np.array(q["pts"]) for q in PARTS[part]["lines"].get(view, []) if q["name"] == name]


def _cam_uvd(view, stance):
    M, f = camera(view, stance)
    q = [X * float(m[0]) + Y * float(m[1]) + Z * float(m[2]) + float(m[3]) for m in M]
    return q[0] / q[2], q[1] / q[2], q[2] * (1 / f)          # u, v in pixels; mm per pixel


def cone(view, polys, grow=0.0, stance="view", smooth=0.8):
    """World region seen inside image polygons (negative inside), in mm. polys: part id, list of part ids, or list of pixel polygons.
    It cuts the near AND the far wall: combine with near_half(view) to keep to the near one."""
    polys = [polys] if isinstance(polys, str) else polys
    polys = ref_polys(view, *polys) if isinstance(polys[0], str) else polys
    if not len(polys):
        raise ValueError(f"no polygon of that part in {view}")
    u, v, s = _cam_uvd(view, stance)
    return lookup2(u, v, poly_table(polys, h=0.4, margin=36, smooth=smooth)) * s - grow


def image_line(view, lines, stance="view"):
    """Distance in mm to a list of image polylines, as seen in the view: for groove()."""
    if not len(lines):
        raise ValueError(f"no such line in {view}")
    u, v, s = _cam_uvd(view, stance)
    return lookup2(u, v, poly_table(lines, False, h=0.25, margin=36)) * s


def near_half(view, offset=0.0, F=F_leg, c=(0.0, -8.0), stance="view"):
    """Half space on the camera's side of the vertical axis (w, y) = c of frame F, moved by offset mm away from the camera. Negative = near side."""
    p, a = pt(F, [*c, 0]), F[:3, 2]
    d = p - ray(view, [0, 0], stance)[0]
    n = _unit(d - (d @ a) * a)
    return X * float(n[0]) + Y * float(n[1]) + Z * float(n[2]) - float(n @ p) - offset


def prism(pts3, direction, grow=0.0, smooth=0.3):
    """World region swept from a closed 3D outline along a world direction. Get pts3 from lift()."""
    d = _unit(np.asarray(direction, float))
    a = _unit(np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0, 0]))
    b = np.cross(d, a)
    e = [X * float(q[0]) + Y * float(q[1]) + Z * float(q[2]) for q in (a, b)]
    return lookup2(*e, poly_table([np.c_[pts3 @ a, pts3 @ b]], h=0.12, margin=12, smooth=smooth)) - grow


def _unroll(F, pts3, c, r):
    q = loc(F, np.asarray(pts3, float)) - [c[0], c[1], 0]
    return np.degrees(np.arctan2(q[:, 1], q[:, 0])), q[:, 2], float(np.median(np.hypot(q[:, 0], q[:, 1]))) if r is None else r


def wrap(F, pts3, c=(0.0, -8.0), r=None, line=False, smooth=0.3, grow=0.0):
    """Region (line=True: distance to an open curve) drawn on the skin and cut radially, square to it, around the vertical axis c of frame F.
    Merge the lifted points of several views into ONE ordered outline first. Works up to about 300 degrees wide. World expression."""
    t, z, r = _unroll(F, pts3, c, r)
    m = math.degrees(math.atan2(np.sin(t * RAD).mean(), np.cos(t * RAD).mean()))
    t = (t - m + 180) % 360 - 180
    w, y, h = local(F)
    w, y, k, s = w - float(c[0]), y - float(c[1]), math.cos(m * RAD), math.sin(m * RAD)
    a = atan2d(y * k - w * s, w * k + y * s) * (RAD * r)
    return lookup2(a, h, poly_table([np.c_[t * RAD * r, z]], not line, h=0.12, margin=12, smooth=0 if line else smooth)) - grow


def wrap_edge(F, pts3, c=(0.0, -8.0), r=None, smooth=0.3):
    """Edge that runs all the way round the limb: negative BELOW it. The points are sorted by angle, so one height per angle. World expression."""
    t, z, r = _unroll(F, pts3, c, r)
    o = np.argsort(t)
    t, z, per = t[o] * RAD * r, z[o], 2 * math.pi * r
    P = np.c_[np.r_[t - per, t, t + per], np.r_[z, z, z]]
    T = poly_table([P], False, h=0.15, margin=10)
    D = T.d
    g, gz = (T.lo[k] + T.h[k] * np.arange(D.shape[k]) for k in (0, 1))
    D = np.where(gz[None] < np.interp(g, P[:, 0], P[:, 1])[:, None], -D, D)
    w, y, h = local(F)
    return lookup2(atan2d(y - float(c[1]), w - float(c[0])) * (RAD * r), h, Tab(T.lo[:2], T.h[:2], nd.gaussian_filter(D, smooth / T.h[0])))


# ------------------------------------------------------------------ visual hull
_SIL = {}


def hull(views=("full_R", "full_L", "side2", "back_L", "back_R"), parts=None, hidden_by=(), slack=0.0, stance="view"):
    """Largest body inside the concept silhouettes (WORLD expression). Ignored pixels do not limit it. parts: only the outlines of these
    part ids; pixels of the 'hidden_by' ids then count as unknown. slack: mm to grow. side2_far is left out: it contradicts side2 by 1-3 mm."""
    H = None
    for v in views:
        k = (v, tuple(parts or ()), tuple(hidden_by))
        if k not in _SIL:
            L = np.array(Image.open(HERE / f"ref/part-{v}.png"))
            _SIL[k] = None
            if parts is None or np.isin(L, [PARTS[i]["index"] for i in parts]).any():
                m = L > 0 if parts is None else np.isin(L, [PARTS[i]["index"] for i in [*parts, *hidden_by]] + [255])
                D = nd.distance_transform_edt(~m) - nd.distance_transform_edt(m)
                _SIL[k] = Tab((0.0, 0.0), (1.0, 1.0), nd.gaussian_filter(D - 0.5 * np.sign(D), 0.6).T)
        if _SIL[k] is not None:
            a, b, s = _cam_uvd(v, stance)
            f = lookup2(a, b, _SIL[k]) * s
            H = f if H is None else vmax(H, f)
    return H - slack


def boxed(e, zone, pad=1.0):
    """A WORLD expression cut to the box of a zone: (expression, lo, hi) in world, ready for Part(name, colour, zone, *boxed(hull(), zone))."""
    F, lo, hi = BOX[zone]
    q = local(F)
    return vmax(e, *(q[i] - hi[i] for i in range(3)), *(lo[i] - q[i] for i in range(3))), *wbox(F, np.array(lo) - pad, np.array(hi) + pad)


# ------------------------------------------------------------------ parts, building, files
class Part:
    """name, colour class, zone, shape. shape: expression (in frame F if given, else world) with its box lo, hi in the same coordinates, or a
    trimesh in world. link: rigid body it belongs to ('thigh', 'core', 'shin', 'foot'). ref: id in parts-ref.json; '' for parts the concept
    does not show; default = name if that is an id. pitch: factor on the build pitch."""
    def __init__(s, name, colour, zone, shape, lo=None, hi=None, link="", ref=None, F=None, pitch=1.0, sigma=0.75, min_mm3=1.0):
        assert colour in COLOURS, f"{name}: colour {colour!r} is not one of {list(COLOURS)}"
        assert zone in ZONES, f"{name}: zone {zone!r}"
        ref = (name if name in PARTS else "") if ref is None else ref
        assert not ref or ref in PARTS, f"{name}: ref {ref!r} is not in parts-ref.json"
        s.name, s.colour, s.zone, s.link, s.ref, s.pitch, s.sigma, s.min_mm3 = name, colour, zone, link, ref, pitch, sigma, min_mm3
        s.shape, s.lo, s.hi = shape, lo, hi
        if isinstance(shape, E):
            assert lo is not None and hi is not None, f"{name}: an expression needs its box lo, hi"
            if F is not None:
                s.shape = put(shape, F)
                s.lo, s.hi = wbox(F, lo, hi)


class Mesh:
    """Built part: v (n, 3) float32 and t (m, 3) int32 in world mm, plus name, colour, zone, link, ref, bodies."""
    def __init__(s, v, t, bodies=1, **k):
        s.v, s.t, s.bodies = np.ascontiguousarray(v, np.float32), np.ascontiguousarray(t, np.int32), bodies
        s.__dict__.update(k)

    def tm(s):
        import trimesh
        return trimesh.Trimesh(s.v, s.t.astype(np.int64), process=False)


def _trim_cache():
    f = []
    for p in CACHE.glob("*.npz"):
        try:
            q = p.stat()
            f.append((q.st_mtime, q.st_size, p))
        except OSError:
            pass
    n = sum(q[1] for q in f)
    for _, size, p in sorted(f):
        if n < CACHE_MB * 1e6:
            break
        n -= size
        try:
            p.unlink()
        except OSError:
            pass


def build(parts, pitch=0.4, quiet=False):
    """Mesh every part. pitch in mm (0.5 draft, 0.3 good, 0.2 final). Unchanged parts come from the cache. Returns {name: Mesh}."""
    CACHE.mkdir(parents=True, exist_ok=True)
    out, t0, hits = {}, time.time(), 0
    for p in parts:
        assert p.name not in out, f"two parts named {p.name}"
        meta = dict(name=p.name, colour=p.colour, zone=p.zone, link=p.link, ref=p.ref)
        if not isinstance(p.shape, E):
            t = np.asarray(p.shape.faces)
            out[p.name] = Mesh(p.shape.vertices, t[:, ::-1] if p.shape.volume < 0 else t, p.shape.body_count, **meta)
            continue
        q = pitch * p.pitch
        code, imm, _, tabs = compile_(p.shape)
        h = hashlib.sha1()
        for a in (code, imm, np.array([*p.lo, *p.hi, q, p.sigma, p.min_mm3], float), *(x for t in tabs for x in (np.array([*t.lo, *t.h], float), t.d))):
            h.update(np.ascontiguousarray(a).tobytes())
        f = CACHE / f"{h.hexdigest()[:24]}.npz"
        try:
            with np.load(f) as d:
                m = Mesh(d["v"], d["t"], int(d["b"]), **meta)
            os.utime(f)
            hits += 1
        except (OSError, ValueError, KeyError, EOFError):
            s = geo.Solid(p.shape, p.lo, p.hi, q, p.sigma, p.min_mm3)
            m = Mesh(s.v, s.t.astype(np.int32), s.bodies, **meta)
            tmp = CACHE / f"{f.stem}.{os.getpid()}.npz"
            try:
                np.savez(tmp, v=m.v, t=m.t, b=m.bodies)
                os.replace(tmp, f)
            except OSError as e:
                print("  cache not written:", e)
        if not len(m.t):
            print(f"  WARNING {p.name}: empty mesh (check box, sign, min_mm3)")
        elif (m.v.min(0) < np.asarray(p.lo) - 1.5 * q).any() or (m.v.max(0) > np.asarray(p.hi) + 1.5 * q).any():
            print(f"  WARNING {p.name}: cut off by its box lo/hi")
        out[p.name] = m
    _trim_cache()
    if not quiet:
        print(f"built {len(out)} parts, {sum(len(m.t) for m in out.values()):,} triangles, {hits} from cache, {time.time() - t0:.1f} s")
    return out


_STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def save(meshes, folder, note=""):
    """Write binary STL files and manifest.json (what score.py reads)."""
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    L = []
    for m in meshes.values():
        a = np.zeros(len(m.t), _STL)
        a["v"] = m.v[m.t]
        n = np.cross(a["v"][:, 1] - a["v"][:, 0], a["v"][:, 2] - a["v"][:, 0])
        a["n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        (folder / f"{m.name}.stl").write_bytes(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes())
        L.append(dict(file=f"{m.name}.stl", name=m.name, colour=m.colour, zone=m.zone, link=m.link, ref=m.ref, bodies=m.bodies))
    doc = dict(frame="world mm, left leg, mean concept stance", note=note, parts=L)
    (folder / "manifest.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return folder


def read_stl(path):
    """Vertices (merged) and triangles of a binary STL."""
    b = pathlib.Path(path).read_bytes()
    a = np.ascontiguousarray(np.frombuffer(b, _STL, int(np.frombuffer(b, "<u4", 1, 80)[0]), 84)["v"].reshape(-1, 3))
    u, i = np.unique(a.view("V12").ravel(), return_inverse=True)
    return u.view(np.float32).reshape(-1, 3).copy(), i.reshape(-1, 3)


def load(folder):
    """Read a folder written by save()."""
    folder = pathlib.Path(folder)
    out = {}
    for p in json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        out[p["name"]] = Mesh(*read_stl(folder / p["file"]), p.get("bodies", 1), **{k: p.get(k, "") for k in ("name", "colour", "zone", "link", "ref")})
    return out


def check(meshes, clash=True, tol=0.05):
    """Open meshes, loose bodies, and volume shared by two parts in mm3 (manifold3d)."""
    import manifold3d as mf
    M, B, bad = {}, {}, []
    for n, m in meshes.items():
        t = m.tm()
        if not t.is_watertight or t.volume <= 0:
            bad.append(f"{n}: watertight={t.is_watertight} volume={t.volume:.1f}")
        if m.bodies != 1:
            bad.append(f"{n}: {m.bodies} separate bodies")
        M[n], B[n] = mf.Manifold(mf.Mesh(m.v, m.t.astype(np.uint32))), (m.v.min(0), m.v.max(0))
    N, C = list(meshes), []
    for i, a in enumerate(N if clash else []):
        for b in N[i + 1:]:
            if (B[a][0] < B[b][1]).all() and (B[b][0] < B[a][1]).all():
                v = (M[a] ^ M[b]).volume()
                if v > tol:
                    C.append((round(float(v), 2), a, b))
    return dict(problems=bad, clashes_mm3=sorted(C, reverse=True))


if __name__ == "__main__":
    for k, F in FRAMES.items():
        print(f"F_{k:6s} origin {np.round(F[:3, 3], 2)}  w {np.round(F[:3, 0], 3)}  y {np.round(F[:3, 1], 3)}  z {np.round(F[:3, 2], 3)}  det {np.linalg.det(F[:3, :3]):+.0f}")
    print("knee outer face", pt(F_knee, [18.6, 0, 0]).round(1), " expected [-65.7 -0.6 148.3]")
    print("ankle outer face", pt(F_ankle, [12.6, 0, 0]).round(1), " expected [-74 -10.4 33.1]")
    print("sole in F_foot", {k: {a: np.round(b, 1) for a, b in v.items()} for k, v in SOLE.items()})
    for v in VIEWS:
        print(f"{v:10s} knee centre px {uv(v, F_knee[:3, 3]).round(1)[0]}  px/mm {px_mm(v):.2f}")

"""Knee zone of the straight-leg prototype: discs, necks, rear barrel, post, sockets, mesh skirt, cap, slot, black arch.

    source env/activate.sh && "$VIPLA_PY" "docs/R&D/leg-straight/build/zone_knee.py" <temp folder> [pitch] [--check] [--final]
--final also scores the zone together with the thigh and shin files and writes out/knee-overlay.png, out/knee-overlay-alone.png, out/knee-score.json.
Everything is drawn in Fk = knee frame (X along the disc axis, outer +, Z up) with y counted as in the leg frame: the disc axis is y = -8, z = 0.
Skins are radius tables around the vertical line C; outlines are given on the unrolled skin as (angle in degrees, height): 0 = outer, 90 = front.
The hidden rims (skirt under the shin shell, funnels, arch) follow the skins and edge curves of zone_shin.py and zone_thigh.py."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
import manifold3d as mf  # noqa: E402
from scipy.interpolate import CubicSpline, splprep, splev  # noqa: E402
from kit import *  # noqa: E402,F403
from geo import grid3  # noqa: E402
from kit import (F_knee, F_leg, RAD, Mesh, Part, Tab, X, Y, Z, allof, at, atan2d, box, build, check, clip, ev, hypot, interp, lathe, lookup2, nd, polar, polar_from, rod,  # noqa: E402
                 poly_table, polygon, loc, pt, put, revolve, save, shell, smax, sqrt, vmax, vmin, wbox)
import zone_shin as SH  # noqa: E402
import zone_thigh as TT  # noqa: E402

ZONE = "knee"
Fk = F_knee @ np.array([[1, 0, 0, 0], [0, 1, 0, 8.0], [0, 0, 1, 0], [0, 0, 0, 1.0]])
W0 = -0.98                                                   # the cap and the skirt are symmetric about this plane, not about the middle of the discs
C = (W0, -8.0)
AX = (-8.0, 0.0)                                             # y, z of the disc axis
TH = np.linspace(-180, 180, 361)
ZZ = np.arange(-46, 42.1, 0.5)

# ------------------------------------------------------------------ front skin of the cap (least-squares fit to full_R, full_L, side2)
MID = (13.8, 16.6, 20.7, 22.0, 21.8)                     # y of the middle line at z = -26, -18, -9, 0, 9
RIDGE, DROP, SLOPE = (9.19, 10.44, 8.26), (0.95, 0.85, 1.0), (2.25, 2.85, 2.30)      # half width of the front panel, its crown, slope of the side panels (z = -26, -9, 9)
CAP = dict(A=(8.70, 9.37), C=(12.96, 0.58), D=(13.65, -13.54), E=(8.93, -24.98), top=9.55, bottom=-26.83, sAC=-0.43, sCD=-0.44, sDE=0.03)


def middle(z):
    """y of the middle line; above and below the cap it runs on smoothly under the thigh and shin."""
    q = np.arange(-26, 9.1, 1.0)
    m = CubicSpline([-26, -18, -9, 0, 9], MID)(q)
    return CubicSpline(np.r_[-46, -40, -34, q, 14, 20, 30, 42.5], np.r_[-4.0, 1.5, 7.6, m, 20.9, 19.6, 18.0, 17.0])(z)


def front_y(u, z):
    """y of the cap skin at the distance u from the plane of symmetry."""
    a, d, s = (np.interp(z, [-26, -9, 9], q) for q in (RIDGE, DROP, SLOPE))
    s0, k = 2 * d / a, 0.5                               # k: radius of the break lines between the three facets
    return middle(z) - np.where(u < a, d * (u / a) ** 2, d + s0 * (u - a)) - (s - s0) * k * np.logaddexp(0, (u - a) / k)


def front_table():
    t = np.where(TH < -90, TH + 360, TH).clip(6, 174)
    T, H = np.meshgrid(np.radians(t), ZZ, indexing="ij")
    lo, hi = np.full(T.shape, 1.0), np.full(T.shape, 60.0)
    for _ in range(40):
        m = (lo + hi) / 2
        f = C[1] + m * np.sin(T) - front_y(abs(m * np.cos(T)), H)
        lo, hi = np.where(f < 0, m, lo), np.where(f < 0, hi, m)
    return (lo + hi) / 2


OFF = np.abs(np.where(TH < -90, TH + 360, TH) - 90)          # degrees away from the front


def table(R, smooth=(0, 0)):
    return polar(TH, ZZ, R, C, smooth)


def neighbours():
    """Skins of the shin and of the thigh (outer shell, inner body) as expressions in Fk."""
    t, z = np.arange(-180, 181, 2.0), np.arange(-60, 0.1, 1.0)
    M = np.linalg.inv(F_leg) @ Fk                                                         # Fk coordinates -> leg coordinates
    q = tuple(X * float(M[i, 0]) + Y * float(M[i, 1]) + Z * float(M[i, 2]) + float(M[i, 3]) for i in range(3))
    shin = polar(t, z, SH.radius(*np.meshgrid(t, z, indexing="ij")), tuple(SH.AX0))
    return at(shin, q), at(TT.OUT, q), at(TT.INN, q), lambda e: at(e, q)


def shin_edge(a, b, n=70):
    """Top edge of the white shin shell between two angles of zone_shin.TOP, as points in Fk."""
    c = SH._curve(SH.TOP, True)
    c = np.r_[c - [360, 0], c, c + [360, 0]]
    c = c[np.argsort(c[:, 0], kind="stable")]
    i, j = np.argmin(abs(c[:, 0] - a)), np.argmin(abs(c[:, 0] - b))
    c = c[i:j + 1] if i < j else c[j:i + 1][::-1]
    p = loc(Fk, pt(F_leg, SH.skin(c[:, 0], c[:, 1])))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, p[:, k]) for k in range(3)], 1)


# ------------------------------------------------------------------ outlines
def arc(a, b, sag, n=14):
    a, b = np.array(a, float), np.array(b, float)
    t, d = np.linspace(0, 1, n)[:, None], b - a
    return a + d * t - np.array([d[1], -d[0]]) / np.hypot(*d) * 4 * sag * t * (1 - t)


def cap_outline():
    """Outline of the cap as (distance from the plane of symmetry, z), clockwise from the middle of the top edge."""
    q = CAP
    A, B, D, E_ = (np.array(q[k]) for k in "ACDE")
    top = np.c_[np.linspace(0, A[0], 10), q["top"] + (A[1] - q["top"]) * np.linspace(0, 1, 10) ** 2]
    bot = np.c_[np.linspace(E_[0], 0, 14), q["bottom"] + (E_[1] - q["bottom"]) * np.linspace(1, 0, 14) ** 2.5]
    h = np.r_[top[:-1], arc(A, B, q["sAC"])[:-1], arc(B, D, q["sCD"])[:-1], arc(D, E_, q["sDE"])[:-1], bot]
    return np.r_[h, (h * [-1, 1])[::-1][1:-1]]


def unroll(uz):
    """(u, z) on the cap skin -> (angle, z)."""
    u, z = np.asarray(uz, float).T
    return np.c_[np.degrees(np.arctan2(front_y(abs(u), z) - C[1], u)), z]


def area(tz, r=22.0, round_=0.0, smooth=0.3):
    """Region on the unrolled skin (negative inside), polygon of (angle, z). r: radius at which a degree is measured."""
    p = np.asarray(tz, float) * [RAD * r, 1]
    if round_:
        from shapely.geometry import Polygon
        q = Polygon(p).buffer(0).buffer(-round_).buffer(2 * round_).buffer(-round_, 24)
        p = np.array((q if q.geom_type == "Polygon" else max(q.geoms, key=lambda g: g.area)).exterior.coords)[:-1]
    n = 2 * math.pi * r
    return lookup2(atan2d(Y - C[1], X - C[0]) * (RAD * r), Z, poly_table([p, p + [n, 0], p - [n, 0]], h=0.12, margin=8, smooth=smooth))


def spline(P, n=60, s=0.0):
    """Smooth curve through 3D points."""
    P = np.asarray(P, float)
    k = splprep(P.T, s=s, k=min(3, len(P) - 1))[0]
    return np.array(splev(np.linspace(0, 1, n), k)).T


def tube(S, closed=False):
    """Closed mesh swept through stations S (n, k, 3) in Fk; returns it in world."""
    S = np.asarray(S, float)
    n, k = S.shape[:2]
    a, b = np.meshgrid(np.arange(n if closed else n - 1), np.arange(k), indexing="ij")
    a, b, a2, b2 = a.ravel(), b.ravel(), ((a + 1) % n).ravel(), ((b + 1) % k).ravel()
    t = np.r_[np.c_[a * k + b, a2 * k + b, a2 * k + b2], np.c_[a * k + b, a2 * k + b2, a * k + b2]]
    if not closed:
        f = np.c_[np.zeros(k - 2, int), np.arange(1, k - 1), np.arange(2, k)]
        t = np.r_[t, f, (f + (n - 1) * k)[:, ::-1]]
    m = trimesh.Trimesh(pt(Fk, S.reshape(-1, 3)), t, process=False)
    if m.volume < 0:
        m.invert()
    return m


def sheet(P, h=0.3, reach=3.0):
    """Distance (in Fk) to a densely sampled surface P (n, 3): minus half a wall gives an even sheet with round edges, whatever the surface does."""
    from scipy.spatial import cKDTree
    lo, hi = P.min(0) - reach, P.max(0) + reach
    g = [np.arange(lo[k], hi[k] + h, h) for k in range(3)]
    G = np.stack(np.meshgrid(*g, indexing="ij"), -1)
    d = cKDTree(P).query(G.reshape(-1, 3), workers=-1)[0].reshape(G.shape[:3])
    return grid3(X, Y, Z, Tab(lo, (h, h, h), d))


def ruled(S, step=0.2):
    """Points on the surface that joins the stations S (n, k, 3) row by row."""
    out = []
    for a, b in zip(S[:, :-1].swapaxes(0, 1), S[:, 1:].swapaxes(0, 1)):
        m = max(2, int(np.linalg.norm(b - a, axis=1).max() / step) + 1)
        q = a + (b - a) * np.linspace(0, 1, m)[:, None, None]                            # (m, n, 3)
        r = max(1, int(np.linalg.norm(np.diff(q, axis=1), axis=2).max() / step) + 1)
        for w in np.arange(r) / r:
            out.append((q[:, :-1] * (1 - w) + q[:, 1:] * w).reshape(-1, 3))
    return np.concatenate(out)


def _mf(m):
    return mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def fuse(*ms, cut=()):
    a = _mf(ms[0])
    for m in ms[1:]:
        a = a + _mf(m)
    for m in cut:
        a = a - _mf(m)
    q = max(a.decompose(), key=lambda b: b.volume()).to_mesh()                            # crumbs of the cuts are dropped
    return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False)


def cap_solid():
    """Radius table, skin field, outline field and solid of the white cap: skin 1.5, rounded lips 1.9, edges undercut so that no wall shows."""
    R = front_table()
    skin = table(R, (0.8, 0.8))
    a = area(unroll(cap_outline()), round_=0.7)
    return R, skin, a, shell(skin, a + 0.75 * clip(-skin - 0.7, 0, 1.4), t=1.5, lip=1.9, lip_w=1.8, lip_r=0.75)


def ax(e):
    """Turned shape drawn around the local X axis -> around the disc axis."""
    return at(e, (X, Y - AX[0], Z - AX[1]))


def mirror(e):
    return at(e, (-X, Y, Z))


# ------------------------------------------------------------------ the parts
RINGS = [(12.75, -2.4), (11.75, -1.6), (10.7, -0.8), (9.1, -0.35), (6.6, 0.0)]          # radius, x relative to the outermost plane 18.6
HUB = dict(out=[(6.4, 2.5), (6.6, -1.0), (6.1, -5.0), (4.6, -9.0), (3.6, -12.0), (4.2, -14.6), (3.0, -17.0), (0.8, -19.4), (-1.2, -18.4), (-2.0, -15.4), (-3.0, -12.5)],
           inn=[(1.2, 11.4), (3.4, 8.8), (5.4, 6.4), (6.1, 3.4), (5.9, -1.0), (5.0, -5.4), (3.0, -9.6), (0.8, -12.4), (-2.0, -14.8), (-3.6, -15.3), (-4.6, -12.8)])
BEZEL = dict(out=[(13.0, -2.2, -14.6), (13.4, -5.0, -15.8), (13.8, -9.0, -17.8), (13.9, -12.6, -19.7), (13.8, -16.5, -21.1), (13.8, -20.1, -21.0), (13.9, -22.6, -19.4),
                  (13.9, -24.0, -16.8), (13.4, -24.5, -13.9), (12.8, -24.2, -11.2), (12.7, -22.9, -9.2), (12.8, -20.8, -7.9)],
             inn=[(-12.3, -5.0, -14.3), (-12.6, -9.8, -16.7), (-12.8, -14.2, -19.1), (-12.8, -18.5, -21.3), (-12.8, -21.2, -22.0), (-12.8, -23.3, -21.6), (-12.8, -24.9, -20.2),
                  (-12.7, -25.4, -18.2), (-12.5, -25.0, -16.0), (-12.2, -24.0, -14.0), (-12.0, -22.4, -12.0)])      # middle line of the light ring
RIM = dict(out=(46, -40), inn=(-222, -150))                # stretch of the shin edge above each funnel, front to rear (angles of zone_shin.TOP)


def disc():
    """Stepped disc: every ring has a crest 0.5 wide (the bright line) and a valley behind it; sunk centre plate; hollow from the back."""
    p = [(14.9, 10.9), (14.9, RINGS[0][0])]
    for i, (R, d) in enumerate(RINGS):
        x, floor_ = 18.6 + d, 0.5 if i else 0.4
        p += [(x, R), (x, R - 0.5), (x - floor_, R - 0.8), (x - floor_, RINGS[i + 1][0] if i + 1 < len(RINGS) else 0)]
    return p + [(16.1, 0), (16.1, 10.9)]


def hub(side):
    """Black neck plate behind the disc: hidden by the disc at the back, showing as a dark crescent in front. Free bore for the axle ends."""
    q = np.array(HUB[side])
    plate = vmin(ax(hypot(Y, Z) - 12.2), polygon(np.r_[q, [(-8, -8), (-8, 9)]], Y, Z, r=0.6))
    plate = vmax(plate, X - 14.6, (13.3 if side == "inn" else 12.9) - X)
    neck = ax(revolve([(8.9, 7.4), (8.9, 8.5), (12.9, 12.3), (13.4, 12.3), (13.4, 11.0), (10.0, 7.4)]))
    neck = vmax(neck, Y + 12.0)                                                           # only the visible rear half
    if side == "inn":
        neck = vmax(neck, 13.2 - X)                                                       # the inner sleeve sits right behind the plate
    return smax(vmin(plate, neck), -ax(vmax(hypot(Y, Z) - 10.9, 12.0 - X)), 0.3)


def turned_rear(x0, x1, R, t=1.2, z0=0.0, y0=-8.0, front=-12.5, r=0.3):
    """Rear part of a turned sleeve: a thin shell that leaves everything in front of y = front free."""
    e = revolve([(x0, R - t), (x0, R), (x1, R), (x1, R - t)], r=min(r, t / 2 - 0.05))
    return vmax(at(e, (X, Y - y0, Z - z0)), Y - front)


def parts(pitch=0.3):
    P = []
    shin, t_out, t_in, leg = neighbours()                                                 # leg(e): leg-frame expression in Fk

    def add(name, colour, e, lo, hi, link, ref=None, on="", **k):
        p = Part(name, colour, ZONE, e, lo, hi, link=link, ref=ref, F=Fk, **k) if not isinstance(e, trimesh.Trimesh) else Part(name, colour, ZONE, e, link=link, ref=ref)
        p.sits_on = on
        P.append(p)

    # ---- cap
    R_CAP, cap, a_cap, e = cap_solid()
    add("knee_cap", "white", e, [-18, 0, -30], [15, 26, 12], "core", on="knee_cap_seat")
    # ---- skirt: carrier 1.1 below the cap skin with a pocket for the cap; V plate one step lower, filling the front V of the white shin shell
    d = np.interp(OFF, [0, 35, 40, 47, 53, 60, 75, 180], [1.1, 1.1, 0.8, 0.0, -1.2, -2.8, -5, -5])
    th, z, Rs = polar_from(put(shin, Fk), Fk, np.arange(-46, -1, 1.0), C)
    Rs = nd.map_coordinates(Rs, np.meshgrid(np.arange(361) / 2, np.arange(len(ZZ)) / 2, indexing="ij"), order=1, mode="nearest")
    e_ = shin_edge(20, 138, 120)                                                         # front V of the shin shell
    et = np.degrees(np.arctan2(e_[:, 1] - C[1], e_[:, 0] - C[0]))
    v_open = area(np.r_[np.c_[et, e_[:, 2] + 0.3], [(et[-1], 25), (et[0], 25)]])
    t360 = np.where(TH < -90, TH + 360, TH)
    d = d[:, None] + 1.2 * ((t360 > 90) * np.clip((OFF - 20) / 10, 0, 1) * np.clip((44 - OFF) / 6, 0, 1))[:, None] * np.clip((-13 - ZZ[None]) / 4, 0, 1)      # lower inner side: behind the edge of the cap
    # skin of the V plate: starts flush with the shin shell at its edge and rises to the step below the carrier; above the step it runs up behind the carrier
    line = [(24, -13.9), (34, -13.9), (39, -14.6), (43, -16.9), (51, -21.2), (59, -24.9), (69, -27.4), (80, -28.6), (92, -28.8), (101, -28.5), (110, -27.2), (117, -25.0), (122, -21.8), (128, -17.3),
            (134, -13.0), (139, -11.0), (150, -9.0)]                                     # the visible step
    at_z = lambda T, h: nd.map_coordinates(T, [np.arange(361), (h - ZZ[0]) / 0.5], order=1, mode="nearest")
    o_ = np.argsort(et)
    z0 = nd.gaussian_filter1d(np.interp(t360, et[o_], e_[o_, 2]), 2)
    z1 = np.maximum(nd.gaussian_filter1d(np.interp(t360, *np.array(line).T), 2), z0 + 2)
    w1 = np.clip((52 - OFF) / 16, 0, 1)
    r0, r1 = at_z(Rs, z0) - 0.1, w1 * (at_z(Rs, z1) + 0.4) + (1 - w1) * (at_z(R_CAP - d, z1) - 0.5)
    u = (ZZ[None] - z0[:, None]) / (z1 - z0)[:, None]
    RV = np.where(u < 0, Rs - 0.1, r0[:, None] + (r1 - r0)[:, None] * np.clip(u, 0, 1) ** 1.3 + 3.0 * np.clip(ZZ[None] - z1[:, None], 0, None))
    top, k = R_CAP - d + 9 * np.clip((-25 - ZZ[None]) / 5, 0, 1), 1.0
    both_ = lambda inset: table(nd.gaussian_filter(-k * np.logaddexp(-top / k, -(RV - inset) / k), (1.2, 1.2), mode=("wrap", "nearest")))
    flange, carrier, vplate = both_(2.25), table(top, (1, 1)), table(RV, (1.2, 1.2))      # flange: tucked under the white shin edge
    low = np.minimum(top, RV - 2.25 * np.clip((z0[:, None] - ZZ[None]) / 0.5 + 1, 0, 1))
    hollow = table(nd.gaussian_filter(nd.minimum_filter(low, (5, 5), mode=("wrap", "nearest")), (3, 3), mode=("wrap", "nearest")) - 2.5)      # smooth inside of the skirt
    step = area([*line, (170, -5), (170, 20), (10, 20), (10, -13.9)], round_=1.0)
    lowered = clip(step / 0.7 + 0.5, 0, 1) * 0.5                                         # 0 on the carrier, 0.5 deeper on the V plate
    skirt = vmin(flange + lowered, smax(smax(carrier + lowered, vplate, 1.0), v_open, 0.3))      # the V plate fills the opening of the white shell
    a_sk = area(np.r_[[(45.0, 0.9), (50, 1.0), (54.5, 0.6), (58, 0.6)], [(66, 4.0), (77, 8.3), (90, 8.8), (104, 8.8), (110, 7.6), (117, 3.6), (121, 2.2), (127, 1.5), (134.0, 1.0)],
                      [(134.5, -3.5), (136.5, -7.0), (142, -10.8), (150, -13.3), (156, -14.7), (163, -15.2), (163, -18.5), (152, -21.0), (142, -26), (133, -30.5), (121, -35.8),
                       (107, -39), (87, -40.4), (68, -39.6), (57, -37.2), (48, -33.2), (40, -28.6), (32, -24.4), (22, -22.2), (22, -17.9), (30, -15.7), (37.6, -13.8), (39.6, -12.0), (42.4, -8.6), (45.2, -4.0)]], round_=0.8)
    e = smax(smax(skirt, a_sk, 0.4), -hollow, 0.3)
    low = 0.6 * clip((-21.5 - Z) / 2, 0, 1)                                               # the pocket is wider along the lower edge: dark line under the cap
    clear = vmax(cap - 6, a_cap - 0.35 - 0.75 * low, -(cap + 2.5))
    e_skirt = smax(e, -clear, 0.3)
    add("knee_skirt", "mesh", e_skirt, [-24, -6, -43], [20, 26, 12], "core", on="cap carrier of the frame")
    # ---- seat: black gasket between carrier and cap
    body_ = vmax(smax(skirt, a_sk, 0.4), -clear)                                          # skirt without its hollow: the gasket fills what is left up to the cap
    seat = vmax(cap + 1.92, a_cap + 1.9 - 1.35 * clip((-23.5 - Z) / 1.5, 0, 1), -(a_cap + 4.2), -0.05 - body_, -(cap + 7))      # 0.05 into the skirt: assemble.py joins the two
    add("knee_cap_seat", "black", seat, [-18, 0, -30], [15, 26, 12], "core", on="knee_skirt", pitch=0.7)
    a_carbon = leg(TT.region(TT.FRONT_CARBON, 60, r=0.5))                                 # negative on the carbon panel of the thigh
    # ---- discs, necks, rear sleeves
    add("knee_disc_out", "gunmetal", lathe(disc(), Fk, 0.18, centre=(0, -8.2, -0.55)), None, None, "core", on="knee_hub_out")
    add("knee_disc_in", "gunmetal", lathe(disc(), Fk, 0.18, centre=(-0.3, -7.6, -0.35), scale=1 / 1.02, flip=True), None, None, "core", on="knee_hub_in")
    ho, hi_ = hub("out"), mirror(hub("inn"))
    sk_keep = 0.25                                                                       # gap between neck plate and skirt
    cut = lambda q: smax(q, -(vmax(skirt - 4, a_sk - 0.3, -(skirt + 2.3))) + sk_keep, 0.2)
    add("knee_hub_out", "black", cut(ho), [7, -24, -22], [16, 9, 15], "core", on="knee block of the frame")
    add("knee_hub_in", "black", cut(hi_), [-16, -24, -20], [-7, 9, 15], "core", on="knee block of the frame")
    # ---- slot above the cap: black floor sunk under the carbon, bracket on it
    ds = np.interp(OFF, [0, 22, 32, 40, 47, 180], [2.5, 2.5, 2.5, 2.0, 1.4, 0.8])
    floor = table(R_CAP - ds[:, None], (1.5, 1.5))
    low_floor = vmax(floor, t_in + TT.CARBON + TT.T_CARBON + 0.5)                         # under the carbon panel
    a_front = area([(64, 0), (70, 17), (112, 17), (138, 8), (138, 0)])
    a_slot = smax(vmax(a_front, 0.15 - a_carbon), 0.3 - a_sk, 0.2)
    d2 = np.interp(np.where(TH < -90, TH + 360, TH), [60, 92, 106, 114, 122, 128, 140], [1.4, 1.4, 2.4, 2.4, 2.0, 1.6, 1.2])
    floor = vmin(low_floor, smax(table(R_CAP - d2[:, None], (1.5, 1.5)), a_slot + 0.3, 0.4))      # inside the opening it comes up behind the bracket
    a_tray = smax(vmax(a_front - 1.0, 0.15 - a_carbon - 1.6), 0.3 - a_sk, 0.2)            # 1.6 tucked under the carbon edge, where it is glued
    add("knee_cap_slot", "black", allof(shell(floor, a_tray, t=1.2, lip=1.2, lip_r=0.1), 0.25 - cut(hi_), -ax(vmax(hypot(Y, Z) - 13.1, X + 14.5)), k=0.2), [-24, 0, -2], [14, 26, 18], "thigh",
        on="thigh_carbon_front (glued behind the edge of its opening)", min_mm3=10.0)

    def on_floor(t, z, h):
        i = np.interp(t, TH, np.arange(361)), (np.asarray(z) - ZZ[0]) / 0.5
        R = nd.map_coordinates(R_CAP - d2[:, None] - 0.2, np.array([np.atleast_1d(i[0]), np.atleast_1d(i[1])]), order=1) + h
        return np.c_[W0 + R * np.cos(np.radians(t)), C[1] + R * np.sin(np.radians(t)), np.broadcast_to(z, R.shape)]

    def bar(tz, h=0.55, w=0.45):
        P3 = [on_floor(np.array([t]), np.array([z]), h)[0] for t, z in tz]
        e = None
        for a, b in zip(P3[:-1], P3[1:]):
            q = rod(a, b, w)
            e = q if e is None else vmin(e, q)
        return e
    br = vmin(bar([(83.5, 8.0), (86.5, 12.3), (101.5, 12.5), (102, 8.0)], w=0.5), bar([(96.5, 12.4), (96.5, 8.0)], w=0.4))
    br = vmin(br, bar([(78, 9.1), (88, 8.9), (102, 8.7)], h=0.5, w=0.5))
    add("knee_cap_bracket", "gunmetal", vmax(br, -0.05 - floor, -vmax(cap - 6, a_cap - 0.3, -(cap + 2.6)), 0.05 - e_skirt), [-12, 10, 5], [8, 26, 15], "thigh", on="knee_cap_slot", pitch=0.5)

    # ---- rear sleeves
    add("knee_drum_out", "gunmetal", turned_rear(5.5, 8.9, 10.2), [5, -19, -11], [9.5, -11, 11], "core", on="knee block of the frame (rear face)", pitch=0.6)
    add("knee_drum_in", "gunmetal", turned_rear(-13.0, -10.6, 9.6), [-15, -19, -11], [-9.8, -11, 11], "core", on="knee block of the frame (rear face)", pitch=0.6)
    b = vmin(turned_rear(-6.2, 4.2, 3.7, t=1.1, z0=1.35, y0=-15.3, front=-14.6), turned_rear(-9.8, -7.2, 5.6, t=1.2, z0=-0.2, y0=-13.0, front=-14.6),
             turned_rear(-7.2, -6.0, 4.6, t=1.2, z0=0.2, y0=-13.6, front=-14.6), turned_rear(4.0, 5.4, 4.8, t=1.2, z0=0.4, y0=-13.4, front=-14.6))
    add("knee_barrel", "gunmetal", b, [-11, -20, -8], [7, -13, 8], "core", on="knee_barrel_gap", pitch=0.5)
    bars = vmin(rod([-5.8, -15.6, 6.1], [4.0, -15.6, 6.1], 0.55), rod([-5.8, -15.6, 7.3], [4.0, -15.6, 7.3], 0.55), box((-0.9, -15.3, 6.55), (4.8, 0.4, 1.15), 0.3))
    add("knee_link_bar", "gunmetal", bars, [-8, -17.5, 4.5], [6, -14.3, 9], "core", on="knee_barrel_gap", pitch=0.5)
    back = box((-2.5, -14.1, 2.0), (7.8, 0.5, 7.6), 0.4)
    add("knee_barrel_gap", "black", back, [-14, -15.5, -7], [8, -13, 11], "core", on="knee block of the frame (rear face)")
    # ---- centre post in the calf notch: a leaning plate with bevelled sides, light inlay
    dep = Y - (-21.0 + (Z + 4.0) * 0.88)                                                  # 0 on the rear face, + towards the front
    frame = [(-5.2, -4.0), (9.2, -3.8), (10.4, -5.6), (10.5, -8.0), (10.2, -14.0), (9.2, -19.4), (7.6, -21.9), (1.6, -22.2), (-0.8, -21.0), (-2.2, -15.0), (-4.0, -8.6), (-5.4, -6.6), (-6.4, -5.2)]
    inlay = [(-0.6, -6.0), (4.8, -6.0), (5.6, -12.0), (6.7, -19.8), (1.5, -20.0), (0.2, -12.0)]
    pf, pi = polygon(frame, X, Z, r=0.5), polygon(inlay, X, Z, r=0.25)
    e = vmax(smax(pf - 0.3 * dep + 0.6, -dep * 0.8, 1.2), dep * 0.8 - 2.0)
    add("knee_post_frame", "gunmetal", smax(e, -vmax(pi - 0.1, dep * 0.8 - 0.9), 0.15), [-9, -42, -25], [14, -16, -2], "shin", on="shin frame", pitch=0.7)
    add("knee_post_insert", "light", vmax(pi, -dep * 0.8 - 0.15, dep * 0.8 - 0.8), [-3, -38, -21.5], [9, -19, -4], "shin", on="knee_post_frame", pitch=0.5)

    # ---- sockets below the discs: black funnel from under the white edge to the light bezel, black well behind it, light strut in it
    for side, sg in (("out", 1), ("inn", -1)):
        n = 70
        A, B = shin_edge(*RIM[side], n), spline(BEZEL[side], n, 0.6)
        inward = np.array([1.0, -16.0]) - A[:, :2]
        inward /= np.linalg.norm(inward, axis=1, keepdims=True)
        inward = np.c_[inward, np.zeros(n)]
        A0, A = A + 2.3 * inward - [0, 0, 1.8], A + 1.95 * inward + [0, 0, 0.4]             # hidden end, shoulder right behind the white lip
        t = np.gradient(B, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        out_ = np.cross(t, [sg, 0, 0])
        out_ /= np.linalg.norm(out_, axis=1, keepdims=True)
        out_ *= np.sign((out_ * (B - B.mean(0))).sum(1).mean())                          # in the plane of the opening, pointing away from it
        e1, e2 = out_ * math.cos(45 * RAD) + np.array([sg, 0, 0]) * math.sin(45 * RAD), np.array([sg, 0, 0]) * math.cos(45 * RAD) - out_ * math.sin(45 * RAD)
        edge, lip_ = B + 1.0 * e1 - 0.75 * e2, B - 0.9 * e1 - 0.75 * e2                  # seat of the bezel
        k_ = np.clip(np.linalg.norm(edge - A, axis=1) / 5, 0, 1)[:, None]                 # the collar flattens where funnel and rim meet
        mid = A + (edge - A) * 0.4 + k_ * (0.3 * e2 + [0, 0, 0.3])
        A0, A = A0 + 0.9 * inward, A + 0.9 * inward - [0, 0, 0.4]                         # middle of a 1.2 wall
        well = np.c_[np.full(n, sg * 10.2), B[:, 1:] - 0.6 * out_[:, 1:]]
        pts = [ruled(np.stack([A0, A, mid, edge, lip_, well], 1))]
        yz = np.r_[well[:, 1:], [(B[-1, 1] + 1.5, -10.9), (B[0, 1] - 0.5, -10.9)]]
        from matplotlib.path import Path
        q = np.stack(np.meshgrid(np.arange(-28, 2, 0.2), np.arange(-24, -10, 0.2), indexing="ij"), -1).reshape(-1, 2)
        q = q[Path(yz).contains_points(q)]
        pts.append(np.c_[np.full(len(q), sg * 9.75), q])                                  # back wall of the well: the frame has |x| < 9.1 behind it
        e = sheet(np.concatenate(pts)) - 0.6
        e = vmax(e, shin + 1.85, -vmax(pf - 0.8, -dep * 0.8 - 0.5, dep * 0.8 - 2.4))                   # clear of the white lip and of the centre post
        liner = build([Part("w", "black", ZONE, e, [min(sg * 8, sg * 24), -32, -30], [max(sg * 8, sg * 24), 6, -3], F=Fk, ref="", min_mm3=20)], pitch, quiet=True)["w"].tm()
        # bezel: a flat ring with a groove, on the edge of the funnel
        prof = [(-1.15, -0.5), (-1.15, 0.35), (-0.95, 0.55), (-0.35, 0.55), (-0.17, 0.2), (0.23, 0.2), (0.41, 0.55), (1.05, 0.55), (1.25, 0.35), (1.25, -0.5)]

        def ring(g=0.0):
            q = [(a + g * np.sign(a - 0.05), b_ + (g if b_ > 0 else -g)) for a, b_ in prof]
            return np.stack([B + a * e1 + b_ * e2 for a, b_ in q], 1)
        add(f"cup_rim_{side}", "light", tube(ring()), None, None, "shin", ref="cup_rim", on=f"cup_liner_{side}")
        # strut
        a, c = (np.array([12.6, -17.2, -11.2]), np.array([11.0, -23.6, -18.6])) if sg > 0 else (np.array([-12.0, -23.0, -14.0]), np.array([-11.2, -16.8, -19.6]))
        ax_ = (c - a) / np.linalg.norm(c - a)
        side_ = np.cross(ax_, [1, 0, 0])
        side_ /= np.linalg.norm(side_)
        L = np.array([[0, 0, 0]]) + a + np.outer(np.linspace(-0.05, 1.05, 12), c - a)
        pr = [(-1.25, 0), (-1.25, 0.7), (-0.75, 0.7), (-0.6, 0.4), (-0.35, 0.4), (-0.2, 0.7), (0.2, 0.7), (0.35, 0.4), (0.6, 0.4), (0.75, 0.7), (1.25, 0.7), (1.25, 0)]
        strut = tube(np.stack([L + p * side_ + np.array([sg * (q - 0.35), 0, 0]) for p, q in pr], 1))
        # rim and strut sink 0.05 into the liner: assemble.py joins the three to one piece
        core = tube(np.stack([L[1:-1] + p * side_ + np.array([sg * (q - 0.35), 0, 0]) for p, q in [(a - 0.05 * np.sign(a), max(b_, 0.05) if b_ == 0 else b_ - 0.05) for a, b_ in pr]], 1))
        add(f"cup_liner_{side}", "black", fuse(liner, cut=[tube(ring(-0.05)), core]), None, None, "shin", ref="cup_liner", on="shin_shell (inside), shin frame")
        strut = fuse(strut, cut=[tube(ring(-0.05))])
        add(f"cup_strut_{side}", "light", strut, None, None, "shin", ref="cup_strut", on=f"cup_liner_{side}")

    # ---- black arch: thin wall 2.4 under the white thigh skin
    a_arch = area([(-223.5, 17.0), (-214, 18.5), (-200, 24), (-170, 26), (-145, 26), (-120, 29), (-90, 30.5), (-62, 28), (-45, 22), (-25, 22), (0, 21), (20, 18.5), (32, 14.5), (42, 9.0), (48, 5.8),
                   (47.5, 3.0), (42, 2.4), (30, 4), (0, 4), (-34, 9.0), (-46, 9.2), (-52, 11.0), (-58, 12.3), (-64, 12.4), (-70, 11.4), (-76, 9.0), (-82, 8.0), (-99, 7.8), (-104, 7.0), (-130, 6.6), (-142, 5.4), (-152, 3.6), (-227, 3.0), (-228, 4.5)], round_=1.3)
    covers = [leg(q) for q in TT.CARBON_KEEP_OUT]                                        # areas of the outer shell, inner shell and gold panel (negative on them)
    open_ = vmin(*covers, a_carbon)                                                      # positive where the black wall is seen
    back_in = clip((14 - Z) / 6, 0, 1) * clip((X - 2) / 4, 0, 1)                          # draws back above the outer sleeve, where it would show in the side view
    both = vmax(t_in, t_out - 12 * clip(1.0 - X, 0, 5))                                  # the outer shell ends at the rear seam: beyond it only the inner one counts
    sunk = both + 2.4 + 2.5 * back_in
    g = np.linspace(-180, 180, 721)
    inset = interp(atan2d(Y - C[1], X - C[0]), g, np.interp(g, [-180, -135, -115, -60, -38, 40, 100, 130, 180], [0.35, 0.35, 1.0, 1.0, 1.2, 1.2, 1.0, 0.35, 0.35]))
    rear_only = clip((-13 - Y) / 5, 0, 1)
    outer = vmin(sunk, smax(both + inset + 3.6 * back_in * rear_only, 0.25 - open_, 0.4))  # rising towards the skin inside the openings, sunk under the shells
    e = smax(smax(outer, a_arch, 0.3), -(sunk + 1.2), 0.3)
    e = smax(e, -vmax(a_carbon - 0.25, -(t_in + TT.CARBON + TT.T_CARBON + 0.5)), 0.2)     # below the carbon panel
    e = smax(e, vmin(0.15 - a_carbon - 0.8, X), 0.2)                                      # only a short tuck under the outer carbon edge
    e = smax(e, -ax(vmax(hypot(Y, Z) - 13.6, 11.2 - abs(X))), 0.2)
    far = vmax(-X - 17.0, 0)                                                              # nothing may stand in front of the inner disc as seen from the front
    e = smax(e, -ax(vmax(hypot(Y - 0.4 - 0.73 * far, Z + 0.35 - 0.28 * far) - 13.3, X + 14.0)), 0.2)
    for h in (ho, hi_):
        e = smax(e, -(h - 0.25), 0.2)
    e = smax(e, -(vmax(skirt - 4, a_sk - 0.3, -(skirt + 3))), 0.2)
    add("knee_arch", "black", e, [-30, -38, 0], [26, 14, 33], "thigh", on="thigh shells (inside)")
    return P


def for_score(M):
    """For the score of this zone ALONE: the glue rim of the slot tray, hidden under the thigh carbon, is split off so that it does not count as spill."""
    M = dict(M)
    m = M["knee_cap_slot"]
    hid = ev(TT.region(TT.FRONT_CARBON, 60, r=0.5) - 0.15, loc(F_leg, m.v[m.t].mean(1))) < 0
    for n, k, ref in (("knee_cap_slot", ~hid, "knee_cap_slot"), ("knee_cap_slot_rim", hid, "")):
        i, t = np.unique(m.t[k], return_inverse=True)
        M[n] = Mesh(m.v[i], t.reshape(-1, 3), 1, name=n, colour="black", zone=ZONE, link="thigh", ref=ref)
    return M


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import score
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/knee/draft")
    q = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35
    M = build(parts(q), pitch=q)
    save(M, out)
    r = score.run(for_score(M), ZONE, out=out / "knee.png", big=True, spots=16)
    if "--check" in sys.argv:
        c = check(M)
        print(*c["problems"], sep="\n")
        print(c["clashes_mm3"])
    if "--final" in sys.argv:
        import json
        o = pathlib.Path(__file__).resolve().parent / "out"
        o.mkdir(exist_ok=True)
        N = dict(M)
        N.update(TT.for_score(build(TT.parts(q), q)))
        N.update(build(SH.parts(q), q))
        alone = score.run(for_score(M), ZONE, out=o / "knee-overlay-alone.png", spots=30)
        together = score.run(N, ZONE, out=o / "knee-overlay.png", spots=30)
        (o / "knee-score.json").write_text(json.dumps(dict(pitch=q, alone=alone, with_thigh_and_shin=together), ensure_ascii=False, indent=1), encoding="utf-8")

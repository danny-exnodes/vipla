"""Foot zone of the straight-leg prototype: ankle discs, ankle core, small foot discs, instep, strap, toe, heel, welt and sole.

    "$VIPLA_PY" zone_foot.py [out folder] [pitch] [--report]        # build, score, check; --report writes out/foot-overlay.png, foot-score.json
    from zone_foot import parts; build(parts())          # list of Part, each with .sits_on

Frame F_foot: X outer, Y front, Z up, floor at 0, origin under the ankle (toe-out 15.8 deg). The white shells are three smooth star-shaped
bodies ("balls": radius over azimuth and elevation, zone_foot_body.json) fitted to the concept outlines and borders of five views. Every split
line is a closed curve (azimuth, elevation) on its body, read back from the pictures."""
import functools
import json
import pathlib
import sys

import manifold3d as mf
import numpy as np
import scipy.ndimage as nd
import trimesh
from matplotlib.path import Path
from scipy.interpolate import BSpline, CubicSpline, make_interp_spline
from scipy.spatial import cKDTree

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit  # noqa: E402
from geo import Tab, X, Y, Z, at, atan2d, clip, hypot, interp, lookup2, smax, smin, sqrt, vmax, vmin  # noqa: E402
from kit import F_ankle, F_foot, F_leg, Part, build, check, polygon, revolve, rod, save  # noqa: E402

ZONE = "foot"
RAD = np.pi / 180
DATA = json.loads((HERE / "zone_foot_body.json").read_text(encoding="utf-8"))

# ------------------------------------------------------------------ numbers (mm)
T_WALL, T_LIP, LIP_R = 1.5, 2.0, 0.8                          # white skin; heel: thickness at the lip, lip radius
T_LIP2, LIP_R2 = 1.6, 0.5                                     # toe and instep: the concept shows crisp edges without visible thickness
GAP_WELT = 0.2                                                # welt below the white shell: dark line
D_SHOE, T_SHOE = 2.12, 1.4                                    # inner shoe (dark core): depth of its face under the white skin, thickness
FAIR = dict(toe=0.01, instep=0.03)                            # smoothing of the fitted bodies (kit.fair): clean reflections for 0.6 points of foot colour
CLEAR = 0.12                                                  # between neighbouring solids that touch
WELD = 0.05                                                   # trims that assemble.py joins to their carrier sink this deep into it
ANKLE_Z = float(kit.loc(F_foot, F_ankle[:3, 3])[2])

# adjustable values, set by comparing with the pictures
V = dict(ins=[0.01, 0.39, 0.51, 0.41, 0.43, 0.32, -0.32, -0.21, 0.16, 0.04, 0.02, 0.4, -0.05, -0.12],
         toe=[0.03, -0.1, 0.14, 0.29, 0.54, 0.13, 0.38, 0.4, 0.8, 0.33], heel=[0.34, 0.17, -0.02, 0.1, 0.1, 0.1, 0.4, -0.12, -1.2, -0.37, -0.03, -0.4, 0.51, 0.38],          # mm by which the split lines are pushed outwards, equal steps
         white_low=0.29, waist=0.04,                          # white shells reach this far below the measured line; welt lowered at the waist
         core=0.3, core_in=1.31, strap=-0.25, ridge=0.35,     # visible core and strap: depth under the skin; extra depth inside; strap raised on the ridge
         disc_out=[12.92, 11.38, -1, 0.59, 9.51], disc_in=[12.13, 11.23, -1, 0.59, 7.85],             # face x, flange radius, flange centre y, z, back x
         foot_out=[12.1, 4, 2.8, 14.7], foot_in=[12.94, 3.9, 2.55, 14.61],             # face x, radius, centre y, z
         arch=1,                                            # the collar rises by this much inside the opening of the outer hem arch
         flange=1,                                          # the flange ends this far behind the face
         tab=[-1.1, 7.8, 7.4, -1.65, 20.7, 31.6])

# split lines (azimuth, elevation) in degrees on the bodies; azimuth 0 = outer, 90 = front, 180 = inner, -90 = rear
INSTEP = [(-11, 49.4), (-5, 50.2), (5, 50.7), (15, 51.6), (25, 53.2), (35, 55.3), (45, 58.1), (55, 60.6), (62, 61.5), (75, 61.8), (90, 61.7), (105, 61.4), (115, 60.2),
          (125, 57.6), (135, 55.4), (145, 53.4), (155, 52.3), (165, 51.9), (175, 51.8), (181, 51.9), (184.5, 51.2), (185.6, 49.9), (184, 48.6), (180, 48.2), (175, 48.2),
          (169, 46.8), (162, 43.0), (155, 37.5), (149, 30), (144, 23), (139, 15.5), (135.5, 9.6), (133, 7.4), (130, 8.6), (121, 15), (111, 20.8), (101, 24.2), (92, 25.3),
          (82, 25.0), (74, 23.0), (67, 19.9), (60, 15.3), (55, 10.9), (51.5, 7.8), (48.5, 7.4), (45.5, 9.4), (38.5, 19), (32, 28), (25, 35), (20, 39.7), (15, 43.4),
          (10, 45.6), (5, 47.2), (0, 48.0), (-7, 48.4)]
TOE_REAR = [(-8, -8), (-3, 1), (0, 4.5), (10, 13.5), (20, 21), (30, 29), (38, 35), (45, 38.7), (55, 43.5), (65, 47.5), (75, 50.3), (85, 51.5), (95, 50.3), (105, 48.3), (115, 46.2),
            (122, 44.4), (130, 41.8), (138, 37.6), (145, 32), (152, 25.5), (160, 17), (168, 9), (172, 4), (175.5, -8)]
# outer front edge (azimuth 5 to -55): the back views show it up to 2.5 mm higher; full and side2 agree and win
HEEL_TOP = [(40, -36), (33, -20), (28.5, -14), (25.5, -6), (21.5, 2), (17.5, 9), (13, 16.0), (8, 21.3), (2, 24.2), (-6, 26.8), (-15, 29.8), (-25, 33.4), (-35, 37.4), (-45, 43.6), (-53, 49.2),
            (-60, 53.6), (-68, 55.6), (-80, 55.2), (-90, 54.4), (-100, 52.6), (-110, 50.4), (-118, 48.2), (-125, 45.3), (-133, 41.0), (-141, 36.6), (-150, 32), (-160, 27.0), (-170, 22.9), (-180, 20.1),
            (-186, 18.0), (-190, 15.5), (-195, 8), (-200, 0), (-205, -8), (-212, -19), (-219, -36)]


# ------------------------------------------------------------------ smooth bodies
class Ball:
    """r = R(azimuth, elevation) around c. seam: azimuth where the table is closed (keep it away from the part)."""
    H = 0.75                                                  # table step, degrees

    def __init__(s, name, centre_az):
        d = DATA["bodies"][name]
        s.c, s.mid, s.d, s.D0 = np.array(d["c"]), centre_az, d, {}
        s.S = np.array(d["S"]).reshape(d["nt"], d["np"])
        if FAIR.get(name):                                    # smooth the ripples inside the part
            c = dense(dict(toe=TOE_REAR, instep=INSTEP, heel=HEEL_TOP)[name], True)
            a, e = np.meshgrid((-180 + d["dth"] * np.arange(d["nt"]) - centre_az + 180) % 360 - 180 + centre_az, d["p0"] + d["dph"] * (np.arange(d["np"]) - 1), indexing="ij")
            m = c.mean(0)
            s.S = kit.fair(s.S, Path(m + 1.3 * (c - m)).contains_points(np.c_[a.ravel(), e.ravel()]).reshape(a.shape), FAIR[name])
        s.a, s.e = np.arange(-180, 180 + s.H / 2, s.H), np.arange(-59, 88.01, s.H)       # a = azimuth - mid
        A, E = np.meshgrid(s.a + centre_az, s.e, indexing="ij")
        s.R = s.radius(A, E)
        s.P = s.point(A, E)
        w, v, z = X - s.c[0], Y - s.c[1], Z - s.c[2]
        k, q = float(np.cos(centre_az * RAD)), float(np.sin(centre_az * RAD))
        s.az, s.el, r = atan2d(v * k - w * q, w * k + v * q), atan2d(z, hypot(w, v)), sqrt(w * w + v * v + z * z)
        g0, g1 = np.gradient(np.log(s.R), s.H * RAD)
        s.skin = (r - s.table(s.R)) / s.table(np.sqrt(1 + g1 ** 2 + (g0 / np.cos(E * RAD).clip(0.05)) ** 2))

    def table(s, D):
        return lookup2(s.az, s.el, Tab((float(s.a[0]), float(s.e[0])), (s.H, s.H), D))

    def radius(s, az, el):
        d = s.d
        b = lambda u: np.stack([(1 - u) ** 3, 3 * u ** 3 - 6 * u ** 2 + 4, -3 * u ** 3 + 3 * u ** 2 + 3 * u + 1, u ** 3], -1) / 6
        x = ((np.asarray(az, float) + 180) % 360) / d["dth"]
        y = np.clip((np.asarray(el, float) - d["p0"]) / d["dph"], 0, d["np"] - 3 - 1e-6)
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        wa, wb = b(x - i), b(y - j)
        o = 0
        for m in range(4):
            for n in range(4):
                o = o + wa[..., m] * wb[..., n] * s.S[(i + m - 1) % d["nt"], j + n]
        return np.exp(o)

    def point(s, az, el):
        az, el = np.asarray(az, float), np.asarray(el, float)
        n = np.stack([np.cos(az * RAD) * np.cos(el * RAD), np.sin(az * RAD) * np.cos(el * RAD), np.sin(el * RAD)], -1)
        return s.c + s.radius(az, el)[..., None] * n

    def angles(s, P):
        q = np.asarray(P, float) - s.c
        a = np.degrees(np.arctan2(q[..., 1], q[..., 0]))
        return (a - s.mid + 180) % 360 - 180 + s.mid, np.degrees(np.arctan2(q[..., 2], np.hypot(q[..., 0], q[..., 1])))

    def area(s, pts, move=(0.0,), smooth=0.35):
        """Signed distance in mm, measured on the skin, to a closed curve through pts (azimuth, elevation); negative inside.
        move: mm by which the edge is pushed outwards, given at equal steps along pts."""
        key = tuple(pts)
        if key not in s.D0:
            c = dense(pts, True)
            d, i = cKDTree(s.point(c[:, 0], c[:, 1])).query(s.P.reshape(-1, 3), workers=-1)
            A, E = np.meshgrid(s.a + s.mid, s.e, indexing="ij")
            s.D0[key] = np.where(Path(c).contains_points(np.c_[A.ravel(), E.ravel()]), -d, d).reshape(s.R.shape), i.reshape(s.R.shape) / len(c)
        D, u = s.D0[key]
        m = np.r_[move, move[:1]]
        D = np.clip(D - np.interp(u, np.linspace(0, 1, len(m)), m), -12, 12)
        k = smooth / (float(np.median(s.R)) * s.H * RAD)
        return s.table(nd.gaussian_filter(D, k))

    def line(s, pts, curve=True):
        """Distance in mm on the skin to an open curve."""
        c = dense(pts, False) if curve else np.asarray(pts, float)
        d = cKDTree(s.point(c[:, 0], c[:, 1])).query(s.P.reshape(-1, 3), workers=-1)[0].reshape(s.R.shape)
        return s.table(np.minimum(d, 12))


def dense(pts, closed, n=4000):
    """Smooth curve through points (degrees), many samples."""
    p = np.asarray(pts, float)
    if closed:
        m = len(p)
        p = np.r_[p[m - 4:], p, p[:4]]
    t = np.r_[0, np.cumsum(np.maximum(np.hypot(np.diff(p[:, 0]) * 0.8, np.diff(p[:, 1])), 1e-6) ** 0.5)]                    # centripetal: no overshoot at the corners
    f = make_interp_spline(t, p, 3)
    return f(np.linspace(t[4], t[-4], n, endpoint=False)) if closed else f(np.linspace(t[0], t[-1], n))


@functools.lru_cache(1)
def bodies():
    return Ball("toe", 85.0), Ball("instep", 86.0), Ball("heel", -91.0)


# ------------------------------------------------------------------ sole: plan outline and welt height
@functools.lru_cache(1)
def sole():
    d = DATA["sole"]
    C = np.array(d["outline"])
    D = np.r_[C, C[:1]]
    P = make_interp_spline(np.linspace(0, 1, len(D)), D, k=3, bc_type="periodic")(np.linspace(0, 1, 600, endpoint=False))
    z, KY = np.array(d["z"]), np.array(d["KY"])
    n = len(KY)
    y = np.linspace(-26, 60, 300)
    top = interp(Y, y, CubicSpline(KY, z[:n], bc_type="natural")(y), 1.0)
    t0 = z[n] * X / 15 * clip((Y - 5) / 20, 0, 1) + z[n + 3] * X / 15 * clip((15 - Y) / 20, 0, 1)          # small cross tilt
    top = top + t0
    low = top - (float(z[n + 1]) + float(z[n + 2]) * clip((20 - Y) / 20, 0, 1))
    return polygon(P, X, Y, h=0.1, smooth=0.3), top, low, dict(outsole=float(z[-2]), white=float(z[-1]))


def core_skin():
    """Skin of the whole shoe without the gaps: the three bodies joined with soft valleys, each only where it is valid."""
    b = bodies()
    # beyond its own plate a body runs out: past the split line it sinks, so that it never lifts the neighbour
    t, i, h = (q.skin + clip((q.area(c) - a) * k, 0, 40) for q, c, a, k in zip(b, (TOE_REAR, INSTEP, HEEL_TOP), (2.0, 3.5, 4.0), (0.8, 0.7, 0.7)))
    return smin(smin(t, i, 3.0), h, 3.0)


def under(e, skin, area, d, gap=0.35):
    """Keep a dark solid inside a white shell: more than d below its skin wherever the plate covers it."""
    return smax(e, vmin(gap - area, skin + d), 0.3)


def white(skin, area, t=T_WALL, lip=T_LIP, r=LIP_R, w=1.6):
    s = clip(area / w + 1, 0, 1)
    d = t + (lip - t) * s * s * (3 - 2 * s)
    return smax(smax(skin, area, 1.17 * r), -(skin + d), 0.35)


def groove(e, skin, line, width=0.65, depth=0.4, r=0.2):
    return smax(e, -vmax(line - width / 2, -(skin + depth)), 1.17 * r)


# ------------------------------------------------------------------ shin skin (for the collar inside the shin)
def shin_skin():
    """Skin distance of the shin zone (zone_shin_body.json) and distance to its outer hem arch, in F_foot."""
    b = json.loads((HERE / "zone_shin_body.json").read_text(encoding="utf-8"))
    ax, K, zk, c = np.array(b["axis"]), b["K"], np.array(b["knots"]), np.array(b["coef"])
    f = BSpline(np.r_[[zk[0]] * 3, zk, [zk[-1]] * 3], c.T, 3)
    th, z = np.arange(-180, 180.1, 2.0), np.arange(-124, -60, 1.0)
    T, H = np.meshgrid(th, z, indexing="ij")
    k = np.arange(1, K + 1)
    R = (f(H) * np.concatenate([np.ones((*T.shape, 1)), np.cos(k * T[..., None] * RAD), np.sin(k * T[..., None] * RAD)], -1)).sum(-1)
    e = kit.polar(th, z, R, ax)
    # opening of the outer hem arch, unrolled on the skin (13 mm per radian): negative inside. Copy of the hem line of zone_shin.py
    o = polygon([(t * RAD * 13, q) for t, q in ((58, -130), (59, -109.7), (53.3, -106.7), (47.7, -101.3), (41.5, -96.9), (35.5, -94.1), (29.3, -92.4), (21.4, -91.1), (12, -90.4),
                 (0, -89.95), (-12, -90), (-22, -90.5), (-30, -91.4), (-38, -93), (-46, -95.3), (-53.8, -98), (-60.5, -99.6), (-62, -130))],
                atan2d(Y - float(ax[1]), X - float(ax[0])) * (RAD * 13), Z, smooth=0.5)
    M = np.linalg.inv(F_leg) @ F_foot
    q = tuple(X * float(M[i, 0]) + Y * float(M[i, 1]) + Z * float(M[i, 2]) + float(M[i, 3]) for i in range(3))
    return at(e, q), at(o, q)


# ------------------------------------------------------------------ parts
def _p(name, colour, shape, lo, hi, sits_on, link="foot", **k):
    p = Part(name, colour, ZONE, shape, lo, hi, link=link, **{"F": F_foot, **k})
    p.sits_on = sits_on
    return p


ALL = ([-24, -28, -1], [22, 62, 40])


def parts(pitch=0.35):
    toe, ins, heel = bodies()
    plan, top, low, off = sole()
    v = V
    bottom = top - v["white_low"]                             # lower edge of the white shells
    waist = clip((Y - 4) / 4, 0, 1) * clip((23 - Y) / 3, 0, 1)
    welt_top = bottom - GAP_WELT - v["waist"] * waist
    low = low - 0.2 - 0.6 * v["waist"] * waist
    L = []
    # --- white shells
    a_toe = smax(toe.area(TOE_REAR, v["toe"]), bottom - Z, 0.3)
    a_ins = ins.area(INSTEP, v["ins"])
    a_heel = smax(heel.area(HEEL_TOP, v["heel"]), bottom - Z, 0.3)
    w_toe, w_ins = white(toe.skin, a_toe, lip=T_LIP2, r=LIP_R2), white(ins.skin, a_ins, lip=T_LIP2, r=LIP_R2)
    c = DATA["curves"]["instep"]
    w_ins = groove(w_ins, ins.skin, ins.line(np.r_[np.array(c["Uo"])[:-1], np.array(c["Ui"])[::-1][1:]]))
    w_toe = groove(w_toe, toe.skin, toe.line([(155.4, 21.5), (155.2, 16.0), (155.2, 10.0), (155.6, 4.0)]), 0.45, 0.25, 0.12)          # short seam, inner side
    tab = smax(heel_window(v["tab"]), a_heel + 0.75, 0.25)    # the slot stays inside a closed rim
    w_heel = white(heel.skin, smax(a_heel, -tab, 0.5))
    L += [_p("toe_cap", "white", w_toe, [-23, 20, 2], [21, 61, 22], "foot_core", pitch=0.6), _p("instep_plate", "white", w_ins, [-22, -6, 5], [19, 40, 41], "foot_core", pitch=0.4),
          _p("heel_shell", "white", w_heel, [-17, -28, 4], [17, 9, 36], "foot_core")]
    L.append(_p("heel_tab", "black", smax(smax(heel.skin + 0.35, tab + CLEAR, 0.3), -(heel.skin + 2.0), 0.3), [-10, -28, 8], [12, -8, 36], "foot_core"))
    # --- small discs, half under the instep tail and the heel edge
    covers = [(ins.skin, a_ins, T_LIP2), (heel.skin, a_heel, T_LIP)]
    L += small_discs(covers)
    # --- dark inner shoe: face just under the white shells, raised to the surface in the open triangle; strap in the valley between instep and toe
    sk = smax(core_skin(), plan - off["white"], 1.2)
    in_plan = vmax(plan - off["white"] + 0.6, welt_top + 0.05 - Z)
    near = vmin(a_toe, a_ins)
    strap = smax(smax(sk + v["strap"] - v["ridge"] * clip((11 - abs(X + 1)) / 5, 0, 1), vmax(0.25 - near, 22.8 - Y, Y - 41), 0.3), vmax(-(sk + 2.0), in_plan), 0.3)
    window = vmax(0.3 - vmin(near, a_heel), Y - 22.6, Z - 21, -4 - Y, sk + v["core"] + v["core_in"] * clip((-6 - X) / 4, 0, 1))
    limit = vmin(vmax(vmin(a_toe - 3, a_ins + 1.5), 0 - Y), vmax(Z - 17.5 - 3.3 * clip((9 - Y) / 2, 0, 1), Y - 24, -6 - Y), vmax(heel.area(HEEL_TOP, v["heel"]) + 0.65, Y - 4))
    shoe = smax(smax(vmin(sk + D_SHOE, window), -(sk + D_SHOE + T_SHOE), 0.3), vmax(in_plan, limit), 0.3)
    for q, a, t in ((toe.skin, a_toe, T_LIP2), *covers):
        shoe, strap = under(shoe, q, a, D_SHOE), under(strap, q, a, t + CLEAR)
    shoe = vmax(shoe, disc_seat(), -(strap - CLEAR), -vmax(tab - 0.4, -(heel.skin + 2.0 + CLEAR)))
    L += [_p("foot_strap", "mesh", strap, [-22, 20, 2], [20, 42, 24], "foot_core", pitch=0.5), _p("foot_core", "mesh", shoe, *ALL, "sole_welt")]
    # --- sole
    welt = smax(smax(plan - off["white"] - 0.3, Z - welt_top, 0.35), low - Z, 0.35)
    outs = smax(smax(plan - off["outsole"], Z - low + 0.05, 0.25), arch(), 0.4)
    L += [_p("sole_welt", "black", welt, *ALL, "sole_outsole"), _p("sole_outsole", "black", outs, [-24, -28, -1], [22, 62, 10], "floor")]
    return L + ankle_discs() + ankle(ins, a_ins, heel)


def heel_window(x):
    """Rounded rectangle at the back of the heel, seen from behind: signed distance, negative inside the slot (rear side only).
    x: inner bottom, outer bottom, outer top, inner top, bottom z, top z."""
    return vmax(polygon([(x[0], x[4]), (x[1], x[4]), (x[2], x[5]), (x[3], x[5])], X, Z, r=0.6, smooth=0.1), Y + 13)


def arch():
    """Under side of the outsole: heel block and front pad stand on the floor, the waist is lifted. Negative inside."""
    y = np.linspace(-30, 64, 400)
    return interp(Y, y, np.interp(y, [-30, 5.0, 5.01, 10, 14, 18, 22, 64], [0.0, 0.0, 3.0, 2.8, 2.1, 0.9, 0.0, 0.0]), 0.0) - Z


def ankle_discs():
    """Stepped discs turned about the ankle axis: recessed centre, raised ring, two steps down. Ring radii 5.8 / 8.45 / 10.2 and the centre are the
    ellipses measured in side2, full_L and full_R. Behind them a flange that is not concentric in the concept (visible only at the rear and top)."""
    L = []
    for n, side, (x, R, dy, dz, xb) in (("ankle_disc_out", 1, V["disc_out"]), ("ankle_disc_in", -1, V["disc_in"])):
        p = [(xb, 0), (xb, 10.3)]                             # every ring is a crest 0.5 wide (the bright line) with a valley inside it
        for (r, d), q in zip(((10.3, -1.0), (8.5, -0.45), (5.75, 0.0)), (8.5, 5.75, 0)):
            p += [(x + d, r), (x + d, r - 0.5), (x + d - (0.45 if q else 0.9), r - 0.8), (x + d - (0.45 if q else 0.9), q)]
        t = V["flange"] + 0.2
        f = [(xb, 0), (xb, R), (x - t, R), (x - t, R - 0.4), (x - t - 0.3, R - 0.65), (x - t - 0.3, 0)]
        a, b = (kit.lathe(q, F_ankle, 0.18, centre=c, flip=side < 0) for q, c in ((p, (0, 0.2, 0)), (f, (0, dy, dz))))
        u = (mf.Manifold(mf.Mesh(np.asarray(a.vertices, np.float32), np.asarray(a.faces, np.uint32))) + mf.Manifold(mf.Mesh(np.asarray(b.vertices, np.float32), np.asarray(b.faces, np.uint32)))).to_mesh()
        L.append(_p(n, "gunmetal", trimesh.Trimesh(u.vert_properties[:, :3], u.tri_verts, process=False), None, None, "ankle cross", "core", F=None))
    return L


def disc_seat():
    """Room for the two small discs, to be cut from the dark parts (positive inside the seat)."""
    return vmax(*(-vmax(hypot(Y - y, Z - z) - R - 0.3, x - 2.75 - X * side) for side, (x, R, y, z) in ((1, V["foot_out"]), (-1, V["foot_in"]))))


def small_discs(covers):
    L = []
    for n, side, (x, R, y, z) in (("foot_disc_out", 1, V["foot_out"]), ("foot_disc_in", -1, V["foot_in"])):
        p = [(x - 2.6, 0), (x - 2.6, R), (x - 0.1, R), (x - 0.1, 0.78 * R), (x - 0.6, 0.78 * R), (x - 0.6, 0.57 * R), (x, 0.57 * R), (x, 0.37 * R), (x - 0.4, 0.37 * R), (x - 0.4, 0)]
        e = at(revolve(p, 0.2), (X * side, Y - y, Z - z))
        for q, a, t in covers:
            e = under(e, q, a, t + CLEAR, 0.15)
        L.append(_p(n, "gunmetal", e, [8 if side > 0 else -16, -4, 9], [16 if side > 0 else -8, 10, 21], "foot_core", pitch=0.4))
    return L


def ankle(ins, a_ins, heel):
    zc, v_arch = ANKLE_Z, V["arch"]
    S, opening = shin_skin()
    clear = vmax(hypot(Y - V["disc_out"][2], Z - zc - V["disc_out"][3]) - V["disc_out"][1] - 0.5, vmin(V["disc_out"][4] - 0.15 - X, X + V["disc_in"][4] - 0.15))          # room of the two ankle discs
    # fork: flat curved bar outside, let into the collar, and a straight rod on the inside
    bar = kit.curve([(0.15, 42), (0.3, 48.5), (-0.1, 50.8), (-1.2, 52.2), (-3.0, 52.9), (-4.8, 52.6), (-6.2, 51.9)], Y, Z)
    f_in = rod((-13.2, 0.8, 46.6), (-12.9, 0.2, 51.6), 0.8)
    # collar: lining under the shin hem. The rear hem leaves the gap open; in front an apron runs down behind the instep edge
    depth = interp(Z, np.array([20.0, 30, 36, 41, 46, 70]), np.array([7.0, 6.0, 4.2, 2.7, 2.42, 2.42]), 1.0)
    c = clip(abs(X) - 4, 0, 7)                                # it bulges out to fill the slit between shin hem and instep
    bulge = clip((40.4 - 0.4 * c - Z) / 1.2, 0, 1) * clip((Z - 37.0 + 0.9 * c) / 1.2, 0, 1) * clip((Y - 7) / 3, 0, 1) * clip((9 - X) / 3, 0, 1)
    strip = clip((-12.5 - Y) / 1.5, 0, 1) * clip((X + 4.5) / 2, 0, 1) * clip((10 - X) / 2, 0, 1)     # room for the carbon calf strip and its lining,
    arch_in = clip((-6 - X) / 3, 0, 1) * clip((1 - Y) / 4, 0, 1) * clip((Z - 42) / 3, 0, 1)          # deeper at the inner arch: the back views look past it
    back = depth + 1.3
    depth = depth - bulge * (2.2 + 0.12 * c) + 0.75 * strip + 1.3 * arch_in
    depth = depth - (v_arch + 0.6) * clip((-opening - 0.9) / 1.2, 0, 1) * clip((Z - 43) / 2, 0, 1)        # nearly fills the arch opening
    back = vmax(back, depth + 1.3)                            # solid behind the bulge
    a_out = vmax(bar - (0.75 + 0.95 * clip((Y + 3) / 2, 0, 1)), 45.2 - Z, 2 - X)
    f_out = smax(smax(S + depth + 0.4, -(S + depth + 1.3), 0.2), a_out, 0.3)
    bed = vmax(a_out, -(S + depth + 1.3))                     # its bed in the collar, open to the front
    y = np.linspace(-20, 30, 200)
    hem = interp(Y, y, np.interp(y, [-20, -16, -14, -12, -10, -8, -5.8, 30], [44.6, 44.9, 45.6, 46.6, 47.7, 48.8, 49.4, 50.5]), 0.0)
    hem = hem - 60 * clip((Y - (-3.7 - 0.13 * X)) * 2, 0, 0.5)
    lining = smax(S + depth, -(S + back), 0.3)
    lining = smax(lining, vmax(hem - Z, Z - 62, vmin(42.5 - Z, 8.9 - Y), vmin(0.6 - a_ins, vmax(-1.3 - a_ins, 24 - Z))), 0.4)
    lining = vmax(under(lining, ins.skin, a_ins, D_SHOE), -clear, -(f_in + WELD), -(bed + WELD))
    # column between the discs, hollow, with a flat rear face
    rear = interp(Z, np.array([20.0, 35, 44, 47.5, 60]), np.array([-8.0, -7.6, -7.0, -5.6, -5.6]), 0.8)
    xo, xi = V["disc_out"][4] - 0.35, V["disc_in"][4] - 0.35
    w = clip((Z - 43) / 3, 0, 1)
    col = smax(smax(vmax(X - xo + 1.1 * w, -xi - X), rear - Y, 1.0), vmax(Y - 8.5 + 2.5 * w, Z - 53, 21.0 - Z), 2.0)
    col = vmin(col, smax(hypot(Y, Z - zc) - 10.4, vmax(X - xo, -xi - X, vmin(xo - 2 - X, X + xi - 1.5)), 0.4))
    ribs = vmin(rod((5.6, -7.6, 33), (5.4, -6.6, 46.5), 0.8), rod((-5.2, -7.6, 33), (-6.2, -6.6, 46.5), 0.8))
    col = smin(col, ribs, 0.4)
    col = vmax(col, -smax(smax(vmax(X - xo + 1.6 + 1.1 * w, 1.5 - xi - X), rear + 1.6 - Y, 1.0), vmax(Y - 7 + 2.5 * w, 15 - Z), 1.5))
    plate = smax(polygon([(-3.6, 33.5), (3.8, 34.0), (4.1, 46.6), (-4.0, 45.8)], X, Z, r=0.8, smooth=0.1) - 0.1, vmax(rear - 0.35 - Y, Y - rear - 1.2), 0.3)
    col = vmax(col, -(plate - CLEAR))
    # heel cup: lining under the front edge of the heel shell, reaching towards the disc
    ah = heel.area(HEEL_TOP, V["heel"])
    cup = smax(heel.skin + D_SHOE, -(heel.skin + D_SHOE + 1.3), 0.3)
    cup = smax(cup, vmax(ah - 4.5, -(ah + 0.8), 17.8 + 3.5 * clip((Y + 6.3) / 1, 0, 1) - Z, Z - 40, Y - 3, -clear), 0.4)
    cup = vmax(cup, disc_seat())
    liner = smax(smax(heel.skin + 0.9, -(heel.skin + D_SHOE + WELD), 0.2), vmax(ah - 1.75, 0.5 - ah, 18.0 + 3.2 * clip((Y + 6.3) / 1, 0, 1) - Z, Z - 31, 1 - X, -15.5 - Y), 0.2)
    lining, col = vmax(lining, -(col - CLEAR)), vmax(col, -(cup - CLEAR))
    lo, hi = [-20, -22, 10], [20, 24, 64]
    return [_p("ankle_core", "mesh", lining, lo, hi, "shin_shell", "shin", min_mm3=20), _p("ankle_column", "mesh", col, lo, hi, "foot bone", "core", ref="ankle_core"),
            _p("ankle_cup", "mesh", cup, lo, hi, "foot_core", ref="ankle_core"), _p("ankle_rear_plate", "gunmetal", plate, [-8, -12, 30], [8, 0, 50], "ankle_column", "core", pitch=0.8),
            _p("heel_liner", "gunmetal", liner, [-18, -24, 12], [18, 8, 38], "ankle_cup", pitch=0.6),
            _p("ankle_fork", "gunmetal", f_out, [0, -14, 40], [18, 6, 58], "ankle_core", "shin", pitch=0.6),
            _p("ankle_fork_in", "gunmetal", f_in, [-16, -4, 42], [-10, 5, 56], "ankle_core", "shin", ref="ankle_fork", pitch=0.6)]


def report(M, folder=HERE / "out"):
    """Overlay sheet and score file, with the overlap of every part in every view."""
    import score
    res = score.run(M, ZONE, out=folder / "foot-overlay.png")
    sc = score.Scene(M)
    for v, o in res["views"].items():
        o["part_iou"] = {n: round(i / u, 3) for n, (i, u) in score.one(sc, v, ZONE, "view")["cnt"]["part"].items() if u}
    res["check"] = check(M)
    (folder / "foot-score.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    import score
    sys.stdout.reconfigure(encoding="utf-8")
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/foot/zone")
    pitch = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35
    M = build(parts(pitch), pitch)
    save(M, out)
    if "--report" in sys.argv:                                # writes out/foot-overlay.png and out/foot-score.json next to this file
        print(report(M)["check"])
    else:
        score.run(M, ZONE, out=out / "foot.png", big=True)
        print(check(M))

"""Thigh and hip side of the straight leg: parts(pitch) -> list of Part (WORLD mm, left leg, mean concept stance).

    "$VIPLA_PY" zone_thigh.py [folder] [pitch] [final]        # builds, saves STL + manifest, scores; 'final' also writes out/thigh-overlay.png and .json
parts() is the list for the assembly, cavity() the free space for frame and servos, for_score() only relabels the U panel for the scorer.

How the shape was found. Two skins, both smooth radius tables around the vertical axis C (cubic B-splines, thigh_surface.json), fitted so that the
concept outlines of all views touch them:
  outer  the white outer shell: a large face and, at the front, a flank along the sight line of the right-leg front view. That view sees the crisp
         crest between them, the left-leg front view sees the foot of the flank (up to 10 mm deeper), the side view sees the crest as its outline.
  inner  the body inside: white inner panel and gold lie ON it, carbon lies CARBON below it, the black suit SUIT below it.
All part outlines are curves in (angle, height) on these skins: 0 deg = outer side, 90 = front, 180 = inner side, -90 = rear."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403
from kit import F_hip, F_leg, HERE, RAD, Mesh, Part, X, Y, Z, at, atan2d, build, camera, check, clip, ev, fair, hypot, interp, loc, lookup2, np, poly_table, polar, lathe, revolve, save, shell, smax, smin, sqrt, vmax, vmin  # noqa: E402
from scipy.interpolate import make_interp_spline  # noqa: E402

ZONE = "thigh"
RM = 27.0                                   # radius at which the unrolled curves are measured (mm)
SKIN, LIP = 1.5, 2.0                        # white shell: wall, wall at the lips
CARBON, SUIT = 1.65, 2.15                   # carbon and black suit below the inner skin
T_CARBON, T_SUIT = 1.2, 1.35
CLEAR = 0.15                                # air between a tucked edge and the shell above it
SEAM = 0.35                                 # joint between separate painted parts
SEAM_REAR = 0.2                             # white against white at the rear: a hairline in the concept. Mask both faces when painting
HIP_FACE = 0.3                              # hip disc: rim face along the hip axis, 0 = 'outer face' of cameras.json
_D = json.loads((HERE / "thigh_surface.json").read_text(encoding="utf-8"))
C = tuple(_D["c0"])
FAIR = 0.25                                  # ripples of the fitted outer skin smoothed (kit.fair): straight reflections for 0.2 points of colour
_a, _z = (np.arange(_D["nt"]) * 360 / _D["nt"] + 180) % 360 - 180, _D["zl"] + (np.arange(_D["nz"]) - 1) * (_D["zh"] - _D["zl"]) / (_D["nz"] - 3)
_D["outer"] = fair(np.array(_D["outer"]).reshape(_D["nt"], _D["nz"]), (abs(_a - 12.5) < 117.5)[:, None] & (abs(_z - 62) < 64)[None], FAIR)
# Where the two legs of the front picture disagree at the hip, the RIGHT leg and the side view decide (Danny, 22 Dec 2026). The fit above was a compromise with the
# left leg and lay up to 5 mm too far back at the upper front edge. These tables are added to it (thigh_fit/fill_front.py): the crest moves forward
# along the sight lines of the right-leg view, so its picture stays the same; the left-leg view shows more shell.
for _k in ("outer", "inner"):
    _D[_k + "_fit"] = np.array(_D[_k], float).reshape(_D["nt"], _D["nz"])
    _D[_k] = _D[_k + "_fit"] + np.array(_D["fill_" + _k], float).reshape(_D["nt"], _D["nz"])
F_HIP = F_hip.copy()                        # hip cover, moved by the compromise between the views 
F_HIP[:3, 3] += F_leg[:3, :3] @ (np.array(_D.get("hip_shift", [0, 0, 0])) + [0, 0, -0.7])


# ------------------------------------------------------------------ skins and curves
def _table(name, dth=1.5, dz=0.75, z=(-12.0, 127.0)):
    """Radius table of a stored skin."""
    nt, nz, zl = _D["nt"], _D["nz"], _D["zl"]
    c = np.array(_D[name]).reshape(nt, nz)
    hz = (_D["zh"] - zl) / (nz - 3)
    th, zz = np.linspace(-180, 180, int(360 / dth) + 1), np.arange(z[0], z[1] + dz / 2, dz)
    w = lambda u: np.stack([(1 - u) ** 3, 3 * u ** 3 - 6 * u * u + 4, -3 * u ** 3 + 3 * u * u + 3 * u + 1, u ** 3], -1) / 6
    a, b = (th % 360) / (360 / nt), np.clip((zz - zl) / hz, 0, nz - 3 - 1e-6)
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    A = np.zeros((len(th), nt))
    B = np.zeros((len(zz), nz))
    for k in range(4):
        A[np.arange(len(th)), (i + k - 1) % nt] += w(a - i)[:, k]
        B[np.arange(len(zz)), j + k] += w(b - j)[:, k]
    return th, zz, A @ c @ B.T


def _flank():
    """Flank of the front nose: the surface along the sight lines of the close-up of the right leg through the crest, the crisp front edge seen there."""
    M, f = camera("close_R")
    M = M @ F_leg
    q = [X * float(m[0]) + Y * float(m[1]) + Z * float(m[2]) + float(m[3]) for m in M]
    c = np.array(_D["crest_px"])
    ring = np.r_[c, [[c[-1, 0], 1800], [100, 1800], [100, c[0, 1] - 150], [c[0, 0], c[0, 1] - 150]]]
    return lookup2(q[0] / q[2], q[1] / q[2], poly_table([ring], h=0.5, margin=40, smooth=1.0)) * (q[2] * (1 / f))


FOOT_LIP = 0.5                              # the visible border lies this much below the measured foot: the edge is rounded
NOSE = 2.2                                  # blend between face and flank (mm)


def _skins():
    """(face, outer skin = face + flank, foot = where the flank ends, negative above it, inner skin), leg frame. The foot stays where the fit put it."""
    face, fit = (polar(*_table(n), C) for n in ("outer", "outer_fit"))
    dz, d = np.array(_D["foot_depth"]).T
    return face, smax(face, _flank(), NOSE), -(fit + interp(Z, dz, d, 0) + FOOT_LIP), polar(*_table("inner"), C)


FACE, OUT, FOOT, INN = _skins()             # skins of the white outer shell and of the inner body


def path(pts, step=0.5, closed=False):
    """Smooth curve through (deg, z) points; a point (deg, z, 1) is a corner. Returns (s, z) in mm at radius RM."""
    P = np.array([p[:2] for p in pts], float) * [RAD * RM, 1]
    k = [i for i, p in enumerate(pts) if len(p) > 2 and p[2]]
    if closed:
        r = k[0] if k else 0
        P = np.r_[P[r:], P[:r], P[r:r + 1]]
        k = sorted((i - r) % len(pts) for i in k) + [len(pts)] if k else []
        if not k:                           # smooth ring
            s = np.r_[0, np.cumsum(np.sqrt(np.hypot(*np.diff(P, axis=0).T)))]
            g = np.linspace(0, s[-1], 400)[:-1]
            return make_interp_spline(s, P, 3, bc_type="periodic")(g)
    else:
        k = sorted({0, len(P) - 1, *k})
    out = []
    for a, b in zip(k[:-1], k[1:]):
        q = P[a:b + 1]
        s = np.r_[0, np.cumsum(np.sqrt(np.hypot(*np.diff(q, axis=0).T)))]       # centripetal: no overshoot at uneven spacing
        n = max(2, int(np.hypot(*np.diff(q, axis=0).T).sum() / step))
        f = make_interp_spline(s, q, min(3, len(q) - 1), bc_type="natural" if len(q) > 3 else None)
        out.append(f(np.linspace(0, s[-1], n + 1))[:-1])
    return np.concatenate(out + ([] if closed else [P[-1:]]))


def _angle(mid):
    """Unrolled horizontal coordinate (mm at radius RM), cut opposite to the angle mid; mid is subtracted."""
    k, s = np.cos(mid * RAD), np.sin(mid * RAD)
    w, y = X - C[0], Y - C[1]
    return atan2d(y * float(k) - w * float(s), w * float(k) + y * float(s)) * (RAD * RM)


def region(pts, mid, r=0.0, grow=0.0, smooth=0.25):
    """Area inside a closed curve on the skin, cut radially (negative inside, mm). r rounds its convex and concave corners."""
    P = pts if isinstance(pts, np.ndarray) else path(pts, closed=True)
    P = P - [mid * RAD * RM, 0]
    if r or grow:
        from shapely.geometry import Polygon
        q = Polygon(P).buffer(0).buffer(grow - r).buffer(2 * r, 24).buffer(-r, 24)
        q = max(q.geoms, key=lambda g: g.area) if q.geom_type != "Polygon" else q
        P = np.array(q.exterior.coords)[:-1]
    return lookup2(_angle(mid), Z, poly_table([P], h=0.12, margin=12, smooth=smooth))


def line(pts, mid):
    """Distance to an open curve on the skin."""
    return lookup2(_angle(mid), Z, poly_table([path(pts) - [mid * RAD * RM, 0]], False, h=0.12, margin=12))


def skin(surf, a, t=SKIN, lip=LIP, lip_w=1.6, lip_r=0.8, inner_r=0.3):
    """Shell of wall t under 'surf' where a < 0, edges rounded outside and thickened inward to 'lip'."""
    return shell(surf, a, t, lip, lip_w, lip_r, inner_r)


# ------------------------------------------------------------------ outlines: (deg, mm above the knee axis [, 1 = corner])
SEAM_AT = -82.7                             # rear seam between outer and inner white shell (deg)
ARCH_OUT = [(-92, 26.8, 1), (-76, 25.6), (-69, 23.7), (-62, 20.9), (-55, 16.9), (-49.5, 14.6), (-46.3, 12.7), (-44, 12.4, 1), (-41, 15.2), (-35.5, 17.6), (-28, 18.9), (-20, 19.7),
            (-12, 19.5), (-4, 18.9), (4, 18), (11, 16.8), (17, 15.6), (21.4, 13.7), (25.4, 11.1), (29, 8)]
DIAG = [(34, 5.8), (44, 6.8), (53, 9), (61, 11.7), (70, 15), (78, 17.7), (87, 20.1), (96, 22.5), (102, 24.3)]
FRONT = [(106, 26.6), (110, 30), (111.9, 40), (113.4, 50), (115, 60), (116.5, 70), (116.8, 77), (113.7, 83), (106.2, 88), (96.7, 92), (83.3, 96), (71.7, 100), (69, 104)]        # 3.5 deg past the foot of the flank: here _flank() and foot_depth limit the shell
TOP = [(60.8, 111.6), (53.6, 114.9), (45.7, 117.7), (34, 120.2), (23, 121.4), (12, 121.8), (0, 121.4), (-13, 119.9), (-24.2, 117.3), (-31.2, 114.6), (-38.2, 110.5),
       (-44.4, 105.8), (-48.8, 101.4), (-51.1, 97.4), (-52.1, 93), (-51.9, 87.5), (-51.5, 82.5), (-51.2, 78), (-51.7, 73.8)]
REAR = [(-53.3, 70), (-55.2, 67), (-58, 63.8), (-61.2, 61), (-65.6, 58), (-70.5, 55.4), (-76, 53), (-83, 50.3), (-92, 47.4, 1)]                 # rear edge against the carbon
SHELL_OUT = [*ARCH_OUT, *DIAG, *FRONT, *TOP, *REAR]
SHELL_IN = [(174, 39.7, 1), (172.7, 35.6), (171.1, 28.4), (169.9, 20.5), (170, 17, 1), (177, 18.2), (184.4, 19.3), (192, 20), (199.5, 20.6), (205, 20.7), (208.2, 19), (210, 16.3),
            (212.4, 13.4), (215.8, 10.9), (220.2, 9.8), (224.6, 11.7), (229, 14.5), (236, 17.8), (243.5, 20.7), (251.4, 23.5), (259.6, 25.7), (268, 26.6), (277, 26.7), (287, 25.8, 1),
            (287, 53.4, 1), (277, 50.4), (270, 48.3), (262, 45.9), (252, 43.5), (242, 41.6), (232, 40.1), (222, 38.7), (212, 37.8), (200, 37.9), (188, 38.6), (180.4, 39.3)]
GOLD = [(151.6, 44.6, 1), (154.9, 46.2, 1), (174, 39.9, 1), (172.7, 35.6), (171.1, 28.4), (169.9, 20.5), (170, 17, 1), (156, 12.8, 1), (143.9, 16.8, 1), (147.6, 30)]
# carbon: hidden edges run about 2.5 mm under the white shells and the gold panel
REAR_CARBON = [(156.1, 43.5, 1), (156.5, 55), (156.3, 69.1, 1), (170, 66.3), (185, 64.7), (200, 63.9), (215, 64.9), (230, 68.1), (245, 70.7), (260, 73.4), (278, 77), (293.5, 81), (300.5, 84), (304.4, 85.3, 1),
               (306.3, 76.8, 1), (311, 76.2, 1), (307, 66), (294, 55), (280, 47.4), (262, 43), (245, 39.4), (225, 36.6), (205, 35), (188, 35.8), (174, 36.8, 1)]
RIM_IN = [(146, 71), (138.5, 75), (131, 79.8), (124, 84.2), (117, 88.6), (110, 93), (102, 97), (93, 100.8), (85, 104.7), (79, 109.2), (73, 114.2), (62, 119.8), (45, 123.8), (25, 125.4), (8, 125), (-8, 124), (-24, 121), (-37, 115.4), (-46.5, 108.4), (-52, 101.5), (-54.8, 94),
          (-55, 87)]
FRONT_CARBON = [(152.5, 41, 1), (153.9, 55), (154.5, 61), (152.1, 67.4), *RIM_IN, (-52.8, 77.4, 1), (-45, 77.4, 1), (-46, 87), (-45.5, 94), (-41, 102), (-32, 109.5), (-20, 114.8), (0, 116.6), (20, 116.6), (38, 114.6),
                (50, 109.5), (60, 101), (70, 95.5), (84, 90), (96, 84.5), (104, 78), (105, 70), (102, 50), (99, 36), (94, 27), (78, 21.5), (60, 14.6), (44, 9.6), (38, 4, 1), (48, 0.2), (59, 0.9), (68, 4.2),
                (75, 9.6), (81, 12.6), (92, 13.9), (104, 13.7), (111, 12), (117, 7.5), (124, 4.4), (133.5, 3.6, 1), (138, 8.5), (141.8, 13.4), (145.8, 17.2), (150, 22)]
GOLD_SINK, GOLD_RAMP = 0.8, 6.0            # depth of the front edge of the gold panel under the inner skin, width of the slope (mm)
GAP = [(149.5, 42), (149.5, 69, 1), (159.5, 69, 1), (159.5, 42, 1)]
SUIT_AREA = [(145, 65.5, 1), (145, 82, 1), (158, 83.5), (170, 89), (182, 92.5), (200, 90), (225, 91), (250, 91), (275, 92), (288, 95), (298, 101), (306, 106.5), (315, 111.5, 1), (314, 98), (314, 92, 1), (308, 84.5), (300, 81), (290, 77.5), (278, 74), (260, 70.4), (245, 68.2), (228, 65.8), (214, 62.9),
             (200, 61.4), (185, 61.6), (170, 63), (156, 65)]
GROOVE_FRONT = [(68.2, 100.9), (63.0, 100.3), (57.7, 99.2), (54.2, 96.3), (52.0, 93.1), (49.7, 89.7), (46.8, 86.5), (43.7, 83.9), (40.4, 81.4), (36.5, 78.7), (34.1, 75.4), (33.6, 72.0), (33.7, 64.0), (33.8, 56),
                (33.8, 49), (33.2, 43), (32.0, 37.8), (28.3, 33.8), (22.8, 30.6), (14, 27.8), (5, 26.9), (-3.5, 27.4), (-9.5, 29.4), (-13.3, 32.4), (-14.8, 36.5), (-14.6, 41.5), (-13.8, 47.5), (-12.8, 54),
                (-12, 60.5), (-11.8, 67), (-13.4, 73)]
U_PANEL = [*GROOVE_FRONT, (-14, 80), (-20, 90), (-26, 100), (-26, 116, 1), (-26, 130, 1), (72, 130, 1), (72, 101, 1)]        # only for scoring: the groove continues up behind the disc
SLOT = [(-6.0, 47.6, 1), (22.8, 47.7, 1), (23.0, 79, 1), (-5.6, 79, 1)]
SEAM_OUT = (SEAM_AT - 15) * RAD * RM + SEAM_REAR / 2 - _angle(15)        # negative in front of the rear seam ...
SEAM_IN = _angle(225) - (SEAM_AT + 360 - 225) * RAD * RM + SEAM_REAR / 2  # ... and behind it
CARBON_KEEP_OUT = (vmax(region(SHELL_OUT, 15, r=0.9), FOOT, SEAM_OUT), vmax(region(SHELL_IN, 225, r=0.6), SEAM_IN), region(GOLD, 160, r=0.5))


def _under(e, *whites):
    """Keep a solid CLEAR away from the walls of the white shells: it passes below their lips and beside their edges."""
    for surf, a in whites:
        e = vmax(e, CLEAR - vmax(surf, a, -(surf + LIP)))
    return e


def _hip(e):
    """Hip-frame expression (X = disc axis, outer +) in leg coordinates."""
    M = np.linalg.inv(F_HIP) @ F_leg
    return at(e, tuple(X * float(m[0]) + Y * float(m[1]) + Z * float(m[2]) + float(m[3]) for m in M[:3]))


def on(th, z, surf="inner", d=0.0):
    """Leg-frame point on a skin, d mm above it."""
    t, zz, R = _table(surf)
    r = R[np.abs(t - ((th + 180) % 360 - 180)).argmin(), np.abs(zz - z).argmin()] + d
    return np.array([C[0] + r * np.cos(th * RAD), C[1] + r * np.sin(th * RAD), z])


SITS_ON = {}
DIP = [140, 163, 197, 320], [11.6, 11.6, 0, 0]                       # extra depth of the suit over the angle


def cavity(gap=0.3):
    """Free space for frame and servos inside all thigh parts: LEG-frame expression, negative = free, 'gap' away from the deepest wall. Valid for z 0-118."""
    dip = interp(_angle(228) / (RAD * RM) + 228, *DIP, 5.0) * clip((Z - 56) / 4, 0, 1)
    walls = vmax(INN + 5.1 + dip, FACE + 4.3) + gap                    # tucked carbon plus black layer; tray of the slot
    hip = vmax(_hip(hypot(Y, Z)) - 16.6, HIP_FACE - 6.7 - _hip(X)) - gap         # collar of the hip cover
    return vmax(walls, -hip)


def parts(pitch=0.3):
    """All parts of the zone. Each Part gets .sits_on (what carries it)."""
    a_out, a_in, a_gold = CARBON_KEEP_OUT
    e_out, e_in = vmax(region(SHELL_OUT, 15, r=0.9), FOOT), region(SHELL_IN, 225, r=0.6)        # without the seam: it gets a tight edge
    whites = ((OUT, a_out), (INN, a_in), (INN, a_gold))
    P = []

    def add(name, colour, shape, lo, hi, sits_on, k=1.0, **kw):
        p = Part(name, colour, ZONE, shape, lo, hi, link="thigh", F=F_leg, pitch=k, **kw)
        p.sits_on = SITS_ON[name] = sits_on
        P.append(p)

    # white outer shell: one body with the hip hole, the slot and the U groove
    rho = _hip(hypot(Y, Z))
    slot = region(SLOT, 10, r=1.7, grow=0.2)
    hole = 15.0 - rho
    w = smax(skin(OUT, vmax(e_out, hole, -slot)), SEAM_OUT, 0.35)
    w = groove(w, OUT, line(GROOVE_FRONT, 30))
    add("thigh_shell_outer", "white", w, [-16, -42, 2], [33, 34, 125], "thigh_carbon_front (rim and tucked edge), thigh_carbon_rear (tucked edge), frame", k=0.8)
    # inner shells
    # with a tongue behind the rear seam: it guides the outer shell and keeps the joint from showing dark
    tongue = allof(INN + 0.9 + (LIP + CLEAR - 0.9) * clip((SEAM_IN + 0.7) / 0.4, 0, 1), region([(271, 29.5, 1), (284, 29.5, 1), (284, 44.2, 1), (271, 41.5, 1)], 225, r=0.8), -(INN + LIP + CLEAR + 1.1), k=0.3)
    add("thigh_shell_inner", "white", smin(smax(skin(INN, e_in), SEAM_IN, 0.35), tongue, 0.3), [-36, -42, 4], [10, 18, 54], "thigh_carbon_rear (tucked edge), thigh_shell_outer (tongue at the rear seam), frame", k=0.8)
    # its front edge sinks to the level of the carbon beside it: seen from the front of the other side no gold may show there
    sink = GOLD_SINK * clip(1.15 - line([(143.0, 12), (143.9, 16.8), (147.6, 30), (151.6, 44.6), (152.6, 49)], 160) / GOLD_RAMP, 0, 1)
    add("thigh_gold", "gold", skin(INN + sink, region(GOLD, 160, r=0.9, grow=-SEAM), t=1.5, lip=1.6, lip_r=0.45), [-34, -4, 9], [-14, 20, 49], "thigh_shell_inner, thigh_carbon_front")
    # carbon panels
    base = INN + CARBON
    cr = region(REAR_CARBON, 235, r=0.5)
    cf = region(FRONT_CARBON, 60, r=0.5)
    add("thigh_carbon_rear", "carbon", skin(_under(base, *whites), cr, t=T_CARBON, lip=T_CARBON + 0.3, lip_r=0.4), [-38, -42, 30], [28, 24, 94], "thigh_inner_black, frame")
    # beside the outer shell it follows the real, rounded lip: next to the lower front corner a plain wall left a dent
    front = vmax(_under(base, *whites[1:]), CLEAR - vmax(smax(OUT, a_out, 1.17 * 0.8), -(OUT + LIP)))
    add("thigh_carbon_front", "carbon", skin(front, cf, t=T_CARBON, lip=T_CARBON + 0.3, lip_r=0.45), [-36, -42, -1], [33, 32, 128], "frame, thigh_inner_black")
    # black layers under the carbon
    deep = INN + LIP + T_CARBON + 0.3 + 2 * CLEAR
    carbon = vmin(cr, cf)
    fade = lambda e, d: vmax(e, d - 1.5 * vmax(carbon - 0.15, 0))
    # the suit dips inward beside the hip opening, behind the strut
    dip = interp(_angle(228) / (RAD * RM) + 228, *DIP, 5.0)
    add("thigh_inner_black", "black", skin(fade(INN + SUIT + dip, deep), region(SUIT_AREA, 228, r=0.8), t=T_SUIT, lip=T_SUIT, lip_r=0.3), [-40, -44, 55], [30, 26, 114], "frame")
    add("thigh_gap", "black", skin(deep, vmax(region(GAP, 154.5, r=0.6), region(SUIT_AREA, 228, r=0.8) * -1 + 0.2), t=1.0, lip=1.0, lip_r=0.2), [-36, -6, 38], [-12, 20, 74],
        "thigh_carbon_rear, thigh_carbon_front (glued behind the joint)", k=0.7)
    # hip cover: black collar in the hole, stepped metal disc on it
    f = HIP_FACE
    collar = revolve([(f - 6.7, 9.0), (f - 6.7, 16.6), (f - 5.2, 16.6), (f - 5.2, 14.85), (f - 0.7, 14.85), (f - 0.7, 14.3), (f - 2.0, 13.4), (f - 4.45, 13.4), (f - 4.45, 9.0)], r=0.2)
    add("hip_well", "black", vmax(_hip(collar), vmin(OUT + LIP + CLEAR, rho - 15.0)), [10, -20, 81], [28, 18, 118], "thigh_shell_outer (collar in the hip hole from inside, flange behind the wall)", k=0.7)
    disc = [(f - 4.35, 0), (f - 4.35, 12.7), (f - 0.9, 12.7), (f - 0.2, 12.1), (f, 11.8), (f, 11.4), (f - 0.7, 11.1), (f - 0.7, 9.9), (f - 0.9, 9.8), (f - 1.4, 9.5), (f - 1.4, 8.1), (f - 1.0, 7.9), (f - 1.0, 7.3), (f - 1.5, 7.1), (f - 1.5, 5.3), (f - 1.15, 5.1), (f - 1.15, 4.5),
            (f - 1.6, 4.3), (f - 1.6, 0)]
    P.append(Part("hip_disc", "gunmetal", ZONE, lathe(disc, F_HIP, 0.3), link="thigh"))
    P[-1].sits_on = SITS_ON["hip_disc"] = "hip_well"
    # slot: black tray clipped behind the opening, fine-mesh insert in it
    sleeve = region(SLOT, 10, r=1.6, grow=-0.12)
    floor = vmax(region([(a, z + (0.1 if z > 60 else 0), 1) for a, z, _ in SLOT], 10, r=1.0, grow=-1.0), SLOT[0][1] + 1.25 - Z)
    flange = region(SLOT, 10, r=2.0, grow=1.6)
    tray = vmin(allof(OUT + 0.3, sleeve, -(OUT + 4.2), k=0.35), allof(OUT + LIP + CLEAR, flange, -(OUT + 3.4), k=0.3))
    tray = smax(tray, -vmax(floor, -(OUT + 3.2)), 0.3)
    add("thigh_slot", "black", tray, [18, -14, 40], [32, 16, 86], "thigh_shell_outer (from inside)", k=0.7)
    insert = allof(OUT + 0.8, floor + 0.1, -(OUT + 3.25), k=0.4)        # 0.05 into the tray: assemble.py joins the two
    add("thigh_slot_insert", "mesh", insert, [18, -14, 40], [32, 16, 86], "thigh_slot", k=0.7)
    # hip strut of the left leg: eye and bar in front of the suit
    look = np.array([0.818, -0.56, -0.131])                  # viewing direction of the left-leg front view: moves the eye in depth only
    eye, foot = on(151.5, 86.6, d=0) + 7.0 * look, on(152.5, 69.4, d=-CARBON - T_CARBON - 2.2)
    n = np.array([np.cos(147 * RAD), np.sin(147 * RAD), 0.12])
    n /= np.linalg.norm(n)
    V = (X, Y, Z)
    ax = sum((V[i] - float(eye[i])) * float(n[i]) for i in range(3))
    r2 = sqrt(vmax(sum((V[i] - float(eye[i])) ** 2 for i in range(3)) - ax ** 2, 0))
    ring = lookup2(ax, r2, poly_table([[(-4.4, -3), (-4.4, 4.9), (-0.3, 4.9), (0, 4.6), (0, 3.6), (-0.6, 3.6), (-0.6, 3.0), (0.3, 2.6), (0.3, 1.2), (-0.4, 1.0), (-0.4, -3)]], h=0.06, smooth=0.12))
    side = np.cross(n, foot - eye)
    side /= np.linalg.norm(side)
    ln = np.linalg.norm(foot - eye)
    u = (foot - eye) / ln
    q = [sum((V[i] - float(eye[i])) * float(v[i]) for i in range(3)) for v in (side, u, np.cross(side, u))]
    half = 2.75 - 0.75 * clip(q[1] / float(ln), 0, 1)
    bar = allof(abs(q[0]) - half, abs(q[2]) - 1.7, q[1] - float(ln), 1.0 - q[1], k=0.8)
    add("hip_strut", "gunmetal", smin(vmax(bar, 4.2 - r2), ring, 0.5), [-40, -8, 60], [-8, 24, 96], "hip pivot of the frame (eye), thigh_carbon_front (foot)", k=0.8)
    return P


def for_score(M):
    """The outer shell is ONE body, but parts-ref.json lists its U panel separately. This splits its triangles along the groove for the scorer only."""
    M = dict(M)
    m = M["thigh_shell_outer"]
    c = loc(F_leg, m.v[m.t].mean(1))
    u = ev(region(U_PANEL, 10), c) < 0
    for n, k in (("thigh_shell_outer", ~u), ("hip_shell_u", u)):
        i, t = np.unique(m.t[k], return_inverse=True)
        M[n] = Mesh(m.v[i], t.reshape(-1, 3), 1, name=n, colour="white", zone=ZONE, link="thigh", ref=n)
    return M


if __name__ == "__main__":
    import score
    sys.stdout.reconfigure(encoding="utf-8")
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/thigh/out")
    p = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4
    final = "final" in sys.argv
    M = build(parts(p), pitch=p)
    save(M, out)
    r = score.run(for_score(M), ZONE, out=(HERE / "out/thigh-overlay.png") if final else out / "thigh.png", big=not final)
    c = check(M)
    print(c)
    if final:
        r.update(pitch=p, check=c, sits_on=SITS_ON, volume_cm3={n: round(float(m.tm().volume) / 1000, 2) for n, m in M.items()})
        (HERE / "out/thigh-score.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

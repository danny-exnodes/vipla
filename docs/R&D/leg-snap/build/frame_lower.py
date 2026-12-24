"""Inner frame of the shin, ankle and foot, straight leg: shin bone, two ankle servos SCS0009, horns, two pushrods, ankle cross, foot bone, mounts.

    "$VIPLA_PY" frame_lower.py [folder] [pitch]                 # build, save STL + manifest, check overlaps inside the frame
    from frame_lower import parts, mounts, studs, ghosts        # parts(pitch) -> list of Part (WORLD mm, left leg, mean concept stance)
Clearances, rod closure, assembly test, score and picture: frame_lower_check.py.

Coordinates: shin parts in F_leg, ankle parts in F_ankle (X along the pitch axis), foot parts in F_foot. A servo is drawn in its own frame:
X = across the case, Y = along the case (the shaft lies at +5.7), Z = height above the case bottom, along the shaft.
The bone ends at z = -20 on the two rectangles of interface.json; frame_upper.shin_head continues it."""
import functools
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box as rect  # noqa: E402
from shapely.ops import unary_union  # noqa: E402
import kit  # noqa: E402
import zone_foot as ZF  # noqa: E402
import zone_shin as ZS  # noqa: E402
from kit import F_ankle, F_foot, F_leg, Part, X, Y, Z, allof, at, build, check, clip, hypot, interp, loc, lookup2, poly_table, pt, save, smax, smin, sqrt, vmax, vmin  # noqa: E402

# ------------------------------------------------------------------ numbers (mm)
PILOT, PASS = 0.85, 1.15                                     # radii: hole for an M2 screw that cuts its own thread, clearance hole
HEX, HEX_HOLE, RND, RND_HOLE = 3.0, 3.1, 1.0, 1.05           # shell studs as in frame_upper.py
JOIN = 1.7                                                   # the bone runs this far into the shin head of frame_upper.py above z = -20: one solid, no crease
PLAY = 0.2                                                   # servo pocket: play on each side
# SCS0009 from figures/servo-drive/03: heights from the case bottom, lengths from the middle of the case
SV = dict(half_w=6.05, half_l=11.65, body=21.45, case=25.25, spline=28.45, shaft=5.7, ear=(16.8, 18.4), ear_l=16.25, ear_w=5.5, hole=14.25)
R_CRANK, ARM = 9.4, (25.6, 27.4)                             # crank radius; arm between these heights, close above the case
EYE_H, R_EYE, W_EYE, D_BALL, D_ROD = 24.1, 2.2, 2.6, 3.0, 1.6          # rod eye behind the arm: height of its middle, radius, width; ball; steel rod
MOUTH = 0.65                                                 # the ball cup ends this far beyond the ball centre: mouth 2.81 for the 3.0 ball
# ankle, F_ankle
XC = 0.78                                                    # middle plane of tongue and cross: middle of the hollow ankle column
TONGUE, ARM_X = 3.6, (4.0, 6.28)                            # half width of the tongue, cross arms, both from XC
TY = (-3.6, 4.0)                                             # depth of tongue and cross
Z_ROLL = -6.95                                               # roll axis below the pitch axis
D_PIN = 3.0
HUB_AF = 5.0                                                 # hexagon that carries disc, column and cross
LEVER = -1.9, 3.5                                            # the lever between the two balls, x in F_foot
LEVER_YZ = np.array([(8.95, 12), (8.95, 33.9), (10.0, 35.0), (12.4, 35.0), (13.8, 33.6), (13.8, 12)])
BORE = 2.35                                                  # depth of the two blind bores for the ball studs in the lever: more would leave under 0.8 mm between them
FOOT_A, FOOT_B = np.array([5.6, 10.6, 32.6]), np.array([-3.9, 11.3, 30.6])                # ball centres on the foot, F_foot


# ------------------------------------------------------------------ shapes
def basis(d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    a = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0, 0])
    a /= np.linalg.norm(a)
    return a, np.cross(d, a), d


def _axes(p, d):
    return [sum((v - float(p[i])) * float(q[i]) for i, v in enumerate((X, Y, Z))) for q in basis(d)]


def cyl(p, d, t0, t1, r, k=0.3):
    """Round bar with flat ends from p + t0 d to p + t1 d."""
    a, b, t = _axes(p, d)
    return allof(hypot(a, b) - r, t - t1, t0 - t, k=k) if k else vmax(hypot(a, b) - r, t - t1, t0 - t)


def hexa(p, d, t0, t1, af, turn=0.0):
    """Hexagonal bar; one pair of flats is horizontal for a level direction (turn = 30: vertical)."""
    a, b, t = _axes(p, d)
    q = vmax(*(abs(a * math.cos(w) + b * math.sin(w)) for w in np.radians([90 + turn, 30 + turn, 150 + turn]))) - af / 2
    return vmax(q, t - t1, t0 - t)


def slab(shape, lo, hi, u=Y, v=Z, w=X, r=0.35, h=0.08):
    """Plate: a shapely outline in (u, v) between w = lo and hi. r rounds the edges between face and rim."""
    e = None
    for g in getattr(shape, "geoms", [shape]):
        q = lookup2(u, v, poly_table([np.array(g.exterior.coords)[:-1]], h=h))
        for i in g.interiors:
            q = vmax(q, -lookup2(u, v, poly_table([np.array(i.coords)[:-1]], h=h)))
        e = q if e is None else vmin(e, q)
    return allof(e, w - hi, lo - w, k=1.17 * r) if r else vmax(e, w - hi, lo - w)


def soft(shape, r_out=0.8, r_in=0.8):
    """Round the convex and the concave corners of an outline."""
    return shape.buffer(-r_out).buffer(r_out + r_in, 24).buffer(-r_in, 24)


def blk(lo, hi, r=0.5):
    """Box between two corners."""
    return allof(*(v - float(b) for v, b in zip((X, Y, Z), hi)), *(float(a) - v for v, a in zip((X, Y, Z), lo)), k=1.17 * r) if r else \
        vmax(*(v - float(b) for v, b in zip((X, Y, Z), hi)), *(float(a) - v for v, a in zip((X, Y, Z), lo)))


def poly_rod(pts, r, k=0.6):
    """Bent round bar through points."""
    e = None
    for a, b in zip(pts[:-1], pts[1:]):
        q = kit.rod(a, b, r)
        e = q if e is None else smin(e, q, k)
    return e


def screw(p, d, length, head=(1.9, 1.3), core=0.8):
    """M2 screw: p = seat of the head, d = driving direction. Shank drawn with its core diameter."""
    return vmin(cyl(p, d, 0, length, core, 0), cyl(p, d, -head[1], 0, head[0], 0.3))


def move(e, F, G=F_leg):
    """Expression in frame F -> the same solid in the coordinates of frame G."""
    M = np.linalg.inv(F) @ G
    return at(e, tuple(X * float(m[0]) + Y * float(m[1]) + Z * float(m[2]) + float(m[3]) for m in M[:3]))


def conv(p, F, G):
    """Points of frame F in the coordinates of frame G."""
    return loc(G, pt(F, p))


# ------------------------------------------------------------------ the two servos
class Servo:
    """pos: middle of the case bottom in F_leg, tilt: the shaft points forward and up by -tilt degrees, side: crank to the outer (+1) or inner (-1) side."""
    def __init__(s, name, pos, tilt, side, ears, rest=0.0):
        s.rest = math.radians(rest)                          # the crank rests this much above (+) the level through the shaft
        a = math.radians(tilt)
        s.name, s.pos, s.tilt, s.side, s.ears = name, np.array(pos, float), tilt, side, ears
        s.M = np.eye(4)
        s.M[:3, 0], s.M[:3, 1], s.M[:3, 2], s.M[:3, 3] = [1, 0, 0], [0, math.sin(a), math.cos(a)], [0, math.cos(a), -math.sin(a)], s.pos
        s.F = F_leg @ s.M                                    # servo -> world

    def leg(s, e):
        """Servo expression -> F_leg expression."""
        return move(e, s.F)

    def p(s, q):
        """Servo points -> F_leg points."""
        return np.asarray(q, float) @ s.M[:3, :3].T + s.pos

    def body(s, grow=0.0, front=0.0):
        """Case, boss and ears. grow: play all round; front: extra height, the way of the servo out of its pocket."""
        g, c, up = grow, SV, front
        e = allof(abs(X) - c["half_w"] - g, abs(Y) - c["half_l"] - g, Z - c["body"] - g - up, -g - Z, k=0.4)
        b = slab(unary_union([Point(0, c["shaft"]).buffer(c["half_w"] - 0.02 + g, 48), Point(0, -0.5).buffer(2.9 + g, 32)]).convex_hull, 10, c["case"] + g + up, X, Y, Z, r=0.2)
        e = vmin(e, b)
        for k in s.ears:
            q = allof(abs(X) - c["ear_w"] - g, k * Y - c["ear_l"] - g, 11 - k * Y, Z - c["ear"][1] - g - up, c["ear"][0] - g - Z, k=0.4)
            e = vmin(e, q if grow else vmax(q, 1.0 - hypot(X, Y - k * c["hole"])))
        return e

    @property
    def ball(s):
        """Ball centre on the horn, F_leg."""
        return s.p([*s.tip, EYE_H])

    @property
    def tip(s):
        return s.side * R_CRANK * math.cos(s.rest), SV["shaft"] + R_CRANK * math.sin(s.rest)


UP = Servo("up", (1.15, -34.3, -35.2), -6.5, 1, (), -10.5)             # both ears cut off flush
LO = Servo("lo", (3.2, -34.5, -64.3), -18.8, -1, (-1,), -6.6)          # upper ear cut off flush, lower ear used
FEET = {"up": FOOT_A, "lo": FOOT_B}


def horn(s):
    """Metal horn: hub on the spline and one arm. Bore, ball stud and centre screw are drawn; the teeth are not."""
    c = SV["shaft"]
    e = cyl((0, c, 0), (0, 0, 1), ARM[0], 29.2, 3.5, 0.3)
    arm = slab(unary_union([Point(0, c).buffer(3.3, 32), Point(*s.tip).buffer(1.8, 32)]).convex_hull, *ARM, X, Y, Z, r=0.25)
    e = vmin(e, arm)
    e = vmax(e, -cyl((0, c, 0), (0, 0, 1), 0, SV["spline"] + 0.05, 2.0, 0), PASS - 0.05 - hypot(X, Y - c))
    b = (*s.tip, EYE_H)
    stud = vmin(sqrt((X - b[0]) ** 2 + (Y - b[1]) ** 2 + (Z - b[2]) ** 2) - D_BALL / 2, cyl(b, (0, 0, 1), 0, ARM[1] + 0.9 - EYE_H, 0.8, 0), cyl(b, (0, 0, 1), ARM[1] - EYE_H - 0.05, ARM[1] + 0.9 - EYE_H, 1.5, 0.2))
    return vmin(e, stud)


def rod_ends(s):
    """(ball on the horn, ball on the foot) in F_leg."""
    return s.ball, conv(FEET[s.name], F_foot, F_leg)


def pushrod(s):
    """Steel rod with a screwed POM ball cup at each end; the cup axis is the stud axis. The cup is open towards the stud: its mouth is 0.19 narrower than
    the ball, so it snaps on, and it leaves the stud free to tilt."""
    a, b = rod_ends(s)
    u = (b - a) / np.linalg.norm(b - a)
    L = float(np.linalg.norm(b - a))
    e = cyl(a, u, R_EYE - 0.5, L - R_EYE + 0.5, D_ROD / 2, 0)
    for p, d in ((a, s.M[:3, 2]), (b, (np.linalg.inv(F_leg) @ F_foot)[:3, 0] * (-1 if s.name == "up" else 1))):              # d: from the ball to its stud
        eye = cyl(p, d, -W_EYE / 2, MOUTH, R_EYE, 0.12)
        e = vmin(e, eye)
    neck = vmin(cyl(a, u, 1.9, 4.2, 1.15, 0.2), cyl(b, -u, 1.9, 4.2, 1.15, 0.2))
    for p in (a, b):
        e = vmax(e, D_BALL / 2 + 0.05 - sqrt(sum((v - float(p[i])) ** 2 for i, v in enumerate((X, Y, Z)))))
    return e


# ------------------------------------------------------------------ shin bone (F_leg)
@functools.lru_cache(1)
def room():
    """Negative where the frame may be: at least 0.35 behind every shell of the shin zone."""
    D = ZS.fields()["D"]
    rear = clip((-26 - Y) / 3, 0, 1)
    need = 1.95 + 0.45 * rear * clip((-33 - Z) / 2, 0, 1) + 0.75 * rear * clip((Z + 59) / 2, 0, 1) * clip((-40 - Z) / 2, 0, 1)
    return D + need


def side(hi, lo, z0=-46.0, z1=-55.0):
    """Value that runs from hi (upper servo) to lo (lower servo)."""
    z = np.linspace(-100, -10, 200)
    return interp(Z, z, np.interp(z, [z1, z0], [lo, hi]), 1.5)


def shin_bone():
    U, L = UP, LO
    # side plates: outline in (y, z), faces follow the two servos
    front_out = [(-1.8, -17.5), (-1.8, -24.2), (-6.4, -24.2), (-6.4, -21.2), (-13.6, -21.5), (-13.6, -29), (-12.6, -34), (-12.1, -42), (-14.8, -44.9), (-15.7, -50), (-15.8, -66), (-11.5, -73), (-11.0, -82)]
    front_in = [(-1.8, -17.5), (-1.8, -24.2), (-6.2, -24.7), (-9.5, -28), (-11.5, -42.2), (-17.6, -44.4), (-17.6, -51), (-19.0, -62), (-14.5, -72), (-11.0, -82)]
    back = [(-25, -82), (-29.6, -75), (-35.4, -63), (-39.5, -52), (-39.5, -44), (-35.9, -37), (-35.7, -30.5), (-25.5, -22.4), (-21.0, -20.9), (-16.4, -20.3), (-16, -17.5)]
    out = slab(soft(Polygon(front_out + back), 0.6, 1.5), -30, 30, r=0)
    inn = slab(soft(Polygon(front_in + back), 0.6, 1.5), -30, 30, r=0)
    e = allof(out, X - side(9.75, 11.2, -44.3, -46.0), side(7.45, 9.0) - X, k=0.8)
    e = vmin(e, allof(inn, X - side(-5.15, -3.2), side(-7.45, -5.5) - X, k=0.8))
    # rear bridge: behind the upper servo and above the lower one; its lower lip is the rear stop of the lower servo
    br = slab(soft(Polygon([(-31.5, -38.4), (-36.4, -38.8), (-39.5, -44), (-39.8, -53.2), (-35.5, -53.2), (-36.5, -52), (-20, -47.5), (-20, -44), (-31.0, -45)]), 0.5, 0.5), -7.0, 10.6)
    br = vmin(br, blk((3.4, -39.8, -55.2), (8.0, -35.5, -51.0), 0.5))
    e = smin(e, br, 0.8)
    # rear lips at the top of the upper servo
    lip = U.leg(vmin(blk((3.0, -1.0, -1.05), (7.4, 5.0, 1.0), 0.3), blk((-7.6, -1.0, -1.05), (-2.4, 5.0, 1.0), 0.3)))
    e = smin(e, lip, 0.5)
    # block below the lower servo: seat of the ear, then the stem down to the ankle
    seat = L.leg(blk((-7.6, -18.6, 3.0), (7.6, -11.85, 16.75), 0.6))
    e = smin(e, seat, 0.8)
    A = np.linalg.inv(F_leg) @ F_ankle
    rows = []
    for z, w, y, hw, hy in ((-95.0, None, None, TONGUE, 3.8), (-91.0, None, None, 3.7, 3.9), (-86.0, 3.7, -17.0, 4.4, 5.0), (-80.0, 3.2, -18.6, 6.6, 6.6), (-75.5, 2.95, -20.5, 8.0, 7.4), (-73.0, 2.95, -21.0, 8.1, 7.4)):
        if w is None:
            h = (z - A[2, 3]) / A[2, 2]
            c = A[:3, :3] @ np.array([XC, sum(TY) / 2, h]) + A[:3, 3]
            w, y = c[0], c[1]
        rows.append((z, w, y, hw, hy, 0.0, 6.0))
    stem = vmax(kit.loft(rows, smooth=1.0), Z + 73.5, -92.5 - Z)
    e = smin(e, stem, 0.8)
    y0, y1 = TY
    tongue = allof(abs(X - XC) - TONGUE, slab(unary_union([Point(0, 0).buffer(3.8, 48).intersection(rect(y0, -9, y1, 9)), rect(y0, 0, y1, 30)]), -30, 30, r=0), Z - 20.5, k=0.6)
    e = smin(e, move(tongue, F_ankle), 0.5)
    # bumpers that centre the narrow end of the white shell
    e = smin(e, allof(abs(X - 2) - 14, abs(Y + 18.0) - 1.6, abs(Z + 78.2) - 1.6, k=0.5), 0.6)
    e = smin(e, allof(abs(X - 3) - 1.8, abs(Y + 24) - 12, abs(Z + 78.4) - 1.6, Y + 20, k=0.5), 0.6)
    e = with_mounts(e, "shin_bone")
    e = smax(e, room(), 0.4)
    # flat seats of the yoke
    e = vmax(e, -vmin(blk((9.78, -20.9, -44.1), (14, -4, -37.7), 0), blk((-12, -20.9, -44.1), (-7.48, -4, -37.7), 0), blk((9.4, -13.8, -53.4), (14, -8, -38), 0)))
    # pockets, open to the front
    e = vmax(e, -U.leg(U.body(PLAY, 30)), -L.leg(L.body(PLAY, 30)))
    e = vmax(e, -L.leg(cyl((0, -SV["hole"], 16.8), (0, 0, -1), -1, 7.0, PILOT, 0)))                      # ear screw
    for p, d, n in CLAMP_SCREWS:
        e = vmax(e, -cyl(p, d, -3, 8, PILOT if n == "mid" else PASS, 0))
    e = vmax(e, -move(cyl((XC, 0, 0), (1, 0, 0), -9, 9, D_PIN / 2 + 0.05, 0), F_ankle))
    return vmax(e, Z + 20.0 - JOIN)


# seat of the head, driving direction. 'top': through the plate into the clamp, 'mid': through the clamp into the plate
CLAMP_SCREWS = [((9.75, -3.9, -22.0), (-1, 0, 0), "top"), ((-7.45, -3.9, -22.0), (1, 0, 0), "top"),
                *[((x, y, -40.6), (d, 0, 0), "mid") for x, d in ((11.95, -1), (-9.65, 1)) for y in (-14.0, -18.6)]]


def clamp_top():
    """Bar between the plates: its rear edge holds the boss of the upper servo, the thick front edge runs in front of the crank and takes the two screws."""
    e = smin(blk((-4.95, -10.42, -21.95), (7.25, -2.2, -20.3), 0.3), blk((-4.95, -5.6, -23.7), (7.25, -2.2, -20.3), 0.3), 0.4)
    e = smin(e, blk((-4.95, -10.42, -23.9), (-2.75, -6.5, -20.3), 0.3), 0.4)                                          # inner side: no crank here, deeper on the case
    e = vmax(e, -UP.leg(UP.body(0.05, 0)))
    return vmax(e, -vmin(*(cyl(p, d, 0, 6.6, PILOT, 0) for p, d, n in CLAMP_SCREWS if n == "top")))


def set_screws():
    """The four small screws of the concept on the front of the shin, here real M1.6 set screws: they go in from outside through a plain hole of the white
    shell into a thread behind it and end flush in the dimple: (point on the skin, normal, 'yoke' or 'collar') in F_leg."""
    L = []
    for t, z in ZS.SCREWS:
        q = np.array([float(t)]), np.array([float(z)])
        L.append((ZS.skin(*q)[0], ZS.normal(*q)[0], "yoke" if z > -80 else "collar"))
    return L


def clamp_mid():
    """Yoke in front of both servos: pad on the lower front edge of the upper case, pad on the boss of the lower one, two legs to the plates, two towers
    for the upper set screws of the white shell. The outer rod runs behind its bar."""
    bar = slab(soft(Polygon([(-9.7, -8.4), (-6.6, -5.3), (5.5, -5.3), (6.8, -5.2), (10.2, -5.2), (13.0, -8.9), (13.0, -13.2), (12.0, -14.2), (12.0, -20.6), (9.8, -20.6), (9.8, -12.0), (11.2, -11.6), (11.2, -9.0), (9.6, -7.1), (6.8, -7.1), (6.8, -14), (-4.85, -14), (-4.85, -10.3), (-7.5, -10.3), (-7.5, -20.6), (-9.7, -20.6)]), 0.4, 0.4), -43.8, -38.0, X, Y, Z, r=0.4)
    pad = LO.leg(vmin(blk((-1.0, 7.2, 25.3), (9.8, 11.5, 27.6), 0.3), blk((3.6, 8.9, 21.5), (6.05, 11.6, 26.5), 0.3)))             # on the upper outer corner of the lower servo: boss and case
    leg = blk((11.2, -13.6, -50.4), (13.0, -9.6, -39.0), 0.4)
    way = np.linalg.inv(LO.M[:3, :3]) @ UP.M[:3, 2]                                                                # the yoke leaves along the shaft of the upper servo: draft beside boss and lower horn
    solid = vmin(LO.body(0.08, 0), cyl((0, SV["shaft"], 0), (0, 0, 1), 25, 29.4, 3.65, 0))
    for t in (0.8, 1.6, 2.4, 3.2, 4.0, 4.8):
        pad = vmax(pad, -LO.leg(at(solid, tuple(v + float(t * w) for v, w in zip((X, Y, Z), way)))))
    e = smin(smin(bar, leg, 0.5), pad, 0.3)
    for (p, n, where), r in zip(set_screws(), (0, 7.5, 0, 6.5)):
        if where == "yoke":
            e = smin(e, cyl(p, -n, 5.0, r + 0.8, 1.9, 0.3), 0.6)
    e = smax(e, room(), 0.4)
    e = vmax(e, -UP.leg(UP.body(0.05, 0)), -LO.leg(LO.body(0.05, 0)))
    a, b = rod_ends(UP)
    u = (b - a) / np.linalg.norm(b - a)
    e = vmax(e, -cyl(a, u, -4, 60, D_ROD / 2 + 0.4, 0))
    for p, d, n in CLAMP_SCREWS:
        if n == "mid":
            e = vmax(e, -cyl(p, d, 0, 3, PASS, 0), -cyl(p, d, -5, 0, 2.0, 0))
    for p, n, where in set_screws():
        if where == "yoke":
            e = vmax(e, -cyl(p, -n, 0, 8.9, 0.68, 0))
    return e


# ------------------------------------------------------------------ ankle (F_ankle)
HUB_OUT, HUB_IN = (XC + ARM_X[0] + 0.05, 11.3), (XC - ARM_X[0] - 0.05, -10.5)              # inner and outer end of the two hubs
PIN_X = (-7.9, 8.7)


def ankle_cross():
    y0, y1 = TY
    u = X - XC
    e = allof(abs(u) - ARM_X[1], Y - y1, y0 - Y, Z - 4.4, Z_ROLL - 2.95 - Z, k=1.4)
    e = smin(e, allof(abs(u) - ARM_X[1], Y - 5.3, -4.7 - Y, Z - 4.4, -3.4 - Z, k=1.4), 0.4)               # deeper around the hubs
    e = vmax(e, -allof(abs(u) - ARM_X[0], -4.1 - Z, k=0.5))
    e = vmax(e, -hexa((XC, 0, 0), (1, 0, 0), -9, 9, HUB_AF + 0.1, 30))
    return vmax(e, -cyl((XC, 0, Z_ROLL), (0, 1, 0), -9, 9, D_PIN / 2 + 0.05, 0))


def hub(s):
    a, b = HUB_OUT if s > 0 else HUB_IN
    e = hexa((0, 0, 0), (s, 0, 0), abs(a), abs(b), HUB_AF, 30)
    end = PIN_X[1] if s > 0 else -PIN_X[0]
    e = vmax(e, -cyl((0, 0, 0), (s, 0, 0), 0, end + 0.05, D_PIN / 2 + 0.03, 0), PASS - hypot(Y, Z))
    return vmax(e, -cyl((0, 0, 0), (s, 0, 0), end + 1.2, 20, 1.95, 0))


def foot_riser():
    """F_foot. Two lugs inside the ankle column, foot flange, lever in front of the column with the two ball studs."""
    z0 = ZF.ANKLE_Z + Z_ROLL
    lug = unary_union([Point(XC, z0).buffer(3.1, 48), rect(XC - 3.1, 12.5, XC + 3.1, z0)])
    e = vmin(slab(lug, -5.8, -3.9, X, Z, Y), slab(lug, 4.35, 6.6, X, Z, Y))
    low = soft(Polygon([(-6.0, 11.6), (-6.0, 20.6), (8.3, 20.6), (8.6, 16.4), (14.2, 16.4), (14.2, 11.6)]), 0.5, 0.5)
    e = smin(e, allof(slab(low, -30, 30, r=0), abs(X - XC) - 3.1, k=0.6), 0.5)
    lever = soft(Polygon(LEVER_YZ), 0.5, 0.5)
    e = smin(e, allof(slab(lever, -30, 30, r=0), X - LEVER[1], LEVER[0] - X, k=0.6), 0.5)
    e = smin(e, slab(soft(FLANGE, 1.0, 1.0), 11.6, 14.6, X, Y, Z), 0.8)
    e = vmax(e, 11.6 - Z, -cyl((XC, 0, z0), (0, 1, 0), -9, 9, D_PIN / 2 + 0.06, 0))
    e = vmax(e, -cyl(FOOT_A, (-1, 0, 0), 0, FOOT_A[0] - LEVER[1] + BORE, PILOT, 0), -cyl(FOOT_B, (1, 0, 0), 0, LEVER[0] - FOOT_B[0] + BORE, PILOT, 0))
    for x, y in SOLE_SCREWS:
        e = vmax(e, -cyl((x, y, 11.5), (0, 0, 1), -1, 6.0 if y > 0 else 7.0, PILOT, 0))
    return e


SOLE_SCREWS = [(XC + 0.4, -3.6), (-3.7, 9.8), (5.0, 9.8)]    # x, y in F_foot: from below through outsole, welt and base into the riser
FLANGE = unary_union([rect(-3.0, -7.0, 5.4, 5), Polygon([(-6.2, 4), (-6.2, 10.8), (-3.6, 14.0), (4.9, 14.0), (7.4, 10.8), (7.4, 4)])])          # must pass the top opening of the shoe
Z_HEAD = {0: 4.2, 1: 4.6, 2: 4.6}                            # height of the seat of the heads inside the sole


def ball_stud(c, d):
    """Ball with an M2 stud that is screwed and glued into the lever, 0.1 short of the end of its bore."""
    n = (c[0] - LEVER[1] if d[0] < 0 else LEVER[0] - c[0]) + BORE - 0.1
    return vmin(sqrt(sum((v - float(c[i])) ** 2 for i, v in enumerate((X, Y, Z)))) - D_BALL / 2, cyl(c, d, 0, n, 0.8, 0), cyl(c, d, W_EYE / 2 + 0.02, W_EYE / 2 + 0.14, 1.2, 0))


def foot_base():
    """F_foot. Plate on the welt inside the dark inner shoe; carries all shells of the foot."""
    plan, top, low, off = ZF.sole()
    floor = top - ZF.V["white_low"] - ZF.GAP_WELT
    inside = ZF.core_skin() + ZF.D_SHOE + ZF.T_SHOE + 0.5
    inside = vmax(inside, *(at(inside, (X, Y, vmax(Z - q, 7.0))) for q in (1.5, 3.0, 4.5)))          # the plate goes in from below
    y = np.linspace(-26, 62, 300)
    roof = interp(Y, y, np.interp(y, [-26, 15.5, 19, 30, 62], [11.5, 11.5, 9.6, 7.2, 7.0]), 1.0)
    e = smax(smax(vmax(plan + 6.0, floor + 0.12 - Z), Z - roof, 0.5), inside, 0.5)
    # posts of the two small discs and of the black heel tab
    posts = vmin(blk((6.1, 0.4, 9), (8.6, 5.4, 17.4)), blk((-8.3, 0.2, 9), (-3.6, 5.2, 17.2)), blk((-0.8, -16.6, 9), (4.0, -11.6, 26.9)))
    e = smin(e, posts, 0.8)
    e = vmax(with_mounts(e, "foot_base", inside), floor + 0.12 - Z)
    # room of the riser and of its flange above the plate
    e = vmax(e, -slab(unary_union([FLANGE, rect(XC - 3.1, 8, XC + 3.1, 14.2)]).buffer(0.3), 11.55, 40, X, Y, Z, r=0))
    for x, y_ in SOLE_SCREWS:
        e = vmax(e, -cyl((x, y_, 0), (0, 0, 1), -2, 13, PASS, 0))
    return e


# ------------------------------------------------------------------ way of the moving drive (solids, WORLD mm)
BOX = 20.0, 10.0                                             # ankle pitch and roll the drive must reach either way, degrees
WAY = 0.45                                                   # the drive, grown by this, is cut out of bone and clamps. Its solids are drawn roughly; 0.3 mm stays


def _turn(p, d, a):
    """4x4 turn by a (rad) about the line through p with direction d, right-hand rule."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    K, M = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]), np.eye(4)
    M[:3, :3] += math.sin(a) * K + (1 - math.cos(a)) * K @ K
    M[:3, 3] = p - M[:3, :3] @ p
    return M


def ankle_pose(pitch=0.0, roll=0.0):
    """World movement of the ankle cross and of the foot. pitch: + toe up, roll: + sole outward, degrees (signs of motion/sim.py)."""
    C = _turn(pt(F_ankle, [0, 0, 0]).ravel(), F_ankle[:3, 0], -math.radians(pitch))
    return C, C @ _turn(pt(F_ankle, [XC, 0, Z_ROLL]).ravel(), F_ankle[:3, 1], math.radians(roll))


def crank_angle(s, q):
    """Turn of the horn (rad, about the shaft, 0 = straight pose) that puts the far end of its rod on the world point q: the solution next to the straight pose."""
    a, b = (pt(F_leg, p).ravel() for p in rod_ends(s))
    c, d = pt(s.F, [0, SV["shaft"], EYE_H]).ravel(), s.F[:3, 2]
    u, e = a - c, q - c
    A, B, k = 2 * e @ u, 2 * e @ np.cross(d, u), e @ e + u @ u - (b - a) @ (b - a)
    w, t = math.atan2(B, A), math.acos(k / math.hypot(A, B))
    return min(((w + g * t + math.pi) % (2 * math.pi) - math.pi for g in (1, -1)), key=abs)


def _bar(a, b, r, n=32):
    u, v, d = basis(b - a)
    return mf.Manifold.cylinder(float(np.linalg.norm(b - a)), r, r, n).transform(np.c_[u, np.cross(d, u), d, a])


def _capsule(a, b, r):
    k = mf.Manifold.sphere(r, 20)
    return mf.Manifold.batch_hull([k.translate(a.tolist()), k.translate(b.tolist())])


def drive_solids(s, q, stud, grow, horn=True):
    """Rough solids of one rod with its two cups, of the horn and its screw, all grown. q: world place of the ball on the foot, stud: direction from it to its stud."""
    H = _turn(pt(s.F, [0, SV["shaft"], 0]).ravel(), s.F[:3, 2], crank_angle(s, q)) @ s.F                                  # servo frame, turned with the horn
    at_ = lambda x, y, z: H[:3, :3] @ np.array([x, y, z], float) + H[:3, 3]
    (x, y), c, ax = s.tip, SV["shaft"], H[:3, 2]
    b = at_(x, y, EYE_H)
    u = (q - b) / np.linalg.norm(q - b)
    o = [_capsule(b, q, D_ROD / 2 + grow), _capsule(b + 1.5 * u, b + 6.7 * u, 1.4 + grow), _capsule(q - 1.5 * u, q - 6.7 * u, 1.4 + grow)]          # necks of the snap cups in snap_lower.py
    for p, d in ((b, ax), (q, stud)):                                                                                    # cups
        o.append(_bar(p - (W_EYE / 2 + 0.05 + grow) * d, p + (MOUTH + 0.1 + grow) * d, R_EYE + 0.05 + grow))
    if horn:
        arm = mf.CrossSection.batch_hull([mf.CrossSection.circle(3.3 + grow, 32).translate([0, c]), mf.CrossSection.circle(1.8 + grow, 24).translate([x, y])])
        o += [arm.extrude(ARM[1] - ARM[0] + 2 * grow).translate([0, 0, ARM[0] - grow]).transform(H[:3]), _bar(b, at_(x, y, ARM[1] + 0.9 + grow), 1.5 + grow),
              _bar(at_(0, c, ARM[0] - 0.05 - grow), at_(0, c, 29.2 + grow), 3.5 + grow), _bar(at_(0, c, 29), at_(0, c, 30.45 + grow), 1.85 + grow)]
    return mf.Manifold.batch_boolean(o, mf.OpType.Add)


STUD = {"up": -1.0, "lo": 1.0}                               # the ball of the upper rod stands on the outer side of the lever, its stud points inwards


@functools.lru_cache(2)
def drive_way(grow=WAY):
    """Room the two rods and horns need over the whole box of ankle angles (and 5 % more)."""
    out = []
    for p in np.linspace(-1.05, 1.05, 15) * BOX[0]:
        for r in np.linspace(-1.05, 1.05, 7) * BOX[1]:
            F = ankle_pose(p, r)[1]
            out += [drive_solids(s, F[:3, :3] @ pt(F_foot, FEET[s.name]).ravel() + F[:3, 3], STUD[s.name] * F[:3, :3] @ F_foot[:3, 0], grow) for s in (UP, LO)]
    return mf.Manifold.batch_boolean(out, mf.OpType.Add)


IN_THE_WAY = ("shin_bone", "servo_clamp_mid", "servo_clamp_top")      # assemble.py cuts drive_way() out of these
LOW, ASIDE, OVER = (3.7, 4.0, 4.3), 2.25, 3.9                # snapping on: ankle unit held this much lower, rods pushed sideways from this far; a cup passes a ball this far above it


@functools.lru_cache(1)
def cover_pockets():
    """{cover: solid to cut away}: room for rods and lever in the straight pose (0.3) and while the rods are snapped on and the unit is lifted (0.15).
    The room for the ankle movement is NOT in it: that belongs to the sliding armour."""
    o, up = {"ankle_core": [], "ankle_column": []}, np.array([0, 0, 1.0])
    for s in (UP, LO):
        q, d = pt(F_foot, FEET[s.name]).ravel(), STUD[s.name] * F_foot[:3, 0]
        for k in o.values():
            k.append(drive_solids(s, q, d, 0.3, False))
        for low, off in [(a, b) for a in LOW for b in np.linspace(0, ASIDE, 10)] + [(a, 0.0) for a in np.arange(0.5, LOW[0], 0.5)]:
            g = drive_solids(s, q - low * up - off * d, d, 0.15, False)
            o["ankle_core"].append(g)
            o["ankle_column"].append(g.translate((low * up).tolist()))
        for h, off in [(OVER + a, 0.0) for a in np.arange(0, 8, 0.4)] + [(OVER, b) for b in np.linspace(0, ASIDE, 10)] + [(a, ASIDE) for a in np.arange(0, OVER, 0.3)]:
            g = drive_solids(s, q - LOW[1] * up - off * d, d, 0.15, False)                                               # the unit arrives from below: over the ball, aside, down
            o["ankle_column"].append(g.translate(((LOW[1] + h) * up).tolist()))
    y, z = LEVER_YZ.T
    lever = mf.Manifold.batch_hull([mf.Manifold.sphere(0.3, 16).translate(pt(F_foot, [a, b, c]).ravel().tolist()) for a in LEVER for b, c in zip(y, z)])
    return {n: mf.Manifold.batch_boolean([*k, lever], mf.OpType.Add) for n, k in o.items()}


# ------------------------------------------------------------------ mounts: towers on the frame, studs on the shells
class Mount:
    """One plug joint, same rules as in frame_upper.py. root: point on the frame, d: direction to the shell, hit: distance from the root to the inner
    face of the host on the axis, end: where the tower stops, through: shells the stud passes, kind 'hex' (3.0 across flats) or 'round' (dia 2)."""
    def __init__(s, name, host, body, root, d, hit, end, kind="hex", through=(), depth=4.0, back=2.0, tower=True, F=F_foot, r=None, zone="foot"):
        s.name, s.host, s.body, s.root, s.d, s.hit, s.end = name, host, body, np.asarray(root, float), np.asarray(d, float) / np.linalg.norm(d), hit, end
        s.kind, s.through, s.depth, s.back, s.is_tower, s.F, s.zone = kind, tuple(through), depth, back, tower, F, zone
        s.r = r or (3.0 if kind == "hex" else 2.25)

    def tower_expr(s):
        return cyl(s.root, s.d, -s.back, s.end, s.r, 0.35)

    def socket(s):
        a, b = s.end - s.depth, s.end + 6
        return hexa(s.root, s.d, a, b, HEX_HOLE) if s.kind == "hex" else cyl(s.root, s.d, a, b, RND_HOLE, 0)

    def stud(s, embed=0.6):
        a, b = s.end - s.depth + 0.3, s.hit + embed
        return hexa(s.root, s.d, a, b, HEX) if s.kind == "hex" else cyl(s.root, s.d, a, b, RND, 0)

    def passage(s):
        return hexa(s.root, s.d, s.end - 1, s.hit + 0.5, HEX + 0.3) if s.kind == "hex" else cyl(s.root, s.d, s.end - 1, s.hit + 0.5, RND + 0.15, 0)

    def bounds(s, pad=4.0):
        q = np.array([s.root + s.d * t for t in (-s.back, s.end - s.depth, s.hit + 1)])
        return q.min(0) - pad, q.max(0) + pad


def mounts():
    return [
        Mount("toe", "toe_cap", "foot_base", (-1.5, 38.5, 5.5), (0, 0.707, 0.707), 12.75, 8.1, through=["foot_core"]),
        Mount("heel", "heel_shell", "foot_base", (0.6, -10, 11.0), (0, -1, 0), 13.15, 9.2, through=["foot_core"]),
        Mount("instep_in", "instep_plate", "foot_base", (-6.2, 18.9, 10.0), (0, 0.5, 0.866), 16.8, 10.1, through=["foot_core"]),
        Mount("instep_out", "instep_plate", "foot_base", (5.0, 18.9, 10.0), (0, 0.5, 0.866), 15.65, 8.4, through=["foot_core"]),
        Mount("strap", "foot_strap", "foot_base", (-1.0, 31.5, 6.0), (0, 0.2, 0.98), 12.75, 8.1, "round", through=["foot_core"]),
        Mount("disc_out", "foot_disc_out", "foot_base", (5.5, 2.8, 14.7), (1, 0, 0), 4.0, 3.6, "round", back=-0.7, depth=2.8),
        Mount("disc_in", "foot_disc_in", "foot_base", (-5.0, 2.55, 14.6), (-1, 0, 0), 5.35, 3.6, "round", through=["foot_core"], back=0, depth=3.5),
        Mount("tab", "heel_tab", "foot_base", (1.6, -11.8, 24.5), (0, -1, 0), 8.25, 5.2, "round", through=["foot_core"], back=0),
    ]


def with_mounts(e, body, limit=None):
    """Add the towers of a frame body and cut their sockets."""
    M = [m for m in mounts() if m.body == body]
    for m in M:
        if m.is_tower:
            e = smin(e, m.tower_expr(), 0.8)
    if limit is not None:
        e = smax(e, limit, 0.4)
    for m in M:
        e = vmax(e, -m.socket())
    return e


# ------------------------------------------------------------------ list of parts
INFO = {}


def parts(pitch=0.3):
    P = []

    def add(name, colour, zone, e, lo, hi, link, what, k=1.0, F=F_leg, **kw):
        p = Part(name, colour, zone, e, lo, hi, link=link, ref="", F=F, pitch=k, sigma=kw.pop("sigma", 0.6), min_mm3=kw.pop("min_mm3", 1.0))
        p.what = INFO[name] = what
        P.append(p)

    add("shin_bone", "black", "shin", shin_bone(), [-16, -43, -119], [19, 0, -19], "shin", "resin, one solid with shin_head of frame_upper.py", 0.8)
    for s, n in ((UP, "upper"), (LO, "lower")):
        c = SV["shaft"]
        body = vmin(s.body(), cyl((0, c, 0), (0, 0, 1), 20, SV["spline"], 1.97, 0))
        body = vmax(body, -cyl((0, c, 0), (0, 0, 1), 21, 40, 0.85, 0))
        add(f"ankle_servo_{n}", "black", "shin", body, [-8, -18, -1], [8, 13, 30], f"servo_ankle_{n}", "Feetech SCS0009, " + ("both ears cut off flush" if n == "upper" else "upper ear cut off flush, lower ear used"), 0.6, F=s.F)
        add(f"ankle_horn_{n}", "light", "shin", horn(s), [-12, 0, 21], [12, 12, 31], f"horn_ankle_{n}", f"metal horn 20T, arm {R_CRANK}, with ball stud 3 mm", 0.5, F=s.F, sigma=0.5)
        add(f"screw_horn_{n}", "light", "shin", screw((0, c, 29.22), (0, 0, -1), 5.5, (1.8, 1.2), 0.8), [-4, 1, 20], [4, 10, 33], f"horn_ankle_{n}", "M2 x 6, comes with the servo", 0.5, F=s.F, sigma=0.5)
        a, b = rod_ends(s)
        add(f"ankle_rod_{n}", "gunmetal", "shin", pushrod(s), np.minimum(a, b) - 4, np.maximum(a, b) + 4, f"rod_ankle_{n}", f"steel rod 1.6, both ends cut M1.6, POM ball cups 4.4 x 1.95 that snap on, {np.linalg.norm(a - b):.2f} between the balls; blackened", 0.4, sigma=0.4)
    add("servo_clamp_top", "black", "shin", clamp_top(), [-7, -13, -27], [9, 0, -18], "shin", "resin, 2 screws M2 x 6 from the sides, in front of the crank", 0.6)
    add("servo_clamp_mid", "black", "shin", clamp_mid(), [-12, -20, -56], [15, -2, -36], "shin", "resin, 4 screws M2 x 4 from the sides; carries the upper set screws of the white shell", 0.6)
    for i, (p, d, n) in enumerate(CLAMP_SCREWS):
        add(f"screw_clamp_{i + 1}", "light", "shin", screw(p, d, 6.0 if n == "top" else 4.2), np.array(p) - 9, np.array(p) + 9, "shin", "M2 x 6" if n == "top" else "M2 x 4", 0.5, sigma=0.5)
    add("screw_ear", "light", "shin", screw((0, -SV["hole"], SV["ear"][1]), (0, 0, -1), 7.0), [-4, -20, 8], [4, -9, 22], "shin", "M2 x 7 self-tapping through the ear into the bone", 0.5, F=LO.F, sigma=0.5)
    for i, (p, n, where) in enumerate(set_screws()):
        add(f"set_screw_{i + 1}", "white", "shin", vmax(cyl(p, -n, 0.8, 6.8 if where == "yoke" else 4.8, 0.65, 0), -hexa(p, -n, 0, 1.85, 0.7)), p - 9, p + 9, "shin", f"M1.6 x {6 if where == 'yoke' else 4} set screw, from outside through the shell into the {where}; sunk 0.8", 0.3, sigma=0.3)
        add(f"set_plug_{i + 1}", "white", "shin", cyl(p, -n, 0.25, 0.75, 0.835, 0), p - 4, p + 4, "shin", "white filler over the set screw, scraped out for service: leaves the faint dimple of the concept", 0.2, sigma=0.3, min_mm3=0.1)
    # ankle
    add("ankle_cross", "black", "foot", ankle_cross(), [-9, -6, -13], [10, 7, 7], "ankle", "resin; pitch axis 33.1, roll axis 26.1 above the floor", 0.6, F=F_ankle)
    for s, t in ((1, "out"), (-1, "in")):
        add(f"ankle_hub_{t}", "gunmetal", "foot", hub(s), [-13, -5, -5], [14, 5, 5], "ankle", "brass, hexagon 5.0: carries cross, column and disc", 0.4, F=F_ankle, sigma=0.4)
        end = PIN_X[1] if s > 0 else -PIN_X[0]
        add(f"screw_hub_{t}", "light", "foot", screw((s * (end + 1.22), 0, 0), (-s, 0, 0), 5.0, (1.85, 1.2)), [-14, -4, -4], [14, 4, 4], "ankle", "M2 x 5 into the pitch pin", 0.5, F=F_ankle, sigma=0.5)
    pin = cyl((0, 0, 0), (1, 0, 0), PIN_X[0], PIN_X[1], D_PIN / 2, 0.2)
    add("ankle_pin_pitch", "light", "foot", vmax(pin, -cyl((PIN_X[0], 0, 0), (1, 0, 0), -1, 5.5, PILOT, 0), -cyl((PIN_X[1], 0, 0), (-1, 0, 0), -1, 5.5, PILOT, 0)), [-11, -3, -3], [12, 3, 3], "ankle",
        f"steel 3 mm, {PIN_X[1] - PIN_X[0]:.1f} long, M2 tapped at both ends", 0.5, F=F_ankle, sigma=0.5)
    add("ankle_pin_roll", "light", "foot", cyl((XC, 0, Z_ROLL), (0, 1, 0), -5.65, 6.45, D_PIN / 2, 0.2), [-3, -8, -11], [5, 9, -3], "foot", "steel 3 mm, 12.1 long, pressed into the riser, held by the column", 0.5, F=F_ankle, sigma=0.5)
    # foot
    add("foot_riser", "black", "foot", foot_riser(), [-10, -10, 9], [11, 17, 35], "foot", "resin, 3 screws M2 from below", 0.7, F=F_foot)
    add("foot_base", "black", "foot", foot_base(), [-20, -26, 1], [18, 60, 36], "foot", "resin, carries the shells of the foot", 0.8, F=F_foot, min_mm3=20)
    add("ball_stud_up", "light", "foot", ball_stud(FOOT_A, (-1, 0, 0)), FOOT_A - 6, FOOT_A + 4, "foot", "steel ball 3 mm on an M2 stud, glued", 0.4, F=F_foot, sigma=0.4)
    add("ball_stud_lo", "light", "foot", ball_stud(FOOT_B, (1, 0, 0)), FOOT_B - 4, FOOT_B + 6, "foot", "steel ball 3 mm on an M2 stud, glued", 0.4, F=F_foot, sigma=0.4)
    for i, (x, y) in enumerate(SOLE_SCREWS):
        add(f"screw_sole_{i + 1}", "light", "foot", screw((x, y, Z_HEAD[i]), (0, 0, 1), 12.0), [x - 4, y - 4, 0], [x + 4, y + 4, 20], "foot", "M2 x 12 from below", 0.5, F=F_foot, sigma=0.5)
    return P


def studs(pitch=0.3):
    """What the shells need: ({host shell: [Part to join, ...]}, {shell: [Part to cut away, ...]}). Same form as frame_upper.studs()."""
    add, cut = {}, {}

    def A(d, shell, name, e, lo, hi, F=F_foot, zone="foot", k=0.6):
        d.setdefault(shell, []).append(Part(name, "black", zone, e, lo, hi, F=F, ref="", pitch=k, sigma=0.4, min_mm3=0.2))
    for m in mounts():
        A(add, m.host, f"stud_{m.name}", m.stud(), *m.bounds(), F=m.F)
        for t in m.through:
            A(cut, t, f"hole_{m.name}_{t}", m.passage(), *m.bounds(), F=m.F)
    # white shin shell: holes for the set screws in the four dimples; collar: threaded bosses for the lower two
    for i, (p, n, where) in enumerate(set_screws()):
        A(cut, "shin_shell", f"hole_set_{i + 1}", cyl(p, -n, -1, 3, 0.85, 0), p - 5, p + 5, F_leg, "shin")
        if where == "collar":
            A(add, "ankle_core", f"boss_set_{i + 1}", vmax(cyl(p, -n, 2.6, 5.3, 1.9, 0.3), 0.68 - hypot(*_axes(p, n)[:2])), p - 8, p + 8, F_leg, "shin")
            for t in ("ankle_core", "shin_lining"):
                A(cut, t, f"hole_set_{i + 1}_{t}", cyl(p, -n, 1, 7, 0.68 if t == "ankle_core" else 0.95, 0), p - 9, p + 9, F_leg, "shin")
    # ankle: the hexagon passes the column and ends blind in the discs; column cap for the rear plate
    for s, t in ((1, "out"), (-1, "in")):
        b = abs((HUB_OUT if s > 0 else HUB_IN)[1])
        e = hexa((0, 0, 0), (s, 0, 0), 3, b + 0.15, HUB_AF + 0.1, 30)
        for shell in ("ankle_column", f"ankle_disc_{t}"):
            A(cut, shell, f"hole_hub_{t}_{shell}", e, [-14, -5, -5], [14, 5, 5], F_ankle)
    for x in (-1.8, 2.0):
        A(add, "ankle_rear_plate", f"stud_rear_{x}", cyl((x, -7.3, 40), (0, 1, 0), 0, 2.2, 0.9, 0), [x - 3, -10, 37], [x + 3, -2, 43])
        A(cut, "ankle_column", f"hole_rear_{x}", cyl((x, -7.3, 40), (0, 1, 0), -1, 4.0, 0.95, 0), [x - 3, -12, 37], [x + 3, 0, 43])
    # sole: way of the three screws, their heads end inside
    for i, (x, y) in enumerate(SOLE_SCREWS):
        z = Z_HEAD[i]
        e = vmin(cyl((x, y, 0), (0, 0, 1), -2, 12, PASS, 0), cyl((x, y, 0), (0, 0, 1), -2, z + 0.05, 2.1, 0))
        for shell in ("sole_welt", "sole_outsole"):
            A(cut, shell, f"hole_sole_{i + 1}_{shell}", e, [x - 4, y - 4, -3], [x + 4, y + 4, 13])
    return add, cut


# small trim that is not worth a joint of its own: print it as one piece with its neighbour and paint it
MERGE = {"ankle_fork": "ankle_core", "ankle_fork_in": "ankle_core", "ankle_cup": "foot_core", "heel_liner": "ankle_cup"}
# held without a fastener: between which parts
HELD = {"shin_lining": "between shin_shell and ankle_core", "calf_strip": "behind the window of shin_shell; lower end in front of shin_lining and ankle_core, upper end 0.4 in front of the rear bridge of the bone",
        "foot_core": "by the snap studs of toe, heel, instep and strap that pass it, and between them and sole_welt", "sole_welt": "between foot_base and sole_outsole", "sole_outsole": "five split pegs into foot_base",
        "ankle_column": "by the two hubs", "ankle_core": "two bumps behind the closed dimples of shin_shell"}

# middle line of the servo cables (3.2 mm bundle), F_leg: lower servo -> inner side of the bone -> window of the interface
CABLE = [(-8.8, -26.0, -66.0), (-8.8, -26.0, -61.2), (-9.6, -25.6, -56.4), (-10.8, -24.8, -51.6), (-11.6, -24.8, -46.8), (-12.0, -24.8, -42.0), (-12.0, -23.6, -37.2), (-12.0, -18.8, -34.4), (-12.0, -14.0, -34.0),
         (-11.2, -9.2, -33.6), (-7.2, -4.4, -29.6), (-4.0, 0.2, -25.0), (0.0, 3.2, -20.0)]


def ghosts():
    """Not a part: the way of the servo cables."""
    e = poly_rod(CABLE, 1.6)
    q = np.array(CABLE, float)
    return [Part("ghost_cable_ankle", "gold", "shin", e, q.min(0) - 3, q.max(0) + 3, F=F_leg, ref="", link="cable")]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/frame-lower/out")
    q = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
    B = build(parts(q), q)
    save(B, out)
    print(check(B))
    for n, m in B.items():
        print(f"{n:22s} {m.link:18s} {m.tm().volume / 1000:7.2f} cm3  {INFO[n]}")

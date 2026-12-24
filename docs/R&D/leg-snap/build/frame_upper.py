"""Inner frame of the thigh and knee, straight leg: thigh bone, knee servo and link, two-axis knee block, head of the shin bone, mounts for the shells.

    "$VIPLA_PY" frame_upper.py [folder] [pitch]                 # build, save STL + manifest, check overlaps inside the frame
    from frame_upper import parts, mounts, studs, ghosts        # parts(pitch) -> list of Part (WORLD mm, left leg, mean concept stance)
The verification (clearances, assembly order, score, pictures) is frame_upper_check.py.

Everything is drawn in Fk, the knee frame of zone_knee.py: X along the knee axes (outer +), Y front, Z up, the knee disc centre at y = -8, z = 0.
The hip plate is drawn in F_HIP (X = axis of the concept hip disc, 0 = its outer face), the lower end of the shin bone in F_leg (interface.json).

Stack across the knee, half widths in mm (both sides alike):  centre web 4.7 | lug + gear sector 5.0-7.3 | side plate 7.6-9.8 | disc carrier 9.8-15.6.
Inner side only: link 10.9-12.4 in front of the carrier. Servo: horn face at x = -11.1, case bottom at x = +22."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from shapely.geometry import LineString, Point, Polygon, box as rect  # noqa: E402
from shapely.ops import unary_union  # noqa: E402
from kit import F_hip, F_knee, F_leg, Part, X, Y, Z, allof, at, build, check, hypot, lookup2, poly_table, pt, put, revolve, rod, save, smax, smin, sqrt, vmax, vmin, wbox  # noqa: E402

Fk = F_knee @ np.array([[1, 0, 0, 0], [0, 1, 0, 8.0], [0, 0, 1, 0], [0, 0, 0, 1.0]])
F_HIP = F_hip.copy()                                         # the hip cover as zone_thigh.py places it: 0.7 below cameras.json
F_HIP[:3, 3] += F_leg[:3, :3] @ np.array([0, 0, -0.7])

# ------------------------------------------------------------------ numbers (mm)
P_KNEE, N_TEETH, MOD, ALPHA = 12.0, 12, 1.0, 25.0            # distance of the two axes, teeth of the full circle, module, pressure angle
U, L = np.array([-8.0, P_KNEE / 2]), np.array([-8.0, -P_KNEE / 2])          # upper (thigh) and lower (shin) axis: y, z
D_PIN = 3.0                                                  # knee pins: steel, tapped M2 at both ends
WEB, LUG, SIDE, DISC_X = 4.7, (5.0, 7.3), (7.6, 9.8), 15.6
R_BOSS = 4.2
FLEX, EXTEND, AIR = 104.0, 6.0, 0.35                         # knee travel the frame is cut free for (deg, both axes together), and the gap it keeps (mm)
ARM, ARM_DEG = 10.0, 8.0                                     # lever of the link on the block: length, angle above 'front' in the straight pose
CRANK, CRANK_DEG = 6.0, 37.0                                 # M2 hole circle of the metal horn; crank angle above 'front'
PB = U + ARM * np.array([math.cos(math.radians(ARM_DEG)), math.sin(math.radians(ARM_DEG))])          # link pin on the block (y, z)
S = np.array([-4.5288, 44.0])                                # servo shaft (y, z)
PH = S + CRANK * np.array([math.cos(math.radians(CRANK_DEG)), math.sin(math.radians(CRANK_DEG))])    # link pin on the horn
X_B = 22.0                                                   # bottom of the servo case; the shaft points to -x
LINK, LINK_W = math.dist(PB, PH), 4.0                        # hole distance and width of the link
# STS3032 from figures/servo-drive (01, 02): heights from the case bottom, lengths from the shaft
SV = dict(short=5.71, long=17.29, half=6.0, case=27.5, boss=28.5, spline=31.9, ear=(20.5, 22.0), ear_l=(-10.21, 21.79), hole_l=(-8.21, 19.79), hole_w=3.6, horn_face=33.1)
X_HORN = X_B - SV["horn_face"]
HIP_PLATE = (-9.7, -6.7)                                     # hip plate along the hip axis; the horn of the hip servo ends at the first number
R_HIP_FREE = 18.5                                            # space for the hip servo to turn in, around the hip axis
PILOT, PASS = 0.85, 1.15                                     # radii: hole for an M2 screw that cuts its own thread, clearance hole
HEX, HEX_HOLE = 3.0, 3.1                                     # shell studs: across flats of the stud and of the socket
RND, RND_HOLE = 1.0, 1.05                                    # small round studs: radius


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


def hexa(p, d, t0, t1, af):
    """Hexagonal bar; one pair of flats is horizontal for a level direction."""
    a, b, t = _axes(p, d)
    q = vmax(*(abs(a * math.cos(w) + b * math.sin(w)) for w in (math.pi / 2, math.pi / 6, 5 * math.pi / 6))) - af / 2
    return vmax(q, t - t1, t0 - t)


def slab(shape, lo, hi, u=Y, v=Z, w=X, r=0.35, h=0.07):
    """Plate: a shapely outline in (u, v) between w = lo and hi. r rounds the edges between face and rim."""
    e = None
    for g in getattr(shape, "geoms", [shape]):
        q = lookup2(u, v, poly_table([np.array(g.exterior.coords)[:-1]], h=h))
        for i in g.interiors:
            q = vmax(q, -lookup2(u, v, poly_table([np.array(i.coords)[:-1]], h=h)))
        e = q if e is None else vmin(e, q)
    return allof(e, w - hi, lo - w, k=1.17 * r) if r else vmax(e, w - hi, lo - w)             # a blend of 0 would divide by zero


def soft(shape, r_out=0.8, r_in=0.8):
    """Round the convex and the concave corners of an outline."""
    return shape.buffer(-r_out).buffer(r_out + r_in, 24).buffer(-r_in, 24)


def disc2(c, r):
    return Point(*c).buffer(r, 48)


def hull2(*shapes):
    return unary_union(shapes).convex_hull


def gear(n=N_TEETH, m=MOD, alpha=ALPHA, thin=0.05):
    """Involute gear outline around (0, 0), one tooth centred on angle 0. thin: taken off each flank for play. Polygon in (y, z)."""
    a = math.radians(alpha)
    rp, rb, ra, rf = n * m / 2, n * m / 2 * math.cos(a), n * m / 2 + m, n * m / 2 - 1.25 * m
    inv = math.tan(a) - a
    half = math.pi / (2 * n) - thin / (rp * math.cos(a)) + inv                                     # half tooth angle on the base circle
    t = np.linspace(0, math.sqrt((ra / rb) ** 2 - 1), 24)
    r, f = rb * np.sqrt(1 + t * t), half - (t - np.arctan(t))
    keep = f > 0.02
    r, f = np.r_[rf, r[keep]], np.r_[half, f[keep]]
    pts = []
    for k in range(n):
        c = 2 * math.pi * k / n
        pts += [(q * math.cos(c - w), q * math.sin(c - w)) for q, w in zip(r, f)] + [(q * math.cos(c + w), q * math.sin(c + w)) for q, w in zip(r[::-1], f[::-1])]
    return Polygon(pts).buffer(0).intersection(disc2((0, 0), ra - 0.05)).union(disc2((0, 0), rf))


def sector(c, tooth, a0, a1):
    """Gear sector on the axis c (y, z): a tooth or a gap ('tooth' False) looks to the other axis; a0..a1 = degrees kept."""
    from shapely.affinity import rotate, translate
    down = 270.0 if c[1] > 0 else 90.0
    g = rotate(gear(), down + (0 if tooth else 180 / N_TEETH), origin=(0, 0))
    a = np.radians(np.linspace(a0, a1, 40))
    wedge = Polygon([(0, 0), *zip(12 * np.cos(a), 12 * np.sin(a))])
    return translate(unary_union([g.intersection(wedge), disc2((0, 0), R_BOSS)]).buffer(0), *c)


Y_TEETH = -13.05
PLATE, BAR, BAR_X = rect(-14.6, -5.6, -13.6, 9.6), rect(-16.15, 5.5, -14.8, 7.9), (-6.7, 4.9)      # y, z of knee_barrel_gap (its middle part) and knee_link_bar (zone_knee.py)


def swept(shape, c, a0, a1, grow=AIR):
    """Area (y, z) that a shape passes when it turns about the axis c from a0 to a1 degrees (from front towards up = +), with the gap."""
    from shapely.affinity import rotate
    return unary_union([rotate(shape, a, origin=tuple(c)) for a in np.arange(a0, a1 + 0.01, 1.0)]).buffer(grow)


def teeth(shape):
    """Gear sectors of a bone on both lugs. The last teeth mesh only in deep bending; they are cut flat at y = Y_TEETH, clear of the block's rear plate."""
    return both(slab(shape.intersection(rect(Y_TEETH, -20, 20, 20)), *LUG, r=0.15))


def both(e):
    """The same shape on both sides of x = 0."""
    return vmin(e, at(e, (-X, Y, Z)))


def hip(e):
    """Hip-frame expression in Fk coordinates."""
    M = np.linalg.inv(F_HIP) @ Fk
    return at(e, tuple(X * float(m[0]) + Y * float(m[1]) + Z * float(m[2]) + float(m[3]) for m in M[:3]))


def legz(e):
    """F_leg expression in Fk coordinates."""
    M = np.linalg.inv(F_leg) @ Fk
    return at(e, tuple(X * float(m[0]) + Y * float(m[1]) + Z * float(m[2]) + float(m[3]) for m in M[:3]))


def hip_pt(p):
    return (np.linalg.inv(Fk) @ F_HIP @ [*p, 1.0])[:3]


# ------------------------------------------------------------------ servo STS3032 (drawing dimensions)
def servo_body(grow=0.0, ears=True):
    """Case, ears and boss; the shaft lies on (y, z) = S and points to -x, the long end of the case points up."""
    h = X_B - X                                                                             # height above the case bottom
    v = Z - float(S[1])
    e = allof(abs(Y - float(S[0])) - SV["half"] - grow, v - SV["long"] - grow, -SV["short"] - grow - v, h - SV["case"] - grow, -grow - h, k=0.5)
    e = vmin(e, vmax(hypot(Y - float(S[0]), v) - 4.5 - grow, h - SV["boss"] - grow, 20 - h))
    if ears:
        q = [abs(Y - float(S[0])) - SV["half"] - grow, v - SV["ear_l"][1] - grow, SV["ear_l"][0] - grow - v, h - SV["ear"][1] - grow, SV["ear"][0] - grow - h]
        ear = allof(*q, k=0.6)
        if not grow:
            for y_, z_ in EAR_HOLES:
                ear = vmax(ear, 1.25 - hypot(Y - y_, Z - z_))
        e = vmin(e, ear)
    return e


EAR_HOLES = [(float(S[0]) + s * SV["hole_w"], float(S[1]) + z_) for s in (-1, 1) for z_ in SV["hole_l"]]


def horn():
    """Metal horn: disc 18 x 2, hub 7, eight M2 holes on a 12 mm circle, one of them under the link pin."""
    x = lambda h: X_B - h
    p = [(x(33.1), 1.2), (x(33.1), 9.0), (x(31.1), 9.0), (x(31.1), 3.5), (x(28.6), 3.5), (x(28.6), 2.55), (x(31.9), 2.55), (x(31.9), 1.2)]
    e = revolve_at(p, S)
    for k in range(8):
        a = math.radians(CRANK_DEG + 45 * k)
        e = vmax(e, 0.8 - hypot(Y - float(S[0] + 6 * math.cos(a)), Z - float(S[1] + 6 * math.sin(a))))
    return e


def revolve_at(profile, c, r=0.0):
    return at(revolve(profile, r), (X, Y - float(c[0]), Z - float(c[1])))


def screw(p, d, length, head=(2.0, 1.6), core=0.8):
    """M2 screw: p = seat of the head, d = driving direction. Shank drawn with its core diameter."""
    return vmin(cyl(p, d, 0, length, core, 0), cyl(p, d, -head[1], 0, head[0], 0.3))


# ------------------------------------------------------------------ mounts: towers on the frame, studs on the shells
class Mount:
    """One plug joint. root: point on the frame, d: direction to the shell, hit: distance from the root to the inner face of the host on the axis,
    end: where the tower stops (at least 0.3 before the first shell anywhere under its rim; both measured by frame_upper_check.py --rays),
    through: shells the stud passes, kind 'hex' (3.0 across flats) or 'round' (dia 2), trim: expression that cuts the tower, via: point on the
    frame from which an arm leads to the root. d is also the way the shell comes off: all studs of a shell are parallel."""
    def __init__(s, name, host, body, root, d, hit, end, kind="hex", through=(), depth=4.5, back=2.0, r=None, tower=True, trim=None, via=None):
        s.name, s.host, s.body, s.root, s.d, s.hit, s.end = name, host, body, np.asarray(root, float), np.asarray(d, float) / np.linalg.norm(d), hit, end
        s.kind, s.through, s.depth, s.back, s.is_tower, s.trim, s.via = kind, tuple(through), depth, back, tower, trim, via
        s.r = r or (3.1 if kind == "hex" else 2.35)                                         # leaves a wall of 1.2 or more around the socket

    def tower_expr(s):
        e = cyl(s.root, s.d, -s.back, s.end, s.r, 0.35)
        if s.via is not None:                                                              # arm from the frame to the root of the tower
            e = smin(e, rod(s.via, s.root, s.r), 0.8)
        return e if s.trim is None else smax(e, s.trim, 0.35)

    def socket(s):
        a, b = s.end - s.depth, s.end + 6
        return hexa(s.root, s.d, a, b, HEX_HOLE) if s.kind == "hex" else cyl(s.root, s.d, a, b, RND_HOLE, 0)

    def stud(s, embed=0.6):
        """Stud to be printed on the host shell."""
        a, b = s.end - s.depth + 0.3, s.hit + embed
        return hexa(s.root, s.d, a, b, HEX) if s.kind == "hex" else cyl(s.root, s.d, a, b, RND, 0)

    def passage(s):
        """Hole in the shells that the stud passes."""
        return hexa(s.root, s.d, s.end - 1, s.hit + 0.5, HEX + 0.3) if s.kind == "hex" else cyl(s.root, s.d, s.end - 1, s.hit + 0.5, RND + 0.15, 0)

    def bounds(s, pad=4.0):
        q = np.array([s.root + s.d * t for t in (-s.back, s.end - s.depth, s.hit + 1)])
        return q.min(0) - pad, q.max(0) + pad


SKIRT_IN = [(-9.5, 11.8), (-9, 13.0), (-8, 15.0), (-7, 16.3), (-6, 17.0), (-5, 17.4), (-4, 17.7), (-3, 17.8), (3, 17.8), (4, 17.7), (5, 17.4), (6, 17.0), (7, 16.3), (8, 15.0), (9, 13.0), (9.5, 11.8)]      # inside of the skirt, x + 0.98, y


# ways the thigh shells come off (found by frame_upper_check.py --ways): front carbon, rear carbon, outer shell, inner shell, black arch
D_CF, D_CR, D_OUT, D_IN, D_ARCH = (0.55, 0.83, 0.05), (-0.35, -0.93, -0.1), (0.93, 0.35, -0.05), (-0.83, -0.55, 0), (0, -0.77, -0.64)


def mounts():
    sx, sd = 6.0, -0.98                                                                     # cap and skirt are symmetric about x = -0.98
    hy = hip_pt([HIP_PLATE[0], 10.9, 0]), hip_pt([HIP_PLATE[0], -10.9, 0])
    hd = Fk[:3, :3].T @ F_HIP[:3, 0]
    inside = slab(Polygon([(u + sd, y - 0.7) for u, y in SKIRT_IN] + [(9.5 + sd, 0), (-9.5 + sd, 0)]), -9, 3, X, Y, Z, r=0)
    return [
        # thigh bone
        Mount("carbon_front_hi", "thigh_carbon_front", "thigh_bone", (-12.4, 8.2, 66), D_CF, 7.93, 4.6, back=0, via=(-4, 8, 66)),
        Mount("carbon_front_lo", "thigh_carbon_front", "thigh_bone", (-12.4, 8.6, 37), D_CF, 9.44, 5.3, back=0, via=(-4, 8.2, 37)),
        Mount("carbon_rear_hi", "thigh_carbon_rear", "thigh_bone", (-2, -16, 64), D_CR, 19.08, 17.0),
        Mount("carbon_rear_lo", "thigh_carbon_rear", "thigh_bone", (-2, -16, 54), D_CR, 18.53, 16.7),
        Mount("suit", "thigh_inner_black", "thigh_bone", (-3, -12, 77), (0, -1, 0), 22.37, 19.7, back=1.0),
        Mount("outer_rear_lo", "thigh_shell_outer", "thigh_bone", (5, -13.5, 30.3), D_OUT, 19.14, 17.6, back=1.0),
        Mount("outer_rear_hi", "thigh_shell_outer", "thigh_bone", (6, -21, 68.5), D_OUT, 24.05, 22.0, back=0, via=(1, -16.5, 68.5)),
        Mount("outer_front", "thigh_shell_outer", "thigh_bone", (2, 6, 68.5), D_OUT, 22.21, 17.9, back=1.0),
        Mount("inner_rear", "thigh_shell_inner", "thigh_bone", (-6, -12, 30.5), D_IN, 15.96, 14.6, back=0.5),
        Mount("inner_mid", "thigh_shell_inner", "thigh_bone", (-6, -4, 30.5), D_IN, 18.08, 16.2, back=0.5),
        Mount("gold", "thigh_gold", "thigh_bone", (-6, 5.55, 28), (-1, 0, 0), 15.4, 12.1, "round", back=0.5, trim=vmin(4.1 - Y, X + 13.0, -10.3 - X)),      # flat where the link passes
        Mount("gap", "thigh_gap", "thigh_bone", (-4, 7.6, 58), (-1, 0, 0), 15.78, 13.9, "round", back=0.5),
        Mount("strut", "hip_strut", "thigh_bone", (-4, 6.8, 73.2), (-1, 0, 0), 12.17, 11.0, "round", back=0.5),
        Mount("arch_in", "knee_arch", "thigh_bone", (-5.0, -12.5, 29.5), D_ARCH, 17.43, 15.4, back=1.0),
        Mount("arch_out", "knee_arch", "thigh_bone", (5.0, -12.5, 29.5), D_ARCH, 16.96, 14.2, back=1.0),
        Mount("tray", "knee_cap_slot", "thigh_bone", (-1.5, -5, 13.2), (0, 1, 0), 20.79, 19.3, "round", back=1.0),
        Mount("hip_f", "hip_disc", "thigh_bone", hy[0], hd, 5.6, 3.0, "round", ["hip_well"], depth=2.9, tower=False),
        Mount("hip_r", "hip_disc", "thigh_bone", hy[1], hd, 5.6, 3.0, "round", ["hip_well"], depth=2.9, tower=False),
        # knee block
        Mount("cap_out", "knee_cap", "knee_block", (sd + sx, 4, -4), (0, 1, 0), 16.3, 13.3, through=["knee_skirt", "knee_cap_seat"], back=1.0, trim=inside),
        Mount("cap_in", "knee_cap", "knee_block", (sd - sx, 4, -4), (0, 1, 0), 16.3, 13.3, through=["knee_skirt", "knee_cap_seat"], back=1.0, trim=inside),
        Mount("barrel", "knee_barrel", "knee_block", (-1, -12, 1.35), (0, -1, 0), 5.9, 1.2, through=["knee_barrel_gap"], depth=4.0, tower=False),
        Mount("bar", "knee_link_bar", "knee_block", (2.4, -11, 6.6), (0, -1, 0), 3.9, 1.1, "round", ["knee_barrel_gap"], depth=1.4, tower=False),
        Mount("drum_out", "knee_drum_out", "knee_block", (8.0, -10.5, 0), (0, -1, 0), 6.5, 4.3, "round", back=0.5, depth=2.2, trim=vmax(7.6 - X, vmin(X - 9.6, Y + 12.4))),
        Mount("hub_out", "knee_hub_out", "knee_block", (8.5, 2.3, -6.8), (1, 0, 0), 4.4, 4.0, "round", back=0.5),
        Mount("hub_in", "knee_hub_in", "knee_block", (-8.66, 4.2, -3.3), (-1, -0.3, -0.15), 4.9, 3.7, "round", back=0.5),
        # disc carriers
        Mount("drum_in", "knee_drum_in", "carrier_in", (-12.1, -9.7, 0), (0, -1, 0), 6.7, 3.5, "round", back=0.5, depth=3.3, trim=X + 10.1),
        Mount("disc_out", "knee_disc_out", "carrier_out", (9.8, -8.2, -0.55), (1, 0, 0), 6.3, 5.8, depth=4.5, tower=False),
        Mount("disc_in", "knee_disc_in", "carrier_in", (-9.8, -7.6, -0.35), (-1, 0, 0), 6.6, 5.8, depth=4.5, tower=False),
        # shin bone
        Mount("post", "knee_post_insert", "shin_head", (2.6, -14.9, -15.8), (0, -0.7507, 0.6607), 11.62, 10.0, through=["knee_post_frame"], back=2.0),
    ]


def with_mounts(e, body):
    """Add the towers of a frame body and cut their sockets."""
    M = [m for m in mounts() if m.body == body]
    for m in M:
        if m.is_tower:
            e = smin(e, m.tower_expr(), 1.2)
    for m in M:
        e = vmax(e, -m.socket())
    return e


# ------------------------------------------------------------------ the bodies
def thigh_bone():
    ys, zs = float(S[0]), float(S[1])
    # frame around the servo: the ears lie against its outer face (x = 0), window wide enough for the horn
    win = rect(ys - 9.5, zs - SV["short"] - 0.3, ys + 9.5, zs + SV["long"] + 0.3)
    ring = soft(rect(ys - 14, 28, ys + 14, 76.5), 3).difference(soft(win, 1.5, 0))
    e = slab(ring, -5.2, 0.0)
    rails = unary_union([rect(ys - 14, 30, ys - 10, 76), rect(ys + 10, 30, ys + 14, 76)])
    e = smin(e, slab(rails, -5.2, 4.0), 0.6)
    # neck: from the beam under the servo down to the two lugs; open in the middle for the cable
    side = soft(unary_union([hull2(disc2(U, R_BOSS), rect(-10.8, 8.5, -1.8, 12)), Polygon([(-10.8, 11), (-11.3, 17.5), (-15.5, 24), (-15.5, 33.2), (8.5, 33.2), (8.5, 28), (-1.8, 14)])]), 0.6, 2.0)
    neck = slab(side, -LUG[1], LUG[1], r=0.5)
    slot = unary_union([rect(-20, -6, 6, 10.9), disc2(U, 4.7), swept(PLATE, U, -FLEX / 2, EXTEND / 2)]).buffer(2).buffer(-2)
    neck = vmax(neck, -slab(slot, -LUG[0], LUG[0], r=0))                                                                          # slot for the centre web of the block and the way of its rear plate
    neck = vmax(neck, -slab(swept(BAR, U, -FLEX / 2, EXTEND / 2), *BAR_X, r=0))                                              # way of the block's link bar
    neck = smax(neck, -allof(abs(X) - 4.6, 18.6 - Z, Z - 28.0, k=0.8), 0.4)                                                        # hollow
    e = smin(e, neck, 0.6)
    e = vmin(e, teeth(sector(U, True, 195, 290)))
    # deck over the servo and the plate on the horn of the hip servo
    deck = Polygon([(-5.2, ys - 14), (6, ys - 14), (20.6, -11.5), (20.6, 8), (6, ys + 14), (-5.2, ys + 14)])
    e = smin(e, slab(soft(deck, 1.5), 72.5, 76.5, X, Y, Z, r=0.5), 0.8)
    rib = Polygon([(-5, 60), (3.9, 60), (4.5, 68.5), (14, 73), (14, 75), (-5, 75)])
    for y0 in (ys - 14, ys + 10.5):
        e = smin(e, slab(rib, y0, y0 + 3.5, X, Z, Y), 0.6)
    a, b = HIP_PLATE
    plate = unary_union([disc2((0, 0), 11.2), rect(-9.5, -26.0, 9.5, 0), hull2(disc2((10.9, 0), 3.1), disc2((-10.9, 0), 3.1))])
    e = smin(e, hip(slab(soft(plate, 0.6, 1.5), a, b)), 0.8)
    # nothing in the way of the hip servo: horn 18 + play, case
    e = vmax(e, -hip(vmax(X - a, hypot(Y, Z) - 9.6)), -hip(vmax(X + 14.8, hypot(Y, Z) - R_HIP_FREE)))
    for k in range(4):
        w = math.radians(45 + 90 * k)
        e = vmax(e, -hip(vmax(hypot(Y - 6 * math.cos(w), Z - 6 * math.sin(w)) - PASS, abs(X + 8.2) - 4)))
    e = vmax(e, -hip(vmax(hypot(Y, Z) - 2.6, abs(X + 8.2) - 4)))
    e = with_mounts(e, "thigh_bone")
    e = vmax(e, -both(cyl((0, *U), (1, 0, 0), 3, 9, D_PIN / 2 + 0.06, 0)))
    for y_, z_ in EAR_HOLES:
        e = vmax(e, -cyl((0.5, y_, z_), (-1, 0, 0), 0, 9, PILOT, 0))
    return vmax(e, -servo_body(0.2))


def knee_block():
    w = unary_union([hull2(disc2(U, R_BOSS - 0.4), disc2(L, R_BOSS - 0.4)), rect(-13.2, -3.4, 0, 4.2), rect(-12.2, -6, 5, 7), rect(-0.5, -9, 5, 9)])
    e = slab(soft(w, 0.6, 0.6), -WEB, WEB)
    lo = unary_union([hull2(disc2(U, R_BOSS - 0.4), disc2(L, R_BOSS - 0.4)), rect(-11.6, -6, -4.2, 6)])                                      # side plates
    e = smin(e, slab(soft(unary_union([lo, rect(-3, -9, 5, -0.4)]), 0.6, 0.6), *SIDE), 0.5)
    e = smin(e, slab(soft(unary_union([lo, rect(-3, -9, 5, 4), hull2(disc2(PB, 3.2), rect(-3, 0, 4, 4))]), 0.6, 0.6), -SIDE[1], -SIDE[0]), 0.5)
    e = smin(e, slab(soft(rect(-0.4, -9, 5, -0.4), 0.8), -SIDE[1], SIDE[1], r=0.5), 0.6)                                                    # front wall joins web and side plates
    e = smin(e, slab(soft(unary_union([rect(-0.4, -5, 5, 6), hull2(disc2(PB, 3.2), rect(-0.4, 3, 4.6, 6))]), 0.8), -10.7, -4.3, r=0.4), 0.6)                          # lever boss for the link
    e = with_mounts(e, "knee_block")
    e = vmax(e, vmin(abs(X) - SIDE[1], Y + 12.4, -4.2 - Y))                                                                              # flat seats for the carriers
    e = vmax(e, -vmax(WEB - abs(X), abs(X) - SIDE[0], -13.35 - Y, Y + 0.7))                                                              # clear slots for the lugs
    e = vmax(e, -vmax(-5.0 - X, X + 4.2, Y + 0.7, -4.5 - Y, 7.0 - Z))                                                                     # fin of 0.4 that the inner slot leaves on the lever boss
    e = vmax(e, vmin(X - 8.7, -11.55 - Y, abs(Z) - 2.7))                                                                                 # clear of the outer neck
    for c in (U, L):
        e = vmax(e, -cyl((0, *c), (1, 0, 0), -12, 12, D_PIN / 2 + 0.02, 0))
    return vmax(e, -cyl((0, *PB), (-1, 0, 0), 5.4, 14, 1.52, 0))


def carrier(side):
    """Round plate behind the disc: screwed to the ends of both knee pins, centres hub and disc, keeps pins and link in place."""
    col = hull2(disc2(U, 3.7), disc2(L, 3.7))
    if side > 0:
        col = col.intersection(rect(-20, -20, -4.75, 20))                                   # room for a tip of the black arch
    e = slab(col, SIDE[1] + 0.03, 13.8, r=0.2)
    c, rf, xf = ((-8.1, -0.27), 10.1, 12.9) if side > 0 else ((-7.8, -0.17), 10.05, 13.35)                # between the centres of hub and disc, which differ
    e = smin(e, slab(disc2(c, rf), xf, DISC_X, r=0.3), 0.6)
    e = at(e, (X * side, Y, Z))
    e = with_mounts(e, "carrier_out" if side > 0 else "carrier_in")
    e = vmax(e, SIDE[1] + 0.03 - X * side)
    for q in (U, L):
        p, d = np.array([side * SIDE[1], *q]), (side, 0, 0)
        e = vmax(e, -cyl(p, d, -1, 9, PASS, 0), -cyl(p, d, 3.0, 9, 2.15, 0))
    return e


def shin_head():
    out = soft(unary_union([hull2(disc2(L, R_BOSS), rect(-10.8, -13, -2.2, -8.5)), rect(-16, -20, -3, -14.5)]), 0.6, 1.2)
    lug = slab(out, *LUG, r=0.3)
    bridge = slab(soft(Polygon([(-16, -18.8), (-2.6, -18.8), (-2.6, -10.7), (-10.8, -10.7), (-16, -14.5)]), 1.0), -8.55, 8.55, r=0.5)
    e = smin(both(lug), bridge, 0.5)
    e = vmin(e, teeth(sector(L, False, 70, 150)))
    e = vmax(e, -vmax(abs(X) - LUG[0], hypot(Y - float(L[0]), Z - float(L[1])) - 4.7, -19 - Z))                                        # room for the centre web
    q = [allof(abs(X - c) - 1.15, abs(Y + 10.5) - 5.5, Z + 17.5, -20.0 - Z, k=0.35) for c in (8.6, -6.3)]                       # plates of the interface, F_leg
    e = smin(e, legz(vmin(*q)), 0.4)
    e = vmax(e, -slab(swept(PLATE, L, -EXTEND / 2, FLEX / 2), -LUG[0], LUG[0], r=0))                                                   # way of the block's rear plate
    e = with_mounts(e, "shin_head")
    dep = Y + 21.0 - (Z + 4.0) * 0.88                                                                                              # rear face of the concept's centre post
    e = vmax(e, (dep - 2.5) * -0.75 + 0.35)
    e = vmax(e, -both(cyl((0, *L), (1, 0, 0), 3, 9, D_PIN / 2 + 0.06, 0)))
    for s, y_, z_ in ((1, -11.0, -15.4), (-1, -14.0, -14.6)):
        e = vmax(e, -cyl((s * 9, y_, z_), (-s, 0, 0), 0, 5.6, PILOT, 0))
    return vmax(e, -legz(Z + 20.0))


# ------------------------------------------------------------------ list of parts
INFO = {}


def parts(pitch=0.3):
    P = []

    def add(name, colour, zone, e, lo, hi, link, what, k=1.0, **kw):
        p = Part(name, colour, zone, e, lo, hi, link=link, ref="", F=Fk, pitch=k, sigma=kw.pop("sigma", 0.6), min_mm3=kw.pop("min_mm3", 1.0))
        p.what = INFO[name] = what
        P.append(p)

    add("thigh_bone", "black", "thigh", thigh_bone(), [-25, -38, -4], [31, 24, 114], "thigh", "resin, one piece", 0.8)
    add("knee_block", "black", "knee", knee_block(), [-15, -20, -13], [15, 20, 15], "block", "resin, one piece", 0.7)
    add("carrier_out", "gunmetal", "knee", carrier(1), [9, -21, -14], [17, 5, 13], "block", "resin; holds pins, hub and disc", 0.7)
    add("carrier_in", "gunmetal", "knee", carrier(-1), [-17, -21, -14], [-9, 5, 13], "block", "resin; holds pins, hub, disc and rear sleeve", 0.7)
    add("shin_head", "black", "shin", shin_head(), [-11, -28, -23], [13, 1, 3], "shin", "resin, one solid with the shin bone of frame-lower (interface.json)", 0.7)
    add("knee_servo", "black", "thigh", vmax(vmin(servo_body(), cyl((X_B - 28, *S), (-1, 0, 0), 0, SV["spline"] - 28.05, 2.45, 0)), -cyl((X_B - 26, *S), (-1, 0, 0), 0, 9, 1.15, 0)), [-12, -13, 31], [24, 6, 68], "servo_knee", "Feetech STS3032, uncut, ears used", 0.7)
    add("knee_horn", "light", "thigh", horn(), [-13, -15, 33], [-5, 7, 55], "horn_knee", "metal horn 18 x 2 of the servo", 0.5)
    lx = (X_HORN - 0.15 - 1.5, X_HORN - 0.15)                                             # link at the horn end; the block end lies 0.4 further out of the leg
    xb = -12.4, -10.9
    ty, tz = ((PH - PB) / LINK).tolist()                                                  # the link leans a little: along = way from the block to the horn
    along = (Y - float(PB[0])) * ty + (Z - float(PB[1])) * tz
    across = (Y - float(PB[0])) * tz - (Z - float(PB[1])) * ty
    xx = X - ((xb[0] + xb[1]) / 2 + ((lx[0] + lx[1]) - (xb[0] + xb[1])) / 2 * along * (1 / LINK))          # middle plane of the link
    bar = vmin(hypot(Y - float(PB[0]), Z - float(PB[1])) - 3.0, hypot(Y - float(PH[0]), Z - float(PH[1])) - 3.0, vmax(abs(across) - LINK_W / 2, along - LINK, -along))
    bar = vmax(bar, 1.56 - hypot(Y - float(PB[0]), Z - float(PB[1])), 1.56 - hypot(Y - float(PH[0]), Z - float(PH[1])))
    add("knee_link", "black", "thigh", vmax(bar, abs(xx) - 0.75), [-15, -4, 4], [-9, 5, 53], "rod_knee", f"brass or steel strip 1.5 thick, holes 3.1, {LINK:.2f} apart; blackened", 0.5)
    # metal pins and screws
    for n, c in (("upper", U), ("lower", L)):
        pin = cyl((0, *c), (1, 0, 0), -9.75, 9.75, D_PIN / 2, 0.2)
        add(f"knee_pin_{n}", "light", "knee", vmax(pin, -both(cyl((9.9, *c), (-1, 0, 0), 0, 5.2, PILOT, 0))), [-11, c[0] - 3, c[1] - 3], [11, c[0] + 3, c[1] + 3], "block", "steel 3 mm, 19.5 long, M2 tapped 5 deep at both ends", 0.5)
        for s, t in ((1, "out"), (-1, "in")):
            add(f"screw_carrier_{n}_{t}", "light", "knee", screw((s * 12.8, *c), (-s, 0, 0), 7.0), [min(s * 5, s * 15), c[0] - 3, c[1] - 3], [max(s * 5, s * 15), c[0] + 3, c[1] + 3], "block", "M2 x 7 pan head", 0.5)
    add("link_dowel", "light", "knee", cyl((0, *PB), (-1, 0, 0), 5.5, 12.55, 1.5, 0.2), [-14, PB[0] - 3, PB[1] - 3], [-4, PB[0] + 3, PB[1] + 3], "block", "steel dowel 3 x 7, pressed into the block", 0.5)
    add("link_sleeve", "light", "thigh", vmax(cyl((X_HORN, *PH), (-1, 0, 0), 0.02, 1.8, 1.5, 0), PASS - 0.1 - hypot(Y - float(PH[0]), Z - float(PH[1]))), [-15, PH[0] - 3, PH[1] - 3], [-9, PH[0] + 3, PH[1] + 3],
        "horn_knee", "brass sleeve 3 / 2.1, 1.8 long: the link turns on it", 0.4)
    add("screw_link", "light", "thigh", screw((X_HORN - 1.85, *PH), (1, 0, 0), 3.8, core=0.75), [-17, PH[0] - 3, PH[1] - 3], [-7, PH[0] + 3, PH[1] + 3], "horn_knee", "M2 x 4 into the horn", 0.4)
    add("screw_horn", "light", "thigh", screw((X_HORN + 1.2 - 0.02 - 1.2, *S), (1, 0, 0), 5.0, (2.1, 1.5), 1.1), [-15, S[0] - 3, S[1] - 3], [-4, S[0] + 3, S[1] + 3], "horn_knee", "M2.3 x 5, comes with the servo", 0.4)
    for i, (y_, z_) in enumerate(EAR_HOLES):
        add(f"screw_ear_{i + 1}", "light", "thigh", screw((1.55, y_, z_), (-1, 0, 0), 6.0), [-6, y_ - 3, z_ - 3], [5, y_ + 3, z_ + 3], "thigh", "M2 x 6 self-tapping into the thigh bone", 0.5)
    for k in range(4):
        w = math.radians(45 + 90 * k)
        a, d = hip_pt([HIP_PLATE[1] + 0.02, 6 * math.cos(w), 6 * math.sin(w)]), Fk[:3, :3].T @ -F_HIP[:3, 0]
        add(f"screw_hip_{k + 1}", "light", "thigh", screw(a, d, 5.0), a - 6, a + 6, "thigh", "M2 x 5 into the horn of the hip servo", 0.5)
    for s, t, y_, z_ in ((1, "out", -11.0, -15.4), (-1, "in", -14.0, -14.6)):
        a = np.array([s * 10.38, y_, z_])
        add(f"screw_cup_{t}", "black", "shin", screw(a, (-s, 0, 0), 6.0, (1.9, 1.2)), a - 8, a + 8, "shin", "M2 x 6, low black head on the floor of the cup well", 0.5)
    return P


def studs(pitch=0.3):
    """Studs and holes the shells need: ({host shell: [stud Part, ...]}, {shell: [hole Part, ...]}), to be joined to / cut from the shell meshes."""
    add, cut = {}, {}
    for m in mounts():
        lo, hi = m.bounds()
        add.setdefault(m.host, []).append(Part(f"stud_{m.name}", "black", "thigh", m.stud(), lo, hi, F=Fk, ref="", pitch=0.6, sigma=0.5))
        for t in m.through:
            cut.setdefault(t, []).append(Part(f"hole_{m.name}_{t}", "black", "thigh", m.passage(), lo, hi, F=Fk, ref="", pitch=0.6, sigma=0.5))
    for s, t, y_, z_ in ((1, "out", -11.0, -15.4), (-1, "inn", -14.0, -14.6)):
        a = np.array([s * 9.0, y_, z_])
        cut.setdefault(f"cup_liner_{t}", []).append(Part(f"hole_cup_{t}", "black", "shin", cyl(a, (s, 0, 0), -0.5, 2.0, PASS, 0), a - 5, a + 5, F=Fk, ref="", pitch=0.6, sigma=0.5))
    return add, cut


def ghosts():
    """Not parts of this file: the hip servo (pelvis) as assumed here, and the way of the cable."""
    a = HIP_PLATE[0]                                                                       # outer face of its horn
    h = a - X                                                                               # depth behind the horn face
    case = allof(abs(Z) - 6.0, Y - 5.71, -17.29 - Y, 5.6 - h, h - 33.1, k=0.5)
    hs = vmin(case, vmax(hypot(Y, Z) - 9.0, h - 2.0, -h), vmax(hypot(Y, Z) - 3.5, h - 6, -h))
    way = np.array(CABLE)
    c = None
    for p, q in zip(way[:-1], way[1:]):
        d = q - p
        n = np.linalg.norm(d)
        s = cyl(p, d, 0, n, 1.6, 0)
        c = s if c is None else smin(c, s, 0.8)
    return [Part("ghost_hip_servo", "gunmetal", "thigh", hip(hs), [-20, -24, 86], [28, 12, 112], F=Fk, ref="", link="servo_hip"),
            Part("ghost_cable", "gold", "thigh", c, way.min(0) - 3, way.max(0) + 3, F=Fk, ref="", link="cable")]


# middle line of the cable (three wires, 3.2 mm bundle), Fk: hip -> down in front of the servo frame -> past the tray tower -> between the cap towers of the block -> shin
CABLE = [(1.5, 6, 82), (1.5, 12, 78), (1.5, 12.2, 34), (3.2, 9.5, 20), (3.2, 8.5, 12), (-1.0, 8.5, 0), (-1.0, 8.0, -8), (0, 4.0, -15), (0.5, 2.5, -21)]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/frame-upper/out")
    q = float(sys.argv[2]) if len(sys.argv) > 2 else 0.3
    B = build(parts(q), q)
    save(B, out)
    print(check(B))
    print(f"link {LINK:.3f} mm, horn face x {X_HORN:.2f}, servo shaft y {S[0]:.2f} z {S[1]:.2f}")
    for n, m in B.items():
        print(f"{n:24s} {m.link:11s} {m.tm().volume / 1000:7.2f} cm3  {INFO[n]}")

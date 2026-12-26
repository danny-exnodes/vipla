"""Pelvis frame, hip yokes, hip flanges and drives. The shapes of the hip plate, lock ring and hip disc are here too, but ../../leg-snap/build/snap_hip.py puts them into the leg; build() reads the finished thigh parts from there. No screws, no glue. Writes ../out-frame.

    source env/activate.sh; "$VIPLA_PY" "docs/R&D/hip-pelvis/build/frame_pelvis.py"
World mm, left leg (x < 0); right = mirror x -> -x. Plain boolean solids (manifold3d). Layout from ../drive.json.
Local hip frame L: X = pitch axis outward (0 = outer face of hip_disc), F = front, U = up.
Bodies: pelvis -> (roll) yoke -> (pitch) flange = END OF THE HIP MODULE; thigh = first body of the leg module."""
import json, math, pathlib, sys
import manifold3d as mf, numpy as np, trimesh
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; STL = ROOT.parent / "leg-snap/build/out/stl"; OUT = ROOT / "out-frame"      # STL = the finished leg
D = json.load(open(ROOT / "drive.json")); K = json.load(open(STL.parent / "kinematics.json"))
P0 = np.array(K["joints"]["hip_pitch"]["point"], float); U = np.array(K["joints"]["hip_pitch"]["axis"], float); U /= np.linalg.norm(U)
PR = np.array([-32., 0, 262.]); MIR = np.diag([-1., 1, 1, 1])
RANGE = dict(pitch=(-10, 45), roll=(-5, 20))

# ---------------------------------------------------------------- helpers
def frame(o, x, z):
    x = np.asarray(x, float); x = x / np.linalg.norm(x); z = np.asarray(z, float); z = z - x * (z @ x); z /= np.linalg.norm(z)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, o; return M
def T(m, M): return m.transform(np.asarray(M)[:3])
def box(lo, hi): return mf.Manifold.cube(tuple(np.subtract(hi, lo))).translate(tuple(lo))
def add(*m): return mf.Manifold.batch_boolean(list(m), mf.OpType.Add)
def hull(*m): return mf.Manifold.batch_hull(list(m))
L = frame(P0, U, [0, 0, 1]); L[:3, 1] *= -1                                   # X outward, F front, U up
Li = np.linalg.inv(L)
def lcyl(f, u, r, x0, x1, n=48): return mf.Manifold.cylinder(x1 - x0, r, r, n).rotate((0, 90, 0)).translate((x0, f, u))     # along local X
def ycyl(x, z, r, y0, y1, n=48): return mf.Manifold.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((x, y0, z))    # along world y
def rot(p, d, deg):
    a = math.radians(deg); d = np.asarray(d, float); k = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]); M = np.eye(4)
    M[:3, :3] += math.sin(a) * k + (1 - math.cos(a)) * k @ k; M[:3, 3] = p - M[:3, :3] @ p; return M
def Mp(deg): return rot(P0, U, -deg)                                            # + forward
def Mr(deg): return rot(PR, np.array([0, 1., 0]), deg)                          # + outward
def man(m):
    v, f = np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)
    r = mf.Manifold(mf.Mesh(v, f)); return r if r.volume() > 0 else mf.Manifold(mf.Mesh(v, f[:, ::-1].copy()))
def old(n): return man(trimesh.load(STL / f"{n}.stl"))
def tm(m): q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)

# ---------------------------------------------------------------- drives: planar four-bars
def solve(S, r, a, R, b, th):
    """Crank angle for output angle b+th (deg); S = servo shaft seen from the driven axis. Returns crank angle."""
    S = np.asarray(S, float); c = lambda q, t: q * np.array([math.cos(math.radians(t)), math.sin(math.radians(t))])
    LL = np.linalg.norm(S + c(r, a) - c(R, b)); e = c(R, b + th) - S; n = np.linalg.norm(e); k = math.degrees(math.acos((n * n + r * r - LL * LL) / (2 * r * n)))
    phi = math.degrees(math.atan2(e[1], e[0])); w = lambda t: (t + 180) % 360 - 180
    return a + min((w(phi + k - a), w(phi - k - a)), key=lambda t: abs(t - PREF[0] * th))
PREF = [1.5]
SP, SR = (-14., -8.), (15., 12.5)
ACCESS = 26                                                                   # roll at which the arm pin meets its access hole in the rear plate (by hand only; drive limit 20)
def p_pins(p):                                                                  # crank pin and arm pin (F, U) in the yoke at pitch p
    a = math.radians(solve(SP, 6, 270., 8.5, 270., p)); b = math.radians(270 + p)
    return (SP[0] + 6 * math.cos(a), SP[1] + 6 * math.sin(a)), (8.5 * math.cos(b), 8.5 * math.sin(b))
def r_pins(r):                                                                  # (x, z) in the pelvis at roll r
    a = math.radians(solve(SR, 6, -50., 9., -30., -r)); b = math.radians(-30 - r)
    return (PR[0] + SR[0] + 6 * math.cos(a), PR[2] + SR[1] + 6 * math.sin(a)), (PR[0] + 9 * math.cos(b), PR[2] + 9 * math.sin(b))
def p_link(p, pins=False):
    A, B = p_pins(p); l = hull(lcyl(*A, 2.2, -12.4, -10), lcyl(*B, 2.2, -12.4, -10)) - lcyl(*A, .8, -13, -9) - lcyl(*B, 1.0, -13, -9); return T(l, L)
def p_crankpin(p): return T(lcyl(*p_pins(p)[0], .8, -16.9, -10.0), L)
def r_link(r):
    A, B = r_pins(r); return hull(ycyl(*A, 2.2, -18.2, -15.8), ycyl(*B, 2.2, -18.2, -15.8)) - ycyl(*A, .8, -19, -15) - ycyl(*B, 1.0, -19, -15)
def r_crankpin(r): return ycyl(*r_pins(r)[0], .8, -18.3, -11.)

# ---------------------------------------------------------------- bought parts
def servo(o, shaft, long):
    """STS3032: origin = centre of the outer horn face, local X = shaft, Z = long end."""
    b = lambda lo, hi: box(lo, hi); c = lambda r, x0, x1: lcyl(0, 0, r, x0, x1)
    m = add(b((-33.1, -6, -5.71), (-5.6, 6, 17.29)), b((-12.6, -6, -10.21), (-11.1, 6, 21.79)), c(4.5, -6, -4.5), c(3.6, -5, -1.9))
    return T(m, frame(o, shaft, long)), T(c(9, -2, 0), frame(o, shaft, long))
def cable(o, shaft, long): return T(box((-36.1, -4, -3), (-33.1, 4, 6)), frame(o, shaft, long))
W = lambda *q: (L @ [*q, 1])[:3]
A_P = (W(-12.7, *SP), U, L[:3, 2]); A_R = (np.array([-17., -15.5, 274.5]), [0, -1, 0], [-1, 0, 0]); A_W = (np.array([0, 7.58, 289.5]), [0, 0, 1], [0, 1, 0])
def bearing(m0, along_x=True): return m0

# ---------------------------------------------------------------- yoke (moves with roll)
def yoke():
    t = add(lcyl(0, 0, 6, -32, -13.2), box((-32, -7.9, -3), (-15.1, -1, 5.8)))
    tray = add(box((-45.0, -7.9, -15), (-18.4, -6.9, 10.6)), box((-45.0, -20, 9.4), (-18.4, -6.9, 10.6)), box((-45.0, -20, -15), (-18.4, -6.9, -13.8)))
    for s, a in ((1, 9.4), (-1, -13.8)):                                         # rails for the sliding rear cover
        q = lambda u0, u1, f0, f1: box((-45.0, f0, min(a + s * u0, a + s * u1)), (-18.4, f1, max(a + s * u0, a + s * u1)))
        tray += add(q(1.2, 2.4, -22.9, -18.5), q(0, 2.4, -22.9, -21.7))
    tray -= box((-25.4, -30, -30), (-23.7, -7.9, 30))                            # ears of the servo: slots, open to the rear
    # keeper: a lip in front of the horn rim, so that the horn cannot leave the spline
    keep = add(box((-18.4, -18, 1.4), (-11.2, -11, 10.6)), box((-12.4, -18, -.6), (-11.2, -11, 1.5)))
    loc = add(t, tray, keep)
    lug = ycyl(PR[0], PR[2], 6, -15.5, 6.5)
    web = hull(T(lcyl(0, 0, 5, -28, -18), L), ycyl(PR[0], PR[2], 5, -2.5, 5.5)) - box((-60, 6.4, 250.5), (0, 30, 290))
    B = r_pins(0)[1]; arm = hull(ycyl(PR[0], PR[2], 2.75, -15.5, -12.5), ycyl(*B, 2.75, -15.5, -12.5))
    m = add(T(loc, L), lug, web, arm)
    m -= T(add(lcyl(0, 0, 4.5, -33, -13.9), lcyl(0, 0, 3.6, -14, -12)), L)
    m -= add(ycyl(PR[0], PR[2], 4.5, -14.8, 8), ycyl(PR[0], PR[2], 3.6, -17, -14))
    m -= ycyl(*B, 1.0, -16, -12.8)
    m -= T(add(box((-46, -20.02, -13.75), (-18.2, -7.95, 9.35)), lcyl(*SP, 9.35, -15.05, -12.38), lcyl(*SP, 5, -20, -12.4), box((-25.4, -30, -18.4), (-23.7, -7.9, 13.95))), L)
    n = T(box((-43.7, -21.7, 10.4), (-42.1, -20, 11.05)), L)                       # notch for the catch
    return m - n
def pitch_cover():
    c = add(box((-45.0, -21.55, -14.85), (-18.6, -20.1, 10.45)), box((-43.55, -21.5, 10.3), (-42.25, -20.15, 10.9)))
    return T(c - box((-46, -23, 8.0), (-34.5, -19, 8.8)), L)                       # slit: the catch is a spring tongue
def bearings():
    a = lambda x0: T(lcyl(0, 0, 4.5, x0, x0 + 4) - lcyl(0, 0, 2, x0 - 1, x0 + 5), L)
    b = lambda y0: ycyl(PR[0], PR[2], 4.5, y0, y0 + 4) - ycyl(PR[0], PR[2], 2, y0 - 1, y0 + 5)
    return dict(bearing_pitch_out=a(-17.9), bearing_pitch_in=a(-31.9), spacer_pitch=T(lcyl(0, 0, 4.4, -27.85, -17.95) - lcyl(0, 0, 3.2, -33, -17), L),
                bearing_roll_rear=b(-14.8), bearing_roll_front=b(2.4), spacer_roll=ycyl(PR[0], PR[2], 4.4, -10.75, 2.35) - ycyl(PR[0], PR[2], 3.2, -12, 3))

# ---------------------------------------------------------------- flange (moves with pitch) = output of the hip module
PIN1, PIN2, ARM = (4.8, -8.0), (0., 9.0), (0., -8.5)                             # 3 mm pin, 2 mm pin, pin of the link (F, U)
def f_fender():
    q = []
    for p in (-10, 0, 10, 20, 30, 38, 45):
        a = p_pins(p)[0]; t = math.radians(-p); q.append((a[0] * math.cos(t) - a[1] * math.sin(t), a[0] * math.sin(t) + a[1] * math.cos(t)))
    return add(*[hull(lcyl(*a, 1.9, -9.7, -8.4), lcyl(*b, 1.9, -9.7, -8.4), lcyl(-3, -4, 3, -9.7, -8.4)) for a, b in zip(q, q[1:])])
def flange():
    e = (-9.7, -7.1)
    plate = hull(lcyl(*PIN2, 2.2, *e), lcyl(0, 0, 7.6, *e), lcyl(*PIN1, 3.0, *e), lcyl(*ARM, 3.0, *e)) + f_fender()
    post = box((-15.4, 2.6, -11), (-9.6, 7.8, -2))
    beam = box((-32.4, -3.5, -11), (-15.4, 3.2, -3)) + box((-28, -3.5, -11), (-15.4, 7.8, -3))
    cheek = hull(lcyl(0, 0, 4.5, -35.6, -32.2), box((-35.6, -3.5, -11), (-32.2, 3.2, -7)))
    hub = lcyl(0, 0, 3.6, -7.2, -2.9)
    lug = (lcyl(0, 0, 5.0, -4.0, -2.9) ^ wedge(0, 30))
    m = add(plate, post, beam, cheek, hub, lug, lcyl(*PIN2, 2.2, -11.9, -9.6))
    m -= lcyl(0, 0, 6.35, -32.19, -13.0)                                        # room for the yoke tube; its end faces run on this shoulder and on the cheek
    m -= add(lcyl(0, 0, 2.0, -34.9, 0), lcyl(*PIN1, 1.5, -15.1, 0), lcyl(*PIN2, 1.0, -11.3, 0), lcyl(*ARM, 1.0, -14, 0))
    return T(m, L)
def wedge(mid, half, r=20):                                                     # two opposite sectors around the axis, mid from the F direction
    out = []
    for s in (0, 180):
        a = [math.radians(mid + s + t) for t in np.linspace(-half, half, 9)]
        pts = [[x, 0, 0] for x in (-8, 0)] + [[x, r * math.cos(t), r * math.sin(t)] for t in a for x in (-8, 0)]
        out.append(mf.Manifold.hull_points(np.array(pts, np.float32)))
    return add(*out)
def steel_flange():
    return dict(pitch_shaft=T(lcyl(0, 0, 2, -34.9, -2.9), L), flange_pin_3=T(lcyl(*PIN1, 1.5, -15.1, -5.1), L), flange_pin_2=T(lcyl(*PIN2, 1.0, -11.3, -5.1), L),
                pitch_arm_pin=T(lcyl(*ARM, 1.0, -12.6, -7.15), L))
LOCK_TURN = 90
def lock_ring(turn=0):
    r = add(lcyl(0, 0, 7.4, -5.35, -4.1), lcyl(0, 0, 7.4, -4.2, -2.9) - lcyl(0, 0, 5.3, -5, 0))
    r -= lcyl(0, 0, 3.7, -8, 0) + (lcyl(0, 0, 5.2, -8, 0) ^ wedge(90, 36))        # drawn locked: slots stand square to the lugs
    r -= box((-4.1, -9, -1.0), (0, 9, 1.0)) - lcyl(0, 0, 5.3, -5, 0)              # two notches: pry tool, and key of the hip disc
    r += lcyl(0, 6.4, .5, -5.65, -5.3)                                            # catch: clicks into a dimple of the leg plate
    return T(r.rotate((turn, 0, 0)), L)

# ---------------------------------------------------------------- pelvis
def pelvis():
    s = []
    A = s.append
    A(box((-30, 6.8, 256.5), (0, 9.8, 268))); A(box((-36.6, 6.8, 257.6), (-27.4, 9.8, 267)))
    A(box((-30, -21.8, 256.5), (0, -18.8, 268))); A(ycyl(-32, 262, 4.5, -21.8, -18.8)); A(box((-20, -21.8, 267), (0, -18.8, 273.5)))
    ap = [r_pins(r)[1] for r in (-5, 5, 12, 20)]
    for a, b in zip(ap, ap[1:]): A(hull(ycyl(*a, 2.0, -21.8, -18.8), ycyl(*b, 2.0, -21.8, -18.8), ycyl(-28, 262, 3, -21.8, -18.8)))
    th = (ycyl(-32, 262, 6, -19, -15.7) - ycyl(-32, 262, 3.6, -20, -15)) ^ box((-34.6, -20, 263), (-28.6, -10, 270))
    A(th)                                                                       # thrust shoulder behind the yoke lug
    A(box((-6.2, -18.9, 256.4), (0, 1, 268)))                                    # spine
    A(box((-7.4, .4, 254.9), (0, 26.3, 276.8))); A(box((-7.4, -2.7, 272.5), (0, .5, 276.8))); A(box((-7.4, 26.2, 272.5), (0, 30.0, 276.8)))      # waist servo
    A(box((-7.4, 25.1, 276.7), (-6.1, 30.0, 278.4))); A(box((-8.6, 25.1, 274), (-7.4, 30.0, 281.2))); A(box((-8.6, 25.1, 280), (-6.1, 30.0, 281.2)))
    # roll servo tray
    A(box((-26.2, -9.9, 265.6), (-6.2, 18.9, 268.4))); A(box((-35.7, 6.8, 265.6), (-7.4, 12, 268.4)))
    A(box((-11.2, -9.9, 268), (-9.9, 18.9, 280.6))); A(box((-11.2, -9.9, 264), (-6.2, -1.6, 280.6)))
    A(box((-35.7, -2.8, 268.4), (-34.4, 18.9, 280.6))); A(box((-35.7, 17.7, 268.4), (-9.9, 18.9, 280.6))); A(box((-35.7, 6.8, 264), (-34.4, 12, 270)))
    A(box((-36.9, 0, 278), (-35.7, 18.9, 283.2))); A(box((-36.9, 0, 281.95), (-34.4, 18.9, 283.2)))
    A(box((-9.9, -1.6, 278), (-8.7, 18.9, 283.2))); A(box((-11.2, -1.6, 281.95), (-8.7, 18.9, 283.2)))
    A(box((-7.7, -18.9, 266), (0, -9.8, 273.5))); A(box((-7.7, -17.1, 268), (-5.9, -9.8, 280))); A(box((-9.6, -17.1, 270.5), (-7.6, -15.8, 278.5)))   # horn keeper
    # rails of the key that locks the roll shaft
    A(box((-36.6, 9.7, 257.6), (-27.4, 12.2, 258.95))); A(box((-36.6, 11.2, 257.6), (-27.4, 12.2, 259.9))); A(box((-36.6, 9.7, 265.25), (-27.4, 12.2, 267))); A(box((-36.6, 11.2, 264.3), (-27.4, 12.2, 267))); A(box((-28.8, 9.7, 257.6), (-27.4, 12.2, 267)))
    A(box((-6.5, -29, 243.5), (0, 0, 256.5)))                                    # stand socket
    for (x, y, z), d in MOUNTS.values():
        if x <= 0: A(ycyl(x, z, 2.9, *sorted((y, y - d * 5.8))))
    m = add(*s); m = add(m, T(m, MIR))
    cut = [box((-6.08, 1.79, 256.3), (6.08, 24.95, 290)), box((-6.1, -2.7, 276.85), (6.1, 29.5, 290)), box((-4.2, 3.5, 250), (4.2, 14.5, 257)),    # waist case, ears, cable below
           box((-5.05, -30, 244.95), (5.05, -2, 255.05)),                         # stand tube 10 x 10
           box((-4, -2.1, 246), (4, .1, 254)), hull(box((-4, -.6, 246), (4, -.5, 254)), box((-4.6, 0, 245.4), (4.6, .1, 254.6))),    # wires: end wall open as wide as the bore of the tube, bevel in front; the rim of 1 mm stops the tube
           box((-2.5, -27.5, 243), (-2.0, -14, 246)), box((2.0, -27.5, 243), (2.5, -14, 246)), box((-2.5, -27.5, 243), (2.5, -27, 246))]
    half = [box((-34.35, -9.95, 268.45), (-11.25, 17.65, 290)), box((-39, -4.5, 268.4), (-6.7, -2.8, 290)), box((-24, 17, 270), (-17.3, 19.5, 279)),   # roll case, ears, cable
            ycyl(-32, 262, 2.0, -21.2, 13), ycyl(-17, 274.5, 9.35, -15.82, -11.3), ycyl(-32, 262, 6.3, -15.69, 6.79),
            ycyl(*r_pins(ACCESS)[1], 1.15, -23, -18), box((-40, 9.85, 258.95), (-28.8, 11.2, 265.25)), box((-36.0, 9.85, 265), (-34.8, 11.2, 265.65))]
    half += [box((-35.65, 0, 280.6), (-9.95, 19, 281.95)), box((-7.35, 25, 278.45), (0, 31, 280.0)), box((-7.7, 28.0, 278.45), (-7.3, 29.5, 280.0))]
    for (x, y, z), d in MOUNTS.values():
        if x <= 0: half.append(ycyl(x, z, 1.55, *sorted((y + d * .1, y - d * 5.0))))
    c = add(*half); m = m - add(*cut, c, T(c, MIR))
    return add(m, hull(ztap(1.4, 244.5, 245.0), ztap(1.0, 245.0, 245.6)))        # catch on a spring tongue, clicks into the 3 mm hole of the stand tube
# armour mounts: 3.1 mm holes, 5 deep, along y; value = (mouth point, outward direction)
MOUNTS = {"front_L": ((-4., 31.5, 260.), 1), "front_R": ((4., 31.5, 260.), 1), "belt_L": ((-14., 24.6, 272.), 1), "rear_L": ((-11.5, -25.6, 261.), -1),
          "belt_R": ((14., 24.6, 272.), 1), "rear_R": ((11.5, -25.6, 261.), -1)}
def pelvis_small():
    rc = box((-35.6, 0, 280.65), (-10, 18.8, 281.85))
    return dict(roll_cover=rc, roll_shaft=ycyl(-32, 262, 2, -21.2, 9.8), roll_key=box((-36.6, 9.95, 259.0), (-28.9, 11.1, 265.2)) + box((-35.9, 9.95, 265.1), (-34.9, 11.1, 265.55)) - box((-37, 9, 264.0), (-31, 12, 264.4)))
def waist_key(squeeze=0., bump=True):
    """Key over the front ear of the waist servo. Two side tongues (0.6 thick, root at y 25.9) click into dimples of the rails; squeeze = tongues bent inward (test only)."""
    k = box((-6.25, 25.2, 278.5), (6.25, 29.9, 279.9)) + box((-7.25, 25.2, 278.5), (7.25, 25.9, 279.9))
    t = box((6.65, 25.7, 278.5), (7.25, 29.9, 279.9))
    if bump: t += hull(box((7.2, 28.2, 278.5), (7.25, 29.4, 279.9)), box((7.5, 29.0, 278.5), (7.55, 29.4, 279.9)))      # ramp to the rear, square face to the front
    t = t.translate((-squeeze, 0, 0)); return add(k, t, T(t, MIR))
def ztap(r_, z0, z1): return mf.Manifold.cylinder(z1 - z0, r_, r_, 32).translate((0, -25, z0))
def stand_tube(): return box((-5, -60, 245), (5, -2.1, 255)) - box((-4, -61, 246), (4, 0, 254)) - ztap(1.5, 244, 247)

# ---------------------------------------------------------------- changed thigh parts
def plate_leg(g=0.):
    a = hull(lcyl(0, 0, 11.2 + g, -7 - g, -4.6 + g), box((-7 - g, -9.7 - g, -26), (-4.6 + g, 9.7 + g, -8)))
    ears = add(*[lcyl(s * 10.9, 0, 3.0 + g, -9.7 - g, -4.6 + g) for s in (1, -1)])
    rib = add(*[box((-9.7 - g, min(s * 8.2, s * 9.7) - g, -26), (-6.9, max(s * 8.2, s * 9.7) + g, 0)) for s in (1, -1)])
    return a, ears, rib
def hip_plate():                                                                # local frame; the old plate (box -10..0, -20..20, -20.9..20) is cut off by snap_hip.py
    a, ears, rib = plate_leg()
    n = add(a, ears, rib, box((-10.5, -9.7, -26), (-4.6, 9.7, -21.2)))
    n -= add(lcyl(0, 0, 3.75, -8, 0), lcyl(0, 0, 5.2, -8, 0) ^ wedge(0, 34), lcyl(0, 0, 7.6, -5.4, 0), lcyl(*PIN1, 1.52, -8, -5.0), lcyl(*PIN2, 1.02, -8, -5.0), lcyl(0, 6.4, .6, -5.75, -5.3))
    n -= add(*[lcyl(s * 10.9, 0, 1.05, -8.3, 0) for s in (1, -1)])
    n -= T(grown(f_fender(), .3), np.eye(4))
    return n
def grown(m, g): return add(*[m.translate((g * a, g * b, g * c)) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c])   # box-shaped offset: at least g
def well_room():
    a, ears, rib = plate_leg(.1); return add(a, ears, rib, box((-9, -9, -9), (-4.4, 9, 9)), box((-9, -10, -30), (-4.1, 10, -6)), lcyl(0, 0, 11.9, -9, -4.1), box((-9.8, -13.3, -3.2), (-4.1, 13.3, 3.2)))
def disc_keys():
    return add(*[box((-4.0, min(s * 5.6, s * 8.2), -.85), (-2.6, max(s * 5.6, s * 8.2), .85)) for s in (1, -1)])

def yoke_way(p0, p1, step=1.0, g=.32):
    """Room that the yoke set needs in the thigh, local frame."""
    y = T(add(yoke(), pitch_cover(), servo(*A_P)[0]), Li).simplify(.02); q = [T(y, Li @ np.linalg.inv(Mp(a)) @ L) for a in np.arange(p0, p1 + .01, step)]
    return grown(add(*q), g)
def main_body(m): return max(m.decompose(), key=lambda q: q.volume())
def suit_room(w):
    """What thigh_inner_black gives way: yoke when the hip turns (w), flange, way of the leg onto the flange. Local frame."""
    f = grown(T(flange(), Li), .15)
    out = T(add(yoke(), pitch_cover(), servo(*A_P)[0], flange()), Li); out = grown(add(*[out.translate((-d, 0, 0)) for d in (1.5, 3, 4.4, 5)], *[out.translate((-4.9, 0, u)) for u in np.arange(1, 14.1, 1.)]), .1)      # way of the leg onto the flange
    return add(w, f, out)
THIGH = ("thigh_bone", "thigh_inner_black", "hip_well", "hip_disc", "hip_lock")
def build():
    """name -> (body, colour, what, solid) for the left side and the middle, straight pose."""
    P = {}
    def put(body, items, what=""):
        for n, m in items.items(): P[n] = (body, m, what)
    pc, ph = servo(*A_P); rc, rh = servo(*A_R); wc, wh = servo(*A_W); cp, cr = p_crankpin(0), r_crankpin(0)
    put("pelvis", dict(pelvis_frame=pelvis()), "resin"); put("pelvis", dict(waist_servo=wc, waist_horn=wh, roll_servo=rc), "bought"); put("pelvis", dict(waist_key=waist_key(), stand_tube=stand_tube()), "resin / tube")
    put("pelvis", pelvis_small(), "roll cover, 4 mm steel shaft, key")
    put("roll_horn", dict(roll_horn=rh - cr, roll_crank_pin=cr), "horn, 1.6 mm steel pin"); put("roll_link", dict(roll_link=r_link(0)), "2.4 mm metal")
    put("yoke", dict(hip_yoke=yoke(), pitch_cover=pitch_cover()), "resin"); put("yoke", dict(pitch_servo=pc), "bought"); put("yoke", bearings(), "684ZZ and resin sleeves")
    put("yoke", dict(roll_arm_pin=ycyl(*r_pins(0)[1], 1.0, -18.4, -12.8)), "2 mm steel pin")
    put("pitch_horn", dict(pitch_horn=ph - cp, pitch_crank_pin=cp), "horn, 1.6 mm steel pin"); put("pitch_link", dict(pitch_link=p_link(0)), "2.4 mm metal")
    put("flange", dict(hip_flange=flange()), "resin"); put("flange", steel_flange(), "steel")
    put("thigh", {n: old(n) for n in THIGH}, "resin, leg module")
    return P
def pose(body, p, r):
    """Transform of a body; horns turn, links are rebuilt by p_link / r_link."""
    if body == "pelvis": return np.eye(4)
    if body == "yoke": return Mr(r)
    if body in ("flange", "thigh"): return Mr(r) @ Mp(p)
    raise KeyError(body)
def report(P):
    for n, (b, m, w) in P.items():
        d = m.decompose(); print(f"{n:20s}{b:11s}{m.volume():9.1f} mm3  bodies {len(d)} {[round(q.volume(), 2) for q in d] if len(d) > 1 else ''} {m.status().name}")
if __name__ == "__main__":
    P = build(); report(P)
    ns = list(P)
    for i, a in enumerate(ns):
        for b in ns[i + 1:]:
            v = (P[a][1] ^ P[b][1]).volume()
            if v > .02: print("overlap", a, b, round(v, 2))

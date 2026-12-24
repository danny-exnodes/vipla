"""Outer skins of the torso.   "$VIPLA_PY" build.py [--pitch 0.2] [--out .]   writes stl/, manifest.json; then sheet.py: score.json, sheet-*.png
Body thickness 2.5 mm inward; inner faces, pegs and hidden cuts come later. Left parts (x < 0) have copies 2 and are mirrored."""
import argparse, json, sys, time
from skinlib import *
from geo import at
from kit import COLOURS, Mesh, Part, build, lathe, rod, _frame
T, GAP = 2.5, .35                                                             # body thickness, dark gap between parts
PIT = (-8.3, 374.4)                                                           # shoulder pitch axis y, z
rp = lambda y, z: np.hypot(y - PIT[0], z - PIT[1])
BORDER = vmax(abs(X) - 48.9, vmin(abs(X) - 43.9, 34.1 - hypot(Y - PIT[0], Z - PIT[1])))      # border to the arm, contract: 44 inside r 34, 49 outside
MIR = np.array([-1., 1, 1])
HEAD = headroom()                                                              # positive where the moving head comes

# ---------------------------------------------------------------- skins
def low(x, y):
    """height of the lower chest edge over the angle, used only to choose fitting points"""
    a = np.degrees(np.arctan2(y + 3, -np.abs(x))); return np.interp(np.where(a < -90, a + 360, a), [90, 105, 115, 130, 150, 180, 200, 225, 245, 270], [336.5, 335, 331, 323, 315, 310.5, 311, 319, 327, 331])


under = lambda x: np.interp(np.abs(x), [0, 8, 19, 26, 33, 38, 43], [345, 345.3, 341.8, 341.4, 344.6, 350, 357])      # height of the breast line


def chest_area(x, y, z):
    x = np.abs(x); arm = ((x > 38) & (rp(y, z) < 40)) | (x > 47.5) | ((x > 43) & (z > 326) & (y < 8) & (y > -34))
    return ~arm & (z > low(x, y) + 2) & ~((y > 12) & (z > under(x) - 1)) & (z < 406) & ~((np.hypot(x, y + 3) < 28) & (z > 392)) & ~((x < 11) & (y < -20))


SKIN, m1 = ball((0, -4, 358), chest_area, 30)                                 # flank, lower chest, back
BREAST, m2 = ball((0, -4, 358), lambda x, y, z: (y > 3) & (z > under(x) + 6) & (z < 401) & (np.hypot(x, y) > 20) & (abs(x) > 5) & (abs(x) < 38.5) & ~((abs(x) > 36) & (rp(y, z) < 30)), 5)
STERN, m5 = ball((0, -4, 358), lambda x, y, z: (y > 10) & (abs(x) < 7) & (z > 338) & (z < 385), 10)
BELLY, m3 = ball((0, -4, 306), lambda x, y, z: (z > 283) & (z < 330) & (y > 24) & (abs(x) < 24) & (z < low(x, y) - 3), 30, lat=(-60, 60))
WAIST, m4 = ball((0, -4, 306), lambda x, y, z: (z > 286) & (z < low(x, y) - 4) & (y < 22), 30, lat=(-60, 60))
TOP = field(S0); half = lambda e: at(e, (-abs(X), Y, Z))

# ---------------------------------------------------------------- border curves (3D points on the skins)
s_, b_ = (lambda *p: on(SKIN, *p)), (lambda *p: on(BREAST, *p))
ARCH = s_(("F", 0, 336.5), ("F", -8, 336.2), ("F", -14, 334), ("F", -20, 329.8), ("F", -27, 323.5), ("F", -33.5, 317.8), ("S", 12, 313.2), ("S", 0, 311), ("S", -7, 309.8), ("S", -14, 307.2))
REAR = s_(("S", -14, 307.4), ("K", -34.2, 314.2), ("K", -28.6, 319.2), ("K", -21.4, 324.6), ("K", -15.6, 328))
LINE = s_(("K", -15.6, 328), ("K", -20, 332.3), ("K", -25, 337.3), ("K", -31, 342), ("K", -39.8, 345.5))      # the faint line of the concept, seam to the back plate
HOLE_LOW = s_(("K", -39.8, 345.5), ("S", -31, 336.5), ("S", -21, 332.6), ("S", -10, 332.4), ("S", 1, 336.4), ("S", 11, 343.6), ("S", 18.5, 352.5), ("S", 22, 359))
HOLE_FRONT = s_(("S", 22, 359), ("S", 23.6, 366), ("S", 23.2, 374), ("S", 20, 381.5), ("S", 14.5, 388.5), ("S", 7, 394.5))
UNDER = b_(("F", -3.4, 349), ("F", -7, 346), ("F", -12, 343.6), ("F", -19, 341.8), ("F", -26.5, 341.4), ("F", -33, 344.6), ("F", -38.3, 350), ("S", 22, 359))
INNER = b_(("F", -2.6, 384), ("F", -2.6, 370), ("F", -2.8, 357), ("F", -3.4, 349))
NECK = b_((-18, 8, 399), (-15.6, 16, 394.5), (-11.5, 22.5, 389), (-6, 26.8, 384.6), (-2.6, 27.8, 383.4))
COLLAR_FRONT = on(TOP, ("T", -17.6, 9), ("T", -24, 10.5), ("T", -31, 10), ("T", -40, 7.5))
CROWN = on(TOP, ("T", -22.5, -25.5), ("T", -27, -20), ("T", -35, -14.5), ("T", -45, -12.5))
HOLE_REAR = s_(("K", -42.5, 396.5), ("K", -38, 389), ("K", -35, 380), ("K", -34, 370), ("K", -35, 360), ("K", -37, 352), ("K", -39.8, 345.5))
WELL = s_(("K", -15.6, 328), ("K", -13.4, 337), ("K", -11.8, 348), ("K", -11, 360), ("K", -11.2, 372), ("K", -13, 386), ("K", -16.3, 396.5), ("K", -19.5, 402))

C1 = (0, -4, 345); cross = lambda p: p * MIR
Rlow = region(outline(np.r_[cross(ARCH[1:2]), ARCH], REAR, [WELL[1], HOLE_REAR[5]], [HOLE_REAR[5], LINE[-1]], HOLE_LOW, s_(("S", 22, 359), ("F", -36, 356), ("F", -28, 349), ("F", -16, 348), ("F", -6, 352), (8, 46, 352)), [(8, 46, 352), cross(ARCH[1])]), C1, (-1, .25, 0))
Rlow = half(Rlow)
Rbreast = region(outline(UNDER, HOLE_FRONT, COLLAR_FRONT[::-1], NECK, INNER), (-8, -4, 366), (-.35, 1, .15), 1.6)
Rline = region(outline(LINE, [LINE[-1], (-60, -20, 350), (-60, 10, 380), (-30, 10, 420), (20, 0, 420), (30, -60, 380), (0, -60, 330), LINE[0]]), (-12, 0, 366), (-.3, -1, .1), 0)      # above the seam line
Rback = region(outline([HOLE_LOW[2], ARCH[-1]], REAR, WELL, [WELL[-1], (-21, -23, 406), (-26, -13, 405), (-36, -8, 402), (-52, -4, 401), (-52, -20, 399)], HOLE_REAR, [LINE[-1], HOLE_LOW[1], HOLE_LOW[2]]), (-12, 0, 366), (-.3, -1, .1), 1.6)
Rhole = region(outline(HOLE_LOW, HOLE_FRONT, [HOLE_FRONT[-1], (-43, -4, 398), (-43, -16, 398.5), HOLE_REAR[0]], HOLE_REAR), (-20, -8, 366), (-1, 0, 0), 3)

# ---------------------------------------------------------------- parts
def pins():
    """gold pin between two grey sleeves on the breastbone strip"""
    a, b = on(STERN + 1.1, ("F", -2.8, 374), ("F", -3.1, 355)); L = float(np.linalg.norm(b - a)); d = (b - a) / L; t = sum((v - float(p)) * float(e) for v, p, e in zip((X, Y, Z), a, d))
    s = rod(a, b, 1.65); return {"sternum_pin": ("gold", vmax(rod(a, b, 1.3), 4.05 - t, t - L + 4.05)), "sternum_sleeve": ("gunmetal", vmin(vmax(s, t - 4), vmax(s, L - 4 - t)))}, s


def plate(outer, reg, edge=.9, t=T): return vmax(smax(outer, reg, edge), -(outer + t))


def torso():
    """name: (colour, ref, expression, lo, hi, copies)"""
    P = {}; PINS = pins()[1]
    # breast plates: turned lower edge with a crease 8 mm above it, as in the picture
    down = region(outline(UNDER, [UNDER[-1], (-60, 10, 370), (-46, -40, 420), (30, -40, 420), (40, 20, 370), UNDER[0]]), (-8, -4, 366), (-.35, 1, .15), 0)      # minus the distance from the breast line
    t_ = clip((370 - Z) / 16, 0, 1); face = BREAST - 2.6 * t_ * t_ * (3 - 2 * t_) + .5 * clip((Z - 366) / 6, 0, 1); breast = smax(face, face + .27 * (down + 14), .35)
    fronty = SKIN + .6 * clip((Y - 28) / 12, 0, 1) - 1.5 * clip((317 - Z) / 9, 0, 1)                                                               # lower chest a little further in at the middle: side picture; tip at the flank fuller
    edge_b = smax(Rbreast, HEAD, 3); bust = smax(smax(breast, down, 1.8), edge_b, .45)                                                            # full depth, also cuts its neighbours
    slot = b_(("F", -34, 391.3), ("F", -30.2, 392.6), ("F", -25.7, 381.8), ("F", -29.4, 379.8)); Rslot = region(slot, (-8, -4, 366), (-.35, 1, .15), .8)
    stern = STERN + 1.2 * clip((Z - 344) / 8, 0, 1) - .3; strip = b_(("F", -3.4, 384), ("F", -3.8, 370), ("F", -4.3, 357), ("F", -5.6, 349.5), ("F", -6.2, 345.6), ("F", -2.6, 340.6), ("F", -2.4, 336.2))
    Rstern = region(np.r_[strip, cross(strip[::-1])], (0, -4, 362), (0, 1, 0), .5)
    # collar: raised wall round the neck, straps over both shoulders, tongue over the spine
    rim = kit.interp(Y, np.linspace(-32, 30, 200), np.interp(np.linspace(-32, 30, 200), [-28, -20, -12, -5, 0, 9, 16, 24], [417.2, 417.6, 415.8, 412.2, 408.8, 402.2, 397, 391]), 2)
    neck = lookup2(X, Y, poly_table([np.r_[[(18.7 * np.sin(a), -18.7 * np.cos(a)) for a in np.linspace(-1.75, 1.75, 40)], [(18.2, 9), (15.8, 16.5), (11.6, 23), (6, 27), (0, 28.2), (-6, 27), (-11.6, 23), (-15.8, 16.5), (-18.2, 9)]]], h=.12, margin=40, smooth=.5))
    tongue = [(-6.5, -38.5, 397), (-9.5, -36.5, 398.8), (-13, -33, 402.6), (-17.5, -29, 405), (-22.5, -26, 405.2)]; arm = [CROWN[-1], (-46, -5, 399), COLLAR_FRONT[-1]]
    L = outline(tongue, CROWN, arm, COLLAR_FRONT[::-1]); Rcollar = region(np.r_[L, [(-10, 24, 390)], [(10, 24, 390)], cross(L[::-1])], (0, -6, 372), (0, -.25, 1), 1.2)
    w = clip((Y + 2) / 10, 0, 1); skin = TOP * (1 - w) + face * w                                                # flush with the breast plate at the seam
    collar = smax(smax(vmax(plate(skin, Rcollar, .45), BORDER), Z - rim, .8), -neck, .8)
    collar = smax(collar, -vmax(abs(Z - rim + 3.4) - .25, -(TOP + .5), Y + 12), .2); collar = smax(collar, HEAD, .7)                              # the line below its upper edge
    lower = vmax(plate(fronty, Rlow), BORDER, X + .05, -(Rstern - GAP), -(bust - GAP), .1 - Rline)
    badge = s_(("S", 14.5, 322.5), ("S", 14, 329), ("S", 10, 332.4), ("S", 0, 330.4), ("S", -16.5, 326.8), ("S", -19.5, 321.5), ("S", -17.5, 316.6), ("S", -10, 315.8), ("S", 9, 319.2)); Rbadge = region(badge, C1, (-1, 0, -.4), 1.8)
    u, v = Y * .97 + (Z - 324) * .22, (Z - 324) * .97 - Y * .22; bar = lambda a, b, c, d: vmax(abs(u - (a + b) / 2) - (b - a) / 2, abs(v - (c + d) / 2) - (d - c) / 2)
    label = vmin(vmax(bar(-19, -5, -4.4, 4.4), -bar(-18.4, -5.6, -3.8, 3.8)), bar(-16.5, -7.5, .8, 2.2), bar(-16.5, -10, -2.2, -.8), bar(-2, 9, 1.4, 2.4), bar(-2, 6, -.5, .5), bar(-2, 9, -2.4, -1.4))
    P["lower"] = ("white", "chest_lower", vmax(lower, -vmax(Rbadge - GAP, -(SKIN + 1.6))), [-51, -50, 305], [2, 52, 364], 2)
    P["side_badge"] = ("gunmetal", "side_badge", vmax(plate(SKIN + .35, Rbadge, .5, 1.1), BORDER, -vmax(label, -(SKIN + .75))), [-51, -26, 312], [-30, 20, 336], 2)
    P["breast"] = ("white", "chest_upper", vmax(bust, vmin(-(breast + T), vmax(-(edge_b + 1.8), -(breast + T + 2.2))), BORDER, .3 - PINS, -(Rstern - GAP), -(Rcollar - GAP), -vmax(Rslot - GAP, -(face + 1.6))), [-47, -4, 336], [2, 54, 404], 2)
    P["shoulder_label"] = ("gunmetal", "chest_badge", plate(face + .35, Rslot, .4, 1.2), [-40, 0, 374], [-18, 36, 400], 2)
    P["sternum"] = ("carbon", "sternum", vmax(smax(stern, Rstern, .6), -(stern + T + 1.7 * clip((378.5 - Z) / 2, 0, 1) * clip((Z - 350.5) / 2, 0, 1)), -neck, .12 - half(PINS)), [-10, 20, 333], [10, 54, 390], 1)
    P["back"] = ("white", "back_plate", vmax(plate(SKIN, Rback, .9), BORDER, HEAD, -(Rcollar - GAP), Rline + .1), [-51, -56, 324], [-6, 2, 410], 2)
    P["collar"] = ("white", "collar", collar, [-47, -46, 388], [47, 32, 420], 1)
    # dark cheek: dish between the armhole border and the shoulder flange, raised lip along the border
    white = vmin(Rlow, Rback, Rbreast, Rcollar); edge = abs(X) - 43.6 - clip((hypot(Y - PIT[0], Z - PIT[1]) - 33.8) * .7, 0, 5)
    dish = vmax(SKIN + 1.0, edge); lip = vmax(SKIN - .1, edge, white - 2.2)
    P["cheek"] = ("carbon", "armhole_liner", vmax(smax(vmin(dish, lip), vmin(GAP - white, SKIN + T + 1.0), .5), -(dish + 2.2), Rhole - 5, 14.2 - hypot(Y - PIT[0], Z - PIT[1]), -disc()[1]), [-50, -50, 326], [-26, 32, 404], 2)
    # dark lip under the arch
    P["arch_lip"] = ("black", "chest_rim", vmax(smax(SKIN + .2, Rlow - 2.0, .4), -(Rlow - GAP), -(SKIN + T), abs(X) - 29, 20 - Y), [-31, 18, 312], [31, 50, 342], 1)
    return P


def disc():
    """gold disc on the cheek: (mesh, pocket)"""
    p = on(SKIN + 1.0, ("K", -39.3, 378.7))[0]; e = .5; g = np.array([(ev(SKIN, [p + e * d]) - ev(SKIN, [p - e * d]))[0] for d in np.eye(3)]); g /= np.linalg.norm(g)
    q = [v - float(c) for v, c in zip((X, Y, Z), p)]; t = sum(v * float(c) for v, c in zip(q, g)); r = sqrt(vmax(sum(v * v for v in q) - t * t, 1e-6))
    return lathe([(-1.4, 0), (-1.4, 3.8), (1.2, 3.8), (1.2, 2.7), (.7, 2.7), (.7, 1.5), (1.1, 1.5), (1.1, 0)], _frame(p, g, np.array([0, 0, 1.])), r=.2), vmax(r - 3.9, -1.5 - t)


def abdomen():
    P = {}; c, n = (0, -4, 306), (0, 1, 0); w = lambda *p: on(BELLY, *p);
    def sym(*p): h = w(*p); return np.r_[h, cross(h[::-1])]
    pl = {"belly_1": sym(("F", -1.4, 305.6), ("F", -2.8, 304.7), ("F", -13, 305.3), ("F", -18.5, 309.5), ("F", -21.8, 318.5), ("F", -19, 325.5), ("F", -12, 330), ("F", 0, 331)),
          "belly_2": sym(("F", -1.4, 291.3), ("F", -2.8, 290.5), ("F", -11, 290.5), ("F", -15.5, 292), ("F", -19.6, 298.5), ("F", -18.2, 303.9), ("F", -13, 303.8), ("F", -2.8, 303.5), ("F", -1.4, 302.6)),
          "belly_3": sym(("F", 0, 262.3), ("F", -6, 262.8), ("F", -10, 267.5), ("F", -15.8, 281), ("F", -15.8, 285), ("F", -13.5, 289.4), ("F", -1, 289.4))}
    off = dict(belly_1=-.8, belly_2=.4, belly_3=-1.2)
    for k, q in pl.items():
        R = region(q, c, n, .6) if k != 'belly_3' else lookup2(X, Z, poly_table([outline(q)[:, [0, 2]]], h=.1, margin=30)); f = BELLY + off[k] if k != 'belly_3' else at(BELLY, (X, Y + .02 * vmax(280 - Z, 0) ** 2, vmax(Z, 288))) + off[k]; o = smax(f, R - .5, 3.6)
        P[k] = ("carbon", "belly_plate_" + k[-1], vmax(o, -(f + T), *([-(vmax(Rlow, -(SKIN + T)) - GAP), 290 - Z] if k != "belly_3" else [])), [-26, 18, 258], [26, 52, 336], 1)
    S = lambda *p: on(WAIST, *p); q = S(("S", 18, 290), ("S", 18, 326), ("S", -20, 326), ("K", -14, 334), ("K", -17, 312), ("K", -21, 290))
    line = kit.image_line("side2", [np.array([(519, 545), (530, 528), (548, 512), (575, 503), (603, 502), (640, 516)])]) + vmax(X, 0) * 9
    P["abdomen_side"] = ("black", "belly_core", vmax(kit.groove(plate(WAIST + .8, region(q, c, (-1, -.2, 0), 1)), WAIST + .8, line, .6, .5), 293.3 - Z, -(Rlow - .6)), [-46, -50, 288], [-8, 22, 338], 2)
    return P


BODY = {"belly_1": "abdomen", "belly_2": "abdomen", "belly_3": "pelvis", "abdomen_side": "abdomen"}


def make(pitch):
    Q = {**torso(), **abdomen()}; G = pins()[0]
    M = build([Part("t_" + n, c, "torso", e, lo, hi, link=BODY.get(n, "chest"), ref=r) for n, (c, r, e, lo, hi, k) in Q.items()] + [Part("t_cheek_disc", "gold", "torso", disc()[0], link="chest", ref="back_bolt")]
              + [Part("t_" + n, c, "torso", e, [-8, 20, 350], [0, 52, 378], link="chest", ref="sternum_pin" if c == "gold" else "", pitch=.5) for n, (c, e) in G.items()], pitch)
    return M, {"t_" + n: q[5] for n, q in Q.items()} | {"t_cheek_disc": 2} | {"t_" + n: 2 for n in G}


def both(M, copies):
    o = dict(M)
    for n, k in copies.items():
        if k == 2: m = M[n]; o["R_" + n] = Mesh(m.v * MIR.astype(np.float32), m.t[:, ::-1], m.bodies, name="R_" + n, colour=m.colour, zone=m.zone, link=m.link, ref=m.ref)
    return o


def slim(M, tol=.006):
    """fewer triangles, surface moved by less than tol mm; still closed"""
    mf = lib.mf; o = {}
    for n, m in M.items():
        s = mf.Manifold(mf.Mesh(m.v, m.t.astype(np.uint32))); assert s.status() == mf.Error.NoError, (n, s.status()); q = s.simplify(tol).to_mesh()
        o[n] = Mesh(q.vert_properties[:, :3], q.tri_verts.astype(np.int32), m.bodies, name=n, colour=m.colour, zone=m.zone, link=m.link, ref=m.ref)
    return o


def motion_cuts(M, copies, step=1.25, gap=.48):
    """Hidden cuts. Crunch joint (-25..15 and one step more): room for belly plate 1 behind the lower chest edge and in the dark arch lip, for the lower chest in the side panel; belly plate 3 leaves the finished front cover free; the cheek loses the lips that would hook behind the white plates when it goes on from outside, the breast plate what touches the pin sleeves on their way."""
    K = lambda m: lib.mf.Manifold(lib.mf.Mesh(m.v, m.t.astype(np.uint32))); C, ax, A = (0, 7.58, 323.5), (1, 0, 0), np.arange(-26.25, 16.3, step)
    moved = lambda m, r: [m.translate([float(v) for v in d]) for d in np.r_[np.eye(3), -np.eye(3), np.array(list(np.ndindex(2, 2, 2))) * 1.1547 - .57735] * r]
    grown = lambda m: lib.add(moved(m.simplify(.05), gap)); inter = lib.mf.OpType.Intersect
    no_knife = lambda m, r=.32: m ^ lib.add(moved(lib.mf.Manifold.batch_boolean(moved(m.simplify(.01), r), inter), r))            # takes away what is thinner than 2 r
    sweep = lambda m, sign: lib.add([lib.put(m, lib.rot(C, ax, sign * d)) for d in A]); m = {n: K(M[n]) for n in ("t_arch_lip", "t_abdomen_side", "t_lower", "t_belly_3", "t_cheek", "t_breast")}; belly = sweep(grown(K(M["t_belly_1"])), -1)
    low = m["t_lower"] - belly; o = {"t_lower": low, "t_arch_lip": no_knife(m["t_arch_lip"] - belly - grown(K(M["t_sternum"]))), "t_abdomen_side": m["t_abdomen_side"] - sweep(grown(low), 1), "t_belly_3": m["t_belly_3"] - grown(lib.load(UB.parent / "lower-body/out/stl/front_cover.stl"))}
    white = lib.add([low] + [K(M[n]) for n in ("t_back", "t_breast")]).simplify(.03) ^ lib.box((-60, -60, 300), (-28, 40, 412))
    o["t_cheek"] = m["t_cheek"] - lib.add([white.translate([float(t), dy, dz]) for t in np.arange(.4, 14, .8) for dy, dz in ((.12, .12), (.12, -.12), (-.12, .12), (-.12, -.12))])
    o["t_breast"] = m["t_breast"] - lib.add([p.translate([0, float(t), 0]) for p in moved(K(M["t_sternum_sleeve"]).simplify(.03), .1) for t in np.arange(.2, 8, .4)])
    lips = [p for p in o.pop("t_arch_lip").decompose() if p.volume() > 5]; side = lambda p: lib.bounds(p)[1, 0] < 0                      # no room at |x| 13 to 17: a middle and two side pieces
    o["t_arch_lip"] = lib.add([p for p in lips if lib.bounds(p)[0, 0] < 0 < lib.bounds(p)[1, 0]]); o["t_arch_lip_side"] = lib.add([p for p in lips if side(p)]); M["t_arch_lip_side"], m["t_arch_lip_side"], copies["t_arch_lip_side"] = M["t_arch_lip"], m["t_arch_lip"], 2
    for n, q in o.items():
        big = max(q.decompose(), key=lambda p: p.volume()); print(f"  {n}: {m[n].volume():.0f} -> {big.volume():.0f} mm3, loose crumbs {q.volume() - big.volume():.2f}"); q = big.to_mesh()
        M[n] = Mesh(q.vert_properties[:, :3], q.tri_verts.astype(np.int32), 1, name=n, colour=M[n].colour, zone=M[n].zone, link=M[n].link, ref=M[n].ref)
    return M


def standin():
    """Dark stand-in for what other builders make (spine, core of the abdomen, neck column) and the finished pelvis; only for the pictures and the second score."""
    core = vmax(TOP + 5.5, abs(X) - 41, 290 - Z, Z - 402, 19 - hypot(X, Y) - vmax(396 - Z, 0) * 9)
    o = build([Part("standin_core", "black", "torso", core, [-44, -50, 289], [44, 50, 403], ref="belly_core"), Part("standin_spine", "gunmetal", "torso", vmin(rod((0, -44, 392), (0, -46, 350), 2), rod((0, -46, 350), (0, -36, 292), 2)), [-4, -52, 288], [4, -30, 400], ref="spine_column"),
               Part("standin_waist", "black", "torso", vmax(hypot(X, Y - 7.58) - 13.4, 284 - Z, Z - 291), [-14, -7, 283], [14, 22, 292], ref=""), Part("standin_neck", "black", "torso", vmax(hypot(X, Y) - 13, 380 - Z, Z - 428), [-14, -14, 379], [14, 14, 429], ref="")], .5, quiet=True)
    L = UB.parent / "lower-body/out"
    for p in json.loads((L / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        if p["name"].startswith(("belt", "pelvis_frame", "front_cover", "rear_plate", "crotch", "roll_cover")):
            v, t = kit.read_stl(next(q for q in (L / p["file"], L / "stl" / p["file"]) if q.exists())); q = Mesh(v, t, name="pelvis_" + p["name"], colour=p["colour"], zone="torso", link="", ref=""); o[q.name] = q
            if p.get("copies") == 2: o["R_" + q.name] = Mesh(v * MIR.astype(np.float32), t[:, ::-1], name="R_" + q.name, colour=q.colour, zone="torso", link="", ref="")
    return o


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--pitch", type=float, default=.2); a.add_argument("--out", default=str(HERE)); a = a.parse_args(); O = pathlib.Path(a.out); t = time.time()
    print("fit miss mm (rms, max): chest", m1, "breast", m2, "belly", m3, "waist", m4); M, copies = make(a.pitch)
    M = motion_cuts(slim(M), copies); print({n: len(m.t) for n, m in M.items()}); kit.save(M, O / "stl.new", "outer skins of the torso, left and middle parts")
    d = json.loads((O / "stl.new/manifest.json").read_text(encoding="utf-8")); (O / "stl").mkdir(exist_ok=True)
    for p in d["parts"]: os.replace(O / "stl.new" / p["file"], O / "stl" / p["file"]); p.update(copies=copies[p["name"]], module="torso", kind="shell", body=p.pop("link"))
    d["frame"] = "world mm, x to the robot's right; copies 2 = left part, mirror for the right"; (O / "manifest.json").write_text(json.dumps(d, indent=1), encoding="utf-8"); (O / "stl.new/manifest.json").unlink(); (O / "stl.new").rmdir()
    print(f"{time.time() - t:.0f} s")

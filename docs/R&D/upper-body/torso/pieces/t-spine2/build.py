"""Spine and lower back, second version (replaces t-back-spine and reshapes the two frame parts t_spine_upper and t_spine_lower).

One column from the collar to the belt, eleven vertebrae. The crunch joint is a slip surface: a cylinder of radius RS round the crunch axis.
Chest side (column, collar ring, vertebra 7) lies outside of it, abdomen side (vertebrae 8 and 9, column, a tongue that runs up in front of the chest column) inside.
Leaning back, the chest column slides down behind the tongue; bowing, the tongue fills the gap.     "$VIPLA_PY" build.py [--thin]"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "t-back-plates"))
from common import *
HERE = pathlib.Path(__file__).resolve().parent; OLD = HERE / "source"          # screen, bosses and holes of t-back-spine, taken over
CS = mf.CrossSection; C0 = np.array([7.58, 323.5]); RS = 42.55; G = .15                       # chest r > RS + G, abdomen r < RS - G
box = J.box; both = lambda g: g + g.mirror((1, 0, 0))
R = lambda z, r: C0[0] - np.sqrt(np.maximum(r * r - (np.asarray(z, float) - C0[1]) ** 2, 0))   # y of the rear side of a cylinder round the crunch axis
def cyl_x(r, w=60.): return mf.Manifold.cylinder(2 * w, r, r, 720).rotate((0, 90, 0)).translate((-w, *map(float, C0)))
def ring_r(a, b): return cyl_x(b) - cyl_x(a)
XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0.]])                                      # outline (x, z) drawn along y
def slab_y(c, y0, y1):
    """Outline (x, z) between two depths."""
    return c.extrude(y1 - y0).transform(XZ).translate((0, y0, 0))


# ---------------------------------------------------------------- shapes
UP = np.array([(-35.4, 320.3), (-36.1, 325.5), (-37.9, 330.5), (-40, 335), (-43.3, 347), (-45, 360), (-43.3, 374), (-40.6, 386), (-38.9, 392.6)])          # chest: middle of the column (y, z)
LO = np.array([(-20.6, 282.4), (-21.0, 288), (-22.6, 294), (-25.0, 300), (-27.9, 305), (R(309, 40.0), 309.), (R(312, 40.1), 312.), (R(316, 40.2), 316.), (R(320.2, 40.2), 320.2)])
from scipy.interpolate import PchipInterpolator as PI
yu, yl = PI(UP[:, 1], UP[:, 0]), PI(LO[:, 1], LO[:, 0])
def column(f, z0, z1, r, dy=0., sx=1.):
    Zs = np.r_[np.arange(z0, z1, 1.2), z1]; d = [mf.Manifold.sphere(r, 40).scale((sx, 1, 1)).translate((0, float(f(z)) + dy, float(z))) for z in Zs]
    g = add(*[mf.Manifold.batch_hull(d[i:i + 2]) for i in range(len(d) - 1)]); return g
def flat(g, z0, z1): return g ^ box((-60, -80, z0), (60, 60, z1))

# vertebra: height of the upper edge at the column, half width, drop of the tip, height at the column, height at the tip
WING = {1: (389.7, 12.6, 1.2, 2.6, 1.1), 2: (374.6, 10.4, .4, 2.0, 1.0), 3: (367.2, 9.9, .4, 1.5, .9), 4: (361.6, 10.4, 1.0, 2.6, .95), 5: (350.8, 11.4, 1.5, 3.2, 1.0), 6: (340.4, 13.0, 1.9, 3.3, 1.0), 7: (330.0, 14.0, 1.6, 3.4, 1.0),
        8: (320.2, 14.0, 1.5, 3.4, 1.0), 9: (310.1, 13.1, 1.2, 3.3, 1.0), 10: (300.6, 12.3, .9, 3.3, 1.0), 11: (290.2, 10.6, .9, 3.0, 1.0)}
def outline(n, web=False):
    """Vertebra in (x, z). web: the lower, darker part, which ends before the tip."""
    z, w, drop, h, t = WING[n]; u = np.linspace(0, 1, 40); a, b = 2.2, w
    top = [(a + (b - a) * q, z - drop * (1 - (1 - q) ** 1.7)) for q in u]; low = [(a + (b - a) * q, z - h + (h - drop - t) * np.clip((q - .12) / .88, 0, 1) ** 1.15) for q in u]
    if web: top = [(x, max(v - .3, q + .05)) for (x, v), (_, q) in zip(top, low)]
    else: low = [(x, max(q, v - max(t, .95))) for (x, v), (_, q) in zip(top, low)]
    p = [(-x, y) for x, y in top[::-1]] + top + low[::-1] + [(-x, y) for x, y in low]; c = CS([p]); c = c if c.area() > 0 else CS([p[::-1]])
    return c.offset(-.25, mf.JoinType.Round, 2, 24).offset(.25, mf.JoinType.Round, 2, 24)
def ring(f, z, r, h=1.1): y = float(f(z)); return mf.Manifold.cylinder(h - .4, r, r, 64).translate((0, y, z - h / 2 + .2)) + mf.Manifold.cylinder(h, r - .25, r - .25, 64).translate((0, y, z - h / 2))
def nub(x, z, y0, y1, a=1.45, b=.65):
    """Small gold plug lying under a vertebra: a round pin with a collar, on a foot that joins it to the web."""
    y = y0 + b + .1; return both(add(rod((x - a, y, z), (x + a, y, z), b), rod((x - .4, y, z), (x + .4, y, z), b + .25), box((x - a + .3, y - .1, z), (x + a - .3, y1, z + b + .5))))
def tube(P, r):
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    from scipy.interpolate import CubicSpline
    Q = CubicSpline(s, P)(np.linspace(0, s[-1], 70)) if len(P) > 2 else P; b = [mf.Manifold.sphere(r, 28).translate(tuple(map(float, q))) for q in Q]
    return add(*[mf.Manifold.batch_hull(b[i:i + 2]) for i in range(len(b) - 1)]), Q
def chain(p, z0, z1):
    c = [CS.circle(r, 40).translate((x, y)) for x, y, r in p]; return add(*[CS.batch_hull(c[i:i + 2]).extrude(z1 - z0).translate((0, 0, z0)) for i in range(len(c) - 1)])


def fat(g, d): return add(*[g.translate(tuple(d * np.array(v) / np.linalg.norm(v))) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (0, 1, 1), (0, -1, 1), (0, 1, -1), (0, -1, -1))])
def round_fat(g, d): return add(*[g.translate(tuple(d * v / np.linalg.norm(v))) for v in np.array([q for q in np.ndindex(3, 3, 3) if q != (1, 1, 1)]) - 1.])
def passing():
    """Upper tips of the side panels with 0.35 mm around them, on their way past the chest when it bends."""
    t = round_fat(both(load(PIECES / "t-belly-side/t_abdomen_side.stl").simplify(.03) ^ box((-20, -40, 324), (0, -25, 331))), .42); return add(*[turn(t, -a) for a in np.arange(-7, 7.1, .25)])
def turn(m, a): return lib.put(m, lib.rot((0, 7.58, 323.5), (1, 0, 0), a))


def upper():
    """-> {colour: solid} of the chest part"""
    old = frame("t_spine_upper"); out = cyl_x(RS + G); sides = passing(); steel, gold, black, dull = [], [], [], []
    steel += [column(yu, 338, 392.6, 1.6), rod((0, float(yu(392.4)), 392), (0, float(yu(394)) + .1, 394.6), 1.05, .55), flat(column(yu, 319, 343, 1.2, -.95), 320.55, 341.4)]
    gold += [flat(column(yu, 319, 340.4, 1.85, 0, 1.12), 320.55, 340.6)]
    for n in range(1, 8):
        z, w, *_ = WING[n]; y = float(yu(z - 1.5)); c, d = outline(n), outline(n, True)
        steel.append(slab_y(c, y - .75, y + 1.75) if n < 7 else slab_y(c, R(328, 44.85), -30) - out - sides)
        dull.append(slab_y(d, y - .3, y + 1.7) if n < 7 else slab_y(d, R(328, 44.4), -30) - out - sides)
        if n not in (3,): (gold if n > 3 else steel).append(ring(yu, z + 1.05, 2.45 if n > 5 else 2.2))
    steel += [both(bar((2.0, float(yu(376.3)) + .2, 376.4), (3.4, float(yu(376.3)) + .6, 376.4), .5))]
    gold.append(flat(ring(yu, 321.1, 2.5), 320.55, 330))                                         # collar ring over vertebra 8: covers the joint line
    for n, x in ((5, 8.2), (6, 9.6), (7, 8.6)): z = WING[n][0] - (3.5 if n < 7 else 3.2); y = float(yu(z)); gold.append(nub(x, z + .2, y + .0, y + 1.7) if n < 7 else nub(x, z + .25, R(z, 44.3), -30) - out)
    gold.append(both(tube([(9.4, R(327, 43.75), 327.2), (6.2, R(324, 43.55), 324.3), (1.6, R(321.2, 43.5), 321.3)], .5)[0]) - out)     # thin struts from vertebra 7 to the ring
    # dark: feet on the rear rails, their arms, and a plate behind the column that closes the slot for the cable
    for z, zw in ((347., 5), (376., 2)):
        y = float(yu(z)); black += [both(slab_y(CS.square((4.5, 4.5), True).translate((12.1, z)), -34.1, -31.06)), chain([(-12.1, -32.85, 1.25), (-6.9, y + 2.6, 1.45), (0, y + .6, 1.6), (6.9, y + 2.6, 1.45), (12.1, -32.85, 1.25)], z - 1.65, z + 1.65)]
    black += [box((-3.3, -36.7, 341.5), (3.3, -35.75, 371.5)), add(*[mf.Manifold.batch_hull([box((-.7, float(yu(z)), z), (.7, -36, z + .02)), box((-.7, float(yu(z + 1)), z + .98), (.7, -36, z + 1))]) for z in range(344, 358)])]      # the web follows the column: a straight one left a slit of 0.02 mm beside it
    keep = old ^ box((-20, -31.1, 340), (20, 0, 385)); return dict(steel=add(*steel) - out, gunmetal=add(*dull) - out, gold=add(*gold) - out, black=add(*black) - out), keep, old


def lower():
    """-> {colour: solid} of the abdomen part"""
    old = frame("t_spine_lower"); lim = cyl_x(RS - G); low = box((-60, -80, 270), (60, 60, 309.2)); inside = lambda g: g ^ (lim + low); steel, gold, black, dull = [], [], [], []
    # the foot ends 0.35 above the horns of the hip roll servos (z 283.5), over which it passes when the waist turns
    gold += [flat(column(yl, 281, 321.5, 1.85, 0, 1.12), 283.85, 320.25)]; steel += [flat(column(yl, 281, 321.5, 1.2, -.95), 283.85, 320.25)]
    for n in range(8, 12):
        z, w, *_ = WING[n]; y = float(yl(z - 1.5)); c, d = outline(n), outline(n, True); r0 = 40.8 if n == 8 else 40.2
        steel.append(slab_y(c, -40, -25) ^ ring_r(r0, 42.0 if n == 8 else 41.75) if n < 10 else slab_y(c, y - .75, y + 1.8)); dull.append(slab_y(d, -40, -25) ^ ring_r(r0, 41.6 if n == 8 else 41.35) if n < 10 else slab_y(d, y - .3, y + 1.75))
        if n > 8: gold.append(ring(yl, z + 1.05, 2.55))
        zz = z - 3.2; a, b = (R(zz, 41.9), R(zz, 40.6)) if n < 10 else (y - .3, y + 1.5); gold.append(nub(8.6 if n < 10 else 7.6, zz + .15, a, b))
    tongue = add(*[CS.circle(1.75, 48).scale((1., 1.)).translate((0, float(R(z, 40.9)))).extrude(.62).translate((0, 0, float(z))) for z in np.arange(320.1, 334.2, .6)]) ^ ring_r(39.9, RS - G); gold.append(tongue)
    steel.append(both(tube([(7.2, -21.2, 289.4), (7.2, -23.5, 297.5)], .55)[0]))                     # thin uprights between vertebrae 10 and 11
    gold.append(both(tube([(8.6, R(316.6, 41.4), 316.9), (5.0, R(312.2, 41.5), 312.3), (1.5, R(311.2, 41.5), 311.2)], .5)[0]))
    black += [both(rod((6, -10.06, 297.2), (6, -23.9, 297.2), 1.9))]
    keep = old ^ box((-9, -10.1, 294), (9, 0, 300.5)); return {k: inside(add(*v)) for k, v in dict(steel=steel, gunmetal=dull, gold=gold, black=black).items()}, keep, old


# ---------------------------------------------------------------- dark covers
FLOOR = np.array([(-17.0, 284.2), (-17.1, 292), (-17.6, 300), (-19.0, 307), (-21.2, 314), (-24.0, 321), (-26.6, 327.4), (-27.1, 332.4), (-26.5, 336.6)])                      # outer face of the dark cover (y, z)
yf = PI(FLOOR[:, 1], FLOOR[:, 0])
PEG = [Peg("t_spine_cover", "t_abdomen_core", p, (0, 1, 0), s) for p, s in (((-12.5, -12.4, 294.3), (0, 0, 1)), ((12.5, -12.4, 294.3), (0, 0, 1)), ((-7.0, -12.4, 303.3), (0, 0, 1)))]
def edge(m):
    """Inner edge of the side panel: least |x| at each height."""
    q = m.to_mesh(); V = np.asarray(q.vert_properties)[:, :3]; T = V[q.tri_verts]; P = np.concatenate([T.mean(1), V, *[T[:, i] * .5 + T[:, (i + 1) % 3] * .5 for i in range(3)]]); Zs = np.arange(293.5, 312, .5)
    return Zs, np.array([np.abs(P[(abs(P[:, 2] - z) < .5) & (P[:, 1] < -15), 0]).min() for z in Zs])
def cover():
    side = load(PIECES / "t-belly-side/t_abdomen_side.stl"); Zs, xF = edge(side); zz = np.linspace(284.2, 336.6, 76)
    strip = CS([[(float(yf(z)), float(z)) for z in zz] + [(float(yf(z)) + 1.0, float(z)) for z in zz[::-1]]]); strip = strip if strip.area() > 0 else CS([[(float(yf(z)) + 1.0, float(z)) for z in zz] + [(float(yf(z)), float(z)) for z in zz[::-1]]])
    X = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0.]]); floor = strip.extrude(60).transform(X).translate((-30, 0, 0))
    half = [(0, 284.2), (16.1, 284.2), (17.3, 286.5), (18.6, 293), (18.6, 299), (17.6, 303), (16.6, 308), (15.2, 314), (16.4, 318), (17.0, 330), (17.0, 336.6), (3.4, 336.6), (2.8, 328.4), (0, 328.4)]
    def draw(p): c = CS([p]); return c if c.area() > 0 else CS([p[::-1]])
    prism = lambda c: c.extrude(60).transform(XZ).translate((0, -60, 0)); O = both(prism(draw(half))) if prism(draw(half)).volume() > 0 else None; floor = floor ^ O
    # raised lobes left and right: they carry the line of the side panels on to the belt
    xv = PI([284, 287, 290, 293, 298, 304, 313], [8.6, 11.0, 12.3, 13.0, 13.8, 14.2, 14.4]); yL = PI([284, 293, 295, 298, 306, 312], [-19.6, -20.2, -20.6, -21.6, -24.4, -26.0])
    gx, gz = np.arange(6, 20.01, .2), np.arange(284, 312.01, .2); A, B = np.meshgrid(gx, gz, indexing="ij"); face = lambda x, z: yL(z) * np.clip((z - 293.4) / 7, 0, 1) + np.maximum(yL(np.minimum(z, 293.6)), 7.58 - np.sqrt(29.6 ** 2 - x ** 2)) * (1 - np.clip((z - 293.4) / 7, 0, 1)); s = np.clip((A - xv(B)) / 1.3, 0, 1); s = s * s * (3 - 2 * s)
    top = face(A, B); F = yf(B); Y = F + .3 + s * (top - F - .3)
    n, m = A.shape; V = np.r_[np.c_[A.ravel(), Y.ravel(), B.ravel()], np.c_[A.ravel(), F.ravel() + .6, B.ravel()]]; i = np.arange(n * m).reshape(n, m); q = lambda a, b, c, d: np.r_[np.c_[a.ravel(), b.ravel(), c.ravel()], np.c_[a.ravel(), c.ravel(), d.ravel()]]; o = n * m
    T = [q(i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]), q(o + i[:-1, :-1], o + i[:-1, 1:], o + i[1:, 1:], o + i[1:, :-1])]
    for r in (i[:, 0], i[-1, :], i[::-1, -1], i[0, ::-1]): T.append(np.r_[np.c_[r[:-1], r[:-1] + o, r[1:] + o], np.c_[r[:-1], r[1:] + o, r[1:]]])
    H = mf.Manifold(mf.Mesh(V.astype(np.float32), np.concatenate(T).astype(np.uint32)))
    if H.volume() < 0: H = mf.Manifold(mf.Mesh(V.astype(np.float32), np.concatenate(T)[:, ::-1].astype(np.uint32)))
    lob = [(6, 284.2), (16.1, 284.2), (17.3, 286.5), (18.4, 293.0)] + [(float(x) - .18, float(z)) for z, x in zip(Zs, np.minimum(xF, 18.6)) if z > 293.4 and x > float(xv(min(z, 313))) + 2.0]; lob += [(6, lob[-1][1])]
    L = H ^ prism(draw(lob)); lobes = both(L)
    feet = add(*[rod(p.o - p.d * (abs(p.o[1] - float(yf(p.o[2]))) - .3), p.o, 1.75) for p in PEG]); feet = feet
    posts = both(rod((6, -30, 297.2), (6, -10, 297.2), 2.08))
    g = add(floor, feet, *[p.j.plug for p in PEG]) - posts; lobes = lobes - posts
    lead = [(float(x), float(z)) for z, x in zip(np.linspace(284.9, 297.8, 12), PI([284.9, 288.5, 292, 295, 297.8], [15.6, 16.05, 16.6, 17.2, 17.9])(np.linspace(284.9, 297.8, 12)))]
    cable = both(tube([(-x, float(min(face(x, z), yf(z) + .3)) - .15, z) for x, z in lead], .6)[0] ^ box((-30, -40, 284.2), (0, 0, 299)))
    fl = side.simplify(.03); near = add(*[fl.translate(tuple(.12 * np.array(d))) for d in ((1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]); near = both(near)
    rail = fat(frame("t_chest_core") ^ box((-18, -34, 337), (18, -15, 352)), .32); g = biggest(g - add(*[turn(rail, a) for a in np.arange(-25, 15.6, .5)]), 6.); return g - near, lobes - near, cable - near


SCREEN = [Peg("t_spine_screen", "t_chest_core", p, (0, 1, 0), s) for p, s in (((-6.6, -29.95, 353.25), (1, 0, 0)), ((6.6, -29.95, 353.25), (1, 0, 0)), ((0, -27.4, 381.6), (1, 0, 0)))]
WPEG = [Peg("t_spine_wire", "t_chest_core", p, (0, 1, 0), (0, 0, 1)) for p in ((-12.2, -34.0, 362.2), (-12.2, -34.0, 380.8))]
WIRE = [[(-19.0, -29.0, 399.6), (-15.5, -33.2, 398.2), (-11.6, -38.0, 395.0), (-8.4, -42.4, 390.2), (-5.4, -44.8, 383), (-4.3, -46.6, 375.8), (-5.4, -47.4, 369), (-7.6, -47.4, 362.8), (-9.3, -46.6, 357.0), (-10.4, -45.0, 351.6)],
        [(-17.0, -31.6, 396.4), (-13.6, -35.0, 395.2), (-9.8, -39.6, 392.0), (-6.2, -43.0, 387.4), (-3.9, -44.4, 382.2), (-2.75, -45.2, 377.8)]]
def wires():
    (a, A), (b, B) = (tube(w, .65) for w in WIRE); near = lambda Q, z: Q[np.argmin(abs(Q[:, 2] - z))]; dark = []
    for p, t in zip(WPEG, (near(A, 362.4), near(A, 385.6))): k = p.o - p.d * 1.2; dark += [p.foot(1.2, 1.6), rod(p.o - p.d * .6, t + (0, .25, 0), 1.2, .8), p.j.plug]
    dark.append(rod(near(A, 391.8) + (0, .15, 0), near(B, 391.8) + (0, .1, 0), .6, .6)); return add(a, b), add(*dark)


# ---------------------------------------------------------------- files
_STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
def painted(areas, f, less=None):
    """Union of the solids, number of the solid of each triangle in the attribute bytes."""
    a = [m.as_original() for m in areas]; g = add(*a); g = g - less if less is not None else g; g = g.simplify(.002); d = sorted(g.decompose(), key=lambda q: -q.volume()); assert sum(q.volume() > .05 for q in d) == 1, [round(q.volume(), 2) for q in d]; g = d[0]
    q = g.to_mesh(); V, T = np.asarray(q.vert_properties, np.float32)[:, :3], np.asarray(q.tri_verts); o = np.zeros(len(T), _STL); o["v"] = V[T]; num = {m.original_id(): i for i, m in enumerate(a)}
    for i, k in enumerate(q.run_original_id): o["a"][q.run_index[i] // 3:q.run_index[i + 1] // 3] = num.get(int(k), 0)
    n = np.cross(o["v"][:, 1] - o["v"][:, 0], o["v"][:, 2] - o["v"][:, 0]); o["n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); pathlib.Path(f).write_bytes(b"\0" * 80 + np.uint32(len(o)).tobytes() + o.tobytes()); return g
def reshape(tag, X, keep, old):
    """Files for frame_edits: one solid per colour to add, one tool that takes away all of the old part that the new shape does not have."""
    new = add(*X.values(), keep); d = [round(q.volume(), 2) for q in new.decompose()]; print(tag, "volume", round(new.volume()), "bodies", d); lo, hi = old.bounding_box()[:3], old.bounding_box()[3:]
    tool = J.box(tuple(np.array(lo) - 1), tuple(np.array(hi) + 1)) - new; gone = tool ^ add(*[old.translate(tuple(.05 * np.array(d))) for d in ((0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
    for k, m in X.items(): save(m, HERE / f"{tag}_{k}.stl")
    for k in ("black", "steel", "gold", "gunmetal"):                                               # the tool in pieces, so that its faces get the colour of what they lie on
        save(gone ^ fat(X[k], .04), HERE / f"{tag}_cut_{k}.stl")
    save(gone, HERE / f"{tag}_cut.stl"); return new


if __name__ == "__main__":
    U, ku, ou = upper(); L, kl, ol = lower(); nu = reshape("upper", U, ku, ou); nl = reshape("lower", L, kl, ol)
    g, lobes, cable = cover(); c = painted([cable, lobes, g], HERE / "t_spine_cover.stl"); print("cover", round(c.volume()))
    scr = load(OLD / "t_spine_screen.stl"); sw = add(*[turn(nl ^ box((-20, -50, 312), (20, 0, 340)), -a) for a in np.arange(-6, 16.1, .2)]); sw = round_fat(sw, .45)
    slot = box((-2.25, -40, 326), (2.25, -25, 338.05)); s = biggest(scr - sw - slot, 3.); save(s, HERE / "t_spine_screen.stl"); print("screen", round(scr.volume()), "->", round(s.volume()))
    w, dark = wires(); print("wire", round(painted([w, dark], HERE / "t_spine_wire.stl").volume()))
    # chest core: bosses and holes of the old piece as they are; abdomen core: three bosses for the cover
    for a, b in (("bosses", "chest_bosses"), ("holes", "chest_holes")): (HERE / f"{b}.stl").write_bytes((OLD / f"{a}.stl").read_bytes())
    B = [mf.Manifold.batch_hull([box((x - 2.1, -7.4, 292.1), (x + 2.1, -3., 296.3)), rod((x, -12.35, 294.3), (x, -6, 294.3), 2.1)]) for x in (-12.5, 12.5)] + [mf.Manifold.batch_hull([box((-8.9, -9.9, 299), (-4.6, -5.4, 305.4)), rod((-7, -12.35, 303.3), (-7, -7, 303.3), 2.1)])]
    save(add(*B), HERE / "core_bosses.stl"); save(add(*[p.j.socket_cut for p in PEG]), HERE / "core_holes.stl")
    ref = {"steel": ["gunmetal", "spine_column"], "gold": ["gold", "spine_column"], "black": ["black", "spine_insert"], "gunmetal": ["gunmetal", "spine_column"]}
    ed = lambda part, tag: dict(part=part, add=[f"{tag}_{k}.stl" for k in ref], subtract=[f"{tag}_cut_{k}.stl" for k in ref] + [f"{tag}_cut.stl"], paint={f"{tag}{c}_{k}.stl": v for c in ("", "_cut") for k, v in ref.items()} | {f"{tag}_cut.stl": ref["steel"]})
    f = HERE / "piece.json"; fin = json.loads(f.read_text(encoding="utf-8")).get("finished", False) if f.exists() else False
    f.write_text(json.dumps({"finished": fin,
        "parts": [{"name": "t_spine_cover", "file": "t_spine_cover.stl", "body": "abdomen", "copies": 1, "kind": "shell", "colour": "black", "what": "resin; dark cover 1.0 behind the lower column with raised black lobes, three split pegs into t_abdomen_core", "paint": {"wire": ["gold", "spine_hose"], "lobes": ["black", "belly_core"], "cover": ["black", "spine_insert"]}, "cover": "hides servo and frame between the side panels"},
                  {"name": "t_spine_screen", "file": "t_spine_screen.stl", "body": "chest", "copies": 1, "kind": "shell", "colour": "black", "what": "resin; dark sheet 0.95 behind the column, three split pegs into t_chest_core", "ref": "spine_insert", "cover": "hides the open frame between the back plates"},
                  {"name": "t_spine_wire", "file": "t_spine_wire.stl", "body": "chest", "copies": 2, "kind": "shell", "colour": "gold", "what": "resin, copper paint; two thin wires in one piece on dark arms, two split pegs into the rear rail", "paint": {"wire": ["gold", "spine_hose"], "arms": ["black", "spine_insert"]}}],
        "frame_edits": [ed("t_spine_upper", "upper"), ed("t_spine_lower", "lower"), {"part": "t_chest_core", "add": ["chest_bosses.stl"], "subtract": ["chest_holes.stl"]}, {"part": "t_abdomen_core", "add": ["core_bosses.stl"], "subtract": ["core_holes.stl"]}],
        "steps": [{"step": "dark cover of the lower back onto the abdomen until it clicks, before the lower spine", "parts": ["t_spine_cover"], "way_out_world": [0, -1, 0], "after": ["t_crunch_key"], "before": ["t_spine_lower"], "snap": [snap("t_spine_cover", PEG, "t_abdomen_core")]},
                  {"step": "dark screen between the rear rails until it clicks, before the upper spine", "parts": ["t_spine_screen"], "way_out_world": [0, -1, 0], "before": ["t_spine_upper"], "snap": [snap("t_spine_screen", SCREEN, "t_chest_core")]},
                  {"step": "pair of wires beside the column until it clicks", "parts": ["t_spine_wire"], "way_out_world": [0, -1, 0], "after": ["t_spine_upper"], "before": known("t_back", "t_collar"), "snap": [snap("t_spine_wire", WPEG, "t_chest_core")]}]}, indent=1), encoding="utf-8")
    measure([*PEG, *SCREEN, *WPEG], HERE)
    if "--thin" in sys.argv:
        for m, n in ((nu, "upper spine"), (nl, "lower spine"), (c, "cover"), (s, "screen")): check_thin(m, n)

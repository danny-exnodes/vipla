"""Torso frame: waist ring, abdomen (crunch servo), chest (two shoulder pitch servos, neck yaw servo), spine, side rods, shoulder drums.
    "$VIPLA_PY" frame.py [out folder]        world mm, x to the robot's right, y front, z up; middle parts whole, side parts LEFT (x < 0)
Joints come from ../../common/joints.py, all places from ../../contract/contract.json. Computer model only, nothing printed."""
import ctypes, json, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(k, "2")
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[1]; ROOT = UB.parents[2]; sys.path.insert(0, str(UB / "common"))
import manifold3d as mf, numpy as np, trimesh, joints as J
if sys.platform == "win32": ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
C = json.loads((UB / "contract/contract.json").read_text(encoding="utf-8")); CACHE = ROOT / "env/cache/upper-body/torso-frame"; LOW = ROOT / "docs/R&D/lower-body/out"
CS, ROUND, box, add, move = mf.CrossSection, mf.JoinType.Round, J.box, J.add, J.move
AX = dict(x=J.X_FROM_Z[:3], y=np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0.]]), z=np.eye(4)[:3])       # outline (y,z), (x,z), (x,y)
CR = (7.58, 323.5); PITCH = (-8.3, 374.4)                                         # crunch axis and shoulder pitch axis in (y, z)


# ---------------------------------------------------------------- shapes
def circ(u, v, r): return CS.circle(r, 48).translate((u, v))
def blob(*c): return CS.batch_hull([circ(*q) for q in c])                         # hull of circles (u, v, r)
def chain(*c):
    o = blob(*c[:2])
    for a, b in zip(c[1:], c[2:]): o += blob(a, b)
    return o
def rr(u0, u1, v0, v1, r=1.5): return CS([[(u0 + r, v0 + r), (u1 - r, v0 + r), (u1 - r, v1 - r), (u0 + r, v1 - r)]]).offset(r, ROUND, 2, 32)
def poly(p, r=2.): return CS([p]).offset(-r, ROUND, 2, 32).offset(2 * r, ROUND, 2, 32).offset(-r, ROUND, 2, 32)
def slab(ax, c, a, b, ch=.5):
    """Plate between a and b along ax, all edges broken by ch in three steps."""
    lay = [c.offset(-ch * k, ROUND, 2, 32).extrude(b - a - 2 * ch * (1 - k)).translate((0, 0, a + ch * (1 - k))) for k in (1, .5, 0)]
    return add(*lay).transform(AX[ax])
def both(m): return add(m, m.mirror((1, 0, 0)))
def tube(pts, r):
    """Round rod along points; r one number."""
    s = [mf.Manifold.sphere(r, 32).translate(tuple(map(float, p))) for p in pts]
    return add(*[mf.Manifold.batch_hull([a, b]) for a, b in zip(s, s[1:])])
def shift(*v): M = np.eye(4); M[:3, 3] = v; return M
def territory(d):
    """contract/territory-torso.stl made smaller by about d all round (common part of moved copies)."""
    f = CACHE / f"territory-{d}.stl"
    if f.exists(): t = trimesh.load(f)
    else: t = trimesh.load(UB / "contract/territory-torso.stl")
    m = mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    if not f.exists() and d:
        v = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if abs(a) + abs(b) + abs(c) in (1, 3)]
        m = mf.Manifold.batch_boolean([m.translate(tuple(float(q) for q in d * np.array(k) / np.linalg.norm(k))) for k in v], mf.OpType.Intersect); CACHE.mkdir(parents=True, exist_ok=True); mesh(m).export(f)
    return m
def mesh(m): q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts))


# ---------------------------------------------------------------- joint sets of this module
MW, MC, MS, MN = (np.array(C["flanges"][n]["matrix"] if n in C["flanges"] else C["servos"][n]["matrix"]) for n in ("waist", "t_crunch_servo", "shoulder", "neck"))
def bevel(a, c, y0, zs, x0, x1): return a - add(*[J.ext(CS([[(y0 - 1, z - q * 1), (y0 - 1, z + q * (c + 1)), (y0 + c + 1, z - q * 1)][::q]]), x0, x1) for z, q in zs])      # breaks the long edges at y0, z
FS, FN, CRA = J.flange("STS3032", "horn"), J.flange("SCS0009", "spline"), J.cradle("STS3032", "horn")
TRAY = bevel(CRA.add["body"], 1.2, -7.1, ((-7.61, 1), (19.19, -1)), -40, -5.9)
PIV = J.rear_pivot(); MP = J.at((-23.2, *CR), x=(-1, 0, 0), z=(0, 1, 0))                # rear end of the crunch axis: blind hole in the abdomen, pin and key in the chest
SM = lambda *k: J.split_pegs(*k)


def neck_cradle():
    """Cradle of the neck servo, open to the front (local -z), because the shoulder servos close both broad sides. Local frame of the servo. -> add, cut, key, bent key, matrix of the key"""
    s, n = J.SERVO["SCS0009"], J.numbers("SCS0009", "spline"); t, h, (z0, z1), top = s["tip"], s["h"], s["z"], s["case"] - s["tip"]
    K = J.slide_key(2 * h + 1.6, 16., 1.2); F = np.array([[0, 0, 1, -t], [0, 1, 0, 0], [-1, 0, 0, z0 - .05], [0, 0, 0, 1.]]); xa, xb = top + .1, n["contact"] - .25
    up = lambda r, a, b, z=0.: add(J.cyl(r, a, b, 0, z), box((a, -r, z - 40), (b, r, z)))
    a = add(box((-t, -h - 2.1, z0 - 2.1), (xa, h + 2.1, z1 + 1.9)), J.cyl(n["house"], xa - 1.5, xb) ^ box((-40, -40, 0), (40, 40, 40)), box((xa - 1.5, -n["house"], -4.2), (xb, n["house"], .1)) ^ J.cyl(13.1, xa - 1.5, xb))
    c = add(box((-t - 5, -h - .1, -40), (xa, h + .1, z1 + .1)), box((s["ear"][0] - t - .1, -s["ear_h"] - .1, -40), (s["ear"][1] - t + .1, s["ear_h"] + .1, s["ear_z"][1] + .1)), move(K.cut["body"], F),
            up(n["skirt"] + .15, n["back"] - .3, n["step"] + .1), up(n["plate"] + .15, n["back"], xb + 1), *[up(r + .15, xa - .1, x - t + .2, z) for z, r, x in s["front"]], up(s["shaft"] / 2 + .3, xa - .1, n["back"]))
    return a, c, move(K.parts["key"], F), move(K.bent["key"], F), K


def waist_ring():
    """Holds horn and flange on the waist servo. Open to the rear: horn and flange slide in sideways, then all go down together; two legs snap under the ledge of pelvis_frame."""
    y = 7.58; z = lambda r, a, b, yy=y: mf.Manifold.cylinder(b - a, r, r, 96).translate((0, yy, a)); rear = lambda r, a, b: add(z(r, a, b), box((-r, -40, a), (r, y, b)))
    ring = z(13.37, 284., 290.65) - add(rear(12.17, 287.2, 289.6), rear(11.22, 289.5, 291), rear(7., 283, 288) ^ box((-7, 0.5, 280), (7, 40, 290)), box((-5.3, -40, 283), (5.3, y, 288)), box((-20, -40, 287.2), (20, 3.7, 291)))
    leg = lambda q: add(*[slab("y", CS([[(s * 7.4, 284.6), (s * 8.4, 284.6), (s * (8.4 - q), 277.8), (s * (9.2 - q), 277.8), (s * (8.5 - q), 276.7), (s * (7.4 - q), 276.7)][::-s]]), 4., 14., .15) for s in (1, -1)])
    tabs = both(add(*[slab("z", rr(8.5, 10.9, a, b, .8), 284., 286.6, .2) for a, b in ((-3.5, 1.), (15., 20.8))], *[slab("z", rr(8.9, 10.9, a, b, .5), 282.4, 285., .2) for a, b in ((-3.5, -1.8), (19.1, 20.8))]))      # stand behind and in front of the pelvis walls (y -1.6 to 18.9), else the ring could slide forward off the flange
    return add(ring, tabs, leg(0)), add(ring, tabs, leg(.55))


# ---------------------------------------------------------------- abdomen
def abdomen(T):
    keel = poly([(14, 291), (30, 291), (33, 296), (33.5, 306), (33, 315), (29, 323.5), (14, 323.5)]) - add2(blob((20, 301, 2), (28.5, 300, 2), (29, 305, 2), (20, 306, 2)), blob((20, 313.5, 2.), (28.5, 312.5, 2.), (26.5, 318.5, 2), (20, 319, 2)))
    base = CS.batch_hull([circ(s * u, v, r) for s in (1, -1) for u, v, r in ((22, 4, 4.5), (21, 18, 4.5), (9, 29, 3.5), (8, -5.5, 4.5))]) - add2(*[blob((s * 17.5, 5, 2.4), (s * 21.5, 7, 2.4), (s * 20, 16, 2.4), (s * 17.5, 16, 2.4)) for s in (1, -1)])
    side = blob((5.5, 298.8, 3), (21, 298.6, 3), (20, 311.5, 3), (8, 311.5, 3)); hub = circ(13.7, 304.8, 4.4)
    ring = side - (side.offset(-2.4, ROUND, 2, 32) - hub - chain((6, 299, 1), (13.7, 304.8, 1), (20, 311, 1)) - chain((20.5, 299, 1), (13.7, 304.8, 1), (8, 311, 1)))
    s = add(slab("z", base, 290.95, 293.8),
            both(slab("x", keel, 8.4, 10.5)), slab("y", rr(-10, 10, 299.2, 302.2, 1.2), 29.5, 33.2), slab("y", rr(-10, 10, 308.2, 311.4, 1.2), 29.5, 33.4), slab("y", rr(-10, 10, 319.5, 322.5, 1.2), 25.5, 29.5),
            slab("y", rr(-22.4, 16.85, 304.3, 331.1, 3.5), 13.7, 16.4) - add(*[slab("y", rr(a, b, z, z + 5.2, 1.4), 15.2, 20, .2) for a, b in ((-18.5, -11.8), (-7., 7.), (11.8, 14.8)) for z in (311., 317.6, 324.2)]), both(slab("y", rr(7.6, 14, 291, 307, 1.), 13.7, 16.4)),
            both(slab("x", rr(-.4, 15, 291, 306, 1.5) - blob((5, 298, 2.4), (9.5, 298, 2.4), (9.5, 301, 1.4), (5, 301, 1.4)), 12., 14.)),
            both(slab("x", ring, 29., 31.2)), both(slab("x", circ(13.7, 304.8, 2.4), 28.6, 31.8)),
            both(slab("y", chain((21.5, 292.4, 1.4), (26, 294., 1.4), (29.9, 298.6, 1.)), 7., 18.)),
            both(slab("z", chain((9.5, 28.5, 2.3), (20, 24.5, 2.3), (28.4, 18.5, 2.3)), 310.2, 313.6)),
            *[both(J.cyl(2.2, -31.2, -26.2, *p)) for r in RODS for p in r[:2]],
            slab("y", rr(-9, 9, 291, 300.2, 1.5), -10., -5.)) ^ T
    s = add(s, move(TRAY, MC), move(FS.add["module"], MW)) - move(CRA.cut["body"], MC)
    s = add(s, move(PIV.add["body"], MP), slab("x", blob((*CR, 3.6), (14.5, 323.5, 1.9), (14.5, 326, 1.9)), -22.4, -18.4)) - move(PIV.cut["body"], MP)
    s -= add(move(FS.cut["module"], MW), box((-7.2, 7.58, 295.3), (7.2, 60, 299.)), box((-6.7, .9, 295.3), (6.7, 14.3, 299.9)), tube([(0, -14, 285), (0, -14, 301)], 2.45), J.move(SM(12., 2., 4.).cut["host"], SPL))
    return s - both(add(*[rod_pegs(r).cut["host"].transform(rod_at(r)[:3]) for r in RODS]))
def add2(*c):
    o = c[0]
    for q in c[1:]: o = o + q
    return o


# side rods on the outer face of the side plates: lower and upper foot (y, z), overshoot of the line, radius, name
RODS = [((7.4, 298.8), (9., 311.), "rod"), ((19.4, 298.6), (17., 311.), "piston")]
OUT = -31.2                                                                       # outer face of the left side plate
def rod_at(r): a, b = np.array(r[0]), np.array(r[1]); return J.at((OUT - .05, *a), x=(1, 0, 0), z=(0, *(b - a)))
def rod_pegs(r): return SM(float(np.linalg.norm(np.subtract(r[1], r[0]))), 2., 4.)
def rod(r):
    a, b = np.array(r[0]), np.array(r[1]); u = (b - a) / np.linalg.norm(b - a); P = lambda t: (OUT - 2.1, *(a + u * t)); L = np.linalg.norm(b - a); M = rod_at(r); q = rod_pegs(r)
    feet = add(*[J.cyl(1.9, OUT - 2.1, OUT - .05, *(a + u * t)) for t in (0, L)])
    s = add(tube([P(-2.2), P(L + (8.4 if r[2] == "rod" else 10.9))], 1.1 if r[2] == "rod" else 1.0), feet, tube([P(-1.6), P(1.6)], 1.6), tube([P(L - 1.6), P(L + 1.6)], 1.6), *([tube([P(3.6), P(L - 2.6)], 1.9)] if r[2] == "piston" else []))
    s ^= box((-60, -60, 0), (OUT - .05, 60, 500))
    return add(s, move(q.parts["pegs"], M)), add(s, move(q.bent["pegs"], M)), q, M


# ---------------------------------------------------------------- chest
EARS = [((5., 383.), (1., 381.)), ((-26., 385.), (-19., 381.)), ((8.5, 360.5), (6., 372.)), ((-28.3, 362.6), (-23., 372.))]       # feet of the drum on the front ring of the shoulder cradle (y, z), and where they grow from
DRUM = [(0, 1), (2, 3)]
def drum_at(i): a, b = (np.array(EARS[k][0]) for k in DRUM[i]); return J.at((-41.4, *a), x=(1, 0, 0), z=(0, *(b - a))), SM(float(np.linalg.norm(b - a)), 2., 4.)
def drum(T):
    side = T.transform(np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0.]])).slice(-42.).simplify(.05)                 # outline of the chest at the shoulder
    d = (circ(*PITCH, 33.) ^ side).offset(-3, ROUND, 2, 48).simplify(.05).offset(3, ROUND, 2, 48).simplify(.02); hole = circ(*PITCH, 13.75) + rr(PITCH[0] - 13.75, PITCH[0] + 13.75, 367., 376., .3); pock = CS()
    for k in range(12): a = np.radians(15 + 30 * k); pock += chain(*[(PITCH[0] + r * np.cos(a), PITCH[1] + r * np.sin(a), w) for r, w in ((18.6, 1.4), (27.5, 3.))])
    s = slab("x", d - hole, -44., -41.4, .4) - slab("x", (pock ^ d.offset(-2.4, ROUND, 2, 48)).offset(-.4, ROUND, 2, 32).offset(.4, ROUND, 2, 32), -45., -42.7, .1) - J.cyl(2.7, -50, -40, -25., 356.); q = [drum_at(i) for i in (0, 1)]
    full = lambda key: add(s, *[move(getattr(p, key)["pegs"], M) for M, p in q])
    return tuple(max(full(k).decompose(), key=lambda m: m.volume()) for k in ("parts", "bent"))
RAILS = [347., 376.]                                                              # heights of the spine feet on the rear rails
def spine_at(z): return J.at((-12.1, -31.05, z), x=(0, 1, 0), z=(1, 0, 0)), SM(24.2, 2., 4.)
SPL = J.at((-6., -10.05, 297.2), x=(0, 1, 0), z=(1, 0, 0))                           # feet of the lower spine on the abdomen
def chest(T):
    rib = poly([(.3, 339), (30, 341), (36.5, 346), (37, 360), (33, 367.5), (8.6, 377), (8.6, 383), (.3, 383)]) - blob((5.5, 349, 2.), (15, 348.5, 2.), (15, 365, 2.), (5.5, 369, 2.)) - blob((21, 349, 2.), (30.5, 350.5, 2.), (31, 359, 2.), (21, 363, 2.))
    up = chain((8.2, 342, 3.6), (5.2, 360, 3.2), (2.4, 376, 3.4), (2.4, 379.5, 3.4))
    s = add(slab("x", rr(4.3, 13.6, 338.8, 345.4, 2.5), -39., 39.), both(slab("x", circ(8.9, 342, 5.), 36., 39.6)), both(slab("x", up, 19.2, 23.6)), both(slab("x", rib, 8.15, 10.4)),
            slab("z", rr(-36, 36, -27.4, -.7, 4) - both2(rr(14, 31.5, -22.5, -6, 3)), 380.4, 382.8),
            *[both(slab("x", chain((*e, 3.), (*g, 2.8)), -41.35, -36.3)) for e, g in EARS]) ^ T
    arm = lambda r: blob((8.2, 323.5, r), (8.6, 341, 6.1))
    M = shift(*[0, 0, 0]); s = add(s, slab("x", arm(5.6), 17.15, 21.5), slab("x", arm(5.6), -27.9, -23.35), move(FS.add["module"], MC), move(PIV.add["lug"], MP), both(move(TRAY, MS)))
    a, c, *_ = neck_cradle(); s = add(s, move(a, MN)) - both(move(CRA.cut["body"], MS)) - move(c, MN)
    s -= both(box((-10.4, -26.45, 360), (-9.7, -1.74, 368.45)))                                # lips of the shoulder grooves shortened: the 19.7 mm key is free after 19.2 mm and passes the other key
    s = add(s, (add(slab("y", rr(-10.4, 10.4, 346., 366., 3) - rr(-5.5, 5.5, 350., 362., 2.5), 34.4, 37.), both(slab("x", rr(-30.5, 6, 338.8, 345.2, 2) - rr(-24, -14.5, 340.6, 343.4, 1.3) - rr(-11, -1.5, 340.6, 343.4, 1.3), 8.15, 9.75, .3)), both(slab("y", rr(10.1, 14.2, 338.8, 382.8, 1.5), -31., -26.9)), both(slab("y", rr(8.15, 14.2, 338.8, 344.6, 1.5), -31., -26.4)), slab("y", rr(-14.2, 14.2, 352., 355.2, 1.4), -30.7, -27.2)) ^ T))
    for z in RAILS: m, p = spine_at(z); s = add(s, both(slab("y", circ(12.1, z, 2.6), -31., -26.))) - move(p.cut["host"], m)
    s -= add(move(FS.cut["module"], MC), move(PIV.cut["lug"], MP), both(add(*[move(p.cut["host"], m) for m, p in map(drum_at, (0, 1))])))
    return s
def both2(c): return c + c.mirror((1, 0))
def spine(pts, zs, feet, wide=8.):
    """Column with vertebrae and feet. feet: [(matrix, pegs, half width of the foot row, depth to the column)]"""
    P = np.array(pts, float); at = lambda z: float(np.interp(z, P[:, 2], P[:, 1])); s = [tube(pts, 1.7)]
    for z in zs: y = at(z); s.append(slab("z", CS.batch_hull([circ(0, y - .6, 2.6), circ(wide, y + 3.4, .9)]) + CS.batch_hull([circ(0, y - .6, 2.6), circ(-wide, y + 3.4, .9)]), z - .9, z + .9, .3))
    bent = list(s)
    for m, p, w, yf in feet:
        z = m[2, 3]; y = at(z); q = add(both(slab("y", rr(w - 2.2, w + 2.2, z - 2.2, z + 2.2, .8), yf - 3., yf, .3)), slab("z", chain((-w, yf - 1.8, 1.2), (-w + 5.2, y + 2.2, 1.4), (0, y, 2.4), (w - 5.2, y + 2.2, 1.4), (w, yf - 1.8, 1.2)), z - 1.6, z + 1.6, .4))
        s += [q, move(p.parts["pegs"], m)]; bent += [q, move(p.bent["pegs"], m)]
    return add(*s), add(*bent)


# ---------------------------------------------------------------- module
def build():
    T = territory(2.2); Td = territory(1.5); P, bent = {}, {}
    def put(name, solid, body, what, copies=1, colour="black", ref="", b=None): P[name] = dict(m=solid, body=body, what=what, copies=copies, colour=colour, ref=ref); bent[name] = b
    def flange(tag, F, M, body, module_side, copies=1, horn=True, own_horn=True):
        q = {k: move(v, M) for k, v in F.parts.items()}; put(f"t_{tag}_flange", q["flange"], body, "resin; turns with the servo, held by the front ring behind a lip", copies, "gunmetal")
        if horn: put(f"t_{tag}_wires", q["horn_pins"], body, "steel; four pins 1.6 mm through horn and flange", copies, "gunmetal")
        if horn and own_horn: put(f"t_{tag}_horn", q["horn"], body, "aluminium; metal horn 18 x 2 of the servo", copies, "gunmetal")
        if module_side:
            for k, w in (("pin_3", "steel; plain pin 3 mm, sits in the module"), ("pin_2", "steel; plain pin 2 mm, sits in the module"), ("lock_ring", "resin; quarter-turn lock with click"), ("cover_disc", "resin; seats only on a closed lock")):
                put(f"t_{tag}_{k}", q[k], module_side, w, copies, "gunmetal", b=move(F.bent[k], M) if k in F.bent else None)
    r, rb = waist_ring(); put("t_waist_ring", r, "pelvis", "resin; holds horn and flange on the waist servo, two legs snap under pelvis_frame", b=rb)
    flange("waist", FS, MW, "abdomen", "abdomen", own_horn=False); flange("crunch", FS, MC, "chest", "chest"); flange("shoulder", FS, MS, "shoulder", None, 2); flange("neck", FN, MN, "neck", None, horn=False)
    put("t_abdomen_core", abdomen(T), "abdomen", "resin, one piece; cradle of the crunch servo, keel for the belly plates, side plates for panels and rods", ref="belly_core")
    put("t_chest_core", chest(T), "chest", "resin, one piece; two shoulder cradles, neck cradle, two arms to the crunch axis, sternum, rear rails")
    put("t_crunch_servo", move(J.servo("STS3032"), MC), "abdomen", "Feetech STS3032, uncut"); put("t_crunch_key", move(CRA.parts["key"], MC), "abdomen", "resin; slide key over the case, clicks", b=move(CRA.bent["key"], MC))
    put("t_crunch_pin", move(PIV.parts["pin"], MP), "chest", "steel; plain pin 4 x 7, rear end of the crunch axis", colour="gunmetal"); put("t_crunch_pin_key", move(PIV.parts["key"], MP), "chest", "resin; slide key over the pin, clicks", b=move(PIV.bent["key"], MP))
    put("t_shoulder_pitch_servo", move(J.servo("STS3032"), MS), "chest", "Feetech STS3032, uncut", 2); put("t_shoulder_key", move(CRA.parts["key"], MS), "chest", "resin; slide key over the case, clicks", 2, b=move(CRA.bent["key"], MS))
    _, _, k, kb, _ = neck_cradle(); put("t_neck_yaw_servo", move(J.servo("SCS0009"), MN), "chest", "Feetech SCS0009, uncut"); put("t_neck_key", move(k, MN), "chest", "resin; slide key in front of the case, clicks", b=move(kb, MN))
    d, db = drum(Td); put("t_drum", d, "chest", "resin; ribbed disc round the shoulder axis, visible behind the shoulder; four split pegs", 2, "black", "armhole_liner", db)
    s, sb = spine([(0, -35.8, 325.5), (0, -40, 335), (0, -43.3, 347), (0, -45, 360), (0, -43, 376), (0, -39.5, 389)], (328.5, 334.7, 341, 353, 359, 365, 370.5, 382, 388), [(*spine_at(z), 12.1, -31.05) for z in RAILS]); put("t_spine_upper", s, "chest", "resin; column with vertebrae, visible between the back plates; four split pegs", colour="gunmetal", ref="spine_column", b=sb)
    s, sb = spine([(0, -20.3, 294), (0, -22, 303), (0, -24.5, 311), (0, -27.6, 318.5)], (303, 308.8, 314.6), [(SPL, SM(12., 2., 4.), 6., -10.05)], 7.); hole = tube([(0, -14, 285), (0, -14, 330)], 2.45); put("t_spine_lower", s - hole, "abdomen", "resin; lower end of the spine; two split pegs", colour="gunmetal", ref="spine_column", b=sb - hole)
    for r in RODS: s, sb, *_ = rod(r); put(f"t_side_{r[2]}", s, "abdomen", "resin; visible " + ("rod" if r[2] == "rod" else "piston") + " on the side plate; two split pegs", 2, "gunmetal", "side_rod" if r[2] == "rod" else "side_piston_body", sb)
    return P, bent


STUBS = ["pelvis_frame", "waist_servo", "waist_key", "rear_plate", "front_cover", "belt_white", "belt_gold", "belt_liner"]
def save(P, out):
    (out / "stl").mkdir(parents=True, exist_ok=True); low = {p["name"]: p for p in json.loads((LOW / "manifest.json").read_text(encoding="utf-8"))["parts"]}; rows = []
    def write(name, data): t = out / (name + ".tmp"); t.write_bytes(data); os.replace(t, out / name)
    for n, p in P.items():
        write(f"stl/{n}.stl", mesh(p["m"]).export(file_type="stl")); rows.append(dict(name=n, file=f"{n}.stl", copies=p["copies"], kind="frame", module="torso", colour=p["colour"], what=p["what"], **({"ref": p["ref"]} if p["ref"] else {})))
    for n in ["waist_horn", *STUBS]:
        write(f"stl/{n}.stl", (LOW / "stl" / low[n]["file"]).read_bytes()); q = {k: low[n][k] for k in ("name", "file", "copies", "kind", "colour", "what")}
        rows.append(dict(q, module="hip", **({} if n == "waist_horn" else {"stub": True})))                      # the horn is no stand-in: same file as in lower-body, merge.py keeps it once, but its step here must stay
    js = lambda name, d: write(name, json.dumps(d, indent=1).encode())
    js("manifest.json", dict(parts=rows, press_fits=[["waist_horn", "t_waist_wires", 16.5], ["waist_horn", "waist_servo", 4.1], ["pelvis_frame", "rear_plate", .3], ["pelvis_frame", "front_cover", .3]]))
    J4 = {j: {k: v for k, v in C["joints"][j].items() if k in ("parent", "child", "point", "axis", "servo")} for j in ("waist_yaw", "crunch", "neck_yaw", "shoulder_pitch")}
    B = {b: dict(parts=[n for n, p in P.items() if p["body"] == b]) for b in ("pelvis", "abdomen", "chest", "neck", "shoulder")}; B["pelvis"]["parts"] += STUBS; B["abdomen"]["parts"].append("waist_horn")
    js("kinematics.json", dict(joints=J4, bodies=B, limits_deg={j: C["limits_deg"][j] for j in J4}, sides=dict(middle=[r["name"] for r in rows if r["copies"] == 1])))
    js("build-order.json", order(P)); js("bosses.json", bosses(P)); return rows


# ---------------------------------------------------------------- build order
def order(P):
    turn, S, L = [J.turned(a) for a in range(0, 91, 5)], [], lambda M, q: (M @ q @ np.linalg.inv(M))
    W = lambda M, qs: [L(M, q) for q in qs]                                          # local places -> world
    def st(group, text, parts, way=None, path=None, snap=(), against=None, **k): S.append(dict(group=group, step=text, parts=parts, **(dict(way_out_world=[float(v) for v in way]) if way is not None else dict(path=[np.asarray(p, float).round(7).tolist() for p in path])), **({"snap": list(snap)} if snap else {}), **({"against": list(against)} if against is not None else {}), **k))
    def hook(part, host, text, bend, strain): return dict(part=part, hook=text, bend_mm=bend, strain_percent=strain, overlap_between=[[part, host]])
    def of(s, part, name, host): b = next(b for b in s.bends if b["part"] == part); return hook(name, host, b["hook"], b["bend_mm"], b["strain_percent"])
    def ring(tag, M, host, against, out):
        """Lock ring and cover disc: a quarter turn, lift by `out[0]` along the axis, then the world shifts after it."""
        lift = [J.turned(90, x) for x in (1., 2., out[0])]; far = [shift(*v) @ L(M, lift[-1]) for v in out[1:]]
        st("frame", f"{tag} lock ring in, a quarter turn until it clicks", [f"t_{tag}_lock_ring"], path=W(M, turn + lift) + far, snap=[of(FS, "lock_ring", f"t_{tag}_lock_ring", host)], against=against)
        st("frame", f"{tag} cover disc; goes in only on a closed lock", [f"t_{tag}_cover_disc"], path=W(M, [J.turned(0), J.turned(0, 1.), J.turned(0, out[0])]) + [shift(*v) @ L(M, J.turned(0, out[0])) for v in out[1:]], snap=[of(FS, "cover_disc", f"t_{tag}_cover_disc", host)], against=against + [f"t_{tag}_lock_ring"])
    def flange(tag, servo, M, horn, horned=True):
        g = [f"t_{tag}_flange"]
        if horned: g += [horn, f"t_{tag}_wires"]; st("frame", f"{tag} horn and four wires into the flange", g[1:], way=-M[:3, 0], against=g[:1])
        if servo: st("frame", f"{tag} flange onto the spline of the servo", g, way=M[:3, 0], against=[servo]); g = [servo, *g]
        return g
    core, ab = "t_chest_core", "t_abdomen_core"; pegs = lambda part, host, n, p: [hook(part, host, f"{n} split pegs", p.bends[0]["bend_mm"], p.bends[0]["strain_percent"])]
    # chest on the bench: the core is the base
    neck = flange("neck", "t_neck_yaw_servo", MN, None, False); st("frame", "neck servo with flange from the front into its cradle", neck, way=(0, 1, 0), against=[core])
    st("frame", "neck key from below until it clicks", ["t_neck_key"], path=[shift(0, 0, 0), shift(0, 0, -17), shift(0, -60, -17)], snap=[hook("t_neck_key", core, "two side tongues of the slide key", .32, .22)], against=[core, *neck])
    sh = flange("shoulder", "t_shoulder_pitch_servo", MS, "t_shoulder_horn"); done = [core, *neck, "t_neck_key"]
    st("frame", "shoulder servo with horn, wires and flange from below into its cradle", sh, path=[shift(0, 0, 0), shift(0, 0, -25.8), shift(-70, 0, -25.8)], against=done)
    st("frame", "shoulder key from the middle of the chest until it clicks", ["t_shoulder_key"], path=[shift(0, 0, 0), shift(19.2, 0, 0), shift(19.2, 0, -11), shift(-80, 0, -11)], snap=[of(CRA, "key", "t_shoulder_key", core)], against=done + sh + ["R_" + n for n in (*sh, "t_shoulder_key")])
    done += sh + ["t_shoulder_key"]; done += ["R_" + n for n in (*sh, "t_shoulder_key")]
    m, p = drum_at(0); st("frame", "ribbed disc over the front ring, four split pegs", ["t_drum"], way=(-1, 0, 0), snap=pegs("t_drum", core, "four", p), against=done); done += ["t_drum", "R_t_drum"]
    cr = flange("crunch", "t_crunch_servo", MC, "t_crunch_horn"); st("frame", "steel pins 3 and 2 mm into the right arm of the chest", ["t_crunch_pin_3", "t_crunch_pin_2"], path=[shift(0, 0, 0), shift(-5.5, 0, 0), shift(-5.5, 0, -80)], against=[core])
    pins = ["t_crunch_pin_3", "t_crunch_pin_2"]; st("frame", "crunch servo with horn, wires and flange onto the right arm of the chest", cr, path=[shift(0, 0, 0), shift(-4.7, 0, 0), shift(-4.7, 0, -80)], against=done + pins); done += pins + cr
    ring("crunch", MC, core, done, [8., (60, 0, 0)]); done += ["t_crunch_lock_ring", "t_crunch_cover_disc"]
    # abdomen with its waist pins onto the servo that hangs on the chest
    wp = ["t_waist_pin_3", "t_waist_pin_2"]; st("frame", "steel pins 3 and 2 mm into the abdomen", wp, way=(0, 0, -1), against=[ab])
    rods = []
    for r in RODS: n = f"t_side_{r[2]}"; st("frame", f"side {r[2]} onto the side plate, two split pegs", [n], way=(-1, 0, 0), snap=pegs(n, ab, "two", rod_pegs(r)), against=[ab, *rods]); rods += [n, "R_" + n]
    A = [ab, *wp, *rods]; st("frame", "abdomen from the front over the crunch servo", [ab, *wp, *[n for n in rods if n[:2] != "R_"]], way=(0, 1, 0), against=done)
    done += A
    st("frame", "steel pin into the rear end of the crunch axis", ["t_crunch_pin"], way=(-1, 0, 0), against=done); done += ["t_crunch_pin"]
    st("frame", "key over the pin from the rear until it clicks", ["t_crunch_pin_key"], way=(0, -1, 0), snap=[of(PIV, "key", "t_crunch_pin_key", core)], against=done); done += ["t_crunch_pin_key"]
    st("frame", "key over the crunch servo from the left until it clicks", ["t_crunch_key"], way=(-1, 0, 0), snap=[of(CRA, "key", "t_crunch_key", ab)], against=done); done += ["t_crunch_key"]
    st("frame", "lower spine onto the abdomen, two split pegs", ["t_spine_lower"], way=(0, -1, 0), snap=pegs("t_spine_lower", ab, "two", SM(12., 2., 4.)), against=done); done += ["t_spine_lower"]
    st("frame", "upper spine onto the rear rails, four split pegs", ["t_spine_upper"], way=(0, -1, 0), snap=pegs("t_spine_upper", core, "four", p), against=done); done += ["t_spine_upper"]
    # waist
    g = flange("waist", None, MW, "waist_horn"); st("frame", "waist flange with horn from the rear into the waist ring", g, way=(0, -1, 0), against=["t_waist_ring"])
    st("frame", "waist ring with horn and flange down onto the waist servo, two legs snap under the ledge", [*g, "t_waist_ring"], way=(0, 0, 1), snap=[hook("t_waist_ring", "pelvis_frame", "two legs", .55, WAIST_STRAIN)])
    st("frame", "torso down onto the waist flange", [n for n in done if n[:2] != "R_"], way=(0, 0, 1), plug_in=True, against=["t_waist_ring", *g, *STUBS, "R_belt_white", "R_belt_gold", "R_belt_liner"])      # named, because the right parts travel with it
    pel = ["t_waist_ring", *g]; ring("waist", MW, ab, done + pel, [3.45, (0, 70, 0)])
    return dict(plug_in=dict(step="torso down onto the waist flange", way_out_world=[0, 0, 1]), parts_not_placed=[], order=S)
WAIST_STRAIN = round(J.cantilever(.55, 1., 6.2), 2)


# ---------------------------------------------------------------- places for armour
WIRES = [tube([(0, -14, 293), (0, -14, 312), (0, -18, 320)], 2.25), tube([(0, -20, 327), (0, -33, 350), (0, -33, 385), (0, -27, 397)], 2.25), tube([(0, -33, 358), (-22, -34, 356), (-41, -25, 356)], 2.25)]
# armour part: [(name, body, a point on the line, direction)]; x < 0 means there is a twin at +x. The foot is where the line meets the core, coming from outside.
PLACES = {
    "chest_front": [("sternum_top", "chest", (-7.9, 0, 363.6), "+y"), ("sternum_low", "chest", (-7.9, 0, 348.4), "+y"), ("bar_front", "chest", (-31, 0, 342), "+y"), ("upright_front", "chest", (-21.4, 0, 361), "+y")],
    "back_plate": [("cradle_rear_in", "chest", (-18, 0, 374), "-y"), ("cradle_rear_out", "chest", (-27.5, 0, 374), "-y"), ("rail_low", "chest", (-12.1, 0, 341.2), "-y"), ("rail_mid", "chest", (-12.1, 0, 362), "-y")],
    "collar": [("deck_rear", "chest", (-12.5, -23.5, 0), "+z"), ("shoulder_ring_top", "chest", (-38.6, -8.3, 0), "+z"), ("deck_side", "chest", (-33.6, -14, 0), "+z")],
    "side_badge": [("bar_end", "chest", (0, 8.9, 342), "-x"), ("bar_front_out", "chest", (-36.8, 0, 342), "+y")],
    "centre_insert": [("sternum_mid", "chest", (-8., 0, 356), "+y"), ("sternum_axis_top", "chest", (0, 0, 364), "+y"), ("sternum_axis_low", "chest", (0, 0, 348), "+y")],
    "flank": [("rail_side_low", "chest", (0, -29, 343), "-x"), ("bar_end", "chest", (0, 8.9, 342), "-x")],
    "belly_plate_1": [("keel_top_axis", "abdomen", (0, 0, 321), "+y"), ("keel_top", "abdomen", (-9.45, 0, 316.5), "+y")],
    "belly_plate_2": [("keel_mid_axis", "abdomen", (0, 0, 309.8), "+y"), ("keel_mid", "abdomen", (-9.45, 0, 306), "+y")],
    "belly_plate_3": [("keel_low_axis", "abdomen", (0, 0, 300.7), "+y"), ("keel_low", "abdomen", (-9.45, 0, 294.6), "+y")],
    "abdomen_side": [("side_disc", "abdomen", (0, 13.7, 304.8), "-x"), ("side_rear_low", "abdomen", (-30.1, 0, 298.8), "-y"), ("side_rear_top", "abdomen", (-30.1, 0, 311.5), "-y")],
    "spine_insert": [("rear_bar_mid", "chest", (-7.4, 0, 352.9), "-y", 5.), ("deck_edge", "chest", (-7.4, 0, 381.6), "-y", 5.)]}
def bosses(P, r=2.2):
    """Feet for armour, found on the solids. A boss of radius r from the foot to 1.2 mm under the skin must be clear of all other parts, of the wire channels and, over the crunch range, of the other body."""
    Z = mesh(territory(0)); core = {b: mesh(P[f"t_{b}_core"]["m"]) for b in ("chest", "abdomen")}; allp = [(n, p["body"], q) for n, p in P.items() for q in ([p["m"], p["m"].mirror((1, 0, 0))] if p["copies"] == 2 else [p["m"]])]
    allp += [("wire channel", "abdomen", WIRES[0]), ("wire channel", "chest", WIRES[1]), ("wire channel", "chest", both(WIRES[2]))]
    turn = lambda m, a: m.translate((0, -CR[0], -CR[1])).rotate((a, 0, 0)).translate((0, *CR)); rows = []
    for part, places in PLACES.items():
        for name, body, p, d, *most in places:
            k, s = "xyz".index(d[1]), 1 if d[0] == "+" else -1; D = np.zeros(3); D[k] = s; o = np.array(p, float); o[k] = s * (90. if k < 2 else 500.); D += 0.
            hit = lambda m: np.sort((np.reshape(m.ray.intersects_location([o + 1e-3], [-D])[0], (-1, 3))[:, k] - o[k]) * -s)        # distances from outside inwards
            h, skin = hit(core[body]), hit(Z)
            if len(h) < 2: raise SystemExit(f"no frame at the place {part} {name}")
            foot = o - D * h[0]; free = h[0] - skin[skin < h[0]].max() if (skin < h[0]).any() else 0.; L = min([free - 1.2, *most])
            hit_by = []
            if L > .3:
                M = J.at(foot, x=D, z=(0, 0, 1) if k != 2 else (0, 1, 0)); c = J.move(J.cyl(r, .08, L), M); other = {n for n, _, _ in allp}
                for n, b, q in allp:
                    if n == f"t_{body}_core": q = q - J.move(J.cyl(r + .3, -5, 1.8), M)
                    for a in ((0,) if b in (body, "neck", "shoulder", "pelvis") else (-25, -18, -10, 0, 8, 15)):
                        if (turn(c, a if body == "chest" else -a) ^ q).volume() > .05: hit_by.append(f"{n} at crunch {a}" if a else n); break
            rows.append(dict(armour=part, name=name, body=body, part=f"t_{body}_core", point=(foot).round(2).tolist(), direction=D.tolist(), twin_at_plus_x=bool(foot[0] < -.1), free_to_skin_mm=round(float(free), 1), boss_length_mm=round(float(max(L, 0)), 1), depth_of_frame_mm=round(float(h[1] - h[0]), 1), clear=bool(not hit_by and L > .3), **({"in_the_way": hit_by} if hit_by else {})))
    return dict(note=f"Feet for armour bosses on the frame, straight pose, world mm, LEFT side; twin_at_plus_x: the same place mirrored. A boss of radius {r} fits from the foot to 1.2 mm under the contract surface; clear = nothing of this module, no wire channel and (crunch -25..15) not the other body is in the way. depth_of_frame_mm of 4.3 or more takes a small split peg without a boss. Computer model only.", places=rows)


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent / "out"
    P, bent = build(); save(P, out); Z = territory(0)
    for i, w in enumerate(WIRES):
        for n, p in P.items():
            if (v := (w ^ p["m"]).volume()) > .01: print(f"WIRE {'belly spine arm'.split()[i]} runs through {n}: {v:.1f} mm3")
    for n, p in P.items():
        m = p["m"]; o = (m - Z).volume(); print(f"{n:24s} {p['body']:9s} {m.volume():9.1f} mm3  pieces {len(m.decompose())}  outside territory {o:7.2f}  {[round(v, 1) for v in m.bounding_box()]}")

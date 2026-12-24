"""Common joints of the upper body: servo flange with quarter-turn lock, servo cradle with slide key, pin bearing, pegs. No screws, no glue.
Every function returns a Set in one local frame, mm: axis = +x outward, x = 0 = tip of the servo spline (servo sets) or the face that is named. Angles in the y-z plane, from +y to +z.
    s = joints.flange("SCS0009"); solid = s.parts["flange"]; module = module + s.add["module"] - s.cut["module"]; world = joints.move(solid, M)
Sizes and strains: sizes.json (written by proof.py). Computer model only, nothing printed."""
import dataclasses, math, pathlib, sys
import manifold3d as mf, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from wb import joints as W                                                      # the frozen peg library, z = plug direction

AIR, GAP, FIT = .05, .3, .1                                                      # peg in hole per side; to moving parts; running fit per side
X_FROM_Z = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])    # library frame (z = plug way) -> x


@dataclasses.dataclass
class Set:
    parts: dict                                                                  # name -> solid, seated and locked
    cut: dict = dataclasses.field(default_factory=dict)                          # host name -> solid to remove from it
    add: dict = dataclasses.field(default_factory=dict)                          # host name -> smallest solid it needs there (add first, then cut)
    bent: dict = dataclasses.field(default_factory=dict)                         # part -> solid with its springs pressed in
    bends: list = dataclasses.field(default_factory=list)                        # 'snap' entries for build-order.json; 'part' = name in this set
    catch: list = dataclasses.field(default_factory=list)                        # 'catch' entry for a turning lock
    size: dict = dataclasses.field(default_factory=dict)
    way: dict = dataclasses.field(default_factory=dict)                          # part -> way out: a local direction, or local 4x4 places from the seat outwards; the way in is the reverse


# ---------------------------------------------------------------- shapes
def move(m, M): return m.transform(np.asarray(M, float)[:3])
def at(o, x=(1, 0, 0), z=(0, 0, 1), flip=False):
    """World matrix of a set: origin, axis (local x), local z (made square to x). flip: open side of the cradle to the other side (a mirror image; the servos are the same on both broad sides)."""
    x = np.asarray(x, float) / np.linalg.norm(x); z = np.asarray(z, float); z = z - x * (z @ x); z /= np.linalg.norm(z)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x) * (-1 if flip else 1), z, o
    return M
def step(s, part, M, text, names={}, extra=()):
    """A step of build-order.json for one part of a set. names: name in the set -> name in the module; extra: parts that travel with it."""
    M, w, n = np.asarray(M, float), s.way[part], lambda v: names.get(v, v)
    way = dict(way_out_world=(M[:3, :3] @ w).round(6).tolist()) if np.shape(w) == (3,) else dict(path=[(M @ q @ np.linalg.inv(M)).round(7).tolist() for q in w])
    return dict(step=text, parts=[n(part), *extra], **way, snap=[{**b, "part": n(part), "overlap_between": [[n(part), n(h)] for h in b["overlap_between"]]} for b in s.bends if b["part"] == part])
def box(lo, hi): return mf.Manifold.cube(tuple(float(v) for v in np.subtract(hi, lo))).translate(tuple(float(v) for v in lo))
def add(*m): return mf.Manifold.batch_boolean(list(m), mf.OpType.Add)
def ext(c, x0, x1): return c.extrude(x1 - x0).transform(X_FROM_Z[:3]).translate((x0, 0, 0))      # outline in (y, z), along x
def cyl(r, x0, x1, y=0., z=0., n=96): return ext(mf.CrossSection.circle(r, n).translate((y, z)), x0, x1)
def cone(r0, r1, x0, x1, y=0., z=0.): return mf.Manifold.cylinder(x1 - x0, r0, r1, 96).transform(X_FROM_Z[:3]).translate((x0, y, z))
def sector(mid, half, r=30., both=True):
    a = np.radians(np.linspace(mid - half, mid + half, 25)); p = [(0., 0.), *((r * math.cos(t), r * math.sin(t)) for t in a)]
    q = mf.CrossSection([p]); return q + mf.CrossSection([[(-y, -z) for y, z in p]]) if both else q
def ring(ro, ri, n=96): return mf.CrossSection.circle(ro, n) - mf.CrossSection.circle(ri, n)
def polar(r, deg): return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))
def turn(m, deg): return m.rotate((deg, 0, 0))
def turned(deg, dx=0.):
    a = math.radians(deg); return np.array([[1, 0, 0, dx], [0, math.cos(a), -math.sin(a), 0], [0, math.sin(a), math.cos(a), 0], [0, 0, 0, 1.]])
def cantilever(bend, t, L): return 150. * bend * t / L ** 2


# ---------------------------------------------------------------- arc finger: spring in the plane of a ring or disc, pressed inwards
def finger(ro, t, slit, a0, a1, bump, square=False, long=1.0):
    """Two fingers 180 deg apart, root at a0, tip at a1; bump at the tip. -> (outline, slits, bump pockets, free arc, angles of the bump)"""
    b1 = a1 - 1.; b0 = b1 - math.degrees(long / ro); s = 0. if square else math.degrees(bump / ro)
    arc = lambda r, u, v, n=20: [polar(r, a) for a in np.linspace(u, v, n)]
    body = mf.CrossSection([arc(ro, a0, a1) + arc(ro - t, a1, a0)])
    nose = mf.CrossSection([arc(ro - .1, b0 - s, b1 + s, 8)[::-1] + arc(ro + bump, b0, b1, 8)])
    tip = math.degrees(.5 / ro)
    slits = mf.CrossSection([arc(ro - t, a0, a1 + tip) + arc(ro - t - slit, a1 + tip, a0)]) + mf.CrossSection([arc(ro + 1, a1, a1 + tip, 4) + arc(ro - t - slit, a1 + tip, a1, 4)])
    g = math.degrees(.1 / ro); hole = mf.CrossSection([arc(ro - .3, b0 - s - g, b1 + s + g, 8)[::-1] + arc(ro + FIT + bump, b0 - g, b1 + g, 8)])
    two = lambda q: q + q.rotate(180)
    return two(body + nose), two(slits), two(hole), math.radians(b0 - a0) * (ro - t / 2)
def press(m, ro, a0, L, bend):
    """Fingers of an x-extruded solid pressed inwards: cantilever along the arc from a0."""
    def f(v):
        v = np.array(v, float); a = np.degrees(np.arctan2(v[:, 2], v[:, 1])); r = np.hypot(v[:, 1], v[:, 2]); half = np.abs((a - a0 + 180) % 360 - 180 - 50) > 90
        s = np.clip(np.radians((a - a0 - 180 * half + 180) % 360 - 180) * ro / L, 0, None); d = bend * np.where(s < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1))
        v[:, 1] *= (r - d) / r; v[:, 2] *= (r - d) / r
        return v
    return m.refine_to_length(.4).warp_batch(f)


# ---------------------------------------------------------------- bought servos, from the case bottom along the shaft; long end = +z, broad sides = +-y
SERVO = {
    "STS3032": dict(tip=31.9, case=27.5, z=(-5.71, 17.29), h=6.0, ear=(20.5, 22.0), ear_z=(-10.21, 21.79), ear_h=6.0, front=[(0., 4.5, 28.5)], shaft=4.95, teeth=25, rated=1.5, stall=4.5, hub=3.4),
    "SCS0009": dict(tip=28.45, case=21.45, z=(-5.95, 17.35), h=6.05, ear=(16.8, 18.4), ear_z=(-10.55, 21.95), ear_h=5.5, front=[(0., 6.03, 25.25), (6.2, 2.9, 25.25)], shaft=3.95, teeth=20, rated=.75, stall=2.3, hub=2.9)}
def servo(model, ears=True):
    s = SERVO[model]; t = s["tip"]
    return add(box((-t, -s["h"], s["z"][0]), (s["case"] - t, s["h"], s["z"][1])), *([box((s["ear"][0] - t, -s["ear_h"], s["ear_z"][0]), (s["ear"][1] - t, s["ear_h"], s["ear_z"][1]))] if ears else []),
               *[cyl(r, s["case"] - t - .1, x - t, 0, z) for z, r, x in s["front"]], cyl(s["shaft"] / 2 - .25, s["case"] - t, 0))      # spline drawn as its core
def teeth(model, clear=0.):
    """Spline outline (assumed tooth form of leg-snap/build/snap_lower.py: not measured on a servo)."""
    s = SERVO[model]; a, b = s["shaft"] / 2 + clear, s["shaft"] / 2 - .25 + clear; p = []
    for k in range(s["teeth"]):
        m = 2 * math.pi * k / s["teeth"]
        for r, w in ((b, -.42 * 20 / s["teeth"] * s["shaft"] / 3.95), (a, -.14), (a, .14), (b, .42 * 20 / s["teeth"] * s["shaft"] / 3.95)):
            w = w / 2 + math.copysign(clear, w); p.append((r * math.cos(m + w / r), r * math.sin(m + w / r)))
    return mf.CrossSection([p])
HORN = dict(r=9., t=2., face=1.2, hub=3.6, holes=6.)                               # metal horn of the STS3032: outer face 1.2 beyond the spline tip, M2 holes on a 12 mm circle


# ---------------------------------------------------------------- 1. flange, quarter-turn ring, cover disc
FLOOR, RINGF, LUG, DISC = 1.0, 1.0, 1.0, 1.2                                       # along x: module floor, ring floor, lug, cover disc
def numbers(model="STS3032", drive="horn", over=1.4):
    """All measures of one servo end. over = resin over the bought horn; it is also how deep the module pins reach."""
    s = SERVO[model]; hub = s["hub"]; lug = hub + 1.3; rr = lug + 1.85; pocket = rr + FIT
    p3, p2 = round(pocket + .65 + 1.52 + .04, 1), round(pocket + .65 + 1.02 + .04, 1); plate = p3 + 1.52 + .65; skirt = plate + .95
    front = max(x for _, _, x in s["front"]) - s["tip"]
    if drive == "horn": c, back, step = HORN["face"] + over, HORN["face"] - HORN["t"], HORN["face"]
    else: c, back, step = 0., front + GAP, front + GAP + 1.4
    x = dict(floor=(c + AIR, c + FLOOR + AIR)); x["ring"] = (c + 1.1, c + 1.1 + RINGF); x["lug"] = (x["ring"][1] + AIR, x["ring"][1] + AIR + LUG); x["disc"] = (x["lug"][1] + AIR, x["lug"][1] + AIR + DISC)
    pin = (c - (over - AIR if drive == "horn" else 2.0), c + 2.5)
    return dict(model=model, drive=drive, contact=c, back=back, step=step, hub=hub, lug=lug, ring=rr, pocket=pocket, pins=((3., p3, 90.), (2., p2, 270.)), pin_x=pin, plate=plate, skirt=skirt,
                house=skirt + .15 + 1.2, end=x["disc"][1], x=x)
A_RING, A_DISC = (-40., 40.), (0., 66.)                                           # fingers: root and tip angle
def flange(model="STS3032", drive="horn", over=1.4):
    """Parts: flange (turns with the servo), lock_ring, cover_disc, pin_3, pin_2, and for drive='horn' the bought horn with four 1.6 mm pins. Host 'module' = what plugs on.
    drive='horn': STS3032 metal horn. drive='spline': teeth in the resin flange, 2.6 mm shorter (SCS0009: always)."""
    n = numbers(model, drive, over); c, x, hub, lug, rr, s = n["contact"], n["x"], n["hub"], n["lug"], n["ring"], SERVO[model]; P = {}
    f = add(cyl(n["skirt"], n["back"], n["step"]), cyl(n["plate"], n["back"], c), cyl(hub, c - .1, x["lug"][1]), ext(mf.CrossSection.circle(lug, 96) ^ sector(0, 30), *x["lug"]))
    f -= add(*[cyl(d / 2 + .02, n["step"] if drive == "horn" else n["back"] - 1, c + 1, *polar(r, a)) for d, r, a in n["pins"]])
    if drive == "horn":
        wire = add(*[cyl(.8, c - .05 - 6.6, c - .05, *polar(6, a)) for a in (45, 135, 225, 315)])
        f -= add(cyl(9.05, n["back"] - 1, n["step"]), wire, wire.translate((1, 0, 0)))
        P["horn"] = add(cyl(9, n["back"], n["step"]), cyl(HORN["hub"], n["back"] - 2.5, n["back"] + .1)) - wire - cyl(s["shaft"] / 2 - .25, -9, 0); P["horn_pins"] = wire
    else: f -= ext(teeth(model, .03), n["back"] - 1, .1)
    P["flange"] = f
    # ring, drawn locked: its slots stand square to the lugs
    out, slits, hole, L = finger(rr, .7, .45, *A_RING, .3); bend = .3 - FIT + .02
    body = mf.CrossSection.circle(rr, 96) - slits - (out ^ sector(0, 41)); X = (x["ring"][0], x["lug"][1])
    core = ext(body, *X) - add(ext(mf.CrossSection.circle(hub + FIT, 96) + (mf.CrossSection.circle(lug + FIT, 96) ^ sector(90, 34)), X[0] - 1, X[1] + 1), cyl(lug + FIT, x["ring"][1], X[1] + 1))
    core -= add(*[box((X[1] - 1.05, *lo), (X[1] + 1, *hi)) for lo, hi in (((-1., 4.), (1., 9.)), ((-1., -9.), (1., -4.)))])                      # notches: tool, keys of the disc
    fing = ext(out ^ sector(0, 41), *X); P["lock_ring"] = add(core, fing); B = {"lock_ring": add(core, press(fing, rr, A_RING[0], L, bend))}
    e1 = cantilever(bend, .7, L)
    # disc: two keys in the notches of the ring, two fingers in the pocket wall
    rd = rr; o2, s2, h2, L2 = finger(rd, .7, .45, *A_DISC, .35, True, 1.8); b2 = .35 - FIT + .02; D = x["disc"]
    d = ext(mf.CrossSection.circle(rd, 96) - s2 - (o2 ^ sector(33, 34)), *D)
    keys = add(*[box((D[0] - .95, -.9, z0), (D[0] + .1, .9, z1)) for z0, z1 in ((lug + .2, rr - .1), (-rr + .1, -lug - .2))])
    fd = ext(o2 ^ sector(33, 34), *D); fd ^= add(ext(mf.CrossSection.circle(rd, 96), *D), cone(rd, rd + .37, D[0], D[0] + .37), cyl(rd + 1, D[0] + .37, D[0] + .55))      # ramp below, square face above
    P["cover_disc"] = add(d, keys, fd); B["cover_disc"] = add(d, keys, press(fd, rd, A_DISC[0], L2, b2)); e2 = cantilever(b2, .7, L2)
    # steel pins sit in the module
    for q, r, a in n["pins"]: P[f"pin_{q:.0f}"] = add(cyl(q / 2, n["pin_x"][0] + .2, n["pin_x"][1], *polar(r, a)), cone(q / 2 - .2, q / 2, n["pin_x"][0], n["pin_x"][0] + .2, *polar(r, a)))
    M = cyl(n["plate"], x["floor"][0], D[1])
    pa = A_DISC[1] - 1 - math.degrees(.45 / rd); pry = ext((ring(rd + .95, rd - .2) ^ sector(pa, math.degrees(.45 / rd))), D[0], D[1] + 5)      # a needle here pushes the disc finger in
    cut = add(cyl(hub + FIT, c - 1, D[1]), ext(mf.CrossSection.circle(lug + .2, 96) ^ sector(0, 33), c - 1, D[1]), cyl(n["pocket"], x["floor"][1], D[1] + 5), ext(hole + hole.rotate(90), x["floor"][1], X[1] + .1),
              ext(h2, D[0] - .05, D[0] + .6), pry, *[cyl(q / 2, c - 1, n["pin_x"][1] + .05, *polar(r, a)) for q, r, a in n["pins"]])
    sweep = add(cyl(n["skirt"] + GAP, n["back"] - GAP, n["step"] + .1), cyl(n["plate"] + .15, n["back"], c + .1))
    wall = dict(ring_floor=RINGF, ring_rim=.6, finger=.7, pocket_to_pin=round(n["pins"][0][1] - 1.5 - n["pocket"], 2), plate_outside_pin=.65, disc_lip=round(D[1] - D[0] - .6, 2), module_floor=FLOOR, hub_around_shaft=round(hub - s["shaft"] / 2 - .03, 2) if drive != "horn" else hub)
    return Set(P, dict(module=cut, body=sweep), dict(module=M, cover=keys), B,
               [dict(part="lock_ring", hook="two arc fingers of the ring", bend_mm=round(bend, 2), strain_percent=round(e1, 2), overlap_between=["module"]),
                dict(part="cover_disc", hook="two arc fingers of the disc", bend_mm=round(b2, 2), strain_percent=round(e2, 2), overlap_between=["module"])],
               [dict(parts=["lock_ring", "module"], until_deg=90, bend_mm=round(bend, 2), strain_percent=round(e1, 2))],
               dict(contact_x=round(c, 2), end_x=round(n["end"], 2), length_from_spline_tip=round(n["end"], 2), module_thickness=round(D[1] - c, 2), outer_diameter_flange=round(2 * n["skirt"], 2), outer_diameter_in_module=round(2 * n["plate"], 2), outer_diameter_body_side=round(2 * n["house"], 2),
                    back_x=round(n["back"], 2), pins=[dict(d=q, radius=r, angle_deg=a, yz=[round(v, 2) for v in polar(r, a)], in_flange_mm=round(c - n["pin_x"][0], 2), in_module_mm=round(n["pin_x"][1] - c, 2)) for q, r, a in n["pins"]],
                    lock=dict(ring_diameter=round(2 * rr, 2), pocket_diameter=round(2 * n["pocket"], 2), lug_radius=round(lug, 2), hub_radius=hub, turn_deg=90), plug_travel=round(x["lug"][1] - c + .1, 2), wall_mm=wall, strain_percent=dict(ring=round(e1, 2), disc=round(e2, 2))),
               dict(module=(1, 0, 0), cover_disc=(1, 0, 0), flange=(0, 1, 0), lock_ring=[turned(a) for a in range(0, 91, 5)] + [turned(90, d) for d in np.arange(.4, 8.1, .4)]))


# ---------------------------------------------------------------- 2. slide key
def slide_key(w=8., l=12., t=1.2, lip=.8):
    """Flat key, face up = +x, slides in along +z until z = l; two side tongues click. Host 'body': groove from x = 0; it needs 0.05 + lip above the key and 1.2 beside it."""
    tw, slit, bump = .8, .6, .35; root = l - 1.5; L = root - 1.2; bend = bump - AIR + .02
    def tongue(q):
        g = add(box((0, w / 2 - tw, 0), (t, w / 2, root + .3)), ext(mf.CrossSection([[(w / 2 - .1, .7), (w / 2 + bump, .7), (w / 2 + bump, 1.3), (w / 2 - .1, 2.3)]]), 0, t))
        if q: g = g.refine_to_length(.4).warp_batch(lambda v: np.c_[v[:, 0], v[:, 1] - q * np.where((s := np.clip((root - v[:, 2]) / L, 0, None)) < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1)), v[:, 2]])
        return add(g, g.mirror((0, 1, 0)))
    core = add(box((0, -w / 2, root), (t, w / 2, l)), box((0, -w / 2 + tw + slit, 0), (t, w / 2 - tw - slit, l)))
    cut = add(box((-.02, -w / 2 - AIR, -30), (t + AIR, w / 2 + AIR, l + AIR)), box((0, -w / 2 + lip, -30), (30, w / 2 - lip, l + AIR)), box((-.02, -w / 2 - bump - .1, .6), (t + AIR, w / 2 + bump + .1, 2.4)))
    e = cantilever(bend, tw, L)
    return Set(dict(key=add(core, tongue(0))), dict(body=cut), dict(body=box((-1, -w / 2 - 1.3, 0), (t + AIR + lip, w / 2 + 1.3, l + 1))), dict(key=add(core, tongue(bend))),
               [dict(part="key", hook="two side tongues of the slide key", bend_mm=round(bend, 2), strain_percent=round(e, 2), overlap_between=["body"])], way=dict(key=(0, 0, -1)),
               size=dict(width=w, length=l, thickness=t, height_with_lip=round(t + AIR + lip, 2), body_width=round(w + 2.6, 2), free_length=round(L, 2), wall_mm=dict(tongue=tw, lip=lip, beside=round(1.3 - bump - .1, 2)), strain_percent=dict(tongue=round(e, 2))))


# ---------------------------------------------------------------- 3. servo cradle
def cradle(model="STS3032", drive="horn", floor=1.0, side=1.8, house=True, over=1.4, ears=True):
    """Tray open to +y: servo, horn and flange go in together along -y; the front ring holds the flange behind a lip (so the horn cannot leave the spline); the key slides in along +x from the rear over the case.
    Host 'body': add['body'] - cut['body'] is the smallest cradle. Cable side (rear) stays open.
    ears=False (ears cut off flush): the front ring stops the servo forwards, a heel on the key backwards; needs house=True and 1.3 mm more behind the case."""
    if not ears and not house: raise ValueError("without ears the front ring is the only stop forwards")
    s, n = SERVO[model], numbers(model, drive, over); t = s["tip"]; h, (z0, z1), top = s["h"], s["z"], s["case"] - t
    kx = s["ear"][0] - t - .8; ky = h + .05; kw = z1 - z0 + 1.6; zm = (z0 + z1) / 2
    K = slide_key(kw, kx + t, 1.2); F = np.array([[0, 0, 1, -t], [1, 0, 0, ky], [0, 1, 0, zm], [0, 0, 0, 1.]])       # key: its x -> y, its y -> z, its z -> x
    y1 = ky + 1.2 + AIR + .8; a = box((-t, -h - .1 - floor, z0 - .1 - side), (top + .1, y1, z1 + .1 + side))
    c = add(box((-t - 5, -h - .1, z0 - .1), (top + .11, 40, z1 + .1)), *([box((s["ear"][0] - t - .1, -s["ear_h"] - .1, s["ear_z"][0] - .1), (s["ear"][1] - t + .1, 40, s["ear_z"][1] + .1))] if ears else []), move(K.cut["body"], F), box((kx - .1, h, z0 - .1), (top + .11, 40, z1 + .1)))
    heel = [] if ears else [box((-t - 1.3, ky, z0 + 2.5), (-t + .5, ky + 1.2, z1 - 2.5)), box((-t - 1.3, h - 2.5, z0 + 2.5), (-t - .1, ky + 1.2, z1 - 2.5))]
    up = lambda r, xa, xb, z=0.: add(cyl(r, xa, xb, 0, z), box((xa, 0, z - r), (xb, 40, z + r)))
    if house:
        R = n["house"]; xa = top + .1; xb = n["contact"] - .25                              # 0.3 mm to the module, which starts at contact + 0.05
        a = add(a, cyl(R, xa - 1.5, xb), box((xa - 1.5, 0, -R), (xb, h + 1, R)))
        a -= box((xa - 3, -40, -40), (xa, 40, 40)) - box((xa - 9, -h - .1 - floor, z0 - .1 - side), (xa, 40, z1 + .1 + side))
        c = add(c, up(n["skirt"] + .15, n["back"] - GAP, n["step"] + .1), up(n["plate"] + .15, n["back"], xb + 1), *[up(r + .15, xa, x - t + .2, z) for z, r, x in s["front"]],
                *([up(7.1, xa, n["back"])] if drive == "horn" else [up(s["shaft"] / 2 + .3, xa, n["back"])]))
    sz = dict(outside_x=[round(-t - (0 if ears else 1.3), 2), round(n["contact"] - .25 if house else top + .1, 2)], outside_y=[round(-h - .1 - floor, 2), round(y1, 2)], outside_z=[round(z0 - .1 - side, 2), round(z1 + .1 + side, 2)],
              front_ring_diameter=round(2 * n["house"], 2), key=K.size, wall_mm=dict(floor=floor, side_at_key=round(side + .1 - .8 - AIR, 2), side_at_click=round(side + .1 - .8 - .45, 2), ring=1.2, flange_lip=round(n["contact"] - .25 - n["step"] - .1, 2), **K.size["wall_mm"]), strain_percent=K.size["strain_percent"])
    return Set(dict(key=add(move(K.parts["key"], F), *heel)), dict(body=c), dict(body=a), dict(key=add(move(K.bent["key"], F), *heel)), K.bends, size=sz, way=dict(key=(-1, 0, 0), servo=(0, 1, 0)))


# ---------------------------------------------------------------- 4. two-ended bearing on a plain 4 mm steel pin
def pin_bearing(lug=5., cheek=3., bore=4.1, ball_bearing=False, d=4.0):
    """Lug (x +-lug/2) between two cheeks of the fork. The pin goes in along -x from the +x side: blind hole at -x, slide key over its end at +x. ball_bearing: seat for a 684ZZ (4 x 9 x 4) in the lug, open to +x; lug at least 4.7 wide."""
    g = .15; x0 = lug / 2 + g; K = slide_key(d + 3., 9., 1.2); xk = x0 + cheek; xe = xk - .05; xs = -x0 - cheek + .8
    F = np.eye(4); F[:3, 3] = xk, 0, -5.
    r = d / 2 + 1.6; pin = add(cyl(d / 2, xs + .25, xe), cone(d / 2 - .2, d / 2, xs + .05, xs + .25))
    blind = add(cyl(r, -x0 - cheek, -x0)); hole = cyl(d / 2 + .02, xs, 40)
    host = add(cyl(r, x0, xk), box((x0 + .8, -K.size["body_width"] / 2, -5), (xk + K.size["height_with_lip"], K.size["body_width"] / 2, 5)))
    seat = cyl(4.55 if ball_bearing else bore / 2, *((lug / 2 - 4.05, lug) if ball_bearing else (-lug, lug)))
    P = dict(pin=pin, key=move(K.parts["key"], F))
    kb = [{**K.bends[0], "overlap_between": ["fork"]}]
    if ball_bearing: P["bearing"] = cyl(4.5, lug / 2 - 4, lug / 2) - cyl(d / 2, -9, 9); seat = add(seat, cyl(3., -lug, lug))
    return Set(P, dict(fork=add(hole, move(K.cut["body"], F)), lug=seat), dict(fork=add(blind, host), lug=cyl(5.6 if ball_bearing else bore / 2 + 1.4, -lug / 2, lug / 2)), dict(key=move(K.bent["key"], F)), kb, way=dict(pin=(1, 0, 0), key=(0, 0, -1)),
               size=dict(pin=dict(d=d, length=round(xe - xs - .05, 2)), length=round(2 * x0 + 2 * cheek + K.size["height_with_lip"], 2), x=[round(-x0 - cheek, 2), round(xk + K.size["height_with_lip"], 2)], lug_width=lug, gap_each_side=g, outer_diameter=round(2 * r, 2),
                         key=K.size, wall_mm=dict(blind_end=.8, around_pin=round(r - d / 2 - .02, 2), lug=1.05 if ball_bearing else 1.4, **K.size["wall_mm"]), strain_percent=K.size["strain_percent"]))


def rear_pivot(lug=3., deep=4., d=4.0):
    """The end of an axis that has no servo: the pin turns in a blind hole of the body (x < 0) and is fixed in the moving lug (x > 0.15); it goes in along -x, a slide key in the lug closes it."""
    g = .15; xk = g + lug; r = d / 2 + 1.6; K = slide_key(d + 3., 9., 1.2); F = np.eye(4); F[:3, 3] = xk, 0, -5.; w = K.size["body_width"] / 2; h = K.size["height_with_lip"]
    pin = add(cyl(d / 2, -deep + .25, xk - .05), cone(d / 2 - .2, d / 2, -deep + .05, -deep + .25))
    return Set(dict(pin=pin, key=move(K.parts["key"], F)), dict(body=cyl(d / 2 + .05, -deep, 1), lug=add(cyl(d / 2 + .02, -1, 40), move(K.cut["body"], F))),
               dict(body=cyl(r, -deep - .8, 0), lug=add(cyl(r, g, xk), box((g + .8, -w, -5), (xk + h, w, 5)))), dict(key=move(K.bent["key"], F)), [{**K.bends[0], "overlap_between": ["lug"]}], way=dict(pin=(1, 0, 0), key=(0, 0, -1)),
               size=dict(pin=dict(d=d, length=round(xk - .1 + deep, 2)), x=[round(-deep - .8, 2), round(xk + h, 2)], lug_thickness=round(lug + h, 2), key=K.size, wall_mm=dict(blind_end=.8, around_pin=1.55, **K.size["wall_mm"]), strain_percent=K.size["strain_percent"]))


def named(entries, names):
    """'snap' or 'catch' entries with the part names of a module: named(s.bends, {"key": "elbow_key"})"""
    f = lambda v: names.get(v, v) if isinstance(v, str) else v
    return [{k: [f(x) for x in v] if k == "parts" else f(v) if k == "part" else v for k, v in e.items()} for e in entries]


# ---------------------------------------------------------------- 5. pegs, from the frozen library, turned to +x
def _peg(j, name):
    F = X_FROM_Z; return Set({name: move(j.plug, F)}, dict(host=move(j.socket_cut, F)), {}, {name: move(j.bent, F)}, size=dict(notes=j.notes, wall_mm={k: round(v, 2) for k, v in j.wall.items()}, strain_percent={name: round(j.strain, 2)}))
def split_pegs(spacing=8., d=2.6, length=5., catch=.12):
    """Two split pegs along z at 0 and spacing; the plug grows out of the armour at x <= 0 and goes into the host along +x. The halves bend along y; free length = length - 1.1 if the peg stands square on its face (else peg_entries)."""
    j = W.split_peg(np.eye(4), d, length, catch); o = _peg(j, "pegs"); two = lambda m: add(m, m.translate((0, 0, spacing)))
    o.parts, o.cut, o.bent = {"pegs": two(o.parts["pegs"])}, {"host": two(o.cut["host"])}, {"pegs": two(o.bent["pegs"])}
    o.size.update(d=d, length=length, hole_depth=length + .3, spacing=spacing, free_length=round(length - 1.1, 2), catch_mm=round(catch - AIR, 2)); o.bends = [dict(part="pegs", hook="two split pegs", bend_mm=round(W._deflection(d / 2, catch), 2), strain_percent=round(j.strain, 2), overlap_between=["host"])]; o.way = dict(pegs=(-1, 0, 0))
    return o
def peg_entries(s, M, part):
    """The pegs of split_pegs() placed with M in a part, as entries for shin-halves/final/peg_length.py, which measures the free length and the strain on the saved STL."""
    q = s.size; M = np.asarray(M, float)
    return [dict(part=part, hook="split peg", p=(M @ [0, 0, z, 1])[:3].tolist(), d=M[:3, 0].tolist(), side=M[:3, 2].tolist(), reach=q["d"] / 2 + q["catch_mm"] + AIR + .15, catch=q["catch_mm"] + AIR, root=.3, L=q["free_length"], strain=q["strain_percent"]["pegs"]) for z in (0., q["spacing"])]
def crush_peg(d=2.6, length=4., rib=.05):
    """Peg with three crush ribs: friction only, no catch; another part must stop it along x."""
    o = _peg(W.press_peg(np.eye(4), d, length, rib), "peg"); o.size.update(d=d, length=length, hole_depth=length + .3, rib=rib); return o

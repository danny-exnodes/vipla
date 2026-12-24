"""Frame of the head module: neck fork, skull frame, neck pitch servo. No screws, no glue.   "$VIPLA_PY" frame.py [--measure]   -> ../out; --measure also writes keepout-neck.stl
World mm (x right, y front, z up). Pitch axis: x at y 0, z 436. Built from ../../common/joints.py and the locked numbers of ../../contract/contract.json. Computer model only."""
import json, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(k, "2")
sys.dont_write_bytecode = True
UP = pathlib.Path(__file__).resolve().parents[2]; OUT = UP / "head/out"; sys.path[:0] = [str(UP / "common"), str(UP / "contract")]
import manifold3d as mf, numpy as np, trimesh
import joints as J, lib as L                                                       # lib also lowers the priority
add, C = J.add, json.loads((UP / "contract/contract.json").read_text(encoding="utf-8"))
MS, MN = np.array(C["servos"]["h_neck_pitch_servo"]["matrix"]), np.array(C["flanges"]["neck"]["matrix"])
MP = J.at(MS[:3, 3], MS[:3, 0], MS[:3, 2], flip=True)                              # same servo place, cradle open downwards to the front: the skull above stays whole
AY, AZ, TIP = MS[1, 3], MS[2, 3], MS[0, 3]
R = .8                                                                             # radius of all outer edges
NOD = 20


# ---------------------------------------------------------------- shapes
def ball(p, r=R, n=16): return mf.Manifold.sphere(float(r), n).translate(tuple(map(float, p)))
def soft(m, r=R): return m.minkowski_sum(mf.Manifold.sphere(r, 12)).simplify(.01)   # core grown by r: rounded edges
def bar(pts, r): return add(*[mf.Manifold.batch_hull([ball(a, r, 24), ball(b, r, 24)]) for a, b in zip(pts, pts[1:])])
def rod(p, d, r, l0, l1, n=48):
    """Cylinder about the line p + t d, t from l0 to l1."""
    d = np.asarray(d, float); d /= np.linalg.norm(d); M = J.at(p, d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); return J.move(J.cyl(r, l0, l1, n=n), M)
def capped(p, d, r, l0, l1, e=.5): return mf.Manifold.batch_hull([rod(p, d, r, l0 + e, l1 - e), rod(p, d, r - e, l0, l1)])
def poly(p):
    p = np.asarray(p, float); x, y = p.T; return mf.CrossSection([p if (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() > 0 else p[::-1]])
def side(c, x0, x1): return c.extrude(x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0.]]))                        # outline (y, z) along x
def front(c, y0, y1): return c.extrude(y1 - y0).transform(np.array([[-1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0.]])).mirror((1, 0, 0))      # outline (x, z) along y
def nod(m, a): return L.put(m, L.rot((0, AY, AZ), (1, 0, 0), a))
def mir(m): return m.mirror((1, 0, 0))
SMALL, STD = dict(d=2., length=4.), dict(d=2.6, length=5.)
BOSS = []
def hole(name, use, body, part, p, d, kind=SMALL, through=False):
    """Socket of one split peg at face point p; d = outward direction of the face. Also writes the point down."""
    s = J.split_pegs(8., **kind); j = J.W.split_peg(np.eye(4), kind["d"], kind["length"], .12); M = J.at(p, -np.asarray(d, float), (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0))
    BOSS.append(dict(name=name, for_part=use, body=body, part=part, point=[round(float(v), 2) for v in p], out=[round(float(v), 4) for v in d], halves_bend_along=[round(float(v), 4) for v in M[:3, 1]],
                     peg=dict(kind="split_peg", d=kind["d"], length=kind["length"], hole_depth=kind["length"] + .3, through=through, free_length_mm=s.size["free_length"], strain_percent=s.size["strain_percent"]["pegs"])))
    return add(J.move(J.move(j.socket_cut, J.X_FROM_Z), M), rod(p, d, kind["d"] / 2 + .05, -.1, .5), *([rod(p, d, kind["d"] / 2 + .05, -9, 0)] if through else []))


# ---------------------------------------------------------------- bought and common parts
FP, FN = J.flange("SCS0009", "spline"), J.flange("SCS0009", "spline")               # pitch (left cheek), yaw (neck base)
CR = J.cradle("SCS0009", "spline", floor=1.2)
BRIDGE, CHEEK, XB = 1.8, 2.6, TIP + 28.45                                           # bearing plate behind the servo, right cheek; XB = case bottom
XC = XB + .1 + BRIDGE + .2; XE = XC + CHEEK                                         # right cheek from .. to
XL, XLE = -TIP + .05, -TIP + 4.4                                                    # left cheek |x| from .. to


def neck():
    """Post (base, left cheek, right stub) and the loose right cheek with its trunnion."""
    q, w = R, 7.5
    zyl = lambda k: add(J.move(add(J.cyl(13. - k, .3, 15), J.cone(13. - k, 24. - k, 14.99, 23)), MN), J.box((-30, -30, 427.4), (30, 30, 450)))      # r 13 up to the top of the collar, then wider
    broad = poly([(-w, 400), (w, 400), (w, 417.5), (5.8, 421), (5.8, 424.5), (8.6, 430), (8.6, 440), (-8.6, 440), (-8.6, 430), (-5.8, 424.5), (-5.8, 421), (-w, 417.5)])
    low = capped((0, 0, 404.8), (0, 0, 1), 13., 0, 4.1, .6)
    pl = [(6.5, 406), (13.4, 406), (13.4, 419.8), (XLE, 426), (XLE, 433), (XL, 433), (XL, 422.75), (10.5, 422.2), (6.5, 419.6)]
    pr = [(6.5, 406), (13.4, 406), (13.4, 419.8), (18.2, 423.9), (XE, 427.5), (XE, 433), (XC, 433), (XC, 425.9), (16.05, 424.35), (10.5, 422.6), (6.5, 419.6)]
    stem = lambda p: soft(front(poly(p).offset(-q, mf.JoinType.Miter), -w - 2, w + 2) ^ side(broad.offset(-q), 0, 30) ^ zyl(q))
    ribs = add(*[J.move(J.ext(J.ring(15, 12.6), a, a + .8), MN) for a in (5.9, 10.9, 13.7)])
    left = mir(stem(pl)) + J.move(FP.add["module"] ^ J.cone(J.numbers("SCS0009", "spline")["plate"] + 3.6, 9.77, 0, 4.4), MP)
    right = stem(pr) + mf.Manifold.batch_hull([rod((XC, AY, AZ), (1, 0, 0), 10.57, .4, 1.2), rod((XC, AY, AZ), (1, 0, 0), 10.2, 0, 1.2), rod((XC, AY, AZ), (1, 0, 0), 9., 0, CHEEK)]) + rod((XC, AY, AZ), (1, 0, 0), 4., -BRIDGE - .1, .2)
    ZI, XI = 417., 11.2                                                            # the right cheek sits on the stub at ZI, its tongue lies in a groove from x = XI
    tongue = J.box((XI, -2.9, 409.2), (20, 2.9, ZI + 1)); air = J.box((XI - .05, -3., 408.95), (20, 3., ZI + 1))
    MT = J.at((XI, 0, 410.6), (-1, 0, 0)); pg = J.split_pegs(3.8, **SMALL)
    cheek = (right ^ add(J.box((0, -20, ZI + .05), (40, 20, 460)), tongue)) + J.move(pg.parts["pegs"], MT)
    post = low + left + (right ^ J.box((0, -20, 404.8), (40, 20, ZI))) - air - J.move(pg.cut["host"], MT) - add(*[rod((XI, 0, z), (-1, 0, 0), 1.17, 4.2, 6) for z in (410.6, 414.4)])
    post, cheek = post - ribs, cheek - (ribs - J.box((0, -30, 400), (9, 30, 420)))
    post = post - J.move(FN.cut["module"], MN) - J.move(FP.cut["module"], MP)
    a = MP[:3, 1]
    for s, n in ((1, "low"), (-1, "high")): post -= hole(f"ear_left_{n}", "ear disc left", "neck", "h_neck_post", (-XLE, AY + s * 8.4 * a[1], AZ + s * 8.4 * a[2]), (-1, 0, 0), through=True)
    cheek -= hole("ear_right_centre", "ear disc right", "neck", "h_neck_cheek", (XE, AY, AZ), (1, 0, 0), through=True)
    cheek -= hole("ear_right_index", "ear disc right", "neck", "h_neck_cheek", (XE, AY, AZ + 6.6), (1, 0, 0), through=True)
    BOSS[-1]["note"] = "only 2.6 deep: plain locating stub d 2.0 x 2.3, no catch"
    for sx in (-1, 1):
        for sy, n in ((1, "front"), (-1, "rear")): post -= hole(f"neck_{'left' if sx < 0 else 'right'}_{n}", "neck sleeve or rods", "neck", "h_neck_post", (sx * 8.6, sy * w, 413.2), (0, sy, 0))
    sn = [{**pg.bends[0], "part": "h_neck_cheek", "overlap_between": [["h_neck_cheek", "h_neck_post"]]}]
    return post, cheek, sn


def skull():
    """Cradle with bearing plate, crown arch in the middle, fin with round holes, three cross tubes, side bars, chin bar."""
    P = side_outline(); P = P.hull().offset(-9).offset(9) ^ P.offset(.6); arch = P.offset(-3.2 - R) - P.offset(-7.4 + R); fin = P.offset(-3.2 - R)
    loc = lambda y, z: tuple((MP @ [0, y, z, 1])[1:3])
    path = poly([loc(-6.5, -16), loc(-6.5, 22.6 + R), loc(60, 22.6 + R), loc(60, -16)])             # the servo goes in here
    keep = poly([(-30, 433), (0, 433), (0, 432 + R), (60, 432 + R), (60, 480), (-30, 480)])
    circ = lambda y, z, r: mf.CrossSection.circle(r + R, 48).translate((y, z))
    fin = (fin ^ keep) - path - circ(28.5, 437, 8.6) - circ(3, 453, 3.9) - circ(17.8, 455.6, 2.4) - circ(-9.6, 444.2, 1.6)
    mid = soft(add(side(arch ^ keep, -1.7, 1.7), side(fin, -.5, .5)))
    XT = 15.
    TR, TF = (-7., 450.), (26., 450.)
    tubes = add(*[add(capped((0, *t), (1, 0, 0), 2.3, -XT + 1, XT - 1), capped((XT, *t), (-1, 0, 0), 2.9, 0, 6.5), capped((-XT, *t), (1, 0, 0), 2.9, 0, 6.5)) for t in (TR, TF)])
    B1, B2 = (3., 455.), (-5., 456.3)                                              # ear barrel
    cage = bar([(13, *TR), (12.3, *B2), (12.3, *B1), (12.8, 14, 454.2), (13, *TF), (12.4, 30.6, 441), (9, 31.6, 432)], 1.8)
    eb = add(*[capped((14.6, *b), (-1, 0, 0), 2.3, 0, 5.6) for b in (B1, B2)])
    S = [(-10.2, 29.2, 34.9), (-6.1, 29.2, 37.9), (-4.6, 30.8, 38.4), (4.6, 30.8, 38.4), (6.1, 29.2, 37.9), (10.2, 29.2, 34.9)]; sec = lambda x, y0, y1: [ball((x, y, z), 1.3) for y in (y0 + 1.3, y1 - 1.3) for z in (425.3, 432.3)]
    chin = add(*[mf.Manifold.batch_hull([*sec(*a), *sec(*b)]) for a, b in zip(S, S[1:])])
    cz = [skin_at(P.offset(-3.2), y) for y in (2., 21.)]
    cb = add(*[capped(p, -n, 2.2, 0, 5.6) for p, n in cz])
    rb = add(*[capped((x, -12.6, 450.), (0, 1, 0), 2.1, 0, 6.5) for x in (-7, 7)], capped((0, -15.1, 440.6), (0, 1, 0), 2.2, 0, 6.))
    lo, hi = CR.size["outside_y"], CR.size["outside_z"]
    hull = mf.Manifold.batch_hull([ball((x, y, z), r) for r, y in ((R, lo[0] + R), (.4, lo[1] - .4)) for x in (-28.45 + r, -5.) for z in (hi[0] + r, hi[1] - r)])
    hull = add(hull, J.cyl(13.2, -8.4, 9), J.box((-8.4, 0, 0), (9, 7.05, 12.9))) - J.box((-6.9, 7.05, -20), (9, 20, 20)) - J.box((-6.9, 4.8, -20), (9, 20, -8))      # flat lips at the mouth of the front ring
    body = J.move(CR.add["body"] ^ hull, MP)
    s = add(body, mid, tubes, cage, mir(cage), eb, mir(eb), chin, cb, rb) - J.move(CR.cut["body"], MP)
    t = -28.45; plate = add(J.box((t - .1 - BRIDGE, lo[0], hi[0]), (t - .1, -1.5, 5.6)), J.box((t - .1 - BRIDGE, lo[0], hi[0]), (t - .1, 3., -2.)), J.cyl(5.6, t - .1 - BRIDGE, t - .1), J.box((t - .5, lo[0], hi[0]), (t + .3, lo[0] + 1.2, 5.6)), J.box((t - .5, lo[0], hi[0]), (t + .3, 3., hi[0] + 1.75)))
    plate ^= mf.Manifold.batch_hull([ball((x, y, z), R) for x in (t - .1 - BRIDGE + R, t + 5) for y in (lo[0] + R, 5.) for z in (hi[0] + R, 5.)] + [J.cyl(5.6, t - .1 - BRIDGE + .4, t)])
    s += J.move(plate - J.cyl(4.1, t - 9, t - .1), MP)
    H = []
    for sx, n in ((-1, "left"), (1, "right")):
        H += [hole(f"helmet_{n}_rear", f"helmet {n} half", "head", "h_skull", (sx * XT, *TR), (sx, 0, 0), STD), hole(f"helmet_{n}_front", f"helmet {n} half", "head", "h_skull", (sx * XT, *TF), (sx, 0, 0), STD),
              hole(f"helmet_{n}_chin", f"helmet {n} half, or jaw side", "head", "h_skull", (sx * 11.5, 31.8, 430.7), (sx, 0, 0), STD),
              hole(f"ear_barrel_{n}_front", "ear barrel (left); spare on the right", "head", "h_skull", (sx * 14.6, *B1), (sx, 0, 0)), hole(f"ear_barrel_{n}_rear", "ear barrel (left); spare on the right", "head", "h_skull", (sx * 14.6, *B2), (sx, 0, 0)),
              hole(f"visor_{n}", "visor", "head", "h_skull", (sx * 4.2, 38.4, 430.3), (0, 1, 0)), hole(f"jaw_{n}", "jaw", "head", "h_skull", (sx * 7.8, 32.2, 424.), (0, 0, -1)),
              hole(f"mouth_barrel_{n}", "mouth barrel, through the jaw", "head", "h_skull", (sx * 1.9, 35., 424.), (0, 0, -1)), hole(f"rear_panel_{n}", "rear carbon panel", "head", "h_skull", (sx * 7, -12.6, 450.), (0, -1, 0))]
    H.append(hole("rear_panel_low", "rear carbon panel", "head", "h_skull", (0, -15.1, 440.6), (0, -1, 0)))
    for (p, n), k in zip(cz, ("rear", "front")): H.append(hole(f"crown_{k}", "gold crown strip", "head", "h_skull", p, n))
    return s - add(*H)


OUTER = L.load(UP / "ref/outer.stl") ^ add(J.box((-40, -40, 420), (40, 60, 480)), J.box((-40, 15, 400), (40, 60, 421)))      # helmet without collar and neck
def side_outline():
    q = OUTER.to_mesh(); o = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts).section([1, 0, 0], [0, 0, 0]); p = max(o.discrete, key=len)[:, 1:]
    return poly(p).simplify(.05)
def skin_at(c, y):
    """Highest point of the outline c at y, with its normal, in world."""
    p = max(c.to_polygons(), key=len); p = np.vstack([p, p[:1]]); best = None
    for a, b in zip(p, p[1:]):
        if min(a[0], b[0]) <= y < max(a[0], b[0]):
            z = a[1] + (b[1] - a[1]) * (y - a[0]) / (b[0] - a[0])
            if best is None or z > best[0]: best = z, (b - a) / np.linalg.norm(b - a)
    z, t = best; n = np.array([0, -t[1], t[0]]); return np.array([0, y, z]), n if n[2] > 0 else -n


# ---------------------------------------------------------------- module
def build():
    post, cheek, sn = neck(); P = lambda s, k, M: J.move(s.parts[k], M)
    chest = J.box((-40, -40, 396), (40, 40, 425)) ^ L.load(UP / "contract/territory-torso.stl")
    scr = J.cradle("SCS0009", "spline"); chest = (chest - J.move(J.cyl(13.4, -8, 9), MN)) + J.move((scr.add["body"] - scr.cut["body"]) ^ J.box((-9, -30, -30), (9, 30, 30)), MN)
    parts = dict(h_skull=("head", skull(), "resin; skull frame: cradle of the pitch servo, crown arch, cross tubes, chin bar"), h_neck_pitch_servo=("head", J.move(J.servo("SCS0009"), MP), "Feetech SCS0009, uncut; held by h_pitch_key"),
                 h_pitch_key=("head", P(CR, "key", MP), "resin; slide key over the servo"), h_pitch_flange=("neck", P(FP, "flange", MP), "resin; on the spline of the pitch servo"),
                 h_neck_post=("neck", post, "resin; neck base with left cheek and right stub"), h_neck_cheek=("neck", cheek, "resin; right cheek with the bearing trunnion"),
                 h_pitch_ring=("neck", P(FP, "lock_ring", MP), "resin; quarter-turn lock"), h_pitch_disc=("neck", P(FP, "cover_disc", MP), "resin; keeps the lock closed"),
                 h_pitch_pin_3=("neck", P(FP, "pin_3", MP), "steel, plain pin 3 mm"), h_pitch_pin_2=("neck", P(FP, "pin_2", MP), "steel, plain pin 2 mm"),
                 h_neck_ring=("neck", P(FN, "lock_ring", MN), "resin; quarter-turn lock"), h_neck_disc=("neck", P(FN, "cover_disc", MN), "resin; keeps the lock closed"),
                 h_neck_pin_3=("neck", P(FN, "pin_3", MN), "steel, plain pin 3 mm"), h_neck_pin_2=("neck", P(FN, "pin_2", MN), "steel, plain pin 2 mm"),
                 h_stub_flange=("neck", P(FN, "flange", MN), "resin; stand-in for the flange of the torso"), h_stub_chest=("chest", chest, "resin; stand-in for collar and front ring of the torso"))
    return parts, sn


def order(sn):
    NP = dict(module="h_neck_post", lock_ring="h_pitch_ring", cover_disc="h_pitch_disc", key="h_pitch_key", body="h_skull", servo="h_neck_pitch_servo"); NN = dict(module="h_neck_post", lock_ring="h_neck_ring", cover_disc="h_neck_disc")
    T = lambda v: (np.block([[np.eye(3), np.reshape(v, (3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]])).round(6)
    ring = J.step(FN, "lock_ring", MN, "lock ring of the neck through the front window, down, a quarter turn until it clicks; head nodded up", NN); disc = J.step(FN, "cover_disc", MN, "cover disc of the neck, same way", NN)
    ring["path"] = ring["path"][:19]; last = np.array(ring["path"][-1]); up = np.arange(.4, 3.7, .4); out = np.arange(1, 71, 1.)
    way = lambda q: [(T((0, 0, z)) @ q).tolist() for z in up] + [(T((0, y, up[-1])) @ q).tolist() for y in out]
    ring["path"] += way(last); disc.pop("way_out_world"); disc["path"] = [np.eye(4).tolist()] + way(np.eye(4))
    for s in (ring, disc): s.update(group="plug in", pose_deg={"neck_pitch": NOD})
    all_ = ["h_skull", "h_neck_pitch_servo", "h_pitch_key", "h_pitch_flange", "h_neck_post", "h_neck_cheek", "h_pitch_ring", "h_pitch_disc", "h_pitch_pin_3", "h_pitch_pin_2", "h_neck_pin_3", "h_neck_pin_2"]
    o = [J.step(CR, "servo", MP, "pitch servo with its flange into the skull, from below and in front", NP, ["h_pitch_flange"]), J.step(CR, "key", MP, "slide key over the servo, from the right, until it clicks", NP),
         J.step(FP, "module", MP, "neck post from the left onto the pitch flange", NP, ["h_pitch_pin_3", "h_pitch_pin_2", "h_neck_pin_3", "h_neck_pin_2"]), J.step(FP, "lock_ring", MP, "lock ring into the left cheek, a quarter turn until it clicks", NP),
         J.step(FP, "cover_disc", MP, "cover disc over the lock", NP), dict(step="right cheek: trunnion into the skull, pegs into the stub", parts=["h_neck_cheek"], way_out_world=[1, 0, 0], snap=sn)]
    for s in o: s["group"] = "frame"
    return dict(plug_in=dict(step="head onto the neck flange", way_out_world=[0, 0, 1]), order=o + [dict(group="plug in", step="head onto the neck flange, straight down", parts=all_, way_out_world=[0, 0, 1], plug_in=True), ring, disc])


def keepout(parts):
    """What the neck fork needs inside the helmet: neck parts over the whole nod, in the frame of the head, 0.3 mm larger. Subtract it from every armour part of the head."""
    fork = (add(*[parts[n][1] for n in ("h_neck_post", "h_neck_cheek", "h_pitch_flange")]) + J.move(J.cyl(6., 1., 4.4), MP)).simplify(.03)
    sw = add(*[nod(fork, -a) for a in np.arange(-NOD, NOD + .1, 2.)]).simplify(.04).minkowski_sum(mf.Manifold.sphere(.34, 8)).simplify(.02); L.save(sw, UP / "head/build/keepout-neck.stl"); return sw


def write():
    parts, sn = build(); (OUT / "stl").mkdir(parents=True, exist_ok=True); rows = []
    for n, (b, m, what) in parts.items():
        f = OUT / "stl" / f"{n}.stl"; L.save(m, f.with_suffix(".tmp.stl")); os.replace(f.with_suffix(".tmp.stl"), f)
        rows.append(dict(name=n, file=f"{n}.stl", copies=1, kind="frame", module="head", colour="black", what=what, **(dict(stub=True) if "stub" in n else {})))
    lim = lambda j: dict(range=C["limits_deg"][j]["range"])
    kin = dict(joints=dict(neck_yaw=dict(parent="chest", child="neck", point=C["joints"]["neck_yaw"]["point"], axis=[0, 0, 1], once=True), neck_pitch=dict(parent="neck", child="head", point=C["joints"]["neck_pitch"]["point"], axis=[1, 0, 0], servo="h_neck_pitch_servo", once=True)),
               bodies={b: dict(parts=[n for n, v in parts.items() if v[0] == b]) for b in ("chest", "neck", "head")}, limits_deg=dict(neck_yaw=lim("neck_yaw"), neck_pitch=lim("neck_pitch")), sides=dict(middle=list(parts)),
               least_angle=[r for r in C["least_angle"] if r["joint"] == "neck_pitch"])
    for name, d in (("manifest", dict(parts=rows)), ("kinematics", kin), ("build-order", order(sn)), ("bosses", dict(units="mm, world, straight pose", rule="point = centre of the hole on the face, out = away from the frame; the peg goes in along -out", bosses=BOSS))):
        t = OUT / f"{name}.tmp"; t.write_text(json.dumps(d, indent=1), encoding="utf-8"); os.replace(t, OUT / f"{name}.json")
    for n, (b, m, _) in parts.items(): print(f"{n:20s} {b:5s} {m.volume()/1000:6.2f} cm3  bodies {len(m.decompose())}  genus {m.genus()}  {np.round(L.bounds(m), 1).tolist()}")
    return parts


def measure(parts):
    """Numbers for FRAME.md, on the saved STL: walls by inward rays, distance to the soft outside, seats of the pegs, wire channel."""
    out = L.load(UP / "ref/outer.stl"); solid = {n: L.load(OUT / f"stl/{n}.stl") for n in parts}; res = dict(walls={}, skin={})
    for n in ("h_skull", "h_neck_post", "h_neck_cheek"):
        t = trimesh.load(OUT / f"stl/{n}.stl"); p, f = trimesh.sample.sample_surface(t, 12000, seed=1); d = -t.face_normals[f]
        hit, ray, tri = t.ray.intersects_location(p + d * 1e-3, d, multiple_hits=False); w = np.linalg.norm(hit - p[ray], axis=1); face = (t.face_normals[tri] * d[ray]).sum(1) > .7      # opposite faces only, no edges
        w, q = w[face], p[ray][face]; res["walls"][n] = dict(least=round(float(w.min()), 2), share_under_1_2=round(float((w < 1.2).mean()), 3)); print(n, res["walls"][n])
        for lim in (.6, 1.2):
            k = q[w < lim]; seen = []
            for v, ww in sorted(zip(k.tolist(), w[w < lim]), key=lambda a: a[1]):
                if all(np.linalg.norm(np.subtract(v, u)) > 3 for u, _ in seen): seen.append((v, ww))
            print("  under", lim, len(k), [(np.round(v, 1).tolist(), round(float(x), 2)) for v, x in seen][:14])
    neck_up = add(*[solid[n] for n in ("h_neck_post", "h_neck_cheek")]) ^ J.box((-40, -40, 419.5), (40, 40, 470))
    for n, m in (("skull, straight", solid["h_skull"]), ("neck fork above z 419.5, straight", neck_up), *[(f"neck fork as seen from the head nodded {a}", nod(neck_up, -a)) for a in (-20, 20)]):
        sh = m - out; res["skin"][n] = dict(outside_mm3=round(sh.volume(), 2), where=np.round(L.bounds(sh), 1).tolist() if sh.volume() > .01 else None); print(n, res["skin"][n])
    skin = trimesh.load(UP / "ref/outer.stl")
    for b in BOSS:
        p, d = np.array(b["point"]), np.array(b["out"]); k = b["peg"]; r = k["d"] / 2 + .17; host = solid[b["part"]]
        seat = add(*[m for n, m in solid.items() if "stub" not in n]) ^ rod(p, d, 2.2, .05, 2.5); wall = rod(p, d, r + .6, -k["hole_depth"] if not k["through"] else -2.4, -.1) - rod(p, d, r + .02, -9, 1) - host
        hit, _, _ = skin.ray.intersects_location([p + d * .01], [d], multiple_hits=False); b["room_to_skin_mm"] = round(float(np.linalg.norm(hit[0] - p)), 1) if len(hit) else None
        b["seat_clash_mm3"], b["wall_missing_mm3"] = round(seat.volume(), 2), round(wall.volume(), 2); print(f"{b['name']:22s} {b['point']} out {np.round(b['out'], 2).tolist()} room {b['room_to_skin_mm']} seat {b['seat_clash_mm3']} wall missing {b['wall_missing_mm3']}")
    wire = capped((0, -9.5, 410.), (0, 0, 1), 2.25, 0, 13.5); print("wire channel overlap", {n: round((m ^ wire).volume(), 2) for n, m in solid.items() if (m ^ wire).volume() > .001})
    d = json.loads((OUT / "bosses.json").read_text(encoding="utf-8")); d["bosses"] = [{k: v for k, v in b.items() if k not in ("seat_clash_mm3", "wall_missing_mm3")} for b in BOSS]; (OUT / "bosses.json").write_text(json.dumps(d, indent=1), encoding="utf-8")


if __name__ == "__main__":
    P = write()
    if "--measure" in sys.argv: measure(P); print("keepout-neck.stl", np.round(L.bounds(keepout(P)), 1).tolist())

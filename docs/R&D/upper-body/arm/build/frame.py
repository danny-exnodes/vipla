"""Frame of the LEFT arm (x < 0): yoke with roll servo, upper arm with twist ring, elbow, forearm with wrist servo, hand.
    "$VIPLA_PY" frame.py            writes ../out (stl, manifest, kinematics, build-order, bosses)
All numbers of axes and servos come from ../../contract/contract.json, joints from ../../common/joints.py. mm. Computer model only."""
import json, math, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(k, "2")
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; UP = HERE.parents[1]; OUT = HERE.parent / "out"; CACHE = UP.parents[2] / "env/cache/upper-body/arm"
sys.path[:0] = [str(UP / "common"), str(UP / "contract")]
import numpy as np, manifold3d as mf, trimesh
import joints as J, lib as L
from joints import add, box, cyl, cone, ext, move

C = json.loads((UP / "contract/contract.json").read_text(encoding="utf8"))
MS = np.array(C["flanges"]["shoulder"]["matrix"]); MR, ME, MW = (np.array(C["servos"][n]["matrix"]) for n in ("a_shoulder_roll_servo", "a_elbow_servo", "a_wrist_servo"))
tw = C["joints"]["arm_twist"]; MT = J.at(tw["point"], tw["axis"], (0, 1, 0))      # twist frame: x up along the axis, y to the body, z to the front
inv = np.linalg.inv; I = np.eye(4)
circ = lambda r, y=0., z=0., n=64: mf.CrossSection.circle(r, n).translate((y, z))
hull = lambda *m: mf.Manifold.batch_hull(list(m))


# ------------------------------------------------------------------ shapes with broken edges
def slab(cs, x0, x1, c=.6):
    """Convex outline (y, z) along x, edges chamfered by c."""
    return hull(ext(cs.offset(-c, mf.JoinType.Round), x0, x1), ext(cs, x0 + c, x1 - c))
def disc(r, x0, x1, c=.6, y=0., z=0.): return slab(circ(r, y, z, 96), x0, x1, c)
def bar(a, ra, b, rb): return mf.CrossSection.batch_hull([circ(ra, *a), circ(rb, *b)])
def ball(p, r): return mf.Manifold.sphere(r, 32).translate(tuple(map(float, p)))
def rod(p, q, r, r2=None): return hull(ball(p, r), ball(q, r2 or r))
def rbox(lo, hi, r=1.):
    lo, hi = np.add(lo, r), np.subtract(hi, r); return hull(*[ball((x, y, z), r) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
def piston(p, q, r=1.3, s=2.2, a=.3, b=.75):
    """Rod with a thicker sleeve between the shares a and b of its length."""
    p, q = np.asarray(p, float), np.asarray(q, float); return add(rod(p, q, r), rod(p + a * (q - p), p + b * (q - p), s))
def pt(M, p): return (np.asarray(M) @ [*p, 1])[:3]
def rel(A, B): return inv(A) @ B                                              # coordinates of B expressed in A


# ------------------------------------------------------------------ key with a bearing stub behind the case
JR, PLATE, SIDE, CHEEK, JOG = 4.0, 1.4, .3, 2.0, 1.5                                    # stub radius; plate behind the case; side gap; cheek on the stub; step of the cheek towards the case below the stub
def tail_key(cr, model):
    """The slide key of the cradle grows a plate behind the case with a stub on the servo axis: the second bearing of the joint. -> key, x of the cheek"""
    t = J.SERVO[model]["tip"]; h = J.SERVO[model]["h"]; x1 = -t - .1; x0 = x1 - PLATE; xc = (x0 - SIDE - CHEEK, x0 - SIDE)
    prof = mf.CrossSection.batch_hull([circ(5.), mf.CrossSection.square((1.15, 12.)).translate((h + .1, -5.))])
    tail = add(slab(prof, x0, x1, .4), box((x1 - .2, h + .1, -4.5), (x1 + 2, h + 1.25, 7.)), J.cone(JR - .4, JR, xc[0], xc[0] + .4), cyl(JR, xc[0] + .4, x0 + .2), cyl(JR + 1, x0 - .15, x0 + .2))
    return add(cr.parts["key"], tail), xc


# ------------------------------------------------------------------ 1. shoulder: yoke
sf = J.flange("STS3032", "horn"); rc = J.cradle("STS3032", "horn"); rf = J.flange("STS3032", "horn")
def yoke():
    c, z0, plane = pt(MS, (0, 0, 0)), 360.6, MR[:3, 1]                         # fill between flange plate and cradle floor, open below for ring and disc
    face = add(move(slab(circ(15.2, 0, 0, 96), 2.9, 7.0, .8), MS), move(sf.add["module"], MS))
    fill = hull(rbox((-49.5, -29.6, z0 + 5), (-45, 3.2, 387.5), 1.4), move(box((-31.7, -7., -3.5), (.5, -5.5, 19.)), MR))
    fill -= hull(cyl(7.3, -80, -48.7, c[1], c[2]), cyl(7.3, -80, -48.7, c[1], c[2] - 40))
    fill -= add(*[hull(*[cyl(2., -80, -10, y, z) for z in (369., 378.)]) for y in (-24.4,)])      # window at the rear: weight, wires
    b = add(move(rc.add["body"], MR), fill ^ box((-80, -80, 300), (-44.6, 80, 420)), face)
    ridge = move(add(*[rbox((x - 2.6, -5.5, 18), (x + 2.6, 5.5, 20.6), 1.) for x in (-26., -4.6)]), MR)                    # two seats for the pad on the upper wall
    return add(b, ridge) - move(rc.cut["body"], MR) - move(sf.cut["module"] ^ box((-50, -50, -50), (9.2, 50, 50)), MS)


# ------------------------------------------------------------------ 2. twist ring, frame MT
RB, RG, RS, S0, S1, CL = 2.45, 4.6, 6.4, -4.0, 1.0, 1.2                        # wire bore, groove, spigot, collar from S0 to S1, clip thickness
BUMP, RIDGE = 4.35, {1: 4.6, -1: 4.42}                                         # tip radius of the clip bumps; ridge radius outward and inward of rest
def spigot():
    s = add(cyl(RS, S0 - 1, S1), cyl(RG + .001, S1 - .5, S1 + 2), cyl(RS, S1 + CL + .15, S1 + CL + 1.4), J.cone(RS, RS - .8, S1 + CL + 1.39, S1 + CL + 2.2))
    groove = cyl(9, S1, S1 + CL + .15) - add(*[ext(mf.CrossSection.circle(RIDGE[g], 96) ^ J.sector(90 * h + 90 + g * 45 * (1 if h == 0 else 1), 45.5, 9, False), S1 - 1, S1 + 3) for h in (0, 2) for g in (1, -1)], cyl(RIDGE[-1], S1 - 1, S1 + 3))
    notch = add(*[cyl(.62, S1, S1 + CL + .15, *J.polar(BUMP + .5, 180 * h - a)) for h in (0, 1) for a in range(-45, 46, 15)])
    tab = ext((mf.CrossSection.circle(10., 96) - circ(8.)) ^ J.sector(90, 6, 20, False), S0 - 1.2, S0 + 1.3)
    return add(s, tab) - groove - notch
def clip():
    """Fork that goes into the groove from behind; two bumps click in the notches of the spigot every 15 degrees."""
    root = -6.6; cs = mf.CrossSection.square((13.2, 17.)).translate((-6.6, -12.8)).offset(-.8).offset(.8, mf.JoinType.Round) - mf.CrossSection.square((9.5, 30)).translate((-4.75, root))
    cs = cs + circ(.5, BUMP + .5) + circ(.5, -BUMP - .5) + mf.CrossSection.square((.9, .8)).translate((BUMP + .45, -.4)) + mf.CrossSection.square((.9, .8)).translate((-BUMP - 1.35, -.4))
    return ext(cs, S1 + .05, S1 + .05 + CL)
CLIP = dict(bend_mm=.25, strain_percent=round(J.cantilever(.25, 1.85, 6.6), 2))
def collar():
    a = disc(11.6, S0, S1 + CL + .5, .7)
    cut = add(cyl(RS + .1, -20, 20), ext(mf.CrossSection.square((14.5, 11.9)).translate((-7.25, -6.4)) + mf.CrossSection.square((13.4, 60)).translate((-6.7, -66)) + circ(RS + .4), S1, 20),
              ext((mf.CrossSection.circle(10.3, 96) - circ(7.7)) ^ J.sector(90, 6 + 46, 20, False), S0 - 1, S0 + 1.6))
    return a, cut


# ------------------------------------------------------------------ 3. upper arm: front cheek with flange, collar, rear cheek on the stub
rkey, RX = tail_key(rc, "STS3032")
D = np.array([-.5135, -.858]); W = np.array([.858, -.5135])                   # in the roll frame: down, and square to it (to the body)
pegs = J.split_pegs(8., 2.6, 5., .12)
TR = rel(MR, MT)
def peg_frame(o, along, x=(1, 0, 0)): return J.at(np.asarray(o, float) - 4 * np.asarray(along, float), x, along)
LOW, ALONG = pt(TR, (-1.6, 0, -12.4))[1:], TR[1:3, 1] / np.linalg.norm(TR[1:3, 1]); RP = peg_frame([RX[1] + JOG, *LOW], [0, *ALONG])                    # pegs of the rear cheek, roll frame
def upper_arm():
    a, cut = collar(); q = lambda d, w=0.: tuple(D * d + W * w)
    low = pt(TR, (-1.2, 0, 0))[1:]
    front = add(disc(12.2, 2.65, 7.0, .8) - add(*[cyl(b, 6.5, 9) - cyl(a, 0, 9) for a, b in ((7.3, 8.), (9.2, 10.2))]), hull(slab(bar(q(8, 1.5), 7.5, q(10.6, 2.5), 5.8), 2.65, 6.6, .8), slab(bar(q(20.5), 5.2, q(21.5), 5.2), -3., 1.2, .8)),
                hull(slab(bar(q(20.5), 5.2, q(21.5), 5.2), -3., 1.2, .8), slab(circ(5.6, *low), -12., -6., .8)))
    boss = hull(slab(bar(tuple(LOW + ALONG * -4.6), 2.4, tuple(LOW + ALONG * 4.6), 2.4), RX[1] + JOG + .05, RX[1] + JOG + 7.2, .5), move(cyl(8., S0 + .2, S1 - .3), TR) ^ box((-40, -90, -90), (-19, 90, 90)))
    m = add(move(front, MR), move(a, MT), move(boss, MR) - move(cyl(30, S1, 30), MT), move(rf.add["module"], MR)) - move(cyl(30, -20, S0), MT)
    return m - move(cut, MT) - move(rf.cut["module"], MR) - move(add(cyl(11.6, -40, 2.4), cyl(15.4, -6.3, 2.65)), MR) - move(pegs.cut["host"], MR @ RP)
def on_stub(X, a, ra, b, rb, along, r0=7.6):
    """Cheek: round eye on the stub, then one step inwards to two pegs at b +- along."""
    a, b = np.asarray(a), np.asarray(b); J0 = (X[0] + JOG, X[1] + JOG)
    low = slab(mf.CrossSection.batch_hull([circ(ra, *a), circ(rb, *(b - along)), circ(rb, *(b + along))]), *J0, .4) - cyl(9.2, -60, 0); low = low.trim_by_plane((0., *(b / np.linalg.norm(b))), 8.)
    return add(slab(bar((0, 0), r0, tuple(a), ra), *X, .4), low) - cyl(JR + .1, -60, 0)
def upper_rear():
    m = on_stub(RX, LOW * .5, 5.4, LOW, 2.6, ALONG * 4.6) - (cyl(6.4, RX[0] - 1, RX[0] + .5) - cyl(5.6, RX[0] - 2, RX[0] + 2))
    return move(add(m, move(pegs.parts["pegs"], RP)), MR)


# ------------------------------------------------------------------ 4. lower half of the upper arm: spigot, column, elbow cradle
ec = J.cradle("SCS0009", "spline"); ef = J.flange("SCS0009", "spline"); ekey, EX = tail_key(ec, "SCS0009")
def arm_lower():
    T = rel(ME, MT); top = lambda y, z, s=-5.8: pt(T, (s, y, z))
    plate = move(add(disc(10.6, S0 - 3.9, S0 - .1, .6), hull(cyl(8.6, S0 - 3.8, S0 - 3.3), cyl(6.8, S0 - 9, S0 - 8))), T)
    deck = rbox((-28.4, -7.1, 17.6), (-1.2, 8.05, 21.3), .9)
    col = hull(move(cyl(6.8, S0 - 9, S0 - 8), T), rbox((-27.6, -6.6, 18), (-13., 7.2, 20.4), .9))
    rods = add(*[piston(top(y, z), e, 1.3, 2.1, .25, .7) for (y, z), e in zip(((-8.3, 3.6), (-8.3, -3.6), (8.3, 4.6), (8.3, -4.6)), ((-4.4, -5.2, 19.6), (-4.4, 6., 19.6), (-26.6, -5.2, 19.6), (-26.6, 6., 19.6)))])
    seats = add(*[slab(circ(3.4, x, z), 0, 2.2, .5).transform(np.array([[0, 1, 0, 0], [-1, 0, 0, -6.6], [0, 0, 1, 0]], float)) for x, z in ((-22., 14.5), (-13., 14.5))])      # two seats on the front face
    wire = move(add(cyl(RB, -14, 9), rod((-8, 0, 0), (-12, -1, -12), RB), rod((-12, -1, -12), (-18, -2, -24), RB)), T)
    m = add(ec.add["body"], plate, deck, col, rods, seats) - ec.cut["body"] - wire
    return add(move(m, ME), move(spigot(), MT) - move(cyl(RB, -20, 20), MT))


# ------------------------------------------------------------------ 5. forearm: outer cheek, bridge, wrist cradle, rods, lower ring; inner cheek
def small_ring(n0=J.numbers):
    """Wrist: same cradle with a smaller front ring; the post of the hand is its own flange."""
    def f(*a, **k): return {**n0(*a, **k), "plate": 7.5, "skirt": 8.6, "house": 10.1}
    return f
J.numbers, _n = small_ring(), J.numbers
wc = J.cradle("SCS0009", "spline", ears=False); wn = J.numbers("SCS0009", "spline"); J.numbers = _n
F = np.array([-.5233, -.8521]); G = np.array([.8521, -.5233])                 # elbow frame: along the forearm, and square to it (to the rear)
spegs = J.split_pegs(6., 2.0, 4., .12); EP = J.at([EX[1] + JOG, *(F * 14.9 - G * 3.6)], (1, 0, 0), [0, *G])                         # pegs of the inner cheek, elbow frame
XR, SNAP = (28.4, 32.6), (5.33, .27, 1.6)                                                              # lower ring, open to the rear, wrist frame; half opening, bend and strain when the post snaps in
def forearm():
    T = rel(ME, MW); q = lambda d, g=0.: tuple(F * d + G * g)
    cheek = add(disc(11.4, .05, 4.4, .7), disc(11.4, 2.5, 4.9, .5) - cyl(9.6, 4.4, 9), slab(bar(q(4), 10., q(15.5, -1), 7.), .05, 4.4, .8))
    link = hull(slab(bar(q(12, -1), 7.4, q(16.5, -1), 6.), .3, 3.8, .6), move(rbox((-27.5, -6.6, 17.4), (-16, 6.6, 20.9), .8), T))
    rail = lambda s: add(piston((-3., s * 7.2, 10.8), (XR[0] + 1.4, s * 4.6, 8.4), 1.35, 2., .2, .6))
    lower = add(disc(8.1, *XR, .6), hull(ball((XR[0] + 1.6, 4.6, 8.2), 1.6), ball((XR[0] + 1.6, -4.6, 8.2), 1.6), ball((XR[0] + 2.4, 4.6, 8.2), 1.6), ball((XR[0] + 2.4, -4.6, 8.2), 1.6), cyl(4, *np.add(XR, (.6, -.6)), 0, 3)))
    head = add(*[hull(ball((-2.5, s * 7.2, 10.8), 1.9), rbox((-9.5, s * 7.2 - 1.9, 9), (-5.5, s * 7.2 + 1.9, 13), .8)) for s in (1, -1)])
    seats = add(*[slab(circ(3.4, x, z), 0, 2., .5).transform(np.array([[0, 1, 0, 0], [-1, 0, 0, -6.6], [0, 0, 1, 0]], float)) for x, z in ((-23., 8.), (-11., 2.))])      # two seats on the front face
    w = add(wc.add["body"], seats, move(link, inv(T)), rail(1), rail(-1), lower, head, rbox((-28.4, -7.1, 14), (-20, 5.9, 20.6), .9)) - wc.cut["body"]
    w -= add(cyl(5.9, 3, 60), box((XR[0] - 1, 0, -SNAP[0]), (XR[1] + 5, 20, SNAP[0])), box((XR[0] - 1, 4.4, -9), (XR[1] + 5, 20, 6.2)), cyl(wn["plate"] + .3, wn["contact"] - .25, 3.))
    X0 = EX[1] + JOG + .05; b = add(slab(bar(q(14.9, -4.6), 1.9, q(14.9, 3.), 1.9), X0, -9.3, .4), hull(slab(bar(q(14.9, -4.6), 1.9, q(14.9, -1.), 1.9), X0, -9.3, .4), move(rbox((-28., -7.1, -7.6), (-25, -5.8, 17), .6), T)),
            hull(slab(bar(q(14.9, -4.6), 1.6, q(14.9, -1.5), 1.4), -12, -9.2, .3), slab(bar(q(16.9, -6), 1.5, q(17.2, -3), 1.5), -9., 3., .4)))
    cheek -= add(*[cyl(b, 3.9, 9) - cyl(a, 0, 9) for a, b in ((7.2, 7.9), (8.7, 9.6))])
    keep = add(*[cyl(r, a, e) for r, a, e in ((13.2, -29.9, -8.9), (15.05, -8.95, .05))])
    m = add(move(w, T), b, cheek, ef.add["module"]) - keep - ef.cut["module"] - spegs.cut["host"].transform(EP[:3])
    way = move(add(box((-60, wc.size["outside_y"][1] - 5.2, -7.), (-28.5, 9, 18.4)), box((-28.6, -6.1, -6.), (-28.4, 40, 17.4))), T)
    c = EP[1:3, 3] + 3 * G; face = ext(mf.CrossSection.batch_hull([circ(8.9), circ(6.1, *(c * .55)), circ(2.15, *(c - G * 4)), circ(2.15, *(c + G * 4))]), -60, X0 - .03)
    return move(m - way - face - move(wc.cut["body"] ^ box((-28.5, -50, -50), (50, 50, 50)), T), ME)
def inner_cheek():
    c = EP[1:3, 3] + 3 * G; m = on_stub(EX, c * .55, 5.8, c, 1.95, G * 4., 8.4) - (cyl(7.2, EX[0] - 1, EX[0] + .5) - cyl(6.3, EX[0] - 2, EX[0] + 2))
    return move(add(m, move(spegs.parts["pegs"], EP)), ME)


# ------------------------------------------------------------------ 6. hand: post on the spline, hand plugged on its end
XH, XE = 33.0, 44.0                                                           # the hand starts here; end of the plug
def post():
    teeth = ext(J.teeth("SCS0009", .03), wn["back"] - 1, .1); s = J.SERVO["SCS0009"]
    key = ext(circ(4.4) ^ mf.CrossSection.square((9, 6.4)).translate((-4.5, -3.2)), XH - .3, XE - .4)
    m = add(cyl(wn["skirt"], wn["back"], wn["step"]), cyl(wn["plate"], wn["back"], .3), J.cone(wn["plate"], 5.6, .29, 3.), cyl(5.6, 2.9, XH), key, J.cone(5.6, 5.1, XH - .01, XH + .01))
    m -= add(teeth, cyl(3., 4., XH - 6), *[J.cyl(5.7, x, x + .7) - cyl(5.1, x - 1, x + 2) for x in (22., 24., 26.)])
    snap = [box((XE - 10.6, -5, z - .45), (XE + 1, 5, z + .45)) for z in (0.,)]                                                          # slit: the end is a fork that springs along z
    lug = add(*[hull(box((XE - 3.4, -1.6, s * 3.1 - .1), (XE - .5, 1.6, s * 3.1 + .1)), box((XE - 3.3, -1.6, s * 3.35 - .1), (XE - 2.3, 1.6, s * 3.35 + .1))) for s in (1, -1)])
    return add(m, lug) - add(*snap)
def hand():
    o = L.load(CACHE / "hand-core.stl")                                          # made by hand_core.py from ref/outer.stl
    neck = disc(6.9, XH + .3, 45.6, .6)
    m = add(move(o, inv(MW)) - (cyl(60, 0, 44.5) - cyl(6.9, 0, 46)), neck)
    hole = add(ext(circ(4.45) ^ mf.CrossSection.square((9.1, 6.5)).translate((-4.55, -3.25)), 0, XE), box((XE - 3.5, -1.7, -3.65), (XE, 1.7, 3.65)))
    return move(m - hole, MW)


def build():
    P, N = {}, {}
    def put(name, body, m, what, colour="black", **k): P[name] = m; N[name] = dict(body=body, what=what, colour=colour, **k)
    def lock(pre, s, M, body):
        for a in ("pin_3", "pin_2"): put(f"a_{pre}_{a}", body, move(s.parts[a], M), f"steel, plain pin {a[-1]} mm", "steel")
        put(f"a_{pre}_ring", body, move(s.parts["lock_ring"], M), "resin; lock ring, a quarter turn"); put(f"a_{pre}_disc", body, move(s.parts["cover_disc"], M), "resin; cover disc of the lock", "steel")
    put("a_stub_chest", "chest", move(rc.add["body"] - rc.cut["body"], MS), "resin; stand-in for the chest", stub=True)
    put("t_shoulder_pitch_servo", "chest", move(J.servo("STS3032"), MS), "Feetech STS3032, uncut", stub=True)
    for a, b, w in (("horn", "a_stub_horn", "aluminium horn of the servo"), ("horn_pins", "a_stub_wires", "steel, four pins 1.6 mm"), ("flange", "a_stub_flange", "resin; flange of the chest")): put(b, "shoulder", move(sf.parts[a], MS), w, stub=True)
    lock("shoulder", sf, MS, "shoulder")
    put("a_yoke", "shoulder", yoke(), "resin; yoke, carries the roll servo and the shoulder pad")
    put("a_shoulder_roll_servo", "shoulder", move(J.servo("STS3032"), MR), "Feetech STS3032, uncut"); put("a_roll_key", "shoulder", move(rkey, MR), "resin; slide key with the rear bearing stub")
    for a, b, w in (("horn", "a_roll_horn", "aluminium horn of the servo"), ("horn_pins", "a_roll_wires", "steel, four pins 1.6 mm"), ("flange", "a_roll_flange", "resin; flange on the horn")): put(b, "upper_arm", move(rf.parts[a], MR), w)
    lock("roll", rf, MR, "upper_arm")
    put("a_upper_arm", "upper_arm", upper_arm(), "resin; front cheek and collar of the twist ring"); put("a_upper_rear", "upper_arm", upper_rear(), "resin; rear cheek on the bearing stub"); put("a_twist_clip", "upper_arm", move(clip(), MT), "resin; fork that holds the twist ring and clicks")
    put("a_arm_lower", "arm_lower", arm_lower(), "resin; spigot, column and cradle of the elbow servo"); put("a_elbow_servo", "arm_lower", move(J.servo("SCS0009"), ME), "Feetech SCS0009, uncut"); put("a_elbow_key", "arm_lower", move(ekey, ME), "resin; slide key with the inner bearing stub")
    put("a_elbow_flange", "forearm", move(ef.parts["flange"], ME), "resin; flange on the spline"); lock("elbow", ef, ME, "forearm")
    put("a_forearm", "forearm", forearm(), "resin; outer elbow cheek, wrist cradle, two rods and lower ring"); put("a_elbow_cheek", "forearm", inner_cheek(), "resin; inner elbow cheek on the bearing stub", "steel")
    put("a_wrist_servo", "forearm", move(J.servo("SCS0009", False), MW), "Feetech SCS0009, ears cut off flush"); put("a_wrist_key", "forearm", move(wc.parts["key"], MW), "resin; slide key with heel")
    put("a_wrist_post", "hand", move(post(), MW), "resin; wrist post on the spline"); put("a_hand", "hand", hand(), "resin; palm core and posed fingers, one piece")
    return P, N


def steps():
    seat = lambda M, d: (np.asarray(M)[:3, :3] @ d).round(6).tolist()
    nm = lambda pre, host: dict(lock_ring=f"a_{pre}_ring", cover_disc=f"a_{pre}_disc", module=host, pin_3=f"a_{pre}_pin_3", pin_2=f"a_{pre}_pin_2")
    snap = lambda part, host, s=pegs: [{**b, "part": part, "overlap_between": [[part, host]]} for b in s.bends]
    S = [J.step(rc, "servo", MR, "roll servo with horn, wires and flange into the yoke", dict(servo="a_shoulder_roll_servo"), ["a_roll_horn", "a_roll_wires", "a_roll_flange"]),
         J.step(rc, "key", MR, "roll key with the bearing stub, until it clicks", dict(key="a_roll_key", body="a_yoke")),
         dict(step="two steel pins into the upper arm", parts=["a_roll_pin_3", "a_roll_pin_2"], way_out_world=seat(MR, (-1, 0, 0)), against=["a_upper_arm"]),
         J.step(rf, "module", MR, "upper arm onto the roll flange", dict(module="a_upper_arm"), ["a_roll_pin_3", "a_roll_pin_2"]),
         J.step(rf, "lock_ring", MR, "roll lock ring, a quarter turn until it clicks", nm("roll", "a_upper_arm")), J.step(rf, "cover_disc", MR, "roll cover disc; goes in only on a closed lock", nm("roll", "a_upper_arm")),
         dict(step="elbow servo and flange into the cradle", parts=["a_elbow_servo", "a_elbow_flange"], way_out_world=seat(ME, (0, 1, 0)), against=["a_arm_lower"]),
         {**J.step(ec, "key", ME, "elbow key with the bearing stub, until it clicks", dict(key="a_elbow_key", body="a_arm_lower")), "against": ["a_arm_lower", "a_elbow_servo", "a_elbow_flange"]},
         dict(step="wrist servo and wrist post into the forearm", parts=["a_wrist_servo", "a_wrist_post"], way_out_world=seat(MW, (0, 1, 0)), against=["a_forearm"], snap=[dict(part="a_wrist_post", hook="post into the open lower ring", bend_mm=SNAP[1], strain_percent=SNAP[2], overlap_between=[["a_wrist_post", "a_forearm"]])]),
         {**J.step(wc, "key", MW, "wrist key, until it clicks", dict(key="a_wrist_key", body="a_forearm")), "against": ["a_forearm", "a_wrist_servo", "a_wrist_post"]},
         dict(step="two steel pins into the forearm", parts=["a_elbow_pin_3", "a_elbow_pin_2"], way_out_world=seat(ME, (-1, 0, 0)), against=["a_forearm"])]
    low, fore = ["a_arm_lower", "a_elbow_servo", "a_elbow_flange", "a_elbow_key"], ["a_forearm", "a_wrist_servo", "a_wrist_post", "a_wrist_key", "a_elbow_pin_3", "a_elbow_pin_2"]
    el = nm("elbow", "a_forearm")
    S += [{**J.step(ef, "module", ME, "forearm onto the elbow flange", dict(module="a_forearm"), fore[1:]), "against": low},
          {**J.step(ef, "lock_ring", ME, "elbow lock ring, a quarter turn until it clicks", el), "against": low + fore}, {**J.step(ef, "cover_disc", ME, "elbow cover disc; goes in only on a closed lock", el), "against": low + fore + ["a_elbow_ring"]},
          dict(step="inner elbow cheek onto the stub, two split pegs into the forearm", parts=["a_elbow_cheek"], way_out_world=seat(ME, (-1, 0, 0)), snap=snap("a_elbow_cheek", "a_forearm", spegs), against=low + fore + ["a_elbow_ring", "a_elbow_disc"])]
    allf = low + fore + ["a_elbow_ring", "a_elbow_disc", "a_elbow_cheek"]
    S += [dict(step="lower arm with its spigot into the collar from below", parts=allf, way_out_world=seat(MT, (-1, 0, 0))),
          dict(step="fork clip from behind into the groove of the spigot", parts=["a_twist_clip"], way_out_world=seat(MT, (0, 0, -1)), snap=[dict(part="a_twist_clip", hook="two bumps of the fork", overlap_between=[["a_twist_clip", "a_arm_lower"]], **CLIP)]),
          dict(step="rear cheek onto the stub, two split pegs into the upper arm; closes the way of the fork", parts=["a_upper_rear"], way_out_world=seat(MR, (-1, 0, 0)), snap=snap("a_upper_rear", "a_upper_arm")),
          dict(step="hand onto the wrist post until it clicks", parts=["a_hand"], way_out_world=seat(MW, (1, 0, 0)), snap=[dict(part="a_wrist_post", hook="two halves of the post end", bend_mm=.27, strain_percent=round(J.cantilever(.27, 2.75, 7.7), 2), overlap_between=[["a_hand", "a_wrist_post"]])])]
    for s in S:
        s["group"] = "frame"
        if s["parts"][0] in ("a_roll_ring", "a_elbow_ring"): M = MR if "roll" in s["parts"][0] else ME; s["path"] += [(M @ J.turned(90, d) @ inv(M)).round(7).tolist() for d in range(9, 31)]
    return S
def shoulder_steps(all_parts):
    """The arm goes onto the chest as one piece; ring and disc slide in from below through the gap between plate and cradle."""
    T = lambda d, z, a=0.: MS @ J.turned(a, d) @ inv(MS) + np.r_[np.c_[np.zeros((3, 3)), [0, -max(0., z - 40), -min(z, 40.)]], np.zeros((1, 4))]      # 40 mm down, then out to the rear
    ring = [T(0, 0, a) for a in range(0, 91, 5)] + [T(d, 0, 90) for d in np.arange(.2, 3.35, .2)] + [T(3.36, z, 90) for z in range(1, 111)]
    dsc = [T(d, 0) for d in np.arange(0, 2.15, .15)] + [T(2.17, z) for z in range(0, 111)]
    n = dict(lock_ring="a_shoulder_ring", cover_disc="a_shoulder_disc", module="a_yoke"); r, d = J.step(sf, "lock_ring", MS, "shoulder lock ring from below, a quarter turn until it clicks", n), J.step(sf, "cover_disc", MS, "shoulder cover disc from below; goes in only on a closed lock", n)
    r["path"] = [q.round(7).tolist() for q in ring]; d.pop("way_out_world"); d["path"] = [q.round(7).tolist() for q in dsc]
    return [dict(group="plug in", step="arm onto the shoulder flange of the chest", parts=all_parts, way_out_world=[-1, 0, 0], plug_in=True), {**r, "group": "plug in"}, {**d, "group": "plug in"}]


# ------------------------------------------------------------------ places for the armour
SEATS = [  # armour part, name, frame part, frame matrix, point near the surface, direction out of the frame
    ("shoulder_pad_front", "yoke_front_top", "a_yoke", I, (-47.2, 3.2, 383.), (0, 1, 0)), ("shoulder_pad_front", "yoke_ridge_front", "a_yoke", MR, (-4.6, 0, 20.6), (0, 0, 1)),
    ("shoulder_pad_rear", "yoke_rear_top", "a_yoke", I, (-47.2, -29.6, 384.), (0, -1, 0)), ("shoulder_pad_rear", "yoke_ridge_rear", "a_yoke", MR, (-26., 0, 20.6), (0, 0, 1)), ("shoulder_pad_rear", "yoke_rear_low", "a_yoke", I, (-47.2, -29.6, 368.), (0, -1, 0)),
    ("upper_arm_white_front", "cradle_front_inner", "a_arm_lower", ME, (-22., -8.8, 14.5), (0, -1, 0)), ("upper_arm_white_front", "collar_front", "a_arm_lower", MT, (-6.45, 2., 10.6), (0, 0, 1)), ("upper_arm_white_front", "collar_inner", "a_arm_lower", MT, (-6.45, 10.6, 0.), (0, 1, 0)),
    ("upper_arm_white_rear", "deck_rear_inner", "a_arm_lower", ME, (-23., 8.05, 19.4), (0, 1, 0)), ("upper_arm_white_rear", "collar_rear", "a_arm_lower", MT, (-6.45, 5., -9.3), (0, .4, -.92)),
    ("upper_arm_gold_front", "cradle_front_outer", "a_arm_lower", ME, (-13., -8.8, 14.5), (0, -1, 0)), ("upper_arm_gold_front", "collar_outer_front", "a_arm_lower", MT, (-6.45, -8.5, 6.4), (0, -.8, .6)),
    ("upper_arm_gold_rear", "deck_rear_outer", "a_arm_lower", ME, (-5.5, 8.05, 19.4), (0, 1, 0)), ("upper_arm_gold_rear", "collar_outer_rear", "a_arm_lower", MT, (-6.45, -8.5, -6.4), (0, -.8, -.6)),
    ("forearm_white_front", "wrist_cradle_front_high", "a_forearm", MW, (-23., -8.6, 8.), (0, -1, 0)), ("forearm_white_front", "wrist_cradle_front_low", "a_forearm", MW, (-11., -8.6, 2.), (0, -1, 0)), ("forearm_white_front", "wrist_cradle_inner", "a_forearm", MW, (-14., 0, -7.85), (0, 0, -1)),
    ("forearm_white_rear", "rail_head_rear", "a_forearm", MW, (-6., 9.1, 11.), (0, 1, 0)), ("forearm_white_rear", "wall_inner_rear", "a_forearm", MW, (-20., 2., -7.85), (0, 0, -1)), ("forearm_white_rear", "bar_end_rear", "a_forearm", MW, (30.4, 6.2, 8.2), (0, 1, 0)),
    ("forearm_gold_front", "rail_head_front", "a_forearm", MW, (-6., -9.1, 11.), (0, -1, 0)), ("forearm_gold_front", "bar_end_front", "a_forearm", MW, (30.4, -6.2, 8.2), (0, -1, 0)),
    ("forearm_gold_rear", "link_outer_high", "a_forearm", MW, (-22., 1., 20.6), (0, 0, 1)), ("forearm_gold_rear", "link_outer_low", "a_forearm", MW, (-18., 1., 20.6), (0, 0, 1)),
    ("cuff", "bar_middle", "a_forearm", MW, (30.4, 0., 9.8), (0, 0, 1)), ("cuff", "bar_corner", "a_forearm", MW, (30.4, 5.4, 9.4), (0, .6, .8)),
    ("blade", "through_the_cuff", "a_forearm", MW, (30.4, 3., 9.8), (0, 0, 1)), ("blade", "rail_head_corner", "a_forearm", MW, (-6., 8.2, 13.), (0, .3, .95)),
    ("palm", "palm_high", "a_hand", MW, (50., 0., -7.), (0, 0, -1)), ("palm", "palm_low", "a_hand", MW, (58., -3., -9.), (0, 0, -1)),
    ("hand_back", "back_high", "a_hand", MW, (50., 0., 7.), (0, 0, 1)), ("hand_back", "back_low", "a_hand", MW, (58., -3., 5.), (0, 0, 1))]
def runs(m, p, d, reach=25.):
    """Solid stretches of m on the line p + t d, as (t0, t1)."""
    M = J.at(p, d, (.3, .5, .8)); return sorted((round(b[0], 2), round(b[3], 2)) for b in (q.bounding_box() for q in (move(m, inv(M)) ^ box((-reach, -.02, -.02), (reach, .02, .02))).decompose()))
POSES = [{}] + [{j: a} for j, r in (("shoulder_roll", (30, 60, 90)), ("arm_twist", (-45, 45)), ("elbow", (-90, -45, 35, 70)), ("wrist", (-90, 90))) for a in r]
def bosses(P, N):
    T = L.load(UP / "contract/territory-arm.stl"); out = []; own = {n: b["body"] for n, b in N.items() if not b.get("stub")}
    whole = {b: add(*[P[n] for n in own if own[n] == b]) for b in set(own.values())}; at = [L.fk(C["joints"], q) for q in POSES]
    def clear(o, v, body, most):                                              # tallest post of 4.6 mm that meets nothing in any single joint
        for h in np.arange(math.floor(most * 2) / 2, .4, -.5):
            c = move(cyl(2.3, .05, h), J.at(o, v, (.3, .5, .8)))
            if all((move(c, T[body]) ^ move(m, T[b])).volume() < .02 for T in at for b, m in whole.items() if b != body): return float(h)
        return 0.
    for arm, name, part, M, p, d in SEATS:
        o, v = pt(M, p), M[:3, :3] @ (np.array(d, float) / np.linalg.norm(d)); near = min(runs(P[part], o, v), key=lambda r: abs(r[1]), default=None)
        if near is None: print("!! no surface at", name); continue
        o = o + v * near[1]; skin = next((b for a, b in runs(T, o, v) if a <= .05 and b > 0), 0.)
        out.append(dict(armour=arm, name=name, body={"a_yoke": "shoulder", "a_arm_lower": "arm_lower", "a_forearm": "forearm", "a_hand": "hand"}[part], part=part, point=o.round(2).tolist(), direction=v.round(4).tolist(), solid_behind_mm=round(near[1] - near[0], 2), to_skin_mm=round(skin, 2)))
        out[-1]["free_post_mm"] = clear(o, v, out[-1]["body"], min(8., max(skin - 1.2, 1.)))
    return out


def save(m, path):
    q = m.to_mesh(); t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False); tmp = path.with_suffix(".tmp"); tmp.write_bytes(trimesh.exchange.stl.export_stl(t)); os.replace(tmp, path)
def dump(d, path): tmp = path.with_suffix(".tmp"); tmp.write_text(json.dumps(d, indent=1), encoding="utf8"); os.replace(tmp, path)
def main():
    (OUT / "stl").mkdir(parents=True, exist_ok=True); P, N = build()
    for n, m in P.items():
        k = len(m.decompose()); v = m.volume()
        if m.status() != mf.Error.NoError or k != (4 if n.endswith("wires") else 1): print("!!", n, m.status(), k, "solids", [round(x.volume(), 2) for x in m.decompose()][:8])
        save(m, OUT / "stl" / f"{n}.stl")
    rows = [dict(name=n, file=f"{n}.stl", copies=2, kind="frame", module="arm", what=N[n]["what"], colour=N[n]["colour"], **({"stub": True} if N[n].get("stub") else {})) for n in P]
    dump(dict(parts=rows), OUT / "manifest.json")
    jn = ("shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist"); kj = {n: {k: C["joints"][n][k] for k in ("parent", "child", "point", "axis")} | ({"servo": C["joints"][n]["servo"]} if C["joints"][n]["servo"] else {}) for n in jn}
    kj["arm_twist"]["catch"] = dict(parts=["a_twist_clip", "a_arm_lower"], until_deg=45, **CLIP)
    own_rules = json.loads((HERE / "pose-rules.json").read_text(encoding="utf8")); rules = {k: [r for r in C[k] if k == "avoid" or r["joint"] in jn] + own_rules[k] for k in ("least_angle", "avoid")}
    bodies = {b: dict(parts=[n for n in P if N[n]["body"] == b]) for b in ("chest", "shoulder", "upper_arm", "arm_lower", "forearm", "hand")}
    dump(dict(joints=kj, bodies=bodies, limits_deg={n: dict(range=C["joints"][n]["range"]) for n in jn}, sides=dict(middle=[]), **rules), OUT / "kinematics.json")
    late = ["a_shoulder_ring", "a_shoulder_disc"]; own = [n for n in P if not N[n].get("stub") and n not in late]
    S = steps(); S.insert(0, dict(group="frame", step="two steel pins into the yoke", parts=["a_shoulder_pin_3", "a_shoulder_pin_2"], way_out_world=(MS[:3, :3] @ [-1, 0, 0]).tolist(), against=["a_yoke"]))
    dump(dict(parts_not_placed=[], order=S + shoulder_steps(own)), OUT / "build-order.json")
    dump(dict(about="Places where a boss with a peg hole can stand on the frame (world mm, left arm, direction = out of the frame). solid_behind_mm: material under the point; to_skin_mm: from the point to territory-arm.stl along the direction; free_post_mm: tallest post of 4.6 mm diameter there that keeps 1.2 mm to the skin and meets no other body of the arm in single joint moves (at least 1 mm is tried).", bosses=bosses(P, N)), OUT / "bosses.json")
    print({n: round(m.volume() / 1000, 2) for n, m in P.items() if N[n]["what"].startswith("resin")})
    return P, N


if __name__ == "__main__": main()

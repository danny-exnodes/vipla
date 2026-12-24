"""Shoulder cap, LEFT arm: one unbroken dome (a_cap) that slides over a lid (a_cap_lid) under it. Replaces a-pad3.
The dome turns about two steel pins hidden under its top edge, K degrees per degree of shoulder_roll: a steel pin in the front cheek of the upper arm with a small roller on it runs in a groove on the inner side of the dome, so it opens AND closes without a spring.
Why a roller and why there: the force of the pin always points through the common centre of the two turns (x -96.8, z 318.5), so its lever about the hinge depends only on the place of the pin. At the first place (-71.3, 368.5) a plain pin locked itself at friction 0.3 at every angle.
Needs the joint cap_lift and the body cap in kinematics.json (see frame_change.json). Run: "$VIPLA_PY" build.py (about 80 s; "new" behind it recalculates the fields kept in env/cache, needed after every change of dome, play, neighbours or K), then tools/inside.py arm --piece a-pad5
The warnings "cut off by its box" belong to cutting bodies only (cheeks, corner of the yoke, inner side of the ears); no part of this piece reaches its box."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "a-pad3"))
from shape import *                                                       # dome D, outline, lip, block: the same outer surface as before
TMP = TMP.parent / "join/cap/fields"; TMP.mkdir(parents=True, exist_ok=True); HERE = pathlib.Path(__file__).resolve().parent; UBW = pathlib.Path(UB)
V, K, TOPR = np.array([-51.5, 0, 393.5]), .68, 81                        # hinge axis of the dome, degrees per degree of roll, largest roll
CAM, RP, RR, RH = np.array([-73.6, 0, 368.3]), .5, 1.2, .55                # pin of the arm in the rest pose, its radius; radius of the roller and of its hole
PLAY, BIAS, ROLL_IN = .10, .07, 55.                                       # of the roller in the groove, per side; the groove lies BIAS to one side, so that the dome, which its weight closes, rests 0.03 from its drawn place; roll angle at which the pin goes in through the window
SAG, LIFT, CREDIT = -.9, 1.7, .22                                        # degrees the dome can close or open by all play together (groove, roller on its pin, hinge pins 0.05); there the gaps may be CREDIT smaller
Y0, YR, Y1, YP, Y2, YF = 9.42, (9.17, 9.8), 9.9, 10.05, 10.2, 11.05      # rib of the dome from y0, roller, floor of the wide groove, end of the pin, floor of the narrow groove, front of the rib. So flat because only 0.64 of the dome is left in front of the groove where it begins
WAY = np.array([-0.8, 0, 0.6])                                           # way out of the dome with its lid: no y, the dome closes round the shoulder in front and behind
EARS, BAR = [(-7.4, -5.4), (-18.0, -16.0)], (-15.85, -7.55)                 # y ranges of the ears of the dome and of the hinge barrel of the lid
PINS = [(-9.3, -4.45), (-18.95, -14.1)]                                    # y ranges of the hinge pins: 0.95 stands out of the ear for the pliers; the barrel is solid between them, so no pin can slide inwards out of its ear
PIN0, PINC = 5.75, 7.9                                                     # inner end of the groove pin, floor of the recess round it. Pushed in by 1.0 through the window it leaves roller and groove, then the dome comes off; its outer 1.1 mm can be gripped in the recess
PEGS = dict(front=(4.5 * WAY + (-57.2, -4.0, 388.5), 2.3, 6.1, 2.6, 5.0, 2.3), rear=(4.5 * WAY + (-57.2, -22.8, 388.5), 2.3, 6.1, 2.6, 5.0, 2.3), low=(4. * WAY + (-75.8, -14.0, 364.7), 1.9, 5.4, 2.0, 4.0, 1.75))      # of the lid: contact, boss r and length, peg d and length, post r (places of a-pad3)
RHOS = np.arange(0, TOPR + .1, 1.5)
def turn(p, c, a): c_, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d = p - c; return np.stack([d[:, 0] * c_ + d[:, 2] * s, d[:, 1], -d[:, 0] * s + d[:, 2] * c_], 1) + c
def path(r, p=CAM, d=0.): return turn(turn(p[None], AX, r), V, -K * r - d)[0]
def lever(r):
    """of the force of the pin about the hinge of the dome, mm"""
    t = path(r + .5) - path(r - .5); w = path(r) - V; return abs(t[0] * w[0] + t[2] * w[2]) / math.hypot(t[0], t[2])
def locus(rs=np.arange(0, TOPR + .1, 1.)): return np.stack([path(r, d=math.degrees(BIAS / lever(r))) for r in rs])      # middle of the groove in the dome
def ycyl(x, z, y0, y1, r, n=48): return rod((x, y0, z), (x, y1, z), r, n)
def crush(c, y0, y1, r, at, w=.2):
    """crush ribs in a hole along y: rounded, their crests at radius r from the axis"""
    return add([ycyl(c[0] + (r + w) * math.cos(math.radians(a)), c[2] + (r + w) * math.sin(math.radians(a)), y0, y1, w, 32) for a in at])
def sweep(pts, y0, y1, r): return mf.Manifold.batch_boolean([mf.Manifold.batch_hull([ycyl(a[0], a[2], y0, y1, r, 32), ycyl(b[0], b[2], y0, y1, r, 32)]) for a, b in zip(pts, pts[1:])], mf.OpType.Add)
LO5, HI5 = np.array([-96., -42, 334]), np.array([-40., 20, 404]); H5 = .25; N5 = np.round((HI5 - LO5) / H5).astype(int) + 1
P5 = np.stack(np.meshgrid(*[LO5[i] + H5 * np.arange(N5[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
def look(F, lo, p, h=H5): return at(F, lo, p, h, 9.)
def full(sel, v, far=9.): F = np.full(len(P5), far, np.float32); F[sel] = v; return F.reshape(N5)
def lowest5(F, lo, p, f, angles, h=H5, play=()):
    """smallest distance over the range; f(points, roll, degrees of play); in the poses with play CREDIT less is enough"""
    m = np.full(len(p), 9., np.float32)
    for a in angles:
        for d in (0, *play): m = np.minimum(m, look(F, lo, f(p, a, d) if play else f(p, a), h) + (CREDIT if d else 0))
    return m


WHOLE = UBW / "whole/out/stl"
def part(n): f = UBW / f"arm/frame/stl/{n}.stl"; return L.load(f if f.exists() else WHOLE / f"{n}.stl", .01)
def old(b, skip=()): return [n for n in L.read(UBW / "whole/out/kinematics.json")["bodies"][b]["parts"] if n not in ("a_pad_top", "a_pad_swing", *skip) and not n.startswith("a_cap")]


def no_slivers(m, deep=.28, reach=.62):
    """takes away edges and webs thinner than about 0.6 mm: what lies more than `reach` from a point `deep` inside"""
    return m ^ solid(field(nd.distance_transform_edt(sdf(m, LO5, HI5, H5) > -deep).astype(np.float32) * H5 - reach, LO5), LO, HI)
def pin_way(s, n): y = [np.array([0, s * t, 0]) for t in np.linspace(0, n, 5)]; return y[:-1] + [np.array([a, s * n, -.38 * a]) for a in np.linspace(0, 12, 13)]
PINWAY = [pin_way(1, 4.1), pin_way(-1, 4.1)]                              # front, rear: shifts from the mounted place


LIDWAY = L.unit([math.cos(math.radians(70)), -.05, -math.sin(math.radians(70))])      # way of the lid out of the dome, on the bench


def fin():
    """black plate under the servo tray of the yoke: closes the sight between the block of the dome and the gold plate. It hangs inside the smallest radius of the arm round its roll axis; its ends reach behind the rear cheek and the front slope of the upper arm"""
    plate = lambda q, x0, x1: mf.Manifold.hull_points(np.array([(x, y, z) for x in (x0, x1) for y, z in q]))
    flap = mf.Manifold.hull_points(np.array([(x + dx, y + dy, z) for x, y in ((-63.3, -28.1), (-60.3, -30.6)) for dx, dy in ((.4, .42), (-.4, -.42)) for z in (350., 359.)]))
    return plate([(-29.2, 360.4), (-29.2, 350.), (-7., 350.), (-4.6, 352.6), (-4.6, 360.4)], -64.1, -62.9) + flap + plate([(-13., 359.), (-13., 348.6), (-6.6, 348.6), (-4.4, 350.7), (-2.8, 352.3), (-2.8, 359.)], -63.1, -61.8)


def saved(key, f):
    q = TMP / f"{key}.npy"
    if "new" in sys.argv or not q.exists(): np.save(q, f())
    return np.load(q)


def drive():
    """steel pin and roller of the groove; hole in the front cheek of the upper arm: held by three crush ribs, which press it against the side with the thin wall; from PIN0 on the ribs are higher and are the stop"""
    c = lambda y0, y1, r, n=48: ycyl(CAM[0], CAM[2], y0, y1, r, n); ribs = lambda y0, y1, press: crush(CAM, y0, y1, RP - press, (100, 180, 260))
    return c(PIN0, YP, RP), c(*YR, RR, 64) - c(9, 11, RH), c(4.4, 9.8, RP + .015) - ribs(PIN0, 9.9, .045) - ribs(4.3, PIN0, .09) + c(PINC, 9.8, 1.3)


def mats(W_): return [np.vstack([np.c_[np.eye(3), w], [0, 0, 0, 1]]).tolist() for w in W_]


def window():
    """roll angle at which the pin of the groove goes in from the front, and its place in the dome"""
    return ROLL_IN, locus(rs=[ROLL_IN])[0]


def dome_extras():
    """ears of the hinge, rib with the groove (wide for the roller, narrow for the end of the pin); what is cut out of them"""
    Lc = locus(); e = Lc[-1] - Lc[-2]; first, more = path(0.), np.stack([path(0.), *Lc, Lc[-1] + e / np.linalg.norm(e) * .35]); rw = RR + PLAY      # the closed end of the groove stands PLAY behind the roller of the hanging arm and is the stop of the dome
    rib = sweep([first] + Lc[::3].tolist() + [more[-1]], Y0, YF, rw + .85); groove = sweep(more, Y0 - 1, Y1, rw) + sweep(more, Y0 - 1, Y2, RP + .2)
    ears = [mf.Manifold.batch_hull([ycyl(V[0], V[2], a, b, 1.6), L.box((V[0] - 3.5, a, V[2] + 1.5), (V[0] + 1.6, b, V[2] + 6))]) for a, b in EARS]
    r, w = window(); return rib, groove + ycyl(w[0], w[2], Y1 - .05, 14, 1.05), add(ears)      # the window begins below the floor of the wide groove: no fin of 0.1 is left on its rim


def main():
    raw = vmax(OUT, -(D + WALL)); near5 = np.where(kit.ev(raw, P5) < 1.2)[0]; p = P5[near5]; bk = L.read(UBW / "whole/out/kinematics.json")["bodies"]
    SB = saved("SB", lambda: sdf(solid(raw, LO, HI), LO5, HI5, H5))
    # ---- arm: chamfer of the front cheek where the dome slides past it
    r = np.where(kit.ev(vmax(abs(Y - 5.5) - 5.5, R_ - 24), P5) < 0)[0]; G = saved("G", lambda: full(r, lowest5(SB, LO5, P5[r], lambda q, a, d: turn(turn(q, AX, a), V, -K * a - d), RHOS, play=(SAG,))))
    cut = solid(vmax(field(G, LO5) - .56, 3.0 - Y, Y - 9.6), [-86, 2, 342], [-50, 10, 386]); ua = part("a_upper_arm"); steel, roller, bore = drive(); E = []
    r = np.where(kit.ev(vmax(abs(Y + 33.5) - 3.5, R_ - 26), P5) < 0)[0]; GR = saved("GR", lambda: full(r, lowest5(SB, LO5, P5[r], lambda q, a, d: turn(turn(q, AX, a), V, -K * a - d), RHOS, play=(SAG,)))); ur = part("a_upper_rear")
    rcut = solid(vmax(field(GR, LO5) - .56, Y + 31.2, -36.5 - Y), [-90, -37, 342], [-50, -30, 392])
    far = nd.distance_transform_edt(sdf(ur - rcut, LO5, HI5, H5) > -.3).astype(np.float32) * H5; rcut += solid(vmax(.66 - field(far, LO5), Y + 31.2, -36.5 - Y, X + 66, -80 - X, 357 - Z, Z - 380), [-81, -37, 356], [-65, -30, 381]); print("cut from the rear cheek mm3", round((rcut ^ ur).volume(), 1), L.bounds(rcut ^ ur).round(1).tolist())
    z = (ua - cut) ^ L.box((-86, 3, 342), (-66, 9.6, 364)); far = nd.distance_transform_edt(sdf(z, LO5, HI5, H5) > -.55).astype(np.float32) * H5; cut += solid(vmax(.85 - field(far, LO5), 3.2 - Y, Y - 9.6, X + 68, Z - 362), [-86, 2, 342], [-60, 10, 366])      # no needle left beside the cut
    chop = cut ^ ua; print("cut from the arm mm3", round(chop.volume(), 1), L.bounds(chop).round(1).tolist())
    LA, HA = np.array([-104., -50, 322]), np.array([-20., 32, 436]); LC, HC = np.array([-60., -60, 330]), np.array([-30., 45, 430]); LS, HS = np.array([-96., -50, 334]), np.array([-30., 40, 440])
    SA = saved("SA", lambda: sdf((add([part(n) if n not in ("a_upper_arm", "a_upper_rear") else ua - cut if n == "a_upper_arm" else ur - rcut for n in old("upper_arm")]) + turned(add([part(n) for n in old("arm_lower")]).trim_by_plane((0, 0, 1), 320).simplify(.03), "arm_twist", range(-45, 46, 9))).simplify(.02), LA, HA, .3))
    SC = saved("SC", lambda: sdf(add([L.load(f, .02) for f in WHOLE.glob("t_*.stl") if f.stem in bk["chest"]["parts"]]), LC, HC, .3)); SY = saved("SY", lambda: sdf(add([part(n) for n in old("shoulder")]), LS, HS, .3))
    c0, c1 = np.array([-66., -31, 386]), np.array([-60., -27, 393]); near_ = np.where((abs(P5 - (c0 + c1) / 2) < (c1 - c0) / 2 + 2).all(1))[0]; Gy = full(near_, lowest5(SB, LO5, P5[near_], lambda q, a, d: turn(q, V, -K * a - d), RHOS, play=(SAG, LIFT))); ycut = solid(field(Gy, LO5) - .55, c0, c1)
    print("cut from the corner of the yoke mm3", round((ycut ^ part("a_yoke")).volume(), 2))
    def chest(q, a, d=0):
        z = turn(q, V, K * a + d); k = z[:, 0] > -52; m = np.full(len(q), 9., np.float32)
        if k.any(): m[k] = lowest(SC, LC, z[k], range(-20, 91, 5), .3, pitch)
        return m
    def room():
        f = lowest5(SA, LA, p, lambda q, a, d: turn(turn(q, V, K * a + d), AX, -a), RHOS, .3, (SAG,)); fy = lowest5(SY, LS, p, lambda q, a, d: turn(q, V, K * a + d), RHOS, .3, (SAG, LIFT)); fc = np.min([chest(p, a, d) + (CREDIT if d else 0) for a in RHOS[::3] for d in (0, SAG, LIFT)], 0); fy[((p > c0) & (p < c1)).all(1)] = 9; w = kit.ev(raw, p) < 0
        for n, v in (("arm", f), ("shoulder", fy), ("chest", fc)): i = (v < .3) & w; print("dome cut back for", n, round(int(i.sum()) * H5 ** 3, 1), "mm3", p[i].min(0).tolist() if i.any() else "", p[i].max(0).tolist() if i.any() else "")
        return full(near5, np.minimum(np.minimum(f, fy), fc))
    F = saved("F", room); plate, groove, ears = dome_extras()
    keep = solid(vmax(vmin(D + .55, -57 - X), X + 44.9, .42 - field(saved("rest", lambda: np.minimum(look(SC, LC, P5, .3), look(SY, LS, P5, .3)).reshape(N5)), LO5)), LO, HI)
    pins = [ycyl(V[0], V[2], *y, .6, 32) for y in PINS]
    cap = solid(vmax(raw, .46 - field(F, LO5)), LO, HI) + ((plate + (ears ^ solid(D + .55, LO, HI))) ^ keep) - groove ; cap = main_body(no_slivers(main_body(cap, 3.0)) + rod((-71.3, 11.15, 364.7), (-71.3, 11.15, 369.), .22, 24), 3.0) - (ycyl(V[0], V[2], -25, -3, .615, 32) - crush(V, -25, -3, .56, (90, 210, 330)))      # the short rod fills the sharp root between skin and block
    # ---- lid: a shell of even thickness close under everything that sweeps past
    SCAP = sdf(cap, LO5, HI5, H5); inn = np.where(kit.ev(vmax(D + .9, -36 - Y, Y - 5, 362 - Z), P5) < 0)[0]; q = P5[inn]
    d = np.minimum(lowest5(SCAP, LO5, q, lambda z, a, d: turn(z, V, -K * a - d), RHOS, play=(SAG, LIFT)), lowest5(SA, LA, q, lambda z, a: turn(z, AX, -a), RHOS, .3)); dy = np.minimum(look(SY, LS, q, .3), np.min([lowest(SC, LC, q, [a], .3, pitch) for a in range(-20, 91, 10)], 0))
    FD, FY = field(full(inn, d, -3.), LO5), field(full(inn, dy, 9.), LO5); W_ = [float(v) for v in WAY]
    e = vmax(.46 - FD, FD - 1.5, 369 - Z, -30.35 - Y, Y - 3.2, X + 49.6, vmin(-D - 4.5, -58 - X))
    web = vmax(.46 - FD, abs(Y - sum(BAR) / 2) - (BAR[1] - BAR[0]) / 2, abs(X + 52.6) - 2.0, V[2] - Z); e = vmin(e, web)
    for c, _, _, _, _, rp in PEGS.values():
        U = [X - float(c[0]), Y - float(c[1]), Z - float(c[2])]; h = sum(U[i] * W_[i] for i in range(3)); rr = kit.sqrt(sum((U[i] - h * W_[i]) ** 2 for i in range(3))); e = vmin(e, vmax(rr - rp, .03 - h, h - 12, .46 - FD))
    lid = no_slivers(solid(vmax(e, .36 - FY), LO, HI)) + ycyl(V[0], V[2], *BAR, 1.5) - ycyl(V[0], V[2], -25, PINS[1][1] + .1, .65, 48) - ycyl(V[0], V[2], PINS[0][0] - .1, -3, .65, 48); by, hy = [], []
    for n, (c, rb, lb, dd, l, _) in PEGS.items():
        lid -= rod(c + .03 * WAY, c - (lb + 1) * WAY, rb + .15)
    for m in pins:      # way out of the hinge pins: along y out of the ear, then inwards over the edge of the lid
        lid -= mf.Manifold.batch_boolean([mf.Manifold.batch_hull([rod((V[0] + a[0], L.bounds(m)[0][1] + a[1], V[2] + a[2]), (V[0] + a[0], L.bounds(m)[1][1] + a[1], V[2] + a[2]), .85) for a in (u, w)]) for u, w in zip(PINWAY[m is pins[1]][3:], PINWAY[m is pins[1]][4:])], mf.OpType.Add)
    rough = cap.simplify(.01); lid -= add([q for q in (rough.translate(tuple(-LIDWAY * a)) ^ lid for a in np.arange(.5, 26, .5)) if not q.is_empty()])      # so that it comes out of the dome on the bench
    lid = main_body(no_slivers(main_body(lid, 30), .36, .72) + (lid ^ ycyl(V[0], V[2], BAR[0] - .1, BAR[1] + .1, 1.6)), 30)
    for n, (c, rb, lb, dd, l, _) in PEGS.items():
        g, h, en = split_peg(c, -WAY, [0, 1, 0], dd, l, part="a_cap_lid"); lid += g; hy.append(h); by.append(rod(c, c - lb * WAY, rb)); E.append({**en, "hook": f"split peg {n}"})
    lid = main_body(lid, 1.0); by = add(by) - L.put(L.servo("STS3032", True), SK.C["servos"]["a_shoulder_roll_servo"]["matrix"])
    return dict(a_cap=cap, a_cap_lid=lid, a_cap_roller=roller, a_cap_pin_front=pins[0], a_cap_pin_rear=pins[1], a_cap_groove_pin=steel, yoke_bosses=by, yoke_fin=fin(), yoke_holes=add(hy), yoke_corner=ycut, arm_cuts=cut, rear_cuts=rcut, arm_holes=bore), E


def save_painted(cap, path):
    """STL of the dome, area 1 (black) = lip, block and everything inside, in the attribute bytes. Triangles are split where the edge of the white crosses them, so the colour line is smooth"""
    q = cap.to_mesh(); v, t = np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts).astype(int); f = np.maximum(kit.ev(white, v) - .05, -(kit.ev(D, v) + .85)); f[abs(f) < 1e-4] = 1e-4; g = f > 0
    mix = g[t].any(1) & ~g[t].all(1); k = t[mix]; n = g[k].sum(1); lone = np.where(n == 1, np.argmax(g[k], 1), np.argmin(g[k], 1)); a, b, c = (k[np.arange(len(k)), (lone + i) % 3] for i in range(3))
    def cross(i, j): lo, hi = np.minimum(i, j), np.maximum(i, j); w = np.clip(f[lo] / (f[lo] - f[hi]), .03, .97)[:, None]; return (v[lo] * (1 - w) + v[hi] * w).astype(np.float32)
    A, B, C, ab, ac = v[a].astype(np.float32), v[b].astype(np.float32), v[c].astype(np.float32), cross(a, b), cross(a, c); st = lambda *z: np.stack(z, 1)
    T = np.concatenate([v[t[~mix]].astype(np.float32), st(A, ab, ac), st(ab, B, C), st(ab, C, ac)]); area = np.concatenate([g[t[~mix]][:, 0], g[a], ~g[a], ~g[a]]); d = np.zeros(len(T), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); d["v"] = T; d["a"] = area
    pathlib.Path(path).write_bytes(b"\0" * 80 + np.uint32(len(d)).tobytes() + d.tobytes()); return int(d["a"].sum()), len(d)


if __name__ == "__main__":
    S, E = main(); roll_in, _ = window(); lo = dict(kind="frame", colour="steel")
    parts = [dict(name="a_cap", body="cap", kind="shell", colour="white", what="resin; one-piece dome of the shoulder cap, turns on two steel pins in the lid, moved by the pin of the arm in its groove; lip and block painted", paint=dict(cap=["white", "shoulder_pad"], lip=["black", "pad_lip"])),
             dict(name="a_cap_lid", body="shoulder", kind="shell", colour="black", what="resin; lid under the dome with the hinge barrel, three split pegs into the yoke; hidden at rest"),
             dict(name="a_cap_roller", body="upper_arm", kind="frame", colour="black", what="resin; roller 2.4 x 0.63 with a hole of 1.1, turns on the pin of the groove, so that the drive cannot lock itself"),
             dict(name="a_cap_pin_front", body="cap", what="steel; hinge pin 1.2 x 4.85, held by three crush ribs in the front ear of the dome, 0.95 stands out for the pliers", **lo), dict(name="a_cap_pin_rear", body="cap", what="steel; hinge pin 1.2 x 4.85, held by three crush ribs in the rear ear of the dome, 0.95 stands out for the pliers", **lo),
             dict(name="a_cap_groove_pin", body="upper_arm", what="steel; pin 1.0 x 4.3, held by three crush ribs in the front cheek of the upper arm, carries the roller that runs in the groove of the dome; pushed in by 1 mm it sets the dome free", **lo)]
    doc = dict(finished=False, parts=parts, frame_edits=[dict(part="a_yoke", add=["yoke_bosses.stl", "yoke_fin.stl"], subtract=["yoke_holes.stl", "yoke_corner.stl"]), dict(part="a_upper_arm", subtract=["arm_cuts.stl", "arm_holes.stl"]), dict(part="a_upper_rear", subtract=["rear_cuts.stl"])],
               press_fits=[[a, b, round((S[a] ^ (S[b] if b in S else part(b) - S["arm_holes"])).volume(), 4)] for a, b in (("a_cap_pin_front", "a_cap"), ("a_cap_pin_rear", "a_cap"), ("a_cap_groove_pin", "a_upper_arm"))]); write(HERE, S, doc); E = measured(E, HERE)
    for e in E: print(e["part"], e["hook"], "free length", e["free_length_mm"], "strain", e["strain"], "%")
    on = dict(a_cap_lid="a_yoke"); sn = lambda n: [dict(part=n, hook=e["hook"], bend_mm=e["bend"], strain_percent=e["strain"], overlap_between=[[n, on[n]]]) for e in E if e["part"] == n]; g = ["a_cap", "a_cap_lid", "a_cap_pin_front", "a_cap_pin_rear", "a_cap_roller"]
    doc["steps"] = [dict(step=f"roller from behind into the groove of the dome, held there by the tip of the steel pin put into the window from the front (bench)", parts=["a_cap_roller"], way_out_world=[0., -1., 0.], pose_deg=dict(shoulder_roll=roll_in), against=["a_cap"]),
                    dict(step="lid into the dome (bench)", parts=["a_cap_lid"], way_out_world=LIDWAY.tolist(), against=["a_cap", "a_cap_roller"]),
                    dict(step="front hinge pin from the front, inside the dome (bench)", parts=["a_cap_pin_front"], path=mats(PINWAY[0]), against=["a_cap", "a_cap_lid"], press_fit=[["a_cap_pin_front", "a_cap"]]), dict(step="rear hinge pin from the rear, inside the dome (bench)", parts=["a_cap_pin_rear"], path=mats(PINWAY[1]), against=["a_cap", "a_cap_lid"], press_fit=[["a_cap_pin_rear", "a_cap"]]),
                    dict(step=f"arm raised to {roll_in:.0f} degrees: dome with its lid onto the yoke, three split pegs", parts=g, way_out_world=WAY.tolist(), pose_deg=dict(shoulder_roll=roll_in), after=["a_shoulder_cover"], snap=sn("a_cap_lid")),
                    dict(step=f"arm still raised to {roll_in:.0f} degrees: steel pin from the front through the window of the dome and the roller into the front cheek, pushed until it meets the higher ribs (its end is then 0.15 below the floor of the groove). To take the dome off: arm to {roll_in:.0f} degrees, push this pin 1 mm further in through the window with a 0.8 rod, then pull the dome off outwards and up; the pin is taken out afterwards with tweezers in the recess round it", parts=["a_cap_groove_pin"], way_out_world=[0., 1., 0.], pose_deg=dict(shoulder_roll=roll_in), press_fit=[["a_cap_groove_pin", "a_upper_arm"]])]
    (HERE / "piece.json").write_text(json.dumps(doc, indent=1), encoding="utf-8"); print("painted", save_painted(S["a_cap"], HERE / "a_cap.stl")); print("window at roll", roll_in)
    (HERE / "frame_change.json").write_text(json.dumps(dict(why="a_cap turns against the yoke, driven by the roll of the arm: angle = K * shoulder_roll", joints=dict(cap_lift=dict(parent="shoulder", child="cap", point=V.tolist(), axis=[0., 1., 0.])), bodies=dict(cap=dict(parts=[])), limits_deg=dict(shoulder_roll=dict(why="81 instead of 90 of the contract: the groove that drives the shoulder cap a_cap ends there, and its gaps are made for 0 to 81", drives=dict(shoulder_roll=1.0, cap_lift=K)))), indent=1), encoding="utf-8")
    print({n: (round(m.volume(), 1), L.bounds(m).round(1).tolist(), len(m.decompose())) for n, m in S.items()})

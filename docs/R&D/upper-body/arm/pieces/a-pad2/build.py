"""Shoulder cap in two parts, LEFT arm. a_pad_top stays on the yoke, a_pad_swing hangs on the roll cheek and swings with the arm, so no slot is needed.
Run: "$VIPLA_PY" build.py [new]   (new = calculate the swept room again, about 2 minutes)"""
import hashlib
from shape import *
shape_text = (pathlib.Path(__file__).resolve().parent / "shape.py").read_text(encoding="utf-8")
WAY = L.unit([-0.79, 0.148, 0.594]); OUTW = np.array([-1., 0, 0])         # way out of the top part and of the swinging part
RHO = np.array([(-34, 23), (-30, 21.4), (-28, 19.95), (-26, 19.6), (-24, 19.3), (-22, 19.1), (-20, 18.95), (-18, 19.0), (-16, 19.2), (-14, 19.4), (-12, 19.5), (-10, 19.3), (-8, 18.9), (-6, 18.0), (-4, 16.95), (-2.5, 16.2), (4, 16.2)], float)
a_ = lambda t, p: np.array(p) + t * WAY
TOP = dict(front=(a_(4.5, (-57.2, -4.0, 388.5)), 2.3, 6.1, 2.6, 5.0, 2.3), rear=(a_(4.5, (-57.2, -22.8, 388.5)), 2.3, 6.1, 2.6, 5.0, 2.3), low=(a_(4.0, (-75.8, -14.0, 364.7)), 1.9, 5.4, 2.0, 4.0, 1.75))      # contact, boss r and length, peg d and length, post r (places of a-upper-pad)
NECK, COLLAR, DISC = np.array([-73.6, 1.9, 352.2]), np.array([-81.0, -17.0, 348.1]), np.array([-77.6, 6.2, 369.5])       # contact points of the swinging part on a_upper_arm


DEBUG = {}


def arm_bosses(): return [rod(p, p - 5 * OUTW, 1.9) for p in (NECK, COLLAR)]


def swing_posts():
    f = lambda p, root: mf.Manifold.batch_hull([rod(p + .04 * OUTW, p + 1.6 * OUTW, 1.75), mf.Manifold.sphere(1.0, 24).translate(root)])
    return dict(neck=f(NECK, (-79.5, .9, 353.6)), collar=f(COLLAR, (-84.2, -16.2, 353.2)), pin=rod(DISC + [-.2, 0, 0], DISC + [-1.5, 0, 0], 1.2))


def sturdy(e, h=H):
    """leaves out what is thinner than about 0.6 mm"""
    v = grid(e).reshape(N); return field(nd.distance_transform_edt(v > -.3).astype(np.float32) * h - .72, GL)


def layer(ob, thick=.95, h=.25, m=46.):
    """One layer under the outermost place where the body ob is at least 0.65 mm deep, with risers where that depth jumps. -> expression, recess depth over the unrolled dome"""
    n = int(2 * m / h) + 1; u, v = np.meshgrid(*[np.linspace(-m, m, n)] * 2, indexing="ij"); a = np.hypot(u, v) + 1e-9; w = a / 26; F = SK.PF
    d = (np.cos(w)[..., None] * F[:, 0] + (np.sin(w) * u / a)[..., None] * F[:, 1] + (np.sin(w) * v / a)[..., None] * F[:, 2]).reshape(-1, 3); g = np.zeros(len(d), bool); rr = np.zeros(len(d)); q = w.ravel() < 2.2
    t = np.arange(0, 48, .5); dd = np.stack([kit.ev(D, SK.PC + d[q] * s) for s in t], 1); rr[q] = t[np.argmax(dd > 0, 1)]                      # radius of the dome along each ray, then finer
    for s in (.1, .02): c = np.arange(-6, 1) * s; dd = np.stack([kit.ev(D, SK.PC + d[q] * (rr[q] + k)[:, None]) for k in c], 1); rr[q] += c[np.argmax(dd > 0, 1)]
    k = np.arange(0, 7.5, .1); P = [SK.PC + d[q] * np.maximum(rr[q] - s, 1)[:, None] for s in k]; O = np.stack([kit.ev(ob, x) for x in P], 1) < 0; DD = np.stack([kit.ev(D, x) for x in P], 1); area = kit.ev(OUT, P[4]) < .2
    run = O.copy()
    for s in range(1, 7): run[:, :-s] &= O[:, s:]
    run[:, -7:] = False; ok = run.any(1) & (np.take_along_axis(DD, np.argmax(run, 1)[:, None], 1)[:, 0] > -4.6); dep = np.full(n * n, np.nan); dep[np.where(q)[0][ok]] = -np.take_along_axis(DD, np.argmax(run, 1)[:, None], 1)[ok, 0]
    hole = np.zeros(n * n, bool); hole[np.where(q)[0][area & ~ok]] = True; dep = dep.reshape(n, n); f = np.nan_to_num(dep, nan=0.); r = int(1.0 / h); disk = np.hypot(*np.mgrid[-r:r + 1, -r:r + 1]) <= r
    T = lambda z: kit.lookup2(*UV, kit.Tab(np.array([-m, -m]), (h, h), z.astype(np.float32)))
    return vmax(ob, -(D + T(nd.grey_dilation(f, footprint=disk)) + thick), D + T(nd.grey_erosion(f, size=3)) - .12), dep, hole.reshape(n, n)


def biggest(m):
    c = sorted(m.decompose(), key=lambda q: -q.volume()); print("left out, loose under the other part:", [round(q.volume(), 1) for q in c[1:]]); return c[0]


def neck_cut(ln):
    """room for the shell of the swinging part in the front cheek and its neck"""
    return solid(vmax(-(D + wall_a(ln) + .1), ln - .5, white - .25, D - 4, 1 - Y), LO, HI)


def build(new=False):
    ln = lines(); wa = wall_a(ln); FR = frame(body("upper_arm") + ["a_arm_lower"]); chamfer = L.load(OLD / "cheek_chamfer.stl"); nk = chamfer + neck_cut(ln)
    if new:
        for n in ("CF", "CU"): (TMP / f"{n}.npy").unlink(missing_ok=True)
    CF, CU = frame_fields((add([FR[n] for n in body("upper_arm")]) - chamfer) + add(arm_bosses()) + turned(FR["a_arm_lower"].trim_by_plane((0, 0, 1), 322).simplify(.02), "arm_twist", range(-45, 46, 5)).simplify(.03))
    oa = swing_field(CF, ln); key = TMP / f"S-{hashlib.md5((shape_text + str(new) + 'posts').encode()).hexdigest()[:10]}.npy"
    if not key.exists(): np.save(key, top_room(oa, CU, wa, add(list(swing_posts().values()))))
    S = np.load(key); FS = field(np.load(TMP.parent / 'a-upper/F.npy'), GL); st, ss = field(S, GL), field(nd.gaussian_filter(np.minimum(S, 3), 1.2), GL)
    # recess of the top part: one clean band above the joint, where collar, neck and band of the arm pass
    ob = vmax(smax(OUT, .4 - ss, 1.0), .33 - st)
    a = shell_a(oa, wa)
    t, dep, hole = layer(ob); t = vmax(t, -(ln + 3.2), .3 - FS, vmin(-29.8 - Y, 383 - Z)); a, t = vmax(a, sturdy(a)), vmax(t, sturdy(t)); np.savez(TMP / 'dep.npz', dep=dep, hole=hole)
    # posts under the top part
    posts = None
    for p, _, _, _, _, rp in TOP.values():
        V = [X - float(p[0]), Y - float(p[1]), Z - float(p[2])]; h = sum(V[i] * float(WAY[i]) for i in range(3)); rr = kit.sqrt(sum((V[i] - h * float(WAY[i])) ** 2 for i in range(3)))
        q = vmax(rr - rp, .03 - h, h - 14, ob + .5, R_ - kit.interp(Y, RHO[:, 0], RHO[:, 1], 1.0) + .4 - vmax(TH - 21, 0) * .35, .2 - FS); posts = q if posts is None else vmin(posts, q)
    if DEBUG: DEBUG.update(locals()); return
    around = lambda m, g: add([m.translate((g * np.array(q)).tolist()) for q in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
    A, B = biggest(solid(a, LO, HI) - around(FR['a_upper_rear'], .13) - around((FR['a_upper_arm'] - nk).trim_by_plane((0, 1, 0), 1), .13) - around(add(arm_bosses()), .1)), biggest(solid(vmin(t, posts), LO, HI)); E, plugA, plugB, by, hy, hu, bu = [], [], [], [], [], [], arm_bosses()
    for n, (p, rb, lb, d, l, _) in TOP.items():
        g, h, e = split_peg(p, -WAY, [0, 1, 0], d, l, part="a_pad_top"); plugB.append(g); hy.append(h); by.append(rod(p, p - lb * WAY, rb)); E.append({**e, "hook": f"split peg {n}"})
    inside = solid(vmax(D + .9, 340 - Z), LO, HI); up = add([FR[n] for n in ("a_upper_arm", "a_upper_rear")]) - nk
    posts_a = swing_posts()
    for n, p in (("neck", NECK), ("collar", COLLAR)):
        g, h, e = split_peg(p, -OUTW, [0, 1, 0], 2.0, 4.0, part="a_pad_swing"); plugA.append(g); hu.append(h + rod(p, p + 6 * OUTW, 2.1)); E.append({**e, "hook": f"split peg {n}"})
        plugA.append(posts_a[n])
    pin = rod(DISC + [3.6, 0, 0], DISC + [-1.2, 0, 0], .75); hu.append(rod(DISC + [3.9, 0, 0], DISC + [-4, 0, 0], .79)); plugA.append(pin); plugA.append(posts_a['pin'])
    return A, B, plugA, plugB, add(by) - L.put(L.servo("STS3032", True), SK.C["servos"]["a_shoulder_roll_servo"]["matrix"]), add(hy), add(bu), add(hu), nk, E, up


def paint(path):
    """area 1 (black) = dark lip and block round the white cap, written in the attribute bytes of the STL"""
    b = np.fromfile(path, np.uint8); d = b[84:].view(np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); c = d["v"].mean(1).astype(float); d["a"] = kit.ev(white, c) > .05; b.tofile(path); return int(d["a"].sum())


if __name__ == "__main__":
    A, B, pa, pb, by, hy, bu, hu, nk, E, up = build("new" in sys.argv); here = pathlib.Path(__file__).resolve().parent
    A2 = main_body(A + (add([pa[1], pa[3], pa[5]]) - (add([up, bu]) - hu)), 5); swing, top = A2 + pa[0] + pa[2] + pa[4], B + add(pb)
    near_neck = A2 ^ L.box((-76, 5, 355.5), (-66, 11, 360.5)); nk += add([near_neck.translate((-t, dy, dz)) for t in np.arange(.3, 5.2, .3) for dy, dz in ((0, 0), (.06, 0), (0, -.06), (0, .06))])      # way out of the lip along the neck, 0.4 mm3
    # notches 2 mm wide for prying off: under the rear end of the lip, and at the inner rim behind, beside the chest
    q = L.box((-95, -27, 340), (-70, -25, 365)); swing -= L.box((-95, -27, 340), (-70, -25, L.bounds(swing ^ q)[0][2] + 1.2)); q = L.box((-60, -22, 385), (-40, -20, 405)); top -= L.box((L.bounds(top ^ q)[1][0] - 1.2, -22, 385), (-40, -20, 405))
    lp = lambda n: dict(colour="white", kind="shell", paint={f"cap_{n}": ["white", "shoulder_pad"], f"lip_{n}": ["black", "pad_lip"]})
    parts = [dict(name="a_pad_top", body="shoulder", what="resin; upper part of the shoulder cap, three split pegs into the yoke; lip painted", **lp("top")), dict(name="a_pad_swing", body="upper_arm", what="resin; lower and outer part of the shoulder cap, swings with the arm, two split pegs and one pin into the front cheek; lip painted", **lp("swing"))]
    doc = dict(finished=True, parts=parts, frame_edits=[dict(part="a_yoke", add=["yoke_bosses.stl"], subtract=["yoke_holes.stl"]), dict(part="a_upper_arm", add=["arm_bosses.stl"], subtract=["arm_cuts.stl", "arm_holes.stl"])])
    S = dict(a_pad_top=top, a_pad_swing=swing, yoke_bosses=by, yoke_holes=hy, arm_bosses=bu, arm_cuts=nk, arm_holes=hu); write(here, S, doc); E = measured(E, here)
    for e in E: print(e["part"], e["hook"], e["free_length_mm"], e["strain"], "%")
    on = dict(a_pad_top="a_yoke", a_pad_swing="a_upper_arm"); sn = lambda n: [dict(part=n, hook=e["hook"], bend_mm=e["bend"], strain_percent=e["strain"], overlap_between=[[n, on[n]]]) for e in E if e["part"] == n]
    doc["steps"] = [dict(step="upper part of the shoulder cap, three split pegs into the yoke", parts=["a_pad_top"], way_out_world=WAY.tolist(), snap=sn("a_pad_top")),
                    dict(step="swinging part of the shoulder cap from outside, two split pegs and a pin into the front cheek", parts=["a_pad_swing"], way_out_world=OUTW.tolist(), before=["a_uarm_gold"], snap=sn("a_pad_swing"))]
    (here / "piece.json").write_text(json.dumps(doc, indent=1), encoding="utf-8"); print("painted", [paint(here / f"{n}.stl") for n in on]); print({n: (round(m.volume()), round(m.surface_area()), len(m.decompose())) for n, m in S.items()})

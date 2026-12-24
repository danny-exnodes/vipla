"""Shoulder cap as ONE dome, LEFT arm. It hangs on a plain steel pin on top of the yoke by two snap clips; the front and rear cheeks of the rolling arm push it up as cams, weight brings it back.
Run: "$VIPLA_PY" build.py [new]     (new = calculate the swept room again)"""
import hashlib, time
from shape import *
T0 = time.time(); say = lambda *a: print(f"{time.time() - T0:5.1f}", *a, flush=True)
HERE = pathlib.Path(__file__).resolve().parent
BASE = UB.parents[2] / "env/cache/upper-body/fix2/capA/base"      # arm put together from all finished pieces but a-pad3
KN = json.loads((BASE / "kinematics.json").read_text(encoding="utf-8")); H4 = .25
CAM, FREE = .12, .36                                         # gap where the arm carries the cap, and everywhere else
RS = np.arange(0, ROLL + .1, 1.5)
PIN, YP, LUG, CLIPS = 1.0, (-19.5, -5.7), (-16.0, -10.4), ((-19.6, -16.4), (-8.8, -5.6))        # pin radius, its ends, lug and clips along y
MOUTH = turn(np.array([0., 0, -1]), (0, 0, 0), -K * ROLL)    # way of the cap onto the pin (straight down with the arm raised to 81 deg), seen from the cap
CL, CH = np.array([-93., -41, 345]), np.array([-43., 20, 402])
LWL, LWH = [-108., -46, 326], [-52., 24, 396]
YKL, YKH = [-104, -44, 326], [-34, 18, 403]


def parts(b): return {n: L.load(BASE / f"stl/{n}.stl", .01) for n in KN["bodies"][b]["parts"] if (BASE / f"stl/{n}.stl").exists()}
def kept(key, f):
    p = TMP / f"{key}.npy"
    if "new" in sys.argv or not p.exists(): np.save(p, f()); say(key)
    return np.load(p)


import numba


@numba.njit(parallel=True, fastmath=True)
def _low(S, lo, h, x0, step, n, M, far):
    """min over the matrices M of the field S at M * point, for every point of a grid"""
    out, arg = np.empty((n[0], n[1], n[2]), np.float32), np.zeros((n[0], n[1], n[2]), np.int16); a, b, c = S.shape
    for i in numba.prange(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                p0, p1, p2, best = x0[0] + i * step, x0[1] + j * step, x0[2] + k * step, far
                for m in range(len(M)):
                    q = M[m]; u = (q[0, 0] * p0 + q[0, 1] * p1 + q[0, 2] * p2 + q[0, 3] - lo[0]) / h; v = (q[1, 0] * p0 + q[1, 1] * p1 + q[1, 2] * p2 + q[1, 3] - lo[1]) / h; w = (q[2, 0] * p0 + q[2, 1] * p1 + q[2, 2] * p2 + q[2, 3] - lo[2]) / h
                    if u < 0 or v < 0 or w < 0 or u >= a - 1 or v >= b - 1 or w >= c - 1: continue
                    I, J, K_ = int(u), int(v), int(w); u -= I; v -= J; w -= K_
                    e = ((S[I, J, K_] * (1 - u) + S[I + 1, J, K_] * u) * (1 - v) + (S[I, J + 1, K_] * (1 - u) + S[I + 1, J + 1, K_] * u) * v) * (1 - w) + ((S[I, J, K_ + 1] * (1 - u) + S[I + 1, J, K_ + 1] * u) * (1 - v) + (S[I, J + 1, K_ + 1] * (1 - u) + S[I + 1, J + 1, K_ + 1] * u) * v) * w
                    if e < best: best = e; arg[i, j, k] = m
                out[i, j, k] = best
    return out, arg


def swept(S, slo, lo, hi, *turns, lever=False):
    """smallest distance of the points of a box to a field S over the motion. turns: (centre, degrees per degree of roll), the first one is done first"""
    lo = np.asarray(lo, float); n = np.round((np.asarray(hi) - lo) / H4).astype(np.int64) + 1; M = []
    for r in RS:
        m = np.eye(4)
        for c, k in turns: m = L.rot(c, AY, float(k * r)) @ m
        M.append(m[:3])
    F, arg = _low(S.astype(np.float32), np.asarray(slo, float), H4, lo, H4, n, np.array(M), 9.)
    if not lever: return F
    # share of a push of the arm on the cap that turns the cap (1 = square to the arm of the hinge, 0 = straight at the pin), at the angle where the two come nearest
    k = np.argwhere(np.abs(F) < 1.2); A = np.array(M)[arg[tuple(k.T)]]; p = lo + k * H4; q = np.einsum("nij,nj->ni", A[:, :, :3], p) + A[:, :, 3]; at = lambda v: nd.map_coordinates(S, ((v - np.asarray(slo)) / H4).T, order=1, mode="nearest")
    g = -np.stack([at(q + d) - at(q - d) for d in np.eye(3) * .4], 1); g /= np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]; h = q - HINGE; V = np.zeros(F.shape, np.float32); V[tuple(k.T)] = (h[:, 2] * g[:, 0] - h[:, 0] * g[:, 2]) / np.hypot(h[:, 0], h[:, 2]); return np.stack([F, V])


def clip_solid():
    """two U clips open towards MOUTH, blind at the outer ends"""
    m = np.array([MOUTH[0], MOUTH[2]]); b = np.array([-m[1], m[0]]); P = lambda a, c: tuple(np.array([HINGE[0], HINGE[2]]) + a * m + c * b)
    r, hw, t = PIN + .05, .90, .8; w = math.asin(hw / r); arc = lambda s: [(r * math.cos(x), s * r * math.sin(x)) for x in np.linspace(math.pi / 2, w, 14)]
    leg = lambda s: [(-3.6, s * r), (0, s * r)] + arc(s)[1:] + [(r * math.cos(w) + .25, s * hw), (1.35, s * (r + .25)), (1.35, s * (r + t - .15)), (1.15, s * (r + t)), (-3.6, s * (r + t))]
    seat = [(-3.6, -.5), (-3.6, .5)] + [(-r * math.cos(x), r * math.sin(x)) for x in np.linspace(.48, -.48, 9)]
    root = [(-9, -(r + t)), (-9, r + t), (-2.35, r + t), (-2.35, -(r + t))]
    def poly(q): c = mf.CrossSection([[P(*v) for v in q]]); return c if c.area() > 0 else mf.CrossSection([[P(*v) for v in q[::-1]]])
    U = mf.CrossSection.batch_boolean([poly(leg(1)), poly(leg(-1)), poly(seat), poly(root)], mf.OpType.Add); W = mf.CrossSection.batch_boolean([U, poly([(-3, -r), (r * math.cos(w), -r), (r * math.cos(w), r), (-3, r)]), poly([(0, -hw), (1.35, -hw), (1.35, hw), (0, hw)])], mf.OpType.Add)
    along = lambda c, y0, y1: c.extrude(y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0]], float))      # outline in (x, z), along y
    out = []
    for i, (y0, y1) in enumerate(CLIPS):
        e = (y0 - .85, y0 + .01) if i == 0 else (y1 - .01, y1 + .85); out += [along(U, y0, y1), along(W, *e)]
    long = r * math.cos(w) + 2.35; return add(out), dict(bend=round(2 * (PIN - hw), 2), strain=round(1.5 * t * 2 * (PIN - hw) / long ** 2 * 100, 2), leg=round(long, 2))      # the outer leg is one with the dome, the inner one bends alone


def lug():
    q = mf.Manifold.batch_hull([rod((HINGE[0], LUG[0], HINGE[2]), (HINGE[0], LUG[1], HINGE[2]), 2.1), L.box((-54.6, LUG[0], 386.2), (-49.6, LUG[1], 386.6))])
    return q + mf.Manifold.batch_hull([L.box((-54.6, LUG[0], 386.2), (-49.6, LUG[1], 386.7)), L.box((-55.6, LUG[0], 384.6), (-48.6, LUG[1], 385.0))])


def pin(r=PIN, a=0.): return rod((HINGE[0], YP[0] - a, HINGE[2]), (HINGE[0], YP[1] + a, HINGE[2]), r)


def paint(path, areas):
    """areas: functions of points, > 0 = this area; the last one that applies wins. Written in the attribute bytes"""
    b = np.fromfile(path, np.uint8); d = b[84:].view(np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); c = d["v"].mean(1).astype(float); a = np.zeros(len(c), np.uint16)
    for i, f in enumerate(areas): a[f(c) > 0] = i + 1
    d["a"] = a; b.tofile(path); return np.bincount(a).tolist()


def dark(p):
    """> 0 where the cap is black: rim, block and all that lies deeper than 0.7 under the white face. The border runs along the wall of the white edge"""
    return np.maximum(kit.ev(white, p) - .3, -kit.ev(D, p) - .7)


def split_at(m, f, eps=.02):
    """new edges along f = 0 on the surface, so that a colour ends in a clean line. The solid stays closed"""
    q = m.to_mesh(); v = np.asarray(q.vert_properties)[:, :3].astype(float); t = np.asarray(q.tri_verts).astype(int); s = np.asarray(f(v), float).copy(); s[np.abs(s) < eps] = eps * 1e-3; E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); E = np.sort(E, 1); cut = s[E[:, 0]] * s[E[:, 1]] < 0
    U_, inv = np.unique(E[cut], axis=0, return_inverse=True); w = s[U_[:, 0]] / (s[U_[:, 0]] - s[U_[:, 1]]); nv = v[U_[:, 0]] + (v[U_[:, 1]] - v[U_[:, 0]]) * w[:, None]; idx = np.full(len(E), -1); idx[cut] = len(v) + inv.ravel(); e = idx.reshape(3, -1).T      # new vertex on the edges 01, 12, 20
    out = [t[(e < 0).all(1)]]
    for k in range(3):                                       # the corner between edge k and edge k - 1 stands alone
        a, b = e[:, k], e[:, (k + 2) % 3]; z = (a >= 0) & (b >= 0); p, q1, q2 = t[z, k], t[z, (k + 1) % 3], t[z, (k + 2) % 3]; a, b = a[z], b[z]; out += [np.stack([p, a, b], 1), np.stack([a, q1, q2], 1), np.stack([a, q2, b], 1)]
    return mf.Manifold(mf.Mesh(np.concatenate([v, nv]).astype(np.float32), np.concatenate(out).astype(np.uint32)))


def build():
    key = hashlib.md5((HERE / "shape.py").read_bytes()).hexdigest()[:8]; up, sh, low = parts("upper_arm"), parts("shoulder"), parts("arm_lower"); J = KN["joints"]["arm_twist"]; say("loaded")
    S = kept(f"S-{key}", lambda: sdf(solid(SHELL, LO, HI), LO, HI, H4))
    AL, AH = [-94., -40, 341], [-52., 16, 394]; YL, YH = [-72., -34, 380], [-44., 6, 394]
    DF = kept(f"DM-{key}", lambda: swept(S, LO, AL, AH, (RA, 1), (HINGE, -K), lever=True))          # cap as the arm meets it
    YF = kept(f"YF-{key}", lambda: swept(S, LO, YL, YH, (HINGE, -K)))                          # cap as the yoke meets it
    DF, LEV = DF; df, yf = field(DF, AL), field(YF, YL); dfs = field(nd.gaussian_filter(DF, 1.6), AL)
    good = nd.gaussian_filter(np.clip((LEV - .45) / .12, 0, 1), 1.2); g = field(FREE + (CAM - FREE) * good.astype(np.float32), AL)      # only places with a good lever carry the cap
    arm_cut = solid(vmin(dfs, df) - g, AL, AH, .2); rear = kit.clip((Y * -1 - 26) * 2, 0, 1); yoke_cut = solid(yf - (rear * (CAM - FREE) + FREE), YL, YH, .2); say("cuts")
    LOWF = kept("low2", lambda: sdf(add([L.put(add(list(low.values())).trim_by_plane((0, 0, 1), 320).simplify(.02), L.rot(J["point"], J["axis"], float(a))) for a in range(-45, 46, 5)]).simplify(.03), LWL, LWH, H4))
    YK = kept("yk", lambda: sdf(add([m for n, m in sh.items() if "stub" not in n]), YKL, YKH, H4)); YA = kept("ya2", lambda: swept(YK, YKL, AL, AH, (RA, 1)))
    ball = lambda p, r: mf.Manifold.sphere(r, 32).translate(tuple(map(float, p)))
    # short lobe under the front cheek, right under the front rim of the cap: carries the cap from about 40 to 81 deg
    lobe = mf.Manifold.batch_hull([ball(*p) for p in (((-75.4, 8.7, 357.8), 1.4), ((-77.7, 8.3, 355.4), 1.7), ((-77.8, 9.2, 354.0), 1.6), ((-72, 6.4, 357.4), 1.7), ((-71.5, 5.6, 354.4), 1.8))]) ^ L.box((-94, 1, 341), (-60, 10.6, 366))
    finger = mf.Manifold.batch_hull([ball(p, 1.0) for y in (-18.6, -14.6) for p in ((-76.5, y, 349.5), (-78, y, 353.5), (-83, y, 353.6), (-83, y, 351.0))]) + mf.Manifold.batch_hull([ball(p, 1.0) for y in (-18.6, -14.6) for p in ((-83, y, 353.6), (-83, y, 351.0), (-89, y, 353.4), (-89, y, 351.6))])      # carries the cap from 0 to 24 deg
    lobe = (lobe + finger) ^ solid(vmax(-field(LOWF, LWL) + .36, -field(YA, AL) + .36, Y - 13), AL, AH, .2)
    # opened with a ball: what is thinner than 0.8 mm (finger 0.7 mm) goes, edges get round, no sharp tips
    zone, box_ = mf.Manifold.batch_hull([lobe]), ([-94., -26, 341], [-66., 16, 366]); raw = ((up["a_upper_arm"] ^ L.box(*box_)) + lobe) - arm_cut; q = sdf(raw, *box_, .2)
    def opened(r): c = q < -r; o = (nd.distance_transform_edt(~c) - nd.distance_transform_edt(c)).astype(np.float32) * .2 - r; return solid(field(nd.gaussian_filter(o, .6), box_[0], .2), np.array(box_[0]) + .6, np.array(box_[1]) - .6, .2)
    lobe = (opened(.4) ^ L.box((-94, 1, 341), (-66, 16, 366)) ^ zone) + (opened(.35) ^ L.box((-94, -26, 344), (-66, -10, 366)) ^ finger)
    whole = (up["a_upper_arm"] + lobe) - arm_cut; assert len([c for c in whole.decompose() if c.volume() > .01]) == 1, "lobe or finger stands loose"
    return dict(S=S, arm_cut=arm_cut, yoke_cut=yoke_cut, lobe=lobe, up=up, sh=sh, low=low, LOWF=LOWF, YK=YK, AL=AL, AH=AH)


if __name__ == "__main__":
    B = build(); clips, E = clip_solid(); say("clip", E); lg = lug(); hole = pin(PIN + .02, 1.5)
    ua, ur, yo = B["up"]["a_upper_arm"], B["up"]["a_upper_rear"], B["sh"]["a_yoke"]
    lobe = B["lobe"]; c = sorted((ua + lobe).decompose(), key=lambda q: -q.volume()); say("lobe", round(lobe.volume(), 1), "loose", [round(q.volume(), 2) for q in c[1:]])
    ua2 = (ua + lobe) - B["arm_cut"]; ur2 = ur - B["arm_cut"]; yo2 = (yo + lg) - hole - B["yoke_cut"]
    for n, a, b in (("a_upper_arm", ua, ua2), ("a_upper_rear", ur, ur2), ("a_yoke", yo, yo2)): say(n, round(a.volume(), 1), "->", [round(q.volume(), 2) for q in sorted(b.decompose(), key=lambda q: -q.volume())][:5], "cut away", round((a - b).volume(), 1))
    say("lug in other parts", {n: round((lg ^ m).volume(), 2) for n, m in B["sh"].items() if n != "a_yoke" and (lg ^ m).volume() > 0})
    LL = kept("lowcap2", lambda: swept(B["LOWF"], LWL, CL, CH, (HINGE, K), (RA, -1)))
    KY = kept("keycap", lambda: swept(B["YK"], YKL, CL, CH, (HINGE, K)))
    shell = main_body(solid(vmax(SHELL, -field(LL, CL) + .62, -field(KY, CL) + .30 - vmax(Y + 31, 0) * 4), LO, HI), 1.0); say("shell")
    within = solid(vmax(D + .6, Z * -1 + 380), LO, HI); cap = main_body(shell + (clips ^ within), 1.0)
    say("overlap at rest", {n: round((cap ^ m).volume(), 3) for n, m in dict(yoke=yo2, arm=ua2, rear=ur2, pin=pin()).items()})
    cap = split_at(cap, dark); say("cap", cap.status(), round(cap.volume(), 1), cap.num_tri(), L.bounds(cap).round(2).tolist())
    solids = dict(a_cap=cap, a_cap_pin=pin(), yoke_lug=lg, yoke_cuts=hole + B["yoke_cut"], arm_lobe=lobe, arm_cuts=B["arm_cut"])
    sn = [dict(part="a_cap", hook=f"clip {n} on the hinge pin", bend_mm=E["bend"], strain_percent=E["strain"], overlap_between=[["a_cap", "a_cap_pin"]]) for n in ("rear", "front")]
    doc = dict(finished=False,
        parts=[dict(name="a_cap_pin", body="shoulder", kind="frame", colour="steel", what="steel; plain pin 2 x 13.8, hinge of the shoulder cap, light press fit in the lug of the yoke"),
               dict(name="a_cap", body="shoulder", kind="shell", colour="white", what="resin; one dome, two clips on the hinge pin, carried by the cheeks of the arm; rim and block painted",
                    paint=dict(cap=["white", "shoulder_pad"], lip=["black", "pad_lip"], a_cap_inside=["black", ""]))],
        frame_edits=[dict(part="a_yoke", add=["yoke_lug.stl"], subtract=["yoke_cuts.stl"]), dict(part="a_upper_arm", add=["arm_lobe.stl"], subtract=["arm_cuts.stl"]), dict(part="a_upper_rear", subtract=["arm_cuts.stl"])],
        steps=[dict(step="hinge pin through the lug of the yoke", parts=["a_cap_pin"], way_out_world=[0., -1, 0]),
               dict(step="shoulder cap from above with the arm raised to 81 deg, two clips snap onto the pin", parts=["a_cap"], way_out_world=[0., 0, 1], pose_deg={"shoulder_roll": ROLL}, snap=sn, after=["a_cap_pin", "a_shoulder_cover"])])
    write(HERE, solids, doc); say("areas", paint(HERE / "a_cap.stl", [dark, lambda c: np.minimum(-kit.ev(D, c) - .75, -1.4 - kit.ev(white, c))]))

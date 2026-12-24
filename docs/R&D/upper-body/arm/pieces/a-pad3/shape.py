"""Shoulder cap in two parts: TOP stays on the yoke (body shoulder), SWING hangs on the roll cheek (body upper_arm). Fields on a 0.25 mm grid."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad"))
from tk import *
TMP = TMP.parent / "pad3"; ROLL = 83
LO, HI = [-104, -51, 326], [-39, 31, 411]                    # box of the skin builder: same grid, same outer surface
GL, GH, H = np.array([-94., -41, 344]), np.array([-42., 18, 403]), .25
AX, PX = np.array([-66., 0, 369.5]), np.array([0, -8.3, 374.4])
OLD = pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad"


smin = lambda a, b, k: smax(a * -1, b * -1, k) * -1


def roll(p, a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d = p - AX; return np.stack([d[:, 0] * c + d[:, 2] * s, d[:, 1], -d[:, 0] * s + d[:, 2] * c], 1) + AX
def pitch(p, a): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d = p - PX; return np.stack([d[:, 0], d[:, 1] * c - d[:, 2] * s, d[:, 1] * s + d[:, 2] * c], 1) + PX
def at(F, lo, p, h=H, far=9.): return nd.map_coordinates(F, ((p - np.asarray(lo)) / h).T, order=1, mode="constant", cval=far)


D = SK.dome(SK.bases()["dome"]); G = SK.outline(SK.PAD, 1.3); white = SK.on_dome(G); rim = SK.on_dome(G.buffer(2.7, 24)); blk = vmax(SK.on_dome(SK.outline(SK.BLOCK, .9)), SK.GAP - white)
EDGE = vmax(X + 44.4, vmin(X + 49.4, kit.hypot(Y + 8.3, Z - 374.4) - 33.9))
OUT = vmax(vmin(smax(D, white, .82), smax(D + .7, rim, .53), smax(D - .35, blk, .5)), EDGE)          # white cap, dark lip 0.7 lower, dark block 0.35 higher: one body, painted
WALL = kit.clip((white + 2.6) * .5, 0, 1) * .7 + 1.05         # 1.05 under the white, 1.75 under D (1.05 real) at the lip
_q = [(X - SK.PC[0]) * SK.PF[0, i] + (Y - SK.PC[1]) * SK.PF[1, i] + (Z - SK.PC[2]) * SK.PF[2, i] for i in range(3)]; _h = kit.hypot(_q[1], _q[2]) + 1e-4; _a = kit.atan2d(_h, _q[0]) * (math.pi / 180 * 26) / _h; UV = (_q[1] * _a, _q[2] * _a)      # unrolled dome, mm, as in SK.on_dome
R_, TH = kit.hypot(X - AX[0], Z - AX[2]), kit.atan2d(Z - AX[2], AX[0] - X)

N = np.round((GH - GL) / H).astype(int) + 1
P0 = np.stack(np.meshgrid(*[GL[i] + H * np.arange(N[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
def grid(e, pts=None): return kit.ev(e, P0 if pts is None else pts).astype(np.float32)
def back(v, sel, far=9.): F = np.full(len(P0), far, np.float32); F[sel] = v; return F.reshape(N)


NUB = (L.box((-68.6, -2.4, 382.4), (-63.2, 5, 387)) + L.box((-63.3, 1, 381), (-59.5, 5, 387))) - rod(AX + [0, -10, 0], AX + [0, 10, 0], 14.0, 128)      # end of the front ring of the yoke, up to 0.9 mm: the band passes over it


def near():
    """Grid points that matter: a layer 4 mm deep under the outer surface and 2 mm above it."""
    def f(): d, r = grid(D), grid(rim); return np.where((d < 2) & (d > -6.5) & (r < 2.5))[0]
    return cached("near", f)


def lowest(F, lo, p, angles, h=H, turn=roll, far=9.):
    m = np.full(len(p), far, np.float32)
    for a in angles: m = np.minimum(m, at(F, lo, turn(p, a), h, far))
    return m


def frame_fields(up):
    """CF: smallest distance of a point that swings to shoulder frame and chest. CU: of a point that stays to the frame of the upper arm. up = solid of the upper arm after the edits"""
    s = near(); p = P0[s]
    if not (TMP / "CF.npy").exists():
        LS = np.array([-94., -41, 326]); sh = sdf(add([m - NUB if n == "a_yoke" else m for n, m in frame(body("shoulder")).items() if "stub" not in n] + [L.load(OLD.parent / "a-cover2/a_shoulder_cover.stl", .01)]), LS, [-34, 18, 403], H); np.save(TMP / 'SH.npy', sh); c = lowest(sh, LS, p, np.arange(0, ROLL + .1, 1.))
        ch = np.load(TMP / "chest.npy"); lo = np.array([-72., -56, 322])
        for a in np.arange(0, ROLL + .1, 3.):
            q = roll(p, a); k = q[:, 0] > -52
            if k.any(): c[k] = np.minimum(c[k], lowest(ch, lo, q[k], range(-20, 91, 5), .4, pitch))
        np.save(TMP / "CF.npy", back(c, s))
    if not (TMP / "CU.npy").exists():
        LU = np.array([-104., -41, 322]); u = sdf(up, LU, [-34, 18, 403], H); np.save(TMP / "CU.npy", back(lowest(u, LU, p, -np.arange(0, ROLL + .1, 1.)), s))
    return np.load(TMP / "CF.npy"), np.load(TMP / "CU.npy")


BAND = np.array([(-32, 0), (-30, 2), (-28, 4.5), (-26, 6.5), (-23, 7.8), (-18, 8.4), (-10, 8.4), (-6, 8.6), (-3, 9.4), (-1, 11), (.5, 14), (2, 18), (3.5, 21), (6, 22)], float)      # upper edge of the outer band: angle over y. So high that collar and neck of the arm never pass in the open
FRONT, REAR = np.array([(5, 87), (6, 93), (8, 106), (10, 110), (12, 122), (14, 138)], float), np.array([(-36, 175), (-34.5, 135), (-33, 100), (-32, 91), (-30, 87)], float)
Y1, Y2 = 4.75, -30.3


def lines():
    """< 0: belongs to the swinging part. Arcs round the roll axis (y = Y1, Y2) never change their gap when the arm moves."""
    arc = lambda t, k=1.5: (TH - kit.interp(Y, t[:, 0], t[:, 1], k)) * R_ * (math.pi / 180)
    e = smin(vmin(smax(Y1 - Y, arc(FRONT), 2.0), smax(Y - Y2, vmin(arc(REAR), R_ - 9), 2.0)), arc(BAND, 1.0), 1.0)
    # tongue under the edge of the top part, at the radius of the joint: it sweeps no new room and nothing dark shows in the gap
    f = lambda t, y0: vmax(arc(t) - 4.0, R_ - kit.interp(Y, t[:, 0], joint_radius(t), .5) + .05, y0)
    return vmin(e, f(FRONT, Y1 - Y), f(REAR[2:], Y - Y2))


def shell_a(outer, wall):
    """shell of the swinging part, with its tongue 0.85 thick"""
    t = lambda q, y0: vmin(R_ - kit.interp(Y, q[:, 0], joint_radius(q), .5) + .9, (TH - kit.interp(Y, q[:, 0], q[:, 1], 1.5)) * R_ * (math.pi / 180) + 1, y0)
    return vmax(outer, -vmax(D + wall, t(FRONT, Y - Y1), t(REAR[2:], Y2 - Y)))


def joint_radius(t):
    r = np.arange(6, 40, .02); a = np.radians(t[:, 1]); P = np.stack([AX[0] - np.cos(a)[:, None] * r, np.repeat(t[:, :1], len(r), 1), AX[2] + np.sin(a)[:, None] * r], -1); d = kit.ev(D, P.reshape(-1, 3)).reshape(len(t), -1); return r[np.argmax(d > 0, 1)]


def swing_field(CF, line, smooth=2.4):
    cf = field(nd.gaussian_filter(np.minimum(CF, 3), smooth), GL); sharp = field(nd.gaussian_filter(np.minimum(CF, 3), .8), GL); return vmax(smax(OUT, line, .3), smax(OUT, vmin(.55 - cf, (60 - TH) * .2), .4), .4 - sharp, .32 - field(CF, GL))


def wall_a(line): return WALL - kit.clip((line + 9) / 6, 0, 1) * .25        # 0.8 at the edge that passes over the top part


def top_room(outer_a, CU, wall, posts):
    """distance of a point that stays to everything that swings (with the new cap part)"""
    s = near(); A = grid(shell_a(outer_a, wall), P0).reshape(N); A = np.clip(np.minimum(A, sdf(posts, GL, GH, H)), -3, 9); c = lowest(A, GL, P0[s], -np.arange(0, ROLL + .1, 1.)); return np.minimum(back(c, s), CU)


# ---------------------------------------------------------------- recess of the top part, as radius over (angle, y) round the roll axis
TT, YY = np.arange(-30., 125.1, .5), np.arange(-36., 14.1, .25)
def polar_points(r): a = np.radians(TT)[:, None, None]; return np.stack(np.broadcast_arrays(AX[0] - np.cos(a) * r, YY[None, :, None], AX[2] + np.sin(a) * r), -1).reshape(-1, 3)


def recess(S, wall=.8, gap=.36, t=.95):
    """floor: radius that every point of the band clears while it passes, smooth. lip: angle from which the skin lies outside the way of the band. end: last angle the band reaches"""
    r = np.arange(6, 44, .1); sh = (len(TT), len(YY), len(r)); o = kit.ev(OUT, polar_points(r)).reshape(sh) < 0; R = np.where(o.any(-1), r[len(r) - 1 - np.argmax(o[..., ::-1], -1)], np.nan)
    edge = np.interp(YY, BAND[:, 0], BAND[:, 1]); out = (YY < Y2 + .01) | (YY > Y1 - .01); rin, rmax = np.full(R.shape, 99.), np.zeros(R.shape); q = np.where(TT[:, None] <= edge + .8, R, np.nan)
    for i, a in enumerate(TT):
        w = q[max(0, np.searchsorted(TT, a - ROLL)):i + 1]; rin[i] = np.nan_to_num(np.nanmin(np.where(np.isnan(w), 99, w), 0), nan=99.); rmax[i] = np.nanmax(np.where(np.isnan(w), 0, w), 0)
    sl = np.sqrt(1 + np.gradient(nd.gaussian_filter(np.nan_to_num(R, nan=8.), 2), .25, axis=1) ** 2); fl = np.where(rin < 90, rin - (wall + gap) * np.minimum(sl, 1.5), 99.)
    # collar and neck, only where they pass below the band
    s = at(S, GL, polar_points(r)).reshape(sh) < gap; low = np.nan_to_num(R, nan=0.)[..., None]; u = s & (r > low - 4.6) & (r < fl[..., None]) & (YY[None, :, None] < .6); ru = np.where(u.any(-1), r[np.argmax(u, -1)], 99.); vis = TT[:, None] > edge - 1.5; dip = np.where(vis & (ru < fl), fl - ru, 0.); dip[(fl > 90) | (np.abs(YY + 13) > 13)[None, :]] = 0
    fl = fl - nd.gaussian_filter(nd.maximum_filter(dip, (29, 23)), (14, 11))      # collar: one shallow dish instead of a dent
    last = [int(np.searchsorted(TT, v)) for v in edge + ROLL - .5]
    for j, k in enumerate(last): fl[k:, j] = fl[k - 1, j]
    fl = np.where(fl > 90, np.nan_to_num(R, nan=8.) + 1, fl); c = [int(np.argmin(abs(YY - v))) for v in (Y2 + .4, Y1 - .4)]; fl[:, :c[0]] = fl[:, c[0]:c[0] + 1] - (YY[c[0]] - YY[:c[0]]) * .9; fl[:, c[1] + 1:] = fl[:, c[1]:c[1] + 1] - (YY[c[1] + 1:] - YY[c[1]]) * .9
    fs = nd.gaussian_filter(nd.minimum_filter(fl, (5, 3)), (4, 3)); fs = np.minimum(fs, fl + .05)
    free = R - 1.05 * sl >= rmax + gap * sl; lip = np.array([TT[len(TT) - 1 - np.argmax(~free[::-1, j])] + .5 if not free[:, j].all() else -30 for j in range(len(YY))]); k = (YY > Y2 + .5) & (YY < Y1 - .5); p = np.polyfit(YY[k], lip[k], 4); lip = np.polyval(p, np.clip(YY, Y2, Y1)); lip += max(0, (np.array([TT[len(TT) - 1 - np.argmax(~free[::-1, j])] for j in range(len(YY))]) - lip)[k].max() * .7)
    skin = np.nan_to_num(R, nan=8.); both = nd.gaussian_filter(np.minimum(fs, skin), 1.5); inner = np.minimum(both, skin) - t * np.minimum(sl, 1.45); return R, fs, inner, lip, edge + ROLL + .4


tab = lambda F: kit.lookup2(TH, Y, kit.Tab(np.array([TT[0], YY[0]]), (.5, .25), F.astype(np.float32)))

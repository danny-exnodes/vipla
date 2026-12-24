"""Shoulder cap in two parts: TOP stays on the yoke (body shoulder), SWING hangs on the roll cheek (body upper_arm). Fields on a 0.25 mm grid."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad"))
from tk import *
TMP = TMP.parent / "pad2"; ROLL = 83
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
        LS = np.array([-94., -41, 326]); sh = sdf(add([m for n, m in frame(body("shoulder")).items() if "stub" not in n] + [L.load(OLD.parent / "a-cover2/a_shoulder_cover.stl", .01)]), LS, [-34, 18, 403], H); c = lowest(sh, LS, p, np.arange(0, ROLL + .1, 1.))
        ch = np.load(TMP / "chest.npy"); lo = np.array([-72., -56, 322])
        for a in np.arange(0, ROLL + .1, 3.):
            q = roll(p, a); k = q[:, 0] > -52
            if k.any(): c[k] = np.minimum(c[k], lowest(ch, lo, q[k], range(-20, 91, 5), .4, pitch))
        np.save(TMP / "CF.npy", back(c, s))
    if not (TMP / "CU.npy").exists():
        LU = np.array([-104., -41, 322]); u = sdf(up, LU, [-34, 18, 403], H); np.save(TMP / "CU.npy", back(lowest(u, LU, p, -np.arange(0, ROLL + .1, 1.)), s))
    return np.load(TMP / "CF.npy"), np.load(TMP / "CU.npy")


BAND = np.array([(-31, -20), (-28, -18), (-25, -14), (-22, -9), (-19, -5), (-15, -3), (-8, -3), (-2, -3), (3, -4), (6, -4)], float)      # upper edge of the outer band: angle over y
FRONT, REAR = np.array([(5, 87), (6, 93), (8, 106), (10, 110), (12, 122), (14, 138)], float), np.array([(-36, 175), (-34.5, 135), (-33, 100), (-32, 91), (-30, 87)], float)
Y1, Y2 = 4.75, -30.15


def lines():
    """< 0: belongs to the swinging part. Arcs round the roll axis (y = Y1, Y2) never change their gap when the arm moves."""
    arc = lambda t, k=1.5: (TH - kit.interp(Y, t[:, 0], t[:, 1], k)) * R_ * (math.pi / 180)
    e = smin(vmin(smax(Y1 - Y, arc(FRONT), 2.0), smax(Y - Y2, vmin(arc(REAR), R_ - 9), 2.0)), arc(BAND), 1.5)
    # tongue under the edge of the top part, at the radius of the joint: it sweeps no new room and nothing dark shows in the gap
    f = lambda t, y0: vmax(arc(t) - 4.0, R_ - kit.interp(Y, t[:, 0], joint_radius(t), .5) + .05, y0)
    return vmin(e, f(FRONT, Y1 - Y), f(REAR[2:], Y - Y2))


def shell_a(outer, wall):
    """shell of the swinging part, with its tongue 0.85 thick"""
    t = lambda q, y0: vmin(R_ - kit.interp(Y, q[:, 0], joint_radius(q), .5) + .9, (TH - kit.interp(Y, q[:, 0], q[:, 1], 1.5)) * R_ * (math.pi / 180) + 1, y0)
    return vmax(outer, -vmax(D + wall, t(FRONT, Y - Y1), t(REAR[2:], Y2 - Y)))


def joint_radius(t):
    r = np.arange(6, 40, .02); a = np.radians(t[:, 1]); P = np.stack([AX[0] - np.cos(a)[:, None] * r, np.repeat(t[:, :1], len(r), 1), AX[2] + np.sin(a)[:, None] * r], -1); d = kit.ev(D, P.reshape(-1, 3)).reshape(len(t), -1); return r[np.argmax(d > 0, 1)]


def swing_field(CF, line, smooth=.8):
    cf = field(nd.gaussian_filter(np.minimum(CF, 3), smooth), GL); return vmax(smax(OUT, line, .3), .42 - cf, .33 - field(CF, GL))


def wall_a(line): return WALL - kit.clip((line + 9) / 6, 0, 1) * .25        # 0.8 at the edge that passes over the top part


def top_room(outer_a, CU, wall, posts):
    """distance of a point that stays to everything that swings (with the new cap part)"""
    s = near(); A = grid(shell_a(outer_a, wall), P0).reshape(N); A = np.clip(np.minimum(A, sdf(posts, GL, GH, H)), -3, 9); c = lowest(A, GL, P0[s], -np.arange(0, ROLL + .1, 1.)); return np.minimum(back(c, s), CU)

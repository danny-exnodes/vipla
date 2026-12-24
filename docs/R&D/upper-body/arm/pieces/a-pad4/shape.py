"""One-piece shoulder cap: outer shape as expressions, hinge numbers. World mm, left side, straight pose."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad"))
from tk import *
TMP = UB.parents[2] / "env/cache/upper-body/fix2/capA/tmp"; TMP.mkdir(parents=True, exist_ok=True)
LO, HI = [-104, -51, 326], [-39, 31, 411]                    # box of the skin builder: same grid, same outer surface
HINGE, AY, K, ROLL = np.array([-52., -13.5, 394.5]), [0, 1, 0], .66, 81.      # hinge pin of the cap: parallel to the roll axis; cap turns K degrees per degree of shoulder_roll
RA = np.array([-66., 0, 369.5])                              # roll axis
KNOB, KR = np.array([-81., 0, 369.5]), 1.2                   # nose of the upper arm that runs in the guide of the cap, straight pose


def turn(p, c, a):
    c = np.asarray(c, float); s, k = math.sin(math.radians(a)), math.cos(math.radians(a)); d = np.asarray(p, float) - c
    return np.stack([d[..., 0] * k + d[..., 2] * s, d[..., 1], -d[..., 0] * s + d[..., 2] * k], -1) + c


D = SK.dome(SK.bases()["dome"])
_n = [i for i, q in enumerate(SK.PAD) if len(q) > 2 and q[1] < -20 and -12 < q[0] < 7]                                       # the four corners of the notch
PAD2 = [q for i, q in enumerate(SK.PAD) if i not in _n]; PAD2[min(_n):min(_n)] = [(5.5, -32.6), (-2.5, -31.3), (-10.5, -28.4)]      # the same outline closed over the notch: one even line under the block
G, G2 = SK.outline(SK.PAD, 1.3), SK.outline(PAD2, 1.0)
white, rim = SK.on_dome(G), SK.on_dome(G2)                   # < 0 inside the white face; < 0 inside the closed outline. mm on the unrolled dome
_q = [(X - SK.PC[0]) * SK.PF[0, i] + (Y - SK.PC[1]) * SK.PF[1, i] + (Z - SK.PC[2]) * SK.PF[2, i] for i in range(3)]; _h = kit.hypot(_q[1], _q[2]) + 1e-4; _a = kit.atan2d(_h, _q[0]) * (math.pi / 180 * 26) / _h
U, V = _q[1] * _a, _q[2] * _a                                # unrolled dome: front, up
EDGE = vmax(X + 44.4, vmin(X + 49.4, kit.hypot(Y + 8.3, Z - 374.4) - 33.9))      # border to the chest
P_ = lambda e, t: kit.interp(e, np.array([q[0] for q in t], float), np.array([q[1] for q in t], float), .15)
LIP = [(-9, -1.2), (.3, -1.2), (.75, -.75), (1.2, -.42), (1.9, -.42), (2.35, -.85), (2.65, -1.35), (9, -1.35)]               # lip across its width: groove, round bead, step
low = kit.clip((V * -1 - 9) / 11, 0, 1); WIDE = kit.clip((V - 20) / 10, 0, 1) * -.8 - low * .7 + 3.5
flare = low * .4 * vmax(rim - .3, 0)                         # the lower rim turns down, so that it is seen from the side as an even dark line
LIPS = D - P_(rim, LIP) - flare
OUTER = vmax(vmin(smax(D, white, .82), smax(vmax(LIPS, white * -1 - 1.3), rim - WIDE, .45), smax(D + .1, vmax(rim - .25, white * -1 + .5), .5)), EDGE)
WALL = P_(white, [(-9, .95), (-3.2, .95), (-1.2, 2.05), (9, 2.05)]) + P_(rim, [(-9, 0), (2.2, 0), (2.8, .15), (9, .15)]) - flare
SHELL = vmax(OUTER, -(D + WALL))

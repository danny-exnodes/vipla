"""t-front-breast: two breast plates (shells) on three pegs each, label on the shoulder.   "$VIPLA_PY" build.py   (after ../t-front-lower/build.py)"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "t-front-lower"))
from shell import *
HERE = pathlib.Path(__file__).resolve().parent; LOW = HERE.parent / "t-front-lower"
f, face, breast, bust, edge, down, RS, RC, RT, stern, csk = (E[k] for k in ("fronty", "face", "breast", "bust", "edge_b", "down", "Rstern", "Rcollar", "Rslot", "stern", "skin")); PINS = S.half(E["PINS"])
T, LO, HI = 1.1, [-47, -4, 336], [2, 54, 404]
WAY = lib.unit((-.342, .94, 0)); IN = -WAY                                     # way out and way in
ANCHOR = dict(top=((-7.9, 36.0, 363.6), 3.4), side=((-26.0, 32.4, 353.0), 3.0), shoulder=((-23.0, 3.6, 375.6), 4.2))      # point on the axis, depth of the contact plane below the outer surface along the way
LABEL_IN = -lib.unit((-.352, .755, .553)); LABEL = [(-30.4, 387.8), (-28.6, 383.2)]


def foot(p, e, d, deep, far=45):
    """Point on the axis p + t d (d = way out), 'deep' below the surface e = 0."""
    t = np.arange(far, 0, -.02); q = np.asarray(p, float) + np.outer(t, d); i = int(np.argmax(kit.ev(e, q) <= 0)); return q[i] - np.asarray(d) * deep


FEET = {k: foot(p, breast, WAY, deep) for k, (p, deep) in ANCHOR.items()}
SIDE = dict(top=(0, 0, 1), side=(0, 0, 1), shoulder=(0, 0, 1))



def plates():
    s = skin("t_breast")
    cav = solid(vmax(breast + T, vmin(vmax(bust + 1.0, 1.35 - RC, 1.35 - RS), vmax(RC - 3.2, edge - 2, down + 3), vmax(RS - 3.0, edge - 2, down + 2)), 1.35 - PINS, -(RT - 1.3), -(breast + 12)), LO, HI, .25)
    deep = solid(vmax(breast + 2.6, RS - 4, down + 2, -(breast + 12)), LO, HI, .25)      # no turned edge beside the breastbone
    m = s - cav - deep; print("shell", round(m.volume()))
    inside = [edge + .5, S.BORDER + .5, S.HEAD + 1.2]
    a = vmax(csk + 1.05, -(csk + 1.9), RC - 2.8, -(RC + 2.4), S.BORDER + .5, S.HEAD + 1.2, S.Rbreast - 3.0, .9 - S.Rhole, 1 - E["neck"]); b = vmax(csk + .5, -(csk + 1.9), RC - 2.8, .6 - RC, *inside)
    led = solid(vmin(a, b), LO, HI, .2)                                        # under the collar
    wall = solid(vmax(breast + .5, bust + .3), LO, HI, .3); pegs = []; lp = []
    boss = [cyl(q, WAY, 2.0, 0, 7) ^ wall for q in FEET.values()]
    m = add([m, led, *boss])
    p_in = solid(face + 1.62, [-40, 0, 372], [-18, 36, 398], .2)
    for x, z in LABEL:
        q = foot((x, 0, z), face + 1.35, (0, 1, 0), 0); a_, h, e = split_peg(q, LABEL_IN, (0, 0, 1), 2.0, 3.2); lp.append((q, a_, h, e)); m = (m + (cyl(q, LABEL_IN, 1.8, 0, 3.4) ^ p_in)) - h - cyl(q, LABEL_IN, 1.03, -1.5, .01)
    # nothing of the plate may touch the lower half, the lip or the frame on the way in: cut away what does (hidden inner side only)
    host = lib.load(LOW / "t_lower.stl") ^ box((-50, 0, 338), (0, 50, 362)); g = grown(host.simplify(.02), .12)
    m = m - add([g.translate([float(v) for v in IN * t]) for t in (*np.arange(0, 2, .25), *np.arange(2, 8, .5))])
    g = grown(add([skin('t_sternum_sleeve'), skin('t_sternum_pin')]).simplify(.02), .12); m = m - add([g.translate([float(v) for v in N * t]) for t in np.arange(0, 7, .25)])      # way of the gold pin
    for k, q in FEET.items(): a_, h, e = split_peg(q, IN, SIDE[k]); m = m + a_; pegs.append(dict(e, part="t_breast", hook=k))
    n = solid(vmax(csk + 1.0, -(csk + 3), RC - 1.2, -(RC + 3)), LO, HI, .25) ^ box((-32.2, 0, 385), (-30.2, 9.3, 400))        # pry notch, 2 mm wide, in the ledge under the collar
    return main_body(m - n, "t_breast"), pegs, lp


def label(lp):
    m = skin("t_shoulder_label"); pegs = []
    for q, a, h, e in lp: m = m + (cyl(q, LABEL_IN, 1.0, -.6, 0)) + a; pegs.append(dict(e, part="t_shoulder_label", hook="label"))
    m = m - (solid(vmax(face + .95, -(face + 2), -(RT + .9)), [-40, 0, 372], [-18, 36, 398], .2) ^ box((-28.6, 10, 378), (-26.6, 30, 382)))      # pry notch, 2 mm wide, in the inner half of the lower edge
    return main_body(m, "t_shoulder_label"), pegs


def frame_edits():
    """Posts from the breastbone plate, its side and the upright of the frame to the contact planes; holes."""
    F = FEET; post = lambda k, r=2.0: cyl(F[k], IN, r, .02, float(np.linalg.norm(F[k] - ANCHOR[k][0])), 40)
    side = ANCHOR["side"][0]; bar = Man.batch_hull([box((-10.4, 32.4 - 1.6, 351.2), (-9.6, 32.4 + 1.8, 354.8)), box((side[0] - .5, side[1] - 1.6, 351.2), (side[0] + 1.5, side[1] + 1.8, 354.8))])
    tail = cyl(F["side"], IN, 2.0, 2.5, 5.2, 40)      # floor behind the hole
    a = add([post("top"), post("side"), tail, bar, post("shoulder")]); H = [split_peg(q, IN, SIDE[k])[1] for k, q in F.items()]
    a, H = [a, lib.mirror(a)], [*H, *[lib.mirror(h) for h in H]]; return add(a) - belly_room(), add(H)


if __name__ == "__main__":
    print({k: np.round(v, 2).tolist() for k, v in FEET.items()})
    b, p1, lp = plates(); l, p2 = label(lp); fa, fh = frame_edits(); save(HERE, t_breast=b, t_shoulder_label=l, frame_add=fa, frame_cut=fh)
    q = measure(p1 + p2, HERE); print({k: round(v.volume()) for k, v in dict(breast=b, label=l, fadd=fa).items()})
    P = lambda n, c, w, r: {"name": n, "body": "chest", "kind": "shell", "colour": c, "what": w, "ref": r, "copies": 2}
    write_piece(HERE, {"parts": [P("t_breast", "white", "resin; shell 1.1 mm, three split pegs into t_chest_core, ledge under t_collar", "chest_upper"), P("t_shoulder_label", "gunmetal", "resin, metallic paint; two split pegs into t_breast", "chest_badge")],
                       "frame_edits": [{"part": "t_chest_core", "add": ["frame_add.stl"], "subtract": ["frame_cut.stl"]}],
                       "steps": [{"step": "breast plates from the front, 20 degrees from outside, three split pegs each", "parts": ["t_breast"], "way_out_world": [float(v) for v in WAY], "after": ["t_lower"], "snap": [snap(q, "t_breast", "t_chest_core")]},
                                 {"step": "label into the pocket on the shoulder, two split pegs", "parts": ["t_shoulder_label"], "way_out_world": [float(-v) for v in LABEL_IN], "snap": [snap(q, "t_shoulder_label", "t_breast")]}]})

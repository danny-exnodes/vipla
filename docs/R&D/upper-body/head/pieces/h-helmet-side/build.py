"""Carbon side panels, left and right: shells over split pegs in bosses of the skull bars.   "$VIPLA_PY" build.py"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-helmet-cap"))
from hh import *
T, EDGE = 1.15, 0.95
FACE = 16.4                                                      # |x| of the faces of the bosses
PEGS = [(16.0, 453.2), (3.4, 451.0)]; STUB = (22.0, 448.0)       # (y, z)
BAND_PEG = (-7.4, 446.15)                                      # post of the gold band passes here
EAR_HOLES = [(14.4, 442.4), (13.6, 432.4)]                        # two holes d 2.0 for split pegs of the ear disc, in the ring behind it
KEEP = keep()
rr = hypot(Y - S.EAR[0], Z - S.EAR[1]); up = clip((Z - 428) / 6, 0, 1); up = up * up * (3 - 2 * up)
top = lambda r0: -0.6 - 1.1 * (1 - clip((rr - r0) / 0.5, 0, 1)) * up     # outer face without the collar
r0 = hypot(Y, Z - 436.0)                                         # distance from the pitch axis


SHARP = {-1: [(-16.7, -10.2, 449.2), (-18, -6.1, 445.3), (-19.8, 8.4, 427.9)], 1: [(16.7, -10.2, 449.2), (18, -6.1, 445.3), (19.8, 8.4, 427.9)]}


def ledges():
    """Under band and rear panel (both go on later). Follows their lower face."""
    band, rear = S.BAND, S.REARSIDE
    b = vmin(vmax(band - 1.6, -band + 0.35, G + 0.8, -(G + 2.1)), vmax(band - 0.8, -band - 2.2, G + 1.25, -(G + 2.1)))
    r = vmin(vmax(rear - 1.6, -rear + 0.35, G + 1.4, -(G + 2.7)), vmax(rear - 0.8, -rear - 2.2, G + 1.85, -(G + 2.7)))
    b = vmax(b, -(rear - 0.3), Y + 0.3); r = vmax(r, S.PANEL + 0.4, Z - 434.5, -6 - Y)
    return vmax(vmin(b, r), 8 - S.AX)


def side(k):
    """k = -1 left, 1 right."""
    n = "h_side_panel_" + "lr"[k > 0]; ref = skin(n); box = ([-26, -24, 410], [-6, 38, 462]) if k < 0 else ([6, -24, 410], [26, 38, 462]); out = (k, 0, 0)
    near = clip((3.3 - vmin(S.HELMET, S.JAW)) / 0.8, 0, 1); t = T - (T - EDGE) * near
    cut = field(G - top(16.4) + t, *box); wall = 20.8                                     # keepout-neck.stl ends there
    thin = field(vmax(r0 - 11.0, -(K.at(G - top(15.6), (k * wall, Y, Z)) + 0.65), 6 - S.AX), *box)        # where less than 0.65 mm would be left outside the neck fork
    led = field(ledges(), *box, 0.2, 0.3) - rod([k * 18, *BAND_PEG], out, 1.65, -5, 5)
    pegs = Pegs(n); at = lambda q: np.array([k * FACE, *q])
    for q in PEGS: pegs.split(at(q), (-k, 0, 0), (0, 1, 0))
    pegs.plain(at(STUB), (-k, 0, 0), 2.0, 3.0)
    inside = field(G - top(15.6) + 0.5, *box)
    posts = add(*(rod(at(q), out, 1.7, 0, 9) for q in (*PEGS, STUB))) ^ inside
    ear = [np.array([k * 20.1, *q]) for q in EAR_HOLES]; pads = add(*(rod(p, (-k, 0, 0), 1.75, 0.3, 3.8) for p in ear))
    holes = add(*(W.split_peg(axes(p, (-k, 0, 0), (0, 0, 1)), 2.0, 4.0, .12).socket_cut for p in ear))
    g = add(ref - cut, led, posts, pads, *pegs.plug) - holes - add(*(KEEP.translate(d) for d in ((.03, 0, 0), (-.03, 0, 0), (0, .03, 0), (0, -.03, 0)))) - thin - J.box((-30, 30.5, 410), (30, 40, 430)) - field(vmax(r0 - 11.3, Y + 1.0, 440 - Z, 16.4 - S.AX), *box)      # last: thin rest between cheek and gold band
    boss = add(*(rod(at(q), (-k, 0, 0), 2.0, 0, 5.2) for q in (*PEGS, STUB)), mf.Manifold.batch_hull([rod([k * 14.0, *q], (-k, 0, 0), r, 0, 2.8) for q, r in ((PEGS[1], 1.95), ((3.0, 455.0), 1.7))]))      # last: web from the rear boss up to the side bar of the skull
    return n, ref, g, pegs, boss, add(*pegs.hole, *(rod(at(q), out, 2.0, 0, 6) for q in (*PEGS, STUB)))


if __name__ == "__main__":
    boss, cut, P, ST, new = [], [], [], [], {}
    for k in (-1, 1):
        n, ref, g, pegs, b, c = side(k); [print('   piece', round(q.volume(), 2), np.round(q.bounding_box(), 1).tolist()) for q in g.decompose()]; g = largest(trim(largest(g), SHARP[k])); area_budget(n, g, ref); save(HERE, n, g); boss.append(b); cut.append(c); new[n] = (g, pegs)
    boss, cut = add(*boss), add(*cut); save(HERE, "boss_skull", boss); save(HERE, "cut_skull", cut)
    old = frame("h_skull") + load(PIECES / "h-helmet-cap/boss_skull.stl"); sk = (old + boss) - load(PIECES / "h-helmet-cap/cut_skull.stl") - cut
    print("   skull bodies", [round(q.volume(), 1) for q in sk.decompose()]); cap = load(PIECES / "h-helmet-cap/h_helmet.stl")
    print("   helmet way over the bosses:"); way_test("h_helmet", cap, dict(boss=boss), unit([0, np.cos(np.radians(54)), np.sin(np.radians(54))]))
    O = {n: frame(n) for n in ("h_neck_post", "h_neck_cheek", "h_neck_pitch_servo", "h_pitch_key")} | dict(h_helmet=cap, skull=sk) | {f.stem: load(f) for f in PIECES.glob("h-face-*/h_*.stl") if f.stem in ("h_visor", "h_jaw", "h_jaw_lip")}
    for n, (g, pegs) in new.items():
        k = -1 if n.endswith("l") else 1; bent = g - add(*[rod(q["p"], (-k, 0, 0), 1.4, .02, 6) for q in pegs.q]) + add(*pegs.bent); way_test(n, bent, O, (k, 0, 0)); print("   gap to post and cheek", [round(g.min_gap(O[q], 3), 3) for q in ("h_neck_post", "h_neck_cheek")]); snap = pegs.snap(HERE)
        P.append(dict(name=n, body="head", kind="shell", colour="carbon", what="resin; two split pegs and a stub in bosses of h_skull", ref="side_panel"))
        ST.append(dict(step=f"side panel {'left' if k < 0 else 'right'}", parts=[n], way_out_world=[k, 0, 0], snap=snap, after=["h_helmet"]))
    piece(HERE, True, P, [dict(part="h_skull", add=["boss_skull.stl"], subtract=["cut_skull.stl"])], ST)

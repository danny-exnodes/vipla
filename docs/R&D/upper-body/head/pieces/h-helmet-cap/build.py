"""White helmet in one piece: cap that goes on along -D after the frame, the visor and the jaw.   "$VIPLA_PY" build.py"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from hh import *
A = 54.0                                                         # way out: degrees above the front
D = np.array([0, np.cos(np.radians(A)), np.sin(np.radians(A))]); IN = -D
T, EDGE = 1.1, 0.95                                              # wall; edge over the ledges of visor and jaw
P1, P2 = np.array([0, 31.0, 455.8]), np.array([0, 8.9, 463.1])   # split pegs in the arch, under the crown strip
SIDE = [np.array([k * 13.6, 26.8, 451.6]) for k in (-1, 1)]       # plain stubs in the ends of the cross tube

POSTS = [(16.0, 453.2), (22.0, 448.0)]                             # (y, z), as in h-helmet-side/build.py
UP = unit([0, 0.3102, 0.9507]); C1, C2 = np.array([0, 21.0, 462.77]), np.array([0, 2.1, 463.0])      # crown strip: way out, its two holes in the arch
PRY = block([0, -4.0, 464.35], [0, -0.35, 0.94], (1, 0, 0), (-1, -0.95, -0.45), (1, 1.0, 0.3))      # pocket under the rear edge of the strip, for a blade


def panel_top():
    """Height of the outer face of the side panel over the guide, as in skins/head/build.py; the step 1 mm further out, because the wall of the panel there needs it."""
    rr = hypot(Y - S.EAR[0], Z - S.EAR[1]); step = clip((rr - 16.6) / 0.5, 0, 1); up = clip((Z - 428) / 6, 0, 1); up = up * up * (3 - 2 * up)
    return -0.6 - 1.1 * (1 - step) * up


def ledges():
    """Border of full depth and ledge under side panels (follows their lower face) and rear panel."""
    top = panel_top(); dh = S.HELMET; low = -(G - top) - 1.9; high = 1.05 + (G - top)         # both negative inside: depth 1.05 .. 1.9 below the panel face
    area = vmax(S.PANEL + 0.4, 2.0 - S.GLASS, S.S_AX)                                      # beside the glass the visor has its own ledge
    near = dh - 0.45 * vmin(S.JAW, -S.PANEL)                                                 # half of a narrow strip only
    side = vmin(vmax(dh + 0.1, -dh - 1.9, G + 0.8, low), vmax(dh - 2.5, -dh - 1.0, near, high, low))
    side = vmax(side, area, -vmax(S.disc(S.HOLE, 0.95), -(G + 1.1)), -(S.REARSIDE - 0.35))
    dr = S.REAR; rear = vmin(vmax(-dr + 0.45, dr - 2.2, G + 0.8, -(G + 2.7)), vmax(-dr - 2.5, dr - 1.2, G + 1.85, -(G + 2.7)))
    rear = vmax(rear, S.HELMET - 3.5, Y + 2.6, S.AX - 10.9, -vmax(S.AX - 1.0, dr + 0.6))                # last: notch 2 mm wide to pry the cap off
    pad = vmax(S.disc(S.HOLE, 1.9), G + 1.1, -(G + 2.0), 8 - S.AX)                          # floor of the small round hole in the lobe
    return vmin(side, rear, pad)


S.S_AX = 8 - S.AX
def build():
    g = skin("h_helmet"); ref = g
    crown = clip((2.3 - S.CROWN) / 0.9, 0, 1) * clip((Z - 449) / 2, 0, 1); inner = clip((-S.HELMET - 3.4) / 1.0, 0, 1); front = clip((Y - 27.5) / 1.0, 0, 1) * clip((428 - Z) / 2, 0, 1)
    t = T - (T - EDGE) * front * (1 - inner) + 1.05 * crown
    box = [-24, -22, 412], [24, 46, 470]; cut = add(field(G + t, *box), field(vmax(K.at(G, (X, Y + 1.3, Z)), Z - 422, 34 - Y, S.AX - 12), *box),
              field(vmax(K.at(G, (X, Y - 0.25, Z)) + EDGE, -S.HELMET - 0.6, 35 - Y, S.AX - 9), *box))         # no knife edge under the chin
    led = field(ledges(), [-24, -22, 424], [24, 34, 462], 0.2, 0.3)
    led = led - add(*(rod([0, *q], (1, 0, 0), 2.0, k * 21.0 - 4.5, k * 21.0 + 4.5) for q in POSTS for k in (-1, 1)))                # the posts of the side panels fill these
    pegs = Pegs("h_helmet")
    for p in (P1, P2): pegs.split(p, IN, (1, 0, 0), 2.6, 5.0)
    for p in SIDE: pegs.plain(p, IN, 2.4, 2.6)
    deep = field(G + vmax(0.5, 1.5 - 10 * clip(S.CROWN - 1.0, 0, 1)), [-24, -22, 412], [24, 46, 470])
    posts = add(*(rod(p, IN, 1.9, -9, 0) for p in (P1, P2)), *(rod(p, IN, 1.9, -9, 0) for p in SIDE)) ^ deep                # the posts end inside the wall
    g = add(g - cut, led, posts, *pegs.plug) - add(*(rod(p, UP, 1.95, -.5, 6) for p in (C1, C2)), PRY)
    free = field(G + t + 0.35, [-24, -22, 412], [24, 46, 470])
    boss = add(*(rod(p, IN, 2.5, .05, 6.3) for p in (P1, P2)), *(rod(p, IN, 2.0, .05, 3.6) for p in SIDE)) ^ free
    hole = add(*pegs.hole, *(block(p, IN, (1, 0, 0), (-3, -2, -8), (3, 2, .05)) for p in (P1, P2)), *(rod(p, IN, 2.5, -8, .05) for p in SIDE))
    return ref, g, pegs, boss, hole


if __name__ == "__main__":
    ref, g, pegs, boss, hole = build(); g = largest(trim(largest(g), [(-3.4, 38.6, 419.1), (3.4, 38.6, 419.1), (-15.5, -7.1, 456.4), (15.4, -5.4, 458.1), *((k * x, y, z) for k in (-1, 1) for x, y, z in ((9.7, -11.2, 455.4), (8.2, -8.4, 458.7), (6, -8.5, 459.2), (15.6, -2.5, 457.8)))])); area_budget("h_helmet", g, ref); save(HERE, "h_helmet", g); save(HERE, "boss_skull", boss); save(HERE, "cut_skull", hole)
    sk = frame("h_skull"); new = (sk + boss) - hole; b = new.decompose(); print("   skull:", round(sk.volume()), "->", round(new.volume()), "mm3, bodies", [round(q.volume(), 2) for q in b])
    for p in (P1, P2, *SIDE): r = rod(p, IN, .05, 0, .6); print("   face at", np.round(p, 1), "inside skull:", round((r ^ sk).volume() / r.volume(), 2))
    bent = g - add(*[rod(q["p"], IN, 1.6, .02, 6) for q in pegs.q]) + add(*pegs.bent)
    O = {n: frame(n) for n in ("h_neck_pitch_servo", "h_pitch_key", "h_neck_post", "h_neck_cheek", "h_pitch_flange")} | {n: skin(n) for n in ("h_jaw", "h_side_panel_l", "h_side_panel_r", "h_rear_panel")} | {"h_visor": load(PIECES / "h-face-visor/h_visor.stl"), "skull": new}
    way_test("bent", bent, {n: o for n, o in O.items() if "panel" not in n}, D)
    snap = pegs.snap(HERE)
    piece(HERE, True, [dict(name="h_helmet", body="head", kind="shell", colour="white", what="resin; two split pegs into the arch of h_skull, two stubs into its cross tube", ref="helmet")],
          [dict(part="h_skull", add=["boss_skull.stl"], subtract=["cut_skull.stl"])],
          [dict(step="helmet in one piece, from the front and above", parts=["h_helmet"], way_out_world=np.round(D, 5).tolist(), snap=snap, after=["h_visor"])])

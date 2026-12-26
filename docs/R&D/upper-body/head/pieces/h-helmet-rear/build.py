"""Rear carbon panel with its dark vent, and the two gold bands.   "$VIPLA_PY" build.py"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-helmet-cap"))
from hh import *
KEEP = keep(); BOX = [-20, -24, 420], [20, 2, 460]
r0 = hypot(Y, Z - 436.0); AX = S.AX
UPPER, LOW = [np.array([k * 7.0, -12.6, 450.0]) for k in (-1, 1)], np.array([0, -15.1, 440.6])      # holes that are in the skull
CLICK = np.array([0, -15.1, 443.6])                                 # post with two beads, holds the vent in the panel
BAND_PEG, BAND_STUB, FACE, FACE2 = (-7.4, 446.15), (-9.3, 444.1), 16.9, 15.3    # (y, z); |x| of the two bosses
SLOT = S.front([(0, 452.4, "c"), (6.3, 452.4, "c"), (5.1, 448.4, "c"), (0, 448.4, "c")]); SLOT2 = S.front([(0, 437.0, "c"), (4.0, 437.0, "c"), (4.0, 434.0, "c"), (0, 434.0, "c")]); SLOTS = vmin(SLOT, SLOT2)
RIM = S.front([(0, 438.2, "c"), (5.0, 438.2, "c"), (5.0, 433.0, "c"), (0, 433.0, "c")])


def panel():
    ref = skin("h_rear_panel")
    edge = clip((S.REARSIDE + 3.6) / 0.6, 0, 1); hollow = clip((-S.FRAME - 1.2) / 0.5, 0, 1) * clip((RIM - 1.0) / 0.5, 0, 1); rim = clip((1.7 - SLOTS) / 0.4, 0, 1)
    depth = 1.95 - 0.2 * edge * clip((Z - 446) / 1, 0, 1) - 1.0 * hollow * (1 - rim) * clip((12.5 - AX) / 0.5, 0, 1) + 0.38 * rim
    cut = field(G + depth, *BOX)
    side = field(vmax(vmin(S.BAND, vmax(446.5 - Z, Z - 449.6, 15.3 - AX, G + 1.75)), 11 - AX, -9.4 - Y), *BOX)                                                   # under the band: only a ledge 1 mm wide stays
    pocket = field(vmax(11 - AX, AX - 15.5, -10.95 - Y, 442.4 - Z, Z - 449), *BOX)                              # room for the boss of the band
    flush = field(vmax(S.BAND + 0.0, 16.45 - AX, -10.3 - Y), *BOX)                                             # the thick rear end of the band
    neck = field(vmax(r0 - 11.3, 12.0 - AX), *BOX) + add(*(J.box((-12.8, y, z), (-11.8, -9, z1)) for y, z, z1 in ((-11.3, 426, 429), (-12.3, 429, 431), (-12.9, 431, 433), (-13.3, 433, 436.6)))) + J.box((-20, -9.2, 420), (20, 2, 431.5))              # neck fork left, bearing right, corner of the cradle
    stub = add(*(rod([k * 17, *BAND_STUB], (1, 0, 0), .95, -3, 3) for k in (-1, 1)))
    out = (0, -1, 0); inside = field(G + 0.9, *BOX); pegs = Pegs("h_rear_panel")
    for p in (*UPPER, LOW): pegs.split(p, (0, 1, 0), (1, 0, 0))
    posts = add(*(rod(p, out, 1.3, 0, 9) for p in (*UPPER, LOW)))
    # beads 0.55 mm thick: h-print shaves off everything under 0.4
    lo = CLICK - [0, 0.1, 0]; click = rod(lo, out, 1.3, 0, 9) + (rod(lo, out, 1.46, 0.45, 1.0) ^ J.box((-9, -30, CLICK[2] - .75), (9, 0, CLICK[2] + .75)))
    g = add(ref - cut, (posts + click) ^ inside, *pegs.plug) - side - pocket - flush - neck - stub - KEEP
    return ref, g, pegs


def vent():
    """Dark plates behind both slots, joined by two legs that spread over the beads of the click post."""
    ref = skin("h_rear_vent"); plates = vmax(vmin(vmax(SLOT - 1.0), vmax(SLOT2 - 1.0), vmax(AX - 9.2, 447.6 - Z, Z - 452.6)), G + 2.4, -(G + 3.1))
    legs = vmax(AX - 2.7, 438.9 - Z, Z - 446.6, G + 2.0, -(G + 2.72)); step = vmax(AX - 2.7, vmin(abs(Z - 438.2) - 1.2, abs(Z - 447.4) - 1.2), SLOTS * -1 + 0.7, G + 2.4, -(G + 3.1))
    g = field(vmin(plates, legs, step), [-10, -24, 430], [10, -6, 456], 0.2, 0.3)
    slit = J.box((-1.36, -30, 438.6), (1.36, 0, 447.3)); holes = add(*(rod(p, (0, 1, 0), 1.36, -9, 9) for p in UPPER))
    return ref, g - slit - holes


def bands():
    o = {}
    for k in (-1, 1):
        n = "h_rear_band_" + "lr"[k > 0]; ref = skin(n); box = ([-26, -24, 430], [-6, 10, 452]) if k < 0 else ([6, -24, 430], [26, 10, 452]); wall = 20.8
        cut = field(G + 0.2 + 0.95, *box); thin = field(vmax(r0 - 11.0, -(K.at(G + 0.2, (k * wall, Y, Z)) + 0.62), 6 - AX), *box)
        tail = field(vmax(S.BAND + 0.15, Y + 9.15, -10.15 - Y, 16.65 - AX, G + 0.4), *box, 0.2, 0.3)        # its rear end would be a knife edge: thicker inwards
        pegs = Pegs(n); at = lambda q, x=FACE: np.array([k * x, *q]); pegs.split(at(BAND_PEG), (-k, 0, 0), (0, 1, 0)); pegs.plain(at(BAND_STUB, FACE2), (-k, 0, 0), 1.3, 1.8)
        inside = field(G + 0.7, *box); posts = add(rod(at(BAND_PEG), (k, 0, 0), 1.3, 0, 6), rod(at(BAND_STUB, FACE2), (k, 0, 0), .65, 0, 6)) ^ inside
        pry = J.box(*( np.sort([[k * 19.0, -5.0, 446.7], [k * 15.0, -3.0, 448.0]], 0)))
        o[n] = (k, ref, add(ref - cut, tail, posts, *pegs.plug) - KEEP - thin - pry, pegs)
    boss = []
    for k in (-1, 1):
        web = lambda a, x, b: J.box((min(k * a[0], k * x), a[1], a[2]), (max(k * a[0], k * x), *b))
        boss += [rod([k * FACE, *BAND_PEG], (-k, 0, 0), 1.65, 0, 5.2), rod([k * FACE2, *BAND_STUB], (-k, 0, 0), 1.3, 0, 2.6), web((11, -8.7, 446.0), 14.8, (-5.8, 449.5)), web((12.7, -10.2, 444.4), FACE2, (-8.0, 447.6))]
    return o, add(*boss) - KEEP


if __name__ == "__main__":
    ref, g, pegs = panel(); [print("   piece", round(q.volume(), 2), np.round(q.bounding_box(), 1).tolist()) for q in g.decompose()]; g = largest(trim(largest(g), [(-15.3, -9.9, 427.9), (15.3, -9.3, 427), (16.4, -9.5, 429.7), (-16.4, -10.4, 431.4), (16.2, -10.3, 431.1)])); area_budget("h_rear_panel", g, ref); save(HERE, "h_rear_panel", g)
    vref, v = vent(); [print("   vent piece", round(q.volume(), 2), np.round(q.bounding_box(), 1).tolist()) for q in v.decompose()]; v = largest(v); area_budget("h_rear_vent", v); save(HERE, "h_rear_vent", v)
    B, boss = bands(); holes = [h for b in B.values() for h in b[3].hole]
    room = field(vmin(vmax(SLOT2 - 1.25, G + 2.2, -(G + 3.2)), vmax(SLOT - 1.25, G + 2.2, -(G + 3.2)), vmax(AX - 3, 437 - Z, Z - 448.8, G + 1.9, -(G + 2.82))), [-10, -24, 430], [10, -6, 456], 0.2, 0.3)
    cut = add(*holes, room, rod(CLICK, (0, 1, 0), 1.6, -3, 0.95)); save(HERE, "boss_skull", boss); save(HERE, "cut_skull", cut)
    sk = add(frame("h_skull"), boss, *(load(PIECES / f"h-helmet-{n}/{f}.stl") for n, f in (("cap", "boss_skull"), ("side", "boss_skull"), ("strip", "fill_skull")))) - cut - add(*(load(PIECES / f"h-helmet-{n}/cut_skull.stl") for n in ("cap", "side", "strip")))
    print("   skull bodies", [round(q.volume(), 1) for q in sk.decompose()]); q = boss ^ KEEP; print("   boss in the room of the neck", round(q.volume(), 3))
    O = {n: frame(n) for n in ("h_neck_post", "h_neck_cheek", "h_neck_pitch_servo", "h_pitch_key")} | dict(h_helmet=load(PIECES / "h-helmet-cap/h_helmet.stl"), skull=sk) | {n: load(PIECES / f"h-helmet-side/{n}.stl") for n in ("h_side_panel_l", "h_side_panel_r")}
    print("   rest: vent in panel", round((v ^ g).volume(), 3)); way_test("h_rear_vent", v, dict(panel=g), (0, 1, 0), 20)
    bent = lambda g, pegs, way: g - add(*[rod(q["p"], way, 1.4, .02, 6) for q in pegs.q]) + add(*pegs.bent)
    way_test("h_rear_panel", bent(g, pegs, (0, 1, 0)) + v, O, (0, -1, 0)); snap = pegs.snap(HERE); O["h_rear_panel"], O["h_rear_vent"] = g, v
    P = [dict(name="h_rear_vent", body="head", kind="shell", colour="black", what="resin; clicks over a post of h_rear_panel, two more posts pass through it", ref="rear_panel"), dict(name="h_rear_panel", body="head", kind="shell", colour="carbon", what="resin; three split pegs into h_skull", ref="rear_panel")]
    leg = dict(part="h_rear_vent", hook="two legs of the vent over the beads of a post", bend_mm=0.1, strain_percent=round(1200 * .1 * 1.34 / 8.7 ** 2, 2))
    ST = [dict(step="vent into the rear panel, from inside, on the bench", parts=["h_rear_vent"], way_out_world=[0, 1, 0], against=["h_rear_panel"], snap=[leg]), dict(step="rear panel with its vent, from behind", parts=["h_rear_panel", "h_rear_vent"], way_out_world=[0, -1, 0], snap=snap, after=["h_side_panel_l", "h_side_panel_r"])]
    for n, (k, ref, b, pg) in B.items():
        [print("   piece", round(q.volume(), 2), np.round(q.bounding_box(), 1).tolist()) for q in b.decompose()]; b = largest(trim(largest(b), [(k * 17.1, -10.1, 440.5), (k * 17, -9.2, 441.3)])); area_budget(n, b, ref); save(HERE, n, b); way_test(n, bent(b, pg, (-k, 0, 0)), O, (k, 0, 0))
        P.append(dict(name=n, body="head", kind="shell", colour="gold", what="resin; split peg and stub in a boss of h_skull", ref="rear_band")); ST.append(dict(step=f"gold band {'left' if k < 0 else 'right'}", parts=[n], way_out_world=[k, 0, 0], snap=pg.snap(HERE), after=["h_rear_panel"]))
    piece(HERE, True, P, [dict(part="h_skull", add=["boss_skull.stl"], subtract=["cut_skull.stl"])], ST)

"""t-front-sternum: carbon plate between the breast plates (last part in front), gold pins between two sleeves.   "$VIPLA_PY" build.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "t-front-lower"))
from shell import *
HERE = pathlib.Path(__file__).resolve().parent
stern, RS, neck = E["stern"], E["Rstern"], E["neck"]; PINS = S.half(E["PINS"]); LO, HI = [-10, 20, 333], [10, 54, 390]
at = lambda t: A + AX * t
FEET = [at(t) + np.array([dx, 0, 0]) - N * 1.45 for t, dx in ((1.7, 1.2), (L - 1.7, .95))]      # pegs of the sleeves, shifted to the middle so that the holes stay inside the plate
CHEST = [(0, 37.05, 362.2), (0, 42.05, 347.5)]                                 # pegs of the plate into the frame


def pins():
    s = sorted(skin("t_sternum_sleeve").decompose(), key=lambda m: -lib.bounds(m)[1, 2]); up, low = s[0], s[-1]; pin = skin("t_sternum_pin"); pegs, holes = [], []
    pin = pin + cyl(at(4.2), -AX, .75, 0, 1.6) + cyl(at(L - 4.2), AX, .75, 0, 1.6); up -= cyl(at(4.2), -AX, .8, -.5, 1.9); low -= cyl(at(L - 4.2), AX, .8, -.5, 1.9); o = []
    for m, p, n in ((up, FEET[0], "t_sternum_sleeve"), (low, FEET[1], "t_sternum_sleeve_low")):
        a, h, e = split_peg(p, -N, AX, 1.6, 3.2); o.append(main_body(m + cyl(p, N, .79, 0, .9) + a, n)); holes += [h, cyl(p, N, .86, -.01, 2.2)]; pegs.append(dict(e, part=n, hook="sleeve"))
    return pin, *o, pegs, holes


def plate(holes):
    s = skin("t_sternum"); t = .95 + .15 * clip((-RS - 3) / .5, 0, 1); cav = solid(vmax(stern + t, 1.0 - PINS, -(stern + 9)), LO, HI, .2); m = s - cav; print("shell", round(m.volume()))
    wall = solid(vmax(stern + .5, .15 - PINS, RS + .05), LO, HI, .2); b = [cyl(p, -N, 1.6, -1.2, 3.35) for p in FEET]; b += [lib.mirror(q) for q in b]
    inner = [cyl(p, (0, 1, 0), 1.9, 0, 9) ^ wall for p in CHEST]
    m = add([m, *[q ^ wall for q in b], *inner]) - add([*holes, *[lib.mirror(h) for h in holes]]) - box((-9, 30, 360), (9, 36.1, 366.6)); pegs = []        # free of the breastbone plate of the frame
    m = m - (solid(vmax(stern + .75, -(stern + 3), -neck - 1.2), LO, HI, .2) ^ box((-1, 20, 379), (1, 40, 384)))      # pry notch, 2 mm wide, in the inner half of the upper edge
    for p in CHEST: a, h, e = split_peg(p, (0, -1, 0), (0, 0, 1)); m = m + a; pegs.append(dict(e, part="t_sternum", hook="chest"))
    return main_body(m, "t_sternum"), pegs


if __name__ == "__main__":
    pin, up, low, p1, holes = pins(); pl, p2 = plate(holes); H = [split_peg(p, (0, -1, 0), (0, 0, 1))[1] for p in CHEST] + [box((min(s * .95, s * 4), 35.95, 364.0), (max(s * .95, s * 4), 38, 367)) for s in (-1, 1)]      # holes; room for the seats of the gold pins
    save(HERE, t_sternum=pl, t_sternum_pin=pin, t_sternum_sleeve=up, t_sternum_sleeve_low=low, frame_add=cyl((0, 36.95, 362.2), (0, -1, 0), 2.0, 0, 4.95), frame_cut=add(H)); q = measure(p1 + p2, HERE)
    print({k: round(v.volume(), 1) for k, v in dict(plate=pl, pin=pin, up=up, low=low).items()}); P = lambda n, c, w, r, **k: {"name": n, "body": "chest", "kind": "shell", "colour": c, "what": w, "ref": r, "copies": 1 if n in ("t_arch_lip", "t_sternum") else 2, **k}; v = lambda d: [float(x) for x in d]
    trio = ["t_sternum_sleeve", "t_sternum_pin", "t_sternum_sleeve_low"]; sl = [snap(q, n, "t_sternum") for n in (trio[0], trio[2])]
    write_piece(HERE, {"parts": [P("t_sternum", "carbon", "resin, carbon-weave surface; two split pegs into t_chest_core, covers the gap between the lower chest halves", "sternum"),
                                 P("t_sternum_pin", "gold", "resin, gold paint; held by its ends in the two sleeves", "sternum_pin"), P("t_sternum_sleeve", "gunmetal", "resin, metallic paint; upper sleeve, one split peg into t_sternum", ""),
                                 P("t_sternum_sleeve_low", "gunmetal", "resin, metallic paint; lower sleeve, one split peg into t_sternum", "")],
                       "frame_edits": [{"part": "t_chest_core", "add": ["frame_add.stl"], "subtract": ["frame_cut.stl"]}],
                       "steps": [{"step": "breastbone plate from the front, two split pegs", "parts": ["t_sternum"], "way_out_world": [0, 1, 0], "after": ["t_lower", "t_breast"], "snap": [snap(q, "t_sternum", "t_chest_core")]},
                                 {"step": "gold pin into the upper sleeve, on the bench", "parts": ["t_sternum_pin"], "way_out_world": v(AX), "against": ["t_sternum_sleeve"]},
                                 {"step": "lower sleeve onto the gold pin, on the bench", "parts": ["t_sternum_sleeve_low"], "way_out_world": v(AX), "against": ["t_sternum_pin", "t_sternum_sleeve"]},
                                 {"step": "gold pin with its two sleeves into the breastbone plate, two split pegs", "parts": trio, "way_out_world": v(N), "snap": sl}]})

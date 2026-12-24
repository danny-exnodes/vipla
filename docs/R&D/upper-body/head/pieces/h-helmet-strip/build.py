"""Gold crown strip: last part of the head, hides the pegs of the helmet.   "$VIPLA_PY" build.py"""
import sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-helmet-cap"))
from hh import *
UP = unit([0, 0.3102, 0.9507]); C1, C2 = np.array([0, 21.0, 462.77]), np.array([0, 2.1, 463.0])      # as in h-helmet-cap/build.py

if __name__ == "__main__":
    ref = skin("h_crown_strip"); pegs = Pegs("h_crown_strip")
    for p in (C1, C2): pegs.split(p, -UP, (1, 0, 0))
    under = field(vmax(G + 0.35, S.CROWN + 1), [-13, -10, 440], [13, 42, 472])            # posts end inside the strip
    g = add(ref, add(*(rod(p, UP, 1.6, 0, 9) for p in (C1, C2))) ^ under, *pegs.plug)
    g = largest(g); area_budget("h_crown_strip", g, ref); save(HERE, "h_crown_strip", g)
    add_ = rod(C2, (0, 0.0618, -0.9981), 1.3, 0.35, 4.7); cut = add(*pegs.hole, *(rod(p, UP, 1.7, -.05, 4) for p in (C1, C2)))
    save(HERE, "fill_skull", add_); save(HERE, "cut_skull", cut)
    cap = load(PIECES / "h-helmet-cap/h_helmet.stl"); sk = (frame("h_skull") + load(PIECES / "h-helmet-cap/boss_skull.stl") + add_) - load(PIECES / "h-helmet-cap/cut_skull.stl") - cut
    print("   clash at rest, helmet, skull:", round((g ^ cap).volume(), 3), round((g ^ sk).volume(), 3), "skull bodies", len(sk.decompose()))
    bent = g - add(*[rod(q["p"], -UP, 1.6, .02, 6) for q in pegs.q]) + add(*pegs.bent)
    way_test("bent", bent, dict(h_helmet=cap, skull=sk), UP)
    snap = pegs.snap(HERE)
    piece(HERE, True, [dict(name="h_crown_strip", body="head", kind="shell", colour="gold", what="resin; two split pegs through the helmet into the arch of h_skull", ref="crown_strip")],
          [dict(part="h_skull", add=["fill_skull.stl"], subtract=["cut_skull.stl"])],
          [dict(step="crown strip over the pegs of the helmet", parts=["h_crown_strip"], way_out_world=np.round(UP, 5).tolist(), snap=snap, after=["h_helmet"])])

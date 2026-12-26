"""Ear discs. They hang on the side panels (holes EAR_HOLES of h-helmet-side), not on the neck: the discs stand round (y 7.3, z 436.7), 7.3 mm in front of the pitch axis.   "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
EAR, HOLES, FACE = (7.3, 436.7), [(14.4, 442.4), (13.6, 432.4)], 20.1                # centre; pegs (y, z); |x| of the ring of the side panel
KEEP = KEEP()


def disc(k):
    """Solid (1.4 mm in the grooves, 3.2 in the rings); pads of 0.25 mm carry the pegs; hollow over the black cheeks of the neck."""
    n = "h_ear_disc_" + "l r".split()[k > 0]; p = Pegs(n); [p.split((k * (FACE + .05), *q), (k, 0, 0), z=(0, 1, 0)) for q in HOLES]
    panel = L.load(HERE.parent / f"h-helmet-side/{n.replace('ear_disc', 'side_panel')}.stl") ^ box((-24, -4, 425), (24, 19, 448)); pads = add(*[rod((0, *q), (k, 0, 0), 1.5, FACE + .05, 21) for q in HOLES])
    pry = box((-9, 6.3, 426), (9, 8.3, 427.1)).translate((k * 12.4, 0, 0))                                          # 2 mm wide, low on the back
    return n, add(skin(n) - pry - room(panel, (k, 0, 0), .08), pads) - add(KEEP, *[KEEP.translate((k * .03, y, z)) for y, z in ((.03, 0), (-.03, 0), (0, .03), (0, -.03))]) + add(*p.plug), p


if __name__ == "__main__":
    parts, steps = [], []
    for k in (-1, 1):
        n, m, p = disc(k); s = "left" if k < 0 else "right"; m = save(HERE, n, m); parts.append(dict(name=n, body="head", kind="shell", colour="gunmetal", what=f"resin; two split pegs into h_side_panel_{s[0]}; off before h_neck_plate and the pitch lock", ref="ear_disc"))
        steps.append(dict(step=f"ear disc {s}", parts=[n], way_out_world=[k, 0, 0], after=[f"h_side_panel_{s[0]}", "h-helmet-rear"], snap=p.snap(HERE, [f"h_side_panel_{s[0]}"])))
        o = L.load(HERE.parent / f"h-helmet-side/h_side_panel_{s[0]}.stl"); print("   panel overlap", round((m ^ o).volume(), 3), "neck, least over the nod:", max(round((nod(m, a) ^ (L.load(HERE.parent / "h-face-neck/h_neck_plate.stl") if k < 0 else frame("h_neck_cheek"))).volume(), 3) for a in range(-20, 21, 5)))
        outer_kept(m, skin(n), n); walls(m, n)
    piece(HERE, "--finished" in sys.argv, parts, steps)

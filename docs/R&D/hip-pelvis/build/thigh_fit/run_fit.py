"""Rebuild ../thigh_surface.json (the two skins of zone_thigh.py) from the concept outlines, about 40 s. Working scripts, kept as they grew.

    "$VIPLA_PY" run_fit.py <target.json>
Weights that decide the compromise at the hip plate (z above 88), where the pictures contradict each other:
top = outline of the left-leg front view, sup = front outline of side2, wtop = plate edge seen in the right-leg front view and side2."""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fit4 import both4, dump4  # noqa: E402

if __name__ == "__main__":
    co, ci, _, _ = both4(top=.2, sup=.6, wtop=.6, wlip=2.0, lt=.1, l3=.3, wring=1.5, wback=2.)
    dump4(co, ci, path=sys.argv[1])

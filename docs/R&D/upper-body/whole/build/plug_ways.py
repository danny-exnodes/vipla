"""plug_ways.py <merged folder>: the ways of whole modules, lock rings and cover discs of the real order, with all armour that stands there, in steps of 0.1 mm for the first 4 mm and 1 mm up to 80 mm. Prints overlap with parts mounted earlier, in mm3 (what overlaps at rest is taken off)."""
import json, pathlib, sys
UB = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(UB / "tools"))
import numpy as np
from wb.model import Model
from wb.pairs import low_priority
sys.stdout.reconfigure(encoding="utf-8"); low_priority()
F = pathlib.Path(sys.argv[1]); m = Model.load(F); G = m.solids; order = json.loads((F / "build-order.json").read_text(encoding="utf-8"))["order"]; seen = set(); words = ("lock ring", "cover disc", "quarter turn")
moved = {n for s in order for n in s["parts"]}; there = {n for n in G if n not in moved and n.removeprefix("R_") not in moved}
box = lambda s: np.array(s.bounding_box())
for i, s in enumerate(order):
    own = {n for n in s["parts"] if n in G}; both = own | {"R_" + n for n in s["parts"] if "R_" + n in G}
    if any(n.startswith("t_") for n in own): own = both                             # the torso goes on as a whole, with its right half
    if i > 136 and (s.get("plug_in") or any(w in s["step"].lower() for w in words)) and s.get("way_out_world"):
        d = np.array(s["way_out_world"], float); d /= np.linalg.norm(d); out = {}; stand = [(n, G[n], box(G[n])) for n in there - own]; free = 0
        rest = {}
        for t in [0, *np.arange(0.1, 4.01, .1), *np.arange(5, 81, 1.0)]:
            for a in own:
                q = G[a].translate(tuple(d * t)); b = box(q)
                for n, h, c in stand:
                    if (b[:3] < c[3:]).all() and (c[:3] < b[3:]).all():
                        v = (q ^ h).volume()
                        if t == 0: rest[a, n] = v
                        elif v - rest.get((a, n), 0) > .02: o = out.setdefault((a, n), [t, t, 0]); o[1] = t; o[2] = max(o[2], v - rest.get((a, n), 0))
        print(f"step {i + 1} '{s['step'][:70]}' {len(own)} parts against {len(stand)}, way {s['way_out_world']}: " + ("free" if not out else "; ".join(f"{a} x {n} {v:.2f} mm3 from {f:.1f} to {g:.1f} mm" for (a, n), (f, g, v) in sorted(out.items(), key=lambda x: -x[1][2])[:8])), "| hooks:", [k.get("hook") for k in s.get("snap", [])], flush=True)
    there |= both

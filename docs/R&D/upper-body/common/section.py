"""Section pictures of the sets: sections.png.   "$VIPLA_PY" section.py"""
import pathlib, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.path import Path; from matplotlib.patches import PathPatch
import joints as J
def cut(m, kind, v):                                                             # kind 'y': (x, z) at y = v; 'x': (y, z) at x = v
    M = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], float) if kind == "y" else np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)
    return m.transform(M).slice(-v if kind == "y" else v).to_polygons()
def draw(a, items, kind, v, title):
    for (n, m), c in zip(items.items(), ("#c9c9c9", "#7f7f7f", "#4c78a8", "#f2b134", "#59a14f", "#e15759", "#222222", "#b07aa1", "#8cd17d", "#222222")):
        p = cut(m, kind, v)
        if p: a.add_patch(PathPatch(Path.make_compound_path(*[Path(np.r_[q, q[:1]], closed=True) for q in p]), fc=c, ec="k", lw=.4, label=n))
    a.autoscale(); a.set_aspect("equal"); a.set_title(title, fontsize=9); a.legend(fontsize=6, loc="best"); a.tick_params(labelsize=6)
fig, ax = plt.subplots(2, 4, figsize=(20, 11))
for row, (mo, dr) in enumerate((("STS3032", "horn"), ("SCS0009", "spline"))):
    f, c = J.flange(mo, dr), J.cradle(mo, dr); p = f.parts; x = J.numbers(mo, dr)["x"]
    al = dict(cradle=c.add["body"] - c.cut["body"], servo=J.servo(mo), flange=p["flange"], module=f.add["module"] - f.cut["module"], ring=p["lock_ring"], disc=p["cover_disc"], pins=p["pin_3"] + p["pin_2"], key=c.parts["key"], **({"horn": p["horn"], "horn pins": p["horn_pins"]} if dr == "horn" else {}))
    draw(ax[row, 0], al, "y", 0, f"{mo}, {dr}: section y = 0 (x, z)"); draw(ax[row, 1], al, "x", x["lug"][0] + .3, "through lugs and ring (y, z)"); draw(ax[row, 2], al, "x", x["disc"][0] + .45, "through the bumps of the disc (y, z)"); draw(ax[row, 3], al, "x", -20, "cradle at x = -20 (y, z)")
fig.tight_layout(); fig.savefig(HERE / "sections.png", dpi=80)

"""Free length of the split pegs as it really is in the saved files: from the catch down to the depth where a half grows together with the body of its part or with the other half. build.py puts it into parts.json.
    "$VIPLA_PY" peg_length.py        -> prints the values of stl/"""
import json, pathlib, sys
sys.dont_write_bytecode = True
FINAL = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(FINAL.parents[1] / "leg-snap/build"))
import numpy as np
import manifold3d as mf
import trimesh
import pegs


def solid(f):
    m = trimesh.load(f, process=False); m.merge_vertices()
    return mf.Manifold(mf.Mesh(m.vertices.astype(np.float32), m.faces.astype(np.uint32)))


def free(g, q, step=.025):
    """[mm, mm]: free length of the two halves of split peg q (entry of split_pegs) in the world solid g. Sections square to the peg, from the catch to the skin."""
    r = q["reach"] - q["catch"] - .15; I = np.linalg.inv(np.vstack([np.c_[pegs.axes(q["d"], q["side"]).T, q["p"]], [0, 0, 0, 1]]))[:3]
    g = g.transform(I) ^ mf.Manifold.cylinder(30, 6, 6, 48).translate((0, 0, -5)); at, o = q["root"] + q["L"], []
    for s in (1, -1):
        z = last = at - .3
        while z > -1:
            hit = [c for c in g.slice(z).decompose() if (c ^ mf.CrossSection.circle(.12, 12).translate((s * r * .62, 0))).area() > 0]
            if not hit: break
            b = np.array(hit[0].bounds())
            if abs(b).max() > r + .06 or (b[0] if s > 0 else -b[2]) < -.001: break      # wider than the peg, or over the slit
            last = z; z -= step
        o.append(round(float(at - last), 2))
    return o


def measured(pegs_, folder):
    """The entries with 'free_length_mm' and the strain of the shorter half; 'strain_design' = with the full length L."""
    G = {}
    for q in pegs_:
        q["free_length_mm"] = free(G.setdefault(q["part"], solid(folder / f"{q['part']}.stl")), q)
        q["strain_design"] = q.get("strain_design", q["strain"]); q["strain"] = round(q["strain_design"] * (q["L"] / min(q["free_length_mm"])) ** 2, 2)
    return pegs_


if __name__ == "__main__":
    for q in measured(json.loads((FINAL / "parts.json").read_text(encoding="utf-8"))["split_pegs"], FINAL / "stl"): print(f"{q['hook']:36s} planned {q['L']:6.2f} mm {q['strain_design']} %   measured {q['free_length_mm']} mm {q['strain']} %")

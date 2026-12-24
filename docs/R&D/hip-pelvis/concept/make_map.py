"""pelvis-map.json: one entry per visible part = outlines (pelvis-ref.json) + 3D box on the envelope + named points + conflicts. Run after envelope.py, locate.py, fit_yaw.py."""
import json, pathlib, sys
import numpy as np, trimesh
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "build")]
import kit, score, score_pelvis as sp
from kit import CAM
m = trimesh.load(HERE / "envelope.stl"); m.merge_vertices(); V, T = np.asarray(m.vertices, float), np.asarray(m.faces, np.int32); c = V[T].mean(1)
leg = [q for q in kit.load(sp.LEG).values() if q.v[:, 2].max() > 150]
ref = json.load(open(HERE / "pelvis-ref.json")); pts = json.load(open(HERE / "points.json")); hit = {}
for v in sp.VIEWS:
    P = np.array(CAM["views"][v]["P"]); D = np.eye(4); D[:3, 3] = sp.SHIFT if v == "full" else 0
    ib, zb = score._raster(V, T, P @ D, 0, 0, 1104, 1472); zl = np.max([sp._draw(leg, kit.camera(k)[0], (0, 0, 1104, 1472))[1] for k in sp.VIEWS[v]], 0)
    R = np.array(sp.Image.open(HERE / f"part-{v}.png")).astype(int); g = (ib >= 0) & (zb > zl) & (R > 0) & (R < 200)
    for i in np.unique(R[g]): hit.setdefault(i, {})[v] = c[ib[g & (R == i)]]
for p in ref["parts"]:
    p["on_envelope"] = {}
    for v, q in hit.get(p["index"], {}).items():
        q = q * [np.sign(-q[:, :1]).ravel().mean() * 0 + 1, 1, 1]; q = np.c_[-abs(q[:, 0]), q[:, 1:]]      # both sides folded to the left half
        lo, hi = np.percentile(q, (1, 99), axis=0); p["on_envelope"][v] = dict(box=[lo.round(1).tolist(), hi.round(1).tolist()], centre=np.median(q, 0).round(1).tolist())
    p["points"] = {k: dict(xyz=q["xyz"], miss_mm=q["miss_mm"], ok=q["ok"]) for k, q in pts.items() if q["part"] == p["id"]}
    p["depth"] = "triangulated" if any(q["ok"] and q["miss_mm"] for q in p["points"].values()) else "surface of the envelope only"
    print(p["id"], p["colour"], "|", p["body"], "|", p["depth"], {v: q["box"] for v, q in p["on_envelope"].items()})
ref["conflicts"] = json.load(open(HERE / "conflicts.json")) if (HERE / "conflicts.json").exists() else []
json.dump(ref, open(HERE / "pelvis-map.json", "w"), indent=1)

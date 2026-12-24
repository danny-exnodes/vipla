"""How close do the neighbours sit? For parts without a catch of their own: share of the surface that has another part within 0.1 and 0.3 mm
(rays along the outward normal, straight pose). Adds fit_* to measure.json."""
import os, sys, json, re
os.environ["NUMBA_NUM_THREADS"] = "3"; sys.argv = ["measure.py", "none"]
import numpy as np, trimesh, psutil
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(HERE, "measure.py"), encoding="utf8").read()
exec(src[:src.index("R = {}; meshes")].replace("__file__", repr(os.path.join(HERE, "measure.py"))))   # same loader and ray function, without the run
O = json.load(open(os.path.join(OUT, "build-order.json"), encoding="utf8")); snap = set()
def walk(o):
    if isinstance(o, dict):
        snap.update(s["part"] for s in o.get("snap") or [] if isinstance(s, dict)); [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
walk(O)
ms = {p["name"]: trimesh.load(os.path.join(OUT, "stl", M[p["name"]]["file"])) for p in P}
R = json.load(open(os.path.join(HERE, "measure.json"), encoding="utf8")); rng = np.random.default_rng(2)
for p in P:
    n = p["name"]
    if p["kind"] != "shell" or n in snap: continue
    m = ms[n]; lo, hi = m.bounds[0]-.5, m.bounds[1]+.5; T = []; near = []
    for q in P:
        if q["name"] in (n, "stand_plug" if n != "stand_plug" else "stand_tube"): continue
        for s in ((1, -1) if q["copies"] == 2 else (1,)):
            t = ms[q["name"]].triangles*[s, 1, 1]; k = (t.max(1) > lo).all(1) & (t.min(1) < hi).all(1)
            if k.any(): T.append(t[k] if s == 1 else t[k][:, ::-1]); near += [q["name"]]*int(k.sum())
    T = np.concatenate(T).astype(float); a = T[:, 0]; e1 = T[:, 1]-a; e2 = T[:, 2]-a; nr = np.cross(e1, e2); nr /= np.linalg.norm(nr, axis=1)[:, None]+1e-30
    tri = m.triangles.astype(float); ar = m.area_faces; f = rng.choice(len(ar), 1500, p=ar/ar.sum()); r = np.sqrt(rng.random((1500, 1))); s = rng.random((1500, 1))
    pt = (1-r)*tri[f, 0]+r*(1-s)*tri[f, 1]+r*s*tri[f, 2]; g, c = cast(pt-.02*m.face_normals[f], np.asarray(m.face_normals[f], float), a, e1, e2, nr, 0.); g = g-.02
    R[n]["fit_under_0.1"], R[n]["fit_under_0.3"] = [round(float(100*(g < x).mean()), 1) for x in (.1, .3)]
    print(n, R[n]["fit_under_0.1"], R[n]["fit_under_0.3"], len(T))
json.dump(R, open(os.path.join(HERE, "measure.json"), "w", encoding="utf8"), indent=0)

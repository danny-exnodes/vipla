"""Real thickness of a solid: what a ball of 0.6 mm diameter cannot reach (opening on a 0.075 mm grid).
thin(g) -> [(place, depth, volume)]. depth = how far the solid goes beyond the reach of the ball: 0.12 at a sharp 90 deg edge, 0.22 at a corner, more only at knife edges and thin walls.
    "$VIPLA_PY" thin.py [folder with stl] [names]"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

H = 0.075


def grid(g, h=H, pad=6):
    b = np.array(g.bounding_box()); lo = b[:3] - pad * h; n = np.ceil((b[3:] - lo) / h).astype(int) + pad
    V = np.zeros((n[2], n[1], n[0]), bool)
    for k in range(n[2]):
        for p in g.slice(lo[2] + (k + .5) * h).to_polygons():
            im = Image.new("1", (int(n[0]), int(n[1]))); ImageDraw.Draw(im).polygon([tuple(q) for q in ((np.asarray(p) - lo[:2]) / h - .5)], fill=1)
            V[k] ^= np.asarray(im)
    return V, lo


def thin(g, limit=0.6, beyond=0.3, mask=False, h=H):
    V, lo = grid(g, h)
    core = ndi.distance_transform_edt(V) * h >= limit / 2
    d = ndi.distance_transform_edt(~core) * h - limit / 2                 # way beyond the balls
    T = V & (d > beyond)
    L, m = ndi.label(T, np.ones((3, 3, 3)))
    o = []
    for i, s in enumerate(ndi.find_objects(L)):
        q = L[s] == i + 1; k = np.argwhere(q) + [a.start for a in s]
        if len(k) * h ** 3 < .003: continue
        o.append((np.round(lo + (k.mean(0)[::-1] + .5) * h, 1).tolist(), round(float(d[s][q].max()), 2), round(len(k) * h ** 3, 3)))
    o.sort(key=lambda q: -q[2])
    return (o, V, d, lo) if mask else o


if __name__ == "__main__":
    import pathlib
    from concurrent.futures import ProcessPoolExecutor
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "fit"))
    import common
    import trimesh
    D = pathlib.Path(sys.argv[1]); N = sys.argv[2:] or sorted(p.stem for p in D.glob("*.stl"))
    for n in N:
        g = common.man(trimesh.load(D / f"{n}.stl", process=False))
        if "world" in str(D) or "final" in str(D): g = g.transform(common.I[:3])
        r = thin(g); print(n, len(r), "places, mm3", round(sum(q[2] for q in r), 2)); [print("   ", *q) for q in r[:12]]

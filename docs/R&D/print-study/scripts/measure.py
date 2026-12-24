"""Measure every STL of the robot: walls, gaps, true length, pins, visible area. Output measure.json.
Run from anywhere: "$VIPLA_PY" measure.py   (3 threads, below-normal priority)"""
import os, json, sys, time
os.environ["NUMBA_NUM_THREADS"] = "3"
import numpy as np, trimesh, psutil
from numba import njit, prange
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
OUT = os.path.join(ROOT, "docs/R&D/upper-body/whole/out")
P = json.load(open(os.path.join(HERE, "../parts.json"), encoding="utf8"))
M = {p["name"]: p for p in json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf8"))["parts"]}

@njit(parallel=True, fastmath=True)
def cast(o, d, a, e1, e2, nrm, tmin):
    """first hit of every ray: distance and cosine between ray and the normal of the hit face"""
    n, m = len(o), len(a)
    T = np.full(n, np.inf); C = np.zeros(n)
    for i in prange(n):
        ox, oy, oz = o[i]; dx, dy, dz = d[i]; best = np.inf; bj = -1
        for j in range(m):
            px = dy*e2[j,2]-dz*e2[j,1]; py = dz*e2[j,0]-dx*e2[j,2]; pz = dx*e2[j,1]-dy*e2[j,0]
            det = e1[j,0]*px+e1[j,1]*py+e1[j,2]*pz
            if abs(det) < 1e-12: continue
            f = 1/det; sx = ox-a[j,0]; sy = oy-a[j,1]; sz = oz-a[j,2]
            u = f*(sx*px+sy*py+sz*pz)
            if u < 0 or u > 1: continue
            qx = sy*e1[j,2]-sz*e1[j,1]; qy = sz*e1[j,0]-sx*e1[j,2]; qz = sx*e1[j,1]-sy*e1[j,0]
            v = f*(dx*qx+dy*qy+dz*qz)
            if v < 0 or u+v > 1: continue
            t = f*(e2[j,0]*qx+e2[j,1]*qy+e2[j,2]*qz)
            if tmin < t < best: best = t; bj = j
        if bj >= 0:
            T[i] = best; C[i] = dx*nrm[bj,0]+dy*nrm[bj,1]+dz*nrm[bj,2]
    return T, C

@njit
def raster(V, F, idx, Z, I, h):
    """orthographic depth buffer: V in pixels (x, y) and mm (z), nearest = largest z"""
    H, W = Z.shape
    for k in range(len(F)):
        a, b, c = V[F[k,0]], V[F[k,1]], V[F[k,2]]
        x0 = max(int(np.floor(min(a[0],b[0],c[0]))), 0); x1 = min(int(np.ceil(max(a[0],b[0],c[0]))), W-1)
        y0 = max(int(np.floor(min(a[1],b[1],c[1]))), 0); y1 = min(int(np.ceil(max(a[1],b[1],c[1]))), H-1)
        ar = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar) < 1e-12: continue
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                w1 = ((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/ar
                w2 = ((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/ar
                if w1 < -1e-9 or w2 < -1e-9 or w1+w2 > 1+1e-9: continue
                z = a[2]+w1*(b[2]-a[2])+w2*(c[2]-a[2])
                if z > Z[y,x]: Z[y,x] = z; I[y,x] = idx

def share(w, sel): return round(float(100*w[sel].sum()/w.sum()), 1)

def pin(m):
    """axis by PCA, length and the diameter from the volume of a straight pin"""
    c = m.vertices.mean(0); u = np.linalg.svd(m.vertices-c, full_matrices=False)[2]
    q = (m.vertices-c)@u.T; e = np.ptp(q, 0)
    return dict(length=round(float(e[0]), 2), across=[round(float(e[1]), 2), round(float(e[2]), 2)])

R = {}; meshes = {}
rng = np.random.default_rng(1)
t0 = time.time()
stage = sys.argv[1] if len(sys.argv) > 1 else "all"
for p in P:
    n = p["name"]; m = trimesh.load(os.path.join(OUT, "stl", M[n]["file"])); meshes[n] = m
    if stage == "seen": continue
    tri = m.triangles.astype(float); a = tri[:,0]; e1 = tri[:,1]-a; e2 = tri[:,2]-a; nr = np.asarray(m.face_normals, float)
    ar = m.area_faces; k = 2500
    f = rng.choice(len(ar), k, p=ar/ar.sum()); r = np.sqrt(rng.random((k,1))); s = rng.random((k,1))
    pt = (1-r)*tri[f,0]+r*(1-s)*tri[f,1]+r*s*tri[f,2]; w = np.ones(k)
    t, c = cast(pt, -nr[f], a, e1, e2, nr, 2e-3); wall = c > .7            # opposite face roughly parallel: a wall, not a corner
    g, cg = cast(pt, nr[f], a, e1, e2, nr, 2e-3); gap = (cg < -.7) & (g < 2.0)
    if stage == "all" or stage == "walls":
        o = dict(triangles=len(tri), solid_share=share(w, wall))
        for x in (.42, .6, .8, 1.2): o[f"wall_under_{x}"] = share(w, wall & (t < x))
        o["wall_p2"], o["wall_median"] = [round(float(np.percentile(t[wall], q)), 2) if wall.sum() > 20 else None for q in (2, 50)]
        for x in (.4, .8): o[f"gap_under_{x}"] = share(w, gap & (g < x))
        o["gap_min"] = round(float(np.percentile(g[gap], 5)), 2) if gap.sum() >= 6 else None
        bd = m.split(only_watertight=False); o["bodies"] = len(bd)
        ob = sorted(m.bounding_box_oriented.primitive.extents, reverse=True); o["obb"] = [round(float(x), 1) for x in ob]
        o["pins"] = [pin(b) | dict(volume=round(float(b.volume), 2)) for b in bd] if len(bd) <= 4 else None
        o["volume"] = round(float(m.volume), 1)
        R[n] = o
print("walls", round(time.time()-t0, 1), "s")

# visible area in the straight pose: 14 views round the whole robot (left part + mirror image)
h = .4; seen = {p["name"]: 0. for p in P}; A = {p["name"]: 0. for p in P}
views = [(az, el) for az in range(0, 360, 45) for el in (0, 30)]
items = []
for i, p in enumerate(P):
    if p["name"] == "stand_plug": continue                 # not mounted while the robot stands
    m = meshes[p["name"]]; items.append((i, np.asarray(m.vertices, float), np.asarray(m.faces)))
    if p["copies"] == 2: items.append((i, np.asarray(m.vertices, float)*[-1, 1, 1], np.asarray(m.faces)))
for az, el in views:
    x, y = np.radians(az), np.radians(el)
    v = np.array([np.sin(x)*np.cos(y), np.cos(x)*np.cos(y), np.sin(y)]); r = np.array([np.cos(x), -np.sin(x), 0]); u = np.cross(v, r)*-1
    B = np.stack([r, u, v], 1); Z = np.full((1500, 1500), -1e9); I = np.full((1500, 1500), -1)
    for i, V, F in items:
        q = (V-[0, 0, 235])@B; q[:, :2] = q[:, :2]/h+750; raster(q, F, i, Z, I, h)
    c = np.bincount(I[I >= 0], minlength=len(P))*h*h
    for i, p in enumerate(P): seen[p["name"]] = max(seen[p["name"]], float(c[i]))
print("seen", round(time.time()-t0, 1), "s")
for n in R: R[n]["seen_mm2_best_view"] = round(seen[n], 1)
json.dump(R, open(os.path.join(HERE, "measure.json"), "w", encoding="utf8"), indent=0)
print(len(R), "parts")

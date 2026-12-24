"""Repairs of thin walls and tight gaps on finished STL files (pieces a-wall, t-wall, h-wall). Every repair can be repeated on its own result.
fill: ball inside the outer skin, clear of the neighbours. sliver: takes away what a ball of 0.6 mm cannot reach. clear: cut by a posed neighbour, grown to the wanted gap."""
import json, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ[k] = "2"
sys.dont_write_bytecode = True
UB = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(UB / "tools"))
import numpy as np, manifold3d as mf
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from skimage import measure
from wb.model import load_solid
from wb.pairs import low_priority
Man = mf.Manifold; low_priority()


def load(f): return load_solid(pathlib.Path(f))[1]
def add(q): return Man.batch_boolean(list(q), mf.OpType.Add) if q else Man()
def box(lo, hi): return Man.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))
def around(p, r): p = np.asarray(p, float); return box(p - r, p + r)
def ball(p, r): return Man.sphere(float(r), 32).translate(tuple(map(float, p)))
def bounds(m): return np.array(m.bounding_box()).reshape(2, 3)
def grown(m, r): return m.simplify(.01).minkowski_sum(Man.sphere(float(r) * 1.02, 16)) if m.volume() > 0 else m
def _dirs():
    v = np.asarray(Man.sphere(1., 12).to_mesh().vert_properties)[:, :3]; return v / np.linalg.norm(v, axis=1)[:, None]
DIRS = _dirs()
def turn(joint, deg):
    p, a = np.array(joint["point"], float), np.array(joint["axis"], float); a /= np.linalg.norm(a); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K; return np.c_[R, p - R @ p]


def save(m, f):
    q = m.to_mesh(); V, T = np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts); a = np.zeros(len(T), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); a["v"] = V[T]
    f = pathlib.Path(f)
    if f.exists() and (o := np.fromfile(f, a.dtype, offset=84))["a"].any():      # paint areas of the old file: every triangle takes the area of the old surface next to it
        import trimesh; h = trimesh.Trimesh(o["v"].reshape(-1, 3), np.arange(3 * len(o)).reshape(-1, 3), process=False); a["a"] = o["a"][trimesh.proximity.closest_point(h, a["v"].astype(float).mean(1))[2]]
    t = f.with_suffix(".tmp"); t.write_bytes(bytes(80) + np.uint32(len(a)).tobytes() + a.tobytes()); os.replace(t, f)
    _, s, p = load_solid(f); assert s is not None and not p, (f.name, p); return s


def near(folder, p, r, skip=()):
    """{part: what of it lies within r of p}"""
    o = {}
    for f in sorted(pathlib.Path(folder).glob("*.stl")):
        if f.stem in skip: continue
        h = np.fromfile(f, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84)["v"].reshape(-1, 3)
        if (h.min(0) > np.asarray(p) + r).any() or (h.max(0) < np.asarray(p) - r).any(): continue
        q = load(f) ^ around(p, r)
        if q.volume() > 1e-4: o[f.stem] = q
    return o


def fill(m, skin, p, r, others, gap=.1):
    """what to add: ball round p inside the outer skin, clear of the others"""
    q = (ball(p, r) ^ skin) if skin is not None else ball(p, r)
    return q - add([grown(o ^ around(p, r + .5), gap) for o in others])


def sliver(m, p, R=1.5, beyond=.12, h=.05, keep=None):
    """what to take away near p: material that a ball of 0.6 mm cannot reach and that stands out more than 'beyond' over such balls. keep: solid that stays"""
    b = R + .8; lo = np.asarray(p, float) - b; n = int(np.ceil(2 * b / h)); V = np.zeros((n, n, n), bool); q = m ^ around(p, b + .1)
    for k in range(n):
        for c in q.slice(float(lo[2] + (k + .5) * h)).to_polygons():
            im = Image.new("1", (n, n)); ImageDraw.Draw(im).polygon([tuple(t) for t in ((np.asarray(c) - lo[:2]) / h - .5)], fill=1); V[k] ^= np.asarray(im)
    P = np.pad(V, 1, mode="edge"); core = nd.distance_transform_edt(P)[1:-1, 1:-1, 1:-1] * h >= .3; d = nd.distance_transform_edt(~core) * h - .3; T = V & (d > beyond)
    z, y, x = np.ogrid[:n, :n, :n]; T &= ((x + .5) * h - b) ** 2 + ((y + .5) * h - b) ** 2 + ((z + .5) * h - b) ** 2 < R * R
    if not T.any(): return Man()
    T = nd.binary_dilation(T, iterations=2) & (~V | (d > .03)); g = nd.gaussian_filter(np.pad(T, 2).astype(float), .8)
    v, f, *_ = measure.marching_cubes(g, .4); c = Man(mf.Mesh(((v[:, ::-1] - 2 + .5) * h + lo).astype(np.float32), f.astype(np.uint32)))
    if c.volume() < 0: c = Man(mf.Mesh(((v[:, ::-1] - 2 + .5) * h + lo).astype(np.float32), f[:, ::-1].astype(np.uint32)))
    return c if keep is None else c - keep


def largest(m, name, crumb=1.5):
    q = sorted(m.decompose(), key=lambda c: -c.volume()); assert len(q) == 1 or q[1].volume() < crumb, (name, [round(c.volume(), 2) for c in q[:4]]); return q[0]


def clear(m, other, poses, zone=None, gap=.335):
    """what to take from m so that 'other' in all poses (3x4 matrices, seen from m) stays 0.3 mm away; copies shifted by 'gap' leave small dents, hence a little more than 0.3. zone: box solid, only there"""
    o = []; b = bounds(m if zone is None else zone); w = m if zone is None else m ^ zone
    for M in poses:
        q = (other.transform(M) ^ box(b[0] - 1, b[1] + 1)).simplify(.01)
        if q.volume() < 1e-6 or w.min_gap(q, 1.) >= .301: continue
        e = bounds(q); w_ = w ^ box(e[0] - .5, e[1] + .5); c = add([q.translate(tuple(v * gap)) for v in (*DIRS, *DIRS * .5)]) ^ w_      # quick look: where they come close
        for k in (c.decompose() if c.volume() > 0 else []):
            e = bounds(k); f = (q ^ box(e[0] - .7, e[1] + .7)).simplify(.02); o.append(f.minkowski_sum(Man.sphere(.325, 12)) ^ box(e[0] - .3, e[1] + .3))      # there the full round shape, sharp edges and films too
    return add(o)
def gap(m, other, poses): return min(m.min_gap(other.transform(M), 1.) for M in poses)
def mirror(m): return m.mirror((1, 0, 0))


# ---------------------------------------------------------------- room of the split pegs: nothing is added there, nothing taken away
PEGS = json.loads((pathlib.Path(__file__).resolve().parent / "pegs.json").read_text(encoding="utf-8"))
def peg_room(p, r, part=None, wide=.17):
    """cylinders of the pegs near p; part: only those that belong to this part"""
    o = []
    for q in PEGS:
        a, d = np.array(q["p"]), np.array(q["d"]); t = np.clip((np.asarray(p) - a) @ d, 0, q["L"])
        if (part is None or q["part"] == part) and np.linalg.norm(a + t * d - p) < r + 3: x = np.cross(d, [0, 1, .3]); x /= np.linalg.norm(x); o.append(Man.cylinder(q["L"] + .45, q["r"] + wide, q["r"] + wide, 48).translate((0, 0, -.1)).transform(np.c_[x, np.cross(d, x), d, a]))
    return add(o)


def apply(m, part, op, skin, folder, bodies):
    """One repair [kind, point, radius] -> (what is added or None, what is cut or None)"""
    kind, p, r = op[:3]; p = np.array(p, float)
    if kind == "sliver": return None, sliver(m, p, r, keep=peg_room(p, r, part))
    if kind == "hull": skin = (m ^ around(p, r + .4)).hull()
    if kind == "rod":      # from p to op[3]
        z = np.array(op[3], float) - p; l = np.linalg.norm(z); z /= l; x = np.cross(z, [0, 1, .3]); x /= np.linalg.norm(x); return Man.cylinder(l, r, r, 64).transform(np.c_[x, np.cross(z, x), z, p]) - peg_room(p, r), None
    c = fill(m, skin, p, r, []) - peg_room(p, r)
    return c - add([grown(o ^ around(p, r + .5), .1 if bodies.get(n) == bodies.get(part) else .33) for n, o in near(folder, p, r + .5, (part,)).items()]), None

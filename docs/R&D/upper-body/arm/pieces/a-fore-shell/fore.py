"""Shared by a-fore-shell and a-fore-blade: surfaces of the forearm skin, solids, pegs. Frame L = wrist servo: u outward, v front, w up to the elbow, origin = wrist centre."""
import os, sys, json, math, pathlib, importlib.util
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ.setdefault(k, "2")
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; ARM = HERE.parents[1]; UB = ARM.parent
os.environ.setdefault("LSB_CACHE", str(UB.parents[2] / "env/cache/upper-body/lsb")); sys.path[:0] = [str(UB / "tools"), str(UB / "common"), str(UB)]
import numpy as np, manifold3d as mf, trimesh
_s = importlib.util.spec_from_file_location("skin_arm", UB / "skins/arm/build.py"); A = importlib.util.module_from_spec(_s); _s.loader.exec_module(A)
import kit
from kit import X, Y, Z, vmax, vmin, smax, clip
from wb import joints as W
GAP, T, EDGE = A.GAP, 1.1, 0.95                                       # gap between parts; shell; edge of a part that lies on a ledge
LEDGE = (1.05, 1.9)                                                    # depth of a ledge below the skin

_u, _w = np.array([-.8588, .2529, .4456]), np.array([.31028, -.43547, .84504]); _w = _w / np.linalg.norm(_w); _u = _u - _w * (_u @ _w); _u /= np.linalg.norm(_u); _v = np.cross(_w, _u); _v *= np.sign(_v[1])
L = np.eye(4); L[:3, 0], L[:3, 1], L[:3, 2], L[:3, 3] = _u, _v, _w, (-104.6, 8, 233); IL = np.linalg.inv(L)
def world(p): return np.asarray(p, float) @ L[:3, :3].T + L[:3, 3]
def direction(d): d = L[:3, :3] @ np.asarray(d, float); return (d / np.linalg.norm(d)).round(6).tolist()
def put(m, M=L): return m.transform(np.asarray(M, float)[:3])            # local solid -> world
add = W._add
def box(lo, hi): return put(W._box(lo, hi))
def cyl(p, k, r, z0, z1, r1=None): return put(put(W._cyl(r, z0, z1, r1, 64), axes(p, k)))
def axes(p, k, x=None):
    """4x4 in L: z = k, x near the given direction"""
    k = np.asarray(k, float) / np.linalg.norm(k); x = np.array([0, 0, 1.] if x is None and abs(k[2]) < .9 else [1., 0, 0] if x is None else x, float); x = x - k * (x @ k); x /= np.linalg.norm(x)
    M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(k, x), k, p; return M
def solid(f):
    m = trimesh.load(f, process=False); m.merge_vertices(); return mf.Manifold(mf.Mesh(m.vertices.astype(np.float32), m.faces.astype(np.uint32)))
def skin(n): return solid(UB / "skins/arm/stl" / f"{n}.stl")
def frame(n): return solid(ARM / "frame/stl" / f"{n}.stl")
def save(m, f):
    m = m.as_original().simplify(0.002); q = m.to_mesh(); t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], q.tri_verts, process=False); t.export(f); return m
def grown(m, r): return add(m, *[m.translate(tuple(r * c for c in d)) for d in np.r_[np.eye(3), -np.eye(3), np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) / 3 ** .5]])
def largest(m, crumb=.6):
    """drops loose crumbs, says so when one is larger"""
    q = sorted(m.decompose(), key=lambda s: -s.volume())
    if len(q) > 1 and q[1].volume() > crumb: print("   LOOSE", [round(s.volume(), 2) for s in q[1:5]], [np.round(IL @ [*np.mean(np.array(s.bounding_box()).reshape(2, 3), 0), 1], 1)[:3].tolist() for s in q[1:5]])
    return q[0]


b = A.bases(); FE, CF, ZF = A.FE, A.CF, A.ZF; S = A.limb(b["RF"], FE, CF, ZF)
rho = A.nd.gaussian_filter1d(np.array([np.mean(b["RF"][:, j]) for j in range(len(ZF))]), 3)
area = lambda q, m, r=1.0: A.on_limb(A.limb_poly(q, rho, ZF, m, r), FE, CF, rho, ZF, m)
WHITE, FRONT, STRIP, WINDOW = area(A.FR, -112, 1.0), area(A.FP, 62, .9), area(A.FS, 40, 1.0), A.on_limb(A.limb_poly(A.VENT, rho, ZF, 20, 2.3), FE, CF, rho, ZF, 20)      # negative inside each outline, mm
FOLD = A.fold(A.FOLDF, FE, CF, rho, ZF, -90)                                 # > 0 inner half, < 0 outer half
_x, _y, H = kit.local(FE); ANG = kit.atan2d(_y - CF[1], _x - CF[0])
LO, HI = [-122, -47, 222], [-66, 24, 330]
def mesh(pitch=.25, **e):
    """expressions -> world solids"""
    M = kit.build([kit.Part(n, "black", "arm", f, LO, HI, link="forearm", ref="", min_mm3=.3) for n, f in e.items()], pitch); return {n: mf.Manifold(mf.Mesh(m.v.astype(np.float32), m.t.astype(np.uint32))) for n, m in M.items()}
def slab(d0, d1): return vmax(S + d0, -(S + d1))                             # between two depths below the skin
def depth(p): return kit.ev(S, world(np.atleast_2d(p)))


def seat(p, k, t=T, r=2.4, gap=.1):
    """point on the line p + s*k where a disc of radius r is just free of a shell of thickness t"""
    M = axes(p, k); a = np.linspace(0, 2 * np.pi, 13)[:-1]; o = [M[:3, 3], *(M[:3, 3] + r * (math.cos(q) * M[:3, 0] + math.sin(q) * M[:3, 1]) for q in a)]; s = np.arange(-12, 12, .05)
    D = np.max([depth(q + s[:, None] * M[:3, 2]) for q in o], 0); i = np.nonzero(D > -(t + gap))[0]; i = i[i < np.argmin(D)]
    return M[:3, 3] + s[(i[-1] + 1) if len(i) else 0] * M[:3, 2]


PEGS = []                                                                       # for the measurement on the saved files
def peg(part, core, p, k, length=4., d=2., catch=.12, x=None, plain=False, r=2.3, reach=6., t=T, face=None):
    """Peg from the shell into the frame. p: point on its axis, k: way in, in L. -> dict(peg = for the shell, boss, hole = for the frame, snap)"""
    f = seat(p, k, t, r + .1) if face is None else np.asarray(face, float); M = axes(f, k, x); G = L @ M; j = W._split_peg(G, d, length, catch, False)
    up = core ^ put(put(W._cyl(d / 2 + .5, -7, -.05), M)); body = put(put(add(W._cyl(d / 2, -1, length - .3), W._cyl(d / 2, length - .3, length, d / 2 - .3)), M)) if plain else j.plug
    hole = add(put(put(W._cyl(d / 2 + .05, -.01, length + .3), M)) if plain else j.socket_cut, put(put(W._cyl(r + .05, -7, 0), M)))      # nothing stands beside the root
    o = dict(peg=add(up, body), boss=put(put(W._cyl(r, 0, reach), M)), hole=hole, face=f)
    if not plain:
        o["snap"] = dict(part=part, hook="split peg", bend_mm=round(W._deflection(d / 2, catch), 2), strain_percent=round(j.strain, 2))
        PEGS.append(dict(part=part, hook=f"{part} {np.round(f, 1).tolist()}", p=G[:3, 3].tolist(), d=G[:3, 2].tolist(), side=G[:3, 1].tolist(), reach=d / 2 + catch + .15, catch=catch, root=.3, L=length - 1.1, strain=round(j.strain, 2)))
    return o


# ---------------------------------------------------------------- second support of the blade: post with a T head on the outer wall of the wrist cradle; foot of the cuff on the bar
_a = IL[:3, :3] @ [.02, -.411, .912]; _a /= np.linalg.norm(_a); _e = np.array([.67, -.742, 0]); _e -= (_e @ _a) * _a; _e /= np.linalg.norm(_e)
B = np.eye(4); B[:3, 0], B[:3, 1], B[:3, 2], B[:3, 3] = np.cross(_a, _e), _e, _a, (18.9, -8, 47)      # s across, e outward into the blade, t = way of the blade
SLIDE = 8.2                                                              # the blade goes up this far before it comes off
NECK, HEAD, FACE, WALL = (-1.9, 1.3), (-3.0, 2.4), 3.4, 1.5                 # s of neck and head; e of the flat seat in the blade; its wall
POST_T = (-2.25, 2.25)
def bbox(s, e, t): return put(W._box((s[0], e[0], t[0]), (s[1], e[1], t[1])), L @ B)
def post():
    wall = mf.Manifold.batch_hull([box((17.4, -8.35, 44.2), (20.3, -7.9, 49.0)), box((19.0, -8.0, 44.4), (20.3, -4.2, 49.0)), bbox((NECK[0] - .5, NECK[1] + .3), (.9, 1.6), POST_T)])
    head = mf.Manifold.batch_hull([bbox(HEAD, (FACE + WALL + .1, FACE + WALL + 1.1), (POST_T[0], POST_T[1])), bbox((HEAD[0] + .4, HEAD[1] - .4), (FACE + WALL + 1.1, FACE + WALL + 1.5), (POST_T[0] + .4, POST_T[1] - .4))])
    return add(wall, bbox(NECK, (0, FACE + WALL + .2), POST_T), bbox((NECK[0] - .5, NECK[1] + .3), (1.0, FACE - .1), POST_T), head) - box((10, -20, 40), (17.5, 0, 60))      # the servo passes at u < 17.4
def post_room(gap=.25):
    """way of the outer half past the post: the post drawn out along +v"""
    q = [bbox((NECK[0] - .5 - gap, NECK[1] + .3 + gap), (.2, FACE), (POST_T[0] - gap, POST_T[1] + gap)), bbox((HEAD[0] - gap, HEAD[1] + gap), (FACE + WALL, FACE + WALL + 1.6 + gap), (POST_T[0] - gap, POST_T[1] + gap))]
    return add(*[mf.Manifold.batch_hull([m, m.translate(tuple(L[:3, 1] * 9))]) for m in q])
def foot(): return add(box((9.9, -4.2, 3.2), (11.3, 1.9, 8.5)))

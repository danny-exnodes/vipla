"""Shared by the t-back-* pieces: expressions of the torso skins, solids from expressions, posts, split pegs. World mm, left side."""
import importlib.util, json, os, pathlib, sys
PIECES = pathlib.Path(__file__).resolve().parents[1]; UB = PIECES.parents[1]; ROOT = UB.parents[2]
os.environ.setdefault("LSB_CACHE", str(ROOT / "env/cache/upper-body/lsb")); os.environ.setdefault("NUMBA_NUM_THREADS", "2")
sys.dont_write_bytecode = True
sys.path[:0] = [str(UB / "skins/torso"), str(UB / "tools"), str(UB / "contract"), str(UB / "common"), str(UB)]
import numpy as np, trimesh
_s = importlib.util.spec_from_file_location("torso_skins", UB / "skins/torso/build.py"); S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
import kit, lib, joints as J
from kit import Part, X, Y, Z, clip, ev, hypot, smax, vmax, vmin
mf = lib.mf; W = J.W; OUT = ROOT / "env/cache/upper-body/t-back"
add = lambda *m: mf.Manifold.batch_boolean(list(m), mf.OpType.Add)
load = lib.load
# region of the collar: the same lines as in torso() of skins/torso/build.py, where they are local
_t = [(-6.5, -38.5, 397), (-9.5, -36.5, 398.8), (-13, -33, 402.6), (-17.5, -29, 405), (-22.5, -26, 405.2)]
_l = S.outline(_t, S.CROWN, [S.CROWN[-1], (-46, -5, 399), S.COLLAR_FRONT[-1]], S.COLLAR_FRONT[::-1])
RCOLLAR = S.region(np.r_[_l, [(-10, 24, 390)], [(10, 24, 390)], S.cross(_l[::-1])], (0, -6, 372), (0, -.25, 1), 1.2)
def skin(n): return load(UB / f"skins/torso/stl/{n}.stl")
def frame(n): return load(UB / f"torso/frame/stl/{n}.stl")
def solid(e, lo, hi, pitch=.25):
    m = next(iter(kit.build([Part("x", "white", "torso", e, lo, hi, link="chest", ref="")], pitch, quiet=True).values()))
    return mf.Manifold(mf.Mesh(m.v, m.t.astype(np.uint32))).simplify(.004)
def biggest(g, crumbs=.3):
    d = sorted(g.decompose(), key=lambda q: -q.volume()); rest = [q.volume() for q in d[1:]]
    assert not rest or max(rest) < crumbs, ("falls apart", rest[:5]); return d[0]
def save(g, f):
    q = g.to_mesh(); t = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False); t.export(f); assert g.status() == mf.Error.NoError; return g


def way(o, d, side):
    """4x4: z = the way the plug goes in (d), x = the way the halves bend (side)."""
    d, s = np.asarray(d, float), np.asarray(side, float); d = d / np.linalg.norm(d); s = s - d * (s @ d); s /= np.linalg.norm(s); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = s, np.cross(d, s), d, o; return M
def rod(a, b, r, r2=None, n=48):
    a, b = np.asarray(a, float), np.asarray(b, float); u = b - a; L = float(np.linalg.norm(u)); return mf.Manifold.cylinder(L, r, r if r2 is None else r2, n).transform(way(a, u, (.31, .52, .77))[:3])
def bar(a, b, r):
    """Round bar with ball ends."""
    return mf.Manifold.batch_hull([mf.Manifold.sphere(r, 40).translate(tuple(map(float, p))) for p in (a, b)])
def known(*names):
    """Those of the part names that some piece of the torso has already declared (assemble.py refuses a step that names others)."""
    have = {p["name"] for f in PIECES.glob("*/piece.json") for p in json.loads(f.read_text(encoding="utf-8")).get("parts", [])}; return [n for n in names if n in have]
class Peg:
    """Split peg d 2.0 x 4 of the common library. o = middle of the contact plane, d = way in, side = the way its halves bend, back = length of the round foot behind the contact plane."""
    def __init__(s, part, into, o, d, side, dia=2.0, length=4.0, catch=.12):
        s.part, s.into, s.o, s.d, s.dia, s.length = part, into, np.asarray(o, float), np.asarray(d, float) / np.linalg.norm(d), dia, length; s.M = way(o, d, side); j = s.j = W.split_peg(s.M, dia, length, catch)
        s.entry = dict(part=part, hook=f"split peg into {into}", p=s.M[:3, 3].tolist(), d=s.M[:3, 2].tolist(), side=s.M[:3, 1].tolist(), reach=dia / 2 + catch - .05 + .05 + .15, catch=catch, root=.3, L=length - 1.1, strain=round(j.strain, 2)); s.bend = round(W._deflection(dia / 2, catch), 2)
    def foot(s, back, r=1.7): return rod(s.o - s.d * back, s.o, r)
    def post(s, length, r=2.0): return rod(s.o + s.d * .02, s.o + s.d * length, r)
def snap(part, pegs, into):
    q = pegs[0]; return dict(part=part, hook=f"split pegs ({len(pegs)})", bend_mm=q.bend, strain_percent=round(q.j.strain, 2), overlap_between=[[part, into]])
def measure(pegs, folder):
    """Free length and strain of the pegs in the saved STL files (../../../../shin-halves/final/peg_length.py)."""
    sys.path.insert(0, str(UB.parent / "shin-halves/final")); import peg_length
    for q in peg_length.measured([dict(p.entry) for p in pegs], pathlib.Path(folder)): print(f"  peg {q['part']}: free {q['free_length_mm']} mm (design {q['L']:.1f}), strain {q['strain']} %")
def check_thin(g, n, limit=.6):
    """Places thinner than 0.6 mm (ball test of shin-halves)."""
    sys.path.insert(0, str(UB.parent / "shin-halves/final")); from thin import thin
    o = [q for q in thin(g, limit) if q[2] > .05]; print(f"  thin {n}: {len(o)} places", [(np.round(q[0], 1).tolist(), round(q[1], 2), round(q[2], 2)) for q in o[:12]]); return o

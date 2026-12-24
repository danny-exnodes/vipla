"""Helpers of the pieces a-upper-*: skins of skins/arm/build.py as expressions, frame solids, swept room as a distance field, pegs."""
import importlib.util, json, math, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ.setdefault(k, "2")
sys.dont_write_bytecode = True
UB = pathlib.Path(__file__).resolve().parents[3]; TMP = UB.parents[2] / "env/cache/upper-body/a-upper"; TMP.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(UB / "tools"), str(UB / "contract"), str(UB / "common"), str(UB.parent / "leg-snap/build")]
import numpy as np, manifold3d as mf, scipy.ndimage as nd
from PIL import Image, ImageDraw
import lib as L, joints as J, pegs, score
_s = importlib.util.spec_from_file_location("armskin", UB / "skins/arm/build.py"); SK = importlib.util.module_from_spec(_s); sys.modules["armskin"] = SK; _s.loader.exec_module(SK)
kit = SK.kit; X, Y, Z, vmax, vmin, smax = kit.X, kit.Y, kit.Z, kit.vmax, kit.vmin, kit.smax
KIN = L.read(UB / "arm/frame/kinematics.json"); BODY = {p: b for b, d in KIN["bodies"].items() for p in d["parts"]}; add = L.add


def frame(names, tol=0.01): return {n: L.load(UB / f"arm/frame/stl/{n}.stl", tol) for n in names}
def body(b, skip=()): return [n for n in KIN["bodies"][b]["parts"] if n not in skip]
def rot(j, a): q = KIN["joints"][j]; return L.rot(q["point"], q["axis"], float(a))
def turned(m, j, angles): return add([L.put(m, rot(j, a)) for a in angles])


def sdf(m, lo, hi, h=0.25):
    """Signed distance (minus inside) to a solid on a grid, as an expression and as an array. Error up to half a cell."""
    n = [int(math.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi)]; G = np.zeros(n, bool); s = 4
    for k in range(n[2]):
        im = Image.new("1", (n[0] * s, n[1] * s)); d = ImageDraw.Draw(im)
        P = [np.asarray(p, float) for p in m.slice(lo[2] + k * h).to_polygons()]; A = [(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() for p in P]
        for i in sorted(range(len(P)), key=lambda i: -abs(A[i])): d.polygon([(((x - lo[0]) / h + .5) * s - .5, ((y - lo[1]) / h + .5) * s - .5) for x, y in P[i]], fill=1 if A[i] > 0 else 0)
        G[:, :, k] = np.asarray(im, np.uint8).reshape(n[1], s, n[0], s).sum((1, 3)).T * 2 >= s * s
    F = ((nd.distance_transform_edt(~G) - .5 * ~G) - (nd.distance_transform_edt(G) - .5 * G)) * h
    return F.astype(np.float32)
def field(F, lo, h=0.25): return kit.grid3(X, Y, Z, kit.Tab(np.asarray(lo, float), (h,) * 3, F))


def solid(e, lo, hi, pitch=0.2, min_mm3=1.0):
    """Expression -> closed solid on the 0.2 mm grid of the skins (same box corner, so the outer surface is the same)."""
    m = kit.build([kit.Part("t", "white", "arm", e, lo, hi, min_mm3=min_mm3)], pitch, quiet=True)["t"]; return mf.Manifold(mf.Mesh(np.asarray(m.v, np.float32), np.asarray(m.t, np.uint32)))
def cached(key, f):
    p = TMP / f"{key}.npy"
    if not p.exists(): np.save(p, f())
    return np.load(p)
def shaded(S, path, views=("full", "side2", "back"), zoom=2.2, crops=None, concept=True):
    """S: name -> (solid, colour). Pictures from the concept cameras beside the concept."""
    M = []
    for n, (m, c) in S.items(): q = m.to_mesh(); M.append(kit.Mesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts).astype(np.int32), 1, name=n, colour=c, zone="arm", link="", ref=""))
    crops = crops or {"full": (270, 180, 480, 460), "side2": (530, 180, 750, 480), "back": (330, 190, 520, 460)}; T = []
    for v in views: T += ([SK.concept(v, crops[v], zoom)] if concept else []) + [SK.shot(M, v, crops[v], zoom)]
    o = Image.new("RGB", (sum(t.width + 4 for t in T), max(t.height for t in T))); x = 0
    for t in T: o.paste(t, (x, 0)); x += t.width + 4
    o.save(path)


# ---------------------------------------------------------------- pegs
def split_peg(p, way, side, d=2.0, length=4.0, catch=0.12, part=""):
    """Split peg of the common library: p = middle of the contact face, way = plug direction, side = direction square to the bending. -> plug, hole, entry for peg_length.py"""
    z = L.unit(way); y = np.asarray(side, float); y = L.unit(y - (y @ z) * z); F = np.eye(4); F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = np.cross(y, z), y, z, p
    j = J.W.split_peg(F, d, length, catch)
    return j.plug, j.socket_cut, dict(part=part, hook="split peg", p=list(map(float, p)), d=z.tolist(), side=y.tolist(), reach=d / 2 + catch + .15, catch=catch, root=.3, L=length - 1.1, strain=round(j.strain, 2), bend=round(J.W._deflection(d / 2, catch), 2))
def rod(p, q, r, n=64):
    p, q = np.asarray(p, float), np.asarray(q, float); z = q - p; l = np.linalg.norm(z); z /= l; x = L.unit(np.cross(z, [0, 1, .3])); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, p
    return L.put(mf.Manifold.cylinder(l, r, r, n), M)
_p = importlib.util.spec_from_file_location("peg_length", UB.parent / "shin-halves/final/peg_length.py"); PL = importlib.util.module_from_spec(_p); _p.loader.exec_module(PL)
def measured(E, folder): return PL.measured(E, pathlib.Path(folder))
def main_body(m, floor=1.0):
    c = sorted(m.decompose(), key=lambda q: -q.volume()); assert not c[1:] or c[1].volume() < floor, [round(q.volume(), 2) for q in c[:4]]; return c[0]
def write(folder, solids, doc):
    for n, m in solids.items(): assert m.status() == mf.Error.NoError and not m.is_empty(), n; L.save(m, pathlib.Path(folder) / f"{n}.stl")
    (pathlib.Path(folder) / "piece.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")

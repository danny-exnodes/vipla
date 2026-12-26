"""Shared by the build scripts of h-helmet-*: outer shapes, fields of the head skins, pegs, files. World mm."""
import importlib.util, json, os, pathlib, sys
sys.dont_write_bytecode = True
for k in ("NUMBA_NUM_THREADS", "RAYON_NUM_THREADS", "OMP_NUM_THREADS", "TBB_NUM_THREADS"): os.environ[k] = "2"
PIECES = pathlib.Path(__file__).resolve().parents[1]; UB = PIECES.parents[1]
sys.path[:0] = [str(UB / "skins/head"), str(UB / "common"), str(UB / "../shin-halves/final")]
import numpy as np
import manifold3d as mf
_s = importlib.util.spec_from_file_location("headskin", UB / "skins/head/build.py"); S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
import joints as J
import peg_length
K, W, G, X, Y, Z = S.K, J.W, S.G, S.X, S.Y, S.Z
SKIN, FRAME = UB / "skins/head/alt/stl", UB / "head/frame/stl"
from kit import clip, vmax, vmin, hypot, smax                   # noqa: E402


def solid(m): return mf.Manifold(mf.Mesh(np.asarray(m.v, np.float32), np.asarray(m.t, np.uint32)))
def load(f): return solid(K.Mesh(*K.read_stl(f)))
def skin(n): return load(SKIN / f"{n}.stl")
def frame(n): return load(FRAME / f"{n}.stl")
def keep():
    """Room the neck needs seen from the head: cheeks (head/build/frame.py) and covers (h-face-neck/build.py) over the whole nod, 0.3 mm larger."""
    return load(UB / "head/build/keepout-neck.stl") + load(UB / "head/build/keepout-cover.stl")
def field(e, lo, hi, pitch=0.25, sigma=0.4, least=0.3):
    """Mesh of an expression (negative = inside). Halved: the mesher skips blocks if the slope is above 1.6."""
    return solid(K.build([K.Part("q", "white", "head", e * 0.5, lo, hi, ref="", sigma=sigma, min_mm3=least)], pitch, quiet=True)["q"])
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def axes(p, way, side):
    """4x4: z = way, x = side made square to it, origin p."""
    z = unit(way); x = unit(np.asarray(side, float) - (np.asarray(side, float) @ z) * z); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, p; return M
def rod(p, way, r, a, b, n=48, r1=None):
    """Cylinder along 'way' from a to b mm past p."""
    return mf.Manifold.cylinder(b - a, r, r if r1 is None else r1, n).translate((0, 0, a)).transform(axes(p, way, (0.31, 0.7, 0.64))[:3])
def block(p, way, side, lo, hi): return J.box(lo, hi).transform(axes(p, way, side)[:3])
def add(*m): return J.add(*m)


class Pegs:
    """Split pegs of one part: entries for peg_length.py, plugs, holes, bent plugs."""
    def __init__(s, part): s.part, s.q, s.plug, s.hole, s.bent = part, [], [], [], []
    def split(s, p, way, side, d=2.0, L=4.0, catch=.12):
        j = W.split_peg(axes(p, way, side), d, L, catch); s.plug.append(j.plug); s.hole.append(j.socket_cut); s.bent.append(j.bent)
        s.q.append(dict(part=s.part, hook="split peg", p=list(map(float, p)), d=unit(way).tolist(), side=axes(p, way, side)[:3, 1].tolist(), reach=d / 2 + catch + .15, catch=catch, root=.3, L=L - 1.1, strain=round(j.strain, 2), bend=round(W._deflection(d / 2, catch), 2)))
        return s
    def plain(s, p, way, d, L, air=.05):
        s.plug.append(add(rod(p, way, d / 2, -.6, L - .3), rod(p, way, d / 2, L - .3, L, r1=d / 2 - .3))); s.hole.append(rod(p, way, d / 2 + air, -.01, L + .3)); return s
    def snap(s, folder):
        """Entries for build-order, with the strain measured on the saved STL."""
        q = peg_length.measured([dict(e) for e in s.q], folder); print("  ", s.part, [(e["free_length_mm"], e["strain"]) for e in q])
        return [dict(part=s.part, hook=f"split pegs ({len(q)})", bend_mm=max(e["bend"] for e in q), strain_percent=max(e["strain"] for e in q), free_length_mm=[e["free_length_mm"] for e in q])] if q else []


def largest(g, keep=0.05):
    """Without loose crumbs; says so when something bigger falls off."""
    b = sorted(g.decompose(), key=lambda q: -q.volume())
    if len(b) > 1: print("   loose bodies dropped, mm3:", [round(q.volume(), 3) for q in b[1:]][:8])
    return b[0]
def trim(g, spots, size=1.8, limit=0.6, beyond=0.28, h=0.08):
    """Takes knife edges away that the cuts leave near the given places: what a ball of 0.6 mm cannot reach, in hulls of 0.8 mm."""
    from thin import grid
    from scipy import ndimage as ndi
    off = []
    for p in np.asarray(spots, float):
        V, lo = grid(g ^ J.box(p - size - 1, p + size + 1), h); core = ndi.distance_transform_edt(V) * h >= limit / 2
        T = V & (ndi.distance_transform_edt(~core) * h - limit / 2 > beyond); q = lo + (np.argwhere(T)[:, ::-1] + .5) * h; q = q[(abs(q - p) < size).all(1)]
        for c in np.unique(np.floor(q / 0.8), axis=0):
            w = q[(np.floor(q / 0.8) == c).all(1)]; off.append(mf.Manifold.hull_points(np.concatenate([w + np.array(d) * 0.07 for d in np.ndindex(2, 2, 2)] + [w - np.array(d) * 0.07 for d in np.ndindex(2, 2, 2)])))
    o = g - add(*off) if off else g; print(f"   knife edges taken off: {g.volume() - o.volume():.2f} mm3"); return o
def save(folder, name, g):
    m = g.to_mesh(); K.save({name: K.Mesh(m.vert_properties[:, :3], m.tri_verts.astype(np.int32), name=name, colour="white", zone="head", link="", ref="")}, folder / "_t"); (folder / "_t" / f"{name}.stl").replace(folder / f"{name}.stl")
    [f.unlink() for f in (folder / "_t").iterdir()]; (folder / "_t").rmdir()
def area_budget(name, g, ref=None):
    """Volume, mass and the limit of the contract: outer surface x 2.88 mm (outer surface taken as skin volume / 2.5)."""
    print(f"   {name}: {g.volume():.0f} mm3, {g.volume() * 1.15e-3:.2f} g" + (f"; mean thickness {g.volume() / (ref.volume() / 2.4):.2f} mm" if ref else ""))
def way_test(name, g, others, d, far=60.0, start=0.1):
    """Overlap on the way out: last 2 mm in 0.1 mm steps, then coarser."""
    d = unit(d); worst = {}
    for s in [0, *np.arange(start, 2.01, .1), *np.arange(2.5, 12, .5), *np.arange(12, far, 1.5)]:
        q = g.translate(tuple(d * s)); b = q.bounding_box()
        for n, o in others.items():
            c = o.bounding_box()
            if any(b[i] > c[i + 3] or c[i] > b[i + 3] for i in range(3)): continue
            v = (q ^ o).volume()
            if v > .005: worst.setdefault(n, []).append((round(float(s), 1), round(v, 2)))
    print(f"   way out {name}:", {n: (len(w), w[:3], max(w, key=lambda q: q[1])) for n, w in worst.items()} or "free")
    for n, w in worst.items():
        m = max(w, key=lambda q: q[1])[0]
        for q in sorted((g.translate(tuple(d * m)) ^ others[n]).decompose(), key=lambda q: -q.volume())[:4]: print(f"      {n} at {m} mm: {q.volume():.2f} mm3", np.round(q.bounding_box(), 1).tolist())
    return worst
def piece(folder, finished, parts, edits, steps, press=()):
    (folder / "piece.json").write_text(json.dumps(dict(finished=finished, parts=parts, frame_edits=edits, press_fits=list(press), steps=steps), indent=1), encoding="utf-8")

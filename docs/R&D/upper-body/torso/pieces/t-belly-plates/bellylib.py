"""Helpers of the t-belly pieces: skins to shells, pegs with their bosses, saving, measuring. World mm, left side x < 0. Computer model only, nothing printed."""
import ctypes, json, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ.setdefault(k, "2")
sys.dont_write_bytecode = True
UB = pathlib.Path(__file__).resolve().parents[3]; ROOT = UB.parents[2]; PIECES = UB / "torso/pieces"
sys.path[:0] = [str(UB / "common"), str(UB.parent / "shin-halves/final")]
import manifold3d as mf, numpy as np, trimesh, joints as J, peg_length
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
if sys.platform == "win32": ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
add, box = J.add, J.box
SKIN, FRAME, LOW = UB / "skins/torso/stl", UB / "torso/frame/stl", UB.parent / "lower-body/out/stl"


def load(f):
    m = trimesh.load(f, process=False); m.merge_vertices(); return mf.Manifold(mf.Mesh(m.vertices.astype(np.float32), m.faces.astype(np.uint32)))
def tm(m): q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def bar(p, q, r, r1=None, n=48):
    """Round bar from p to q."""
    p, q = np.asarray(p, float), np.asarray(q, float); z = unit(q - p); x = unit(np.cross(z, [0, 0, 1.] if abs(z[2]) < .9 else [1., 0, 0])); M = np.c_[x, np.cross(z, x), z, p]
    return mf.Manifold.cylinder(float(np.linalg.norm(q - p)), r, r if r1 is None else r1, n).transform(M)
def biggest(m): return max(m.decompose(), key=lambda q: q.volume())


def outer_points(lump, centre, low=-.45, per=40):
    """Points on the visible side of a skin: all faces that do not look back to the vertical axis at centre (x, y)."""
    t = tm(lump); d = t.triangles_center - [*centre, 0]; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1)[:, None]; k = np.einsum("ij,ij->i", t.face_normals, d) > low
    return trimesh.sample.sample_surface(t.submesh([np.where(k)[0]], append=True), int(t.area_faces[k].sum() * per), seed=1)[0]
def far_from(P, t, lo, hi, h=.3):
    """Solid of all places in the box that are more than t away from the points P."""
    ax = [np.arange(a - 2 * h, b + 2.01 * h, h) for a, b in zip(lo, hi)]; g = np.stack(np.meshgrid(*ax, indexing="ij"), -1); d = np.minimum(cKDTree(P).query(g.reshape(-1, 3), workers=2, distance_upper_bound=t + 2)[0], t + 2).reshape(g.shape[:3]) - t
    for a in range(3): s = [slice(None)] * 3; s[a] = [0, -1]; d[tuple(s)] = -.1
    v, f, *_ = marching_cubes(d, 0.); v = v * h + [a[0] for a in ax]; m = mf.Manifold(mf.Mesh(v.astype(np.float32), f.astype(np.uint32)))
    return (m if m.volume() > 0 else mf.Manifold(mf.Mesh(v.astype(np.float32), f[:, ::-1].astype(np.uint32)))).simplify(.01)
def shell(lump, centre, t=1.1, low=-.45, extra=None):
    """Shell of thickness t under the visible side; the outer surface keeps its triangles."""
    f = ROOT / f"env/cache/upper-body/t-belly/shell-{hash((round(lump.volume(), 3), t, low, *centre)):x}.npz"      # remembered: the distances take a minute
    if f.exists(): q = np.load(f); return mf.Manifold(mf.Mesh(q["v"], q["t"])), q["P"]
    P = outer_points(lump, centre, low); b = np.array(lump.bounding_box()).reshape(2, 3); s = lump - far_from(P, t, b[0] - .5, b[1] + .5); q = s.to_mesh(); np.savez(f, v=np.asarray(q.vert_properties)[:, :3], t=np.asarray(q.tri_verts), P=P); return s, P


def peg(p, way, side, d=2., length=4., catch=.12):
    """Split peg: p = place on the face it grows from, way = plug direction, side = direction in which the halves bend."""
    z = unit(way); x = np.asarray(side, float); x = unit(x - z * (x @ z)); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, p
    j = J.W.split_peg(M, d, length, catch); bend = round(J.W._deflection(d / 2, catch), 3)
    e = dict(hook="split peg", p=list(map(float, p)), d=z.tolist(), side=np.cross(z, x).tolist(), reach=d / 2 + catch + .15, catch=catch, root=.3, L=length - 1.1, strain=round(j.strain, 2), bend=bend)
    return j.plug, j.socket_cut, e


def write_stl(m, f):
    """Binary STL that stays closed when a reader joins equal corners: corners of two sheets that fall on the same 32 bit place are moved apart by 0.0005 mm."""
    q = m.to_mesh(); v = np.array(q.vert_properties, np.float32)[:, :3]; _, i, n = np.unique(v, axis=0, return_index=True, return_counts=True); k = np.setdiff1d(np.arange(len(v)), i); v[k] += np.random.default_rng(1).uniform(-5e-4, 5e-4, (len(k), 3)).astype(np.float32)
    trimesh.Trimesh(v, np.asarray(q.tri_verts), process=False).export(f); assert trimesh.load(f).is_watertight, f; return len(q.tri_verts)
def save(folder, name, m):
    """One closed body; crumbs are dropped."""
    m = m.simplify(.004); big = biggest(m); lost = m.volume() - big.volume(); assert lost < 5, (name, lost); n = write_stl(big, folder / f"{name}.stl")
    print(f"  {name}: {big.volume():.0f} mm3 = {big.volume() * 1.15e-3:.2f} g, {n} faces" + (f", dropped {lost:.2f} mm3" if lost > 1e-3 else "")); return big
def kept(P, m, name):
    """How exactly the visible side was kept: distance of its points to the saved part."""
    d = trimesh.proximity.closest_point(tm(m), P[:: max(1, len(P) // 6000)])[1]; Q = P[:: max(1, len(P) // 6000)]
    print(f"  {name}: visible side within 0.05 mm at {(d < .05).mean() * 100:.1f} %, elsewhere cut on purpose; largest cut depth {d.max():.2f} mm" + (f" near {Q[d.argmax()].round(1)}" if d.max() > .05 else "")); return d
def thin(m, name, least=.6, n=20000):
    """Wall thickness by rays inward from n points; prints the share under 'least' and where."""
    t = tm(m); p, f = trimesh.sample.sample_surface(t, n, seed=2); nn = t.face_normals[f]
    hit, ray, _ = t.ray.intersects_location(p - nn * 1e-3, -nn, multiple_hits=False); d = np.full(n, np.inf); d[ray] = np.linalg.norm(hit - p[ray], axis=1); b = d < least - .02
    print(f"  {name}: walls under {least}: {b.mean() * 100:.2f} % of the surface" + (f", box {p[b].min(0).round(1)} to {p[b].max(0).round(1)}" if b.any() else "")); return p[b], d[b]
def pegs_measured(folder, entries):
    """Free length and strain of the pegs on the saved STL."""
    for q in peg_length.measured(entries, folder): print(f"  peg of {q['part']} at {np.round(q['p'], 1)}: free {q['free_length_mm']} mm, strain {q['strain']} %")
    return entries
def snap(part, host, entries): return dict(part=part, hook=f"{len(entries)} split pegs", bend_mm=.1, strain_percent=max(e["strain"] for e in entries), overlap_between=[[part, host]])
def write(folder, piece): (folder / "piece.json").write_text(json.dumps(piece, indent=1), encoding="utf-8")
def save_tool(folder, name, m): write_stl(m.simplify(.004), folder / f"{name}.stl")


# ---------------------------------------------------------------- plates that look to the front (+y)
def prism_y(p, y0, y1):
    """Outline in (x, z) along y."""
    c = mf.CrossSection([np.asarray(p, float)]); c = c if c.area() > 1e-6 else mf.CrossSection([np.asarray(p, float)[::-1]]); return c.extrude(y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, 1, y0], [0, 1, 0, 0.]]))
def back_at(m, x, z): h = tm(m).ray.intersects_location([[x, -60, z]], [[0, 1., 0]], multiple_hits=False)[0]; return h[0, 1] if len(h) else -np.inf
def pad_y(lump, x, z, y, r):
    """Pad of radius r from the plane y into the shell of a plate."""
    b = max(back_at(lump, x + a * r, z + c * r) for a, c in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))); return add(bar((x, y, z), (x, b + .02, z), r), bar((x, y, z), (x, 60, z), r) ^ lump)
def edge(m, xs, up): return np.array([(m ^ box((x - .15, -60, 0), (x + .15, 60, 500))).bounding_box()[5 if up else 2] for x in xs])
def sheet(xs, zs, y0, y1):
    """Closed sheet between two height fields y0 < y1 over the grid (x, z)."""
    n, m = len(xs), len(zs); X, Z = np.meshgrid(xs, zs, indexing="ij"); v = np.r_[np.c_[X.ravel(), y0.ravel(), Z.ravel()], np.c_[X.ravel(), y1.ravel(), Z.ravel()]].astype(np.float32); I = np.arange(n * m).reshape(n, m); k = n * m
    a, b, c, d = (q.ravel() for q in (I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:])); f = [np.c_[a, b, c], np.c_[a, c, d], np.c_[a, c, b] + k, np.c_[a, d, c] + k]
    r = np.r_[I[:, 0], I[-1, 1:], I[-2::-1, -1], I[0, -2:0:-1]]; s = np.roll(r, -1); f += [np.c_[s, r, r + k], np.c_[s, r + k, s + k]]; f = np.concatenate(f).astype(np.uint32)
    o = mf.Manifold(mf.Mesh(v, f)); assert o.status() == mf.Error.NoError, o.status(); return o if o.volume() > 0 else mf.Manifold(mf.Mesh(v, f[:, ::-1]))


BALL = np.r_[np.eye(3), -np.eye(3), np.array(list(np.ndindex(2, 2, 2))) * 1.1547 - .57735]
def grown(m, r): m = m.simplify(.02); return add(*[m.translate([float(v) for v in d]) for d in BALL * r])
def no_knife(m, lo, hi, r=.29):
    """Takes away inside the box what is thinner than 2 r."""
    q = m ^ box(np.subtract(lo, 1), np.add(hi, 1)); w = q.simplify(.03); e = mf.Manifold.batch_boolean([w.translate([float(v) for v in d]) for d in BALL * r], mf.OpType.Intersect); return add(m - box(lo, hi), q ^ grown(e, r * 1.02) ^ box(np.subtract(lo, .02), np.add(hi, .02)))
def turn_crunch(m, deg):
    """The chest side at a crunch angle; plus is chest backward."""
    a = np.radians(deg); y, z = 7.58, 323.5; c, s = np.cos(a), np.sin(a); return m.transform(np.array([[1, 0, 0, 0], [0, c, -s, y - c * y + s * z], [0, s, c, z - s * y - c * z]]))

"""Helpers shared by the h-face pieces: load, save, pegs, offset solids of the skin guides, sections and close-up pictures. World mm. Computer model only."""
import json, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS", "RAYON_NUM_THREADS"): os.environ[k] = "2"
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; UP = HERE.parents[2]; ROOT = UP.parents[2]; TMP = ROOT / "env/cache/upper-body/h-face"
os.environ.setdefault("LSB_CACHE", str(ROOT / "env/cache/upper-body/lsb"))
sys.path[:0] = [str(UP / "common"), str(UP / "contract"), str(UP / "tools")]
import manifold3d as mf, numpy as np
import joints as J, lib as L                                                       # lib lowers the priority
add, box = J.add, J.box
SKIN, FRAME = UP / "skins/head/stl", UP / "head/frame/stl"
skin = lambda n: L.load(SKIN / f"{n}.stl")
frame = lambda n: L.load(FRAME / f"{n}.stl")
def KEEP(cover=True):
    """Room the neck needs seen from the head: cheeks (head/build/frame.py) and covers (h-face-neck/build.py) over the whole nod, 0.3 mm larger."""
    return add(*[L.load(UP / f"head/build/keepout-{n}.stl") for n in (("neck", "cover") if cover else ("neck",))])
def rod(p, d, r, l0, l1, n=48, r1=None):
    """Cylinder about the line p + t d, t from l0 to l1."""
    return J.move(mf.Manifold.cylinder(float(l1 - l0), float(r), float(r if r1 is None else r1), n).translate((0, 0, float(l0))).transform(J.X_FROM_Z[:3]), J.at(p, d, (0, 0, 1) if abs(L.unit(d)[2]) < .9 else (0, 1, 0)))
def nod(m, deg): return m.transform(L.rot((0, 0, 436.), (1, 0, 0), deg)[:3])
def yaw(m, deg): return m.transform(L.rot((0, 0, 404.5), (0, 0, 1), deg)[:3])
def room(m, d, g=.12, far=10):
    """An earlier part, g mm larger, along the whole way of a later part that leaves along d: subtract it from the later part."""
    m = m.simplify(.02).minkowski_sum(mf.Manifold.sphere(g * 1.05, 8)); return add(*[m.translate(tuple(-np.asarray(d, float) * s)) for s in (0, .3, .7, 1.2, 2, 3, 4.5, 6.5, far)])
def least(y):
    """Lowest nod of the contract at this yaw."""
    r = next(r for r in json.loads((UP / "contract/contract.json").read_text(encoding="utf-8"))["least_angle"] if r["joint"] == "neck_pitch"); return max(b for a, b, c in zip(r["at"], r["least"], [*r["at"][1:], 999]) if a <= y <= c) if y in r["at"] else max(r["least"][i + d] for i in [max(j for j, a in enumerate(r["at"]) if a <= y)] for d in (0, 1))
def biggest(m): return max(m.decompose(), key=lambda q: q.volume())
def bnd(m): return np.round(np.array(m.bounding_box()).reshape(2, 3), 2).tolist()


def peg(p, out, d=2., length=4., catch=.12, z=None):
    """One split peg of the common library: grows out of the armour at face point p, goes in along -out. Gives (peg, hole, bend entry, frame matrix)."""
    out = L.unit(out); s = J.split_pegs(8., d, length, catch); j = J.W.split_peg(np.eye(4), d, length, catch); M = J.at(p, -out, z if z is not None else ((0, 0, 1) if abs(out[2]) < .9 else (0, 1, 0)))
    m = lambda q: J.move(J.move(q, J.X_FROM_Z), M)
    return m(j.plug_add), add(m(j.socket_cut), rod(p, out, d / 2 + .05, -.1, .5)), s, M


def guide(name, t):
    """Solid below the skin guide 'G', 'GV', 'GF' or 'GJ' (skins/head/build.py): everything deeper than t. Cached."""
    f = TMP / f"guide_{name}_{t:.2f}.stl"
    if not f.exists():
        TMP.mkdir(parents=True, exist_ok=True); sys.path.insert(0, str(UP / "skins/head")); import build as B
        lo, hi = ([-24., 4., 396.], [24., 44., 436.])
        P = [B.Part("h_guide", "white", "head", B.vmax(getattr(B, name) + t, *(q for i, a in enumerate((B.X, B.Y, B.Z)) for q in (lo[i] + .5 - a, a - hi[i] + .5))), lo, hi, link="head", ref="", sigma=.0, min_mm3=8)]
        m = B.build(P, .25, quiet=True)["h_guide"]; L.save(mf.Manifold(mf.Mesh(np.asarray(m.v, np.float32), np.asarray(m.t, np.uint32))), f)
    return L.load(f)


COL = dict(white=(.9, .9, .9), gold=(.85, .6, .1), gunmetal=(.5, .5, .5), black=(.1, .1, .1), carbon=(.2, .25, .4), steel=(.7, .8, .9))
def section(parts, planes, out, lim=None):
    """parts = {name: (manifold, colour)}; planes = [("x", -3.), ...]; one picture per plane, side by side."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    n = len(planes); c = min(n, 3); r = -(-n // c); fig, ax = plt.subplots(r, c, figsize=(7.5 * c, 7.5 * r), squeeze=False)
    for a in ax.flat[n:]: a.axis("off")
    for a, (k, v) in zip(ax.flat, planes):
        T = dict(x=[[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -v]], y=[[-1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -v]], z=[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -v]])[k]
        for i, (nm, (m, col)) in enumerate(parts.items()):
            for s in m.transform(np.array(T, float)).slice(0.).to_polygons():
                s = np.vstack([s, s[:1]]) * ([-1, 1] if k == "y" else [1, 1]); a.plot(s[:, 0], s[:, 1], lw=1.1, color=col)
        a.set_title(f"{k} = {v}"); a.set_aspect("equal"); a.grid(alpha=.35); a.minorticks_on(); a.grid(which="minor", alpha=.12)
        if lim and k in lim: a.set_xlim(*lim[k][0]); a.set_ylim(*lim[k][1])
    fig.tight_layout(); fig.savefig(out, dpi=68); plt.close(fig)


def shots(folder, angles, out, only=None, hide=(), box_=None):
    """Close-ups of a module folder (view.py renderer) from free angles; box_ = (lo, hi) cuts the scene to a region of interest for the window."""
    import view as VW; from PIL import Image
    P = [p for p in VW.parts(folder) if (only is None or p["name"] in only) and p["name"] not in hide]; rgb = [p["rgb"] for p in P]; V, T, of = VW.scene(P, None, "mean"); ims = []
    for a in angles:
        W = V if box_ is None else np.array([[x, y, z] for x in (box_[0][0], box_[1][0]) for y in (box_[0][1], box_[1][1]) for z in (box_[0][2], box_[1][2])], float)
        M = VW.free_camera(W, a); ims.append(VW.draw(M, V, T, of, rgb, VW.window(M, W)))
    c = min(3, len(ims)); rows = [ims[i:i + c] for i in range(0, len(ims), c)]; w = max(sum(i.width for i in r) for r in rows); S = Image.new("RGB", (w, sum(max(i.height for i in r) for r in rows))); y = 0
    for r in rows:
        x = 0
        for i in r: S.paste(i, (x, y)); x += i.width
        y += max(i.height for i in r)
    S.save(out)


# ---------------------------------------------------------------- fields of the skins, pegs of one part, files of a piece
def S():
    """Module skins/head/build.py with its fields and borders (G, GV, GJ, HELMET, PANEL, JAW, LIP ...)."""
    if "headskin" not in sys.modules:
        import importlib.util as iu; sys.path.insert(0, str(UP / "skins/head")); s = iu.spec_from_file_location("headskin", UP / "skins/head/build.py"); m = iu.module_from_spec(s); sys.modules["headskin"] = m; s.loader.exec_module(m)
    return sys.modules["headskin"]
def man(m): return mf.Manifold(mf.Mesh(np.asarray(m.v, np.float32), np.asarray(m.t, np.uint32)))
def field(e, lo, hi, pitch=.2, sigma=.3, least=.3):
    """Solid of a field expression (negative = inside), cached by kit."""
    B = S(); return man(B.K.build([B.K.Part("q", "white", "head", e, lo, hi, link="head", ref="", sigma=sigma, min_mm3=least)], pitch, quiet=True)["q"])


class Pegs:
    """Split pegs of one part: plugs, holes, entries for shin-halves/final/peg_length.py."""
    def __init__(s, part): s.part, s.plug, s.hole, s.q, s.bent = part, [], [], [], []
    def split(s, p, out, d=2., L=4., catch=.12, z=None, ring=None, hexagon=False):
        """ring: outer radius of a pad round the peg if the body of the part is slanted there: the pad is cut square, see pad()."""
        out = np.asarray(out, float) / np.linalg.norm(out); j = J.W.split_peg(np.eye(4), d, L, catch, hexagon); M = J.at(p, -out, z if z is not None else ((0, 0, 1) if abs(out[2]) < .9 else (0, 1, 0))); m = lambda q: J.move(J.move(q, J.X_FROM_Z), M)
        s.plug.append(m(j.plug)); s.hole.append(add(m(j.socket_cut), rod(p, out, d / 2 + .05, -.1, .6))); s.bent.append(m(j.bent))
        side = (M[:3, :3] @ J.X_FROM_Z[:3, :3])[:, 1]
        s.q.append(dict(part=s.part, hook="split peg", p=list(map(float, p)), d=(-out).tolist(), side=side.tolist(), reach=d / 2 + catch + .15, catch=catch, root=.3, L=L - 1.1, strain=round(j.strain, 2), bend=round(J.W._deflection(d / 2, catch, hexagon), 2))); return s
    def plain(s, p, out, d=2., L=2.3, air=.05):
        out = np.asarray(out, float) / np.linalg.norm(out); s.plug.append(add(rod(p, -out, d / 2, -.6, L - .3), rod(p, -out, d / 2, L - .3, L, r1=d / 2 - .3))); s.hole.append(rod(p, -out, d / 2 + air, -.6, L + .3)); return s
    def snap(s, folder, mates):
        """Entry for the build order with the strain measured on the saved STL."""
        if not s.q: return []
        sys.path.insert(0, str(UP.parent / "shin-halves/final")); import peg_length; q = peg_length.measured([dict(e) for e in s.q], folder); print("  pegs", s.part, [(e["free_length_mm"], e["strain"]) for e in q])
        return [dict(part=s.part, hook=f"split pegs ({len(q)})", bend_mm=max(e["bend"] for e in q), strain_percent=max(e["strain"] for e in q), overlap_between=[[s.part, m] for m in mates])]


def save(folder, name, m, keep=1):
    """Saves the largest body (or 'keep' bodies); says so when more than crumbs fall off."""
    b = sorted(m.decompose(), key=lambda q: -q.volume()); lost = [round(q.volume(), 2) for q in b[keep:]]
    m = add(*b[:keep]) if keep > 1 else b[0]; L.save(m, folder / f"{name}.stl"); print(f"{name:20s} {m.volume():7.0f} mm3 {m.volume() * 1.15e-3:5.2f} g  {bnd(m)}" + (f"  DROPPED {lost}" if lost else "")); return m


def outer_kept(new, old, name, thin=.05):
    """Largest depth lost or added on the outer side: sample points of the old skin that look away from the head middle."""
    import trimesh
    t = lambda m: trimesh.Trimesh((q := m.to_mesh()).vert_properties[:, :3], q.tri_verts, process=False)
    o = t(old); p, f = trimesh.sample.sample_surface(o, 6000, seed=1); n = o.face_normals[f]; c = np.array([0, 8., 436.]); u = (p - c) / np.linalg.norm(p - c, axis=1)[:, None]; k = (n * u).sum(1) > .5
    d = np.abs(trimesh.proximity.closest_point(t(new), p[k])[1]); print(f"   outer face {name}: {100 * (d < thin).mean():.1f} % within {thin}, worst {d.max():.2f} at {np.round(p[k][d.argmax()], 1).tolist()}"); return p[k][d > thin]


def walls(m, name, lim=.6, n=9000):
    import trimesh; q = m.to_mesh(); t = trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts); p, f = trimesh.sample.sample_surface(t, n, seed=1); d = -t.face_normals[f]
    hit, ray, tri = t.ray.intersects_location(p + d * 1e-3, d, multiple_hits=False); w = np.linalg.norm(hit - p[ray], axis=1); face = (t.face_normals[tri] * d[ray]).sum(1) > .7; w, q = w[face], p[ray][face]; seen = []
    for v, x in sorted(zip(q[w < lim].tolist(), w[w < lim]), key=lambda a: a[1]):
        if all(np.linalg.norm(np.subtract(v, u)) > 2 for u, _ in seen): seen.append((np.round(v, 1).tolist(), round(float(x), 2)))
    print(f"   walls {name}: middle {np.median(w):.2f}, under {lim}: {100 * (w < lim).mean():.2f} % {seen[:8]}")


def way(m, others, d, name, far=40., pose=None):
    """Overlap on the way out: last 2 mm in steps of 0.1 mm, then coarser."""
    d = np.asarray(d, float) / np.linalg.norm(d); bad = {}
    for s in [0, *np.arange(.1, 2.01, .1), *np.arange(2.5, 8, .5), *np.arange(8, far, 1.5)]:
        for n, o in others.items():
            v = (m.translate(tuple(d * s)) ^ o).volume()
            if v > .01: bad.setdefault(n, []).append((round(float(s), 1), round(v, 2)))
    print(f"   way out {name}:", {n: (len(b), b[0], max(b, key=lambda q: q[1])) for n, b in bad.items()} or "free")


def piece(folder, finished, parts, steps, edits=(), press=()):
    (folder / "piece.json").write_text(json.dumps(dict(finished=finished, parts=parts, frame_edits=list(edits), press_fits=list(press), steps=steps), indent=1), encoding="utf-8")


# ---------------------------------------------------------------- points where visor and jaw meet
D30 = np.array([0, np.cos(np.pi / 6), -.5])                                        # the jaw comes off forward and down
JP = [np.array([k * 3.2, 35.05, 409.1]) for k in (-1, 1)]                          # its two front pegs: face of the pads
BOLT = (16.3, 422.3)                                                               # (y, z) of the round bolts, axis x
BX = 18.55                                                                         # |x| of the rear face of a bolt, root of its peg

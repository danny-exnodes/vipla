"""Small repairs on the collected STL files, after collect.py and before every test: only the parts named in PARTS change, the sources of the shapes stay as they are.
    "$VIPLA_PY" repairs.py            -> ../out/stl/<part>.stl, ../out/repairs.json (reason, volume taken off and added), volume and triangles in the manifest
Paint areas (attribute bytes) are carried over. Every cut is a boolean on the saved solid; nothing is remeshed. Run again only after collect.py (it stops on files that are repaired already)."""
import ctypes
import json
import os
import pathlib
import sys

import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402


def low():
    """below-normal priority; manifold3d starts as many threads as the process may use processors at its first call: two. After that the process may run anywhere again"""
    import manifold3d as mf
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    me, mask, system = ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(), ctypes.c_size_t()
    k.GetProcessAffinityMask(me, ctypes.byref(mask), ctypes.byref(system))
    at = 2 * ((os.getpid() // 4) % (os.cpu_count() // 2))
    k.SetProcessAffinityMask(me, ctypes.c_size_t(3 << at))
    b = mf.Manifold.sphere(5, 400)
    (b ^ b.translate((1, 0, 0))).volume()
    k.SetProcessAffinityMask(me, mask)
    k.SetPriorityClass(me, 0x4000)


OUT = pathlib.Path(__file__).resolve().parent.parent / "out"
STL = OUT / "stl"
REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
F = {k: np.array(v) for k, v in json.loads((OUT / "kinematics.json").read_text(encoding="utf-8"))["frames"].items() if k != "note"}
F["world"] = np.eye(4)
add = lambda *g: mf.Manifold.batch_boolean(list(g), mf.OpType.Add)


def read(n):
    """Solid whose faces remember their paint area; -> solid, {original id: paint area}"""
    f = STL / f"{n}.stl"
    a = np.fromfile(f, REC, offset=84)["a"].astype(int)
    m = trimesh.load(f, process=False)
    m.merge_vertices()
    o = np.argsort(a, kind="stable")
    area, first = np.unique(a[o], return_index=True)
    i0 = mf.Manifold.reserve_ids(len(area))
    g = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)[o], run_index=np.r_[first, len(o)].astype(np.uint32) * 3, run_original_id=np.array([i0 + i for i in range(len(area))], np.uint32)))
    assert g.status() == mf.Error.NoError, (n, g.status())
    return g, {i0 + i: int(k) for i, k in enumerate(area)}


def one_body(T):
    """Rows of the triangles T without loose shells of nearly no volume (under 0.001 mm3), which a cut or a merge can leave behind"""
    m = trimesh.Trimesh(T.reshape(-1, 3), np.arange(3 * len(T)).reshape(-1, 3), process=False)
    m.merge_vertices()
    keep = np.ones(len(T), bool)
    C = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(T)), min_len=1)
    vol = lambda c: abs(float(np.einsum("ij,ij->i", T[c, 0] - T[c[0], 0], np.cross(T[c, 1] - T[c[0], 0], T[c, 2] - T[c[0], 0])).sum()) / 6)
    for c in sorted(C, key=len)[:-1]:
        if vol(c) < 1e-3:
            keep[c] = False
    return keep


def write(n, g, ids, dark=None):
    """New faces get the paint area of the nearest old face; dark: this area wherever it is within 0.25 mm. -> what was dropped as crumbs, triangles, volume, tolerance"""
    from scipy.spatial import cKDTree
    old, f = np.fromfile(STL / f"{n}.stl", REC, offset=84), STL / f"{n}.stl"
    d = sorted(g.decompose(), key=lambda q: -q.volume())
    for tol in (0, 5e-4, 1e-3, 2e-3, 4e-3):                  # a cut leaves needle triangles that fall flat in the 32-bit numbers of the file: merge them, as little as possible
        k = (d[0].simplify(tol) if tol else d[0]).to_mesh()
        v, t = np.asarray(k.vert_properties)[:, :3].astype(np.float32), np.asarray(k.tri_verts)
        lab, r = np.zeros(len(t), "<u2"), np.asarray(k.run_index) // 3
        fresh = np.ones(len(t), bool)
        for i, o in enumerate(k.run_original_id):
            lab[r[i]:r[i + 1]] = ids.get(int(o), 0)
            fresh[r[i]:r[i + 1]] = int(o) not in ids
        m = trimesh.Trimesh(v, t, process=False)
        ok = np.array([len(set(map(bytes, q))) == 3 for q in m.triangles.astype("<f4")])      # two corners in one place: gone in the file
        m.update_faces(ok)
        lab, fresh = lab[ok], fresh[ok]
        if fresh.any() and old["a"].any():
            p, i = trimesh.sample.sample_surface(trimesh.load(f, process=False), 40000, seed=1)
            lab[fresh] = old["a"][i[cKDTree(p).query(m.triangles_center[fresh])[1]]]
            if dark is not None:
                p, i = trimesh.sample.sample_surface(trimesh.load(f, process=False), 400000, seed=2)
                lab[np.nonzero(fresh)[0][cKDTree(p[old["a"][i] == dark]).query(m.triangles_center[fresh])[0] < 0.25]] = dark
        a = np.zeros(len(m.faces), REC)
        a["v"], a["n"], a["a"] = m.triangles, m.face_normals, lab
        a = a[one_body(a["v"])]
        q = trimesh.load(trimesh.util.wrap_as_stream(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes()), file_type="stl")
        if q.is_watertight and q.body_count == 1:
            f.write_bytes(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes())
            return [round(x.volume(), 4) for x in d[1:]], len(a), float(q.volume), tol
    raise AssertionError(n + ": not closed after the cut")


def box(lo, hi, f="world"):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist()).transform(F[f][:3])


def cyl(a, b, r, f="world", r2=None, n=48):
    """round rod from a to b"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    g = mf.Manifold.cylinder(float(np.linalg.norm(b - a)), r, r if r2 is None else r2, n).transform(np.c_[u, np.cross(d, u), d, a])
    return g.transform(F[f][:3])


def membrane(g, at, d, tau=0.6, hull=False, half=2.2, reach=1.8, step=0.05):
    """The material round 'at' (world) that is thinner than tau along d: what an opening with a straight line of length tau along d takes away."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    M = np.c_[u, np.cross(d, u), d, np.asarray(at, float)]
    w = mf.Manifold.cube((2 * half, 2 * half, 2 * half + 4 * tau), True).transform(M)
    q, s = g ^ w, np.arange(step, tau + 1e-6, step)
    e = q
    for t in s:
        e = e ^ q.translate((d * t).tolist())
    o = add(e, *[e.translate((-d * t).tolist()) for t in s])
    I = np.linalg.inv(np.vstack([M, [0, 0, 0, 1]]))[:3]
    keep = []
    for c in ((q - o) ^ mf.Manifold.cube((2 * half, 2 * half, 2 * half), True).transform(M)).decompose():
        v = np.asarray(c.to_mesh().vert_properties)[:, :3] @ I[:, :3].T + I[:, 3]
        if c.volume() > 0.004 and np.linalg.norm(v, axis=1).min() < reach:
            keep.append(c)
    if not keep:
        return mf.Manifold()
    c = max(keep, key=lambda q: q.volume()).hull() if hull else add(*keep)
    return add(c, *[c.translate((d * t).tolist()) for t in (-0.02, 0.02)], *[c.translate((v * 0.01).tolist()) for v in (M[:, 0], -M[:, 0], M[:, 1], -M[:, 1])])


# part: [(place in world mm, direction of the thin wall, thinner than this goes, the cut is the convex hull of what was found)]
FINS = dict(
    belt_liner=[((-30.3, 34.0, 272.0), (-.075, .997, -.013), .5, True), ((-27.7, -20.3, 274.3), (.017, .981, .194), .5, True), ((-32.4, -4.6, 286.6), (-.173, .896, -.409), .5, True)],
    buttock_rim=[((-13.5, -25.2, 229.0), (.026, .043, .999), .5, True), ((-43.3, -14.2, 267.3), (-.992, -.059, .11), .5, True)],
    front_cover=[((s * 9.15, 40.3, 260.3), (1, 0, 0), .4, True) for s in (-1, 1)] + [((s * 4.65, 33.9, 234.8), (0, 0, 1), .4, True) for s in (-1, 1)],
    shin_bone=[((-48.8, -9.7, 136.65), (-.058, .83, .555), .3, False)],
    knee_block=[((-42.7, 12.6, 143.0), (.086, .992, -.095), .2, True)])
# tried and left out: ankle_ring_inn, knee_drum_out (no less thin area afterwards; the edge at (-56.4, 1.5, 40.1) and the horn at (-56.3, -3.3, 139.1) can be seen from outside)


# ------------------------------------------------------------------ parts with a new shape, knee frame: X outer, Y front, Z up
def barrel_and_plate(G):
    """knee_barrel stands with four arms in slots of the plate knee_barrel_gap. Before: the slots ran 0.1 mm short of the outer edge and kept feather edges of 0.1 mm at the front; upper and lower half of the plate hung together by 0.35 mm.
    Now the inner end of the arms stops at the plate, the slots there are filled (4 mm wide bridge), and all other slots go straight through: 0.12 round the arms on the whole way in."""
    I = np.linalg.inv(F["knee"])[:3]
    p, b = (G[n].transform(I) for n in ("knee_barrel_gap", "knee_barrel"))
    rear, end = p.bounding_box()[1], -5.95                   # face of the plate towards the barrel; the arms dip into the plate only outside of 'end'
    cube = lambda lo, hi: mf.Manifold.cube((np.array(hi) - lo).tolist()).translate(lo)
    b = b - cube([-16, rear - 0.05, -7], [end, rear + 3, 7])
    turn = lambda g: g.translate((0, -rear - 0.503, 0)).mirror((0, 1, 0)).translate((0, rear + 0.503, 0))      # plate 1.006 thick, front = rear
    w = lambda lo, hi: (lambda q: add(q, turn(q)).hull())(p ^ cube(lo, hi))
    p = add(p, w([-11, -16, 2.6], [-7.7, -13, 6.0]), w([-11, -16, 2.6], [end + 0.1, -13, 5.0]), cube([-7.8, rear + 0.05, 4.8], [-6.9, rear + 0.75, 5.3]), w([-11, -16, -6.5], [end + 0.1, -13, -2.6]))
    T = np.array([[1.0, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]])      # knee (x, y, z) -> (x, -z, y): the plate lies in the drawing plane
    t = b.transform(T)
    outline = mf.CrossSection.batch_boolean([t.slice(float(y)) for y in np.arange(rear - 0.05, rear + 1.2, 0.05)], mf.OpType.Add)      # everything of the barrel that dips into the plate
    slots = mf.Manifold.extrude(outline.simplify(0.002).offset(0.12, mf.JoinType.Miter), 4)
    p = p - slots.translate((0, 0, rear - 1.5)).transform(np.c_[np.linalg.inv(T[:, :3]), np.zeros(3)])
    G["knee_barrel_gap"], G["knee_barrel"] = p.transform(F["knee"][:3]), b.transform(F["knee"][:3])


def dowel(G):
    """link_dowel: 3 x 7.6 mm as in the manifest (before: 7.45 in the STL). 0.15 mm of room in its length, between the bottom of the hole and knee_hub_in."""
    p = np.array(json.loads((OUT / "kinematics.json").read_text(encoding="utf-8"))["rods"]["knee_link"]["on_block"])
    PB = (np.linalg.inv(F["knee"]) @ np.r_[p, 1])[1:3]         # y, z of the pin
    G["link_dowel"] = cyl([-5.6, *PB], [-13.2, *PB], 1.5, "knee")


COVER_ARM = dict(hook="spring arm of roll_cover behind the rail of pelvis_frame", bend=0.45, t=0.75, L=10.1, over=0.4)
COVER_ARM["strain"] = round(150 * COVER_ARM["t"] * COVER_ARM["bend"] / COVER_ARM["L"] ** 2, 2)      # straight beam, %


def roll_cover_solid(bend=0.0):
    """Plate over the roll servo as before, new: arm along the outer rail with a tooth behind the rear end of that rail (pelvis_frame, y = 0), two ledges in front of the front ends of both rails (y = 18.9). bend = mm the tooth is pressed down"""
    a = box([-35.6, -1.2, 281.10], [-32.6, 10.0, 281.85]) + add(box([-35.6, -0.7, 281.8], [-34.45, -0.08, 282.35]), box([-35.6, -1.2, 281.8], [-34.45, -0.08, 281.85])).hull()
    if bend:
        def f(v):
            v = np.array(v, float)
            s = np.clip((10.0 - v[:, 1]) / COVER_ARM["L"], 0, None)
            v[:, 2] -= bend * np.where(s < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1))
            return v
        a = a.refine_to_length(0.5).warp_batch(f)
    plate = box([-35.6, 0, 280.65], [-10, 18.8, 281.85]) - box([-36, -1, 280], [-32.1, 10.0, 282])
    ledge = [add(box([x, 18.7, 280.65], [x + 1.15, 19.75, 281.85]), box([x, 18.95, 281.8], [x + 1.15, 19.75, 282.5])) for x in (-35.6, -11.15)]      # only as wide as the rails: the front edge between them can be seen through the gap below the abdomen and stays where it was
    return add(plate, a, *ledge)


def roll_cover(G):
    G["roll_cover"] = roll_cover_solid()


SHAPES = {roll_cover: ("roll_cover",), barrel_and_plate: ("knee_barrel_gap", "knee_barrel"), dowel: ("link_dowel",)}
WHY = {  # part: (reason, only a thin membrane inside was opened or thickened)
    "knee_barrel_gap": ("two membranes of about 0.1 mm at the slots opened, inner slot ends filled: the plate no longer hangs together by 0.35 mm; slots 0.12 mm wider than the arms on the whole way in (step 'barrel' had a snag)", False),
    "knee_barrel": ("the inner ends of its arms stop at knee_barrel_gap instead of reaching through it", False),
    "roll_cover": ("spring arm with a tooth behind the rail and two ledges in front: before it could slide 7 mm forward and 5 mm to the rear", False),
    "link_dowel": ("length 7.6 mm as in the manifest, before 7.45", False),
    **{n: ("thin skin beside a hidden peg hole removed", True) for n in ("belt_liner", "buttock_rim", "front_cover")},
    "shin_bone": ("paper-thin web beside the hole of knee_post_insert removed", True),
    "knee_block": ("paper-thin lip at a peg hole removed", True)}


def run():
    man = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    assert "repairs" not in man, "repaired already: run collect.py first"
    names = [*FINS, *(n for v in SHAPES.values() for n in v)]
    S = {n: read(n) for n in names}
    G, old = {n: g for n, (g, _) in S.items()}, {n: g for n, (g, _) in S.items()}
    for f in SHAPES:
        f(G)
    for n, L in FINS.items():
        G[n] = G[n] - add(*[membrane(old[n], *q).simplify(0.01) for q in L])
        print(n, flush=True)
    r = {}
    for n in names:
        crumbs, tri, vol, tol = write(n, G[n], S[n][1])
        r[n] = dict(why=WHY[n][0], membrane_only=WHY[n][1], taken_off_mm3=round((old[n] - G[n]).volume(), 3), added_mm3=round((G[n] - old[n]).volume(), 3), crumbs_dropped_mm3=[c for c in crumbs if abs(c) > 1e-4], needles_merged_within_mm=tol)
        p = next(q for q in man["parts"] if q["name"] == n)
        p.update(volume_mm3=round(vol, 1), triangles=tri)
        print(n, r[n])
    man["repairs"] = "build/repairs.py, list in repairs.json"
    for f in (OUT / "manifest.json", STL / "manifest.json"):
        f.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "repairs.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    low()
    run()

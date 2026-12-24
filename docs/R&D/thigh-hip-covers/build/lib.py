"""Shared tools (thigh + hip covers). F_leg mm: x outer, y front, z up, origin knee."""
import os, sys, json, pathlib, ctypes
sys.dont_write_bytecode = True
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
S = pathlib.Path(os.environ.get("COVERS_TMP", "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/covers"))      # work folder: stl/ = copy of ../lower-body/out/stl, hi_old/ = its fine picture meshes
RD = pathlib.Path("D:/Projects/Danny/en-gunpla/docs/R&D")
os.environ["LSB_CACHE"] = str(S / "cache")
sys.path[:0] = [str(RD / "leg-snap/build"), str(RD / "leg-snap/motion")]
import numpy as np, manifold3d as mf, trimesh
MAN = {p["name"]: p for p in json.loads((S / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
KIN = json.loads((RD / "lower-body/out/kinematics.json").read_text(encoding="utf-8"))
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}
F = np.array(json.loads((RD / "leg-snap/build/out/kinematics.json").read_text())["frames"]["leg"]); I = np.linalg.inv(F)
add = lambda *g: mf.Manifold.batch_boolean(list(g), mf.OpType.Add)
def man(m):
    m = trimesh.Trimesh(np.asarray(m.vertices, float), m.faces, process=False); m.merge_vertices()
    return mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
def tm(g):
    m = g.to_mesh(); return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)
def world(n): return man(trimesh.load(S / f"stl/{n}.stl", process=False))
def leg(n): return world(n).transform(I[:3])
def ov(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    return 0. if any(p[i] >= q[i + 3] or q[i] >= p[i + 3] for i in range(3)) else float((a ^ b).volume())
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())
def cyl(p, d, a, b, r, r2=None, n=48):
    d = np.asarray(d, float) / np.linalg.norm(d); u = np.cross(d, [.3, .2, .93] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u)
    return mf.Manifold.cylinder(b - a, r, r if r2 is None else r2, n).transform(np.c_[u, np.cross(d, u), d, np.asarray(p, float) + a * d])
def pose(**k):
    import sim
    return sim.Mechanism(json.loads((RD / "leg-snap/build/out/kinematics.json").read_text())).pose(**k)[0]

"""Shared helpers for the split ankle ring. Everything in F_ankle: x outer +, y front, z up, origin on the pitch axis (roll axis 6.95 lower)."""
import json, os, pathlib, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
RD = HERE.parents[1]
SCR = pathlib.Path("C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/ankle-ring")
sys.path[:0] = [str(RD / "leg-snap/build")]
import numpy as np, manifold3d as mf, trimesh
import pegs
KIN = json.loads((RD / "leg-snap/build/out/kinematics.json").read_text(encoding="utf-8"))
F = np.array(KIN["frames"]["ankle"]); I = np.linalg.inv(F)
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}
OLD = RD / "leg-snap/build/out/stl"; NEW = RD / "shin-halves/world"
def man(m):
    m = trimesh.Trimesh(np.asarray(m.vertices, float), m.faces, process=False); m.merge_vertices()
    g = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))); assert g.volume() > 0 or g.volume() < 0
    return g
def load(n, d=OLD): return man(trimesh.load(pathlib.Path(d) / f"{n}.stl", process=False)).transform(I[:3])
def tm(g):
    m = g.to_mesh(); return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)
def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float); return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())
def cyl(p, d, a, b, r, r2=None, n=48):
    d = np.asarray(d, float) / np.linalg.norm(d); u = np.cross(d, [.3, .2, .93] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u)
    return mf.Manifold.cylinder(b - a, r, r if r2 is None else r2, n).transform(np.c_[u, np.cross(d, u), d, np.asarray(p, float) + a * d])
def ov(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    return 0.0 if any(p[i] >= q[i + 3] or q[i] >= p[i + 3] for i in range(3)) else float((a ^ b).volume())
def rot(c, axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4); M[:3, :3] = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K; M[:3, 3] = np.asarray(c) - M[:3, :3] @ np.asarray(c); return M
CROSS = ["ankle_cross", "ankle_hub_out", "ankle_hub_in", "ankle_pin_pitch", "ankle_disc_out", "ankle_disc_in"]
FOOT = [n for n, b in BODY.items() if b == "foot"]
SHELLS = ["shin_half_out", "shin_half_inn", "crest_blade", "shin_crest", "calf_spear", "calf_strip", "shin_front_plate", "collar_half_out", "collar_half_inn"]
def low():
    import ctypes; k = ctypes.windll.kernel32; k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)

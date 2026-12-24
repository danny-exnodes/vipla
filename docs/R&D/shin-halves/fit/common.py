"""Shared helpers of the shin-halves fit study: solids of leg-snap/build/out/stl in F_shin (w outer, y front, z up; origin knee centre), poses, stand-in halves.
Reads the finished parts only; writes nothing outside this folder."""
import json, os, pathlib, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
RD = HERE.parents[1]
SCR = pathlib.Path("C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/shin-fit")
os.environ.setdefault("LSB_CACHE", str(SCR / "cache"))
sys.path[:0] = [str(RD / "leg-snap/build"), str(RD / "leg-snap/motion")]
import numpy as np
import manifold3d as mf
import trimesh
from kit import F_shin
STL = RD / "leg-snap/build/out/stl"
MAN = {p["name"]: {"module": "leg", **p} for p in json.loads((RD / "leg-snap/build/out/stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
I = np.linalg.inv(F_shin)
AX = (1.5, -20.0)
ARMOUR = ["shin_shell", "calf_strip", "ankle_core", "cup_liner_out", "cup_liner_inn", "cup_plug_out", "cup_plug_in"]


def man(m):
    m = trimesh.Trimesh(np.asarray(m.vertices, float), m.faces, process=False)
    m.merge_vertices()
    return mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def load(n):
    g = man(trimesh.load(STL / f"{n}.stl", process=False)).transform(I[:3])
    assert g.volume() * np.sign(1) != 0, n
    return g


def tm(g):
    m = g.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def T(v):
    M = np.eye(4); M[:3, 3] = v
    return M


def rot(c, axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis); t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M = np.eye(4); M[:3, :3] = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
    M[:3, 3] = np.asarray(c) - M[:3, :3] @ np.asarray(c)
    return M


def ov(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    if any(p[i] >= q[i + 3] or q[i] >= p[i + 3] for i in range(3)):
        return 0.0
    return float((a ^ b).volume())


def wedge(t0, t1, zlo=-130, zhi=10, r=60):
    """Sector of the shin between two angles (theta of zone_shin)."""
    t = np.radians(np.linspace(t0, t1, 24))
    P = [AX] + [(AX[0] + r * np.cos(a), AX[1] + r * np.sin(a)) for a in t]
    return mf.CrossSection([P]).extrude(zhi - zlo).translate([0, 0, zlo])


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())


def cyl(p, d, a, b, r, r2=None, n=48):
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [0.3, 0.2, 0.93] if abs(d[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u)
    M = np.c_[u, np.cross(d, u), d, np.asarray(p, float) + a * d]
    return mf.Manifold.cylinder(b - a, r, r if r2 is None else r2, n).transform(M)


FRONT, REAR = 90.0, -78.0                                    # joint lines (theta)

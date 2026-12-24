"""Shared by make.py and gate.py: dummy servos, matrices, exact distances. Millimetres, world axes of the lower body, LEFT side (x < 0)."""
import ctypes
import json
import math
import os
import pathlib
import sys

for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "2")
import manifold3d as mf
import numpy as np
import trimesh

HERE = pathlib.Path(__file__).resolve().parent
UP, RD = HERE.parent, HERE.parents[1]
ROOT = HERE.parents[3]
S = np.diag([-1.0, 1, 1, 1])                                 # mirror to the right side
if sys.platform == "win32":
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)

# servo frame = common/joints.py: origin at the TIP of the spline, x = along the shaft to the output, z = along the case to its LONG side (y = z cross x, the open side of the cradle).
# x and z ranges in mm; front = (z, radius, x from..to); heights from the datasheet, case bottom to spline tip 31.9 and 28.45
SERVO = {
    "STS3032": dict(half=6.0, z=(-5.71, 17.29), x=(-31.9, -4.4), ear_x=(-11.4, -9.9), ear_z=(-10.21, 21.79), ear_half=6.0, front=((0, 4.5, -4.5, -3.3), (0, 3.6, -3.4, 0.0)),
                    mass_g=20.0, rated_kgcm=1.5, stall_kgcm=4.5),
    "SCS0009": dict(half=6.05, z=(-5.95, 17.35), x=(-28.45, -7.0), ear_x=(-11.65, -10.05), ear_z=(-10.55, 21.95), ear_half=5.5, front=((0, 6.03, -7.1, -3.2), (6.2, 2.9, -7.1, -3.2), (0, 2.0, -3.3, 0.0)),
                    mass_g=13.0, rated_kgcm=0.75, stall_kgcm=2.3),
}


def box(lo, hi):
    return mf.Manifold.cube([float(b - a) for a, b in zip(lo, hi)]).translate([float(a) for a in lo])


def cyl(r, x0, x1, z=0.0, n=64):
    """Cylinder along x."""
    return mf.Manifold.cylinder(float(x1 - x0), float(r), float(r), n).rotate((0, 90, 0)).translate((float(x0), 0, float(z)))


def add(ms):
    return mf.Manifold.batch_boolean(list(ms), mf.OpType.Add)


def servo(kind, ears=True):
    s = SERVO[kind]
    b = [box((s["x"][0], -s["half"], s["z"][0]), (s["x"][1], s["half"], s["z"][1]))] + [cyl(r, a, c, z) for z, r, a, c in s["front"]]
    if ears:
        b.append(box((s["ear_x"][0], -s["ear_half"], s["ear_z"][0]), (s["ear_x"][1], s["ear_half"], s["ear_z"][1])))
    return add(b)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def pose(o, x, z):
    """4x4 of a servo or flange, the same as common/joints.at: origin o, local x along x, local z as near to z as possible."""
    x = unit(x)
    z = unit(np.asarray(z, float) - np.dot(z, x) * x)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = np.stack([x, np.cross(z, x), z], 1), o
    return M


def rot(p, d, deg):
    d, a = unit(d), math.radians(deg)
    K, M = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]), np.eye(4)
    M[:3, :3] += math.sin(a) * K + (1 - math.cos(a)) * K @ K
    M[:3, 3] = np.asarray(p, float) - M[:3, :3] @ np.asarray(p, float)
    return M


def put(m, M):
    M = np.asarray(M, float)
    return m.transform(M[:3, :4])


def mirror(m):
    return m.mirror((1, 0, 0))


def load(path, tol=0.0):
    t = trimesh.load(path)
    m = mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    if m.status() != mf.Error.NoError:
        t.merge_vertices()
        m = mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
    if m.status() != mf.Error.NoError:
        raise ValueError(f"{path}: {m.status()}")
    return m.simplify(tol) if tol else m


def save(m, path):
    q = m.to_mesh()
    trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False).export(path)


def centre(m):
    q = m.to_mesh()
    return trimesh.Trimesh(q.vert_properties[:, :3], q.tri_verts, process=False).center_mass


def bounds(m):
    return np.array(m.bounding_box()).reshape(2, 3)


def gap(a, b, far=20.0):
    """Exact distance between two solids; negative = overlap volume in mm3."""
    if a.is_empty() or b.is_empty():
        return far
    A, B = bounds(a), bounds(b)
    if (np.maximum(A[0], B[0]) - np.minimum(A[1], B[1])).max() >= far:
        return far
    v = (a ^ b).volume()
    return -float(v) if v > 0.01 else float(a.min_gap(b, far))


def read(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf8"))


# ------------------------------------------------------------------ robot of the contract
CENTRE = ("pelvis", "abdomen", "chest", "neck", "head")
ORDER = ("waist_yaw", "crunch", "neck_yaw", "neck_pitch", "shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")


def fk(joints, q, right=False):
    """{body: 4x4} for the angles q (missing = 0). right=True: arm bodies of the mirrored side."""
    T = {"pelvis": np.eye(4)}
    for n in ORDER:
        j = joints[n]
        R = rot(j["point"], j["axis"], q.get(n, 0.0))
        T[j["child"]] = T[j["parent"]] @ (S @ R @ S if right and j["child"] not in CENTRE else R)
    return T


def pieces(torso, arm, head, joints, z_roll):
    """Territory solids cut into the bodies that move: planes through the joints."""
    def cut(m, n, p):                                        # (side of n, other side)
        n, k = tuple(float(v) for v in n), float(np.dot(n, p))
        return m.trim_by_plane(n, k), m.trim_by_plane(tuple(-v for v in n), -k)
    E, W = joints["elbow"]["point"], joints["wrist"]["point"]
    d = unit(np.subtract(W, E))
    pad, rest = cut(arm, (0, 0, 1), (0, 0, z_roll))
    fore, low = cut(rest, d, E)
    hand, fore = cut(fore, d, W)
    chest, belly = cut(torso, (0, 0, 1), joints["crunch"]["point"])
    two = sorted(head.decompose(), key=lambda m: -m.volume())
    return {"abdomen": belly, "chest": chest, "neck": two[1], "head": two[0], "shoulder": pad, "arm_lower": low, "forearm": fore, "hand": hand}


def least(table, value):
    """Smallest allowed angle from a table; between two entries the larger one."""
    at, le = table["at"], table["least"]
    i = max(0, min(len(at) - 1, int(np.searchsorted(at, value, "right")) - 1))
    return le[i] if value <= at[i] or i == len(at) - 1 else max(le[i], le[i + 1])


def gravity(joints, mass, name, q):
    """Torque about the joint from the weight of everything behind it, kg cm."""
    L, R = fk(joints, q), fk(joints, q, True)
    j = joints[name]
    behind = {j["child"]}
    for n in ORDER:
        if joints[n]["parent"] in behind:
            behind.add(joints[n]["child"])
    p, a, t = (L[j["parent"]] @ [*j["point"], 1])[:3], L[j["parent"]][:3, :3] @ unit(j["axis"]), 0.0
    for b in behind & set(mass):
        for T, s in ((L, 1), (R, -1)):
            if s < 0 and (b in CENTRE or j["child"] not in CENTRE):
                continue
            g, c = mass[b]
            c = (T[b] @ [c[0] * s, c[1], c[2], 1])[:3]
            t += float(a @ np.cross(c - p, [0, 0, -g])) / 1e4
    return t

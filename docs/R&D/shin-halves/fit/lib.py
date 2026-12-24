"""Common tools for the two-half shin study. Everything in F_shin (= F_leg) millimetres: x outer +, y front +, z up. Reads leg-snap/build/out only."""
import json, pathlib, sys
import numpy as np, manifold3d as mf, trimesh
RD = pathlib.Path(__file__).resolve().parents[2]
OUT = RD / "leg-snap/build/out"
SCR = pathlib.Path("C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/shin-fit")
sys.dont_write_bytecode = True
MAN = {p["name"]: p for p in json.loads((OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
KIN = json.loads((OUT / "kinematics.json").read_text(encoding="utf-8"))
F = np.array(KIN["frames"]["leg"]); I = np.linalg.inv(F)
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}


def man(m):
    m.merge_vertices()
    g = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
    assert not g.is_empty(), "not a solid"
    return g


def T(g, M):
    return g.transform(np.asarray(M, float)[:3])


def load(names):
    return {n: T(man(trimesh.load(OUT / f"stl/{n}.stl")), I) for n in names}


def tm(g):
    m = g.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)


def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())


def move(v):
    M = np.eye(4); M[:3, 3] = v
    return M


SHELL = ["shin_shell", "calf_strip", "ankle_core", "cup_liner_out", "cup_liner_inn"]
SHIN = [n for n in MAN if BODY.get(n) in ("shin", "servo_ankle_upper", "servo_ankle_lower", "horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower")]
BONE = [n for n in SHIN if n not in SHELL]
FOOT = [n for n in MAN if BODY.get(n) in ("ankle_cross", "foot")]
KNEE = [n for n in MAN if BODY.get(n) in ("knee_block", "front_slide", "slide_wire")]
THIGH = [n for n in MAN if BODY.get(n) in ("thigh", "servo_knee", "horn_knee", "rod_knee")]

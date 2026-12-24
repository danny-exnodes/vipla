"""Small pieces to print first -> ../out/test-pieces: the cuts of the leg (copied from ../../leg-snap/build/out/test-pieces) and cuts of the hip, shin, ankle ring and cover joints out of ../out/stl.   "$VIPLA_PY" test_pieces.py"""
import json
import os
import pathlib
import shutil
import sys

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))      # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
sys.path[:0] = [str(RD / "hip-pelvis/build")]
import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import frame_pelvis as FP  # noqa: E402

STL, OUT = LB / "out/stl", LB / "out/test-pieces"
S = {q["hook"]: q for q in json.loads((RD / "hip-pelvis/out/split-studs.json").read_text(encoding="utf-8")) + [q for d in ("shin-halves", "thigh-hip-covers") for q in json.loads((RD / d / "final/parts.json").read_text(encoding="utf-8"))["split_pegs"]]}
ANKLE = np.array(json.loads((LB / "out/kinematics.json").read_text(encoding="utf-8"))["frames"]["ankle"])
box = lambda lo, hi, F=FP.L: FP.T(FP.box(lo, hi), F)


def stud(name, r=4.0):
    q = S[name]
    return FP.T(FP.lcyl(0, 0, r, q["root"] - 2, q["end"] + 1.5), FP.frame(q["p"], q["d"], [0, 0, 1] if abs(q["d"][2]) < .9 else [1, 0, 0]))


def studs(*names):                                           # one piece round several pegs, with the material between them
    return FP.hull(*[stud(q) for q in names])


JOINTS = {                                                   # joint: region, parts
    "hip-lock": (box((-16, -14, -12), (1, 14, 12)), ["thigh_bone", "hip_lock", "hip_disc", "hip_flange"]),
    "buttock-tongue": (box((-42, -26, -17), (-30, -6, 14)), ["buttock_rim", "hip_yoke", "pitch_cover"]),
    "stud-belt-gold": (stud("split stud 1 of belt_gold"), ["belt_gold", "belt_liner"]),
    "stud-buttock-shell": (stud("split stud 1 of buttock_shell"), ["buttock_shell", "buttock_rim"]),
    "waist-key": (box((-9, 23, 271), (9, 31, 283), np.eye(4)), ["waist_key", "pelvis_frame"]),
    "stand-tongue": (box((-12, -33, 239), (12, -10, 260), np.eye(4)), ["pelvis_frame", "stand_plug"]),
    "peg-shin-bone": (stud("split peg bone upper out", 5.0), ["shin_half_out", "shin_bone"]),
    "peg-front-plate": (stud("split peg shin_front_plate -92 out"), ["shin_front_plate", "collar_half_out"]),
    "peg-spear": (stud(max((h for h in S if S[h]["part"] == "calf_spear"), key=lambda h: S[h]["strain"])), ["calf_spear", "shin_half_out"]),
    "ring-tongue": (box((-1.5, 3, -8), (11, 14, 4), ANKLE), ["ankle_ring_inn", "ankle_ring_out"]),
    "peg-thigh-spear": (stud("split peg thigh_spear outer"), ["thigh_spear", "thigh_shell_outer"]),
    "peg-thigh-spear-in": (studs("split peg thigh_spear inner", "split peg thigh_spear low"), ["thigh_spear", "thigh_shell_inner"]),
    "rear-plate-arm": (box((-6, -27, 266), (6, -6, 277), np.eye(4)), ["rear_plate", "pelvis_frame"]),
    "roll-cover-arm": (box((-37.5, -3, 276), (-9, 20.5, 284), np.eye(4)), ["roll_cover", "pelvis_frame"]),
    "rear-plate-peg": (FP.ycyl(-11.5, 261, 4.5, -31, -19), ["rear_plate", "belt_liner", "pelvis_frame"]),
}
CHANGED = set(json.loads((LB / "out/printable.json").read_text(encoding="utf-8")))      # these differ from the leg the first pieces are copied from
KNEE = np.array(json.loads((LB / "out/kinematics.json").read_text(encoding="utf-8"))["frames"]["knee"])
_q = next(q for n in ("upper", "lower") for q in json.loads((RD / f"leg-snap/build/out/snap-{n}.json").read_text(encoding="utf-8"))["split_pegs"] if q["hook"] == "split peg 3 for arch_side_out")
_d = np.array(_q["d"]) / np.linalg.norm(_q["d"])
CUT_AGAIN = {                                                # (point, direction, from, to, radius) as in ../../leg-snap/build/test_pieces.py, for parts changed by printable.py
    "peg-arch--arch_side_out": (np.array(_q["p"]) + _q["root"] * _d, _d, -2.0, _q["end"] - _q["root"] + 1.5, _q["reach"] + 2.0),
    "slide-rod-lug--front_plate": (KNEE[:3, :3] @ [-3.4, 11.8, 32.5] + KNEE[:3, 3], KNEE[:3, 2], -4.0, 3.0, 3.5),
    "ball-cup--ankle_cup_upper_horn": (trimesh.load(STL / "ankle_cup_upper_horn.stl").bounds.mean(0), np.array([0, 0, 1.0]), -12, 12, 12)}


def cut_again(name):
    p, d, a, b, r = CUT_AGAIN[name]
    side = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    u = side - d * (side @ d)
    u /= np.linalg.norm(u)
    M = np.vstack([np.c_[np.cross(u, d), u, d, p], [0, 0, 0, 1]])
    I = np.linalg.inv(M)
    g = FP.man(trimesh.load(STL / (name.split("--")[1] + ".stl"))).transform(I[:3]) ^ mf.Manifold.cylinder(b - a, r, r, 64).translate((0, 0, a))
    k = max(g.decompose(), key=lambda m: m.volume())
    FP.tm(k).export(OUT / f"{name}.stl")
    print(f"{name}: cut again, {k.volume():.2f} mm3, watertight {trimesh.load(OUT / f'{name}.stl').is_watertight}")


shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)
n = 0
for f in sorted((RD / "leg-snap/build/out/test-pieces").glob("*.stl")):
    if f.stem in CUT_AGAIN and f.stem.split("--")[1] in CHANGED:
        cut_again(f.stem)
    else:
        assert f.stem.split("--")[-1] not in CHANGED, f.stem + ": differs from the present part"
        shutil.copyfile(f, OUT / f.name)
    n += 1
print(n, "copied from the leg")
for j, (zone, parts) in JOINTS.items():
    for p in parts:
        g = FP.man(trimesh.load(STL / f"{p}.stl")) ^ zone
        if g.volume() < 1:                                   # this half does not reach the joint
            continue
        k = max(g.decompose(), key=lambda m: m.volume())
        FP.tm(k).export(OUT / f"{j}--{p}.stl")
        c = trimesh.load(OUT / f"{j}--{p}.stl")
        print(f"{j:20s} {p:16s} {k.volume():7.1f} mm3, left out {g.volume() - k.volume():.1f}, watertight {c.is_watertight}, size {np.ptp(c.vertices, axis=0).round(1)}")

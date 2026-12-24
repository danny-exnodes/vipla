"""Small cuts of the real joints, to print before the leg: both sides of each joint, cut out of the saved solids by a cylinder round the joint. Writes out/test-pieces/<joint>--<part>.stl.
The teeth of the ankle cranks have their own piece (spline_test.py).

    "$VIPLA_PY" test_pieces.py            # after assemble.py"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import assemble as A  # noqa: E402
import frame_upper as FU  # noqa: E402
import knee_slide as KS  # noqa: E402
import pegs  # noqa: E402
import snap_upper as SU  # noqa: E402
from kit import pt  # noqa: E402

G = {n: A.man(m) for n, m in A.load(whole=True).items()}
Q = {q["hook"]: q for n in ("upper", "lower") for q in json.loads((A.OUT / f"snap-{n}.json").read_text(encoding="utf-8"))["split_pegs"]}
K = lambda p: pt(FU.Fk, p).ravel()
V = lambda d: FU.Fk[:3, :3] @ np.asarray(d, float)


def split(name, grow=2.0):
    q = Q[name]
    d = np.asarray(q["d"]) / np.linalg.norm(q["d"])
    return np.asarray(q["p"]) + q["root"] * d, d, -2.0, q["end"] - q["root"] + 1.5, q["reach"] + grow


m = next(m for m in FU.mounts() if m.host == "knee_cap")
x, y = KS.FRONT_ROD_X[0], KS.FRONT_ROD_Y
clip = SU.CLIP[1]
JOINTS = {                                                   # joint: (point, direction, from, to, radius), parts
    "stud-toe": (split("stud of toe_cap (toe)"), ["toe_cap", "foot_base"]),
    "peg-outsole": (split("peg 1 of the outsole"), ["sole_outsole", "sole_welt", "foot_base"]),
    "peg-ankle-disc": (split("peg of ankle disc out", 1.2), ["ankle_disc_out", "ankle_hub_out"]),
    "peg-arch": (split("split peg 3 for arch_side_out"), ["thigh_shell_outer", "arch_side_out"]),
    "press-peg-knee-cap": ((K(m.root), V(m.d), m.end - m.depth - 1.5, m.end + 2.5, 4.0), ["knee_cap", "knee_block"]),
    "slide-rod-lug": ((K([x, y, 32.5]), V([0, 0, 1]), -4.0, 3.0, 3.5), ["front_plate"]),
    "hook-carrier": ((K([9.5, 1.0, np.mean(clip[2])]), V([1, 0, 0]), -5.0, 6.5, 5.0), ["carrier_out", "knee_block"]),
    "ball-cup": ((np.asarray(G["ankle_cup_upper_horn"].bounding_box()).reshape(2, 3).mean(0), np.array([0, 0, 1.0]), -12, 12, 12), ["ankle_cup_upper_horn"]),
}
out = A.OUT / "test-pieces"
for f in out.glob("*--*.stl"):
    f.unlink()
for name, ((p, d, a, b, r), parts) in JOINTS.items():
    side = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.9 * np.linalg.norm(d) else np.array([1.0, 0, 0])
    M = np.c_[pegs.axes(d, side).T, p]
    cut = A.mf.Manifold.cylinder(b - a, r, r, 64).translate([0, 0, a]).transform(M)
    for n in parts:
        g, lost = A.largest(G[n] ^ cut)
        k = g.transform(np.linalg.inv(np.vstack([M, [0, 0, 0, 1]]))[:3]).to_mesh()      # laid along Z
        v, t = np.asarray(k.vert_properties)[:, :3].astype(np.float32), np.asarray(k.tri_verts).astype(np.int32)
        A.write_stl(out / f"{name}--{n}.stl", v, t, np.zeros(len(t), np.uint16))
        print(f"{name:20s} {n:22s} {g.volume():7.1f} mm3, size {np.ptp(v, axis=0).round(1)}, dropped {lost}")

"""After build.py: small wall repairs of jaw and lip (tools of arm/pieces/a-wall), gap of the jaw to the cheek of the neck over the whole nod, burr in front of the lip's front holes.   "$VIPLA_PY" finish.py"""
import json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[2]; sys.path[:0] = [str(UB / "arm/pieces/a-wall")]
from wallkit import *
DONE = UB / "whole/out"; KIN = json.loads((DONE / "kinematics.json").read_text(encoding="utf-8")); BODY = {p: b for b, d in KIN["bodies"].items() for p in d["parts"]}
OPS = json.loads((HERE / "finish.json").read_text(encoding="utf-8")); LIM = KIN["limits_deg"]["neck_pitch"]["range"]
for n, ops in OPS.items():
    m = old = load(HERE / f"{n}.stl"); skin = load(UB / f"skins/head/stl/{n}.stl")
    for op in ops:
        p, c = apply(m, n, op, skin, DONE / "stl", BODY); m = m + p if p is not None else m - c
    if n == "h_jaw":
        poses = [turn(KIN["joints"]["neck_pitch"], -a) for a in np.arange(LIM[0], LIM[1] + .01, 1.25)]
        for o in (load(DONE / "stl/h_neck_cheek.stl"), mirror(load(DONE / "stl/h_neck_cheek.stl"))): g = gap(m, o, poses); m = m - clear(m, o, poses); print("  gap to the cheek of the neck, right and left", round(g, 3), "->", round(gap(m, o, poses), 3))
        m = m - add([Man.cylinder(1.52, 1.12, 1.12, 48).translate((k * 8.2, 30.2, 405.4)) for k in (-1, 1)])
    m = largest(m, n); print(n, "more", round((m - old).volume(), 2), "less", round((old - m).volume(), 2)); save(m, HERE / f"{n}.stl")

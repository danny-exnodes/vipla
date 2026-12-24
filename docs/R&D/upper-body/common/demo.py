"""Example and test: both shoulder sets as a small module (servo in its cradle, flange, module, ring, disc) for the checker in ../tools.   "$VIPLA_PY" demo.py <new folder>"""
import json, pathlib, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import trimesh, numpy as np, joints as J
out = pathlib.Path(sys.argv[1]); (out / "stl").mkdir(parents=True, exist_ok=True)
C, X = np.array([-41.7, -8.3, 374.4]), (-1, 0, 0)
M = J.at(C, X, (0, -1, 0), flip=True)                                             # left shoulder, long side to the rear, cradle open upwards
f, c = J.flange("STS3032", "horn"), J.cradle("STS3032", "horn"); p = f.parts; B = J.add
S = dict(chest_core=("chest", c.add["body"] - c.cut["body"], "resin"), pitch_servo=("chest", J.servo("STS3032"), "Feetech STS3032, uncut"), pitch_key=("chest", c.parts["key"], "resin"),
         pitch_horn=("shoulder", p["horn"], "aluminium horn of the servo"), pitch_wires=("shoulder", p["horn_pins"], "steel, four pins 1.6 mm"), pitch_flange=("shoulder", p["flange"], "resin"),
         arm_plate=("shoulder", f.add["module"] - f.cut["module"], "resin"), pin_3=("shoulder", p["pin_3"], "steel"), pin_2=("shoulder", p["pin_2"], "steel"), pitch_ring=("shoulder", p["lock_ring"], "resin"), pitch_disc=("shoulder", p["cover_disc"], "resin"))
N = dict(module="arm_plate", lock_ring="pitch_ring", cover_disc="pitch_disc", flange="pitch_flange", key="pitch_key", body="chest_core", servo="pitch_servo"); rows = []
for n, (b, m, what) in S.items():
    q = J.move(m, M).to_mesh(); trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts)).export(out / "stl" / f"{n}.stl"); rows.append(dict(name=n, file=f"{n}.stl", copies=2, kind="frame", module="demo", what=what))
kin = dict(joints=dict(shoulder_pitch=dict(parent="chest", child="shoulder", point=C.tolist(), axis=[1, 0, 0], servo="pitch_servo")), bodies={b: dict(parts=[n for n, v in S.items() if v[0] == b]) for b in ("chest", "shoulder")}, limits_deg=dict(shoulder_pitch=dict(range=[-20, 90])), sides=dict(middle=[]))
order = [J.step(c, "servo", M, "servo with horn, wires and flange into the cradle", N, ["pitch_horn", "pitch_wires", "pitch_flange"]), J.step(c, "key", M, "key over the servo until it clicks", N),
         J.step(f, "module", M, "arm onto the flange", N, ["pin_3", "pin_2"]), J.step(f, "lock_ring", M, "lock ring in, a quarter turn until it clicks", N), J.step(f, "cover_disc", M, "cover disc; goes in only on a closed lock", N)]
for name, d in (("manifest", dict(parts=rows)), ("kinematics", kin), ("build-order", dict(order=order))): (out / f"{name}.json").write_text(json.dumps(d, indent=1), encoding="utf-8")

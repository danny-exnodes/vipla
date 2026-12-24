"""Adds the bench steps that were missing in the frozen build orders of arm and head (flanges, horn and wrist post on their splines, pins into the neck post) and the words 'servo at its zero angle first'. Does nothing the second time."""
import json, pathlib
UB = pathlib.Path(__file__).resolve().parents[2]; Z = "; servo at its zero angle first"
def edit(m, new, zero=()):
    f = UB / m / "frame/build-order.json"; d = json.loads(f.read_text(encoding="utf-8")); O = d["order"]; have = {s["step"] for s in O}
    for first, step in new:                                # first: the step that mounts this list of parts gets the new one before it
        if step["step"] in have: continue
        i = next(i for i, s in enumerate(O) if first in s["parts"]); i = next(i for i, s in enumerate(O) if first in s["parts"] and s["step"] not in {q["step"] for _, q in new}); O.insert(i, {"group": "frame", **step})
    for s in O:
        if any(s["step"].startswith(z) for z in zero) and Z not in s["step"]: s["step"] += Z
    f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8"); print(m, [s["step"][:60] for s in O][:14])
J = json.loads((UB / "arm/frame/kinematics.json").read_text(encoding="utf-8"))["joints"]; el = [round(-v, 6) for v in J["elbow"]["axis"]]
edit("arm", [("a_roll_horn", dict(step="roll horn and four wires into the flange (bench)", parts=["a_roll_horn", "a_roll_wires"], way_out_world=[0, -1, 0], against=["a_roll_flange"])),
             ("a_roll_flange", dict(step="roll flange with horn onto the spline of the servo (bench)" + Z, parts=["a_roll_flange", "a_roll_horn", "a_roll_wires"], way_out_world=[0, 1, 0], against=["a_shoulder_roll_servo"])),
             ("a_elbow_flange", dict(step="elbow flange onto the spline of the servo (bench)" + Z, parts=["a_elbow_flange"], way_out_world=el, against=["a_elbow_servo"])),
             ("a_wrist_post", dict(step="wrist post onto the spline of the wrist servo (bench)" + Z, parts=["a_wrist_post"], way_out_world=[-0.310278, 0.435469, -0.845041], against=["a_wrist_servo"]))])
edit("head", [("h_pitch_flange", dict(step="pitch flange onto the spline of the servo (bench)" + Z, parts=["h_pitch_flange"], way_out_world=[-1, 0, 0], against=["h_neck_pitch_servo"])),
              ("h_pitch_pin_3", dict(step="two steel pins for the nod into the neck post (bench)", parts=["h_pitch_pin_3", "h_pitch_pin_2"], way_out_world=[1, 0, 0], against=["h_neck_post"])),
              ("h_neck_pin_3", dict(step="two steel pins for the turn into the neck post (bench)", parts=["h_neck_pin_3", "h_neck_pin_2"], way_out_world=[0, 0, -1], against=["h_neck_post"]))])
edit("torso", [], ("neck flange onto the spline", "shoulder flange onto the spline", "crunch flange onto the spline", "waist ring with horn and flange down"))

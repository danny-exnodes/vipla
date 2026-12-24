"""Give the shoulder cap its own hinge in an assembled folder: body shoulder_cap, joint cap_hinge, driven by shoulder_roll (the checker knows only fixed ratios).
Run after assemble.py or merge.py: "$VIPLA_PY" add_hinge.py <folder with kinematics.json> [ratio]"""
import json, pathlib, sys
f = pathlib.Path(sys.argv[1]) / "kinematics.json"; k = json.loads(f.read_text(encoding="utf-8")); ratio = float(sys.argv[2]) if len(sys.argv) > 2 else 0.66
B = k["bodies"]; B["shoulder"]["parts"] = [p for p in B["shoulder"]["parts"] if p != "a_cap"]; B["shoulder_cap"] = {"what": "shoulder cap, passive: carried by the cheeks of the upper arm", "parts": ["a_cap"]}
k["joints"]["cap_hinge"] = {"parent": "shoulder", "child": "shoulder_cap", "point": [-52.0, -13.5, 394.5], "axis": [0.0, 1.0, 0.0], "what": "passive hinge of the shoulder cap, 2 mm steel pin; no servo"}
k["limits_deg"]["shoulder_roll"]["drives"] = {"shoulder_roll": 1.0, "cap_hinge": ratio}
f.write_text(json.dumps(k, indent=1), encoding="utf-8"); print("cap_hinge added, ratio", ratio)

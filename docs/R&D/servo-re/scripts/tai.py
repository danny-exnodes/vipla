"""tai.py <name>: largest static load of every servo when the bought servos are replaced by cheap ones (other weight, other stall torque). Writes out/tai-<name>.json
Same search as the check of the whole robot (tools/wb, level full). Weight only: no friction, no acceleration. Model, not a measurement."""
import json, pathlib, sys, time
R = pathlib.Path(__file__).resolve().parents[4]; UB = R / "docs/R&D/upper-body"; sys.path.insert(0, str(UB / "tools"))
import numpy as np
from wb import checks, load
from wb.model import Model
from wb.pairs import Engine
# grams of the servo in the place of STS3032 (12) and of SCS0009 (10); weights: towerpro.com.tw
SETS = {"nay": (20.6, 13.2), "mg92b-sg90": (13.8, 9.0), "mg90s-sg90": (13.4, 9.0)}
if __name__ == "__main__":
    name, t0 = sys.argv[1], time.time(); big, small = SETS[name]
    load.SERVO_G.update(STS3032=big, SCS0009=small)
    m = Model.load(UB / "snapshots/5-cap-spine-blade")
    with Engine(m, 2) as e:
        r = checks.torques(e, "full"); W = load.bodies(m); mech = e.mech
        S = lambda **k: {f"{s}.{n}": v for n, v in k.items() for s in "LR"}
        crunch = lambda q: load.torques(m, mech, q, W)["crunch"]["servo_kgcm"]
        table = {f"{p}": {f"{el}": [round(crunch({**S(shoulder_pitch=p, elbow=el), "crunch": float(c)}), 2) for c in range(-25, 16, 5)] for el in (-90, -45, 0, 70)} for p in (-20, 0, 20, 45, 70, 90)}
    out = dict(set=name, grams=dict(large=big, small=small), whole_g=round(float(sum(g for g, _ in W.values()))), servos={k: dict(servo_kgcm=v["servo_kgcm"], q=v["q"]) for k, v in r["servos"].items()}, crunch_angles=list(range(-25, 16, 5)), crunch_by_shoulder_pitch_and_elbow=table, seconds=round(time.time() - t0))
    (R / f"docs/R&D/servo-re/out/tai-{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); print(name, out["whole_g"], {k: v["servo_kgcm"] for k, v in out["servos"].items()}, out["seconds"], "s")

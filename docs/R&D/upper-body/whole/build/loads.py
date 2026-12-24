"""loads.py <merged folder> <out.json>: masses per body and static load of the crunch servo with the real parts, compared with the estimate in contract.json"""
import json, pathlib, sys
UB = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(UB / "tools"))
import numpy as np
from wb import load
from wb.kin import Mechanism
from wb.model import Model
m = Model.load(pathlib.Path(sys.argv[1])); mech = Mechanism(m.kin); W = load.bodies(m); C = json.loads((UB / "contract/contract.json").read_text(encoding="utf-8")); J = mech.joints
S = lambda **k: {f"{s}.{n}": v for n, v in k.items() for s in "LR"}
crunch = lambda **q: load.torques(m, mech, q, W)["crunch"]["servo_kgcm"]
name = lambda b: b.removeprefix("L.")
mass = {name(b): round(float(g), 1) for b, (g, _) in W.items() if not b.startswith("R.")}
print("mass, g (one side for arms and legs): real / estimate of the contract"); est = C["masses_g"]
for b, g in mass.items(): print(f"  {b:12s} {g:7.1f}  {est.get(b, '')}")
total = sum(g for g, _ in W.values()); print("whole robot, g:", round(float(total)))
A = np.arange(-25, 16, 5); T = {}
print("crunch, kg cm (rated 1.5), columns: crunch", *A)
for n, q in (("arms down", {}), ("both arms forward 90", S(shoulder_pitch=90)), ("both arms back 20", S(shoulder_pitch=-20)), ("arms back 20, elbows back 90", S(shoulder_pitch=-20, elbow=-90)), ("arms back 20, elbows 70", S(shoulder_pitch=-20, elbow=70))):
    T[n] = [round(crunch(**{**q, "crunch": float(c)}), 2) for c in A]; print(f"  {n:30s}", *T[n])
fine, hold = np.arange(-25, 16), {}
for p in (-20, -10, 0, 10, 20, 30, 45, 60, 75, 90):
    ok = [int(c) for c in fine if max(crunch(**S(shoulder_pitch=p, elbow=e), crunch=float(c)) for e in (0, 35, 70)) <= 1.5]; hold[p] = [min(ok), max(ok)] if ok else None
print("crunch may be held (elbows 0 to 70):", hold)
H = C.get("hold"); print("contract:", json.dumps(H)[:500])
pathlib.Path(sys.argv[2]).write_text(json.dumps(dict(masses_g=mass, masses_contract_g=est, whole_g=round(float(total), 1), crunch_angles=A.tolist(), crunch_kgcm=T, crunch_hold=hold), indent=1), encoding="utf-8")

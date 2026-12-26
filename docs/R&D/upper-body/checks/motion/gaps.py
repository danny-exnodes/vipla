"""ROBOT=whole/out  gaps.py [rules.json]: do the pose rules forbid every contact of gaps.json, on both sides, also with the angles moved a little (0.5 deg)? Ends with 1 if not. A few seconds; run it after every change of 'avoid' or 'least_angle'."""
import json, os, sys
import core; from core import *
if len(sys.argv) > 1: core.KIN["avoid"] = json.load(open(sys.argv[1], encoding="utf8"))["avoid"]
g = np.random.default_rng(1); bad = 0
for k in json.load(open(os.path.dirname(os.path.abspath(__file__)) + "/gaps.json", encoding="utf8"))["poses"]:
    for s in "LR":
        def full(p): return {(j if j in ONCE else s + "." + j): (-x if j == "waist_yaw" and s != k["side"] else x) for j, x in p.items()}
        near = [{j: float(np.clip(x + d, *LIM[j])) for (j, x), d in zip(k["pose"].items(), g.uniform(-.5, .5, len(k["pose"])) * (z > 0))} for z in range(200)]
        free = [p for p in near if not broken(full(p))]; bad += len(free) > 0
        print(k["name"], s, "forbidden by", broken(full(k["pose"])) or "NOTHING", "| of 200 poses round it allowed:", len(free))
print("NOT OK" if bad else "OK"); sys.exit(bad > 0)

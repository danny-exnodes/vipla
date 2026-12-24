"""The complete leg, knee and ankle together: every pair of parts over the ankle box 18 x 9 deg at several knee angles, and the servo load. Writes complete.json.

    "$VIPLA_PY" complete.py [--jobs 8]            # about 5 minutes; knee alone: knee_sweep.py, first contacts: single.py"""
import argparse
import json
import pathlib
import time

import combined as C

HERE = pathlib.Path(__file__).resolve().parent
P, R = 18, 9
FULL = sorted({(p, r) for p in range(-P, P + 1, 2) for r in (-9, -6, -3, 0, 3, 6, 9)} | {(p, r) for p in range(-P, P + 1) for r in (-R, R)} | {(p, r) for p in (-P, P) for r in range(-R, R + 1)})
COARSE = [(p, r) for p in (-18, -9, 0, 9, 18) for r in (-9, 0, 9)]
KNEE = {0: FULL, 15: COARSE, 30: COARSE, 45: FULL, 60: COARSE, 75: COARSE, 90: FULL}


def main(jobs):
    C.JOBS = jobs
    tasks = [(dict(knee=float(k), ankle_pitch=float(p), ankle_roll=float(r)), False, True) for k, L in KNEE.items() for p, r in L]
    o = dict(what="complete leg, all pairs of parts; touch = overlap grew by more than 1e-6 mm3, gap = under 0.3 mm, or 0.01 mm under the designed gap where that is smaller", box=dict(pitch=[-P, P], roll=[-R, R]), knee={})
    res = C.run(tasks)
    for k, L in KNEE.items():
        q = [r for r in res if r["q"]["knee"] == k]
        d = dict(poses=len(q), unsolvable=sum("none" in r for r in q), touching={}, gap_lost={})
        for r in q:
            for n, key in (("touching", "touch"), ("gap_lost", "close")):
                for a, b in r.get(key, []):
                    d[n].setdefault(f"{a} x {b}", []).append([r["q"]["ankle_pitch"], r["q"]["ankle_roll"]])
        o["knee"][k] = d
        print("knee", k, "poses", d["poses"], "touching", {n: (len(v), v[:3]) for n, v in d["touching"].items()}, "gap lost", {n: (len(v), v[:3]) for n, v in d["gap_lost"].items()}, flush=True)
    t = time.time()
    z = C.load()
    kn = [k for k in z["knee"] if -3 <= k["knee"] <= 90]
    w, u = max(kn, key=lambda k: k["servo_worst_kgcm"]), max(kn, key=lambda k: k["servo_upright_kgcm"])
    an = max((a for a in z["ankle"] if abs(a["p"]) <= P and abs(a["r"]) <= R), key=lambda a: max(a["servo_worst"]))
    f = lambda v, r: {n: round(x / v, 2) for n, x in r.items()}
    knee, ank = {"6 V": 1.5, "4.8 V": 1.15}, {"6 V": 0.75, "4.8 V": 0.65}
    o["load"] = dict(note="static weight only: no friction, cables, acceleration; factor = rated torque / load", mass_g=z["mass_g"]["all"], knee_worst_attitude=dict(at_deg=w["knee"], kgcm=w["servo_worst_kgcm"], factor=f(w["servo_worst_kgcm"], knee)),
                     knee_upright=dict(at_deg=u["knee"], kgcm=u["servo_upright_kgcm"], factor=f(u["servo_upright_kgcm"], knee)), ankle_worst_attitude_in_box=dict(at=[an["p"], an["r"]], kgcm=max(an["servo_worst"]), factor=f(max(an["servo_worst"]), ank)),
                     hip_direct_leg_horizontal_kgcm=max(h["worst_kgcm"] for h in z["hip"]))
    print(json.dumps(o["load"]), round(time.time() - t), "s")
    (HERE / "complete.json").write_text(json.dumps(o, indent=1), encoding="utf-8")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--jobs", type=int, default=8)
    main(a.parse_args().jobs)

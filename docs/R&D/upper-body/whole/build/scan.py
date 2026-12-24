"""scan.py <merged folder outside the module folders> random|waist|file [jobs] [seed] [number or poses.json]: contacts at poses of my own; random = all joints, left and right different, inside limits and pose rules"""
import sys, itertools, json, collections
sys.path.insert(0, "docs/R&D/upper-body/tools")
import numpy as np
def main():
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    folder, what = sys.argv[1:3]; jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 6; g = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 7)
    S = lambda **k: {f"{s}.{n}": v for n, v in k.items() for s in "LR"}
    with Engine(Model.load(folder), jobs) as E:
        m = E.mech; J = m.joints; Q = []; raw = False
        if what == "waist":                              # legs raised, waist turned: from which arm angle on is it free? no rules
            raw = True
            for hp, w, sp, el in itertools.product((21, 45), (15, 30), range(0, 91, 10), (-30, 0, 35, 70)): Q.append({"waist_yaw": w, **S(hip_pitch=hp, shoulder_pitch=sp, elbow=el)})
        elif what == "random":                           # left and right different, all joints
            n = int(sys.argv[5]) if len(sys.argv) > 5 else 400
            for _ in range(n):
                q = {j: float(np.round(g.uniform(lo, hi) if g.random() < .6 else g.choice([lo, hi, 0]), 1)) for j, (lo, hi) in J.items()}
                for j in q:
                    if j.split(".")[-1] in ("knee", "ankle_pitch", "ankle_roll", "hip_roll") and g.random() < .7: q[j] = 0.0
                Q.append(q)
        elif what == "file": Q = json.load(open(sys.argv[5])); raw = True
        if not raw:
            P = []
            for q in Q:
                for p in checks.beside(m, checks.lifted(m, q)):
                    if checks.lifted(m, p) == p and not checks.forbidden(m.kin, p): P.append({j: v for j, v in p.items() if v})
            Q = P
        ok = []
        for q in Q:
            try: E.transforms(q); ok.append(q)
            except Exception as e: print("no solution", type(e).__name__, str(e)[:80])
        print(len(Q), "poses,", len(ok), "solved", flush=True)
        by = collections.defaultdict(list)
        hooks = checks.catches(m)
        for c, more in checks.excess(E, ok):
            if checks.round_seat(E, c): continue
            by[c.a, c.b].append((round(more, 2), c.q))
        for k, r in sorted(by.items(), key=lambda t: -max(x[0] for x in t[1])):
            v, q = max(r, key=lambda x: x[0]); print(f"{k[0]} x {k[1]}: {v} mm3, {len(r)} poses, worst {q}")
        if what == "waist":
            bad = {json.dumps(q, sort_keys=True) for r in by.values() for _, q in r}
            for hp, w in itertools.product((21, 45), (15, 30)):
                print(hp, w, {el: [sp for sp in range(0, 91, 10) if json.dumps({"waist_yaw": w, **S(hip_pitch=hp, shoulder_pitch=sp, elbow=el)}, sort_keys=True) in bad] for el in (-30, 0, 35, 70)})
        json.dump([[*k, r] for k, r in by.items()], open(f"{folder}-{what}.json", "w"))
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main()

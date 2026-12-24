"""Smallest gap of the new parts to everything that moves: ankle grid +-18 / +-9 (7 x 5) and knee -3..90 (step 6).  -> gaps.json"""
from tests import *
def run(q):
    P, bone = build(); G = frame(bone, q); o = {}
    M = [n for n in G if body(n) not in ("shin", "servo_ankle_upper", "servo_ankle_lower")]
    for a, g in P.items():
        for n in M:
            d = g.min_gap(G[n], .6); v = ov(g, G[n]) if d < .02 else 0
            if d < .6: o[f"{a} x {n}"] = (round(d, 2), round(v, 3), str(q))
    return o
if __name__ == "__main__":
    J = [dict(ankle_pitch=float(p), ankle_roll=float(r)) for p in range(-18, 19, 6) for r in (-9, -4.5, 0, 4.5, 9)] + [dict(knee=float(k)) for k in range(-3, 91, 6)] + [dict(knee=90.)]
    W = {}
    with ProcessPoolExecutor(5) as ex:
        for o in ex.map(run, J):
            for k, v in o.items():
                if k not in W or v[0] < W[k][0]: W[k] = v
    # same for the present shell, for comparison
    (HERE / "gaps.json").write_text(json.dumps(W, indent=0)); [print(k, v) for k, v in sorted(W.items(), key=lambda q: q[1][0])]

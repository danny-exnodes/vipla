"""Movement of the parts changed by ../build/snap_lower.py: every pair with one of them, ankle box 18 x 9 deg at knee 0, 45 and 90 deg, and the knee from -3 to 90 deg.

    "$VIPLA_PY" snap_lower_motion.py [jobs] [fast]        # writes snap-lower.json"""
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import combined as C
import complete as K

HERE = pathlib.Path(__file__).resolve().parent
CHANGED = {"cup_liner_out", "cup_liner_inn", "cup_plug_out", "cup_plug_in", "knee_post_insert", "shin_shell", "shin_bone", "servo_clamp_top", "servo_clamp_mid", "ankle_core", "ankle_column", "ankle_cross",
           "ankle_hub_out", "ankle_hub_in", "ankle_disc_out", "ankle_disc_in", "ankle_pin_pitch", "foot_riser", "foot_base", "ball_stud_up", "ball_stud_lo", "sole_pin_1", "sole_pin_2", "sole_pin_3", "sole_welt", "sole_outsole",
           "toe_cap", "heel_shell", "heel_tab", "instep_plate", "foot_strap", "foot_disc_out", "foot_disc_in",
           *(f"{a}_{b}{c}" for b in ("upper", "lower") for a, c in (("ankle_horn", ""), ("ankle_ball_pin", ""), ("ankle_rod", ""), ("ankle_cup", "_horn"), ("ankle_cup", "_foot")))}
_P = {}


def one(q):
    L = C.leg()
    k = tuple(q)
    if k not in _P:
        assert not CHANGED - set(L.body), CHANGED - set(L.body)
        _P[k] = [p for p in C.pairs_moving(L, {n: 3.7 for n in q}) if p[0] in CHANGED or p[1] in CHANGED]
    t, c = C.check(L, _P[k], L.mech.pose(**q)[0])
    return q, len(_P[k]), t, c


if __name__ == "__main__":
    jobs, fast = int(sys.argv[1]) if len(sys.argv) > 1 else 4, "fast" in sys.argv
    t0 = time.time()
    box = [(0.0, a) for a in K.COARSE] if fast else [(float(k), a) for k, L in ((0, K.FULL), (45, K.COARSE), (90, K.COARSE)) for a in L]
    T = [dict(knee=k, ankle_pitch=float(p), ankle_roll=float(r)) for k, (p, r) in box] + [dict(knee=float(k)) for k in range(-3, 91, 15 if fast else 3)]
    o = {}
    with ProcessPoolExecutor(jobs) as ex:
        R = list(ex.map(one, T))
    for q, n, t, c in R:
        w = "ankle box" if "ankle_pitch" in q else "knee sweep"
        d = o.setdefault(w, dict(poses=0, pairs=n, touching={}, gap_lost={}))
        d["poses"] += 1
        for L, key in ((t, "touching"), (c, "gap_lost")):
            for a, b in L:
                d[key].setdefault(f"{a} x {b}", []).append([q.get("knee"), q.get("ankle_pitch"), q.get("ankle_roll")])
    for w, d in o.items():
        print(w, d["poses"], "poses", d["pairs"], "pairs", {k: [(n, len(v), v[:2]) for n, v in d[k].items()] for k in ("touching", "gap_lost")})
    (HERE / "snap-lower.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print(round(time.time() - t0), "s")

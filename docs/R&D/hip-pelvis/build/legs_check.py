"""Both legs with knee and ankle: lower legs against the other leg and against the hip module; and the angle where the first 0.3 mm gap is lost. "$VIPLA_PY" legs_check.py [limits|legs]"""
import motion_check as mc
from motion_check import *
sys.path.insert(0, str(ROOT / "motion"))
import sim
KN = json.load(open(STL.parent / "kinematics.json"))
def near(a, b, r):
    return 9. if bbgap(a, b) > r else a.min_gap(b, r)
def leg_solids(q):
    M = sim.Mechanism(KN); T_ = M.pose(hip=0., knee=q[0], ankle_pitch=q[1], ankle_roll=q[2])[0]; out = {}
    for b, v in KN["bodies"].items():
        if b == "thigh": continue
        for n in v["parts"]:
            if n not in CACHE: CACHE[n] = old(n)
            out[n] = T(CACHE[n], T_[b])
    out.update(mc.TH); return out
CACHE = {}
def legs(a):
    if not hasattr(mc, "P"): mc.setup()
    p, r, q, p2, r2, q2 = a; A = {n: T(m, Mr(r) @ Mp(p)) for n, m in leg_solids(q).items()}
    B = {n: T(m, MIR @ Mr(r2) @ Mp(p2)) for n, m in leg_solids(q2).items()}
    g = (9., "", ""); cand = [(n, m, k, o) for n, m in A.items() for k, o in B.items() if bbgap(m, o) < 3]
    for n, m, k, o in cand:
        d = m.min_gap(o, 3.); g = min(g, (d, n, k))
    h = (9., "", ""); hip = {n: v[1] for n, v in mc.P.items() if v[0] == "pelvis"}; hip.update({"Y_" + n: T(v[1], Mr(r)) for n, v in mc.P.items() if v[0] == "yoke"}); hip.update({"F_" + n: T(v[1], Mr(r) @ Mp(p)) for n, v in mc.P.items() if v[0] == "flange"})
    for n in hip:
        for k, m in A.items():
            if k in mc.TH: continue
            if bbgap(hip[n], m) < 3: h = min(h, (hip[n].min_gap(m, 3.), n, k))
    return a, tuple(np.round(g[0], 2) if i == 0 else g[i] for i in range(3)), tuple(np.round(h[0], 2) if i == 0 else h[i] for i in range(3))
def lim(a):
    p, r = a
    try: p_pins(p); r_pins(r)
    except ValueError: return a, [('linkage at its dead point',)]
    return a, [(o[1], o[2], o[5], o[6]) for o in mc.one((p, r)) if not mc_ok(o)]
def mc_ok(o): return ({o[1], o[2]} == {"hip_yoke", "hip_flange"} and o[6] >= .185) or (o[1] in ("pitch_horn", "roll_horn") and "servo" in o[2]) or ("bearing" in o[1] and o[5] < .06) or ({o[1], o[2]} == {"hip_yoke", "pelvis_frame"} and o[6] >= .195) or o[6] >= .2
if __name__ == "__main__":
    t = time.time(); R = {}
    with ProcessPoolExecutor(8) as ex:
        if "legs" not in sys.argv:
            for name, poses in dict(forward=[(p, 0) for p in range(46, 72)], forward_20_out=[(p, 20) for p in range(46, 66)], rearward=[(-p, 0) for p in range(11, 17)], rearward_20_out=[(-p, 20) for p in range(11, 17)], rearward_5_in=[(-p, -5) for p in range(11, 17)],
                                    outward=[(0, r) for r in range(21, 42)], outward_45_fwd=[(45, r) for r in range(21, 34)], inward=[(0, -r) for r in range(6, 14)], inward_45_fwd=[(45, -r) for r in range(6, 14)]).items():
                hit = next(((a, b) for a, b in ex.map(lim, poses) if b), None); R[name] = hit; print(name, hit and (hit[0], hit[1][:3]), flush=True)
        if "limits" not in sys.argv:
            zero = (0, 0, 0); P_ = []
            an = [(s * 18, u * 9) for s in (-1, 1) for u in (-1, 1)]
            P_ += [(p, r, (0, *a), p, r, (0, *a)) for p in (-10, 0, 45) for r in (-5, 0, 20) for a in [(0, 0)] + an]                    # both alike, knee straight, ankle corners
            P_ += [(p, r, (k, 0, 0), p, r, (k, 0, 0)) for k, rr in ((45, {-10: -2, 0: -4, 45: -5}), (90, {-10: 13, 0: 6.5, 45: -4.5})) for p, r in rr.items()]
            P_ += [(p, r, (k, 0, 0), 0, 0, zero) for p in (-10, 0, 45) for r in (-5, 0, 20) for k in (45, 90)]                          # one bent leg beside a straight one
            P_ += [(45, -5, zero, -10, -5, zero), (45, -5, zero, -10, -5, (90, 0, 0)), (45, 20, (90, 0, 0), 45, 20, (90, 0, 0)), (-10, 20, (90, 0, 0), -10, 20, (90, 0, 0))]
            L_ = []
            for a, g, h in ex.map(legs, P_):
                L_.append((a, g, h))
                if g[0] < .3 or h[0] < .3: print("NEAR", a, g, h, flush=True)
            R["legs"] = L_; print("poses", len(P_), "smallest between legs", min(x[1] for x in L_), "lower leg to hip module", min(x[2] for x in L_))
    json.dump(R, open(OUT / ("limits.json" if "limits" in sys.argv else "legs.json"), "w"), default=str); print(round(time.time() - t), "s")

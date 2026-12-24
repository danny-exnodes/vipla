"""Gaps of the hip frame over the range. "$VIPLA_PY" motion_check.py [quick]"""
import sys, time, itertools
from concurrent.futures import ProcessPoolExecutor
from frame_pelvis import *
LEG = [n for b in ("thigh", "servo_knee", "front_slide", "horn_knee") if b in K["bodies"] for n in K["bodies"][b]["parts"]]
GONE = [n for n in LEG if n.startswith("screw_hip")]
def setup():
    global P, TH, PEL
    P = build(); new = {n for n, v in P.items() if v[0] == "thigh"}
    TH = {n: P[n][1] for n in new}; import os
    for n in LEG:
        if n in new or n in GONE: continue
        f = OUT / f"{n}.stl"; TH[n] = THIGH_MOD[n]() if n in THIGH_MOD else old(n)
    PEL = {n: v[1] for n, v in P.items() if v[0] == "pelvis"}; PEL.update({"R_" + n: T(m, MIR) for n, m in PEL.copy().items() if n not in ("pelvis_frame", "waist_servo", "waist_horn", "stand_tube", "waist_key")})
# pairs that touch by design (bearing fits, pins in their holes, thrust faces)
def meant(a, b):
    s = {a, b}
    FIT = [{"pitch_shaft", "bearing_pitch_out"}, {"pitch_shaft", "bearing_pitch_in"}, {"roll_shaft", "bearing_roll_rear"}, {"roll_shaft", "bearing_roll_front"}, {"hip_yoke", "hip_flange"}, {"pitch_link", "pitch_arm_pin"}, {"roll_link", "roll_arm_pin"},
           {"pitch_link", "pitch_crank_pin"}, {"roll_link", "roll_crank_pin"}, {"pitch_servo", "pitch_horn"}, {"roll_servo", "roll_horn"}, {"bearing_pitch_in", "hip_flange"}, {"bearing_pitch_out", "hip_flange"}]
    return s in FIT
def bbgap(a, b):
    p, q = np.array(a.bounding_box()), np.array(b.bounding_box()); return max((p[:3] - q[3:]).max(), (q[:3] - p[3:]).max())
def one(pr):
    if "P" not in globals(): setup()
    p, r = pr; out = []
    yo = {n: v[1] for n, v in P.items() if v[0] == "yoke"}; A, B = p_pins(p); A0 = p_pins(0)[0]
    a0, a1 = solve(SP, 6, 270., 8.5, 270., 0), solve(SP, 6, 270., 8.5, 270., p)
    turn = T(T(P["pitch_horn"][1], Li).translate((0, -SP[0], -SP[1])).rotate((a1 - a0, 0, 0)).translate((0, *SP)), L)
    yo.update(pitch_horn=turn, pitch_crank_pin=p_crankpin(p), pitch_link=p_link(p))
    fl = {n: T(v[1], Mp(p)) for n, v in P.items() if v[0] == "flange"}; th = {n: T(m, Mp(p)) for n, m in TH.items()}
    pe = dict(PEL); 
    g0, g1 = solve(SR, 6, -50., 9., -30., 0), solve(SR, 6, -50., 9., -30., -r)
    pe.update(roll_horn=T(P["roll_horn"][1], rot(np.array([-17., 0, 274.5]), np.array([0, 1., 0]), -(g1 - g0))), roll_crank_pin=r_crankpin(r), roll_link=r_link(r))
    def cmp(XA, XB, tag):
        for a, m in XA.items():
            for b, q in XB.items():
                if a == b or bbgap(m, q) > .32: continue
                v = (m ^ q).volume(); g = 0 if v > .02 else m.min_gap(q, .32)
                if meant(a, b) and v < .06 and not ({a, b} == {"hip_yoke", "hip_flange"} and g < .19): continue
                if g < .295: out.append((tag, a, b, p, r, round(v, 2), round(g, 2)))
    if r == 0: cmp(yo, {**fl, **th}, "pitch"); cmp({"pitch_link": yo["pitch_link"], "pitch_horn": turn}, {n: yo[n] for n in ("hip_yoke", "pitch_cover", "pitch_servo", "spacer_pitch")}, "yoke")
    M = Mr(r); mv = {n: T(m, M) for n, m in {**yo, **fl, **th}.items()}
    cmp(mv, pe, "roll"); cmp({"roll_link": pe["roll_link"], "roll_horn": pe["roll_horn"]}, {n: PEL[n] for n in PEL}, "drive")
    big = [n for n in mv if bbgap(mv[n], T(mv[n], MIR)) < 5]
    cmp(mv, {"R_" + n: T(m, MIR) for n, m in mv.items() if np.array(m.bounding_box())[3] > -6}, "legs")
    return out
THIGH_MOD = {}
def run(P_, R_, n=8):
    t = time.time(); res = {}
    with ProcessPoolExecutor(n) as ex:
        for o in ex.map(one, list(itertools.product(P_, R_))):
            for tag, a, b, p, r, v, g in o:
                k = (tag, a, b); w = res.setdefault(k, [0, 9, []]); w[0] = max(w[0], v); w[1] = min(w[1], g); w[2].append((p, r))
    for k, w in sorted(res.items(), key=lambda t: -t[1][0]): print(k, "max mm3", w[0], "gap", w[1], "at", w[2][:3], len(w[2]))
    print("poses", len(P_) * len(R_), "seconds", round(time.time() - t, 1)); return res
if __name__ == "__main__":
    run((-10, 0, 20, 45), (-5, 0, 20)) if "quick" in sys.argv else run(range(-10, 46, 5), (-5, -2, 0, 5, 10, 15, 20))

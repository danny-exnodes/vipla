"""Static torque of the hip servos. Upright robot, weight only, no friction. Resin 1.15, steel 7.85 g/cm3."""
from frame_pelvis import *
from motion_check import LEG
def masses():
    P = build(); new = {n for n, v in P.items() if v[0] == "thigh"}; g, c = 0., np.zeros(3)
    import re; metal = re.compile("screw|pin|rod|ball_stud|wire|link$|link_dowel|horn|sleeve"); SV = {"knee_servo": 20.6, "ankle_servo_upper": 13.2, "ankle_servo_lower": 13.2}
    def a(m, q): nonlocal g, c; t = tm(m); g += q; c = c + q * t.center_mass
    for b, v in K["bodies"].items():
        for n in v["parts"]:
            if n.startswith("screw_hip") or n in new: continue
            m = old(n); a(m, SV.get(n, m.volume() * (7.85e-3 if metal.search(n) else 1.15e-3)))
    for n in new: a(P[n][1], P[n][1].volume() * 1.15e-3)
    leg = (g, c / g)
    out = []
    for bodies in (("flange",), ("yoke", "pitch_horn", "pitch_link")):
        g, c = 0., np.zeros(3)
        for n, v in P.items():
            if v[0] in bodies: a(v[1], 20.6 if n == "pitch_servo" else v[1].volume() * (1.15e-3 if n in ("hip_yoke", "pitch_cover", "hip_flange") or n.startswith("spacer") else 7.85e-3) if n != "pitch_horn" else 0.)
        out.append((g, c / g))
    return leg, *out
def ratio(S, r, a, R, b, t, e=.05): return 2 * e / abs(solve(S, r, a, R, b, t + e) - solve(S, r, a, R, b, t - e))
def table():
    leg, fl, yo = masses(); res = []
    for p in np.arange(-10, 45.1, 2.5):
        for r in np.arange(-5, 20.1, 2.5):
            A, B = Mr(r), Mr(r) @ Mp(p); q = [(leg[0], ap(B, leg[1])), (fl[0], ap(B, fl[1])), (yo[0], ap(A, yo[1]))]; pp, u = ap(A, P0), A[:3, :3] @ U
            tp = sum(m * np.cross(c - pp, [0, 0, -1.]) @ u for m, c in q[:2]) / 1e4; tr = sum(m * np.cross(c - PR, [0, 0, -1.]) @ [0, 1., 0] for m, c in q) / 1e4
            kp, kr = 1 / ratio(SP, 6, 270., 8.5, 270., p), 1 / ratio(SR, 6, -50., 9., -30., -r)
            res.append((p, r, tp, tr, kp, kr, 1.5 * kp / max(abs(tp), 1e-6), 1.5 * kr / max(abs(tr), 1e-6)))
    return leg, fl, yo, np.array(res)
ap = lambda M, p: M[:3, :3] @ np.asarray(p) + M[:3, 3]
if __name__ == "__main__":
    leg, fl, yo, R = table(); at = lambda p, r: R[(R[:, 0] == p) & (R[:, 1] == r)][0]
    i, j = R[:, 6].argmin(), R[:, 7].argmin()
    o = dict(basis="STS3032 rated 1.5 kg cm at 6 V (1.15 at 4.8 V); static, upright, no friction", leg_g=round(leg[0], 1), leg_com=leg[1].round(2).tolist(), flange_g=round(fl[0], 1), yoke_g=round(yo[0], 1),
             pitch_45=dict(kgcm=round(at(45, 0)[2], 2), factor=round(at(45, 0)[6], 2)), roll_20=dict(kgcm=round(at(0, 20)[3], 2), factor=round(at(0, 20)[7], 2)),
             worst_pitch=dict(pitch=R[i, 0], roll=R[i, 1], kgcm=round(R[i, 2], 2), ratio=round(R[i, 4], 2), factor=round(R[i, 6], 2)), worst_roll=dict(pitch=R[j, 0], roll=R[j, 1], kgcm=round(R[j, 3], 2), ratio=round(R[j, 5], 2), factor=round(R[j, 7], 2)))
    json.dump(o, open(OUT / "load.json", "w"), indent=1); print(json.dumps(o, indent=1))

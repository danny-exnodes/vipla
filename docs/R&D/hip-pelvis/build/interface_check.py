"""Interface test on the saved files of ../out: hip module (frame + armour, both sides) against both complete legs, leg against leg, and the present VPII abdomen in waist yaw.
The inside of the leg and of the frame is not tested again.   "$VIPLA_PY" interface_check.py [legs] [gaps] [waist]   -> ../out/interface-check.json"""
import sys, time, itertools
from concurrent.futures import ProcessPoolExecutor
from frame_pelvis import *
sys.path.insert(0, str(ROOT / "motion"))
import sim
O = ROOT / "out"; KL = json.load(open(STL.parent / "kinematics.json")); ABD = pathlib.Path("D:/Projects/Danny/en-gunpla/docs/vipla/frames/VPII/links/abdomen.stl")
def setup():
    global S, PM, BODY, LEG, KIN
    PM = {p["name"]: p for p in json.load(open(O / "manifest.json"))["parts"]}; S = {n: man(trimesh.load(O / "stl" / p["file"])) for n, p in PM.items()}
    KIN = json.load(open(O / "kinematics.json")); BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}
    LEG = [n for n in BODY if n not in S or PM[n]["module"] == "leg"]
    for n in LEG:
        if n not in S: S[n] = old(n)
def hip(p, r):
    """(pelvis side parts, yoke side parts) of the left side"""
    M = Mr(r); pel = {n: S[n] for n in S if BODY.get(n) == "pelvis"}; yo = {n: T(S[n], M) for n in S if BODY.get(n) == "yoke"}; fl = {n: T(S[n], M @ Mp(p)) for n in S if BODY.get(n) == "flange"}
    a0, a1 = solve(SP, 6, 270., 8.5, 270., 0), solve(SP, 6, 270., 8.5, 270., p)
    yo["pitch_horn"] = T(T(T(S["pitch_horn"], Li).translate((0, -SP[0], -SP[1])).rotate((a1 - a0, 0, 0)).translate((0, *SP)), L), M); yo["pitch_link"] = T(p_link(p), M); yo["pitch_crank_pin"] = T(p_crankpin(p), M)
    g0, g1 = solve(SR, 6, -50., 9., -30., 0), solve(SR, 6, -50., 9., -30., -r)
    pel.update(roll_horn=T(S["roll_horn"], rot(np.array([-17., 0, 274.5]), np.array([0, 1., 0]), -(g1 - g0))), roll_crank_pin=r_crankpin(r), roll_link=r_link(r))
    return pel, yo, fl
MECH = {}
def leg(p, r, k=0., ap_=0., ar=0.):
    q = (k, ap_, ar)
    if q not in MECH: MECH[q] = sim.Mechanism(KL).pose(hip=0., knee=k, ankle_pitch=ap_, ankle_roll=ar)[0]
    M = Mr(r) @ Mp(p); return {n: T(S[n], M @ MECH[q][BODY[n]]) for n in LEG}
def cross(A, B, tag, out, tol=.03, reach=None, skip=lambda a, b: False):
    na, nb = list(A), list(B); a = np.array([A[n].bounding_box() for n in na]); b = np.array([B[n].bounding_box() for n in nb]); e = reach or 0.
    g = np.maximum((a[:, None, :3] - b[None, :, 3:]).max(2), (b[None, :, :3] - a[:, None, 3:]).max(2)); cnt = 0
    for i, j in zip(*np.nonzero(g < e)):
        x, y = na[i], nb[j]
        if skip(x, y): continue
        cnt += 1; v = (A[x] ^ B[y]).volume()
        if v > tol: out.append((tag, x, y, round(v, 2), 0.))
        elif reach:
            d = A[x].min_gap(B[y], reach)
            if d < reach: out.append((tag, x, y, round(v, 3), round(d, 3)))
    return cnt
mirr = lambda D: {"R_" + n: T(m, MIR) for n, m in D.items()}
MIDN = ("pelvis_frame", "waist_servo", "waist_horn", "waist_key", "front_cover", "rear_plate", "crotch_plate")
def fixed(pel, drop=("stand_tube", "stand_plug", "waist_horn")): d = {n: m for n, m in pel.items() if n not in drop}; d.update({n: m for n, m in mirr(pel).items() if n[2:] not in drop + MIDN}); return d
FIT = {"hip_yoke": {"hip_flange"}, "hip_flange": {"hip_yoke", "bearing_pitch_in", "bearing_pitch_out"}}
def pair(a):
    """a = (left pose, right pose, reach); pose = (pitch, roll, knee, ankle pitch, ankle roll)"""
    if "S" not in globals(): setup()
    l, r, reach = a; out = []; pl, yl, fl = hip(*l[:2]); pr, yr, fr = hip(*r[:2]); A, B = leg(*l), mirr(leg(*r)); pel = {n: m for n, m in fixed(pl).items() if not n.startswith("R_roll_")}; pel.update({n: m for n, m in mirr(pr).items() if n.startswith("R_roll_")})
    c = cross(A, pel, "leg-pelvis", out, reach=reach); c += cross(A, yl, "leg-own yoke", out, reach=reach); c += cross(A, mirr({**yr, **fr}), "leg-other yoke", out, reach=reach); c += cross(A, B, "leg-leg", out, reach=reach)
    c += cross({**yl, **fl}, pel, "yoke-pelvis", out, reach=reach, skip=lambda x, y: "roll_shaft" in (x, y) or (x, y) in (("roll_arm_pin", "roll_link"), ("hip_yoke", "roll_link"))) + cross({**yl, **fl}, mirr({**yr, **fr}), "yoke-yoke", out, reach=reach)
    armour = [n for n in S if PM.get(n, {}).get("kind") == "shell" and BODY.get(n) == "yoke"]; c += cross({n: yl[n] for n in armour}, {**fl, **{n: yl[n] for n in ("pitch_horn", "pitch_link", "pitch_crank_pin")}}, "yoke armour-flange", out, reach=reach)
    return l, r, out, c
def waist(a):
    if "S" not in globals(): setup()
    y, l, r = a; out = []; ab = {"abdomen": T(man(trimesh.load(ABD)), rot(np.array([0, 7.58, 289.5]), np.array([0, 0, 1.]), y))}; pl, yl, fl = hip(*l[:2]); pr, yr, fr = hip(*r[:2])
    H = {**fixed(pl), **yl, **fl, **mirr({**yr, **fr}), **leg(*l), **mirr(leg(*r))}; c = cross(ab, H, "waist", out, reach=.3); return y, (l, r), out, c
def table(rows):
    w = {}
    for l, r, out, c in rows:
        for t, x, y, v, d in out:
            q = w.setdefault((t, x, y), [0., 9., None, []]); q[3].append((l, r))
            if (v, -d) > (q[0], -q[1]) or q[2] is None: q[2] = (l, r)
            q[0] = max(q[0], v); q[1] = min(q[1], d)
    return sorted(w.items(), key=lambda k: (-k[1][0], k[1][1]))
def show(name, rows, t, n=40):
    W_ = table(rows); hit = sum(1 for q in rows if any(o[3] > .03 for o in q[2])); print(f"== {name}: poses {len(rows)}, poses with contact {hit}, close pairs tested {sum(q[3] for q in rows)}, {time.time() - t:.0f} s", flush=True)
    for k, q in W_[:n]: print("  ", k, "mm3", q[0], "gap", q[1], "worst at", q[2], "poses", len(q[3]))
    return dict(poses=len(rows), with_contact=hit, close_pairs=sum(q[3] for q in rows), pairs=[dict(kind=k[0], a=k[1], b=k[2], mm3=q[0], gap=q[1], worst=q[2], poses=len(q[3]), all=q[3][:60]) for k, q in W_])
if __name__ == "__main__":
    f = O / "interface-check.json"; RES = json.load(open(f)) if f.exists() else {}; do = sys.argv[1:] or ["legs", "gaps", "waist"]
    P_, R_ = range(-10, 46, 5), (-5, 0, 5, 10, 15, 20); e = lambda p, r, k=0: (p, r, k, 0, 0)
    with ProcessPoolExecutor(8) as ex:
        if "legs" in do:
            for k in (0, 90):
                t = time.time(); RES[f"both legs alike, knee {k}"] = show(f"both legs alike, knee {k}", list(ex.map(pair, [(e(p, r, k), e(p, r, k), None) for p in P_ for r in R_])), t)
                t = time.time(); RES[f"left leg moves, right straight, knee {k}"] = show(f"left leg moves, right straight, knee {k}", list(ex.map(pair, [(e(p, r, k), e(0, 0), None) for p in P_ for r in R_])), t)
            t = time.time(); q = [(e(45, r, k), e(-10, s, j)) for r in (-5, 0, 20) for s in (-5, 0, 20) for k in (0, 90) for j in (0, 90)]; RES["step 45 / -10"] = show("step 45 / -10", list(ex.map(pair, [(a, b, None) for a, b in q] + [(b, a, None) for a, b in q])), t)
        if "gaps" in do:
            t = time.time(); RES["gaps under 0.3 at 12 corner poses"] = show("gaps under 0.3", list(ex.map(pair, [(e(p, r), e(p, r), .3) for p in (-10, 0, 20, 45) for r in (-5, 0, 20)])), t, 60)
        if "waist" in do:
            t = time.time(); rows = list(ex.map(waist, [(y, e(*a), e(*b)) for y in range(-70, 71, 5) for a, b in (((0, 0), (0, 0)), ((45, 20), (45, 20)), ((-10, 20), (45, -5)))])); RES["waist yaw, present abdomen"] = show("waist yaw", rows, t)
    json.dump(RES, open(f, "w"), indent=1, default=str)

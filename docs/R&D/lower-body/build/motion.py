"""Movement of the replaced shin, ankle, thigh and hip cover parts on ../out.   "$VIPLA_PY" motion.py [leg] [hip] [waist] [load]   -> ../out/motion.json
leg   one leg, every pair with a part of CHANGED, knee 0-90 x ankle +-18 / +-9: overlap growth, lost gaps, smallest gaps (method of ../../leg-snap/motion/complete.py)
hip   both legs, hip and pelvis: CHANGED against everything of the other leg, pelvis and yokes, and the reverse (method of ../../hip-pelvis/build/interface_check.py); at the smallest allowed roll with both knees alike. PELVIS (rear plate, plug) against both legs, yokes and roll links
waist PELVIS against the present VPII abdomen, waist +-30
load  static load factors with the present weights (methods of ../../leg-snap/motion/combined.py and ../../hip-pelvis/build/hip_load.py)"""
import json
import os
import pathlib
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))      # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
OUT = LB / "out"
sys.path[:0] = [str(RD / "leg-snap/motion"), str(RD / "leg-snap/build")]
sys.path.append(str(RD / "hip-pelvis/build"))
import numpy as np  # noqa: E402

LEGS = pathlib.Path(tempfile.gettempdir()) / f"vipla-{LB.name}-leg"      # the left leg alone, in the form sim.Leg reads
CHANGED = ["shin_half_out", "shin_half_inn", "collar_half_out", "collar_half_inn", "shin_front_plate", "calf_strip", "calf_spear", "shin_crest", "shin_bone", "cup_liner_out", "cup_liner_inn", "ankle_ring_inn", "ankle_ring_out", "thigh_spear", "thigh_shell_outer", "thigh_shell_inner", "knee_barrel", "knee_barrel_gap", "knee_block", "link_dowel",
           "thigh_slot", "arch_side_in", "arch_side_out", "knee_skirt", "front_plate", "knee_drum_out", "ankle_cup_upper_horn", "ankle_cup_upper_foot", "ankle_cup_lower_horn", "ankle_cup_lower_foot", "thigh_carbon_front", "sole_pin_1", "sole_pin_2", "sole_pin_3", "knee_pin_upper", "knee_pin_lower"]      # second line: changed by printable.py
PELVIS = ["rear_plate", "stand_plug", "roll_cover"]
JOBS = int(os.environ.get("VIPLA_JOBS", 5))
read = lambda f: json.loads(f.read_text(encoding="utf-8"))


def leg_folder():
    shutil.rmtree(LEGS, ignore_errors=True)
    (LEGS / "stl").mkdir(parents=True)
    m, k = read(OUT / "manifest.json"), read(OUT / "kinematics.json")
    m["parts"] = [p for p in m["parts"] if p["module"] == "leg"]
    names = {p["name"] for p in m["parts"]}
    for p in m["parts"]:
        shutil.copyfile(OUT / "stl" / p["file"], LEGS / "stl" / p["file"])
    own = read(RD / "leg-snap/build/out/kinematics.json")      # joints of the leg alone; members from ../out
    own["bodies"] = {b: {**v, "parts": k["bodies"][b]["parts"]} for b, v in own["bodies"].items()}
    assert {n for v in own["bodies"].values() for n in v["parts"]} == names
    (LEGS / "stl/manifest.json").write_text(json.dumps(m), encoding="utf-8")
    (LEGS / "kinematics.json").write_text(json.dumps(own), encoding="utf-8")


def low():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def pmap(f, J, c=1):
    with ProcessPoolExecutor(JOBS, initializer=low) as ex:
        return list(ex.map(f, J, chunksize=c))


_L = None


def one(a):
    global _L
    import combined as C
    import sim
    if _L is None:
        _L = C._L = sim.Leg(folder=LEGS, hip_servo=False)
        _L.P = [p for p in C.pairs_moving(_L, dict(knee=3.7, ankle_pitch=3.7, ankle_roll=3.7)) if set(p) & set(CHANGED)]
    q, gaps = a
    T = _L.mech.pose(**q)[0]
    touch, close = C.check(_L, _L.P, T)
    r = dict(q=q, pairs=len(_L.P), touch=touch, close=close)
    if gaps:
        r["gap"] = {}
        for x, y in _L.P:
            if _L.near(x, y, np.linalg.inv(T[_L.body[x]]) @ T[_L.body[y]], .5):
                g = _L.gap(x, y, T, .5)
                if g < .45:
                    r["gap"][f"{x} x {y}"] = round(g, 3)
    return r


COARSE = [dict(knee=float(k), ankle_pitch=float(p), ankle_roll=float(r)) for k in (0, 15, 30, 45, 60, 75, 90) for p in (-18, -9, 0, 9, 18) for r in (-9, 0, 9)]
FINE = [dict(knee=float(k), ankle_pitch=float(p), ankle_roll=float(r)) for k in (0, 90) for p in range(-18, 19, 3) for r in (-9, -6, -3, 0, 3, 6, 9)] + [dict(knee=float(k)) for k in (-1, *range(0, 91, 3))]


def leg():
    R = pmap(one, [(q, False) for q in FINE], 4) + pmap(one, [(q, True) for q in COARSE], 3)
    w, t, c = {}, {}, {}
    for r in R:
        for k, g in r.get("gap", {}).items():
            if k not in w or g < w[k][0]:
                w[k] = [g, r["q"]]
        for n, d in (("touch", t), ("close", c)):
            for p in r[n]:
                d.setdefault(" x ".join(p), []).append(r["q"])
    print("leg poses", len(R), "pairs", R[0]["pairs"], "\n touching", {k: (len(v), v[0]) for k, v in t.items()}, "\n gap lost", {k: (len(v), v[0]) for k, v in c.items()})
    w = dict(sorted(w.items(), key=lambda q: q[1][0]))
    for k, v in list(w.items())[:25]:
        print("  ", k, v)
    return dict(poses=len(R), pairs=R[0]["pairs"], touching=t, gap_lost={k: dict(poses=len(v), first=v[0]) for k, v in c.items()}, smallest_gaps=w)


def hip_pose(a):
    import interface_check as I
    if "S" not in vars(I):
        I.O = OUT
        I.setup()
    l, r, tag = a
    out, ch = [], set(CHANGED)
    pl, yl, fl = I.hip(*l[:2])
    pr, yr, fr = I.hip(*r[:2])
    A, B = I.leg(*l), I.mirr(I.leg(*r))
    pel = {n: m for n, m in I.fixed(pl).items() if not n.startswith("R_roll_")}
    A_ = {n: m for n, m in A.items() if n in ch}
    B_ = {n: m for n, m in B.items() if n[2:] in ch}
    n = I.cross(A_, {**pel, **yl, **fl, **I.mirr({**yr, **fr})}, "leg-hip", out, reach=.3) + I.cross(A_, B, "leg-leg", out, reach=.3)
    if l != r:
        n += I.cross({k: m for k, m in A.items() if k not in ch}, B_, "leg-leg", out, reach=.3)
    C_ = {n: I.S[n] for n in PELVIS}
    turn = lambda d: {n: m for n, m in d.items() if n in ("roll_horn", "roll_link", "roll_crank_pin")}
    n += I.cross(C_, {**A, **yl, **fl, **turn(pl), **I.mirr({**yr, **fr, **turn(pr)}), **B}, "pelvis covers", out, reach=.3)
    return tag, l, r, out, n


def hip():
    K = read(OUT / "kinematics.json")["both_knees_alike"]
    J = []
    for k in K["smallest_roll"]:                             # both legs alike, at the smallest allowed roll and wider
        for p, r in zip(K["hip_pitch"], K["smallest_roll"][k]):
            J += [((p, r_, int(k), 0, 0),) * 2 + ("alike",) for r_ in (r, 20)]
    for p in (-10, 0, 20, 45):
        for r in (-5, 20):
            for k in (0, 45, 90):
                J.append(((p, r, k, 0, 0), (0, 0, 0, 0, 0), "one leg moves"))
        for q in ((-18, -9), (-18, 9), (18, -9), (18, 9)):
            J.append(((p, -5, 0, *q), (p, -5, 0, *q), "alike, ankle corners"))
    J += [((45, r, k, 0, 0), (-10, s, j, 0, 0), "step 45 / -10") for r in (-5, 20) for s in (-5, 20) for k in (0, 90) for j in (0, 90)]
    R, w = pmap(hip_pose, J), {}
    for tag, l, r, out, n in R:
        for t, x, y, v, d in out:
            q = w.setdefault(f"{x} x {y}", dict(mm3=0., gap=9., poses=0))
            q["poses"] += 1
            if v > q["mm3"] or d < q["gap"]:
                q.update(at=[tag, l, r])
            q["mm3"], q["gap"] = max(q["mm3"], v), min(q["gap"], d)
    print("hip poses", len(R), "close pairs tested", sum(r[4] for r in R), "contacts or gaps under 0.3:", w or "none")
    return dict(poses=len(R), close_pairs=sum(r[4] for r in R), contacts_or_gaps_below_03=w)


def waist():
    import interface_check as I
    I.O = OUT
    I.setup()
    ab, r = I.man(I.trimesh.load(I.ABD)), {}
    for y in range(-30, 31, 5):
        g = I.T(ab, I.rot(np.array([0, 7.58, 289.5]), np.array([0, 0, 1.0]), y))
        for n in PELVIS:
            q = r.setdefault(n, dict(mm3=0.0, gap_up_to_5=5.0))
            q["mm3"], q["gap_up_to_5"] = max(q["mm3"], round(float((g ^ I.S[n]).volume()), 3)), min(q["gap_up_to_5"], round(I.S[n].min_gap(g, 5.0), 2))
    print("waist +-30, present abdomen:", r)
    return r


def load():
    import combined as C
    import sim
    C._L = sim.Leg(folder=LEGS, hip_servo=True)
    z = C.load()
    w = max((k for k in z["knee"] if -1 <= k["knee"] <= 90), key=lambda k: k["servo_worst_kgcm"])
    an = max((a for a in z["ankle"] if abs(a["p"]) <= 18 and abs(a["r"]) <= 9), key=lambda a: max(a["servo_worst"]))
    o = dict(note="static weight only, no friction, cables, acceleration; factor = rated torque / load", leg_g=z["mass_g"]["all"], knee=dict(at_deg=w["knee"], kgcm=w["servo_worst_kgcm"], factor_6V=round(1.5 / w["servo_worst_kgcm"], 2), factor_48V=round(1.15 / w["servo_worst_kgcm"], 2)),
             ankle=dict(at=[an["p"], an["r"]], kgcm=max(an["servo_worst"]), factor_6V=round(.75 / max(an["servo_worst"]), 2)))
    import hip_load as H
    import trimesh
    H.K = read(LEGS / "kinematics.json")
    H.old = lambda n: H.man(trimesh.load(LEGS / f"stl/{n}.stl"))
    lg, _, _, R = H.table()
    i, j = R[:, 6].argmin(), R[:, 7].argmin()
    o["hip"] = dict(leg_g=round(float(lg[0]), 1), leg_centre=lg[1].round(2).tolist(), worst_pitch=dict(pitch=R[i, 0], roll=R[i, 1], kgcm=round(R[i, 2], 2), factor_6V=round(R[i, 6], 2)), worst_roll=dict(pitch=R[j, 0], roll=R[j, 1], kgcm=round(R[j, 3], 2), factor_6V=round(R[j, 7], 2)))
    print(json.dumps(o))
    return o


if __name__ == "__main__":
    low()
    do = sys.argv[1:] or ["leg", "hip", "waist", "load"]
    f = OUT / "motion.json"
    R = {**(read(f) if f.exists() else {}), "changed": CHANGED + PELVIS}
    leg_folder()
    for n in do:
        R[n] = globals()[n]()
        f.write_text(json.dumps(R, indent=1, default=str), encoding="utf-8")

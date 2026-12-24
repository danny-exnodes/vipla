"""One build order for the left leg AND the hip module, tested on the saved STL files (leg: out/stl, hip module and changed leg parts: ../out/stl; right side = mirror image, stands there as obstacle R_*).
Every step moves its parts out along one straight line against everything already mounted.
The ankle rods are swung, pushed and lifted as in reality (stage()), against every mounted part; the shin frame follows the path of insert_frame.py into the shell.

    "$VIPLA_PY" build_order.py            # writes ../out/old/build-order-old-leg-with-screws.json: OLD leg with screws; the present order is ../../lower-body/build/build_order.py
This replaces the two partial orders in out/frame-upper.json and out/frame-lower.json (they were made before shin_head and shin_bone became one part).
A step passes below LIMIT mm3 of overlap at every position (0.2-0.4 mm apart). Snags up to 0.5 mm3 are sub-0.1 mm contacts at rounded edges: sand or flex."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import assemble as A  # noqa: E402
from ankle_slide import collar  # noqa: E402
import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
import insert_frame as IN  # noqa: E402
from kit import F_ankle, F_foot, F_leg, pt  # noqa: E402

LIMIT = 0.05
HIP = pathlib.Path(__file__).resolve().parent.parent / "out"
M = {**A.load(whole=True), **A.load(HIP / "stl", whole=True)}
for _n in ("screw_hip_1", "screw_hip_2", "screw_hip_3", "screw_hip_4"):      # gone: the leg plugs onto the pins of hip_flange
    del M[_n]
G = {n: A.man(m) for n, m in M.items()}
B = {n: (m.v.min(0).astype(float), m.v.max(0).astype(float)) for n, m in M.items()}
STEPS, have = [], []


def go(group, what, parts, F, d, fixed=None, far=None, step=0.4):
    """Way out of 'parts' along d (frame F) against 'fixed' (default: everything mounted so far)."""
    d = F[:3, :3] @ np.asarray(d, float) if F is not None else np.asarray(d, float)
    d /= np.linalg.norm(d)
    o = [n for n in (have if fixed is None else fixed) if n not in parts]
    worst, pairs = (0.0, "", "", 0.0), {}
    if o:
        lo, hi = np.min([B[n][0] for n in o], 0), np.max([B[n][1] for n in o], 0)
        ways = [min((hi[i] - B[a][0][i]) / d[i] if d[i] > 1e-6 else (lo[i] - B[a][1][i]) / d[i] if d[i] < -1e-6 else 1e9 for i in range(3)) for a in parts]
        for s in np.arange(step, (far or min(max(ways), 70)) + step, step):
            v = s * d
            for a in parts:
                for b in o:
                    if (B[a][0] + v < B[b][1]).all() and (B[b][0] < B[a][1] + v).all():
                        q = (G[a].translate(v.tolist()) ^ G[b]).volume()
                        if q > max(LIMIT, pairs.get((a, b), 0)):
                            pairs[a, b] = round(float(q), 3)
                        if q > worst[0]:
                            worst = (round(float(q), 3), a, b, round(float(s), 1))
    ok = worst[0] < LIMIT
    STEPS.append(dict(group=group, step=what, parts=parts, way_out_world=d.round(3).tolist(), worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_mm=worst[3] if worst[0] else None, ok=bool(ok), contacts=[[*k, v] for k, v in pairs.items()]))
    print("ok  " if ok else "SNAG", group, what, worst if worst[0] > 0.005 else "", flush=True)
    if fixed is None:
        have.extend(n for n in parts if n not in have)


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def snap(hook, mm, strain, pairs, kind="bends"):
    """Marks the last step: 'hook' bends by mm (strain in %, straight-beam estimate) or is crushed; the overlap the rigid test finds between these pairs is that hook."""
    s = STEPS[-1]
    ok = {frozenset(p) for p in pairs}
    other = [c for c in s.get("contacts", []) if frozenset(c[:2]) not in ok]
    s["snap"] = dict(kind=kind, hook=hook, bend_mm=mm, strain_percent=strain, overlap_between=[list(p) for p in pairs], overlap_mm3=[c[2] for c in s.get("contacts", []) if frozenset(c[:2]) in ok], other_contacts=other)
    s["ok"] = not other
    print("     snap:", hook, mm, "mm", strain, "%", "rest free" if not other else f"OTHER CONTACT {other}", flush=True)


SIDE = {"up": "upper", "lo": "lower"}


def hang(s, q, spin=0.0):
    """{part: 4x4} of one ankle rod and its horn when the far cup of the rod is at the world point q. The rod spins about itself so that both cups lie equally well."""
    a, b = (pt(F_leg, p).ravel() for p in FL.rod_ends(s))
    H = FL._turn(pt(s.F, [0, FL.SV["shaft"], 0]).ravel(), s.F[:3, 2], FL.crank_angle(s, q))
    p = H[:3, :3] @ a + H[:3, 3]
    u0, u1 = (b - a) / np.linalg.norm(b - a), (q - p) / np.linalg.norm(q - p)
    k = np.cross(u0, u1)
    M = FL._turn(np.zeros(3), k, np.arctan2(np.linalg.norm(k), u0 @ u1)) if np.linalg.norm(k) > 1e-12 else np.eye(4)
    twist = []
    for d, R in ((s.F[:3, 2], H[:3, :3]), (F_foot[:3, 0], np.eye(3))):
        c, t = (v - u1 * (v @ u1) for v in (M[:3, :3] @ d, R @ d))
        twist.append(np.arctan2(np.cross(c, t) @ u1, c @ t))
    M = FL._turn(np.zeros(3), u1, sum(twist) / 2 + np.radians(spin)) @ M
    M[:3, 3] = p - M[:3, :3] @ a
    n = SIDE[s.name]
    return {f"ankle_rod_{n}": M, f"ankle_horn_{n}": H, f"screw_horn_{n}": H}


def stage(group, what, states, fixed, allowed=(), note=None):
    """Several parts on different ways at once. states: list of {part: 4x4}; every moved part is tested against the fixed parts and against the parts moved otherwise.
    Only overlap beyond that of the finished leg counts. allowed: pairs that must overlap here (cup over its ball)."""
    skip, rest, worst, pairs = {frozenset(p) for p in allowed}, {}, (0.0, "", "", 0), {}
    for i, S in enumerate(states):
        g = {n: G[n].transform(M[:3]) for n, M in S.items()}
        b = {n: A.bb(v) for n, v in g.items()}
        L = list(S)
        for j, x in enumerate(L):
            for y in [*L[j + 1:], *(n for n in fixed if n not in S)]:
                if frozenset((x, y)) in skip or (y in S and np.allclose(S[x], S[y])):
                    continue
                p, q = b[x], b.get(y, B[y])
                if (p[0] < q[1]).all() and (q[0] < p[1]).all():
                    if (x, y) not in rest:
                        rest[x, y] = float((G[x] ^ G[y]).volume())
                    v = float((g[x] ^ g.get(y, G[y])).volume()) - rest[x, y]
                    if v > max(LIMIT, pairs.get((x, y), 0)):
                        pairs[x, y] = round(v, 3)
                    if v > worst[0]:
                        worst = (round(v, 3), x, y, i)
    ok = worst[0] < LIMIT
    STEPS.append(dict(group=group, step=what, parts=list(states[0]), positions=len(states), worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_position=worst[3] if worst[0] else None, ok=bool(ok), contacts=[[*k, v] for k, v in pairs.items()], **(note or {})))
    print("ok  " if ok else "SNAG", group, what, worst if worst[0] > 0.005 else "", flush=True)


def bent(group, what, part, knee, start, lift=0.0):
    """Way of one small part at a knee angle, against everything mounted so far: first 'start' mm along X (signed), then the first free direction square to X.
    lift = mm upwards (Z) between 12 and 14 mm of the way."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "motion"))
    import kinematics as KN
    import sim
    kin = json.loads((A.OUT / "kinematics.json").read_text(encoding="utf-8"))
    T = sim.Mechanism(kin).pose(knee=float(knee))[0]
    of = {n: b for b, q in kin["bodies"].items() for n in q["parts"]}
    g = {n: G[n].transform(T[of[n]][:3]) for n in [part, *have]}
    X = K[:3, :3]
    best = None
    for w in range(0, 360, 15):
        u = X @ [0, np.cos(np.radians(w)), np.sin(np.radians(w))]
        worst = (0.0, "", "", 0.0)
        for s in np.arange(0.2, 60, 0.4):
            v = X @ [np.sign(start) * min(s, abs(start)), 0, lift * np.clip((s - 12) / 2, 0, 1)] + max(0, s - abs(start)) * u
            m = g[part].translate(v.tolist())
            for n in have:
                p, q = m.bounding_box(), g[n].bounding_box()
                if all(p[i] < q[i + 3] and q[i] < p[i + 3] for i in range(3)):
                    q = (m ^ g[n]).volume()
                    if q > worst[0]:
                        worst = (round(float(q), 3), part, n, round(float(s), 1))
        if best is None or worst[0] < best[0][0]:
            best = worst, w, u
    worst, w, u = best
    STEPS.append(dict(group=group, step=what, parts=[part], way_out_world=np.round(u, 3).tolist(), direction_deg_from_front_towards_up=w, worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_mm=worst[3] if worst[0] else None, ok=bool(worst[0] < LIMIT)))
    print("ok  " if worst[0] < LIMIT else "SNAG", group, what, w, worst, flush=True)
    have.append(part)


K = FU.Fk
scr = lambda n, *i: [f"{n}_{k}" for k in i]

# T: thigh, on the bench
have = ["thigh_bone"]
T = "T thigh"
go(T, "knee servo", ["knee_servo"], K, (1, 0, 0))
go(T, "4 ear screws", scr("screw_ear", 1, 2, 3, 4), K, (1, 0, 0))
go(T, "servo horn and its screw", ["knee_horn", "screw_horn"], K, (-1, 0, 0))
go(T, "link on its sleeve", ["knee_link", "link_sleeve"], K, (-1, 0, 0))
go(T, "link screw", ["screw_link"], K, (-1, 0, 0))
go(T, "black suit", ["thigh_inner_black"], K, (0, -1, 0))
go(T, "front plate", ["front_plate"], K, (0, 1, 0))
for i in (1, 2):
    go(T, f"steel rod {i} through lugs of the plate and bore of the thigh bone, from below", [f"slide_rod_{i}"], K, (0, 0, -1))
go(T, "dark joint strip", ["thigh_gap"], K, (-1, 0, 0))
go(T, "rear carbon", ["thigh_carbon_rear"], K, FU.D_CR)
DOWN = 12.0                                                  # the plate is still free on its rods: it hangs low while the carbon goes on
low = [G[n] for n in ("front_plate", "slide_rod_1", "slide_rod_2")]
for n in ("front_plate", "slide_rod_1", "slide_rod_2"):
    G[n] = G[n].translate((-DOWN * K[:3, 2]).tolist())
    B[n] = tuple(v - DOWN * K[:3, 2] for v in B[n])
go(T, "front carbon, front plate slid 12 mm down on its rods", ["thigh_carbon_front"], K, FU.D_CF, step=0.2)
for n, g in zip(("front_plate", "slide_rod_1", "slide_rod_2"), low):
    G[n], B[n] = g, (M[n].v.min(0).astype(float), M[n].v.max(0).astype(float))
stage(T, "front plate back up on its rods", [{n: shift(-h * K[:3, 2]) for n in ("front_plate", "slide_rod_1", "slide_rod_2")} for h in np.arange(DOWN, -0.1, -1.0)], have)
go(T, "hip strut", ["hip_strut"], K, (-1, 0, 0))
go(T, "inner white shell with its half of the black arch", ["thigh_shell_inner", "arch_side_in"], K, FU.D_IN)
go(T, "gold panel", ["thigh_gold"], K, (-1, 0, 0))
thigh = list(have)

# S: shin
S = "S shin"
have = ["shin_bone"]
lo, up = FL.LO.F, FL.UP.F
go(S, "lower ankle servo", ["ankle_servo_lower"], lo, (0, 0, 1))
go(S, "its ear screw", ["screw_ear"], lo, (0, 0, 1))
go(S, "upper ankle servo", ["ankle_servo_upper"], up, (0, 0, 1))
go(S, "lower rod snapped on its horn (bench)", ["ankle_rod_lower"], lo, (0, 0, -1), fixed=["ankle_horn_lower"], far=1.0, step=0.1)
go(S, "upper rod snapped on its horn (bench)", ["ankle_rod_upper"], up, (0, 0, -1), fixed=["ankle_horn_upper"], far=1.0, step=0.1)
s = FL.LO                                                    # crank turned by -20 deg, the rod hangs parallel to its final place; pushed on along the shaft, then turned back
H = lambda h: FL._turn(pt(s.F, [0, FL.SV["shaft"], 0]).ravel(), s.F[:3, 2], np.radians(h))
ball = pt(F_leg, s.ball).ravel()
low_ = lambda h, d: {"ankle_horn_lower": shift(d * lo[:3, 2]) @ H(h), "ankle_rod_lower": shift(d * lo[:3, 2] + (H(h) @ np.r_[ball, 1])[:3] - ball)}
stage(S, "lower horn with its rod along the shaft, crank turned by -20 deg, then turned back", [low_(-20, d) for d in np.arange(40, 0, -0.4)] + [low_(h, 0) for h in range(-20, 1)], have)
have += ["ankle_horn_lower", "ankle_rod_lower"]
go(S, "lower horn screw", ["screw_horn_lower"], lo, (0, 0, 1))
a_, b_ = (pt(F_leg, p).ravel() for p in FL.rod_ends(FL.UP))
G["bare"] = G["ankle_rod_upper"].trim_by_plane(((a_ - b_) / np.linalg.norm(a_ - b_)).tolist(), float((a_ - b_) @ b_ / np.linalg.norm(a_ - b_)) + 4.5)
B["bare"] = A.bb(G["bare"])
go(S, "upper rod through the yoke from above, its foot cup not yet screwed on (bench); then the cup, set to length", ["bare"], None, a_ - b_, fixed=["servo_clamp_mid"], far=70)
STEPS[-1]["parts"] = ["ankle_rod_upper"]
for d in (G, B):
    del d["bare"]
go(S, "yoke, upper horn and its rod as one group along the upper shaft", ["servo_clamp_mid", "ankle_horn_upper", "ankle_rod_upper"], up, (0, 0, 1))
go(S, "upper horn screw", ["screw_horn_upper"], up, (0, 0, 1))
go(S, "yoke screws outer", scr("screw_clamp", 3, 4), F_leg, (1, 0, 0))
go(S, "yoke screws inner", scr("screw_clamp", 5, 6), F_leg, (-1, 0, 0))
go(S, "top clamp, over the upper horn", ["servo_clamp_top"], F_leg, (0, 1, 0))
go(S, "clamp screw outer", scr("screw_clamp", 1), F_leg, (1, 0, 0))
go(S, "clamp screw inner", scr("screw_clamp", 2), F_leg, (-1, 0, 0))
# the empty shell first: strip and collar go in before the frame. The collar is tight: the path below is the best found (independent check of 23 Dec 2026)
_I = np.linalg.inv(F_leg)
strip = lambda y, z: F_leg @ shift([0, y, z]) @ _I
stage(S, "calf strip into the empty shin shell from above: down behind its window, then 8 mm back", [{"calf_strip": strip(8 + 0.2 * h, h)} for h in np.arange(100, 0, -0.5)] + [{"calf_strip": strip(y, 0)} for y in np.arange(8, -0.01, -0.2)], ["shin_shell"])
stage(S, "ankle collar into the shell from below, tilting", [{"ankle_core": collar(h)} for h in np.r_[np.arange(45, 7, -0.5), np.arange(7, -0.01, -0.1)]], ["shin_shell", "calf_strip"])
way = json.loads((A.OUT / "insert-path.json").read_text(encoding="utf-8"))["way"]
w, gap = IN.replay(G, way)
STEPS.append(dict(group=S, step="finished shin frame with hanging rods into the one-piece shin shell from the top, on the path of insert-path.json", parts=IN.FRAME, positions=4 * len(way), worst_overlap_mm3=w[0], between=list(w[1:3]) if w[0] else None,
                  smallest_gap_mm=gap[0], smallest_gap_between=list(gap[1:3]), at_mm=gap[3], ok=bool(w[0] < LIMIT)))
print("ok  " if w[0] < LIMIT else "SNAG", S, "frame into the shell", w, "smallest gap", gap, flush=True)
assert set(IN.FRAME) == set(have)
frame_only = list(have)
have += ["shin_shell", "calf_strip", "ankle_core"]
for i, (p, n, _) in enumerate(FL.set_screws()):
    go(S, f"set screw {i + 1} through the shell", [f"set_screw_{i + 1}"], F_leg, n)
go(S, "outer cup", ["cup_liner_out"], K, (0, 0.6, 1))
go(S, "inner cup", ["cup_liner_inn"], K, (0, 0.6, 1))
go(S, "cup screw outer", ["screw_cup_out"], K, (1, 0, 0))
go(S, "cup screw inner", ["screw_cup_in"], K, (-1, 0, 0))
go(S, "centre post", ["knee_post_frame"], K, (0, 0.4, 1))
go(S, "post inlay", ["knee_post_insert"], K, (0, -0.7507, 0.6607))

# K: knee block on the shin
k = "K knee"
b = ["knee_block"]
for w, n in (("barrel carrier", "knee_barrel_gap"), ("barrel", "knee_barrel"), ("link bar", "knee_link_bar"), ("outer rear sleeve", "knee_drum_out")):
    go(k, w + " (bench)", [n], K, (0, -1, 0), fixed=list(b))
    b.append(n)
go(k, "knee block into the shin fork, slanting: its rear sleeve passes behind the gear teeth", b, K, (0, -0.2, 1))
go(k, "lower knee pin", ["knee_pin_lower"], K, (1, 0, 0))
go(k, "knee skirt", ["knee_skirt"], K, (0, 1, 1))

# A: ankle and foot
a = "A ankle, foot"
go(a, "riser on the cross (bench)", ["foot_riser"], None, (0, 0, -1), fixed=["ankle_cross"])
go(a, "roll pin (bench)", ["ankle_pin_roll"], F_ankle, (0, -1, 0), fixed=["ankle_cross"])
u = ["ankle_cross", "foot_riser", "ankle_pin_roll", "ball_stud_up", "ball_stud_lo"]
go(a, "ankle column over it (bench)", ["ankle_column"], None, (0, 0, 1), fixed=list(u))
u += ["ankle_column"]
z, ends = np.array([0, 0, 1.0]), {s.name: (pt(F_foot, FL.FEET[s.name]).ravel(), FL.STUD[s.name] * F_foot[:3, 0]) for s in (FL.UP, FL.LO)}
LOW, ASIDE = 4.0, FL.ASIDE


def place(low, up_off, lo_off, unit_low=None):
    """Ankle unit held 'low' mm under its place, the far cups of the rods beside their balls by the two offsets."""
    P = {n: shift(-(low if unit_low is None else unit_low) * z) for n in u}
    for s, off in ((FL.UP, up_off), (FL.LO, lo_off)):
        q, d = ends[s.name]
        P.update(hang(s, q - low * z - off * d))
    return P


balls = [("ankle_rod_upper", "ball_stud_up"), ("ankle_rod_lower", "ball_stud_lo")]
turned = {SIDE[s.name]: round(float(np.degrees(FL.crank_angle(s, ends[s.name][0] - LOW * z))), 1) for s in (FL.UP, FL.LO)}
over = LOW + FL.OVER                                          # here the cups pass above the balls
stage(a, f"ankle unit from below until its balls are {FL.OVER} mm under the cups of the hanging rods", [place(LOW, 0, 0, h) for h in np.append(np.arange(44, over, -0.4), over)], have, note=dict(cranks_deg=turned))
stage(a, f"both rods {ASIDE} mm aside, unit further up to {LOW:.0f} mm under its place", [place(LOW, o, o, over) for o in np.linspace(0, ASIDE, 12)] + [place(LOW, ASIDE, ASIDE, h) for h in np.linspace(over, LOW, 25)], have)
go(a, "upper rod: cup over its ball (the snap itself)", ["ankle_rod_upper"], F_foot, (1, 0, 0), fixed=["ball_stud_up"], far=1.0, step=0.1)
stage(a, "upper rod pushed sideways onto its ball, against all other parts", [place(LOW, o, ASIDE) for o in np.linspace(ASIDE, 0, 24)], have, balls[:1])
go(a, "lower rod: cup over its ball (the snap itself)", ["ankle_rod_lower"], F_foot, (-1, 0, 0), fixed=["ball_stud_lo"], far=1.0, step=0.1)
stage(a, "lower rod pushed sideways onto its ball, against all other parts", [place(LOW, 0, o) for o in np.linspace(ASIDE, 0, 24)], have, balls)
stage(a, "ankle unit lifted into its place, the cranks turn back", [place(h, 0, 0) for h in np.arange(LOW, -0.01, -0.1)], have, balls)
have += u
go(a, "pitch pin", ["ankle_pin_pitch"], F_ankle, (1, 0, 0))
for t, s in (("out", 1), ("in", -1)):
    for q in (f"ankle_hub_{t}", f"screw_hub_{t}", f"ankle_disc_{t}"):
        go(a, q, [q], F_ankle, (s, 0, 0))
shoe = ["foot_core"]
for n, v in (("foot_base", (0, 0, -1)), ("foot_disc_out", (1, 0, 0)), ("foot_disc_in", (-1, 0, 0)), ("foot_strap", (0, 0.2, 0.98)), ("toe_cap", (0, 0.707, 0.707)), ("instep_plate", (0, 0.5, 0.866)), ("heel_shell", (0, -1, 0)), ("heel_tab", (0, -1, 0)),
             ("sole_welt", (0, 0, -1)), ("sole_outsole", (0, 0, -1))):
    go(a, n + " (bench)", [n], F_foot, v, fixed=list(shoe))
    shoe.append(n)
go(a, "finished shoe from below", shoe, F_foot, (0, 0, -1))
go(a, "3 sole screws", scr("screw_sole", 1, 2, 3), F_foot, (0, 0, -1))

# E: lower leg into the thigh, last covers
e = "E joining"
low = list(have)
go(e, "whole lower leg into the thigh, slanting: 2 mm forward on the last 10 mm", low, K, (0, -0.2, -1), fixed=thigh, far=50, step=0.5)
have = low + thigh
go(e, "upper knee pin", ["knee_pin_upper"], K, (1, 0, 0))
go(e, "link dowel", ["link_dowel"], K, (-1, 0, 0))
bent(e, "wire of the front plate into both eyes, from the outer side", "slide_wire", 0, 2.5)
bent(e, "collar on the inner end of the wire, knee bent to 90 deg, in from the inner side through the open hub, 0.5 mm higher until the last 13 mm", "wire_stop", 90, -35.0, 0.5)
go(e, "outer white shell with hip collar, slot and its half of the black arch", ["thigh_shell_outer", "arch_side_out", "hip_well", "thigh_slot"], K, FU.D_OUT)
go(e, "outer hub", ["knee_hub_out"], K, (1, 0, 0))
go(e, "inner hub", ["knee_hub_in"], K, (-1, -0.3, -0.15))
go(e, "outer disc carrier", ["carrier_out"], K, (1, 0, 0))
go(e, "inner disc carrier with rear sleeve", ["carrier_in", "knee_drum_in"], K, (-1, 0, 0))
for t, s in (("out", 1), ("in", -1)):
    go(e, f"carrier screws {t}", [f"screw_carrier_upper_{t}", f"screw_carrier_lower_{t}"], K, (s, 0, 0))
    go(e, f"knee disc {t}", [f"knee_disc_{t}"], K, (s, 0, 0))
go(e, "knee cap", ["knee_cap"], K, (0, 1, 0))
for i, (p, n, _) in enumerate(FL.set_screws()):
    go(e, f"white filler dot {i + 1}", [f"set_plug_{i + 1}"], F_leg, n)

# H: hip module, frame. Steps are for the left side; the right half (R_*) already has the same parts, so each step sees the fuller case
import frame_pelvis as FP  # noqa: E402

leg_all = list(have)
MID = {p["name"] for p in json.loads((HIP / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["side"] == "middle"}
X, Y_, Z_ = np.eye(3)
Lp = FP.L                                                    # X outward along the pitch axis, Y front, Z up


def right(*names):
    """the same parts of the right side stand there"""
    for n in names:
        if n in MID:
            continue
        G["R_" + n] = G[n].mirror((1, 0, 0))
        B["R_" + n] = A.bb(G["R_" + n])
        have.append("R_" + n)


def turned_roll(r, pin=0.0):
    """yoke set at roll r (degrees outward) with roll horn and link; pin = mm the arm pin is still out to the rear"""
    a, b = FP.r_pins(r)
    a0, b0 = FP.r_pins(0)
    w = lambda p, q: np.degrees(np.arctan2(q[1] - p[1], q[0] - p[0]))
    link = FP.rot(np.array([a0[0], 0, a0[1]]), Y_, -(w(a, b) - w(a0, b0)))
    link[[0, 2], 3] += np.array([a[0] - a0[0], a[1] - a0[1]])
    c = np.array([FP.PR[0] + FP.SR[0], FP.PR[2] + FP.SR[1]])
    horn = FP.rot(np.array([c[0], 0, c[1]]), Y_, -(w(c, a) - w(c, a0)))
    return {**{n: FP.Mr(r) for n in yoke}, "roll_arm_pin": shift(-pin * Y_) @ FP.Mr(r), "roll_link": link, "roll_horn": horn, "roll_crank_pin": horn}


h = "H hip module"
have = ["pelvis_frame"]
go(h, "waist servo with its horn", ["waist_servo", "waist_horn"], None, Z_)
go(h, "key over the front ear of the waist servo", ["waist_key"], None, Y_)
snap("two side tongues of waist_key", 0.2, 1.9, [("waist_key", "pelvis_frame")])
u4 = ["roll_servo", "roll_horn", "roll_crank_pin", "roll_link"]
right(*u4)
go(h, "roll servo with horn, crank pin and link, from above", u4, None, Z_)
right("roll_cover")
go(h, "cover over the roll servo, from the front", ["roll_cover"], None, Y_)
pel = list(have)
have = ["hip_yoke"]
for n in ("bearing_pitch_out", "spacer_pitch", "bearing_pitch_in"):
    go(h, n + " into the yoke tube", [n], Lp, (-1, 0, 0))
for n in ("bearing_roll_rear", "spacer_roll", "bearing_roll_front"):
    go(h, n + " into the yoke lug", [n], None, Y_)
go(h, "flange over the yoke tube, from below", ["hip_flange"], Lp, (0, 0, -1))
for n in ("flange_pin_3", "flange_pin_2", "pitch_shaft"):
    go(h, n + " pressed into the flange, from outside", [n], Lp, (1, 0, 0))
go(h, "pitch servo with horn, crank pin and link, from the rear", ["pitch_servo", "pitch_horn", "pitch_crank_pin", "pitch_link"], Lp, (0, -1, 0))
go(h, "arm pin through the pitch link, from outside", ["pitch_arm_pin"], Lp, (1, 0, 0))
go(h, "cover over the pitch servo, from the inner end", ["pitch_cover"], Lp, (-1, 0, 0))
snap("spring tongue of pitch_cover", 0.3, 1.0, [("pitch_cover", "hip_yoke")])
yoke = list(have)
have = pel
right(*yoke)
go(h, "yoke set into the pelvis, from below", yoke, None, -Z_)
right("roll_shaft", "roll_key")
go(h, "roll shaft, from the front", ["roll_shaft"], None, Y_)
go(h, "key in front of the roll shaft, from outside", ["roll_key"], None, -X)
snap("spring tongue of roll_key", 0.3, 1.9, [("roll_key", "pelvis_frame")])
fit = [("roll_link", "roll_arm_pin"), ("roll_link", "roll_crank_pin"), ("roll_shaft", "bearing_roll_front"), ("roll_shaft", "bearing_roll_rear"), ("roll_horn", "roll_servo")]
stage(h, "yoke held by hand at 26 deg outward: arm pin through its hole in the rear wall into the roll link", [turned_roll(26, s) for s in np.arange(20, -0.01, -1.0)], have, fit)
stage(h, "yoke turned back to 0 deg", [turned_roll(r) for r in np.arange(26, -0.01, -2.0)], have, fit)
have.append("roll_arm_pin")
right("roll_arm_pin")

# P: armour of the pelvis
p_ = "P pelvis armour"
right("hip_drum")
go(p_, "drum part on the yoke, from the front (only while the leg is off)", ["hip_drum"], Lp, (0, 1, 0))
right("belt_liner")
go(p_, "belt carrier, from the side", ["belt_liner"], None, (-0.96, 0, 0.29))
right("buttock_rim")
rim = [2.6 * Lp[:3, 2] - s * Lp[:3, 1] for s in np.arange(0, 8.1, 1.0)]
rim += [rim[-1] + s * (0.6 * Lp[:3, 0] - Lp[:3, 1] - 0.5 * Lp[:3, 2]) for s in range(1, 36)]
out15 = {**turned_roll(15), "hip_drum": FP.Mr(15)}      # at 0 deg its inner edge would catch the belt carrier
stage(p_, "buttock carrier, yoke held 15 deg outward: from behind and slightly below, 8 mm behind its place 2.6 mm high, then down over the rail of the servo tray", [{**out15, "buttock_rim": FP.Mr(15) @ shift(v)} for v in rim[::-1]] + [{**out15, "buttock_rim": FP.Mr(15) @ shift(s * Lp[:3, 2])} for s in np.arange(2.4, -0.01, -0.2)], have, fit)
snap("lower end of the thin hook of buttock_rim", 0.2, 3.1, [("buttock_rim", "hip_yoke")])
have.append("buttock_rim")
right("buttock_shell")
split = "split heads of the snap studs"
go(p_, "buttock shell on its carrier, from behind", ["buttock_shell"], None, (-0.08, -1, 0))
snap(split, 0.12, 2.5, [("buttock_shell", "buttock_rim")])
go(p_, "rear plate: pegs through both belt carriers into the pelvis", ["rear_plate"], None, -Y_)
snap("crush ribs on the two pegs", 0.08, None, [("rear_plate", "pelvis_frame")], "crushed")
go(p_, "front cover: two pegs into the pelvis", ["front_cover"], None, Y_)
snap("crush ribs on the two pegs", 0.08, None, [("front_cover", "pelvis_frame")], "crushed")
right("crotch_strut")
go(p_, "strut: peg through the belt carrier into the pelvis", ["crotch_strut"], None, Y_)
snap("crush ribs on the peg", 0.08, None, [("crotch_strut", "pelvis_frame"), ("crotch_strut", "belt_liner")], "crushed")
go(p_, "crotch plate on the front cover", ["crotch_plate"], None, Y_)
snap(split, 0.12, 2.3, [("crotch_plate", "front_cover")])
right("belt_white")
go(p_, "white belt on its carrier", ["belt_white"], None, (-0.93, -0.1, 0.35))
snap(split, 0.12, 3.4, [("belt_white", "belt_liner")])
right("belt_gold")
gold = [-4.0 * X + s * np.array([-1, 0, 0.3]) / 1.044 for s in np.arange(45, 0, -0.8)] + [-s * X for s in np.arange(4, -0.01, -0.4)]
stage(p_, "gold belt on its carrier: from outside and slightly above, last 4 mm straight in (the same way back when taking it off)", [{"belt_gold": shift(v)} for v in gold], have)
have.append("belt_gold")
snap(split, 0.12, 3.7, [("belt_gold", "belt_liner")])
go(p_, "finished hip module on the tube of the stand (tube moves here)", ["stand_tube"], None, -Y_)
snap("spring tongue under the stand socket", 0.6, 1.1, [("stand_tube", "pelvis_frame")])

# J: finished leg onto the hip module
j = "J leg on the hip"
right(*leg_all, "hip_lock", "hip_disc")
seg, way_ = np.zeros(3), []
for v in (4.9 * Lp[:3, 0], -18 * Lp[:3, 2], 1.5 * Lp[:3, 0] - 6 * Lp[:3, 2], -46 * Lp[:3, 2]):
    k_ = int(np.ceil(np.linalg.norm(v)))
    way_ += [seg + v * i / k_ for i in range(k_)]
    seg = seg + v
stage(j, "whole leg up beside the flange, then 4.9 mm inward onto its two pins", [{n: shift(v) for n in leg_all} for v in [*way_, seg][::-1]], have)
have += leg_all
Rx = lambda a: Lp @ FP.rot(np.zeros(3), X, a) @ FP.Li
stage(j, "lock ring from outside, a quarter turn from its final position, then turned until it clicks", [{"hip_lock": shift(s * Lp[:3, 0]) @ Rx(90)} for s in np.arange(25, -0.01, -1.0)] + [{"hip_lock": Rx(a)} for a in np.arange(80, -1, -10.0)], have)
snap("lock ring bends over its click bump", 0.2, 0.6, [("hip_lock", "thigh_bone")])
have.append("hip_lock")
go(j, "hip disc: two pegs into the thigh bone, seats only on a closed lock", ["hip_disc"], Lp, (1, 0, 0))
snap("two pegs with a light friction fit", 0.03, None, [("hip_disc", "thigh_bone")], "pressed")

have = [n for n in have if not n.startswith("R_")]
placed = set(have) | {"stand_plug"}
for d_ in (G, B):
    for n in [n for n in d_ if n.startswith("R_")]:
        del d_[n]
# taking an ankle servo out: lower leg off, ankle unit off, frame out of the shell (all in reverse order), then
build, service = list(STEPS), []
have = [n for n in frame_only if n not in ("servo_clamp_top", "screw_clamp_1", "screw_clamp_2")]
v = "service"
grp = ["servo_clamp_mid", "ankle_horn_upper", "ankle_rod_upper", "screw_horn_upper", *scr("screw_clamp", 3, 4, 5, 6)]
go(v, "yoke with upper horn and rod off, after its screws", grp[:3], up, (0, 0, 1), fixed=[n for n in have if n not in grp])
have = [n for n in have if n not in grp]
go(v, "upper servo out, lower servo stays", ["ankle_servo_upper"], up, (0, 0, 1), fixed=have)
go(v, "lower servo out after that", ["ankle_servo_lower"], lo, (0, 0, 1), fixed=[n for n in have if n in ("shin_bone",)])
service, have, STEPS = STEPS[len(build):], list(G), build

r = dict(limit_mm3=LIMIT, note="A step marked 'snap' overlaps on purpose: the named hook bends (bend_mm, strain_percent = highest value of that part, straight-beam estimate), is crushed or pressed. Steps still not ok are old contacts inside the frozen leg.", steps=len(STEPS), clear=sum(s["ok"] for s in STEPS), worst=max((s for s in STEPS if "snap" not in s), key=lambda s: s["worst_overlap_mm3"])["worst_overlap_mm3"], snap_steps=[s["step"] for s in STEPS if "snap" in s], parts_not_placed=sorted(set(G) - placed),
         not_tested="room for fingers and tools, force of the snaps, cables, bending of the parts", ankle_servo_service=service, order=STEPS)
(HIP / "old/build-order-old-leg-with-screws.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print({q: r[q] for q in ("steps", "clear", "worst", "parts_not_placed")})

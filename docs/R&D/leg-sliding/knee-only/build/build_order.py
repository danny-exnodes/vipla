"""One build order for the whole leg, tested on the saved STL files: every step moves its parts out along one straight line against everything already mounted.
The ankle rods are swung, pushed and lifted as in reality (stage()), against every mounted part; the shin frame follows the path of insert_frame.py into the shell.

    "$VIPLA_PY" build_order.py            # writes out/build-order.json
This replaces the two partial orders in out/frame-upper.json and out/frame-lower.json (they were made before shin_head and shin_bone became one part).
A step passes below LIMIT mm3 of overlap at every position (0.2-0.4 mm apart). Snags up to 0.5 mm3 are sub-0.1 mm contacts at rounded edges: sand or flex."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import assemble as A  # noqa: E402
import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
import insert_frame as IN  # noqa: E402
from kit import F_ankle, F_foot, F_leg, pt  # noqa: E402

LIMIT = 0.05
M = A.load(whole=True)
G = {n: A.man(m) for n, m in M.items()}
B = {n: (m.v.min(0).astype(float), m.v.max(0).astype(float)) for n, m in M.items()}
STEPS, have = [], []


def go(group, what, parts, F, d, fixed=None, far=None, step=0.4):
    """Way out of 'parts' along d (frame F) against 'fixed' (default: everything mounted so far)."""
    d = F[:3, :3] @ np.asarray(d, float) if F is not None else np.asarray(d, float)
    d /= np.linalg.norm(d)
    o = [n for n in (have if fixed is None else fixed) if n not in parts]
    worst = (0.0, "", "", 0.0)
    if o:
        lo, hi = np.min([B[n][0] for n in o], 0), np.max([B[n][1] for n in o], 0)
        ways = [min((hi[i] - B[a][0][i]) / d[i] if d[i] > 1e-6 else (lo[i] - B[a][1][i]) / d[i] if d[i] < -1e-6 else 1e9 for i in range(3)) for a in parts]
        for s in np.arange(step, (far or min(max(ways), 70)) + step, step):
            v = s * d
            for a in parts:
                for b in o:
                    if (B[a][0] + v < B[b][1]).all() and (B[b][0] < B[a][1] + v).all():
                        q = (G[a].translate(v.tolist()) ^ G[b]).volume()
                        if q > worst[0]:
                            worst = (round(float(q), 3), a, b, round(float(s), 1))
    ok = worst[0] < LIMIT
    STEPS.append(dict(group=group, step=what, parts=parts, way_out_world=d.round(3).tolist(), worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_mm=worst[3] if worst[0] else None, ok=bool(ok)))
    print("ok  " if ok else "SNAG", group, what, worst if worst[0] > 0.005 else "", flush=True)
    if fixed is None:
        have.extend(n for n in parts if n not in have)


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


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
    skip, rest, worst = {frozenset(p) for p in allowed}, {}, (0.0, "", "", 0)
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
                    if v > worst[0]:
                        worst = (round(v, 3), x, y, i)
    ok = worst[0] < LIMIT
    STEPS.append(dict(group=group, step=what, parts=list(states[0]), positions=len(states), worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_position=worst[3] if worst[0] else None, ok=bool(ok), **(note or {})))
    print("ok  " if ok else "SNAG", group, what, worst if worst[0] > 0.005 else "", flush=True)


def bent(group, what, part, knee, start):
    """Way of one small part at a knee angle, against everything mounted so far: first 'start' mm along X (signed), then the first free direction square to X."""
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
            v = X @ [np.sign(start) * min(s, abs(start)), 0, 0] + max(0, s - abs(start)) * u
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
COLLAR = np.array([[0, 0, 0, 0, 0, 0], [1.5, -0.43, 0.14, -0.83, 1, 0.36], [3, -0.26, 0.72, 0.3, -0.14, 1.37], [4.5, 0.26, 1.28, 1.22, -2.42, 1.21], [6, 0.47, 1.56, 1.36, -3.52, 1.36]])    # mm below its place, side, fore-aft, tilt, roll, turn


def collar(h):
    x, y, a, b, c = (np.interp(h, COLLAR[:, 0], COLLAR[:, i]) for i in range(1, 6))
    m = np.array([0.4317, -15.7954, -103.0834])                # turning point, F_leg: middle of the collar
    M = FL._turn(m, np.array([0, 0, 1.0]), np.radians(c)) @ FL._turn(m, np.array([0, 1.0, 0]), np.radians(b)) @ FL._turn(m, np.array([1.0, 0, 0]), np.radians(a))
    return F_leg @ shift([x, y, -h]) @ M @ _I


stage(S, "ankle collar into the shell from below, tilting (sand the upper outer rim of the collar until it passes)", [{"ankle_core": collar(h)} for h in np.r_[np.arange(45, 7, -0.5), np.arange(7, -0.01, -0.1)]], ["shin_shell", "calf_strip"])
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
go(a, "ankle column over it (bench)", ["ankle_column", "ankle_rear_plate"], None, (0, 0, 1), fixed=list(u))
u += ["ankle_column", "ankle_rear_plate"]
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
bent(e, "collar on the inner end of the wire, knee bent to 70 deg", "wire_stop", 70, -0.9)
go(e, "outer white shell with hip collar, slot and its half of the black arch", ["thigh_shell_outer", "arch_side_out", "hip_well", "thigh_slot"], K, FU.D_OUT)
go(e, "outer hub", ["knee_hub_out"], K, (1, 0, 0))
go(e, "inner hub", ["knee_hub_in"], K, (-1, -0.3, -0.15))
go(e, "outer disc carrier", ["carrier_out"], K, (1, 0, 0))
go(e, "inner disc carrier with rear sleeve", ["carrier_in", "knee_drum_in"], K, (-1, 0, 0))
for t, s in (("out", 1), ("in", -1)):
    go(e, f"carrier screws {t}", [f"screw_carrier_upper_{t}", f"screw_carrier_lower_{t}"], K, (s, 0, 0))
    go(e, f"knee disc {t}", [f"knee_disc_{t}"], K, (s, 0, 0))
go(e, "knee cap", ["knee_cap"], K, (0, 1, 0))
go(e, "4 screws into the horn of the hip servo", scr("screw_hip", 1, 2, 3, 4), FU.F_HIP, (1, 0, 0))
go(e, "hip disc", ["hip_disc"], FU.F_HIP, (1, 0, 0))
for i, (p, n, _) in enumerate(FL.set_screws()):
    go(e, f"white filler dot {i + 1}", [f"set_plug_{i + 1}"], F_leg, n)

placed = set(have)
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

r = dict(limit_mm3=LIMIT, steps=len(STEPS), clear=sum(s["ok"] for s in STEPS), worst=max(STEPS, key=lambda s: s["worst_overlap_mm3"])["worst_overlap_mm3"], parts_not_placed=sorted(set(G) - placed),
         not_tested="room for fingers and tools, force of the snaps, cables, bending of the parts", ankle_servo_service=service, order=STEPS)
(A.OUT / "build-order.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print({q: r[q] for q in ("steps", "clear", "worst", "parts_not_placed")})

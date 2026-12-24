"""One build order for the whole leg, tested on the saved STL files: every step moves its parts out along one straight line against everything already mounted.
The ankle rods are swung, pushed and lifted as in reality (stage()), against every mounted part; the shin frame follows the path of insert_frame.py into the shell.

    "$VIPLA_PY" build_order.py            # writes out/build-order.json
This replaces the two partial orders in out/frame-upper.json and out/frame-lower.json (they were made before shin_head and shin_bone became one part).
A step passes below LIMIT mm3 of overlap at every position (0.2-0.4 mm apart). Snags up to 0.5 mm3 are sub-0.1 mm contacts at rounded edges: sand or flex.
Steps in which a hook bends carry 'snap': [{part, hook, bend_mm, strain_percent}]. They were tested with the hook bent out of the way: a test with rigid parts reports an overlap there.
'press_fit' lists pairs that overlap on purpose (crush ribs, pressed pins); only overlap beyond that of the finished leg counts.
'hooks_hold': the same way with the hooks as printed; there the hook must stop the part."""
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
import snap_lower as SL  # noqa: E402
import snap_upper as SU  # noqa: E402
from kit import F_ankle, F_foot, F_leg, pt  # noqa: E402

LIMIT = 0.05
M = A.load(whole=True)
G = {n: A.man(m) for n, m in M.items()}
B = {n: (m.v.min(0).astype(float), m.v.max(0).astype(float)) for n, m in M.items()}
_u, _l = (json.loads((A.OUT / f"snap-{n}.json").read_text(encoding="utf-8")) for n in ("upper", "lower"))
PRESS = {frozenset(q[:2]) for q in _u["press"]} | {frozenset(q.split(" x ")) for q in _l["press"]}
HOOKS = {}                                                   # part: its hooks with bending (mm) and strain (%)
for _n, _h in [*_u["hooks"].items(), *_l["hooks"].items()]:
    HOOKS.setdefault(_n, []).extend(_h)
NOW = []                                                     # parts whose hooks are bent at the moment


class Steps(list):
    """List of steps; notes in each one which hooks are bent in it and which pairs are press fits."""
    def append(s, q):
        bent_ = [dict(part=n, **h) for n in NOW for h in HOOKS[n]]
        on = {n for n in have if n not in q["parts"]} | set(q.pop("against", []))
        fit = sorted(sorted(p) for p in PRESS if len(p & set(q["parts"])) == 1 and p - set(q["parts"]) <= on)
        super().append({**q, **(dict(snap=bent_) if bent_ else {}), **(dict(press_fit=fit) if fit else {})})


STEPS, have = Steps(), []
KI = np.linalg.inv(FU.Fk)[:3]


def soft(p, q):
    """Overlap that a press fit has in the finished leg; only more than that counts on the way."""
    return float((G[p] ^ G[q]).volume()) if frozenset((p, q)) in PRESS else 0.0


class swap:
    """'with swap(name=solid in frame K)': the part with its hook bent, or a part held aside."""
    def __init__(s, **new):
        s.new = new

    def __enter__(s):
        s.old = {n: (G[n], B[n]) for n in s.new}
        for n, g in s.new.items():
            G[n] = g.transform(FU.Fk[:3])
            B[n] = A.bb(G[n])
            NOW.append(n)

    def __exit__(s, *_):
        for n, (g, b) in s.old.items():
            G[n], B[n] = g, b
            NOW.remove(n)


def in_k(*names):
    return {n: G[n].transform(KI) for n in names}


_f = np.load(A.OUT / "snap-flex.npz")                        # snap_lower.py: what gives way while the hooks of a part bend
FLEX = {n[:-2]: A.mf.Manifold(A.mf.Mesh(_f[n], _f[n[:-2] + "|t"].astype(np.uint32))) for n in _f.files if n.endswith("|v")}
HOLD = []                                                    # the same way without bending: the hooks must stop the part


def bend(on, *parts):
    """Hooks of these parts bent out of the way (on) or as printed."""
    for n in parts:
        G[n] = G[n] - FLEX[n] if on else A.man(M[n])
        (NOW.append if on else NOW.remove)(n)


def snap(group, what, parts, F, d, hooks, hold=None, **k):
    """A step with a snap: way tested with bent hooks, then the hold as printed: overlap within the first 'hold' mm of the same way."""
    fixed = [n for n in (have if k.get("fixed") is None else k["fixed"]) if n not in parts]
    v = F[:3, :3] @ np.asarray(d, float) if F is not None else np.asarray(d, float)
    v = v / np.linalg.norm(v)
    best = max((round(float((G[a].translate((s * v).tolist()) ^ G[b]).volume()), 3), a, b, round(float(s), 1)) for a in parts for b in fixed for s in np.arange(0.2, (hold or 1.0) + 0.01, 0.2) if a in hooks or b in hooks)
    HOLD.append(dict(step=what, hooks=hooks, stops=list(best), ok=best[0] > 0.02))
    print("HOLDS" if best[0] > 0.02 else "LOOSE", what, best, flush=True)
    bend(True, *hooks)
    go(group, what + " (hooks bent)", parts, F, d, **k)
    bend(False, *hooks)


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
                        q = (G[a].translate(v.tolist()) ^ G[b]).volume() - soft(a, b)
                        if q > worst[0]:
                            worst = (round(float(q), 3), a, b, round(float(s), 1))
    ok = worst[0] < LIMIT
    STEPS.append(dict(group=group, step=what, parts=parts, way_out_world=d.round(3).tolist(), worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_mm=worst[3] if worst[0] else None, ok=bool(ok), against=o))
    print("ok  " if ok else "SNAG", group, what, worst if worst[0] > 0.005 else "", flush=True)
    if fixed is None:
        have.extend(n for n in parts if n not in have)


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


SIDE = {"up": "upper", "lo": "lower"}
rod = lambda n: [f"ankle_rod_{n}", f"ankle_cup_{n}_horn", f"ankle_cup_{n}_foot"]
crank = lambda n: [f"ankle_horn_{n}", f"ankle_ball_pin_{n}"]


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
    return {**{q: M for q in rod(n)}, f"ankle_horn_{n}": H, f"ankle_ball_pin_{n}": H}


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

# T: thigh, on the bench
have = ["thigh_bone"]
T = "T thigh"
go(T, "knee servo", ["knee_servo"], K, (1, 0, 0))
with swap(servo_lock=SU.bent_state("servo_lock", None)):
    stage(T, "servo lock over the case onto the ears, then 2.4 mm up under the four lips; finger pressed in", [{"servo_lock": shift(K[:3, :3] @ [x, 0, -SU.SLIDE])} for x in np.arange(30, -0.01, -0.4)] + [{"servo_lock": shift(K[:3, :3] @ [0, 0, -z])} for z in np.arange(SU.SLIDE, -0.01, -0.2)], have)
have.append("servo_lock")
go(T, "servo horn", ["knee_horn"], K, (-1, 0, 0))
go(T, "link", ["knee_link"], K, (-1, 0, 0))
go(T, "link pin through the link into the horn", ["link_pin"], K, (-1, 0, 0))
with swap(horn_cap=SU.bent_state("horn_cap", None)):
    go(T, "horn cap over horn and link, both hooks bent out until they snap behind the rails", ["horn_cap"], K, (-1, 0, 0))
snap(T, "black suit: its slit stud snaps into the bone", ["thigh_inner_black"], K, (0, -1, 0), ["thigh_inner_black"])
go(T, "front plate", ["front_plate"], K, (0, 1, 0))
for i in (1, 2):
    go(T, f"steel rod {i} through lugs of the plate and bore of the thigh bone, from below", [f"slide_rod_{i}"], K, (0, 0, -1))
with swap(slide_stop=SU.bent_state("slide_stop", None)):
    go(T, "clip under both rods, its two hooks spread until they snap over the lower lug of the plate", ["slide_stop"], K, (0, 0, -1))
go(T, "dark joint strip", ["thigh_gap"], K, (-1, 0, 0))
go(T, "rear carbon", ["thigh_carbon_rear"], K, FU.D_CR)
DOWN = 12.0                                                  # the plate is still free on its rods: it hangs low while the carbon goes on
SLIDER = ("front_plate", "slide_rod_1", "slide_rod_2", "slide_stop")
low = [G[n] for n in SLIDER]
for n in SLIDER:
    G[n] = G[n].translate((-DOWN * K[:3, 2]).tolist())
    B[n] = tuple(v - DOWN * K[:3, 2] for v in B[n])
go(T, "front carbon, front plate slid 12 mm down on its rods", ["thigh_carbon_front"], K, FU.D_CF, step=0.2)
for n, g in zip(SLIDER, low):
    G[n], B[n] = g, (M[n].v.min(0).astype(float), M[n].v.max(0).astype(float))
stage(T, "front plate back up on its rods", [{n: shift(-h * K[:3, 2]) for n in SLIDER} for h in np.arange(DOWN, -0.1, -1.0)], have)
snap(T, "hip strut: its slit stud snaps into the bone", ["hip_strut"], K, (-1, 0, 0), ["hip_strut"])
for n in SU.ARCH:
    s = SU.ARCH[n][0]
    with swap(**{s: SU.bent_state(s, in_k(s))}):
        go(T, f"{n} onto the split pegs of {s} (bench)", [n], K, -np.array(SU.ARCH[n][1]), fixed=[s], far=30, step=0.2)
go(T, "inlay tray into the outer white shell from inside (bench)", ["thigh_slot"], K, (-1, 0, 0), fixed=["thigh_shell_outer"], far=30, step=0.1)
go(T, "inner white shell with its half of the black arch", ["thigh_shell_inner", "arch_side_in"], K, FU.D_IN)
go(T, "gold panel", ["thigh_gold"], K, (-1, 0, 0))
thigh = list(have)

# S: shin
S = "S shin"
have = ["shin_bone"]
lo, up = FL.LO.F, FL.UP.F
snap(S, "lower ankle servo under the two hooks at its ear", ["ankle_servo_lower"], lo, (0, 0, 1), ["shin_bone"])
go(S, "upper ankle servo", ["ankle_servo_upper"], up, (0, 0, 1))
for s_, n in ((FL.UP, "upper"), (FL.LO, "lower")):
    go(S, f"ball pin pressed into the {n} crank (bench)", [f"ankle_ball_pin_{n}"], s_.F, (0, 0, -1), fixed=[f"ankle_horn_{n}"], far=6, step=0.2)
    for (q, k_, d_, t_), e_ in zip(SL.rod_frame(s_), ("horn", "foot")):
        snap(S, f"{n} rod: {e_} cup clipped on the wire from the side (bench)", [f"ankle_cup_{n}_{e_}"], F_leg, t_, [f"ankle_cup_{n}_{e_}"], fixed=[f"ankle_rod_{n}"], far=8, step=0.2)
    snap(S, f"{n} rod snapped on its crank (bench)", rod(n), s_.F, (0, 0, -1), [f"ankle_cup_{n}_horn"], hold=1.6, fixed=crank(n), far=6.0, step=0.2)
s = FL.LO                                                    # crank turned by -20 deg, the rod hangs parallel to its final place; pushed on along the shaft, then turned back
H = lambda h: FL._turn(pt(s.F, [0, FL.SV["shaft"], 0]).ravel(), s.F[:3, 2], np.radians(h))
ball = pt(F_leg, s.ball).ravel()
low_ = lambda h, d: {**{n: shift(d * lo[:3, 2]) @ H(h) for n in crank("lower")}, **{n: shift(d * lo[:3, 2] + (H(h) @ np.r_[ball, 1])[:3] - ball) for n in rod("lower")}}
stage(S, "lower crank with its rod along the shaft, crank turned by -20 deg, then turned back", [low_(-20, d) for d in np.arange(40, 0, -0.4)] + [low_(h, 0) for h in range(-20, 1)], have)
have += [*crank("lower"), *rod("lower")]
a_, b_ = (pt(F_leg, p).ravel() for p in FL.rod_ends(FL.UP))
go(S, "upper rod through the yoke from above, its foot cup not yet clipped on (bench)", rod("upper")[:2], None, a_ - b_, fixed=["servo_clamp_mid"], far=95)
snap(S, "yoke, upper crank and its rod as one group along the upper shaft; the two legs snap into the plates, the finger closes the lower crank", ["servo_clamp_mid", *crank("upper"), *rod("upper")], up, (0, 0, 1), ["servo_clamp_mid"])
snap(S, "top clamp: its two tongues snap into the plates, the bridle closes the upper crank", ["servo_clamp_top"], F_leg, (0, 1, 0), ["servo_clamp_top"])
# the empty shell first: strip and collar go in before the frame. The collar is tight: the path below is the best found (independent check of 23 Dec 2026)
_I = np.linalg.inv(F_leg)
strip = lambda y, z: F_leg @ shift([0, y, z]) @ _I
stage(S, "calf strip into the empty shin shell from above: down behind its window, then 8 mm back", [{"calf_strip": strip(8 + 0.2 * h, h)} for h in np.arange(100, 0, -0.5)] + [{"calf_strip": strip(y, 0)} for y in np.arange(8, -0.01, -0.2)], ["shin_shell"])
HOLD.append(dict(step="ankle collar in the shell", hooks=["ankle_core"], stops=[round(float((G["ankle_core"].transform(collar(0.6)[:3]) ^ G["shin_shell"]).volume()), 3), "ankle_core", "shin_shell", 0.6]))
HOLD[-1]["ok"] = HOLD[-1]["stops"][0] > 0.02
bend(True, "ankle_core")
stage(S, "ankle collar into the shell from below, tilting (its two bumps pressed inward)", [{"ankle_core": collar(h)} for h in np.r_[np.arange(45, 7, -0.5), np.arange(7, -0.01, -0.1)]], ["shin_shell", "calf_strip"])
bend(False, "ankle_core")
way = json.loads((A.OUT / "insert-path.json").read_text(encoding="utf-8"))["way"]
w, gap = IN.replay(G, way)
STEPS.append(dict(group=S, step="finished shin frame with hanging rods into the one-piece shin shell from the top, on the path of insert-path.json", parts=IN.FRAME, positions=4 * len(way), worst_overlap_mm3=w[0], between=list(w[1:3]) if w[0] else None,
                  smallest_gap_mm=gap[0], smallest_gap_between=list(gap[1:3]), at_mm=gap[3], ok=bool(w[0] < LIMIT)))
print("ok  " if w[0] < LIMIT else "SNAG", S, "frame into the shell", w, "smallest gap", gap, flush=True)
assert set(IN.FRAME) == set(have), set(IN.FRAME) ^ set(have)
frame_only = list(have)
have += ["shin_shell", "calf_strip", "ankle_core"]
snap(S, "outer cup, its prong snaps through the eye of the white shell", ["cup_liner_out"], K, (0, 0.6, 1), ["cup_liner_out"])
snap(S, "inner cup, its prong snaps through the eye of the white shell", ["cup_liner_inn"], K, (0, 0.6, 1), ["cup_liner_inn"])
snap(S, "push plug of the outer cup", ["cup_plug_out"], K, (1, 0, 0), ["cup_plug_out"])
snap(S, "push plug of the inner cup", ["cup_plug_in"], K, (-1, 0, 0), ["cup_plug_in"])
go(S, "centre post", ["knee_post_frame"], K, (0, 0.4, 1))
snap(S, "post inlay: its stud passes the post and snaps into the bone", ["knee_post_insert"], K, (0, -0.7507, 0.6607), ["knee_post_insert"])

# K: knee block on the shin
k = "K knee"
b = ["knee_block"]
for w, n in (("barrel carrier", "knee_barrel_gap"), ("barrel", "knee_barrel"), ("link bar", "knee_link_bar"), ("outer rear sleeve", "knee_drum_out")):
    go(k, w + " (bench)", [n], K, (0, -1, 0), fixed=list(b))
    b.append(n)
stage(k, "wire of the front plate fed into the lever: its tail through the bore, then a quarter turn (bench)", [{"slide_wire": np.r_[K @ np.vstack([SU.wire_pose(*t), [0, 0, 0, 1]]) @ np.linalg.inv(K)]} for t in SU.THREAD], list(b))
b.append("slide_wire")
go(k, "knee block into the shin fork, slanting: its rear sleeve passes behind the gear teeth", b, K, (0, -0.2, 1))
go(k, "lower knee pin", ["knee_pin_lower"], K, (1, 0, 0))
go(k, "knee skirt", ["knee_skirt"], K, (0, 1, 1))

# A: ankle and foot
a = "A ankle, foot"
go(a, "riser on the cross (bench)", ["foot_riser"], None, (0, 0, -1), fixed=["ankle_cross"])
go(a, "roll pin (bench)", ["ankle_pin_roll"], F_ankle, (0, -1, 0), fixed=["ankle_cross"])
for n, k_ in (("ball_stud_up", 1), ("ball_stud_lo", -1)):
    go(a, f"{n} pressed into the lever (bench)", [n], F_foot, (k_, 0, 0), fixed=["foot_riser", "ankle_cross", "ankle_pin_roll"], far=6, step=0.2)
u = ["ankle_cross", "foot_riser", "ankle_pin_roll", "ball_stud_up", "ball_stud_lo"]
go(a, "ankle column over it (bench)", ["ankle_column"], None, (0, 0, 1), fixed=list(u))
u += ["ankle_column"]
for t, k_ in (("out", 1), ("in", -1)):                       # up between the arms of the cross, then outwards; the flange stays inside
    w = f"ankle_hub_{t}"
    ways = [-k_ * s * F_ankle[:3, 0] for s in np.arange(0.2, 7.36, 0.2)] + [-k_ * 7.35 * F_ankle[:3, 0] + h * F_ankle[:3, 2] for h in np.arange(0.4, 60, 0.4)]
    stage(a, f"hub {t} from above between the arms, then outwards through cross and column (bench)", [{w: shift(v)} for v in ways], list(u))
    u.append(w)
z, ends = np.array([0, 0, 1.0]), {s.name: (pt(F_foot, FL.FEET[s.name]).ravel(), FL.STUD[s.name] * F_foot[:3, 0]) for s in (FL.UP, FL.LO)}
LOW, ASIDE = 4.0, FL.ASIDE


def place(low, up_off, lo_off, unit_low=None):
    """Ankle unit held 'low' mm under its place, the far cups of the rods beside their balls by the two offsets."""
    P = {n: shift(-(low if unit_low is None else unit_low) * z) for n in u}
    for s, off in ((FL.UP, up_off), (FL.LO, lo_off)):
        q, d = ends[s.name]
        P.update(hang(s, q - low * z - off * d))
    return P


balls = [("ankle_cup_upper_foot", "ball_stud_up"), ("ankle_cup_lower_foot", "ball_stud_lo")]
turned = {SIDE[s.name]: round(float(np.degrees(FL.crank_angle(s, ends[s.name][0] - LOW * z))), 1) for s in (FL.UP, FL.LO)}
over = LOW + FL.OVER                                          # here the cups pass above the balls
stage(a, f"ankle unit from below until its balls are {FL.OVER} mm under the cups of the hanging rods", [place(LOW, 0, 0, h) for h in np.append(np.arange(44, over, -0.4), over)], have, note=dict(cranks_deg=turned))
stage(a, f"both rods {ASIDE} mm aside, unit further up to {LOW:.0f} mm under its place", [place(LOW, o, o, over) for o in np.linspace(0, ASIDE, 12)] + [place(LOW, ASIDE, ASIDE, h) for h in np.linspace(over, LOW, 25)], have)
snap(a, "upper rod: cup over its ball", ["ankle_cup_upper_foot"], F_foot, (1, 0, 0), ["ankle_cup_upper_foot"], hold=1.6, fixed=["ball_stud_up"], far=1.0, step=0.1)
NOW.append("ankle_cup_upper_foot")                                    # bends here; tested as a pair that may overlap
stage(a, "upper rod pushed sideways onto its ball, against all other parts", [place(LOW, o, ASIDE) for o in np.linspace(ASIDE, 0, 24)], have, balls[:1])
NOW.remove("ankle_cup_upper_foot")
snap(a, "lower rod: cup over its ball", ["ankle_cup_lower_foot"], F_foot, (-1, 0, 0), ["ankle_cup_lower_foot"], hold=1.6, fixed=["ball_stud_lo"], far=1.0, step=0.1)
NOW.append("ankle_cup_lower_foot")                                    # bends here; tested as a pair that may overlap
stage(a, "lower rod pushed sideways onto its ball, against all other parts", [place(LOW, 0, o) for o in np.linspace(ASIDE, 0, 24)], have, balls)
NOW.remove("ankle_cup_lower_foot")
stage(a, "ankle unit lifted into its place, the cranks turn back", [place(h, 0, 0) for h in np.arange(LOW, -0.01, -0.1)], have, balls)
have += u
go(a, "pitch pin", ["ankle_pin_pitch"], F_ankle, (1, 0, 0))
for t, s in (("out", 1), ("in", -1)):
    snap(a, f"ankle disc {t}: its split peg snaps into the hub and shuts the pitch pin in", [f"ankle_disc_{t}"], F_ankle, (s, 0, 0), [f"ankle_disc_{t}"])
shoe = ["foot_core"]
for n, v in (("foot_base", (0, 0, -1)), ("foot_disc_out", (1, 0, 0)), ("foot_disc_in", (-1, 0, 0)), ("foot_strap", (0, 0.2, 0.98)), ("toe_cap", (0, 0.707, 0.707)), ("instep_plate", (0, 0.5, 0.866)), ("heel_shell", (0, -1, 0)), ("heel_tab", (0, -1, 0))):
    (snap if n in FLEX else go)(a, n + " (bench)", [n], F_foot, v, *([[n]] if n in FLEX else []), fixed=list(shoe))
    shoe.append(n)
go(a, "shoe without its sole from below, over the three posts of the riser", shoe, F_foot, (0, 0, -1))
for i, k_ in enumerate(SL.SOLE_WAY):
    stage(a, f"steel pin {i + 1}: into its groove from below, then slid through the post", [{f"sole_pin_{i + 1}": shift(F_foot[:3, :3] @ [0, k_ * s, -h])} for s, h in [(v, 0) for v in np.arange(0, 5.01, 0.2)] + [(5.0, v) for v in np.arange(0.2, 20, 0.4)]], have)
    have.append(f"sole_pin_{i + 1}")
go(a, "welt: its three ribs lock the pins", ["sole_welt"], F_foot, (0, 0, -1))
snap(a, "outsole: five split pegs through the welt into the base plate", ["sole_outsole"], F_foot, (0, 0, -1), ["sole_outsole"])

# E: lower leg into the thigh, last covers
e = "E joining"
low = list(have)
side = lambda x: shift(K[:3, :3] @ [0, 0, 0]) @ K @ SU.wire_aside(x) @ np.linalg.inv(K)
with swap(slide_wire=in_k("slide_wire")["slide_wire"].transform(SU.wire_aside(SU.SPRING)[:3])):
    go(e, f"whole lower leg into the thigh, slanting: 2 mm forward on the last 10 mm; upper end of the wire held {SU.SPRING} mm aside", low, K, (0, -0.2, -1), fixed=thigh, far=50, step=0.5)
NOW.append("slide_wire")                                    # bends here; tested as a pair that may overlap
stage(e, "upper end of the wire springs into the eye of the front plate", [{"slide_wire": side(x)} for x in np.arange(SU.SPRING, -0.01, -0.1)], low + thigh, [("slide_wire", "knee_block")])
NOW.remove("slide_wire")
have = low + thigh
go(e, "upper knee pin", ["knee_pin_upper"], K, (1, 0, 0))
go(e, "link dowel", ["link_dowel"], K, (-1, 0, 0))
go(e, "outer white shell with hip collar, slot and its half of the black arch", ["thigh_shell_outer", "arch_side_out", "hip_well", "thigh_slot"], K, FU.D_OUT)
go(e, "outer hub", ["knee_hub_out"], K, (1, 0, 0))
go(e, "inner hub", ["knee_hub_in"], K, (-1, -0.3, -0.15))
with swap(carrier_out=SU.bent_state("carrier_out", in_k("carrier_out"))):
    go(e, "outer disc carrier over both pins, its hook snaps into the knee block", ["carrier_out"], K, (1, 0, 0))
with swap(carrier_in=SU.bent_state("carrier_in", in_k("carrier_in"))):
    go(e, "inner disc carrier with rear sleeve over both pins, its hook snaps into the knee block", ["carrier_in", "knee_drum_in"], K, (-1, 0, 0))
for t, s in (("out", 1), ("in", -1)):
    go(e, f"knee disc {t}", [f"knee_disc_{t}"], K, (s, 0, 0))
go(e, "knee cap", ["knee_cap"], K, (0, 1, 0))
# hip_lock and hip_disc go on when the leg hangs on the hip module: ../../lower-body/build/build_order.py

placed = set(have)
# taking an ankle servo out: lower leg off, ankle unit off, frame out of the shell (all in reverse order), then
build, service = STEPS, []
STEPS = Steps(build)
have = [n for n in frame_only if n != "servo_clamp_top"]
v = "service"
grp = ["servo_clamp_mid", *crank("upper"), *rod("upper")]
bend(True, "servo_clamp_mid", "shin_bone")
go(v, "yoke with upper crank and rod off", grp, up, (0, 0, 1), fixed=[n for n in have if n not in grp])
have = [n for n in have if n not in grp]
go(v, "upper servo out, lower servo stays", ["ankle_servo_upper"], up, (0, 0, 1), fixed=have)
go(v, "lower servo out after that", ["ankle_servo_lower"], lo, (0, 0, 1), fixed=["shin_bone"])
bend(False, "servo_clamp_mid", "shin_bone")
service, have, STEPS = STEPS[len(build):], list(G), build

r = dict(limit_mm3=LIMIT, steps=len(STEPS), clear=sum(s["ok"] for s in STEPS), worst=max(STEPS, key=lambda s: s["worst_overlap_mm3"])["worst_overlap_mm3"], parts_not_placed=sorted(set(G) - placed),
         not_tested="room for fingers and tools, force of the snaps, cables, bending of the parts", ankle_servo_service=service, hooks_hold=HOLD, order=STEPS)
(A.OUT / "build-order.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print({q: r[q] for q in ("steps", "clear", "worst", "parts_not_placed")})

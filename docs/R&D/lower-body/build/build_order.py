"""One build order for the complete lower body (left leg, hip, pelvis, armour), tested on ../out/stl. Every step moves its parts out along their real way against everything already mounted.
The right half is the mirror image and stands there as obstacle R_* from the pelvis on. First the whole frame of the leg with its foot frame (T, S, K, A, E), then the armour: thigh (G), sides of the knee (N), shin (F), foot (C); but discs, strap, instep and heel of the foot go on with the foot frame. The ways of the thigh, knee and ankle frame are those of ../../leg-snap/build/build_order.py.
'pose_deg': joints that must not be straight in that step (ankle_pitch -18 = toe down).

    "$VIPLA_PY" build_order.py            # after collect.py; writes ../out/build-order.json
A step passes below LIMIT mm3 of overlap at every position: 0.1 mm apart on the last 2 mm before the seat, 0.2-0.4 mm further out. Snags up to 0.5 mm3 are sub-0.1 mm contacts at rounded edges: sand or flex.
Steps in which a hook bends carry 'snap': [{part, hook, bend_mm, strain_percent}]. Split pegs and the hooks of the leg were tested with the hook bent out of the way. For the spring tongues of the hip module 'overlap_between' names the pair that a test with rigid parts reports; everything else must be clear.
'press_fit' lists pairs that overlap on purpose (crush ribs, pressed pins). 'hooks_hold': the same way with the hooks as printed; there the hook must stop the part."""
import importlib.util
import json
import os
import pathlib
import sys

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))      # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
sys.path[:0] = [str(RD / "leg-snap/build"), str(RD / "leg-snap/motion")]      # shapes and ways come from the two sources
sys.path.append(str(RD / "hip-pelvis/build"))
sys.path.append(str(RD / "shin-halves/ankle-ring"))
import numpy as np  # noqa: E402

import assemble as A  # noqa: E402
import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
import snap_lower as SL  # noqa: E402
import snap_upper as SU  # noqa: E402
import frame_pelvis as FP  # noqa: E402
import module as MO  # noqa: E402
import pegs  # noqa: E402
import sim  # noqa: E402
import ring as RI  # noqa: E402
import repairs as RE  # noqa: E402
from kit import F_ankle, F_foot, F_leg, F_shin, pt  # noqa: E402

_s = importlib.util.spec_from_file_location("covers_build", RD / "thigh-hip-covers/final/build.py")      # spear behind the thigh, plug, rear plate
CV = importlib.util.module_from_spec(_s)
_s.loader.exec_module(CV)
COVERS = json.loads((RD / "thigh-hip-covers/final/parts.json").read_text(encoding="utf-8"))

LIMIT = 0.05
M = A.load(LB / "out/stl", whole=True)
G = {n: A.man(m) for n, m in M.items()}
B = {n: (m.v.min(0).astype(float), m.v.max(0).astype(float)) for n, m in M.items()}
_u, _l = (json.loads((A.OUT / f"snap-{n}.json").read_text(encoding="utf-8")) for n in ("upper", "lower"))
PRESS = {frozenset(q[:2]) for q in _u["press"]} | {frozenset(q.split(" x ")) for q in _l["press"]}
GONE = {"shin_shell", "ankle_core", "ankle_column", "cup_liner_out", "cup_liner_inn"}      # hooks of the old one-piece shell: these parts are gone or have no hook any more
HOOKS = {}                                                   # part: its hooks with bending (mm) and strain (%)
for _n, _h in [*_u["hooks"].items(), *_l["hooks"].items()]:
    if _n not in GONE:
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
FLEX = {n[:-2]: A.mf.Manifold(A.mf.Mesh(_f[n], _f[n[:-2] + "|t"].astype(np.uint32))) for n in _f.files if n.endswith("|v") and n[:-2] not in GONE}
_shin = json.loads((RD / "shin-halves/final/parts.json").read_text(encoding="utf-8"))["split_pegs"]
for _q in json.loads((RD / "hip-pelvis/out/split-studs.json").read_text(encoding="utf-8")) + _shin + COVERS["split_pegs"]:      # split studs of the pelvis armour, the shin armour and the thigh spear
    _n = _q["part"]
    _k = pegs.flex(G[_n], *(_q[k] for k in ("p", "d", "side", "root", "L", "end", "reach", "bend")))
    FLEX[_n] = FLEX[_n] + _k if _n in FLEX else _k
    HOOKS.setdefault(_n, []).append(dict(hook=_q["hook"], bend_mm=round(_q["bend"], 2), strain_percent=_q["strain"], **({"free_length_mm": _q["free_length_mm"]} if "free_length_mm" in _q else {})))
HOLD = []                                                    # the same way without bending: the hooks must stop the part


BENT = {}                                                    # part: whole solid with its hook bent, for parts whose FLEX is None


def bend(on, *parts):
    """Hooks of these parts bent out of the way (on) or as printed."""
    for n in parts:
        G[n] = (BENT[n] if FLEX[n] is None else G[n] - FLEX[n]) if on else A.man(M[n])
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


NEAR, FINE = 2.0, 0.1                                        # the last mm before the seat are tested in fine steps: snags there are short


def places(step, far):
    """Distances from the seat to test."""
    return np.r_[np.arange(FINE, min(NEAR, far) + 1e-6, FINE), np.arange(NEAR + step, far + step, step)]


def between(P, Q, k):
    """k - 1 positions between two 4x4 positions, on the one steady movement (turn about a fixed axis, with a slide along it) from P to Q"""
    from scipy.linalg import expm, logm
    w = np.real(logm(Q @ np.linalg.inv(P)))
    return [expm(w * i / k) @ P for i in range(1, k)]


def refined(states):
    """Extra positions where a part is less than NEAR from its seat (= 4x4 unit matrix), so that no corner of a part moves more than FINE between two positions."""
    def way(P, Q):
        return max(np.linalg.norm((np.array([[x, y, z] for x in q[0::3] for y in q[1::3] for z in q[2::3]])) @ (P[n] - Q[n])[:3, :3].T + (P[n] - Q[n])[:3, 3], axis=1).max() for n in P for q in [np.r_[B[n][0], B[n][1]]])
    I = {n: np.eye(4) for n in states[0]}
    out = [states[0]]
    for P, Q in zip(states, states[1:]):
        if set(P) == set(Q) == set(I) and min(way(P, I), way(Q, I)) < NEAR:
            k = int(np.ceil(way(P, Q) / FINE - 1e-6))
            if k > 1:
                R = {n: between(P[n], Q[n], k) for n in P}
                out += [{n: R[n][i] for n in P} for i in range(k - 1)]
        out.append(Q)
    return out


def go(group, what, parts, F, d, fixed=None, far=None, step=0.4):
    """Way out of 'parts' along d (frame F) against 'fixed' (default: everything mounted so far)."""
    d = F[:3, :3] @ np.asarray(d, float) if F is not None else np.asarray(d, float)
    d /= np.linalg.norm(d)
    o = [n for n in (have if fixed is None else fixed) if n not in parts]
    worst, pairs = (0.0, "", "", 0.0), {}
    if o:
        lo, hi = np.min([B[n][0] for n in o], 0), np.max([B[n][1] for n in o], 0)
        ways = [min((hi[i] - B[a][0][i]) / d[i] if d[i] > 1e-6 else (lo[i] - B[a][1][i]) / d[i] if d[i] < -1e-6 else 1e9 for i in range(3)) for a in parts]
        for s in places(step, far or min(max(ways), 70)):
            v = s * d
            for a in parts:
                for b in o:
                    if (B[a][0] + v < B[b][1]).all() and (B[b][0] < B[a][1] + v).all():
                        q = (G[a].translate(v.tolist()) ^ G[b]).volume() - soft(a, b)
                        if q > max(LIMIT, pairs.get((a, b), 0)):
                            pairs[a, b] = round(float(q), 3)
                        if q > worst[0]:
                            worst = (round(float(q), 3), a, b, round(float(s), 1))
    ok = worst[0] < LIMIT
    STEPS.append(dict(group=group, step=what, parts=parts, way_out_world=d.round(3).tolist(), worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_mm=worst[3] if worst[0] else None, ok=bool(ok), contacts=[[*k, v] for k, v in pairs.items()], against=o))
    print("ok  " if ok else "SNAG", group, what, worst if worst[0] > 0.005 else "", flush=True)
    if fixed is None:
        have.extend(n for n in parts if n not in have)


def clicks(part, hook, mm, strain, *pairs):
    """Marks the last step: 'hook' of 'part' bends by mm (straight-beam estimate, %); strain None = crush ribs or light press. Contact between 'pairs' is meant, any other contact is a fault."""
    s, ok = STEPS[-1], {frozenset(p) for p in pairs}
    other = [c for c in s.get("contacts", []) if frozenset(c[:2]) not in ok]
    if strain is None:
        s["press_fit"] = sorted([*s.get("press_fit", []), *(sorted(p) for p in pairs)])
    else:
        s["snap"] = [*s.get("snap", []), dict(part=part, hook=hook, bend_mm=mm, strain_percent=strain, overlap_between=[list(p) for p in pairs])]
    s["ok"] = not other
    print("     ", hook, "rest free" if not other else f"OTHER CONTACT {other}", flush=True)


class posed:
    """'with posed("shin", ankle_pitch=-18):' everything mounted stands at these joint angles; the named body stays where it is."""
    def __init__(s, ref, **q):
        s.ref, s.q = ref, q

    def __enter__(s):
        T = sim.Mechanism(KIN).pose(**s.q)[0]
        s.old = {n: (G[n], B[n]) for n in have if not np.allclose(T[BODY[n]], T[s.ref])}
        s.first = len(STEPS)
        for n in s.old:
            G[n] = G[n].transform((np.linalg.inv(T[s.ref]) @ T[BODY[n]])[:3])
            B[n] = A.bb(G[n])

    def __exit__(s, *_):
        for n, v in s.old.items():
            G[n], B[n] = v
        for q in STEPS[s.first:]:
            q["pose_deg"] = s.q


KIN = json.loads((LB / "out/kinematics.json").read_text(encoding="utf-8"))
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}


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
    states = refined(states)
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
go(T, "front plate", ["front_plate"], K, (0, 1, 0))
for i in (1, 2):
    go(T, f"steel rod {i} through lugs of the plate and bore of the thigh bone, from below", [f"slide_rod_{i}"], K, (0, 0, -1))
with swap(slide_stop=SU.bent_state("slide_stop", None)):
    go(T, "clip under both rods, its two hooks spread until they snap over the lower lug of the plate", ["slide_stop"], K, (0, 0, -1))
thigh = list(have)

# S: shin
S = "S shin"
have = ["shin_bone"]
lo, up = FL.LO.F, FL.UP.F
snap(S, "lower ankle servo under the two hooks at its ear", ["ankle_servo_lower"], lo, (0, 0, 1), ["shin_bone"])
go(S, "upper ankle servo", ["ankle_servo_upper"], up, (0, 0, 1))
for s_, n in ((FL.UP, "upper"), (FL.LO, "lower")):
    go(S, f"ball pin pressed into the {n} crank (bench)", [f"ankle_ball_pin_{n}"], s_.F, (0, 0, -1), fixed=[f"ankle_horn_{n}"], far=6, step=0.2)
    yoke_ = ["servo_clamp_mid"] if n == "upper" else []      # the upper rod goes through the yoke while its foot end is still bare; from then on the yoke hangs on it, in its final place
    for (q, k_, d_, t_), e_ in zip(SL.rod_frame(s_), ("horn", "foot")):
        c_ = [f"ankle_cup_{n}_{e_}"]
        snap(S, f"{n} rod: {e_} cup clipped on the wire from the side (bench)", c_, F_leg, t_, c_, fixed=[f"ankle_rod_{n}"] + ([f"ankle_cup_{n}_horn"] + yoke_ if e_ == "foot" else []), far=8, step=0.2)
        if yoke_ and e_ == "horn":
            a_, b_ = (pt(F_leg, p).ravel() for p in FL.rod_ends(FL.UP))
            go(S, "upper rod through the yoke from above, its foot cup not yet clipped on (bench)", rod(n)[:2], None, a_ - b_, fixed=yoke_, far=95)
    snap(S, f"{n} rod snapped on its crank" + (", the yoke hangs on the rod" if yoke_ else "") + " (bench)", rod(n) + yoke_, s_.F, (0, 0, -1), [f"ankle_cup_{n}_horn"], hold=1.6, fixed=crank(n), far=6.0, step=0.2)
s = FL.LO                                                    # crank turned by -20 deg, the rod hangs parallel to its final place; pushed on along the shaft, then turned back
H = lambda h: FL._turn(pt(s.F, [0, FL.SV["shaft"], 0]).ravel(), s.F[:3, 2], np.radians(h))
ball = pt(F_leg, s.ball).ravel()
low_ = lambda h, d: {**{n: shift(d * lo[:3, 2]) @ H(h) for n in crank("lower")}, **{n: shift(d * lo[:3, 2] + (H(h) @ np.r_[ball, 1])[:3] - ball) for n in rod("lower")}}
stage(S, "lower crank with its rod along the shaft, crank turned by -20 deg, then turned back", [low_(-20, d) for d in np.arange(40, 0, -0.4)] + [low_(h, 0) for h in range(-20, 1)], have)
have += [*crank("lower"), *rod("lower")]
snap(S, "yoke, upper crank and its rod as one group along the upper shaft; the two legs snap into the plates, the finger closes the lower crank", ["servo_clamp_mid", *crank("upper"), *rod("upper")], up, (0, 0, 1), ["servo_clamp_mid"])
snap(S, "top clamp: its two tongues snap into the plates, the bridle closes the upper crank", ["servo_clamp_top"], F_leg, (0, 1, 0), ["servo_clamp_top"])
frame_only = list(have)
go(S, "outer cup on its rail (no snap: held by its plug, later its stub lies in the fork of the shin half)", ["cup_liner_out"], K, (0, 0.6, 1))
go(S, "inner cup on its rail", ["cup_liner_inn"], K, (0, 0.6, 1))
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
go(a, "roll pin through riser and cross, light press in the riser (bench)", ["ankle_pin_roll"], F_ankle, (0, -1, 0), fixed=["ankle_cross", "foot_riser"])
for n, k_ in (("ball_stud_up", 1), ("ball_stud_lo", -1)):
    go(a, f"{n} pressed into the lever (bench)", [n], F_foot, (k_, 0, 0), fixed=["foot_riser", "ankle_cross", "ankle_pin_roll"], far=6, step=0.2)
u = ["ankle_cross", "foot_riser", "ankle_pin_roll", "ball_stud_up", "ball_stud_lo"]
for t, k_ in (("out", 1), ("in", -1)):                       # up between the arms of the cross, then outwards; the flange stays inside
    w = f"ankle_hub_{t}"
    ways = [-k_ * s * F_ankle[:3, 0] for s in np.arange(0.2, 7.36, 0.2)] + [-k_ * 7.35 * F_ankle[:3, 0] + h * F_ankle[:3, 2] for h in np.arange(0.4, 60, 0.4)]
    stage(a, f"hub {t} from above between the arms, then outwards through the cross (bench)", [{w: shift(v)} for v in ways], list(u))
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
go(a, "inner half of the ankle ring along the hub axis, over the inner hub", ["ankle_ring_inn"], F_ankle, (-1, 0, 0))
_t = json.loads((RD / "shin-halves/ankle-ring/parts.json").read_text(encoding="utf-8"))["tongue"]
HOOKS["ankle_ring_inn"] = [dict(hook="spring tongue of the ankle ring (2)", bend_mm=_t["bend_mm"], strain_percent=_t["strain_percent"])]
FLEX["ankle_ring_inn"] = None                               # bent state comes as a whole solid
BENT["ankle_ring_inn"] = RI.build(_t["bend_mm"] + 0.01)["ankle_ring_inn"].transform(F_ankle[:3])
snap(a, "outer half of the ankle ring along the hub axis; both tongues click", ["ankle_ring_out"], F_ankle, (1, 0, 0), ["ankle_ring_inn"])
for t, s in (("out", 1), ("in", -1)):
    snap(a, f"ankle disc {t}: its split peg snaps into the hub and shuts the pitch pin in", [f"ankle_disc_{t}"], F_ankle, (s, 0, 0), [f"ankle_disc_{t}"])
go(a, "base plate under the foot core (bench)", ["foot_base"], F_foot, (0, 0, -1), fixed=["foot_core"])
shoe = ["foot_core", "foot_base"]
for n, v in (("foot_disc_out", (1, 0, 0)), ("foot_disc_in", (-1, 0, 0)), ("foot_strap", (0, 0.2, 0.98)), ("instep_plate", (0, 0.5, 0.866)), ("heel_shell", (0, -1, 0))):      # on the leg the instep would meet an ankle disc and the heel the welt; discs and strap lie under these two
    snap(a, n + " (bench)", [n], F_foot, v, [n], fixed=list(shoe))
    shoe.append(n)
go(a, "foot frame with discs, strap, instep and heel from below, over the three posts of the riser", shoe, F_foot, (0, 0, -1))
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
# G: thigh armour on the finished leg frame
g_ = "G thigh armour"
snap(g_, "black suit: its slit stud snaps into the bone", ["thigh_inner_black"], K, (0, -1, 0), ["thigh_inner_black"])
go(g_, "dark joint strip", ["thigh_gap"], K, (-1, 0, 0))
go(g_, "rear carbon", ["thigh_carbon_rear"], K, FU.D_CR)
with posed("thigh", knee=60.0):                              # the bent knee pulls the front plate down on its rods, the carbon passes over it
    go(g_, "front carbon, knee bent 60 deg (45 to 90 is possible)", ["thigh_carbon_front"], K, FU.D_CF, step=0.2)
snap(g_, "hip strut: its slit stud snaps into the bone", ["hip_strut"], K, (-1, 0, 0), ["hip_strut"])
for n in SU.ARCH:
    s = SU.ARCH[n][0]
    with swap(**{s: SU.bent_state(s, in_k(s))}):
        go(g_, f"{n} onto the split pegs of {s} (bench)", [n], K, -np.array(SU.ARCH[n][1]), fixed=[s], far=30, step=0.2)
go(g_, "inlay tray into the outer white shell from inside (bench)", ["thigh_slot"], K, (-1, 0, 0), fixed=["thigh_shell_outer"], far=30, step=0.1)
go(g_, "inner white shell with its half of the black arch", ["thigh_shell_inner", "arch_side_in"], K, FU.D_IN)
go(g_, "gold panel", ["thigh_gold"], K, (-1, 0, 0))
go(g_, "outer white shell with hip collar, slot and its half of the black arch", ["thigh_shell_outer", "arch_side_out", "hip_well", "thigh_slot"], K, FU.D_OUT)
snap(g_, "spear from behind, over the joint of the two white shells; its three split pegs snap into both shells and lock them together (comes off first, pry notch behind its tip)", ["thigh_spear"], None, COVERS["way_off_spear_world"], ["thigh_spear"], step=0.2)

# N: sides of the knee; the outer hub cannot pass the black arch, so the outer white shell comes first
k2 = "N knee sides"
go(k2, "outer hub", ["knee_hub_out"], K, (1, 0, 0))
go(k2, "inner hub", ["knee_hub_in"], K, (-1, -0.33, -0.12))
with swap(carrier_out=SU.bent_state("carrier_out", in_k("carrier_out"))):
    go(k2, "outer disc carrier over both pins, its hook snaps into the knee block", ["carrier_out"], K, (1, 0, 0))
go(k2, "inner rear sleeve pressed into its carrier, from behind (bench)", ["knee_drum_in"], K, (0, -1, 0), fixed=["carrier_in"], far=12)
with swap(carrier_in=SU.bent_state("carrier_in", in_k("carrier_in"))):
    go(k2, "inner disc carrier with rear sleeve over both pins, its hook snaps into the knee block", ["carrier_in", "knee_drum_in"], K, (-1, 0, 0))
for t, s in (("out", 1), ("in", -1)):
    go(k2, f"knee disc {t}", [f"knee_disc_{t}"], K, (s, 0, 0))
go(k2, "knee cap", ["knee_cap"], K, (0, 1, 0))

# F: shin armour, toe 18 deg down
f = "F shin armour"
for t, s, w in (("out", 1, "outer"), ("inn", -1, "inner")):
    go(f, f"collar half pushed on the button hole of the {w} shin half (bench)", [f"collar_half_{t}"], F_shin, (-s, 0, 0), fixed=[f"shin_half_{t}"])
with posed("shin", ankle_pitch=-18.0):
    for t, s, w in (("out", 1, "outer"), ("inn", -1, "inner")):
        snap(f, f"{w} shin half with its collar half from the side; toe 18 deg down", [f"shin_half_{t}", f"collar_half_{t}"], F_shin, (s, 0, 0), [f"shin_half_{t}"], step=0.2)
    for n, d, w in (("shin_front_plate", 1, "front plate from the front, over the front joint"), ("calf_strip", -1, "calf strip from behind, over the rear joint"), ("calf_spear", -1, "spear from behind, over the tongue of the strip"), ("shin_crest", 1, "Y crest from the front, over the upper edge of the plate")):
        snap(f, w + "; toe 18 deg down", [n], F_shin, (0, d, 0), [n], step=0.2)

# C: foot armour
c_ = "C foot armour"
FOOT = [("toe_cap", (0, 0.707, 0.707)), ("heel_tab", (0, -1, 0))]
for n, v in FOOT:
    snap(c_, n, [n], F_foot, v, [n])
# H: hip module, frame. Steps are for the left side; the right half (R_*) already has the same parts, so each step sees the fuller case
leg_all = list(have)
MID = {p["name"] for p in json.loads((LB / "out/manifest.json").read_text(encoding="utf-8"))["parts"] if p["side"] == "middle"}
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
clicks("waist_key", "two side tongues", 0.2, 1.9, ("waist_key", "pelvis_frame"))
u4 = ["roll_servo", "roll_horn", "roll_crank_pin", "roll_link"]
right(*u4)
go(h, "roll servo with horn, crank pin and link, from above", u4, None, Z_)
right("roll_cover")
FLEX["roll_cover"], BENT["roll_cover"] = None, RE.roll_cover_solid(RE.COVER_ARM["bend"])
HOOKS["roll_cover"] = [dict(hook=RE.COVER_ARM["hook"], bend_mm=RE.COVER_ARM["bend"], strain_percent=RE.COVER_ARM["strain"])]
snap(h, "cover over the roll servo, from the front; its spring arm clicks behind the outer rail", ["roll_cover"], None, Y_, ["roll_cover"])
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
clicks("pitch_cover", "spring tongue", 0.3, 1.0, ("pitch_cover", "hip_yoke"))
yoke = list(have)
have = pel
right(*yoke)
go(h, "yoke set into the pelvis, from below", yoke, None, -Z_)
right("roll_shaft", "roll_key")
go(h, "roll shaft, from the front", ["roll_shaft"], None, Y_)
go(h, "key in front of the roll shaft, from outside", ["roll_key"], None, -X)
clicks("roll_key", "spring tongue", 0.3, 1.9, ("roll_key", "pelvis_frame"))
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
q = max(round(float((G["buttock_rim"].translate((s * Lp[:3, 2] - 0.15 * Lp[:3, 1]).tolist()) ^ G["hip_yoke"]).volume()), 3) for s in (0.4, 0.7, 1.0))
HOLD.append(dict(step="buttock carrier, lifted after its play to the rear is used up", hooks=["buttock_rim"], stops=[q, "buttock_rim", "hip_yoke", 1.0], ok=q > 0.02))
print("HOLDS" if q > 0.02 else "LOOSE", "buttock_rim", q)
_t = MO.TONGUE
HOOKS["buttock_rim"] = [dict(hook=_t["hook"], bend_mm=_t["bend"], strain_percent=_t["strain"])]
_rim = G["buttock_rim"]
G["buttock_rim"] = _rim - FP.T(MO.tongue() ^ FP.box((-38, -26, -4), (-34, -22, 12)), FP.L) + FP.T(MO.tongue(_t["bend"]), FP.L)      # tongue bent to the rear
B["buttock_rim"] = A.bb(G["buttock_rim"])
NOW.append("buttock_rim")
stage(p_, "buttock carrier, yoke held 15 deg outward: from behind and slightly below, 8 mm behind its place 2.6 mm high, then down over the rail of the servo tray; the spring tongue is held back and snaps under the rail at the end", [{**out15, "buttock_rim": FP.Mr(15) @ shift(v)} for v in rim[::-1]] + [{**out15, "buttock_rim": FP.Mr(15) @ shift(s * Lp[:3, 2])} for s in np.arange(2.4, -0.01, -0.2)], have, fit)
NOW.remove("buttock_rim")
G["buttock_rim"], B["buttock_rim"] = _rim, A.bb(_rim)
have.append("buttock_rim")
right("buttock_shell")
snap(p_, "buttock shell on its carrier, from behind", ["buttock_shell"], None, (-0.08, -1, 0), ["buttock_shell"])
_t = next(q for q in COVERS["snaps"] if q["part"] == "rear_plate")
HOOKS["rear_plate"] = [{k: _t[k] for k in ("hook", "bend_mm", "strain_percent", "releases")}]
FLEX["rear_plate"], BENT["rear_plate"] = None, CV.rear_plate_bent(G["rear_plate"])
snap(p_, "rear plate: pegs through both belt carriers into the pelvis; the spring arm at its neckline clicks over the block between the roll servos", ["rear_plate"], None, -Y_, ["rear_plate"], step=0.2)
clicks("rear_plate", "crush ribs on the two pegs", 0.08, None, ("rear_plate", "pelvis_frame"))
go(p_, "front cover: two pegs into the pelvis", ["front_cover"], None, Y_)
clicks("front_cover", "crush ribs on the two pegs", 0.08, None, ("front_cover", "pelvis_frame"))
right("crotch_strut")
go(p_, "strut: peg through the belt carrier into the pelvis", ["crotch_strut"], None, Y_)
clicks("crotch_strut", "crush ribs on the peg", 0.08, None, ("crotch_strut", "pelvis_frame"), ("crotch_strut", "belt_liner"))
snap(p_, "crotch plate on the front cover", ["crotch_plate"], None, Y_, ["crotch_plate"])
right("belt_white")
snap(p_, "white belt on its carrier", ["belt_white"], None, (-0.93121, -0.10013, 0.35046), ["belt_white"])
right("belt_gold")
gold = [-4.0 * X + s * np.array([-1, 0, 0.3]) / 1.044 for s in np.arange(45, 0, -0.8)] + [-s * X for s in np.arange(4, -0.01, -0.4)]
q = max((round(float((G["belt_gold"].translate((-s, 0, 0)) ^ G["belt_liner"]).volume()), 3), round(float(s), 1)) for s in np.arange(0.2, 1.01, 0.2))
HOLD.append(dict(step="gold belt on its carrier", hooks=["belt_gold"], stops=[q[0], "belt_gold", "belt_liner", q[1]], ok=q[0] > 0.02))
bend(True, "belt_gold")
stage(p_, "gold belt on its carrier: from outside and slightly above, last 4 mm straight in (the same way back when taking it off)", [{"belt_gold": shift(v)} for v in gold], have)
have.append("belt_gold")
bend(False, "belt_gold")
go(p_, "finished hip module on the tube of the stand (tube moves here)", ["stand_tube"], None, -Y_)
clicks("pelvis_frame", "spring tongue under the stand socket", 0.6, 1.1, ("stand_tube", "pelvis_frame"))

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
clicks("hip_lock", "ring lifts over its click bump", 0.25, 0.75, ("hip_lock", "thigh_bone"))
have.append("hip_lock")
snap(j, "hip disc: two split pegs snap into the hip plate; it seats only on a closed lock", ["hip_disc"], Lp, (1, 0, 0), ["hip_disc"])

have = [n for n in have if not n.startswith("R_")]
placed = set(have)
for d_ in (G, B):
    for n in [n for n in d_ if n.startswith("R_")]:
        del d_[n]
# taking an ankle servo out: shin armour off, lower leg off, ankle unit off (all in reverse order), then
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
service, STEPS = STEPS[len(build):], Steps()
service[0]["take_off_first"] = "shin armour off; leg still on the knee: take off knee_cap, then knee_skirt, then servo_clamp_top"
# robot off its stand: the plug goes where the tube was
have = [n for n in G if BODY[n] == "pelvis" and n not in ("stand_tube", "stand_plug")]
go("stand plug", "trapezoid plug into the empty socket, from behind; out again with a finger nail in the groove at its lower edge", ["stand_plug"], None, -Y_, fixed=have, step=0.2)
_t = next(q for q in COVERS["snaps"] if q["catches"] == "stand_plug")
clicks("pelvis_frame", _t["hook"], _t["bend_mm"], _t["strain_percent"], ("stand_plug", "pelvis_frame"))
plug_, have, STEPS = list(STEPS), list(G), build

r = dict(limit_mm3=LIMIT, base="pelvis_frame: lies on the bench, everything is mounted on it", right_side="mirror image (x -> -x) of the left side, same steps", bought_or_joined_parts="a part without a step of its own is listed under 'parts' of the step that brings it in", not_mounted_here="stand_plug: closes the socket of the stand while the robot is off its stand", steps=len(STEPS), clear=sum(s["ok"] for s in STEPS), worst=max((s for s in STEPS if not any("overlap_between" in q for q in s.get("snap", []))), key=lambda s: s["worst_overlap_mm3"])["worst_overlap_mm3"], parts_not_placed=sorted(set(G) - placed),
         not_tested="room for fingers and tools, force of the snaps, cables, bending of the parts", ankle_servo_service=service, stand_plug_when_off_the_stand=plug_, hooks_hold=HOLD, order=STEPS)
(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else LB / "out/build-order.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print({q: r[q] for q in ("steps", "clear", "worst", "parts_not_placed")})

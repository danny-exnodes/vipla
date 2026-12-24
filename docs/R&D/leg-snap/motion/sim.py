"""Motion simulator of the left leg: joint angles -> position of every body -> first collision of the real solids. Research tool, computer model only.

    cd D:/Projects/Danny/en-gunpla && source env/activate.sh
    "$VIPLA_PY" "docs/R&D/leg-sliding/motion/sim.py" selftest|info|gears|trace|range|peel [options]        # see README.md

Signs, in degrees, 0 = saved straight pose:  knee + flex = foot to the rear, - extend | ankle_pitch + toe up, - toe down | ankle_roll + outward = the sole
turns to face outward, its outer edge rises, - inward | hip + forward = the thigh swings to the front, - rearward."""
import argparse
import json
import math
import os
import pathlib
import time
from concurrent.futures import ProcessPoolExecutor

import manifold3d as mf
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT = HERE.parent / "build" / "out"
JOINTS = {"hip": ("forward", "rearward"), "knee": ("flex", "extend"), "ankle_pitch": ("toe_up", "toe_down"), "ankle_roll": ("outward", "inward")}      # (+, -)
RAW = {"hip": -1.0, "knee": 1.0, "ankle_pitch": -1.0, "ankle_roll": 1.0}       # our sign -> right-hand turn about the axis of kinematics.json (checked by selftest)
CAP = {"hip": 130.0, "knee": 170.0, "ankle_pitch": 90.0, "ankle_roll": 90.0}   # the search never goes further
# Travel either way from the straight pose, horn centred there. docs/R&D 06 and 07 name the servos but give no travel; their source sheet figures/servo-drive/
# DRIVE-NOTES.md, table 1, does: STS3032 = 360 deg magnetic encoder, SCS0009 = 300 deg potentiometer.
SERVO = {"knee": 180.0, "ankle_upper": 150.0, "ankle_lower": 150.0, "hip": 180.0}
TOUCH = 1e-6                                                 # mm3 of overlap GROWTH that counts as touching, reason in README.md
MARGIN = 0.3                                                 # mm, clearance wanted between moving printed parts
FIT = 0.02                                                   # a pair nearer than MARGIN + FIT in the straight pose is listed as designed closer than the margin
BEARING = 0.06                                               # mm, a pair nearer than this in the straight pose is a pin, horn or cup in its seat: touching test only
LOSS = 0.01                                                  # mm, a pair designed closer than the margin counts as 'clear' until it loses this much of its designed gap
STEP, MOVE, FINE = 1.0, 0.4, 0.1                             # deg per step at most; mm per step at most near a contact (thinnest wall 0.6); deg of the refinement
REACH = 1.5                                                  # mm, distances are measured up to here; a pair known to be farther apart than it moves is not tested again
GEAR = dict(parts=("thigh_bone", "shin_bone"), pitch_r=6.0, tip_r=7.0, n=12, x=(4.9, 7.5), x_mid=6.15)       # 12 : 12 teeth, module 1, sectors on both sides
GROUPS = ("frame", "inner", "outer")
_STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


# ------------------------------------------------------------------ small maths
def rot(p, d, deg):
    """4x4 turn by deg about the line through p with direction d, right-hand rule."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    a, K, M = math.radians(deg), np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]), np.eye(4)
    M[:3, :3] += math.sin(a) * K + (1 - math.cos(a)) * K @ K
    M[:3, 3] = p - M[:3, :3] @ p
    return M


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def ap(M, p):
    return np.asarray(p) @ M[:3, :3].T + M[:3, 3]


def wrap(a):
    return (a + 180) % 360 - 180


class NoSolution(Exception):
    """A closed loop (four-bar or rod) cannot be closed at this pose."""


class Crank:
    """Rod of fixed length from a pin on a crank (turns about c, axis d) to a moving point. solve(point) -> crank angle in deg, 0 in the straight pose."""
    def __init__(s, c, d, pin, end):
        s.c, s.d, s.pin, s.end = (np.asarray(v, float) for v in (c, d, pin, end))
        s.d = s.d / np.linalg.norm(s.d)
        r = s.pin - s.c
        s.off = s.c + s.d * (r @ s.d)                        # centre of the circle of the pin
        s.u = s.pin - s.off
        s.w, s.L, s.r = np.cross(s.d, s.u), float(np.linalg.norm(s.pin - s.end)), float(np.linalg.norm(s.u))
        s.side = 1.0
        if abs(wrap(s.solve(s.end)[0])) > 1e-6:
            s.side = -1.0
        assert abs(s.solve(s.end)[0]) < 1e-6

    def solve(s, q):
        """Angle and leverage: 1 = rod pulls square to the crank, 0 = dead point (rod and crank in line, two solutions meet)."""
        e = q - s.off
        a, b, c = 2 * e @ s.u, 2 * e @ s.w, e @ e + s.r ** 2 - s.L ** 2      # a cos h + b sin h = c
        k = c / math.hypot(a, b)
        if abs(k) > 1:
            raise NoSolution(f"rod of {s.L:.2f} mm cannot reach (ratio {k:.4f})")
        h = wrap(math.degrees(math.atan2(b, a) + s.side * math.acos(k)))
        t = -s.u * math.sin(math.radians(h)) + s.w * math.cos(math.radians(h))
        return h, abs(float(t / s.r @ (q - s.at(h)))) / s.L

    def at(s, h):
        return ap(rot(s.c, s.d, h), s.pin)


# ------------------------------------------------------------------ the mechanism
class Mechanism:
    def __init__(s, kin, servo=None):
        s.kin, J, R = kin, kin["joints"], kin["rods"]
        s.servo = {**SERVO, **(servo or {})}
        ax = lambda n: (np.array(J[n]["point"], float), np.array(J[n]["axis"], float) / np.linalg.norm(J[n]["axis"]))
        s.ax = {n: ax(n) for n in J}
        k = R["knee_link"]
        s.crank = {"knee": Crank(*s.ax["knee_servo_shaft"], k["on_horn"], k["on_block"])}
        for n in ("upper", "lower"):
            k = R[f"ankle_rod_{n}"]
            s.crank["ankle_" + n] = Crank(*s.ax[f"ankle_servo_{n}_shaft"], k["ball_on_horn"], k["ball_on_foot"])
        s.stud_foot = np.array(kin["frames"]["foot"])[:3, 0]                 # the studs of the foot are parallel to X of the foot frame

    def turn(s, joint, name, v):
        return rot(*s.ax[name], RAW[joint] * v)

    def rod(s, c, horn, end):
        """Rod body carried from ball to ball. Its free spin about its own axis is set so that both cups face their studs equally well (assumption)."""
        p, q = ap(horn, c.pin), ap(end, c.end)
        u0, u1 = (c.end - c.pin) / c.L, (q - p) / np.linalg.norm(q - p)
        x = np.cross(u0, u1)
        n = np.linalg.norm(x)
        M = rot(np.zeros(3), x, math.degrees(math.atan2(n, u0 @ u1))) if n > 1e-12 else np.eye(4)
        psi, tilt = [], []
        for d, T in ((c.d, horn), (s.stud_foot, end)):
            cup, stud = M[:3, :3] @ d, T[:3, :3] @ d
            a, b = (v - u1 * (v @ u1) for v in (cup, stud))
            psi.append(math.degrees(math.atan2(np.cross(a, b) @ u1, a @ b)))
        M = rot(np.zeros(3), u1, sum(psi) / 2) @ M
        for d, T in ((c.d, horn), (s.stud_foot, end)):
            tilt.append(math.degrees(math.acos(min(1.0, (M[:3, :3] @ d) @ (T[:3, :3] @ d)))))
        M[:3, 3] = p - M[:3, :3] @ c.pin
        return M, tilt

    def pose(s, **q):
        """Angles by joint name -> ({body: 4x4}, info). Raises NoSolution. info: servo angles, leverage, tilt of the ball cups."""
        bad = set(q) - set(JOINTS)
        if bad:
            raise ValueError(f"unknown joint {bad}")
        hip, knee, pit, rol = (float(q.get(n, 0.0)) for n in JOINTS)
        T, I = {"pelvis": np.eye(4)}, dict(horn={"hip": hip}, leverage={}, cup_tilt={})
        T["thigh"] = T["servo_knee"] = H = s.turn("hip", "hip_pitch", hip)
        B = s.turn("knee", "knee_upper", knee / 2)                           # relative to the thigh
        h, I["leverage"]["knee"] = s.crank["knee"].solve(ap(B, s.crank["knee"].end))
        I["horn"]["knee"] = h
        G = rot(*s.ax["knee_servo_shaft"], h)
        T["knee_block"], T["horn_knee"] = H @ B, H @ G
        c = s.crank["knee"]
        a, b = c.end - c.pin, ap(B, c.end) - ap(G, c.pin)                    # planar: the link turns about the knee direction only
        w = math.degrees(math.atan2(np.cross(a, b) @ c.d, a @ b))
        M = rot(np.zeros(3), c.d, w)
        M[:3, 3] = ap(G, c.pin) - M[:3, :3] @ c.pin
        T["rod_knee"] = H @ M
        T["shin"] = T["servo_ankle_upper"] = T["servo_ankle_lower"] = S = H @ B @ s.turn("knee", "knee_lower", knee / 2)
        for n, q in s.kin.get("sliders", {}).items():                        # sliding covers, relative to the thigh
            for b, M in s.slider(n, q, B, knee).items():
                T[b] = H @ M
        P = s.turn("ankle_pitch", "ankle_pitch", pit)
        F = P @ s.turn("ankle_roll", "ankle_roll", rol)
        T["ankle_cross"], T["foot"] = S @ P, S @ F
        for n in ("upper", "lower"):
            c = s.crank["ankle_" + n]
            h, I["leverage"]["ankle_" + n] = c.solve(ap(F, c.end))
            I["horn"]["ankle_" + n] = h
            G = rot(c.c, c.d, h)
            M, I["cup_tilt"]["ankle_" + n] = s.rod(c, G, F)
            T["horn_ankle_" + n], T["rod_ankle_" + n] = S @ G, S @ M
        return T, I

    def slider(s, name, q, block, knee):
        """{body: 4x4} of one sliding cover relative to the thigh.
        slider_crank: a wire of fixed length joins a pin on the knee block to a pin on the cover, the cover moves along 'direction'."""
        d = np.array(q["direction"], float)
        d = d / np.linalg.norm(d)
        a, b = (np.array(q[k], float) for k in ("pin_on_block", "pin_on_slider"))
        p = ap(block, a)
        e = b - p                                            # |e + x d| = length of the wire
        h = e @ d
        r = h * h - e @ e + (b - a) @ (b - a)
        if r < 0:
            raise NoSolution(f"the wire of {name} cannot reach")
        x = -h + math.copysign(math.sqrt(r), (b - a) @ d)
        u, v, n = b - a, b + x * d - p, s.ax["knee_upper"][1]
        W = rot(np.zeros(3), n, math.degrees(math.atan2(np.cross(u, v) @ n, u @ v)))
        W[:3, 3] = p - W[:3, :3] @ a
        return {name: shift(x * d), q["wire_body"]: W}

    def hold(s, **q):
        """How well the two ankle servos hold the foot: determinant of d(horns)/d(pitch, roll); 0 = the foot is free in one direction."""
        e, J = 0.01, []
        for n in ("ankle_pitch", "ankle_roll"):
            a, b = (s.pose(**{**q, n: q.get(n, 0.0) + d})[1]["horn"] for d in (-e, e))
            J.append([wrap(b[m] - a[m]) / (2 * e) for m in ("ankle_upper", "ankle_lower")])
        return float(np.linalg.det(np.array(J)))

    def limit(s, joint, sign, others=None, step=0.5):
        """Range of the mechanism alone: (angle, reason). Servo travel, a loop that cannot close, a dead point or a branch jump, whichever comes first."""
        others = dict(others or {})
        q0 = float(others.pop(joint, 0.0))
        det0 = s.hold(**others)

        def state(v):
            try:
                _, I = s.pose(**{**others, joint: v})
            except NoSolution as e:
                return f"loop has no solution beyond this angle = dead point of the crank: {e}", None
            for n, h in I["horn"].items():
                if abs(h) > s.servo[n]:
                    return f"servo travel of {n} (+-{s.servo[n]:.0f})", I
            if joint.startswith("ankle"):
                try:
                    if s.hold(**{**others, joint: v}) * det0 <= 0:
                        return "dead point: the two ankle servos no longer hold the foot", I
                except NoSolution:
                    return "dead point of an ankle crank", I
            return "", I
        why, I = state(q0)
        if why:
            return q0, why
        v = q0
        while abs(v - q0) < CAP[joint] - 1e-9:
            w = v + sign * step
            why, K = state(w)
            if not why:
                jump = max(abs(wrap(K["horn"][n] - I["horn"][n])) for n in K["horn"])
                if jump > 25 * step:                         # a servo that turns 25 times faster than the joint has changed branch or sits in a dead point
                    why = f"branch jump: a horn turns {jump:.0f} deg within {step} deg"
            if why:
                a, b = v, w
                while abs(b - a) > 0.01:
                    m = (a + b) / 2
                    y = state(m)[0]
                    a, b, why = (a, m, y) if y else (m, b, why)
                return round(a, 2), why
            v, I = w, K
        return v, "end of the search, the mechanism itself goes further"


# ------------------------------------------------------------------ geometry
def read_stl(path):
    b = pathlib.Path(path).read_bytes()
    a = np.ascontiguousarray(np.frombuffer(b, _STL, int(np.frombuffer(b, "<u4", 1, 80)[0]), 84)["v"].reshape(-1, 3))
    u, i = np.unique(a.view("V12").ravel(), return_inverse=True)
    return u.view(np.float32).reshape(-1, 3).copy(), i.reshape(-1, 3).astype(np.uint32)


def box_mesh(F, lo, hi):
    """Box given in frame F (4x4) as (V, T) in world coordinates."""
    m = mf.Manifold.cube(np.subtract(hi, lo).tolist()).translate(list(lo)).transform(np.asarray(F, float)[:3]).to_mesh()
    return np.asarray(m.vert_properties)[:, :3].astype(np.float32), np.asarray(m.tri_verts).astype(np.uint32)


def group(p):
    """frame = bone, servos, pins, rods; outer = white, gold, carbon shells; inner = every other cover (black, bead, gunmetal, light)."""
    if p["kind"] == "frame":
        return "frame"
    return "outer" if p["colour"] in ("white", "gold", "carbon") else "inner"


def corners(lo, hi):
    return np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])


class Leg:
    """Mechanism and solids of one folder. extra: {name: dict(V=, T=, body=, group=)} adds solids. hip_servo adds the ASSUMED case of the hip servo as body pelvis."""
    def __init__(s, folder=DEFAULT, servo=None, extra=None, hip_servo=True, touch=TOUCH, margin=MARGIN):
        s.folder, s.touch, s.margin = pathlib.Path(folder), touch, margin
        kin = json.loads((s.folder / "kinematics.json").read_text(encoding="utf-8"))
        s.mech = Mechanism(kin, servo)
        man = {p["name"]: p for p in json.loads((s.folder / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
        s.body = {n: b for b, v in kin["bodies"].items() for n in v["parts"]}
        if set(s.body) != set(man):
            raise SystemExit(f"kinematics.json and manifest.json do not list the same parts: {sorted(set(s.body) ^ set(man))}. Run kinematics.py again.")
        s.file = {n: s.folder / "stl" / p["file"] for n, p in man.items()}
        s.group = {n: group(p) for n, p in man.items()}
        s.extra = dict(extra or {})
        if hip_servo:                                        # STS3032 case as in ghosts() of frame_upper.py: horn face at -9.7, case 5.6 ... 33.1 behind it
            V, T = box_mesh(np.array(kin["frames"]["hip"]), [-9.7 - 33.1, -17.29, -6.0], [-9.7 - 5.6, 5.71, 6.0])
            s.extra["assumed_hip_servo"] = dict(V=V, T=T, body="pelvis", group="frame")
        for n, e in s.extra.items():
            s.body[n], s.group[n] = e["body"], e["group"]
        s._g, s._base, s._pose = {}, {}, {}
        s.leg = np.linalg.inv(np.array(kin["frames"]["leg"]))
        K = np.array(kin["frames"]["knee"])
        a, b = GEAR["x"]
        ring = lambda r: [mf.Manifold.cylinder(b - a, r, r, 96).translate([0, 0, z]) for z in (a, -b)]
        # solids of the zone where the teeth meet, in the straight pose (they belong to the knee block): both tip circles overlap there
        turn = np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])                 # cylinder axis z -> X of the knee frame
        s.lens = []
        for grow in (0.1, 0.1 + margin):
            both = []
            for n in ("knee_upper", "knee_lower"):
                M = K.copy()
                M[:3, 3] = s.mech.ax[n][0]                   # the points lie at X = -11.1 + ...: put them back to the middle plane
                M[:3, 3] += K[:3, 0] * -(np.linalg.inv(K) @ np.r_[s.mech.ax[n][0], 1])[0]
                M[:3, :3] = M[:3, :3] @ turn
                both.append(mf.Manifold.batch_boolean(ring(GEAR["tip_r"] + grow), mf.OpType.Add).transform(M[:3]))
            s.lens.append(both[0] ^ both[1])

    def g(s, n):
        if n not in s._g:
            V, T = (s.extra[n]["V"], s.extra[n]["T"]) if n in s.extra else read_stl(s.file[n])
            m = mf.Manifold(mf.Mesh(V, T))
            if m.status() != mf.Error.NoError or m.is_empty():
                raise SystemExit(f"{n}: not a closed solid ({m.status()})")
            b = np.array(m.bounding_box())
            s._g[n] = m, b[:3], b[3:]
        return s._g[n]

    # -------------------------------------------------------------- one pair of parts
    def overlap(s, a, b, T, solid=False):
        """Volume two parts share at the pose T (bodies -> 4x4), in the coordinates of a. The meeting teeth are left out."""
        A, B = s.g(a)[0], s.g(b)[0]
        inv = np.linalg.inv(T[s.body[a]])
        I = A ^ B.transform((inv @ T[s.body[b]])[:3])
        if {a, b} == set(GEAR["parts"]) and not I.is_empty():
            I = I - s.lens[0].transform((inv @ T["knee_block"])[:3])
        return I if solid else float(I.volume())

    def gap(s, a, b, T, reach):
        A, B = s.g(a)[0], s.g(b)[0]
        inv = np.linalg.inv(T[s.body[a]])
        if {a, b} == set(GEAR["parts"]):
            A = A - s.lens[1].transform((inv @ T["knee_block"])[:3])
        return float(A.min_gap(B.transform((inv @ T[s.body[b]])[:3]), reach))

    def base(s, a, b):
        """Overlap and gap in the straight pose; the gap decides which gap the pair has to keep, see want()."""
        if (a, b) not in s._base:
            T = {x: np.eye(4) for x in (*s.mech.kin["bodies"], "pelvis")}
            s._base[a, b] = (s.overlap(a, b, T), s.gap(a, b, T, s.margin + FIT)) if s.near(a, b, np.eye(4), 1.0) else (0.0, s.margin + FIT)
        return s._base[a, b]

    def want(s, a, b):
        """Gap a pair has to keep: the margin, or its designed gap where that is smaller. None for a bearing (touching test only)."""
        g = s.base(a, b)[1]
        return None if g < BEARING else min(s.margin, g - LOSS)

    def near(s, a, b, R, r):
        (_, p, q), (_, u, v) = s.g(a), s.g(b)
        c = ap(R, corners(u, v))
        return bool((c.min(0) - r < q).all() and (p - r < c.max(0)).all())

    def scan(s, a, b, joint, others, v0, v1, seen):
        """Follow one pair from v0 to v1. seen: state of the chunk before. Returns dict(touch=, clear=), angles or None."""
        out = dict(seen)
        A, lo, hi = s.g(a)
        cb = corners(*s.g(b)[1:])
        sign = 1.0 if v1 >= v0 else -1.0
        vol0, want = s.base(a, b)[0], s.want(a, b)
        run = want is None                                   # bearing

        def pose(v):                                         # most pairs ask for the same angles
            k = (joint, v, *sorted(others.items()))
            if k not in s._pose:
                if len(s._pose) > 4000:
                    s._pose.clear()
                s._pose[k] = s.mech.pose(**{**others, joint: v})[0]
            return s._pose[k]

        def rel(T):
            return np.linalg.inv(T[s.body[a]]) @ T[s.body[b]]

        def hit(v, what, T=None):
            T = T or pose(v)
            if not s.near(a, b, rel(T), s.margin):
                return False
            if what == "touch":
                return s.overlap(a, b, T) - vol0 > s.touch
            return s.gap(a, b, T, s.margin + 0.01) < want

        def refine(x, y, what):                              # x free, y not
            while abs(y - x) > FINE / 2:
                m = (x + y) / 2
                x, y = (x, m) if hit(m, what) else (m, y)
            return y
        todo = [w for w in ("clear", "touch") if out.get(w) is None and not (w == "clear" and run)]
        v, T = v0, pose(v0)
        if v0 == others.get(joint, 0.0):                     # the start itself
            for w in list(todo):
                if hit(v0, w, T):
                    out[w] = v0
                    todo.remove(w)
        free = 0.0                                           # the pair is known to be at least this far apart at v
        while "touch" in todo and abs(v1 - v) > 1e-9:
            w = v + sign * min(STEP, abs(v1 - v))
            U = pose(w)
            for _ in range(12):                              # shorten the step until nothing in the common box moves more than allowed
                c0, c1 = ap(rel(T), cb), ap(rel(U), cb)
                p = np.maximum(np.minimum(c0.min(0), c1.min(0)) - 1.0, lo - s.margin)
                q = np.minimum(np.maximum(c0.max(0), c1.max(0)) + 1.0, hi + s.margin)
                if (p > q).any():
                    d = -1.0                                 # boxes stay apart during the whole step
                    break
                x = corners(p, q)
                d = float(np.linalg.norm(ap(rel(T) @ np.linalg.inv(rel(U)), x) - x, axis=1).max())
                far = free - s.margin - 0.02                 # moving less than this cannot use up the known distance: no test needed
                if d <= max(MOVE, far):
                    break
                w = v + (w - v) * max(0.2, 0.95 * max(MOVE, far) / d)
                U = pose(w)
            if 0 <= d <= far:
                free -= d
            elif d < 0:
                free = 0.0
            else:
                near = "clear" not in todo                   # bearing, or the margin is used up already: only the overlap counts (fast)
                free = 0.0 if near else s.gap(a, b, U, REACH)
                for what in list(todo):
                    if (free < want) if what == "clear" else (free < 1e-3 and hit(w, what, U)):
                        out[what] = refine(v, w, what)
                        todo.remove(what)
            v, T = w, U
        if out.get("touch") is not None and out.get("clear") is None and not run:
            out["clear"] = out["touch"]
        out["running_fit"] = run
        return out

    def describe(s, a, b, pose, joint=None, sign=0):
        """Overlap of a pair at a pose: volume, depth, extent along the motion, place."""
        T, _ = s.mech.pose(**pose)
        I = s.overlap(a, b, T, solid=True)
        if I.is_empty():
            return None
        big = max(I.decompose(), key=lambda m: m.volume())
        P = np.asarray(big.to_mesh().vert_properties)[:, :3].astype(float)
        c = (P.min(0) + P.max(0)) / 2
        D = np.linalg.svd(P - P.mean(0), full_matrices=False)[2] if len(P) > 3 else np.eye(3)
        ext = np.ptp(P @ D.T, axis=0)
        L = ap(s.leg, c)
        o = dict(volume_mm3=round(float(I.volume()), 2), depth_mm=round(float(ext.min()), 2), on_a_straight=np.round(c, 1).tolist(),
                 on_b_straight=np.round(ap(np.linalg.inv(T[s.body[b]]) @ T[s.body[a]], c), 1).tolist(), world_in_pose=np.round(ap(T[s.body[a]], c), 1).tolist(),
                 place=f"on {a}: {'outer' if L[0] > 0 else 'inner'} {abs(L[0]):.0f}, {'front' if L[1] > 0 else 'rear'} {abs(L[1]):.0f} from the leg axis, {c[2]:.0f} above the floor in the straight pose")
        if joint:
            try:
                q = {**pose, joint: pose.get(joint, 0.0) - sign * 0.2}
                R0, R1 = (np.linalg.inv(M[s.body[a]]) @ M[s.body[b]] for M in (s.mech.pose(**q)[0], T))
                d = c - ap(R0 @ np.linalg.inv(R1), c)
                n = np.linalg.norm(d)
                if n > 1e-9:
                    o["along_motion_mm"], o["speed_mm_per_deg"] = round(float(np.ptp(P @ (d / n))), 2), round(n / 0.2, 3)
            except NoSolution:
                pass
        return o

    # -------------------------------------------------------------- which pairs count
    def select(s, parts):
        """parts: None = all, a group or part name, a list of them, or a function name -> bool."""
        if parts is None:
            return set(s.body)
        if callable(parts):
            return {n for n in s.body if parts(n)}
        parts = [parts] if isinstance(parts, str) else list(parts)
        bad = [p for p in parts if p not in GROUPS and p not in s.body]
        if bad:
            raise ValueError(f"no such part or group: {bad}")
        return {n for n in s.body if n in parts or s.group[n] in parts}

    def pairs(s, joint, v0, v1, others, parts=None, remove=()):
        """Two lists: pairs of parts whose bodies move against each other between v0 and v1, and pairs that only stand differently than in the
        straight pose because of the other joints."""
        Ts = [s.mech.pose(**{**others, joint: v})[0] for v in np.linspace(v0, v1, 6)]
        B, use, gone = sorted(set(s.body.values())), sorted(s.select(parts)), {frozenset(p) for p in remove}
        move, still = set(), set()
        for i, a in enumerate(B):
            for b in B[i + 1:]:
                R = [np.linalg.inv(T[a]) @ T[b] for T in Ts]
                if max(np.abs(r - R[0]).max() for r in R) > 1e-9:
                    move |= {(a, b), (b, a)}
                elif np.abs(R[0] - np.eye(4)).max() > 1e-9:
                    still |= {(a, b), (b, a)}
        P = [(a, b) for i, a in enumerate(use) for b in use[i + 1:] if frozenset((a, b)) not in gone]
        return tuple([(a, b) for a, b in P if (s.body[a], s.body[b]) in k] for k in (move, still))

    def meet(s, P, joint, others, v0, v1):
        """Of the pairs P, those whose boxes come within the margin anywhere between v0 and v1. A pair left out here cannot touch."""
        n = max(2, math.ceil(abs(v1 - v0) / STEP) + 1)
        Ts = [s.mech.pose(**{**others, joint: v})[0] for v in np.linspace(v0, v1, n)]
        R, out = {}, []
        for a, b in P:
            k = s.body[a], s.body[b]
            if k not in R:
                R[k] = np.array([np.linalg.inv(T[k[0]]) @ T[k[1]] for T in Ts])
            (_, p, q), (_, u, w) = s.g(a), s.g(b)
            c = np.einsum("nij,kj->nki", R[k][:, :3, :3], corners(u, w)) + R[k][:, None, :3, 3]
            pad = s.margin + 0.02 + np.linalg.norm(np.diff(c, axis=0), axis=2).max()       # and what a corner moves from one angle to the next
            if ((c.min(1) - pad < q).all(1) & (p - pad < c.max(1)).all(1)).any():
                out.append((a, b))
        return out

    def excluded(s):
        """Every pair that is not tested in the normal way, with the reason."""
        n = {}
        for a, b in s.body.items():
            n.setdefault(b, []).append(a)
        r = [dict(pairs=len(v) * (len(v) - 1) // 2, what=f"all pairs inside body {b}", reason="one rigid body, nothing moves") for b, v in n.items()]
        for a, b in (("thigh", "servo_knee"), ("shin", "servo_ankle_upper"), ("shin", "servo_ankle_lower"), ("servo_ankle_upper", "servo_ankle_lower")):
            r.append(dict(pairs=len(n[a]) * len(n[b]), what=f"{a} x {b}", reason="servo case closed into that bone, nothing moves"))
        r.append(dict(pairs=1, what=" x ".join(GEAR["parts"]) + ", only inside the zone where the tip circles of the two gear sectors cross", reason="meshing teeth; checked apart by gears(). Outside that zone the pair is tested"))
        return r

    # -------------------------------------------------------------- the search
    def _run(s, tasks, jobs):
        if jobs <= 1 or len(tasks) < 8:
            return [_task(t, s) for t in tasks]
        if getattr(s, "_pool", None) is None:
            s._pool = ProcessPoolExecutor(jobs, initializer=_init, initargs=(dict(folder=str(s.folder), servo=s.mech.servo, extra=s.extra, hip_servo=False, touch=s.touch, margin=s.margin),))
        return list(s._pool.map(_task, tasks, chunksize=max(1, len(tasks) // (jobs * 12))))

    def close(s):
        if getattr(s, "_pool", None):
            s._pool.shutdown()
            s._pool = None

    def _search(s, joint, direction, parts, others, remove, stop, jobs, chunk=15.0, to=None):
        """All pairs, chunk by chunk of the angle, until 'stop' accepts a pair that touched, or the mechanism ends."""
        if direction not in JOINTS[joint]:
            raise ValueError(f"{joint}: direction is one of {JOINTS[joint]}")
        sign = 1.0 if direction == JOINTS[joint][0] else -1.0
        others = {k: float(v) for k, v in (others or {}).items()}
        v0 = others.get(joint, 0.0)
        end, why = s.mech.limit(joint, sign, others)
        if to is not None and (to - end) * sign < 0:
            end, why = float(to), "end asked for"
        P, still = s.pairs(joint, v0, end, others, parts, remove) if end != v0 else ([], [])
        T = s.mech.pose(**{**others, joint: v0})[0] if still else None
        still = [dict(a=a, b=b, volume_mm3=round(v, 2)) for a, b in still if s.near(a, b, np.linalg.inv(T[s.body[a]]) @ T[s.body[b]], 0.0) and (v := s.overlap(a, b, T) - s.base(a, b)[0]) > s.touch]
        live, done, v = {p: {} for p in P}, {}, v0
        t0 = time.time()
        while live and (end - v) * sign > 1e-9:
            w = v + sign * min(chunk, abs(end - v))
            for p, r in s._run([(*p, joint, others, v, w, live[p]) for p in s.meet(live, joint, others, v, w)], jobs):
                live[p] = r
            for p in [p for p, r in live.items() if r.get("touch") is not None]:
                done[p] = live.pop(p)
            v = w
            if any(stop(*p) for p in done):
                break
        return dict(sign=sign, start=v0, others=others, end=end, why=why, done=done, live=live, reached=v, still=still, pairs=len(P), seconds=round(time.time() - t0, 1))

    def free_range(s, joint, direction, parts=None, others=None, remove=(), jobs=8):
        """First angle where any allowed pair touches, and first angle where any pair comes nearer than the margin.
        parts = filter (both partners must pass), others = angles of the other joints (and the start angle of this one)."""
        r = s._search(joint, direction, parts, others, remove, lambda a, b: True, jobs)
        o = dict(joint=joint, direction=direction, others=r["others"], pairs=r["pairs"], mechanism=dict(angle=r["end"], reason=r["why"]), touch=None, clear=None,
                 blocked_by_other_joints=r["still"], seconds=r["seconds"])
        g = r["sign"]
        both = {**r["live"], **r["done"]}
        for what in ("touch", "clear"):
            c = sorted((g * q[what], p) for p, q in both.items() if q.get(what) is not None)
            if c:
                v, p = c[0]
                o[what] = dict(angle=round(g * v, 2), a=p[0], b=p[1], groups=[s.group[n] for n in p])
                if what == "clear":
                    o[what]["gap_to_keep_mm"] = round(s.want(*p) or 0.0, 3)
        if o["touch"]:
            o["touch"].update(s.describe(o["touch"]["a"], o["touch"]["b"], {**r["others"], joint: o["touch"]["angle"]}, joint, g) or {})
        return o

    def peel(s, joint, direction, parts=None, others=None, remove=(), jobs=8, through_frame=False, to=None):
        """Ordered list of blocking pairs: record a pair, take it out, go on, until two frame parts touch or the mechanism ends.
        Each pair is followed on its own, so the order of removal cannot change the result."""
        frame = lambda a, b: not through_frame and s.group[a] == s.group[b] == "frame"
        r = s._search(joint, direction, parts, others, remove, frame, jobs, to=to)
        g, L = r["sign"], sorted((r["sign"] * q["touch"], p) for p, q in r["done"].items())
        stop = next(((v, p) for v, p in L if frame(*p)), None)
        last = g * stop[0] if stop else r["end"]
        rows = []
        for v, p in L:
            if stop and v > stop[0]:
                break
            q = {**r["others"], joint: g * v}
            c = r["done"][p].get("clear")
            row = dict(angle=round(g * v, 2), a=p[0], b=p[1], groups=[s.group[n] for n in p], bodies=[s.body[n] for n in p], clear_angle=None if c is None else round(c, 2),
                       gap_to_keep_mm=None if s.want(*p) is None else round(s.want(*p), 3), bearing=r["done"][p]["running_fit"], at_touch=s.describe(*p, q, joint, g), blocks=bool(stop and p == stop[1]))
            for k, x in (("plus_5_deg", v + 5), ("at_end", g * last)):
                if x <= g * last + 1e-9:
                    row[k] = s.describe(*p, {**r["others"], joint: g * x}, joint, g)
            rows.append(row)
        near = sorted((round(q["clear"], 2), *p) for p, q in r["live"].items() if q.get("clear") is not None and (q["clear"] - last) * g <= 0)
        return dict(joint=joint, direction=direction, others=r["others"], pairs=r["pairs"], end=round(last, 2),
                    end_reason=f"frame blocks: {stop[1][0]} x {stop[1][1]}" if stop else r["why"], mechanism=dict(angle=r["end"], reason=r["why"]),
                    list=rows, blocked_by_other_joints=r["still"], only_nearer_than_margin=[dict(angle=v, a=a, b=b) for v, a, b in sorted(near, key=lambda t: g * t[0])], seconds=r["seconds"])

    # -------------------------------------------------------------- gears
    def gears(s, flexes):
        """Teeth of the saved solids, cut at the middle of both sectors, at each knee angle: shared area and play (turn of the shin about its axis until teeth touch)."""
        K = np.array(s.mech.kin["frames"]["knee"])
        W = np.linalg.inv(K)[[1, 2, 0]]                      # world -> (Y, Z, X) of the knee frame
        cU, cL = (ap(W, s.mech.ax[n][0])[:2] for n in ("knee_upper", "knee_lower"))
        disc = lambda c, r: mf.CrossSection.circle(r, 128).translate(c.tolist())
        zone, out = disc(cU, GEAR["tip_r"] + 0.1) ^ disc(cL, GEAR["tip_r"] + 0.1), []
        for f in flexes:
            row = dict(knee=round(float(f), 2))
            T, _ = s.mech.pose(knee=f)
            inv = np.linalg.inv(T["knee_block"])
            for side, x in (("outer", GEAR["x_mid"]), ("inner", -GEAR["x_mid"])):
                A, B = (s.g(n)[0].transform((np.vstack([W, [0, 0, 0, 1]]) @ inv @ T[s.body[n]])[:3]).slice(x) ^ disc(c, 7.6) for n, c in zip(GEAR["parts"], (cU, cL)))
                share = lambda d: float((A ^ B.translate((-cL).tolist()).rotate(d).translate(cL.tolist()) ^ zone).area())
                play = []
                for g in (1, -1):
                    play.append(next((round(float(g * d), 2) for d in np.arange(0, 8.01, 0.1) if share(g * d) > 0.01), None))
                row[side] = dict(area_mm2=round(share(0.0), 4), play_deg=play)
            row["engaged"] = all(p is not None and abs(p) < 5 for q in ("outer", "inner") for p in row[q]["play_deg"])
            out.append(row)
        return out


_LEG = None


def _init(kw):
    global _LEG
    _LEG = Leg(**kw)


def _task(t, leg=None):
    a, b, joint, others, v0, v1, seen = t
    return (a, b), (leg or _LEG).scan(a, b, joint, others, v0, v1, seen)


# ------------------------------------------------------------------ tests with known answers
def selftest(folder, jobs):
    ok, L = [], Leg(folder)
    M, J = L.mech, L.mech.kin["joints"]

    def test(name, good, text):
        ok.append(bool(good))
        print(("ok    " if good else "FAIL  ") + name + ": " + text, flush=True)

    # 1 straight pose
    T, I = M.pose()
    d = max(np.abs(m - np.eye(4)).max() for m in T.values())
    test("straight pose", d < 1e-9 and max(abs(h) for h in I["horn"].values()) < 1e-6, f"largest matrix error {d:.1e}")
    P = [(a, b) for i, a in enumerate(sorted(L.body)) for b in sorted(L.body)[i + 1:] if L.body[a] != L.body[b]]
    v = [(L.overlap(a, b, T) - L.base(a, b)[0], a, b) for a, b in P if L.near(a, b, np.eye(4), 1.0)]
    w = max(v)
    v0 = max((L.base(a, b)[0], a, b) for _, a, b in v)
    test("straight pose, growth", abs(w[0]) < 1e-6, f"{len(v)} near pairs of {len(P)} between bodies, largest growth {w[0]:.1e} mm3; largest overlap already there {v0[0]:.4f} mm3 ({v0[1]} x {v0[2]})")

    # 2 loops keep their length: over the range of each joint and at 400 mixed poses
    rng, worst, n, none = np.random.default_rng(1), {}, 0, 0
    R = {j: [M.limit(j, g)[0] for g in (-1, 1)] for j in JOINTS}
    Q = [{j: x} for j in JOINTS for x in np.arange(R[j][0], R[j][1], 0.25)] + [{j: rng.uniform(*R[j]) for j in JOINTS} for _ in range(400)]
    for q in Q:
        try:
            T, _ = M.pose(**q)
        except NoSolution:
            none += 1
            continue
        n += 1
        for k, c in M.crank.items():
            horn, rod, end, base = {"knee": ("horn_knee", "rod_knee", "knee_block", "thigh")}.get(k, (f"horn_{k}", f"rod_{k}", "foot", "shin"))
            p, e = ap(T[horn], c.pin), ap(T[end], c.end)
            for key, x in ((f"{k} length", np.linalg.norm(p - e) - c.L), (f"{k} rod ends", max(np.linalg.norm(ap(T[rod], c.pin) - p), np.linalg.norm(ap(T[rod], c.end) - e))),
                           (f"{k} crank", np.linalg.norm(p - ap(T[base], c.off)) - c.r)):
                worst[key] = max(worst.get(key, 0), abs(x))
    test("rod lengths", max(worst.values()) < 1e-6, f"{n} poses, largest error {max(worst.values()):.1e} mm ({none} mixed poses have no solution); ranges { {j: [round(x, 1) for x in r] for j, r in R.items()} }")
    s = [abs(np.linalg.norm(np.subtract(*[r[k] for k in r if k.startswith(("on_", "ball_on"))])) - r["length"]) for r in M.kin["rods"].values()]
    test("rod lengths as listed", max(s) < 1e-3, f"end points of kinematics.json against its rounded lengths: {max(s):.1e} mm")

    # 2b sliding covers: the wire keeps its length and its ends (matrices against a formula in the plane), every cover rests in the straight pose and moves
    # along its direction only, the travel is steady (no jump), never backwards while the knee bends
    U, xk = (np.array(J["knee_upper"][k], float) for k in ("point", "axis"))
    for n, q in M.kin.get("sliders", {}).items():
        d = np.array(q["direction"], float) / np.linalg.norm(q["direction"])
        ang, e, trav = np.arange(-5, 100.01, 0.5), 0.0, []
        for v in ang:
            T, _ = M.pose(knee=v, hip=15)
            X = np.linalg.inv(T["thigh"]) @ T[n]
            trav.append(float(X[:3, 3] @ d))
            e = max(e, np.abs(X - shift(trav[-1] * d)).max())
            if q["kind"] == "slider_crank":
                a, b = (np.array(q[k], float) for k in ("pin_on_block", "pin_on_slider"))
                W = T[q["wire_body"]]
                e = max(e, np.linalg.norm(ap(W, a) - ap(T["knee_block"], a)), np.linalg.norm(ap(W, b) - ap(T[n], b)))
                f, g = xk / np.linalg.norm(xk), d                            # by hand: height of the crank pin + height of the wire over its foot
                w = np.cross(g, f)
                flat = lambda p: complex((p - U) @ w, (p - U) @ g)
                A = flat(a) * np.exp(1j * math.radians(RAW["knee"] * v / 2))
                hand = A.imag + math.copysign(math.sqrt(abs(flat(b) - flat(a)) ** 2 - (flat(b).real - A.real) ** 2), flat(b).imag - flat(a).imag) - flat(b).imag
                e = max(e, abs(hand - trav[-1]))
        trav = np.array(trav)
        s0 = np.diff(trav) * (1 if trav[-1] > 0 else -1)
        test(f"cover {n}", e < 1e-3 and abs(np.interp(0, ang, trav)) < 1e-9 and s0.min() > -1e-9 and np.abs(s0).max() < 0.5,
             f"{q['kind']}, largest error {e:.1e} mm; travel {np.round(np.interp([-5, 30, 60, 80, 100], ang, trav), 2).tolist()} mm at -5, 30, 60, 80, 100 deg; at most {np.abs(s0).max() * 2:.2f} mm per deg")

    # 3 knee table: horn -> block with a second, independent formula (intersection of two circles in the plane), and back with the solver
    c, U, d = M.crank["knee"], M.ax["knee_upper"][0], M.ax["knee_upper"][1]
    e1 = c.u / c.r
    e2 = np.cross(d, e1)
    flat = lambda p: complex((p - c.off) @ e1, (p - c.off) @ e2)
    u, b0 = flat(U), flat(c.end)
    arm, tab, err, back = abs(b0 - u), M.kin["knee_drive"]["horn_deg_to_block_deg"], [], []

    def block(h, side):
        p = c.r * np.exp(1j * math.radians(h)) - u
        return u + p / abs(p) * arm * np.exp(1j * side * math.acos((abs(p) ** 2 + arm ** 2 - c.L ** 2) / (2 * abs(p) * arm)))
    side = min((1, -1), key=lambda k: abs(block(0, k) - b0))
    lo, hi = -R["knee"][1] / 2, -R["knee"][0] / 2                            # block angles of the table: bending is negative
    for h, x in tab.items():                                                 # the table counts the other way round: its minus = our plus
        y = -math.degrees(np.angle((block(-float(h), side) - u) / (b0 - u)))
        err.append(abs(y - x))
        if -110 <= float(h) <= 50:
            back.append(abs(M.pose(knee=-2 * y)[1]["horn"]["knee"] + float(h)))
    test("knee table", max(err) < 0.02 and max(back) < 1e-6, f"{len(err)} rows, largest difference {max(err):.3f} deg; solver returns the horn angle to {max(back):.1e} deg on {len(back)} rows between the dead points; block {lo:.2f} ... {hi:.2f}")

    # 4 path of the ankle under knee flexion, by hand in the plane: front y, up z; lower axis 12 below the upper one
    K = np.array(M.kin["frames"]["knee"])
    f = lambda p: ap(np.linalg.inv(K), p)[1:]
    a, w = f(M.ax["ankle_pitch"][0]) - f(M.ax["knee_lower"][0]), []
    for q in (q for q in (30, 60, 90, 120) if q < R["knee"][1]):
        h, g = math.radians(q / 2), math.radians(q)                          # rear = -y, so y' = y cos + z sin, z' = -y sin + z cos
        hand = f(U) + [-12 * math.sin(h) + a[0] * math.cos(g) + a[1] * math.sin(g), -12 * math.cos(h) - a[0] * math.sin(g) + a[1] * math.cos(g)]
        w.append((np.linalg.norm(f(ap(M.pose(knee=q)[0]["foot"], M.ax["ankle_pitch"][0])) - hand), q, hand - f(M.ax["ankle_pitch"][0])))
    test("path of the ankle", max(x[0] for x in w) < 2e-3, f"largest difference {max(x[0] for x in w):.1e} mm; at 90 deg the ankle is {-w[2][2][0]:.1f} to the rear and {w[2][2][1]:.1f} up")

    # 5 signs in words
    toe, sole = np.array(M.kin["frames"]["foot"]) @ [0, 60, 5, 1], np.array(M.kin["frames"]["foot"])
    ank = M.ax["ankle_pitch"][0]
    mv = lambda q, body, p: ap(M.pose(**q)[0][body], p[:3]) - p[:3]
    s = dict(knee=mv(dict(knee=5), "foot", ank)[1] < 0, hip=mv(dict(hip=5), "foot", ank)[1] > 0, ankle_pitch=mv(dict(ankle_pitch=5), "foot", toe)[2] > 0,
             ankle_roll=mv(dict(ankle_roll=5), "foot", sole @ [15, 0, 0, 1])[2] > 0 and mv(dict(ankle_roll=5), "foot", sole @ [0, 0, 0, 1])[0] < 0)
    test("signs", all(s.values()), "knee + foot to the rear, hip + foot to the front, pitch + toe up, roll + outer edge up and sole outward")

    # 6 a collision at a computed angle: two 0.6 mm plates 50 ... 60 mm from the pitch axis, the fixed one turned by 20 deg. Upper face of the one and lower
    # face of the other touch the same circle of radius 0.3, so the plates meet at 20 deg; 0.3 mm gap at asin(0.3 / 50) = 0.344 deg before that
    p, x = M.ax["ankle_pitch"]
    y = np.cross([0, 0, 1.0], x)
    y *= np.sign(y[1]) / np.linalg.norm(y)
    F = np.eye(4)
    F[:3, :3], F[:3, 3] = np.c_[x, y, np.cross(x, y)], p
    F2 = M.turn("ankle_pitch", "ankle_pitch", 20.0) @ F
    up = 1 if F[2, 2] > 0 else -1
    z = lambda a, b: sorted((up * a, up * b))
    (a0, a1), (b0, b1) = z(-0.3, 0.3), z(0.3, 0.9)
    plate = lambda F, lo, hi: dict(zip("VT", box_mesh(F, [-2, 50, lo], [2, 60, hi])), group="outer")
    X = Leg(folder, extra=dict(test_moving=dict(plate(F, a0, a1), body="ankle_cross"), test_fixed=dict(plate(F2, b0, b1), body="shin")), hip_servo=False)
    r = X.free_range("ankle_pitch", "toe_up", ["test_moving", "test_fixed"], jobs=1)
    t, k = r["touch"], r["clear"]
    test("artificial collision", t and abs(t["angle"] - 20) <= 0.1 and abs(k["angle"] - 19.656) <= 0.1, f"touch {t and t['angle']} (computed 20.00), 0.3 mm gap {k and k['angle']} (computed 19.66)")
    # thin plate far out: at 1 deg per step it would be jumped over (1.05 mm per step, plates 0.3 + 0.3 thick)
    (a0, a1), (b0, b1) = z(-0.15, 0.15), z(0.15, 0.45)
    X = Leg(folder, extra=dict(test_moving=dict(plate(F, a0, a1), body="ankle_cross"), test_fixed=dict(plate(M.turn("ankle_pitch", "ankle_pitch", 20.4) @ F, b0, b1), body="shin")), hip_servo=False)
    t = X.free_range("ankle_pitch", "toe_up", ["test_moving", "test_fixed"], jobs=1)["touch"]
    test("thin plate not jumped over", t and abs(t["angle"] - 20.4) <= 0.1, f"0.3 mm plates, touch {t and t['angle']} (computed 20.40)")
    # a grazing contact: plates 0.1 wide and 0.5 long. A threshold of 0.02 mm3 would see it 0.4 deg too late
    (a0, a1), (b0, b1) = z(-0.3, 0.3), z(0.3, 0.9)
    thin = lambda F, lo, hi: dict(zip("VT", box_mesh(F, [-0.05, 50, lo], [0.05, 50.5, hi])), group="outer")
    X = Leg(folder, extra=dict(test_moving=dict(thin(F, a0, a1), body="ankle_cross"), test_fixed=dict(thin(F2, b0, b1), body="shin")), hip_servo=False)
    t = X.free_range("ankle_pitch", "toe_up", ["test_moving", "test_fixed"], jobs=1)["touch"]
    test("light contact", t and abs(t["angle"] - 20) <= 0.1, f"touch {t and t['angle']} (computed 20.00)")
    # bearings stay silent although every overlap counts: pins, horns and cups in their seats over the working range
    w = 0.0
    B = [(a, b) for a, b in P if L.near(a, b, np.eye(4), 0.4) and L.want(a, b) is None]
    for j, low, top in (("knee", -20, 100), ("ankle_pitch", -20, 20), ("ankle_roll", -15, 15)):      # roll: used to 9; at 20 deg inward the upper foot cup really touches the shank of its ball pin
        for x in np.linspace(low, top, 40):
            T = M.pose(**{j: x})[0]
            w = max(w, *(L.overlap(a, b, T) - L.base(a, b)[0] for a, b in B))
    test("bearings do not report", w < L.touch / 10, f"{len(B)} pairs, largest growth {w:.1e} mm3")
    print(f"{sum(ok)} of {len(ok)} passed")
    return all(ok)


def show(r):
    if "list" in r:
        print(f"{r['joint']} {r['direction']}: {r['pairs']} pairs, {r['seconds']} s, ends at {r['end']}: {r['end_reason']}; mechanism alone {r['mechanism']}")
        if r["blocked_by_other_joints"]:
            print("  the angles of the other joints alone already make these touch:", *(f"{q['a']} x {q['b']} ({q['volume_mm3']} mm3)" for q in r["blocked_by_other_joints"]))
        for q in r["list"]:
            t, e = q["at_touch"] or {}, q.get("at_end") or {}
            print(f"{q['angle']:8.2f}  0.3 mm {str(q['clear_angle']):>7s}  {q['a']:20s} {q['b']:20s} {'/'.join(q['groups']):12s} end: {e.get('volume_mm3')} mm3, depth {e.get('depth_mm')}  {t.get('place', '')}{'  <- BLOCKS' if q['blocks'] else ''}")
    else:
        print(json.dumps(r, indent=1))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=["selftest", "info", "gears", "trace", "range", "peel"])
    p.add_argument("--geometry", default=str(DEFAULT), help="folder with kinematics.json and stl/")
    p.add_argument("--joint", choices=list(JOINTS), default="knee")
    p.add_argument("--direction", help="flex extend | toe_up toe_down | outward inward | forward rearward")
    p.add_argument("--parts", nargs="*", help="groups (frame inner outer) or part names; both partners of a pair must be in it")
    p.add_argument("--others", default="{}", help='angles of the other joints, e.g. {"knee": 30}')
    p.add_argument("--servo", default="{}", help='servo travel either way, e.g. {"knee": 135}')
    p.add_argument("--through-frame", action="store_true", help="peel: do not stop at the first frame pair")
    p.add_argument("--no-hip-servo", action="store_true", help="leave out the assumed case of the hip servo")
    p.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    p.add_argument("--out", help="write the result as JSON")
    a = p.parse_args()
    if a.do == "selftest":
        raise SystemExit(0 if selftest(a.geometry, a.jobs) else 1)
    L, others = Leg(a.geometry, json.loads(a.servo), hip_servo=not a.no_hip_servo), json.loads(a.others)
    d = a.direction or JOINTS[a.joint][0]
    if a.do == "info":
        r = dict(groups={g: sorted(n for n in L.body if L.group[n] == g) for g in GROUPS}, servo=L.mech.servo, excluded=L.excluded(),
                 mechanism={f"{j} {w}": L.mech.limit(j, g, others) for j, v in JOINTS.items() for w, g in zip(v, (1, -1))})
        P = [(x, y) for i, x in enumerate(sorted(L.body)) for y in sorted(L.body)[i + 1:] if L.body[x] != L.body[y] and {L.body[x], L.body[y]} not in ({"thigh", "servo_knee"}, {"shin", "servo_ankle_upper"}, {"shin", "servo_ankle_lower"})]
        r["running_fits"] = [dict(a=x, b=y, overlap_mm3=round(q[0], 4), gap_mm=round(q[1], 3), bearing=q[1] < BEARING) for x, y in P if (q := L.base(x, y))[1] < L.margin + FIT - 1e-9]
        print(json.dumps(r, indent=1))
    elif a.do == "gears":
        ends = [L.mech.limit("knee", g)[0] for g in (-1, 1)]
        r = L.gears([f for f in np.arange(-40, 121, 5.0) if ends[0] < f < ends[1]])
        print(*r, sep="\n")
    elif a.do == "trace":
        g = 1 if d == JOINTS[a.joint][0] else -1
        end, why = L.mech.limit(a.joint, g, others)
        r = []
        for v in [*np.arange(0, abs(end), 5.0), abs(end)]:
            I = L.mech.pose(**{**others, a.joint: g * v})[1]
            r.append({a.joint: round(float(g * v), 2) + 0.0, **{k: {n: (np.round(x, 2) + 0.0).tolist() for n, x in q.items()} for k, q in I.items()}})
        print(*r, f"ends at {end}: {why}", sep="\n")
    else:
        r = (L.free_range if a.do == "range" else L.peel)(a.joint, d, a.parts, others, jobs=a.jobs, **({"through_frame": True} if a.do == "peel" and a.through_frame else {}))
        show(r)
    L.close()
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

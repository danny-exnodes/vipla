"""Joint angles -> 4x4 matrix of every body. Linkages ported from leg-snap/motion/sim.py; the hip links are planar four-bars like the knee.

Angles in degrees, 0 = saved straight pose, signs as in limits_deg of kinematics.json. A matrix moves saved world coordinates to posed world coordinates.
The right side is the mirror image: T["R_x"] = S @ T["x"] @ S."""
import math

import numpy as np

S = np.diag([-1.0, 1, 1, 1])
SIGN = {"hip_pitch": -1.0, "ankle_pitch": -1.0}              # limits_deg counts these against the right-hand turn about 'axis'; every other joint +1
COUPLED = {"knee": {"knee_upper": 0.5, "knee_lower": 0.5}}   # joint of limits_deg -> joints of the file
MIDDLE = ("waist_yaw",)                                      # joints that exist once
CARRIED = {"flange": "thigh", "servo_knee": "thigh", "servo_ankle_upper": "shin", "servo_ankle_lower": "shin"}
RODS = {  # rod: (servo shaft, pin on the horn, pin on the far body, far body, has ball ends)
    "knee_link": ("knee_servo_shaft", "on_horn", "on_block", "knee_block", False),
    "pitch_link": ("pitch_servo_shaft", "on_horn", "on_flange", "thigh", False),
    "roll_link": ("roll_servo_shaft", "on_horn", "on_yoke", "yoke", False),
    "ankle_rod_upper": ("ankle_servo_upper_shaft", "ball_on_horn", "ball_on_foot", "foot", True),
    "ankle_rod_lower": ("ankle_servo_lower_shaft", "ball_on_horn", "ball_on_foot", "foot", True),
}


class NoSolution(Exception):
    """A closed loop (four-bar or rod) cannot be closed at this pose."""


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


def middle_bodies(kin):
    """Bodies that exist once and have no R_ copy."""
    return {"pelvis"} | {j["child"] for n, j in ((kin or {}).get("joints") or {}).items() if n in MIDDLE}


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
        if abs(s.solve(s.end)[0]) > 1e-6:
            raise ValueError("a rod of kinematics.json does not close in the straight pose")

    def solve(s, q):
        """Angle and leverage: 1 = rod pulls square to the crank, 0 = dead point (rod and crank in line, two solutions meet)."""
        e = q - s.off
        a, b, c = 2 * e @ s.u, 2 * e @ s.w, e @ e + s.r ** 2 - s.L ** 2      # a cos h + b sin h = c
        k = c / math.hypot(a, b)
        if abs(k) > 1:
            raise NoSolution(f"rod of {s.L:.2f} mm cannot reach (ratio {k:.4f})")
        h = wrap(math.degrees(math.atan2(b, a) + s.side * math.acos(k)))
        t = -s.u * math.sin(math.radians(h)) + s.w * math.cos(math.radians(h))
        return h, abs(float(t / s.r @ (q - ap(rot(s.c, s.d, h), s.pin)))) / s.L


class Mechanism:
    """Needs joints (parent, child, point, axis), bodies and limits_deg; rods and sliders are optional. With 'sides' in the file every joint but waist_yaw
    exists as L.x and R.x; without it names have no prefix and there is no right side. A body no joint reaches stays still."""
    def __init__(s, kin):
        s.kin, J = kin, kin.get("joints", {})
        s.sides = ("L", "R") if "sides" in kin else ("",)
        s.ax = {n: (np.array(j["point"], float), np.array(j["axis"], float) / np.linalg.norm(j["axis"])) for n, j in J.items()}
        s.middle = middle_bodies(kin)
        s._ends = {}
        s.joints = {}
        lim = {n: tuple(v["range"]) for n, v in kin.get("limits_deg", {}).items() if isinstance(v, dict)}
        for side in s.sides:
            s.joints.update({f"{side}.{n}" if side else n: r for n, r in lim.items() if n not in MIDDLE})
        s.joints.update({n: r for n, r in lim.items() if n in MIDDLE})
        for n in lim:
            if not set(COUPLED.get(n, {n: 1})) <= set(J):
                raise ValueError(f"limits_deg names {n}, but kinematics.json has no such joint")

        shafts = {q[0] for q in RODS.values()}
        todo, s.tree = [n for n in J if n not in shafts], []                 # joints, parents before children
        child, done = {J[n]["child"] for n in todo}, set()
        while todo:
            ready = [n for n in todo if J[n]["parent"] in done or J[n]["parent"] not in child]
            if not ready:
                raise ValueError(f"joints in a ring: {todo}")
            s.tree += ready
            done |= {J[n]["child"] for n in ready}
            todo = [n for n in todo if n not in ready]
        s.cranks = {}
        for n, r in kin.get("rods", {}).items():
            if n not in RODS:
                raise ValueError(f"unknown rod {n}")
            shaft, near, far, _, _ = RODS[n]
            s.cranks[n] = Crank(*s.ax[shaft], r[near], r[far])
        if any(RODS[n][4] for n in s.cranks):
            s.stud_foot = np.array(kin["frames"]["foot"])[:3, 0]             # the studs of the foot are parallel to X of the foot frame

    # ---------------------------------------------------------------- one side
    def _side(s, q):
        """q by joint name without side -> ({body: 4x4} of the left side and the middle, {servo shaft: angle, leverage})."""
        J, turn = s.kin.get("joints", {}), {}
        for n, v in q.items():
            for m, k in COUPLED.get(n, {n: 1.0}).items():
                turn[m] = SIGN.get(n, 1.0) * k * v
        T, info = {}, {}
        for n in s.tree:
            T[J[n]["child"]] = T.setdefault(J[n]["parent"], np.eye(4)) @ rot(*s.ax[n], turn.get(n, 0.0))
        for b, by in CARRIED.items():
            if by in T:
                T[b] = T[by]
        for n, c in s.cranks.items():
            shaft, _, _, far, ball = RODS[n]
            P = T[J[shaft]["parent"]]
            B = np.linalg.inv(P) @ T[far]                                    # far body seen from the servo
            try:
                h, lever = c.solve(ap(B, c.end))
            except NoSolution as e:
                raise NoSolution(f"{n}: {e}") from None
            G = rot(c.c, c.d, h)
            T[J[shaft]["child"]], T[s.kin["rods"][n]["body"]] = P @ G, P @ (s._rod(c, G, B) if ball else s._link(c, G, B))
            info[shaft] = dict(angle=h, leverage=lever)
        for n, r in s.kin.get("sliders", {}).items():
            if r["kind"] != "slider_crank":
                raise ValueError(f"unknown kind of slider {r['kind']}")
            H = T["thigh"]
            for b, M in s._slider(n, r, np.linalg.inv(H) @ T["knee_block"]).items():
                T[b] = H @ M
        for b in s.kin.get("bodies", {}):
            T.setdefault(b, np.eye(4))
        return T, info

    @staticmethod
    def _link(c, horn, end):
        """Planar link: turns about the direction of the crank axis only."""
        p = ap(horn, c.pin)
        a, b = c.end - c.pin, ap(end, c.end) - p
        M = rot(np.zeros(3), c.d, math.degrees(math.atan2(np.cross(a, b) @ c.d, a @ b)))
        M[:3, 3] = p - M[:3, :3] @ c.pin
        return M

    def _rod(s, c, horn, end):
        """Rod carried from ball to ball. Its free spin about its own axis is set so that both cups face their studs equally well (assumption)."""
        p, q = ap(horn, c.pin), ap(end, c.end)
        u0, u1 = (c.end - c.pin) / c.L, (q - p) / np.linalg.norm(q - p)
        x = np.cross(u0, u1)
        n = np.linalg.norm(x)
        M = rot(np.zeros(3), x, math.degrees(math.atan2(n, u0 @ u1))) if n > 1e-12 else np.eye(4)
        psi = []
        for d, T in ((c.d, horn), (s.stud_foot, end)):
            cup, stud = M[:3, :3] @ d, T[:3, :3] @ d
            a, b = (v - u1 * (v @ u1) for v in (cup, stud))
            psi.append(math.degrees(math.atan2(np.cross(a, b) @ u1, a @ b)))
        M = rot(np.zeros(3), u1, sum(psi) / 2) @ M
        M[:3, 3] = p - M[:3, :3] @ c.pin
        return M

    def _slider(s, name, q, block):
        """A wire of fixed length joins a pin on the knee block to a pin on the cover, the cover moves along 'direction'. Relative to the thigh."""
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

    # ---------------------------------------------------------------- both sides
    def solve(s, q):
        """-> (matrices, {side: {servo shaft: {angle, leverage}}}); side is "L", "R" or "" for a one-sided module. The right servo angle is given as its left twin."""
        bad = set(q) - set(s.joints)
        if bad:
            raise ValueError(f"unknown joints {sorted(bad)}")
        if not all(math.isfinite(v) for v in q.values()):
            raise ValueError("an angle is not a number")
        T, info = {}, {}
        for side in s.sides:
            names = {n[2:]: v for n, v in q.items() if n[:2] == side + "."} if side else dict(q)
            names.update({n: q[n] for n in MIDDLE if n in q})
            D, info[side] = s._side(names)
            if side == "R":
                D = {"R_" + b: S @ M @ S for b, M in D.items() if b not in s.middle}
            T.update(D)
        return T, info

    def pose(s, q):
        """{body: 4x4}. Missing joints are 0. Does not apply the limits. Raises NoSolution, or ValueError for an unknown joint or NaN."""
        return s.solve(q)[0]

    def clamp(s, q):
        """-> (q inside the limits and solvable, {joint: reason in Vietnamese}). The same keys come back."""
        out, why = {}, {}
        for n, v in q.items():
            if n not in s.joints:
                raise ValueError(f"unknown joint {n}")
            lo, hi = s.joints[n]
            out[n] = min(max(v, lo), hi) if not math.isnan(v) else 0.0
            if out[n] != v:
                why[n] = f"giới hạn phần mềm {lo:g}° đến {hi:g}°" if not math.isnan(v) else "góc không phải là số"
            end = s._end(n, hi if out[n] > 0 else lo)
            if end and abs(out[n]) > abs(end[0]):
                out[n], why[n] = end[0], s._loop_text(end)
        try:
            s.pose(out)
            return out, why
        except NoSolution:
            pass
        good = {}
        for n, v in out.items():                             # one joint after the other, away from the straight pose
            stop = s._stop({**good, n: 0.0}, n, v)
            good[n] = v if stop is None else stop[0]
            if stop:
                why[n] = s._loop_text(stop)
        return good, why

    @staticmethod
    def _loop_text(stop):
        return f"cơ cấu không khép được quá {stop[0]:.2f}°: {stop[1]}"

    def _end(s, n, limit):
        """_stop of joint n alone on the way to its limit, remembered. Finds a gap in the range that testing only the target would jump over."""
        n = "L." + n[2:] if n.startswith("R.") else n        # the right side is the same mechanism
        if (n, limit) not in s._ends:
            s._ends[n, limit] = s._stop({}, n, limit)
        return s._ends[n, limit]

    def _stop(s, q, n, v):
        """None if joint n can go from 0 to v, else (last valid angle, reason)."""
        a, steps = 0.0, max(1, math.ceil(abs(v)))
        for i in range(1, steps + 1):
            b = v * i / steps
            try:
                s.pose({**q, n: b})
                a = b
            except NoSolution as e:
                text = str(e)
                while abs(b - a) > 1e-3:
                    m = (a + b) / 2
                    try:
                        s.pose({**q, n: m})
                        a = m
                    except NoSolution as f:
                        b, text = m, str(f)
                return a, text
        return None

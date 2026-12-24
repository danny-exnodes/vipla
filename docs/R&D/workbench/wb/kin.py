"""Joint angles -> 4x4 matrix of every body. Linkages ported from leg-snap/motion/sim.py; the hip links are planar four-bars like the knee.

Angles in degrees, 0 = saved straight pose, signs as in limits_deg of kinematics.json. A matrix moves saved world coordinates to posed world coordinates.
The right side is the mirror image: T["R_x"] = S @ T["x"] @ S."""
import math

import numpy as np

S = np.diag([-1.0, 1, 1, 1])
# SIGN, COUPLED and CARRIED are the old leg files, known by their key "rods", which do not tell. No name means anything in another file; there "drives", "sign" and "carried" say it (README.md).
# What was taken from here for want of a word in the file is told by backward(), coupled() and along(), and the report names it.
SIGN = {"hip_pitch": -1.0, "ankle_pitch": -1.0}              # counted against the right-hand turn about 'axis'; every other joint +1
COUPLED = {"knee": {"knee_upper": 0.5, "knee_lower": 0.5}}   # joint of limits_deg -> joints of the file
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


def placed(kin):
    """Bodies that a joint, a rod or a slider moves"""
    K = kin or {}
    return {j["child"] for j in (K.get("joints") or {}).values()} | {r.get("body") for r in (K.get("rods") or {}).values()} | {b for n, r in (K.get("sliders") or {}).items() for b in (n, r.get("wire_body"))}


def along(kin):
    """{body: the body it is fixed to} only because of CARRIED"""
    if not (kin or {}).get("rods"):
        return {}
    J, on = (kin.get("joints") or {}).values(), kin.get("carried") or {}
    known = {j[k] for j in J for k in ("parent", "child")}
    return {b: by for b, by in CARRIED.items() if b not in placed(kin) and b not in on and by in known and (b in known or b in (kin.get("bodies") or {}))}


def carried(kin):
    """{body: the body it is fixed to}"""
    return {**along(kin), **((kin or {}).get("carried") or {})}


def still(kin):
    """Bodies nothing moves, by name. One such body is the root of the module; if there are more, a joint or a line of 'carried' may be missing."""
    K = kin or {}
    return sorted(({b for b, v in (K.get("bodies") or {}).items() if v.get("parts")} | {j["parent"] for j in (K.get("joints") or {}).values()} | set(carried(kin).values())) - placed(kin) - set(carried(kin)))


def _untold(kin, table, *keys):
    """Names of that table which limits_deg of a leg file has without any of these keys"""
    return [n for n in table if (kin or {}).get("rods") and isinstance(v := (kin.get("limits_deg") or {}).get(n), dict) and not any(k in v for k in keys)]


def backward(kin):
    """Joints of limits_deg that turn against their axis only because of SIGN"""
    return _untold(kin, SIGN, "sign", "drives")


def coupled(kin):
    """Joints of limits_deg that turn several joints of the file only because of COUPLED. A joint of that name goes before it."""
    return [n for n in _untold(kin, COUPLED, "drives") if n not in (kin.get("joints") or {})]


def drives(kin, n):
    """Joint n of limits_deg -> {joint of the file: turn per degree}"""
    v = kin["limits_deg"][n]
    sign = v.get("sign", SIGN[n] if n in backward(kin) else 1.0)
    return v.get("drives") or {m: sign * k for m, k in (COUPLED[n] if n in coupled(kin) else {n: 1.0}).items()}


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _vector(v):
    return isinstance(v, (list, tuple)) and len(v) == 3 and all(map(_number, v))


def _numbers(v):
    return isinstance(v, (list, tuple)) and len(v) > 0 and all(map(_number, v))


def _names(v):
    return isinstance(v, (list, tuple)) and all(isinstance(n, str) for n in v)


def _pair(v):
    return _numbers(v) and len(v) == 2


def _form(kin):
    """Keys whose content has another form than the one that is read. Only null is the same as no key: an empty list where names belong is a file that somebody wrote wrongly."""
    if not isinstance(kin, dict):
        return ["the file must hold one object {...}"]
    object_ = lambda k: isinstance(kin.get(k), (dict, type(None)))
    out = [f"{k} must be {{name: {{...}}}}" for k in ("joints", "bodies", "rods", "sliders") if not (object_(k) and all(isinstance(x, dict) for x in (kin.get(k) or {}).values()))]
    out += [f"{k} must be {{name: ...}}" for k in ("limits_deg", "carried", "frames", "own_side_smallest_roll", "both_knees_alike") if not object_(k)]
    out += [f"{k} must be a list of {{...}}" for k in ("least_angle", "avoid") if k in kin and not (isinstance(kin[k], list) and all(isinstance(x, dict) for x in kin[k]))]
    if out:
        return out
    if "sides" in kin and not kin["sides"] and kin["sides"] != {}:
        out.append("sides is there but empty: a module without left and right leaves the key out")
    elif isinstance(kin.get("sides"), dict) and not _names(kin["sides"].get("middle", [])):
        out.append("sides: middle must be a list of part names")
    parts = [n for b, v in (kin.get("bodies") or {}).items() for n in (v.get("parts", []) if _names(v.get("parts", [])) else out.append(f"body {b}: parts must be a list of part names") or [])]
    out += [f"part {n} is listed under more than one body" for n in dict.fromkeys(parts) if parts.count(n) > 1]
    out += [f"carried: {b} must name one body" for b, by in (kin.get("carried") or {}).items() if not isinstance(by, str)]
    return out + [f"frame {n} must be a 4x4 matrix" for n, F in (kin.get("frames") or {}).items() if isinstance(F, list) and not (len(F) in (3, 4) and all(_numbers(r) and len(r) == 4 for r in F))]


def _rows(t):
    """Is t a table of the hip roll: {"hip_pitch": [...], "smallest_roll": {knee: [one number for each hip pitch]}}?"""
    try:
        return _numbers(t["hip_pitch"]) and bool(t["smallest_roll"]) and all(_number(float(k)) and _numbers(r) and len(r) == len(t["hip_pitch"]) for k, r in t["smallest_roll"].items())
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def _tables(kin):
    """The rules of the module: least_angle, avoid and the tables of the hip roll"""
    out, lim = [], kin.get("limits_deg") or {}
    for i, t in enumerate(kin.get("least_angle", []), 1):
        if not (isinstance(t.get("joint"), str) and isinstance(t.get("against"), str) and _numbers(t.get("at")) and _numbers(t.get("least")) and len(t["at"]) == len(t["least"])):
            out.append(f"least_angle, table {i} must have joint, against, and as many numbers in least as in at")
    for i, a in enumerate(kin.get("avoid", []), 1):
        if not (isinstance(a.get("pose"), dict) and a["pose"] and all(map(_pair, a["pose"].values()))):
            out.append(f"avoid, box {i} must have pose: {{joint: [from, to]}}")
    if "hip_roll" not in lim:                                # without it no table is read
        return out
    own, both = kin.get("own_side_smallest_roll"), kin.get("both_knees_alike")
    if own and not (isinstance(own, dict) and _rows(own.get("any_ankle")) and (not own.get("ankles_at_0") or _rows(own["ankles_at_0"]))):
        out.append("own_side_smallest_roll must have any_ankle with hip_pitch and smallest_roll, one number for each hip pitch")
    if both and not _rows(both):
        out.append("both_knees_alike must have hip_pitch and smallest_roll, one number for each hip pitch")
    knee = lim["knee"].get("range") if isinstance(lim.get("knee"), dict) else None
    if (own or both) and _pair(knee) and -knee[0] > knee[1]:
        out.append(f"the tables of the hip roll count a bent knee from 0 upward, but limits_deg lets the knee bend from {knee[0]:g} to {knee[1]:g}")
    return out


def _linkages(kin):
    """Rods and sliders: every pin and body that solve() reads. Which joints and bodies they need is told by faults()."""
    out = []
    for n, r in (kin.get("rods") or {}).items():
        if n in RODS:
            out += [f"rod {n}: {k} must be three numbers" for k in RODS[n][1:3] if not _vector(r.get(k))]
        if not isinstance(r.get("body"), str):
            out.append(f"rod {n}: body must name the body of the rod")
    for n, r in (kin.get("sliders") or {}).items():
        out += [f"slider {n}: {k} must be three numbers" for k in ("direction", "pin_on_block", "pin_on_slider") if not _vector(r.get(k))]
        if _vector(r.get("direction")) and math.hypot(*r["direction"]) < 1e-9:
            out.append(f"slider {n}: direction {list(r['direction'])} has no direction")
        if not isinstance(r.get("wire_body"), str):
            out.append(f"slider {n}: wire_body must name the body of the wire")
        if "knee_upper" not in (kin.get("joints") or {}):
            out.append(f"slider {n} needs the joint knee_upper")
    foot = (kin.get("frames") or {}).get("foot")
    if any(n in RODS and RODS[n][4] for n in kin.get("rods") or {}) and not isinstance(foot, list):
        out.append("a rod with ball ends needs the matrix foot under frames")
    return out


def _catch(n, c):
    """The key 'catch' of joint n"""
    if isinstance(c, dict) and _names(c.get("parts")) and len(c["parts"]) == 2 and _number(c.get("until_deg")) and all(c.get(k) is None or _number(c[k]) and c[k] >= 0 for k in ("bend_mm", "strain_percent")):
        return []
    return [f"joint {n}: catch must have parts with two names and the number until_deg; bend_mm and strain_percent are numbers from 0 upward"]


def faults(kin):
    """What in the file contradicts itself or cannot be meant: to guess here would test a mechanism that nobody built. Every key that is read anywhere is looked at here, so that a missing one is told in a sentence."""
    if out := _form(kin):
        return out
    J, rods, sliders, out = kin.get("joints") or {}, kin.get("rods") or {}, kin.get("sliders") or {}, [*_tables(kin), *_linkages(kin)]
    for n, j in J.items():
        if missing := [k for k in ("parent", "child", "point", "axis") if k not in j]:
            out.append(f"joint {n} has no {', '.join(missing)}")
            continue
        out += [f"joint {n}: {k} must be the name of a {what}" for k, what in (("parent", "body"), ("child", "body"), ("servo", "part")) if not isinstance(j.get(k), str) and (k != "servo" or j.get(k) is not None)]
        if not isinstance(j.get("once", False), bool):
            out.append(f"joint {n}: once must be true or false")
        out += _catch(n, j["catch"]) if j.get("catch") is not None else []
        if not _vector(j["point"]) or not _vector(j["axis"]):
            out.append(f"joint {n}: point and axis must be three numbers each")
        elif math.hypot(*j["axis"]) < 1e-9:
            out.append(f"joint {n}: the axis {list(j['axis'])} has no direction")
        if not _number(j.get("ratio", 1)) or not j.get("ratio", 1):
            out.append(f"joint {n}: ratio {j['ratio']!r} is not a number other than 0")
    if not all(isinstance(d.get(k), str) for D, ks in ((J, ("parent", "child")), (rods, ("body",)), (sliders, ("wire_body",))) for d in D.values() for k in ks):       # what follows asks who hangs on whom
        return out
    turned = set()
    for n in rods:
        if n not in RODS:
            out.append(f"unknown rod {n}, there are {', '.join(RODS)}")
        elif RODS[n][0] not in J:
            out.append(f"rod {n} needs the joint {RODS[n][0]}")
        else:
            turned.add(RODS[n][0])
    out += [f"unknown kind of slider {r.get('kind')!r} at {n}" for n, r in sliders.items() if r.get("kind") != "slider_crank"]
    for n, v in (kin.get("limits_deg") or {}).items():
        if isinstance(v, str):                               # a remark of the author
            continue
        if not isinstance(v, dict) or not isinstance(v.get("range"), (list, tuple)) or len(v["range"]) != 2 or not all(map(_number, v["range"])):
            out.append(f"limits_deg of {n} must be {{\"range\": [smallest angle, largest angle]}}")
            continue
        if v["range"][0] > v["range"][1]:
            out.append(f"limits_deg of {n}: the range {list(v['range'])} runs from high to low, the smaller angle comes first")
        if "drives" in v and "sign" in v:
            out.append(f"limits_deg of {n} has both sign and drives: write the direction into the numbers of drives and leave sign out")
        elif "drives" in v and (not isinstance(v["drives"], dict) or not v["drives"] or not all(_number(k) and k for k in v["drives"].values())):
            out.append(f"limits_deg of {n}: drives must be {{joint: degrees per degree}} with numbers other than 0")
        elif v.get("sign", 1) not in (1, -1):
            out.append(f"limits_deg of {n}: sign must be 1 or -1")
        else:
            out += [f"limits_deg names {m}, but kinematics.json has no such joint" for m in drives(kin, n) if m not in J]
            out += [f"limits_deg of {n} turns {m}, which is turned by its rod" for m in drives(kin, n) if m in turned]
    on, listed = kin.get("carried") or {}, bool(kin.get("bodies"))                                  # a file that lists no bodies may name one here for the first time
    known = {"pelvis", *(() if listed else on), *(kin.get("bodies") or {}), *(j[k] for j in J.values() for k in ("parent", "child") if k in j), *(r.get("body") for r in rods.values()), *sliders, *(r.get("wire_body") for r in sliders.values())}
    out += [f"rod {n} needs the body {RODS[n][3]}" for n in rods if n in RODS and RODS[n][3] not in known]
    out += [f"slider {n} needs the body {b}" for n in sliders for b in ("thigh", "knee_block") if b not in known]
    out += [f"carried names the body {b}, which is nowhere else in kinematics.json" for b in dict.fromkeys([*on, *on.values()]) if b not in known]
    return out


def single(kin):
    """-> (joints, bodies) that exist once and have no right copy. Bodies: the pelvis, the root of the module (no joint moves it), and whatever such a joint moves or such a body carries.
    A joint on such a body exists once if its point lies at x = 0; "once": true or false in the joint goes before that."""
    J, on = (kin or {}).get("joints") or {}, carried(kin)
    joints, bodies, size = set(), ({"pelvis"} | {j["parent"] for j in J.values()}) - {j["child"] for j in J.values()} - set(on), 0
    while size < len(joints) + len(bodies):
        size = len(joints) + len(bodies)
        joints |= {n for n, j in J.items() if j["parent"] in bodies and j.get("once", abs(j["point"][0]) < 1e-6)}
        bodies |= {J[n]["child"] for n in joints} | {b for b, by in on.items() if by in bodies}
    return joints, bodies


class Crank:
    """Rod of fixed length from a pin on a crank (turns about c, axis d) to a moving point. solve(point) -> crank angle in deg, 0 in the straight pose."""
    def __init__(s, c, d, pin, end):
        s.c, s.d, s.pin, s.end = (np.asarray(v, float) for v in (c, d, pin, end))
        s.d = s.d / np.linalg.norm(s.d)
        r = s.pin - s.c
        s.off = s.c + s.d * (r @ s.d)                        # centre of the circle of the pin
        s.u = s.pin - s.off
        s.w, s.L, s.r = np.cross(s.d, s.u), float(np.linalg.norm(s.pin - s.end)), float(np.linalg.norm(s.u))
        if min(s.L, s.r) < 1e-9:
            raise ValueError("a rod of kinematics.json has no length, or its pin lies on the axis of its servo")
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
    """Needs joints (parent, child, point, axis), bodies and limits_deg; rods and sliders are optional. With 'sides' in the file every joint
    exists as L.x and R.x, but for those of single(); without it names have no prefix and there is no right side. A body no joint reaches stays still.
    joints: {angle: range}. names: {angle: (its name in limits_deg, its side "L", "R" or "")}, hinges: the same for the joints of the file. Only these tell the side, a name may have a dot of its own."""
    def __init__(s, kin):
        if wrong := faults(kin):
            raise ValueError("kinematics.json: " + "; ".join(wrong))
        s.kin, J = kin, kin.get("joints") or {}
        s.sides = ("L", "R") if "sides" in kin else ("",)
        s.ax = {n: (np.array(j["point"], float), np.array(j["axis"], float) / np.linalg.norm(j["axis"])) for n, j in J.items()}
        s.once, s.middle = single(kin)
        if wrong := [n for n, j in J.items() if j.get("once") and n not in s.once]:
            raise ValueError(f"joints {wrong} are to exist once, but the body they sit on exists left and right")
        s._ends = {}
        lim = {n: tuple(v["range"]) for n, v in (kin.get("limits_deg") or {}).items() if isinstance(v, dict)}
        if wrong := sorted({n for n in (*J, *lim) if "sides" in kin and n[:2] in ("L.", "R.")}):
            raise ValueError(f"joints {wrong}: with 'sides' in the file a joint is written once, and the workbench makes L. and R. of it")
        if wrong := sorted(b for b in (*(kin.get("bodies") or {}), *(j["child"] for j in J.values())) if "sides" in kin and b[:2] == "R_" and b[2:] in placed(kin) | set(carried(kin)) and b[2:] not in s.middle):
            raise ValueError(f"bodies {wrong}: with 'sides' in the file these are the right copies of bodies that are there already")
        s.drives = {n: drives(kin, n) for n in lim}
        s.single = {n for n in lim if set(s.drives[n]) <= s.once}                # angles that exist once: what they turn decides, not their name
        if wrong := [n for n in lim if n not in s.single and set(s.drives[n]) & s.once and "sides" in kin]:
            raise ValueError(f"limits_deg {wrong}: one angle cannot turn joints that exist once together with joints that exist left and right")
        s.names, s.hinges = s._sided(lim, s.single), s._sided(J, s.once)
        s.joints = {a: lim[n] for a, (n, _) in s.names.items()}

        rods, sliders = kin.get("rods") or {}, kin.get("sliders") or {}
        s.cranks = {n: Crank(*s.ax[RODS[n][0]], r[RODS[n][1]], r[RODS[n][2]]) for n, r in rods.items()}
        shafts = {RODS[n][0] for n in rods}                  # a servo shaft without its rod is a joint like any other: its horn goes along with the servo
        todo = [("joint", n, (J[n]["parent"],), (J[n]["child"],)) for n in J if n not in shafts] + [("fixed", None, (by,), (b,)) for b, by in carried(kin).items()]
        todo += [("rod", n, (J[RODS[n][0]]["parent"], RODS[n][3]), (J[RODS[n][0]]["child"], r["body"])) for n, r in rods.items()]
        todo += [("slider", n, ("thigh", "knee_block"), (n, r["wire_body"])) for n, r in sliders.items()]
        s.moves = []                                         # (kind, name, bodies it needs, bodies it places), in an order in which every body is placed before something hangs on it, linkages too
        child, done = [b for t in todo for b in t[3]], set()
        if twice := sorted({c for c in child if child.count(c) > 1}):
            raise ValueError(f"moved by more than one joint: {twice}")
        while todo:
            ready = [t for t in todo if all(b in done or b not in child for b in t[2])]
            if not ready:
                raise ValueError(f"joints in a ring: {[b for t in todo for b in t[3]]}")
            s.moves += ready
            done |= {b for t in ready for b in t[3]}
            todo = [t for t in todo if t not in ready]
        if any(RODS[n][4] for n in s.cranks):
            s.stud_foot = np.array(kin["frames"]["foot"])[:3, 0]             # the studs of the foot are parallel to X of the foot frame

    def _sided(s, names, once):
        """{name with side: (name, side)}, those that exist once at the end"""
        return {**{f"{side}.{n}" if side else n: (n, side) for side in s.sides for n in names if n not in once}, **{n: (n, "") for n in names if n in once}}

    def twin(s, j):
        """The angle on the other side, or j itself if it exists once"""
        n, side = s.names[j]
        return j if not side else f"{'R' if side == 'L' else 'L'}.{n}"

    # ---------------------------------------------------------------- one side
    def _side(s, q, right=False, more=None):
        """q by joint name without side -> ({body: 4x4} of the left side and the middle, {servo shaft: angle, leverage}).
        more: {joint of the file: degrees on top}. right: all of it as seen in the mirror. A joint that exists once does not turn the other way for the right side, so in the mirror its turn is the mirrored one."""
        turn = dict(more or {})
        for n, v in q.items():
            for m, k in s.drives[n].items():
                turn[m] = turn.get(m, 0.0) + k * v
        T, info = {}, {}
        for kind, n, needs, gives in s.moves:
            P, *far = [T.setdefault(b, np.eye(4)) for b in needs]
            if kind == "fixed":
                T[gives[0]] = P
            elif kind == "joint":
                M = rot(*s.ax[n], turn.get(n, 0.0))
                T[gives[0]] = P @ (S @ M @ S if right and n in s.once else M)
            elif kind == "rod":
                c, B = s.cranks[n], np.linalg.inv(P) @ far[0]                # far body seen from the servo
                try:
                    h, lever = c.solve(ap(B, c.end))
                except NoSolution as e:
                    raise NoSolution(f"{n}: {e}") from None
                G = rot(c.c, c.d, h)
                T[gives[0]], T[gives[1]] = P @ G, P @ (s._rod(c, G, B) if RODS[n][4] else s._link(c, G, B))
                info[RODS[n][0]] = dict(angle=h, leverage=lever)
            else:
                for b, M in s._slider(n, s.kin["sliders"][n], np.linalg.inv(P) @ far[0]).items():
                    T[b] = P @ M
        for b in s.kin.get("bodies") or {}:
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
    def solve(s, q, sides=None, more=None):
        """-> (matrices, {side: {servo shaft: {angle, leverage}}}); side is "L", "R" or "" for a one-sided module. The right servo angle is given as its left twin.
        sides: only these; bodies in the middle come with "L". more: {joint of the file, without side: degrees on top}, on every side that is asked for."""
        bad = set(q) - set(s.joints)
        if bad:
            raise ValueError(f"unknown joints {sorted(bad)}")
        if not all(math.isfinite(v) for v in q.values()):
            raise ValueError("an angle is not a number")
        T, info = {}, {}
        for side in sides or s.sides:
            D, info[side] = s._side({s.names[j][0]: v for j, v in q.items() if s.names[j][1] in (side, "")}, side == "R", more)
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
        n = s.twin(n) if s.names[n][1] == "R" else n         # the right side is the same mechanism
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

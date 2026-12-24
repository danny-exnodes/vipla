"""Static servo torque from weight only: upright robot, pelvis fixed, feet in the air, no friction, no acceleration. A computer estimate, not a measurement.

Virtual work: turning a joint lifts or lowers every part that moves with it, links and horns too. Weight rise per degree = torque.
Masses: resin 1.15, steel 7.85 and aluminium 2.7 g/cm3, bought servos by their data sheet. The material is the first one named in 'what' of the manifest, never the name of a part:
the old table (hip_load.py) took horn_cap and other resin parts for steel because of their names and so made the leg 10.3 g too heavy.
At one pose the torque is a sum over the bodies of (g x, g y, g z, g) of their weight times four numbers that depend on the mechanism only, see Levers. These numbers are remembered,
so a changed mass costs a matrix product and not a new calculation of every pose. That is the way for the legs, whose servos pull through linkages; the load of a servo that sits on its joint is
calculated for many poses at once and needs no memory, see _peak."""
import base64
import functools
import hashlib
import itertools
import json
import pathlib
import re
import zlib
from types import SimpleNamespace

import numpy as np

from . import kin as kinematics
from .kin import Mechanism, NoSolution
from .model import not_placed

RESIN, STEEL, ALUMINIUM = 1.15e-3, 7.85e-3, 2.7e-3           # g/mm3
SERVO_G = {"STS3032": 20.6, "SCS0009": 13.2}
RATED = {"STS3032": 1.5, "SCS0009": 0.75}                    # kg cm at 6 V
MATERIAL = re.compile(r"\b(?:(resin|POM|nylon|PLA|ABS|plastic)|(alumini?um|dural)|(steel|metal|brass|bearings?))\b", re.IGNORECASE)
FEETECH = re.compile(r"\s*(?:bought\b:?\s*)?(?:servo\s+)?Feetech\s+(\w+)", re.IGNORECASE)
LEG = dict(hip_pitch=6, hip_roll=3, knee=7, ankle_pitch=3, ankle_roll=3)        # joints of a leg with linkages and into how many angles their range is divided for the largest load
STARTS = 4                                                   # poses from which the largest load of a servo is searched; there is more than one peak
SHAFTS = {  # servo of a rod: (shaft in kinematics.json, part if the shaft names none by "servo", joints it holds)
    "hip_pitch": ("pitch_servo_shaft", "pitch_servo", ("hip_pitch",)), "hip_roll": ("roll_servo_shaft", "roll_servo", ("hip_roll",)), "knee": ("knee_servo_shaft", "knee_servo", ("knee",)),
    "ankle_upper": ("ankle_servo_upper_shaft", "ankle_servo_upper", ("ankle_pitch", "ankle_roll")), "ankle_lower": ("ankle_servo_lower_shaft", "ankle_servo_lower", ("ankle_pitch", "ankle_roll"))}
KEPT = 12                                                    # of these are followed to the end
TRIES = 96                                                   # starts of the search for a servo on its joint, for each of the two directions
FINE = 25                                                    # places tried along an angle that turns several joints
CHUNK = 40                                                   # poses in one job; each chunk gives its best pose as a start
KEEP = 3000                                                  # poses remembered round one start at most
FEW = 6                                                      # so few new searches are quicker here than in the workers
MIRROR = np.array([-1.0, 1, 1])
H = 0.05                                                     # deg, half step of the differences


def servo_type(what):
    """'STS3032', 'SCS0009' or '' for a part that is no servo."""
    m = FEETECH.match(what)
    if m and m[1].upper() not in SERVO_G:
        raise ValueError(f"no mass known for servo {m[1]}")
    return m[1].upper() if m else ""


def density(what):
    """g/mm3 by the first material named before the first semicolon, or None if none is named there."""
    m = MATERIAL.search(what.split(";")[0])
    return None if not m else RESIN if m[1] else ALUMINIUM if m[2] else STEEL


def material(what):
    """'printed', 'bought' or 'unknown', the one rule for all tools: 'tough resin; or brass' is printed, 'steel pin', 'ball bearing 684ZZ' and 'Feetech STS3032' are not."""
    if re.match(r"\s*(bought|Feetech)\b", what, re.IGNORECASE):
        return "bought"
    d = density(what)
    return "unknown" if d is None else "printed" if d == RESIN else "bought"


def mass(part, volume):
    """g"""
    t = servo_type(part.what)
    if t:
        return SERVO_G[t]
    return volume * (density(part.what) or RESIN)


def unweighed(model):
    """-> (parts of the stand, parts without a usable solid): their weight is in no load. What parts_not_placed leaves off is told by the build order."""
    off = not_placed(model.order)
    on = [p for n, p in model.parts.items() if n not in off]
    return [p.name for p in on if p.module == "stand"], [p.name for p in on if p.module != "stand" and not p.testable]


def guessed(model):
    """Parts whose text names no material: they count as resin."""
    return [n for n, p in model.parts.items() if p.testable and p.module != "stand" and not servo_type(p.what) and density(p.what) is None]


def bodies(model):
    """{body: (g, centre of mass)} of both sides. Closing plug and stand are left out. A right body that is the mirror image of the left one gets exactly its numbers, so both sides show the same load."""
    off = not_placed(model.order)
    out = {}
    for n, solid in model.solids.items():
        p = model.parts[n.removeprefix("R_") if n not in model.parts else n]
        if p.name in off or p.module == "stand":
            continue
        g, c = mass(p, solid.volume()), _centre(solid)
        a, b = out.get(model.body_of(n), (0.0, np.zeros(3)))
        out[model.body_of(n)] = (a + g, (a * b + g * c) / (a + g))
    for b, (g, c) in out.items():
        if "R_" + b in out and abs(out["R_" + b][0] - g) < 1e-4 and np.abs(out["R_" + b][1] - c * MIRROR).max() < 1e-4:
            out["R_" + b] = (g, c * MIRROR)
    return out


def _centre(solid):
    m = solid.to_mesh()
    t = np.asarray(m.vert_properties)[:, :3].astype(float)[np.asarray(m.tri_verts)]
    o = t[0, 0]                                              # near the part: small numbers
    t = t - o
    v = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))
    return (t.sum(1) * v[:, None]).sum(0) / (4 * v.sum()) + o


def _turned_by(mech):
    """{joint of the file: angles of limits_deg that turn it}, without sides"""
    return {m: [a for a, d in mech.drives.items() if m in d] for m in mech.kin.get("joints") or {}}


def shared(mech, n, *more):
    """What a servo has to hold that is named by joint n of the file, and by these others that the same angle turns: {joint: its turn per degree of n}. Those joints alone if every other one that turns
    with them has a servo of its own. If one angle turns them together with joints that have none, it carries those too, through the coupling. None: the file does not tell who holds what."""
    of, own = _turned_by(mech), set(direct(mech.kin))
    d, mine = mech.drives[of[n][0]], (n, *more)
    others, k = {m for a in of[n] for m in mech.drives[a]} - set(mine), abs(d[n])
    if others <= own:
        return {m: d[m] / k for m in mine}
    if others & own or any(of[m] != of[n] for m in others) or len(of[n]) > 1:
        return None
    return {m: v / k for m, v in d.items()}


def _pulls(mech, hinges, ratio):
    """-> ([turn], servo degrees per degree) of one servo that is named by these joints (with sides), [] if the file does not tell what it holds, and whether the file contradicts itself.
    turn {joint with side: degrees}: the load is the sum over these joints, all at one pose. That sum is known if one angle turns them all and their ratios fit it. If not, one servo cannot turn them:
    then every way in which their loads can add up is one turn, and the worst of them counts."""
    (names, sides), of = zip(*(mech.hinges[h] for h in hinges)), _turned_by(mech)
    sided = lambda turn, side: {f"{side}.{m}" if side else m: k for m, k in turn.items()}
    speed = [abs(ratio[n] * mech.drives[of[n][0]][n]) for n in names]
    if len(hinges) == 1 or len(set(sides)) == 1 and all(of[n] == of[names[0]] for n in names) and len(of[names[0]]) == 1 and max(speed) - min(speed) < 1e-6 * max(speed):
        return [sided(t, sides[0])] if (t := shared(mech, *names)) else [], abs(ratio[names[0]]), False
    each = [(shared(mech, n), side, abs(ratio[n])) for n, side in zip(names, sides)]
    if not all(t for t, _, _ in each):
        return [], 1, True
    out = []
    for signs in itertools.product(*[(1,)] + [(1, -1)] * (len(each) - 1)):
        turn = {}
        for x, (t, side, r) in zip(signs, each):
            for h, k in sided(t, side).items():
                turn[h] = turn.get(h, 0.0) + x * k / r
        out.append(turn)
    return out, 1, True


def assign(model, mech):
    """Which servo holds what, all of it at once:
    rows   {servo: {angles of limits_deg it holds, shafts of its linkage, turns, ratio, rated, part, twin}} of the servo parts that can be calculated, one row for one part on one side: L.hip_pitch, L.hip_roll,
           L.knee, L.ankle_upper, L.ankle_lower, the same with R., and any other by the name of its joint, or of all its joints with + between them. shafts is empty for a servo on its joint: turns = _pulls(),
           and 'ratio' servo degrees per joint degree. twin: the row of the right copy
    notes  what is not calculated, or was taken from a name and not from the file; told: the servo parts these speak of
    wrong  what the file cannot mean"""
    parts, J, out, notes, wrong, told = model.parts, mech.kin.get("joints") or {}, {}, [], [], set()
    of, rods, by_name = _turned_by(mech), {kinematics.RODS[n][0]: n for n in mech.cranks}, []

    def kind(part, who):
        """Type of a servo, or "" and a note"""
        if part not in parts:
            notes.append(f"{who} names the servo {part}, which is not in manifest.json, so its load is not calculated")
        elif k := servo_type(parts[part].what):
            return k
        elif part not in told:
            told.add(part)
            notes.append(f"the text of {part} names no servo that is known, so its load is not calculated")
        return ""

    users, legs = {}, []                                     # users: {servo part: what it turns}
    for servo, (shaft, part, joints) in SHAFTS.items():
        if shaft not in rods:
            continue
        if not J[shaft].get("servo") and part in parts:
            by_name.append(part)
        part = J[shaft].get("servo") or part
        users.setdefault(part, []).append(f"rod {rods[shaft]}")
        t, missing = kind(part, f"rod {rods[shaft]}" + ("" if J[shaft].get("servo") else " (by the names of the old legs)")), [j for j in joints if j not in mech.drives]
        if t and missing:
            told.add(part)
            notes.append(f"limits_deg has no {', '.join(missing)}, so the load of {part} is not calculated")
        elif t:
            legs.append((servo, joints, dict(shafts=[shaft, *(q[0] for q in SHAFTS.values() if q[2] == joints and q[0] != shaft)],             # the two ankle servos share two joints: own shaft first
                                                   turns=[None], ratio=abs(J[shaft].get("ratio", 1)), rated=RATED[t], part=part)))
    for pre in (s + "." if s else "" for s in mech.sides):
        out.update({pre + servo: dict(joints=[pre + j for j in joints], **row, twin="R." + servo if pre == "L." else None) for servo, joints, row in legs})
    named = {n: s for n, s in direct(mech.kin).items() if n not in rods}
    if rods and "waist_yaw" in J and "waist_yaw" not in named and "waist_servo" in parts:             # the same old files
        named["waist_yaw"] = "waist_servo", 1
        by_name.append("waist_servo")
    if by_name:
        notes.append(f"{', '.join(by_name)}: taken as the servos of the legs and the waist because of their names, as in every leg with rods; 'servo' in the joint says it otherwise")
    hold = {}                                                # {servo part, "R_" before a right copy: joints with their side}
    for n, (part, _) in named.items():
        if not kind(part, f"joint {n}"):
            continue
        if not of[n]:
            told.add(part)
            notes.append(f"joint {n} names the servo {part}, but no angle of limits_deg turns it, so its load is not calculated")
            continue
        users.setdefault(part, []).append(f"joint {n}")
        mine = [h for h, (m, _) in mech.hinges.items() if m == n]
        if parts[part].copies == 2 and mech.hinges[mine[0]][1] == "":
            notes.append(f"servo {part} is there twice, but joint {n} once: one of the two is taken to hold all of it")
        for h in mine:
            hold.setdefault("R_" + part if parts[part].copies == 2 and mech.hinges[h][1] == "R" else part, []).append(h)
    for s, hinges in hold.items():
        part = s if s in parts else s[2:]
        if any(u.startswith("rod ") for u in users[part]):
            continue
        turns, ratio, odd = _pulls(mech, hinges, {n: r for n, (_, r) in named.items()})
        sides = {mech.hinges[h][1] for h in hinges}
        both, name = {"L", "R"} <= sides, " + ".join(dict.fromkeys(mech.hinges[h][0] for h in hinges))
        name = f"{name} (L+R)" if both else "".join(x + "." for x in sides if x) + name
        if not turns:
            told.add(part)
            notes += [f"servo {part} on joint {name}: the same angle also turns a joint without a servo, and the file does not tell which servo holds that one, so its load is not calculated"] if "R" not in sides or both else []
            continue
        if odd and ("R" not in sides or both):
            notes.append(f"servo {part} is named by {name}, which one servo cannot turn as limits_deg and ratio have it; the loads of all of them were added up as if they pulled the same way")
        if name in out:                                      # the linkage has a servo of its own on this joint
            name += f" ({part})"
        angles = [a for a, (m, side) in mech.names.items() if any(m in of[mech.hinges[h][0]] and side == mech.hinges[h][1] for h in hinges)]
        out[name] = dict(joints=angles, shafts=[], turns=turns, ratio=ratio, rated=RATED[servo_type(parts[part].what)], part=part, twin="R" + name[1:] if sides == {"L"} else None)
    wrong += [f"servo {p} is named by {', '.join(u)}: one servo cannot turn both, its load cannot be told" for p, u in users.items() if len(u) > 1 and any(x.startswith("rod ") for x in u)]
    held = {mech.names[a][0] for s in out.values() for a in s["joints"]} | {a for n in named for a in of[n]} | {j for x, _, js in SHAFTS.values() if x in rods for j in js}
    if (free := [n for n in mech.drives if n not in held]) and any(servo_type(p.what) for p in parts.values()):       # in a module without servos nobody expects one
        notes.append(f"no servo is named for {', '.join(free)}; what holds them is not calculated")
    return SimpleNamespace(rows=out, notes=notes, wrong=wrong, told=told | {p for p, u in users.items() if len(u) > 1})


def servos(model, mech):
    """Rows of assign()"""
    return assign(model, mech).rows


def each(servo):
    """One row of servos() for every way in which its loads can add up; only one for a servo whose joints the file couples"""
    return [{**servo, "turn": t} for t in servo["turns"]]


class Levers:
    """What the weight of each body does to a servo at a pose: {body: four numbers}; times (g x, g y, g z, g) of the body, summed = kg cm. By virtual work: they are the rise of the body per radian.
    They depend on the mechanism only and hold for any masses."""
    def __init__(s, mech):
        s.mech, s._slopes = mech, {}

    def slope(s, j, q, side=None, turn=None):
        """-> (the numbers for the angle j, {shaft: servo degrees per degree of j}), as the difference H to both sides; at the end of a linkage only to one.
        turn {joint of the file: degrees}: for a turn of these joints in place of j, on this side."""
        side = s.mech.names[j][1] if side is None else side
        q = {n: v for n, v in q.items() if not side or s.mech.names[n][1] in (side, "")}        # the other leg does not matter
        k = side if turn else j, tuple((turn or {}).items()), tuple(sorted(q.items()))
        if k not in s._slopes:
            at = lambda d: s.mech.solve(q if turn else {**q, j: q.get(j, 0.0) + d}, [side] if side else None, {m: x * d for m, x in turn.items()} if turn else None)
            ends = []
            for d in (-H, H):
                try:
                    ends.append((d, *at(d)))
                except NoSolution:
                    ends.append((0.0, *at(0.0)))
            (a, A, ia), (b, B, ib) = ends
            if a == b:
                raise NoSolution(f"{j or ', '.join(turn)} cannot move at this pose")
            speed = {m: (x["angle"] - ia[side][m]["angle"]) / (b - a) for m, x in ib[side].items()} if side in ib else {}
            s._slopes[k] = {n: (M[2] - A[n][2]) / np.radians(b - a) * 1e-4 for n, M in B.items()}, speed      # g mm -> kg cm
        return s._slopes[k]

    def of(s, servo, q):
        """-> ({body: four numbers} for the torque, torque on the servo shaft per that torque) of one row of each()"""
        per = 1 / np.float64(servo["ratio"])
        if not servo["shafts"]:
            out, H_ = {}, s.mech.hinges
            for side in dict.fromkeys(H_[h][1] for h in servo["turn"]):
                for b, v in s.slope(None, q, side, {H_[h][0]: k for h, k in servo["turn"].items() if H_[h][1] == side})[0].items():
                    out[b] = out[b] + v if b in out else v
            return out, per
        own = [s.slope(j, q) for j in servo["joints"]]
        if len(own) == 1:
            (C, turn), = own
            return C, per / np.float64(turn[servo["shafts"][0]])
        J = np.array([[turn[m] for _, turn in own] for m in servo["shafts"]])                # servo deg per joint deg
        share = np.linalg.inv(J.T)[0]
        return {n: sum(k * C[n] for k, (C, _) in zip(share, own)) for n in own[0][0]}, per


def _weight(weights, bodies):
    """The weights as Levers wants them, one row of numbers for these bodies"""
    return np.concatenate([np.append(weights[b][1], 1.0) * weights[b][0] if b in weights else np.zeros(4) for b in bodies])


def _row(kgcm, per, rated):
    at = abs(kgcm * per)
    return dict(kgcm=round(float(kgcm), 3), servo_kgcm=round(float(at), 3), rated=rated, factor=round(float(rated / at), 2) if at > 1e-6 else None)


def _at(levers, servo, weights, q):
    """_row() of one row of servos() at the pose q, the worst of its ways"""
    out = []
    for one in each(servo):
        C, per = levers.of(one, q)
        out.append(_row(np.concatenate(list(C.values())) @ _weight(weights, C), per, servo["rated"]))
    return max(out, key=lambda t: t["servo_kgcm"])


def torques(model, mech, q, weights=None, levers=None):
    """{servo: {kgcm, servo_kgcm, rated, factor}} at the pose q, for all servos().
    kgcm: about the joint, + = the weight pulls the joint towards a smaller angle, so the servo must push towards a larger one. The two ankle servos share two joints: there it is the
    torque on the servo shaft. servo_kgcm: on the servo shaft, no sign. factor = rated / servo_kgcm, below 1 = more than the servo may hold for long; None = no load.
    weights = bodies(model) and levers = Levers(mech), to use them again for many poses. A part without a usable solid has no weight here: see Part.testable."""
    W, L = weights or bodies(model), levers or Levers(mech)
    return {name: _at(L, servo, W, q) for name, servo in servos(model, mech).items()}


def direct(kin):
    """{joint: (servo part, servo deg per joint deg)} of the joints that name their servo"""
    return {n: (j["servo"], j.get("ratio", 1)) for n, j in (kin.get("joints") or {}).items() if j.get("servo")}


class _Tree:
    """All bodies of both sides as they hang on each other, for many poses at once. A linkage is taken as fixed to the body its servo sits on: 'exact' of family() says if that matters."""
    def __init__(s, mech):
        s.angles, s.over = list(mech.joints), {}             # over: {body: (body it hangs on, joint or None, its place in the file is that of a linkage)}
        s.joints = {}                                        # {joint with side: (point, axis, factor of every angle)}
        for side in mech.sides:
            name = lambda b: "R_" + b if side == "R" and b not in mech.middle else b
            for kind, n, needs, gives in mech.moves:
                for b in gives:
                    if side == "R" and b in mech.middle:
                        continue
                    j = n if kind == "joint" and (n in mech.once or not side) else f"{side}.{n}" if kind == "joint" else None
                    s.over[name(b)] = name(needs[0]), j, kind in ("rod", "slider")
                    if j:
                        p, d = mech.ax[n]
                        if side == "R":                      # seen in the mirror
                            p, d = p * MIRROR, d * -MIRROR
                        s.joints[j] = p, d, np.array([mech.drives[m].get(n, 0.0) if of in (side, "") else 0.0 for m, of in (mech.names[a] for a in s.angles)])
        s.child = {j: b for b, (_, j, _) in s.over.items() if j}

    def up(s, b):
        """b and what it hangs on, up to the root"""
        out = [b]
        while out[-1] in s.over:
            out.append(s.over[out[-1]][0])
        return out

    def family(s, joints):
        """-> ({joint: bodies it carries}, angles that change the load of a servo that holds these joints, bodies that have to be placed for it, parents first, exact).
        A root joint about an upright axis lifts nothing and changes no other joint against the weight."""
        ways = {b: s.up(b) for b in s.over}
        carried = {j: [b for b, w in ways.items() if s.child[j] in w] for j in joints}
        near = {b for j in joints for b in ways[s.child[j]]} | {x for bs in carried.values() for b in bs for x in ways[b]}
        order = sorted((b for b in near if b in s.over), key=lambda b: len(ways[b]))
        moving = [s.joints[j] for b in order if (j := s.over[b][1]) and not (s.over[s.child[j]][0] not in s.over and abs(s.joints[j][1][2]) > 1 - 1e-9)]
        angles = [i for i in range(len(s.angles)) if any(k[i] for _, _, k in moving)]
        return carried, angles, order, not any(s.over[b][2] for b in order)

    def torque(s, V, family, turn, weights):
        """kg cm for every row of V (all angles in deg): the sum over the joints of `turn` of factor x torque about the joint"""
        R, t, at = {}, {}, {}
        for b in family[2]:
            on, j, _ = s.over[b]
            P, p = (R[on], t[on]) if on in R else (np.broadcast_to(np.eye(3), (len(V), 3, 3)), np.zeros((len(V), 3)))
            if j:
                o, d, k = s.joints[j]
                a = np.radians(V @ k)
                K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]])
                M = np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * (K @ K)
                at[j] = P @ o + p, P @ d
                R[b], t[b] = P @ M, at[j][0] - (P @ (M @ o)[..., None])[..., 0]
            else:
                R[b], t[b] = P, p
        out = np.zeros(len(V))
        for j, k in turn.items():
            o, u = at[j]
            own = [(weights[b][0], (R[b] @ weights[b][1]) + t[b]) for b in family[0][j] if b in weights]
            m = sum((g * (c - o) for g, c in own), np.zeros((len(V), 3)))
            out += k * (u[:, 0] * m[:, 1] - u[:, 1] * m[:, 0]) * 1e-4                    # rise per radian = the z of axis x lever
        return out


# ------------------------------------------------------------------ the pose with the largest load
def _peak(mech, tree, servo, weights, levers):
    """Pose {angle: deg} of the largest load of a servo that sits on its joint, over every angle that changes its load: the joints it hangs on, its own, and all that hang on it, each arm and the head by itself.
    From many starts one angle after the other goes to its best place, for a pull to either side. The torque over one joint is a + b cos + c sin, so three poses give the best place exactly; an angle
    that turns several joints is tried in steps. A linkage that hangs on the servo is not in the tree: then the best poses are only starts of a search with the true mechanism."""
    turn = servo["turn"]
    family = tree.family(turn)
    angles, exact = family[1], family[3]
    if not angles:
        return None
    load = lambda V: tree.torque(V, family, turn, weights)
    ends = np.array([mech.joints[a] for a in tree.angles], float)
    rng, n = np.random.default_rng(1), 2 * TRIES
    share = rng.random((TRIES, len(ends)))
    share = np.where(rng.random(share.shape) < 0.5, np.round(share), share)              # many starts at the ends of the ranges
    V, side = np.tile(ends[:, 0] + share * (ends[:, 1] - ends[:, 0]), (2, 1)), np.repeat([1.0, -1.0], TRIES)
    best, moved = side * load(V), [j for j in tree.joints if tree.child[j] in family[2]]
    pick = lambda T: (np.arange(len(T)), T.argmax(1))

    def places(i):
        """-> (candidates for angle i, one row per start; load there)"""
        lo, hi = ends[i]
        ks = [k for j in moved if (k := tree.joints[j][2][i])]

        def many(X):
            W = np.repeat(V, X.shape[1], 0)
            W[:, i] = X.ravel()
            return side[:, None] * load(W).reshape(X.shape)
        if len(ks) == 1:
            phase = np.radians([0.0, 120.0, 240.0])
            T = many(np.tile(np.degrees(phase) / ks[0], (n, 1)))
            a, b, c = T.mean(1), T @ np.cos(phase) * 2 / 3, T @ np.sin(phase) * 2 / 3
            top = np.degrees(np.arctan2(c, b))
            turns = np.arange(-2, 3) * 360 if max(abs(lo), abs(hi)) * abs(ks[0]) <= 540 else np.arange(-20, 21) * 360
            X = (top[:, None] + turns) / ks[0]
            X = np.concatenate([np.where((X >= lo) & (X <= hi), X, lo), np.full((n, 1), hi)], 1)
            f = np.radians(X * ks[0])
            return X, a[:, None] + b[:, None] * np.cos(f) + c[:, None] * np.sin(f)
        X = np.tile(np.linspace(lo, hi, FINE), (n, 1))
        T = many(X)
        for _ in range(3):                                   # closer round the best of these
            width = (X[:, 1] - X[:, 0])[:, None]
            X = np.clip(X[pick(T)][:, None] + width * np.linspace(-1, 1, 9), lo, hi)
            T = many(X)
        return X, T

    for k in range(60):
        if k == 2:                                           # two rounds tell the good starts from the bad ones; only the best of each direction go on
            on = np.concatenate([half[best[half].argsort()[::-1][:KEPT]] for half in np.split(np.arange(n), 2)])
            V, side, best, n = V[on], side[on], best[on], len(on)
        was = best.copy()
        for i in angles:
            X, T = places(i)
            x, v = X[pick(T)], T[pick(T)]
            V[:, i], best = np.where(v > best, x, V[:, i]), np.maximum(best, v)
        if (best - was).max() <= 1e-4 * max(best.max(), 1e-9):
            break
    pose = lambda row: {tree.angles[i]: float(row[i]) for i in angles}
    first = V[best.argmax()].copy()
    if exact:
        for i in angles:                                     # what changes nothing stays straight
            W = first.copy()
            W[i] = min(max(0.0, ends[i][0]), ends[i][1])
            if abs(load(W[None])[0]) >= best.max() * (1 - 1e-6):
                first = W
        return pose(first)
    names, found = [tree.angles[i] for i in angles], []
    search = _Near(levers, servo, names)
    straight = tuple(min(max(0.0, lo), hi) for lo, hi in ends[angles])
    starts = [tuple(V[r, angles].tolist()) for r in best.argsort()[::-1][:4 * STARTS]]
    for a in dict.fromkeys([straight, *starts]):
        found.append(_climb(search, weights, a, [(hi - lo) / 8 for lo, hi in ends[angles]], ends[angles].tolist()))
    top = max(found, key=lambda x: x[0])
    return dict(zip(names, map(float, top[3]))) if top[0] > 0 else None


def beyond(model, mech):
    """{servo that pulls through a linkage: angles that change its load too, but are not bent together with those of its leg}"""
    tree, out = _Tree(mech), {}
    for n, s in servos(model, mech).items():
        if s["shafts"]:
            held = [h for h, x in mech.hinges.items() if h in tree.child and any(x[1] == mech.names[a][1] and x[0] in mech.drives[mech.names[a][0]] for a in s["joints"])]
            if more := [tree.angles[i] for i in tree.family(held)[1] if mech.names[tree.angles[i]][0] not in LEG]:
                out[n] = more
    return out


def _legs(J, angles):
    return {f"{s}{j}": v for s in ("L.", "R.", "") for j, v in angles.items() if s + j in J}


@functools.lru_cache(maxsize=2)
def _mech(kin):
    return Mechanism(json.loads(kin))


def _pack(poses, rows):
    """Numbers of one servo at many poses, small enough for the store. rows: [({body: four numbers}, torque on the shaft per torque) or None = no solution]"""
    bodies = next((list(r[0]) for r in rows if r), [])
    A = np.full((len(rows), 4 * len(bodies) + 1), np.nan)
    for i, r in enumerate(rows):
        if r:
            A[i] = [*np.concatenate(list(r[0].values())), r[1]]
    return dict(poses=poses, bodies=bodies, numbers=base64.b64encode(zlib.compress(A.tobytes(), 1)).decode())


def _unpack(d):
    return np.frombuffer(zlib.decompress(base64.b64decode(d["numbers"]))).reshape(len(d["poses"]), -1)


def _loads(A, w):
    """Torque of each row of numbers for the weights w, and the load on the servo shaft, rounded as in the report; -1 = no solution"""
    t = A[:, :-1] @ w
    return t, np.nan_to_num(np.round(np.abs(t * A[:, -1]), 3), nan=-1.0)


class _Near:
    """The numbers of one servo at the poses round one start. poses: angles in the order of 'joints'."""
    def __init__(s, levers, servo, joints, known=None):
        s.levers, s.servo, s.joints, s.new = levers, servo, joints, 0
        s.rows = dict(zip(map(tuple, known["poses"]), _unpack(known))) if known else {}
        s.bodies = known["bodies"] if known else None

    def at(s, pose):
        """Row of numbers, all nan where the mechanism has no solution"""
        if pose not in s.rows:
            s.new += 1
            try:
                C, per = s.levers.of(s.servo, _legs(s.levers.mech.joints, dict(zip(s.joints, pose))))
                s.bodies = s.bodies or list(C)
                s.rows[pose] = np.array([*np.concatenate([C[b] for b in s.bodies]), per])
            except NoSolution:
                s.rows[pose] = np.full(4 * len(s.bodies or ()) + 1, np.nan)
        return s.rows[pose]

    def packed(s):
        n = 4 * len(s.bodies or ())
        return _pack(list(map(list, s.rows)), [(dict(zip(s.bodies, r[:-1].reshape(-1, 4))), r[-1]) if n and len(r) > n and np.isfinite(r).all() else None for r in s.rows.values()])


def _climb(near, weights, start, step, ends):
    """From one pose towards more load: every joint a step either way, the best of these is the next pose, the step halved when nothing gets better. -> (load, torque, torque on the shaft per torque, pose)"""
    def look(pose):
        r = near.at(pose)
        if not np.isfinite(r).all():
            return -1.0, 0.0, 0.0, pose
        (t,), (at,) = _loads(r[None], _weight(weights, near.bodies))
        return at, t, r[-1], pose
    best = look(start)
    while best[0] >= 0 and max(step) > 0.5:
        was, here = best[0], best[3]
        for i, d in enumerate(step):
            for e in (-d, d):
                v = min(max(here[i] + e, ends[i][0]), ends[i][1])
                if v != here[i]:
                    best = max(best, look((*here[:i], v, *here[i + 1:])), key=lambda x: x[0])      # the first of equals stays
        if best[0] <= was:
            step = [d / 2 for d in step]
    return best


def grid_run(cache, job):
    """Worker: the numbers of all servos of a chain at job['poses']"""
    L, out = Levers(_mech(job["kin"])), {n: [] for n in job["servos"]}
    for pose in job["poses"]:
        q = _legs(L.mech.joints, dict(zip(job["joints"], pose)))
        for n, servo in job["servos"].items():
            try:
                out[n].append(L.of(servo, q))
            except NoSolution:
                out[n].append(None)
    return {n: _pack(job["poses"], rows) for n, rows in out.items()}


def climb_run(cache, job):
    """Worker: the numbers of one servo at the poses a search visits with the weights of today. They are right for any weights; another search may only need more of them."""
    near = _Near(Levers(_mech(job["kin"])), job["servo"], job["joints"])
    _climb(near, {b: (g, np.array(c)) for b, (g, c) in job["weights"].items()}, tuple(job["start"]), job["step"], job["ends"])
    return near.packed()


def _twins(mech, weights, names):
    """None if the two sides can carry different loads: another weight, or a joint in the middle whose range is not the same to both sides. Otherwise {joint in the middle: +1 or -1}: how it stands
    in the mirror image of a pose."""
    for b, (g, c) in weights.items():
        if b not in mech.middle and not b.startswith("R_"):
            r = weights.get("R_" + b)
            if r is None or r[0] != g or (r[1] != c * MIRROR).any():
                return None
    out = {}
    for n in mech.single & set(names):
        lo, hi = mech.joints[n]
        kinds = {1 if abs(d[0]) > 1 - 1e-9 else -1 if abs(d[0]) < 1e-9 and abs(p[0]) < 1e-6 else 0 for p, d in (mech.ax[j] for j in mech.drives[n])}
        if len(kinds) > 1 or 0 in kinds or -1 in kinds and lo != -hi:
            return None
        out[n] = kinds.pop()
    return out


def largest(engine, weights):
    """{servo: (row of torques(), pose)}. No proof that no pose is worse."""
    m, mech = engine.model, engine.mech
    all_, out = servos(m, mech), _leg(engine, weights)
    tree, levers = _Tree(mech), Levers(mech)
    for n, s in all_.items():
        if s["shafts"] or n in out:
            continue
        for q in filter(None, [_peak(mech, tree, one, weights, levers) for one in each(s)]):
            found = {n: q}
            if s["twin"] in all_ and (stands := _twins(mech, weights, q)) is not None:
                found[s["twin"]] = {mech.twin(a): v * stands.get(a, 1) for a, v in q.items()}
            for name, pose in found.items():
                pose = {a: x for a, v in pose.items() if (x := round(v, 3))}
                row = _at(levers, all_[name], weights, pose)
                if name not in out or row["servo_kgcm"] > out[name][0]["servo_kgcm"]:
                    out[name] = row, pose
    return out


def _leg(engine, weights, grid=LEG):
    """The same for the servos that pull through the linkages of a leg: both sides alike through a grid over all their joints, then a search round the best poses of every servo.
    A right servo of a symmetrical module has the load of its left twin in the mirror image of the pose; in any other module it is searched like the left one."""
    m, mech, J = engine.model, engine.mech, engine.mech.joints
    R = {j: next(J[s + j] for s in ("L.", "R.", "") if s + j in J) for j in grid if any(s + j in J for s in ("L.", "R.", ""))}
    twins = _twins(mech, weights, R)
    all_ = {n: s for n, s in servos(m, mech).items() if s["shafts"] and {mech.names[j][0] for j in s["joints"]} <= set(R)}
    use = {n: {k: s[k] for k in ("joints", "shafts", "ratio")} for n, s in all_.items() if twins is None or not n.startswith("R.")}
    sides = [x for x in ([n for n in use if n.startswith("R.") == right] for right in (False, True)) if x]               # apart, so that the left side is known whatever the right one weighs
    if not R or not use:
        return {}
    axes = [sorted({0.0, *np.linspace(lo, hi, grid[j]).tolist()}) if lo < 0 < hi and grid[j] == 3 else np.linspace(lo, hi, grid[j]).tolist() for j, (lo, hi) in R.items()]
    step, ends = [(hi - lo) / (2 * (grid[j] - 1)) for j, (lo, hi) in R.items()], list(R.values())
    base = dict(kin=json.dumps({**m.kin, "bodies": {b: {} for b in m.kin.get("bodies", {})}}), joints=list(R))         # which part is in which body does not matter
    about = [base, step, *(hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in (__file__, kinematics.__file__))]
    key = lambda *what: hashlib.blake2b(json.dumps([*about, *what]).encode(), digest_size=16).digest()

    poses = [list(v) for v in itertools.product(*axes)]
    jobs = {key("grid", names, some): {**base, "servos": {n: use[n] for n in names}, "poses": some} for names in sides for i in range(0, len(poses), CHUNK) if (some := poses[i:i + CHUNK])}
    got, starts = engine.run(grid_run, jobs)[0], {}
    for n, servo in use.items():
        best = []
        for k, job in ((k, job) for k, job in jobs.items() if n in job["servos"]):       # the best pose of every chunk, so that the starts are not all neighbours
            d = got[k][n]
            load = _loads(_unpack(d), _weight(weights, d["bodies"]))[1] if d["bodies"] else [-1.0]
            i = int(np.argmax(load))
            best += [(load[i], tuple(job["poses"][i]))] if load[i] > 0 else []
        starts.update({key("climb", servo, a): (n, a) for _, a in sorted(best, key=lambda x: -x[0])[:STARTS]})

    known, mine = engine.store.recall(starts), Levers(mech)
    if len(missing := [k for k in starts if k not in known]) > FEW:                       # the first time: in the workers
        plain = {b: (g, c.tolist()) for b, (g, c) in weights.items()}
        known.update(engine.run(climb_run, {k: {**base, "servo": use[n], "start": a, "step": step, "ends": ends, "weights": plain} for k, (n, a) in starts.items() if k in missing})[0])
    out = {}
    for k, (n, a) in starts.items():
        near = _Near(mine, use[n], base["joints"], known.get(k))
        x = _climb(near, weights, a, step, ends)
        if near.new:
            if len(near.rows) > KEEP:                        # begin again with those of today
                near = _Near(mine, use[n], base["joints"])
                _climb(near, weights, a, step, ends)
            engine.store.remember(k, near.packed())
        if x[0] > 0 and (n not in out or x[0] > out[n][0]):
            out[n] = x
    done = {}
    for n, (_, t, per, a) in out.items():
        a = {j: round(v, 3) for j, v in zip(R, a)}
        done[n] = _row(t, per, all_[n]["rated"]), _legs(J, a)
        if n.startswith("L.") and "R." + n[2:] in all_ and twins is not None:
            done["R." + n[2:]] = _row(t, per, all_["R." + n[2:]]["rated"]), _legs(J, {j: v * twins.get(j, 1) for j, v in a.items()})
    return done

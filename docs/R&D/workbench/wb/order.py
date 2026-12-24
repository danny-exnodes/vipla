"""Replay of build-order.json: every step moves its parts out along the way in the file, against what is mounted at that moment. Rigid shapes, hooks as printed:
a computer estimate, not a print test.

Fields used of a step: parts; way_out_world (straight, mm) or path (4x4 matrices from the mounted place until the parts are clear; places far apart are joined); press_fit (pairs whose crush
ribs rub on the way); pose_deg ({joint: angle} of the side whose parts are moved, or of a module without sides, while the step is done; the way is then the way in that pose);
snap (hooks that bend by bend_mm: overlap that a shift of that size across the way clears is given apart as hook_mm3 and does not fail the step); against (solids that stand there).
A step names the left part x and means the right copy too, which is mounted in the same way at the same time: what it says of x in snap, press_fit and against holds for R_x, and if it moves a part in
the middle R_x goes along, unless its own 'against' says that it stands there. A right copy that some step names itself among its parts (R_x) is a part of its own: it is mounted by that step, stands there
afterwards, and goes along only where it is named.
Only overlap beyond that of the finished module counts: what overlaps at rest is the business of the static check.
Without 'against' the obstacles are worked out by obstacles(), or read from order_against.json for steps of the old lower body, whose file does not tell.
What obstacles() finds and the own 'against' of a step does not name is tried as well, but told apart in left_out: the author may know better, a forgotten part must not pass in silence."""
import functools
import hashlib
import importlib.metadata
import itertools
import json
import pathlib

import numpy as np
from manifold3d import Manifold
from scipy.spatial.transform import Rotation

from .escape import load, source
from .kin import Mechanism, NoSolution, S
from .model import Model, not_placed
from .pairs import _solid

LIMIT = 0.05                                                 # mm3; limit_mm3 of the file may ask for less, never allow more: with 500 no snag would ever be seen
STEP = 0.4                                                   # mm between two places on a way
PLACES = 5000                                                # on one way at most
SPARE = (1.25, 0.02)                                         # a hook may give way by bend_mm times the first plus the second, mm
TOUCH = 0.5                                                  # mm


@functools.cache
def _known():
    """{step text: {parts, against}}, copied from the source of the old build order."""
    return json.loads(pathlib.Path(__file__).with_name("order_against.json").read_text(encoding="utf-8"))["steps"]


def listed(s, parts):
    """Obstacles of step s from that list, or None. The text alone is no proof that it is the same step: it must move the same parts, and the obstacles must be there."""
    k = _known().get(s["step"])
    return k["against"] if k and k["parts"] == s["parts"] and all(n in parts for n in k["against"]) else None


def sound(order):
    """-> (order with only what can be read, ["step 3 'x': what is wrong"]). One wrong line must not take the rest of the report with it."""
    if not isinstance(order, dict) or not isinstance(order.get("order", []), list):
        return order and {}, ["the file has no list of steps under 'order'"] if order is not None else []
    names, number = lambda v: isinstance(v, list) and all(isinstance(n, str) for n in v), lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v)
    duo = lambda v: isinstance(v, list) and all(names(p) and len(p) == 2 for p in v)
    tests = dict(
        way_out_world=lambda v: v == [] or isinstance(v, list) and len(v) == 3 and all(map(number, v)) and np.linalg.norm(v) > 1e-6, ok=lambda v: isinstance(v, bool),
        snap=lambda v: isinstance(v, list) and all(isinstance(h, dict) and isinstance(h.get("part"), str) and all(h.get(k) is None or number(h[k]) and h[k] >= 0 for k in ("bend_mm", "strain_percent"))
                                                   and (h.get("overlap_between") is None or duo(h["overlap_between"])) for h in v),
        press_fit=duo, against=names, pose_deg=lambda v: isinstance(v, dict) and all(map(number, v.values())), worst_overlap_mm3=number)
    steps, faults = [], []
    for i, s in enumerate(order.get("order", []), 1):
        good = {k: v for k, v in s.items() if k not in tests or v is None or tests[k](v)} if isinstance(s, dict) else {}            # null is the same as no key, "" or false is not
        good["step"], good["parts"] = good["step"] if isinstance(good.get("step"), str) else "", good["parts"] if names(good.get("parts")) else []
        bad = [k for k in ("step", "parts") if not good[k]] + [k for k in s if k not in good] if isinstance(s, dict) else ["step"]
        if good.get("ok") is False and not number(good.get("worst_overlap_mm3")):                      # a snag on record without its size: nothing can be compared with it
            bad.append("worst_overlap_mm3")
            del good["ok"]
        faults += [f"step {i} '{good['step']}': {k} is missing or cannot be read" for k in dict.fromkeys(bad)]
        steps.append(good)
    rest = {}
    if "limit_mm3" in order and not (number(order["limit_mm3"]) and order["limit_mm3"] >= 0):
        faults, rest = [*faults, "limit_mm3 cannot be read"], {"limit_mm3": LIMIT}
    if not names(off := order.get("parts_not_placed", [])):
        faults, rest = [*faults, "parts_not_placed cannot be read"], rest | {"parts_not_placed": []}
    elif both := [n for n in off if n not in not_placed(order)]:
        faults += [f"parts_not_placed names {n}, but step {i} mounts it; it is tested as mounted" for n in both for i in [next(i for i, s in enumerate(steps, 1) if {n, "R_" + n} & set(s["parts"]))]]
        rest["parts_not_placed"] = [n for n in off if n not in both]
    return ({**order, "order": steps, **rest} if faults else order), faults


def limit(order):
    """mm3 a way may add to the overlap at rest"""
    v = order.get("limit_mm3", LIMIT)
    return min(v, LIMIT) if isinstance(v, (int, float)) and v >= 0 else LIMIT


def alone(order, parts):
    """Right copies that some step names itself among its parts: their place in the order is their own"""
    return {n for s in order for n in s["parts"] if n not in parts and n[:2] == "R_" and n[2:] in parts and parts[n[2:]].copies == 2}


def _part(n, parts):
    """The part a solid is a copy of"""
    return n if n in parts else n.removeprefix("R_")


def _right(n, parts):
    """The right copy of part n, or n itself if there is none"""
    return "R_" + n if n in parts and parts[n].copies == 2 else n


def _moved(s, parts, own):
    """The solids a step moves; own: alone() of the order"""
    out, stay = list(dict.fromkeys(s["parts"])), own | set(s.get("against") or ())
    if any(n in parts and parts[n].copies != 2 for n in out):
        out += [r for n in out if (r := _right(n, parts)) not in out and r not in stay]
    return out


def _both(s, parts):
    """The step with what it says of the hooks and the press fits of a left part said of the right copy too. What it says of the right copy itself goes before."""
    right = lambda names: [_right(n, parts) for n in names]
    pairs, hooks = list(s.get("press_fit") or []), list(s.get("snap") or [])
    pairs += [r for p in pairs if (r := right(p)) != list(p) and set(r) not in map(set, pairs)]
    said = [{h["part"]} if not h.get("overlap_between") else set(p) for h in hooks for p in h.get("overlap_between") or [()]]
    for h in s.get("snap") or []:
        if h.get("overlap_between"):
            hooks += [{**h, "part": _right(h["part"], parts), "overlap_between": more}] if (more := [r for p in h["overlap_between"] if (r := right(p)) != list(p) and set(r) not in said]) else []
        elif {r := _right(h["part"], parts)} not in said:
            hooks.append({**h, "part": r})
    return {**s, "press_fit": pairs, "snap": hooks}


def _group(order, i, bench=None):
    """Index of the first later step that moves all parts of step i as one piece of a larger group, or None: then step i mounts them on the module itself.
    A step that also moves parts of another unit (parts that were mounted together with something it leaves behind) does not count, except for work on the bench, which only the text of the step tells."""
    me, bench = set(order[i]["parts"]), "(bench)" in order[i]["step"] if bench is None else bench
    for j in range(i + 1, len(order)):
        if me < set(order[j]["parts"]) and (bench or not _others(order, i, j)):
            return j
    return None


def by_text(order, i):
    """Does only the word (bench) in the text of step i say that its group is meant and not the module?"""
    return "(bench)" in order[i]["step"] and _group(order, i) != _group(order, i, False)


def _others(order, i, j):
    """Parts of group j that belong to another unit at the time of step i."""
    group = set(order[j]["parts"])
    return {n for s in order[:i] if set(s["parts"]) - group for n in s["parts"]} & group


def _standing(order, i, parts, skip=()):
    """-> (what stands there in step i, what is moved). obstacles() without the parts of skip, and with them the right copies, if they have no place of their own in the order: on the module both sides stand
    there. A group on the bench has two sides only if it has something in the middle or on the right; if not, the right one is another group"""
    own = alone(order, parts)
    fixed, moved = [n for n in obstacles(order, i, [*parts, *own]) if _part(n, parts) not in skip], _moved(order[i], parts, own)
    if _group(order, i) is None or any(n in own or n in parts and parts[n].copies != 2 for n in [*fixed, *moved]):
        fixed += [r for n in [*fixed, *order[i]["parts"]] if (r := _right(n, parts)) not in own]
    return [n for n in dict.fromkeys(fixed) if n not in moved], moved


def obstacles(order, i, parts):
    """Names that stand there in step i, without the moved ones.
    Work on a group: its other parts, but not those that come in by a step of their own before the group moves. A part without such a step is the base on the bench.
    Work on the module: parts that never move, and parts of earlier steps that mounted something on the module."""
    me, j = set(order[i]["parts"]), _group(order, i)
    if j is None:
        moved = {n for s in order for n in s["parts"]}
        there = {n for n in parts if n not in moved} | {n for k in range(i) if _group(order, k) is None for n in order[k]["parts"]}
    else:
        first = {}
        for k, s in enumerate(order):
            for n in s["parts"]:
                first.setdefault(n, k)
        there = {n for n in order[j]["parts"] if not i < first[n] < j} - _others(order, i, j)
    return sorted(there - me)


def _axes(model):
    """Unit axes of kinematics.json: joints and frames."""
    k = model.kin or {}
    A = [np.array(q["axis"], float) for q in (k.get("joints") or {}).values()] + [v for F in (k.get("frames") or {}).values() if isinstance(F, list) for v in np.array(F, float)[:3, :3].T]
    return [a / np.linalg.norm(a) for a in A]


def direction(model, d):
    """The file rounds a way to 3 decimals: 0.01 mm to the side after 20 mm, enough to jam a pin in its bore. If an axis of kinematics.json rounds to the same numbers, it is meant."""
    d = np.array(d, float)
    for a in _axes(model):
        for v in (a, -a):
            if np.abs(v - d).max() < 0.00055:
                return v
    return d / np.linalg.norm(d)


def _bb(g):
    b = np.array(g.bounding_box())
    return b[:3], b[3:]


def _round(others):
    return np.min([b[0] for b in others], 0), np.max([b[1] for b in others], 0)


def _corners(B):
    return np.array([[x, y, z] for x in (B[0][0], B[1][0]) for y in (B[0][1], B[1][1]) for z in (B[0][2], B[1][2])])


def _path(rows, mine, others):
    """-> (places of a path in the file, no two further apart than STEP; "" or why it proves nothing). mine, others: boxes at the mounted place. Raises ValueError if it cannot be used at all."""
    try:
        P = np.array(rows, float)
    except (ValueError, TypeError):
        P = np.zeros(0)
    if P.ndim != 3 or P.shape[1:] != (4, 4) or not np.isfinite(P).all() or np.abs(P[:, 3] - (0, 0, 0, 1)).max() > 1e-9 or \
            np.abs(P[:, :3, :3] @ P[:, :3, :3].transpose(0, 2, 1) - np.eye(3)).max() > 1e-3 or np.linalg.det(P[:, :3, :3]).min() < 0:
        raise ValueError("the path is not a list of 4x4 matrices that only turn and shift")
    if np.abs(P[0] - np.eye(4)).max() > 1e-3:
        raise ValueError("the path does not start at the mounted place")
    C = np.concatenate([_corners(b) for b in mine])
    c, out, at = C.mean(0), [P[0]], lambda M: C @ M[:3, :3].T + M[:3, 3]
    for A, B in zip(P, P[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(at(B) - at(A), axis=1).max() / STEP - 1e-6)))
        if len(out) + n > PLACES:
            raise ValueError("the path is too long to be tested")
        turn, a, b = Rotation.from_matrix(B[:3, :3] @ A[:3, :3].T).as_rotvec(), A[:3, :3] @ c + A[:3, 3], B[:3, :3] @ c + B[:3, 3]
        for t in np.arange(1, n) / n:
            M = np.eye(4)
            M[:3, :3] = Rotation.from_rotvec(turn * t).as_matrix() @ A[:3, :3]
            M[:3, 3] = a + (b - a) * t - M[:3, :3] @ c
            out.append(M)
        out.append(B)
    if others:
        (lo, hi), last = _round(others), at(out[-1])
        for k in range(0, len(last), 8):
            if (last[k:k + 8].max(0) > lo).all() and (last[k:k + 8].min(0) < hi).all():
                return out, "the path ends before the parts are clear of the others"
    return out, ""


def _way(d, mine, others):
    """Straight way until every moved box is clear of the box round all others."""
    if others:
        lo, hi = _round(others)
        with np.errstate(divide="ignore", invalid="ignore"):
            go = [np.min(np.where(d > 1e-6, (hi - a) / d, np.where(d < -1e-6, (lo - b) / d, np.inf))) for a, b in mine]
        far = min(max(max(go), STEP), STEP * PLACES)
    else:
        far = 30.0
    P = np.tile(np.eye(4), (int(np.ceil(far / STEP)) + 1, 1, 1))
    P[:, :3, 3] = np.arange(len(P))[:, None] * STEP * d
    return list(P)


RESTS = {}                                                   # {the shapes of a pair and which of them are right copies: overlap at rest, mm3}


def _rest(model, a, b):
    k = tuple((model.parts[_part(n, model.parts)].sha, n not in model.parts) for n in (a, b))
    if k not in RESTS:
        RESTS[k] = float((model.solids[a] ^ model.solids[b]).volume())
    return RESTS[k]


def _plan(model, i):
    """-> (row of the step, moved parts, obstacles, their boxes, path). Path None: nothing to move, the reason is in 'note'."""
    order, s = model.order["order"], model.order["order"][i]
    G, (fixed, moved) = model.solids, _standing(order, i, model.parts, not_placed(model.order))
    r = dict(step=s["step"], group=s.get("group", ""), parts=s["parts"], ok=None, worst_mm3=None, between=None, at_mm=None, hook_mm3=0.0, hook_between=None, contacts=[],
             left_out={}, snap=bool(s.get("snap")), note="", against_listed=False, recorded_mm3=s.get("worst_overlap_mm3"), recorded_ok=s.get("ok"), against=0, not_tested=[], path=None)
    if not s.get("way_out_world") and not s.get("path"):
        r["note"] = "path not in the file"
        return r, [], [], {}, None
    try:
        T = _posed(model, s)
    except (ValueError, NoSolution) as e:
        r["note"] = f"pose of the step cannot be set: {e}"
        return r, [], [], {}, None
    against, r["against_listed"] = _against(s, model.parts, fixed)
    if against is not None:
        if not r["against_listed"]:
            r["left_out"] = {n: 0.0 for n in fixed if n not in against and n in G}
        fixed = [n for n in against if n not in moved]
    r["not_tested"] = sorted(n for n in [*fixed, *moved] if n not in G)
    mine, them = [n for n in moved if n in G], [n for n in fixed if n in G]
    if not mine:
        r["note"] = "no usable solid"
        return r, [], [], {}, None
    B = {n: _bb(G[n].transform(T[model.body_of(n)][:3]) if T else G[n]) for n in [*mine, *them, *r["left_out"]]}
    boxes = [B[n] for n in mine], [B[n] for n in them]
    if not s.get("path"):
        return r, mine, them, B, _way(direction(model, s["way_out_world"]), *boxes)
    try:
        path, r["note"] = _path(s["path"], *boxes)
    except ValueError as e:
        r["note"] = str(e)
        return r, [], [], {}, None
    return r, mine, them, B, path


def _posed(model, s, sides=""):
    """{body: 4x4} for a step that is done with bent joints, or None for the straight pose. A joint without its side is bent on these sides, or on the side of the parts that are moved, on both if both are."""
    if s.get("cranks_deg"):
        raise ValueError("cranks_deg, a crank turned while its rod is off, is not supported")
    if not any((s.get("pose_deg") or {}).values()):
        return None
    if not model.kin:
        raise ValueError("no kinematics.json")
    return Mechanism(model.kin).pose(step_angles(model, s, sides))


def step_angles(model, s, sides=""):
    """{joint with side: angle} of pose_deg of a step, see _posed()"""
    m, q = Mechanism(model.kin), {}
    right = [n not in model.parts for n in _moved(s, model.parts, alone(model.order["order"], model.parts)) if (p := model.parts.get(_part(n, model.parts))) and p.copies == 2]
    sides = sides or "R" * any(right) + "L" * (not right or not all(right))
    for j, v in s["pose_deg"].items():
        q.update({j: v} if j in m.joints else {f"{x}.{j}": v for x in sides})
    return q


def _mirrored(s):
    """The step with its pose as the other side sees it"""
    other = {"L.": "R.", "R.": "L."}
    return {**s, "pose_deg": {other[j[:2]] + j[2:] if j[:2] in other else j: v for j, v in (s.get("pose_deg") or {}).items()}}


def bent(model):
    """[(index of the step, {joint with side: angle}, moved solids, solids that stand there, those of them that its 'against' leaves out)] for every step that is done with bent joints: the build goes through
    these poses for certain. The right side of a step that names only left parts is a pose of its own."""
    order, parts, out = model.order["order"], model.parts, []
    for i, s in enumerate(order):
        try:
            if _posed(model, s) is None:
                continue
            poses = [step_angles(model, s), step_angles(model, _mirrored(s), "R")]
        except (ValueError, NoSolution):                     # _plan() names it
            continue
        fixed, moved = _standing(order, i, parts, not_placed(model.order))
        against, _ = _against(s, parts, fixed)
        both = all(n in parts and parts[n].copies == 2 for n in moved)
        out += [(i, q, set(moved) | {_right(n, parts) for n in moved if both}, set(fixed), set(fixed) - set(fixed if against is None else against)) for q in poses[:1 + (both and poses[0] != poses[1])]]
    return out


def _against(s, parts, fixed):
    """-> (what stands there by the own list of the step, None if it has none; does that list come from the old lower body)"""
    against, old = s.get("against"), False
    if against is None and (against := listed(s, parts)) is not None:
        old = True
    return against if against is None else list(dict.fromkeys([*against, *(x for n in against if (x := _right(n, parts)) in fixed)])), old


ODD = {}                                                     # {hash of a shape: is it not its own mirror image?}


def _odd(model, n):
    """Is this middle part another obstacle for the right side than for the left one? What differs by less than LIMIT cannot make a difference of LIMIT."""
    sha, g = model.parts[n].sha, model.solids[n]
    if sha not in ODD:
        ODD[sha] = (g - g.mirror((1, 0, 0))).volume() > LIMIT
    return ODD[sha]


def _across(model, i, mine, them, path):
    """_meetings() of the same step on the right side, as far as it is not the mirror image of the left one: the right copies against middle parts that are not alike to both sides, against right copies that
    stand there while their left ones do not, and, if a joint in the middle is bent, against all that did not turn with them. Nothing for a step that moves a part in the middle or on the right: there every
    solid was moved itself. The way is mirrored at the middle plane of the body the parts are mounted on, which turns with a bent waist."""
    s, G, parts, own = model.order["order"][i], model.solids, model.parts, alone(model.order["order"], model.parts)
    if any(n not in parts or parts[n].copies != 2 for n in mine):
        return {}, {}
    right = [r for n in mine if (r := "R_" + n) not in own and r in G]
    if not right:
        return {}, {}
    T, left = _posed(model, _mirrored(s), "R"), _posed(model, s)
    twin = lambda n: n if n in parts and parts[n].copies != 2 else "R_" + n if n in parts else n[2:]
    plane = {n: T[model.body_of(n)] @ S @ np.linalg.inv(left[model.body_of(twin(n))]) if T else S for n in [right[0], *(n for n in them if twin(n) in G)]}      # what makes the left side of the pose the right one
    P = plane[right[0]]
    odd = [n for n in them if (_odd(model, n) if n in parts and parts[n].copies != 2 else n in own and n[2:] not in them) or twin(n) in them and not np.allclose(plane[n], P, atol=1e-9)]
    if not odd:
        return {}, {}
    B = {n: _bb(G[n].transform(T[model.body_of(n)][:3]) if T else G[n]) for n in [*right, *odd]}
    way = [P @ np.array(M) @ np.linalg.inv(P) for M in path] if s.get("path") else _way(P[:3, :3] @ direction(model, s["way_out_world"]), [B[n] for n in right], [B[n] for n in odd])
    return _meetings(model, right, odd, B, way, T)


def _tries(model, i, r, mine, them, B, path):
    """[(obstacles, way, places where the boxes meet, their shifts)]: against what stands there, and against what the step leaves out; a straight way then goes on until it is clear of that too"""
    if path is None:
        return []
    s, ways = model.order["order"][i], [(them, path)]
    if out := list(r["left_out"]):
        ways.append((out, path if s.get("path") else _way(direction(model, s["way_out_world"]), [B[n] for n in mine], [B[n] for n in out])))
    T = _posed(model, s)
    return [(names, P, *({**a, **b} for a, b in zip(_meetings(model, mine, names, B, P, T), _across(model, i, mine, names, P)))) for names, P in ways]


def _answer(model, i, r, tries, met):
    """The finished row of step i; met: results of _along by obstacles and pair, in the order of tries"""
    if not tries:
        return r
    if len(tries) > 1:
        names, path, _, far = tries[1]
        for _, n, v in _verdict(model, i, {**r, "not_tested": []}, path, names, met[1], far)["contacts"]:
            r["left_out"][n] = max(r["left_out"][n], v)
    names, path, _, far = tries[0]
    return _verdict(model, i, r, path, names, met[0], far)


def _meetings(model, mine, them, B, path, T):
    """({(moved, obstacle): places on the path where their boxes meet}, {the same: shift of these places in mm}); after a turn the box of the corners is used, which is never too small.
    T: the matrices of a bent pose, or None."""
    P = np.array(path)
    away = ~np.all(np.isclose(P, np.eye(4), atol=0), axis=(1, 2)) | bool(T)               # in a bent pose the mounted place is no longer the one of the static check
    out, far = {}, {}
    for a in mine:
        c = _corners(B[a])
        X = np.einsum("kij,nj->kni", P[:, :3, :3], c) + P[:, None, :3, 3]
        lo, hi = X.min(1), X.max(1)
        for b in them:
            k = np.flatnonzero(away & (lo < B[b][1]).all(1) & (B[b][0] < hi).all(1))
            if len(k):
                out[a, b] = P[k] if T is None else np.linalg.inv(T[model.body_of(b)]) @ P[k] @ T[model.body_of(a)]      # seen from b, so that the saved shapes can be used
                far[a, b] = np.linalg.norm(P[k][:, :3, 3], axis=1).tolist()
    return out, far


def _along(a, b, places, give=None, enough=None):
    """Moved solid a against b: largest overlap on the way and at which place, overlap at rest, and whether they touch at rest.
    give (mm): how far a hook of this pair gives way. 'solid' is then the largest overlap that such a hook does not explain, None if there is none, and 'solid_at' its place.
    enough (mm3): a way with more added overlap than that is blocked, how much more is not asked; every eighth place mostly shows it."""
    if enough is not None and ((r := _along(a, b, places[::8], give))["most" if give is None else "solid"] or 0) - r["rest"] > enough:
        return r
    over = []
    small = b.num_tri() < a.num_tri()                        # move the smaller one: every moved triangle costs time
    for M in places:
        M = np.array(M, float)
        g = (b.transform(np.linalg.inv(M)[:3]) ^ a) if small else (a.transform(M[:3]) ^ b)
        over.append(float(g.volume()))
    at = int(np.argmax(over)) if over else 0
    best = max(over, default=0.0)
    r = dict(most=max(best, 0.0), at=at, rest=float((a ^ b).volume()) if best > 0 else 0.0, touch=best > 0 and a.min_gap(b, TOUCH) < TOUCH, solid=None, solid_at=0)
    if give is not None:
        free = a - b if r["rest"] > 1e-6 else a
        for i in sorted(range(len(over)), key=lambda i: -over[i]):
            if over[i] - r["rest"] <= LIMIT:
                break
            if not _bends(free, b, places, i, give):
                r.update(solid=over[i], solid_at=i)
                break
    return r


def _bends(a, b, places, i, give):
    """Is the overlap at place i that of a hook which gives way by 'give' mm? Each piece of it must come free by such a shift across the way; a wall that is met head-on or a post that goes through
    a solid block does not. Up to LIMIT may stay."""
    M, left = np.array(places[i], float), 0.0
    near = np.array(places[i + 1 if i + 1 < len(places) else i - 1], float) if len(places) > 1 else M
    for c in (a.transform(M[:3]) ^ b).decompose():
        if c.volume() < 1e-3:
            continue
        lo, hi = _bb(c)
        p, wall = (lo + hi) / 2, b ^ Manifold.cube(tuple((hi - lo + 2 * give + 0.2).tolist())).translate(tuple((lo - give - 0.1).tolist()))
        d = near[:3, :3] @ M[:3, :3].T @ (p - M[:3, 3]) + near[:3, 3] - p                # where this place of the part goes next
        if (n := np.linalg.norm(d)) > 1e-9:
            x = np.cross(d / n, np.eye(3)[np.abs(d).argmin()])
            x /= np.linalg.norm(x)
            ways = [np.cos(t) * x + np.sin(t) * np.cross(d / n, x) for t in np.radians(np.arange(0, 360, 15))]
        else:
            ways = [*np.eye(3), *-np.eye(3)]
        rest = np.inf
        for w in ways:
            rest = min(rest, (c.translate(tuple((w * give).tolist())) ^ wall).volume())
            if rest < 1e-3:
                break
        left += rest
        if left > LIMIT:
            return False
    return True


def along_run(cache, job):
    return _along(_solid(tuple(job["a"]), cache), _solid(tuple(job["b"]), cache), job["places"], job["give"], job["enough"])


def _hooks(s, a, b):
    """Hooks of step s that may bend between the solids a and b."""
    pair = frozenset((a, b))
    return [h for h in s.get("snap") or [] if (pair in {frozenset(p) for p in h["overlap_between"]} if h.get("overlap_between") else h["part"] in pair)]


def _give(s, a, b):
    """mm a hook between a and b may give way, or None: no hook, or its bend_mm is not in the file."""
    bend = [h["bend_mm"] for h in _hooks(s, a, b) if h.get("bend_mm") is not None]
    return round(max(bend) * SPARE[0] + SPARE[1], 6) if bend else None


def _verdict(model, i, r, path, them, met, far):
    """met: {(moved, obstacle): result of _along}; far: the shifts of its places, mm"""
    s, G = _both(model.order["order"][i], model.parts), model.solids
    press = {p: _rest(model, *p) for p in {frozenset(p) for p in s.get("press_fit", [])} if all(n in G for n in p)}
    ribs = max(press.values(), default=0.0)                  # ribs that end in one part may rub as much in another one on their way
    hooks, most = s.get("snap") or [], limit(model.order)
    worst, hook, pairs, open_ = (0.0, None, None), (0.0, None), {}, []
    more = lambda v, old: v > old[0] + (1e-4 if old[1] else 0)                    # of two sides that are alike the first one, the left, is named
    for (a, b), m in met.items():
        if m["most"] <= 0:
            continue
        pair, v = frozenset((a, b)), m["most"] - m["rest"]
        at = m["at"]
        H = _hooks(s, a, b)
        if H and (m["touch"] or any(h.get("overlap_between") for h in H)):       # unless the file names the pair, a hook only bends against a part it touches in its place
            if m["solid"] is None:
                if v > most and _give(s, a, b) is None:
                    open_.append(f"{a} x {b}: overlap of {v:.3f} mm3 on the way, and bend_mm of the hook is not given")
                if more(v, hook):
                    hook = (v, [a, b])
                continue
            v, at = m["solid"] - m["rest"], m["solid_at"]    # more than the hook can give way: a collision like any other
        if more(v, worst):
            worst = (v, [a, b], far[a, b][at])
        if v > most + (ribs if pair in press else 0):
            pairs[a, b] = v
    r.update(path=path, against=len(them), worst_mm3=round(worst[0], 3), between=worst[1], at_mm=worst[2] and round(worst[2], 1), hook_mm3=round(hook[0], 3), hook_between=hook[1],
             contacts=[[*k, round(v, 3)] for k, v in pairs.items()], ok=False if pairs else None if open_ or r["note"] else True, note="; ".join(filter(None, ("hook bends" if hooks else "", r["note"], *open_))))
    if hooks and s.get("ok") is False and s.get("worst_overlap_mm3") is not None:                       # the old build tested this with the hook bent, here that shape is not known
        r["note"] += f"; the file records a snag of {s['worst_overlap_mm3']} mm3 with the hook bent"
    if r["not_tested"]:
        r["note"] = "; ".join(filter(None, (r["note"], "parts without a usable solid")))
        r["ok"] = False if pairs else None
    return r


def replay_step(model, i):
    """One step as a dict. ok: True, False, or None = not tested (reason in 'note'). worst_mm3 is without bending hooks and without the overlap at rest. against: number of solids that stand there.
    left_out: {solid the own 'against' of the step does not name although it is mounted by the order: overlap on the way, mm3}; it does not change ok."""
    r, *plan = _plan(model, i)
    tries, s = _tries(model, i, r, *plan), _both(model.order["order"][i], model.parts)
    return _answer(model, i, r, tries, [{(a, b): _along(model.solids[a], model.solids[b], P, _give(s, a, b)) for (a, b), P in places.items()} for _, _, places, _ in tries])


def replay(model, engine=None):
    """All steps in the order of the file. Empty if the module has no build-order.json (named in model.missing).
    With an Engine of the same model the pairs run in its workers and are remembered: a changed part brings back only its own pairs."""
    n = len((model.order or {}).get("order", []))
    return [replay_step(model, i) for i in range(n)] if engine is None else _replayed(engine, [(model, i) for i in range(n)])


def _replayed(engine, steps, enough=None):
    """The rows of these steps, each (model, index); the models may differ in their order, not in their parts. enough: see _along()"""
    plans, jobs, keys = [_plan(*x) for x in steps], {}, []
    tries = [_tries(*x, *p) for x, p in zip(steps, plans)]
    for (model, i), step in zip(steps, tries):
        s = _both(model.order["order"][i], model.parts)
        keys.append([{} for _ in step])
        for mine, (_, _, places, _) in zip(keys[-1], step):
            for (a, b), P in places.items():
                job = dict(a=engine.shape[a], b=engine.shape[b], places=np.round(P, 9).tolist(), give=_give(s, a, b), enough=enough)
                mine[a, b] = k = hashlib.blake2b(json.dumps(["along", job, _version()]).encode(), digest_size=16).digest()
                jobs[k] = job
    cost = lambda j: -len(j["places"]) * sum(_triangles(engine, j[s]) for s in "ab")
    met, _ = engine.run(along_run, dict(sorted(jobs.items(), key=lambda x: cost(x[1]))))
    return [_answer(*x, p[0], t, [{pair: met[k] for pair, k in of.items()} for of in ks]) for x, p, t, ks in zip(steps, plans, tries, keys)]


def together(model, engine):
    """[(index of the step, solids that stay together, (inner, outer) if one of them is shut in another one)] for steps that bring several new parts at once, if these do not come apart one after the other,
    each on a straight way, by the rules of a step: its pose, its press fits and its hooks. Coming apart is going together backwards. Only a closed hollow proves that nobody can do it: what straight ways
    do not part may still go together with a turn."""
    order, parts, out = model.order["order"], model.parts, []
    for i, s in enumerate(order):
        old = {n for x in order[:i] for n in x["parts"]}
        left = {n for n in _moved(s, parts, alone(order, parts)) if n not in old and n.removeprefix("R_") not in old and n in model.solids}
        enough = limit(model.order) + max((_rest(model, *p) for p in _both(s, parts).get("press_fit") or [] if all(n in model.solids for n in p)), default=0)      # as in _verdict()
        way, asked = direction(model, s["way_out_world"]) if s.get("way_out_world") else np.array((0, 0, 1.)), 0
        ways = [way, -way], [*np.eye(3), *-np.eye(3), *(v for a in _axes(model) for v in (a, -a))], [np.array(v) / np.linalg.norm(v) for v in itertools.product((-1, 0, 1), repeat=3) if np.abs(v).sum() > 1]
        while len({_part(n, parts) for n in left}) > 1 and asked < len(ways):
            mine = sorted(n for n in left if n in parts or n[2:] not in left)
            tries = [(n, _off_alone(model, s, n, left, d)) for n in mine[len(left) == 2:] for d in np.unique(np.round(ways[asked], 9), axis=0)]                      # of two parts one is enough, every way is asked forth and back
            free = {n for (n, _), x in zip(tries, _replayed(engine, [(m, 0) for _, m in tries], enough)) if x["ok"]}
            left -= free | {_right(n, parts) for n in free}
            asked = 0 if free else asked + 1
        if len({_part(n, parts) for n in left}) > 1:
            G = model.solids
            out.append((i, sorted(left), next(((a, b) for a, b in itertools.permutations(sorted(left), 2) if _shut_in(G[a], G[b])), None)))
    return out


def _off_alone(model, s, n, group, d):
    """The model with one step only: n leaves the others of the group along d"""
    names = {"R_" + p if side else p for p in model.parts for side in (0, 1)}
    step = {**{k: s[k] for k in ("step", "pose_deg", "press_fit", "snap") if k in s}, "parts": [n], "against": sorted(group - {n}), "way_out_world": d.tolist()}
    return Model(model.root, model.cache, model.parts, model.solids, model.kin, dict(order=[step], parts_not_placed=sorted(names - group)), model.missing)


def _shut_in(a, b):
    """Does a lie in a closed hollow of b? Then no motion at all brings it out."""
    lo, hi = _bb(b)
    if (_bb(a)[0] < lo).any() or (_bb(a)[1] > hi).any():
        return False
    outside = max((Manifold.cube(tuple((hi - lo + 2).tolist())).translate(tuple((lo - 1).tolist())) - b).decompose(), key=lambda g: np.prod(np.subtract(*reversed(_bb(g)))))
    return (a ^ outside).volume() < 1e-6


def _triangles(engine, shape):
    return engine._own(tuple(shape)).num_tri()


@functools.cache
def _version():
    return [importlib.metadata.version("manifold3d"), hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()]


def job(model, i):
    """Picklable: ex.map(run, [job(model, i) for i in range(steps)]) in a pool with initializer=escape.low_priority. run returns the same dict as replay_step."""
    return source(model), tuple(p.sha for p in model.parts.values()), i


def run(a):
    return replay_step(load(*a[:2]), a[2])

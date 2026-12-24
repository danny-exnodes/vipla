"""Replay of build-order.json: every step moves its parts out along the way in the file, against what is mounted at that moment. Rigid shapes, hooks as printed:
a computer estimate, not a print test.

Fields used of a step: parts; way_out_world (straight, mm) or path (4x4 matrices from the mounted place until the parts are clear; places far apart are joined); press_fit (pairs whose crush
ribs rub on the way); pose_deg ({joint: angle} of the left leg, or of a module without sides, while the step is done; the way is then the way in that pose);
snap (hooks that bend by bend_mm: overlap that a shift of that size across the way clears is given apart as hook_mm3 and does not fail the step); against (solids that stand there).
Only overlap beyond that of the finished module counts: what overlaps at rest is the business of the static check.
Without 'against' the obstacles are worked out by obstacles(), or read from order_against.json for steps of the old lower body, whose file does not tell."""
import functools
import hashlib
import importlib.metadata
import json
import pathlib

import numpy as np
from manifold3d import Manifold
from scipy.spatial.transform import Rotation

from .escape import load, source
from .kin import Mechanism, NoSolution
from .pairs import _solid

LIMIT = 0.05                                                 # mm3, as in the file, if it names no limit_mm3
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
    tests = dict(
        way_out_world=lambda v: isinstance(v, list) and len(v) == 3 and all(map(number, v)) and np.linalg.norm(v) > 1e-6,
        snap=lambda v: isinstance(v, list) and all(isinstance(h, dict) and isinstance(h.get("part"), str) and all(h.get(k) is None or number(h[k]) for k in ("bend_mm", "strain_percent"))
                                                   and (h.get("overlap_between") is None or isinstance(h["overlap_between"], list) and all(map(names, h["overlap_between"]))) for h in v),
        press_fit=lambda v: isinstance(v, list) and all(map(names, v)), against=names, pose_deg=lambda v: isinstance(v, dict) and all(map(number, v.values())), worst_overlap_mm3=number)
    steps, faults = [], []
    for i, s in enumerate(order.get("order", []), 1):
        good = {k: v for k, v in s.items() if k not in tests or not v or tests[k](v)} if isinstance(s, dict) else {}
        good["step"], good["parts"] = good["step"] if isinstance(good.get("step"), str) else "", good["parts"] if names(good.get("parts")) else []
        bad = [k for k in ("step", "parts") if not good[k]] + [k for k in s if k not in good] if isinstance(s, dict) else ["step"]
        faults += [f"step {i} '{good['step']}': {k} is missing or cannot be read" for k in dict.fromkeys(bad)]
        steps.append(good)
    return ({**order, "order": steps} if faults else order), faults


def _group(order, i):
    """Index of the first later step that moves all parts of step i as one piece of a larger group, or None: then step i mounts them on the module itself.
    A step that also moves parts of another unit (parts that were mounted together with something it leaves behind) does not count, except for work on the bench."""
    me, bench = set(order[i]["parts"]), "(bench)" in order[i]["step"]
    for j in range(i + 1, len(order)):
        if me < set(order[j]["parts"]) and (bench or not _others(order, i, j)):
            return j
    return None


def _others(order, i, j):
    """Parts of group j that belong to another unit at the time of step i."""
    group = set(order[j]["parts"])
    return {n for s in order[:i] if set(s["parts"]) - group for n in s["parts"]} & group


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
    A = [np.array(q["axis"], float) for q in k.get("joints", {}).values()] + [v for F in k.get("frames", {}).values() if isinstance(F, list) for v in np.array(F, float)[:3, :3].T]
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


def _rest(G, a, b):
    return float((G[a] ^ G[b]).volume())


def _plan(model, i):
    """-> (row of the step, moved parts, obstacles, their boxes, path). Path None: nothing to move, the reason is in 'note'."""
    order, s = model.order["order"], model.order["order"][i]
    G, skip = model.solids, set(model.order.get("parts_not_placed", []))
    r = dict(step=s["step"], group=s.get("group", ""), parts=s["parts"], ok=None, worst_mm3=None, between=None, at_mm=None, hook_mm3=0.0, hook_between=None, contacts=[],
             snap=bool(s.get("snap")), note="", against_listed=False, recorded_mm3=s.get("worst_overlap_mm3"), recorded_ok=s.get("ok"), against=0, not_tested=[], path=None)
    if not s.get("way_out_world") and not s.get("path"):
        r["note"] = "path not in the file"
        return r, [], [], {}, None
    try:
        T = _posed(model, s)
    except (ValueError, NoSolution) as e:
        r["note"] = f"pose of the step cannot be set: {e}"
        return r, [], [], {}, None
    against = s.get("against")
    if against is None and (against := listed(s, model.parts)) is not None:
        r["against_listed"] = True
    if against is not None:
        fixed = [n for n in against if n not in s["parts"]]
    else:
        fixed = [n for n in obstacles(order, i, model.parts) if n not in skip]
        if any(model.parts[n].copies == 1 for n in [*fixed, *s["parts"]] if n in model.parts):      # at the middle of the robot the right half stands there too
            fixed += ["R_" + n for n in [*fixed, *s["parts"]] if n in model.parts and model.parts[n].copies == 2]
    r["not_tested"] = sorted(n for n in [*fixed, *s["parts"]] if n not in G)
    mine, them = [n for n in s["parts"] if n in G], [n for n in fixed if n in G]
    if not mine:
        r["note"] = "no usable solid"
        return r, [], [], {}, None
    B = {n: _bb(G[n].transform(T[model.body_of(n)][:3]) if T else G[n]) for n in [*mine, *them]}
    boxes = [B[n] for n in mine], [B[n] for n in them]
    if not s.get("path"):
        return r, mine, them, B, _way(direction(model, s["way_out_world"]), *boxes)
    try:
        path, r["note"] = _path(s["path"], *boxes)
    except ValueError as e:
        r["note"] = str(e)
        return r, [], [], {}, None
    return r, mine, them, B, path


def _posed(model, s):
    """{body: 4x4} for a step that is done with bent joints, or None for the straight pose."""
    if s.get("cranks_deg"):
        raise ValueError("cranks_deg, a crank turned while its rod is off, is not supported")
    if not any((s.get("pose_deg") or {}).values()):
        return None
    if not model.kin:
        raise ValueError("no kinematics.json")
    m = Mechanism(model.kin)
    return m.pose({j if j in m.joints else "L." + j: v for j, v in s["pose_deg"].items()})


def _meetings(model, i, mine, them, B, path):
    """({(moved, obstacle): places on the path where their boxes meet}, {the same: shift of these places in mm}); after a turn the box of the corners is used, which is never too small."""
    P, T = np.array(path), _posed(model, model.order["order"][i])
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


def _along(a, b, places, give=None):
    """Moved solid a against b: largest overlap on the way and at which place, overlap at rest, and whether they touch at rest.
    give (mm): how far a hook of this pair gives way. 'solid' is then the largest overlap that such a hook does not explain, None if there is none, and 'solid_at' its place."""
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
    return _along(_solid(tuple(job["a"]), cache), _solid(tuple(job["b"]), cache), job["places"], job["give"])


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
    s, G = model.order["order"][i], model.solids
    press = {p: _rest(G, *p) for p in {frozenset(p) for p in s.get("press_fit", [])} if all(n in G for n in p)}
    ribs = max(press.values(), default=0.0)                  # ribs that end in one part may rub as much in another one on their way
    hooks, limit = s.get("snap") or [], model.order.get("limit_mm3", LIMIT)
    worst, hook, pairs, open_ = (0.0, None, None), (0.0, None), {}, []
    for (a, b), m in met.items():
        if m["most"] <= 0:
            continue
        pair, v = frozenset((a, b)), m["most"] - m["rest"]
        at = m["at"]
        H = _hooks(s, a, b)
        if H and (m["touch"] or any(h.get("overlap_between") for h in H)):       # unless the file names the pair, a hook only bends against a part it touches in its place
            if m["solid"] is None:
                if v > limit and _give(s, a, b) is None:
                    open_.append(f"{a} x {b}: overlap of {v:.3f} mm3 on the way, and bend_mm of the hook is not given")
                if v > hook[0]:
                    hook = (v, [a, b])
                continue
            v, at = m["solid"] - m["rest"], m["solid_at"]    # more than the hook can give way: a collision like any other
        if v > worst[0]:
            worst = (v, [a, b], far[a, b][at])
        if v > limit + (ribs if pair in press else 0):
            pairs[a, b] = v
    r.update(path=path, against=len(them), worst_mm3=round(worst[0], 3), between=worst[1], at_mm=worst[2] and round(worst[2], 1), hook_mm3=round(hook[0], 3), hook_between=hook[1],
             contacts=[[*k, round(v, 3)] for k, v in pairs.items()], ok=False if pairs else None if open_ or r["note"] else True, note="; ".join(filter(None, ("hook bends" if hooks else "", r["note"], *open_))))
    if hooks and s.get("ok") is False:                       # the old build tested this with the hook bent, here that shape is not known
        r["note"] += f"; the file records a snag of {s['worst_overlap_mm3']} mm3 with the hook bent"
    if r["not_tested"]:
        r["note"] = "; ".join(filter(None, (r["note"], "parts without a usable solid")))
        r["ok"] = False if pairs else None
    return r


def replay_step(model, i):
    """One step as a dict. ok: True, False, or None = not tested (reason in 'note'). worst_mm3 is without bending hooks and without the overlap at rest."""
    r, mine, them, B, path = _plan(model, i)
    if path is None:
        return r
    places, far = _meetings(model, i, mine, them, B, path)
    return _verdict(model, i, r, path, them, {(a, b): _along(model.solids[a], model.solids[b], P, _give(model.order["order"][i], a, b)) for (a, b), P in places.items()}, far)


def replay(model, engine=None):
    """All steps in the order of the file. Empty if the module has no build-order.json (named in model.missing).
    With an Engine of the same model the pairs run in its workers and are remembered: a changed part brings back only its own pairs."""
    n = len((model.order or {}).get("order", []))
    if engine is None:
        return [replay_step(model, i) for i in range(n)]
    plans, jobs, keys, shifts = [_plan(model, i) for i in range(n)], {}, {}, {}
    for i, (r, mine, them, B, path) in enumerate(plans):
        places, shifts[i] = _meetings(model, i, mine, them, B, path) if path is not None else ({}, {})
        for (a, b), P in places.items():
            job = dict(a=engine.shape[a], b=engine.shape[b], places=np.round(P, 9).tolist(), give=_give(model.order["order"][i], a, b))
            keys[i, a, b] = k = hashlib.blake2b(json.dumps(["along", job, _version()]).encode(), digest_size=16).digest()
            jobs[k] = job
    cost = lambda j: -len(j["places"]) * sum(_triangles(engine, j[s]) for s in "ab")
    met, _ = engine.run(along_run, dict(sorted(jobs.items(), key=lambda x: cost(x[1]))))
    return [r if path is None else _verdict(model, i, r, path, them, {(a, b): met[keys[i, a, b]] for a in mine for b in them if (i, a, b) in keys}, shifts[i]) for i, (r, mine, them, B, path) in enumerate(plans)]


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

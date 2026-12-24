"""Checks of a whole module: overlaps at rest, contacts in motion, narrow gaps, forbidden words, and one report of all of them."""
import hashlib
import itertools
import json
import re
import time
import unicodedata

import numpy as np

from . import escape as leave, load as weight, order as build
from .joints import STRAIN_LIMIT
from .kin import RODS, NoSolution
from .model import Model

LIMIT = 0.05                                                 # mm3; what a pose may add to the straight pose, and what a rest overlap may exceed its record by
REST = 1e-3                                                  # mm3, smaller overlaps at rest are not listed
SHRUNK = 0.5                                                 # a press fit with less than this share of its recorded volume is not the one that was recorded
MOVING_GAP = 0.3                                             # mm, wanted between moving parts
STEP = 5                                                     # degrees between poses where nothing finer is asked for
NOTE = "chưa in thử"                                         # every number here is a computer estimate

FACET = 0.01                                                 # mm; see round_seat
NEAR_REST = (1, 2, 3, 4)                                     # degrees either side of rest: a catch or a tight seat lies there and steps of 5 jump over it
CATCH_STEP = 0.25                                            # degrees inside the range of a declared catch
SNAG = 0.27                                                  # mm3; a snag the build order itself records is a remark up to here, above it a problem
HELD = 1.0                                                   # mm; a part that cannot get this far against the frame alone is held by it
UNITS = 400                                                  # armour parts and groups of them that are searched for a way out at most

WORDS = [(w, re.compile(rf"\b(?:{p})\b", re.IGNORECASE)) for w, p in [
    ("screw", r"\w*screw\w*"), ("bolt", r"\w*bolt(?:s|ed|ing)?\d*"), ("nut", r"(?!(?:do|dough|wal|pea|coco|chest|butter|hazel)nuts?\b)\w*nuts?\d*"), ("thread", r"\w*thread\w*"),
    ("tapped hole", r"self[ -]?tapp\w*|tapp(?:ed|ing) (?:hole|bore)s?"), ("insert for screws", r"helicoils?|heat[ -]?set"), ("glue", r"\w*glu(?:e\w*|ing)"), ("adhesive", r"adhesives?"), ("epoxy", r"epoxy"),
    ("cyanoacrylate", r"cyanoacrylate\w*"), ("loctite", r"loctite"), ("cement", r"cement(?:s|ed)?"), ("vít", r"vít\d*|(?:bat|oc|con|dinh) vit"), ("ốc", r"ốc\d*|oc(?= vit)"), ("ren", r"ren"), ("keo", r"keo"), ("dán", r"dán"),
    ("băng dính", r"băng dính"), ("bu lông", r"bu[ -]?l[ôo]ng"), ("tán", r"(?<!phân )tán"), ("êcu", r"ê[ -]?cu"), (None, r"M ?\d+(?:[.,]\d+)?(?: ?[x×] ?\d+(?:[.,]\d+)?)?")]]


# ------------------------------------------------------------------ straight pose
def recorded(model):
    """Rest overlaps this module has on record: ({pair: mm3 or None}, those of them that are press fits). Sources: "press_fits" [[a, b, mm3?], ...] in manifest.json, and "static" of check.json."""
    out, press = {}, set()
    def add(rows, pressed):
        for a, b, *v in rows:
            pair, v = {a, b}, v[0] if v and isinstance(v[0], (int, float)) else None
            other = {"R_" + n if n in model.parts and model.parts[n].copies == 2 else n.removeprefix("R_") for n in pair}
            for p in (pair, other):
                out[frozenset(p)] = v
                if pressed:
                    press.add(frozenset(p))
    add(json.loads((model.root / "manifest.json").read_text(encoding="utf-8")).get("press_fits", []), True)
    f = model.root / "check.json"
    if f.exists():
        s = json.loads(f.read_text(encoding="utf-8")).get("static", {})
        add(s.get("press_fits", []), True)
        add(s.get("overlaps", []), False)
    return out, press


def static(engine):
    """Every overlap of the straight pose by name. state: "on record", "grown", "not on record", "small" (up to LIMIT and not on record) or "not mounted".
    A press fit on record that is not there any more holds nothing: "gone", or "shrunk" below SHRUNK of its record. "record gone", "record shrunk": the same for an overlap that is not recorded as
    a press fit. "no solid": a part of the record cannot be tested."""
    m = engine.model
    (rec, press), off, out = recorded(m), set((m.order or {}).get("parts_not_placed", [])), []
    for c in engine.pose_contacts({}):
        if c.mm3 <= REST:
            continue
        pair = frozenset((c.a, c.b))
        if off & {n.removeprefix("R_") for n in pair}:
            state = "not mounted"
        elif pair in rec:
            state = "on record" if rec[pair] is None or c.mm3 <= rec[pair] * 1.02 + LIMIT else "grown"
        else:
            state = "not on record" if c.mm3 > LIMIT else "small"
        out.append(dict(a=c.a, b=c.b, mm3=round(c.mm3, 4), state=state, moving=m.body_of(c.a) != m.body_of(c.b)))
    now = {frozenset((r["a"], r["b"])): r["mm3"] for r in out}
    for pair, was in rec.items():
        if len(pair) != 2 or off & {n.removeprefix("R_") for n in pair}:
            continue
        v, (a, b) = now.get(pair, 0.0), sorted(pair)
        state = "no solid" if not pair <= set(m.solids) else "gone" if v <= REST and (was is None or was > REST) else "shrunk" if was and v < SHRUNK * was else ""
        if state:
            state = state if pair in press or state == "no solid" else "record " + state
            out = [r for r in out if {r["a"], r["b"]} != pair] + [dict(a=a, b=b, mm3=v, state=state, recorded_mm3=was, moving=False)]
    return sorted(out, key=lambda r: -r["mm3"])


def gaps(engine):
    """Pairs of different bodies nearer than MOVING_GAP in the straight pose. Bearings belong here too, so this is a list to read, not a fault."""
    body = engine.model.body_of
    rows = [dict(a=c.a, b=c.b, gap_mm=round(c.gap_mm, 3)) for c in engine.pose_contacts({}, MOVING_GAP) if c.mm3 == 0 and body(c.a) != body(c.b)]
    return sorted(rows, key=lambda r: r["gap_mm"])


# ------------------------------------------------------------------ motion
def around(v, grid):
    """The entries of a sorted table on both sides of v"""
    low, high = [g for g in grid if g <= v], [g for g in grid if g >= v]
    return {low[-1] if low else grid[0], high[0] if high else grid[-1]}


def lifted(mech, q):
    """The pose with each joint raised to what 'least_angle' of kinematics.json asks for, e.g. the arm rolled outward by its forward angle; between two entries the larger one."""
    out = dict(q)
    for t in mech.kin.get("least_angle", []):
        row = dict(zip(t["at"], t["least"], strict=True))
        for j in [j for j in mech.joints if j.split(".")[-1] == t["joint"]]:
            by = j.removesuffix(t["joint"]) + t["against"]
            v = q.get(by if by in mech.joints else t["against"], 0)
            if (least := max(row[a] for a in around(v, sorted(row)))) > out.get(j, 0):
                out[j] = least
    return out


def box_of(mech, a, side):
    """{joint with side: (low, high)} of one entry of 'avoid' in kinematics.json"""
    return {side + n if side + n in mech.joints else n: tuple(ends) for n, ends in a["pose"].items()}


def beside(mech, q, tries=6):
    """[q], or if q lies in a box of 'avoid' (poses the software keeps out of) the nearest poses outside: the joint named last in the box goes 1 degree past either end, as far as its range allows.
    A joint this module does not have counts as straight. Both arms move alike if both are in the box."""
    for a in mech.kin.get("avoid", []):
        last = [list(box)[-1] for box in (box_of(mech, a, s) for s in ("L.", "R.")) if all(lo <= q.get(j, 0) <= hi for j, (lo, hi) in box.items())]
        if last:
            lo, hi = list(a["pose"].values())[-1]
            use = [v for v in (lo - 1, hi + 1) if tries and all(j in mech.joints and mech.joints[j][0] <= v <= mech.joints[j][1] for j in last)]
            return [p for v in use for p in beside(mech, {**q, **dict.fromkeys(last, v)}, tries - 1)]
    return [q]


def box_borders(mech, level):
    """Poses in the boxes of 'avoid', both sides alike; beside() moves them just outside, so the check shows if a box is large enough. quick: its middle; full: also the ends of all its joints but the last."""
    out = []
    for a in mech.kin.get("avoid", []):
        L, R = box_of(mech, a, "L."), box_of(mech, a, "R.")
        if set(L) <= set(mech.joints):
            *first, last = [(lo, (lo + hi) / 2, hi) if level == "full" else ((lo + hi) / 2,) for lo, hi in L.values()]
            for v in itertools.product(*first, last[len(last) // 2:][:1]):
                out.append({**dict(zip(L, v)), **dict(zip(R, v))})
    return out


def upper_poses(J, level):
    """Combined poses of waist, neck and arms. A row asks for its joints all to be there; the numbers are shares of the range: -1 = lower end, 0 = straight, 1 = upper end."""
    ends, three, fine = (-1, 1), (-1, 0, 1), (-1, -0.5, 0, 0.25, 0.5, 0.75, 1)
    rows = [("LR", dict(shoulder_pitch=(-1, 0.5, 1), shoulder_roll=(0, 0.5, 1))), ("LR", dict(shoulder_pitch=(0, 1), elbow=ends)), ("LR", dict(elbow=ends, wrist=ends)),
            ("LR", dict(waist_yaw=ends, crunch=ends)), ("L", dict(waist_yaw=ends, crunch=ends, shoulder_pitch=ends)), ("R", dict(waist_yaw=ends, crunch=ends, shoulder_pitch=ends)),
            ("LR", dict(waist_yaw=ends, crunch=ends, shoulder_pitch=(0, 1), elbow=ends)), ("LR", dict(neck_yaw=three, neck_pitch=ends)), ("LR", dict(neck_yaw=ends, shoulder_roll=(1,))),
            ("LR", dict(hip_pitch=(1,), crunch=ends, shoulder_pitch=(0, 0.5), elbow=ends)), ("LR", dict(hip_pitch=(-1, 1), hip_roll=(1,), shoulder_roll=(0,)))]
    if level == "full":
        rows += [("LR", dict(shoulder_pitch=fine, shoulder_roll=fine[2:], elbow=three)), ("LR", dict(arm_twist=three, elbow=fine, wrist=three)), ("LR", dict(shoulder_pitch=(0, 1), arm_twist=three, elbow=three)),
                 *((s, dict(waist_yaw=fine, crunch=three, shoulder_pitch=three, elbow=three)) for s in ("L", "R", "LR")), ("LR", dict(neck_yaw=fine, neck_pitch=fine, crunch=three)),
                 ("LR", dict(neck_yaw=fine, neck_pitch=three, shoulder_pitch=(0, 1), shoulder_roll=(0, 1))), ("LR", dict(hip_pitch=(1,), waist_yaw=three, crunch=three, shoulder_pitch=(-1, 0, 0.5), elbow=three))]
    out = []
    for sides, axes in rows:
        names = {n: [k for k in (n, *(f"{s}.{n}" for s in sides)) if k in J] for n in axes}
        if not all(names.values()):
            continue
        for shares in itertools.product(*axes.values()):
            out.append({k: J[k][0] * -x if x < 0 else J[k][1] * x for n, x in zip(axes, shares) for k in names[n]})
    return out


def smallest_roll(kin, knee, pitch):
    """Table both_knees_alike: smallest outward roll of both hips when both knees bend alike; between two entries the larger one. None = no such rule."""
    t = (kin or {}).get("both_knees_alike")
    if not t:
        return None
    knees, P = {float(k): row for k, row in t["smallest_roll"].items()}, t["hip_pitch"]
    if knee < min(knees):                                    # the table starts at the largest knee angle that is still free
        return None
    return max(knees[k][P.index(p)] for k in around(knee, sorted(knees)) for p in around(pitch, P))


def needed_roll(kin, q):
    """Smallest outward roll of both hips at the pose q, or None if the module asks for none. Its table speaks of legs that bend alike, but unequal legs meet as well. For them the larger value of
    the two legs is taken, and a knee bent more than half as far as the table starts counts as bent. poses() goes along this border, so the full check shows if that is enough."""
    t = (kin or {}).get("both_knees_alike")
    if not t:
        return None
    knee, start = [q.get(f"{s}.knee", 0) for s in "LR"], min(map(float, t["smallest_roll"]))
    if max(knee) < start or min(knee) <= start / 2:
        return None
    return max(smallest_roll(kin, max(k, start), q.get(f"{s}.hip_pitch", 0)) for s, k in zip("LR", knee))


def forbidden(kin, q):
    r = needed_roll(kin, q)
    return r is not None and min(q.get(f"{s}.hip_roll", 0) for s in "LR") < r


def steps(lo, hi, step):
    out, i = [], 0
    while lo + i * step < hi:
        out.append(lo + i * step)
        i += 1
    return out + [hi]


def poses(mech, level):
    """-> (poses to test, poses left out because the module forbids them)"""
    J, out = mech.joints, []
    for j, (lo, hi) in J.items():
        out += [{j: v} for v in (lo, (lo + hi) / 2, hi)]
        out += [{j: v} for a in NEAR_REST for v in (-a, a) if lo <= v <= hi]
    for c in catches(mech):
        n = int(np.ceil(abs(c["until"]) / CATCH_STEP)) + 2     # two steps beyond the end: there the catch must be over
        out += [{c["joint"]: v} for v in np.copysign(np.arange(1, n + 1) * CATCH_STEP, c["until"]).tolist() if J[c["joint"]][0] <= v <= J[c["joint"]][1]]
    named = lambda s, **v: {f"{s}.{j}": x for j, x in v.items()}
    has = lambda *names: all(f"{s}.{j}" in J for s in "LR" for j in names)
    if has("knee", "hip_roll", "hip_pitch"):
        r = smallest_roll(mech.kin, 90, 0) or 0
        out.append({**named("L", knee=90, hip_roll=r), **named("R", knee=90, hip_roll=r)})
    if has("hip_pitch"):
        out += [{f"{a}.hip_pitch": 45, f"{b}.hip_pitch": -10} for a, b in ("LR", "RL")]
    if level == "full":
        for j, (lo, hi) in J.items():
            out += [{j: v} for v in steps(lo, hi, 1 if j.endswith("knee") else STEP)]
        if has("knee", "hip_roll", "hip_pitch"):             # two legs in different poses, the hips rolled inward as far as the module allows it
            (k0, k1), (p0, p1), (r0, r1) = (J["L." + j] for j in ("knee", "hip_pitch", "hip_roll"))
            knees, pitches = sorted({max(k0, 0), *(k1 * t for t in (1 / 6, 0.32, 1 / 2, 2 / 3, 5 / 6, 1))}), sorted({p0, max(p0, 0), *(p1 * t for t in (2 / 9, 5 / 9, 1))})
            for (a, b), p, q in itertools.product(itertools.combinations_with_replacement(knees, 2), pitches, pitches):
                pose = {**named("L", knee=b, hip_pitch=p), **named("R", knee=a, hip_pitch=q)}
                r = needed_roll(mech.kin, pose)
                r = r0 if r is None else min(max(r0, r), r1)
                out.append({**pose, "L.hip_roll": r, "R.hip_roll": r})
        for knee in (0, 90):
            if has("knee", "hip_roll", "hip_pitch"):
                for p, r in itertools.product(range(-10, 46, 5), range(-5, 21, 5)):
                    one = [named(s, hip_pitch=p, hip_roll=r, knee=knee) for s in "LR"]
                    out += [{**one[0], **one[1]}, *one]
            if has("knee", "ankle_pitch", "ankle_roll"):
                out += [named(s, knee=knee, ankle_pitch=p, ankle_roll=r) for s in "LR" for p in J[s + ".ankle_pitch"] for r in J[s + ".ankle_roll"]]
    seen, use, left_out = set(), [], []
    for q in out + upper_poses(J, level) + box_borders(mech, level):
        free = lifted(mech, q)
        near = [p for p in beside(mech, free) if p == free or lifted(mech, p) == p]
        if near != [q]:
            left_out.append(q)
        for q in near:
            q = {j: v for j, v in q.items() if v}
            k = tuple(sorted(q.items()))
            if q and k not in seen:
                seen.add(k)
                (left_out if forbidden(mech.kin, q) else use).append(q)
    return use, left_out


def catches(mech):
    """Optional key 'catch' of a joint in kinematics.json: {"parts": [a, b], "until_deg", "bend_mm", "strain_percent"}. Between 0 and until_deg the hook as printed overlaps the other part,
    because it has to bend. -> [{joint, pair, until, strain}] with side."""
    out = []
    for n, d in mech.kin.get("joints", {}).items():
        c = d.get("catch")
        if not c:
            continue
        for j in [j for j in mech.joints if j.split(".")[-1] == n]:
            out.append(dict(joint=j, parts=c["parts"], until=float(c["until_deg"]), strain=c.get("strain_percent"), bend=c.get("bend_mm")))
    return out


def excess(engine, qs):
    """Contacts beyond the straight pose, more than LIMIT: [(Contact, added mm3)]
    If a pair that overlaps at rest has moved, only overlap that lies in the same place of both parts is taken off, as in a horn that turns on its servo. Overlap in another place is new."""
    rest, G, known, out = {(c.a, c.b): c.mm3 for c in engine.pose_contacts({})}, engine.model.solids, {}, []
    for c in engine.sweep(qs):
        v = rest.get((c.a, c.b), 0.0)
        if c.mm3 <= LIMIT:
            continue
        if v > 0 and engine.model.body_of(c.a) != engine.model.body_of(c.b):
            T = engine.transforms(c.q)
            M = np.linalg.inv(T[engine.model.body_of(c.a)]) @ T[engine.model.body_of(c.b)]
            k = c.a, c.b, (np.round(M, 6) + 0.0).tobytes()
            if k not in known:
                same = G[c.a] ^ G[c.b]
                known[k] = v if np.allclose(M, np.eye(4), atol=1e-9) else float((same ^ same.transform(M[:3])).volume())
            v = known[k]
        if c.mm3 - v > LIMIT:
            out.append((c, c.mm3 - v))
    return out


def round_seat(engine, c):
    """True if the overlap is only the corners of two polygons: a drawn circle of 48 sides, turned in a bore of the same radius, reaches 0.004 mm into it, the real circles do not.
    Condition: the two bodies only turn about one axis against each other, and the whole overlap lies in a cylinder wall round that axis thinner than FACET."""
    m, T = engine.model, engine.transforms(c.q)
    R = np.linalg.inv(T[m.body_of(c.a)]) @ T[m.body_of(c.b)]
    d = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if (n := np.linalg.norm(d)) < 1e-6:
        return False
    d /= n
    if abs(R[:3, 3] @ d) > 1e-6:                             # it also slides along the axis
        return False
    p = np.linalg.lstsq(np.eye(3) - R[:3, :3], R[:3, 3], rcond=None)[0]                  # a point on the axis
    V = np.asarray((m.solids[c.a] ^ m.solids[c.b].transform(R[:3])).to_mesh().vert_properties, float)[:, :3] - p
    r = np.linalg.norm(V - np.outer(V @ d, d), axis=1)
    return bool(len(r)) and float(r.max() - r.min()) < FACET


def motion(engine, level="quick"):
    """Contacts at the poses of `level`, one row per pair with its worst pose."""
    use, left_out = poses(engine.mech, level) if engine.mech else ([], [])
    ok, stuck = [], []
    for q in use:
        try:
            engine.transforms(q)
            ok.append(q)
        except NoSolution as e:
            stuck.append(dict(q=q, why=str(e)))
    worst, seats, declared, parts = {}, {}, catches(engine.mech) if engine.mech else [], engine.model.parts
    for c in declared:                                       # on the right the mirrored parts
        c["pair"] = frozenset("R_" + n if c["joint"].startswith("R.") and n in parts and parts[n].copies == 2 else n for n in c["parts"])
    bends = {(c["joint"], c["pair"]): dict(joint=c["joint"], parts=sorted(c["pair"]), until_deg=c["until"], strain_percent=c["strain"], bend_mm=c["bend"], most_mm3=0.0) for c in declared}
    for c, more in excess(engine, ok):
        hook = next((h for h in declared if h["until"] and h["pair"] == {c.a, c.b} and 0 < c.q.get(h["joint"], 0) / h["until"] <= 1 + 1e-9), None)
        if hook:
            b = bends[hook["joint"], hook["pair"]]
            b["most_mm3"] = max(b["most_mm3"], round(more, 4))
            continue
        if round_seat(engine, c):
            seats[c.a, c.b] = max(seats.get((c.a, c.b), 0), round(more, 4))
            continue
        r = worst.setdefault((c.a, c.b), dict(a=c.a, b=c.b, added_mm3=0.0, q=None, poses=0))
        r["poses"] += 1
        if more > r["added_mm3"]:
            r.update(added_mm3=round(more, 4), q=c.q)
    return dict(poses=len(ok), forbidden_poses=len(left_out), no_solution=stuck, hook_bends=list(bends.values()), round_seats=[dict(a=a, b=b, mm3=v) for (a, b), v in seats.items()], contacts=sorted(worst.values(), key=lambda r: -r["added_mm3"]))


def least_table(engine, joint, against, step=10):
    """[(angle of `against`, smallest free angle of `joint` from 0 upward, end of that free range, {angle: contacts})]; steps of 5 degrees, both sides alike, all other joints straight."""
    J = engine.mech.joints
    by, to = ([j for j in J if j.split(".")[-1] == n] for n in (against, joint))
    if not by or not to:
        raise ValueError(f"no joint {joint} or {against} with limits")
    A, R = sorted({0, *steps(*J[by[0]], step)}), [v for v in steps(0, J[to[0]][1], STEP)]
    hit = {}
    for c, mm3 in excess(engine, [{**dict.fromkeys(by, a), **dict.fromkeys(to, r)} for a in A for r in R]):
        if not round_seat(engine, c):
            hit.setdefault((c.q[by[0]], c.q[to[0]]), []).append(f"{c.a} x {c.b} {mm3:.2f} mm3")
    out = []
    for a in A:
        free = [r for r in R if (a, r) not in hit]
        end = next((r for r in R if free and r > free[0] and (a, r) in hit), None)
        out.append((a, free[0] if free else None, max((r for r in free if end is None or r < end), default=None), {r: hit[a, r] for r in R if (a, r) in hit}))
    return out


def catch_faults(rows):
    out = []
    for b in rows:
        who = f"catch of joint {b['joint']}, {' x '.join(b['parts'])}"
        if b["most_mm3"] == 0:
            out.append(f"{who}: declared up to {b['until_deg']} deg, but the parts do not meet there, so nothing catches")
        if b["strain_percent"] is None:
            out.append(f"{who}: hook bends, but no strain_percent is given")
        elif b["strain_percent"] > STRAIN_LIMIT:
            out.append(f"{who}: hook bends with {b['strain_percent']} % strain, limit {STRAIN_LIMIT} %")
    return out


# ------------------------------------------------------------------ can a part leave, can it be built, is the servo strong enough
def escapes(engine, level="quick"):
    """Every armour part, alone and together with what stops it, in the straight pose. Both levels ask for the same; only searches near a changed shape are calculated.
    Parts that leave as one piece are found from any one of them: on the way of the whole piece only the others of the piece can stop it. So a unit that is stopped grows by each armour part
    that stopped it, one at a time, until it leaves or the frame holds it. What the frame holds holds others too, and no unit that contains it can leave."""
    m = engine.model
    off = set((m.order or {}).get("parts_not_placed", []))
    base = lambda n: n if n in m.parts else n.removeprefix("R_")
    kind = lambda n: m.parts[base(n)].kind
    there = {n for n in m.solids if base(n) not in off}
    shell = [n for n in m.solids if n in there and kind(n) == "shell"]
    mounted = [s["parts"] for s in (m.order or {}).get("order", [])]
    out = dict(problems=[], not_tested=[], searched=0, holds=[], no_positive_catch=[], loose=[], not_proven=[], remarks=[])
    if not shell:                                            # no armour: whatever a build step mounts
        shell = [n for n in m.solids if n in there and any(base(n) in p for p in mounted)]
        if not shell:
            out["not_tested"].append("escape: no armour part and no build order, nothing searched")
            return out
        frame = set()
    else:
        frame = {n for n in there if kind(n) != "shell"}
    out["not_tested"].append("escape: only shifts, in the straight pose; no turning, no bending; right parts are taken as mirror images of the left ones" + (f"; {sum(kind(n) != 'shell' for n in m.parts if n in there)} frame parts were not searched" if frame else ""))
    results, asked = {}, []

    def ask(names, against, far, more=()):
        asked.extend(names if against is there else ())
        r, new = leave.units(engine, [*((u, against, far) for u in names), *((u, there, 3.0) for u in more)])
        out["searched"] += new
        return {u: r[u, far] for u in names}

    note = hashlib.blake2b(f"units asked {m.root}".encode(), digest_size=16).digest()                     # the later questions are mostly those of the last run: ask them together
    last = [tuple(u) for u in engine.store.recall([note]).get(note, []) if set(u) <= set(shell)]
    left, fixed = [n for n in shell if n in m.parts], set(frame)
    rest = left
    while fixed and rest:                                    # held by the frame, then by the frame and what it holds, and so on
        r = ask([(n,) for n in rest], fixed, HELD, last)
        last, new = [], [n for n in rest if not r[n,]["out"] and r[n,]["complete"]]
        results.update({(n,): r[n,] for n in new})
        rest = [n for n in rest if n not in new]
        fixed = fixed | {x for n in new for x in (n, "R_" + n) if x in there}
        if not new:
            break
    free = {n for n in shell if n not in fixed}
    todo, seen, left_out = [(n,) for n in rest], set(), 0
    todo += [tuple(p) for p in mounted if len(p) > 1 and set(p) <= set(rest)]
    while todo:
        todo = [u for u in dict.fromkeys(todo) if not (frozenset(u) in seen or len(u) > 1 and all(results.get((n,), {}).get("out") for n in u))]      # parts that each leave alone are named already
        left_out += max(0, len(seen) + len(todo) - UNITS)
        todo = todo[:max(0, UNITS - len(seen))]
        seen |= {frozenset(u) for u in todo}
        many = [u for u in todo if len(u) > 1]
        r = ask(many, fixed, HELD) if fixed and many else {}
        stay = {u: x for u, x in r.items() if not x["out"] and x["complete"]}
        results.update(stay)
        new = ask([u for u in todo if u not in stay], there, 3.0)
        results.update(new)
        todo = []
        for u, x in new.items():
            if x["out"] and x["friction_only"] and set(x["press"]) <= free:      # its press fit goes with it
                todo.append(_named(m, {*u, *x["press"]}))
            elif not x["out"]:
                todo += [_named(m, {*u, n}) for n in x["stoppers"] if n in free]
    if left_out:
        out["not_tested"].append(f"escape: {left_out} groups of armour parts were not searched, the limit is {UNITS}")
    engine.store.remember(note, asked)
    snags = {n: s["worst_overlap_mm3"] for s in (m.order or {}).get("order", []) if s.get("ok") is False and not s.get("snap") for n in s["parts"] if n in (s.get("between") or s["parts"])}
    for u, x in results.items():
        name = " + ".join(u)
        if x["out"] and not x["friction_only"]:
            out["loose"].append(name)
            out["problems"].append(f"loose: {name} can move {x['largest_shift']:.0f} mm without bending anything")
        elif x["out"]:
            out["no_positive_catch"].append(f"{name}: only the press fit in {', '.join(x['press'])} holds it")
        elif not x["complete"]:
            out["not_proven"].append(name)
            out["not_tested"].append(f"escape of {name}: search not finished after {x['positions']} positions")
        else:
            out["holds"].append(name)
            if name in snags:
                out["remarks"].append(f"{name}: stopped, but the build order records a snag of {snags[name]} mm3 on its way out; that is no proof of a catch")
    return out


def _named(m, unit):
    """The solids of a unit in the order of the model."""
    return tuple(n for p in m.parts for n in (p, "R_" + p) if n in unit)


def assembly(engine, level="quick"):
    """Replay of the build order. A snag that the file itself records is a remark up to SNAG; any other one is a problem."""
    m, out = engine.model, dict(problems=[], not_tested=[], steps=0, hook_bends=[], snags=[], no_path=[])
    if not m.order or not m.order.get("order"):
        out["not_tested"].append("order: no build-order.json with steps")
        return out
    rows, listed = build.replay(m, engine), []
    out["steps"] = len(rows)
    for i, (x, s) in enumerate(zip(rows, m.order["order"])):
        name = f"step {i + 1} '{x['step']}'"
        listed += [str(i + 1)] if x["against_listed"] else []
        out["problems"] += [f"order: {name} moves {n}, which is not in manifest.json" for n in x["parts"] if n not in m.parts]
        known = x["recorded_mm3"] if x["recorded_ok"] is False else None
        if x["ok"] is None:
            out["not_tested"].append(f"order: {name}: {x['note']}")
            if x["note"] == "path not in the file":
                out["no_path"].append(i)
        if x["ok"] is False:
            text = f"{name}: snag of {x['worst_mm3']} mm3 between {' and '.join(x['between'])}"
            if known is not None and x["worst_mm3"] <= min(SNAG, known * 1.02 + 0.01):
                out["snags"].append(text + ", on record in the build order")
            else:
                out["problems"].append(f"order: {text}")
        elif known is not None:                              # the old build tried it with the hook bent; that shape is not in the folder
            (out["snags"] if known <= SNAG else out["problems"]).append(f"{name}: {x['note'] or f'the file records a snag of {known} mm3, not found here'}")
        for h in s.get("snap", []):
            if h.get("strain_percent") is None:
                out["not_tested"].append(f"order: {name}: strain of the hook on {h['part']} is not given")
            elif h["strain_percent"] > STRAIN_LIMIT:
                out["problems"].append(f"order: {name}: hook on {h['part']} bends with {h['strain_percent']} % strain, limit {STRAIN_LIMIT} %")
        if x["snap"]:
            out["hook_bends"].append(dict(step=i, name=x["step"], mm3=x["hook_mm3"], between=x["hook_between"], strain_percent=max((h.get("strain_percent") or 0 for h in s["snap"]), default=None)))
    steps = {n for x in rows for n in x["parts"]} | set(m.order.get("parts_not_placed", []))
    base = [n for n in m.parts if n not in steps]
    out["not_tested"].append(f"order: no step moves {', '.join(base)}; taken as standing there from the start" if base else "order: every part has a step, nothing stands there from the start")
    if listed:
        out["not_tested"].append(f"order: what stands there in step {', '.join(listed)} is not in the file, it was taken from the list of the old lower body (order_against.json)")
    if edited := m.order.get("not_updated_for"):             # written by edits.py
        out["not_tested"].append(f"order: not updated for the parts edited by hand: {', '.join(edited)}")
    return out


def torques(engine, level="quick"):
    """Largest servo load of the poses tried. quick: the ends of every joint, one at a time; full: also a grid over all joints of a leg and a search round its best poses, see load.largest."""
    m, mech, out = engine.model, engine.mech, dict(problems=[], not_tested=[], servos={})
    kinds = {n: weight.servo_type(p.what) for n, p in m.parts.items()}
    if not mech or not mech.joints:
        out["not_tested"].append("load: no joints")
        return out
    W, J = weight.bodies(m), mech.joints
    qs = [{}] + [{j: v} for j, ends in J.items() for v in ends]
    seen = set()
    for q in qs:
        for s, t in weight.torques(m, mech, q, W).items():
            seen.add(s)
            if s not in out["servos"] or t["servo_kgcm"] > out["servos"][s]["servo_kgcm"]:
                out["servos"][s] = {**t, "q": q}
    if level == "full":
        for s, (t, q) in weight.largest(engine, W).items():
            if t["servo_kgcm"] > out["servos"][s]["servo_kgcm"]:
                out["servos"][s] = {**t, "q": q}
    elif len(J) > 1:
        out["not_tested"].append("load: joints were moved one at a time; bent together they can load a servo more")
    out["problems"] += [f"load: servo {s} must hold {t['servo_kgcm']} kg cm at {t['q']}, rated {t['rated']}" for s, t in out["servos"].items() if t["factor"] is not None and t["factor"] < 1]
    covered = {weight.SHAFTS[s.split(".")[-1]][1] for s in seen if s.split(".")[-1] in weight.SHAFTS} | ({"waist_servo"} if "waist_yaw" in seen else set())
    covered |= {p for j, (p, _) in weight.direct(mech.kin).items() if any(s.split(".")[-1] == j for s in seen)}
    out["not_tested"] += [f"load: servo {n} is not known to the torque calculation" for n, k in kinds.items() if k and n not in covered]
    out["not_tested"] += [f"load: the text of {p} names no servo that is known, so its load is not calculated" for _, p, _ in weight.SHAFTS.values() if p in m.parts and not kinds[p]]
    if g := weight.guessed(m):
        out["not_tested"].append(f"load: the text names no material, counted as resin: {', '.join(g)}")
    out["not_tested"].append("load: weight of this module only, pelvis fixed, legs hanging; standing and moving are not calculated" if seen else "load: no servo of a known kind")
    return out


EXTRA = {"escape": escapes, "order": assembly, "load": torques}      # name -> f(engine, level) returning a dict with "problems" and "not_tested" (lists of text)


# ------------------------------------------------------------------ words
def _texts(d):
    """All texts in a part of a JSON file, names of entries too."""
    if isinstance(d, dict):
        return [t for k, v in d.items() for t in (str(k), *_texts(v))]
    return [t for v in d for t in _texts(v)] if isinstance(d, list) else [d] if isinstance(d, str) else []


def found_words(text):
    """The forbidden words in a text. By word only: it cannot tell 'no screws' from 'screws', nor 'motor M2' from a thread M2."""
    text, out = re.sub(r"(?<=[a-zà-ỹ])(?=[A-Z])", " ", unicodedata.normalize("NFC", text).replace("_", " ")), []      # knee_nut, kneeBolt; two ways to write ố
    for word, pattern in WORDS:
        hits = pattern.findall(text)
        out += [word] if word and hits else sorted({h.upper() for h in hits})
    return out


def words(model):
    """Texts of the module that speak of screws, threads, nuts or glue: ["part: word, word"]. Every text of the three files is read."""
    texts = [(n, f"{n} {p.what}") for n, p in model.parts.items()]
    texts += [(f"step '{s.get('step', '')}'", s.get("step", "")) for s in (model.order or {}).get("order", [])]
    seen = {t for _, t in texts} | {p.what for p in model.parts.values()} | set(model.parts)
    f = model.root / "manifest.json"
    man = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for file, d in (("manifest.json", man), ("kinematics.json", model.kin), ("build-order.json", model.order)):
        for key, v in (d or {}).items():
            rows = enumerate(v, 1) if key in ("parts", "order") and isinstance(v, list) else [("", v)]
            for i, row in rows:
                name = row.get("name") or f"step {i} '{row.get('step', '')}'" if i and isinstance(row, dict) else ""
                texts.append((f"{file}, {name or key}", "\n".join(t for t in ([] if i else [key]) + _texts(row) if t not in seen)))
    return [f"{name}: {', '.join(w)}" for name, text in texts if (w := found_words(text))]


# ------------------------------------------------------------------ report
def gone(model):
    """Parts that kinematics.json lists but manifest.json does not have."""
    return [f"part {n}: in kinematics.json, but not in manifest.json" for b in ((model.kin or {}).get("bodies") or {}).values() for n in b.get("parts", []) if n not in model.parts]


def bad_boxes(model):
    """A box of 'avoid' round the straight pose, or with its ends the wrong way round, would hide poses nobody meant."""
    return [f"avoid, box {i}: " + ("it holds the straight pose" if all(lo <= 0 <= hi for lo, hi in a["pose"].values()) else "low is above high") for i, a in enumerate((model.kin or {}).get("avoid", []), 1)
            if all(lo <= 0 <= hi for lo, hi in a["pose"].values()) or any(lo > hi for lo, hi in a["pose"].values())]


def one_sided(model):
    """Parts with a number of copies that does not fit 'sides' of kinematics.json. No other test can miss a right part that was never made."""
    kin = model.kin or {}
    if "sides" not in kin:
        return []
    listed = kin["sides"].get("middle") if isinstance(kin["sides"], dict) else None
    out = []
    for n, p in model.parts.items():
        middle = n in listed if listed is not None else p.copies == 1 and p.body in model._middle
        if middle and p.copies != 1:
            out.append(f"part {n}: copies is {p.copies}, but 'sides' of kinematics.json has it in the middle, once")
        elif not middle and p.copies != 2:
            out.append(f"part {n}: copies is {p.copies}, so the right one is missing; 'sides' of kinematics.json has it on both sides")
    return out


def untested(model, mech):
    """What the pair tests cannot see in this module, by name."""
    out = [f"part {n}: not testable, {p.problem}" for n, p in model.parts.items() if not p.testable]
    out += gone(model) + [f"{f} is missing" for f in model.missing] + ["walls: how thick they are is not measured (0.6 mm is wanted)"]
    if not mech:
        return out + ["motion: no kinematics.json"]
    if not mech.joints:
        out.append("motion: kinematics.json gives no joint limits (limits_deg)")
    limited = {n.split(".")[-1] for n in mech.joints}
    driven = {j for n in limited for j in mech.drives.get(n, ())} | {r[0] for r in RODS.values()}
    out += [f"joint {n}: no limits given, not moved" for n in mech.kin.get("joints", {}) if n not in limited | driven]
    rest, used = mech.pose({}), {model.body_of(n) for n in model.solids}
    out += [f"body {b}: not in kinematics.json, treated as fixed" for b in sorted(used - set(rest))]
    for j, ends in mech.joints.items():
        q = {j: max(ends, key=abs) / 10}                     # a tenth of the way: every linkage still closes there
        if not any(np.abs(T - rest[b]).max() > 1e-9 for b, T in mech.pose(q).items() if b in used):
            out.append(f"joint {j}: moves no part of this module")
    if len(mech.joints) > 1 and not {"L.knee", "L.hip_pitch"} <= set(mech.joints) and not upper_poses(mech.joints, "quick"):
        out.append("motion: joints were moved one at a time, not in combination")
    for t in mech.kin.get("least_angle", []):
        out.append(f"motion: {t['joint']} is raised to the table least_angle wherever {t['against']} asks for it; less than that was not tried")
    for a in mech.kin.get("avoid", []):
        out.append("motion: not tried because 'avoid' forbids it: " + ", ".join(f"{n} {lo:g} to {hi:g}" for n, (lo, hi) in a["pose"].items()) + "; only the poses 1 degree beside that box were tried"
                   + "".join(f"; {n} is no joint of this module and counts as straight" for n in a["pose"] if n not in limited))
    if (mech.kin or {}).get("both_knees_alike"):
        out.append("motion: poses with both knees bent and less outward hip roll than the table both_knees_alike asks for are left out, the legs may meet there; for legs that bend unequally the table says nothing, the larger value of the two is taken")
    return out


def report(engine, level="quick"):
    """Everything about the module. ok = no problems; read not_tested as well, ok says nothing about it."""
    if level not in ("quick", "full"):
        raise ValueError(f"unknown level {level}")
    given = m = engine.model
    order, faults = build.sound(m.order)
    if faults:                                               # the tests read only what can be read
        engine.model = Model(m.root, m.cache, m.parts, m.solids, m.kin, order, m.missing)
    try:
        return _report(engine, level, [f"order: {t}" for t in faults])
    finally:
        engine.model = given


def _report(engine, level, problems):
    m, times, before = engine.model, {}, dict(engine.stats)
    r = dict(root=str(m.root), level=level, note=NOTE, parts=len(m.parts), solids=len(m.solids), ok=False, problems=problems, not_tested=untested(m, engine.mech), times=times)

    def run(name, f, *args):
        t = time.perf_counter()
        r[name] = f(*args)
        times[name] = round(time.perf_counter() - t, 2)
        return r[name]

    bad = r["problems"]
    bad += [f"part {n}: {p.problem}" for n, p in m.parts.items() if p.problem] + gone(m) + one_sided(m) + bad_boxes(m)
    for c in run("static", static, engine):
        if c["state"] in ("grown", "not on record"):
            bad.append(f"overlap at rest, {c['state']}: {c['a']} x {c['b']} {c['mm3']} mm3")
        elif c["state"] in ("gone", "shrunk"):
            bad.append(f"press fit on record has {c['state']}: {c['a']} x {c['b']} {c['mm3']} mm3, on record {c['recorded_mm3']}")
        elif c["state"] in ("record gone", "record shrunk", "no solid"):
            r["not_tested"].append(f"overlap on record: {c['a']} x {c['b']} {c['recorded_mm3']} mm3, " + ("not tested, a part has no usable solid" if c["state"] == "no solid" else f"now {c['mm3']}; if it was a press fit, it holds no more"))
    run("gaps", gaps, engine)
    r["touching_at_rest"] = [f"{c['a']} x {c['b']}" for c in r["static"] if c["moving"]] + [f"{c['a']} x {c['b']}" for c in r["gaps"] if c["gap_mm"] == 0]
    if engine.mech and engine.mech.joints:
        mo = run("motion", motion, engine, level)
        bad += [f"contact in motion: {c['a']} x {c['b']} +{c['added_mm3']} mm3 at {c['q']} ({c['poses']} poses)" for c in mo["contacts"]]
        bad += [f"no solution at {s['q']}: {s['why']}" for s in mo["no_solution"]]
        bad += catch_faults(mo["hook_bends"])
    bad += [f"forbidden word in {w} (found by the word alone, read the text)" for w in run("words", words, m)]
    for name, f in EXTRA.items():
        x = run(name, f, engine, level)
        bad += x.pop("problems")
        r["not_tested"] += x.pop("not_tested")
    r["pairs"] = {k: engine.stats[k] - before[k] for k in before}
    r["ok"] = not bad
    return r

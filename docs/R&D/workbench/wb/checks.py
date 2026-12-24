"""Checks of a whole module: overlaps at rest, contacts in motion, narrow gaps, forbidden words, and one report of all of them."""
import collections
import functools
import hashlib
import itertools
import json
import re
import time
import unicodedata

import numpy as np
from manifold3d import Manifold
from scipy.spatial import cKDTree

from . import escape as leave, keys, load as weight, order as build
from .joints import STRAIN_LIMIT
from .kin import COUPLED, RODS, NoSolution, along, backward, coupled, still
from .model import Model, not_placed

LIMIT = 0.05                                                 # mm3; what a pose may add to the straight pose, and what a rest overlap may exceed its record by
REST = 1e-3                                                  # mm3, smaller overlaps at rest are not listed
SHRUNK = 0.5                                                 # a press fit with less than this share of its recorded volume is not the one that was recorded
MOVING_GAP = 0.3                                             # mm, wanted between moving parts
STEP = 5                                                     # degrees between poses where nothing finer is asked for
PAIR = 15                                                    # degrees between poses of two joints bent together, level full
NOTE = "chưa in thử"                                         # every number here is a computer estimate

FACET = 0.01                                                 # mm; see round_seat
NEAR_REST = (1, 2, 3, 4)                                     # degrees either side of rest: a catch or a tight seat lies there and steps of 5 jump over it
CATCH_STEP = 0.25                                            # degrees inside the range of a declared catch
SNAG = 0.27                                                  # mm3; a snag the build order itself records is a remark up to here, above it a problem
HELD = 1.0                                                   # mm; a part that cannot get this far against the frame alone is held by it
OWN_SIDE = "own_side_smallest_roll"                          # key of kinematics.json: how far each leg has to roll outward by its own angles
UNITS = 400                                                  # armour parts and groups of them that are searched for a way out at most

WORDS = [(w, re.compile(rf"\b(?:{p})\b", re.IGNORECASE)) for w, p in [
    ("screw", r"\w*screw\w*"), ("bolt", r"\w*bolt(?:s|ed|ing)?\d*"), ("nut", r"(?!(?:do|dough|wal|pea|coco|chest|butter|hazel)nuts?\b)\w*nuts?\d*"), ("thread", r"\w*thread\w*"),
    ("tapped hole", r"self[ -]?tapp\w*|tapped|tapping (?:hole|bore)s?"), ("insert for screws", r"helicoils?|heat[ -]?set"), ("glue", r"\w*glu(?:e\w*|ing)"), ("adhesive", r"adhesives?"), ("epoxy", r"epox\w*"),
    ("cyanoacrylate", r"cyanoacrylate\w*"), ("loctite", r"loctite"), ("cement", r"cement(?:s|ed)?"), ("vít", r"vít\d*|(?:bat|oc|con|dinh) vit"), ("ốc", r"ốc\d*|oc(?= vit)"), ("ren", r"ren"), ("keo", r"keo"), ("dán", r"dán"),
    ("băng dính", r"băng dính"), ("bu lông", r"bu[ -]?l[ôo]ng"), ("tán", r"(?<!phân )(?<!đinh )tán"), ("êcu", r"ê[ -]?cu"), (None, r"M ?\d+(?:[.,]\d+)?(?: ?[x×] ?\d+(?:[.,]\d+)?)?"),
    ("rivet", r"\w*rivet\w*"), ("hot-melt", r"hot[ -]?melt\w*"), ("bonded", r"bond(?:s|ed|ing)?"), ("weld", r"(?:resin|solvent|plastic|chemical|friction)[ -]?weld\w*|weld\w* (?:with|by) (?:resin|solvent)"),
    ("tape", r"tape[sd]?|taping"), ("sealant", r"sealants?"), ("vít", r"vit ?me"), ("long đen", r"(?:long|lông|rông)[ -]?(?:đ[eề]n|den)"), ("đinh tán", r"đinh tán|dinh tan"), ("băng dính", r"băng keo|bang (?:dinh|keo)"),
    ("washer", r"\w*washers?"), ("nut", r"\w*nut[ -]?serts?"), ("fastener", r"fasteners?"), ("vòng đệm", r"vòng đệm|vong dem"), ("tắc kê", r"tắc kê|tac ke"),
    (None, r"ISO[ -]?(?:1207|2009|4014|4017|402[6-9]|403[25]|4762|704[05-7]|7089|7090|7380|10642|1458[03]|14579)|DIN[ -]?(?:8[45]|12[57]|439|91[2-6]|93[134]|96[35]|985|798[1-5]|7991)")]]      # standards of screws, nuts and washers


# ------------------------------------------------------------------ straight pose
def recorded(model):
    """Rest overlaps this module has on record: ({pair: mm3 or None}, those of them that are press fits). Sources: "press_fits" [[a, b, mm3?], ...] in manifest.json, and "static" of check.json."""
    out, press = {}, set()
    def add(rows, pressed):
        if not isinstance(rows, list) or not all(isinstance(r, list) and len(r) > 1 and all(isinstance(n, str) for n in r[:2]) for r in rows):
            raise ValueError("press_fits of manifest.json, and press_fits and overlaps of check.json, must be lists of [part, part, mm3]")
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
    (rec, press), off, out = recorded(m), not_placed(m.order), []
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
    """The pose with each joint raised to what the module asks for: the hips by own_side_smallest_roll, then 'least_angle' of kinematics.json, e.g. the arm rolled outward by its forward angle;
    there between two entries the larger one."""
    if roll_rule(mech.kin) == OWN_SIDE:
        q = {**q, **{j: min(r, mech.joints[j][1]) for j, r in needed_rolls(mech.kin, q).items() if j in mech.joints and q.get(j, 0) < r - 1e-9}}
    out = dict(q)
    for t in mech.kin.get("least_angle", []):
        row = dict(zip(t["at"], t["least"], strict=True))
        for j in _angles(mech, t["joint"]):
            of = [q.get(k, 0) for k in _angles(mech, t["against"]) if "" in (x := {mech.names[j][1], mech.names[k][1]}) or len(x) == 1] or [0]      # of its own side; a joint in the middle asks both
            if (least := min(max(row[a] for v in of for a in around(v, sorted(row))), mech.joints[j][1])) > out.get(j, 0):
                out[j] = least
    return out


def _angles(mech, name):
    """The angles of that name in limits_deg, with their sides"""
    return [j for j, (n, _) in mech.names.items() if n == name]


def box_of(mech, a, side):
    """{joint with side: (low, high)} of one entry of 'avoid' in kinematics.json"""
    return {side + n if side + n in mech.joints else n: tuple(ends) for n, ends in a["pose"].items()}


def _own_box(mech, a, side):
    """box_of without the joints this module does not have: those stand straight. {} if the box is out of reach that way"""
    box = box_of(mech, a, side)
    own = {j: ends for j, ends in box.items() if j in mech.joints}
    return own if all(lo <= 0 <= hi for j, (lo, hi) in box.items() if j not in own) else {}


def beside(mech, q, tries=6):
    """[q], or if q lies in a box of 'avoid' (poses the software keeps out of) the nearest poses outside: the last joint of the box that this module has goes 1 degree past either end, as far as its
    range allows. Both arms move alike if both are in the box."""
    for a in mech.kin.get("avoid", []):
        inside = [box for s in ("L.", "R.") if (box := _own_box(mech, a, s)) and all(lo <= q.get(j, 0) <= hi for j, (lo, hi) in box.items())]
        if inside:
            last = [list(box)[-1] for box in inside]
            lo, hi = inside[0][last[0]]
            use = [v for v in (lo - 1, hi + 1) if tries and all(j in mech.joints and mech.joints[j][0] <= v <= mech.joints[j][1] for j in last)]
            return [p for v in use for p in beside(mech, {**q, **dict.fromkeys(last, v)}, tries - 1)]
    return [q]


def box_borders(mech, level):
    """Poses in the boxes of 'avoid', both sides alike; beside() moves them just outside, so the check shows if a box is large enough. quick: its middle; full: also the ends of all its joints but the last."""
    out = []
    for a in mech.kin.get("avoid", []):
        L, R = _own_box(mech, a, "L."), _own_box(mech, a, "R.")
        if L:
            *first, last = [(lo, (lo + hi) / 2, hi) if level == "full" else ((lo + hi) / 2,) for lo, hi in L.values()]
            for v in itertools.product(*first, last[len(last) // 2:][:1]):
                out.append({**dict(zip(L, v)), **dict(zip(R, v))})
    return out


def bent(ends):
    """The end of a range that is farther from the straight pose, whatever its sign; of two that are as far the upper one"""
    return max(reversed(ends), key=abs)


def _other(ends):
    return ends[0] if bent(ends) == ends[1] else ends[1]


def upper_poses(J, level):
    """Combined poses of waist, neck and arms. A row asks for its joints all to be there; the numbers are shares of the range: 1 = the end farther from the straight pose, 0 = straight, -1 = the other end.
    Rows and names only choose which poses are tried in many combinations; what they do not reach is found by loners() and told by apart()."""
    ends, three, fine = (-1, 1), (-1, 0, 1), (-1, -0.5, 0, 0.25, 0.5, 0.75, 1)
    rows = [("LR", dict(shoulder_pitch=(-1, 0.5, 1), shoulder_roll=(0, 0.5, 1))), ("LR", dict(shoulder_pitch=(0, 1), elbow=ends)), ("LR", dict(elbow=ends, wrist=ends)),
            ("LR", dict(waist_yaw=ends, crunch=ends)), ("L", dict(waist_yaw=ends, crunch=ends, shoulder_pitch=ends)), ("R", dict(waist_yaw=ends, crunch=ends, shoulder_pitch=ends)),
            ("LR", dict(waist_yaw=ends, crunch=ends, shoulder_pitch=(0, 1), elbow=ends)), ("LR", dict(neck_yaw=three, neck_pitch=ends)), ("LR", dict(neck_yaw=ends, shoulder_roll=(1,))),
            ("LR", dict(hip_pitch=(1,), crunch=ends, shoulder_pitch=(0, 0.5), elbow=ends)), ("LR", dict(hip_pitch=(-1, 1), hip_roll=(1,), shoulder_roll=(0,)))]
    if level == "full":
        rows += [("LR", dict(shoulder_pitch=fine, shoulder_roll=fine[2:], elbow=three)), ("LR", dict(arm_twist=three, elbow=sorted({*fine, -0.25, -0.75}), wrist=three)), ("LR", dict(shoulder_pitch=(0, 1), arm_twist=three, elbow=three)),
                 *((s, dict(waist_yaw=fine, crunch=three, shoulder_pitch=three, elbow=three)) for s in ("L", "R", "LR")), ("LR", dict(neck_yaw=fine, neck_pitch=fine, crunch=three)),
                 ("LR", dict(neck_yaw=fine, neck_pitch=three, shoulder_pitch=(0, 1), shoulder_roll=(0, 1))), ("LR", dict(hip_pitch=(1,), waist_yaw=three, crunch=three, shoulder_pitch=(-1, 0, 0.5), elbow=three))]
    out = []
    for sides, axes in rows:
        names = {n: [k for k in (n, *(f"{s}.{n}" for s in sides)) if k in J] for n in axes}
        if not all(names.values()):
            continue
        for shares in itertools.product(*axes.values()):
            out.append({k: _other(J[k]) * -x if x < 0 else bent(J[k]) * x for n, x in zip(axes, shares) for k in names[n]})
    return out


def roll_rule(kin):
    """Name of the table that says how far the hips have to roll outward, or "". The newer one speaks of each leg by itself and goes before the older one."""
    return next((k for k in (OWN_SIDE, "both_knees_alike") if (kin or {}).get(k) and "hip_roll" in (kin.get("limits_deg") or {})), "")


def smallest_roll(kin, knee, pitch, ankles=(0, 0)):
    """Smallest outward hip roll by the table of the module, None = no such rule.
    own_side_smallest_roll: of one leg by its own angles, linear between the four entries as the file says, beyond the table its last entry; the smaller table counts only while both angles of the ankle are 0.
    both_knees_alike: of both hips when both knees bend alike; between two entries the larger one."""
    if not (rule := roll_rule(kin)):
        return None
    t = kin[rule]
    if rule == OWN_SIDE:
        t = t.get("ankles_at_0") if t.get("ankles_at_0") and not any(ankles) else t["any_ankle"]
        rows = sorted(t["smallest_roll"].items(), key=lambda r: float(r[0]))
        by = np.argsort(t["hip_pitch"])                      # the file may list them in any order, np.interp may not
        return float(np.interp(knee, [float(k) for k, _ in rows], [np.interp(pitch, np.array(t["hip_pitch"])[by], np.array(row)[by]) for _, row in rows]))
    knees, P = {float(k): row for k, row in t["smallest_roll"].items()}, t["hip_pitch"]
    if knee < min(knees):                                    # the table starts at the largest knee angle that is still free
        return None
    return max(knees[k][P.index(p)] for k in around(knee, sorted(knees)) for p in around(pitch, sorted(P)))


def needed_rolls(kin, q):
    """{hip roll joint: smallest outward roll} at the pose q, empty if the module asks for none.
    The table both_knees_alike speaks of legs that bend alike, but unequal legs meet as well. For them the larger value of the two legs is taken, and a knee bent more than half as far as the table
    starts counts as bent. poses() goes along this border, so the full check shows if that is enough."""
    of = lambda s, *names: [q.get(f"{s}.{n}", 0) for n in names]
    rule = roll_rule(kin)
    if rule == OWN_SIDE:
        return {f"{s}.hip_roll": smallest_roll(kin, *of(s, "knee", "hip_pitch"), of(s, "ankle_pitch", "ankle_roll")) for s in "LR"}
    if not rule:
        return {}
    knee, start = [q.get(f"{s}.knee", 0) for s in "LR"], min(map(float, kin[rule]["smallest_roll"]))
    if max(knee) < start or min(knee) <= start / 2:
        return {}
    r = max(smallest_roll(kin, max(k, start), q.get(f"{s}.hip_pitch", 0)) for s, k in zip("LR", knee))
    return {"L.hip_roll": r, "R.hip_roll": r}


def forbidden(kin, q):
    return any(q.get(j, 0) < r - 1e-9 for j, r in needed_rolls(kin, q).items())


def own_side_border(mech):
    """Poses on the border of own_side_smallest_roll, both legs alike. A leg that crosses the middle plane meets its own mirror image there, so these poses test the rule itself, each leg by itself;
    legs on their own sides cannot meet, however unlike they are. At the entries of the table with the ankle at 0 and at its four corners, and between them, where the rule is only interpolated."""
    t, J = mech.kin[OWN_SIDE]["any_ankle"], mech.joints
    K, P = (sorted({min(max(v, J[j][0]), J[j][1]) for v in vs}) for j, vs in (("L.knee", map(float, t["smallest_roll"])), ("L.hip_pitch", t["hip_pitch"])))
    middle = lambda v: [(a + b) / 2 for a, b in zip(v, v[1:])]
    legs = [dict(knee=k, hip_pitch=p) for k, p in [*itertools.product(K, P), *itertools.product(middle(K), middle(P))]]
    if {"L.ankle_pitch", "L.ankle_roll"} <= set(J):
        legs += [dict(knee=k, hip_pitch=p, ankle_pitch=a, ankle_roll=b) for k, p in itertools.product(K, P) for a in J["L.ankle_pitch"] for b in J["L.ankle_roll"]]
    out = []
    for q in legs:
        q = {f"{s}.{j}": v for s in "LR" for j, v in q.items()}
        out.append({**q, **{j: min(max(r, J[j][0]), J[j][1]) for j, r in needed_rolls(mech.kin, q).items()}})
    return out


def steps(lo, hi, step):
    out, i = [], 0
    while lo + i * step < hi:
        out.append(lo + i * step)
        i += 1
    return out + [hi]


def idle(mech):
    """Joints that move no part of this module. If the file lists no parts at all, none is called idle."""
    used = {n for b, v in (mech.kin.get("bodies") or {}).items() if v.get("parts") for n in (b, "R_" + b)}
    rest = mech.pose({})
    return {mech.names[j][0] for j, ends in mech.joints.items() if used and not any(np.abs(T - rest[b]).max() > 1e-9 for b, T in mech.pose({j: max(ends, key=abs) / 10}).items() if b in used)}


def _off(v, ends):
    """Is a joint bent at v? Ends nearer to the straight pose than one step of the check count as straight, but for a joint that cannot do more."""
    return v != 0 and abs(v) >= min(STEP, max(map(abs, ends)) / 2) - 1e-9


def together(mech, tried):
    """The sets of joints, by name, that are bent at the same time in one of these poses, each with the angles of one such pose: [{joint: {angles}}]. A joint that moves no part does not count."""
    quiet, out = idle(mech), []
    for q in tried:
        on = {}
        for j, v in q.items():
            if (n := mech.names[j][0]) not in quiet and _off(v, mech.joints[j]):
                on.setdefault(n, set()).add(v)
        if len(on) > 1:
            out.append(on)
    return out


def unmet(mech, tried):
    """{joint: ends of its range} that no pose of `tried` bends together with another joint. What was tried decides, not the name of the joint."""
    ends = {n: r for j, r in mech.joints.items() if (n := mech.names[j][0]) not in idle(mech)}
    met = {(n, v) for on in together(mech, tried) for n, vs in on.items() for v in vs}
    return {n: left for n, r in sorted(ends.items()) if len(ends) > 1 and (left := [v for v in dict.fromkeys(r) if _off(v, r) and (n, v) not in met])}


def apart(mech, tried):
    """{joint: joints that are bent together with it in no pose of `tried`}, each pair once"""
    names = sorted({n for n, _ in mech.names.values()} - idle(mech))
    met = {p for on in together(mech, tried) for p in itertools.combinations(sorted(on), 2)}
    return {a: left for i, a in enumerate(names) if (left := [b for b in names[i + 1:] if (a, b) not in met])}


def loners(mech):
    """unmet() after the combined poses of the full check: a joint with a name of its own, one whose partners are not there, or an end of a range that the combinations do not reach"""
    return unmet(mech, _allowed(mech, _asked(mech, "full"))[0]) if len({n for n, _ in mech.names.values()}) > 1 else {}


def pair_poses(mech):
    """The loners with every other joint, both at the ends of their ranges, both sides alike"""
    left = loners(mech)
    quiet, names = idle(mech) if left else (), dict.fromkeys(n for n, _ in mech.names.values())
    return [{**dict.fromkeys(A, x), **dict.fromkeys(B, y)} for a, xs in left.items() for b in names if b not in quiet and b != a for A, B in [(_angles(mech, a), _angles(mech, b))]
            for x in xs for y in mech.joints[B[0]] if y]


def _met_in_pairs(mech):
    """The loners that pair_poses() really bends with another joint: the rules of the module may forbid it, motion() names those"""
    left = loners(mech)
    never = unmet(mech, _allowed(mech, pair_poses(mech))[0]) if left else {}
    return {n: on for n, ends in left.items() if (on := [v for v in ends if v not in never.get(n, [])])}


def poses(mech, level):
    """-> (poses to test, poses left out because the module forbids them)"""
    asked = _asked(mech, level) + pair_poses(mech)
    return _allowed(mech, asked + (pair_grid(mech, _allowed(mech, asked)[0]) if level == "full" else []))


def _both(mech, a, b, xs, ys):
    """Poses of joint a at xs with b at ys, both sides alike, the others straight; the hips rolled outward as far as the module asks for it"""
    A, B = _angles(mech, a), _angles(mech, b)
    for q in ({**dict.fromkeys(A, x), **dict.fromkeys(B, y)} for x in xs for y in ys):
        yield {**q, **{j: r for j, r in needed_rolls(mech.kin, q).items() if j in mech.joints and q.get(j, 0) < r}}


def pair_grid(mech, tried):
    """Every two joints that `tried` does not bend together in steps of PAIR or less: both over their whole ranges in such steps, both sides alike, the others straight"""
    J, out = mech.joints, []
    for (a, b), step in widest(mech, tried)[1].items():
        if step > PAIR:
            out += _both(mech, a, b, *(steps(*J[_angles(mech, n)[0]], PAIR) for n in (a, b)))
    return out


def widest(mech, tried):
    """Largest step between neighbouring angles in `tried`: ({joint: degrees} bent alone, {(joint, joint): degrees} bent together, the others straight but for what a rule of the module raises).
    Of two joints it is the side of the largest square of angles without a pose in it; angles that the rules forbid are not missed there."""
    quiet = idle(mech)
    names, ends = [n for n in dict.fromkeys(n for n, _ in mech.names.values()) if n not in quiet], {n: ends for j, ends in reversed(mech.joints.items()) for n in [mech.names[j][0]]}
    ruled = {t["joint"] for t in mech.kin.get("least_angle", [])} | {list(a["pose"])[-1] for a in mech.kin.get("avoid", [])} | ({"hip_roll"} if roll_rule(mech.kin) else set())
    one, two = {n: {0.0} if ends[n][0] <= 0 <= ends[n][1] else set() for n in names}, {p: {(0.0, 0.0)} for p in itertools.combinations(names, 2)}
    for q in tried:
        for side in "LR":
            on = {n: v for j, v in q.items() for n, s in [mech.names[j]] if v and s in ("", side) and n not in quiet}
            free = [n for n in on if n not in ruled]
            for n in on if len(free) < 2 else ():
                if set(free) <= {n}:
                    one[n].add(on[n])
            for p in itertools.combinations([n for n in names if n in on or n in ruled], 2) if 1 < len(on) and len(free) < 3 else ():
                if set(free) <= set(p):
                    two[p].add((on.get(p[0], 0.0), on.get(p[1], 0.0)))
    fine = {n: steps(*ends[n], STEP / 2) for n in names}
    for (a, b), P in two.items():
        ask = [(x, y) for x in fine[a] for y in fine[b]]
        if ruled & {a, b}:                                   # where the rules put such a pose
            ask = [tuple(q.get(_angles(mech, n)[0], 0) for n in (a, b)) for q in _allowed(mech, _both(mech, a, b, fine[a], fine[b]))[0]] or [(0, 0)]
        tree = cKDTree([*P, *((v, 0.0) for v in one[a]), *((0.0, v) for v in one[b])])
        two[a, b] = 2 * float(tree.query(ask, p=np.inf)[0].max())
    alone = {n: max((y - x for v in [sorted(v)] for x, y in zip(v, v[1:])), default=0.0) for n, v in one.items()}
    for n in ruled & {n for n, v in alone.items() if v > STEP}:
        left = [q.get(j, 0) for j in _angles(mech, n)[:1] for q in _allowed(mech, [dict.fromkeys(_angles(mech, n), v) for v in steps(*ends[n], 0.5)])[0]]
        alone[n] = max((2 * min(abs(v - x) for x in one[n] or {0.0}) for v in left), default=0.0)
    return alone, two


def between(mech, tried, level):
    """One line: how far apart the angles are that were tried. Of the pairs of joints the ones with more than the usual step are named; pairs that apart() names are left to it."""
    alone, two = widest(mech, tried)
    never = {frozenset((a, b)) for a, names in apart(mech, tried).items() for b in names}
    wide, two = [f"{n} {round(v)}" for n, v in alone.items() if v > STEP + 1e-6], {p: round(v) for p, v in two.items() if v > STEP + 1e-6 and frozenset(p) not in never}
    text = f"motion: angles between those tried in level {level} are not tested; largest step in degrees, one joint alone: " + ", ".join([*wide, f"{'others' if wide else 'all'} {STEP} at most"] if len(wide) < len(alone) else wide)
    if two:
        usual = max(collections.Counter(two.values()).items(), key=lambda x: (x[1], x[0]))[0]
        told = [f"{a} + {b} {v}" for (a, b), v in two.items() if v > usual]
        text += "; two together, both sides alike: " + ", ".join([*told, f"{'others' if told else 'all'} {usual} at most"])
    return text


def _asked(mech, level):
    """The poses of `level` before the rules of the module are asked"""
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
        k = bent(J["L.knee"])
        r = smallest_roll(mech.kin, k, 0) or 0
        out.append({**named("L", knee=k, hip_roll=r), **named("R", knee=k, hip_roll=r)})
    for n in dict.fromkeys(n for n, side in mech.names.values() if side):                    # what crosses the middle meets its own right copy only if both sides are bent
        lo, hi = J["L." + n]
        out += [named("L", **{n: a}) | named("R", **{n: b}) for a, b in ((lo, hi), (hi, lo), *((v, v) for v in (steps(lo, hi, STEP) if level == "full" else (lo, hi))))]
    if level == "full":
        for j, (lo, hi) in J.items():
            out += [{j: v} for v in steps(lo, hi, 1 if len(mech.drives[mech.names[j][0]]) > 1 else STEP)]        # an angle over several hinges goes no plain circle
        if has("knee", "hip_roll", "hip_pitch"):             # two legs in different poses, the hips rolled inward as far as the module allows it; without a rule nobody knows which end is inward
            K, P, (r0, r1) = (J["L." + j] for j in ("knee", "hip_pitch", "hip_roll"))
            rest = lambda ends: min(max(ends[0], 0), ends[1])
            knees, pitches = sorted({rest(K), *(bent(K) * t for t in (1 / 6, 0.32, 1 / 2, 2 / 3, 5 / 6, 1))}, key=abs), sorted({_other(P), rest(P), *(bent(P) * t for t in (2 / 9, 5 / 9, 1))})
            for (a, b), p, q in itertools.product(itertools.combinations_with_replacement(knees, 2), pitches, pitches):
                pose = {**named("L", knee=b, hip_pitch=p), **named("R", knee=a, hip_pitch=q)}
                r = needed_rolls(mech.kin, pose)
                out += [{**pose, **{j: min(max(x, r.get(j, x)), r1) for j in ("L.hip_roll", "R.hip_roll")}} for x in ((r0,) if roll_rule(mech.kin) else (r0, r1))]
            if roll_rule(mech.kin) == OWN_SIDE:
                out += own_side_border(mech)
        for knee in (0, bent(J["L.knee"])) if has("knee") else ():
            if has("knee", "hip_roll", "hip_pitch"):
                for p, r in itertools.product(steps(*J["L.hip_pitch"], STEP), steps(*J["L.hip_roll"], STEP)):
                    one = [named(s, hip_pitch=p, hip_roll=r, knee=knee) for s in "LR"]
                    out += [{**one[0], **one[1]}, *one]
            if has("knee", "ankle_pitch", "ankle_roll"):
                out += [named(s, knee=knee, ankle_pitch=p, ankle_roll=r) for s in "LR" for p in J[s + ".ankle_pitch"] for r in J[s + ".ankle_roll"]]
    return out + upper_poses(J, level) + box_borders(mech, level)


def _allowed(mech, asked):
    """-> (these poses as the rules of the module let them be, each once; poses left out)"""
    J, seen, use, left_out = mech.joints, set(), [], []
    for q in asked:
        q = {j: min(max(v, J[j][0]), J[j][1]) for j, v in q.items()}                     # a box of 'avoid' may reach beyond the limits, a pose may not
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
    because it has to bend. -> [{joint, parts, until, strain, bend}]: joint is the angle with its side; one of another name that turns the joint k degrees per degree is through after until_deg / k."""
    out = []
    for n, d in (mech.kin.get("joints") or {}).items():
        c = d.get("catch")
        if not c:
            continue
        for j in [j for j, (a, _) in mech.names.items() if n in mech.drives[a]]:
            a = mech.names[j][0]
            out.append(dict(joint=j, parts=c["parts"], until=float(c["until_deg"]) / (1 if a == n else mech.drives[a][n]), strain=c.get("strain_percent"), bend=c.get("bend_mm")))
    return out


def catch_pairs(model, mech, c):
    """The pairs of solids that one row of catches() speaks of: on the right the right copies, for a joint in the middle those of both sides"""
    left = frozenset(c["parts"])
    right = frozenset("R_" + n if n in model.parts and model.parts[n].copies == 2 else n for n in left)
    return {"L": [left], "R": [right]}.get(mech.names[c["joint"]][1], [left, right])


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
    """Contacts at the poses of `level`, one row per pair with its worst pose. After them the contacts that only the pose of a build step shows ('step': its index), among the parts that stand there then,
    whatever the range of the joints or the rules of the module say. aside: such contacts with a part that the step leaves out of its 'against'."""
    use, left_out = poses(engine.mech, level) if engine.mech else ([], [])
    ok, stuck = [], []
    for q in use:
        try:
            engine.transforms(q)
            ok.append(q)
        except NoSolution as e:
            stuck.append(dict(q=q, why=str(e)))
    worst, seats, declared = {}, {}, catches(engine.mech) if engine.mech else []
    for c in declared:
        c["pairs"] = catch_pairs(engine.model, engine.mech, c)
    bends = {(c["joint"], c["pairs"][0]): dict(joint=c["joint"], parts=sorted(c["pairs"][0]), until_deg=c["until"], strain_percent=c["strain"], bend_mm=c["bend"], most_mm3=0.0) for c in declared}
    built = {}
    for i, q, *who in build.bent(engine.model) if engine.mech and (engine.model.order or {}).get("order") else ():
        built.setdefault(_same(q), (q, []))[1].append((i, *who))
    found, by_step, aside = [(c, more, None) for c, more in excess(engine, ok)], {}, {}
    found += [(c, more, step) for c, more in (excess(engine, [q for q, _ in built.values()]) if built else ()) for step in built[_same(c.q)][1]
              if {c.a, c.b} <= step[1] | step[2] and len({c.a, c.b} & step[1]) != 1]                      # a moved part against a standing one is the business of the replay
    for c, more, step in found:
        hook = next((h for h in declared if h["until"] and {c.a, c.b} in h["pairs"] and 0 < c.q.get(h["joint"], 0) / h["until"] <= 1 + 1e-9), None)
        if hook:
            b = bends[hook["joint"], hook["pairs"][0]]
            b["most_mm3"] = max(b["most_mm3"], round(more, 4))
            continue
        if round_seat(engine, c):
            seats[c.a, c.b] = max(seats.get((c.a, c.b), 0), round(more, 4))
            continue
        if step and (c.a, c.b) in worst:
            continue
        r = (worst if not step else aside if {c.a, c.b} & step[3] else by_step).setdefault((c.a, c.b), dict(a=c.a, b=c.b, added_mm3=0.0, q=None, poses=0))
        r["poses"] += 1
        if more > r["added_mm3"]:
            r.update(added_mm3=round(more, 4), q=c.q, **(dict(step=step[0]) if step else {}))
    rows = lambda d: sorted(d.values(), key=lambda r: -r["added_mm3"])
    return dict(poses=len(ok), forbidden_poses=len(left_out), apart=apart(engine.mech, ok) if engine.mech else {}, never=unmet(engine.mech, ok) if engine.mech else {}, between=between(engine.mech, ok, level) if engine.mech else "",
                no_solution=stuck, hook_bends=list(bends.values()), round_seats=[dict(a=a, b=b, mm3=v) for (a, b), v in seats.items()], contacts=rows(worst) + rows(by_step), aside=rows(aside))


def _same(q):
    return tuple(sorted((j, float(v)) for j, v in q.items() if v))


def least_table(engine, joint, against, step=10):
    """[(angle of `against`, smallest free angle of `joint` from 0 upward, end of that free range, {angle: contacts})]; steps of 5 degrees, both sides alike, all other joints straight."""
    J = engine.mech.joints
    by, to = (_angles(engine.mech, n) for n in (against, joint))
    if not by or not to:
        raise ValueError(f"no joint {joint} or {against} with limits")
    if J[to[0]][1] <= 0:
        raise ValueError(f"least_angle raises a joint from 0 upward, but {joint} ends at {J[to[0]][1]:g}")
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
    Parts that leave as one piece are found from any one of them: on the way of the whole piece only the others of the piece can stop it. The search names, for every place where a unit is stopped by nothing
    but such others, all of them: whoever gets past that place takes them all along. So the unit grows by each of these sets, until it leaves or the frame holds it. Which neighbour was found in the way
    first plays no part. What the frame holds holds others too, and no unit that contains it can leave.
    A round waits for its slowest question, and after a change the questions are mostly those of the last run: they are all asked in the first round."""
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
    results, sets, asked, run = {}, [], [], leave.Run(engine)
    note = lambda where: hashlib.blake2b(f"questions asked {where}".encode(), digest_size=16).digest()
    old = engine.store.recall([note(m.root), note("anywhere")])                                           # a copy of a module lies in a new folder
    old = old.get(note(m.root)) or old.get(note("anywhere")) or dict(sets=[], asked=[])
    last = [(tuple(u), there & set(old["sets"][i]), far, far != HELD, there & set(old["sets"][k])) for u, i, far, k in old["asked"] if set(u) <= set(shell)]

    def ask(names, against, far, stay):
        """Up to HELD only out or held counts, not whether friction holds. stay: those of 'against' that cannot come along"""
        for s in (against, stay):
            if s not in sets:
                sets.append(set(s))
        asked.extend((u, sets.index(against), far, sets.index(stay)) for u in names)
        r, new = leave.units(engine, [(u, against, far, far != HELD, stay) for u in names], last, run)
        last.clear()
        out["searched"] += new
        return {u: r[u, far] for u in names}

    left, fixed = [n for n in shell if n in m.parts], set(frame)
    rest = left
    while fixed and rest:                                    # held by the frame, then by the frame and what it holds, and so on
        r = ask([(n,) for n in rest], fixed, HELD, fixed)
        new = [n for n in rest if not r[n,]["out"] and r[n,]["complete"]]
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
        r = ask(many, fixed, HELD, fixed) if fixed and many else {}
        stay = {u: x for u, x in r.items() if not x["out"] and x["complete"]}
        results.update(stay)
        new = ask([u for u in todo if u not in stay], there, 3.0, there - free)
        results.update(new)
        todo = []
        for u, x in new.items():
            if x["out"] and x["friction_only"] and set(x["press"]) <= free:      # its press fit goes with it
                todo.append(_named(m, {*u, *x["press"]}))
            elif not x["out"]:
                todo += [_named(m, {*u, *others}) for others in x["company"]]
    if left_out:
        out["not_tested"].append(f"escape: {left_out} groups of armour parts were not searched, the limit is {UNITS}")
    for where in (m.root, "anywhere"):
        engine.store.remember(note(where), dict(sets=[sorted(s) for s in sets], asked=asked))
    held = [u for u, x in results.items() if not x["out"] and x["complete"]]
    if by := _held_by_others(engine, held, results, there, ask):
        out["not_tested"].append("escape: held only by parts that move against them, so perhaps not in every pose (part: what holds it): " + "; ".join(f"{' + '.join(u)}: {', '.join(names)}" for u, names in by.items()))
    if uneven := _uneven(m, held, results):
        out["not_tested"].append("escape: right copies were not searched, but what stops the left one is not alike to both sides (part: what stops it): " + "; ".join(f"{' + '.join(u)}: {', '.join(names)}" for u, names in uneven.items()))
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


def _held_by_others(engine, units, results, there, ask):
    """{unit: the parts that stop it} for units that would leave if only the parts stood there that never move against them"""
    if not engine.mech:
        return {}
    poses = [engine.mech.pose({j: max(ends, key=abs) / 10}) for j, ends in engine.mech.joints.items()]                    # a tenth of the way: every linkage still closes there
    moves = {n: tuple(np.round(T[b], 7).tobytes() for T in poses if (b := engine.model.body_of(n)) in T) for n in there}
    groups, out = {}, {}
    for u in units:
        if len({moves[n] for n in u}) == 1 and any(moves[n] != moves[u[0]] for n in results[u]["stoppers"]):
            groups.setdefault(moves[u[0]], []).append(u)         # a whole body, as a lid on its hinge, is held by its joint
    for k, us in groups.items():
        own = {n for n in there if moves[n] == k}
        for u, x in ask([u for u in us if own > set(u)], own, 3.0, own).items():
            if x["out"] and not x["friction_only"]:
                out[u] = [n for n in results[u]["stoppers"] if moves[n] != k]
    return out


def _near(a, b, far):
    """Does b reach into the box round a, far (mm) larger on every side? The distance itself takes seconds with whole meshes."""
    lo, hi = np.array(a.bounding_box()).reshape(2, 3) + ((-far,), (far,))
    return (b ^ Manifold.cube(tuple((hi - lo).tolist())).translate(tuple(lo.tolist()))).volume() > LIMIT


def _uneven(m, units, results):
    """{unit of left parts: parts in the middle that stop it and differ from their own mirror image nearer to it, or to its right copy, than the search goes}. What does not stop the left one is not missed
    by the right one either."""
    more, out = functools.cache(lambda n: m.solids[n] - m.solids[n].mirror((1, 0, 0))), {}
    for u in units:
        if all("R_" + n in m.solids for n in u):
            near = lambda n: any(_near(m.solids[side + p], more(n), 3.0) for p in u for side in ("", "R_"))
            if names := [n for n in results[u]["stoppers"] if n in m.parts and m.parts[n].copies != 2 and build._odd(m, n) and near(n)]:
                out[u] = names
    return out


def _named(m, unit):
    """The solids of a unit in the order of the model."""
    return tuple(n for p in m.parts for n in (p, "R_" + p) if n in unit)


def assembly(engine, level="quick"):
    """Replay of the build order. A snag that the file itself records is a remark up to SNAG; any other one is a problem."""
    m, out = engine.model, dict(problems=[], not_tested=[], steps=0, hook_bends=[], snags=[], no_path=[], into_left_out=[])
    off = sorted(not_placed(m.order))                        # left off is left off, with steps or without
    if off:
        if known := [n for n in off if n in m.parts]:
            out["not_tested"].append(f"order: parts_not_placed leaves off {', '.join(known)}: not in the build steps, the escape search and the servo load, and their overlaps at rest are no problem")
        out["problems"] += [f"order: parts_not_placed names {n}, which is not in manifest.json" for n in off if n not in m.parts]
    if not m.order or not m.order.get("order"):
        out["not_tested"].append("order: no build-order.json with steps")
        return out
    rows, listed, alone, free = build.replay(m, engine), [], [], []
    own, bench = build.alone(m.order["order"], m.parts), [str(i + 1) for i, x in enumerate(rows) if m.order["order"][i].get("against") is None and not x["against_listed"] and build.by_text(m.order["order"], i)]
    out["steps"] = len(rows)
    for i, (x, s) in enumerate(zip(rows, m.order["order"])):
        name = f"step {i + 1} '{x['step']}'"
        listed += [str(i + 1)] if x["against_listed"] else []
        alone += [name] if x["path"] is not None and not x["against"] else []
        hit = {n: v for n, v in x["left_out"].items() if v > SNAG}
        out["into_left_out"] += [i] if hit else []
        free += [str(i + 1)] if x["left_out"] and not hit else []
        out["not_tested"] += [f"order: {name}: its list 'against' leaves out {n}, mounted before it by the order of the steps, and the way runs {v} mm3 into it" for n, v in hit.items()]
        if any(n in m.parts and m.parts[n].copies != 2 for n in x["parts"]):
            out["not_tested"] += [f"order: {name}: {r} is mounted by a step of its own, so it does not go along with {n}" for n in x["parts"] if (r := "R_" + n) in own and r not in x["parts"]]
        for j, v in (s.get("pose_deg") or {}).items() if engine.mech else ():
            lo, hi = next((ends for k in (j, "L." + j, "R." + j) if (ends := engine.mech.joints.get(k))), (v, v))
            if not lo - 1e-6 <= v <= hi + 1e-6:
                out["not_tested"].append(f"order: {name}: pose_deg bends {j} to {v:g}, but its range is {lo:g} to {hi:g}")
        there = lambda n: n in m.parts or n.startswith("R_") and n[2:] in m.parts and m.parts[n[2:]].copies == 2
        out["problems"] += [f"order: {name} moves {n}, which is not in manifest.json" for n in x["parts"] if not there(n)]
        out["problems"] += [f"order: {name}: 'against' names {n}, which " + ("this step moves itself" if n in x["parts"] else "is not in manifest.json") for n in s.get("against") or [] if n in x["parts"] or not there(n)]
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
        for h in s.get("snap") or []:
            if h.get("strain_percent") is None:
                out["not_tested"].append(f"order: {name}: strain of the hook on {h['part']} is not given")
            elif h["strain_percent"] > STRAIN_LIMIT:
                out["problems"].append(f"order: {name}: hook on {h['part']} bends with {h['strain_percent']} % strain, limit {STRAIN_LIMIT} %")
        if x["snap"]:
            out["hook_bends"].append(dict(step=i, name=x["step"], mm3=x["hook_mm3"], between=x["hook_between"], strain_percent=max((h.get("strain_percent") or 0 for h in s["snap"]), default=None)))
    for i, names, shut in build.together(m, engine):
        name = f"order: step {i + 1} '{rows[i]['step']}'"
        if shut:
            out["problems"].append(f"{name}: brings {shut[0]} and {shut[1]} at once, but {shut[0]} lies in a closed hollow of {shut[1]}: nobody can put them together")
        else:
            out["not_tested"].append(f"{name}: brings {', '.join(names)} at once: no straight way was found that takes them apart, so it is not proven that they can be put together")
    steps = {n for x in rows for n in x["parts"]} | set(off)
    base = [n for n in m.parts if n not in steps]
    out["not_tested"].append(f"order: no step moves {', '.join(base)}; taken as standing there from the start" if base else "order: every part has a step, nothing stands there from the start")
    if bench:
        out["not_tested"].append(f"order: step {', '.join(bench)}: only the word (bench) in the text says that the group is put together apart from the module; 'against' says it otherwise")
    if (v := m.order.get("limit_mm3", build.LIMIT)) > build.LIMIT:
        out["not_tested"].append(f"order: limit_mm3 of the file is {v}; more than {build.LIMIT} mm3 is not accepted, {build.LIMIT} was used")
    if alone:
        out["not_tested"].append(f"order: nothing stands there yet in {', '.join(alone)}, so the way out proves nothing")
    if free:
        out["not_tested"].append(f"order: the list 'against' of step {', '.join(free)} leaves out parts mounted before it by the order of the steps; tried as well, none is in the way by more than {SNAG} mm3")
    if listed:
        out["not_tested"].append(f"order: what stands there in step {', '.join(listed)} is not in the file, it was taken from the list of the old lower body (order_against.json)")
    if edited := m.order.get("not_updated_for"):             # written by edits.py
        out["not_tested"].append(f"order: not updated for the parts edited by hand: {', '.join(edited)}")
    return out


def torques(engine, level="quick"):
    """Largest servo load of the poses tried. quick: the ends of every joint, one at a time; full: also a search over all joints that change the load of a servo, see load.largest."""
    m, mech, out = engine.model, engine.mech, dict(problems=[], not_tested=[], servos={})
    kinds = {n: weight.servo_type(p.what) for n, p in m.parts.items()}
    stand, hollow = weight.unweighed(m)
    if stand:
        out["not_tested"].append(f"load: {', '.join(stand)}: 'module' says stand, so they were not weighed")
    if hollow:
        out["not_tested"].append(f"load: {', '.join(hollow)}: no usable solid, so they were not weighed")
    if not mech or not mech.joints:
        out["not_tested"].append("load: no joints")
        return out
    W, J, levers = weight.bodies(m), mech.joints, weight.Levers(mech)
    qs = [{}] + [{j: v} for j, ends in J.items() for v in ends]
    seen = set()
    for q in qs:
        for s, t in weight.torques(m, mech, q, W, levers).items():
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
    who = weight.assign(m, mech)
    covered = {s["part"] for s in who.rows.values()} | who.told
    out["problems"] += [f"load: {t}" for t in who.wrong]
    out["not_tested"] += [f"load: {t}" for t in who.notes]
    out["not_tested"] += [f"load: {s} was not searched together with {', '.join(a)}, which can change its load too" for s, a in weight.beyond(m, mech).items()]
    out["not_tested"] += [f"load: servo {n} is not known to the torque calculation" for n, k in kinds.items() if k and n not in covered]
    if g := weight.guessed(m):
        out["not_tested"].append(f"load: the text names no material, counted as resin: {', '.join(g)}")
    out["not_tested"].append("load: weight of this module only, pelvis fixed, legs hanging; standing and moving are not calculated" if seen else "load: no servo load was calculated" if any(kinds.values()) else "load: no servo of a known kind")
    return out


EXTRA = {"escape": escapes, "order": assembly, "load": torques}      # name -> f(engine, level) returning a dict with "problems" and "not_tested" (lists of text)
TIMES = {"load": "servo_load"}                               # names in 'times': "load" could also mean opening the model, which is "open"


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


def _unmirrored(model, mech):
    """{joint: right copies that turn with their left ones, on a body that exists once and holds nothing in the middle}: the file may mean two doors that open to both sides, but one joint turns both as one piece.
    With a part in the middle the body is one piece for certain; about the axis from left to right both readings are the same."""
    S, out = np.diag((-1.0, 1, 1, 1)), {}
    for b in {model.body_of(n) for n in model.solids if n[:2] == "R_"} & {p.body for p in model.parts.values()}:
        if all(p.copies == 2 for p in model.parts.values() if p.body == b):
            for j, ends in mech.joints.items():
                T = mech.pose({j: max(ends, key=abs) / 10}).get(b, np.eye(4))
                if not np.allclose(S @ T @ S, T, atol=1e-9):
                    out.setdefault(mech.names[j][0], []).extend("R_" + n for n, p in model.parts.items() if p.body == b)
    return out


def untested(model, mech, level="quick"):
    """What the pair tests cannot see in this module, by name."""
    out = [f"part {n}: not testable, {p.problem}" for n, p in model.parts.items() if not p.testable]
    out += [f"part {n}: copies is {p.copies}, only one of them is tested, the one at the place of the file" for n, p in model.parts.items() if p.copies > 2]
    out += gone(model) + [f"{f} is missing" for f in model.missing] + ["walls: how thick they are is not measured (0.6 mm is wanted)"]
    if not mech:
        return out + ["motion: no kinematics.json"]
    if not mech.joints:
        out.append("motion: kinematics.json gives no joint limits (limits_deg)")
    limited = {n for n, _ in mech.names.values()}
    driven = {j for n in limited for j in mech.drives[n]} | {RODS[n][0] for n in mech.cranks}
    out += [f"joint {n}: no limits given, not moved" for n in mech.kin.get("joints") or {} if n not in driven]
    if len(fixed := still(mech.kin)) > 1:
        out.append(f"motion: nothing moves the bodies {', '.join(fixed)}: one is the root of the module, for the others a joint or a line of 'carried' may be missing")
    if by_name := along(mech.kin):
        out.append(f"motion: {', '.join(f'{b} with {by}' for b, by in by_name.items())}: these bodies go along because of their names, as in every leg with rods; 'carried' says it otherwise")
    out += [f"motion: {n} turns {', '.join(f'{j} by {k:g}' for j, k in COUPLED[n].items())} because of its name, as in every leg with rods; 'drives' in limits_deg says it otherwise" for n in coupled(mech.kin)]
    rest, used = mech.pose({}), {model.body_of(n) for n in model.solids}
    out += [f"body {b}: not in kinematics.json, treated as fixed" for b in sorted(used - set(rest))]
    for j, ends in mech.joints.items():
        q = {j: max(ends, key=abs) / 10}                     # a tenth of the way: every linkage still closes there
        if not any(np.abs(T - rest[b]).max() > 1e-9 for b, T in mech.pose(q).items() if b in used):
            out.append(f"joint {j}: moves no part of this module")
    if back := [n for n in backward(mech.kin) if n in limited]:
        out.append(f"motion: {', '.join(back)} counted against the right-hand turn about the axis, as in every leg with rods; 'sign' in limits_deg says it otherwise")
    if left := _met_in_pairs(mech):
        whole = lambda n: [v for v in mech.joints[_angles(mech, n)[0]] if _off(v, mech.joints[_angles(mech, n)[0]])]
        out.append(f"motion: {', '.join(n if len(ends) == len(whole(n)) else f'{n} at {ends[0]:g}' for n, ends in left.items())}: bent together with one other joint at a time" + (" and only at the ends of the ranges" if level != "full" else "") + ", not in the combined poses")
    elif len(mech.joints) > 1 and len(limited) == 1:
        out.append(f"motion: {next(iter(limited))}: left and right were bent together only to the same angle and to opposite ends of the range")
    if mech.joints:
        out.append("gaps: how near moving parts come to each other was measured only in the straight pose")
    if away := {n: ends for j, ends in mech.joints.items() for n in [mech.names[j][0]] if not ends[0] <= 0 <= ends[1]}:
        out.append("motion: the straight pose lies outside the range of " + ", ".join(f"{n} {lo:g} to {hi:g}" for n, (lo, hi) in away.items()) + "; overlaps at rest, gaps, build steps and the escape search were tested in it all the same, the angles on the way there were not")
    if along_too := _unmirrored(model, mech):
        out.append("motion: right copies turned the same way as the left ones, not as their mirror image (joint: parts): " + "; ".join(f"{j}: {', '.join(names)}" for j, names in along_too.items()))
    for t in mech.kin.get("least_angle", []):
        if t["joint"] not in limited:
            out.append(f"motion: table least_angle: {t['joint']} is no joint of this module, so the table was not used")
            continue
        out.append(f"motion: {t['joint']} is raised to the table least_angle wherever {t['against']} asks for it; less than that was not tried" + (f"; {t['against']} is no joint of this module and counts as straight" if t["against"] not in limited else ""))
        if max(t["least"]) > (end := mech.joints[_angles(mech, t["joint"])[0]][1]):
            out.append(f"motion: the table least_angle asks for {t['joint']} {max(t['least']):g}, but its range ends at {end:g}")
    for a in mech.kin.get("avoid", []):
        out.append("motion: not tried because 'avoid' forbids it: " + ", ".join(f"{n} {lo:g} to {hi:g}" for n, (lo, hi) in a["pose"].items()) + "; only the poses 1 degree beside that box were tried"
                   + "".join(f"; {n} is no joint of this module and counts as straight" for n in a["pose"] if n not in limited))
    if (rule := roll_rule(mech.kin)) == OWN_SIDE:
        out.append("motion: each leg keeps to its own table own_side_smallest_roll: where its knee and hip pitch ask for more outward hip roll, the hip is rolled outward to it and the pose is tried like that; less than that was not tried")
    if rule and "L.hip_roll" in mech.joints and (most := max(v for t in ([mech.kin[rule]] if rule != OWN_SIDE else [t for t in (mech.kin[rule].get(k) for k in ("any_ankle", "ankles_at_0")) if t])
                                                             for row in t["smallest_roll"].values() for v in row)) > (end := mech.joints["L.hip_roll"][1]):
        out.append(f"motion: the table {rule} asks for hip_roll {most:g}, but its range ends at {end:g}: poses that need more were not tried")
    if rule == "both_knees_alike":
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
    r = dict(root=str(m.root), level=level, note=NOTE, roll_rule=roll_rule(m.kin), parts=len(m.parts), solids=len(m.solids), ok=False, but="", problems=problems, not_tested=untested(m, engine.mech, level) + keys.strange(m), times=times)

    def run(name, f, *args):
        t = time.perf_counter()
        r[name] = f(*args)
        times[TIMES.get(name, name)] = round(time.perf_counter() - t, 2)
        return r[name]

    bad = r["problems"]
    if not m.parts:
        bad.append("manifest.json lists no parts, nothing was tested")
    bad += [f"part {n}: {p.problem}" for n, p in m.parts.items() if p.problem] + gone(m) + one_sided(m) + bad_boxes(m)
    for c in run("static", static, engine):
        if c["state"] in ("grown", "not on record"):
            bad.append(f"overlap at rest, {c['state']}: {c['a']} x {c['b']} {c['mm3']} mm3")
        elif c["state"] == "not mounted":
            r["not_tested"].append(f"overlap at rest: {c['a']} x {c['b']} {c['mm3']} mm3 does not count, parts_not_placed leaves one of them off")
        elif c["state"] in ("gone", "shrunk"):
            bad.append(f"press fit on record has {c['state']}: {c['a']} x {c['b']} {c['mm3']} mm3, on record {c['recorded_mm3']}")
        elif c["state"] in ("record gone", "record shrunk", "no solid"):
            r["not_tested"].append(f"overlap on record: {c['a']} x {c['b']} {c['recorded_mm3']} mm3, " + ("not tested, a part has no usable solid" if c["state"] == "no solid" else f"now {c['mm3']}; if it was a press fit, it holds no more"))
    run("gaps", gaps, engine)
    r["touching_at_rest"] = [f"{c['a']} x {c['b']}" for c in r["static"] if c["moving"]] + [f"{c['a']} x {c['b']}" for c in r["gaps"] if c["gap_mm"] == 0]
    if engine.mech and engine.mech.joints:
        mo = run("motion", motion, engine, level)
        step = lambda c: f"step {c['step'] + 1} '{m.order['order'][c['step']]['step']}'"
        bad += [f"contact in motion: {c['a']} x {c['b']} +{c['added_mm3']} mm3 at {c['q']} " + (f"(pose of {step(c)})" if "step" in c else f"({c['poses']} poses)") for c in mo["contacts"]]
        r["not_tested"] += [f"order: {step(c)}: its list 'against' leaves out {c['a']} or {c['b']}, which meet in the pose of the step by {c['added_mm3']} mm3" for c in mo["aside"]]
        r["not_tested"].append(mo["between"])
        bad += [f"no solution at {s['q']}: {s['why']}" for s in mo["no_solution"]]
        bad += catch_faults(mo["hook_bends"])
        if mo["never"]:
            r["not_tested"].append(f"motion: bent together with no other joint in the poses of level {level}: " + ", ".join(f"{n} at {v:g}" for n, vs in mo["never"].items() for v in vs))
        if mo["apart"]:
            r["not_tested"].append(f"motion: never bent at the same time in the poses of level {level}: " + "; ".join(f"{a} and {', '.join(b)}" for a, b in mo["apart"].items()))
    bad += [f"forbidden word in {w} (found by the word alone, read the text)" for w in run("words", words, m)]
    for name, f in EXTRA.items():
        x = run(name, f, engine, level)
        bad += x.pop("problems")
        r["not_tested"] += x.pop("not_tested")
    r["pairs"] = {k: engine.stats[k] - before[k] for k in before}
    r["ok"] = not bad
    if n := len(r["order"]["into_left_out"]):
        r["but"] = f"{n} way{'s run' if n > 1 else ' runs'} into parts left out by 'against', see NOT TESTED"
    return r

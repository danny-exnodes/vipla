"""Static servo torque from weight only: upright robot, pelvis fixed, feet in the air, no friction, no acceleration. A computer estimate, not a measurement.

Virtual work: turning a joint lifts or lowers every part that moves with it, links and horns too. Weight rise per degree = torque.
Masses: resin 1.15, steel 7.85 and aluminium 2.7 g/cm3, bought servos by their data sheet. The material is the first one named in 'what' of the manifest, never the name of a part:
the old table (hip_load.py) took horn_cap and other resin parts for steel because of their names and so made the leg 10.3 g too heavy."""
import functools
import hashlib
import itertools
import json
import pathlib
import re
from types import SimpleNamespace

import numpy as np

from . import kin as kinematics
from .kin import Mechanism, NoSolution

RESIN, STEEL, ALUMINIUM = 1.15e-3, 7.85e-3, 2.7e-3           # g/mm3
SERVO_G = {"STS3032": 20.6, "SCS0009": 13.2}
RATED = {"STS3032": 1.5, "SCS0009": 0.75}                    # kg cm at 6 V
MATERIAL = re.compile(r"\b(?:(resin|POM|nylon|PLA|ABS|plastic)|(alumini?um|dural)|(steel|metal|brass|bearings?))\b", re.IGNORECASE)
BOUGHT = re.compile(r"\s*bought\b", re.IGNORECASE)
FEETECH = re.compile(r"\s*(?:bought\b:?\s*)?(?:servo\s+)?Feetech\s+(\w+)", re.IGNORECASE)
LEG = dict(hip_pitch=6, hip_roll=3, knee=7, ankle_pitch=3, ankle_roll=3)        # joints of a leg and into how many angles their range is divided for the largest load
STARTS = 4                                                   # poses from which the largest load of a servo is searched; there is more than one peak
SHAFTS = {  # servo: (shaft in kinematics.json, part, joints it holds)
    "hip_pitch": ("pitch_servo_shaft", "pitch_servo", ("hip_pitch",)), "hip_roll": ("roll_servo_shaft", "roll_servo", ("hip_roll",)), "knee": ("knee_servo_shaft", "knee_servo", ("knee",)),
    "ankle_upper": ("ankle_servo_upper_shaft", "ankle_servo_upper", ("ankle_pitch", "ankle_roll")), "ankle_lower": ("ankle_servo_lower_shaft", "ankle_servo_lower", ("ankle_pitch", "ankle_roll"))}
STEPS = 3                                                    # the same for the joints of other chains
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


def mass(part, volume):
    """g"""
    t = servo_type(part.what)
    if t:
        return SERVO_G[t]
    return volume * (density(part.what) or RESIN)


def guessed(model):
    """Parts whose text names no material: they count as resin."""
    return [n for n, p in model.parts.items() if p.testable and p.module != "stand" and not servo_type(p.what) and density(p.what) is None]


def bodies(model):
    """{body: (g, centre of mass)} of both sides. Closing plug and stand are left out."""
    off = set((model.order or {}).get("parts_not_placed", []))
    out = {}
    for n, solid in model.solids.items():
        p = model.parts[n.removeprefix("R_") if n not in model.parts else n]
        if p.name in off or p.module == "stand":
            continue
        g, c = mass(p, solid.volume()), _centre(solid)
        a, b = out.get(model.body_of(n), (0.0, np.zeros(3)))
        out[model.body_of(n)] = (a + g, (a * b + g * c) / (a + g))
    return out


def _centre(solid):
    m = solid.to_mesh()
    t = np.asarray(m.vert_properties)[:, :3].astype(float)[np.asarray(m.tri_verts)]
    o = t[0, 0]                                              # near the part: small numbers
    t = t - o
    v = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))
    return (t.sum(1) * v[:, None]).sum(0) / (4 * v.sum()) + o


def torques(model, mech, q, weights=None, only=None):
    """{servo: {kgcm, servo_kgcm, rated, factor}} at the pose q. Servos: L.hip_pitch, L.hip_roll, L.knee, L.ankle_upper, L.ankle_lower, the same with R., and waist_yaw.
    kgcm: about the joint, + = the weight pulls the joint towards a smaller angle, so the servo must push towards a larger one. The two ankle servos share two joints: there it is the
    torque on the servo shaft. servo_kgcm: on the servo shaft, no sign. factor = rated / servo_kgcm, below 1 = more than the servo may hold for long; None = no load.
    only: names of joints; servos that hold others are left out. weights = bodies(model), to use them again for many poses. A part without a usable solid has no weight here: see Part.testable."""
    W = weights or bodies(model)

    def look(p):
        T, info = mech.solve(p)
        return sum(g * (T[b][2, :3] @ c + T[b][2, 3]) for b, (g, c) in W.items()) * 1e-4, info      # g mm -> kg cm per radian

    def slope(j):
        """Difference around q, one-sided at the end of a linkage: (torque about the joint, {side: {shaft: servo deg per joint deg}})"""
        v, ends = q.get(j, 0.0), []
        for d in (-H, H):
            try:
                ends.append((d, *look({**q, j: v + d})))
            except NoSolution:
                ends.append((0.0, *look({**q, j: v})))
        (a, ea, ia), (b, eb, ib) = ends
        return (eb - ea) / np.radians(b - a), {s: {k: (ib[s][k]["angle"] - ia[s][k]["angle"]) / (b - a) for k in ib[s]} for s in ib}

    out = {}
    for side in mech.sides:
        pre = side + "." if side else ""
        for servo, (shaft, part, joints) in SHAFTS.items():
            js = [pre + j for j in joints]
            if only and not set(joints) <= only or shaft not in mech.ax or part not in model.parts or not set(js) <= set(mech.joints) or not (kind := servo_type(model.parts[part].what)):
                continue
            rated = RATED[kind]
            if len(js) == 1:
                t, r = slope(js[0])
                at = abs(t / r[side][shaft])
            else:
                pair = [SHAFTS[n][0] for n in ("ankle_upper", "ankle_lower")]
                S = [slope(j) for j in js]
                J = np.array([[r[side][k] for _, r in S] for k in pair])      # servo deg per joint deg
                t = float(np.linalg.solve(J.T, [t for t, _ in S])[pair.index(shaft)])
                at = abs(t)
            out[pre + servo] = dict(kgcm=round(float(t), 3), servo_kgcm=round(float(at), 3), rated=rated, factor=round(float(rated / at), 2) if at > 1e-6 else None)
    if not only and "waist_yaw" in mech.joints and "waist_servo" in model.parts and servo_type(model.parts["waist_servo"].what):
        t = slope("waist_yaw")[0]                            # its part of the file has no "servo"
        rated = RATED[servo_type(model.parts["waist_servo"].what)]
        out["waist_yaw"] = dict(kgcm=round(float(t), 3), servo_kgcm=round(abs(float(t)), 3), rated=rated, factor=round(float(rated / abs(t)), 2) if abs(t) > 1e-6 else None)
    for j in mech.joints:                                    # "servo" and "ratio" (servo deg per joint deg) of a joint in kinematics.json
        part, ratio = direct(mech.kin).get(j.split(".")[-1], (None, 1))
        if part in model.parts and (not only or j.split(".")[-1] in only) and (kind := servo_type(model.parts[part].what)):
            t = float(slope(j)[0])
            at = abs(t / ratio)
            out[j] = dict(kgcm=round(t, 3), servo_kgcm=round(at, 3), rated=RATED[kind], factor=round(RATED[kind] / at, 2) if at > 1e-6 else None)
    return out


def direct(kin):
    """{joint: (servo part, servo deg per joint deg)} of the joints that name their servo"""
    return {n: (j["servo"], j.get("ratio", 1)) for n, j in kin.get("joints", {}).items() if j.get("servo")}


def servo_parts(kin):
    return {v[1] for v in SHAFTS.values()} | {"waist_servo"} | {p for p, _ in direct(kin).values()}


def chains(mech):
    """Groups of joints that are bent together to find the largest load: {joint: into how many angles}. A leg, and every chain from the root to a last joint that names a servo on its way."""
    J, names = mech.kin.get("joints", {}), {n.split(".")[-1] for n in mech.joints}
    by, out = {j["child"]: n for n, j in J.items()}, [LEG]
    for n in J:
        if n in names and not any(j["parent"] == J[n]["child"] for m, j in J.items() if m in names):
            chain, m = [], n
            while m:
                chain.append(m)
                body = J[m]["parent"]
                while body in (on := kinematics.carried(mech.kin)):
                    body = on[body]
                m = by.get(body)
            if set(chain) & set(direct(mech.kin)):
                root = chain[-1]                             # turning the whole module about an upright axis lifts nothing
                out.append({m: STEPS for m in reversed(chain) if m in names and not (m == root and abs(mech.ax[m][1][2]) > 0.999)})
    return out


# ------------------------------------------------------------------ the pose with the largest load
def _legs(J, angles):
    return {f"{s}{j}": v for s in ("L.", "R.", "") for j, v in angles.items() if s + j in J}


@functools.lru_cache(maxsize=2)
def _mech(kin):
    return Mechanism(json.loads(kin))


def _best(best, r, angles):
    for s, t in r.items():
        if s not in best or t["servo_kgcm"] > best[s][0]["servo_kgcm"]:
            best[s] = t, angles


def largest_run(cache, job):
    """Worker: the largest load of each servo over job['poses'], or, with 'servo', a search from one pose towards more load of that servo: every joint a step either way, the step halved when
    nothing gets better."""
    mech = _mech(job["kin"])
    model = SimpleNamespace(parts={n: SimpleNamespace(what=w) for n, w in job["what"].items()})
    W, J, best = {b: (g, np.array(c)) for b, (g, c) in job["weights"].items()}, set(mech.joints), {}

    def at(angles):
        try:
            return torques(model, mech, _legs(J, angles), W, set(job["only"]))
        except NoSolution:
            return {}

    for angles in job["poses"]:
        _best(best, at(angles), angles)
    if "servo" in job:
        n, step = job["servo"], dict(job["step"])
        while n in best and max(step.values()) > 0.5:
            was, here = best[n][0]["servo_kgcm"], best[n][1]
            for j, d in step.items():
                for e in (-d, d):
                    v = min(max(here[j] + e, job["range"][j][0]), job["range"][j][1])
                    if v != here[j]:
                        _best(best, {k: t for k, t in at({**here, j: v}).items() if k == n}, {**here, j: v})
            if best[n][0]["servo_kgcm"] <= was:
                step = {j: d / 2 for j, d in step.items()}
        best = {n: best[n]} if n in best else {}
    return {s: [t, {j: round(v, 3) for j, v in a.items()}] for s, (t, a) in best.items()}


def largest(engine, weights):
    """{servo: (row of torques(), pose)} over all chains()"""
    out = {}
    for grid in chains(engine.mech):
        for s, x in _largest(engine, weights, grid).items():
            if s not in out or x[0]["servo_kgcm"] > out[s][0]["servo_kgcm"]:
                out[s] = x
    return out


def _largest(engine, weights, grid):
    """The same over one group of joints: both sides alike through a grid over all their joints, then a search round the best pose of every servo. No proof that no pose is worse."""
    m, J = engine.model, engine.mech.joints
    R = {j: next(J[s + j] for s in ("L.", "R.", "") if s + j in J) for j in grid if any(s + j in J for s in ("L.", "R.", ""))}
    if not R:
        return {}
    axes = {j: sorted({0.0, *np.linspace(lo, hi, grid[j]).tolist()}) if grid is LEG and lo < 0 < hi and LEG[j] == 3 else np.linspace(lo, hi, grid[j]).tolist() for j, (lo, hi) in R.items()}
    rest = engine.mech.pose({})                              # only what these joints move counts, so a change elsewhere leaves the remembered result valid
    moved = {b for q in ({j: max(J[j], key=abs) / 10} for j in J if j.split(".")[-1] in grid) for b, T in engine.mech.pose(q).items() if np.abs(T - rest[b]).max() > 1e-9}
    base = dict(kin=json.dumps({**m.kin, "bodies": {b: {} for b in m.kin.get("bodies", {})}}), only=sorted(grid), what={n: p.what for n, p in m.parts.items() if n in servo_parts(m.kin)}, weights={b: (g, c.tolist()) for b, (g, c) in weights.items() if b in moved})
    version = [hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in (__file__, kinematics.__file__)]

    def ask(jobs):
        """[{servo: (load, row, angles)}] in the order of the jobs"""
        jobs = {hashlib.blake2b(json.dumps(["largest", j, version]).encode(), digest_size=16).digest(): j for j in jobs}
        r = engine.run(largest_run, jobs)[0]
        return [{s: (t["servo_kgcm"], t, a) for s, (t, a) in r[k].items()} for k in jobs]

    poses = [dict(zip(axes, v)) for v in itertools.product(*axes.values())]
    rows = ask([{**base, "poses": poses[i:i + 40]} for i in range(0, len(poses), 40)])
    step, starts = {j: (hi - lo) / (2 * (grid[j] - 1)) for j, (lo, hi) in R.items()}, []
    for s in {s: 0 for r in rows for s in r}:
        if not (s.startswith("R.") and any("L." + s[2:] in r for r in rows)):                      # both legs do the same
            best = sorted((r[s] for r in rows if s in r and r[s][0] > 0), key=lambda x: -x[0])[:STARTS]
            starts += [{**base, "poses": [a], "servo": s, "step": step, "range": R} for _, _, a in best]
    out = {}
    for r in ask(starts):
        for s, x in r.items():
            if s not in out or x[0] > out[s][0]:
                out[s] = x
    return {s: (t, _legs(J, a)) for s, (_, t, a) in out.items()}

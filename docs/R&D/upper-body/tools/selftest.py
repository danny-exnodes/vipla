"""Proof that the repaired checker and merge.py do what the upper body needs. Block-shaped torso, arm and head on the joint centres of the contract; a few minutes on a busy machine.

    "$VIPLA_PY" "docs/R&D/upper-body/tools/selftest.py" [--frozen]      --frozen: also compare lower-body/out with the frozen checker (both levels)"""
import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assemble  # noqa: E402
import merge  # noqa: E402
from wb import checks, load  # noqa: E402
from wb.kin import Mechanism  # noqa: E402
from wb.model import Model  # noqa: E402
from wb.pairs import Engine  # noqa: E402

TMP = HERE.parents[3] / "env/cache/upper-body/step1/selftest"
JOINTS = {  # name: (parent, child, point, axis, range, servo)
    "waist_yaw": ("pelvis", "abdomen", (0, 7.58, 289.5), (0, 0, 1), (-30, 30), None), "crunch": ("abdomen", "chest", (0, 7.58, 323.5), (1, 0, 0), (-25, 15), "crunch_servo"),
    "neck_yaw": ("chest", "neck", (0, 6, 404.5), (0, 0, 1), (-60, 60), None), "neck_pitch": ("neck", "head", (0, 6, 436), (1, 0, 0), (-20, 20), "neck_servo"),
    "shoulder_pitch": ("chest", "shoulder", (-43.7, -8.3, 374.4), (1, 0, 0), (-20, 90), "shoulder_servo"), "shoulder_roll": ("shoulder", "upper_arm", (-57.7, -20.3, 378.4), (0, 1, 0), (0, 90), None),
    "elbow": ("upper_arm", "forearm", (-74.2, -20.1, 327.5), (1, 0, 0), (-90, 70), None)}
STS, SCS = "Feetech STS3032", "Feetech SCS0009"
BLOCKS = {  # module: {part: (body, copies, low corner, high corner, text)}
    "torso": {"abdomen_block": ("abdomen", 1, (-20, -8, 291), (20, 22, 312), "resin"), "crunch_servo": ("abdomen", 1, (-10, 0, 313), (10, 12, 320), STS), "chest_block": ("chest", 1, (-38, -15, 336), (38, 25, 395), "resin"),
              "shoulder_servo": ("chest", 2, (-41, -14, 365), (-38.2, -2, 385), STS)},
    "arm": {"shoulder_block": ("shoulder", 2, (-57, -18, 366), (-45, 2, 383), "resin"), "upper_arm_block": ("upper_arm", 2, (-82, -28, 337), (-62, -12, 375), "resin"), "forearm_block": ("forearm", 2, (-84, -28, 240), (-70, -12, 325), "resin")},
    "head": {"neck_block": ("neck", 1, (-6, 0, 398), (6, 12, 425), "resin"), "neck_servo": ("head", 1, (-10, 0, 428), (10, 12, 445), SCS), "head_block": ("head", 1, (-18, -14, 446), (18, 26, 466), "resin")}}


def module(name, extra=None):
    """Writes TMP/<name>/out with the joints between the bodies this module has parts on, and their neighbour."""
    out, parts = TMP / name / "out", {**BLOCKS[name], **(extra or {})}
    (out / "stl").mkdir(parents=True, exist_ok=True)
    bodies = {b: {"parts": [n for n, p in parts.items() if p[0] == b]} for b in {p[0] for p in parts.values()}}
    for n, (_, _, lo, hi, _) in parts.items():
        trimesh.creation.box(bounds=(lo, hi)).export(out / "stl" / f"{n}.stl")
    J = {n: dict(parent=p, child=c, point=o, axis=a, **({"servo": s} if s else {})) for n, (p, c, o, a, _, s) in JOINTS.items() if c in bodies}
    files = dict(manifest={"parts": [dict(name=n, file=f"{n}.stl", copies=c, kind="frame", module=name, what=w) for n, (_, c, _, _, w) in parts.items()]},
                 kinematics={"joints": J, "bodies": bodies, "limits_deg": {n: {"range": JOINTS[n][4]} for n in J}, "sides": {"middle": [n for n, p in parts.items() if p[1] == 1]}})
    if name == "torso":                                      # the others have no build order
        files["build-order"] = {"plug_in": {"step": "torso straight down on the waist horn", "way_out_world": [0, 0, 1]}, "order": [{"step": "servo on the block (bench)", "parts": ["crunch_servo"], "way_out_world": [0, -1, 0]}]}
    for f, d in files.items():
        (out / f"{f}.json").write_text(json.dumps(d), encoding="utf-8")
    return out


def turn(p, joint, deg):
    """Point p turned about a joint, worked out without the checker"""
    o, a = map(np.array, JOINTS[joint][2:4])
    return Rotation.from_rotvec(np.radians(deg) * a).apply(np.array(p, float) - o) + o


def cube(p, r=3):
    return tuple(np.round(np.array(p) - r, 3).tolist()), tuple(np.round(np.array(p) + r, 3).tolist())


def say(text, ok):
    print(("ok      " if ok else "FAILED  ") + text, flush=True)
    bad.extend([] if ok else [text])


def points(kin):
    m, far = Mechanism(kin), 0.0
    q = {"waist_yaw": 30, "crunch": 15, "neck_yaw": 30}
    T = m.pose(q)
    at = lambda b, p: T[b][:3, :3] @ p + T[b][:3, 3]
    for x, b in ((-1, "shoulder"), (1, "R_shoulder")):
        p = np.array(JOINTS["shoulder_pitch"][2]) * (-x, 1, 1)
        want = turn(turn(p, "crunch", 15), "waist_yaw", 30)
        far = max(far, np.linalg.norm(at("chest", p) - want), np.linalg.norm(at(b, p) - want))
    say(f"waist yaw 30, crunch 15, neck yaw 30: both shoulder points are {far:.1e} mm from the chest at most", far < 1e-3)
    p, only = np.array([0, 20, 460.0]), m.pose({"neck_yaw": 30})
    say("neck yaw 30 turns the head and leaves both shoulders", np.allclose(only["head"][:3, :3] @ p + only["head"][:3, 3], turn(p, "neck_yaw", 30)) and np.allclose(only["shoulder"], np.eye(4)) and np.allclose(only["R_shoulder"], np.eye(4)))
    say("crunch, waist and neck are listed once, the arm joints left and right: " + ", ".join(m.joints), [n for n in m.joints if "crunch" in n] == ["crunch"] and {"waist_yaw", "neck_yaw", "neck_pitch", "L.elbow", "R.elbow"} <= set(m.joints)
        and not any(n[2:] in ("waist_yaw", "neck_yaw", "neck_pitch") for n in m.joints) and not any(b in T for b in ("R_chest", "R_abdomen", "R_head")))


def contacts(folder, level):
    with Engine(Model.load(folder), 2) as e:
        return checks.motion(e, level), {v: {frozenset((c.a, c.b)) for c, _ in checks.excess(e, [{"waist_yaw": v}])} for v in (20, -20)}


def merging(whole, mods):
    """Stand-ins go, a name that is taken gets a new one everywhere, a joint in two places is refused"""
    arm = module("arm", {"roll_servo": ("upper_arm", 2, (-100, -28, 340), (-90, -12, 350), "resin"), "stand_in": ("chest", 2, (-44.8, -14, 370), (-44, -2, 380), "resin")})
    man = json.loads((arm / "manifest.json").read_text(encoding="utf-8"))
    man["parts"][-1]["stub"] = True
    (arm / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    log = merge.merge(whole, [merge.LEGS, *mods])
    m = Model.load(whole)
    say("merge: roll_servo of the arm renamed, stand-in left out", {"roll_servo", "arm_roll_servo"} <= set(m.parts) and m.body_of("arm_roll_servo") == "upper_arm" and m.body_of("roll_servo") == "pelvis"
        and "stand_in" not in m.parts and not any("stand_in" in str(x) for x in (m.kin, m.order)) and any("renamed" in x for x in log))
    f = arm / "kinematics.json"
    kin = json.loads(f.read_text(encoding="utf-8"))
    kin["joints"]["crunch"] = dict(parent="abdomen", child="chest", point=[0, 7.58, 323.6], axis=[1, 0, 0])
    f.write_text(json.dumps(kin), encoding="utf-8")
    try:
        merge.merge(whole, [merge.LEGS, *mods])
        say("merge: crunch 0.1 mm away in the arm is refused", False)
    except SystemExit as e:
        say("merge: crunch 0.1 mm away in the arm is refused", "crunch" in str(e))
    module("arm")


def avoiding(whole, mods):
    """A block that the forearm meets only with the arm raised sideways and the elbow nearly straight: reported without 'avoid', gone with it, and reported again if the box is too small"""
    module("torso", {"planted_side": ("chest", 2, *cube(turn((-74.2, -20.1, 262), "shoulder_roll", 90)), "resin")})
    f, rows = module("arm") / "kinematics.json", []
    kin = json.loads(f.read_text(encoding="utf-8"))
    for elbow in (None, (-30, 30), (-5, 5), (-90, 70)):
        kin["avoid"] = [{"pose": {"shoulder_roll": [70, 90], "elbow": elbow}, "why": "planted"}] if elbow else []
        if elbow == (-90, 70):                               # a box round the straight pose is refused by name
            kin["avoid"][0]["pose"]["shoulder_roll"] = [0, 90]
        f.write_text(json.dumps(kin), encoding="utf-8")
        merge.merge(whole, mods)
        with Engine(Model.load(whole), 2) as e:
            if elbow == (-90, 70):
                rows.append(checks.bad_boxes(e.model))
                continue
            use = checks.poses(e.mech, "quick")[0]
            hit = [c for c in checks.motion(e, "quick")["contacts"] if {c["a"].removeprefix("R_"), c["b"].removeprefix("R_")} == {"planted_side", "forearm_block"}]
            inside = [q for q in use if elbow and any(q.get(s + "shoulder_roll", 0) >= 70 and elbow[0] <= q.get(s + "elbow", 0) <= elbow[1] for s in ("L.", "R."))]
            near = {q.get("L.elbow", 0) for q in use if q.get("L.shoulder_roll", 0) >= 70}
            rows.append((bool(hit), len(inside), sorted(near)))
    none, good, small, wrong = rows
    say(f"avoid: planted block hit without the box {none[0]}, with it {good[0]}, with a box that is too small {small[0]}; poses inside {good[1]}, elbow angles tried beside it {good[2]}",
        none[0] and not good[0] and small[0] and good[1] == small[1] == 0 and {-31, 31} <= set(good[2]))
    say(f"avoid: a box round the straight pose is a problem: {wrong}", len(wrong) == 1)
    module("arm")


def piece(arm, name, parts=(), steps=(), edits=(), finished=True):
    """parts: {name: (body, [boxes])}; edits: [(frame part, "add" or "subtract", box)]"""
    d = arm / "pieces" / name
    d.mkdir(parents=True)
    solid = lambda boxes: trimesh.boolean.union([trimesh.creation.box(bounds=b) for b in boxes], engine="manifold") if len(boxes) > 1 else trimesh.creation.box(bounds=boxes[0])
    for n, (_, boxes) in dict(parts).items():
        solid(boxes).export(d / f"{n}.stl")
    for i, (_, _, b) in enumerate(edits):
        solid([b]).export(d / f"tool{i}.stl")
    (d / "piece.json").write_text(json.dumps(dict(finished=finished, parts=[dict(name=n, file=f"{n}.stl", kind="shell", colour="white", what="resin", body=b) for n, (b, _) in dict(parts).items()], steps=list(steps),
                                                  frame_edits=[{"part": p, how: [f"tool{i}.stl"]} for i, (p, how, _) in enumerate(edits)])), encoding="utf-8")


def pieces():
    """assemble.py: a good piece with hole and boss goes in; pieces that name a missing frame part, or whose boss floats, are refused; the frame stays as it was"""
    shutil.rmtree(TMP / "pieces", ignore_errors=True)
    arm = TMP / "pieces/arm"
    shutil.copytree(module("arm"), arm / "out")
    out = lambda *p: dict(parts=[n for n in p], way_out_world=[-1, 0, 0])
    (arm / "out/build-order.json").write_text(json.dumps({"order": [dict(out("forearm_block"), step="forearm under the arm", way_out_world=[0, 0, -1]), dict(out("shoulder_block", "upper_arm_block", "forearm_block"), step="arm onto the chest", plug_in=True)]}), encoding="utf-8")
    assemble.freeze(arm, None)
    was = assemble.shas(arm / "frame")
    hook = [{"part": "a_plate", "hook": "peg", "bend_mm": 0.2, "strain_percent": 2.0}]
    piece(arm, "plate", {"a_plate": ("upper_arm", [((-85, -28, 340), (-82, -12, 372)), ((-82.5, -22, 353), (-78, -18, 357))])}, [dict(out("a_plate"), step="plate", snap=hook)],
          [("upper_arm_block", "subtract", ((-83, -22.05, 352.95), (-77.9, -17.95, 357.05))), ("forearm_block", "add", ((-88, -24, 300), (-83, -16, 306)))])
    piece(arm, "first", {"a_first": ("forearm", [((-80, -12, 270), (-74, -10, 280))])}, [dict(out("a_first"), step="strip on the forearm", way_out_world=[0, 1, 0], before=["forearm_block"], goes_with="forearm_block")])
    piece(arm, "last", {"a_last": ("upper_arm", [((-80, -12, 350), (-74, -10, 360))])}, [dict(out("a_last"), step="cover after the plug-in", way_out_world=[0, 1, 0], after=["plate", "upper_arm_block"])])
    piece(arm, "ghost", {"a_ghost": ("upper_arm", [((-80, -12, 362), (-74, -10, 366))])}, [dict(out("a_ghost"), step="ghost")], [("a_no_such_part", "subtract", ((-80, -13, 363), (-79, -12, 364)))])
    piece(arm, "floating", edits=[("forearm_block", "add", ((-100, -24, 300), (-95, -16, 306)))])
    piece(arm, "early", {"a_early": ("upper_arm", [((-1, -1, 0), (0, 0, 1))])}, [dict(out("a_early"), step="early")], finished=False)
    log, refused, edits, use = assemble.assemble(arm)
    say(f"assemble: in {list(use)}, refused {refused}", list(use) == ["first", "last", "plate"] and set(refused) == {"ghost", "floating"} and "a_no_such_part" in refused["ghost"])
    say(f"assemble: not finished is named: {log}", any("early" in t for t in log))
    m = Model.load(arm / "out")
    grown = {n: round(m.solids[n].volume() - Model.load(arm / "frame").solids[n].volume(), 2) for n in ("upper_arm_block", "forearm_block")}
    say(f"assemble: hole and boss change the frame parts by {grown} mm3, the frozen frame stays", abs(grown["upper_arm_block"] + 4.1 * 4.1 * 4.1) < 0.1 and abs(grown["forearm_block"] - 240) < 48.1 and assemble.shas(arm / "frame") == was)
    steps = [(s["step"], s["parts"]) for s in m.order["order"]]
    say(f"assemble: order {[s for s, _ in steps]}", [s for s, _ in steps] == ["strip on the forearm", "forearm under the arm", "plate", "arm onto the chest", "cover after the plug-in"]
        and "a_first" in steps[1][1] and {"a_first", "a_plate"} <= set(steps[3][1]) and "a_last" not in steps[3][1])
    with Engine(m, 2) as e:
        r = checks.report(e, "quick")
    bad_ = [p for p in r["problems"] if not p.startswith("loose")]
    say(f"assemble: the checker reads the result, {r['parts']} parts, no problem but loose test blocks: {bad_ or 'none'}", r["parts"] == 6 and not bad_)
    now = assemble.shas(arm / "out")
    assemble.assemble(arm, ["plate"], TMP / "pieces/own")
    assemble.assemble(arm)
    say("assemble: a second run gives the same files; --to does not touch out", assemble.shas(arm / "out") == now and len(Model.load(TMP / "pieces/own").parts) == 4)
    (arm / "out/stl/forearm_block.stl").write_bytes((arm / "frame/stl/shoulder_block.stl").read_bytes())
    try:
        assemble.assemble(arm)
        say("assemble: a file in out that others wrote is not replaced", False)
    except SystemExit as e:
        say("assemble: a file in out that others wrote is not replaced", "forearm_block" in str(e))


def frozen():
    """lower-body/out: the same verdict, poses and lists from both checkers"""
    for level in ("quick", "full"):
        got = []
        for tool in (HERE.parent / "wb.py", HERE / "wb.py"):
            f = TMP / f"{tool.parent.name}-{level}.json"
            subprocess.run([sys.executable, str(tool), "check", str(merge.LEGS), "--jobs", "2", "--json", str(f), *(["--full"] if level == "full" else [])], stdout=subprocess.DEVNULL)
            r = json.loads(f.read_text(encoding="utf-8"))
            got.append({k: v for k, v in r.items() if k not in ("times", "pairs")})
            got[-1]["escape"].pop("searched")                # how many were not remembered
        diff = [k for k in got[0] if got[0][k] != got[1].get(k)]
        say(f"lower-body/out {level}: ok {got[1]['ok']}, {got[1]['motion']['poses']} poses, frozen {got[0]['motion']['poses']}, different entries: {diff or 'none'}", not diff)


bad = []
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    TMP.mkdir(parents=True, exist_ok=True)
    mods = [module("torso"), module("head"), module("arm")]
    whole = TMP / "whole"
    log = merge.merge(whole, [merge.LEGS, *mods, TMP / "missing" / "out"])
    print("\n".join("        merge: " + t for t in log))
    points(json.loads((whole / "kinematics.json").read_text(encoding="utf-8")))
    with Engine(Model.load(whole), 2) as e:
        r = checks.report(e, "quick")
        say(f"legs + blocks: {r['parts']} parts, {r['solids']} solids, {r['motion']['poses']} poses, problems: {r['problems'] or 'none'}", r["ok"])
        s = r["load"]["servos"]
        T = {b: gc for b, gc in load.bodies(e.model).items() if b in ("shoulder", "upper_arm", "forearm")}
        want = sum(g * (-(c - JOINTS["shoulder_pitch"][2])[2]) for g, c in T.values()) * 1e-4        # arm straight forward: the distance below the shoulder becomes the lever
        have = load.torques(e.model, e.mech, {"L.shoulder_pitch": 90})["L.shoulder_pitch"]["servo_kgcm"]
        say(f"load for the servos of crunch, neck and both shoulders; shoulder at 90 forward {have} kg cm, by hand {want:.3f}", {"crunch", "neck_pitch", "L.shoulder_pitch", "R.shoulder_pitch"} <= set(s) and abs(have - want) < 0.002)
        steps = [x for x in r["not_tested"] if "put on as one piece" in x]
        say("modules without build order are named as not tested", len(steps) == 2)

    pieces()
    merging(whole, mods)
    p = turn((-74, -20, 262), "shoulder_pitch", 45)
    module("torso", {"planted_chest": ("chest", 2, *cube(p), "resin")})
    merge.merge(whole, mods)
    mo, _ = contacts(whole, "quick")
    say("planted: arm into the chest at 45 deg forward", any({c["a"], c["b"]} == {"planted_chest", "forearm_block"} and 35 <= c["q"].get("L.shoulder_pitch", 0) <= 55 for c in mo["contacts"]))

    with Engine(Model.load(whole), 2) as e:
        rows = checks.least_table(e, "shoulder_roll", "shoulder_pitch")
        e.mech.kin["least_angle"] = [{"joint": "shoulder_roll", "against": "shoulder_pitch", "at": [r[0] for r in rows], "least": [r[1] for r in rows]}]
        swing = [{"L.shoulder_pitch": v} for v in range(-20, 91, 5)]
        before, after = (len(checks.excess(e, qs)) for qs in (swing, [checks.lifted(e.mech, q) for q in swing]))
    say(f"least outward roll by forward angle {[r[:2] for r in rows]}: {before} contacts on the way forward without it, {after} with it", before > 0 and after == 0)

    avoiding(whole, mods)
    p = turn((74, -20, 262), "waist_yaw", 20)
    module("torso", {"planted_post": ("pelvis", 1, *cube(p), "resin")})
    merge.merge(whole, mods)
    mo, yaw = contacts(whole, "full")
    row = [c for c in mo["contacts"] if {c["a"], c["b"]} == {"planted_post", "R_forearm_block"}]
    say(f"planted: right arm only, at waist yaw 20, not at -20 ({mo['poses']} poses)", bool(row) and yaw == {20: {frozenset(("planted_post", "R_forearm_block"))}, -20: set()} and not any({c["a"], c["b"]} == {"planted_post", "forearm_block"} for c in mo["contacts"]))
    if "--frozen" in sys.argv:
        frozen()
    print("ALL OK" if not bad else f"{len(bad)} FAILED")
    sys.exit(bool(bad))

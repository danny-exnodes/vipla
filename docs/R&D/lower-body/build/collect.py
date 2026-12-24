"""Collects the complete lower body from its sources into ../out: stl/ (every left and middle part once), manifest.json, kinematics.json. No shape is made here.

    "$VIPLA_PY" collect.py          # after ../../leg-snap/build/assemble.py + kinematics.py and ../../hip-pelvis/build/write_hip.py + module.py
Leg parts (also those of the hip zone): ../../leg-snap/build/out/stl. Hip module: ../../hip-pelvis/out/stl. Right side = mirror x -> -x.
Shin armour in halves and split ankle ring: ../../shin-halves/final and ../../shin-halves/ankle-ring; they replace the leg parts named in REMOVED.
Spear behind the thigh and trapezoid plug of the stand socket, with both thigh shells and the rear plate they sit in: ../../thigh-hip-covers/final."""
import hashlib
import json
import os
import pathlib
import re
import shutil

import numpy as np
import trimesh

R = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", R.parent))       # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
LEG, HIP, OUT = RD / "leg-snap/build/out", RD / "hip-pelvis/out", R / "out"
SHIN, RING, COVERS = RD / "shin-halves/final", RD / "shin-halves/ankle-ring", RD / "thigh-hip-covers/final"
REMOVED = {"shin_shell", "ankle_core", "ankle_column"}
TEXT = {"ankle_pin_roll": ("shut in by ankle_column", "shut in by ankle_ring_inn"),   # texts of kept parts that name a removed one
        "ankle_ring_inn": ("inner half", "tough resin; inner half"), "ankle_ring_out": ("outer half", "tough resin; outer half")}
REAM = "; drawn at pin size without interference: open the printed hole with a reamer 0.02 under the pin ({}), estimate"
TEXT_HIP = {  # hip module: resin type as the leg parts give it (tough for everything with spring tongues, hooks, split pegs, crush ribs or pressed pins), and what differs from the text of the source
    "pelvis_frame": ("resin, one piece", "tough resin, one piece; spring tongue under the stand socket"), "hip_yoke": ("resin, one piece", "tough resin, one piece"), "hip_flange": ("resin, one piece", "tough resin, one piece"),
    "roll_cover": ("resin; slides in from the front over the roll servo", "tough resin; slides in from the front over the roll servo, a spring arm clicks behind the rail of pelvis_frame, two ledges stop it in front"),
    "spacer_pitch": ("resin sleeve", "tough resin; sleeve"), "spacer_roll": ("resin sleeve", "tough resin; sleeve"),
    "roll_shaft": ("light press fit in pelvis_frame", "light press fit in pelvis_frame" + REAM.format("3.98") + "; "),
    "crotch_strut": ("resin; one 3 mm peg with crush ribs in pelvis_frame, through belt_liner", "tough resin; one 3 mm peg with crush ribs in pelvis_frame, through a hole of belt_liner with 0.07 mm of air"),
    **{n: ("pressed into hip_flange", "pressed into hip_flange" + REAM.format(d)) for n, d in dict(pitch_shaft="3.98", flange_pin_3="2.98", flange_pin_2="1.98", pitch_arm_pin="1.98").items()}}
BANNED = re.compile(r"screw|glue|tapp|thread|filler|\bnuts?\b|\bM\d(\.\d)?\b", re.I)
RIGHT = "left, mirror x -> -x for the right"
read = lambda f: json.loads(f.read_text(encoding="utf-8"))
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()


def unique(p):
    """Same form as the leg manifest (the ankle covers have link "core" there). Paint areas are named once in the whole robot: the main area like its part, the others with the side of the half."""
    side = p["name"][-4:] if p["name"].endswith(("_out", "_inn")) and not p["name"].startswith("cup_") else ""
    names = [p["name"] if i == 0 else a + side for i, a in enumerate(p["paint"])]
    return {**p, **({"link": "core"} if p["name"].startswith("ankle_ring") else {}), "paint": dict(zip(names, p["paint"].values()))}


def tidy(f, paint):
    """A cut leaves paint areas empty or with a few sliver triangles on one half: these go to the main area, the others are numbered again. Shape unchanged. -> paint"""
    b = bytearray(f.read_bytes())
    a = np.frombuffer(b, np.dtype([("g", "V48"), ("a", "<u2")]), offset=84)
    n = np.bincount(a["a"], minlength=len(paint))
    keep = [i for i in range(len(paint)) if i == 0 or n[i] > 5]
    new = np.array([keep.index(i) if i in keep else 0 for i in range(len(n))], "<u2")
    a["a"][:] = new[a["a"]]
    f.write_bytes(b)
    return {k: v for i, (k, v) in enumerate(paint.items()) if i in keep}


def run():
    leg, hip = read(LEG / "stl/manifest.json")["parts"], read(HIP / "manifest.json")["parts"]
    names = {p["name"] for p in leg}
    for p in hip:                                            # the leg parts in the hip folder must be the same files
        if p["name"] in names:
            assert sha(HIP / "stl" / p["file"]) == sha(LEG / "stl" / p["file"]), p["name"] + ": hip-pelvis/out is older than the leg, run module.py"
    shutil.rmtree(OUT / "stl", ignore_errors=True)
    (OUT / "stl").mkdir(parents=True)
    shin, ring, covers = read(SHIN / "parts.json"), read(RING / "parts.json"), read(COVERS / "parts.json")
    assert set(shin["removed"]) | {p["replaces"] for p in ring["parts"]} == REMOVED
    new = {p["name"]: (unique(p), d / "stl") for q, d in ((shin, SHIN), (ring, RING), (covers, COVERS)) for p in q["parts"]}
    body = {**{p["name"]: "shin" for p in shin["parts"]}, **{p["name"]: "ankle_cross" for p in ring["parts"]}, **{n: b for n, b in covers["body"].items() if b != "pelvis"}}      # the pelvis parts keep their body
    covers_hip = {n: new.pop(n) for n, b in covers["body"].items() if b == "pelvis"}
    todo = [new.pop(p["name"], None) or (p, LEG / "stl") for p in leg if p["name"] not in REMOVED]      # changed parts keep their place in the list
    parts = []                                               # shapes of 9 parts are repaired afterwards by repairs.py
    for p, src in todo + list(new.values()) + [covers_hip.get(p["name"]) or (p, HIP / "stl") for p in hip if p["name"] not in names]:
        shutil.copyfile(src / p["file"], OUT / "stl" / p["file"])
        m = trimesh.load(OUT / "stl" / p["file"])
        q = {k: v for k, v in p.items() if k not in ("change", "state", "replaces", "material")}
        if p["name"] in TEXT:
            assert TEXT[p["name"]][0] in q["what"], p["name"]
            q["what"] = q["what"].replace(*TEXT[p["name"]])
        if q.get("module") in ("hip", "stand") and p["name"] not in covers_hip or p["name"] in covers_hip:      # hip module
            a, b = TEXT_HIP.get(p["name"], ("resin;", "tough resin;"))
            if p["name"] in TEXT_HIP or q["what"].startswith("resin;"):
                assert a in q["what"], p["name"]
                q["what"] = q["what"].replace(a, b, 1).replace("; ,", ",")
        q.update(module=p.get("module", "leg"), side=p.get("side", RIGHT), copies=p.get("copies", 2), watertight=bool(m.is_watertight), bodies=int(m.body_count))
        if p["name"] in body:
            q["paint"] = tidy(OUT / "stl" / p["file"], q["paint"])
        parts.append(q)
    bad = [p["name"] for p in parts if BANNED.search(p["name"] + " " + p["what"])]
    assert not bad, bad
    areas = [a for p in parts for a in p["paint"]]
    assert len(areas) == len(set(areas)), "paint area named twice"
    assert not [p["name"] for p in parts if any(n in p.get("what", "") for n in REMOVED)]
    assert all(p["watertight"] and p["bodies"] == 1 for p in parts), [p["name"] for p in parts if not p["watertight"] or p["bodies"] != 1]
    man = dict(frame="world mm, left leg, mean concept stance; the right side is its mirror image", note="Complete lower body: legs, hips, pelvis. Every part once; copies = how many one robot needs (2 = also mirrored, x -> -x). Paint areas: attribute bytes of each STL triangle = index in 'paint'",
               sources=dict(leg="docs/R&D/leg-snap/build/out/stl", hip="docs/R&D/hip-pelvis/out/stl", shin_armour="docs/R&D/shin-halves/final/stl", ankle_ring="docs/R&D/shin-halves/ankle-ring/stl", covers="docs/R&D/thigh-hip-covers/final/stl"), parts=parts)
    for f in (OUT / "manifest.json", OUT / "stl/manifest.json"):
        f.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    # joints
    k, lim = read(HIP / "kinematics.json"), read(HIP / "limits.json")["smallest_roll_with_both_knees_alike"]
    own = read(LEG / "kinematics.json")
    for b, v in own["bodies"].items():                       # members of the leg bodies from the present leg
        k["bodies"][b]["parts"] = [n for n in v["parts"] if n not in REMOVED and n not in body] + [n for n, c in body.items() if c == b]
    for q in ("frames", "sliders", "knee_drive"):
        k[q] = own[q]
    k["open"] = ["chest and waist pitch are not part of this module", "print tolerances and gear play are not modelled"]
    k["joints"]["knee_servo_shaft"].pop("servo_case_direction", None)
    k["limits_deg"] = dict(hip_pitch=dict(range=[-10, 45], plus="leg forward"), hip_roll=dict(range=[-5, 20], plus="foot outward"), knee=dict(range=[-1, 90], plus="foot to the rear"), ankle_pitch=dict(range=[-18, 18], plus="toes up"), ankle_roll=dict(range=[-9, 9]), waist_yaw=dict(range=[-30, 30]),
                           note="software limits, no hard stops")
    ps = sorted({int(q.split()[3]) for q in lim})
    k["both_knees_alike"] = dict(what="smallest outward hip roll (deg) of both legs when both knees are bent alike; use the larger value between two entries. One bent leg beside a straight one is free over the whole range", hip_pitch=ps,
                                 smallest_roll={n: [lim[f"knee {n} pitch {p}"] for p in ps] for n in sorted({int(q.split()[1]) for q in lim})})
    placed = [n for v in k["bodies"].values() for n in v["parts"]]
    assert sorted(placed) == sorted(p["name"] for p in parts), set(placed) ^ {p["name"] for p in parts}
    (OUT / "kinematics.json").write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(parts), "different parts,", sum(p["copies"] for p in parts), "in the robot;", k["both_knees_alike"]["smallest_roll"])


if __name__ == "__main__":
    run()

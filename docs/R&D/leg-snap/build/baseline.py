"""Score of the builder's present left leg (vpii-modular/leg2_L) against the concept:  "$VIPLA_PY" baseline.py
Writes baseline.json and baseline.png. The leg is moved rigidly from the VPII rest pose into the concept stance, knee on knee."""
import json
import pathlib
import sys

import numpy as np

import score
from kit import CAM, CLASSES, F_leg, Mesh, ROOT, ZONES, read_stl

SRC = ROOT / "docs/vipla/armors/Tusker/vpii-modular/leg2_L"
# colour letter -> classes it may stand for; every part gets the one that matches the concept best (benefit of the doubt)
MAY = {"T": ["white"], "V": ["gold"], "C": ["carbon", "mesh", "black"], "M": ["gunmetal", "black"], "K": ["gunmetal", "black"], "S": ["black", "gunmetal"]}
AS = {"thigh_liner_front": "thigh_carbon_front", "thigh_liner_back": "thigh_carbon_rear", "thigh_outer": "thigh_shell_outer", "thigh_rear": "thigh_shell_outer", "thigh_front": "thigh_shell_outer",
      "thigh_inner": "thigh_shell_inner", "thigh_wedge": "thigh_gold", "thigh_slot": "thigh_slot_insert", "knee_core": "knee_skirt", "knee_guard": "knee_cap",
      "knee_plate_out": "knee_disc_out", "knee_plate_in": "knee_disc_in", "shin_front": "shin_shell", "shin_crest": "shin_shell", "shin_slide": "shin_shell", "shin_calf": "shin_shell",
      "shin_liner_back": "calf_strip", "ankle_ball": "ankle_core", "ankle_cup": "ankle_core", "foot_sole": "sole_outsole", "foot_liner_front": "foot_core", "foot_liner_back": "foot_core",
      "foot_toe": "toe_cap", "foot_instep": "instep_plate", "foot_heel": "heel_shell", "foot_strap": "foot_strap"}


def zone(n, link):
    for k in ("thigh", "knee", "shin", "foot"):
        if n.startswith(k):
            return k
    return "foot" if n.startswith("ankle") or link in ("ankle", "foot") else "knee" if link in ("block", "klink", "khorn", "krod") else "shin" if link in ("shin", "sfront") or link.startswith("a") else "thigh"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    A = F_leg @ np.linalg.inv(np.array(CAM["vpii_rest_leg_to_world_L"]))
    man = json.loads((SRC / "modules.json").read_text(encoding="utf-8"))["modules"]
    M = {}
    for n, m in man.items():
        v, t = read_stl(SRC / f"{n}.stl")
        M[n] = Mesh(v @ A[:3, :3].T + A[:3, 3], t, m["bodies"], name=n, colour=MAY[m["color"]][0], zone=zone(n, m["link"]), link=m["link"], ref=AS.get(n, ""))
    sc = score.Scene(M)
    H = np.zeros((len(M), 8))
    for v in list(score.VIEWS)[:6]:
        g = score.one(sc, v, None, "view")["img"]
        ok = (g["ib"] >= 0) & g["area"]
        np.add.at(H, (sc.of[g["ib"][ok]], g["q_cls"][ok]), 1)
    for (n, m), h in zip(M.items(), H):
        m.colour = max(MAY[man[n]["color"]], key=lambda c: h[CLASSES.index(c)])
    r = score.run(M, None, out=pathlib.Path(__file__).with_name("baseline.png"))
    mean = score.run(M, None, stance="mean", quiet=True)
    doc = dict(what="Builder's present leg (generation 3, vpii-modular/leg2_L) against the concept, knee placed on knee, straight pose", colours_given={n: m.colour for n, m in M.items()},
               result=r, common_stance={"mean": mean["mean"], "zones": mean["zones"]})
    pathlib.Path(__file__).with_name("baseline.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print({z: sum(m.zone == z for m in M.values()) for z in ZONES})


if __name__ == "__main__":
    main()

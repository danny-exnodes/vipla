"""Is every part below the knee held? Each part (and each group that could leave together) is pushed 1.2 mm in 26 directions against all other solids, hooks as printed.
A direction counts as stopped when more than 0.01 mm3 overlap is reached beyond the finished state. Writes out/snap-lower-hold.json.

    "$VIPLA_PY" snap_lower_hold.py        # after assemble.py"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import assemble as A  # noqa: E402
from kit import F_leg  # noqa: E402

doc = json.loads((A.OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]
G = {n: A.man(m) for n, m in A.load(whole=True).items()}
B = {n: A.bb(g) for n, g in G.items()}
MINE = [p["name"] for p in doc if p["link"] in ("shin", "ankle", "foot") or "ankle" in p["link"] or (p["link"] == "core" and p["zone"] == "foot")]
SOLE = ["foot_base", "foot_core", "toe_cap", "heel_shell", "heel_tab", "instep_plate", "foot_strap", "foot_disc_out", "foot_disc_in", "sole_welt", "sole_outsole"]
GROUPS = {"white shell with strip and collar": ["shin_shell", "calf_strip", "ankle_core"], "white shell with strip, collar, cups, plugs": ["shin_shell", "calf_strip", "ankle_core", "cup_liner_out", "cup_liner_inn", "cup_plug_out", "cup_plug_in"],
          "post with inlay": ["knee_post_frame", "knee_post_insert"], "yoke with both cranks": ["servo_clamp_mid", "ankle_horn_upper", "ankle_horn_lower", "ankle_ball_pin_upper", "ankle_ball_pin_lower"],
          "top clamp with upper crank": ["servo_clamp_top", "ankle_horn_upper", "ankle_ball_pin_upper"], "shoe with pins": [*SOLE, "sole_pin_1", "sole_pin_2", "sole_pin_3"], "sole": ["sole_welt", "sole_outsole"],
          "disc and hub out": ["ankle_disc_out", "ankle_hub_out"], "disc and hub in": ["ankle_disc_in", "ankle_hub_in"], "both discs, hubs, pin": ["ankle_disc_out", "ankle_hub_out", "ankle_disc_in", "ankle_hub_in", "ankle_pin_pitch"],
          "upper rod with cups": ["ankle_rod_upper", "ankle_cup_upper_horn", "ankle_cup_upper_foot"], "lower rod with cups": ["ankle_rod_lower", "ankle_cup_lower_horn", "ankle_cup_lower_foot"]}
D = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float)
D /= np.linalg.norm(D, axis=1, keepdims=True)
out = {}
for name, parts in {**{n: [n] for n in MINE}, **GROUPS}.items():
    near = [(a, b) for a in parts for b in G if b not in parts and A.close(G[a], G[b], 1.3)]
    base = {p: float((G[p[0]] ^ G[p[1]]).volume()) for p in near}
    r = []
    for d in D:
        v, hit = F_leg[:3, :3] @ d, None
        for s in (0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0, 1.2):
            g = {a: G[a].translate((s * v).tolist()) for a in parts}
            w = max(((float((g[a] ^ G[b]).volume()) - base[a, b], b) for a, b in near), default=(0, ""))
            if w[0] > 0.01:
                hit = (s, w[1])
                break
        r.append(dict(way=d.round(2).tolist(), stopped_at_mm=hit and hit[0], by=hit and hit[1]))
    free = [q["way"] for q in r if q["stopped_at_mm"] is None]
    out[name] = dict(parts=parts, free_ways=free, largest_play_mm=max([q["stopped_at_mm"] or 9 for q in r]), stopped_by=sorted({q["by"] for q in r if q["by"]}), ways=r)
    print(f"{name:42s} play {out[name]['largest_play_mm']:4} free {free} by {', '.join(out[name]['stopped_by'])}", flush=True)
(A.OUT / "snap-lower-hold.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

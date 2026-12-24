"""Tests of the saved lower body.   "$VIPLA_PY" check.py [static] [hold] [score]   -> ../out/check.json, ../out/score.json, ../out/score.png
static  every pair of all parts, left, middle and right (R_*), straight pose
hold    the changed parts pushed 1.2 mm in 26 directions against everything else, hooks as printed: a way counts as stopped above 0.01 mm3 beyond the rest pose
Motion: motion.py for the shin and ankle parts; all others ../../hip-pelvis/build/interface_check.py, ../../leg-snap/motion/knee_sweep.py. Holding of the shin and ankle parts: escape.py. Split pegs: snap_peg_check.py (leg), stud_check.py (armour)."""
import json
import os
import pathlib
import sys

import numpy as np

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))      # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
LEG, HIP, OUT = RD / "leg-snap/build", RD / "hip-pelvis", LB / "out"
sys.path[:0] = [str(LEG)]
sys.path.append(str(HIP / "build"))
import assemble as A  # noqa: E402
import frame_pelvis as FP  # noqa: E402

MAN = {p["name"]: p for p in json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))["parts"]}
SKIP = ("stand_plug",)                                       # only while the robot is off its stand: its socket holds the tube here; tested by itself in static() and hold()


def solids():
    G = {n: A.man(m) for n, m in A.load(OUT / "stl", whole=True).items() if n not in SKIP}
    G.update({"R_" + n: G[n].mirror((1, 0, 0)) for n in list(G) if MAN[n]["copies"] == 2})
    return G


def plug():
    return A.man(A.load(OUT / "stl", whole=True)["stand_plug"])


def static(G):
    u, l = (json.loads((LEG / f"out/snap-{n}.json").read_text(encoding="utf-8")) for n in ("upper", "lower"))
    fit = {frozenset(q[:2]) for q in u["press"]} | {frozenset(q.split(" x ")) for q in l["press"]}
    N, B, over, pairs = list(G), {n: np.array(g.bounding_box()) for n, g in G.items()}, [], 0
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            if a.startswith("R_") and b.startswith("R_"):
                continue                                     # mirror image of a left pair
            pairs += 1
            if max((B[a][:3] - B[b][3:]).max(), (B[b][:3] - B[a][3:]).max()) > 0:
                continue
            v = float((G[a] ^ G[b]).volume())
            if v > 1e-3:
                over.append([a, b, round(v, 4), "press fit of the leg" if frozenset((a, b)) in fit else ""])
    over.sort(key=lambda q: -q[2])
    print("static: solids", len(N), "pairs", pairs)
    for q in over:
        if not q[3]:
            print("  ", q)
    P = plug()
    off = [["stand_plug", n, round(v, 4)] for n, g in G.items() if n != "stand_tube" for v in [float((P ^ g).volume())] if v > 1e-3]
    print("   plug in the socket, tube away:", off or "touches nothing")
    return dict(plug_instead_of_the_tube=off, solids=len(N), pairs=pairs, overlaps=[q for q in over if not q[3]], press_fits=[q[:3] for q in over if q[3]])


HOLD = {n: [n] for n in ("hip_strut", "thigh_inner_black", "hip_well", "hip_disc", "hip_lock", "slide_stop", "slide_rod_1", "slide_rod_2", "buttock_shell", "buttock_rim", "crotch_plate", "belt_white", "belt_gold", "belt_liner", "front_cover", "rear_plate", "crotch_strut", "hip_drum", "roll_cover")}
HOLD.update({"hip_disc with hip_lock": ["hip_disc", "hip_lock"], "both rods with their clip": ["slide_rod_1", "slide_rod_2", "slide_stop"], "gold and white belt with carrier": ["belt_gold", "belt_white", "belt_liner"], "buttock shell with carrier": ["buttock_shell", "buttock_rim"],
             "outer white shell with hip_well": ["thigh_shell_outer", "hip_well"], "thigh_spear": ["thigh_spear"], "both white thigh shells with their spear": ["thigh_shell_outer", "thigh_shell_inner", "thigh_spear", "arch_side_out", "arch_side_in", "hip_well", "thigh_slot"], "stand_plug": ["stand_plug"], "whole left leg against the hip": [n for n, p in MAN.items() if p["module"] == "leg"]})


def hold(G):
    D = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], float)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    B = {n: np.array(g.bounding_box()) for n, g in G.items()}
    r, G_, B_ = {}, G, B
    for name, parts in HOLD.items():
        G, B = G_, B_
        if name == "stand_plug":                             # it stands where the tube is now
            G = {**{n: g for n, g in G_.items() if n != "stand_tube"}, "stand_plug": plug()}
            B = {n: np.array(g.bounding_box()) for n, g in G.items()}
        both = parts + ([f"R_{n}" for n in parts] if any(MAN[n]["side"] == "middle" for n in parts) and all(MAN[n]["copies"] == 2 for n in parts) else [])
        near = [(a, b) for a in both for b in G if b not in both and max((B[a][:3] - B[b][3:]).max(), (B[b][:3] - B[a][3:]).max()) < 1.3]
        base, F = {p: float((G[p[0]] ^ G[p[1]]).volume()) for p in near}, FP.L if parts[0].startswith(("hip_", "thigh", "buttock")) else np.linalg.inv(FP.Li) @ FP.Li
        free, by, play = [], set(), 0
        if name in ("slide_stop", "slide_rod_1", "slide_rod_2", "both rods with their clip"):
            F = A.FU.Fk
        elif name.startswith("whole"):
            F = FP.L
        for d in D:
            v = F[:3, :3] @ d
            for s in (.05, .1, .2, .3, .45, .6, .8, 1., 1.2):
                w = max(((float((G[a].translate((s * v).tolist()) ^ G[b]).volume()) - base[a, b], b) for a, b in near), default=(0, ""))
                if w[0] > .01:
                    by.add(w[1])
                    play = max(play, s)
                    break
            else:
                free.append(d.round(2).tolist())
        r[name] = dict(free_ways=free, largest_play_mm=play, stopped_by=sorted(by), neighbours=len({b for _, b in near}))
        print(f"hold {name:36s} play {play} free {free} neighbours {r[name]['neighbours']} by {', '.join(sorted(by))[:150]}", flush=True)
    return r


def score_():
    sys.path.insert(1, str(HIP / "concept"))
    import score
    import score_pelvis as sp
    import kit
    P = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))["parts"]
    S, X, M = kit.load(str(OUT / "stl")), {}, A.load(OUT / "stl")
    areas = {q for p in P if p["module"] == "leg" for q in p["paint"]}
    M = {n: m for n, m in M.items() if n in areas}
    import zone_pelvis as zp
    L, paint = zp.leg_meshes()
    for n, m in S.items():
        if MAN[n]["module"] == "leg" or n in ("stand_tube", "stand_plug"):
            continue
        m.link = "pelvis" if m.link in ("roll_horn", "roll_link") else m.link
        X[n] = m
    relief = kit.load(str(HIP / "out-armour/stl"))
    for n in ("hip_hose", "hip_piston", "belt_rail", "hip_rod_front", "hip_drum", "hip_drum_core"):      # paint areas of the prints
        X[n] = relief[n]
    X = {**X, "stand_plug": S["stand_plug"], "paint_inner_black": paint}
    added = {"calf_spear", "shin_crest", "crest_blade", "thigh_spear"}      # overlays the concept does not show
    white = {n: kit.Mesh(m.v, m.t, m.bodies, name=m.name, colour="white", zone=m.zone, link=m.link, ref="thigh_shell_inner" if n == "thigh_spear" else "shin_shell") if n in added else m for n, m in M.items()}
    r = dict(leg_added_pieces_as_white_shell=score.run(white, None, quiet=True), leg_rigid_added_pieces_as_white_shell=score.run(white, None, stance="mean", quiet=True), leg_without_added_pieces=score.run({n: m for n, m in M.items() if n not in added}, None, quiet=True),
             pelvis_rigid_robot=sp.run(X, stance="mean", leg=L, out=str(OUT / "score.png")), pelvis_rigid_robot_plug_as_white=sp.run({**X, "stand_plug": kit.Mesh(S["stand_plug"].v, S["stand_plug"].t, S["stand_plug"].bodies, name="stand_plug", colour="white", zone=S["stand_plug"].zone, link=S["stand_plug"].link, ref="")}, stance="mean", leg=L, quiet=True), pelvis_fitted_per_view=sp.run(X, leg=L, quiet=True), leg=score.run(M, None, quiet=True), leg_rigid=score.run(M, None, stance="mean", quiet=True))
    r = {k: {q: v[q] for q in ("mean", "views") if q in v} for k, v in r.items()}
    r["note"] = "pelvis_rigid_robot is the real robot. The pelvis score takes the visible leg as given (hip-pelvis/concept/score_pelvis.py)"
    (OUT / "score.json").write_text(json.dumps(r, indent=1, default=str), encoding="utf-8")
    print({k: {a: v["mean"][a] for a in ("sil", "colour")} for k, v in r.items() if k != "note"}, {v: (q["sil"], q["colour"]) for v, q in r["pelvis_rigid_robot"]["views"].items()})


if __name__ == "__main__":
    do = sys.argv[1:] or ["static", "hold", "score"]
    f = OUT / "check.json"
    R = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if "static" in do or "hold" in do:
        G = solids()
        for n in ("static", "hold"):
            if n in do:
                R[n] = globals()[n](G)
        f.write_text(json.dumps(R, indent=1), encoding="utf-8")
    if "score" in do:
        score_()

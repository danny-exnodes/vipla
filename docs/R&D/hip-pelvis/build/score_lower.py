"""Score of the straight lower body: pelvis zone (concept/score_pelvis.py) with the solids of ../out, and the leg zones with the changed leg parts. -> ../out/score.json, score.png"""
import json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; R = H.parent; sys.path[:0] = [str(H), str(R / "concept")]
import kit, numpy as np, score, score_pelvis as sp, zone_pelvis as zp, assemble as A
O = R / "out"; man = {p["name"]: p for p in json.load(open(O / "manifest.json"))["parts"]}
S = kit.load(str(O / "stl")); L, paint = zp.leg_meshes(); X = {}
for n, m in S.items():
    if man[n]["module"] == "leg" or n in ("stand_tube", "stand_plug"): continue
    m.link = "pelvis" if m.link in ("roll_horn", "roll_link") else m.link; X[n] = m
for n in ("hip_hose", "hip_piston", "belt_rail", "hip_rod_front", "hip_drum", "hip_drum_core"):       # paint areas of the prints: the reliefs, a hair in front
    X[n] = kit.load(str(R / "out-armour/stl"))[n]
r = dict(pelvis_on_stand_tube_hidden=sp.run({**X, "paint_inner_black": paint}, leg=L, quiet=True), pelvis=sp.run({**X, "stand_plug": S["stand_plug"], "paint_inner_black": paint}, leg=L, out=str(O / "score.png")))
r["pelvis_rigid_robot"] = sp.run({**X, "stand_plug": S["stand_plug"], "paint_inner_black": paint}, stance="mean", leg=L, quiet=True)
M0 = A.load(); M = {n: m for n, m in M0.items()}; new = A.load(O / "stl"); names = [p for p in man if man[p]["module"] == "leg"]; whole = {q for n in names for q in man[n]["paint"]}
M = {n: m for n, m in M.items() if n not in whole and not n.startswith("screw_hip")}; M.update({n: m for n, m in new.items() if n in whole})
for k, D in (("leg", M), ("leg_before", {n: m for n, m in M0.items()})): q = score.run(D, None, quiet=True) if "quiet" in score.run.__code__.co_varnames else score.run(D, None); r[k] = {a: q[a] for a in ("mean",) if a in q}
print({v: (q["sil"], q["colour"]) for v, q in r["pelvis_rigid_robot"]["views"].items()})
json.dump(r, open(O / "score.json", "w"), indent=1, default=str); print({k: {a: v["mean"][a] for a in ("sil", "colour")} for k, v in r.items()})

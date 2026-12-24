"""explode.py <merged folder> <out.png> [angle,height]...: upper body pulled apart along the ways out of the build order. Every step moves its parts: whole module 70 mm, armour 26 mm, frame 14 mm. A look at the parts, not a proof of anything."""
import json, pathlib, sys
UB = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(UB / "tools"))
import numpy as np
from PIL import Image
import view as W, kit
F = pathlib.Path(sys.argv[1]); man = json.loads((F / "manifest.json").read_text(encoding="utf-8")); order = json.loads((F / "build-order.json").read_text(encoding="utf-8"))["order"]; mod = {p["name"]: p["module"] for p in man["parts"]}; owner = {}
for p in man["parts"]:
    for a in (p.get("paint") if len(p.get("paint") or {}) > 1 else {p["name"]: 0}): owner.setdefault(a, []).append(p["name"])
D = {n: np.zeros(3) for n in mod}
for s in order:
    if mod.get(s["parts"][0]) == "lower-body": continue
    w = s.get("way_out_world")
    if w is None: q = np.array(s["path"][-1], float).reshape(4, 4) if s.get("path") else np.eye(4); w = q[:3, 3]
    w = np.array(w, float); l = np.linalg.norm(w)
    if l < 1e-6: continue
    n = len(s["parts"]); d = 70 if n > 25 else 14 if "frame" in s.get("group", "") else 26
    for p in s["parts"]: D[p] += w / l * d
W.HEIGHT = 1300; P = W.parts(F); seen, V, tri, of, rgb, n = {}, [], [], [], [], 0
for p in P:
    k = seen.get(p["name"], 0); seen[p["name"]] = k + 1; part = owner[p["name"]][min(k, len(owner[p["name"]]) - 1)]
    if mod[part] == "lower-body": continue
    for sd in p["sides"]:
        v = p["v"] + D[part]
        if sd == "R": v = v @ kit.MIRROR[:3, :3].T + kit.MIRROR[:3, 3]
        V.append(v); tri.append(p["t"] + n); of.append(np.full(len(p["t"]), len(rgb))); n += len(v)
    rgb.append(p["rgb"])
V, tri, of = np.concatenate(V), np.concatenate(tri).astype(np.int32), np.concatenate(of); ims = []
for a in sys.argv[3:] or ["35,15"]: M = W.free_camera(V, tuple(map(float, a.split(",")))); ims.append(W.draw(M, V, tri, of, rgb, W.window(M, V)))
S = Image.new("RGB", (sum(i.width + 6 for i in ims), W.HEIGHT)); x = 0
for i in ims: S.paste(i, (x, 0)); x += i.width + 6
S.save(sys.argv[2]); print("written:", sys.argv[2])

"""pose_view.py <merged folder> <out.png> <pose.json or {}> <angle,height>...: the robot in a pose (joints as in kinematics.json, solved by the checker's own kinematics), free views beside each other"""
import json, pathlib, sys
UB = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(UB / "tools"))
import numpy as np
from PIL import Image
import view as W, kit
from wb.kin import Mechanism
from wb.model import Model
F, out, q = pathlib.Path(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3]); m = Model.load(F); mech = Mechanism(m.kin); T0, T = mech.pose({}), mech.pose(q)
W.HEIGHT = 900; P = W.parts(F); man = json.loads((F / "manifest.json").read_text(encoding="utf-8")); owner = {}
for p in man["parts"]:
    for a in (p.get("paint") if len(p.get("paint") or {}) > 1 else {p["name"]: 0}): owner.setdefault(a, []).append(p["name"])
seen, V, tri, of, rgb, n = {}, [], [], [], [], 0
for i, p in enumerate(P):
    k = seen.get(p["name"], 0); seen[p["name"]] = k + 1; part = owner[p["name"]][min(k, len(owner[p["name"]]) - 1)]
    for sd in p["sides"]:
        name = ("R_" if sd == "R" else "") + part; b = m.body_of(name); M = T[b] @ np.linalg.inv(T0[b]) @ (kit.MIRROR if sd == "R" else np.eye(4))
        V.append(p["v"] @ M[:3, :3].T + M[:3, 3]); tri.append(p["t"] + n); of.append(np.full(len(p["t"]), i)); n += len(p["v"])
V, tri, of, rgb = np.concatenate(V), np.concatenate(tri).astype(np.int32), np.concatenate(of), [p["rgb"] for p in P]; ims = []
for a in sys.argv[4:]: M = W.free_camera(V, tuple(map(float, a.split(",")))); ims.append(W.draw(M, V, tri, of, rgb, W.window(M, V)))
S = Image.new("RGB", (sum(i.width + 6 for i in ims), W.HEIGHT)); x = 0
for i in ims: S.paste(i, (x, 0)); x += i.width + 6
S.save(out); print("written:", out)

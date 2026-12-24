"""shows.py <merged folder> <out.json>: how much more of the frame is seen when one joint moves. Four free views; area = seen area of frame parts (kind not shell) in mm2 in the picture plane, moved pose less straight pose; place = middle of the newly seen part in the coordinates of the straight pose"""
import json, pathlib, sys
UB = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(UB / "tools"))
import numpy as np
import view as W, kit, score
from wb.kin import Mechanism
from wb.model import Model
from wb.pairs import low_priority
low_priority(); F = pathlib.Path(sys.argv[1]); m = Model.load(F); mech = Mechanism(m.kin); T0 = mech.pose({}); P = W.parts(F); man = json.loads((F / "manifest.json").read_text(encoding="utf-8")); owner, kind = {}, {p["name"]: (p["kind"], p["module"]) for p in man["parts"]}
for p in man["parts"]:
    for a in (p.get("paint") if len(p.get("paint") or {}) > 1 else {p["name"]: 0}): owner.setdefault(a, []).append(p["name"])
VIEWS = {"front": (0, 10), "left side": (90, 10), "back": (180, 10), "front left above": (35, 30)}; H = 1400
def look(q, views):
    T = mech.pose(q); seen, V, V0, tri, of, names, n = {}, [], [], [], [], [], 0
    for p in P:
        k = seen.get(p["name"], 0); seen[p["name"]] = k + 1; part = owner[p["name"]][min(k, len(owner[p["name"]]) - 1)]
        for sd in p["sides"]:
            name = ("R_" if sd == "R" else "") + part; b = m.body_of(name); mir = kit.MIRROR if sd == "R" else np.eye(4); M = T[b] @ np.linalg.inv(T0[b]) @ mir
            V.append(p["v"] @ M[:3, :3].T + M[:3, 3]); V0.append(p["v"] @ mir[:3, :3].T + mir[:3, 3]); tri.append(p["t"] + n); of.append(np.full(len(p["t"]), len(names))); names.append(name); n += len(p["v"])
    V, V0, tri, of = np.concatenate(V), np.concatenate(V0), np.concatenate(tri).astype(np.int32), np.concatenate(of); C0 = V0[tri].mean(1); out = {}
    for v in views:
        A = W.free_camera(V0, VIEWS[v]); box = W.window(A, V0, .25); k = H / (box[3] - box[1]); score.W, score.H = int((box[2] - box[0]) * k), H
        ib, _ = score.raster(V, tri, np.array([[k, 0, -k * box[0]], [0, k, -k * box[1]], [0, 0, 1]]) @ A); t = ib[ib >= 0]; mm2 = 1 / (2 * k) ** 2      # 2 px per mm at the middle of the robot
        for i in np.unique(of[t]):
            w = t[of[t] == i]; out[v, names[i]] = (len(w) * mm2, C0[w].mean(0))
    return out
JOBS = [("crunch", a, {"crunch": a}) for a in (-25, 15)] + [("waist_yaw", 30, {"waist_yaw": 30})] + [("neck_yaw", 60, {"neck_yaw": 60})] + [("neck_pitch", a, {"neck_pitch": a}) for a in (-15, 20)] + [("shoulder_pitch", a, {"L.shoulder_pitch": a}) for a in (-20, 90)] + [("shoulder_roll", a, {"L.shoulder_roll": a}) for a in (45, 80)] + [("arm_twist", a, {"L.shoulder_pitch": 45, "L.arm_twist": a}) for a in (-45, 45)] + [("elbow", a, {"L.elbow": a}) for a in (-90, 35, 70)] + [("wrist", a, {"L.wrist": a}) for a in (-90, 90)]
base = {(): look({}, VIEWS)}; base["t"] = look({"L.shoulder_pitch": 45}, VIEWS); R = []
for j, a, q in JOBS:
    n, o = look(q, VIEWS), base["t"] if j == "arm_twist" else base[()]; best = []
    for v in VIEWS:
        d = {p: n[v, p][0] - o.get((v, p), (0,))[0] for (w, p) in n if w == v and kind[p.removeprefix("R_")][0] != "shell" and kind[p.removeprefix("R_")][1] != "lower-body"}
        up = sorted(((x, p) for p, x in d.items() if x > 3), reverse=True); best.append((sum(x for x, _ in up), v, up))
    s, v, up = max(best, key=lambda b: b[0]); r = dict(joint=j, deg=a, view=v, more_frame_mm2=round(s), parts=[dict(part=p, mm2=round(x), place=n[v, p][1].round(0).astype(int).tolist()) for x, p in up[:4]]); R.append(r); print(r, flush=True)
pathlib.Path(sys.argv[2]).write_text(json.dumps(R, indent=1), encoding="utf-8")

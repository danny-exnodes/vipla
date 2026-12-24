"""Distances of the head skins: servos, chest and arms under every allowed head pose, frame of the head builder, thickness, way on.
    "$VIPLA_PY" checks.py [folder with manifest.json]     -> checks.json, sections.png"""
import json, pathlib, sys
import guide                                                     # paths
import lib, itertools, numpy as np, manifold3d as mf, trimesh
from guide import HERE, UB

O = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
C = lib.read(UB / "contract/contract.json"); J = C["joints"]; L = lib.read(O / "manifest.json")["parts"]
S = {p["name"]: lib.load(O / p["file"], 0.01) for p in L}; HEAD = {n: S[n] for n in S if not n.startswith("h_neck")}
R = {"parts": len(S), "thickness_mm": {}, "volume_cm3": round(sum(m.volume() for m in S.values()) / 1e3, 2)}
servo = {n: lib.put(lib.servo(s["type"], s["ears"] == "on"), s["matrix"]) for n, s in C["servos"].items()}

# 1. servos: nearest body of a skin, and how far its OUTER face stands off (needs 1.15 fixed shell, 2.2 with a cover piece)
near = lambda m: sorted((round(lib.gap(m, q, 15), 2), n) for n, q in S.items())[:4]
R["servo_to_body"] = {n: near(servo[n]) for n in ("h_neck_pitch_servo", "t_neck_yaw_servo", "t_shoulder_pitch_servo")}
import build as B, kit
P = servo["h_neck_pitch_servo"].refine_to_length(0.6).to_mesh().vert_properties[:, :3]; g = kit.ev(B.G, P); i = int(g.argmax())
N = np.stack([kit.ev(B.G, P + np.eye(3)[k] * .05) - kit.ev(B.G, P - np.eye(3)[k] * .05) for k in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None]; k = g > -6; A = trimesh.util.concatenate([trimesh.load(O / "stl" / f"{n}.stl") for n in HEAD]); X, ray, _ = A.ray.intersects_location(P[k], N[k], multiple_hits=True); D = np.zeros(k.sum()); np.maximum.at(D, ray, np.linalg.norm(X - P[k][ray], axis=1)); h = D > 0; j = int(np.argmin(np.where(h, D, 99)))
R["pitch_servo_to_real_outer_face"] = dict(mm=round(float(D[j]), 2), at=P[k][j].round(1).tolist(), points_open=int((~h).sum()), points=int(k.sum()))
R["pitch_servo_to_outer_skin"] = dict(mm=round(float(-g[i]), 2), at=P[i].round(1).tolist())

# 2. chest and arms while the head turns and nods
w = lib.pieces(*[lib.load(UB / f"contract/territory-{n}.stl", 0.05) for n in ("torso", "arm", "head")], J, C["roll_split_z"]); chest = w["chest"].trim_by_plane((0, 0, 1), 370.0); pad = lib.add([w["shoulder"], lib.mirror(w["shoulder"])])
low = lambda y: -20 if abs(y) <= 30 else -15 if abs(y) <= 45 else -10; poses = [(y, p) for y, p in itertools.product(range(-60, 61, 15), (-20, -15, -10, -5, 0, 10, 20)) if p >= low(y)]
low_nod = {}
groups = {"mouth_barrel": ("h_mouth_barrel", "h_mouth_barrel_tip"), "ear_barrel": ("h_ear_barrel", "h_ear_barrel_cap")}; groups["rest_of_head"] = [n for n in HEAD if not any(n in g for g in groups.values())]
R["moving"] = {}
for k, names in groups.items():
    m = lib.add([S[n] for n in names]); r = []
    for y, p in poses:
        q = lib.put(m, lib.fk(J, {"neck_yaw": y, "neck_pitch": p})["head"]); r.append((round(min(lib.gap(q, chest, 5), lib.gap(q, pad, 5)), 2), y, p))
    bad = [(y, p, d) for d, y, p in r if d < 0.3]; R["moving"][k] = dict(least=min(r), poses=len(r), under_0_3=bad)
m = lib.add([S[n] for n in groups["mouth_barrel"]])
for y in range(-60, 61, 15): low_nod[y] = next((p for p in np.arange(-20, 21, 2.5) if lib.gap(lib.put(m, lib.fk(J, {"neck_yaw": y, "neck_pitch": float(p)})["head"]), chest, 5) >= 0.3), None)
R["lowest_nod_with_mouth_barrel"] = {str(k): None if v is None else float(v) for k, v in low_nod.items()}
neck = lib.add([S[n] for n in S if n.startswith("h_neck")]); q = [(round(lib.gap(lib.put(lib.add([S[n] for n in HEAD]), lib.rot(J["neck_pitch"]["point"], J["neck_pitch"]["axis"], p)), neck, 5), 2), p) for p in range(-20, 21, 5)]; R["head_to_neck_skin"] = min(q)
R["neck_to_chest"] = round(min(lib.gap(lib.put(neck, lib.fk(J, {"neck_yaw": y})["neck"]), chest, 5) for y in (-60, -30, 0, 30, 60)), 2)

# 3. frame of the head builder as it is now: where does it come nearer than 1.2 mm to the outer face, how much of my body must give way
f = UB / "head/out/manifest.json"; R["frame"] = {}
for p in lib.read(f)["parts"] if f.exists() else []:
    if p.get("stub"): continue
    m = lib.load(UB / "head/out/stl" / p["file"], 0.01); V = m.refine_to_length(1.5).to_mesh().vert_properties[:, :3]; g = np.where(V[:, 2] > 424, kit.ev(B.G, V), -9.); i = int(g.argmax()); v = {n: round((m ^ q).volume(), 1) for n, q in S.items()}; v = {n: x for n, x in v.items() if x > 0.05}
    R["frame"][p["name"]] = dict(highest_above_skin_mm=round(float(g[i]), 2), at=V[i].round(1).tolist(), overlap_mm3=v)

# 4. way on: straight pull without touching the parts that are already there
way = {}
for names, d in json.loads((HERE / "seams.json").read_text(encoding="utf-8"))["order"]:
    names = [n for n in names if n in S]
    if not names: continue
    m, d = lib.add([S[n] for n in names]), lib.unit(d); h = {}
    for k in (k for q in way for k in q.split(" + ")):
        v = max((m.translate(tuple(float(x) for x in d * s)) ^ S[k]).volume() for s in (0.3, 0.7, 1.2, 2, 3, 5, 8, 12, 18, 30))
        if v > 0.02: h[k] = round(v, 2)
    way[" + ".join(names)] = h
R["way_on_overlap_mm3"] = way
for n, m in S.items():
    t = trimesh.load(O / "stl" / f"{n}.stl"); pt, fi = trimesh.sample.sample_surface(t, 500, seed=1); d = -t.face_normals[fi]; o = pt + d * 0.02; loc, ray, _ = t.ray.intersects_location(o, d, multiple_hits=False); k = np.linalg.norm(loc - o[ray], axis=1); R["thickness_mm"][n] = [round(float(np.percentile(k, 5)), 2), round(float(np.median(k)), 2)]
(O / "checks.json").write_text(json.dumps(R, indent=1), encoding="utf-8"); print(json.dumps(R, indent=0)[:6000])

# 5. sections
from PIL import Image, ImageDraw
def cut(axis, v, k=9):
    M = {"x": [[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], "y": [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], "z": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]}[axis]; lo = {"x": (-30, 392), "y": (-30, 392), "z": (-30, -30)}[axis]; hi = {"x": (60, 472), "y": (30, 472), "z": (30, 60)}[axis]; h = -v if axis == "y" else v
    im = Image.new("RGB", (int((hi[0] - lo[0]) * k), int((hi[1] - lo[1]) * k)), (250, 250, 250)); D = ImageDraw.Draw(im)
    for n, m in [*servo.items(), *S.items()]:
        c = (240, 90, 90) if n in servo else next(tuple(kit.COLOURS[p["colour"]]) for p in L if p["name"] == n)
        for q in m.transform(np.array(M, float)).slice(float(h)).to_polygons(): q = [((a - lo[0]) * k, (hi[1] - b) * k) for a, b in q]; area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1])); D.polygon(q, fill=c if area < 0 else (250, 250, 250), outline=(0, 0, 0))
    D.text((6, 6), f"{axis} = {v}   red = servos", fill=(0, 0, 0)); return im
I = [cut("x", -0.6), cut("x", -14.0), cut("y", 2.0), cut("z", 436.0), cut("z", 445.0), cut("z", 408.0)]; W, H = max(i.width for i in I), max(i.height for i in I); T = Image.new("RGB", (3 * W, 2 * H), (255, 255, 255)); [T.paste(i, (W * (j % 3), H * (j // 3))) for j, i in enumerate(I)]; T.resize((T.width * 3 // 4, T.height * 3 // 4)).save(O / "sections.png")

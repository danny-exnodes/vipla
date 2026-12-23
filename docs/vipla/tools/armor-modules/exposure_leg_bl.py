"""Tỉ lệ khung chân trái lộ (Blender): bắn tia 8 hướng, nâng 15°, lưới 1 mm; chỉ tính khâu đùi, ống chân, cổ chân, bàn chân
(giá hông thuộc hông, tính riêng). blender -b --python exposure_leg_bl.py -- <VPII> <mods|assembly cũ> <ra.json> ["knee_L=90,..."]"""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frame"))
from kin_common import joint_matrix  # noqa: E402
F, D, OUT, *R = sys.argv[sys.argv.index("--") + 1:]
by = {j["child"]: j for j in json.load(open(os.path.join(F, "joints.json"), encoding="utf-8"))["joints"]}
LK = ("thigh_L", "shin_L", "ankle_L", "foot_L")
if os.path.exists(os.path.join(D, "modules.json")):
    by |= {j["child"]: j for j in json.load(open(os.path.join(D, "modules.json"), encoding="utf-8"))["info"].get("slides", [])}
    arm = [(os.path.join(D, n + ".stl"), m["link"]) for n, m in json.load(open(os.path.join(D, "modules.json"), encoding="utf-8"))["modules"].items()]
else:
    arm = [(os.path.join(D, "assembly", f), l) for f, l in json.load(open(os.path.join(D, "armor_map.json"), encoding="utf-8")).items() if l in LK + ("kneecap_L",)]
fp = lambda l: next(p for p in (os.path.join(D, "frame_changes", l + ".stl"), os.path.join(F, "links", l + ".stl")) if os.path.exists(p))
items = [(fp(l), l, 1) for l in LK] + [(p, l, 0) for p, l in arm]


def load(p):
    bpy.ops.wm.stl_import(filepath=p); o = bpy.context.selected_objects[0]
    v = np.array([q.co[:] for q in o.data.vertices]); f = [tuple(q.vertices) for q in o.data.polygons]; bpy.data.objects.remove(o); return v, f


bpy.ops.wm.read_factory_settings(use_empty=True); M = [(load(p), l, k) for p, l, k in items]; res = {}
for name in ["đứng"] + [r for r in R if r]:
    ang = {} if name == "đứng" else {k: float(v) for k, v in (p.split("=") for p in name.split(","))}
    T = lambda l: T(by[l]["parent"]) @ joint_matrix(by[l], ang) if l in by else np.eye(4)
    V, FF, K, n = [], [], [], 0
    for (v, f), l, k in M:
        t = T(l); V.append(v @ t[:3, :3].T + t[:3, 3]); FF += [tuple(i + n for i in q) for q in f]; K += [k if k == 0 else LK.index(l) + 1] * len(f); n += len(v)
    V = np.vstack(V); tr = BVHTree.FromPolygons(V.tolist(), FF, all_triangles=True); c = (V.min(0) + V.max(0)) / 2; S = np.linalg.norm(np.ptp(V, 0)) / 2 + 2
    hit = 0; ex = np.zeros(5, int); pts = []
    for q in range(8):
        y, e = q * math.pi / 4, math.radians(15); d = -np.array([math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)])
        u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(u, d)
        for a_ in np.arange(-S, S, 1.0):
            for b_ in np.arange(-S, S, 1.0):
                p, _, i, _ = tr.ray_cast(Vector((c - d * 2 * S + a_ * u + b_ * w).tolist()), Vector(d.tolist()))
                if p is not None:
                    hit += 1; ex[K[i]] += K[i] > 0
                    if K[i]: pts.append([LK[K[i] - 1], *[round(t, 1) for t in p]])
    res[name] = dict(exposed_pct=round(100 * ex.sum() / hit, 2), by_link={l: round(100 * ex[i + 1] / hit, 2) for i, l in enumerate(LK)}); print("LO", name, res[name], flush=True)
    if name == "đứng" and pts:
        A = np.array([p[1:] for p in pts])
        for l in LK:
            B = A[[p[0] == l for p in pts]]
            if len(B): print("   ", l, len(B), "z", np.histogram(B[:, 2], 8), "median", np.median(B, 0))
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

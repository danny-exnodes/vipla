"""Ảnh mẫu giáp mô-đun (Blender, đường dẫn tuyệt đối):
  blender -b --python render_leg.py -- --frame <VPII> --mods <leg_L> --out <ảnh.png> [--yaw 30] [--elev 8] [--res 900,1700]
     [--pose "knee_L=90,hip_pitch_L=-60"] [--explode 0] [--focus x,y,z,cao] [--only khâu,khâu] [--concept 1]"""
import argparse, json, math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "frame"))
from kin_common import joint_matrix  # noqa: E402

ap = argparse.ArgumentParser()
for k, d in (("frame", ""), ("mods", ""), ("out", ""), ("yaw", "30"), ("elev", "8"), ("res", "900,1700"), ("pose", ""), ("explode", "0"), ("focus", ""), ("samples", "48"), ("noframe", ""), ("framecolor", "metal")):
    ap.add_argument("--" + k, default=d)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene


def mat(n, rgb, rough, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    return m


MT = {"T": mat("T", (.80, .81, .82), .28, 0, .6), "C": mat("C", (.018, .019, .022), .45), "V": mat("V", (.75, .45, .10), .28, .9),
      "M": mat("M", (.09, .09, .10), .35, .8), "K": mat("K", (.75, .06, .04), .5) if a.framecolor == "red" else mat("K", (.33, .34, .36), .38, .85)}
J = json.load(open(os.path.join(a.frame, "joints.json"), encoding="utf-8"))["joints"]; J += json.load(open(os.path.join(a.mods, "modules.json"), encoding="utf-8"))["info"].get("slides", []); by = {j["child"]: j for j in J}
ang = {k: float(v) for k, v in (p.split("=") for p in a.pose.split(",") if p)}


def T(l):
    return T(by[l]["parent"]) @ joint_matrix(by[l], ang) if l in by else np.eye(4)


items = [(os.path.join(a.mods, n + ".stl"), m["link"], m["color"], n) for n, m in json.load(open(os.path.join(a.mods, "modules.json"), encoding="utf-8"))["modules"].items()]
if not a.noframe:
    fp = lambda l: next(p for p in (os.path.join(a.mods, "frame_changes", l + ".stl"), os.path.join(a.frame, "links", l + ".stl")) if os.path.exists(p))
    items += [(fp(l), l, "K", "K_" + l) for l in ("hipyoke_L", "thigh_L", "shin_L", "ankle_L", "foot_L")]
P = []
for path, link, col, n in items:
    bpy.ops.wm.stl_import(filepath=path); o = bpy.context.selected_objects[0]; o.name = n
    o.data.materials.clear(); o.data.materials.append(MT[col])
    if col != "K":
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35)) if hasattr(bpy.ops.object, "shade_auto_smooth") else None
    M = T(link)
    if float(a.explode) and not n.startswith("K_"):
        c = np.mean([v.co[:] for v in o.data.vertices], 0); ax = np.array([-46.0 if c[2] > 120 else -57, 8, c[2]])
        d = (c - ax); d[2] = 0; f = {"C": .35, "M": 0.0, "T": 1.0, "V": 1.25}[col]; L = np.linalg.norm(d)
        M = M.copy(); M[:3, 3] += d / max(L, 1) * float(a.explode) * f * min(1, L / 8)
    o.matrix_world = Matrix(M.tolist())
    if not n.startswith("K_"):
        P += [(o.matrix_world @ Vector(b))[:] for b in o.bound_box]
P = np.array(P); lo, hi = P.min(0), P.max(0); ctr = (lo + hi) / 2; W, H = (int(v) for v in a.res.split(","))
yaw, el = math.radians(float(a.yaw)), math.radians(float(a.elev))
d = np.array([-math.sin(yaw) * math.cos(el), math.cos(yaw) * math.cos(el), math.sin(el)])     # yaw 0 = nhìn từ trước, 90 = từ phía ngoài
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
u = np.cross([0, 0, 1], d); u /= np.linalg.norm(u); v = np.cross(d, u)
if a.focus:
    x, y, z, h = (float(t) for t in a.focus.split(",")); ctr = np.array([x, y, z]); ext = h * max(1, W / H)
else:
    ex, ev = np.ptp(P @ u), np.ptp(P @ v); ext = max(ev, ex * H / W) * 1.06 * max(1, W / H)
cam.ortho_scale = ext; cam.clip_end = 5000
co.matrix_world = Matrix.Translation(Vector((ctr + d * 900).tolist())) @ Vector(d.tolist()).to_track_quat("Z", "Y").to_matrix().to_4x4()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .58, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
for off, e, s in (((-1.0, .5, .9), 2.6, 250), ((1.0, .9, .3), 1.0, 300), ((.2, -1, .8), 1.4, 200)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e * 1e6; l.size = s; lo_ = bpy.data.objects.new("l", l); sc.collection.objects.link(lo_)
    q = ctr + (u * off[0] + d * off[1] + np.array([0, 0, 1]) * off[2]) * 420; lo_.location = q.tolist()
    lo_.rotation_euler = Vector((q - ctr).tolist()).to_track_quat("Z", "Y").to_euler()
sc.render.engine = "CYCLES"; sc.cycles.samples = int(a.samples); sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = "GPU"
except Exception as ex_:
    print("CPU", ex_)
sc.view_settings.view_transform = "AgX"; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = False; sc.render.filepath = a.out; bpy.ops.render.render(write_still=True); print("SAVED", a.out)

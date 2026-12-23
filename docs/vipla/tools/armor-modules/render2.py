"""Dựng một loạt ảnh trong một lần mở Blender (nạp lưới một lần):
  blender -b --python render2.py -- --mods <leg2_L> --out <thư mục> --shots <json hoặc tệp> [--samples 48] [--framecolor red]
  shot: name, pose (tên trong modules.json), yaw, elev, res [w, h], focus [x, y, z, cao], only frame|armor, explode mm"""
import argparse, json, math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "frame"))
from kin_common import joint_matrix  # noqa: E402

ap = argparse.ArgumentParser()
for k, d in (("mods", ""), ("out", ""), ("shots", ""), ("samples", "48"), ("framecolor", "metal")):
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
MJ = json.load(open(os.path.join(a.mods, "modules.json"), encoding="utf-8")); MT["S"] = mat("S", (.02, .02, .025), .55)
def run(shot):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    T = {k: np.array(v) for k, v in MJ["poses"][shot.get("pose", "rest")].items()}; P = []
    for n, m in MJ["modules"].items():
        fr = n.startswith("f_")
        if (shot.get("only") == "frame" and not fr) or (shot.get("only") == "armor" and fr): continue
        me = ME[n]; o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); M = T[m["link"]].copy()
        if shot.get("explode") and not fr:
            c = CEN[n]; d = c - np.array([-46.0 if c[2] > 120 else -57, 2, c[2]]); d[2] = 0; L = np.linalg.norm(d)
            M[:3, 3] += d / max(L, 1) * shot["explode"] * {"C": .4, "M": .9, "T": 1.0, "V": 1.25}[m["color"]] * min(1, L / 8)
        o.matrix_world = Matrix(M.tolist())
        if n != "f_hipyoke": P += [(o.matrix_world @ Vector(b))[:] for b in o.bound_box]
    P = np.array(P); lo, hi = P.min(0), P.max(0); ctr = (lo + hi) / 2; W, H = shot.get("res", (900, 1700))
    yaw, el = math.radians(shot.get("yaw", 30)), math.radians(shot.get("elev", 8))
    d = np.array([-math.sin(yaw) * math.cos(el), math.cos(yaw) * math.cos(el), math.sin(el)])
    cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    u = np.cross([0, 0, 1], d); u /= np.linalg.norm(u); v = np.cross(d, u)
    if shot.get("focus"):
        x, y, z, h = shot["focus"]; ctr = np.array([x, y, z]); ext = h * max(1, W / H)
    else:
        ext = max(np.ptp(P @ v), np.ptp(P @ u) * H / W) * 1.06 * max(1, W / H)
    cam.ortho_scale = ext; cam.clip_end = 5000
    co.matrix_world = Matrix.Translation(Vector((ctr + d * 900).tolist())) @ Vector(d.tolist()).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for off, e, s in (((-1.0, .5, .9), 2.6, 250), ((1.0, .9, .3), 1.0, 300), ((.2, -1, .8), 1.4, 200)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = e * 1e6; l.size = s; lo_ = bpy.data.objects.new("l", l); sc.collection.objects.link(lo_)
        q = ctr + (u * off[0] + d * off[1] + np.array([0, 0, 1]) * off[2]) * 420; lo_.location = q.tolist(); lo_.rotation_euler = Vector((q - ctr).tolist()).to_track_quat("Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = os.path.join(a.out, shot["name"] + ".png"); bpy.ops.render.render(write_still=True)


w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .58, .62, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
sc.render.engine = "CYCLES"; sc.cycles.samples = int(a.samples); sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for dv in pr.devices: dv.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("CPU", e)
sc.view_settings.view_transform = "AgX"
ME, CEN = {}, {}
for n, m in MJ["modules"].items():
    bpy.ops.wm.stl_import(filepath=os.path.join(a.mods, n + ".stl")); o = bpy.context.selected_objects[0]; me = o.data; me.materials.clear(); me.materials.append(MT[m["color"]])
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40))
    ME[n] = me; me.use_fake_user = True; CEN[n] = np.mean([v.co[:] for v in me.vertices], 0)
for s in json.loads(a.shots if a.shots.strip().startswith("[") else open(a.shots, encoding="utf-8").read()): run(s)

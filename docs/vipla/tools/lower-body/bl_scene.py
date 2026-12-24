"""Phần chung của các script Blender (bộ chọn bằng VIPLA_ROBOT, như parts.py): vật liệu, lưới, máy quay thẳng góc, đèn, GPU. Chạy trong Blender, đọc bộ nhớ đệm của view_prep.py.
1 đơn vị Blender = 100 mm."""
import json
import math
import os
import pathlib

import bpy
import numpy as np
from mathutils import Matrix

ROOT = pathlib.Path(__file__).resolve().parents[4]
SET = os.environ.get("VIPLA_ROBOT", "whole-robot")
CACHE = ROOT / "env/cache" / SET / "drawings"
OUT = ROOT / "docs/vipla/armors/Tusker" / SET
U = 0.01
SC = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
PT = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))

# vật liệu của researcher, như tools/legs/build_blend.py
_src = (ROOT / "docs/R&D/leg-sliding/build/render_blender.py").read_text(encoding="utf-8")
NS = dict(bpy=bpy, np=np, math=math, U=U, Matrix=Matrix, SC=SC)
exec(_src[_src.index("# ------------------------------------------------------------------ textures"):_src.index("TINT = {")], NS)
exec(_src[_src.index("FINISH = {"):_src.index("# ------------------------------------------------------------------ meshes")], NS)
MT, FINISH = NS["materials"](), NS["FINISH"]
new = lambda *a, **k: NS["material"](*a, **k)[0]
MT["steel"] = new("steel", (0.42, 0.43, 0.44), metallic=0.85, rough=0.38)      # nhựa sơn màu thép
FINISH = {**FINISH, "foot_strap_glint": "strap"}                      # bỏ mảng sáng bạc trên quai giày: Danny không muốn


def principled(m):
    return next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")


def paint_mats(n):
    """Vật liệu theo từng vùng sơn, đúng thứ tự nhãn trong STL."""
    return [MT[FINISH.get(a) or next((k for k in ("centre", "valley") if a.endswith("_" + k)), c)] for a, c in PT[n]["paint"].items()]


def mesh(n, mats):
    """Lưới của khối n, gốc ở giữa hộp bao. Trả về (lưới, tâm mm)."""
    d = np.load(CACHE / f"mesh/{n}.npz")
    v, t = d["v"].astype(float), d["t"]
    c = (v.min(0) + v.max(0)) / 2
    me = bpy.data.meshes.new(n)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", ((v - c) * U).astype(np.float32).ravel())
    me.loops.add(3 * len(t))
    me.loops.foreach_set("vertex_index", t.ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(t), 3, dtype=np.int32))
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.minimum(d["lab"], len(mats) - 1))
    if "uv" in d:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", d["uv"][t.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    return me, c


def scaled(M):
    X = np.array(M, float)
    X[:3, 3] *= U
    return Matrix(X.tolist())


def engine(samples, transparent):
    r = SC.render
    r.engine = "CYCLES"
    r.film_transparent = transparent
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for q in p.devices:
        q.use = q.type == "OPTIX"
    SC.cycles.device = "GPU"
    SC.cycles.samples, SC.cycles.use_denoising, SC.cycles.max_bounces, SC.cycles.denoising_use_gpu = samples, True, 8, True      # khử nhiễu bằng CPU chậm gấp hai mươi lần
    SC.view_settings.view_transform, SC.view_settings.look = "Standard", "None"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA" if transparent else "RGB"
    r.use_persistent_data = True                                      # giữ lưới trên GPU giữa các hình


def camera(R, centre, w, h, px, dist=1500.0, lens=None):
    """R: ba hàng phải, lên, về phía mắt; w × h mm quanh centre; px điểm ảnh/mm. lens: tiêu cự (mm) thì nhìn phối cảnh từ dist mm."""
    c = SC.camera.data if SC.camera else bpy.data.cameras.new("May quay")
    if not SC.camera:
        SC.camera = bpy.data.objects.new("Máy quay", c)
        SC.collection.objects.link(SC.camera)
    W, H = max(8, round(w * px)), max(8, round(h * px))
    SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = W, H, 100
    c.sensor_fit = "AUTO"
    if lens:
        c.type, c.lens = "PERSP", lens
    else:
        c.type, c.ortho_scale = "ORTHO", max(W, H) / px * U
    c.clip_start, c.clip_end = 0.1, 200
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = np.array(R).T, (np.asarray(centre) + np.array(R)[2] * dist) * U
    SC.camera.matrix_world = Matrix(M.tolist())


def lights(items, ambient):
    """items: [(phải, lên, về phía mắt), rộng, cao, công suất, màu] theo máy quay: đèn là con của máy quay, luôn đi theo."""
    for i, (p, w, h, e, col) in enumerate(items):
        L = bpy.data.lights.new(f"Den {i + 1}", "AREA")
        L.shape, L.size, L.size_y, L.energy, L.color = "RECTANGLE", w * U, h * U, e, col
        o = bpy.data.objects.new(f"Đèn {i + 1}", L)
        SC.collection.objects.link(o)
        o.parent = SC.camera
        a = np.array([p[0], p[1], p[2] - 1500.0]) * U
        z = (a - [0, 0, -15.0]) / np.linalg.norm(a - [0, 0, -15.0])
        x = np.cross([0, 1.0, 0], z)
        x /= np.linalg.norm(x)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a
        o.matrix_local = Matrix(M.tolist())
        o.visible_camera = False
    w = SC.world or bpy.data.worlds.new("Nen")
    SC.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*ambient, 1)


def shoot(path):
    SC.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)

"""Mô phỏng lửa một lần, chiếu thành ảnh có nền trong để dựng làm tấm lửa trong phim. Hai góc nhìn vuông góc = hai kiểu lửa.

    blender -b -t 6 -P docs/vipla/tools/cutscene/fire_sim.py -- <thư mục ra> [độ phân giải]"""
import pathlib
import shutil
import sys
import time

import bpy
import numpy as np
import openvdb

a = sys.argv[sys.argv.index("--") + 1:]
O, RES, N = pathlib.Path(a[0]), int(a[1]) if len(a) > 1 else 128, 110
t0 = time.time()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.25))
d = bpy.context.object
d.scale = (1.5, 1.5, 2.5)
bpy.ops.object.transform_apply(scale=True, location=False)
bpy.ops.object.modifier_add(type="FLUID")
m = d.modifiers[-1]
m.fluid_type = "DOMAIN"
s = m.domain_settings
for k, v in dict(domain_type="GAS", resolution_max=RES, use_adaptive_domain=True, cache_directory=str(O / "cache"), cache_type="ALL", cache_frame_start=1, cache_frame_end=N, vorticity=0.35, alpha=0.3, beta=1.2,
                 burning_rate=0.55, flame_vorticity=0.7, flame_max_temp=2.6, flame_smoke=0.2, use_dissolve_smoke=True, dissolve_speed=20).items():
    setattr(s, k, v)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.34, location=(0, 0, 0.16))
f = bpy.context.object
f.scale = (1, 1, 0.35)
bpy.ops.object.modifier_add(type="FLUID")
q = f.modifiers[-1]
q.fluid_type = "FLOW"
w = q.flow_settings
w.flow_type, w.flow_behavior, w.fuel_amount, w.surface_distance = "FIRE", "INFLOW", 1.25, 0.6
tx = bpy.data.textures.new("n", "CLOUDS")
tx.noise_scale = 0.22
w.use_texture, w.noise_texture, w.texture_size = True, tx, 0.5
for k, v in ((1, 0), (N, 3.0)):
    w.texture_offset = v
    w.keyframe_insert("texture_offset", frame=k)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, N
bpy.context.view_layer.objects.active = d
d.select_set(True)
bpy.ops.fluid.bake_all()
print("MO PHONG", round(time.time() - t0, 1), "s")

nx, nz = int(RES * 0.6) + 4, RES + 2
W, H = 256, 432
(O / "lua").mkdir(parents=True, exist_ok=True)
im = bpy.data.images.new("l", W, H, alpha=True, float_buffer=False)
yy, xx = np.mgrid[0:H, 0:W]
gx, gy = xx / W * (nx - 1), yy / H * (nz - 1)
x0, y0 = gx.astype(int).clip(0, nx - 2), gy.astype(int).clip(0, nz - 2)
u, v_ = gx - x0, gy - y0
for k in range(21, N + 1):
    g = openvdb.read(str(O / f"cache/data/fluid_data_{k:04d}.vdb"), "flame")
    A = np.zeros((nx, nx, nz), np.float32)
    g.copyToArray(A)
    for c in (0, 1):
        F = A.sum(axis=1 - c) * 128 / RES                                 # cộng dồn theo hướng nhìn
        G = (F[x0, y0] * (1 - u) * (1 - v_) + F[x0 + 1, y0] * u * (1 - v_) + F[x0, y0 + 1] * (1 - u) * v_ + F[x0 + 1, y0 + 1] * u * v_)
        t = np.clip(G / 9.0, 0, 1)                                        # dày thì vàng trắng, mỏng thì đỏ cam
        rgb = np.stack([np.clip(t * 3.2, 0, 1), np.clip(t * 1.7 - 0.12, 0, 1) ** 1.3, np.clip(t * 1.3 - 0.45, 0, 1) ** 1.6], -1)
        al = 1 - np.exp(-G * 0.55)
        im.pixels.foreach_set(np.concatenate([rgb, al[..., None]], -1).astype(np.float32).ravel())
        im.filepath_raw, im.file_format = str(O / f"lua/{'ab'[c]}_{k - 20:03d}.png"), "PNG"
        im.save()
shutil.rmtree(O / "cache")                                                # chỉ giữ ảnh
print("XONG", round(time.time() - t0, 1), "s")

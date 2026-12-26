"""Hình soát giá đỡ (Blender, Workbench): mảnh màu cam, giá đỡ màu xám.

    "$FILM_BLENDER" -b --factory-startup -P render_supports.py -- <bàn có giá đỡ.stl> <bàn trơn.stl> <ảnh ra, không đuôi> [góc phương vị,độ cao,phóng;...] [x0,y0,x1,y1]"""
import math
import sys

import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
sup, plain, out = a[:3]
views = [tuple(float(k) for k in v.split(",")) for v in (a[3] if len(a) > 3 else "30,12,1;210,-25,1").split(";")]
box = [float(k) for k in a[4].split(",")] if len(a) > 4 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene


def add(path, colour, dz=0.0, grow=0.0):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.object
    o.location.z += dz
    m = bpy.data.materials.new("m")
    m.diffuse_color = colour
    o.data.materials.append(m)
    if grow:
        bpy.context.view_layer.objects.active = o
        o.modifiers.new("w", "WELD")
        d = o.modifiers.new("d", "DISPLACE")
        d.strength, d.mid_level = grow, 0.0
    if box:                                                          # chỉ xem một khung của bàn
        import bmesh
        b = bmesh.new()
        b.from_mesh(o.data)
        bmesh.ops.delete(b, geom=[f for f in b.faces if not (box[0] < (c := f.calc_center_median()).x < box[2] and box[1] < c.y < box[3])], context="FACES")
        b.to_mesh(o.data)
    return o


g = add(sup, (0.55, 0.6, 0.66, 1))
add(plain, (0.95, 0.45, 0.1, 1), 6.2, 0.03)
P = [g.matrix_world @ v.co for v in g.data.vertices]
lo, hi = Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
S.render.engine = "BLENDER_WORKBENCH"
S.display.shading.light, S.display.shading.color_type = "STUDIO", "MATERIAL"
S.display.shading.show_cavity = True
S.display.shading.show_object_outline = True
S.world = bpy.data.worlds.new("w")
S.world.color = (1, 1, 1)
S.render.resolution_x, S.render.resolution_y = 2200, 1400
S.view_settings.view_transform = "Standard"
c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
S.collection.objects.link(c)
S.camera = c
c.data.type = "ORTHO"
c.data.clip_end = 5000
for k, (az, el, zoom) in enumerate(views):
    d = Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    q = (-d).to_track_quat("-Z", "Y")
    c.rotation_euler = q.to_euler()
    R = q.to_matrix().transposed()
    E = [R @ p for p in P]
    x0, x1, y0, y1 = min(p.x for p in E), max(p.x for p in E), min(p.y for p in E), max(p.y for p in E)
    c.data.ortho_scale = max(x1 - x0, (y1 - y0) * 2200 / 1400) * 1.04 / zoom
    c.location = q.to_matrix() @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0)) + d * 1000
    S.render.filepath = f"{out}-{k}.png"
    bpy.ops.render.render(write_still=True)

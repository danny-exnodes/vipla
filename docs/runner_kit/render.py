"""Headless Blender (bpy) renders: Workbench studio look, outlines.

render(items, out, views=[...]) where items = [(stl_path, (r,g,b), name)]
"""
import math, sys, os
import bpy
from mathutils import Vector


def _reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'OBJECT'
    sh.show_object_outline = True
    sh.object_outline_color = (0.05, 0.05, 0.06)
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.show_shadows = True
    sh.shadow_intensity = 0.35
    sc.display.shadow_shift = 0.3
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new("w") if sc.world is None else sc.world
    sh.background_type = 'VIEWPORT'
    sh.background_color = (0.93, 0.93, 0.91)
    sc.display_settings.display_device = 'sRGB'
    sc.view_settings.view_transform = 'Standard'
    return sc


def load(items):
    objs = []
    for path, col, name in items:
        if path.endswith('.stl'):
            bpy.ops.wm.stl_import(filepath=path)
        else:
            bpy.ops.import_scene.gltf(filepath=path)
        o = bpy.context.selected_objects[0]
        o.name = name
        o.color = (*col, 1.0)
        for p in o.data.polygons:
            p.use_smooth = False
        objs.append(o)
    return objs


def bounds(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi


def camera(sc, objs, yaw, pitch, ortho=True, margin=1.12, res=(1200, 1500)):
    lo, hi = bounds(objs)
    ctr = (lo + hi) / 2
    size = (hi - lo).length
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    y, p = math.radians(yaw), math.radians(pitch)
    # yaw 0 = looking from front (-Y side)
    d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    cam.location = ctr + d * size * 3
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    if ortho:
        cam_d.type = 'ORTHO'
        # fit: project bbox corners to camera plane
        bpy.context.view_layer.update()
        inv = cam.matrix_world.inverted()
        pts = []
        for o in objs:
            for c in o.bound_box:
                v = inv @ (o.matrix_world @ Vector(c)); pts.append(v)
        w = max(v.x for v in pts) - min(v.x for v in pts)
        h = max(v.y for v in pts) - min(v.y for v in pts)
        cx = (max(v.x for v in pts) + min(v.x for v in pts)) / 2
        cy = (max(v.y for v in pts) + min(v.y for v in pts)) / 2
        aspect = res[0] / res[1]
        cam_d.ortho_scale = max(w, h * aspect) * margin if aspect >= 1 else max(w / aspect, h) * margin
        cam.location = cam.location + cam.matrix_world.to_3x3() @ Vector((cx, cy, 0))
    else:
        cam_d.lens = 70
    cam_d.clip_end = size * 10
    return cam


def render(items, out, yaw=30, pitch=12, res=(1200, 1500), xforms=None, margin=1.12):
    sc = _reset()
    objs = load(items)
    if xforms:
        for o in objs:
            if o.name in xforms:
                o.matrix_world = xforms[o.name] @ o.matrix_world
    camera(sc, objs, yaw, pitch, res=res, margin=margin)
    sc.render.filepath = out
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    return out


if __name__ == "__main__":
    import time
    t = time.time()
    render([(sys.argv[1], (0.82, 0.84, 0.88), "shell")], sys.argv[2], yaw=float(sys.argv[3]) if len(sys.argv) > 3 else 30)
    print("rendered", time.time() - t)

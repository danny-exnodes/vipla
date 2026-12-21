"""Ảnh xem nhanh một file GLB/STL ở nhiều góc (Blender): blender -b --python render_glb.py -- <file> <out_prefix> [yaw,yaw,...]"""
import math, os, sys
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R
argv = sys.argv[sys.argv.index("--") + 1:]
path, prefix = argv[0], argv[1]
yaws = [float(v) for v in (argv[2] if len(argv) > 2 else "180,225,270,0").split(",")]
for yaw in yaws:
    sc = R._reset()
    sc.display.shading.color_type = "TEXTURE" if path.endswith(".glb") else "OBJECT"
    sc.display.shading.background_color = (1, 1, 1)
    if path.endswith(".glb"):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.wm.stl_import(filepath=path)
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in objs:
        for p in o.data.polygons:
            p.use_smooth = True
    R.camera(sc, objs, yaw, 8, res=(900, 1200), margin=1.08)
    sc.render.filepath = f"{prefix}_{int(yaw):03d}.png"; bpy.ops.render.render(write_still=True)

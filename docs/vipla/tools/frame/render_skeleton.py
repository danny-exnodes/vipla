"""Ảnh bộ xương (đỏ) trong khối concept (trong suốt). Chạy trong Blender: blender -b --python render_skeleton.py -- <frames/VPII>"""
import bpy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R
F = sys.argv[sys.argv.index("--") + 1]
for yaw in (180, 270):
    sc = R._reset(); sh = sc.display.shading; sh.background_color = (1, 1, 1); sh.show_xray = True; sh.xray_alpha = 0.3
    objs = R.load([(F + "/concept.stl", (0.7, 0.7, 0.72), "c"), (F + "/skeleton_preview.stl", (0.9, 0.1, 0.1), "s")])
    R.camera(sc, objs, yaw, 0, res=(800, 1100), margin=1.05)
    sc.render.filepath = f"{F}/skeleton_{yaw}.png"; bpy.ops.render.render(write_still=True)

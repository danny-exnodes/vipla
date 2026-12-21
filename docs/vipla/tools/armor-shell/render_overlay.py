"""Khung (đặc, đỏ) lồng trong một lưới (trong suốt, xám) để xem lưới có bọc được khung không. Chạy trong Blender:
    blender -b --python render_overlay.py -- <frame dir> <mesh.stl> <out_prefix> [yaw,...]"""
import math, os, sys
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R
argv = sys.argv[sys.argv.index("--") + 1:]
frame, mesh, prefix = argv[:3]
yaws = [float(v) for v in (argv[3] if len(argv) > 3 else "180,270").split(",")]
for yaw in yaws:
    sc = R._reset()
    sh = sc.display.shading; sh.background_color = (1, 1, 1); sh.show_xray = True; sh.xray_alpha = 0.35
    items = [(os.path.join(frame, "links", f), (0.85, 0.15, 0.1), f) for f in os.listdir(os.path.join(frame, "links"))]
    items.append((mesh, (0.6, 0.6, 0.62), "mesh"))
    objs = R.load(items)
    R.camera(sc, objs, yaw, 0, res=(900, 1200), margin=1.05)
    sc.render.filepath = f"{prefix}_{int(yaw):03d}.png"; bpy.ops.render.render(write_still=True)

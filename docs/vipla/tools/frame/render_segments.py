"""Ảnh các đoạn concept theo khâu (mỗi khâu một màu). blender -b --python render_segments.py -- <frames/VPII tuyệt đối>"""
import bpy, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R
F = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
files = sorted(f for f in os.listdir(F + "/segments") if f.endswith(".stl"))
for yaw in (180, 270, 0):
    sc = R._reset()
    items = []
    for i, f in enumerate(files):
        random.seed(i * 7 + 3)
        items.append((F + "/segments/" + f, (random.uniform(.25, .95), random.uniform(.25, .95), random.uniform(.25, .95)), f))
    objs = R.load(items)
    R.camera(sc, objs, yaw, 8, res=(800, 1100), margin=1.05)
    sc.render.filepath = f"{F}/segments_{yaw}.png"; bpy.ops.render.render(write_still=True)

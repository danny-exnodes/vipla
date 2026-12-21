"""Ảnh khung VPII (links + chi tiết rời) trong concept trong suốt.
blender -b --python render_frame.py -- <frames/VPII tuyệt đối> [tên_ra] [yaw,yaw...] [xray 0/1]"""
import bpy, os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R
argv = sys.argv[sys.argv.index("--") + 1:]
F = os.path.abspath(argv[0]); name = argv[1] if len(argv) > 1 else "frame"
yaws = [float(v) for v in (argv[2] if len(argv) > 2 else "180,270,225").split(",")]
xray = (argv[3] if len(argv) > 3 else "1") == "1"
for yaw in yaws:
    sc = R._reset()
    items = []
    for i, f in enumerate(sorted(os.listdir(F + "/links"))):
        random.seed(i * 11 + 5)
        items.append((F + "/links/" + f, (random.uniform(.2, .8), random.uniform(.2, .8), random.uniform(.2, .8)), "L_" + f))
    for f in sorted(os.listdir(F + "/parts")):
        items.append((F + "/parts/" + f, (0.85, 0.6, 0.15), "P_" + f))
    if xray:
        items.append((F + "/concept.stl", (0.8, 0.8, 0.82), "concept"))
    objs = R.load(items)
    if xray:
        sh = sc.display.shading; sh.show_xray = True; sh.xray_alpha = 0.35
    R.camera(sc, objs, yaw, 6, res=(900, 1200), margin=1.04)
    sc.render.filepath = f"{F}/{name}_{int(yaw)}.png"; bpy.ops.render.render(write_still=True)

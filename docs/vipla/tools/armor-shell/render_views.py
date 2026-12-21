"""Ảnh trực giao của khung (trước, trái, sau, phải) trên nền trắng, cùng một tỉ lệ, để làm ảnh nền cho bước "mặc giáp"
bằng Qwen-Image-Edit và làm ảnh nhiều góc cho Pixal3D. Chạy trong Blender, đường dẫn tuyệt đối:

    blender -b --python render_views.py -- --frame <frames/VPI> --out <thư mục> [--res 1104,1472] [--extra a.stl,b.stl]

Ra: front.png, left.png, back.png, right.png và views.json (tỉ lệ mm/điểm ảnh, tâm khung trong ảnh) để đặt mesh 3D
về đúng toạ độ khung. "left" = máy ảnh ở bên trái robot (phía -X), robot nhìn về +Y."""
import argparse, json, math, os, sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R

VIEWS = {"front": 180, "left": 270, "back": 0, "right": 90}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--res", default="1104,1472"); ap.add_argument("--extra", default="")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    res = tuple(int(v) for v in a.res.split(","))
    links = sorted(f[:-4] for f in os.listdir(os.path.join(a.frame, "links")))
    meta = {}
    for name, yaw in VIEWS.items():
        sc = R._reset()
        sh = sc.display.shading
        sh.background_color = (1.0, 1.0, 1.0); sh.show_shadows = False; sh.show_cavity = True
        items = [(os.path.join(a.frame, "links", f"{l}.stl"), (0.55, 0.56, 0.58), l) for l in links]
        items += [(p, (0.8, 0.8, 0.8), os.path.basename(p)) for p in a.extra.split(",") if p]
        objs = R.load(items)
        lo, hi = R.bounds(objs)
        H = (hi.z - lo.z)
        cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam)
        sc.camera = cam; cam_d.type = "ORTHO"
        aspect = res[0] / res[1]
        scale = H * 1.15                                           # chiều cao khung chiếm 1/1,15 chiều cao ảnh
        cam_d.ortho_scale = scale if aspect < 1 else scale * aspect
        y = math.radians(yaw)
        d = Vector((math.sin(y), -math.cos(y), 0.0))
        ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
        cam.location = ctr + d * 2000; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam_d.clip_end = 5000
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.filepath = os.path.join(a.out, f"{name}.png"); sc.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)
        px = res[1] / scale                                        # điểm ảnh trên mm (theo chiều cao)
        meta[name] = dict(yaw=yaw, px_per_mm=px, center_mm=[ctr.x, ctr.y, ctr.z], frame_height_mm=H,
                          frame_bbox=[[lo.x, lo.y, lo.z], [hi.x, hi.y, hi.z]])
    json.dump(meta, open(os.path.join(a.out, "views.json"), "w"), indent=1)


main()

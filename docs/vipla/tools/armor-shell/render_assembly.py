"""Ảnh xem trước khung + giáp (chạy trong Blender, đường dẫn tuyệt đối):

    blender -b --python render_assembly.py -- --frame <frames/VPI> --armor <thư mục giáp> --out <thư mục ảnh>
        [--poses dung_yen,da_chan_truoc] [--views 210,270,0]

Màu lấy theo cột color của shell_report.json (T trắng, C đen carbon, V vàng); khung màu xám đậm.
Mỗi tư thế × góc nhìn ra một file <tư thế>_<yaw>.png. Tư thế lấy từ poses.json, biến đổi khâu như kin_check.py."""
import argparse, json, math, os, sys
import numpy as np
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
import render as R

COL = {"T": (1.0, 1.0, 0.97), "C": (0.12, 0.13, 0.15), "V": (0.9, 0.68, 0.18), "frame": (0.22, 0.23, 0.26)}


def rmat(a, deg):
    a = np.asarray(a, float); a = a / np.linalg.norm(a); t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def world(J, ang):
    by_child = {j["child"]: j for j in J}
    parent = {"pelvis": "base", **{j["child"]: j["parent"] for j in J}}
    order = ["base", "pelvis"]
    while len(order) < len(parent) + 1:
        for c, p in parent.items():
            if c not in order and p in order:
                order.append(c)
    T = {"base": np.eye(4), "pelvis": np.eye(4)}
    for g in order[2:]:
        j = by_child[g]
        Rm = rmat(j["axis"], ang.get(j["name"], ang.get(j["follow"], 0.0) * j.get("ratio", 0.0) if j.get("follow") else 0.0)); c = np.asarray(j["pivot"], float)
        M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = c - Rm @ c
        T[g] = T[parent[g]] @ M
    return T


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--poses", default="dung_yen"); ap.add_argument("--views", default="210,270,0")
    ap.add_argument("--res", default="1100,1500")
    ap.add_argument("--poses-file", default="", help="tệp tư thế khác poses.json của khung (vd. chuỗi chuyển động)")
    ap.add_argument("--elev", type=float, default=10.0)
    ap.add_argument("--fit-pose", default="", help="khung hình cố định theo tư thế này (cho chuỗi ảnh động không giật)")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    J = json.load(open(os.path.join(a.frame, "joints.json"), encoding="utf-8"))["joints"]
    poses = json.load(open(a.poses_file or os.path.join(a.frame, "poses.json"), encoding="utf-8"))
    rep = json.load(open(os.path.join(a.armor, "shell_report.json"), encoding="utf-8"))
    amap = json.load(open(os.path.join(a.armor, "armor_map.json"), encoding="utf-8"))
    color = {p["file"]: p["color"] for p in rep["parts"]}
    links = [f[:-4] for f in os.listdir(os.path.join(a.frame, "links"))]
    res = tuple(int(v) for v in a.res.split(","))
    names = list(poses) if a.poses == "*" else a.poses.split(",")
    for pn in names:
        T = world(J, poses.get(pn, {}))
        for yaw in [float(v) for v in a.views.split(",")]:
            sc = R._reset()
            items = [(os.path.join(a.frame, "links", f"{l}.stl"), COL["frame"], "K_" + l) for l in links]
            pdir = os.path.join(a.frame, "parts")                   # càng rời của giá chữ U (thuộc khâu ghi trước "__")
            if os.path.isdir(pdir):
                items += [(os.path.join(pdir, f), COL["frame"], "K_" + f.split("__")[0] + "#" + f) for f in os.listdir(pdir)
                          if "__cang_" in f]
            items += [(os.path.join(a.armor, "assembly", f), COL[color.get(f, "T")], f) for f in amap]
            objs = R.load(items)
            for o in objs:                                          # vỏ giáp: tô mịn như mặt bóng thật
                if not o.name.startswith("K_"):
                    for poly in o.data.polygons:
                        poly.use_smooth = True
            sc.display.shading.show_cavity = False
            for o in objs:
                link = o.name[2:].split("#")[0] if o.name.startswith("K_") else amap.get(o.name)
                if link in T:
                    o.matrix_world = Matrix(T[link].tolist()) @ o.matrix_world
            bpy.context.view_layer.update()
            if a.fit_pose:                                         # khung máy ảnh cố định: hộp bao lớn quanh robot
                import mathutils
                lo = mathutils.Vector((-170, -170, -5)); hi = mathutils.Vector((170, 170, 480))
                emp = bpy.data.objects.new("bb", bpy.data.meshes.new("bb")); sc.collection.objects.link(emp)
                me = emp.data; me.from_pydata([(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)], [], [])
                R.camera(sc, [emp], yaw, a.elev, res=res, margin=1.0)
                emp.hide_render = True
            else:
                R.camera(sc, objs, yaw, a.elev, res=res, margin=1.06)
            sc.render.filepath = os.path.join(a.out, f"{pn}_{int(yaw):03d}.png")
            sc.render.image_settings.file_format = "PNG"
            bpy.ops.render.render(write_still=True)


main()

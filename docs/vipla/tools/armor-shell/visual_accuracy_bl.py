"""Độ chính xác nhìn thấy so với concept, chạy trong Blender (BVH nhanh hơn trimesh nhiều lần). Đường dẫn tuyệt đối:

    blender -b --python visual_accuracy_bl.py -- --target <concept_on_frame.stl> --real <a.stl,b.stl,...|@danh_sách.txt>
        --out <kết quả.json> [--tol 2.0] [--res 1.0] [--views 8] [--elev 15] [--map <ảnh_sai_lệch_prefix>]

Từ mỗi hướng nhìn (quanh thân, nâng `elev` độ) bắn lưới tia song song cách nhau `res` mm. Tia trúng concept "khớp" khi mô
hình thật (khung + giáp) cũng bị trúng và hai điểm chạm cách nhau ≤ `tol` mm dọc tia. Độ chính xác = tia khớp / tia trúng
concept. --map ghi thêm ảnh (mảng .npy) mỗi hướng: xanh = khớp, đỏ = sai (thiếu, hở, lệch)."""
import argparse, json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def load_bvh(paths):
    bm = bmesh.new()
    for p in paths:
        bpy.ops.wm.stl_import(filepath=p)
        o = bpy.context.selected_objects[0]
        bm.from_mesh(o.data)
        bpy.data.objects.remove(o)
    return BVHTree.FromBMesh(bm), bm


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True); ap.add_argument("--real", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tol", type=float, default=2.0); ap.add_argument("--res", type=float, default=1.0)
    ap.add_argument("--views", type=int, default=8); ap.add_argument("--elev", type=float, default=15.0)
    ap.add_argument("--map", default="")
    ap.add_argument("--bad", default="", help="ghi điểm chạm concept của các tia sai (x, y, z, 1 = lồi ra / 0 = thiếu) ra file .npy")
    a = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    real = open(a.real[1:]).read().split() if a.real.startswith("@") else a.real.split(",")
    T, tbm = load_bvh([a.target]); Rl, _ = load_bvh(real)
    vs = np.array([v.co[:] for v in tbm.verts]); lo, hi = vs.min(0), vs.max(0)
    ctr = (lo + hi) / 2; R = np.linalg.norm(hi - lo) * 0.6
    per, tot, ok_all = [], 0, 0
    bad = []
    for k in range(a.views):
        yaw = 2 * math.pi * k / a.views; el = math.radians(a.elev)
        d = -np.array([math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)])
        u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); v = np.cross(u, d)
        g = np.arange(-R, R, a.res); n = len(g)
        img = np.full((n, n, 3), 255, np.uint8)
        D = Vector(d.tolist()); hits = ok = early = late = 0
        for i, vv in enumerate(g):
            for j, uu in enumerate(g):
                o = ctr - d * 2 * R + uu * u + vv * v
                O = Vector(o.tolist())
                pt, nt, ft, dt = T.ray_cast(O, D)
                if pt is None:
                    continue
                hits += 1
                pr, nr, fr, dr = Rl.ray_cast(O, D)
                good = pr is not None and abs(dr - dt) <= a.tol
                ok += good
                if not good:
                    bad.append((*pt[:], 1.0 if (pr is not None and dr < dt - a.tol) else 0.0))
                    if pr is not None and dr < dt - a.tol:
                        early += 1                                  # thứ gì đó lồi ra trước mặt concept (khung lộ ra, giáp dày)
                    else:
                        late += 1                                   # thiếu: không có gì ở mặt concept (hở, thiếu mảnh)
                img[n - 1 - i, j] = (60, 170, 90) if good else (220, 50, 40)
        per.append(dict(yaw_deg=round(math.degrees(yaw)), rays=hits, accuracy_pct=round(ok / max(hits, 1) * 100, 1),
                        protrude_pct=round(early / max(hits, 1) * 100, 1), missing_pct=round(late / max(hits, 1) * 100, 1)))
        tot += hits; ok_all += ok; pro_all = locals().get("pro_all", 0) + early; mis_all = locals().get("mis_all", 0) + late
        print(per[-1], flush=True)
        if a.map:                                                  # Blender không có Pillow: lưu mảng, đổi sang PNG bên ngoài
            np.save(f"{a.map}_{int(math.degrees(yaw)):03d}.npy", img)
    res = dict(tol_mm=a.tol, res_mm=a.res, elev_deg=a.elev, views=per, accuracy_pct=round(ok_all / tot * 100, 1))
    json.dump(res, open(a.out, "w"), indent=1)
    if a.bad:
        np.save(a.bad, np.array(bad, np.float32).reshape(-1, 4))
    print("ACCURACY", res["accuracy_pct"])


main()

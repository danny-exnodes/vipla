"""Độ chính xác nhìn thấy so với concept: nhìn mô hình từ nhiều hướng như người xem, so với khối concept-trên-khung.

    python visual_accuracy.py --target <concept_on_frame.stl> --armor <thư mục giáp> --frame <frames/VPI>
        [--tol 2.0] [--res 1.0] [--views 8] [--elev 15]

Từ mỗi hướng nhìn (quanh thân, nâng `elev` độ), bắn một lưới tia song song cách nhau `res` mm. Với mỗi tia trúng khối
concept, lấy điểm chạm đầu tiên trên concept và trên mô hình thật (khung + các mảnh giáp ở tư thế nghỉ). Tia "khớp" khi
mô hình thật cũng bị trúng và hai điểm chạm cách nhau không quá `tol` mm theo chiều tia (giáp lệch, hở để lộ khung,
hay thiếu mảnh đều làm tia không khớp). Độ chính xác = số tia khớp / số tia trúng concept, cộng dồn mọi hướng.
Ghi visual_accuracy.json trong thư mục giáp."""
import argparse, json, math, os
import numpy as np
import trimesh


def first_hits(mesh, origins, dirs):
    loc, ri, _ = mesh.ray.intersects_location(origins, dirs, multiple_hits=False)
    d = np.full(len(origins), np.nan)
    d[ri] = np.einsum("ij,ij->i", loc - origins[ri], dirs[ri])
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True); ap.add_argument("--armor", required=True); ap.add_argument("--frame", required=True)
    ap.add_argument("--tol", type=float, default=2.0); ap.add_argument("--res", type=float, default=1.0)
    ap.add_argument("--views", type=int, default=8); ap.add_argument("--elev", type=float, default=15.0)
    a = ap.parse_args()
    tgt = trimesh.load(a.target, force="mesh")
    amap = json.load(open(f"{a.armor}/armor_map.json", encoding="utf-8"))
    parts = [trimesh.load(f"{a.armor}/assembly/{f}", force="mesh") for f in amap]
    frame = [trimesh.load(os.path.join(a.frame, "links", f), force="mesh") for f in os.listdir(os.path.join(a.frame, "links"))]
    real = trimesh.util.concatenate(parts + frame)
    ctr = tgt.bounds.mean(0); R = np.linalg.norm(tgt.extents) * 0.6
    per, hit_t, match = [], 0, 0
    for k in range(a.views):
        yaw = 2 * math.pi * k / a.views; el = math.radians(a.elev)
        d = -np.array([math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)])   # hướng tia: từ ngoài vào
        u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); v = np.cross(u, d)
        g = np.arange(-R, R, a.res)
        U, V = np.meshgrid(g, g); P = ctr - d * 2 * R + U.reshape(-1, 1) * u + V.reshape(-1, 1) * v
        D = np.repeat(d[None], len(P), 0)
        dt = first_hits(tgt, P, D)
        sel = ~np.isnan(dt)
        dr = first_hits(real, P[sel], D[sel])
        ok = ~np.isnan(dr) & (np.abs(dr - dt[sel]) <= a.tol)
        per.append(dict(yaw_deg=round(math.degrees(yaw)), rays=int(sel.sum()), accuracy_pct=round(float(ok.mean() * 100), 1)))
        hit_t += int(sel.sum()); match += int(ok.sum())
        print(per[-1], flush=True)
    res = dict(tol_mm=a.tol, res_mm=a.res, views=per, accuracy_pct=round(match / hit_t * 100, 1))
    json.dump(res, open(f"{a.armor}/visual_accuracy.json", "w", encoding="utf-8"), indent=1)
    print("độ chính xác nhìn thấy:", res["accuracy_pct"], "%")


if __name__ == "__main__":
    main()

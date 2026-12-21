"""Nắn khối concept của từng khâu cho bọc kín khâu khung: dịch ngang rồi phóng theo bán kính (vuông góc trục khâu),
giữ nguyên chiều dọc và dáng. Dùng sau fit_concept.py khi khung lộ ra ngoài mặt concept.

    python enclose.py --frame <frames/VPI> --outer <thư mục outer/ của fit_concept> --out <thư mục mới>
        [--margin 2.0] [--quantile 0.97] [--max-scale 1.8]

Với mỗi khâu: lấy mẫu mặt bao khâu, đẩy ra ngoài `margin` mm (đủ cho thành vỏ + khe hở). Thử các độ dịch ngang trên lưới,
với mỗi độ dịch tìm hệ số phóng bán kính nhỏ nhất để `quantile` số điểm mẫu nằm trong khối concept (kiểm trên lưới voxel).
Chọn cặp (dịch, phóng) có hệ số nhỏ nhất. Ghi khối mới cho từng khâu, khối hợp concept_adapted.stl và enclose.json."""
import argparse, json, os, sys
import numpy as np
import trimesh
import manifold3d as m3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_shell as S


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--outer", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--margin", type=float, default=2.0); ap.add_argument("--quantile", type=float, default=0.97)
    ap.add_argument("--max-scale", type=float, default=1.8); ap.add_argument("--pitch", type=float, default=0.5)
    a = ap.parse_args()
    os.makedirs(f"{a.out}/outer", exist_ok=True)
    info, pieces = {}, []
    for f in sorted(os.listdir(a.outer)):
        l = f[:-4]
        O = S.to_man(trimesh.load(f"{a.outer}/{f}", force="mesh"))
        env = trimesh.load(f"{a.frame}/envelopes/{l}.stl", force="mesh")
        V = env.vertices; c = V.mean(0)
        ax = np.linalg.svd(V - c)[2][0]; ax = ax if ax[2] >= 0 else -ax
        u = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(ax, u)
        P, fi = trimesh.sample.sample_surface(env, 4000, seed=0)
        nrm = env.face_normals[fi]
        side = np.abs(nrm @ ax) < 0.5                                 # chỉ mặt bên của khâu: hai đầu là chỗ khớp, giáp hở sẵn
        P = (P + nrm * a.margin)[side]
        M, lo, p = S.voxels(O, a.pitch)
        def inside(Q):
            idx = np.floor((Q - lo) / p).astype(int); ok = np.all((idx >= 0) & (idx < np.array(M.shape)), 1)
            r = np.zeros(len(Q), bool); r[ok] = M[tuple(idx[ok].T)]; return r
        def frac(dx, dy, s):
            off = dx * u + dy * w
            rel = P - c - off                                         # điểm trong hệ của khối đã dịch
            axial = np.outer(rel @ ax, ax)
            Q = c + axial + (rel - axial) / s                         # ngược phép phóng bán kính
            return inside(Q).mean()
        base = frac(0, 0, 1.0)
        best = None
        for dx in np.arange(-10, 10.1, 2.0):
            for dy in np.arange(-10, 10.1, 2.0):
                lo_s, hi_s = 1.0, a.max_scale
                if frac(dx, dy, hi_s) < a.quantile:
                    continue
                if frac(dx, dy, lo_s) >= a.quantile:
                    hi_s = 1.0
                for _ in range(14):
                    mid = (lo_s + hi_s) / 2
                    if frac(dx, dy, mid) >= a.quantile:
                        hi_s = mid
                    else:
                        lo_s = mid
                cost = hi_s + 0.002 * np.hypot(dx, dy)                # ưu tiên phóng ít, rồi dịch ít
                if best is None or cost < best[0]:
                    best = (cost, dx, dy, hi_s)
        if best is None:
            best = (None, 0.0, 0.0, a.max_scale)
        _, dx, dy, s = best
        off = dx * u + dy * w
        A = np.eye(3) + (s - 1) * (np.eye(3) - np.outer(ax, ax))      # phóng vuông góc trục
        T = np.eye(4); T[:3, :3] = A; T[:3, 3] = c + off - A @ c      # phóng quanh trục qua c, rồi dịch
        N = S.xf(O, T)
        S.to_tm(N).export(f"{a.out}/outer/{f}"); pieces.append(N)
        info[l] = dict(inside_before_pct=round(base * 100, 1), shift_mm=[round(float(dx), 1), round(float(dy), 1)],
                       radial_scale=round(float(s), 3), feasible=best[0] is not None)
        print(f"{l:10s} trong concept trước: {base * 100:5.1f} %  dịch ({dx:+.0f},{dy:+.0f}) mm  phóng ×{s:.2f}", flush=True)
    U = m3.Manifold.batch_boolean(pieces, m3.OpType.Add)
    S.to_tm(U).export(f"{a.out}/concept_adapted.stl")
    json.dump(dict(margin_mm=a.margin, quantile=a.quantile, links=info), open(f"{a.out}/enclose.json", "w"), indent=1)


if __name__ == "__main__":
    main()

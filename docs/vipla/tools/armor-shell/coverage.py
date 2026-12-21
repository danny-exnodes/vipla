"""Độ phủ concept: bao nhiêu phần trăm mặt ngoài của khối concept-trên-khung được các mảnh giáp thật tái hiện.

    python coverage.py --target <concept_on_frame.stl> --armor <thư mục giáp> [--tol 1.5] [--n 20000]

Lấy mẫu đều trên mặt khối đích; một điểm "được phủ" khi cách mặt của một mảnh giữ lại (armor_map.json) không quá tol mm.
In tỉ lệ chung và theo vùng chiều cao; ghi coverage.json trong thư mục giáp."""
import argparse, json, os
import numpy as np
import trimesh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--tol", type=float, default=1.5); ap.add_argument("--n", type=int, default=20000)
    a = ap.parse_args()
    tgt = trimesh.load(a.target, force="mesh")
    amap = json.load(open(f"{a.armor}/armor_map.json", encoding="utf-8"))
    parts = trimesh.util.concatenate([trimesh.load(f"{a.armor}/assembly/{f}", force="mesh") for f in amap])
    pts, _ = trimesh.sample.sample_surface_even(tgt, a.n, seed=0)
    from scipy.spatial import cKDTree                              # khoảng cách tới mẫu dày trên mặt các mảnh (≈ 0,3 mm)
    ref, _ = trimesh.sample.sample_surface(parts, int(parts.area / 0.09), seed=1)
    d, _ = cKDTree(ref).query(pts)
    cov = d <= a.tol
    bands = {}
    for name, z0, z1 in (("chân dưới (0–140)", 0, 140), ("đùi (140–250)", 140, 250), ("hông, bụng (250–320)", 250, 320),
                         ("ngực, tay (320–410)", 320, 410), ("đầu (410+)", 410, 1e9)):
        m = (pts[:, 2] >= z0) & (pts[:, 2] < z1)
        bands[name] = round(float(cov[m].mean() * 100), 1) if m.any() else None
    res = dict(tol_mm=a.tol, samples=len(pts), covered_pct=round(float(cov.mean() * 100), 1), by_height=bands)
    json.dump(res, open(f"{a.armor}/coverage.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

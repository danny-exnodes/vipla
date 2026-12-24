"""Bộ in resin cho HAI chân: STL từng mảnh (trái + phải gương), hướng in, bàn in, danh sách chi tiết.

    "$VIPLA_PY" docs/vipla/tools/legs/make_print.py [--printer <ini>]     → docs/vipla/armors/Tusker/legs4/print/

Hướng in: thử 62 hướng, chọn hướng ít mặt NGOÀI quay xuống nhất (giá đỡ để lại vết), rồi ít mặt cần đỡ, rồi thấp.
Không cắt lớp: máy in thật chưa chốt và cắt lớp tốn CPU. Mỗi bàn là một STL đã xếp, chưa có giá đỡ."""
import argparse
import csv
import json
import shutil
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

sys.path.insert(0, str(P.ROOT / "docs/vipla/tools/resin"))
from resin_plates import draw_plate, pack, read_ini  # noqa: E402

GAP = 5.0


def dirs():
    m = trimesh.creation.icosphere(subdivisions=1, radius=1.0).vertices
    return np.vstack([m, np.eye(3)[[0, 0, 1, 1, 2, 2]] * np.array([1, -1, 1, -1, 1, -1])[:, None]])


def outside(m, shell):
    """Mặt nhìn thấy: tia theo pháp tuyến đi ra không gặp lại chính mảnh, và quay ra xa trục chân (chỉ cho giáp)."""
    c = m.triangles_center
    n = m.face_normals
    if not shell:
        return np.zeros(len(n), bool)
    ax = np.array([-55.0, 2.0]) + np.outer(np.clip((c[:, 2] - 30) / 200, 0, 1), [8, 6])
    d = np.c_[c[:, :2] - ax, 0 * c[:, 0]]
    return (n * d).sum(1) > 0.25 * np.linalg.norm(d, axis=1)


def orient(m, shell):
    n, a, o = m.face_normals, m.area_faces, outside(m, shell)
    best = None
    for d in dirs():
        d = d / np.linalg.norm(d)
        z = n @ d
        h = np.ptp(m.vertices @ d)
        need = np.clip(-z - 0.35, 0, None) / 0.65                    # mặt dốc hơn khoảng 45° so với phương đứng mới cần đỡ
        flat = (np.abs(z) > 0.98) * a                               # mặt lớn song song lớp in: lực bóc lớn
        s = 4.0 * (a * need * o).sum() + 1.0 * (a * need).sum() + 0.5 * flat.sum() + 2.5 * h
        if best is None or s < best[0]:
            best = (s, d, (a * (z < -0.5) * o).sum() / max((a * o).sum(), 1e-9))
    t = m.copy()
    t.apply_transform(trimesh.geometry.align_vectors(best[1], [0, 0, 1]))
    b = trimesh.bounds.oriented_bounds_2D(t.vertices[:, :2])[0]       # xoay phẳng cho hộp bao gọn
    R = np.eye(4)
    R[:2, :2], R[:2, 3] = b[:2, :2], b[:2, 2]
    t.apply_transform(R)
    if np.linalg.det(R[:3, :3]) < 0:
        raise ValueError("lật gương")
    t.apply_translation(-t.bounds[0])
    return t, best[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--printer", default=str(P.ROOT / "docs/vipla/tools/resin/printers/msla-16k-211x118.ini"))
    a = ap.parse_args()
    if P.banned():
        raise SystemExit(f"DỪNG: {len(P.banned())} khối còn vít, ren hoặc keo, trái quy tắc của Danny: {', '.join(P.banned())}")
    I = read_ini(a.printer)
    W, D, H = (float(I[k]) for k in ("display_width", "display_height", "max_print_height"))
    out, C = P.OUT / "print", P.codes()
    for s in ("stl", "plates"):
        shutil.rmtree(out / s, ignore_errors=True)
        (out / s).mkdir(parents=True)
    items, rows = {}, []
    for n in P.PRINT:
        m = trimesh.load(P.LEG / f"stl/{n}.stl")
        m.merge_vertices()
        t, vis = orient(m, P.group(n) in "GH")
        for side in "LR":
            q, w = m.copy(), t.copy()
            if side == "R":
                q.apply_scale([-1, 1, 1])                             # trimesh tự lật chiều tam giác khi định thức âm
                w.apply_scale([-1, 1, 1])
                w.apply_translation(-w.bounds[0])
            code = C[n][side]
            assert q.is_watertight and w.is_watertight and q.volume > 0 and abs(q.volume - w.volume) < 1e-2 * max(1, q.volume), n
            q.export(out / f"stl/{code}_{n}_{side}.stl")
            hold = n in P.HOLD
            g = ("tam-giu-" if hold else "") + ("trang" if P.RESIN(n) == "trắng" else "den")
            items.setdefault(g, []).append((code, n, side, w))
            rows.append(dict(ma=code, ten=P.VN[n], khoi=n, chan="phải" if side == "R" else "trái", nhom={"A": "khung", "G": "giáp trắng", "H": "giáp đen/chi tiết"}[P.group(n)], nhua=P.RESIN(n), hoan_thien=P.PAINT[P.MAN[n]["colour"]],
                             rong_mm=round(q.extents[0], 1), sau_mm=round(q.extents[1], 1), cao_mm=round(q.extents[2], 1), the_tich_cm3=round(q.volume / 1000, 2), trang_thai="CHƯA IN: " + P.HOLD[n] if hold else "in được", ghi_chu="thiết kế ghi dán keo: cần đổi sang chốt" if n in P.GLUE else "", mat_ngoai_quay_xuong=f"{vis * 100:.0f} %"))
    info, where = [], {}
    for g in ("trang", "den", "tam-giu-trang", "tam-giu-den"):
        L = items.get(g, [])
        if not L:
            continue
        by = {c: (n, s, t) for c, n, s, t in L}
        for i, pl in enumerate(pack([(c, t.extents[0], t.extents[1]) for c, _, _, t in L], W, D, GAP), 1):
            placed = []
            for c, x, y, rot in pl:
                t = by[c][2].copy()
                if rot:
                    t.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
                    t.apply_translation(-t.bounds[0])
                t.apply_translation([x, y, 0])
                placed.append((c, t))
            name = f"ban-{g}-{i:02d}"
            m = trimesh.util.concatenate([t for _, t in placed])
            assert m.bounds[0].min() > -1e-6 and m.extents[0] + 2 <= W and m.extents[1] + 2 <= D and m.extents[2] + 5 <= H, name
            m.export(out / f"plates/{name}.stl")
            vol = sum(t.volume for _, t in placed) / 1000
            z = m.extents[2] + float(I["support_object_elevation"])
            hrs = (z / float(I["layer_height"])) * (float(I["exposure_time"]) + 3.0) / 3600
            draw_plate(out / f"plates/{name}.png", W, D, placed, f"{name}: {len(placed)} mảnh, cao {z:.0f} mm, {vol:.0f} cm³")
            info.append(dict(ban=name, nhua="trắng" if "trang" in g else "đen", tam_giu="tam-giu" in g, manh=[c for c, _ in placed], cao_mm=round(z, 1), resin_cm3=round(vol, 1), gio_uoc=round(hrs, 1)))
            where.update({c: name for c, _ in placed})
    for r in rows:
        r["ban_in"] = where[r["ma"]]
    with open(out / "danh-sach-in.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    buy = {}
    for n, p in P.MAN.items():
        if P.group(n) in ("S", "V", "CK", "B"):
            k = {"S": "servo", "V": "vít", "CK": "cơ khí", "B": "bột trám trắng"}[P.group(n)]
            buy.setdefault((k, P.VN.get(n, "") if k in ("servo", "cơ khí") else "", p["what"].split(",")[0] if k == "vít" else p["what"]), []).append(n)
    with open(out / "danh-sach-mua.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["loai", "ten", "quy_cach", "so_luong_2_chan", "khoi"])
        for (k, t, q), L in buy.items():
            w.writerow([k, t, q, 2 * len(L), " ".join(L)])
    (out / "plates.json").write_text(json.dumps(dict(may=[W, D, H], ghi_chu="giờ in là ước lượng: số lớp × (phơi + 3 s); resin chưa tính giá đỡ", ban=info), ensure_ascii=False, indent=1), encoding="utf-8")
    for i in info:
        print(i["ban"], len(i["manh"]), "mảnh", i["cao_mm"], "mm", i["resin_cm3"], "cm³", i["gio_uoc"], "h")
    print("tổng resin", round(sum(i["resin_cm3"] for i in info)), "cm³; mặt ngoài quay xuống > 25 %:", [(r["ma"], r["khoi"], r["mat_ngoai_quay_xuong"]) for r in rows if r["chan"] == "trái" and int(r["mat_ngoai_quay_xuong"][:-2]) > 25])


if __name__ == "__main__":
    main()

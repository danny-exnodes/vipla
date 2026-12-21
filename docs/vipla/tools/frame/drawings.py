"""Bản vẽ kỹ thuật VPII (PDF, A3 ngang), chiếu góc thứ nhất (TCVN 8-?):

  1. Bản vẽ tổng thể: ảnh 3 hình chiếu khung + giáp, kích thước bao, bảng khớp (servo, kiểu mô-đun, tầm quay đạt được).
  2. Danh mục chi tiết: mỗi trang 6 chi tiết, mỗi chi tiết 3 hình chiếu (đứng, cạnh, bằng) vẽ bằng đường bao, kích thước
     bao X × Y × Z, thể tích, khối lượng resin (1,15 g/cm³), số lỗ chốt.

    "$VIPLA_PY" docs/vipla/tools/frame/drawings.py --frame docs/vipla/frames/VPII --armor docs/vipla/armors/Tusker/vpii \
        --images <ảnh tổng thể ...> --out docs/vipla/frames/VPII/drawings
Mọi số lấy từ file lưới và json (không gõ tay)."""
import argparse
import glob
import json
import os

import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MPoly
import shapely
from shapely import polygons, union_all

A3 = (16.54, 11.69)
OUT = "."
DENS = 1.15


def outline(tm, axis, px=0.25):
    """Đường bao hình chiếu theo trục (0 = nhìn dọc X, 1 = Y, 2 = Z): tô tam giác lên ảnh lưới px mm, lấy đường viền."""
    from PIL import Image, ImageDraw
    from skimage import measure
    keep = [i for i in range(3) if i != axis]
    V = tm.vertices[:, keep]
    lo = V.min(0) - 2 * px
    n = np.ceil((V.max(0) - lo) / px).astype(int) + 3
    im = Image.new("1", (int(n[0]), int(n[1])), 0)
    d = ImageDraw.Draw(im)
    for f in (V[tm.faces] - lo) / px:
        d.polygon([tuple(q) for q in f], fill=1)
    A = np.asarray(im, float).T
    cs = measure.find_contours(A, 0.5)
    return [c * px + lo for c in cs if len(c) > 8]


def draw_geom(ax, cs, color="#2b2d31"):
    for c in cs:
        ax.plot(c[:, 0], c[:, 1], color=color, lw=0.6)


def title_block(fig, title, sub, page):
    fig.text(0.015, 0.975, title, fontsize=15, weight="bold", va="top")
    fig.text(0.015, 0.945, sub, fontsize=9, va="top", color="#444")
    fig.text(0.985, 0.015, f"Vipla · VPII Tusker · tờ {page} · đơn vị mm · chiếu góc thứ nhất", fontsize=8, ha="right", color="#444")


def part_cell(fig, rect, path, name, info):
    tm = trimesh.load(path, force="mesh")
    lo, hi = tm.bounds
    c = (lo + hi) / 2
    size = (hi - lo).max() * 1.15 + 1
    x0, y0, w, h = rect
    fig.text(x0 + 0.005, y0 + h - 0.012, name, fontsize=8.5, weight="bold", va="top")
    fig.text(x0 + 0.005, y0 + h - 0.032, info, fontsize=7, va="top", color="#333")
    # đứng (nhìn từ trước, dọc +Y → mặt phẳng XZ), cạnh (dọc X → YZ), bằng (từ trên → XY)
    views = [("Đứng", 1, (0, 2)), ("Cạnh", 0, (1, 2)), ("Bằng", 2, (0, 1))]
    for k, (nm, axis, (u, v)) in enumerate(views):
        ax = fig.add_axes([x0 + 0.005 + k * (w / 3), y0 + 0.01, w / 3 - 0.01, h - 0.06])
        g = outline(tm, axis)
        draw_geom(ax, g)
        ax.set_xlim(c[u] - size / 2, c[u] + size / 2); ax.set_ylim(c[v] - size / 2, c[v] + size / 2)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#bbb"); s.set_linewidth(0.4)
        ax.set_title(f"{nm}  {hi[u] - lo[u]:.1f} × {hi[v] - lo[v]:.1f}", fontsize=6.5, pad=2)


def catalog(pdf, items, title, page0):
    page = page0
    for i in range(0, len(items), 6):
        fig = plt.figure(figsize=A3)
        title_block(fig, title, f"Chi tiết {i + 1}–{min(i + 6, len(items))} / {len(items)}", page)
        for k, (path, name, info) in enumerate(items[i:i + 6]):
            r, cidx = divmod(k, 2)
            part_cell(fig, (0.02 + cidx * 0.49, 0.64 - r * 0.31, 0.47, 0.29), path, name, info)
        pdf.savefig(fig); fig.savefig(os.path.join(OUT, f"page_{page:02d}.png"), dpi=80); plt.close(fig)
        page += 1
    return page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--images", default=""); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    global OUT
    OUT = a.out
    J = json.load(open(os.path.join(a.frame, "joints.json"), encoding="utf-8"))["joints"]
    H = json.load(open(os.path.join(a.frame, "hardpoints.json"), encoding="utf-8"))
    chk = json.load(open(os.path.join(a.frame, "frame_check.json"), encoding="utf-8")) if os.path.exists(os.path.join(a.frame, "frame_check.json")) else {}
    poses = json.load(open(os.path.join(a.frame, "poses.json"), encoding="utf-8"))
    rng = {}
    for ang in poses.values():
        for k, v in ang.items():
            lo, hi = rng.get(k, (0.0, 0.0)); rng[k] = (min(lo, v), max(hi, v))
    pdf_path = os.path.join(a.out, "VPII_Tusker_drawings.pdf")
    with PdfPages(pdf_path) as pdf:
        # tờ 1: tổng thể
        fig = plt.figure(figsize=A3)
        title_block(fig, "VPII Tusker — bản vẽ tổng thể", "Khung VPII (xám) + giáp Tusker in resin. Ảnh chiếu thẳng góc, tư thế nghỉ.", 1)
        imgs = [p for p in a.images.split(",") if p]
        for k, p in enumerate(imgs[:3]):
            ax = fig.add_axes([0.01 + k * 0.215, 0.08, 0.21, 0.84])
            ax.imshow(plt.imread(p)); ax.axis("off")
        ax = fig.add_axes([0.66, 0.08, 0.33, 0.84]); ax.axis("off")
        rows = [["#", "Khớp", "Servo", "Kiểu", "Tầm dùng (°)"]]
        for j in J:
            lo, hi = rng.get(j["name"], (0, 0))
            rows.append([str(j["id"]), j["name"], j.get("servo") or "—", j["module"], f"{lo:+.0f} … {hi:+.0f}"])
        t = ax.table(cellText=rows, loc="upper center", cellLoc="left", colWidths=[0.06, 0.3, 0.18, 0.16, 0.3])
        t.auto_set_font_size(False); t.set_fontsize(7); t.scale(1, 1.18)
        conc = trimesh.load(os.path.join(a.frame, "concept.stl"))
        ext = conc.bounds[1] - conc.bounds[0]
        ax.text(0.0, 0.02, f"Kích thước bao concept: rộng {ext[0]:.0f} × sâu {ext[1]:.0f} × cao {ext[2]:.0f} mm\n"
                f"Lỗ bắt giáp D3.1×5: {len(H)} · khung kiểm {chk.get('poses', '?')} tư thế, cặp chạm: {len(chk.get('pairs', []))}",
                fontsize=8, va="bottom")
        pdf.savefig(fig); fig.savefig(os.path.join(a.out, "page_01.png"), dpi=80); plt.close(fig)
        page = 2
        # khung
        items = []
        for p in sorted(glob.glob(os.path.join(a.frame, "links", "*.stl"))):
            n = os.path.splitext(os.path.basename(p))[0]
            tm = trimesh.load(p)
            items.append((p, f"Khung · {n}", f"{tm.volume / 1000:.2f} cm³ · {tm.volume / 1000 * DENS:.1f} g · lỗ chốt {sum(h['link'] == n for h in H)}"))
        for p in sorted(glob.glob(os.path.join(a.frame, "parts", "*.stl"))):
            n = os.path.splitext(os.path.basename(p))[0]
            if "banhrang" in n and not n.endswith("_0"):
                continue                                         # bánh răng giống nhau: chỉ vẽ một
            tm = trimesh.load(p)
            items.append((p, f"Chi tiết rời · {n}", f"{tm.volume / 1000:.2f} cm³"))
        page = catalog(pdf, items, "VPII — chi tiết khung", page)
        # giáp
        amap = json.load(open(os.path.join(a.armor, "armor_map.json"), encoding="utf-8"))
        items = []
        for f, link in amap.items():
            p = os.path.join(a.armor, "assembly", f)
            tm = trimesh.load(p)
            items.append((p, f"Giáp · {os.path.splitext(f)[0]}", f"gắn {link} · {tm.volume / 1000:.2f} cm³ · {tm.volume / 1000 * DENS:.1f} g"))
        page = catalog(pdf, items, "Tusker — mảnh giáp", page)
    print(pdf_path, "tờ", page - 1)


if __name__ == "__main__":
    main()

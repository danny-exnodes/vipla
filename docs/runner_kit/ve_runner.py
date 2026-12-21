"""Bản vẽ runner A3 dùng chung (khung hoặc giáp), đọc kết quả của runner.py.
    python ve_runner.py --spec runner_spec.json --layouts <thư mục runner> [--renders <thư mục ảnh runner_X.png>]
                        --pdf out.pdf --project "ÉN-01 Mk-II · Giáp Bà Triệu" [--hw linh_kien.json]
linh_kien.json (tuỳ chọn): [["Mã","Tên","SL","Ghi chú"], ...] in thêm ở tờ tổng."""
import argparse, json, os
import trimesh, cairocffi as cairo
import drw as D

GREY = (0.45, 0.47, 0.5)


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lighten(c, a):
    return tuple(1 - (1 - x) * (1 - a) for x in c)


def runner_sheet(ctx, k, d, dirr, renders):
    W, H = d["size_mm"]; col = hexrgb(d["color"])
    s = 1.0
    while W * s > 240 or H * s > 230:
        s /= 2
    ox = 25 + (240 - W * s) / 2; oy = 16 + (230 + H * s) / 2
    v = D.View(ox, oy, s, h=("x", 1), v=("y", 1))
    from manh_sheets import sil
    run = trimesh.load(f"{dirr}/{k}_runner.stl", force="mesh")
    D.path_geom(ctx, sil(run, v), v); D.fill_stroke(ctx, lighten(col, 0.35), D.INK, D.THIN)
    for p in d["parts"]:
        tm = trimesh.load(f"{dirr}/{k}_{p['id']}_tren_runner.stl", force="mesh")
        D.path_geom(ctx, sil(tm, v), v); D.fill_stroke(ctx, lighten(col, 0.72), D.INK, D.MED)
        for gt in p["gates"]:
            D.line(ctx, v.P(gt[:3]), v.P(gt[3:]), lw=1.2, color=(0.75, 0.15, 0.1))
        tx, ty = p["tag"]; P0 = v.P((tx, ty, 0))
        ctx.rectangle(P0[0] - 4.5, P0[1] - 3, 9, 6); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
        ctx.set_source_rgb(*D.INK); ctx.set_line_width(0.25); ctx.stroke()
        D.text(ctx, P0[0], P0[1] + 1.1, p["id"], 3.0, True, align="center")
        bx = p["bbox"]; c = v.P(((bx[0] + bx[3]) / 2, (bx[1] + bx[4]) / 2, 0))
        D.text(ctx, c[0], c[1] + 1.6, p["id"], 4.6 if len(d["parts"]) < 12 else 3.4, True, align="center", color=(0.1, 0.2, 0.55))
    D.dim(ctx, v, (0, H, 0), (W, H, 0), off=5, orient="h")
    D.dim(ctx, v, (W, 0, 0), (W, H, 0), off=5, orient="v")
    D.text(ctx, 25, 251, f"Runner {k} · {d['title']}", 5.2, True)
    D.text(ctx, 25, 257, f"Hình chiếu bằng, tỉ lệ {'1:1' if s == 1 else f'1:{int(1 / s)}'}. Đỏ: cuống phun Ø1,6 (cắt sát, giũa phẳng). Thẻ số nổi 0,6 mm trên thanh.", 2.6)
    D.text(ctx, 25, 262, f"Thanh 4×4 mm. Mặt dưới runner = mặt bàn in. In cả runner hoặc in rời từng mảnh ({k}_<số>_tren_runner.stl).", 2.6)
    img = f"{renders}/runner_{k}.png" if renders else ""
    ytab = 16
    if img and os.path.exists(img):
        w, h = D.image(ctx, img, 272, 14, w=134); ytab = 14 + h + 6
    rows = [[p["id"], p["name"][:38], "×".join(f"{x:.0f}" for x in p["size_mm"]), f"{p['volume_cm3'] * 1.24 * 0.5:.0f}"] for p in d["parts"]]
    big = len(rows) <= 12
    yb = D.table(ctx, 272, ytab, [("Số", 10), ("Chi tiết", 76), ("Kích thước", 30), ("≈ g", 18)], rows,
                 size=2.3 if big else 1.75, rowh=4.4 if big else 3.35, bold_first=True)
    tot = sum(p["volume_cm3"] for p in d["parts"]) * 1.24 * 0.5
    D.text(ctx, 272, min(yb + 5, 248), f"Tổng ≈ {tot:.0f} g (PLA, độ đặc 50%; giáp vỏ mỏng: xem giap_khoi_luong.json).", 2.3, color=GREY)
    return "1:1" if s == 1 else f"1:{int(1 / s)}"


def cover(ctx, L, renders, hw, title):
    D.text(ctx, 25, 22, title, 7, True)
    rows = []
    for k, d in L.items():
        W, H = d["size_mm"]
        tot = sum(p["volume_cm3"] for p in d["parts"]) * 1.24 * 0.5
        rows.append([k, d["title"][:34], f"{d['parts'][0]['id']}–{d['parts'][-1]['id']}", str(len(d["parts"])), f"{W:.0f} × {H:.0f}", f"{tot:.0f}"])
    yb = D.table(ctx, 25, 30, [("Runner", 16), ("Nội dung", 66), ("Số", 24), ("SL", 10), ("Khổ (mm)", 24), ("≈ g", 14)], rows, size=2.4, rowh=4.8)
    y = yb + 6
    for i, k in enumerate(L):
        img = f"{renders}/runner_{k}.png" if renders else ""
        if img and os.path.exists(img) and y + (i // 3) * 54 + 50 < 245:
            xx = 25 + (i % 3) * 64; yy = y + (i // 3) * 54
            D.image(ctx, img, xx, yy, w=62); D.text(ctx, xx + 2, yy + 5, k, 6, True, color=(0.1, 0.2, 0.55))
    if hw:
        D.text(ctx, 222, 22, "Linh kiện mua sẵn", 4.2, True)
        D.table(ctx, 222, 26, [("Mã", 16), ("Tên", 70), ("SL", 14), ("Ghi chú", 84)], hw, size=2.3, rowh=4.4, bold_first=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--layouts", required=True)
    ap.add_argument("--renders", default=""); ap.add_argument("--pdf", required=True)
    ap.add_argument("--project", default="ÉN-01 Mk-II"); ap.add_argument("--hw", default="")
    ap.add_argument("--title", default="Bản vẽ khuôn (runner)")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    L = {k: json.load(open(f"{a.layouts}/{k}_layout.json")) for k in spec}
    hw = json.load(open(a.hw)) if a.hw else None
    PT = D.PT
    os.makedirs(os.path.dirname(a.pdf) or ".", exist_ok=True)
    pdf = cairo.PDFSurface(a.pdf, 420 * PT, 297 * PT); ctx = cairo.Context(pdf); ctx.scale(PT, PT)
    tot = len(L) + 1
    D.background(ctx); cover(ctx, L, a.renders, hw, a.title); D.frame_and_title(ctx, "Danh mục runner", 1, tot, "—", project=a.project); ctx.show_page()
    for n, (k, d) in enumerate(L.items(), 2):
        D.background(ctx); sc = runner_sheet(ctx, k, d, a.layouts, a.renders)
        D.frame_and_title(ctx, f"Runner {k} · {d['title']}"[:60], n, tot, sc, project=a.project); ctx.show_page()
    pdf.finish(); print("ok", a.pdf)


if __name__ == "__main__":
    main()

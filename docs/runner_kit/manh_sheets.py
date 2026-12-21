"""Bản vẽ từng mảnh (A4 ngang, chiếu góc thứ nhất TCVN): hình chiếu đứng / cạnh / bằng + kích thước bao + ảnh 3D.
Dùng chung cho khung và giáp:
    python manh_sheets.py --spec runner_spec.json --layouts <thư mục runner> --renders <thư mục ảnh> --pdf out.pdf --project "..."
Quy ước trục: Z lên, robot nhìn về +Y, +X = bên PHẢI robot (STL ở toạ độ lắp ráp hoặc toạ độ riêng của mảnh đều được)."""
import argparse, json, os, math
import numpy as np, trimesh, shapely, cairocffi as cairo
from shapely import polygons, union_all
import drw as D

PT = 72 / 25.4
W4, H4 = 297, 210
GREY = (0.45, 0.47, 0.5)
SCALES = [(5, "5:1"), (4, "4:1"), (2, "2:1"), (1.5, "1,5:1"), (1, "1:1"), (0.5, "1:2"), (0.25, "1:4")]


def sil(tm, v):
    """Hình bao (silhouette) nhanh: hợp các tam giác quay về phía người nhìn."""
    T = tm.triangles - v.o
    f = tm.face_normals @ v.n > 1e-6
    U = T[f] @ v.eh; V = T[f] @ v.ev
    rings = np.stack([U, V], 2)
    P = polygons(np.concatenate([rings, rings[:, :1]], 1))
    P = P[shapely.area(P) > 1e-7]
    g = union_all(P) if len(P) else shapely.Polygon()
    return g.buffer(0.01).buffer(-0.01)


def edges(ctx, tm, v, ang=35):
    """Cạnh gãy (feature edges) quay về phía người nhìn, nét mảnh: cho thấy chi tiết bề mặt giáp."""
    if len(tm.faces) > 400000:
        return
    fa = tm.face_adjacency; a = tm.face_adjacency_angles
    sel = a > math.radians(ang)
    fn = tm.face_normals @ v.n
    sel &= (fn[fa[:, 0]] > 0.05) | (fn[fa[:, 1]] > 0.05)
    E = tm.vertices[tm.face_adjacency_edges[sel]] - v.o
    ctx.set_source_rgb(0.25, 0.27, 0.3); ctx.set_line_width(0.08)
    for p, q in E:
        ctx.move_to(v.ox + p @ v.eh * v.s, v.oy - p @ v.ev * v.s)
        ctx.line_to(v.ox + q @ v.eh * v.s, v.oy - q @ v.ev * v.s)
    ctx.stroke()


def view_box(tm, eh, ev):
    lo, hi = tm.bounds
    c = np.array([lo, hi])
    u = sorted([lo @ eh, hi @ eh]); w = abs((hi - lo) @ eh)
    h = abs((hi - lo) @ ev)
    return w, h


def frame_a4(ctx, title, sub, no, tot, scale, project, date=None):
    import datetime
    date = date or datetime.date.today().strftime("%d/%m/%Y")
    ctx.set_source_rgb(*D.INK); ctx.set_line_width(0.45); ctx.rectangle(10, 8, 277, 194); ctx.stroke()
    x0, y0 = 167, 180
    ctx.set_source_rgb(1, 1, 1); ctx.rectangle(x0, y0, 120, 22); ctx.fill()
    ctx.set_source_rgb(*D.INK); ctx.set_line_width(0.3); ctx.rectangle(x0, y0, 120, 22); ctx.stroke()
    D.line(ctx, (x0, y0 + 8), (x0 + 120, y0 + 8), 0.2); D.line(ctx, (x0 + 84, y0 + 8), (x0 + 84, y0 + 22), 0.2)
    D.line(ctx, (x0 + 84, y0 + 15), (x0 + 120, y0 + 15), 0.2)
    D.text(ctx, x0 + 2, y0 + 5.6, project, 3.0, True)
    D.text(ctx, x0 + 2, y0 + 13.5, title, 3.4, True)
    D.text(ctx, x0 + 2, y0 + 19.5, sub, 2.2, color=GREY)
    D.text(ctx, x0 + 86, y0 + 12.8, f"Tỉ lệ {scale}", 2.6, True)
    D.text(ctx, x0 + 86, y0 + 19.8, f"Tờ {no}/{tot} · {date}", 2.3)


def projection_symbol(ctx, x, y):
    """Ký hiệu chiếu góc thứ nhất (ISO 5456)."""
    ctx.set_source_rgb(*D.INK); ctx.set_line_width(0.2)
    ctx.move_to(x, y - 2); ctx.line_to(x + 7, y - 3.5); ctx.line_to(x + 7, y + 3.5); ctx.line_to(x, y + 2); ctx.close_path(); ctx.stroke()
    for r in (3.5, 1.8):
        ctx.arc(x + 14, y, r, 0, 2 * math.pi); ctx.stroke()
    D.text(ctx, x + 19, y + 1, "Chiếu góc thứ nhất · mm", 2.2, color=GREY)


def page(ctx, part, tm, letter, color, renders, project, no, tot, lay):
    pid, name = part[0], part[1]
    X, Y, Z = np.eye(3)
    # đứng: nhìn từ trước (+Y); cạnh: nhìn từ bên phải robot (+X) đặt bên PHẢI hình đứng; bằng: nhìn từ trên đặt DƯỚI
    dirs = {"F": (-X, Z), "S": (Y, Z), "T": (-X, -Y)}
    ext = tm.extents
    wF, hF = ext[0], ext[2]; wS = ext[1]; hT = ext[1]
    availW, availH = 175 - 30, 165 - 30
    for s, stxt in SCALES:
        if (wF + wS) * s + 22 <= availW and (hF + hT) * s + 22 <= availH:
            break
    gx = 16 + (availW - (wF + wS) * s - 22) / 2 + 8
    gy = 16 + (availH - (hF + hT) * s - 22) / 2 + 6
    lo, hi = tm.bounds
    # gốc mỗi hình = góc trên-trái của khung bao (sheet)
    origins = {"F": (gx, gy), "S": (gx + wF * s + 22, gy), "T": (gx, gy + hF * s + 22)}
    fill = tuple(1 - (1 - c) * 0.28 for c in color)
    labels = {"F": "Hình chiếu đứng (nhìn trước)", "S": "Hình chiếu cạnh (nhìn từ bên phải)", "T": "Hình chiếu bằng (nhìn trên)"}
    for k, (eh, ev) in dirs.items():
        ox0, oy0 = origins[k]
        # đặt sao cho min(eh) -> ox0, max(ev) -> oy0
        corners = np.array([[a, b, c] for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])
        umin = (corners @ eh).min(); vmax = (corners @ ev).max(); umax = (corners @ eh).max(); vmin = (corners @ ev).min()
        v = D.View(ox0 - umin * s, oy0 + vmax * s, s)
        v.eh, v.ev, v.n, v.o = eh, ev, np.cross(eh, ev), np.zeros(3)
        g = sil(tm, v)
        D.path_geom(ctx, g, v); D.fill_stroke(ctx, fill, D.INK, D.MED)
        edges(ctx, tm, v)
        # kích thước bao
        p0 = umin * eh + vmin * ev; p1 = umax * eh + vmin * ev; p2 = umax * eh + vmax * ev
        D.dim(ctx, v, p0, p1, off=-6, orient="h", size=2.3)
        D.dim(ctx, v, p1, p2, off=5, orient="v", size=2.3)
        D.text(ctx, ox0, oy0 - 2.5, labels[k], 2.0, color=GREY)
    # thông tin
    x0 = 192
    img = f"{renders}/{pid}.png"
    if renders and os.path.exists(img):
        D.image(ctx, img, x0, 12, w=90)
    D.text(ctx, x0, 96, pid, 14, True, color=(0.1, 0.2, 0.55))
    D.text(ctx, x0, 103, name, 3.4, True)
    info = [("Runner", f"{letter} · {lay.get('title', '')}"[:44]), ("Kích thước bao", f"{ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f}".replace(".", ",")),
            ("Thể tích đặc", f"{tm.volume / 1000:.2f} cm³".replace(".", ",")), ("Khối lượng ≈", f"{tm.volume / 1000 * 1.24 * 0.5:.0f} g (PLA, 50%) · {tm.volume / 1000 * 1.15:.0f} g (resin đặc)"),
            ("Cuống phun", f"{len(part[3]['gates']) if part[3] else '-'} × Ø1,6"), ("Kín nước (watertight)", "có" if tm.is_watertight else "KHÔNG — sửa trước khi in")]
    y = 110
    for a, b in info:
        D.text(ctx, x0, y, a, 2.2, color=GREY); D.text(ctx, x0 + 30, y, b, 2.4); y += 5.2
    if len(part) > 4 and part[4]:
        D.text(ctx, x0, y + 2, part[4][:70], 2.3)
    projection_symbol(ctx, 16, 196)
    frame_a4(ctx, f"{pid} · {name}"[:46], "Bản vẽ chi tiết rời · tham chiếu bản vẽ runner + hướng dẫn lắp", no, tot, stxt, project)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--layouts", required=True)
    ap.add_argument("--renders", default=""); ap.add_argument("--pdf", required=True)
    ap.add_argument("--project", default="ÉN-01 Mk-II")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    items = []
    for L, sp in spec.items():
        lay = json.load(open(f"{a.layouts}/{L}_layout.json")) if os.path.exists(f"{a.layouts}/{L}_layout.json") else {}
        byid = {p["id"]: p for p in lay.get("parts", [])}
        h = sp.get("color", "#9aa0a8").lstrip("#"); col = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        for p in sp["parts"]:
            items.append((L, col, [p[0], p[1], p[2], byid.get(p[0]), p[3] if len(p) > 3 else ""], lay))
    os.makedirs(os.path.dirname(a.pdf) or ".", exist_ok=True)
    pdf = cairo.PDFSurface(a.pdf, W4 * PT, H4 * PT); ctx = cairo.Context(pdf); ctx.scale(PT, PT)
    for n, (L, col, part, lay) in enumerate(items, 1):
        tm = trimesh.load(part[2], force="mesh")
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        page(ctx, part, tm, L, col, a.renders, a.project, n, len(items), lay)
        ctx.show_page()
    pdf.finish()
    print("ok", a.pdf, len(items), "tờ")


if __name__ == "__main__":
    main()

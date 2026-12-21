"""Tiny technical-drawing toolkit on cairo, in sheet millimetres (A3 landscape 420 x 297)."""
import math
import numpy as np
import cairocffi as cairo
import trimesh
from shapely.geometry import Polygon, MultiPolygon, LineString
from shapely.ops import unary_union

FONT = "Inter"
INK = (0.08, 0.09, 0.11)
THIN = 0.13
MED = 0.25
THICK = 0.45
KIND_FILL = {"frame": (0.93, 0.93, 0.94), "gear": (0.99, 0.86, 0.55), "servo": (0.70, 0.78, 0.92),
             "bearing": (0.80, 0.82, 0.85), "shaft": (0.85, 0.86, 0.88), "hardware": (0.85, 0.86, 0.88),
             "stand": (0.80, 0.81, 0.83), "elec": (0.78, 0.90, 0.80)}
KIND_HATCH = {"frame": 45, "gear": -45, "servo": None, "bearing": 0, "shaft": None, "hardware": None,
              "stand": 45, "elec": None}
AX = {"x": 0, "y": 1, "z": 2}
PT = 72 / 25.4


def tm_of(man):
    mesh = man.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


class View:
    """h=('x',+1) means sheet-right = +world x. v=('z',+1) means sheet-up = +world z. Viewer looks along -n."""

    def __init__(self, ox, oy, scale, h=("x", 1), v=("z", 1), origin=(0, 0, 0)):
        self.ox, self.oy, self.s = ox, oy, scale
        self.h, self.v = (AX[h[0]], h[1]), (AX[v[0]], v[1])
        self.o = np.asarray(origin, float)
        eh = np.zeros(3); eh[self.h[0]] = self.h[1]
        ev = np.zeros(3); ev[self.v[0]] = self.v[1]
        self.eh, self.ev = eh, ev
        self.n = np.cross(eh, ev)          # toward the viewer

    def P(self, p):
        p = np.asarray(p, float) - self.o
        return self.ox + (p @ self.eh) * self.s, self.oy - (p @ self.ev) * self.s

    def uv(self, p):
        p = np.asarray(p, float) - self.o
        return p @ self.eh, p @ self.ev


_proj_cache = {}


def silhouette(tm, view):
    key = (id(tm), tuple(view.eh), tuple(view.ev))
    if key in _proj_cache:
        return _proj_cache[key]
    T = tm.triangles - view.o
    U = T @ view.eh; V = T @ view.ev
    polys = []
    for u, v in zip(U, V):
        p = Polygon(np.stack([u, v], 1))
        if p.area > 1e-4:
            polys.append(p)
    g = unary_union(polys) if polys else Polygon()
    g = g.buffer(0.02).buffer(-0.02)
    _proj_cache[key] = g
    return g


def path_geom(ctx, g, view):
    geoms = g.geoms if isinstance(g, MultiPolygon) else [g]
    for p in geoms:
        if p.is_empty:
            continue
        for r in [p.exterior] + list(p.interiors):
            pts = [(view.ox + u * view.s, view.oy - v * view.s) for u, v in r.coords]
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.close_path()


def fill_stroke(ctx, fill, stroke=INK, lw=MED, dash=None):
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    if fill is not None:
        ctx.set_source_rgb(*fill); ctx.fill_preserve()
    ctx.set_source_rgb(*stroke); ctx.set_line_width(lw)
    if dash:
        ctx.set_dash(dash)
    ctx.stroke(); ctx.set_dash([])


def hatch(ctx, g, view, angle_deg, spacing=1.1, lw=0.1):
    if angle_deg is None or g.is_empty:
        return
    ctx.save()
    path_geom(ctx, g, view); ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ctx.clip()
    x0, y0, x1, y1 = g.bounds
    cx, cy = view.ox + (x0 + x1) / 2 * view.s, view.oy - (y0 + y1) / 2 * view.s
    rad = math.hypot(x1 - x0, y1 - y0) * view.s / 2 + 2
    a = math.radians(angle_deg)
    d = np.array([math.cos(a), -math.sin(a)]); nrm = np.array([-d[1], d[0]])
    ctx.set_source_rgb(*INK); ctx.set_line_width(lw)
    k = -rad
    while k <= rad:
        p = np.array([cx, cy]) + nrm * k
        ctx.move_to(*(p - d * rad)); ctx.line_to(*(p + d * rad))
        k += spacing
    ctx.stroke()
    ctx.restore()


def draw_parts(ctx, view, parts, keep=None, lw=MED, fade=False):
    """parts: list of (name, tm, kind). keep: optional halfspace (point, normal) to keep (x-p).n <= 0."""
    items = []
    for name, tm, kind in parts:
        depth = tm.bounds.mean(0) @ view.n
        items.append((depth, name, tm, kind))
    items.sort(key=lambda t: t[0])
    for depth, name, tm, kind in items:
        g = silhouette(tm, view)
        if g.is_empty:
            continue
        path_geom(ctx, g, view)
        f = KIND_FILL[kind]
        if fade:
            f = tuple(0.5 + 0.5 * c for c in f)
        fill_stroke(ctx, f, (0.35, 0.36, 0.40) if fade else INK, lw * (0.7 if fade else 1))


def section_polys(tm, point, normal, view):
    sec = tm.section(plane_origin=point, plane_normal=normal)
    if sec is None:
        return Polygon()
    Mx = np.eye(4)
    Mx[0, :3] = view.eh; Mx[1, :3] = view.ev; Mx[2, :3] = normal
    Mx[:3, 3] = -np.array([view.o @ view.eh, view.o @ view.ev, np.asarray(point) @ normal])
    try:
        pl, _ = sec.to_2D(to_2D=Mx)
        polys = pl.polygons_full
    except Exception:
        return Polygon()
    return unary_union([p for p in polys if p.area > 1e-3]) if polys else Polygon()


def draw_section(ctx, view, parts, point, normal, clip_world=None):
    """Section through plane (point, normal pointing toward the viewer): geometry beyond the plane is drawn
    (faded silhouettes of the trimmed parts) and cut faces are hatched."""
    import manifold3d as m3
    from geo import halfspace
    behind = []
    for name, man, kind in parts:
        cut = man ^ halfspace(np.asarray(point) - np.asarray(normal) * 0.05, -np.asarray(normal), size=900)
        if cut.is_empty():
            continue
        behind.append((name, tm_of(cut), kind))
    draw_parts(ctx, view, behind, fade=True)
    for name, man, kind in parts:
        tm = tm_of(man)
        g = section_polys(tm, point, normal, view)
        if g.is_empty:
            continue
        path_geom(ctx, g, view)
        fill_stroke(ctx, KIND_FILL[kind], INK, THICK)
        hatch(ctx, g, view, KIND_HATCH[kind])


# ---------------- annotation ----------------
def text(ctx, x, y, s, size=3.0, bold=False, color=INK, align="left", italic=False, rot=0):
    ctx.save()
    ctx.select_font_face(FONT, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    xb, yb, tw, th, xa, ya = ctx.text_extents(s)
    ctx.translate(x, y)
    if rot:
        ctx.rotate(math.radians(rot))
    dx = {"left": 0, "center": -tw / 2 - xb, "right": -tw - xb}[align]
    ctx.set_source_rgb(*color)
    ctx.move_to(dx, 0); ctx.show_text(s)
    ctx.restore()
    return tw


def line(ctx, a, b, lw=THIN, dash=None, color=INK):
    ctx.new_path()
    ctx.set_source_rgb(*color); ctx.set_line_width(lw)
    if dash:
        ctx.set_dash(dash)
    ctx.move_to(*a); ctx.line_to(*b); ctx.stroke(); ctx.set_dash([])


def arrow(ctx, tip, frm, size=2.0):
    d = np.subtract(tip, frm); d = d / (np.linalg.norm(d) + 1e-9)
    n = np.array([-d[1], d[0]])
    b = np.asarray(tip) - d * size
    ctx.new_path(); ctx.move_to(*tip); ctx.line_to(*(b + n * size * 0.3)); ctx.line_to(*(b - n * size * 0.3)); ctx.close_path()
    ctx.set_source_rgb(*INK); ctx.fill()


def centerline(ctx, view, p0, p1, ext=3.0):
    a, b = np.array(view.P(p0)), np.array(view.P(p1))
    d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
    line(ctx, a - d * ext, b + d * ext, lw=0.13, dash=[6, 1.2, 1, 1.2], color=(0.15, 0.25, 0.6))


def dim(ctx, view, p0, p1, off=8.0, txt=None, orient="h", size=2.6):
    """Linear dimension between world points; orient 'h' or 'v' (sheet axes) or 'a' aligned. off in sheet mm."""
    a, b = np.array(view.P(p0)), np.array(view.P(p1))
    if orient == "h":
        y = min(a[1], b[1]) - off if off > 0 else max(a[1], b[1]) - off
        A, Bp = np.array([a[0], y]), np.array([b[0], y])
        val = abs((np.subtract(p1, p0)) @ view.eh)
    elif orient == "v":
        x = max(a[0], b[0]) + off if off > 0 else min(a[0], b[0]) + off
        A, Bp = np.array([x, a[1]]), np.array([x, b[1]])
        val = abs((np.subtract(p1, p0)) @ view.ev)
    else:
        d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]])
        A, Bp = a + n * off, b + n * off
        val = np.linalg.norm(np.subtract(p1, p0))
    for p, q in ((a, A), (b, Bp)):
        v = q - p; L = np.linalg.norm(v)
        if L > 0.5:
            line(ctx, p + v / L * 0.8, q + v / L * 1.2, lw=0.1)
    line(ctx, A, Bp, lw=0.13)
    arrow(ctx, A, Bp); arrow(ctx, Bp, A)
    s = txt if txt is not None else fmt(val)
    mid = (A + Bp) / 2
    if orient == "v":
        text(ctx, mid[0] - 0.8, mid[1], s, size, align="center", rot=-90)
    elif orient == "h":
        text(ctx, mid[0], mid[1] - 0.8, s, size, align="center")
    else:
        ang = math.degrees(math.atan2(Bp[1] - A[1], Bp[0] - A[0]))
        if ang > 90 or ang < -90:
            ang += 180
        text(ctx, mid[0], mid[1] - 0.8, s, size, align="center", rot=ang)


def fmt(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")


def leader(ctx, view, p_world, to_sheet, label, size=2.8, bal=True):
    a = np.array(view.P(p_world)); b = np.array(to_sheet)
    ctx.new_path(); ctx.arc(a[0], a[1], 0.45, 0, 2 * math.pi); ctx.set_source_rgb(*INK); ctx.fill()
    if bal:
        r = max(3.0, 0.62 * len(label) * size * 0.55 + 1.2)
        d = (a - b) / (np.linalg.norm(a - b) + 1e-9)
        line(ctx, a, b + d * r, lw=0.13)
        ctx.new_path(); ctx.arc(b[0], b[1], r, 0, 2 * math.pi)
        ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve(); ctx.set_source_rgb(*INK); ctx.set_line_width(0.2); ctx.stroke()
        text(ctx, b[0], b[1] + size * 0.36, label, size, True, align="center")
    else:
        line(ctx, a, b, lw=0.13)
        text(ctx, b[0] + 1, b[1] + 1, label, size)


def table(ctx, x, y, cols, rows, size=2.4, rowh=4.6, head=True, widths=None, bold_first=False):
    """cols: list of (title, width). rows: list of lists of str. Returns bottom y."""
    W = sum(w for _, w in cols)
    yy = y
    ctx.set_line_width(0.13)
    if head:
        ctx.rectangle(x, yy, W, rowh); ctx.set_source_rgb(0.92, 0.93, 0.95); ctx.fill()
        xx = x
        for t, w in cols:
            text(ctx, xx + 1.0, yy + rowh * 0.7, t, size, True)
            xx += w
        yy += rowh
    for r in rows:
        xx = x
        for i, ((t, w), cell) in enumerate(zip(cols, r)):
            text(ctx, xx + 1.0, yy + rowh * 0.7, str(cell), size, bold_first and i == 0)
            xx += w
        line(ctx, (x, yy + rowh), (x + W, yy + rowh), lw=0.08, color=(0.6, 0.62, 0.66))
        yy += rowh
    ctx.set_source_rgb(*INK); ctx.set_line_width(0.2)
    ctx.rectangle(x, y, W, yy - y); ctx.stroke()
    xx = x
    for t, w in cols[:-1]:
        xx += w
        line(ctx, (xx, y), (xx, yy), lw=0.08, color=(0.6, 0.62, 0.66))
    return yy


def background(ctx):
    ctx.set_source_rgb(1, 1, 1); ctx.paint()


def frame_and_title(ctx, sheet_title, sheet_no, sheet_total, scale_txt, project="ÉN-01 MOTOR · Khung xương có truyền động",
                    date=None):
    import datetime
    date = date or datetime.date.today().strftime("%d/%m/%Y")
    # white-out outside the frame and under the title block, then draw them on top of the content
    ctx.set_source_rgb(1, 1, 1)
    ctx.rectangle(0, 0, 420, 10); ctx.rectangle(0, 287, 420, 10); ctx.rectangle(0, 0, 20, 297); ctx.rectangle(410, 0, 10, 297)
    ctx.rectangle(230, 251, 180, 36)
    ctx.fill()
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(0.5); ctx.rectangle(20, 10, 390, 277); ctx.stroke()
    ctx.set_line_width(0.18); ctx.rectangle(10, 5, 405, 287); ctx.stroke()
    # zone marks
    for i in range(8):
        x = 20 + 390 * (i + 0.5) / 8
        text(ctx, x, 8.6, str(i + 1), 2.4, align="center")
    for i, c in enumerate("ABCDEF"):
        y = 10 + 277 * (i + 0.5) / 6
        text(ctx, 15, y + 1, c, 2.4, align="center")
    # title block 180 x 36
    x0, y0 = 230, 251
    ctx.set_line_width(0.4); ctx.rectangle(x0, y0, 180, 36); ctx.stroke()
    for yy in (y0 + 12, y0 + 24):
        line(ctx, (x0, yy), (x0 + 180, yy), 0.2)
    for xx in (x0 + 110, x0 + 145):
        line(ctx, (xx, y0 + 12), (xx, y0 + 36), 0.2)
    text(ctx, x0 + 3, y0 + 8.2, project, 4.2, True)
    text(ctx, x0 + 3, y0 + 20.0, sheet_title, 3.6, True)
    text(ctx, x0 + 3, y0 + 32.0, "Thiết kế: Én Nam · Vẽ: Claude · Duyệt: Danny Tran", 2.6)
    text(ctx, x0 + 112, y0 + 16.5, "Tỉ lệ", 2.2, color=(0.4, 0.4, 0.45)); text(ctx, x0 + 112, y0 + 21.5, scale_txt, 3.0, True)
    text(ctx, x0 + 147, y0 + 16.5, "Tờ", 2.2, color=(0.4, 0.4, 0.45)); text(ctx, x0 + 147, y0 + 21.5, f"{sheet_no} / {sheet_total}", 3.0, True)
    text(ctx, x0 + 112, y0 + 28.5, "Đơn vị", 2.2, color=(0.4, 0.4, 0.45)); text(ctx, x0 + 112, y0 + 33.5, "mm", 3.0, True)
    text(ctx, x0 + 147, y0 + 28.5, "Ngày", 2.2, color=(0.4, 0.4, 0.45)); text(ctx, x0 + 147, y0 + 33.5, date, 3.0, True)


def image(ctx, path, x, y, w=None, h=None):
    img = cairo.ImageSurface.create_from_png(path)
    iw, ih = img.get_width(), img.get_height()
    s = (w / iw) if w else (h / ih)
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.set_source_surface(img, 0, 0); ctx.paint(); ctx.restore()
    return iw * s, ih * s

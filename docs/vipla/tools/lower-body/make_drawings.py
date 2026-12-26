"""Bản vẽ VPII Tusker, PDF A3 ngang, hai cuốn: sơ đồ lắp ghép có màu (bìa, bản đồ cụm, lưu ý khi in, hình tách rời, các công đoạn, tháo ra) và bản vẽ mảnh (bảng mọi mảnh, tờ chi tiết từng loại in).

    "$VIPLA_PY" docs/vipla/tools/lower-body/view_prep.py
    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/lower-body/render_views.py
    "$VIPLA_PY" docs/vipla/tools/lower-body/make_drawings.py [--book assembly|parts] [--only 1,5,30]     → <bộ>/drawings/*.pdf

Mọi mã, tên, số đo lấy từ tệp. Mỗi tờ tự kiểm: chữ không đè hình, không đè chữ khác, không ra khỏi khung; sai thì script dừng và nói ở đâu."""
import argparse
import csv
import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path

import parts as P

P.low()
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.backends.backend_pdf import Name, PdfFile, PdfPages  # noqa: E402
from PIL import Image, ImageFont  # noqa: E402

import flat  # noqa: E402
import pose  # noqa: E402
import upper  # noqa: E402

T, CACHE = P.texts(), P.CACHE
WHAT = "cả robot" if P.WHOLE else "thân dưới: hai chân, hông, khung chậu"
BOOK = {"assembly": ("sơ đồ lắp ghép", P.OUT / f"drawings/VPII-Tusker-{'' if P.WHOLE else 'lower-body-'}assembly-guide.pdf"), "parts": ("bản vẽ mảnh", P.OUT / f"drawings/VPII-Tusker-{'' if P.WHOLE else 'lower-body-'}part-drawings.pdf")}
DATE, STATUS = "2026-12-25", "mô hình máy tính, chưa in"
PT = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))
SCENES = json.loads((CACHE / "steps.json").read_text(encoding="utf-8"))
ORDER, N_ORDER = pose.ORDER, pose.N
W, H = 420.0, 297.0
INK, GREY, LINE, PANEL, RED, ORANGE = "#1d2329", "#5d6771", "#aab3bc", (226, 231, 236), "#b3261e", (240, 106, 10)
plt.rcParams.update({"pdf.fonttype": 42, "font.family": "Segoe UI", "pdf.compression": 9})
FONT = {b: ImageFont.truetype(f"C:/Windows/Fonts/segoeui{'b' if b else ''}.ttf", 200) for b in (False, True)}
MM = 25.4 / 72                                                       # 1 pt = 0,353 mm
vn = lambda x, k=1: f"{x:.{k}f}".replace(".", ",")
code = lambda n: "/".join(PT[n]["code"].values())
wide = lambda s, pt, bold=False: FONT[bold].getlength(s) / 200 * pt * MM


def jpeg(pdf, data, id, smask=None, plain=PdfFile._writeImg):
    """Ảnh dựng ghi vào PDF bằng JPEG (matplotlib chỉ biết nén kiểu PNG, tệp to gấp mấy lần); ảnh nét tối đa 256 màu giữ cách cũ."""
    im = Image.fromarray(data.squeeze())
    if smask or im.mode != "RGB" or im.getcolors(256):
        return plain(pdf, data, id, smask)
    b = BytesIO()
    im.save(b, "JPEG", quality=90, subsampling=0)
    with plt.rc_context({"pdf.compression": 0}):
        pdf.beginStream(id, pdf.reserveObject("length of image stream"), dict(Type=Name("XObject"), Subtype=Name("Image"), Width=im.width, Height=im.height, ColorSpace=Name("DeviceRGB"), BitsPerComponent=8, Filter=Name("DCTDecode")))
        pdf.currentstream.write(b.getvalue())
        pdf.endStream()


PdfFile._writeImg = jpeg


def lines(text, w, pt, bold=False):
    """Ngắt dòng theo bề rộng; **chữ** là chữ đậm. Mỗi dòng là danh sách (đoạn, đậm)."""
    words = [(x, bold or k % 2 == 1) for k, seg in enumerate(text.split("**")) for x in re.findall(r"[^ ]+ *| +", seg)]
    out, cur, x = [], [], 0.0
    for t, b in words:
        a = wide(t.rstrip(), pt, b)
        if a > w:
            raise SystemExit(f"DỪNG: chữ '{t}' rộng hơn khung {w:.0f} mm")
        if cur and x + a > w:
            out.append(cur)
            cur, x = [], 0.0
        if cur and cur[-1][1] == b:
            cur[-1] = (cur[-1][0] + t, b)
        else:
            cur.append((t, b))
        x += wide(t, pt, b)
    return out + [cur] if cur else out


class Page:
    def __init__(s, name):
        s.name, s.texts, s.solid = name, [], []
        s.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        s.ax = s.fig.add_axes([0, 0, 1, 1])
        s.ax.set(xlim=(0, W), ylim=(0, H))
        s.ax.axis("off")

    def text(s, x, y, t, pt=8, bold=False, w=None, h=None, col=INK, ha="left", lead=1.34):
        """Chữ bắt đầu từ mép trên y, trong khung rộng w (cao h). Trả về chiều cao đã dùng."""
        L = lines(t, w or 1e4, pt, bold)
        lh = pt * MM * lead
        if h is not None and len(L) * lh > h + 0.3:
            raise SystemExit(f"DỪNG: tờ '{s.name}': '{t[:50]}…' cao {len(L) * lh:.1f} mm, khung chỉ {h:.1f} mm")
        for i, runs in enumerate(L):
            full = sum(wide(r, pt, b) for r, b in runs[:-1]) + wide(runs[-1][0].rstrip(), pt, runs[-1][1])
            a = x - {"left": 0, "center": full / 2, "right": full}[ha]
            y1 = y - i * lh
            s.texts.append((a, y1 - pt * MM * 1.12, a + full, y1 - pt * MM * 0.12, t[:40]))
            for r, b in runs:
                s.ax.text(a, y1 - pt * MM * 0.98, r.rstrip(), fontsize=pt, weight="bold" if b else "normal", color=col, va="baseline", ha="left", zorder=5)
                a += wide(r, pt, b)
        return len(L) * lh

    def rect(s, x0, y0, x1, y1, fc="none", ec=LINE, lw=0.5, z=0):
        s.ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc if isinstance(fc, str) else tuple(c / 255 for c in fc), ec=ec, lw=lw, zorder=z))

    def line(s, a, b, col=INK, lw=0.5, z=4, **k):
        s.ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=lw, zorder=z, solid_capstyle="butt", **k)

    def image(s, im, x0, y0, x1, y1, own=None):
        """im: RGB; own: mặt nạ phần có hình (để kiểm chữ), mặc định cả khung ảnh."""
        s.ax.imshow(np.asarray(im), extent=(x0, x1, y0, y1), zorder=1, interpolation="none", aspect="auto")
        s.ax.set(xlim=(0, W), ylim=(0, H))
        s.solid.append((x0, y0, x1, y1, np.ones((1, 1), bool) if own is None else own))

    def logo(s, x1, y1, h):
        """Logo VIPLA chính thức, vẽ bằng véc-tơ; góc trên phải ở (x1, y1), cao h mm."""
        svg = (P.ROOT / "docs/vipla/brand/logo/v2/files/vipla-logo_dark.svg").read_text(encoding="utf-8")
        w0, h0 = map(float, re.search(r'viewBox="0 0 (\S+) (\S+)"', svg).groups())
        k, v, c = h / h0, [], []
        for t, u in re.findall(r"([MLCZ])([^MLCZ]*)", svg.split(' d="')[1].split('"')[0]):
            q = np.array(u.split(), float).reshape(-1, 2) if u else [v[-1]]
            v += [(x1 - (w0 - x) * k, y1 - y * k) for x, y in q] if u else q
            c += {"M": [1], "L": [2], "C": [4] * 3, "Z": [79]}[t]
        s.ax.add_patch(plt.matplotlib.patches.PathPatch(plt.matplotlib.path.Path(v, c), fc=INK, ec="none", zorder=4))

    def finish(s, pdf, no, total):
        s.line((10, 13), (W - 10, 13), LINE, 0.6)
        s.text(10, 10.6, f"**VPII Tusker** · {WHAT} · {s.name}", 7.5, col=GREY)
        s.text(W - 10, 10.6, f"Bản {DATE} · {STATUS} · đơn vị mm · tờ {no}/{total}", 7.5, col=GREY, ha="right")
        bad = []
        for i, (x0, y0, x1, y1, t) in enumerate(s.texts):
            if x0 < 8 or x1 > W - 8 or y0 < 4 or y1 > H - 5:
                bad.append(f"ra ngoài tờ: '{t}'")
            for u in s.texts[i + 1:]:
                if min(x1, u[2]) - max(x0, u[0]) > 0.2 and min(y1, u[3]) - max(y0, u[1]) > 0.2:
                    bad.append(f"chữ đè chữ: '{t}' và '{u[4]}'")
            for a0, b0, a1, b1, m in s.solid:
                r, c = m.shape
                j0, j1 = (int(np.clip((v - a0) / (a1 - a0) * c, 0, c)) for v in (x0, x1 + (a1 - a0) / c))
                i0, i1 = (int(np.clip((b1 - v) / (b1 - b0) * r, 0, r)) for v in (y1, y0 - (b1 - b0) / r))
                if m[i0:i1, j0:j1].any():
                    bad.append(f"chữ đè hình: '{t}'")
        if bad:
            s.fig.savefig(CACHE / "loi.png", dpi=110)
            raise SystemExit(f"DỪNG: tờ {no} '{s.name}':\n  " + "\n  ".join(sorted(set(bad))[:12]))
        pdf.savefig(s.fig)
        plt.close(s.fig)


def sprite(kind, name):
    f = CACHE / f"img/{kind}/{name}.png"
    return Image.open(f), json.loads(f.with_suffix(".json").read_text(encoding="utf-8"))


def over(im, bg):
    b = Image.new("RGBA", im.size, (*bg, 255))
    b.alpha_composite(im)
    return b.convert("RGB")


def fit(pg, im, box, bg, dpi=260):
    """Đặt ảnh vừa khít khung box trên nền bg."""
    x0, y0, x1, y1 = box
    k = min((x1 - x0) / im.width, (y1 - y0) / im.height)
    w, h = im.width * k, im.height * k
    n = max(1, round(w / 25.4 * dpi))
    if n < im.width:
        im = im.resize((n, round(n * im.height / im.width)), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 20
    x, y = (x0 + x1 - w) / 2, (y0 + y1 - h) / 2
    pg.image(over(im, bg), x, y, x + w, y + h, a)
    return x, y, k


# ------------------------------------------------------------------ hình chiếu
TINT = dict(white=(0.97, 0.97, 0.97), gold=(0.97, 0.86, 0.60), carbon=(0.70, 0.73, 0.79), black=(0.66, 0.68, 0.72), mesh=(0.76, 0.78, 0.76), gunmetal=(0.82, 0.80, 0.75), light=(0.89, 0.91, 0.93), steel=(0.80, 0.82, 0.84))
DIRS = dict(ngoai=np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], float), truoc=np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float), tren=np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], float))
OUT_PX, SS = 12, 2                                                   # điểm ảnh trên mỗi mm giấy; vẽ to gấp đôi rồi thu lại


def ortho(n, d, s):
    """Hình chiếu thẳng góc có nét thấy: đường bao, bậc, gờ sắc, ranh giới vùng sơn. s: mm giấy trên mm thật. Vẽ rồi thì lấy lại từ env/cache khi lưới, màu, tỉ lệ không đổi."""
    key = hashlib.md5((CACHE / f"mesh/{n}.npz").read_bytes() + repr((d, s, PT[n]["frame"], PT[n]["paint"], TINT, OUT_PX, SS, "1")).encode()).hexdigest()
    f = CACHE / f"img/ortho/{n}-{d}-{key[:12]}.npz"
    if f.exists():
        z = np.load(f)
        return Image.fromarray(z["im"]), *z["box"].tolist(), z["on"]
    f.parent.mkdir(parents=True, exist_ok=True)
    for old in f.parent.glob(f"{n}-{d}-*.npz"):
        old.unlink()
    z = np.load(CACHE / f"mesh/{n}.npz")
    R = DIRS[d] @ np.array(PT[n]["frame"])
    Q, t = z["v"].astype(float) @ R.T, z["t"]
    px = OUT_PX * SS * s
    pad = 0.5 / s
    near = np.cross(Q[t[:, 1]] - Q[t[:, 0]], Q[t[:, 2]] - Q[t[:, 0]])[:, 2] > 0
    t, face = t[near], z["lab"][near]                                # khối kín: mặt quay lưng không bao giờ thấy, bỏ đi cho nhanh gấp đôi
    lo = Q[:, :2].min(0) - pad
    w, h = (np.ceil((np.ptp(Q[:, :2], axis=0) + 2 * pad) * px / SS).astype(int) * SS)
    Z, I = flat.raster(Q, t, lo, px, w, h)
    a = Q[t]
    N = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    on = I >= 0
    M, lab = N[I], face[I]
    M[~on] = 0
    nz = np.maximum(np.abs(M[..., 2]), 0.08)
    edge, soft = np.zeros_like(on), np.zeros_like(on)
    # viền chỉ vẽ nơi nước sơn đổi; lưới giữa đĩa, rãnh đĩa và chỉ đế có nước sơn riêng dù cùng tên màu
    look = [(c, next((k for k in ("centre", "valley", "line") if a.endswith("_" + k)), "")) for a, c in PT[n]["paint"].items()]
    tone = np.array([look.index(q) for q in look])[np.minimum(lab, len(look) - 1)]
    for ax, k in ((1, 0), (0, 1)):
        A, B = [slice(None)] * 2, [slice(None)] * 2
        A[ax], B[ax] = slice(None, -1), slice(1, None)
        A, B = tuple(A), tuple(B)
        g = (1 if ax else -1) / px                                   # hàng tăng thì "lên" giảm
        jump = np.minimum(np.abs(Z[B] - Z[A] + M[A][..., k] / nz[A] * g), np.abs(Z[B] - Z[A] + M[B][..., k] / nz[B] * g))
        both = on[A] & on[B]
        edge[A] |= both & ((jump > 0.12 / s ** 0.5) | ((M[A] * M[B]).sum(-1) < 0.86))
        soft[A] |= both & (tone[A] != tone[B])
    rim = on ^ flat.nd.binary_erosion(on, iterations=3)
    edge = flat.nd.binary_dilation(edge & on)
    tint = np.array([TINT[c] for c in PT[n]["paint"].values()])[np.minimum(lab, len(PT[n]["paint"]) - 1)] if P.group(n) in "GH" else np.broadcast_to(np.array([0.84, 0.88, 0.93]), M.shape)
    L = tint * (0.74 + 0.26 * np.clip(0.35 * M[..., 1] - 0.2 * M[..., 0] + 0.9 * M[..., 2], 0, 1))[..., None]
    L = np.where(on[..., None], L, 1.0)
    L = np.where((soft & on)[..., None], L * 0.55, L)
    L = np.where(edge[..., None], 0.22 * L, L)
    L = np.where(rim[..., None], 0.08, L)
    L = L.reshape(h // SS, SS, w // SS, SS, 3).mean((1, 3))
    im = Image.fromarray((L * 255).round().astype(np.uint8)).quantize(96, dither=Image.Dither.NONE).convert("RGB")
    box, on = (float(w / px * s), float(h / px * s), pad * s), on.reshape(h // SS, SS, w // SS, SS).any((1, 3))
    np.savez_compressed(f, im=np.asarray(im), box=box, on=on)
    return im, *box, on


def dim(pg, a, b, t, off):
    """Đường kích thước từ a đến b, dời theo off (0, −v) hoặc (u, 0); chữ nằm giữa, có khe trống trong nét."""
    a, b, off = np.array(a, float), np.array(b, float), np.array(off, float)
    p, q = a + off, b + off
    e = off / np.linalg.norm(off)
    for u, v in ((a, p), (b, q)):
        pg.line(u + e * 0.8, v + e * 1.0, GREY, 0.35)
    w, L = wide(t, 7), np.linalg.norm(q - p)
    c, h = (p + q) / 2, 7 * MM
    flat_ = abs(off[0]) < 1e-6
    d = (q - p) / L
    if flat_ and L > w + 8 or not flat_ and L > h + 7:
        gap = (w if flat_ else h) / 2 + 0.8
        for s, u in ((-1, p), (1, q)):
            pg.ax.annotate("", xy=u, xytext=c + d * s * gap, arrowprops=dict(arrowstyle="-|>,head_width=0.12,head_length=0.3", lw=0.45, color=INK, shrinkA=0, shrinkB=0), zorder=4)
        pg.text(c[0], c[1] + h * 0.62, t, 7, ha="center")
    else:                                                            # hẹp: mũi tên từ ngoài vào, chữ ra ngoài
        for s, u in ((-1, p), (1, q)):
            pg.ax.annotate("", xy=u, xytext=u + d * s * 4, arrowprops=dict(arrowstyle="-|>,head_width=0.12,head_length=0.3", lw=0.45, color=INK, shrinkA=0, shrinkB=0), zorder=4)
        pg.line(p, q, INK, 0.45)
        if flat_:
            pg.text(q[0] + 5, c[1] + h * 0.62, t, 7)
        else:
            pg.text(c[0] + 1.2, c[1] + h * 0.62, t, 7)


SCALES = [(10, "10:1"), (5, "5:1"), (4, "4:1"), (3, "3:1"), (2, "2:1"), (1.5, "1,5:1"), (1, "1:1"), (1 / 1.5, "1:1,5"), (0.5, "1:2"), (0.4, "1:2,5")]
SEEN = {(40, 18): "từ trước, phía ngoài", (-40, 18): "từ trước, phía trong", (140, 18): "từ sau, phía ngoài", (-140, 18): "từ sau, phía trong"}


def scale(n):
    """Tỉ lệ to nhất vừa ô; row: hình từ trên đặt bên phải thay vì bên dưới, khi nhờ vậy vẽ được to hơn."""
    W3, D3, H3 = PT[n]["size"]
    return next((v, t, r) for v, t in SCALES for r in (False, True) if ((H3 * v <= 86 and (D3 + 2 * W3) * v <= 84) if r else ((H3 + D3) * v <= 81 and (D3 + W3) * v <= 100)))


def ahead(n):
    for d in DIRS:
        ortho(n, d, scale(n)[0])


def cell(pg, n, x0, y0, w, h):
    o = PT[n]
    pg.rect(x0, y0, x0 + w, y0 + h)
    y = y0 + h - 2
    pg.text(x0 + 3, y, code(n), 13, True, col=INK)
    a = wide(code(n), 13, True) + 7
    pg.text(x0 + 3 + a, y - 0.4, o["vn"], 10.5, True, w=w - a - 34, h=6)
    W3, D3, H3 = o["size"]
    s, sname, row = scale(n)
    pg.text(x0 + w - 3, y - 0.6, f"tỉ lệ **{sname}**", 9, ha="right")
    side = "phải / trái, hình vẽ bên trái" if o["copies"] == 2 else "một khối"
    pg.text(x0 + 3, y - 7, f"Số lượng **{o['copies']}** ({side}) · {o['material']} · màu: {o['finish']}", 7.5, w=w - 6, h=4)
    pg.text(x0 + 3, y - 11, f"Bao {vn(W3)} × {vn(D3)} × {vn(H3)} mm (ngang × sâu × cao) · thể tích {vn(o['volume'], 0)} mm³ · {o['held']}", 7.5, w=w - 6, h=7.4)
    top, left = y0 + h - 23, x0 + 5
    im = {d: ortho(n, d, s) for d in DIRS}
    gx, gy = left + D3 * s + 9, top - 4 - H3 * s
    ux, uy = (gx + W3 * s + 19, top - 4 - D3 * s) if row else (gx, gy - 13 - D3 * s)
    for d, (px, py, ww, hh, name) in dict(ngoai=(left, gy, D3, H3, "Nhìn từ phía ngoài" if o["copies"] == 2 else "Nhìn từ bên trái robot"), truoc=(gx, gy, W3, H3, "Nhìn từ trước"), tren=(ux, uy, W3, D3, "Nhìn từ trên")).items():
        i, iw, ih, pad, on = im[d]
        pg.image(i, px - pad, py + hh * s + pad - ih, px - pad + iw, py + hh * s + pad, on)
    pg.text(left, top + 0.6, "Từ ngoài" if o["copies"] == 2 else "Từ trái", 6.5, col=GREY)
    if D3 * s + 9 < 12:
        pg.texts.pop()                                               # hai hình quá hẹp: ghi chung ở dòng dưới
        pg.ax.texts[-1].remove()
        pg.text(left, top + 0.6, "Ngoài", 6.5, col=GREY)
    pg.text(gx, top + 0.6, "Từ trước", 6.5, col=GREY)
    pg.text(ux, uy + D3 * s + 4.6, "Từ trên", 6.5, col=GREY)
    dim(pg, (gx, gy), (gx + W3 * s, gy), vn(W3), (0, -5))
    dim(pg, (left, gy), (left + D3 * s, gy), vn(D3), (0, -5)) if D3 * s > wide(vn(D3), 7) + 8 else dim(pg, (ux + W3 * s, uy), (ux + W3 * s, uy + D3 * s), vn(D3), (5, 0))
    dim(pg, (gx + W3 * s, gy), (gx + W3 * s, gy + H3 * s), vn(H3), (5, 0))
    bx = (x0 + 131, y0 + 7, x0 + w - 3, top)
    pg.rect(*bx, fc=PANEL, ec="none")
    tag = 0
    if n in P.HOLD:
        tag = 7.5
        pg.rect(bx[0] + 1.5, bx[3] - tag, bx[2] - 1.5, bx[3] - 1.5, fc="#fbe6e4", ec=RED, lw=0.6)
        pg.text((bx[0] + bx[2]) / 2, bx[3] - 2.4, "**CHƯA IN** · chờ thử servo SG90", 8, col=RED, ha="center")
    fit(pg, sprite("best", n)[0], (bx[0] + 2, bx[1] + 2, bx[2] - 2, bx[3] - 2 - tag), PANEL)
    c = max(SEEN, key=lambda c: np.dot(flat.view(*c)[2], o["out"])) if o["group"] != "A" and o["out"] else (40, 18)
    pg.text((bx[0] + bx[2]) / 2, y0 + 5.4, "Nhìn " + (SEEN[c] if o["copies"] == 2 else SEEN[c].replace("phía ngoài", "bên trái robot").replace("phía trong", "bên phải robot")), 6.5, col=GREY, ha="center")


def sheet_parts(ns, k, of):
    def draw():
        pg = Page(f"tờ chi tiết {k}/{of}: {', '.join(dict.fromkeys(PT[n]['module'].lower() for n in ns))}")
        pg.text(10, 290, "Mảnh in: hình chiếu và kích thước bao", 12, True)
        pg.text(W - 10, 289, "Hình chiếu theo trục của khớp gần nhất, không theo hướng đứng trên robot. Sắc độ của giáp chỉ vùng sơn.", 7.5, col=GREY, ha="right")
        for i, n in enumerate(ns):
            cell(pg, n, 10 + 202 * (i % 2), 152 - 135 * (i // 2), 198, 131)
        return pg
    return draw


# ------------------------------------------------------------------ hình tách rời
CORE = {"Đùi": ["thigh_bone"], "Gối": ["knee_block"], "Ống chân": ["shin_bone"], "Cổ chân và bàn chân": ["ankle_cross", "foot_base"], "Hông": ["hip_yoke"], "Khung chậu": ["pelvis_frame"], **upper.CORE}
TAG = 7.5


def exploded(m, R, box, sc, inset, fx):
    """Xếp mọi mảnh của cụm m vào khung box ở tỉ lệ sc; trả về (chỗ đặt, nhãn) hoặc None nếu không đủ chỗ."""
    x0, y0, x1, y1 = box
    S = flat.Sheet(x1 - x0, y1 - y0)
    S.block(*inset)
    names = [n for n, o in PT.items() if o["module"] == m]
    first = {n: min(i for i, s in enumerate(ORDER) if n in s["parts"]) if any(n in s["parts"] for s in ORDER) else 999 for n in names}
    rank = lambda n: (n not in CORE[m], -int(PT[n]["layer"][0]), first[n])
    sil, home, V, went = {}, {}, {}, {}
    for n in names:
        z = np.load(CACHE / f"mesh/{n}.npz")
        a, lo = flat.mask(z["v"].astype(float) * sc, z["t"], R, 1.0, 1.4)
        sil[n], home[n], V[n] = a, lo, z["v"][::5].astype(float)
    c = np.mean([home[n] + np.array(sil[n].shape[::-1]) / 2 for n in CORE[m]], axis=0)
    mid = np.array([(x1 - x0) * fx, (y1 - y0) * 0.5])
    put, tags = {}, {}
    for n in sorted(names, key=rank):
        d = None if n in CORE[m] else (R @ np.array(PT[n]["out"]))[:2] if PT[n]["out"] else None
        at = home[n] - c + mid
        for q in put if d is not None else []:                       # mảnh lắp trước trên cùng đường đi: bắt đầu tìm chỗ từ sau nó
            if PT[q]["out"] and first[q] < first[n] and flat.same_way(V[q], V[n], PT[q]["out"], PT[n]["out"]) and went[q] @ d > (at - home[n] + c - mid) @ d:
                at = home[n] - c + mid + went[q]
        p = S.place(sil[n], at, d)
        if p is None:
            return None
        went[n] = p - home[n] + c - mid
        own = flat.nd.binary_erosion(sil[n], iterations=1)
        q = S.label(own, p, wide(code(n), TAG, True) + 2.4, TAG * MM + 2.0)
        if q is None:
            return None
        put[n], tags[n] = p - home[n], q
    return put, tags


def sheet_exploded(k, m):
    def draw():
        pg = Page(f"hình tách rời {k + 1}/{len(T.MODULE)}: {m.lower()}")
        pg.text(10, 290, f"Cụm {k + 1}: {m}", 16, True)
        R, box = flat.view(40, 18), (10, 17, 312, 280)
        pg.rect(*box, fc=PANEL, ec="none")
        inset = (2, box[3] - box[1] - 74, 66, box[3] - box[1] - 2)
        for sc in (4, 3.5, 3, 2.75, 2.5, 2.25, 2, 1.8, 1.6, 1.4, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7):
            r = next((r for fx in (0.5, 0.42, 0.58) if (r := exploded(m, R, box, sc, inset, fx))), None)      # tâm cụm: giữa, lệch trái, lệch phải
            if r:
                break
        else:
            raise SystemExit(f"DỪNG: không xếp được cụm {m}")
        put, tags = r
        dpi = 10.0                                                   # điểm ảnh trên mm giấy
        big = Image.new("RGBA", (round((box[2] - box[0]) * dpi), round((box[3] - box[1]) * dpi)))
        for n, p in put.items():
            im, q = sprite("part", n)
            f = sc * dpi / q["px"]
            im = im.convert("RGBa").resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS).convert("RGBA")
            a = np.array(q["lo"]) * sc + p
            big.alpha_composite(im, (round(a[0] * dpi), round(big.height - a[1] * dpi - im.height)))
        pg.image(over(big, PANEL), *box, np.asarray(big)[..., 3] > 20)
        for n, ((x, y), a, b) in tags.items():
            w, h = wide(code(n), TAG, True) + 2.4, TAG * MM + 2.0
            pg.line((box[0] + a[0], box[1] + a[1]), (box[0] + b[0], box[1] + b[1]), INK, 0.6)
            pg.rect(box[0] + x, box[1] + y, box[0] + x + w, box[1] + y + h, fc="white", ec=INK, lw=0.5, z=4)
            pg.text(box[0] + x + 1.2, box[1] + y + h - 0.65, code(n), TAG, True)
        ix = (box[0] + inset[0], box[1] + inset[1], box[0] + inset[2], box[1] + inset[3])
        pg.rect(*ix, fc="white", ec=LINE)
        fit(pg, sprite("module", f"m{list(dict.fromkeys(o['module'] for o in PT.values())).index(m)}")[0], (ix[0] + 2, ix[1] + 7, ix[2] - 2, ix[3] - 2), (255, 255, 255))
        pg.text((ix[0] + ix[2]) / 2, ix[1] + 5.6, "Cụm đã lắp", 7, col=GREY, ha="center")
        x, y = 318, 280
        for a, t in ((0, "Mã"), (22, "Tên"), (88, "SL")):
            pg.text(x + a, y, t, 7.5, True, col=GREY)
        y -= 5
        for n in sorted(put, key=lambda n: (["A", "G", "H", "S", "CK"].index(PT[n]["group"]), int(re.findall(r"\d+", code(n))[0]))):
            pg.line((x, y + 0.6), (W - 10, y + 0.6), "#d5dade", 0.35)
            pg.text(x, y, code(n), 7.5, True)
            hh = pg.text(x + 22, y, PT[n]["vn"], 7.5, w=64)
            pg.text(x + 91, y, str(PT[n]["copies"]), 7.5, ha="right")
            y -= hh + 1.2
        y -= 3
        for c, t in (((104, 128, 152), "khung (A)"), ((176, 62, 62), "servo (S)"), ((178, 180, 182), "trục, chốt, tay quay, ổ bi (CK)")):
            pg.rect(x, y - 3, x + 5, y, fc=c, ec="none")
            pg.text(x + 7, y + 0.2, t, 7.5, col=GREY)
            y -= 5
        note = "Khung đen, servo và trục tô màu quy ước cho dễ đọc; đồ thật màu đen và màu thép. Còn lại đúng màu sơn. " + ("Số lẻ là bên phải, số chẵn bên trái; hình vẽ bên trái. " if all(PT[n]["copies"] == 2 for n in put) else "Mã đôi: số lẻ bên phải, số chẵn bên trái; hình vẽ bên trái. " if any(PT[n]["copies"] == 2 for n in put) else "") + "Các mảnh dời chỗ song song với mặt giấy để không che nhau: đừng đo trên hình này."
        y -= pg.text(x, y - 1, note, 7.5, w=92, col=GREY)
        if y < 17:
            raise SystemExit(f"DỪNG: bảng mã của cụm {m} dài quá tờ")
        print(f"  cụm {m}: tỉ lệ {sc}", flush=True)
        return pg
    return draw


# ------------------------------------------------------------------ bảng mọi mảnh
COLS = [("Mã", 22), ("Tên", 58), ("SL", 8), ("Vật liệu, nguồn", 78), ("Màu, hoàn thiện", 50), ("Kích thước bao, mm", 38), ("Thể tích, mm³", 20), ("Giữ bằng gì", 126)]


def table_pages():
    X = np.cumsum([10] + [w for _, w in COLS])
    rows = []
    for m in T.MODULE:
        rows.append((m, 6.2))
        ns = [n for n in PT if PT[n]["module"] == m]
        for n in sorted(ns, key=lambda n: (["A", "G", "H", "S", "CK"].index(PT[n]["group"]), int(re.findall(r"\d+", code(n))[0]))):
            o = PT[n]
            c = [f"**{code(n)}**", o["vn"], str(o["copies"]), o["material"] + "; **chưa in, chờ servo**" * (n in P.HOLD), o["finish"], " × ".join(vn(v) for v in o["size"]), vn(o["volume"], 0), o["held"]]
            k = max(len(lines(t, w - 2, 7)) for t, (_, w) in zip(c, COLS))
            rows.append((c, k * 7 * MM * 1.34 + 1.5))
    pages, cur, left = [], [], 0
    for r in rows:
        need = r[1] + (8 if isinstance(r[0], str) else 0)
        if left < need:
            cur = []
            pages.append(cur)
            left = 255.0
        cur.append(r)
        left -= r[1]

    def make(i, q):
        def draw():
            pg = Page(f"bảng mảnh {i + 1}/{len(pages)}")
            pg.text(10, 290, f"Bảng mọi mảnh: {len(PT)} loại, {sum(o['copies'] for o in PT.values())} khối", 12, True)
            pg.text(W - 10, 289, "SL: số lượng cho cả robot. Kích thước: ngang × sâu × cao theo trục của khớp gần nhất, món mua là dài × rộng × dày (print-list.csv ghi theo hướng đứng trên robot, nên khác).", 7.5, col=GREY, ha="right")
            y = 281
            pg.rect(10, y - 6, W - 10, y, fc="#2b333b", ec="none")
            for x, (t, _) in zip(X, COLS):
                pg.text(x + 1, y - 1.2, t, 7.5, True, col="white")
            y -= 6
            for c, h in q:
                if isinstance(c, str):
                    pg.rect(10, y - h, W - 10, y, fc="#dfe5ea", ec="none")
                    pg.text(11, y - 1.1, c, 8.5, True)
                else:
                    for x, t, (_, w) in zip(X, c, COLS):
                        pg.text(x + 1, y - 0.7, t, 7, w=w - 2, h=h)
                    pg.line((10, y - h), (W - 10, y - h), "#d5dade", 0.35)
                y -= h
            return pg
        return draw
    return [make(i, q) for i, q in enumerate(pages)]


# ------------------------------------------------------------------ công đoạn lắp
POSE = {"elbow": "khuỷu bẻ ra sau 45°", "shoulder_roll": "tay nâng ra ngoài {:.0f}°", "neck_pitch": "đầu ngửa lên {:.0f}°", "knee": "gối gập 60°", "ankle_pitch": "mũi chân chúi xuống 18°", "hip_roll": "càng hông nghiêng ra ngoài {:.0f}°"}


def span(idx):
    o = []
    for i in idx:
        if o and i == o[-1][1] + 1:
            o[-1][1] = i
        else:
            o.append([i, i])
    return ", ".join(f"{a}" if a == b else f"{a}–{b}" for a, b in o)


def step_cell(pg, no, s, x0, y0, w, h):
    name, idx, pose, say = T.STEPS[s["k"]]
    pg.rect(x0, y0, x0 + w, y0 + h)
    pg.rect(x0, y0 + h - 9, x0 + w, y0 + h, fc="#2b333b", ec="none")
    pg.text(x0 + 3, y0 + h - 1.9, f"{no}. {name}", 11, True, col="white", w=w - 6, h=6)
    box = (x0 + 1, y0 + 1, x0 + 121, y0 + h - 10)
    pg.rect(*box, fc=PANEL, ec="none")
    im, q = sprite("step", f"s{s['k']:02d}")
    bw, bh = box[2] - box[0], box[3] - box[1]
    k = min((bw - 30) / q["w"], (bh - 16) / q["h"], 4.0)             # chừa lề cho nhãn
    R, g = flat.view(*s["az_el"]), 2.0
    gw, gh = int(bw * g), int(bh * g)
    org = np.array([bw / 2, bh / 2]) - (np.array(q["lo"]) + np.array([q["w"], q["h"]]) / 2) * k      # mm giấy của gốc mặt phẳng nhìn
    names, live = list(s["place"]), {n for m in s["moves"] for n in m["parts"]} | {n for n, v in s["place"].items() if v["new"]}
    raw = np.asarray(Image.open(CACHE / f"img/step/s{s['k']:02d}_id.png")).astype(int)
    N = np.where(raw[..., 3] > 0, raw[..., 0] * 256 + raw[..., 1], 0)      # số khối ở từng điểm ảnh; 0 là nền; 65000, 65001 là mảnh bên phải
    r, c = np.nonzero(N)
    v = N[r, c]
    o = np.argsort(-np.bincount(v, minlength=65002)[v], kind="stable")      # khối nhỏ ghi sau, để chốt mảnh không bị nuốt khi thu nhỏ
    I = np.full((gh, gw), -1)
    y_ = gh - 1 - ((org[1] + (q["lo"][1] + (N.shape[0] - r - 0.5) / q["px"]) * k) * g).astype(int)
    x_ = ((org[0] + (q["lo"][0] + (c + 0.5) / q["px"]) * k) * g).astype(int)
    I[np.clip(y_[o], 0, gh - 1), np.clip(x_[o], 0, gw - 1)] = np.where(v >= 65000, len(names), v - 1)[o]
    on = np.isin(N, [i for i, n in enumerate(names, 1) if n in live] + [65001])
    if (N[~on] > 0).any():                                           # viền cam quanh phần đang lắp; làm trên bàn thì mọi mảnh đều đang lắp, không cần viền
        ring = ~on & (flat.nd.distance_transform_edt(~on) <= 0.42 / k * q["px"])
        a = np.array(im.convert("RGBA"))
        a[ring] = (*ORANGE, 255)
        im = Image.fromarray(a)
    S = flat.Sheet(bw, bh, 1 / g)
    S.used = flat.nd.binary_dilation(I >= 0, iterations=2)
    x, y, kk = fit(pg, im, (box[0] + org[0] + q["lo"][0] * k, box[1] + org[1] + q["lo"][1] * k, box[0] + org[0] + (q["lo"][0] + q["w"]) * k, box[1] + org[1] + (q["lo"][1] + q["h"]) * k), PANEL)
    ids = {n: i for i, n in enumerate(names)}
    arrows = 0
    for mv in s["moves"]:                                            # mũi tên chiều lắp, nằm trong khe giữa nhóm và chỗ của nó
        own = np.isin(I, [ids[n] for n in mv["parts"] if n in ids])
        d = -(R @ np.array(mv["d"]))[:2]
        if not own.any() or np.hypot(*d) < 0.45:                       # đi gần như thẳng về phía mắt: mũi tên trên giấy sẽ chỉ sai
            continue
        d /= np.hypot(*d)
        r, c = np.nonzero(own)
        p = np.array([c.mean(), r.mean()])
        t = np.arange(0, 2 * max(gw, gh))
        X = np.round(p + t[:, None] * d * [1, -1]).astype(int)
        ok = (X[:, 0] >= 0) & (X[:, 0] < gw) & (X[:, 1] >= 0) & (X[:, 1] < gh)
        v = I[X[ok][:, 1], X[ok][:, 0]]
        mine = own[X[ok][:, 1], X[ok][:, 0]]
        if not mine.any():
            continue
        a = np.flatnonzero(mine)[-1]
        nxt = np.flatnonzero((v[a + 1:] >= 0))
        gap = (nxt[0] if len(nxt) else 16) / g
        if gap < 3.5:
            continue
        gap = min(gap, 11.0)                                         # chỗ của nó ở xa: mũi tên đi sát mảnh, không lơ lửng giữa hình
        L = min(gap - 1.2, 9.0)
        st = (p + (a + (gap - L) / 2 * g) * d * [1, -1]) / g
        A = np.array([box[0] + st[0], box[1] + bh - st[1]])
        pg.ax.annotate("", xy=A + d * L, xytext=A, arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", lw=1.5, color=RED, shrinkA=0, shrinkB=0), zorder=3)
        for u in np.linspace(0, L, 30):
            e = np.round((st + d * [1, -1] * u) * g).astype(int)
            S.used[max(e[1] - 2, 0):e[1] + 3, max(e[0] - 2, 0):e[0] + 3] = True
        arrows += 1
    new = [n for n in names if s["place"][n]["new"]]
    old = [n for n in dict.fromkeys(re.findall(r"\{(\w+)\}", " ".join(say))) if n in ids and n not in new]      # đã có từ trước nhưng lời có nhắc: nhãn viền xám
    hidden = []
    for n in sorted(new, key=lambda n: (I == ids[n]).sum()) + old:
        own = I == ids[n]
        if own.sum() < 3 or n in old and own.sum() < 12:
            hidden += [n] if n in new else []
            continue
        own_core = flat.nd.binary_erosion(own)
        own = own_core if own_core.sum() > 4 else own
        lw, lh = wide(code(n), 7, True) + 1.8, 7 * MM + 1.5
        t = S.label(own, (0, 0), lw, lh, gap=2.0, far=45, halo=1.1) or crossing(S, own, lw, lh)
        (lx, ly), a, b = t
        c = GREY if n in old else INK
        pg.line((box[0] + a[0], box[1] + a[1]), (box[0] + b[0], box[1] + b[1]), c, 0.6)
        pg.rect(box[0] + lx, box[1] + ly, box[0] + lx + lw, box[1] + ly + lh, fc="white", ec=c, lw=0.5, z=4)
        pg.text(box[0] + lx + 0.9, box[1] + ly + lh - 0.45, code(n), 7, n in new, col=c)
    x, y, ww = x0 + 124, y0 + h - 11.5, w - 127
    told = [n for i in idx for n in ORDER[i - 1]["parts"]]
    told = [n for n in told if s["place"][n]["new"]] or [n for n in told if PT[n]["copies"] == 1] or told      # cụm cũ dời đi thì không đếm lại từng mảnh
    one = [code(n) for n in told if PT[n]["copies"] == 1]
    who = "làm trên bàn, " * ("bàn)" in name) + ("cho hai chân" if all(ORDER[i - 1]["group"][0] in "TSKAEGNFCJ" for i in idx) else "cho hai tay" if all(n.startswith("a_") for i in idx for n in ORDER[i - 1]["parts"]) else "một lần" if all(PT[n]["copies"] == 1 for n in told) else "cho hai bên" + (f"; {', '.join(one)} chỉ một lần" if one else ""))
    n0 = N_ORDER                                               # số lớn hơn n0 là số đếm riêng của bộ bản vẽ, không có trong build-order.json
    y -= pg.text(x, y, (f"Bước gốc {span(idx)}" if max(idx) <= n0 else f"Ngoài {n0} bước gốc") + f" · {who}", 7, col=GREY, w=ww) + 1.2
    if pose:
        t = "Tư thế: " + "; ".join(POSE[a].format(v) for a, v in pose.items())
        hh = len(lines(t, ww - 3, 8, True)) * 8 * MM * 1.34 + 1.6
        pg.rect(x, y - hh, x + ww, y, fc="#fbe6e4", ec=RED, lw=0.6)
        pg.text(x + 1.5, y - 0.7, t, 8, True, w=ww - 3, col=RED)
        y -= hh + 2
    y = spoken(pg, say, x, y, ww, y0)
    touch = [f"{code(ORDER[i - 1]['parts'][0])}" for i in idx if ORDER[i - 1].get("ok", True) is not True]
    if touch:
        y -= pg.text(x, y, f"Chạm nhẹ khi lắp {', '.join(touch)}: kẹt thì giũa hoặc uốn nhẹ, đừng ép mạnh.", 7.5, w=ww, h=y - y0 - 2, col=RED) + 1
    if hidden:
        pg.text(x, y, f"Bị che trên hình: {', '.join(code(n) for n in hidden)}.", 7, w=ww, h=y - y0 - 1, col=GREY)
    return hidden


def spoken(pg, say, x, y, w, y0):
    """Các dòng a, b, c của lời lắp hoặc tháo; {tên_khối} thành mã và tên. Trả về chỗ kế tiếp."""
    told = set()                                                     # tên chỉ viết đủ ở lần nhắc đầu, sau đó chỉ ghi mã
    for i, t in enumerate(say):
        named = re.findall(r"\{(\w+)\}", t)
        t = re.sub(r"\{(\w+)\}", lambda m: f"**{code(m[1])}** {PT[m[1]]['vn'][0].lower() + PT[m[1]]['vn'][1:]}" if m[1] not in told else f"**{code(m[1])}**", t)
        t = re.sub(r"(\d) mm", "\\1\u00a0mm", t)                      # số và đơn vị không tách dòng
        told |= set(named)
        pg.text(x, y, f"{'abcdef'[i]}", 8, True, col=RED)
        y -= pg.text(x + 4, y, t, 8, w=w - 4, h=y - y0 - 3) + 1.6
    return y


def open_pages():
    no = {s["name"]: i for i, s in enumerate(SCENES, 1)}
    items = [(name, [re.sub(r"<(.+?)>", lambda m: str(no[m[1]]), t) for t in say]) for name, say in T.OPEN]
    tall = [spoken(Page("đo"), say, 13, 1000, 192, 0) for _, say in items]
    plt.close("all")
    cols, y = [[]], 281.0
    for it, h in zip(items, tall):
        need = 13 + 1000 - h
        if y - need < 17:
            cols.append([])
            y = 281.0
        cols[-1].append(it)
        y -= need
    pages = [cols[i:i + 2] for i in range(0, len(cols), 2)]

    def make(k, q):
        def draw():
            pg = Page(f"tháo ra {k + 1}/{len(pages)}")
            pg.text(10, 290, "Tháo ra", 12, True)
            pg.text(32, 289, "Đi ngược thứ tự lắp. Tờ này ghi những chỗ phải nhớ: mảnh nào ra trước, nhả ngàm ở đâu. Lời viết cho bên trái, bên phải là ảnh gương. Tính trên máy, chưa thử trên vật thật.", 7.5, col=GREY)
            i = sum(len(c) for p in pages[:k] for c in p)
            for x, c in zip((10, 212), q):
                y = 281
                for name, say in c:
                    pg.rect(x, y - 8, x + 198, y, fc="#2b333b", ec="none")
                    pg.text(x + 3, y - 1.4, f"{chr(65 + i)}. {name}", 10.5, True, col="white")
                    y = spoken(pg, say, x + 3, y - 10, 192, 17) - 3
                    i += 1
            return pg
        return draw
    return [make(k, q) for k, q in enumerate(pages)]


# ------------------------------------------------------------------ bản đồ cụm và lưu ý khi in
def sections(first):
    """Các chương của phần lắp ráp: (tên, công đoạn đầu, cuối, tờ đầu, tờ cuối)."""
    o, k, no = [], {s["k"]: i for i, s in enumerate(SCENES, 1)}, 0
    for i, s in enumerate(T.STEPS):
        if s[1] is None:
            o.append([s[0], None, None])
        else:
            o = o or [["LẮP", None, None]]
            o[-1][1] = o[-1][1] or k[i]
            o[-1][2] = k[i]
    return [(a, b, c, first + (b - 1) // 4, first + (c - 1) // 4) for a, b, c in o]


def sheet_map(first):
    def draw():
        pg = Page("bản đồ lắp ráp")
        pg.text(10, 290, "Bản đồ lắp ráp", 16, True)
        pg.text(62, 288.2, "Robot tách thành chín cụm, đúng màu sơn, kéo xa nhau cho dễ nhìn. Thứ tự lắp nằm ở bảng bên phải.", 7.5, col=GREY)
        box = (10, 17, 262, 283)
        pg.rect(*box, fc=PANEL, ec="none")
        im, q = sprite("map", "units")
        x, y, kk = fit(pg, im, (60, 19, 212, 281), PANEL, 300)
        s = kk * q["px"]                                             # mm giấy trên mm thật
        U = json.loads((CACHE / "map.json").read_text(encoding="utf-8"))["units"]
        for i, (u, (lo, hi)) in enumerate(zip(U, q["units"]), 1):
            a = [x + (np.mean([lo[0], hi[0]]) - q["lo"][0]) * s, y + (np.mean([lo[1], hi[1]]) - q["lo"][1]) * s]
            mid = max(abs(m) for m in u["move"][:1]) == 0            # cụm giữa: nhãn bên trái; cụm bên: nhãn bên phải
            bx = 13 if mid else 216
            w = 44
            t = sum(PT[n]["copies"] for n in u["parts"])
            pg.rect(bx, a[1] - 5.6, bx + w, a[1] + 5.6, fc="white", ec=INK, lw=0.6, z=4)
            pg.text(bx + 10, a[1] + 4.8, u["name"], 8.5, True, w=w - 11)
            pg.text(bx + 10, a[1] - 0.4, f"{t} khối" + ("" if mid else ", hai bên"), 7.5, col=GREY)
            for cx in (bx + 5, a[0]):                                 # số tròn trên cụm và ở nhãn; vẽ thẳng lên hình nên không qua kiểm chữ đè hình
                pg.ax.add_patch(plt.Circle((cx, a[1]), 3.1, fc=RED, ec="white", lw=0.9, zorder=6))
                pg.ax.text(cx, a[1] - 0.15, str(i), fontsize=9, weight="bold", color="white", ha="center", va="center", zorder=7)
        x, y = 270, 283
        pg.text(x, y, "Lắp theo thứ tự này", 10, True)
        y -= 8
        for a, t, h in ((0, "Chương", "left"), (92, "Công đoạn", "center"), (140, "Tờ", "right")):
            pg.text(x + a, y, t, 7.5, True, col=GREY, ha=h)
        y -= 5
        for i, (name, a, b, p, q_) in enumerate(sections(first), 1):
            pg.line((x, y + 0.7), (W - 10, y + 0.7), "#d5dade", 0.35)
            nm = name.split(" (")
            nm = nm[0].capitalize() + (f" ({nm[1]}" if len(nm) > 1 else "")
            hh = pg.text(x, y, f"**{i}.** {nm}", 8.5, w=78)
            pg.text(x + 92, y, f"{a}" if a == b else f"{a}–{b}", 8.5, ha="center")
            pg.text(x + 140, y, f"{p}" if p == q_ else f"{p}–{q_}", 8.5, ha="right")
            y -= hh + 1.6
        y -= 4
        y -= pg.text(x, y, "Màu trong các hình lắp", 10, True) + 1.5
        for c, t in (((240, 106, 10), "viền cam: mảnh hoặc cụm đang lắp, vẽ đủ màu; mảnh có từ trước nhạt đi"), ((104, 128, 152), "khung: đồ thật màu đen, vẽ xanh xám cho dễ thấy"), ((176, 62, 62), "servo: đồ thật màu đen, vẽ đỏ cho dễ thấy"), ((178, 180, 182), "trục, chốt, tay quay, ổ bi: màu thép")):
            pg.rect(x, y - 3, x + 5, y, fc=c, ec="none")
            y -= pg.text(x + 7, y + 0.2, t, 8, w=132) + 1
        pg.text(x, y - 0.5, "Vỏ giáp: trắng bóng, vàng ánh kim, carbon, đen, kim loại tối, đúng như mẫu.", 8, w=139)
        return pg
    return draw


def sheet_print():
    pg = Page("in ấn: đọc trước khi cắt lớp")
    pg.text(10, 290, "In ấn: đọc trước khi cắt lớp", 12, True)
    pg.text(76, 289, "Chưa in gì. Máy Elegoo Saturn 4 Ultra 16K, resin Jamghe ABS Art Engineer. Bàn vừa vùng in 211 × 118 × 220 mm. Số liệu: plates.json, print-list.csv, test-pieces.csv, supports.csv.", 7.5, col=GREY)
    info = json.loads((P.OUT / "print/plates.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader(open(P.OUT / "print/test-pieces/test-pieces.csv", encoding="utf-8-sig", newline="")))
    lst = list(csv.DictReader(open(P.OUT / "print/print-list.csv", encoding="utf-8-sig", newline="")))

    def head(x, y, t):
        pg.rect(x, y - 7, x + 198, y, fc="#2b333b", ec="none")
        pg.text(x + 3, y - 1.1, t, 9.5, True, col="white")
        return y - 9

    def dot(x, y, t, w=192):
        pg.text(x, y, "•", 8, col=RED)
        return y - pg.text(x + 4, y, t, 8, w=w) - 0.9
    x, y = 10, 283
    y = head(x, y, "1. In theo thứ tự")
    n = lambda k: [i for i in info["ban"] if i["ban"].startswith(k)]
    many = lambda L: f"{len(L)} bàn, {sum(len(i['manh']) for i in L)} mảnh"
    for a, b, c in (("in-thu-1", f"1 bàn, {len(info['in_truoc'][0]['manh'])} mảnh nhỏ", "in đầu tiên, khi máy đã chỉnh phơi sáng"), ("in-thu-2", f"1 bàn, {len(info['in_truoc'][1]['manh'])} mảnh nhỏ", "khi bàn 1 đạt"), ("ban-den-…", many(n("ban-den")), "khi hai bàn thử đạt"),
                    ("ban-trang-…", many(n("ban-trang")), "khi khung lắp thử đạt"), ("ban-cho-servo-…", many(n("ban-cho")), "**chưa in**: khi đã thử, đo SG90 và sửa mẫu")):
        pg.text(x + 1, y, a, 8, True)
        pg.text(x + 34, y, b, 8)
        pg.text(x + 80, y, c, 8)
        y -= 4.6
    y = head(x, y - 2, "2. Bàn in thử 1 trả lời câu gì")
    joints = {}
    for r in rows:
        if r["ban"] == "in-thu-1":
            joints.setdefault(r["mau_noi"], []).append(r)
    for j, L in joints.items():
        pg.text(x + 1, y, ", ".join(r["ma"] for r in L), 8, True, w=20)
        t = L[0]["cau_hoi"] + "." * (L[0]["cau_hoi"][-1] not in ".?") + (f" **Cần thêm:** {L[0]['can_them']}." if L[0]["can_them"] else "")
        y -= max(pg.text(x + 24, y, t, 8, w=173), 4) + 1.1
    y = dot(x + 1, y - 1, "In bằng đúng loại resin sẽ in robot. Mảnh thử nằm đúng hướng của khối thật, nên đừng xoay lại. Mẫu nào không đạt thì ghi lại, sửa mẫu trước, chưa in bàn chính.")
    if y < 17:
        raise SystemExit(f"DỪNG: cột 1 tờ in ấn dài quá ({y:.0f})")
    Y1 = y
    x, y = 212, 283
    y = head(x, y, "3. Cắt lớp")
    lean = [r for r in lst if r["chot_nghieng_do"]]
    sup = [r for r in csv.DictReader(open(P.OUT / "print/plates-supported/supports.csv", encoding="utf-8-sig", newline="")) if not r["ma"].startswith("T")]
    touch = {}
    for r in sup:
        touch[r["khoi"]] = max(touch.get(r["khoi"], 0), int(r["chan_tren_mat_ghep"]))
    most = sorted((m for m in touch if touch[m] > 5), key=lambda m: -touch[m])
    for t in ("Dùng tệp có đuôi **-co-gia-do** trong plates-supported: giá đỡ và đế đã dựng sẵn. Trong phần mềm cắt lớp chọn đúng máy **Saturn 4 Ultra 16K**, **tắt giá đỡ tự động**, để đáy chạm bàn, lớp 0,05 mm.",
              "Phơi sáng chưa có số chính hãng cho cặp máy và resin này. Số để bắt đầu thử: đen 2,6 giây, trắng 2,1 giây, 5 lớp đáy 50 giây. Chọn số đúng bằng bàn **in-thu-0-phoi-sang**, cách làm trong sách hướng dẫn in 3D.",
              f"Đừng xoay lại mảnh: {len(lean)} mảnh có chốt hoặc lưỡi bấm đã nằm nghiêng ít nhất {min(int(r['chot_nghieng_do']) for r in lean)}°. **Dựng đứng thì chốt gãy** giữa hai lớp in. Lỗ có răng phải đứng thẳng: {', '.join(code(m) for m in __import__('orient').UPRIGHT)}.",
              f"{sum(v > 0 for v in touch.values())} loại mảnh có chân đỡ buộc phải chạm mặt ghép: **cắt sát và chà phẳng trước khi lắp**. Nhiều nhất: {', '.join(code(m) for m in most)}. Số chân của từng mảnh ở supports.csv."):
        y = dot(x + 1, y, t)
    y = head(x, y - 2, "4. Rửa và sửa lưới")
    y = dot(x + 1, y, "Tệp **-co-gia-do** đã sạch lưới. Việc sửa lưới dưới đây chỉ cho tệp chưa có giá đỡ.")
    by = {}
    for m, t in P.CARE.items():
        by.setdefault(t, []).append(m)
    for t, L in by.items():
        y = dot(x + 1, y, f"**{', '.join(code(m) for m in L)}** {', '.join(PT[m]['vn'][0].lower() + PT[m]['vn'][1:] for m in L)}: {t}.")
    y = head(x, y - 2, "5. Chưa in: chờ thử và đo servo SG90")
    by = {}
    for m, t in P.HOLD.items():
        by.setdefault(t.split("; ")[0].split(": ")[1], []).append(m)
    for t, L in by.items():
        y = dot(x + 1, y, f"{t[0].upper() + t[1:]}: {', '.join(code(m) for m in L)}.")
    near = [m for m in P.PRINT if any(r["khoi"] == m and "nằm sát" in r["ghi_chu"] for r in lst)]
    if near:
        y = dot(x + 1, y, f"Nằm sát servo dưới 0,35 mm, in sau khi đo thì chắc hơn: {', '.join(code(m) for m in near)}.")
    y = dot(x + 1, y, "Gối, hông, vai, bụng có thể phải thêm bánh răng in, khi đó còn mảnh khác đổi hình. In bàn chính sau khi khung mới xong thì chắc nhất.")
    y = dot(x + 1, y, "Phải đo trên servo: thân (dài × rộng × cao), tai (dày, cách đáy bao nhiêu), trục (đường kính, số răng, dài), tay quay (đường kính, dày, lỗ giữa, bốn lỗ nhỏ cách tâm bao nhiêu), chỗ dây ra.")
    y = head(x, y - 2, "6. Sau khi in")
    ream = {r["ma"]: r["ghi_chu"] for r in lst if "DOA LỖ" in r["ghi_chu"]}
    y = dot(x + 1, y, f"Doa lỗ trước khi ép chốt ở {', '.join(ream)}: đường kính dao ghi trong print-list.csv, là số ước, thử trước.")
    y = dot(x + 1, y, "Che chốt, lỗ và ngàm trước khi sơn: lớp sơn ước 0,1 đến 0,16 mm, bằng cả khe của mối bấm.")
    y = dot(x + 1, y, "Đo chốt thép thật trước khi in bàn chính; lỗ lấy theo kết quả của thước lỗ trên bàn in thử 1.")
    if y < 17:
        raise SystemExit(f"DỪNG: cột 2 tờ in ấn dài quá ({y:.0f})")
    for x, k in ((10, 1), (212, 2)):                                  # sơ đồ hai bàn in thử, để nhận mặt từng mảnh
        im = Image.open(P.OUT / f"print/test-pieces/in-thu-{k}.png").convert("RGBA")
        im = im.crop((0, 30, im.width, im.height))
        h = 198 * im.height / im.width * 0.82
        if min(y, Y1) - h - 8 < 16:
            raise SystemExit("DỪNG: không đủ chỗ cho sơ đồ bàn in thử")
        pg.text(x, 17 + h + 6, f"Bàn in-thu-{k}: vị trí từng mảnh, nhìn từ trên", 8, True)
        fit(pg, im, (x, 17, x + 198, 17 + h), (255, 255, 255))
    return pg


def crossing(S, own, w, h):
    """Không có đường dẫn sạch: đặt nhãn ở chỗ trống gần nhất, đường dẫn đi qua mảnh khác."""
    keep, S.used = S.used, S.used & False
    S.used = flat.nd.binary_dilation(keep, iterations=1)
    dist, near = flat.nd.distance_transform_edt(~own, return_indices=True)
    kh, kw = int(np.ceil(h / S.g)) + 1, int(np.ceil(w / S.g)) + 1
    C = np.pad(S.used.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    n = C[kh:, kw:] - C[:-kh, kw:] - C[kh:, :-kw] + C[:-kh, :-kw]
    r, c = np.nonzero(n == 0)
    j = np.argmin(dist[r + kh // 2, c + kw // 2])
    r, c = r[j], c[j]
    t = near[:, r + kh // 2, c + kw // 2]
    e = np.array([np.clip(t[0], r, r + kh - 1), np.clip(t[1], c, c + kw - 1)])
    keep[r:r + kh, c:c + kw] = True
    S.used = keep
    xy = lambda v: ((v[1] + 0.5) * S.g, (S.H - v[0] - 0.5) * S.g)
    CROSS.append(1)
    return ((c + 0.5) * S.g, (S.H - r - kh + 0.5) * S.g), xy(t), xy(e)


CROSS = []


def sheet_steps(q, k, of):
    def draw():
        pg = Page(f"lắp ráp {k}/{of}")
        pg.text(10, 290, "Lắp ráp", 12, True)
        pg.text(32, 289, "đủ màu, viền cam: đang lắp · nhạt: đã có từ trước · mũi tên đỏ: chiều đưa vào · nhãn chữ xám: mảnh cũ được nhắc trong lời. Khung đen vẽ xanh xám, servo vẽ đỏ, trục và chốt màu thép. Lời viết cho bên trái, bên phải là ảnh gương.", 7.5, col=GREY)
        for i, (no, s) in enumerate(q):
            h = step_cell(pg, no, s, 10 + 202 * (i % 2), 152 - 135 * (i // 2), 198, 131)
            if h:
                print("  bị che:", no, h, flush=True)
        return pg
    return draw


# ------------------------------------------------------------------ bìa
def cover(book, index):
    def draw():
        pg = Page("bìa")
        pg.rect(10, 17, 262, 287, fc=PANEL, ec="none")
        fit(pg, sprite("cover", "front")[0], (12, 21, 148, 283), PANEL)
        fit(pg, sprite("cover", "back")[0], (152, 50, 260, 254), PANEL)
        pg.text(206, 46, "Nhìn từ sau", 8, col=GREY, ha="center")
        x, y, w = 272, 284, 138
        pg.text(x, y, "VPII Tusker", 30, True)
        pg.logo(x + w, y + 2, 24)
        pg.text(x, y - 15, "Sơ đồ lắp ghép có màu" if book == "assembly" else "Bản vẽ từng mảnh", 15, True, w=w)
        pg.text(x, y - 23, "Cả robot" if P.WHOLE else "Thân dưới: hai chân, hông và khung chậu", 13, col=GREY)
        y -= 34
        n_in = sum(PT[n]["copies"] for n in P.PRINT)
        n_buy = sum(PT[n]["copies"] for n in P.BUY)
        servo = sum(PT[n]["copies"] for n in PT if PT[n]["group"] == "S")
        V = [np.load(CACHE / f"mesh/{n}.npz")["v"] for n in PT if n != "stand_tube"]
        lo, hi = np.min([v.min(0) for v in V], 0), np.max([v.max(0) for v in V], 0)
        joints = "hông gập và nghiêng, gối hai trục, cổ chân gập và nghiêng (mỗi bên), eo xoay" + ("; bụng gập; vai gập và nghiêng, khuỷu, cổ tay (mỗi bên), cổ xoay và gật. Bắp tay xoay bằng tay, không có servo" if P.WHOLE else "")
        for a, b in (("Ngày bản vẽ", DATE), ("Trạng thái", f"**{STATUS}**"), ("Số mảnh", f"{len(PT)} loại, {n_in + n_buy} khối: {n_in} mảnh in ({len(P.PRINT)} loại), {n_buy} món mua ({len(P.BUY)} loại)"),
                     ("Kích thước", f"rộng {vn(2 * max(-lo[0], hi[0]), 0)} × sâu {vn(hi[1] - lo[1], 0)} × cao {vn(hi[2] - lo[2], 0)} mm, đứng thẳng, không tính giá đỡ"), ("Mối nối", "chốt, lỗ, ngàm, lưỡi bấm; không vít, không keo"),
                     ("Khớp", joints), ("Servo", " + ".join(f"{sum(PT[n]['copies'] for n in PT if PT[n]['group'] == 'S' and k in PT[n]['material'])} {k}" for k in ("STS3032", "SCS0009")) + f" = {servo} chiếc" + ", sẽ đổi sang SG90" * P.WHOLE), ("Nguồn", f"vpii-modular/{P.SET}: manifest.json, build-order.json, kinematics.json")):
            pg.text(x, y, a, 8.5, col=GREY)
            y -= pg.text(x + 28, y, b, 8.5, w=w - 28) + 1.6
        y -= 3
        pg.line((x, y), (x + w, y), LINE, 0.6)
        y -= 3
        y -= pg.text(x, y, "Trong cuốn này", 10, True) + 1
        for t, a, b in index:
            pg.text(x, y, t, 8.5)
            y -= pg.text(x + w, y, f"tờ {a}" if a == b else f"tờ {a}–{b}", 8.5, ha="right") + 0.8
        y -= pg.text(x, y - 1, "Cuốn kia: " + ("bản vẽ từng mảnh (bảng mọi mảnh, hình chiếu, kích thước)" if book == "assembly" else "sơ đồ lắp ghép có màu (bản đồ cụm, lưu ý khi in, các công đoạn lắp, tháo ra)") + ".", 8.5, w=w, col=GREY) + 1
        y -= 3
        pg.line((x, y), (x + w, y), LINE, 0.6)
        y -= 3
        y -= pg.text(x, y, "Đọc trước", 10, True) + 1
        for t in ("Chưa in gì và chưa lắp thử: độ vừa, lực bấm, độ bền là số tính trên máy. In thử bàn nhỏ trong print/test-pieces trước.",
                  *([f"**{len(P.HOLD)} loại mảnh chưa chốt bản in** vì cả 22 khớp sẽ thử servo SG90: khoang servo, then giữ, răng trục và mảnh sát servo phải đổi hình."] if P.HOLD else []),
                  "Mã: A khung, G giáp trắng và vàng, H giáp đen và chi tiết sơn, S servo, CK món cơ khí mua. Số lẻ bên phải, số chẵn bên trái; khối đơn chỉ có một mã.",
                  "Hình vẽ là bên trái. Bên phải là ảnh gương; tệp in của hai bên nằm riêng trong print/stl.",
                  "Còn hỏi: hãng và mã resin dai (?); SG90 có đủ sức không (?). Hình vẽ và các bước lắp servo đang theo STS3032 và SCS0009, sẽ vẽ lại sau khi sửa mẫu.",
                  "Chưa vẽ: dây điện, đầu cắm, mạch điều khiển, giá đỡ (mẫu đã duyệt, chưa có bản vẽ in)."):
            pg.text(x, y, "•", 8.5, col=RED)
            y -= pg.text(x + 4, y, t, 8.5, w=w - 4, h=y - 18) + 1.4
        return pg
    return draw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", choices=list(BOOK), help="chỉ vẽ một cuốn; mặc định cả hai")
    ap.add_argument("--only", default="", help="chỉ vẽ vài tờ, ra env/cache để xem nhanh")
    a = ap.parse_args()
    order = {n: (T.MODULE.index(PT[n]["module"]), ["A", "G", "H"].index(PT[n]["group"]), int(re.findall(r"\d+", code(n))[0])) for n in P.PRINT}
    ns = sorted(P.PRINT, key=order.get)
    parts = [ns[i:i + 4] for i in range(0, len(ns), 4)]
    steps = list(enumerate(SCENES, 1))
    groups = [steps[i:i + 4] for i in range(0, len(steps), 4)]
    front = [("Bản đồ lắp ráp: chín cụm, thứ tự các chương", [sheet_map(4 + len(T.MODULE))]), ("In ấn: đọc trước khi cắt lớp", [sheet_print])] if P.WHOLE else []
    books = dict(assembly=[*front, (f"Hình tách rời {len(T.MODULE)} cụm, có mã", [sheet_exploded(k, m) for k, m in enumerate(T.MODULE)]),
                           (f"Lắp ráp: {len(steps)} công đoạn, gộp từ {N_ORDER} bước và nút che", [sheet_steps(q, i + 1, len(groups)) for i, q in enumerate(groups)]), ("Tháo ra: thứ tự và chỗ nhả ngàm", open_pages())],
                 parts=[("Bảng mọi mảnh", table_pages()), ("Tờ chi tiết từng loại mảnh in", [sheet_parts(q, i + 1, len(parts)) for i, q in enumerate(parts)])])
    for book in [a.book] if a.book else BOOK:
        blocks, (title, pdf_file) = books[book], BOOK[book]
        index, at = [], 2
        for t, q in blocks:
            index.append((t, at, at + len(q) - 1))
            at += len(q)
        pages = [cover(book, index)] + [d for _, q in blocks for d in q]
        only = [int(x) for x in a.only.split(",")] if a.only else range(1, len(pages) + 1)
        out = CACHE / f"xem-{book}.pdf" if a.only else pdf_file
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE / f"part-{book}.pdf"
        CROSS.clear()
        if book == "parts" and not a.only:
            sys.path.insert(0, str(Path(__file__).parent))           # tiến trình con chép đường tìm này; tools/legs cũng có parts.py
            with ProcessPoolExecutor(2) as pool:                     # hình chiếu là phần lâu nhất: vẽ trước bằng hai tiến trình
                list(pool.map(ahead, ns, chunksize=4))
        with PdfPages(tmp, metadata=dict(Title=f"VPII Tusker, {WHAT}: {title}", Author="Vipla", Subject=f"Bản {DATE}, {STATUS}")) as pdf:
            for i in only:
                pages[i - 1]().finish(pdf, i, len(pages))
                print("tờ", i, flush=True)
        out.write_bytes(tmp.read_bytes())
        tmp.unlink()
        print(out, len(list(only)), "tờ,", round(out.stat().st_size / 2 ** 20, 1), "MB; đường dẫn phải đi qua mảnh khác:", len(CROSS))


if __name__ == "__main__":
    main()

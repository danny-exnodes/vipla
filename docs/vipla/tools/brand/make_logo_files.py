"""Đồ ảnh gốc của Danny thành logo véc-tơ sạch (cạnh thẳng là đoạn thẳng, chỗ bo là đường cong Bézier) và xuất mọi tệp logo chính thức.

    "$VIPLA_PY" docs/vipla/tools/brand/make_logo_files.py      → docs/vipla/brand/logo/v2/files/

logo = chữ V và chữ VIPLA; mark = chỉ chữ V, khung vuông. PNG nền trong suốt. Các bản màu ở dòng COLOR: dark, white, gold là một màu;
color-light (nền sáng) và color-dark (nền tối) là hai màu, mảnh bên phải (mảnh có đầu chốt tròn) màu vàng.
Script dừng nếu bản véc-tơ lệch ảnh gốc quá mức ở dòng TOL."""
import pathlib

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from shapely import LinearRing, distance, points
from skimage.measure import find_contours

D = pathlib.Path(__file__).resolve().parents[2] / "brand/logo/v2"
OUT = D / "files"
BLACK, WHITE, GOLD, BRIGHT = "#131418", "#FFFFFF", "#B5832A", "#D9A63F"       # vàng sáng chỉ dùng trên nền tối
COLOR = {"dark": (BLACK, BLACK), "white": (WHITE, WHITE), "gold": (GOLD, GOLD), "color-light": (BLACK, GOLD), "color-dark": (WHITE, BRIGHT)}   # (màu chính, màu mảnh phải)
RIGHT = 1                                                                  # thứ tự của mảnh phải trong C
TOL = 0.6                                                                  # điểm ảnh, trên ảnh gốc rộng 1320
SNAP = 0.5                                                                 # độ: cạnh gần ngang hoặc gần dọc thì cho thẳng hẳn

A = np.asarray(Image.open(D / "vipla-logo_v2_source.jpg").convert("L"), float)
C = [c[:-1, ::-1] + 0.5 for c in find_contours(gaussian_filter(A, 0.5), 137) if len(c) > 150]
C.sort(key=lambda c: (c[:, 1].min() > 1050, c[:, 0].min()))
assert len(C) == 8, len(C)                                                 # left, right, V, I, P, lỗ chữ P, L, A


def unit(v):
    return v / np.hypot(*v)


def bez(b, t):
    t = np.asarray(t)[:, None]
    return (1 - t) ** 3 * b[0] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t ** 2 * b[2] + t ** 3 * b[3]


def curve(p, a, b, tol=0.25):
    """Bézier bậc ba qua các điểm p, hướng đi a ở đầu và b ở cuối; chia đôi khi lệch quá tol."""
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    span, t = t[-1], t / t[-1]
    for _ in range(12):
        w1, w2 = 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2
        q = p - ((1 - t) ** 3 + w1)[:, None] * p[0] - (w2 + t ** 3)[:, None] * p[-1]
        M = np.stack([np.outer(w1, a).ravel(), np.outer(w2, -b).ravel()], 1)
        k = np.clip(np.linalg.lstsq(M, q.ravel(), rcond=None)[0], span * 0.08, span)
        c = np.array([p[0], p[0] + k[0] * a, p[-1] - k[1] * b, p[-1]])
        f = bez(c, np.linspace(0, 1, 400))
        n = np.argmin(((p[:, None] - f[None]) ** 2).sum(-1), 1)
        t = np.maximum.accumulate(np.r_[0, n[1:-1] / 399, 1])
    e = np.hypot(*(p - bez(c, t)).T)
    if e.max() <= tol or len(p) < 16:
        return [c]
    m = int(np.clip(e.argmax(), 7, len(p) - 8))
    d = unit(p[min(m + 5, len(p) - 1)] - p[max(m - 5, 0)])
    return curve(p[:m + 1], a, d, tol) + curve(p[m:], d, b, tol)


def trace(c, win=16, flat=0.16, least=40):
    """Đường viền kín → danh sách đoạn: ("L", điểm cuối) hoặc ("C", bốn điểm)."""
    n, z = len(c), c[:, 0] + 1j * c[:, 1]
    s = np.stack([np.roll(z, -k) for k in range(-win, win + 1)])
    s = s - s.mean(0)
    u = np.exp(0.5j * np.angle((s ** 2).sum(0)))                           # hướng chính của mỗi đoạn ngắn
    ok = np.abs((s * u.conj()).imag).max(0) < flat                         # đoạn ngắn này thẳng
    r0 = int(np.argmin(ok))
    c, ok, z = np.roll(c, -r0, 0), np.roll(ok, -r0), np.roll(z, -r0)
    runs, i = [], 0
    while i < n:
        j = i
        while j < n and ok[j]:
            j += 1
        if j - i > 4 and j - i + 2 * win > least:
            runs.append((i, j - 1))
        i = max(j, i + 1)
    L = []
    for i, j in runs:
        q = z[i:j + 1]
        d = np.exp(0.5j * np.angle(((q - q.mean()) ** 2).sum()))
        d = d if ((q[-1] - q[0]) * d.conjugate()).real > 0 else -d
        g = np.degrees(np.angle(d))
        if abs(g - 90 * round(g / 90)) < SNAP:
            d = np.exp(1j * np.radians(90 * round(g / 90)))
        m = q.mean()
        L.append((np.array([m.real, m.imag]), np.array([d.real, d.imag]), i, j))
    out, k = [], len(L)
    for a in range(k):
        (m1, d1, _, e1), (m2, d2, b2, _) = L[a], L[(a + 1) % k]
        b2 += n if a == k - 1 else 0
        x = np.linalg.solve(np.stack([d1, -d2], 1), m2 - m1) if abs(d1[0] * d2[1] - d1[1] * d2[0]) > 0.05 else None
        near = x is not None and np.hypot(*(c - (m1 + x[0] * d1)).T).min() < 2.2
        if near:                                                           # góc nhọn: nối bằng giao điểm hai cạnh
            out.append(("L", m1 + x[0] * d1))
            continue
        p = c[np.arange(e1, b2 + 1) % n].copy()
        p[0], p[-1] = m1 + (p[0] - m1) @ d1 * d1, m2 + (p[-1] - m2) @ d2 * d2
        out.append(("L", p[0]))
        out += [("C", b) for b in curve(p, d1, d2)]
    return out


def flatten(seg, k=60):
    return np.concatenate([s[1][None] if s[0] == "L" else bez(s[1], np.linspace(0, 1, k + 1)[1:]) for s in seg])


def save(name, sub, hole, pad, square, px):
    """px: chiều cao ảnh PNG."""
    F = [flatten(s) for s in sub]
    lo, hi = np.min([f.min(0) for f in F], 0), np.max([f.max(0) for f in F], 0)
    size = np.repeat((hi - lo).max() * (1 + 2 * pad), 2) if square else hi - lo + 2 * pad * (hi - lo)[1]
    o = (lo + hi - size) / 2
    pt = lambda v: "%.2f %.2f" % tuple(v - o)                              # noqa: E731
    P = ["M" + pt(f[-1]) + "".join("L" + pt(g) if t == "L" else "C" + " ".join(pt(v) for v in g[1:]) for t, g in s) + "Z" for s, f in zip(sub, F)]
    k, S = px / size[1], 4
    def mask(ids):
        m = Image.new("L", (round(size[0] * k) * S, px * S), 0)
        dr = ImageDraw.Draw(m)
        for i in ids:
            dr.polygon([tuple(v) for v in (F[i] - o) * k * S], fill=0 if i == hole else 255)
        return m.resize((m.width // S, px), Image.LANCZOS)

    every = range(len(F))
    m, right = mask(every), mask([RIGHT])
    for c, (v, r) in COLOR.items():
        path = lambda ids, fill: f'<path fill="{fill}" fill-rule="evenodd" d="{"".join(P[i] for i in ids)}"/>'   # noqa: E731
        body = path(every, v) if r == v else path([i for i in every if i != RIGHT], v) + path([RIGHT], r)
        (OUT / f"vipla-{name}_{c}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size[0]:.2f} {size[1]:.2f}"><title>VIPLA</title>{body}</svg>\n', encoding="utf-8")
        im = Image.new("RGBA", m.size, v)
        if r != v:
            im.paste(Image.new("RGBA", m.size, r), (0, 0), right.point(lambda x: 255 * (x > 0)))
        im.putalpha(m)
        im.save(OUT / f"vipla-{name}_{c}.png", optimize=True)
    print(name, m.size)


SUB = [trace(c) for c in C]
for no, (c, s) in enumerate(zip(C, SUB)):
    e = distance(LinearRing(flatten(s, 200)), points(c))
    print(no, sum(t == "L" for t, _ in s), "cạnh thẳng,", sum(t == "C" for t, _ in s), "đường cong; lệch ảnh gốc: trung bình", round(e.mean(), 2), "lớn nhất", round(e.max(), 2), "điểm ảnh")
    assert e.max() < TOL, "lệch ảnh gốc"
OUT.mkdir(exist_ok=True)
save("logo", SUB, 5, 0.08, False, 1600)
save("mark", SUB[:2], None, 0.12, True, 1024)

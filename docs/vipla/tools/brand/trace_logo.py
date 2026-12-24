"""Đồ lại logo VIPLA (hai mảnh khớp thành chữ V) từ ảnh gốc của Danny thành đường viền và lưới cho Blender (logo_sting.py). Tệp logo để dùng thì lấy từ make_logo_files.py.

    "$VIPLA_PY" docs/vipla/tools/brand/trace_logo.py      → docs/vipla/brand/logo/v2/logo-outline.json, logo-mesh.npz

Đơn vị JSON: 200 điểm ảnh = 1; gốc ở tâm chữ V; x sang phải, y lên trên. "seam": đường giữa khe của hai mảnh, từ trên xuống."""
import json
import pathlib

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import splev, splprep
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Polygon
from skimage.measure import find_contours

D = pathlib.Path(__file__).resolve().parents[2] / "brand/logo/v2"
A = np.asarray(Image.open(D / "vipla-logo_v2_source.jpg").convert("L"), float)
C = [c[:, ::-1] for c in find_contours(gaussian_filter(A, 0.8), 137) if len(c) > 150]
C.sort(key=lambda c: (c[:, 1].min() > 1050, c[:, 0].min()))
NAMES = ["left", "right", "V", "I", "P", "P_hole", "L", "A"]
assert len(C) == 8, len(C)


def smooth(c, s, n, per=False):
    d = np.r_[True, np.hypot(*np.diff(c, axis=0).T) > 1e-6]
    c = c[d]
    if per:
        c = np.r_[c[:-1], c[:1]]
    tck, _ = splprep(c.T, s=s * len(c), per=per)
    return np.stack(splev(np.linspace(0, 1, n), tck), 1)


def corners(c, deg=24, k=9):
    """Đỉnh nhọn: hướng đi đổi hơn deg độ trong vài điểm ảnh."""
    q = c[:-1]
    a, b = q - np.roll(q, k, 0), np.roll(q, -k, 0) - q
    t = np.degrees(np.abs(np.angle(np.exp(1j * (np.arctan2(b[:, 1], b[:, 0]) - np.arctan2(a[:, 1], a[:, 0]))))))
    return [i for i in range(len(q)) if t[i] > deg and t[i] == max(t[(i + j) % len(q)] for j in range(-2 * k, 2 * k + 1))]


def meet(p, q):
    """Giao điểm của hai đường thẳng (điểm, hướng)."""
    s = np.linalg.solve(np.stack([p[1], -q[1]], 1), q[0] - p[0])[0]
    return p[0] + s * p[1]


out = {}
for n, c in zip(NAMES, C):
    if n in ("left", "right"):
        p = smooth(c, 0.10, 721, per=True)[:-1]
    else:
        K, q, L = corners(c), c[:-1], []
        for a, b in zip(K, K[1:] + K[:1]):
            s = np.roll(q, -a, 0)[: (b - a) % len(q) + 1][5:-5]             # một cạnh, bỏ chỗ bo của ảnh ở hai đầu
            u = s[-1] - s[0]
            dev = np.abs((s - s[0]) @ [-u[1], u[0]]) / np.hypot(*u)
            L.append((s, dev.max() > 1.5))
        P = []
        ends = [(s[:12].mean(0), s[11] - s[0], s[-12:].mean(0), s[-1] - s[-12]) if cur else (s.mean(0), s[-1] - s[0]) * 2 for s, cur in L]
        for i, (s, cur) in enumerate(L):
            P.append(meet(ends[i - 1][2:], ends[i][:2])[None])
            if cur:
                P.append(smooth(s, 0.10, 90))
        p = np.concatenate(P)
    out[n] = p
print({n: len(p) for n, p in out.items()})

im = Image.new("L", (A.shape[1] * 4, A.shape[0] * 4), 255)                 # kiểm: tô lại rồi so với ảnh gốc
dr = ImageDraw.Draw(im)
for n, p in out.items():
    dr.polygon([tuple(x) for x in (p * 4 + 2)], fill=255 if n == "P_hole" else 19)
R = np.asarray(im.resize((A.shape[1], A.shape[0]), Image.BOX), float)
g, r = A < 137, R < 137
print("trùng ảnh gốc (IoU)", round((g & r).sum() / (g | r).sum(), 5), "· điểm ảnh lệch", int((g ^ r).sum()))

l_, r_ = Polygon(out["left"]), Polygon(out["right"])                       # đường giữa khe
Lx, Rx = l_.exterior, r_.exterior
ok = []
for d in np.arange(0, Rx.length, 2):                                       # điểm giữa của cặp gần nhau nhất hai bên khe
    a = Rx.interpolate(d)
    b = Lx.interpolate(Lx.project(a))
    if a.distance(b) < 66:
        ok.append(((a.x + b.x) / 2, (a.y + b.y) / 2))
ok = np.array(ok)
gap = np.hypot(*np.diff(np.r_[ok, ok[:1]], axis=0).T)
ok = np.roll(ok, -(int(gap.argmax()) + 1), 0)
ok = ok if ok[0, 1] < ok[-1, 1] else ok[::-1]
seam = smooth(ok, 1.5, 300)
print("khe: từ", seam[0].round(), "tới", seam[-1].round(), "dài", round(LineString(seam).length), "hở lớn nhất giữa các điểm", round(np.hypot(*np.diff(ok, axis=0).T).max(), 1))

T = lambda p: ((np.asarray(p) - [657.5, 533.5]) * [1 / 200, -1 / 200]).round(5).tolist()
json.dump({**{n: T(p) for n, p in out.items()}, "seam": T(seam)}, open(D / "logo-outline.json", "w"))

# ------------------------------------------------------------------ tấm mặt phồng nhẹ và lõi tổ ong, cho logo_sting.py
from scipy.ndimage import distance_transform_edt, map_coordinates  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.linalg import spsolve  # noqa: E402
from scipy.spatial import Delaunay  # noqa: E402
from shapely import contains_xy  # noqa: E402


def pillow(p, inset, back, bev=0.10, h=0.10, dome=0.13):
    """Tấm có mép bo tròn và mặt phồng nhẹ (nghiệm Poisson: trơn khắp nơi) để bắt sáng. Trả về đỉnh, tam giác; z = 0 ở mép trước."""
    S = Polygon(p).buffer(-inset)
    q = 0.01
    x0, y0, x1, y1 = S.bounds
    X, Y = np.meshgrid(np.arange(x0 - 0.03, x1 + 0.03, q), np.arange(y0 - 0.03, y1 + 0.03, q), indexing="ij")
    M = contains_xy(S, X, Y)
    I = -np.ones(M.shape, int)
    I[M] = np.arange(M.sum())
    r, c, v = [np.arange(M.sum())], [np.arange(M.sum())], [np.full(M.sum(), 4.0)]
    for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        j = np.roll(I, d, ax)[M]
        k = j >= 0
        r.append(np.flatnonzero(k)), c.append(j[k]), v.append(np.full(k.sum(), -1.0))
    phi = np.zeros(M.shape)
    phi[M] = spsolve(coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c)))).tocsr(), np.ones(M.sum()))
    phi = gaussian_filter(np.sqrt(phi / phi.max()), 2)
    dist = distance_transform_edt(M) * q
    P = []
    for k, d in enumerate((0, 0.005, 0.013, 0.025, 0.040, 0.058, 0.078, 0.10, 0.125, 0.155)):
        g = S.buffer(-d, quad_segs=24)
        for e in getattr(g, "geoms", [g]):
            n = max(12, int(e.exterior.length / 0.022))
            P.append(np.array([e.exterior.interpolate((i + 0.5 * (k % 2)) / n, normalized=True).coords[0] for i in range(n)]))
            if k == 0:
                rim = P[0]
    gx, gy = np.meshgrid(np.arange(x0, x1, 0.045), np.arange(y0, y1, 0.039), indexing="ij")
    gx = gx + 0.0225 * (np.arange(gx.shape[1]) % 2)
    k = contains_xy(S.buffer(-0.175), gx, gy)
    P.append(np.stack([gx[k], gy[k]], 1))
    P = np.concatenate(P)
    T = Delaunay(P).simplices
    m = P[T].mean(1)
    T = T[contains_xy(S.buffer(0.0005), m[:, 0], m[:, 1])]
    a, b, c_ = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ccw = (b - a)[:, 0] * (c_ - a)[:, 1] - (b - a)[:, 1] * (c_ - a)[:, 0]
    T[ccw < 0] = T[ccw < 0][:, ::-1]
    T = T[np.abs(ccw) > 1e-9]
    at = lambda F: map_coordinates(F, [(P[:, 0] - X[0, 0]) / q, (P[:, 1] - Y[0, 0]) / q], order=1)
    d = np.array([S.exterior.distance(x) for x in map(__import__("shapely").Point, P)])
    z = h * (1 - (1 - np.clip(d / bev, 0, 1)) ** 2.2) ** (1 / 2.2) + dome * at(phi) * np.clip(d / 0.03, 0, 1)
    n, R = len(P), len(rim)
    V = np.r_[np.c_[P, z], np.c_[P, np.full(n, -back)]]
    s = np.arange(R)
    s2 = (s + 1) % R
    side = np.r_[np.c_[s, s + n, s2], np.c_[s2, s + n, s2 + n]]
    if Polygon(rim).exterior.is_ccw is False:
        side = side[:, ::-1]
    return V, np.r_[T, side, T[:, ::-1] + n]


def honey(p, inset, size=0.135):
    """Các ô lục giác nằm trọn trong viền: (tâm, có phủ kín không)."""
    S, L = Polygon(p).buffer(-inset), []
    for i in range(-30, 31):
        for j in range(-24, 25):
            c = np.array([size * 1.5 * i, size * np.sqrt(3) * (j + 0.5 * (i % 2))])
            if S.contains(__import__("shapely").Point(c).buffer(size * 0.93)):
                L.append(c)
    return np.array(L)


Z = {}
for n in ("left", "right"):
    p = np.array(T(out[n]))
    Z[n + "_v"], Z[n + "_t"] = pillow(p, 0.072, 0.13)
    Z[n + "_hex"] = honey(p, 0.17)
    print(n, "tấm mặt", len(Z[n + "_v"]), "đỉnh; cao nhất", round(float(Z[n + "_v"][:, 2].max()), 3), "· ô tổ ong", len(Z[n + "_hex"]))
np.savez_compressed(D / "logo-mesh.npz", **Z)

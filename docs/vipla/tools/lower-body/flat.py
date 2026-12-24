"""Hình phẳng cho bản vẽ và Blender: hướng nhìn, tô tam giác có chiều sâu, xếp mảnh không đè nhau, chỗ đặt nhãn. Đơn vị mm.
Hướng nhìn = ma trận 3 hàng: phải, lên, về phía mắt."""
import numpy as np
from scipy import ndimage as nd
from scipy.signal import fftconvolve


def view(az, el):
    """az: 0 nhìn từ trước, 90 từ phía ngoài của chân trái, 180 từ sau, -90 từ phía trong; el: mắt cao hơn mặt ngang bao nhiêu độ."""
    a, e = np.radians(az), np.radians(el)
    c = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    r = np.array([-np.cos(a), -np.sin(a), 0])
    return np.stack([r, np.cross(c, r), c])


def raster(Q, T, lo, px, W, H):
    """Tô tam giác nhìn thẳng góc. Q: đỉnh (phải, lên, về phía mắt) mm; lo: góc dưới trái; px: điểm ảnh/mm. Trả về (chiều sâu, số tam giác); hàng 0 ở trên."""
    P = np.c_[(Q[:, 0] - lo[0]) * px - 0.5, H - (Q[:, 1] - lo[1]) * px - 0.5]
    A, own = np.c_[P, Q[:, 2]][T], np.arange(len(T))                 # (tam giác, 3 đỉnh, x y z)
    while True:                                                      # tam giác dài thì chẻ đôi cạnh dài nhất, để khung bao của nó nhỏ
        big = np.ptp(A[:, :, :2], axis=1).max(1, initial=0) > 40
        if not big.any():
            break
        B = A[big]
        e = np.linalg.norm(B[:, [1, 2, 0], :2] - B[..., :2], axis=2).argmax(1)
        r = np.arange(len(B))
        p, q, o = B[r, e], B[r, (e + 1) % 3], B[r, (e + 2) % 3]
        m = (p + q) / 2
        A, own = np.concatenate([A[~big], np.stack([p, m, o], 1), np.stack([m, q, o], 1)]), np.concatenate([own[~big], own[big], own[big]])
    a, b, c, z = A[:, 0, :2], A[:, 1, :2], A[:, 2, :2], A[..., 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    m, M = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
    i0 = np.maximum(np.ceil(m), 0).astype(int)
    i1 = np.minimum(np.floor(M), [W - 1, H - 1]).astype(int)
    n = i1 - i0 + 1
    ok = (np.abs(det) > 1e-9) & (n > 0).all(1)
    Z, I = np.full(W * H, -1e9), np.full(W * H, -1)
    size = np.where(ok, np.maximum(n[:, 0], n[:, 1]), 0)
    k = 1
    while k // 2 < max(size.max(initial=0), 1):
        s = np.flatnonzero((size > k // 2) & (size <= k))
        gy, gx = (g.ravel() for g in np.mgrid[:k, :k])
        for q in np.array_split(s, max(1, len(s) * k * k // 4_000_000 + 1)):
            if not len(q):
                continue
            x, y = i0[q, 0][:, None] + gx, i0[q, 1][:, None] + gy
            dx, dy = x - a[q, 0][:, None], y - a[q, 1][:, None]
            e1, e2, d = b[q] - a[q], c[q] - a[q], det[q][:, None]
            u = (dx * e2[:, 1][:, None] - dy * e2[:, 0][:, None]) / d
            v = (dy * e1[:, 0][:, None] - dx * e1[:, 1][:, None]) / d
            hit = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (x < W) & (y < H)
            zz = z[q, 0][:, None] + u * (z[q, 1] - z[q, 0])[:, None] + v * (z[q, 2] - z[q, 0])[:, None]
            idx, zz, t = (y * W + x)[hit], zz[hit], np.broadcast_to(q[:, None], u.shape)[hit]
            o = np.argsort(zz, kind="stable")                       # chỉ số lặp: lần gán cuối (gần mắt nhất) thắng
            idx, zz, t = idx[o], zz[o], t[o]
            w = zz > Z[idx]
            Z[idx[w]], I[idx[w]] = zz[w], t[w]
        k *= 2
    return Z.reshape(H, W), np.where(I >= 0, own[I], -1).reshape(H, W)


def mask(V, T, R, px, pad=0.0):
    """Bóng của một khối: (ảnh đúng/sai, góc dưới trái mm). Viền thêm pad mm."""
    Q = V @ R.T
    lo = Q[:, :2].min(0) - pad - 1 / px
    W, H = (np.ceil((Q[:, :2].max(0) + pad + 1 / px - lo) * px).astype(int) + 1)
    _, I = raster(Q, T, lo, px, W, H)
    m = nd.binary_closing(np.pad(I >= 0, 2))[2:-2, 2:-2] | (I >= 0)
    P = np.c_[(Q[:, 0] - lo[0]) * px, H - (Q[:, 1] - lo[1]) * px].astype(int)
    m[np.clip(P[:, 1], 0, H - 1), np.clip(P[:, 0], 0, W - 1)] = True  # vật mảnh hơn một điểm ảnh vẫn có bóng
    return (nd.distance_transform_edt(~m) <= pad * px) if pad else m, lo



def same_way(A, B, da, db):
    """Hai khối đi cùng hướng và nằm nối nhau trên đường đi: khối lắp sau phải ở xa hơn khối lắp trước."""
    if np.dot(da, db) < 0.97:
        return False
    u = np.linalg.svd(np.asarray(da)[None])[2][1:]                   # hai trục vuông góc với hướng đi
    p, q = A @ u.T, B @ u.T
    return bool((np.minimum(p.max(0), q.max(0)) > np.maximum(p.min(0), q.min(0))).all())


class Sheet:
    """Tờ giấy ô vuông g mm: ghi chỗ đã dùng, tìm chỗ gần nhất còn trống cho mảnh và cho nhãn. Gốc ở góc dưới trái."""
    def __init__(s, w, h, g=1.0):
        s.g, s.H, s.W = g, int(h / g), int(w / g)
        s.used = np.zeros((s.H, s.W), bool)

    def cell(s, x, y):
        return int(round(s.H - y / s.g)), int(round(x / s.g))        # hàng, cột

    def block(s, x0, y0, x1, y1):
        a, b = s.cell(x0, y1), s.cell(x1, y0)
        s.used[max(a[0], 0):max(b[0], 0), max(a[1], 0):max(b[1], 0)] = True

    def place(s, m, home, d=None, side=2.0, back=3.0):
        """m: bóng đã nới; home: góc dưới trái mong muốn; d: hướng tách (2 số, dài ≤ 1). Trả về góc dưới trái, hoặc None khi hết chỗ."""
        h, w = m.shape
        if h > s.H or w > s.W:
            return None
        free = fftconvolve(s.used.astype(np.float32), m[::-1, ::-1].astype(np.float32), "valid") < 0.5
        if not free.any():
            return None
        r, c = np.mgrid[:free.shape[0], :free.shape[1]]
        dx, dy = c * s.g - home[0], (s.H - h - r) * s.g - home[1]
        cost = np.hypot(dx, dy)
        n = 0 if d is None else np.hypot(*d)
        if n > 0.25:
            along = (dx * d[0] + dy * d[1]) / n
            across = np.abs(-dx * d[1] + dy * d[0]) / n
            cost = np.where(along > 0, along, -back * along) + side * across
        k = np.argmin(np.where(free, cost, np.inf))
        r, c = np.unravel_index(k, free.shape)
        s.used[r:r + h, c:c + w] |= m
        return np.array([c * s.g, (s.H - h - r) * s.g])

    def label(s, own, at, w, h, gap=2.5, far=60.0, halo=2.6):
        """Chỗ trống gần bóng own (góc dưới trái ở at) cho khung chữ w × h; đường dẫn không cắt hình khác (halo mm sát bóng own là viền của chính nó). Trả về (x, y góc dưới trái, điểm chạm, điểm rời khung)."""
        hh, ww = own.shape
        me = np.zeros_like(s.used)
        r0, c0 = s.cell(at[0], at[1] + hh * s.g)
        me[r0:r0 + hh, c0:c0 + ww] = own[:me.shape[0] - r0, :me.shape[1] - c0]
        dist, near = nd.distance_transform_edt(~me, return_indices=True)
        block = s.used & (dist * s.g > halo)
        kh, kw = int(np.ceil(h / s.g)) + 1, int(np.ceil(w / s.g)) + 1
        S = np.pad((s.used | me).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        n = S[kh:, kw:] - S[:-kh, kw:] - S[kh:, :-kw] + S[:-kh, :-kw]
        r, c = np.nonzero(n == 0)
        if not len(r):
            return None
        # điểm của khung gần bóng nhất: thử 4 góc và 4 giữa cạnh
        pts = [(i, j) for i in (0, kh // 2, kh - 1) for j in (0, kw // 2, kw - 1) if (i, j) != (kh // 2, kw // 2)]
        D = np.stack([dist[r + i, c + j] for i, j in pts])
        b = D.argmin(0)
        q = D.min(0) * s.g
        cost = np.where(q < gap, 100 + gap - q, q)
        for k in np.argsort(cost, kind="stable")[:3000]:
            if cost[k] > far:
                break
            i, j = pts[b[k]]
            p = np.array([r[k] + i, c[k] + j])
            t = near[:, p[0], p[1]]
            L = np.linspace(0, 1, int(np.hypot(*(p - t))) * 2 + 2)[:, None]
            line = np.round(p + (t - p) * L).astype(int)
            if block[line[:, 0], line[:, 1]].any() or q[k] < gap * 0.6:
                continue
            e = round(1.2 / s.g)                                     # chừa khe giữa các nhãn
            s.used[max(r[k] - e, 0):r[k] + kh + e, max(c[k] - e, 0):c[k] + kw + e] = True
            s.used[line[:, 0], line[:, 1]] = True
            xy = lambda v: ((v[1] + 0.5) * s.g, (s.H - v[0] - 0.5) * s.g)
            return ((c[k] + 0.5) * s.g, (s.H - r[k] - kh + 0.5) * s.g), xy(t), xy(p)
        return None

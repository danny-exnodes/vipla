"""Vẽ hình kiểu sách lắp mô hình cho make_manual.py: tô tam giác có chiều sâu bằng CPU, mảng màu phẳng và nét đen. Không cần Blender, không dùng GPU.
Đơn vị mm. Hướng nhìn = ma trận 3 hàng (phải, lên, về phía mắt), như flat.view."""
import os

import numpy as np
from scipy import ndimage as nd

import parts as P

os.environ.setdefault("NUMBA_CACHE_DIR", str(P.ROOT / "env/cache/numba"))
from numba import njit  # noqa: E402

SS = 2                                                                # vẽ to gấp đôi rồi thu lại cho nét mịn
PAPER = 9.0                                                           # điểm ảnh trên mỗi mm giấy
MIRROR = np.diag([-1.0, 1, 1, 1])
# màu mảng: giáp theo màu sơn; khung đen vẽ xanh xám, servo vẽ đỏ, món cơ khí vẽ màu thép (cùng quy ước với sơ đồ lắp ghép A3)
TINT = dict(white=(0.985, 0.985, 0.98), gold=(0.95, 0.74, 0.33), carbon=(0.40, 0.44, 0.50), black=(0.36, 0.38, 0.42), mesh=(0.45, 0.47, 0.46), gunmetal=(0.62, 0.60, 0.55), light=(0.80, 0.82, 0.84), steel=(0.68, 0.71, 0.74))
GROUP = dict(A=(0.50, 0.62, 0.76), S=(0.83, 0.33, 0.30), CK=(0.76, 0.79, 0.82))
GLASS = (0.20, 0.21, 0.25)


@njit(cache=True, fastmath=True)
def fill(X, Y, D, T, sgn, oid, Z, I, F):
    """Tô các tam giác quay mặt về phía mắt. X, Y: điểm ảnh; D: về phía mắt."""
    H, W = Z.shape
    for k in range(T.shape[0]):
        a, b, c = T[k, 0], T[k, 1], T[k, 2]
        xa, ya, xb, yb, xc, yc = X[a], Y[a], X[b], Y[b], X[c], Y[c]
        det = (xb - xa) * (yc - ya) - (yb - ya) * (xc - xa)
        if det * sgn >= -1e-9:                                        # trục y của ảnh đi xuống nên mặt trước có định thức âm
            continue
        x0, x1 = max(int(np.ceil(min(xa, xb, xc))), 0), min(int(np.floor(max(xa, xb, xc))), W - 1)
        y0, y1 = max(int(np.ceil(min(ya, yb, yc))), 0), min(int(np.floor(max(ya, yb, yc))), H - 1)
        if x0 > x1 or y0 > y1:
            continue
        za, zb, zc = D[a], D[b], D[c]
        i = 1.0 / det
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = ((x - xa) * (yc - ya) - (y - ya) * (xc - xa)) * i
                v = ((y - ya) * (xb - xa) - (x - xa) * (yb - ya)) * i
                if u < -1e-6 or v < -1e-6 or u + v > 1.000001:
                    continue
                z = za + u * (zb - za) + v * (zc - za)
                if z > Z[y, x]:
                    Z[y, x], I[y, x], F[y, x] = z, oid, k


@njit(cache=True, fastmath=True)
def lay(Z, I, z, dz, r0, c0, oid):
    """Chồng bản đồ chiều sâu z của một khối lên ảnh chung. Trả về (số điểm của khối, số điểm thấy được lúc này)."""
    H, W = Z.shape
    n = m = 0
    for r in range(z.shape[0]):
        for c in range(z.shape[1]):
            if z[r, c] > -1e8:
                n += 1
                y, x = r + r0, c + c0
                if 0 <= y < H and 0 <= x < W and z[r, c] + dz > Z[y, x] + 0.02:
                    m += 1
                    if oid >= 0:
                        Z[y, x], I[y, x] = z[r, c] + dz, oid
    return n, m


@njit(cache=True, fastmath=True)
def edges(I, Z, N, L, on, thr, px):
    """Nét: 1 ranh giới giữa hai khối cũ, 2 ranh giới có khối đang lắp, 3 gờ trong khối cũ, 4 gờ trong khối đang lắp, 5 đổi màu sơn."""
    H, W = I.shape
    E = np.zeros((H, W), np.uint8)
    for y in range(H - 1):
        for x in range(W - 1):
            for q in range(2):
                yy, xx = (y, x + 1) if q == 0 else (y + 1, x)
                a, b = I[y, x], I[yy, xx]
                if a < 0 and b < 0:
                    continue
                la, lb = a >= 0 and on[a], b >= 0 and on[b]
                e = 0
                if a != b:
                    e = 2 if la or lb else 1
                else:
                    n0, n1 = N[y, x], N[yy, xx]
                    k, g = (0, 1.0 / px) if q == 0 else (1, -1.0 / px)
                    d = Z[yy, xx] - Z[y, x]
                    j = min(abs(d + n0[k] / max(n0[2], 0.08) * g), abs(d + n1[k] / max(n1[2], 0.08) * g))
                    if j > thr or n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2] < 0.82:
                        e = 4 if la else 3
                    elif la and L[y, x] != L[yy, xx]:
                        e = 5
                if e and (E[y, x] == 0 or e == 2 or (e < E[y, x] and E[y, x] != 2)):
                    E[y, x] = e
    return E


class Mesh:
    """Lưới đọc từ bộ nhớ đệm của view_prep.py, giữ lại giữa các hình."""
    def __init__(s, PT):
        s.PT, s.m, s.maps = PT, {}, {}

    def __getitem__(s, n):
        if n not in s.m:
            z = np.load(P.CACHE / f"mesh/{n}.npz")
            s.m[n] = z["v"].astype(np.float64), z["t"].astype(np.int32), z["lab"].astype(np.int16)
        return s.m[n]

    def tints(s, n):
        g, p = s.PT[n]["group"], s.PT[n]["paint"]
        if g in ("S", "CK"):
            return [GROUP[g]] * len(p)
        return [GLASS if n in P.GLASS else GROUP["A"] if g == "A" and c == "black" else TINT[c] for c in p.values()]

    def map(s, n, M, R, px):
        """Bản đồ chiều sâu của riêng khối n (đặt ở M, nhìn theo R) và góc dưới trái (mm)."""
        k = (n, M[:3, :3].round(5).tobytes(), R.round(5).tobytes(), px)
        if k not in s.maps:
            v, t, _ = s[n]
            q = v @ (R @ M[:3, :3]).T
            lo = q[:, :2].min(0) - 1 / px
            W, H = np.ceil((q[:, :2].max(0) + 1 / px - lo) * px).astype(int) + 1
            Z, I, F = np.full((H, W), -1e9), np.full((H, W), -1, np.int32), np.zeros((H, W), np.int32)
            x, y = (q[:, 0] - lo[0]) * px - 0.5, H - (q[:, 1] - lo[1]) * px - 0.5
            fill(x, y, q[:, 2], t, np.linalg.det(M[:3, :3]), 0, Z, I, F)
            c = np.clip(y.round().astype(int), 0, H - 1), np.clip(x.round().astype(int), 0, W - 1)
            np.maximum.at(Z, c, q[:, 2])                              # vật mảnh hơn một điểm ảnh vẫn có bóng
            s.maps[k] = Z, lo
        z, lo = s.maps[k]
        o = R @ M[:3, 3]
        return z, lo + o[:2], o[2]


def low(ME, items, R, px, lo, W, H, Z=None):
    """Ghép nhanh ở độ nét thấp để chọn hướng nhìn: items = [(khối, M, số)]. Trả về (Z, I, [(điểm của khối, điểm thấy)])."""
    Z, I, o = np.full((H, W), -1e9) if Z is None else Z.copy(), np.full((H, W), -1, np.int32), []
    for n, M, i in items:
        z, p, dz = ME.map(n, M, R, px)
        o.append(lay(Z, I, z, dz, int(round(H - (p[1] - lo[1]) * px)) - z.shape[0], int(round((p[0] - lo[0]) * px)), i))
    return Z, I, o


def picture(ME, items, R, lo, size, k, plain=False):
    """Hình nét của một cảnh. items = [(khối, M, đang lắp?)]; lo: góc dưới trái (mm trên mặt phẳng nhìn); size: (rộng, cao) mm giấy; k: mm giấy trên mm thật.
    Trả về (ảnh RGB, số khối ở từng điểm ảnh; -1 là nền). plain: hình cụm đã xong, mọi khối đủ màu, không viền cam."""
    W, H = (int(round(v * PAPER)) for v in size)
    w, h, px = W * SS, H * SS, k * PAPER * SS
    Z, I, F = np.full((h, w), -1e9), np.full((h, w), -1, np.int32), np.zeros((h, w), np.int32)
    Ns, Ls, Cs, off, coff, nf, nc = [], [], [], [], [], 0, 0
    on = np.array([bool(q[2]) for q in items])
    for i, (n, M, live) in enumerate(items):
        v, t, lab = ME[n]
        A = R @ M[:3, :3]
        q = v @ A.T + R @ M[:3, 3]
        off.append(nf)
        coff.append(nc)
        b = q[:, :2].min(0), q[:, :2].max(0)
        c = np.array(ME.tints(n))
        Cs.append(c)
        nc += len(c)
        if (b[1] < lo).any() or (b[0] > np.array(lo) + np.array(size) / k).any():      # ngoài khung hình
            continue
        fill((q[:, 0] - lo[0]) * px - 0.5, h - (q[:, 1] - lo[1]) * px - 0.5, q[:, 2], t, np.linalg.det(M[:3, :3]), i, Z, I, F)
        a = q[t]
        N = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        N *= (np.sign(N[:, 2]) / np.maximum(np.linalg.norm(N, axis=1), 1e-12))[:, None]
        Ns.append(N.astype(np.float32))
        Ls.append(np.minimum(lab, len(c) - 1))
        nf += len(t)
    Ns, Ls, Cs, off, coff = np.concatenate(Ns or [np.zeros((1, 3), np.float32)]), np.concatenate(Ls or [np.zeros(1, np.int16)]), np.concatenate(Cs), np.array(off), np.array(coff)
    hit = I >= 0
    j = np.where(hit, off[I] + F, 0)
    N, L = Ns[j], np.where(hit, Ls[j].astype(np.int32) + coff[I], 0)
    E = edges(I, Z, N, L, on, 0.16 / k ** 0.5, px)
    lam = np.clip(N @ np.array([-0.42, 0.58, 0.70], np.float32), 0, 1)
    live = hit & on[I]
    col = Cs[L]
    full = col * (0.66 + 0.36 * lam)[..., None]
    grey = 0.87 + 0.13 * col.mean(-1, keepdims=True)                  # mảnh có từ trước: xám rất nhạt, mảnh sẫm hơi đậm hơn một chút
    old = np.array([0.93, 0.945, 0.96]) * grey * (0.86 + 0.14 * lam)[..., None]
    C = np.where((live | (hit & plain))[..., None], full, np.where(hit[..., None], old, 1.0))
    grow = lambda m, r: nd.maximum_filter(m, footprint=nd.generate_binary_structure(2, 1) if r == 1 else np.ones((r, r), bool))
    ink = lambda m, c, a: np.where(m[..., None], C * (1 - a) + np.array(c) * a, C)
    dark, mid = (0.11, 0.13, 0.16), (0.46, 0.51, 0.56)
    if plain:
        C = ink(E >= 3, dark, 0.55)
        C = ink(grow((E == 1) | (E == 2), 2), dark, 0.95)
    else:
        C = ink(E == 3, mid, 0.45)
        C = ink((E == 1), mid, 0.9)
        C = ink((E == 4) | (E == 5), dark, 0.62)
        rim = hit ^ nd.binary_erosion(hit, iterations=2)
        C = ink(rim & ~live, mid, 0.95)
        C = ink(grow(E == 2, 3), dark, 1.0)
    im = np.clip(C, 0, 1).reshape(H, SS, W, SS, 3).mean((1, 3))
    I = I[SS // 2::SS, SS // 2::SS]
    if not plain and on.any() and not on.all():
        m = (I >= 0) & on[I]
        d = nd.distance_transform_edt(~m)
        a = np.clip(0.55 * PAPER + 0.5 - d, 0, 1) * (~m)
        im = im * (1 - a[..., None]) + np.array([240, 106, 10]) / 255 * a[..., None]
    return (np.clip(im, 0, 1) * 255).round().astype(np.uint8), I

"""Giá đỡ cho các bàn in resin: đọc bàn đã xếp (print/plates, print/test-pieces), dựng giá đỡ và đế cho từng mảnh, ghi bàn đã có giá đỡ.

    "$VIPLA_PY" docs/vipla/tools/lower-body/supports.py [--only A10,T5] [--jobs 2]      → print/plates-supported/*.stl, supports.csv

Vì sao tự viết: giá đỡ tự động của phần mềm cắt lớp không biết đâu là chốt, lỗ, ngàm. Ở đây mặt ghép lấy từ mẫu lắp ráp (như orient.py) và được tránh.
Cách tìm chỗ đỡ: chia mảnh thành ô 0,1 mm, đi từng lớp từ dưới lên, mỗi ô nhớ "đã vươn ngang bao xa kể từ chỗ được đỡ gần nhất".
Vươn quá REACH thì đặt một chân; một đảo mới (chưa dính vào đâu) thì đặt ngay. Dốc hơn khoảng 55° so với mặt bàn thì tự đứng được, không cần chân.
Chân chạm mặt ghép chỉ khi không còn cách nào khác, đầu nhỏ hơn, và được ghi vào supports.csv để người in gọt kỹ.
Bàn chờ servo không làm: các mảnh đó sẽ đổi hình."""
import argparse
import csv
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import parts as P

P.low()
import manifold3d as m3  # noqa: E402
import numba as nb  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.ndimage import binary_fill_holes, label  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import orient  # noqa: E402

DZ = 0.1                                                             # bước lớp khi tính, bằng hai lớp in
REACH, FORCE, DECAY = 3.0, 5.0, 0.07                                 # mm vươn ngang cho phép; trên mặt ghép; mỗi bước lên thì bớt chừng này
TIP, TIP_FIT, SINK = 0.20, 0.15, 0.20                                # bán kính đầu chạm, trên mặt ghép; ăn vào mảnh
HEAD, LIFT, PAD = 2.0, 5.0, 1.2                                      # dài đầu côn; nâng mảnh khỏi đế; đế dày
SMALL, STUCK = 0.5, 1.0                                              # mm²: đảo nhỏ hơn mức này mà dính ngay vào khối trong 0,5 mm thì được bỏ qua; STUCK: khi không có đường nào đặt chân
LOAD, PEAK, ARM = 10.0, 20.0, 0.5                                    # mm² tiết diện đang bóc cho mỗi đầu chạm của cùng một đảo; đầu chịu nặng nhất khi tâm lực lệch; bán kính (mm) một đầu chạm tự chống lật
SLIM = 10.0                                                          # mm: nhánh mảnh (dưới 40 mm²) lên cao chừng này mà không có chân mới thì đỡ thêm bên sườn
NEAR_HEAD, NEAR_LEG = 0.55, 1.0                                      # khoảng trống tới mảnh, tính từ tim đầu côn và tim chân
MUST = {"h_jaw": [(20.4, 25.9, 25.05)]}                              # mm từ góc hộp bao: chỗ bắt buộc có chân, do check_supports.py chỉ ra (đáy cầu hở đúng một lớp in, lưới 0,1 mm không thấy)
OUT = P.OUT / "print/plates-supported"
CACHE = P.CACHE / "supports"
SRC = hashlib.sha256(open(__file__, "rb").read()).hexdigest()       # đọc một lần lúc nạp: sửa tệp giữa chừng không làm kết quả cũ mang tên bản mới


# ---------- lưới ô ----------
@nb.njit(cache=True)
def crossings(T, x0, y0, px, nx, ny, zs, ts, ids, n):
    """Giao của mọi tam giác với đường thẳng đứng qua tâm từng ô. n < 0: chỉ đếm."""
    k = 0
    for t in range(len(T)):
        ax, ay, az, bx, by, bz, cx, cy, cz = T[t].ravel()
        d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if d == 0:
            continue
        i0, i1 = max(0, int((min(ax, bx, cx) - x0) / px) - 1), min(nx - 1, int((max(ax, bx, cx) - x0) / px) + 1)
        j0, j1 = max(0, int((min(ay, by, cy) - y0) / px) - 1), min(ny - 1, int((max(ay, by, cy) - y0) / px) + 1)
        for j in range(j0, j1 + 1):
            y = y0 + j * px
            for i in range(i0, i1 + 1):
                x = x0 + i * px
                u = ((x - ax) * (cy - ay) - (y - ay) * (cx - ax)) / d
                v = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / d
                if u >= 0 and v >= 0 and u + v <= 1:
                    if n > 0:
                        zs[k], ts[k], ids[k] = az + u * (bz - az) + v * (cz - az), t, j * nx + i
                    k += 1
    return k


@nb.njit(cache=True)
def fill(V, zs, ids, up):
    """Đếm số lần vào ra dọc từng cột (kín chồng kín vẫn đúng), tô ô đặc."""
    nz, ny, nx = V.shape
    a = 0
    while a < len(ids):
        b, w = a, 0
        while b < len(ids) and ids[b] == ids[a]:
            w0 = w
            w += up[b]
            if w0 == 0 and w > 0:
                lo = zs[b]
            if w0 > 0 and w <= 0:
                for k in range(max(0, int(np.ceil(lo / DZ - 0.5))), min(nz, int(np.ceil(zs[b] / DZ - 0.5)))):
                    V[k, ids[a] // nx, ids[a] % nx] = 1
            b += 1
        a = b


@nb.njit(cache=True)
def widen(L, r1, r2):
    """Thêm vào lớp L: bit 2 cho ô cách phần đặc dưới r1 ô, bit 4 cho dưới r2 ô."""
    ny, nx = L.shape
    h = np.full((ny, nx), 10 ** 6, np.int32)
    for j in range(ny):
        d = 10 ** 6
        for i in range(nx):
            d = 0 if L[j, i] & 1 else d + 1
            h[j, i] = d
        d = 10 ** 6
        for i in range(nx - 1, -1, -1):
            d = 0 if L[j, i] & 1 else d + 1
            h[j, i] = min(h[j, i], d)
    R = int(r2)
    for j in range(ny):
        for i in range(nx):
            best = 10 ** 9
            for q in range(max(0, j - R), min(ny, j + R + 1)):
                if h[q, i] <= R:
                    best = min(best, h[q, i] ** 2 + (q - j) ** 2)
            if best <= r1 * r1:
                L[j, i] |= 2
            if best <= r2 * r2:
                L[j, i] |= 4


@nb.njit(cache=True)
def relax(c, cur, qj, qi, step):
    """Lan khoảng vươn ngang c trong phần đặc của lớp, bắt đầu từ các ô đã cho."""
    ny, nx = c.shape
    q = [(qj[k], qi[k]) for k in range(len(qj))]
    a = 0
    while a < len(q):
        j, i = q[a]
        a += 1
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                y, x = j + dj, i + di
                if (dj or di) and 0 <= y < ny and 0 <= x < nx and cur[y, x] & 1:
                    d = c[j, i] + step * math.sqrt(dj * dj + di * di)
                    if d < c[y, x] - 1e-6:
                        c[y, x] = d
                        q.append((y, x))


@nb.njit(cache=True)
def grow(c, zb, cur, prev, k):
    """Sang lớp k: ô có phần đặc bên dưới thì bớt DECAY, ô mới thì chưa biết (vô cùng). Trả về mép giữa hai loại."""
    ny, nx = c.shape
    J, I = [], []
    new = 0
    for j in range(ny):
        for i in range(nx):
            if not cur[j, i] & 1:
                c[j, i], zb[j, i] = np.inf, -1
            elif prev[j, i] & 1:
                c[j, i] = max(0.0, c[j, i] - DECAY)
            else:
                c[j, i], zb[j, i] = np.inf, k
                new += 1
    if new:
        for j in range(ny):
            for i in range(nx):
                if cur[j, i] & 1 and np.isfinite(c[j, i]):
                    e = False
                    for dj, di in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                        y, x = j + dj, i + di
                        if 0 <= y < ny and 0 <= x < nx and cur[y, x] & 1 and zb[y, x] == k:
                            e = True
                    if e:
                        J.append(j)
                        I.append(i)
    return new, np.array(J + [0])[:-1], np.array(I + [0])[:-1]


@nb.njit(cache=True)
def clear(V, a, b, x0, y0, px, bit, skip):
    """Đoạn a→b không đi vào vùng cấm; bỏ qua `skip` mm đầu. Dưới mặt đáy của mảnh thì luôn trống."""
    nz, ny, nx = V.shape
    n = math.sqrt(((b - a) ** 2).sum())
    for s in np.arange(skip, n + 0.05, 0.1):
        p = a + (b - a) * min(1.0, s / n)
        k, j, i = int(math.floor(p[2] / DZ + 0.5)), int(round((p[1] - y0) / px)), int(round((p[0] - x0) / px))
        if k < 0:
            return True
        if k < nz and 0 <= j < ny and 0 <= i < nx and V[k, j, i] & bit:
            return False
    return True


class Piece:
    """Một mảnh ở hướng in, đáy tại z = 0. fit: điểm mặt ghép; show: điểm mặt ngoài nhìn thấy."""

    def __init__(s, m, fit, show):
        s.m, T = m, np.asarray(m.triangles, float)
        lo, hi = m.bounds
        s.lo, s.hi = lo, hi
        s.px = 0.1 if np.prod(hi - lo) < 1.5e5 else 0.15 if np.prod(hi - lo) < 5e5 else 0.2
        g = 3.0                                                      # lề quanh mảnh cho chân nghiêng ra ngoài
        s.x0, s.y0 = lo[0] - g + 0.0137, lo[1] - g + 0.0171          # lệch lẻ để tâm ô không trùng cạnh tam giác
        nx, ny, nz = int((hi[0] - lo[0] + 2 * g) / s.px) + 1, int((hi[1] - lo[1] + 2 * g) / s.px) + 1, int(hi[2] / DZ) + 2
        e = np.zeros(0)
        n = crossings(T, s.x0, s.y0, s.px, nx, ny, e, e.astype(np.int64), e.astype(np.int64), -1)
        zs, ts, ids = np.zeros(n), np.zeros(n, np.int64), np.zeros(n, np.int64)
        crossings(T, s.x0, s.y0, s.px, nx, ny, zs, ts, ids, n)
        s.N = m.face_normals
        up = np.where(s.N[ts][:, 2] < 0, 1, -1)
        o = np.lexsort((-up, zs, ids))
        s.zs, s.ts, s.ids, s.up = zs[o], ts[o], ids[o], up[o]
        s.V = np.zeros((nz, ny, nx), np.uint8)
        fill(s.V, s.zs, s.ids, s.up)
        s.fit = cKDTree(fit) if len(fit) else None
        s.show = cKDTree(show) if len(show) else None
        s.heads, s.fails, s.self = [], [], []

    def xy(s, j, i):
        return s.x0 + i * s.px, s.y0 + j * s.px

    def surface(s, j, i, k):
        """Điểm và pháp tuyến của mặt dưới tại ô (j, i), lớp bắt đầu k."""
        q = j * s.V.shape[2] + i
        a, b = np.searchsorted(s.ids, q), np.searchsorted(s.ids, q, "right")
        r = [t for t in range(a, b) if s.up[t] > 0]
        t = min(r, key=lambda t: abs(s.zs[t] - k * DZ))
        return np.array([*s.xy(j, i), s.zs[t]]), s.N[s.ts[t]]

    def route(s, p, n):
        """Đường từ điểm chạm xuống đế: [điểm chạm, cuối đầu côn, (chỗ rẽ), chân] và cách tới đế, hoặc None."""
        best = None
        down = np.array([0, 0, -1.0])
        lo, hi = s.lo[:2] - 0.3, s.hi[:2] + 0.3                      # chân không ra xa hộp bao, để đế không chạm mảnh bên cạnh
        opts = [down]
        if n[2] < 0.3:
            for w in (1.0, 0.5):
                d = n * w + down * (1 - w)
                h = np.linalg.norm(d[:2])
                if h > 1e-6:
                    a = min(math.atan2(h, -d[2]) if d[2] < 0 else 9, math.radians(50))
                    opts.append(np.array([*(d[:2] / h * math.sin(a)), -math.cos(a)]))
        for a in np.arange(0, 2 * math.pi, math.pi / 6):
            opts.append(np.array([math.cos(a) * 0.6, math.sin(a) * 0.6, -0.8]))
        for c, d in enumerate(opts):
            for hl in (HEAD, 1.3):
                e = p + d * hl
                if not clear(s.V, p, e, s.x0, s.y0, s.px, 2, 0.75) or (e[:2] < lo).any() or (e[:2] > hi).any():
                    continue
                cost = max(0.0, 0.5 - float(-d @ n)) * 4 + (c > 2) * 1.0 + (hl < HEAD)
                foot = np.array([e[0], e[1], -LIFT])
                if clear(s.V, e, foot, s.x0, s.y0, s.px, 4, 0.0):
                    if best is None or cost < best[0]:
                        best = (cost, [p, e, foot])
                    break
                if best is not None and best[0] < 3:
                    continue
                for a in np.arange(0, 2 * math.pi, math.pi / 8):
                    v = np.array([math.cos(a), math.sin(a), -1.0])
                    for r in np.arange(0.6, min(14.0, e[2] + LIFT - 1.5), 0.6):
                        f = e + v * r
                        if (f[:2] < lo).any() or (f[:2] > hi).any() or not clear(s.V, e, f, s.x0, s.y0, s.px, 4, 0.6):
                            break
                        if clear(s.V, f, np.array([f[0], f[1], -LIFT]), s.x0, s.y0, s.px, 4, 0.0):
                            t = cost + 2 + r
                            if best is None or t < best[0]:
                                best = (t, [p, e, f, np.array([f[0], f[1], -LIFT])])
                            break
        return best

    def land(s, p, n):
        """Không xuống được đế: đứng tạm lên mặt trên của chính mảnh, nếu mặt đó không phải mặt ghép."""
        e = p + np.array([0, 0, -1.2])
        j, i = int(round((p[1] - s.y0) / s.px)), int(round((p[0] - s.x0) / s.px))
        k = int(p[2] / DZ) - 3
        while k >= 0 and not s.V[k, j, i] & 1:
            k -= 1
        if k < 0:                                                    # bên dưới trống tới đế: xuống thẳng, chịu sát mảnh hơn bình thường
            g = np.array([p[0], p[1], -LIFT])
            return ([p, e, g], False) if clear(s.V, p, g, s.x0, s.y0, s.px, 2, 0.75) else None
        q = np.array([p[0], p[1], (k + 0.5) * DZ])
        if p[2] - q[2] < 2.2 or s.fit is not None and s.fit.query(q)[0] < 0.8:
            return None
        f = q + np.array([0, 0, 1.0])
        return ([p, e, f, q], True) if clear(s.V, e, f, s.x0, s.y0, s.px, 2, 0.0) else None

    def post(s, j, i, zb, k):
        """Đảo mà mọi đường khác đều bí. Khe hẹp dưới 1,2 mm: trụ ngắn nối xuống mặt ngay dưới, tách khe thì gãy, để lại cũng không thấy.
        Khe rộng giữa hai mặt ghép: chân ngắn đứng lên mặt dưới, tính là chạm mặt ghép để người in gọt cả hai đầu."""
        T, _ = label(s.V[k] & 1, np.ones((3, 3)))
        L = np.argwhere(T == T[j, i])
        j, i = L[np.linalg.norm(L - L.mean(0), axis=1).argmin()]
        p, _ = s.surface(j, i, zb[j, i])
        b = zb[j, i] - 1
        while b >= 0 and not s.V[b, j, i] & 1:
            b -= 1
        q = np.array([p[0], p[1], b * DZ])
        if b < 0:
            return None
        fit, gap, path = s.fit is not None and s.fit.query([p, q])[0].min() < 0.55, p[2] - q[2], [p, q]
        if gap > 2.2:
            path = [p, p - [0, 0, 1.2], q + [0, 0, 1.0], q]
            if not clear(s.V, path[1], path[2], s.x0, s.y0, s.px, 2, 0.0):
                return None
        elif gap > 1.2 or fit:
            return None
        s.heads.append(dict(path=path, fit=bool(fit), show=False, inner=True, island=True))
        return j, i

    def place(s, j, i, c, zb, k, force):
        """Đặt một chân gần ô (j, i). Trả về ô đã đặt, hoặc None nếu nên chờ thêm."""
        r = int(REACH / s.px)
        a0, b0 = max(0, j - r), max(0, i - r)
        w = zb[a0:j + r + 1, b0:i + r + 1]
        J, I = np.nonzero((w >= 0) & (w >= k - 15))
        J, I = J + a0, I + b0
        T, _ = label(s.V[k] & 1, np.ones((3, 3)))
        o = T[J, I] == T[j, i]                                       # cùng một đảo ở lớp này, kẻo chân rơi vào nhánh bên cạnh
        J, I = J[o], I[o]
        d = np.hypot(J - j, I - i) * s.px
        o = d < (REACH if np.isfinite(c[j, i]) else 1.2)
        J, I, d = J[o], I[o], d[o]
        g = max(1, int(0.3 / s.px))
        o = ((J - j) % g == 0) & ((I - i) % g == 0)
        J, I, d = J[o], I[o], d[o]
        z = zb[J, I] * DZ
        X = np.c_[s.x0 + I * s.px, s.y0 + J * s.px, z]
        fit = s.fit.query(X)[0] < 0.55 if s.fit is not None else np.zeros(len(X), bool)
        show = s.show.query(X)[0] < 0.5 if s.show is not None else np.zeros(len(X), bool)
        if fit.all() and not force:
            return None
        m = int(0.35 / s.px)                                         # sát mép thì đầu chạm trượt ra ngoài
        cur = s.V[k]
        rim = np.array([not (cur[max(0, y - m):y + m + 1, max(0, x - m):x + m + 1] & 1).all() for y, x in zip(J, I)])
        if np.isfinite(c[j, i]):
            score = d + 100 * fit + 1.5 * show + 0.8 * rim
        else:                                                        # đảo: phải đỡ ngay điểm thấp nhất, kẻo vài lớp đầu trôi tự do
            score = d + 10 * (z - z.min()) + 1.5 * fit + 0.3 * show + 0.2 * rim
        tried = 0
        for q in np.argsort(score):
            if fit[q] and not force or tried > 80:
                break
            tried += 1
            p, n = s.surface(J[q], I[q], zb[J[q], I[q]])
            if any(np.linalg.norm(p - h["path"][0]) < (0.7 if np.isfinite(c[j, i]) else 0.45) for h in s.heads):      # đảo mới thì đầu cũ gần đó là của đảo khác
                continue
            b = s.route(p, n)
            path = (b[1], False) if b else s.land(p, n)
            if path:
                s.heads.append(dict(path=path[0], fit=bool(fit[q]), show=bool(show[q]), inner=path[1], island=not np.isfinite(c[j, i])))
                return J[q], I[q]
        return None

    def extra(s, want):
        """Mảnh nhỏ tự đứng được bằng một, hai chân nhưng dễ lật khi bóc lớp: thêm chân xa các chân đã có nhất, ở mặt dưới, không chạm mặt ghép."""
        q = np.flatnonzero((s.up > 0) & (s.N[s.ts][:, 2] < -0.3) & (s.zs < s.lo[2] + max(3.0, 0.5 * (s.hi[2] - s.lo[2]))))
        q = q[::max(1, len(q) // 6000)]
        X = np.c_[s.x0 + s.ids[q] % s.V.shape[2] * s.px, s.y0 + s.ids[q] // s.V.shape[2] * s.px, s.zs[q]]
        fit = s.fit.query(X)[0] < 0.55 if s.fit is not None else np.zeros(len(X), bool)
        for near, ok in ((0.9, ~fit), (0.7, fit | ~fit)):            # hết chỗ sạch mới chạm mặt ghép
            while len(s.heads) < want and ok.any():
                d = np.linalg.norm(X[:, None] - np.array([h["path"][0] for h in s.heads])[None], axis=2).min(1) * ok
                for k in np.argsort(-d)[:400:8]:
                    b = s.route(X[k], s.N[s.ts[q[k]]]) if d[k] > near else None
                    if b:
                        s.heads.append(dict(path=b[1], fit=bool(fit[k]), show=False, inner=False, island=False))
                        break
                else:
                    break

    def load(s):
        """Từng đảo ở từng lớp phải có đủ đầu chạm của chính nó: lực bóc tỉ lệ với tiết diện, đặt ở tâm tiết diện, chia cho các đầu như vật cứng đứng trên lò xo.
        Thiếu thì thêm đầu ở chỗ làm giảm lực nhiều nhất: mặt dưới sạch trước, rồi mặt ngoài, cùng lắm mới mặt ghép. Trả về mm² mỗi đầu và mm² ở đầu nặng nhất còn lại."""
        rng, T = np.random.default_rng(1), np.asarray(s.m.triangles, float)
        ar = trimesh.triangles.area(T) * (s.N[:, 2] < 0.25)
        t = rng.choice(len(T), int(np.clip(ar.sum() / 0.3, 300, 20000)), p=ar / ar.sum())
        u = rng.random((len(t), 2))
        u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u)
        X, N = T[t, 0] + u[:, :1] * (T[t, 1] - T[t, 0]) + u[:, 1:] * (T[t, 2] - T[t, 0]), s.N[t]
        rank = np.zeros(len(X), int)                                 # 0 sạch, 1 mặt ngoài, 2 mặt ghép
        if s.show is not None:
            rank[s.show.query(X)[0] < 0.5] = 1
        if s.fit is not None:
            rank[s.fit.query(X)[0] < 0.55] = 2
        cell = lambda P: (np.round((P[:, 1] - s.y0) / s.px).astype(int), np.round((P[:, 0] - s.x0) / s.px).astype(int))
        PJ, PI = cell(X)
        PK = np.clip(np.floor(X[:, 2] / DZ + 0.5).astype(int), 0, len(s.V) - 1)
        order, at = np.argsort(PK), 0
        near = sorted(((a, b) for a in range(-3, 4) for b in range(-3, 4)), key=lambda q: q[0] ** 2 + q[1] ** 2)

        def owner(L, j, i):
            o = np.zeros(len(j), int)
            for a, b in near:
                y, x = np.clip(j + a, 0, L.shape[0] - 1), np.clip(i + b, 0, L.shape[1] - 1)
                o = np.where(o, o, L[y, x])
            return o

        def peak(H, c, A):
            """Đầu nặng nhất (mm²); mỗi đầu là bốn điểm cách tâm ARM nên một đầu lẻ vẫn chống lật được chút ít."""
            Q = np.concatenate([H + [ARM, 0], H - [ARM, 0], H + [0, ARM], H - [0, ARM]])
            m = Q.mean(0)
            w = (Q - m) @ np.linalg.solve((Q - m).T @ (Q - m), c - m)
            return A * (1 / len(H) + 4 * w.max())

        P, avg, top = {}, 0.0, 0.0
        Lp, below = None, np.zeros(s.V.shape[1:], bool)
        for k in range(len(s.V)):
            L, n = label(s.V[k] & 1, np.ones((3, 3)))
            J, I = np.nonzero(L)
            l, C = L[J, I], {}
            for c in range(1, n + 1):
                C[c] = dict(H=set(), X=[], big=0.0, z0=k * DZ, off={})
            if Lp is not None and n:
                q = Lp[J, I]
                for t in np.unique(q[q > 0].astype(np.int64) * (n + 1) + l[q > 0]):
                    a, c = P[t // (n + 1)], C[t % (n + 1)]
                    c["H"], c["X"], c["big"], c["z0"] = c["H"] | a["H"], c["X"] + [x for x in a["X"] if not any(x is y for y in c["X"])], max(c["big"], a["big"]), min(c["z0"], a["z0"])
                    for r, v in a["off"].items():
                        c["off"][r] = max(v, c["off"].get(r, 0))
            for h, w in enumerate(s.heads):                          # đầu chạm vào sổ của đảo mà nó đỡ
                if "k" not in w and w["path"][0][2] <= k * DZ + 0.1 and n:
                    j, i = cell(w["path"][0][None])
                    c = int(owner(L, j, i)[0])
                    if c:
                        w["k"] = k
                        C[c]["H"].add(h)
            e = np.searchsorted(PK[order], k, "right")
            q, at = order[at:e], e
            if len(q) and n:
                o = owner(L, PJ[q], PI[q])
                for c in np.unique(o[o > 0]):
                    C[c]["X"] = C[c]["X"] + [q[o == c]]
            if n:
                U = L.copy()                                         # hốc kín quanh, đáy đã đặc: lúc bóc bị hút, tính như đặc
                O, m = label(binary_fill_holes(L > 0) & (L == 0))
                for a in range(1, m + 1):
                    o = O == a
                    if o.sum() * s.px ** 2 > 1 and below[o].all():
                        y, x = np.nonzero(o)
                        U[o] = L[y[0] - 1:y[0] + 2, x[0] - 1:x[0] + 2].max()
                y, x = np.nonzero(U)
                u = U[y, x]
                nu = np.maximum(1, np.bincount(u, minlength=n + 1))
                A = np.bincount(u, minlength=n + 1) * s.px ** 2
                cx, cy = s.x0 + np.bincount(u, x, n + 1) / nu * s.px, s.y0 + np.bincount(u, y, n + 1) / nu * s.px
            below |= L > 0
            for c in range(1, n + 1):
                w = C[c]
                w["big"] = max(w["big"], A[c])
                if not w["H"] or A[c] < 0.5:
                    continue
                g, z = np.array([cx[c], cy[c]]), k * DZ
                while True:
                    H = np.array([s.heads[h]["path"][0] for h in sorted(w["H"])])
                    p, r = peak(H[:, :2], g, A[c]), A[c] / len(H)
                    slim = w["big"] < 40 and z - H[:, 2].max() > SLIM
                    few = len(H) < 3 and z - w["z0"] > 5 and A[c] > 1.5
                    why = "p" if p > PEAK else "r" if r > LOAD else "n" if few else "s" if slim else ""
                    if not why or w["off"].get(why, 0) > (z if why in "ns" else max(p, r)):
                        break
                    Y = np.concatenate(w["X"]) if w["X"] else np.zeros(0, int)
                    Y = Y[X[Y, 2] <= z]
                    if slim and why == "s":
                        Y = Y[X[Y, 2] > H[:, 2].max() + SLIM / 2]
                    if len(Y):
                        Y = Y[np.linalg.norm(X[Y][:, None] - H[None], axis=2).min(1) > (1.2 if why != "n" else 0.9)]
                    add = None
                    for most in (0, 1, 2):
                        if most == 2 and max(p / PEAK, r / LOAD) < 1.5 and why in "pr":
                            break
                        Z = Y[rank[Y] == most]
                        Z = Z[::max(1, len(Z) // 150)]
                        if not len(Z):
                            continue
                        f = np.array([peak(np.r_[H[:, :2], X[y][None, :2]], g, A[c]) for y in Z])
                        if why == "s":
                            f = -X[Z, 2]
                        elif why in "rn":                            # đủ lực rồi, chỉ thiếu số đầu: rải xa nhau
                            f = f - 2 * np.linalg.norm(X[Z][:, None] - H[None], axis=2).min(1)
                        for y in np.argsort(f)[:40]:
                            if why == "p" and f[y] > 0.93 * p:
                                break
                            b = s.route(X[Z[y]], N[Z[y]])
                            if b:
                                add = dict(path=b[1], fit=most == 2, show=most == 1, inner=False, island=False, k=k)
                                break
                        if add:
                            break
                    if not add:                                      # hết chỗ: chỉ thử lại khi nặng thêm một phần tư
                        w["off"][why] = z + 3 if why in "ns" else 1.25 * max(p, r)
                        break
                    w["H"].add(len(s.heads))
                    s.heads.append(add)
                avg, top = max(avg, r), max(top, p)
            P, Lp = C, L
        return round(float(avg), 1), round(float(top), 1)

    def joins(s, c, j, i, k, most):
        """Đảo thấp: trong 0,5 mm kể từ đáy nó dính vào phần đã được đỡ (trần lỗ, ngạnh chốt). Đặt chân trong lỗ thì không gọt được, nên để tự dính."""
        for q in range(k, min(k + 4, len(s.V))):
            L, _ = label(s.V[q] & 1, np.ones((3, 3)))
            me = L == L[j, i]
            if q > k and L[j, i] and np.isfinite(c[me & (s.V[k] & 1 > 0)]).any():
                return True
            if me.sum() * s.px ** 2 > most:                          # tính cả phần nó lớn thêm trong lúc còn trôi
                return False
        return False

    def run(s, reach, must=()):
        nz, ny, nx = s.V.shape
        c, zb = np.full((ny, nx), np.inf, np.float32), np.full((ny, nx), -1, np.int32)
        r1, r2 = NEAR_HEAD / s.px, NEAR_LEG / s.px
        prev = np.zeros((ny, nx), np.uint8)
        s.heads, s.fails, s.self, s.far, area = [], [], [], 0.0, 0.0
        for k in range(nz):
            cur = s.V[k]
            if not cur.any():
                prev = cur
                continue
            new, J, I = grow(c, zb, cur, prev, k)
            prev = cur
            if new and len(J):
                relax(c, cur, J, I, s.px)
            for x, y, z in must:
                if k == math.ceil(z / DZ - 1e-6):
                    h = s.place(round((s.lo[1] + y - s.y0) / s.px), round((s.lo[0] + x - s.x0) / s.px), c, zb, k, True)
                    q = s.heads[-1]["path"][0] - s.lo if h else np.full(3, np.inf)
                    assert np.linalg.norm(q - (x, y, z)) < 1.5, ("MUST không còn đúng chỗ, mảnh đã đổi hướng hoặc đổi hình", x, y, z, q)
                    c[h] = 0.0
                    relax(c, cur, np.array([h[0]]), np.array([h[1]]), s.px)
            ask = np.zeros((ny, nx), bool)                           # mặt ghép đã hỏi ở lớp này mà chưa đáng đặt
            while True:
                v = np.where(cur & 1, c, -1)
                isl = np.isinf(v)
                if isl.any():                                        # đảo to thì đỡ ngay; đảo nhỏ còn rời sau hai bước mới tính
                    T, _ = label(isl, np.ones((3, 3)))
                    isl &= (np.bincount(T.ravel())[T] * s.px ** 2 >= SMALL) | (zb <= k - 2)
                if isl.any():
                    L = np.argwhere(isl)
                    z = zb[L[:, 0], L[:, 1]]
                    L = L[z == z.min()]
                    j, i = L[np.linalg.norm(L - L.mean(0), axis=1).argmin()]
                    force = True
                else:
                    v[np.isinf(v) | ask & (v <= FORCE)] = -1
                    j, i = np.unravel_index(v.argmax(), v.shape)
                    if v[j, i] <= reach:
                        break
                    force = v[j, i] > FORCE
                n = len(s.heads)
                h = s.place(j, i, c, zb, k, force)
                if isl.any() and (h is None or s.heads[-1]["fit"]) and s.joins(c, j, i, k, 0.6 * STUCK if h is None else SMALL):
                    del s.heads[n:]
                    s.self.append([round(float(t), 2) for t in (*s.xy(j, i), k * DZ)])
                    h = (j, i)
                if h is None and isl.any():
                    h = s.post(j, i, zb, k)
                if h is None:
                    if force:
                        s.fails.append([round(float(t), 1) for t in (*s.xy(j, i), k * DZ)] + ["đảo" if isl.any() else "vươn"])
                        h = (j, i)
                    else:                                            # mặt ghép: chờ tới FORCE
                        ask[max(0, j - 5):j + 6, max(0, i - 5):i + 6] = True
                        continue
                c[h] = 0.0
                if not cur[h] & 1:
                    c[j, i] = 0.0
                    h = (j, i)
                relax(c, cur, np.array([h[0]]), np.array([h[1]]), s.px)
            area = max(area, float((cur & 1).sum()) * s.px ** 2)
            q = c[cur & 1 > 0]
            s.far = max(s.far, float(np.where(np.isinf(q), 0, q).max()))
            widen(cur, r1, r2)
        return area


def seg(a, b, ra, rb, n=10):
    """Khối côn cụt nối hai điểm, hai đầu là vòng tròn n cạnh."""
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, [1.0, 0, 0] if abs(d[0]) < 0.9 else [0, 1.0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(d, u)
    t = np.arange(n) * 2 * math.pi / n
    ring = np.outer(np.cos(t), u) + np.outer(np.sin(t), v)
    return m3.Manifold.hull_points(np.concatenate([a + ring * ra, b + ring * rb]).tolist())


def ball(p, r):
    return m3.Manifold.sphere(r, 10).translate(p.tolist())


def build(s):
    """Dựng khối giá đỡ và đế từ các đường đã tìm."""
    from shapely.geometry import MultiPoint, box
    G, legs = [], []
    F = np.array([h["path"][-1][:2] for h in s.heads if not h["inner"]]).reshape(-1, 2)
    for h in s.heads:
        q = h["path"]
        if len(q) == 2:
            G.append(seg(q[0] + [0, 0, SINK], q[1] - [0, 0, SINK], TIP_FIT, TIP))
            continue
        top = q[1][2] + LIFT
        r = 0.5 if top < 20 else 0.6 if top < 45 else 0.75
        if top > 25 and not h["inner"] and (np.linalg.norm(F - q[-1][:2], axis=1) < 9.0).sum() < 2:
            o = np.array([(1.4 * math.cos(t), 1.4 * math.sin(t), 0) for t in np.arange(0, 2 * math.pi, math.pi / 4)])
            if all(clear(s.V, q[-2] + v, q[-1] + v, s.x0, s.y0, s.px, 1, 0.0) for v in o):
                r = max(r, min(1.1, top / 45))                       # chân cao đứng một mình, không có chân gần để giằng: làm to hơn nếu không chạm mảnh
        t = TIP_FIT if h["fit"] else TIP
        d = (q[1] - q[0]) / np.linalg.norm(q[1] - q[0])
        n = min(r, 0.4)                                              # cổ chân sát mảnh: nhỏ, kẻo dính vào trần cong
        G += [seg(q[0] - d * SINK, q[1], t, n), ball(q[1], n)]
        if h["inner"]:
            G += [seg(q[1], q[2], n, r), ball(q[2], r), seg(q[2], q[3] - [0, 0, SINK], r, TIP)]
            continue
        h = q[2] - q[1]
        e = q[1] + h * min(1.0, 3.0 / np.linalg.norm(h))
        G += [seg(q[1], e, n, r), ball(e, r)]
        for a, b in zip([e, *q[2:-1]], q[2:]):
            if np.linalg.norm(b - a) > 1e-6:
                G += [seg(a, b, r, r), ball(a, r)]
        f = q[-1]
        G.append(seg(f + [0, 0, 1.6], f, r, r + 0.6))
        legs.append((f[0], f[1], q[-2][2], r))
    if not legs:
        return None, 0
    X = np.array([l[:2] for l in legs])
    braces = 0
    if len(X) > 1:
        tr = cKDTree(X)
        near = [len(t) for t in tr.query_ball_point(X, 9.0)]         # kể cả chính nó: 1 là đứng lẻ, được giằng xa tới 16 mm
        for a, b in sorted(tr.query_pairs(16.0), key=lambda t: np.linalg.norm(X[t[0]] - X[t[1]])):
            d = float(np.linalg.norm(X[a] - X[b]))
            top = min(legs[a][2], legs[b][2]) - 0.5
            if d < 1.6 or d > 9.0 and (top < 25 or min(near[a], near[b]) > 1) or len([1 for c in tr.query_ball_point((X[a] + X[b]) / 2, d / 2 * 0.95) if c not in (a, b)]):
                continue                                             # có chân khác nằm giữa hai chân này
            z, flip = -LIFT + 2.5, False
            while z + d < top:
                p, q = np.array([*X[a], z]), np.array([*X[b], z + d])
                if flip:
                    p, q = np.array([*X[a], z + d]), np.array([*X[b], z])
                if clear(s.V, p, q, s.x0, s.y0, s.px, 4, 0.0) and clear(s.V, q, p, s.x0, s.y0, s.px, 4, 0.0):
                    G.append(seg(p, q, 0.35, 0.35, 8))
                    braces += 1
                z, flip = z + max(d, 7.0), not flip
    lim = box(*(s.lo[:2] - 1.6), *(s.hi[:2] + 1.6))
    foot = MultiPoint(X).buffer(4.0).buffer(-2.0).intersection(lim)
    for g in getattr(foot, "geoms", [foot]):
        top, bot = np.array(g.exterior.coords)[:-1], np.array(g.buffer(-0.8).exterior.coords if g.buffer(-0.8).geom_type == "Polygon" and not g.buffer(-0.8).is_empty else g.exterior.coords)[:-1]
        cs = lambda q: m3.CrossSection([q if (q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)).sum() > 0 else q[::-1]])
        G.append(cs(top).extrude(PAD - 0.5).translate((0, 0, -LIFT - PAD + 0.6)))
        G.append(cs(bot).extrude(0.7).translate((0, 0, -LIFT - PAD)))   # mép dưới thụt vào để luồn dao cạy
    if getattr(foot, "geom_type", "") == "MultiPolygon":            # nhiều đế rời: nối bằng thanh mỏng cho mảnh gỡ ra nguyên khối
        c = [np.array(g.centroid.coords[0]) for g in foot.geoms]
        for k in range(1, len(c)):
            o = min(range(k), key=lambda t: np.linalg.norm(c[t] - c[k]))
            a, b = c[o], c[k]
            u = (b - a) / np.linalg.norm(b - a)
            w = np.array([-u[1], u[0]]) * 1.2
            G.append(m3.CrossSection([np.array([a - w, b - w, b + w, a + w])]).extrude(PAD).translate((0, 0, -LIFT - PAD)))
    return m3.Manifold.batch_boolean(G, m3.OpType.Add), braces


# ---------- mặt ghép và mặt ngoài, trong hệ lắp ráp (cùng phép đo với orient.py) ----------
def faces():
    f = CACHE / f"faces-{orient.key()}.npz"
    if f.exists():
        return np.load(f)
    rng, S = np.random.default_rng(1), {}
    M = {n: P.mesh(n) for n in P.MAN}
    S = {n: orient.samples(m, rng) for n, m in M.items()}
    L = list(S)
    X, N, I = np.concatenate([S[n][0] for n in L]), np.concatenate([S[n][1] for n in L]), np.concatenate([np.full(len(S[n][0]), i) for i, n in enumerate(L)])
    g = (X[:, 0] > -40) & np.array([P.MAN[n]["copies"] == 2 for n in L])[I]
    X, N, I = np.concatenate([X, X[g] * [-1, 1, 1]]), np.concatenate([N, N[g] * [-1, 1, 1]]), np.concatenate([I, I[g] + 1000])
    tree, o = cKDTree(X), {}
    for i, n in enumerate(L):
        if n not in P.PRINT:
            continue
        p, q = S[n]
        d, j = tree.query(p, 24, distance_upper_bound=0.75, workers=2)
        ok = np.isfinite(d)
        j = np.where(ok, j, 0)
        gap = ((X[j] - p[:, None]) * q[:, None]).sum(-1)
        mate = (ok & (I[j] != i) & (np.abs(gap) < orient.NEAR) & ((N[j] * q[:, None]).sum(-1) < -0.6)).any(1)
        o[n + "|fit"] = p[mate]
        if P.group(n) in "GH":
            c0, a = orient.inner_axis(n, p.mean(0))
            v = p - c0
            v = v - np.outer(v @ a, a) / (a @ a)
            o[n + "|show"] = p[((q * v).sum(1) > 0.25 * np.linalg.norm(v, axis=1)) & ~mate]
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, **o)
    return np.load(f)


def move(a, b, mirror=False):
    M, _, c = trimesh.registration.procrustes(a.reshape(-1, 3), b.reshape(-1, 3), reflection=mirror, scale=False)
    return M, float(np.abs(trimesh.transform_points(a.reshape(-1, 3), M) - b.reshape(-1, 3)).max())


def jobs():
    """Mọi mảnh trên các bàn được phép in: [(bàn, mã, khối, tam giác trên bàn, khoá mảnh gốc)]. Mảnh trái và phải dùng chung một bộ giá đỡ, lật gương."""
    info, C = json.loads((P.OUT / "print/plates.json").read_text(encoding="utf-8")), P.codes()
    who = {c: (n, s) for n, q in C.items() for s, c in q.items()}
    with open(P.OUT / "print/test-pieces/test-pieces.csv", encoding="utf-8-sig", newline="") as f:
        T = {r["ma"]: r for r in csv.DictReader(f)}
    o = []
    for i in info["in_truoc"] + [b for b in info["ban"] if "servo" not in b["ban"]]:
        t = "in-thu" in i["ban"]
        tri, k = trimesh.load(P.OUT / "print" / ("test-pieces" if t else "plates") / f"{i['ban']}.stl", process=False).triangles, 0
        for c in i["manh"]:
            f = P.OUT / (f"print/test-pieces/stl/{c}_{T[c]['tep']}.stl" if t else f"print/stl/{c}_{who[c][0]}_{who[c][1]}.stl")
            n = (f.stat().st_size - 84) // 50
            o.append(dict(ban=i["ban"], ma=c, khoi=T[c]["khoi"] or None if t else who[c][0], ben="M" if t else who[c][1], tri=np.array(tri[k:k + n]), tep=f, goc=c if t else who[c][0]))
            k += n
        assert k == len(tri), i["ban"]
    return o


def solid(m):
    return m3.Manifold(m3.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def one(a):
    """Tính giá đỡ cho một mảnh gốc; nhớ kết quả theo nội dung."""
    key, tri, fit, show, src = a
    src = hashlib.sha256(tri.tobytes() + fit.tobytes() + show.tobytes() + src.encode()).hexdigest()[:16]
    f = CACHE / f"{key}-{src}.npz"
    if f.exists():
        z = np.load(f)
        return key, z["v"], z["f"], json.loads(str(z["h"]))
    m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange(len(tri) * 3).reshape(-1, 3), process=False)
    for reach in (REACH, 2.2, 1.6):
        s = Piece(m, fit, show)
        area = s.run(reach, MUST.get(key, ()))
        if len(s.heads) >= max(3, area / 45):                        # đủ đầu chạm để giữ tiết diện lớn nhất khi bóc lớp
            break
    if s.heads:
        s.extra(3)
    load, top = s.load() if s.heads else (0.0, 0.0)
    g, braces = build(s)
    if g is None:
        return key, np.zeros((0, 3)), np.zeros((0, 3), int), dict(heads=0, fails=s.fails, area=area)
    q = g.to_mesh()
    v, fc = np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts)
    rep = dict(heads=len(s.heads), fit=sum(h["fit"] for h in s.heads), fit_dao=sum(h["fit"] and h["island"] for h in s.heads), show=sum(h["show"] for h in s.heads), inner=sum(h["inner"] for h in s.heads), tu_dinh=len(s.self), fails=s.fails, area=round(area, 1), load=load, top=top, reach=reach, vuon=round(s.far, 2), braces=braces, px=s.px,
               fit_at=[h["path"][0].round(2).tolist() for h in s.heads if h["fit"]], tips=[h["path"][0].round(3).tolist() for h in s.heads], cm3=round(g.volume() / 1000, 3))
    np.savez_compressed(f, v=v, f=fc, h=json.dumps(rep))
    return key, v, fc, rep


def tasks(J):
    F, o = faces(), {}
    poses = json.loads((P.CACHE / "test-poses.json").read_text(encoding="utf-8"))
    for j in J:
        if j["goc"] in o or j["ben"] == "R" and any(q["goc"] == j["goc"] and q["ben"] != "R" for q in J):
            continue
        fit = show = np.zeros((0, 3))
        if j["khoi"]:
            if j["goc"] == j["khoi"]:
                M, e = move(np.asarray(trimesh.load(j["tep"], process=False).triangles), j["tri"])
                assert e < 2e-3 and j["ben"] != "R", j["ma"]
            else:                                                    # mảnh thử: một phần của khối, chỗ của nó do make_print.py ghi lại
                X, e = move(np.asarray(trimesh.load(j["tep"], process=False).triangles), j["tri"])
                M = X @ np.linalg.inv(np.array(poses[j["ma"]]))
                q = trimesh.Trimesh(j["tri"].reshape(-1, 3), np.arange(len(j["tri"]) * 3).reshape(-1, 3))
                q.merge_vertices()
                v = q.volume
                q.apply_transform(np.linalg.inv(M))
                assert e < 2e-3 and (solid(q) - solid(P.mesh(j["khoi"]))).volume() < 0.005 * v, j["ma"]
            fit = trimesh.transform_points(F[j["khoi"] + "|fit"], M)
            show = trimesh.transform_points(F[j["khoi"] + "|show"], M) if j["khoi"] + "|show" in F else show
            lo, hi = j["tri"].reshape(-1, 3).min(0) - 0.3, j["tri"].reshape(-1, 3).max(0) + 0.3
            fit, show = (q[((q > lo) & (q < hi)).all(1)] for q in (fit, show))
        o[j["goc"]] = (j["goc"], j["tri"], fit, show, j["ma"])
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    J = jobs()
    if a.only:
        J = [j for j in J if j["ma"] in a.only.split(",")]
    CACHE.mkdir(parents=True, exist_ok=True)
    T, R = tasks(J), {}
    sys.path.insert(0, __file__.replace("supports.py", "").rstrip("/\\"))      # tiến trình con phải thấy parts.py của thư mục này trước tools/legs
    with ProcessPoolExecutor(a.jobs) as ex:
        for key, v, f, rep in ex.map(one, [(*t[:4], SRC) for t in sorted(T.values(), key=lambda t: -len(t[1]))]):
            R[key] = (v, f, rep)
            print(f"{T[key][4]:5} {key:26}", {k: v for k, v in rep.items() if k not in ("fit_at", "tips")}, flush=True)
    out = CACHE / "only" if a.only else OUT
    out.mkdir(parents=True, exist_ok=True)
    plates, rows = {}, []
    base = {j["goc"]: j["tri"] for j in J if j["ma"] == T[j["goc"]][4]}
    for j in J:
        v, f, rep = R[j["goc"]]
        X, e = move(base[j["goc"]], j["tri"])
        if e > 2e-3:                                                 # bên kia: lật gương, thứ tự đỉnh trong tam giác bị đảo
            X, e = move(base[j["goc"]][:, ::-1], j["tri"], True)
        assert e < 3e-3, (j["ma"], e)
        m = trimesh.Trimesh(j["tri"].reshape(-1, 3), np.arange(len(j["tri"]) * 3).reshape(-1, 3), process=False)
        m.merge_vertices()
        body = solid(m)
        t = trimesh.Trimesh(v, f, process=False)
        t.apply_transform(X)
        g = body + solid(t)
        lost = (body - g).volume()
        n = len([q for q in g.decompose() if q.volume() > 0.01])
        plates.setdefault(j["ban"], []).append(g.translate((0, 0, LIFT + PAD)))
        rows.append(dict(ma=j["ma"], ban=j["ban"], khoi=j["khoi"] or j["tep"].stem, chan=rep["heads"], chan_tren_mat_ghep=rep.get("fit", 0), chan_tren_mat_ngoai=rep.get("show", 0), chan_dung_tren_manh=rep.get("inner", 0), dao_tu_dinh=rep.get("tu_dinh", 0), cho_chua_do=len(rep["fails"]),
                         tiet_dien_lon_nhat_mm2=rep["area"], mm2_moi_chan=rep.get("load", 0), mm2_dau_nang_nhat=rep.get("top", 0), vuon_xa_nhat_mm=rep.get("vuon", 99), gia_do_cm3=rep.get("cm3", 0), khoi_roi=n, mat_hinh_mm3=round(lost, 4), dat=n == 1 and lost < 1e-3 and not rep["fails"] and rep.get("vuon", 99) <= FORCE))
    for b, L in plates.items():
        g = m3.Manifold.batch_boolean(L, m3.OpType.Add)
        q = g.to_mesh()
        m = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
        m.export(out / f"{b}-co-gia-do.stl")
        print(b, len(L), "mảnh", m.extents.round(1), f"{g.volume() / 1000:.1f} cm³", [r["ma"] for r in rows if r["ban"] == b and not r["dat"]], flush=True)
    with open(out / "supports.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "mảnh,", sum(r["chan"] for r in rows), "chân; chạm mặt ghép", sum(r["chan_tren_mat_ghep"] for r in rows), "· chưa đạt:", [r["ma"] for r in rows if not r["dat"]])


if __name__ == "__main__":
    main()

"""Bộ hiệu ứng hình chạy GPU (torch), làm việc trong ánh sáng tuyến tính HDR. Ảnh là tensor (3, H, W); toạ độ u, v trong 0..1, gốc trên trái.

Dùng: import fx sau khi source docs/vipla/tools/postfx/env.sh. Mỗi hàm độc lập, cùng tham số và hạt giống thì ra cùng kết quả."""
import functools
import json
import math
import pathlib
import subprocess

import numpy as np
import torch
import torch.nn.functional as F

DEV = "cuda"
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
smooth = lambda x: (lambda u: u * u * (3 - 2 * u))(clamp(x))
col = lambda c: torch.tensor(c, device=DEV, dtype=torch.float32).view(3, 1, 1)


@functools.lru_cache(8)
def mesh(H, W):
    """Lưới điểm ảnh: x, y theo đơn vị chiều cao khung, để hình tròn không bị méo."""
    y, x = torch.meshgrid((torch.arange(H, device=DEV) + 0.5) / H, (torch.arange(W, device=DEV) + 0.5) / H, indexing="ij")
    return x, y


def luma(x):
    return (x * col((0.2126, 0.7152, 0.0722))).sum(0, keepdim=True)


def sample(x, u, v, mode="border"):
    """Lấy mẫu ảnh x tại toạ độ u, v (0..1)."""
    g = torch.stack([u * 2 - 1, v * 2 - 1], -1)[None]
    return F.grid_sample(x[None], g, mode="bilinear", padding_mode=mode, align_corners=False)[0]


def resize(x, H, W, mode="bilinear"):
    return F.interpolate(x[None], (H, W), mode=mode, align_corners=False, antialias=x.shape[-1] > W)[0]


def gauss(x, s):
    """Nhoè Gauss tách trục; bán kính lớn thì hạ độ phân giải trước."""
    if s > 12:
        k = 2 ** int(math.log2(s / 6))
        H, W = x.shape[-2:]
        return resize(gauss(resize(x, max(4, H // k), max(4, W // k)), s / k), H, W, "bicubic").clamp_min(0)
    n = max(1, int(3 * s + 0.5))
    t = torch.arange(-n, n + 1, device=DEV, dtype=x.dtype)
    w = torch.exp(-t * t / (2 * s * s))
    w = (w / w.sum()).view(1, 1, 1, -1)
    y = x[:, None]
    y = F.conv2d(F.pad(y, (n, n, 0, 0), mode="replicate"), w)
    return F.conv2d(F.pad(y, (0, 0, n, n), mode="replicate"), w.transpose(2, 3))[:, 0]


# ------------------------------------------------------------------ quang học ống kính
def bright(x, thr, knee=0.5, cap=40.0):
    """Tách vùng sáng, ngưỡng mềm; cap chặn đốm cháy."""
    l = luma(x)
    w = ((l - thr) / knee).clamp(0, 1) ** 2 * (l - thr).clamp_min(0) / l.clamp_min(1e-4)
    return (x * w).clamp_max(cap)


def bloom(x, thr=1.0, gain=0.10, levels=7, spread=0.75, tint=(1, 1, 1)):
    """Quầng sáng nhiều tầng: hạ dần độ phân giải rồi cộng ngược lên, tầng xa yếu dần theo spread."""
    P, y = [], bright(x, thr)
    for _ in range(levels):
        y = F.avg_pool2d(F.pad(y[None], (1, 1, 1, 1), mode="replicate"), 4, 2)[0]
        P.append(y)
    acc = P[-1]
    for y in reversed(P[:-1]):
        acc = y + spread * gauss(resize(acc, *y.shape[-2:]), 0.8)
    return gain * resize(acc, *x.shape[-2:]) * col(tint)


def streak(x, thr=3.0, gain=0.10, length=0.35, tint=(0.35, 0.65, 1.0), angle=0.0):
    """Vệt ngang kiểu ống kính anamorphic."""
    H, W = x.shape[-2:]
    y = resize(bright(x, thr), H // 4, W // 4)
    if angle:
        y = rotate(y, angle)
    n = int(length * W / 4)
    t = torch.arange(-n, n + 1, device=DEV, dtype=x.dtype)
    w = torch.exp(-t.abs() / (n / 4.5))
    w = (w / w.sum()).view(1, 1, 1, -1)
    y = F.conv2d(F.pad(y[:, None], (n, n, 0, 0)), w)[:, 0]
    if angle:
        y = rotate(y, -angle)
    return gain * n / 4 * resize(y, H, W) * col(tint)


def rotate(x, deg):
    H, W = x.shape[-2:]
    X, Y = mesh(H, W)
    a, cx = math.radians(deg), W / H / 2
    dx, dy = X - cx, Y - 0.5
    return sample(x, (cx + dx * math.cos(a) - dy * math.sin(a)) * H / W, 0.5 + dx * math.sin(a) + dy * math.cos(a), "zeros")


def rays(x, c, thr=1.0, gain=0.5, reach=0.6, steps=6, tint=(1, 1, 1)):
    """Tia sáng toả từ điểm c: nhoè xuyên tâm luỹ thừa hai, mỗi lượt nhân đôi số mẫu."""
    H, W = x.shape[-2:]
    y = resize(bright(x, thr), H // 2, W // 2)
    h, w = y.shape[-2:]
    U, V = mesh(h, w)
    U = U * h / w
    for i in range(steps):
        k = 1 - reach / 2 ** (steps - i)
        y = 0.5 * (y + (0.94 ** (2 ** i / 4)) * sample(y, c[0] + (U - c[0]) * k, c[1] + (V - c[1]) * k, "zeros"))
    return gain * resize(y, H, W) * col(tint)


def ghosts(x, thr=4.0, gain=0.03):
    """Bóng ma ống kính: vùng cháy lật qua tâm khung, thu phóng, tách màu."""
    H, W = x.shape[-2:]
    y = gauss(resize(bright(x, thr, cap=20), H // 4, W // 4), 3)
    h, w = y.shape[-2:]
    U, V = mesh(h, w)
    U = U * h / w
    out = torch.zeros_like(y)
    for k, g, c in ((-0.55, 1.0, (0.5, 0.8, 1.0)), (-1.25, 0.6, (1.0, 0.6, 0.3)), (-0.28, 0.8, (0.4, 1.0, 0.8)), (0.45, 0.5, (0.8, 0.5, 1.0))):
        s = [sample(y[i:i + 1], 0.5 + (U - 0.5) / (k * (1 + 0.03 * (i - 1))), 0.5 + (V - 0.5) / (k * (1 + 0.03 * (i - 1))), "zeros") for i in range(3)]
        out += g * torch.cat(s) * col(c)
    r = ((U - 0.5) ** 2 + (V - 0.5) ** 2).sqrt()
    return gain * resize(gauss(out * (1 - (r / 0.75) ** 2).clamp(0, 1), 2), H, W)


@functools.lru_cache(4)
def dirt(H, W, seed=3):
    """Bụi bẩn trên mặt kính: chỉ hiện khi có quầng sáng mạnh nhân vào."""
    r = np.random.default_rng(seed)
    X, Y = mesh(H // 2, W // 2)
    d = 0.35 * fbm(H // 2, W // 2, 5, seed)[0].clamp(0, 1)
    for _ in range(150):
        cx, cy, q = r.uniform(0, W / H), r.uniform(0, 1), r.uniform(0.003, 0.03) * r.uniform(0.3, 1)
        d += r.uniform(0.1, 0.6) * torch.sigmoid((q - ((X - cx) ** 2 + (Y - cy) ** 2).sqrt()) * 900)
    return resize(d[None], H, W).clamp(0, 1.5)


# ------------------------------------------------------------------ nhiễu
def vnoise(x, y, seed):
    """Nhiễu giá trị mượt tại toạ độ bất kỳ (băm số nguyên, không cần bảng)."""
    xi, yi = x.floor(), y.floor()
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * fx * (fx * (6 * fx - 15) + 10), fy * fy * fy * (fy * (6 * fy - 15) + 10)

    def h(a, b):
        n = (a.long() * 374761393 + b.long() * 668265263 + seed * 1274126177) & 0x7FFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFFF).float() / 0xFFFFF
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(H, W, freq, seed, octaves=5, ox=0.0, oy=0.0):
    X, Y = mesh(H, W)
    s, a = 0, 0.5
    for o in range(octaves):
        s = s + a * vnoise(X * freq * 2 ** o + ox * 2 ** o + 100, Y * freq * 2 ** o + oy * 2 ** o + 100, seed + o)
        a *= 0.5
    return s[None]


def curl(x, y, freq, t, seed, eps=0.01):
    """Trường gió xoáy không nén: đạo hàm chéo của nhiễu."""
    n = lambda a, b: vnoise(a * freq + 50 + t, b * freq + 50 - 0.7 * t, seed) + 0.5 * vnoise(a * freq * 2.1 + 90 - t, b * freq * 2.1 + 90, seed + 1)
    return (n(x, y + eps) - n(x, y - eps)) / (2 * eps * freq), -(n(x + eps, y) - n(x - eps, y)) / (2 * eps * freq)


# ------------------------------------------------------------------ bẻ hình
def shock(x, c, r, width=0.10, amp=0.03, disp=0.35):
    """Sóng xung kích khúc xạ: vành bán kính r đẩy ảnh ra ngoài, ba màu lệch nhau theo disp. Đơn vị: chiều cao khung."""
    H, W = x.shape[-2:]
    X, Y = mesh(H, W)
    dx, dy = X - c[0] * W / H, Y - c[1]
    d = (dx * dx + dy * dy).sqrt().clamp_min(1e-4)
    q = (d - r) / width
    m = amp * torch.exp(-q * q * 4) * (1 - 0.8 * q)
    out = []
    for i in range(3):
        k = m * (1 + disp * (i - 1))
        out.append(sample(x[i:i + 1], (X - dx / d * k) * H / W, Y - dy / d * k))
    return torch.cat(out)


def aberrate(x, amt, c=(0.5, 0.5)):
    """Lệch màu xuyên tâm, mạnh dần ra mép."""
    if amt < 1e-5:
        return x
    H, W = x.shape[-2:]
    X, Y = mesh(H, W)
    U = X * H / W
    return torch.cat([sample(x[i:i + 1], c[0] + (U - c[0]) * (1 + amt * (i - 1)), c[1] + (Y - c[1]) * (1 + amt * (i - 1))) for i in range(3)])


def glitch(x, amt, seed, scan=0.25):
    """Nhiễu hình chiếu: lát ngang trượt ngẫu nhiên, tách đỏ – lam, vằn quét."""
    if amt <= 0:
        return x
    H, W = x.shape[-2:]
    r = np.random.default_rng(seed)
    off, y = np.zeros(H, np.float32), 0
    while y < H:
        h = int(r.choice([6, 14, 30, 80, 160]) * r.uniform(0.5, 1.5)) + 1
        if r.random() < 0.45:
            off[y:y + h] = r.normal(0, 0.028)
        y += h
    X, Y = mesh(H, W)
    o = torch.from_numpy(off).to(DEV)[:, None] * amt
    U = X * H / W
    y = torch.cat([sample(x[i:i + 1], U + o * (1 + 0.5 * (i - 1)) + 0.004 * amt * (i - 1), Y) for i in range(3)])
    s = 1 - scan * amt * (0.5 + 0.5 * torch.sin(Y * H * math.pi / 2))
    return y * s * (1 + amt * 0.35 * r.uniform(-1, 1))


# ------------------------------------------------------------------ vật phát sáng (cộng vào ảnh)
def bolt(H, W, p0, p1, seed, core=0.0016, jag=0.16, forks=2, tint=(0.35, 0.65, 1.0), gain=6.0):
    """Tia điện giữa hai điểm: đường gãy chia đôi nhiều lần, tính khoảng cách tới đoạn thẳng, sáng theo 1/d²."""
    r = np.random.default_rng(seed)
    A = np.array([W / H, 1.0])
    p0, p1 = np.array(p0) * A, np.array(p1) * A

    def path(a, b, j, n=6):
        P = np.array([a, b])
        L = np.linalg.norm(b - a)
        for k in range(n):
            m = (P[1:] + P[:-1]) / 2
            d = P[1:] - P[:-1]
            nrm = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
            m = m + nrm * r.normal(0, j * L * 0.55 ** k, len(m))[:, None]
            Q = np.empty((len(P) + len(m), 2))
            Q[0::2], Q[1::2] = P, m
            P = Q
        return P
    main = path(p0, p1, jag)
    L = [(main, 1.0)]
    for _ in range(forks):
        i = r.integers(8, len(main) - 12)
        d = main[min(i + 10, len(main) - 1)] - main[i]
        a = r.normal(0, 0.8)
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        L.append((path(main[i], main[i] + R @ d * r.uniform(1.0, 2.6), jag, 4), 0.45))
    h, w = H // 2, W // 2
    X, Y = mesh(h, w)
    out = torch.zeros(h, w, device=DEV)
    for P, g in L:
        S = torch.tensor(np.c_[P[:-1], P[1:]], device=DEV, dtype=torch.float32)
        lo, hi = P.min(0) - 0.12, P.max(0) + 0.12
        x0, x1, y0, y1 = (int(clamp(q, 0, m)) for q, m in ((lo[0] * h, w), (hi[0] * h, w), (lo[1] * h, h), (hi[1] * h, h)))
        if x1 - x0 < 2 or y1 - y0 < 2:
            continue
        x, y = X[y0:y1, x0:x1, None], Y[y0:y1, x0:x1, None]
        best = torch.full(x.shape[:2], 9.0, device=DEV)
        for q in S.split(16):
            ax, ay, bx, by = q.unbind(1)
            ex, ey = bx - ax, by - ay
            t = (((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey).clamp_min(1e-10)).clamp(0, 1)
            best = torch.minimum(best, ((x - ax - t * ex) ** 2 + (y - ay - t * ey) ** 2).amin(-1))
        edge = 1.0 / (1 + best / core ** 2)
        out[y0:y1, x0:x1] += g * (edge * (best < 0.0144) + 0.0)
    e = resize(out[None], H, W)
    return gain * (e ** 1.5 * 1.0 + e * col(tint) * 0.9)


def splat(H, W, x, y, vx, vy, c, size, n=40):
    """Chấm sáng kéo vệt: rải mỗi hạt thành n mẫu dọc quãng bay trong khung, cộng dồn trên GPU. x, y, v: đơn vị chiều cao; c (N, 3)."""
    out = torch.zeros(3, H * W, device=DEV)
    t = (torch.arange(n, device=DEV) + 0.5) / n - 0.5
    px, py = (x[:, None] + vx[:, None] * t).flatten() * H - 0.5, (y[:, None] + vy[:, None] * t).flatten() * H - 0.5
    cc = (c[:, None] * (size[:, None, None] / n)).expand(-1, n, -1).reshape(-1, 3)
    ix, iy = px.floor(), py.floor()
    for ox in (0, 1):
        for oy in (0, 1):
            w = (1 - (px - ix - ox).abs()) * (1 - (py - iy - oy).abs())
            q, k = ix.long() + ox, iy.long() + oy
            ok = (q >= 0) & (q < W) & (k >= 0) & (k < H)
            out.index_add_(1, (k * W + q)[ok], (cc * w[:, None])[ok].T)
    return out.view(3, H, W)


class Embers:
    """Tàn lửa: bay theo vận tốc đầu, bị gió xoáy cuốn, nguội dần từ trắng qua cam rồi tắt."""
    def __init__(s, seed=0):
        s.g = torch.Generator(DEV).manual_seed(seed)
        s.S = torch.zeros(0, 9, device=DEV)                             # x y z vx vy tuổi đời cỡ nhiệt
        s.t = 0

    def u(s, n, a=0.0, b=1.0):
        return a + (b - a) * torch.rand(n, device=DEV, generator=s.g)

    def burst(s, n, x, y, speed, life, size=1.0, up=0.0, spread=0.01, cone=None, depth=(-1, 1)):
        a = s.u(n, 0, 2 * math.pi) if cone is None else s.u(n, *cone)
        v = speed * s.u(n) ** 1.6
        L = life * s.u(n, 0.35, 1)
        r = spread * s.u(n) ** 0.5
        s.S = torch.cat([s.S, torch.stack([x + r * a.cos(), y + r * a.sin(), s.u(n, *depth), v * a.cos(), v * a.sin() - up * s.u(n), torch.zeros(n, device=DEV), L, size * s.u(n, 0.3, 1.0) ** 2, s.u(n, 0.6, 1.0)], 1)])

    def step(s, drag=0.92, wind=0.0006, freq=4.0, grav=0.0):
        if not len(s.S):
            return
        s.t += 1
        x, y, z, vx, vy, a, L, q, h = s.S.unbind(1)
        cx, cy = curl(x, y, freq, s.t * 0.02, 5)
        vx, vy = vx * drag + wind * cx, vy * drag + wind * cy + grav
        s.S = torch.stack([x + vx, y + vy, z, vx, vy, a + 1, L, q, h], 1)[a + 1 < L]

    def draw(s, H, W, aff=None, gain=1.0, front=None):
        """front: True chỉ vẽ hạt gần máy, False hạt xa, None tất cả. aff: ma trận 2×3 (đơn vị chiều cao)."""
        S = s.S if front is None else s.S[(s.S[:, 2] > 0) == front]
        if not len(S):
            return torch.zeros(3, H, W, device=DEV)
        x, y, z, vx, vy, a, L, q, h = S.unbind(1)
        zoom = 1.0
        if aff is not None:
            M = torch.as_tensor(aff, device=DEV, dtype=torch.float32)
            x, y, vx, vy = M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2], M[0, 0] * vx + M[0, 1] * vy, M[1, 0] * vx + M[1, 1] * vy
            zoom = float((M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]).abs().sqrt())
        k = (1 - a / L).clamp(0, 1)
        T = h * k
        c = torch.stack([T ** 0.6, 0.55 * T ** 1.7, 0.30 * T ** 3.2], 1) * (0.5 + 0.5 * torch.sin(a * 1.3 + z * 40)).clamp(0.25, 1)[:, None] * 26 * gain
        y0 = splat(H, W, x, y, vx * 0.6, vy * 0.6, c * (k ** 0.4)[:, None], q * min(zoom, 3) ** 0.5)
        return y0 + 3.2 * gauss(y0, 1.1 * min(max(zoom, 1), 2.5))


class Smoke:
    """Khói 2D thật (Navier–Stokes không nén, lưới thô, giữ xoáy), chạy trên GPU. Toạ độ: đơn vị chiều cao."""
    def __init__(s, h=360, w=640, seed=0):
        s.h, s.w, s.seed = h, w, seed
        s.vx, s.vy = torch.zeros(h, w, device=DEV), torch.zeros(h, w, device=DEV)
        s.d = torch.zeros(1, h, w, device=DEV)
        kx, ky = torch.fft.rfftfreq(w, device=DEV) * 2 * math.pi, torch.fft.fftfreq(h, device=DEV)[:, None] * 2 * math.pi
        s.kx, s.ky, s.k2 = kx, ky, (kx * kx + ky * ky).clamp_min(1e-9)
        s.n = 0

    def emit(s, cx, cy, r, dens, push=0.0, ring=0.0, up=0.0, rag=0.7):
        X, Y = mesh(s.h, s.w)
        dx, dy = X - cx, Y - cy
        d = (dx * dx + dy * dy).sqrt().clamp_min(1e-4)
        m = torch.exp(-((d - ring) / r) ** 2)
        n = (fbm(s.h, s.w, 9, s.seed + s.n)[0] * 2 * rag + 1 - rag).clamp(0, 2)
        s.d[0] += dens * m * n
        s.vx += push * dx / d * m * n * s.h
        s.vy += (push * dy / d - up) * m * n * s.h

    def adv(s, q, dt=1.0):
        X, Y = mesh(s.h, s.w)
        return sample(q, (X * s.h - dt * s.vx) / s.w, (Y * s.h - dt * s.vy) / s.h, "zeros")

    def step(s, damp=0.985, fade=0.985, buoy=0.0, vort=0.25):
        s.n += 1
        v = torch.stack([s.vx, s.vy])
        v = s.adv(v)
        s.vx, s.vy = v[0] * damp, v[1] * damp - buoy * s.d[0]
        w = (torch.roll(s.vy, -1, 1) - torch.roll(s.vy, 1, 1) - torch.roll(s.vx, -1, 0) + torch.roll(s.vx, 1, 0)) / 2
        gx, gy = (torch.roll(w.abs(), -1, 1) - torch.roll(w.abs(), 1, 1)) / 2, (torch.roll(w.abs(), -1, 0) - torch.roll(w.abs(), 1, 0)) / 2
        g = (gx * gx + gy * gy).sqrt().clamp_min(1e-5)
        s.vx, s.vy = s.vx + vort * gy / g * w, s.vy - vort * gx / g * w
        fx, fy = torch.fft.rfft2(s.vx), torch.fft.rfft2(s.vy)                 # chiếu về trường không nén
        p = (s.kx * fx + s.ky * fy) / s.k2
        s.vx, s.vy = torch.fft.irfft2(fx - s.kx * p, s=(s.h, s.w)), torch.fft.irfft2(fy - s.ky * p, s=(s.h, s.w))
        s.d = s.adv(s.d) * fade

    def view(s, H, W, aff=None):
        """Mật độ khói trên khung hình; aff ánh xạ mặt phẳng khói → màn hình."""
        if aff is None:
            return resize(s.d, H, W, "bicubic").clamp_min(0)
        M = np.vstack([np.asarray(aff), [0, 0, 1]])
        I = np.linalg.inv(M)
        X, Y = mesh(H, W)
        x, y = I[0, 0] * X + I[0, 1] * Y + I[0, 2], I[1, 0] * X + I[1, 1] * Y + I[1, 2]
        return sample(s.d, x * s.h / s.w, y, "zeros").clamp_min(0)


def halo(H, W, c, r, width=0.004, gain=1.0, tint=(1.0, 0.5, 0.2), rag=0.0, seed=0):
    """Vành sáng mảnh; rag làm vành đứt đoạn."""
    X, Y = mesh(H, W)
    dx, dy = X - c[0] * W / H, Y - c[1]
    d = (dx * dx + dy * dy).sqrt()
    e = 1 / (1 + ((d - r) / width) ** 2)
    if rag:
        a = torch.atan2(dy, dx)
        e = e * (1 - rag + rag * 2 * vnoise(a * 5 + 40, d * 0 + 3.0, seed)).clamp(0, 2)
    return gain * e[None] * col(tint)


def glint(H, W, c, size=0.10, gain=8.0, tint=(1.0, 0.95, 0.9), ang=12.0):
    """Sao lấp lánh bốn cánh."""
    X, Y = mesh(H, W)
    a = math.radians(ang)
    dx, dy = X - c[0] * W / H, Y - c[1]
    p, q = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    arm = lambda u, v, L: torch.exp(-(u / L).abs() * 5) / (1 + (v / 0.0011) ** 2)
    e = arm(p, q, size) + arm(q, p, size * 0.7) + 0.6 * torch.exp(-((dx * dx + dy * dy).sqrt() / (size * 0.10)) ** 2)
    return gain * e[None] * col(tint)


# ------------------------------------------------------------------ màu
class Look:
    """Ra màn hình: bảng màu AgX nướng từ Blender (logo_passes.py --bang-mau), rồi tối góc, quầng đỏ phim, hạt phim."""
    def __init__(s, folder):
        from PIL import Image
        m = json.loads((pathlib.Path(folder) / "agx_hc_64.json").read_text(encoding="utf-8"))
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pathlib.Path(folder) / "agx_hc_64.png"), "-pix_fmt", "rgb48le", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(b, "<u2").reshape(512, 512, 3)[::-1].astype(np.float32) / 65535
        n = m["n"]
        s.lut = torch.from_numpy(a.reshape(n, n, n, 3).copy()).permute(3, 0, 1, 2).to(DEV)
        s.lo, s.hi = m["log2_min"], m["log2_max"]

    def __call__(s, x):
        q = ((torch.log2(x.clamp_min(2 ** s.lo)) - s.lo) / (s.hi - s.lo)).clamp(0, 1) * 2 - 1
        return F.grid_sample(s.lut[None], q.permute(1, 2, 0)[None, None], align_corners=True, padding_mode="border")[0, :, 0]


def vignette(H, W, amt=0.4):
    X, Y = mesh(H, W)
    r = (((X * H / W - 0.5) * 1.5) ** 2 + ((Y - 0.5) * 1.28) ** 2).sqrt()
    return (1 - amt * r.clamp(0, 1) ** 2.4)[None]


def grain(x, amt, f):
    """Hạt phim: mạnh ở vùng giữa, nhẹ ở vùng cháy; đổi theo khung."""
    H, W = x.shape[-2:]
    g = torch.Generator(DEV).manual_seed(1000 + f)
    n = gauss(torch.randn(1, H, W, device=DEV, generator=g), 0.6) * 1.8
    return x + amt * n * (0.35 + luma(x).clamp(0, 1) * (1 - luma(x).clamp(0, 1)) * 2.6)


# ------------------------------------------------------------------ vào ra
def read_exr(p, layers=("Combined",)):
    import OpenEXR
    C = {k: v for q in OpenEXR.File(str(p), separate_channels=True).parts for k, v in q.channels.items()}
    out = {}
    for L in layers:
        ks = [f"ViewLayer.{L}.{c}" for c in ("RGB" if L != "Depth" else "Z")]
        out[L] = torch.from_numpy(np.stack([C[k].pixels for k in ks]).astype(np.float32)).to(DEV)
    return out


class Writer:
    """Ống ghi video: nhận tensor 0..1, mã hoá bằng card đồ hoạ."""
    def __init__(s, path, W, H, fps=30, audio=None, cq=17, codec="h264_nvenc", extra=()):
        c = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
        c += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"] if audio else []
        c += ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:v", codec, "-preset", "p7", "-cq", str(cq), "-b:v", "0", "-movflags", "+faststart", *extra, str(path)]
        s.p = subprocess.Popen(c, stdin=subprocess.PIPE)

    def put(s, x):
        s.p.stdin.write((x.clamp(0, 1) * 65535 + 0.5).to(torch.int32).permute(1, 2, 0).cpu().numpy().astype("<u2").tobytes())

    def close(s):
        s.p.stdin.close()
        assert s.p.wait() == 0

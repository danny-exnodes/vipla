"""Xuất thư viện hiệu ứng hình: mỗi hiệu ứng một đoạn phim nền đen để chồng (screen hoặc cộng) lên cảnh bất kỳ, cộng bản đồ bẻ hình, bụi kính, bảng màu.

    "$PFX_PY" docs/vipla/tools/postfx/vfx_build.py [tên,tên | --muc-luc]

Tâm hiệu ứng ở giữa khung 1920×1080, 30 fps. Mục lục ghi vào library/vfx/catalog.json."""
import json
import math
import pathlib
import sys

import numpy as np
import torch

import fx
from fx import col, smooth

LIB = pathlib.Path(__file__).resolve().parents[2] / "library/vfx"
H, W, A = 1080, 1920, 16 / 9
OR, CY, WH = (1.0, 0.50, 0.17), (0.30, 0.68, 1.0), (1.0, 0.93, 0.85)
C, CC = (0.5, 0.5), (A / 2, 0.5)
Z = lambda: torch.zeros(3, H, W, device="cuda")
JOBS = {}


def job(path, sec, use, blend="screen"):
    def d(g):
        JOBS[path] = (g, int(sec * 30), use, blend)
        return g
    return d


def tone(x):
    """Đưa ánh sáng HDR về 0..1 mà không bệt màu: nén mềm theo độ sáng, vùng cháy ngả trắng, rồi mã hoá sRGB."""
    l = fx.luma(x).clamp_min(1e-6)
    y = x * (1 - torch.exp(-l)) / l
    y = y + (y - 1).clamp_min(0).sum(0, keepdim=True) * 0.35
    y = y.clamp(0, 1)
    return torch.where(y <= 0.0031308, 12.92 * y, 1.055 * y.clamp_min(1e-6) ** (1 / 2.4) - 0.055)


glow = lambda x, g=1.0: x + fx.bloom(x, 0.6, 0.06 * g, 7, 0.82)


@job("light/flash-burst_cam_01", 1.2, "Chớp cú đập kèm vệt ngang, tông cam")
def _(n):
    X, Y = fx.mesh(H, W)
    dd = ((X - CC[0]) ** 2 + (Y - 0.5) ** 2).sqrt()
    for f in range(n):
        p = math.exp(-f / 4)
        x = p * (9 * torch.exp(-(dd / (0.05 + 0.006 * f)) ** 2) + 0.7 * torch.exp(-dd / 0.16))[None] * col(OR if f > 1 else WH)
        yield glow(x + fx.streak(x, 2.0, 0.05, 0.45, (1.0, 0.6, 0.35)))


@job("light/flash-burst_xanh_01", 1.2, "Chớp cú đập kèm vệt ngang, tông xanh")
def _(n):
    X, Y = fx.mesh(H, W)
    dd = ((X - CC[0]) ** 2 + (Y - 0.5) ** 2).sqrt()
    for f in range(n):
        p = math.exp(-f / 4)
        x = p * (9 * torch.exp(-(dd / (0.05 + 0.006 * f)) ** 2) + 0.7 * torch.exp(-dd / 0.16))[None] * col(CY if f > 1 else WH)
        yield glow(x + fx.streak(x, 2.0, 0.05, 0.45))


@job("light/god-rays_loop_01", 4, "Luồng sáng toả sau vật, lặp được: đặt dưới vật hoặc nhân với mặt nạ nền")
def _(n):
    X, Y = fx.mesh(H, W)
    dd, an = ((X - CC[0]) ** 2 + (Y - 0.5) ** 2).sqrt(), torch.atan2(Y - 0.5, X - CC[0])
    for f in range(n):
        ph = 2 * math.pi * f / n
        s = sum(a * (0.5 + 0.5 * torch.sin(k * an + q + s_ * ph)) ** 3 for k, a, q, s_ in ((7, .5, 0, 1), (13, .35, 2, -1), (23, .25, 4, 2), (31, .15, 1, -1)))
        yield (s * torch.exp(-dd / 0.33) * 0.8 + 0.5 * torch.exp(-dd / 0.12))[None] * col((0.45, 0.68, 1.0))


@job("light/glint-star_01", 1.5, "Chấm loé bốn cánh ở góc logo, mép kim loại")
def _(n):
    for f in range(n):
        p = smooth(f / 5) * math.exp(-max(0, f - 7) / 8)
        yield glow(fx.glint(H, W, C, 0.10 + 0.22 * p, 7 * p, WH, 10 + 1.2 * f))


@job("light/anamorphic-sweep_01", 2, "Vệt sáng ngang lướt qua khung, chuyển cảnh hoặc quét logo")
def _(n):
    X, Y = fx.mesh(H, W)
    for f in range(n):
        u = f / (n - 1)
        x0 = -0.2 + 2.2 * smooth(u)
        k = math.sin(math.pi * u) ** 1.5
        x = (12 * k * torch.exp(-(((X - x0) / 0.02) ** 2 + ((Y - 0.5) / 0.02) ** 2)))[None] * col(WH)
        yield glow(x + fx.streak(x, 1.0, 0.05, 0.6))


@job("ring/shock-ring_cam_01", 1.2, "Vành sáng nở ra từ cú đập, tông cam và xanh")
def _(n):
    for f in range(n):
        yield glow(fx.halo(H, W, C, 0.03 + 0.045 * f * (1 - f / 120), 0.0035 + 0.0004 * f, 2.6 * math.exp(-f / 9), OR, 0.7, 5) + fx.halo(H, W, C, 0.02 + 0.028 * f, 0.002, 1.4 * math.exp(-f / 9), CY, 0.9, 8))


def embers(burst, drag=0.93, wind=0.0006, freq=4.0, grav=0.0003, seed=1, pre=0, xf=0):
    """pre: chạy trước cho đầy khung; xf: số khung hoà đuôi vào đầu để đoạn phim lặp không thấy mối."""
    def g(n):
        E, keep = fx.Embers(seed), []
        for f in range(-pre, n + xf):
            burst(E, f)
            E.step(drag, wind, freq, grav)
            if f < 0:
                continue
            x = E.draw(H, W)
            if f < xf:
                keep.append(x)                                           # phần đầu để dành, phát ở cuối vòng
                continue
            k = max(0, f - n + 1) / (xf + 1)
            yield glow(x * (1 - k) + (keep[f - n] * k if f >= n else 0), 0.8)
    return g


job("particle/ember-burst_01", 3, "Tàn lửa bung ra từ một điểm, cú khớp")(embers(lambda E, f: f == 0 and [E.burst(1600, *CC, 0.075, 80, 0.8, spread=0.02), E.burst(500, *CC, 0.02, 90, 0.6, spread=0.05)]))
job("particle/ember-ring_01", 2.5, "Tàn lửa bung từ một vành tròn")(embers(lambda E, f: f == 0 and [E.burst(90, CC[0] + 0.2 * math.cos(a), 0.5 + 0.2 * math.sin(a), 0.05, 60, 0.8, spread=0.012) for a in np.arange(24) * math.pi / 12]))
job("particle/ember-rise_loop_01", 8, "Tàn lửa bay lên chậm khắp khung, nền cho cảnh hùng tráng")(embers(lambda E, f: [E.burst(3, float(E.u(1, 0, A)), 1.03, 0.004, 210, 0.8, up=0.004, spread=0.3) for _ in range(3)], 0.995, 0.00022, 2.5, -0.00003, 5, 240, 45))
job("particle/spark-floor_01", 1.8, "Tia lửa văng lên khi vật chạm sàn")(embers(lambda E, f: f == 0 and E.burst(700, CC[0], 0.62, 0.05, 45, 0.7, spread=0.05, cone=(-2.95, -0.2)), 0.94, 0.0004, 5, 0.0011, 7))


@job("particle/dust-suck-in_01", 2.5, "Bụi sáng xanh bị hút vào tâm, đoạn nạp năng lượng")
def _(n):
    E = fx.Embers(3)
    for f in range(n):
        k = f / n
        m = int(20 + 80 * k) if f < n - 12 else 0
        if m:
            a, r = E.u(m, 0, 2 * math.pi), E.u(m, 0.5, 1.0)
            z, sp = torch.zeros_like(a), -(0.010 + 0.026 * k) * E.u(m, 0.6, 1.4)
            E.S = torch.cat([E.S, torch.stack([CC[0] + r * a.cos(), 0.5 + r * a.sin(), E.u(m, -1, 1), sp * a.cos() - 0.006 * a.sin(), sp * a.sin() + 0.006 * a.cos(), z, z + 30, E.u(m, 0.1, 0.5), E.u(m, 0.35, 0.8)], 1)])
        E.step(1.0, 0.0004, 4.0)
        yield glow(E.draw(H, W) * col((0.25, 0.75, 1.9)) * 0.8)


@job("smoke/ring-burst_01", 3, "Khói vòng bung ra (mô phỏng chất lỏng); xám trên đen, làm mặt nạ hoặc screen", "screen / luma matte")
def _(n):
    s = fx.Smoke(540, 960, 4)
    for f in range(n):
        if f < 2:
            s.emit(*CC, 0.03, 1.3, push=0.040, ring=0.10, rag=0.95)
        s.step(0.965, 0.975, vort=0.35)
        yield (1 - torch.exp(-1.2 * s.view(H, W))) * 0.6 * torch.ones(3, 1, 1, device="cuda")


@job("smoke/floor-puff_01", 2.5, "Bụi khói sát sàn khi vật nặng đáp xuống", "screen / luma matte")
def _(n):
    s = fx.Smoke(540, 960, 9)
    for f in range(n):
        if f < 3:
            for q in (-0.10, -0.03, 0.03, 0.10):
                s.emit(CC[0] + q, 0.66, 0.035, 0.6, push=0.035, rag=0.95, up=0.004)
        s.step(0.95, 0.972, buoy=0.02, vort=0.3)
        yield (1 - torch.exp(-1.2 * s.view(H, W))) * 0.55 * torch.ones(3, 1, 1, device="cuda")


@job("energy/arc-line_loop_01", 2, "Tia điện nối hai điểm ngang khung, lặp được")
def _(n):
    for f in range(n):
        r = np.random.default_rng(f // 2)
        x = sum((fx.bolt(H, W, (0.25, 0.5), (0.75, 0.5), (f // 2) * 17 + i, 0.0014, 0.13, 3, CY, 4.5) * r.uniform(0.3, 1.1) for i in range(2)), Z())
        yield glow(x + 0.5 * fx.gauss(fx.luma(x), 60) * col(CY))


@job("energy/arc-ring_loop_01", 2, "Tia điện chạy quanh vòng tròn: khớp nối, lõi năng lượng")
def _(n):
    for f in range(n):
        r = np.random.default_rng(900 + f // 2)
        x = Z()
        for i in range(5):
            a = r.uniform(0, 6.28)
            b = a + r.uniform(0.6, 1.6)
            x += fx.bolt(H, W, ((CC[0] + 0.24 * math.cos(a)) / A, 0.5 + 0.24 * math.sin(a)), ((CC[0] + 0.24 * math.cos(b)) / A, 0.5 + 0.24 * math.sin(b)), f // 2 * 31 + i, 0.0013, 0.16, 1, CY, 4.0) * r.uniform(0.4, 1.1)
        yield glow(x + 0.5 * fx.gauss(fx.luma(x), 50) * col(CY))


@job("ui/scan-beam_01", 1.6, "Tia quét ngang chạy từ trên xuống, mở bản vẽ")
def _(n):
    X, Y = fx.mesh(H, W)
    for f in range(n):
        yy = -0.1 + 1.2 * f / (n - 1)
        yield ((torch.exp(-((Y - yy) / 0.0035) ** 2) * 1.6 + torch.exp(-(yy - Y).clamp_min(0) / 0.10) * (Y < yy) * 0.16) * (0.6 + 0.4 * torch.sin(X * 700)))[None] * col(CY)


@job("ui/grid-pulse_01", 2, "Lưới bản vẽ, vòng sáng lan từ tâm làm nét rực lên")
def _(n):
    X, Y = fx.mesh(H, W)
    ln = lambda q, s, w: torch.exp(-(((q / s + 0.5) % 1 - 0.5) * s / w) ** 2)
    g = torch.maximum(ln(X - CC[0], 0.09, 0.0009), ln(Y - 0.5, 0.09, 0.0009)) + 0.35 * torch.maximum(ln(X - CC[0], 0.018, 0.0006), ln(Y - 0.5, 0.018, 0.0006))
    dd = ((X - CC[0]) ** 2 + (Y - 0.5) ** 2).sqrt()
    for f in range(n):
        yield glow((g * (0.10 * math.sin(math.pi * f / n) + 1.8 * torch.exp(-((dd - 0.022 * f) / 0.07) ** 2) * math.exp(-f / 26)))[None] * col(CY))


@job("lens/flare-ghosts_01", 2, "Bóng ma ống kính khi nguồn sáng trôi ngang")
def _(n):
    X, Y = fx.mesh(H, W)
    for f in range(n):
        u = f / (n - 1)
        c = (0.25 + 0.5 * u, 0.36 + 0.05 * u)
        x = (14 * math.sin(math.pi * u) * torch.exp(-(((X - c[0] * A) ** 2 + (Y - c[1]) ** 2) / 0.018 ** 2)))[None] * col(WH)
        yield glow(x + fx.streak(x, 1.0, 0.03, 0.5) + fx.ghosts(x, 2.0, 0.5))


@job("lens/film-grain_loop_01", 1, "Hạt phim trung tính; chồng kiểu overlay hoặc softlight, độ đậm 15–30 %", "overlay")
def _(n):
    for f in range(n):
        yield fx.grain(torch.full((3, H, W), 0.5, device="cuda"), 0.10, f)


def maps(n=14):
    """Bản đồ bẻ hình của sóng xung kích cho bộ lọc displace của ffmpeg: xám 128 là đứng yên."""
    X, Y = fx.mesh(H, W)
    dx, dy = X - CC[0], Y - 0.5
    d = (dx * dx + dy * dy).sqrt().clamp_min(1e-4)
    a, b = [fx.Writer(LIB / f"distort/shockwave-map-{k}_01.mp4", W, H, cq=10) for k in "xy"]
    for f in range(n + 1):
        q = (d - 0.05 - 0.085 * f) / (0.08 + 0.008 * f)
        m = 0.040 * math.exp(-f / 7) * torch.exp(-q * q * 4) * (1 - 0.8 * q) * (f < n)
        for w, e in ((a, dx), (b, dy)):
            w.put((128 / 255 - e / d * m * H / 255)[None].expand(3, -1, -1))
    a.close(), b.close()


STILL = {"lens/lens-dirt_01.png": "Bụi bẩn mặt kính, nhân với quầng sáng rồi cộng", "distort/shockwave-map-x_01.mp4": "Bản đồ bẻ hình trục x, sóng xung kích 0,5 s", "distort/shockwave-map-y_01.mp4": "Bản đồ bẻ hình trục y, dùng cùng tệp x", "lut/agx_hc_64.png": "Bảng màu AgX High Contrast 64³ nướng từ Blender; đọc bằng fx.Look"}

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    for k in ("light", "ring", "particle", "smoke", "energy", "ui", "lens", "distort", "lut"):
        (LIB / k).mkdir(parents=True, exist_ok=True)
    if a == "--muc-luc":
        C_ = [dict(file=f"vfx/{k}.mp4", use=u, seconds=round(n / 30, 2), blend=b, source="fx.py + vfx_build.py", licence="của Vipla (mô phỏng bằng mã)") for k, (_, n, u, b) in JOBS.items()]
        C_ += [dict(file=f"vfx/{k}", use=u, seconds=None, blend="xem README", source="fx.py + vfx_build.py", licence="của Vipla (mô phỏng bằng mã)") for k, u in STILL.items()]
        thieu = [c["file"] for c in C_ if not (LIB.parent / c["file"]).exists()]
        (LIB / "catalog.json").write_text(json.dumps(C_, ensure_ascii=False, indent=1), encoding="utf-8")
        print(len(C_), "mục, thiếu:", thieu)
        sys.exit()
    with torch.inference_mode():
        todo = [k for i, k in enumerate(JOBS) if (i % 3 == int(a[1:]) if a[:1] == "%" else not a or k in a.split(","))]
        for k in todo:
            g, n, u, b = JOBS[k]
            w = fx.Writer(LIB / f"{k}.mp4", W, H, cq=19)
            for x in g(n):
                w.put(tone(x) if b != "overlay" else x)
            w.close()
            print(k, round((LIB / f"{k}.mp4").stat().st_size / 1e6, 2), "MB", flush=True)
        if a in ("", "%0"):
            from PIL import Image
            Image.fromarray((fx.dirt(H, W).clamp(0, 1) * 255).byte().cpu().numpy()[0]).save(LIB / "lens/lens-dirt_01.png")
            maps()

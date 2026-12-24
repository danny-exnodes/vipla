"""Hậu kỳ hình cho đoạn diễn hoạt logo: nhận lớp HDR từ logo_passes.py, thêm hiệu ứng trên GPU, xuất video.

    "$PFX_PY" docs/vipla/tools/postfx/logo_vfx.py <thư mục exr> <ra.mp4 | thư mục ảnh> <a-b | a,b,c> [--tat ten,ten]

Mô phỏng (tàn lửa, khói) luôn chạy từ khung 1 nên cắt thành nhiều đoạn chạy song song vẫn ra cùng kết quả.
--tat bỏ từng nhóm để so: hat khoi dien tia song nen vet glitch"""
import json
import math
import pathlib
import sys

import numpy as np
import torch

import fx
from fx import clamp, col, smooth

E, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OFF = set(sys.argv[sys.argv.index("--tat") + 1].split(",")) if "--tat" in sys.argv else set()
R = sys.argv[3]
FR = list(range(int(R.split("-")[0]), int(R.split("-")[1]) + 1)) if "-" in R else [int(v) for v in R.split(",")]
TR = json.loads((E / "track.json").read_text(encoding="utf-8"))
H, W, A = 1080, 1920, 16 / 9
CLICK, SWEEP, END = 164, 226, 330
HIT = [("L", 52, "core"), ("R", 60, "core"), ("L", 71, "gold"), ("R", 79, "gold"), ("L", 91, "plate"), ("R", 100, "plate")]
LET = [196, 201, 206, 211, 216]
OR, CY, WH = (1.0, 0.50, 0.17), (0.30, 0.68, 1.0), (1.0, 0.93, 0.85)
P = lambda k, f: np.array(TR[k][f - 1][:2])
hs = lambda k, f: P(k, f) * (A, 1)                                       # toạ độ theo chiều cao khung


def ring(k, f):
    return np.array([[u * A, v] for u, v, _ in TR[k][f - 1]])


def aff(f, ref=CLICK):
    """Mặt phẳng khớp ở khung ref → màn hình ở khung f."""
    a, b = ring("socket", ref), ring("socket", f)
    return np.linalg.lstsq(np.c_[a, np.ones(len(a))], b, rcond=None)[0].T


def zoom(f):
    return abs(np.linalg.det(aff(f)[:, :2])) ** 0.5


def pulse(f, f0, up, down):
    """Lên nhanh trong up khung, tắt theo hàm mũ down khung."""
    d = f - f0
    return 0.0 if d < 0 else (min(1, (d + 1) / up) if d < up else math.exp(-(d - up) / down))


# ------------------------------------------------------------------ mô phỏng: chạy tuần tự
class Sim:
    def __init__(s):
        s.near = fx.Embers(1)                                            # tàn lửa cú khớp, sống trong mặt phẳng khớp ở khung CLICK
        s.scr = fx.Embers(2)                                             # tia lửa ráp lớp và chữ, sống trên màn hình
        s.dust = fx.Embers(3)                                            # bụi hút vào khe lúc nạp
        s.smoke = fx.Smoke(360, 640, 4)
        s.floor = fx.Smoke(270, 480, 9)

    def step(s, f):
        J = hs("joint", CLICK)
        for side, h, lay in HIT:
            if f == h:
                c = hs("core_" + side, h)
                n = {"core": 260, "gold": 620, "plate": 420}[lay]
                for _ in range(5):
                    q = c + s.scr.u(2, -0.17, 0.17).cpu().numpy() * (0.8, 1.2)
                    s.scr.burst(n // 5, *q, 0.020, 26, 0.55, spread=0.02)
        if 112 <= f < CLICK - 4:
            k = (f - 112) / 48
            a = s.dust.u(int(30 + 90 * k), 0, 2 * math.pi)
            r = s.dust.u(len(a), 0.55, 1.15)
            z = torch.zeros_like(a)
            sp = -(0.012 + 0.03 * k) * s.dust.u(len(a), 0.6, 1.4)
            s.dust.S = torch.cat([s.dust.S, torch.stack([J[0] + r * a.cos(), J[1] + r * a.sin(), s.dust.u(len(a), -1, 1), sp * a.cos() - 0.006 * a.sin(), sp * a.sin() + 0.006 * a.cos(), z, z + 30, s.dust.u(len(a), 0.1, 0.5), s.dust.u(len(a), 0.35, 0.8)], 1)])
        if f == CLICK:
            S = ring("socket", CLICK)
            for x, y in S:
                s.near.burst(110, x, y, 0.13, 24, 0.9, spread=0.02)
            s.near.burst(1700, *J, 0.24, 70, 0.7, spread=0.30)
            s.near.burst(420, *J, 0.10, 110, 0.6, spread=0.42)
            s.smoke.emit(*J, 0.035, 1.5, push=0.055, ring=0.30, rag=0.95)
        if f == CLICK + 2:
            s.smoke.emit(*J, 0.03, 0.8, push=0.04, ring=0.36, rag=1.0)
        for i, h in enumerate(LET):
            if f == h:
                x, y = np.array(TR["letters"][h - 1][i][:2]) * (A, 1)
                for sx in (-0.045, 0, 0.045):
                    s.scr.burst(55, x + sx, y + 0.045, 0.022, 34, 0.45, spread=0.012, cone=(-2.9, -0.25))
                s.floor.emit(x, y + 0.048, 0.022, 0.55, push=0.010, rag=0.95, up=0.004)
        if f == SWEEP + 34:
            s.scr.burst(500, *(P("seam_x", f) if "seam_x" in TR else np.array(TR["seam_end"][-1][:2]) * (A, 1)), 0.020, 50, 0.5, spread=0.01)
        s.near.step(0.90, 0.0011, 3.2, 0.0004)
        s.scr.step(0.93, 0.0005, 5.0, 0.00035)
        s.dust.step(1.0, 0.0004, 4.0)
        if f >= CLICK:
            s.smoke.step(0.955, 0.972, vort=0.35)
        if f >= LET[0]:
            s.floor.step(0.94, 0.965, vort=0.25)


SPARE = np.random.default_rng(12)
NOI = {}


def scatter(x, light, k):
    """Ánh sáng hiệu ứng hắt lên cảnh: quầng nhoè nhân với chính bề mặt."""
    return x * light * k


def comp(f, sim, look):
    d = fx.read_exr(E / f"f{f:05d}.exr", ("Combined", "Emission", "Depth"))
    x, em, z = d["Combined"].clamp(0, 60), d["Emission"].clamp(0, 60), d["Depth"][0]
    bg = (z > 1e6).float()
    bg = fx.gauss(bg[None], 1.2)
    J, j = P("joint", f), hs("joint", f)
    X, Y = fx.mesh(H, W)
    zm = zoom(f)
    charge = smooth((f - 112) / 46) * (f < CLICK)
    boom = pulse(f, CLICK, 1, 3.5)
    add = torch.zeros_like(x)

    # 1. bản vẽ: nét chạy sáng theo từng cú ráp, chập chờn khi bật, xé hình đúng lúc đóng
    if f < 112:
        base = (x - em).clamp_min(0)
        ink = em
        for side, h, lay in HIT:
            t = f - h
            if 0 <= t < 24:
                c = hs("core_" + side, h)
                r = 0.05 + 0.075 * t
                dd = ((X - c[0]) ** 2 + (Y - c[1]) ** 2).sqrt()
                ink = ink * (1 + 1.8 * math.exp(-t / 9) * torch.exp(-((dd - r) / 0.07) ** 2))
        if "glitch" not in OFF:
            g = max([0.0] + [0.6 * math.exp(-(f - h) / 2.2) for _, h, _ in HIT if f >= h] + [1.3 * math.exp(-(f - 1) / 5)])
            if g > 0.05:
                ink = fx.glitch(ink, g, f)
                base = fx.glitch(base, g * 0.35, f, 0)
        if f < 16:
            q = np.random.default_rng(f).uniform()
            ink = ink * (0.15 + 0.85 * smooth((f - 1) / 14)) * (0.55 + 0.9 * q)
        x = base + ink
        # tia quét ngang bản vẽ
        yy = ((f - 8) / 34) * 1.3 - 0.15
        if 0 < f - 8 < 40 and "glitch" not in OFF:
            bar = torch.exp(-((Y - yy) / 0.004) ** 2) * 0.35 + torch.exp(-((yy - Y).clamp_min(0) / 0.10)) * (Y < yy) * 0.05
            add += bar[None] * col(CY) * (0.6 + 0.4 * torch.sin(X * 700)[None])
            x = x + em * bar[None] * 6

    # 2. chớp sáng khi từng lớp đóng vào
    for side, h, lay in HIT:
        p = pulse(f, h, 1, 3.0)
        if p > 0.02:
            c = hs("core_" + side, h)
            dd = ((X - c[0]) ** 2 + (Y - c[1]) ** 2)
            t = {"core": CY, "gold": OR, "plate": WH}[lay]
            light = p * torch.exp(-dd / 0.055)[None] * col(t)
            x = x + scatter(x, light, 1.5)
            add += 0.02 * light

    # 3. nạp năng lượng: phóng điện giữa hốc và đầu cầu
    if "dien" not in OFF and 116 <= f < CLICK:
        S, B = ring("socket", f), ring("ball", f)
        rad = np.ptp(S[:, 0]) / 2
        S = S[S[:, 0] < S[:, 0].mean() + 0.35 * rad]                     # chừa miệng hốc, nơi cổ khớp đi qua
        B = B[B[:, 0] < B[:, 0].mean() + 0.2 * np.ptp(B[:, 0]) / 2]
        r = np.random.default_rng(f // 2)
        n = int(round(0.4 + 3.6 * charge ** 1.6))
        arc = torch.zeros_like(x)
        for i in range(n):
            if r.random() > 0.45 + 0.5 * charge:
                continue
            a = S[r.integers(len(S))]
            b = B[np.argsort(((B - a) ** 2).sum(1))[r.integers(0, 5)]]
            if np.linalg.norm(a - b) < 0.015:
                continue
            arc += fx.bolt(H, W, a / (A, 1), b / (A, 1), f // 2 * 31 + i, 0.0013 + 0.0006 * charge, 0.15, 2, CY, 3.0 + 4 * charge) * r.uniform(0.5, 1.2)
        glow = fx.gauss(fx.luma(arc), 70) * 7 * col(CY)
        x = x + scatter(x, glow, 2.2)
        add += arc + 0.05 * glow
        core = torch.exp(-(((X - j[0]) ** 2 + (Y - j[1]) ** 2) / (0.10 + 0.05 * charge) ** 2))[None]
        x = x + scatter(x, core * col(CY), 1.6 * charge)

    # 4. sau logo: khối sáng dâng, bóng logo cắt thành luồng
    if "nen" not in OFF:
        lv = 0.10 * smooth((f - 100) / 40) * (f < CLICK) + 1.0 * boom + 0.13 * smooth((f - CLICK - 6) / 20) * (f >= CLICK) + 0.32 * pulse(f, LET[-1], 2, 14) + 0.55 * math.exp(-((f - SWEEP - 26) / 16) ** 2)
        lv *= 1 - 0.45 * smooth((f - 285) / 30)
        if lv > 0.01:
            c = hs("joint", f)
            dd = ((X - c[0]) ** 2 + ((Y - c[1]) * 1.15) ** 2).sqrt()
            haze = fx.fbm(H // 4, W // 4, 3.2, 77, 4, f * 0.006, f * 0.002)
            haze = fx.resize(haze, H, W).clamp(0, 1)
            src = (torch.exp(-(dd / 0.34) ** 2) * 1.3 + torch.exp(-dd / 0.40) * 0.35)[None] * (0.45 + 0.9 * haze) * bg
            tint = col((0.22, 0.50, 1.0)) * (1 - min(1, boom + 0.25 * (f > CLICK))) + col((1.0, 0.70, 0.42)) * min(1, boom + 0.25 * (f > CLICK))
            beam = fx.rays(src * tint, (J[0], J[1]), 0.0, 1.0, 0.75, 6)
            add += lv * (0.10 * src * tint + 0.34 * beam * (0.25 + 0.75 * bg))

    # 5. khói vòng, tàn lửa
    if f >= CLICK and "khoi" not in OFF:
        m = sim.smoke.view(H, W, aff(f))
        lit = 0.05 + 2.4 * math.exp(-(f - CLICK) / 6)
        dd = ((X - j[0]) ** 2 + (Y - j[1]) ** 2).sqrt()
        sh = torch.exp(-dd / (0.65 * zm + 0.1))[None]
        k = (1 - torch.exp(-1.1 * m)) * (0.4 + 0.6 * smooth((230 - f) / 30)) * smooth((262 - f) / 40)
        x = x * (1 - 0.30 * k) + k * (sh * col(OR) * lit + 0.035 * col((0.55, 0.72, 1.0)))
    if f >= LET[0] and "khoi" not in OFF:
        m = sim.floor.view(H, W)
        k = 1 - torch.exp(-1.3 * m)
        x = x * (1 - 0.12 * k) + k * col((0.75, 0.80, 1.0)) * 0.10
    if "hat" not in OFF:
        add += sim.dust.draw(H, W, aff(f)) * col((0.25, 0.75, 1.9)) * 0.55 * (f < CLICK)
        add += sim.near.draw(H, W, aff(f), 1.0) + sim.scr.draw(H, W, None, 0.8)

    # 6. cú khớp: chớp, vành sáng
    if boom > 0.01:
        dd = ((X - j[0]) ** 2 + (Y - j[1]) ** 2).sqrt()
        x = x * (1 - 0.12 * boom)
        add += boom ** 3 * (1.6 * torch.exp(-(dd / 0.07) ** 2) + 0.10 * torch.exp(-dd / 0.30))[None] * col(WH)
    t = f - CLICK
    if 0 <= t < 16:
        add += fx.halo(H, W, J, 0.30 + 0.12 * t, 0.0035 + 0.0012 * t, 1.6 * math.exp(-t / 5), OR, 0.7, 5)
        add += fx.halo(H, W, J, 0.20 + 0.075 * t, 0.002, 0.8 * math.exp(-t / 6), CY, 0.9, 8)

    # 7. vệt sáng chạy dọc đường khớp
    s = f - SWEEP
    if 0 <= s < 60:
        g = TR["seam_end"][min(59, int(s * 59 / 34))] if s < 34 else TR["seam_end"][59]
        a = smooth(s / 5) * (1 if s < 34 else math.exp(-(s - 34) / 7))
        add += fx.glint(H, W, g[:2], 0.16 + 0.10 * (s >= 34), 5.0 * a * (1 + 0.8 * pulse(f, SWEEP + 34, 1, 5)), WH, 12 + s * 0.6)
        dd = ((X - g[0] * A) ** 2 + (Y - g[1]) ** 2)
        x = x + scatter(x, a * torch.exp(-dd / 0.012)[None] * col(OR), 2.2)
    for i, h in enumerate(LET):
        p = pulse(f, h, 1, 3.5)
        if p > 0.03:
            c = np.array(TR["letters"][h - 1][i][:2])
            dd = ((X - c[0] * A) / 0.09) ** 2 + ((Y - c[1]) / 0.075) ** 2
            x = x + scatter(x, p * torch.exp(-dd)[None] * col(WH), 1.5)
            add += 0.55 * p * (torch.exp(-((X - c[0] * A) / 0.11).abs() * 3) * torch.exp(-((Y - c[1] - 0.05) / 0.0022) ** 2))[None] * col(OR)
    x = x + add

    # 8. ống kính
    if "song" not in OFF and 0 <= t < 12:
        x = fx.shock(x, J, 0.16 + 0.135 * t, 0.10 + 0.012 * t, 0.040 * math.exp(-t / 6), 0.35)
    flare = 1 + 0.4 * boom
    y = x + fx.bloom(x, 1.0, 0.055 * flare, 7, 0.82)
    if "vet" not in OFF:
        y = y + fx.streak(x, 5.0, 0.010 * (1 + 2.5 * boom + 1.2 * charge), 0.42, (0.38, 0.62, 1.0) if f < CLICK else (1.0, 0.66, 0.42))
        y = y + fx.ghosts(x, 7.0, 0.012 * (1 + boom))
    if "tia" not in OFF and boom > 0.02:
        y = y + fx.rays(x, J, 3.0, 0.10 * boom, 0.8, 6, OR)
    big = fx.gauss(fx.bright(x, 1.5, cap=12), 90)
    y = y + 0.9 * big * fx.dirt(H, W)
    y = y * fx.vignette(H, W, 0.38 + 0.22 * charge)
    y = y * (0.97 if f < CLICK else 1 + 0.12 * smooth((f - 185) / 20))
    y = fx.aberrate(y, 0.0006 + 0.0045 * boom + 0.0010 * charge if f < 300 else 0.0004)
    # quầng đỏ phim: vùng cháy loang đỏ quanh mép
    y = y + fx.gauss(fx.bright(y, 2.5, cap=10), 7) * col((0.10, 0.022, 0.006))
    o = look(y)
    o = fx.grain(o, 0.013, f)
    return (o * clamp((END - f) / 13)).clamp(0, 1)


if __name__ == "__main__":
    from PIL import Image
    look, sim = fx.Look(pathlib.Path(__file__).resolve().parents[2] / "library/vfx/lut"), Sim()
    vid = OUT.suffix == ".mp4"
    if vid:
        w = fx.Writer(OUT, W, H, 30, None, 14, extra=("-g", "30", "-bf", "0"))
    else:
        OUT.mkdir(parents=True, exist_ok=True)
    todo = set(FR)
    with torch.inference_mode():
        for f in range(1, max(FR) + 1):
            sim.step(f)
            if f in todo:
                o = comp(f, sim, look)
                w.put(o) if vid else Image.fromarray((o * 255 + 0.5).byte().permute(1, 2, 0).cpu().numpy()).save(OUT / f"v{f:05d}.png")
    if vid:
        w.close()
    print("XONG", len(FR), "khung", "VRAM", round(torch.cuda.max_memory_allocated() / 2 ** 30, 1), "GB")

#!/usr/bin/env python3
"""Dựng showreel VPII Tusker từ ảnh có sẵn trong docs/vipla và lời đọc đã sinh (docs/vipla/showreel/vo).

  python make_showreel.py --vipla docs/vipla --out docs/vipla/showreel/out            # dựng cả video
  python make_showreel.py --vipla docs/vipla --out <dir> --stills 3.0,12.5,40          # chỉ xuất ảnh ở các giây này

Độ dài mỗi cảnh = độ dài thật của câu đọc, làm tròn lên theo phách 128 BPM (để chèn nhạc 128 BPM sau này khớp
điểm cắt). Video xuất ra chỉ có lời đọc, chưa có nhạc. Kịch bản: docs/superpowers/specs/2026-12-21-showreel-script.md.
Cần: Pillow, numpy, ffmpeg trên PATH.
"""
import argparse, glob, json, math, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
BEAT = 60.0 / 128
BG = (13, 15, 19)
WHITE, GOLD, RED, GREY, GREEN = (240, 240, 236), (201, 162, 74), (226, 68, 52), (130, 136, 144), (70, 190, 110)
BAR = 62                      # dải đen trên/dưới
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
CHAPTERS = ["ORIGIN", "FINDING THE SHAPE", "THE FIRST PROBLEM", "THE LIMIT", "A NEW APPROACH", "MOTION CHECK",
            "REFINEMENT", "WHAT'S NEXT"]

# ---------------------------------------------------------------- tiện ích
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ramp(t, t0, t1): return clamp((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t0)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3            # ease-out
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)          # ease-in-out
def lerp(a, b, x): return a + (b - a) * x

_fonts = {}
def font(size, bold=True):
    k = (size, bold)
    if k not in _fonts:
        f = ImageFont.truetype(FONT, size)
        try: f.set_variation_by_name("Bold" if bold else "Light")
        except Exception: pass
        _fonts[k] = f
    return _fonts[k]

def text(d, x, y, s, size, fill=WHITE, a=1.0, anchor="l", bold=True, track=0):
    """anchor: l/m/r theo ngang; y là đỉnh chữ. track = giãn chữ (px)."""
    if a <= 0 or not s: return 0
    f = font(size, bold); col = tuple(fill) + (int(255 * clamp(a)),)
    widths = [f.getlength(c) for c in s]
    total = sum(widths) + track * (len(s) - 1)
    x0 = x - (total / 2 if anchor == "m" else total if anchor == "r" else 0)
    if track == 0 and "→" not in s:
        d.text((x0, y), s, font=f, fill=col)
    else:
        for c, w in zip(s, widths):
            if c == "→":                                   # Bahnschrift không có mũi tên: tự vẽ
                ym = y + size * 0.62; d.line((x0, ym, x0 + w, ym), fill=col, width=max(2, size // 12))
                d.polygon((x0 + w, ym, x0 + w * 0.55, ym - size * 0.2, x0 + w * 0.55, ym + size * 0.2), fill=col)
            else:
                d.text((x0, y), c, font=f, fill=col)
            x0 += w + track
    return total

_cache = {}
def load(path):
    if path not in _cache: _cache[path] = Image.open(path).convert("RGBA")
    return _cache[path]

def keyed(path, maxh=1400, up=1, crop=False):
    """Ảnh render nền phẳng sáng -> RGBA nền trong (so với màu góc ảnh)."""
    k = ("key", path, maxh, up, crop)
    if k not in _cache:
        im = Image.open(path).convert("RGB")
        if up > 1: im = im.resize((im.width * up, im.height * up), Image.LANCZOS)
        if im.height > maxh: im = im.resize((round(im.width * maxh / im.height), maxh), Image.LANCZOS)
        arr = np.asarray(im).astype(np.int16)
        dist = np.abs(arr - arr[2, 2]).max(axis=2).astype(np.float32)
        alpha = np.clip((dist - 2) * 255 / 7, 0, 255).astype(np.uint8)
        out = np.dstack([arr.astype(np.uint8), alpha])
        im = Image.fromarray(out, "RGBA")
        if crop:                                            # cắt sát hình (chừa lề 12 px) để fit() đo đúng robot
            x0, y0, x1, y1 = im.getbbox()
            im = im.crop((max(x0 - 12, 0), max(y0 - 12, 0), min(x1 + 12, im.width), min(y1 + 12, im.height)))
        _cache[k] = im
    return _cache[k]

def feathered(path, px=40, py=10):
    """Ảnh concept nền tối: làm mờ mép để tan vào nền video."""
    k = ("fea", path, px, py)
    if k not in _cache:
        im = Image.open(path).convert("RGB"); w, h = im.size
        ax = np.minimum(np.arange(w), np.arange(w)[::-1]) / px
        ay = np.minimum(np.arange(h), np.arange(h)[::-1]) / py
        a = np.clip(np.minimum.outer(ay, ax), 0, 1); a = a * a * (3 - 2 * a)
        im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
        _cache[k] = im
    return _cache[k]

def blueprint(path, line=(170, 205, 235)):
    """Bản vẽ nền trắng -> nét sáng trên nền tối."""
    k = ("bp", path)
    if k not in _cache:
        inv = 255 - np.asarray(Image.open(path).convert("L")).astype(np.float32)
        inv = np.clip(inv * 1.25, 0, 255) / 255
        base = np.array((18, 24, 34), np.float32); ln = np.array(line, np.float32)
        out = base + inv[..., None] * (ln - base)
        _cache[k] = Image.fromarray(out.astype(np.uint8)).convert("RGBA")
    return _cache[k]

_rs = {}
CUT, NOW = set(), [0]          # kiểm: ảnh nào bị cắt, ở cảnh nào
def blit(cv, im, cx, cy, h, a=1.0, static=False):
    """Dán ảnh RGBA, tâm (cx, cy), cao h. static=True thì nhớ bản đã thu nhỏ."""
    if a <= 0 or h < 2: return
    w = max(1, round(im.width * h / im.height)); h = round(h)
    k = (id(im), w, h)
    r = _rs.get(k) if static else None
    if r is None:
        r = im.resize((w, h), Image.BILINEAR, reducing_gap=2.0)
        if static:
            if len(_rs) > 600: _rs.clear()
            _rs[k] = r
    m = r.getchannel("A")
    if a < 1: m = m.point(lambda v, a=a: int(v * a))
    x, y = round(cx - w / 2), round(cy - h / 2)
    if a > 0.3 and (x < 0 or y < BAR or x + w > W or y + h > H - BAR):      # ảnh bị cắt bởi mép hình hoặc dải đen
        CUT.add((NOW[0], x, y, w, h))
    cv.paste(r, (x, y), m)

def fit(cv, im, cx, cy, maxw, maxh, a=1.0, static=True):
    """Dán ảnh nằm TRỌN trong khung maxw x maxh, tâm (cx, cy): không bao giờ cắt ảnh."""
    blit(cv, im, cx, cy, min(maxh, maxw * im.height / im.width), a, static)

def zoom(cv, im, fx, fy, scale, sx=W / 2, sy=H / 2, a=1.0, box=None):
    """Máy quay ảo: điểm (fx, fy) của ảnh (0..1) nằm ở (sx, sy) trong box, phóng `scale` lần."""
    if a <= 0: return
    x0, y0, x1, y1 = box or (0, 0, W, H)
    bw, bh = x1 - x0, y1 - y0
    inv = 1.0 / scale
    r = im.transform((bw, bh), Image.AFFINE,
                     (inv, 0, fx * im.width - (sx - x0) * inv, 0, inv, fy * im.height - (sy - y0) * inv),
                     resample=Image.BILINEAR, fillcolor=(0, 0, 0, 0))
    m = r.getchannel("A")
    if a < 1: m = m.point(lambda v, a=a: int(v * a))
    cv.paste(r, (x0, y0), m)

def spot(cv, cx, cy, r, strength=26):
    k = ("spot", r, strength)
    if k not in _cache:
        g = np.linspace(-1, 1, 2 * r); d = np.sqrt(np.add.outer(g * g, g * g))
        a = (np.clip(1 - d, 0, 1) ** 2 * strength).astype(np.uint8)
        im = Image.new("RGBA", (2 * r, 2 * r), (190, 205, 225, 0)); im.putalpha(Image.fromarray(a))
        _cache[k] = im
    s = _cache[k]; cv.paste(s, (round(cx - r), round(cy - r)), s)

def countup(v, p, dec=0):
    x = v * eo(p)
    return f"{x:.{dec}f}".replace(".", ",") if dec else str(int(round(x)))

def bar(d, x0, y0, x1, y1, fill, a=1.0):
    if x1 > x0 and y1 > y0: d.rectangle((x0, y0, x1, y1), fill=tuple(fill) + (int(255 * clamp(a)),))

# ---------------------------------------------------------------- cảnh
class Reel:
    def __init__(self, V, vo):
        self.V = V; T = V + "/armors/Tusker"; F = V + "/frames"
        self.C = T + "/concept/vipla_space_s7002_v07_e8001"
        self.hero = feathered(self.C + "_full.png")
        self.vo = vo
        allc = [p for p in glob.glob(T + "/concept/*.png") if not re.search(r"sheet|views", os.path.basename(p))]
        ver = lambda p: (int(re.search(r"_v(\d+)", p).group(1)), os.path.basename(p))
        self.concepts = sorted(allc, key=ver)
        self.n_concepts = len(glob.glob(T + "/concept/*.png"))
        self.dance = sorted(glob.glob(T + "/vpii/renders/dance/*.png"))
        self.demo = sorted(glob.glob(T + "/vpii/renders/demo/*.png"))
        self.views = sorted(glob.glob(T + "/vpii/renders/views/*.png"))
        self.pages = sorted(glob.glob(F + "/VPII/drawings/page_*.png"))
        self.plates = sorted(glob.glob(T + "/vpii/plates/plate_*.png")) + sorted(glob.glob(F + "/VPII/print/plates/plate_*.png"))
        self.maps = sorted(glob.glob(T + "/resin/accuracy/map_*.png"))
        self.T, self.F = T, F
        lead = BEAT
        def beats(x): return math.ceil(x / BEAT - 1e-6) * BEAT
        v = vo
        self.s5b = lead + v["VO5a"] + 0.5
        self.s8b = lead + v["VO8a"] + 0.7
        self.s8c = self.s8b + v["VO8b"] + 0.6
        durs = [beats(lead + v["VO1"] + 0.9), beats(lead + v["VO2"] + 0.6), beats(lead + v["VO3"] + 0.7),
                beats(lead + v["VO4"] + 0.6), beats(self.s5b + v["VO5b"] + 0.8), beats(lead + v["VO6"] + 2.0),
                beats(lead + v["VO7"] + 0.8), beats(self.s8c + 3.3)]
        self.durs = durs
        self.starts = [sum(durs[:i]) for i in range(8)]
        self.total = sum(durs)
        s = self.starts
        self.cues = [("VO1", s[0] + lead), ("VO2", s[1] + lead), ("VO3", s[2] + lead), ("VO4", s[3] + lead),
                     ("VO5a", s[4] + lead), ("VO5b", s[4] + self.s5b), ("VO6", s[5] + lead), ("VO7", s[6] + lead),
                     ("VO8a", s[7] + lead), ("VO8b", s[7] + self.s8b)]
        self.scenes = [self.s1, self.s2, self.s3, self.s4, self.s5, self.s6, self.s7, self.s8]

    # 1 ---------------------------------------------------------------- Khởi đầu
    def s1(self, cv, d, t, T):
        shots = ["", "_side", "_back", "_side2", "_full", "_side", "_back", "_full"]
        cut = BEAT / 2; n = len(shots)
        if t < n * cut:
            i = int(t / cut); p = (t - i * cut) / cut
            fit(cv, feathered(self.C + shots[i] + ".png"), 960, 540, 1800, lerp(890, 930, eo(p)), static=False)
            return {"flash": 0.55 * (1 - p) ** 3}
        u = t - n * cut
        fit(cv, self.hero, lerp(960, 1330, eo(u / 0.6)), 540, 900, 930)
        a = eo(ramp(u, 0.25, 0.9)); sl = (1 - a) * 60
        text(d, 150 - sl, 388, "VIPLA", 190, WHITE, a, track=22)
        bar(d, 156, 606, 156 + 640 * eo(ramp(u, 0.5, 1.3)), 610, GOLD)
        text(d, 156 + sl, 640, "VPII TUSKER", 64, GOLD, eo(ramp(u, 0.7, 1.3)), track=14)
        text(d, 158, 740, "FROM ONE CONCEPT IMAGE TO A PRINT-READY ROBOT", 24, GREY, eo(ramp(u, 1.3, 2.0)), bold=False, track=4)
        return {"flash": 0.8 * (1 - clamp(u / 0.25)) ** 2}

    # 2 ---------------------------------------------------------------- Tìm ra hình dáng
    def s2(self, cv, d, t, T):
        tA = BEAT + self.vo["VO2"] * 0.31
        tC = BEAT + self.vo["VO2"] * 0.71
        C0 = self.T + "/concept/tusker_%s_s1001_v01.png"
        if t < tA:
            q = eio(ramp(t, 1.5, 2.2))                      # ảnh a lớn dần, b và c lùi sang phải
            for i, k in enumerate("abc"):
                p = eo(ramp(t, 0.1 + 0.18 * i, 0.6 + 0.18 * i))
                if i == 0:
                    fit(cv, load(C0 % k), lerp(620, 520, q), 540 + (1 - p) * 120, 900, lerp(780, 930, q), p, static=False)
                else:
                    fit(cv, load(C0 % k), lerp(620 + 440 * i, 1230 + 330 * (i - 1), q), lerp(548, 330, q) + (1 - p) * 120, 900, lerp(780, 500, q), p * lerp(1, 0.45, q), static=False)
            text(d, 110, 92, "v01", 90, GOLD, eo(t / 0.4))
            a = eo(ramp(t, 2.3, 2.8))
            text(d, 1070, 700, "THE AI DREW", 54, WHITE, a, track=3)
            text(d, 1070, 768, "REAL ELEPHANT HEADS", 54, GOLD, a, track=3)
            bar(d, 1072, 846, 1072 + 600 * eo(ramp(t, 2.4, 3.2)), 849, GOLD)
            text(d, 1072, 870, "ROUND 1  ·  THREE DIRECTIONS", 24, GREY, eo(ramp(t, 2.8, 3.3)), bold=False, track=4)
            return {"flash": 0.4 * (1 - clamp(abs(t - 1.5) / 0.2)) if t >= 1.5 else 0}
        if t < tC:
            L = self.concepts; n = len(L)
            p = ramp(t, tA, tC); q = p ** 0.85 * (n - 1)
            i = int(q)
            for j, al, bw, bh in ((-1, 0.40, 470, 640), (1, 0.40, 470, 640), (0, 1.0, 640, 850)):
                if 0 <= i + j < n:
                    fit(cv, load(L[i + j]), 960 + j * 600, 505, bw, bh, al)
            v = re.search(r"_v(\d+)", L[i]).group(1)
            text(d, 940, 952, "v" + v, 44, GOLD, anchor="r")
            text(d, 980, 962, f"CONCEPT {i + 1:02d}", 28, WHITE, track=4)
            return {"flash": 0.6 * (1 - clamp((t - tA) / 0.2))}
        u = t - tC
        fit(cv, self.hero, 470, 540, 800, lerp(900, 930, eio(u / (T - tC))), static=False)
        for i, sfx in enumerate(("_side", "_back", "_side2")):
            p = eo(ramp(u, 0.5 + 0.35 * i, 0.9 + 0.35 * i))
            blit(cv, feathered(self.C + sfx + ".png"), 1040 + 320 * i, 420 + (1 - p) * 40, 440, p, static=p >= 1)
        a = eo(ramp(u, 0.1, 0.5))
        d.rounded_rectangle((880, 110, 1150, 172), 6, outline=GOLD + (int(255 * a),), width=3)
        text(d, 1015, 124, "SELECTED", 32, GOLD, a, anchor="m", track=6)
        a = eo(ramp(u, 1.4, 1.9))
        text(d, 884, 700, "v01  →  v09   ·   ~50 CONCEPTS", 46, WHITE, a, track=3)
        bar(d, 886, 772, 886 + 780 * eo(ramp(u, 1.5, 2.3)), 775, GOLD)
        text(d, 886, 800, "GLOSS WHITE  ·  CARBON CORE  ·  TWIN TUSK BLADES", 25, GREY, eo(ramp(u, 1.9, 2.5)), bold=False, track=3)
        return {"flash": 0.9 * (1 - clamp(u / 0.3)) ** 2}

    # 3 ---------------------------------------------------------------- Vấn đề đầu tiên
    def s3(self, cv, d, t, T):
        v = self.vo["VO3"]; t10 = BEAT + v * 0.33; t47 = BEAT + v * 0.80
        fit(cv, self.hero, 350, 585, 660, 850)
        p = eo(ramp(t, BEAT, BEAT + 0.5))
        m = eio(ramp(t, t47 - 0.25, t47 + 0.25))
        spot(cv, 1570, 585, 460)
        fit(cv, keyed(self.T + "/shell/renders/dung_yen_000.png", crop=True), 1570 + (1 - p) * 120, 590, 600, 830, p * (1 - m), static=p >= 1)
        if m > 0:
            fit(cv, keyed(self.maps[0], up=3, crop=True), 1570, 590, 600, 830, m)
        text(d, 350, 96, "CONCEPT", 30, WHITE, eo(t / 0.5), anchor="m", track=8)
        text(d, 1570, 96, "FIRST ARMOR  ·  VPI FRAME", 30, WHITE, p, anchor="m", track=8)
        bar(d, 700, 200, 703, 200 + 700 * eo(t / 0.7), GOLD, 0.7); bar(d, 1217, 200, 1220, 200 + 700 * eo(t / 0.7), GOLD, 0.7)
        a = eo(ramp(t, t10, t10 + 0.4))
        if a > 0:
            text(d, 960, 250, "10/10", 110, GOLD, a, anchor="m")
            text(d, 960, 380, "TECHNICAL CRITERIA", 28, WHITE, a, anchor="m", track=5)
            for i in range(10):
                q = eo(ramp(t, t10 + 0.08 * i, t10 + 0.08 * i + 0.2))
                bar(d, 795 + i * 34, 430, 795 + i * 34 + 24 * q, 440, GOLD, a)
        if t >= t47 - 0.1:
            q = ramp(t, t47 - 0.1, t47 + 0.9)
            text(d, 960, 520, countup(47, q) + "%", 200, RED, eo(q * 3), anchor="m")
            text(d, 960, 740, "MATCH TO CONCEPT", 28, WHITE, eo(q * 2), anchor="m", track=6)
            text(d, 960, 790, "GREEN = MATCH  ·  RED = MISMATCH", 20, GREY, eo(q * 2), anchor="m", bold=False, track=3)
        return {"flash": 0.7 * (1 - clamp(abs(t - t47) / 0.18)) if t >= t47 else 0}

    # 4 ---------------------------------------------------------------- Đụng giới hạn
    def s4(self, cv, d, t, T):
        v = self.vo["VO4"]; tB = BEAT + v * 0.60
        if t < tB:
            nm = len(self.maps); i = int(t / (2 * BEAT)) % nm
            spot(cv, 520, 590, 480, 20)
            fit(cv, keyed(self.maps[i], up=3, crop=True), 520, 600, 900, 800)
            pulse = 0.06 * (1 - ((t / BEAT) % 1))
            bar(d, 0, BAR, 1040, H - BAR, RED, pulse)
            text(d, 80, 96, f"ACCURACY MAP  ·  VIEW {i * 360 // nm:03d}°", 30, WHITE, 1, track=6)
            text(d, 80, 138, "RED = DOES NOT MATCH THE CONCEPT", 22, GREY, 1, bold=False, track=3)
            # thanh đo: thử nhiều lần, đụng trần 81
            tries = [47, 61, 70, 76, 79, 81, 81, 81]
            st = tB / len(tries); k = min(int(t / st), len(tries) - 1); q = (t - k * st) / st
            prev = tries[k - 1] if k else 30
            val = lerp(prev, tries[k], eo(q * 2.2))
            hit = k >= 5
            shake = (math.sin(t * 70) * 7 * (1 - clamp(q * 2.5))) if hit else 0
            x0, x1, y = 1130, 1790, 640
            text(d, 1130 + shake, 300, f"{val:.0f}%", 230, RED if hit else WHITE)
            bar(d, x0, y, x1, y + 16, (60, 66, 76))
            bar(d, x0, y, x0 + (x1 - x0) * val / 100 + shake, y + 16, RED if hit else WHITE)
            xl = x0 + (x1 - x0) * 0.81
            a = eo(ramp(t, 4 * st, 5 * st))
            bar(d, xl, y - 44, xl + 5, y + 60, GOLD, a)
            text(d, 1130, 742, "81%  –  THE LIMIT", 56, GOLD, eo(ramp(t, 5 * st, 5 * st + 0.4)), track=3)
            text(d, 1132, 824, "NO RIGID ARMOR ON THIS FRAME CAN PASS IT", 23, GREY, eo(ramp(t, 5.4 * st, 6 * st)), bold=False, track=3)
            return {"flash": 0.5 * (1 - clamp((t - 5 * st) / 0.2)) if t >= 5 * st else 0,
                    "glitch": 1.0 if hit and q < 0.12 else 0}
        u = t - tB
        spot(cv, 520, 540, 560)
        fit(cv, keyed(self.F + "/VPI/images/frame_front.png", crop=True), 520, 540, 900, 900, eo(u / 0.4), static=False)
        text(d, 1010, 250, "THE ARMOR", 76, WHITE, eo(ramp(u, 0.2, 0.6)), track=4)
        text(d, 1010, 340, "WASN'T THE PROBLEM.", 76, WHITE, eo(ramp(u, 0.2, 0.6)), track=4)
        text(d, 1010, 470, "THE FRAME WAS.", 110, GOLD, eo(ramp(u, 1.7, 2.1)), track=4)
        rows = [("UPPER ARM", 67), ("SHOULDER", 67), ("HAND", 54), ("FOOT", 54)]
        for i, (nm, pc) in enumerate(rows):
            a = eo(ramp(u, 2.4 + 0.25 * i, 2.8 + 0.25 * i)); y = 660 + i * 54
            text(d, 1012, y, nm, 26, WHITE, a, track=4)
            bar(d, 1260, y + 8, 1260 + 480, y + 22, (60, 66, 76), a)
            bar(d, 1260, y + 8, 1260 + 480 * pc / 100 * a, y + 22, RED, a)
            text(d, 1760, y, f"{pc}%", 26, RED, a)
        text(d, 1012, 890, "FRAME SURFACE OUTSIDE THE CONCEPT VOLUME", 21, GREY, eo(ramp(u, 3.2, 3.8)), bold=False, track=3)
        return {"flash": 0.8 * (1 - clamp(u / 0.25)) ** 2, "glitch": 1.0 if u < 0.15 else 0}

    # 5 ---------------------------------------------------------------- Thay đổi cách tiếp cận
    def s5(self, cv, d, t, T):
        tB = self.s5b - 0.15
        if t < tB:
            S, F = self.T + "/sculpt", self.F + "/VPII"
            cards = [("01", "CONCEPT", feathered(self.C + "_full.png")),
                     ("02", "3D VOLUME", keyed(S + "/prev_mesh_concept_hy_s7_000.png")),
                     ("03", "SKELETON", keyed(F + "/skeleton_180.png")),
                     ("04", "JOINT MODULES", keyed(F + "/modules_225.png")),
                     ("05", "FRAME", keyed(F + "/frame_225.png"))]
            step = (tB - 1.2) / len(cards)
            act = min(int(max(t - 0.5, 0) / step), len(cards) - 1)
            text(d, 150, 96, "CONCEPT FIRST.", 46, WHITE, eo(t / 0.4), track=4)
            text(d, 600, 96, "FRAME SECOND.", 46, GOLD, eo(ramp(t, 0.5, 0.9)), track=4)
            for i, (no, nm, im) in enumerate(cards):
                p = eo(ramp(t, 0.5 + i * step, 0.5 + i * step + 0.35))
                if p <= 0: continue
                x = 240 + 360 * i; on = i == act
                if on: spot(cv, x, 540, 330, 34)
                blit(cv, im, x, 548, 600 * (0.9 + 0.1 * p), p * (1.0 if on else 0.55), static=p >= 1)
                text(d, x, 880, no, 24, GOLD, p, anchor="m")
                text(d, x, 914, nm, 26, WHITE if on else GREY, p, anchor="m", track=4)
                if i:
                    bar(d, x - 230, 926, x - 230 + 100 * p, 929, GOLD, p)
            return {"flash": 0.45 * (1 - clamp(((t - 0.5) % step) / 0.18)) if t > 0.5 else 0,
                    "glitch": 1.0 if t < 0.12 else 0}
        u = t - tB
        ang = ["frame_180.png", "frame_225.png", "frame_270.png", "frame_225.png"]
        i = int(u / BEAT) % len(ang)
        spot(cv, 540, 540, 600, 30)
        fit(cv, keyed(self.F + "/VPII/" + ang[i]), 540, 540, 900, 930)
        items = [(22, "SERVOS", 0.15), (33, "GEARS", 0.15 + self.vo["VO5b"] * 0.20), (267, "MOUNTING HOLES", 0.15 + self.vo["VO5b"] * 0.40)]
        for k, (n, nm, t0) in enumerate(items):
            q = ramp(u, t0, t0 + 0.8); a = eo(q * 3); y = 200 + k * 215
            text(d, 1380, y, countup(n, q), 180, GOLD if k == 2 else WHITE, a, anchor="r")
            text(d, 1420, y + 96, nm, 40, WHITE, a, track=6)
            bar(d, 1420, y + 150, 1420 + 330 * eo(q), y + 153, GOLD, a)
        text(d, 1090, 880, "ALL COMPUTED FROM ONE MODEL", 28, GREY, eo(ramp(u, 0.15 + self.vo["VO5b"] * 0.66, 0.6 + self.vo["VO5b"] * 0.66)), bold=False, track=6)
        return {"flash": 0.9 * (1 - clamp(u / 0.25)) ** 2}

    # 6 ---------------------------------------------------------------- Kiểm chứng chuyển động
    def s6(self, cv, d, t, T):
        sp = 0.75 + 0.45 * (0.5 - 0.5 * math.cos(2 * math.pi * t / (4 * BEAT)))       # tua nhanh/chậm theo ô nhịp
        ph = t * 26 * 0.95 + 4.5 * math.sin(2 * math.pi * t / (4 * BEAT))
        n = len(self.dance); m = len(self.demo)
        for x, off, al in ((310, 0, 0.55), (1610, m // 2, 0.55)):
            spot(cv, x, 440, 300, 18)
            blit(cv, keyed(self.demo[(int(t * 22) + off) % m]), x, 440, 600, al * eo(ramp(t, 0.4, 0.9)))
        spot(cv, 960, 540, 600, 34)
        blit(cv, keyed(self.dance[int(ph) % n]), 960, 540, 930, eo(t / 0.3))
        q = ramp(t, 0.3, T * 0.62)
        text(d, 150, 96, "MOTION SIMULATION  ·  BEFORE PRINTING", 28, WHITE, eo(t / 0.5), track=6)
        text(d, 150, 780, f"{int(290 * q):03d}", 150, WHITE, eo(t / 0.5))
        text(d, 154, 930, "POSES", 30, GREY, eo(t / 0.5), track=10)
        t0 = BEAT + self.vo["VO6"] * 0.78
        a = eo(ramp(t, t0, t0 + 0.3))
        text(d, 1770, 780, "0", 150, GOLD, a, anchor="r")
        text(d, 1770, 930, "COLLISIONS", 30, GOLD, a, anchor="r", track=10)
        return {"flash": max(0.8 * (1 - clamp(t / 0.25)) ** 2, 0.6 * (1 - clamp(abs(t - t0) / 0.15)) if t >= t0 else 0)}

    # 7 ---------------------------------------------------------------- Hoàn thiện thiết kế
    def s7(self, cv, d, t, T):
        v = self.vo["VO7"]; tB = BEAT + v * 0.66
        rounds = [62.3, 72.3, 81.7, 80.2, 79.7, 86.0]
        if t < tB:
            i = (4 + int(t / (BEAT / 2))) % len(self.views)
            spot(cv, 500, 540, 600, 30)
            fit(cv, keyed(self.views[i]), 500, 540, 900, 930, eo(t / 0.3))
            x0, x1, yb, yt = 1040, 1780, 860, 330
            Y = lambda pc: yb - (pc - 40) / 60 * (yb - yt)
            text(d, 1040, 96, "SIX ARMOR ITERATIONS", 28, WHITE, eo(t / 0.5), track=6)
            times = [BEAT + v * f for f in (0.24, 0.33, 0.42, 0.49, 0.52, 0.58)]
            cur = None
            for k, (pc, t0) in enumerate(zip(rounds, times)):
                q = eo(ramp(t, t0, t0 + 0.35))
                if q <= 0: continue
                cur = (k, pc, ramp(t, t0, t0 + 0.5))
                xb = x0 + k * 124; main = k in (0, 1, 2, 5)
                col = GOLD if k == 5 else WHITE if main else (110, 116, 126)
                bar(d, xb, lerp(yb, Y(pc), q), xb + 84, yb, col)
                text(d, xb + 42, yb + 14, f"R{k + 1}", 24, GREY, q, anchor="m")
                if not main: text(d, xb + 42, Y(pc) - 34, f"{pc:.0f}", 24, GREY, q, anchor="m")
            a = eo(ramp(t, 0.6, 1.2)); y90 = Y(90)
            for xx in range(x0, x1, 28): bar(d, xx, y90, xx + 14, y90 + 3, GOLD, a * 0.9)
            text(d, x1, y90 - 36, "90% GATE", 24, GOLD, a, anchor="r", track=4)
            if cur and cur[0] in (0, 1, 2, 5):
                k, pc, q = cur
                text(d, x1, 150, f"{round(pc)}%", 150, GOLD if k == 5 else WHITE, eo(q * 3), anchor="r")
            text(d, 1040, 936, "86.0% INCLUDES 9 PARTS STILL GLUED  ·  79.7% PINNED PARTS ONLY", 20, GREY, eo(ramp(t, times[5] + 0.3, times[5] + 0.9)), bold=False, track=2)
            fl = [0.5 * (1 - clamp((t - t0) / 0.15)) for t0 in times if t >= t0]
            return {"flash": max([0.8 * (1 - clamp(t / 0.25)) ** 2] + fl)}
        u = t - tB
        pg = blueprint(self.pages[int(u / (3 / FPS)) % len(self.pages)])
        blit(cv, pg, 560, 470, 600, eo(u / 0.3), static=True)
        d.rectangle((560 - 424, 470 - 300, 560 + 424, 470 + 300), outline=GOLD + (160,), width=2)
        for k, p in enumerate(self.plates[:10]):
            q = eo(ramp(u, 0.3 + 0.09 * k, 0.55 + 0.09 * k))
            if q <= 0: continue
            x = 1180 + (k % 2) * 330 + 150; y = 200 + (k // 2) * 120 + 60 - 20
            blit(cv, blueprint(p, (215, 190, 130)), x, y, 104 * (0.8 + 0.2 * q), q, static=q >= 1)
        tx = [(42, "ARMOR PARTS"), (16, "A3 DRAWINGS"), (10, "PRINT BEDS")]
        for k, (n, nm) in enumerate(tx):
            q = ramp(u, 0.25 + 0.3 * k, 1.0 + 0.3 * k); a = eo(q * 3); x = 180 + k * 560
            text(d, x, 838, countup(n, q), 110, GOLD if k == 0 else WHITE, a)
            text(d, x + 150, 884, nm, 30, WHITE, a, track=5)
        text(d, 150, 96, "62%  →  72%  →  82%  →  86%", 30, GREY, 1, track=5)
        return {"flash": 0.9 * (1 - clamp(u / 0.25)) ** 2}

    # 8 ---------------------------------------------------------------- Kết thúc
    def s8(self, cv, d, t, T):
        v = self.vo["VO8a"]; tB, tC = self.s8b - 0.2, self.s8c
        front = keyed(self.views[4 % len(self.views)])      # dung_yen_180 = nhìn từ trước
        if t < tB:
            fit(cv, self.hero, 480, 470, 800, 680)
            spot(cv, 1440, 480, 520, 30)
            fit(cv, front, 1440, 470, 800, 690, eo(t / 0.4), static=False)
            bar(d, 958, BAR + 30, 962, 800, GOLD, 0.8)
            bar(d, 0, BAR, W, 118, (0, 0, 0), 0.55)
            text(d, 480, 76, "CONCEPT", 28, WHITE, 1, anchor="m", track=8)
            text(d, 1440, 76, "VPII TUSKER  ·  DESIGN", 28, WHITE, 1, anchor="m", track=8)
            a = eo(ramp(t, 0.3, 0.7))
            d.rounded_rectangle((770, 128, 1150, 180), 6, fill=BG + (int(235 * a),), outline=RED + (int(255 * a),), width=2)
            text(d, 960, 140, "NOT PRINTED YET", 26, RED, a, anchor="m", track=5)
            x0, x1, y = 260, 1660, 905
            X = lambda pc: x0 + (pc - 60) / 40 * (x1 - x0)
            bar(d, 0, 820, W, H - BAR, BG, 0.86)
            bar(d, x0, y, x1, y + 14, (60, 66, 76))
            q = eo(ramp(t, BEAT + v * 0.18, BEAT + v * 0.42))
            bar(d, x0, y, lerp(x0, X(86), q), y + 14, WHITE)
            text(d, X(86), 838, countup(86, q) + "%", 52, WHITE, eo(q * 2), anchor="m")
            a = eo(ramp(t, BEAT + v * 0.52, BEAT + v * 0.60))
            bar(d, X(90), y - 16, X(90) + 4, y + 30, GOLD, a)
            text(d, X(90), 938, "90% GATE", 26, GOLD, a, anchor="m", track=4)
            a = eo(ramp(t, BEAT + v * 0.78, BEAT + v * 0.86))
            bar(d, X(93.5), y - 16, X(93.5) + 4, y + 30, GREY, a)
            text(d, X(93.5) + 16, 846, "93.5% CEILING", 26, GREY, a, track=4)
            return {"flash": 0.8 * (1 - clamp(t / 0.25)) ** 2}
        if t < tC:
            u = t - tB; L = self.vo["VO8b"] + 0.8
            parts = [(self.hero, "AN IDEA THAT BEGAN AS AN IMAGE"), (keyed(self.F + "/VPII/frame_225.png"), "A MACHINE BUILT IN CODE"),
                     (keyed(self.views[5 % len(self.views)]), "A ROBOT BECOMING REAL")]
            seg = L / 3
            for k, (im, cap) in enumerate(parts):
                a = eio(ramp(u, k * seg - 0.25, k * seg + 0.3)) * (1 - eio(ramp(u, (k + 1) * seg - 0.25, (k + 1) * seg + 0.3)) if k < 2 else 1)
                if a <= 0: continue
                p = ramp(u, k * seg - 0.25, (k + 1) * seg + 0.3)
                if k: spot(cv, 960, 500, 600, int(30 * a))
                fit(cv, im, 960, 490, 1700, lerp(780, 820, p), a, static=False)
                text(d, 960, 936, cap, 34, GOLD if k == 2 else WHITE, a ** 4, anchor="m", track=10)
            return {"flash": 0.5 * (1 - clamp(u / 0.2))}
        u = t - tC
        logo = load(self.V + "/brand/logo/vipla-logo_a_s1001_v01.png")
        a = eo(u / 0.5) * (1 - ramp(u, T - tC - 0.5, T - tC))
        bar(d, 0, 0, W, H, logo.getpixel((4, 4))[:3], a)
        blit(cv, logo, 960, 540, lerp(820, 860, eo(u / 3.0)), a)
        return {"flash": 0.9 * (1 - clamp(u / 0.3)) ** 2, "nohud": a}

    # ---------------------------------------------------------------- khung hình
    def frame(self, tg):
        si = max(i for i in range(8) if tg >= self.starts[i] - 1e-9)
        t = tg - self.starts[si]; T = self.durs[si]
        if NOW[0] != si + 1:                               # sang cảnh mới: bỏ ảnh đã nhớ của cảnh trước
            _rs.clear()
            for k in [k for k in _cache if k != self.C + "_full.png" and k[0] != "spot"]: del _cache[k]
        NOW[0] = si + 1
        cv = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(cv, "RGBA")
        fx = self.scenes[si](cv, d, t, T) or {}
        hud = 1 - fx.get("nohud", 0)
        if hud > 0:
            bar(d, 0, 0, W, BAR, (0, 0, 0), hud); bar(d, 0, H - BAR, W, H, (0, 0, 0), hud)
            text(d, 60, 20, "VIPLA", 22, WHITE, hud, track=6)
            text(d, 170, 20, "VPII TUSKER", 22, GOLD, hud, track=6)
            text(d, W - 60, 20, f"{si + 1:02d} / 08   {CHAPTERS[si]}", 22, GREY, hud, anchor="r", track=5)
            bar(d, 0, H - 4, W * tg / self.total, H, GOLD, hud)
        arr = np.asarray(cv).astype(np.float32)
        arr *= VIG
        fl = fx.get("flash", 0)
        if si and t < 0.1: fx["glitch"] = 1.0
        if fx.get("glitch"):
            rng = np.random.default_rng(int(tg * FPS))
            for _ in range(7):
                y = int(rng.integers(BAR, H - BAR - 60)); hh = int(rng.integers(8, 70)); sh = int(rng.integers(-90, 90))
                arr[y:y + hh] = np.roll(arr[y:y + hh], sh, axis=1)
            arr[..., 0] = np.roll(arr[..., 0], 10, axis=1); arr[..., 2] = np.roll(arr[..., 2], -10, axis=1)
        if fl > 0: arr += (255 - arr) * min(fl, 1) * 0.55
        arr += GRAIN[int(tg * FPS) % len(GRAIN)]
        return np.clip(arr, 0, 255).astype(np.uint8)


def make_globals():
    global VIG, GRAIN
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    VIG = (1 - 0.30 * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None].astype(np.float32)
    rng = np.random.default_rng(1)
    GRAIN = [np.repeat(rng.normal(0, 2.2, (H, W, 1)).astype(np.float32), 3, axis=2) for _ in range(5)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vipla", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--stills", help="danh sách giây, cách nhau dấu phẩy: chỉ xuất ảnh")
    a = ap.parse_args()
    V = a.vipla.rstrip("/\\"); vo_dir = V + "/showreel/vo"
    vo = {}
    for p in glob.glob(vo_dir + "/VO*.wav"):
        with wave.open(p) as w: vo[os.path.basename(p)[:-4]] = w.getnframes() / w.getframerate()
    need = ["VO1", "VO2", "VO3", "VO4", "VO5a", "VO5b", "VO6", "VO7", "VO8a", "VO8b"]
    miss = [k for k in need if k not in vo]
    if miss: sys.exit(f"thiếu lời đọc: {miss} trong {vo_dir}")
    os.makedirs(a.out, exist_ok=True)
    make_globals()
    R = Reel(V, vo)
    print(f"tổng {R.total:.2f} s · cảnh: " + ", ".join(f"{s:.2f}" for s in R.starts))
    if a.stills:
        for s in a.stills.split(","):
            tg = float(s); Image.fromarray(R.frame(tg)).save(f"{a.out}/still_{tg:07.2f}.png")
        return
    json.dump({"fps": FPS, "bpm": 128, "beat_s": BEAT, "total_s": R.total,
               "scenes": [{"n": i + 1, "chapter": CHAPTERS[i], "start_s": round(R.starts[i], 3), "dur_s": round(R.durs[i], 3)} for i in range(8)],
               "vo": [{"id": k, "start_s": round(t, 3), "dur_s": round(vo[k], 3)} for k, t in R.cues]},
              open(a.out + "/timeline.json", "w", encoding="utf-8"), indent=1)
    # tiếng: đặt từng câu đúng mốc
    vo_wav = a.out + "/vo_mix.wav"
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for k, _ in R.cues: cmd += ["-i", f"{vo_dir}/{k}.wav"]
    fc = "".join(f"[{i}:a]aresample=48000,adelay={int(t * 1000)}:all=1[a{i}];" for i, (_, t) in enumerate(R.cues))
    fc += "".join(f"[a{i}]" for i in range(len(R.cues))) + f"amix=inputs={len(R.cues)}:normalize=0,apad=whole_dur={R.total:.3f}[m]"
    subprocess.run(cmd + ["-filter_complex", fc, "-map", "[m]", "-ac", "2", vo_wav], check=True)
    mp4 = a.out + "/vipla_vpii_tusker_showreel_vo.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", vo_wav, "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    n = int(round(R.total * FPS))
    for i in range(n):
        ff.stdin.write(R.frame(i / FPS).tobytes())
        if i % 300 == 0: print(f"{i}/{n}", flush=True)
    ff.stdin.close()
    if ff.wait(): sys.exit("ffmpeg lỗi")
    print("xong:", mp4)
    print("ảnh bị cắt:", len(CUT), sorted({c[0] for c in CUT}) if CUT else "không có")


if __name__ == "__main__":
    main()

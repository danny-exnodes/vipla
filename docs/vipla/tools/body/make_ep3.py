"""Ghép tập 3: khung robot (render.sh), khung logo 3D, chữ, tiếng (sound.py) thành MP4.

    "$VIPLA_PY" docs/vipla/tools/body/make_ep3.py <khung robot> <khung logo> <tiếng.wav> <ra.mp4> [--h 1080] [--cq 19] [--tu giây] [--den giây] [--anh giây,giây <thư mục>]

Chữ chỉ ở cột trái (31 % bề ngang) và hàng trên cùng. Phông Be Vietnam Pro, vàng #D9A63F theo docs/vipla/brand/README.md."""
import argparse
import pathlib
import subprocess
import sys
import threading

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import plan as P  # noqa: E402

BR = P.ROOT / "docs/vipla/brand"
WHITE, GOLD, GREY, NEN = (240, 240, 236), (217, 166, 63), (138, 144, 152), (13, 15, 19)
SIM = "3D SIMULATION  ·  NOT PRINTED YET"
LOGO0, T3D, T2D, END = 104, 116.0, 122.0, 127.0                         # khung logo ứng với giây 116: cú bấm (khung 164) rơi đúng giây 118
CH = [(0, "PREVIOUSLY", 0), (6, "THE BODY", 1), (28, "HIPS", 2), (38, "TORSO", 3), (52, "ARMS", 4), (76, "HEAD", 5), (92, "", 6), (100, "IN MOTION", 6), (116, None, 6)]
# (từ, tới, dòng nhỏ vàng, tựa, cỡ tựa, dòng phụ)
TX = [(.5, 5.7, "PREVIOUSLY", "THE LEGS", 66, ""), (6.4, 11.8, "EPISODE 03", "THE BODY", 88, "FROM THE HIPS UP"),
      (28.1, 37.7, "MODULE 1", "HIPS", 66, "PLUG  ·  TURN  ·  LOCK"), (38.2, 41.9, "MODULE 2", "TORSO", 66, "FRAME FIRST, ARMOUR AFTER"), (42.1, 47.4, "MODULE 2", "TORSO", 66, "TWO COPPER LINES"), (47.6, 51.7, "MODULE 2", "TORSO", 66, "CHEST  ·  WAIST LOCK"),
      (52.2, 61.8, "MODULE 3", "LEFT ARM", 60, "SELF-LIFTING CAP"), (62.0, 67.7, "MODULE 3", "LEFT ARM", 60, "TWO-PIECE BLADE"), (68.2, 75.7, "MODULE 3", "RIGHT ARM", 56, "MAKE IT TWO"), (76.2, 91.6, "MODULE 4", "HEAD", 66, "BLACK GLASS FACE"),
      (100.5, 111.7, "LEGS + BODY", "IN MOTION", 58, ""), (112.0, 115.9, "VPII", "TUSKER", 100, "")]
FACT = [(15.0, "500+", "PARTS"), (19.0, "0", "SCREWS"), (21.0, "0", "GLUE")]
FLASH = [(12.0, .30), (14.0, .38), (50.0, .10), (74.0, .10), (100.0, .42), (118.0, .22)]
_f = {}


def font(size, w="SemiBold"):
    if (size, w) not in _f:
        _f[size, w] = ImageFont.truetype(str(BR / f"guideline/fonts/BeVietnamPro-{w}.ttf"), size)
    return _f[size, w]


class Draw:
    """Vẽ chữ theo toạ độ 1920 × 1080, ra đúng cỡ khung."""
    def __init__(s, W, H):
        s.k, s.im = H / 1080, Image.new("RGBA", (W, H), (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def text(s, x, y, t, size, col=WHITE, w="SemiBold", track=0, anchor="l", a=1.0):
        f, tr = font(max(8, round(size * s.k)), w), track * s.k
        W = [f.getlength(c) for c in t]
        n = sum(W) + tr * (len(t) - 1)
        x0 = x * s.k - (n / 2 if anchor == "m" else n if anchor == "r" else 0)
        for c, q in zip(t, W):
            s.d.text((x0, y * s.k), c, font=f, fill=(*col, int(255 * a)), anchor="ls")
            x0 += q + tr
        return n / s.k

    def rect(s, x0, y0, x1, y1, col, a=1.0):
        s.d.rectangle((x0 * s.k, y0 * s.k, x1 * s.k, max(y1 * s.k, y0 * s.k + 1)), fill=(*col, int(255 * a)))

    def paste(s, im, x, y, h, a=1.0):
        q = im.resize((max(1, round(im.width * h / im.height * s.k)), max(1, round(h * s.k))), Image.LANCZOS)
        if a < 1:
            q.putalpha(q.getchannel("A").point(lambda v: int(v * a)))
        s.im.alpha_composite(q, (round(x * s.k), round(y * s.k)))


def crop(f):
    im = Image.open(f).convert("RGBA")
    return im.crop(im.getchannel("A").getbbox())


MARK, LOGO = crop(BR / "logo/v2/files/vipla-mark_white.png"), crop(BR / "logo/v2/files/vipla-logo_color-dark.png")
env = lambda t, a, b, i=.28, o=.28: float(np.clip(min((t - a) / i, (b - t) / o), 0, 1))
out3 = lambda x: 1 - (1 - np.clip(x, 0, 1)) ** 3


def overlay(t, n, W, H):
    """Chữ ở giây kịch bản t; n là số mảnh đã lắp."""
    d = Draw(W, H)
    c = [q for q in CH if q[0] <= t][-1]
    if t < T2D:
        a = 1.0 if t < T3D else max(0.0, 1 - (t - T3D) / .4)
        if a > 0:
            d.paste(MARK, 60, 26, 36, a)
            d.text(126, 53, "VPII TUSKER", 20, WHITE, track=4, a=a)
            if c[1]:
                d.text(1860, 53, f"EP 03   ·   {c[1]}", 20, GREY, track=4, anchor="r", a=a)
            d.text(60, 96, SIM, 18, (165, 170, 177), "Medium", track=3, a=a)     # cột trái: giữa hàng trên có mảnh bay qua sau chữ
    for a, b, cap, title, size, sub in TX:
        e = env(t, a, b)
        if e <= 0:
            continue
        s = float(out3((t - a) / .5))
        d.text(96 - 22 * (1 - s), 286, cap, 21, GOLD, track=6, a=e)
        d.text(96 - 34 * (1 - s), 292 + size * 1.02, title, size, WHITE, "ExtraBold", track=1, a=e)
        y = 292 + size * 1.02 + 26
        d.rect(96, y, 96 + 280 * s, y + 3, GOLD, e)
        if sub:
            d.text(96, y + 42, sub, 19, GREY, "Medium", track=3, a=e)
    for i, (a, big, small) in enumerate(FACT):
        e = env(t, a, 26.5)
        if e > 0:
            s = float(out3((t - a) / .35))
            w = d.text(96 - 30 * (1 - s), 384 + 118 * i, big, 84, GOLD if i else WHITE, "ExtraBold", a=e)
            d.text(96 + w + 18, 384 + 118 * i, small, 34, WHITE, track=3, a=e)
    e = env(t, 28.1, 91.7)
    if e > 0:
        x = d.text(96, 566, f"{n:03d}", 78, GOLD if n == 509 else WHITE, "ExtraBold", a=e)
        d.text(96 + x + 14, 566, "/ 509 PARTS", 22, GREY, track=3, a=e)
    if t < T3D:
        d.rect(0, 1076, 1920 * t / T3D, 1080, GOLD)
    if t >= T2D - .35:                                                 # logo 2D trên nền phẳng
        k = float(np.clip((t - T2D + .35) / .35, 0, 1)) * float(np.clip((END - t) / .45, 0, 1))
        g = Draw(W, H)
        g.rect(0, 0, 1920, 1080, NEN)
        h = 400
        g.paste(LOGO, 960 - LOGO.width * h / LOGO.height / 2, 250, h)
        s = float(out3((t - T2D - .3) / .5))
        if s > 0:
            g.text(960, 790, "NEXT:  TEST PRINT", 34, GOLD, track=8, anchor="m", a=s)
            g.text(960, 1020, "MUSIC PARTLY MADE WITH AI   ·   3D SIMULATION, NOT PRINTED YET", 17, GREY, "Medium", track=2, anchor="m", a=s)
        g.im.putalpha(g.im.getchannel("A").point(lambda v: int(v * (k if t < 126 else 1))))
        if t >= 126.5:
            g.im = Image.alpha_composite(g.im, Image.new("RGBA", g.im.size, (0, 0, 0, int(255 * min(1, (t - 126.5) / .45)))))
        d.im = Image.alpha_composite(d.im, g.im)
    return d.im


def look(W, H):
    """Màu phim của tập 2 (tools/legs/cine_post.py), tính theo cỡ khung."""
    a, k = f"{W}:{H}", H / 1080
    return (f"scale={a}:flags=lanczos,format=gbrp,split=3[a][b][c];[b]scale={W // 2}:{H // 2},colorlevels=rimin=0.62:gimin=0.62:bimin=0.62,gblur=sigma={16 * k:.1f},scale={a}[bloom];"
            f"[c]scale={W // 4}:{H // 4},colorlevels=rimin=0.80:gimin=0.80:bimin=0.80,gblur=sigma={46 * k:.1f}:sigmaV=0.8,colorchannelmixer=rr=0.5:gg=0.8:bb=1.3,scale={a}[streak];"
            "[a][bloom]blend=all_mode=screen:all_opacity=0.45[x];[x][streak]blend=all_mode=screen:all_opacity=0.30[y];[y]curves=all='0/0 0.10/0.105 0.35/0.40 0.7/0.79 1/1',vignette=angle=0.36,noise=alls=2:allf=t,format=rgb24")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("robot")
    a.add_argument("logo")
    a.add_argument("wav")
    a.add_argument("out")
    a.add_argument("--h", type=int, default=1080)
    a.add_argument("--cq", type=int, default=19)
    a.add_argument("--maxrate", default="")
    a.add_argument("--tu", type=float, default=0)
    a.add_argument("--den", type=float, default=END)
    a = a.parse_args()
    H, W = a.h, a.h * 16 // 9
    Z = np.load(P.EP / "state.npz")
    cnt, inv = Z["cnt"], Z["inv"]
    f0, f1 = round(P.T(a.tu) * P.FPS), round(P.T(a.den) * P.FPS)
    nr, l0 = P.NF, P.fr(T3D)
    F = [pathlib.Path(a.robot) / f"f{f:05d}.png" if f < nr else pathlib.Path(a.logo) / f"f{min(LOGO0 + f - l0, 330):05d}.png" for f in range(f0, f1)]
    if not F[-1].exists():                                             # tên khung của logo_sting.py
        F = [p if p.exists() else next(iter(sorted(p.parent.glob(f"*{int(p.stem[1:]):04d}.png"))), p) for p in F]
    miss = [p.name for p in F if not p.exists()]
    if miss:
        sys.exit(f"thiếu {len(miss)} khung, ví dụ {miss[:3]}")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "4", "-f", "image2pipe", "-c:v", "png", "-framerate", str(P.FPS), "-i", "-", "-vf", look(W, H), "-f", "rawvideo", "-"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def feed():
        for p in F:
            dec.stdin.write(p.read_bytes())
        dec.stdin.close()
    threading.Thread(target=feed, daemon=True).start()
    rate = ["-maxrate", a.maxrate, "-bufsize", a.maxrate] if a.maxrate else []
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(P.FPS), "-i", "-", "-ss", str(P.T(a.tu)), "-i", a.wav, "-map", "0:v", "-map", "1:a", "-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq", "-rc", "vbr", "-cq", str(a.cq), "-b:v", "0", *rate,
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    last, prev = None, None
    for f in range(f0, f1):
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            sys.exit(f"hết khung ở {f}")
        t = float(inv[f]) if f < len(inv) else T3D + (f / P.FPS - P.T(T3D))
        n = int(cnt[min(f, len(cnt) - 1)])
        im = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        g = sum(k * np.exp(-(t - x) / .10) for x, k in FLASH if 0 <= t - x < .6)
        dim = min(1, t / .4)
        if g > .004 or dim < 1:
            x = im.astype(np.float32) * dim
            im = (255 - (255 - x) * (1 - g)).clip(0, 255).astype(np.uint8)
        o = np.asarray(overlay(t, n, W, H))
        ys = np.flatnonzero(o[..., 3].any(1))
        if len(ys):
            y0, y1 = ys[0], ys[-1] + 1
            al = o[y0:y1, :, 3:].astype(np.uint16)
            im = im.copy()
            im[y0:y1] = ((im[y0:y1] * (255 - al) + o[y0:y1, :, :3] * al) // 255).astype(np.uint8)
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    dec.stdout.close()
    if enc.wait():
        sys.exit("mã hoá hỏng")
    print("xong", a.out, f1 - f0, "khung", round(pathlib.Path(a.out).stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()

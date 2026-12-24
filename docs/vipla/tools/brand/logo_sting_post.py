"""Hậu kỳ đoạn logo: loé, vệt ngang, tia sáng toả từ khớp, viền màu lúc va, tối góc, hạt phim, mờ dần; ghép tiếng, mã hoá bằng GPU.

    "$VIPLA_PY" docs/vipla/tools/brand/logo_sting_post.py <thư mục khung> <tiếng.wav> <ra.mp4>      thêm --anh <khung> <ra.png>: chỉ xuất một khung"""
import json
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import affine_transform, gaussian_filter, gaussian_filter1d

E = json.loads((pathlib.Path(__file__).resolve().parents[2] / "brand/logo/v2/sting-events.json").read_text(encoding="utf-8"))
N, C, S = E["frames"], E["click"], E["sweep"]
W, H = 1920, 1080
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = (1 - 0.42 * np.clip(np.hypot((xx - W / 2) / W * 1.05, (yy - H / 2) / H * 0.9) * 1.42, 0, 1) ** 2.4)[..., None].astype(np.float32)
RNG = np.random.default_rng(5)
GRAIN = [RNG.standard_normal((H, W, 1)).astype(np.float32) for _ in range(6)]


def read(p):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", f"scale={W}:{H}:flags=lanczos", "-pix_fmt", "rgb48le", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, "<u2").reshape(H, W, 3).astype(np.float32) / 65535


def small(x, k):
    return x[: H // k * k, : W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))


def big(x):
    return np.stack([np.asarray(Image.fromarray(x[..., c]).resize((W, H), Image.BICUBIC)) for c in range(3)], -1)


def zoom(x, c, s):
    """Phóng quanh điểm c (toạ độ 0..1) với tỉ lệ s."""
    o = np.array([c[1] * x.shape[0], c[0] * x.shape[1]])
    return np.stack([affine_transform(x[..., k], [1 / s, 1 / s], o - o / s, order=1, mode="nearest") for k in range(3)], -1)


def look(a, f):
    a = a ** 2.2                                                         # trộn ánh sáng trong không gian tuyến tính
    hit = np.exp(-(f - C) / 7.0) if f >= C else 0.0
    j = E["joint"][f - 1]
    s4 = small(a, 4)
    hot = np.clip(s4 - 0.50, 0, None) * 1.6
    glow = sum(g * np.stack([gaussian_filter(hot[..., c], q) for c in range(3)], -1) for q, g in ((3, 0.26), (11, 0.15), (34, 0.11)))
    st = np.clip(s4 - 0.74, 0, None)
    st = gaussian_filter1d(gaussian_filter1d(st, 1.0, axis=0), 60, axis=1) * np.array([0.5, 0.85, 1.5], np.float32)
    ray = 0
    if C <= f < C + 30 or S <= f < S + 40:                               # tia sáng toả ra từ khớp cầu
        k = hit * 0.75 if f < C + 30 else 0.32 * np.sin(np.pi * (f - S) / 40)
        r = small(a, 8)
        r = np.clip(r - 0.6, 0, None)
        for z in (1.05, 1.10, 1.21, 1.46):
            r = 0.55 * r + 0.55 * zoom(r, j, z)
        ray = big(r.astype(np.float32)) * k
    a = a + big(glow.astype(np.float32)) + big(st.astype(np.float32)) * 0.45 + ray
    if hit > 0.03:                                                       # viền màu tách ra khi va chạm
        d = 0.012 * hit
        a = np.stack([zoom(a[..., :1].repeat(3, -1), j, 1 + d)[..., 0], a[..., 1], zoom(a[..., 2:].repeat(3, -1), j, 1 / (1 + d))[..., 0]], -1)
    a = a / (1 + 0.18 * a) * 1.18     # cuộn nhẹ vùng cháy
    a = np.clip(a * VIG, 0, 1) ** (1 / 2.2)
    a = a + (np.array([-0.006, 0.0, 0.012], np.float32) * (1 - a))         # bóng tối ngả xanh
    a = a + GRAIN[f % 6] * 0.008
    fade = min(1, (f - 1) / 8) * np.clip((N - f) / 14, 0, 1)
    return np.clip(a * fade, 0, 1)


def main():
    src = pathlib.Path(sys.argv[1])
    if "--anh" in sys.argv:
        f, o = int(sys.argv[3]), sys.argv[4]
        Image.fromarray((look(read(src / f"f{f:05d}.png"), f) * 255 + 0.5).astype(np.uint8)).save(o)
        return
    miss = [f for f in range(1, N + 1) if not (src / f"f{f:05d}.png").exists()]
    assert not miss, f"thiếu khung {miss[:8]}"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(E["fps"]), "-i", "-", "-i", sys.argv[2], "-map", "0:v", "-map", "1:a", "-vf", "format=yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                          "-c:v", "h264_nvenc", "-preset", "p7", "-cq", "17", "-b:v", "0", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", sys.argv[3]], stdin=subprocess.PIPE)
    from concurrent.futures import ThreadPoolExecutor
    from collections import deque
    job = lambda f: (look(read(src / f"f{f:05d}.png"), f) * 255 + 0.5).astype(np.uint8).tobytes()
    with ThreadPoolExecutor(3) as ex:                                     # đọc trước vài khung, không giữ cả phim trong RAM
        q, nxt = deque(), 1
        while q or nxt <= N:
            while nxt <= N and len(q) < 6:
                q.append(ex.submit(job, nxt))
                nxt += 1
            p.stdin.write(q.popleft().result())
    p.stdin.close()
    assert p.wait() == 0
    print("xong", sys.argv[3])


main()

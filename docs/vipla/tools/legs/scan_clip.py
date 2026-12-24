"""Soát một clip đã mã hoá: số khung, chỗ hình nhảy mạnh, khung tối và sáng nhất, độ to và đỉnh thật của tiếng; kèm bảng ảnh mẫu trải đều.

    "$VIPLA_PY" docs/vipla/tools/legs/scan_clip.py <clip.mp4> <bảng ảnh.png> [số ảnh mẫu = 36]

Hình nhảy mạnh không hẳn là lỗi (cắt cảnh, chớp trắng, máy đi nhanh): mở đúng khung đó ra xem. Đỉnh thật phải ≤ -1 dBFS, đo trên tệp đã nén."""
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

src, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 36
w, h, cols = 384, 216, 6
p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "2", "-i", src, "-vf", f"scale={w}:{h}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
F = []
while len(b := p.stdout.read(w * h * 3)) == w * h * 3:
    F.append(np.frombuffer(b, np.uint8).reshape(h, w, 3))
assert p.wait() == 0 and F, "ffmpeg không đọc được clip"
g = [f.mean(2) for f in F]
d = np.array([np.abs(b - a).mean() for a, b in zip(g, g[1:])])
L = np.array([x.mean() for x in g])
print(len(F), "khung · nhảy mạnh nhất (độ chênh, khung):", [(round(float(d[i]), 1), int(i) + 2) for i in np.argsort(-d)[:8]])
print("tối nhất", round(float(L.min()), 1), "khung", int(L.argmin()) + 1, "· sáng nhất", round(float(L.max()), 1), "khung", int(L.argmax()) + 1)
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r), re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
print(f"tiếng {m[0][-1]} LUFS, đỉnh thật {m[1][-1]} dBFS" if m[0] and m[1] else "không có tiếng")
S = Image.new("RGB", (w * cols, h * -(-n // cols)))
for k in range(n):
    i = round(k * (len(F) - 1) / max(n - 1, 1))
    S.paste(Image.fromarray(F[i]), (k % cols * w, k // cols * h))
    ImageDraw.Draw(S).text((k % cols * w + 4, k // cols * h + 3), str(i + 1), fill="yellow")
S.save(out)

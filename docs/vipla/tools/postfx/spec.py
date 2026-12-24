"""Vẽ phổ và biên độ của nhiều đoạn nhạc lên một tấm, đặt điểm rơi trùng một mốc, để so bằng mắt.

    "$PFX_PY" docs/vipla/tools/postfx/spec.py <ảnh ra> <dài s> <mốc rơi s> <vạch,vạch,…> <tệp.wav@giây rơi> …"""
import sys

import librosa
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

out, T, X, V = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), [float(v) for v in sys.argv[4].split(",")]
ims = []
for a in sys.argv[5:]:
    f, t = a.rsplit("@", 1)
    y, sr = sf.read(f, always_2d=True)
    y = y.mean(1)
    i, n = int((float(t) - X) * sr), int(T * sr)
    seg, s = np.zeros(n), y[max(i, 0):max(i + n, 0)]
    seg[max(0, -i):max(0, -i) + len(s)] = s[:n - max(0, -i)]
    S = librosa.power_to_db(librosa.feature.melspectrogram(y=seg, sr=sr, n_mels=150, hop_length=n // 900, n_fft=4096), ref=np.max, top_db=70)
    I = Image.fromarray(np.uint8(255 * (S[::-1, :900] + 70) / 70)).convert("RGB").resize((900, 150))
    d = ImageDraw.Draw(I)
    for x, v in enumerate(np.abs(seg[:900 * (n // 900)].reshape(900, -1)).max(1)):
        d.line([(x, 149), (x, 149 - int(min(v, 1.2) * 45))], fill=(255, 120, 40))
    for q in V:
        d.line([(q / T * 900, 0), (q / T * 900, 149)], fill=(0, 255, 255))
    d.text((4, 2), a.replace("\\", "/").rsplit("/", 1)[-1], fill=(255, 255, 0))
    ims.append(np.array(I))
if len(ims) % 2:
    ims.append(np.zeros_like(ims[0]))
h = len(ims) // 2
Image.fromarray(np.concatenate([np.concatenate(ims[:h]), np.concatenate(ims[h:])], 1)).save(out)

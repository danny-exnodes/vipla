"""Đo trống và trầm của các bản phối để so với nhau: dải tần, số cú gõ mỗi giây, cú gõ nổi bao nhiêu, trên loa lớn và loa điện thoại (cắt dưới 150 Hz).

    "$PFX_PY" docs/vipla/tools/postfx/ost_drums.py <a.wav> <b.wav> …"""
import sys

import librosa
import numpy as np

import mixkit as K

sys.stdout.reconfigure(encoding="utf-8")
X, SR, DOAN = K.X, K.SR, {"chủ đề": (52, 68), "chiến đấu": (68, 92), "cuối": (100, 116)}


def do(x, a, b):
    z = x[int(a * SR):int(b * SR)]
    d = 20 * np.log10(np.sqrt(np.convolve(z ** 2, np.ones(960) / 960, "same"))[::480] + 1e-6)
    o = librosa.onset.onset_detect(onset_envelope=np.maximum(0, np.diff(d)), sr=100, hop_length=1, delta=0.07, wait=8)
    return round(len(o) / (b - a), 1), round(float(np.percentile(d, 95) - np.percentile(d, 20)), 1)


for p in sys.argv[1:]:
    y = K.load(p)
    m = y.mean(0)
    nho = X.hp(X.hp(m, 150), 150)
    print(p.replace("\\", "/").split("/")[-2:], "LUFS và đỉnh", K.loud(y), "\n   dải 20-45, 45-90, 90-180, 180-500, 500-2k, 2-6k, 6-16k:", K.bands(y))
    print("   cú gõ mỗi giây, độ nổi dB | loa lớn:", {n: do(X.lp(m, 250), *v) for n, v in DOAN.items()}, "| điện thoại:", {n: do(nho, *v) for n, v in DOAN.items()})

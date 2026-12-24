"""Đo dàn trống trong bản phối (cần các bè rời _trong, _thung, _hoa cạnh tệp): trống to hơn phần còn lại bao nhiêu, và giữa hai cú có bị hở không.

    "$PFX_PY" docs/vipla/tools/postfx/ost_dan.py <bản phối 1.wav> <bản phối 2.wav> …

"hở" = mức trống ở lúc êm nhất (phân vị 10) so với lúc đánh (phân vị 95), dB; càng gần 0 càng liền và vang."""
import pathlib
import sys

import numpy as np

import mixkit as K

sys.stdout.reconfigure(encoding="utf-8")
X, SR = K.X, K.SR
DOAN = {"chủ đề": (52, 68), "chiến đấu": (68, 92), "cuối": (100, 116)}
nho = lambda y: np.stack([X.hp(X.hp(c, 150), 150) for c in y])


def ho(y, a, b):
    m = y[:, int(a * SR):int(b * SR)].mean(0)
    e = 10 * np.log10(np.convolve(m ** 2, np.ones(2400) / 2400, "same")[::480] + 1e-9)
    return round(float(np.percentile(e, 10) - np.percentile(e, 95)), 1)


for p in map(pathlib.Path, sys.argv[1:]):
    B = {n: K.load(p.with_name(f"{p.stem}_{n}.wav")) for n in ("nhac", "day", "hat", "ken", "tram", "trong", "thung", "hoa") if p.with_name(f"{p.stem}_{n}.wav").exists()}
    tr, kh = sum(v for n, v in B.items() if n in ("trong", "thung", "hoa")), sum(v for n, v in B.items() if n not in ("trong", "thung", "hoa"))
    print(p.parent.name, "| trống so với các bè khác (LU):", {n: round(K.loud(tr[:, int(a * SR):int(b * SR)])[0] - K.loud(kh[:, int(a * SR):int(b * SR)])[0], 1) for n, (a, b) in DOAN.items()},
          "| như trên, loa điện thoại:", {n: round(K.loud(nho(tr[:, int(a * SR):int(b * SR)]))[0] - K.loud(nho(kh[:, int(a * SR):int(b * SR)]))[0], 1) for n, (a, b) in DOAN.items()})
    print("     hở giữa hai cú: đủ dải", {n: ho(tr, *v) for n, v in DOAN.items()}, "| điện thoại", {n: ho(nho(tr), *v) for n, v in DOAN.items()})

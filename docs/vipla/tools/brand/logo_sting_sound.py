"""Tiếng cho đoạn diễn hoạt logo: tổng hợp hoàn toàn bằng mã, rơi đúng khung theo sting-events.json, giọng Rê trưởng.

    "$VIPLA_PY" docs/vipla/tools/brand/logo_sting_sound.py <ra.wav>

Dùng lại tiếng kim loại, gió, cú trầm của cine_sound.py (video lắp ráp) để hai bên cùng một chất tiếng."""
import json
import pathlib
import sys
import wave

HERE = pathlib.Path(__file__).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / "legs"))
from cine_sound import X, boom, clank, whoosh  # noqa: E402
import numpy as np  # noqa: E402

E = json.loads((HERE.parents[2] / "brand/logo/v2/sting-events.json").read_text(encoding="utf-8"))
SR, T = X.SR, E["frames"] / E["fps"]
sec = lambda f: (f - 1) / E["fps"]
C, S = sec(E["click"]), sec(E["sweep"])
DRY, SEND = X.stereo(T + 0.02), X.stereo(T + 0.02)


def put(x, at, g, pan=0.0, wet=0.25):
    x = np.asarray(x, np.float32)
    X.add(DRY, x, at=max(0, at), gain=g, pan=pan)
    X.add(SEND, x, at=max(0, at), gain=g * wet, pan=-pan * 0.6)


def bell(f, d=2.4, bright=1.0):
    """Tiếng chuông thuỷ tinh: cơ bản ngân dài, bội âm tắt nhanh."""
    t = X.t_(d)
    y = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / tau) for m, a, tau in ((1, 1, 0.9), (2.0, .45 * bright, .55), (3.01, .28 * bright, .32), (4.23, .16 * bright, .18), (6.8, .10 * bright, .08)))
    return X.norm(y * np.clip(t / 0.003, 0, 1))


def pad(notes, d, fin, fout):
    """Hợp âm dày: mỗi nốt ba dao động lệch cao độ rất nhẹ."""
    t, r = X.t_(d), X.rng_for(7, "pad")
    y = np.zeros_like(t)
    for f in notes:
        for c in (-6, 0, 7):
            q, p = f * 2 ** (c / 1200), r.uniform(0, 6)
            y += sum(np.sin(2 * np.pi * q * k * t + p * k) / k ** 1.5 for k in range(1, 7)) / len(notes)
    return X.fade(X.norm(X.lp(y, 2600)), fin, fout)


# nền: rì trầm dâng dần, tắt hẳn ngay trước cú khớp
t = X.t_(T)
F = t * E["fps"] + 1
bed = np.sin(2 * np.pi * 36.7 * t) + 0.7 * np.sin(2 * np.pi * 73.4 * t + 0.8 * np.sin(2 * np.pi * 0.23 * t)) + 0.35 * np.sin(2 * np.pi * 110.2 * t) + 1.1 * X.lp(X.noise(T, X.rng_for(1, "bed")), 170)
env = np.interp(F, [1, 40, 100, E["click"] - 8, E["click"] - 5, E["click"], E["click"] + 8, 250, E["frames"]], [0.25, 0.45, 0.6, 1.0, 0.0, 0.0, 0.55, 0.35, 0.0])
put(X.norm(bed) * X.lp(env, 20), 0, 0.26, wet=0.1)

# bản vẽ: nét chạy sáng, chùm tiếng thuỷ tinh lấp lánh
r = X.rng_for(4, "ve")
u = np.linspace(0, 1, X.nsamp(1.35))
trace = np.sin(2 * np.pi * np.cumsum(520 + 900 * u ** 1.5 + 14 * np.sin(2 * np.pi * 31 * u)) / SR) * 0.35 + X.bp(r.standard_normal(len(u)), 3500, 9500) * 0.35
put(X.norm(trace) * np.sin(np.pi * u ** 0.6) ** 1.4, sec(4), 0.085, -0.2, 0.7)
for k in range(30):
    f = 587.33 * 2 ** (r.choice([0, 2, 4, 7, 9, 12, 14, 16, 19]) / 12) * r.choice([2, 4])
    put(bell(f, 0.7, 0.5), sec(4 + 1.45 * k + 2 * r.random()), 0.022 + 0.018 * r.random(), r.uniform(-0.8, 0.8), 1.2)

# ráp lớp: gió, đóng, nốt trầm nhẹ
for i, (lay, s, f) in enumerate(E["hit"]):
    d, pan = E["fly"] / E["fps"], -0.55 if s == "L" else 0.55
    size, kind = {"core": (85, "khung"), "gold": (38, "thep"), "plate": (70, "giap")}[lay]
    put(whoosh(d, size, 20 + i), sec(f) - d, 0.22, pan, 0.3)
    put(clank(size, kind, 40 + i), sec(f), 0.46, pan * 0.7, 0.4)
    put(boom(0.9), sec(f), 0.20, pan * 0.2, 0.1)
    put(bell({"core": 146.83, "gold": 880.0, "plate": 293.66}[lay], 1.0, 0.7), sec(f), 0.07, pan, 0.8)

# hai mảnh trôi lại gần: tiếng dâng, nhịp gấp dần, rồi im bặt
d = C - 0.17 - sec(108)
u = np.linspace(0, 1, X.nsamp(d))
rise = np.sin(2 * np.pi * np.cumsum(73.4 * 2 ** (3 * u ** 1.6)) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(110.1 * 2 ** (3 * u ** 1.6)) / SR) + 1.1 * X.hp(X.noise(d, X.rng_for(2, "rise")), 2600)[: len(u)] * u ** 2
put(X.fade(X.norm(rise) * u ** 2.4, 0, 0.012), sec(108), 0.34, 0, 0.35)
q, gap = sec(112), 0.34
while q < C - 0.22:
    tt = X.t_(0.3)
    put(np.sin(2 * np.pi * (46 * tt + 1.7 * (1 - np.exp(-tt / 0.025)))) * np.exp(-tt / 0.09), q, 0.24, 0, 0.1)
    q, gap = q + gap, max(0.11, gap * 0.86)

# CÚ KHỚP
put(clank(90, "giap", 3), C, 0.95, 0, 0.6)
put(clank(60, "thep", 8), C + 0.012, 0.45, 0.2, 0.6)
put(boom(3.0), C, 0.95, 0, 0.25)
tt = X.t_(1.6)
put(X.norm(X.hp(X.noise(1.6, X.rng_for(9, "no")), 1200) * np.exp(-tt / 0.16)), C, 0.24, 0, 0.9)
put(X.norm(np.sin(2 * np.pi * (1600 * 0.09 * (1 - np.exp(-tt / 0.09)) + 90 * tt)) * np.exp(-tt / 0.2)), C, 0.16, 0, 0.5)
u = np.linspace(0, 1, X.nsamp(0.62))                                     # năng lượng chạy dọc khe
zp = np.cumsum(300 + 2600 * u ** 1.3) / SR
put(X.norm(X.bp((2 * (zp % 1) - 1) * (0.6 + 0.4 * np.sin(2 * np.pi * 47 * u)) + 0.5 * r.standard_normal(len(u)), 500, 7000)) * np.sin(np.pi * u ** 0.5) ** 1.2, C + 0.03, 0.15, -0.3, 0.8)
for k in range(46):                                                     # tia lửa rơi lách tách
    a = C + 0.05 + 1.1 * r.random() ** 1.6
    tt = X.t_(0.03)
    put(np.sin(2 * np.pi * r.uniform(3500, 9000) * tt) * np.exp(-tt / 0.004), a, 0.05 * r.uniform(0.3, 1), r.uniform(-0.9, 0.9), 0.8)
put(whoosh(0.75, 90, 77), C + 0.22, 0.30, 0.2, 0.3)                     # máy quay lùi vọt ra

# năm chữ: đóng xuống theo hợp âm Rê trưởng đi lên
for i, ((n, f), hz) in enumerate(zip(E["letters"], (293.66, 440.0, 587.33, 739.99, 880.0))):
    pan = (i - 2) * 0.28
    put(whoosh(0.4, 40, 60 + i), sec(f) - 0.4, 0.10, pan, 0.2)
    put(clank(48 + 10 * (i == 4), "giap", 70 + i), sec(f), 0.40 + 0.08 * (i == 4), pan, 0.5)
    put(boom(1.2 if i < 4 else 2.8), sec(f), 0.30 if i < 4 else 0.60, 0, 0.15)
    put(bell(hz), sec(f), 0.17, pan, 1.1)

# hợp âm kết, vệt sáng quét, lấp lánh rồi tắt dần
end = sec(E["letters"][-1][1])
put(pad((73.42, 146.83, 220.0, 293.66, 369.99, 659.26), T - end, 0.10, 1.6), end, 0.36, 0, 0.6)
u = np.linspace(0, 1, X.nsamp(1.3))
put(X.norm(X.bp(r.standard_normal(len(u)), 4000, 12000)) * np.sin(np.pi * u) ** 3, S - 0.05, 0.06, 0, 1.0)
for k, f in enumerate((1174.66, 1479.98, 1760.0, 2349.32, 2959.96, 3520.0)):
    put(bell(f, 1.8, 0.5), S + 0.15 + 0.12 * k, 0.060, -0.6 + 0.24 * k, 1.3)

wet = np.stack([X.reverb(SEND[:, c], mix=1.0, room_s=2.8, seed=c + 1) for c in (0, 1)], 1)
B = DRY + 0.85 * wet
B = X.compress(B * (0.95 / np.percentile(np.abs(B), 99.9)), thr=0.38, ratio=2.2, att=0.004, rel=0.12)
B = X.limit(B * 1.65, 0.75)[: X.nsamp(T)]
B = B * np.clip((T - np.arange(len(B)) / SR) / 0.6, 0, 1)[:, None] ** 0.8
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((np.clip(B, -1, 1) * 32767).astype("<i2").tobytes())
print(sys.argv[1], round(len(B) / SR, 2), "s · đỉnh", round(20 * np.log10(np.abs(B).max()), 1), "dB")

"""Nhạc nền 11 giây cho đoạn diễn hoạt logo, dựng từ bản sinh bằng ACE-Step 1.5 (giấy phép MIT) cộng cú nhấn tổng hợp bằng mã.

    "$PFX_PY" docs/vipla/tools/postfx/logo_music.py <thư mục bản thô r2> <thư mục ra> [tên bản …]

Lưới nhịp 138,46 BPM (1 phách = 13 khung hình ở 30 fps): cú khớp ở 5,433 s và chữ A ở 7,167 s đều rơi đúng đầu ô nhịp nên không phải sửa hình."""
import pathlib
import sys

import numpy as np

import mixkit as K

R, O = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
BAR, CLICK, FIN, T = 52 / 30, 163 / 30, 215 / 30, 11.0
BEAT = BAR / 4
D1 = 36.708


def bed(f, drop, bar, a=-5.6, b=6.0):
    """Cắt quanh điểm rơi, co về đúng nhịp; trả về đoạn và vị trí điểm rơi trong đoạn."""
    a = max(a, -drop + 0.02)
    y = K.stretch(K.load(R / f, drop + a, drop + b), bar / BAR)
    p = K.onset(y, -a * BAR / bar)
    print(f, "điểm rơi trong đoạn", round(p, 3), "lý thuyết", round(-a * BAR / bar, 3))
    return y, p


def close(M, at, g=0.0, major=False):
    """Cú kết: trống, kèn, hợp âm Rê ngân dài, trầm rơi, vang lớn."""
    H = K.Track(T)
    third = 4 if major else 3
    n = [D1 * 2, D1 * 3, D1 * 4, D1 * 4 * 2 ** (third / 12), D1 * 6, D1 * 8]
    H.put(K.chord(n, 4.2, 3000, 0.012, 3, 1.5), at, -11 + g)
    H.put(K.braam(D1, 3.2, 4, 1.0), at, -11 + g)
    H.put(K.taiko(52, seed=5), at, -6 + g).put(K.taiko(78, 1.0, seed=6), at + 0.004, -11 + g)
    W = K.verb(H.y, 3.6, 1.0, 5200, seed=2)
    H.put(K.sub(D1, 3.0, 2.6, 1.1), at, -6 + g)
    M.put(H.y).put(W, 0, -7)


def hush(M, g):
    """Phần trước cú khớp nhỏ hơn g dB rồi lặng hẳn nửa phách, để cú nổ có chỗ bật lên."""
    q = CLICK - BEAT / 2
    return M.env([(0, -g), (3.70, -g), (q - 0.03, -g + 1.5), (q, -40), (CLICK - 0.012, -40), (CLICK - 0.004, 0), (T, 0)])


def ban_a():
    """Bản A, dồn dập: nhịp gõ ngay từ đầu, dâng, lặng nửa phách, nổ một ô nhịp rồi chốt ở chữ A."""
    M = K.Track(T)
    y, p = bed("drive/drive_s27.wav", 14.17, 1.7638)
    B = K.Track(T).put(y, CLICK, 0, 0, p)
    pre, post = K.Track(T), K.Track(T)
    pre.y[:] = B.y
    pre.env([(0, 8), (3.4, 8), (CLICK - BEAT, 10), (CLICK - BEAT / 2 - 0.02, 10), (CLICK - BEAT / 2 + 0.01, -99), (T, -99)])
    post.y[:] = B.y
    post.env([(0, -99), (CLICK - 0.03, -99), (CLICK - 0.012, 0), (FIN - 0.05, 0), (FIN + 0.02, -12), (FIN + 0.5, -99), (T, -99)])
    M.put(K.fade(pre.y, 0.05)).put(post.y, 0, 0.5)
    # trống dồn từ ô thứ ba: đen, móc đơn, móc kép
    for k in range(4):
        M.put(K.taiko(58, 0.9, seed=20 + k), 1.967 + k * BEAT, -17 + (k == 0) * 4, (-1) ** k * 0.25)
    for k in range(7):
        M.put(K.taiko(62, 0.7, seed=30 + k), 3.70 + k * BEAT / 2, -17 + k * 0.9, (-1) ** k * 0.3)
    for k in range(2, 14):
        M.put(K.taiko(92, 0.3, 1.3, seed=50 + k), 3.70 + k * BEAT / 4, -27 + k * 0.9, (-1) ** k * 0.5)
    M.put(K.riser(CLICK - BEAT / 2 - 3.70, D1 * 2, 2.0, 1), 3.70, -13)
    hush(M, 4)
    M.put(K.taiko(46, 2.0, seed=9), CLICK, -5).put(K.sub(D1, 2.0, 3.0, 0.7), CLICK, -5).put(K.braam(D1, 2.2, 7), CLICK, -14)
    M.put(K.verb(K.taiko(46, 1.2, seed=9), 2.6, 1, 5000, seed=4), CLICK, -13)
    M.put(K.swell(K.braam(D1 * 2, 1.0, 2), BEAT * 2), FIN - BEAT * 2, -15)
    close(M, FIN)
    return M


def ban_b():
    """Bản B, hùng tráng: dàn dây ngân, dâng dài, nổ rồi nối thêm một ô, chốt ở 8,9 s (sau vệt sáng quét)."""
    M = K.Track(T)
    y, p = bed("old/hybrid_s12.wav", 13.766, 1.7145)
    B = K.Track(T).put(y, CLICK, 0, 0, p)
    B.env([(0, 9), (3.6, 9), (CLICK - BEAT / 2 - 0.02, 7), (CLICK - BEAT / 2 + 0.01, -99), (CLICK - 0.03, -99), (CLICK - 0.012, 0), (FIN + BAR - 0.05, 0), (FIN + BAR + 0.03, -14), (FIN + BAR + 0.5, -99), (T, -99)])
    M.put(K.fade(B.y, 0.1))
    for k in range(4):
        M.put(K.taiko(50, 1.2, 0.7, seed=70 + k), 0.233 + k * BAR / 2 + (k > 1) * 0, -20 + k, (-1) ** k * 0.2)
    M.put(K.riser(CLICK - BEAT / 2 - 3.70, D1 * 2, 1.6, 5, 2.6, 0.6), 3.70, -15)
    hush(M, 5)
    M.put(K.taiko(46, 2.0, seed=9), CLICK, -5).put(K.sub(D1, 2.0, 3.0, 0.7), CLICK, -5)
    M.put(K.taiko(52, 1.4, seed=11), FIN, -7).put(K.sub(D1, 1.4, 2.0, 0.5), FIN, -9)
    close(M, FIN + BAR, -1)
    return M


NOT = dict(Bb=58.27, A=55.0, G=49.0, D=36.708)


def ban_b2():
    """Bản B thêm trầm (Danny yêu cầu 24/12). Bè trầm riêng đi Si giáng, La, Sol rồi rơi về Rê, khớp hoà âm đo được của bản B;
    cắt phần dưới 55 Hz của bản sinh vì trống trong đó ở 40–42 Hz (gần Mi – Fa) chỏi với tiếng trầm Rê 36,7 Hz."""
    M = K.Track(T)
    y, p = bed("old/hybrid_s12.wav", 13.766, 1.7145)
    y = K.ff(y, "highpass=f=55:poles=2,highpass=f=55:poles=2")
    B = K.Track(T).put(y, CLICK, 0, 0, p)
    B.env([(0, 7), (3.6, 7), (CLICK - BEAT / 2 - 0.02, 5), (CLICK - BEAT / 2 + 0.01, -99), (CLICK - 0.03, -99), (CLICK - 0.012, 0), (FIN + BAR - 0.05, 0), (FIN + BAR + 0.03, -14), (FIN + BAR + 0.5, -99), (T, -99)])
    M.put(K.fade(B.y, 0.1))
    L = K.Track(T)                                                       # bè trầm
    t0 = CLICK - 3 * BAR
    for b, (n, k, bright, g) in enumerate((("Bb", 4, 4.0, -13), ("A", 8, 5.0, -12), ("G", 8, 7.0, -10.5))):
        f = NOT[n]
        L.put(K.growl(f, BAR * 1.02, 2.5, 1.6, 0.05, 0.12, seed=b), t0 + b * BAR, g - 3)
        for i in range(k):
            d = BAR / k
            if t0 + b * BAR + i * d < CLICK - BEAT / 2 - 0.02:
                L.put(K.growl(f, d * 0.8, bright + 2 * i / k, 3.0, tau=d * 0.7, seed=10 * b + i), t0 + b * BAR + i * d, g + (i % (k // 2) == 0) * 2 + 1.5 * i / k)
        M.put(K.taiko(48, 1.3, 0.6, seed=70 + b), t0 + b * BAR, -13 + b).put(K.taiko(52, 1.0, 0.5, seed=80 + b), t0 + (b + 0.5) * BAR, -16 + b, 0.15)
    D = NOT["D"]
    L.put(K.growl(D * 2, BAR * 0.98, 5.0, 3.0, tau=1.6, seed=1), CLICK, -7).put(K.sub(D, 1.7, 3.0, 1.2), CLICK, -7)
    for i in range(4):
        L.put(K.growl(D * 2, BEAT * 0.85, 6.0, 3.0, tau=0.4, seed=40 + i), FIN + i * BEAT, -8.5 + 0.6 * i)
    L.put(K.sub(D, 1.6, 2.0, 1.0), FIN, -9)
    L.put(K.growl(D * 2, 2.0, 5.0, 2.6, tau=0.9, rel=0.4, seed=3), FIN + BAR, -8)
    M.put(K.riser(CLICK - BEAT / 2 - 3.70, D * 2, 1.2, 5, 2.6, 0.25), 3.70, -17)
    hush(M, 4), hush(L, 3)
    M.put(K.taiko(46, 2.0, 0.7, seed=9), CLICK, -5).put(K.braam(D * 2, 2.0, 7, 0.6), CLICK, -14)
    M.put(K.taiko(50, 1.4, 0.7, seed=11), FIN, -7)
    close(M, FIN + BAR, -1)
    M.y = K.warm(M.y, 1.0, -2.0, body=2)
    return M.put(L.y)


for n, f in (("a-don-dap", ban_a), ("b-hung-trang", ban_b), ("b2-tram", ban_b2)):
    if sys.argv[3:] and n not in sys.argv[3:]:
        continue
    M = f()
    y = K.master(K.fade(M.y, 0.02, 0.9))
    K.save(O / f"logo-music_{n}.wav", y)
    print(n, "LUFS, đỉnh:", K.loud(y), "cú khớp rơi ở", round(K.onset(y, CLICK, 0.08), 3), "cú kết ở", round(K.onset(y, FIN if n[0] == "a" else FIN + BAR, 0.08), 3), "dải tần", K.bands(y))

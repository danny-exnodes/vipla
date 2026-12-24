"""Bản nhạc phim một mạch 2 phút (120 BPM, Rê thứ, đoạn cuối lên Mi): lớp dây, hợp xướng, kèn, trầm, trống tự soạn chạy suốt; các bản AI chỉ gối lên nhau nhiều ô nhịp, không cắt nối.

    "$PFX_PY" docs/vipla/tools/postfx/ost_saga.py docs/vipla/library/music/ost/nguon <thư mục ra> [tên]      # ~45 giây, ra cả tám bè rời; thêm --ban2 thì bỏ lớp phối dày

Mỗi ô nhịp đúng 2 giây. Mốc ô: 0 thành phố · 6 triệu hồi · 14 lắp ghép · 26 chủ đề · 34 chiến đấu · 46 nguy · 50 chủ đề lên một giọng · 58 kết."""
import functools
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import librosa
import numpy as np

import mixkit as K
import ost_build as B
import ost_map as O

SR, BAR, T = K.SR, 2.0, 127.0
MOC = [("thanh-pho", 0), ("trieu-hoi", 6), ("lap-ghep", 14), ("chu-de", 26), ("chien-dau", 34), ("nguy", 46), ("chu-de-cao", 50), ("ket", 58)]
# hợp âm từng ô nhịp; ô 50–58 viết ở Rê rồi nâng hai nửa cung
HOP = ("Dm Dm Dm Dm Bb C | Dm Dm Bb Bb Gm Gm C C | Dm Bb F C Dm Bb Gm C Gm Bb C C | Dm Gm F C Dm Bb Gm C | Dm Dm Bb C Dm Dm Bb C Gm Bb C C | Bb Gm C B | "
       "Dm Gm F C Gm F Bb C | D D D").replace("|", "").split()
NOT = dict(Dm=(2, 5, 9), Bb=(10, 2, 5), F=(5, 9, 0), C=(0, 4, 7), Gm=(7, 10, 2), B=(11, 3, 6), D=(2, 6, 9))
CHU_DE = [[("D4", 6), ("A4", 10)], [("G4", 4), ("F4", 4), ("D4", 8)], [("F4", 6), ("C5", 10)], [("A#4", 4), ("G4", 4), ("E4", 8)],
          [("D4", 6), ("A4", 6), ("D5", 4)], [("D5", 6), ("C5", 2), ("A#4", 8)], [("G4", 4), ("A4", 4), ("A#4", 8)], [("C5", 8), ("G4", 4), ("C5", 4)]]
CHU_DE_CUOI = CHU_DE[:4] + [[("D5", 6), ("A#4", 10)], [("C5", 6), ("F5", 10)], [("F5", 8), ("D5", 8)], [("E5", 12), ("C5", 4)]]
AI = [  # bản thô, nhịp gần đúng, ô đầu trong bản thô, số ô, đặt ở ô, vào dần, ra dần (ô), dB, nâng nửa cung
    ("saga120_s52", 120, 3, 31, 0, 1, 4, 0, 0), ("titan-choir_s13", 138, 0, 9, 6, 3, 3, -4, 0), ("colossus_s14", 138, 6, 18, 28, 4, 4, -1, 0),
    ("forge_s13", 138, 27, 9, 34, 2, 3, -2, 0),
    ("titan-choir_s13", 138, 17, 5, 42, 1, 2, -3, 0), ("saga120_s52", 120, 21, 9, 42, 3, 2, -2, 0), ("saga120_s52", 120, 28, 6, 49, 1, 3, 0, 2), ("colossus_s14", 138, 17, 8, 50, 1, 2, 0, 2)]

nang = lambda i: 2 if i >= 50 else 0
hz = lambda m: float(librosa.midi_to_hz(m))
nac = lambda n, lo: next(m for m in range(lo, lo + 12) if m % 12 == n % 12)
cong = lambda pts: [(b * BAR, g) for b, g in pts]


@functools.lru_cache(None)
def day(f, d, seed):
    """Dây kéo nốt ngắn: tám đàn lệch giọng, bật nhanh, tắt mềm."""
    r, t = np.random.default_rng(seed), K.tt(d + 0.16)
    y = np.zeros((2, len(t)))
    for i in range(8):
        p, late = r.uniform(-0.8, 0.8), r.uniform(0, 0.008)
        y += (2 * ((f * 2 ** (r.normal(0, 6) / 1200) * (t - late) + r.random()) % 1) - 1) * np.array([[1 - max(p, 0)], [1 + min(p, 0)]])
    y += 0.5 * np.stack([K.X.bp(r.standard_normal(len(t)), 1500, 5000) for _ in range(2)]) * np.exp(-t / 0.03)               # tiếng vĩ cắn dây
    e = np.clip(t / 0.018, 0, 1) * np.exp(-t / (d * 0.9)) * np.clip((d + 0.16 - t) / 0.12, 0, 1)
    return np.stack([K.X.lp(K.X.hp(c, f * 0.8), min(9 * f, 4200)) for c in y / 5]) * e


@functools.lru_cache(None)
def hat(f, d, seed, a=1.0):
    """Hợp xướng ngân 'a' (a=1) tới 'u' (a=0): chín giọng rung riêng, qua các dải cộng hưởng của khoang miệng."""
    r, t = np.random.default_rng(seed), K.tt(d + 0.5)
    y = np.zeros((2, len(t)))
    for i in range(9):
        p, v = r.uniform(-0.9, 0.9), r.uniform(4.6, 6.0)
        troi = np.interp(t, np.linspace(0, d + 0.5, 6), r.normal(0, 5, 6))
        q = f * 2 ** ((r.normal(0, 7) + troi + 16 * np.sin(2 * np.pi * v * t + r.uniform(0, 6)) * np.clip(t / 0.6, 0, 1)) / 1200)
        y += (2 * ((np.cumsum(q) / SR + r.random()) % 1) - 1) * np.array([[1 - max(p, 0)], [1 + min(p, 0)]])
    y += 0.25 * r.standard_normal(y.shape)
    F = [(350 + 400 * a, 1.0), (750 + 420 * a, 0.7), (2600, 0.16), (3300, 0.08)]
    z = np.stack([sum(g * K.X.bp(c, m * 0.82, m * 1.2) for m, g in F) + 0.5 * K.X.lp(c, max(f * 1.3, 220)) for c in y / 6])
    return z * np.sin(np.clip(t / 0.35, 0, 1) * np.pi / 2) ** 2 * np.sin(np.clip((d + 0.5 - t) / 0.5, 0, 1) * np.pi / 2) ** 2


def lop_ai(raw, _):
    M, kho = K.Track(T), {}
    for f, near, o, n, at, vao, ra, g, s in AI:
        w = kho[f] = kho.get(f) or B.Take(next(raw.glob(f + ".*")), near, BAR)
        x = w.cut(o, min(n, len(w.b) - 1 - o), 0.02, 0.02)
        x = K.stretch(x, 1.0, s) if s else x
        M.put(K.fade(x, vao * BAR, ra * BAR), at * BAR, g, 0, 0.02)
    y = K.warm(K.ff(M.y, "highpass=f=70:poles=2"), 1.5, -3.5)
    return K.Track(T).put(y).env(cong([(0, -11), (1, -9), (2, -5), (6, -4), (14, -2), (26, 0), (34, 1), (46, -2), (50, 0), (58, 0), (62, -12)])).y


def lop_day(*_):
    """Mạch dây: bắt đầu thật khẽ ở ô 3 và không ngừng tới cú kết."""
    S, tay = K.Track(T), np.random.default_rng(77)
    for i in range(1, 58):
        r, t3, q = NOT[HOP[i]]
        thua = i < 12 or 46 <= i < 49                                    # móc đơn khi khẽ, móc kép khi dồn
        hinh = [r, r, q, r, t3, r, q, r, r, r, q, r, t3, t3, q, q]
        for k in range(0, 16, 2 if thua else 1):
            m, g, le = nac(hinh[k], 50) + nang(i), {0: 0, 6: -1.5, 12: -1.5}.get(k, -5) + tay.normal(0, 0.8), abs(tay.normal(0, 0.007))
            S.put(day(hz(m), 0.2 if thua else 0.11, k % 5), i * BAR + k / 8 + le, -14 + g, -0.25)
            if i >= 12:
                S.put(day(hz(m + 12), 0.11, 5 + k % 5), i * BAR + k / 8 + le, -18 + g, 0.3)
            if i >= 18 and k % 2 == 0:
                S.put(day(hz(m - 12), 0.2, 10 + k % 4), i * BAR + k / 8 + le, -13 + g)
    S.env(cong([(0, -24), (2, -13), (6, -7), (12, -5), (14, -4), (22, -2), (26, -1), (34, -1), (45.5, -1), (47.5, -4), (49, -2), (50, 0), (57.5, 0), (58.3, -40), (63, -90)]))
    return S.put(K.verb(S.y, 2.4, 1.0, 5000, seed=31), 0, -6).y


def lop_hat(*_):
    """Hợp xướng bốn bè ngân liền, đổi hợp âm gối nhau nửa giây."""
    H, i = K.Track(T), 0
    while i < 61:
        n = 1
        while i + n < 61 and HOP[i + n] == HOP[i] and n < 3 and nang(i + n) == nang(i):
            n += 1
        a = float(np.interp(i, [0, 6, 14, 26, 46, 48, 50], [0.1, 0.4, 0.5, 1, 0.8, 0.6, 1]))
        r, t3, q = NOT[HOP[i]]
        for j, (m, g) in enumerate(((nac(r, 43), -2), (nac(q, 50), -3), (nac(t3, 57), -3), (nac(r, 62), -3)) + (((nac(q, 69), -5),) if i >= 26 else ())):
            H.put(hat(hz(m + nang(i)), n * BAR, 40 + j, round(a, 1)), i * BAR - 0.12, -10 + g, (-0.4, 0.4, -0.2, 0.2, 0)[j])
        i += n
    H.env(cong([(0, -9), (6, -6), (13, -4), (15, -8), (22, -6), (26, 0), (33, 0), (35, -4), (45, -3), (47, -1), (50, 1), (58, 2), (59.5, 1), (62.5, -30), (63.5, -90)]))
    return H.put(K.verb(H.y, 4.2, 1.0, 4200, seed=32), 0, -5).y


def lop_ken(*_):
    B2 = K.Track(T)

    def giai(cau, o, g, he=1, quang=(0, -12), sang=9.0):
        q = 0
        for n, c in [x for b in cau for x in b]:
            for k, v in enumerate(quang):
                B2.put(K.horn(float(librosa.note_to_hz(n)) * 2 ** ((v + nang(o)) / 12), c * he / 8 * 0.98, 0.06, 0.16, sang, seed=600 + q + k, players=6), o * BAR + q / 8, g - 2 * k, (-0.2, 0.2, 0)[k])
            q += c * he

    giai(CHU_DE[:2], 2, -25, 2, (-12,), 4.0)                             # xa xăm, chậm gấp đôi
    giai(CHU_DE[:4], 6, -20, 2, (0, -12), 5.0)
    for o, a, g in ((14, 0, -20), (18, 4, -18), (22, 0, -16)):          # mảnh chủ đề lớn dần khi lắp ghép
        giai(CHU_DE[a:a + 2], o, g, 1, (0, -12), 6.0)
    giai([[("G4", 8), ("A4", 8)], [("C5", 16)]], 24, -15, 1, (0, -12), 7.0)
    giai(CHU_DE, 26, -10, 1, (0, -12, 12), 9.0)
    giai(CHU_DE[:2] + CHU_DE[4:6], 38, -13, 1, (0, -12), 9.0)
    giai([[("D5", 8), ("A#4", 8)], [("D5", 8), ("F5", 8)], [("E5", 16)], [("G4", 8), ("C5", 8)]], 42, -12, 1, (0, -12), 9.0)
    giai([[("D4", 16)], [("G4", 8), ("A#4", 8)], [("G4", 8), ("C5", 8)], [("B4", 16)]], 46, -17, 1, (0, -12), 5.0)
    giai(CHU_DE_CUOI, 50, -8, 1, (0, -12, 12), 10.0)
    for i in range(26, 61):                                              # bè đệm: hợp âm dày ngân cả ô; khi đánh thì nhấn 3-3-2
        r, t3, q = NOT[HOP[i]]
        ds = [(0, 6), (6, 6), (12, 4)] if 34 <= i < 46 else [(0, 16)] if i < 58 else [(0, 44)] if i == 58 else []
        for b, c in ds:
            for j, m in enumerate((nac(r, 38), nac(q, 43), nac(t3, 50))):
                B2.put(K.horn(hz(m + nang(i)), c / 8 * (0.8 if 34 <= i < 46 else 1), 0.05, 0.25 if i < 58 else 1.2, 6.0, seed=700 + j + b), i * BAR + b / 8, (-19 if 46 <= i < 50 else -15) - j, (-0.3, 0.3, 0)[j])
    B2.put(K.horn(hz(76), 5.0, 0.05, 1.5, 7.0, seed=790), 58 * BAR, -11).put(K.horn(hz(64), 5.0, 0.05, 1.5, 7.0, seed=791), 58 * BAR, -10)
    return B2.put(K.verb(B2.y, 3.2, 1.0, 3800, seed=33), 0, -5).y


def lop_tram(*_):
    L, S = K.Track(T), K.Track(T)
    for i in range(59):
        f, t = hz(nac(NOT[HOP[i]][0], 26) + nang(i)), i * BAR
        d = 6.0 if i == 58 else BAR
        g = float(np.interp(i, [0, 6, 14, 26, 45, 46, 49, 50, 58], [-15, -13.5, -11, -8.5, -8.5, -11, -10.5, -7.5, -6.5]))
        L.put(K.growl(f, d * 1.05, 3.0, 1.6, 0.05, 0.2 if i < 58 else 2.0, seed=i % 6), t, g)                       # nốt trầm ngân gối nhau
        L.put(K.growl(2 * f, d * 1.04, 4.5, 2.4, 0.03, 0.2 if i < 58 else 2.0, seed=30 + i % 6), t, g + 1)      # cao hơn một quãng tám: 73–330 Hz, loa nhỏ nghe ra
        S.put(K.growl(f, d * 1.03, 1.0, 1.0, 0.04, 0.12 if i < 58 else 2.5, seed=i % 6), t, g + 1)
        if 18 <= i < 46 or 50 <= i < 58:                                 # thêm nhịp giật dưới lớp dây
            for k, c in ((0, 3), (3, 3), (6, 2)):
                L.put(K.growl(2 * f, c / 4 * 0.9, 5.0, 2.8, tau=0.5, seed=20 + k), t + k / 4, (-18 if i < 26 else -13) - (k == 3) * 1.5)
    return np.stack([K.X.lp(c, 7000) for c in L.y]) + S.y


@functools.lru_cache(None)
def thung(f, seed):
    """Một cú 'thùng': thân trống lớn, bụng trống cao hơn một quãng tám cho loa nhỏ, cú trầm rơi và mặt da đanh."""
    y = K.Track(2.2).put(K.taiko(f, 2.0, 0.9, seed=800 + seed)).put(K.taiko(2 * f, 1.0, 0.8, seed=820 + seed), 0, -2)
    y.put(K.sub(f, 0.9, 1.8, 0.28), 0, -5).put(K.taiko(4.2 * f, 0.5, 1.0, seed=840 + seed), 0, -4)
    e = np.exp(-np.clip(K.tt(2.2) - 0.22, 0, None) / 0.35)                # tắt gọn để cú sau còn chỗ bật
    return K.sat(y.y / np.abs(y.y).max(), 2.6) * e


def cu_thung():
    """(ô nhịp, dB) của các cú 'thùng': chỉ ở ba đoạn cao trào, đoạn cuối dồn đủ bốn phách."""
    o = []
    for i in range(26, 58):
        if 46 <= i < 50:
            continue
        nhip = ((0, 0), (0.5, -1)) if i < 34 else ((0, 0), (0.375, -2.5), (0.5, -1)) if i < 46 else ((0, 0), (0.5, -0.5), (0.875, -3)) if i < 54 else ((0, 0), (0.25, -2), (0.5, -0.5), (0.75, -2))
        o += [(i + b, g + (1 if b == 0 and i % 4 == 2 else 0)) for b, g in nhip]
    return o + [(58, 2.5)]


def nhuong(y, d):
    """Mọi bè lùi d dB ngay trước và trong cú 'thùng' rồi về lại sau 0,25 giây: cú trống bật ra mà nhạc không đứt. Không dùng cho trống: bịt tiếng ngân của trống thì nghe đứt quãng (Danny chê bản 3)."""
    t, g = np.arange(y.shape[1]) / SR, np.zeros(y.shape[1])
    for b, v in cu_thung():
        a = max(0, int((b * BAR - 0.12) * SR))
        z = slice(a, a + int(0.42 * SR))
        g[z] = np.minimum(g[z], np.interp(t[z] - b * BAR, [-0.12, -0.02, 0.07, 0.27], [0, -d, -d, 0]) * K.db(min(v, 0)))
    return y * K.db(g)


def lop_thung(*_):
    D = K.Track(T)
    for k, (b, g) in enumerate(cu_thung()):
        D.put(thung(49 if b % 1 == 0 else 58 if b % 1 == 0.5 else 53, k % 4), b * BAR, g)
    return D.put(K.verb(D.y, 2.2, 1.0, 2600, seed=6, low=70), 0, -12).y


@functools.lru_cache(None)
def dinh_am(f, d, seed):
    """Timpani: trống có cao độ, chỉnh theo hợp âm, ngân dài (âm bồi 1; 1,5; 1,98; 2,44)."""
    r, t = np.random.default_rng(seed), K.tt(d)
    y = np.zeros((2, len(t)))
    for i in range(3):
        q, p = f * 2 ** (r.normal(0, 4) / 1200), r.uniform(-0.5, 0.5)
        b = sum(a * np.sin(2 * np.pi * q * m * t + r.random()) * np.exp(-t / u) for m, a, u in ((1, 1, 0.95), (1.504, 0.55, 0.75), (1.98, 0.40, 0.55), (2.44, 0.22, 0.4), (0.83, 0.25, 0.12)))
        y += (b + K.X.lp(r.standard_normal(len(t)), 900) * np.exp(-t / 0.02) * 1.5) * np.array([[1 - max(p, 0)], [1 + min(p, 0)]])
    return K.fade(y / np.abs(y).max(), 0.001, 0.15)


@functools.lru_cache(None)
def ho(f, d, seed):
    """Hai mươi giọng nam hô 'hô': vào nhanh, cao độ hơi chùng xuống, tắt gọn."""
    r, t = np.random.default_rng(seed), K.tt(d + 0.25)
    y = np.zeros((2, len(t)))
    for i in range(20):
        p, tre = r.uniform(-0.95, 0.95), abs(r.normal(0, 0.014))
        q = f * 2 ** (r.normal(0, 28) / 1200) * (1 - 0.10 * np.clip(t / d, 0, 1.3)) * (1 + 0.06 * np.exp(-t / 0.03))
        y += (2 * ((np.cumsum(q) / SR + r.random()) % 1) - 1) * (np.clip((t - tre) / 0.03, 0, 1) * np.exp(-np.clip(t - tre - d * 0.4, 0, None) / (d * 0.4))) * np.array([[1 - max(p, 0)], [1 + min(p, 0)]])
    y += 1.2 * r.standard_normal(y.shape) * np.exp(-t / 0.06)
    z = np.stack([sum(g * K.X.bp(c, m * 0.8, m * 1.22) for m, g in ((470, 1.0), (850, 0.75), (2500, 0.12))) + 0.45 * K.X.lp(c, 260) for c in y])
    return K.fade(z / np.abs(z).max(), 0.002, 0.08)


def lop_hoa(*_):
    """Phối dày cho cao trào, chồng lên đúng những cú 'thùng' của lop_thung: thêm ba tốp trống hai bên, timpani theo hợp âm, kèn trầm, dây trầm, giọng hô; trống nhỏ chạy nối giữa các cú; tất cả vang trong một sảnh lớn."""
    TR, PH, tay = K.Track(T), K.Track(T), np.random.default_rng(21)      # TR: trống, PH: nhạc cụ đánh cùng
    tan = lambda x, giu, tat: x * np.exp(-np.clip(K.tt(x.shape[1] / SR)[:x.shape[1]] - giu, 0, None) / tat)
    for k, (b, g) in enumerate(cu_thung()):
        i, t, manh = min(int(b), 60), b * BAR, b % 0.5 == 0
        r, t3, q = NOT[HOP[i]]
        for f, tre, pan, dg in ((64, 0.012, -0.7, -3), (80, 0.017, 0.7, -3.5), (104, 0.008, 0.25, -5), (136, 0.022, -0.3, -7)):
            TR.put(K.taiko(f, 1.7, 0.55, seed=860 + k % 5 + int(f)), t + tre + abs(tay.normal(0, 0.004)), g + dg, pan)
        TR.put(K.dan_trong(78, 12, 2.4, 1200, 0.012, 1.0, seed=880 + k % 4), t + 0.004, g - 3)
        TR.put(dinh_am(hz(nac(r, 38) + nang(i)), 2.4, k % 4), t + 0.006, g - 4, 0.2)
        dai = 0.42 if manh else 0.26
        for m, dg, pan in ((nac(r, 26), -9, 0), (nac(r, 38), -8, -0.3), (nac(q, 43), -10, 0.3), (nac(r, 50), -11, -0.15)):      # tuba, trombone, kèn cor thấp
            PH.put(tan(K.horn(hz(m + nang(i)), dai, 0.014, 0.12, 11.0, seed=900 + m, players=6), 0.12, 0.22), t + 0.004, g + dg, pan)
        for m, dg, pan in ((nac(r, 26), -8, 0.2), (nac(r, 38), -8, 0.35)):                                                        # contrebasse, cello
            PH.put(day(hz(m + nang(i)), 0.34, 30 + k % 4), t + 0.003, g + dg, pan)
        if manh:
            PH.put(ho(hz(nac(r, 43) + nang(i)), 0.30, k % 5), t + 0.010, g - (13 if i < 34 else 11 if i < 46 else 9.5))
    for i in list(range(26, 46)) + list(range(50, 58)):                  # trống nhỏ và timpani chạy nối, nhấn 3-3-2, không để hở
        cd, cao = i < 34, i >= 50
        for k in range(0, 16, 2 if cd else 1):
            nhan = 4 if k in (0, 6, 12) else 2 if k % 4 == 0 else 0
            TR.put(K.taiko((96, 118, 108, 132)[k % 4], 0.7, 0.45, seed=840 + k % 6), i * BAR + k / 8 + abs(tay.normal(0, 0.005)), (-19 if cd else -17 if not cao else -14.5) + nhan + tay.normal(0, 0.7), (-0.55, 0.55)[k % 2])
        for k in ((14, 15) if not cao else (6, 7, 14, 15)):
            TR.put(dinh_am(hz(nac(NOT[HOP[i]][0], 38) + nang(i)), 1.2, k % 4), i * BAR + k / 8, -13 + (k % 2) * 2, 0.2)
    kho = lop_thung() + 0                                                # vang chung cho cả cú 'thùng' cũ, để hai lớp nghe như một dàn
    tr = TR.y + K.db(-2) * kho[:, :TR.y.shape[1]]
    nen = K.ff(tr / np.abs(tr).max(), "acompressor=threshold=-34dB:ratio=9:attack=6:release=170:knee=6:makeup=5") * np.abs(tr).max()      # nén song song: kéo tiếng ngân lên mà cú đánh khô vẫn nguyên
    gui = np.stack([K.X.hp(c, 70) for c in tr + 0.8 * PH.y])
    phong, sanh = K.verb(gui, 0.9, 1.0, 5200, pre=0.008, seed=41, low=80), K.verb(gui, 4.4, 1.0, 3000, pre=0.045, seed=42, low=75)
    n = TR.y.shape[1]
    return TR.y + PH.y + nen[:, :n] * K.db(-9) + phong[:, :n] * K.db(-7) + sanh[:, :n] * K.db(-6.5)


def lop_trong(*_):
    D = K.Track(T)
    big = lambda b, f, g, h=0.6, d=1.6, s=0: D.put(K.taiko(f, d, h, seed=400 + s), b * BAR, g, ((s % 3) - 1) * 0.2)
    for i in range(58):
        s = i % 4 * 8
        if i < 6 or 46 <= i < 49:
            big(i, 46, -14, 0.3, s=s), big(i + 3 / 16, 48, -18, 0.25, s=s + 1)
        elif i < 14:
            big(i, 46, -11, 0.4, s=s), big(i + 0.5, 50, -15, 0.4, s=s + 1), big(i + 0.875, 60, -19, 0.4, 0.8, s + 2)
        elif i < 26:
            u = (i - 14) / 12
            big(i, 46, -9 + 3 * u, 0.6, s=s), big(i + 0.5, 54, -11 + 3 * u, 0.7, s=s + 1)
            for k in (3, 6, 7, 11, 14, 15):
                big(i + k / 16, 66, -20 + 4 * u, 0.4, 0.6, s + 2 + k % 3)
        else:
            danh = 34 <= i < 46
            big(i, 45, -4.5, 0.7, 2.0, s), big(i + 0.5, 56, -6, 0.9, 1.4, s + 1), big(i + 0.375, 50, -10, 0.5, 0.9, s + 2)
            for k in (3, 6, 7, 10, 11, 14, 15) if danh else (7, 14, 15):
                big(i + k / 16, 68, -16 if danh else -18, 0.5, 0.6, s + 3 + k % 4)
    for e, n, g in ((6, 1, -20), (14, 2, -15), (26, 2, -9), (34, 1, -9), (42, 1, -11), (50, 1.5, -8), (58, 1, -8)):       # câu dồn dẫn sang đoạn sau, to dần liền mạch
        m = int(n * 16)
        for k in range(m):
            big(e - (m - k) / 16, 58 + 14 * k / m, g - 14 * (1 - k / m), 0.45, 0.6, k % 8)
    big(58, 43, -2, 0.7, 2.8), big(58.003, 56, -5, 0.8, 1.8, 1)
    r, t = np.random.default_rng(9), K.tt(8.0)                           # chũm chọe: dâng 5 giây qua vạch rồi tan 3 giây
    c = np.stack([K.X.bp(r.standard_normal(len(t)), 1800, 8000) for _ in range(2)])
    c *= np.where(t < 5, np.clip(t / 5, 0, 1) ** 3, np.exp(-np.clip(t - 5, 0, None) / 0.9))
    for e, g in ((6, -30), (14, -27), (26, -22), (34, -24), (50, -21), (58, -21)):
        D.put(K.fade(c, 0.5, 0.5), e * BAR - 5, g)
    return D.put(K.verb(D.y, 3.0, 1.0, 3200, seed=5), 0, -13).y


LOP = dict(nhac=lop_ai, day=lop_day, hat=lop_hat, ken=lop_ken, tram=lop_tram, trong=lop_trong, thung=lop_thung, hoa=lop_hoa)
MUC = dict(nhac=-15.0, day=-21.0, hat=-20.5, ken=-20.0, tram=-16.0, trong=-19.0, thung=-12.0, hoa=-11.5)      # độ to từng lớp trước khi chốt, LUFS


def lam(a):
    n, raw = a
    y = LOP[n](raw, None)
    return n, y * K.db(MUC[n] - K.loud(y)[0])


def tron(G, ten, out):
    go = G["trong"] + G["thung"]
    day_ = np.stack([K.X.lp(c, 120) for c in G["tram"]])
    G["tram"] = K.duck(day_, go, 12.0, 0.001, 0.08, -22) + K.duck(G["tram"] - day_, go, 4.0, 0.003, 0.14, -22)
    for n, d in dict(nhac=6.0, day=5.0, hat=4.0, ken=3.5, trong=4.0, tram=7.0).items():
        G[n] = nhuong(G[n], d)
    G["nhac"] = K.duck(K.duck(G["nhac"], G["trong"], 2.0, 0.003, 0.12, -20), G["ken"], 3.0, 0.05, 0.4, -26)          # kèn nói thì nhạc nền lùi
    y = K.warm(K.Track(T).put(sum(G.values())).env(cong([(0, 1.7), (20, 1.5), (25.5, 0.6), (26, -0.3), (34, -0.8), (45.5, -0.8), (46.5, 0.8), (49.5, 1.4), (50, 1.4), (57.5, 1.4), (58.5, 2.2), (63, 2.4)])).y, 1.5, -3.5, fh=3000)      # cả bài to dần, đỉnh nằm ở đoạn cuối
    y = K.master(K.fade(y, 0.3, 2.0), -14.0, -1.2)
    out.mkdir(parents=True, exist_ok=True)
    K.save(out / f"{ten}.wav", y)
    for n, x in G.items():
        K.sf.write(out / f"{ten}_{n}.wav", x.T, SR, subtype="FLOAT")
    M = [dict(kieu=n, bat_dau=b * BAR, so_o=e - b) for (n, b), (_, e) in zip(MOC, MOC[1:] + [("", 61)])]
    (out / f"{ten}_moc.json").write_text(json.dumps(dict(bpm=120, bar=BAR, hop_am=HOP, doan=M), ensure_ascii=False, indent=1), encoding="utf-8")
    r = lambda a, b: round(float(20 * np.log10(np.sqrt((y[:, int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6)), 1)
    print(ten, f"{y.shape[1] / SR:.1f} s, LUFS và đỉnh {K.loud(y)}, dải tần {K.bands(y)}")
    print("   từng đoạn (dB):", [(m["kieu"], r(m["bat_dau"], m["bat_dau"] + m["so_o"] * BAR)) for m in M])
    for n in ("hat", "ken", "tram"):
        print(f"   {n} chỏi với nhạc nền:", B.choi(G["nhac"], G[n], M, BAR) or "không")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raw, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    with ProcessPoolExecutor(2) as P:
        G = dict(P.map(lam, [(n, raw) for n in ("nhac", "hat", "day", "ken", "trong", "tram", "thung", "hoa")[:-1 if "--ban2" in sys.argv else None]]))
    tron(G, sys.argv[3] if len(sys.argv) > 3 and sys.argv[3][0] != "-" else "vipla-ost_nguoi-gac-thanh-pho", out)

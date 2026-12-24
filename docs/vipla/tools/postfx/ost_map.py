"""Bản đồ một bản nhạc sinh ra: nhịp trôi, nốt gốc của từng ô nhịp, độ to từng ô. Dùng để phối thêm bè trầm và trống cho khớp.

    "$PFX_PY" docs/vipla/tools/postfx/ost_map.py <tệp.wav> <bpm gần đúng> [ra.json]

Phách tìm bằng quy hoạch động (librosa), đầu ô nhịp là phách có nhiều tiếng trầm và đổi hoà âm nhất."""
import json
import pathlib
import sys

import librosa
import numpy as np

import mixkit as K

SR, HOP = 48000, 256
NOTE = "C C# D D# E F F# G G# A A# B".split()


def beats(m, bpm):
    o = librosa.onset.onset_strength(y=m, sr=SR, hop_length=HOP, n_mels=96, aggregate=np.median)
    _, b = librosa.beat.beat_track(onset_envelope=o, sr=SR, hop_length=HOP, start_bpm=bpm, tightness=400, trim=False)
    return b * HOP / SR, o


def roots(m, edges, lo=36.0, hi=180.0, scale=None):
    """Nốt gốc mỗi ô: cộng năng lượng các bậc quãng tám trong dải trầm; cộng thêm phiếu từ hợp âm ba ở dải giữa."""
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        x = m[int(a * SR):int(b * SR)]
        n = 1 << 18
        P = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
        q = np.fft.rfftfreq(n, 1 / SR)
        c, h = np.zeros(12), np.zeros(12)
        for k in range(24, 84):
            f = librosa.midi_to_hz(k)
            v = P[(q > f * 0.982) & (q < f * 1.018)].max()
            if lo < f < hi:
                c[k % 12] += v
            elif f >= hi:
                h[k % 12] += v
        c, h = c / (c.max() + 1e-9), h / (h.max() + 1e-9)
        s = np.array([1.0 * c[r] + 0.35 * h[r] + 0.25 * max(h[(r + 3) % 12], h[(r + 4) % 12]) + 0.3 * h[(r + 7) % 12] for r in range(12)])
        if scale is not None:
            s[[r for r in range(12) if r not in scale]] *= 0.6
        r = int(s.argmax())
        out.append((NOTE[r], round(float(np.sort(s)[-1] - np.sort(s)[-2]), 2), "m" if h[(r + 3) % 12] > h[(r + 4) % 12] else "M"))
    return out


def analyse(f, bpm):
    y = K.load(f)
    m = y.mean(0)
    b, o = beats(m, bpm)
    low = librosa.onset.onset_strength(y=m, sr=SR, hop_length=HOP, n_mels=24, fmax=160)
    C = librosa.feature.chroma_stft(y=m, sr=SR, n_fft=8192, hop_length=2048)
    i = np.minimum((b * SR / HOP).astype(int), len(low) - 1)
    ch = []
    for t in b:
        j = int(t * SR / 2048)
        p, q = C[:, max(0, j - 8):j].mean(1) if j else np.zeros(12), C[:, j:j + 8].mean(1)
        ch.append(np.linalg.norm(p - q))
    ch = np.nan_to_num(np.array(ch))
    sc = [low[i[k::4]].mean() / low[i].mean() + ch[k::4].mean() / ch.mean() for k in range(4)]
    k = int(np.argmax(sc))
    bars = b[k::4]
    dt = np.diff(b)
    lv = [20 * np.log10(np.sqrt((m[int(p * SR):int(q * SR)] ** 2).mean()) + 1e-6) for p, q in zip(bars[:-1], bars[1:])]
    return dict(file=pathlib.Path(f).name, dai=round(len(m) / SR, 2), bpm=round(60 / float(np.median(dt)), 2), lech_phach_ms=round(float(np.std(dt)) * 1000, 1), diem_dau_o=[round(float(v), 2) for v in sc],
                bars=[round(float(t), 3) for t in bars], db=[round(float(v), 1) for v in lv], goc=roots(m, bars, scale=(2, 4, 5, 7, 9, 10, 0, 1)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    r = analyse(sys.argv[1], float(sys.argv[2]))
    print({k: v for k, v in r.items() if k not in ("bars", "db", "goc")})
    for i, (t, d, g) in enumerate(zip(r["bars"], r["db"], r["goc"])):
        print(f"ô {i:2d}  {t:7.3f}s  {d:6.1f} dB  {g[0]}{'m' if g[2] == 'm' else ''} ({g[1]})", end="\n" if i % 3 == 2 else "   |  ")
    print()
    if sys.argv[3:]:
        pathlib.Path(sys.argv[3]).write_text(json.dumps(r), encoding="utf-8")

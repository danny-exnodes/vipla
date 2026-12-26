"""Tai nghe bằng số: đo và chấm các bản sinh ra, để chọn bản mà không cần nghe hết.

    "$PFX_PY" docs/vipla/tools/postfx/listen.py music <thư mục wav> <bpm> [mô tả đích]
    "$PFX_PY" docs/vipla/tools/postfx/listen.py sfx <thư mục wav có ledger.jsonl>

music: giọng (chroma so với mẫu Krumhansl), độ bám nhịp, 10 cặp "nén rồi nổ" tốt nhất theo từng đầu ô nhịp.
sfx: điểm khớp lời mô tả (CLAP), im lặng đầu tệp, đỉnh, độ dài thật, tỉ lệ trầm / cao, số cú gõ.
Điểm số chỉ để xếp hạng trong cùng một nhóm; không thay cho tai người."""
import json
import os
import pathlib
import sys

import librosa
import numpy as np
import soundfile as sf
import torch
from transformers import ClapModel, ClapProcessor

ROOT = pathlib.Path(__file__).resolve().parents[4]
CL = ROOT / "env/models/audio/clap"
DEV = "cuda" if torch.cuda.is_available() else "cpu"                # đặt CUDA_VISIBLE_DEVICES=-1 để chạy bằng CPU, không tranh GPU với việc khác
_m = ClapModel.from_pretrained(CL).to(DEV).eval()
_p = ClapProcessor.from_pretrained(CL)


def load(f, sr=48000):
    y, r = sf.read(f, always_2d=True, dtype="float32")
    return librosa.resample(y.T, orig_sr=r, target_sr=sr) if r != sr else y.T


@torch.inference_mode()
def emb_a(ys):
    x = _p(audio=[y.mean(0) for y in ys], sampling_rate=48000, return_tensors="pt", padding=True).to(DEV)
    e = _m.get_audio_features(**x)
    e = e if torch.is_tensor(e) else e.pooler_output
    return torch.nn.functional.normalize(e, dim=-1)


@torch.inference_mode()
def emb_t(ts):
    e = _m.get_text_features(**_p(text=ts, return_tensors="pt", padding=True, truncation=True).to(DEV))
    e = e if torch.is_tensor(e) else e.pooler_output
    return torch.nn.functional.normalize(e, dim=-1)


KK = {"major": [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88], "minor": [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]}
NOTE = "C C# D D# E F F# G G# A A# B".split()


def key(y, sr=48000):
    c = librosa.feature.chroma_stft(y=librosa.resample(y, orig_sr=sr, target_sr=22050), sr=22050, n_fft=8192, hop_length=2048).mean(1)
    s = sorted(((np.corrcoef(np.roll(p, i), c)[0, 1], f"{NOTE[i]} {m}") for m, p in KK.items() for i in range(12)), reverse=True)
    return s[0][1], round(float(s[0][0]), 2), s[1][1]


def grid(y, bpm, sr=48000):
    """Tìm nhịp thật quanh bpm và pha, bằng cách cộng độ nảy tại các phách; đầu ô nhịp là phách có nhiều tiếng trầm nhất."""
    hop = 256
    o = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_mels=96)
    lo = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_mels=24, fmax=160)
    o, lo = o / o.max(), lo / lo.max()
    T = len(o) * hop / sr
    best = (0, 0, 0)
    for b in np.arange(bpm * 0.985, bpm * 1.015, 0.15):
        p = 60 / b
        for ph in np.arange(0, p, 0.008):
            k = (np.arange(ph, T - 0.02, p) * sr / hop + 0.5).astype(int)
            s = o[np.minimum(k, len(o) - 1)].mean()
            if s > best[0]:
                best = (s, b, ph)
    s, b, ph = best
    k = (np.arange(ph, T - 0.02, 60 / b) * sr / hop + 0.5).astype(int)
    k = np.minimum(k, len(o) - 1)
    d = max(range(4), key=lambda i: lo[k[i::4]].mean())
    return dict(bpm=float(b), phase=float(ph + d * 60 / b), clear=float(s / (o.mean() + 1e-9)))


def drops(y, g, sr=48000, need_pre=5.2, need_post=5.6):
    """Tìm đầu ô nhịp mà trước đó 2 ô dâng lên, rồi nổ: chênh năng lượng sau/trước, và độ mạnh ngay tại cú đập."""
    bar = 240 / g["bpm"]
    e = np.sqrt(np.convolve(y ** 2, np.ones(2400) / 2400, "same"))
    T = len(y) / sr
    r = lambda a, b: 20 * np.log10(np.sqrt((y[int(max(a, 0) * sr):int(b * sr)] ** 2).mean()) + 1e-6)
    out = []
    for t in np.arange(g["phase"] % bar, T, bar):
        if t < need_pre or t + need_post > T:
            continue
        jump = r(t, t + bar) - r(t - bar, t)
        hit = 20 * np.log10(e[int(t * sr):int((t + 0.12) * sr)].max() / (e[int((t - 0.12) * sr):int((t - 0.02) * sr)].mean() + 1e-6) + 1e-9)
        out.append((round(jump + 0.35 * min(hit, 18) + 0.4 * (r(t, t + 2 * bar) - r(0, T)), 2), round(t, 3), round(jump, 1), round(hit, 1)))
    return sorted(out, reverse=True)


if __name__ == "__main__":
    d = pathlib.Path(sys.argv[2])
    F = sorted(d.glob("*.wav"))
    if sys.argv[1] == "music":
        bpm = float(sys.argv[3])
        want = sys.argv[4] if len(sys.argv) > 4 else "epic cinematic hybrid orchestral trailer music with powerful drums"
        T = emb_t([want, "high quality professional studio music production", "low quality noisy distorted recording", "singing voice, vocals"])
        rows = []
        for f in F:
            y = load(f)
            m = y.mean(0)
            g = grid(m, bpm)
            D = drops(m, g)[:3]
            segs = [y[:, int(max(0, t - 5.4) * 48000):int((t + 5.6) * 48000)] for _, t, *_ in D] or [y]
            c = (emb_a(segs) @ T.T).cpu().numpy()
            rows.append((D[0][0] if D else -9, dict(file=f.name, key=key(m), grid={k: round(v, 3) for k, v in g.items()}, drops=D, clap=[[round(float(v), 2) for v in q] for q in c])))
        for _, r in sorted(rows, key=lambda q: -q[0]):
            print(json.dumps(r, ensure_ascii=False, default=lambda v: round(float(v), 3)))
    else:
        L = {r["file"]: r for r in map(json.loads, open(d / "ledger.jsonl", encoding="utf-8"))}
        G = {}
        for f in F:
            G.setdefault(L[f.name]["id"], []).append(f)
        res = {}
        for i, fs in G.items():
            ys = [load(f) for f in fs]
            sc = (emb_a(ys) @ emb_t([L[fs[0].name]["prompt"], "low quality noisy distorted recording"]).T).cpu().numpy()
            rows = []
            for f, y, c in zip(fs, ys, sc):
                m = np.abs(y).max(0)
                pk = m.max() + 1e-9
                on = np.nonzero(m > pk * 0.05)[0]
                S = np.abs(np.fft.rfft(y.mean(0))) ** 2
                fr = np.fft.rfftfreq(y.shape[1], 1 / 48000)
                n = len(librosa.onset.onset_detect(y=y.mean(0), sr=48000, delta=0.25))
                rows.append(dict(file=f.name, clap=round(float(c[0]), 3), bad=round(float(c[1]), 2), peak=round(float(pk), 2), start=round(on[0] / 48000, 3), end=round(on[-1] / 48000, 2), low=round(float(S[fr < 150].sum() / S.sum()), 2), high=round(float(S[fr > 4000].sum() / S.sum()), 2), hits=n))
            res[i] = sorted(rows, key=lambda r: r["bad"] - r["clap"])
            print(i, *(f"{r['file'].rsplit('_', 1)[1][:-4]}:{r['clap']}/{r['bad']} đỉnh{r['peak']} {r['start']}-{r['end']}s trầm{r['low']} cao{r['high']} gõ{r['hits']}" for r in res[i][:4]), sep="\n   ")
        (d / "rank.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

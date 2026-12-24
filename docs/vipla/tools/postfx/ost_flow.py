"""Đo độ liền mạch của một bài dài: chỗ hụt tiếng, chỗ đổi màu âm đột ngột (nghe như sang bài khác), đường to dần, nhịp, giọng, chất hùng tráng (CLAP).

    "$PFX_PY" docs/vipla/tools/postfx/ost_flow.py <bpm> <tệp.wav> … [--png ra.png]"""
import pathlib
import sys

import librosa
import numpy as np

import listen as Q
import mixkit as K

sys.stdout.reconfigure(encoding="utf-8")
NAMES = ["majestic symphonic orchestra with full choir, epic film score", "cathedral choir singing sustained vowels", "French horns playing a heroic theme", "synthesizer electronic music", "solo singer with lyrics", "low quality distorted recording"]


def flow(f, bpm):
    y = K.load(f)
    m = librosa.resample(y.mean(0), orig_sr=K.SR, target_sr=22050)
    h, T = 2205, len(m) / 22050                                          # bước 0,1 s
    r = librosa.amplitude_to_db(librosa.feature.rms(y=m, frame_length=4410, hop_length=h)[0], ref=np.max)
    M = librosa.feature.mfcc(y=m, sr=22050, n_mfcc=14, n_fft=4096, hop_length=h)[1:]
    M = (M - M.mean(1, keepdims=True)) / M.std(1, keepdims=True)
    n, w = M.shape[1], 25                                                # so 2,5 s trước với 2,5 s sau
    d = np.array([np.linalg.norm(M[:, i - w:i].mean(1) - M[:, i:i + w].mean(1)) if w <= i < n - w else 0 for i in range(n)])
    s = np.convolve(r, np.ones(10) / 10, "same")
    dip = np.array([min(np.max(s[max(0, i - 40):i + 1]), np.max(s[i:i + 40])) - s[i] for i in range(len(s))])      # tụt so với cả hai phía trong 4 s
    dip[: 20] = dip[-60:] = 0
    j = np.argsort(-d)[:200]
    top = []
    for i in j:
        if all(abs(i - k) > 40 for k in top) and len(top) < 5:
            top.append(int(i))
    g = Q.grid(y.mean(0), bpm)
    return dict(y=y, T=T, r=s, d=d, dip=dip, top=top, bpm=g["bpm"], key=Q.key(y.mean(0)))


if __name__ == "__main__":
    a = sys.argv[1:]
    png = a.pop(a.index("--png") + 1) if "--png" in a else None
    a = [x for x in a if x != "--png"]
    E, rows = Q.emb_t(["the sound of " + n for n in NAMES]), []
    print("tệp | dài | BPM | giọng | đổi màu lớn nhất @giây | hụt tiếng lớn nhất | độ to từng 1/8 bài | " + " / ".join(n[:16] for n in NAMES))
    for f in a[1:]:
        x = flow(f, float(a[0]))
        c = (Q.emb_a([x["y"][:, int(t * K.SR):int((t + 10) * K.SR)] for t in np.linspace(0, x["T"] - 10, 8)]) @ E.T).cpu().numpy().mean(0)
        i = int(np.argmax(x["dip"]))
        print(f"{pathlib.Path(f).stem[:26]:26s} {x['T']:5.1f} {x['bpm']:6.1f} {x['key'][0]:8s} | " + " ".join(f"{x['d'][k]:.1f}@{k / 10:.0f}" for k in x["top"]) + f" | {x['dip'][i]:.0f} dB@{i / 10:.0f} | " + " ".join(f"{q.mean():.0f}" for q in np.array_split(x["r"], 8)) + " | " + " ".join(f"{v:.2f}" for v in c), flush=True)
        rows.append((pathlib.Path(f).stem, x))
    if png:                                                              # phổ, đường độ to (xanh lơ), đường đổi màu âm (xanh lá), vạch 10 giây
        from PIL import Image, ImageDraw
        W, H, o = 1500, 190, []
        for n, x in rows:
            C = librosa.amplitude_to_db(np.abs(librosa.cqt(librosa.resample(x["y"].mean(0), orig_sr=K.SR, target_sr=22050), sr=22050, hop_length=1024, fmin=32.7, n_bins=96)), ref=np.max)
            I = Image.fromarray(np.uint8(255 * np.clip((C[::-1] + 55) / 55, 0, 1))).resize((W, H)).convert("RGB")
            D, u = ImageDraw.Draw(I), W / x["T"]
            D.line([(k / 10 * u, -v * 3) for k, v in enumerate(x["r"])], fill=(0, 255, 255), width=2)
            D.line([(k / 10 * u, H - v * 16) for k, v in enumerate(x["d"])], fill=(90, 255, 60), width=1)
            for k in range(0, int(x["T"]), 10):
                D.line([(k * u, 0), (k * u, 8)], fill=(255, 255, 0))
                D.text((k * u + 2, 6), str(k), fill=(255, 255, 0))
            D.text((4, H - 14), n, fill=(255, 160, 80))
            o.append(np.array(I))
        Image.fromarray(np.concatenate(o)).save(png)

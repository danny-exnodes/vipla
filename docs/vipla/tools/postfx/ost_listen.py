"""Xếp hạng các bản nhạc dài (OST): giọng, nhịp thật, đường độ to, độ trầm, có tiếng hát hay không.

    "$PFX_PY" docs/vipla/tools/postfx/ost_listen.py <thư mục wav> <bpm yêu cầu> [ảnh ra.png]

Điểm = khớp mô tả "nhạc phim hùng tráng, trầm" − tiếng hát − bản thu kém + độ tương phản giữa chỗ nhỏ và chỗ to + phần trầm 45–180 Hz.
Điểm chỉ để xếp hạng trong cùng một nhóm; tai người mới là người chấm."""
import json
import pathlib
import sys

import librosa
import numpy as np
from PIL import Image, ImageDraw

import listen as L
import mixkit as K

sys.stdout.reconfigure(encoding="utf-8")
SR = 48000
WANT = ["epic cinematic orchestral hybrid film score, heroic main theme, deep powerful bass, huge drums", "person singing, vocals, human voice, lyrics",
        "low quality noisy distorted muffled recording", "deep heavy sub bass, dark low brass", "bright shrill high-pitched treble cymbals"]


def tempo(m, bpm):
    """Nhịp thật: thử cả nhịp yêu cầu, nửa và gấp rưỡi; giữ nhịp bám rõ nhất."""
    g = [L.grid(m, b) for b in (bpm, bpm * 0.94, bpm * 1.06, bpm * 0.97, bpm * 1.03)]
    return max(g, key=lambda q: q["clear"])


def one(f, bpm, T):
    y = K.load(f)
    e = np.sqrt((y.mean(0)[:y.shape[1] // 2400 * 2400].reshape(-1, 2400) ** 2).mean(1)) + 1e-6
    on = np.nonzero(e > e.max() * 0.02)[0]
    y = y[:, on[0] * 2400:(on[-1] + 1) * 2400]
    m, D = y.mean(0), y.shape[1] / SR
    sec = [m[int(a * SR):int((a + 4) * SR)] for a in np.arange(0, D - 4, 4)]
    lv = np.array([20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-6) for s in sec])
    c = (L.emb_a([y[:, int(a * SR):int((a + 10) * SR)] for a in np.arange(0, max(D - 10, 1), 10)]) @ T.T).cpu().numpy()
    b = K.bands(y)
    lo = 10 * np.log10(10 ** (b[1] / 10) + 10 ** (b[2] / 10))
    k = L.key(m)
    g = tempo(m[int(D * 0.3) * SR:int(D * 0.3 + 40) * SR], bpm)
    con = np.percentile(lv, 90) - np.percentile(lv, 15)
    s = 10 * c[:, 0].mean() - 12 * max(0, c[:, 1].max() - 0.12) - 6 * c[:, 2].mean() + 5 * c[:, 3].mean() - 5 * c[:, 4].mean() + 0.08 * min(con, 18) + 0.15 * lo
    return dict(diem=round(float(s), 2), file=pathlib.Path(f).name, dai=round(D, 1), giong=k[0], ro_giong=k[1], bpm=round(g["bpm"], 1), ro_nhip=round(g["clear"], 2), tuong_phan=round(float(con), 1),
                dai_tan=b, clap=[round(float(v), 2) for v in c.mean(0)], hat_max=round(float(c[:, 1].max()), 2), do_to=[int(round(v)) for v in lv]), y


if __name__ == "__main__":
    T = L.emb_t(WANT)
    R = sorted((one(f, float(sys.argv[2]), T) for f in sorted(pathlib.Path(sys.argv[1]).glob("*.wav"))), key=lambda q: -q[0]["diem"])
    for r, _ in R:
        print(json.dumps(r, ensure_ascii=False))
    if sys.argv[3:]:
        W, H, P = 1200, 150, 12                                          # 12 điểm ảnh một giây
        A = Image.new("RGB", (W, (H + 4) * len(R)))
        for i, (r, y) in enumerate(R):
            S = librosa.power_to_db(librosa.feature.melspectrogram(y=y.mean(0), sr=SR, n_mels=H, hop_length=SR // P, n_fft=8192, fmin=25, fmax=14000), ref=np.max, top_db=65)
            I = Image.fromarray(np.uint8(255 * (S[::-1, :W] + 65) / 65)).convert("RGB")
            d = ImageDraw.Draw(I)
            for t in range(0, I.width, P * 10):
                d.line([(t, 0), (t, 6)], fill=(0, 255, 255))
            d.text((4, 8), f"{r['file']}  {r['giong']}  {r['bpm']}  diem {r['diem']}", fill=(255, 255, 0))
            A.paste(I, (0, i * (H + 4)))
        A.save(sys.argv[3])

"""Đo một loạt bản nhạc vừa sinh để so mô hình hoặc so cách cài: nhịp, giọng, độ liền, độ to, dải tần, trống, CLAP. In mọi bản, không chỉ bản đẹp.

    CUDA_VISIBLE_DEVICES=-1 "$PFX_PY" docs/vipla/tools/postfx/gen_score.py <bpm yêu cầu> <giọng yêu cầu, "D minor"> <ra.jsonl> [--goc <bản gốc.wav>] <tệp.wav> …

Khác listen.py và ost_flow.py (chỉ dò quanh nhịp yêu cầu, lệch xa vẫn báo gần đúng): ở đây nhịp dò tự do 50–220 BPM, và độ trôi đo theo pha của phách.
Tệp đã có trong ra.jsonl thì bỏ qua. Cột:
  nhip      nhịp dò tự do mạnh nhất | nhip_gan: nhịp chính xác trong ±12 % quanh nhịp yêu cầu | phach: độ rõ của phách yêu cầu (0–1, tỉ lệ đoạn 8 s cùng pha)
  troi_ms   phách lệch xa nhất so với lưới đều của đúng nhịp yêu cầu, sau khi bỏ phần lệch cố định đầu bài
  giong     giọng cả bài theo listen.py (hay sai) | bo_not: bộ bảy nốt khớp nhất, gọi tên theo giọng thứ (D minor gồm cả F major) | dung_10s: tỉ lệ đoạn 10 giây đúng bộ nốt yêu cầu
            trong_thang: % năng lượng nằm trong bảy nốt của giọng yêu cầu | bac3: bậc ba thứ trừ bậc ba trưởng, dB; dương là thứ
  hut       chỗ hụt tiếng sâu nhất trước câu kết (88 % đầu bài), dB@giây | im: số giây nhỏ hơn mức chung 20 dB trong khoảng đó | doi_mau: đổi màu âm lớn nhất | het: giây cuối còn tiếng
  lufs, dinh, lra | dai: bảy dải tần của mixkit.bands | nho: độ to còn lại ở loa nhỏ (cắt dưới 150 Hz) so với đủ dải, LU | go: phần năng lượng gõ, % | u220: âm La3 kéo dài so với các nốt khác, dB
  clap      điểm khớp với từng câu trong MO_TA
  hoa_am, cu_go, lech_ms  chỉ khi có --goc: hoà âm giống bản gốc (tương quan chroma từng nửa giây), cú gõ trùng bản gốc (tương quan đường nảy) và độ lệch của chúng"""
import json
import pathlib
import subprocess
import sys

import librosa
import numpy as np
import torch

import listen as Q
import mixkit as K

sys.stdout.reconfigure(encoding="utf-8")
torch.set_num_threads(4)
MO_TA = dict(hung="majestic symphonic orchestra with full choir, epic film score", trong="huge booming war drums and taiko ensemble", ken="French horns playing a heroic theme", hop_xuong="cathedral choir singing sustained vowels",
             dien_tu="synthesizer electronic music", hat="solo singer with lyrics", kem="low quality distorted recording")
SR, H = 48000, 480                                                       # đường nảy tính mỗi 10 ms


def nhip(m, bpm):
    o = librosa.onset.onset_strength(y=m, sr=SR, hop_length=H, n_mels=96)
    o = np.maximum(o - np.convolve(o, np.ones(100) / 100, "same"), 0)
    t = np.arange(len(o)) * H / SR
    F = lambda b, k: abs((o * np.exp(-2j * np.pi * b / 60 * k * t)).mean())
    diem = lambda b: sum(F(b, k) / k ** 0.5 for k in (1, 2, 4))          # phách, nửa phách, móc kép
    tu_do = max(np.arange(50, 220, 0.25), key=diem)
    gan = max(np.arange(bpm * 0.88, bpm * 1.12, 0.05), key=lambda b: sum(F(b, k) for k in (1, 2)))
    k = max((1, 2), key=lambda k: F(bpm, k))                             # theo pha của phách hay nửa phách, cái nào rõ hơn
    w, z = 800, []
    for a in range(0, max(len(o) - w, 1), 200):                          # cửa sổ 8 s, dời 2 s
        z.append((o[a:a + w] * np.exp(-2j * np.pi * bpm / 60 * k * t[a:a + w])).sum())
    z = np.array(z)
    ph = np.unwrap(np.angle(z)) / (2 * np.pi) * 60000 / bpm / k
    return dict(nhip=float(tu_do), nhip_gan=round(float(gan), 2), phach=round(float(abs(np.exp(1j * np.angle(z)).mean())), 2), troi_ms=int(round(float(np.abs(ph - np.median(ph)).max()))))


THANG = [0, 2, 3, 5, 7, 8, 10]                                           # bảy nốt của giọng thứ tự nhiên


def giong(m, key):
    """Máy dò giọng thường dùng (listen.key) chỉ đúng khoảng một nửa số đoạn 10 giây trên chính nhạc phim của mình; hỏi "bảy nốt nào chiếm nhiều năng lượng nhất" thì đúng 16/19 đoạn 10 giây, 10/10 đoạn 20 giây."""
    r = (Q.NOTE.index(key.split()[0]) + (0 if key.endswith("minor") else 9)) % 12
    C = librosa.feature.chroma_cqt(y=librosa.effects.harmonic(librosa.resample(m, orig_sr=SR, target_sr=22050), margin=2), sr=22050, hop_length=1024, fmin=librosa.note_to_hz("A2"), n_octaves=5)
    bo = lambda c: max(range(12), key=lambda i: c[[(i + k) % 12 for k in THANG]].sum())
    c, w = C.mean(1), [bo(q.mean(1)) for q in np.array_split(C, max(1, round(len(m) / SR / 10)), axis=1)]
    return dict(giong=Q.key(m)[0], bo_not=Q.NOTE[bo(c)] + " minor", bo_not_10s=[Q.NOTE[i] for i in w], dung_10s=round(sum(i == r for i in w) / len(w), 2), trong_thang=round(float(100 * c[[(r + k) % 12 for k in THANG]].sum() / c.sum())), bac3=round(float(10 * np.log10(c[(r + 3) % 12] / c[(r + 4) % 12])), 1))


def lien(y):
    m = librosa.resample(y.mean(0), orig_sr=SR, target_sr=22050)
    r = librosa.amplitude_to_db(librosa.feature.rms(y=m, frame_length=4410, hop_length=2205)[0], ref=1.0)
    chung = 10 * np.log10((10 ** (r / 10)).mean())
    s = np.convolve(r, np.ones(5) / 5, "same")
    hut = np.array([min(s[max(0, i - 40):i + 1].max(), s[i:i + 40].max()) - s[i] for i in range(len(s))])
    het = int(np.nonzero(s > chung - 30)[0][-1])
    cuoi = int(len(s) * 0.88)
    hut[:20] = hut[cuoi:] = 0
    i = int(hut.argmax())
    M = librosa.feature.mfcc(y=m, sr=22050, n_mfcc=14, n_fft=4096, hop_length=2205)[1:]
    M = (M - M.mean(1, keepdims=True)) / M.std(1, keepdims=True)
    d = [np.linalg.norm(M[:, i - 25:i].mean(1) - M[:, i:i + 25].mean(1)) for i in range(25, M.shape[1] - 25)]
    j = int(np.argmax(d))
    return dict(hut=round(float(hut[i]), 1), hut_o=round(i / 10, 1), im=round(float((s[30:cuoi] < chung - 20).sum() / 10), 1), het=round(het / 10, 1), doi_mau=round(float(d[j]), 1), doi_mau_o=round((j + 25) / 10, 1), do_to_8=[int(round(float(v.mean() - chung))) for v in np.array_split(r, 8)])


def to(y):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=y.T.astype("<f4").tobytes(), capture_output=True).stderr.decode("utf-8", "replace").rsplit("Summary", 1)[1]
    v = {k: float(p.split(k + ":")[1].split()[0]) for k in ("I", "LRA", "Peak")}
    nho = np.stack([K.X.hp(K.X.hp(c, 150), 150) for c in y])
    m = librosa.resample(y.mean(0), orig_sr=SR, target_sr=22050)
    h, p = librosa.decompose.hpss(np.abs(librosa.stft(m, n_fft=2048)) ** 2)
    S = np.abs(librosa.cqt(m, sr=22050, hop_length=2048, fmin=librosa.note_to_hz("C3"), n_bins=24)) + 1e-6
    nen = 20 * np.log10(np.percentile(S, 10, axis=1))                    # mức luôn có mặt của từng nốt: tiếng ù kéo dài thì cao vọt
    return dict(lufs=v["I"], dinh=v["Peak"], lra=v["LRA"], dai=K.bands(y), nho=round(K.loud(nho)[0] - v["I"], 1), go=round(float(100 * p.sum() / (p.sum() + h.sum()))), u220=round(float(nen[21] - np.median(nen)), 1))


def giong_goc(m, g):
    n = min(len(m), len(g))
    m, g = (librosa.resample(v[:n], orig_sr=SR, target_sr=22050) for v in (m, g))
    c = [librosa.feature.chroma_cqt(y=v, sr=22050, hop_length=1024) for v in (m, g)]
    c = [np.stack([q.mean(1) for q in np.array_split(v, max(1, round(2 * n / SR)), axis=1)]) for v in c]
    c = [v - v.mean(1, keepdims=True) for v in c]
    o = [librosa.onset.onset_strength(y=v, sr=22050, hop_length=221) for v in (m, g)]
    o = [np.maximum(v - np.convolve(v, np.ones(100) / 100, "same"), 0) for v in o]
    r = {d: np.corrcoef(o[0][max(0, d):len(o[0]) + min(0, d)], o[1][max(0, -d):len(o[1]) - max(0, d)])[0, 1] for d in range(-15, 16)}
    d = max(r, key=r.get)
    return dict(hoa_am=round(float(np.mean([(a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9) for a, b in zip(*c)])), 2), cu_go=round(float(r[d]), 2), lech_ms=d * 10)


def mot(f, bpm, key, E, goc=None):
    y = K.load(f).astype("float32")
    m, T = y.mean(0), y.shape[1] / SR
    A = [y[:, int(a * SR):int((a + 10) * SR)] for a in np.linspace(0, max(T - 10, 0), max(1, min(8, round(T / 10))))]
    c = (Q.emb_a(A) @ E.T).cpu().numpy()
    return dict(file=pathlib.Path(f).stem, dai_s=round(T, 1), **nhip(m, bpm), **giong(m, key), **lien(y), **to(y), clap={n: round(float(v), 2) for n, v in zip(MO_TA, c.mean(0))}, hat_max=round(float(c[:, 5].max()), 2), **(giong_goc(m, goc) if goc is not None else {}))


if __name__ == "__main__":
    goc = K.load(sys.argv.pop(sys.argv.index("--goc") + 1)).mean(0).astype("float32") if "--goc" in sys.argv else None
    bpm, key, ra = float(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    co = {json.loads(r)["file"] for r in ra.read_text(encoding="utf-8").splitlines()} if ra.exists() else set()
    E = Q.emb_t(["the sound of " + v for v in MO_TA.values()])
    for f in sys.argv[4:]:
        if f == "--goc" or pathlib.Path(f).stem in co:
            continue
        r = mot(f, bpm, key, E, goc)
        with open(ra, "a", encoding="utf-8") as g:
            g.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(json.dumps(r, ensure_ascii=False), flush=True)

"""Phối một bài nhạc phim hoàn chỉnh từ các bản sinh: xếp lại theo từng ô nhịp, thêm bè trầm, dàn trống lớn, khoảng lặng, cú kết, rồi chốt độ to.

    "$PFX_PY" docs/vipla/tools/postfx/ost_build.py <bản phối.json> <thư mục wav thô> <thư mục ra>

bản phối.json: {"ten", "bpm", "goc_bpm" (gần đúng của bản thô), "doan": [ {"kieu", "tep", "o" (ô nhịp đầu trong bản thô), "n" (số ô), "db", "goc" (tuỳ chọn, nốt trầm từng ô),
"kep" (tuỳ chọn, giai điệu cho kèn trầm chơi kèm: [["D4", số móc kép] …], "-" là nghỉ, lặp cho hết đoạn), "kep_db", "lop" (tuỳ chọn, bản chồng thêm)} … ],
"not" (tuỳ chọn, nốt kèn đặt theo giây): [["D3", giây, dài, dB] …], "T" (tuỳ chọn, tổng số giây), "dau" (giây của ô nhịp đầu)}
kieu: mo (nền trầm, tim đập) · don (dồn nốt đơn) · nen (dồn mạnh, lặng nửa phách cuối) · chinh (chủ đề, nửa nhịp; "bac" 1: trầm nốt dài, 2: bè 3-3-2, 3: thêm móc kép) · nghi (chỉ nền trầm) · ket (một cú rồi ngân)
Ra: <ten>.wav (đã chốt) và <ten>_{nhac,ken,tram,trong}.wav để sau này trộn lại, cùng <ten>_moc.json ghi mốc từng đoạn."""
import json
import pathlib
import sys

import librosa
import numpy as np

import mixkit as K
import ost_map as O

SR = K.SR


def hz(n):
    """Nốt trầm trong khoảng 36–66 Hz (Rê thấp tới Đô)."""
    f = librosa.midi_to_hz(24 + O.NOTE.index(n))
    return f if f >= 36 else 2 * f


class Take:
    """Bản thô kéo về đúng nhịp theo từng khúc tối đa 4 ô (nhịp bản sinh trôi tới 180 ms trong một phút nên không kéo một lần cho cả bài được)."""
    kho = {}

    def __init__(s, f, near, bar):
        r = O.analyse(f, near)
        s.y, s.b, s.bar, s.goc, s.db = K.load(f), np.array(r["bars"]), bar, r["goc"], r["db"]
        print(f"{r['file']}: {r['bpm']} BPM kéo về {240 / bar:.2f}, {len(s.b)} ô")

    def cut(s, i, n, pre=0.02, post=0.02):
        """n ô từ ô i; trả về mảng bắt đầu đúng pre giây trước đầu ô."""
        out = K.Track(n * s.bar + pre + post)
        for k in range(0, n, 4):
            m = min(4, n - k)
            j = np.arange(i + k, min(i + k + m + 1, len(s.b)))
            q, p = np.polyfit(j - j[0], s.b[j], 1) if len(j) > 1 else (np.median(np.diff(s.b)), s.b[j[0]])
            tail = post if k + m == n else 0.02
            a, v = p - pre * q / s.bar, p + (m * s.bar + tail) * q / s.bar
            x = s.y[:, max(0, int(a * SR)):int(v * SR)]
            if a < 0:
                x = np.concatenate([np.zeros((2, int(-a * SR))), x], 1)
            out.put(K.fade(K.stretch(x, q / s.bar), pre, tail), k * s.bar)
        return out.y


def khop(y, bar, lead, a, b):
    """Kiểm độ khớp: nhạc của bản sinh nảy sớm hay muộn bao nhiêu mili giây so với lưới phách, và lệch cao độ bao nhiêu cent so với La 440 Hz."""
    m = y.mean(0)[int(a * SR):int(b * SR)]
    o = librosa.onset.onset_strength(y=m, sr=SR, hop_length=96, n_mels=64)
    g = np.arange((np.ceil((a - lead) / bar * 4)) * bar / 4 + lead - a, len(m) / SR - 0.15, bar / 4)
    s = {d: o[np.clip(((g + d / 1000) * SR / 96).astype(int), 0, len(o) - 1)].mean() for d in range(-120, 121, 4)}
    d = max(s, key=s.get)
    return d, round(float(s[d] / np.mean(list(s.values()))), 2), round(float(librosa.estimate_tuning(y=m, sr=SR)) * 100)


def choi(M, X, moc, bar):
    """Tìm ô nhịp mà bè thêm vào chỏi với nhạc: nốt mạnh nhất của bè X yếu trong nhạc, còn nốt cách nửa cung thì mạnh."""
    bad = []
    for m in moc:
        for i in range(m["so_o"]):
            a, b = int((m["bat_dau"] + i * bar) * SR), int((m["bat_dau"] + (i + 1) * bar) * SR)
            c = [librosa.feature.chroma_stft(y=librosa.resample(q[:, a:b].mean(0), orig_sr=SR, target_sr=11025), sr=11025, n_fft=4096, hop_length=1024, tuning=0).mean(1) for q in (M, X)]
            if np.abs(M[:, a:b]).max() < 1e-3 or np.abs(X[:, a:b]).max() < 1e-3:
                continue
            c = [q / q.max() for q in c]
            for n in np.nonzero(c[1] > 0.75)[0]:
                k = max(c[0][(n + 1) % 12], c[0][(n - 1) % 12])
                if k > 0.7 and c[0][n] < 0.45:
                    bad.append(f"{m['kieu']}@{m['bat_dau'] + i * bar:.1f}s nốt {O.NOTE[n]} ({c[0][n]:.2f} so với {k:.2f})")
    return bad


def tram(L, S, kieu, t, bar, f, last, seed, nxt, bac=2):
    """Bè trầm một ô nhịp. L: tiếng gầm (nghe được trên loa nhỏ), S: sin hạ trầm (loa lớn mới nghe)."""
    e = bar / 8
    if kieu in ("mo", "nghi"):
        L.put(K.growl(f, bar * 1.04, 2.6, 1.5, 0.12, 0.15, seed=seed), t, -15)
        S.put(K.growl(f, bar * 1.02, 1.0, 1.0, 0.10, 0.12, seed=seed), t, -13)
    elif kieu in ("don", "nen"):
        k = 8 - (last and kieu == "nen")                                 # ô cuối đoạn nén: bỏ móc đơn cuối để lặng trước cú nổ
        for i in range(k):
            L.put(K.growl(f if i < 6 or not last else f * 2 ** (2 / 12), e * 0.82, (4 if kieu == "don" else 6) + 0.25 * i, 2.8, tau=e * 0.9, seed=seed * 8 + i), t + i * e, (-13 if kieu == "don" else -10.5) + (i % 4 == 0) * 2.0)
        S.put(K.growl(f, e * k * 0.98, 1.0, 1.0, 0.02, 0.05, seed=seed), t, -12 if kieu == "don" else -10)
    elif kieu == "chinh" and bac == 1:                                   # bậc 1: nốt dài, chừa chỗ cho giai điệu
        L.put(K.growl(2 * f, bar * 0.72, 4.5, 2.8, tau=0.9, rel=0.12, seed=seed), t, -10).put(K.growl(f, bar * 0.97, 4.5, 2.2, tau=1.4, rel=0.1, seed=seed + 1), t, -10.5)
        L.put(K.growl(2 * f, bar * 0.22, 5.0, 3.0, tau=0.4, seed=seed + 2), t + 6 * e, -12)
        S.put(K.sub(f, bar * 1.0, 1.6, 1.4), t, -8)
    elif kieu == "chinh":
        if bac == 3:                                                     # bậc 3: thêm móc kép giật dưới bè 3-3-2
            for i in range(16):
                if i % 4:
                    L.put(K.growl(f, bar / 16 * 0.75, 7.0, 3.2, tau=0.09, seed=seed * 16 + i), t + i * bar / 16, -16 + (i % 2 == 0) * 2)
        for i, d in ((0, 3), (3, 3), (6, 2)):                            # 3-3-2: lắc lư, ngầu mà vẫn nặng
            g = f if i < 6 else (nxt if last is False and nxt else f)
            L.put(K.growl(2 * f if i < 6 else (f + g), e * d * 0.92, 5.0, 3.2, tau=0.55, seed=seed * 8 + i), t + i * e, -9.5 - (i == 3) * 1.5)
            L.put(K.growl(f, e * d * 0.94, 5.0, 2.4, tau=0.7, seed=seed * 8 + i + 3), t + i * e, -11)
        S.put(K.sub(f, bar * 1.0, 1.6, 1.4), t, -8)
    elif kieu == "ket":
        L.put(K.growl(2 * f, 3.2, 5.0, 2.6, tau=1.2, rel=0.6, seed=seed), t, -9).put(K.growl(f, 4.0, 4.0, 2.0, tau=1.5, rel=0.8, seed=seed + 1), t, -10)
        S.put(K.sub(f, 4.5, 2.6, 1.8), t, -6)


def trong(D, kieu, t, bar, i, n, seed):
    """Dàn trống lớn một ô nhịp; hai ô cuối đoạn có câu dồn."""
    q, last = bar / 4, i == n - 1
    big = lambda at, f, g, h=0.6, d=1.6, s=0: D.put(K.taiko(f, d, h, seed=seed * 16 + s), at, g, ((s % 3) - 1) * 0.15)
    if kieu == "mo":
        big(t, 46, -14, 0.3), big(t + q * 0.75, 48, -18, 0.25, s=1)       # tim đập
    elif kieu == "nghi":
        big(t, 46, -15, 0.3)
    elif kieu == "don":
        big(t, 48, -11, 0.5), big(t + 2 * q, 52, -13, 0.5, s=1)
        for k in (5, 7):
            big(t + k * q / 2, 66, -19, 0.4, 0.7, k)
    elif kieu == "nen":
        for k in range(4 - last):
            big(t + k * q, 50, -10.5 + 0.6 * k, 0.6, 1.0, k)
        for k in range(1, 13 if last else 16, 1 if last else 2):
            big(t + k * q / 4, 72, -20 + 0.45 * k, 0.45, 0.5, k)
    elif kieu == "chinh":
        big(t, 46, -4.5, 0.7, 2.0), big(t + 2 * q, 58, -6, 0.9, 1.4, 1)
        big(t + 1.5 * q, 50, -11, 0.5, 0.9, 2)
        for k in (5, 6, 7) if last else ():
            big(t + k * q / 2, 64 + 4 * (k - 5), -10 + k - 5, 0.6, 0.6, k)
    elif kieu == "ket":
        big(t, 44, -3, 0.7, 2.6), big(t + 0.006, 56, -7, 0.8, 1.8, 1)


MUC = dict(mo=(-10, -8), don=(-7, -4), nen=(-4, -1), chinh=(0, 0), nghi=(-10, -10), ket=(1, 1))      # độ to đầu và cuối đoạn, dB


def build(C, raw, out):
    bar, doan = 240 / C["bpm"], C["doan"]
    N = sum(d["n"] for d in doan)
    T = C.get("T") or N * bar + C.get("duoi", 4.0)
    lead = C.get("dau", 0.05)
    M, L, S, D, B, moc, k = *(K.Track(T) for _ in range(5)), [], 0
    for j, d in enumerate(doan):
        t = lead + k * bar
        src = None
        if d.get("tep"):
            for e in [d] + d.get("lop", []):                              # "lop": các bản chồng thêm cùng lúc, mỗi bản {tep, o, db, goc_bpm}
                w = Take.kho.get(e["tep"]) or Take(raw / e["tep"], e.get("goc_bpm", C["goc_bpm"]), bar)
                Take.kho[e["tep"]] = w
                src = src or w
                x = w.cut(e["o"], d["n"], post=1.5 if d["kieu"] == "ket" else 0.02)
                if d["kieu"] == "nen":                                   # lặng nửa phách trước cú nổ
                    h = int((d["n"] * bar - bar / 8 + 0.02) * SR)
                    x[:, h:] = 0
                    x[:, h - 960:h] *= np.linspace(1, 0, 960)
                M.put(x, t, e.get("db", 0), 0, 0.02)
        roots = d.get("goc") or [g[0] for g in src.goc[d["o"]:d["o"] + d["n"]]]
        roots = (roots * d["n"])[:d["n"]]
        for i in range(d["n"]):
            f = hz(roots[i])
            tram(L, S, d["kieu"], t + i * bar, bar, f, i == d["n"] - 1, k + i, hz(roots[i + 1]) if i + 1 < d["n"] else None, d.get("bac", 2))
            trong(D, d["kieu"], t + i * bar, bar, i, d["n"], 300 + k + i)
        if d.get("kep"):
            q, w, i = 0, bar / 16, 0
            while q < 16 * d["n"]:
                n, c = d["kep"][i % len(d["kep"])]
                c = min(c, 16 * d["n"] - q)
                if n != "-":
                    f = float(librosa.note_to_hz(n)) * 2 ** (C.get("cent", 0) / 1200)
                    for o, v in ((1, -3), (0.5, 0), *(((0.25, -3),) if d.get("day") else ())):
                        B.put(K.horn(f * o, c * w * 0.97, seed=1000 + 7 * i + int(4 * o)), t + q * w, -14 + v + d.get("kep_db", 0))
                q, i = q + c, i + 1
        if d["kieu"] == "nen":
            M.put(K.riser(bar * min(2, d["n"]) - bar / 8, hz(roots[0]) * 2, 1.0, j, 2.4, 0.22), t + (d["n"] - min(2, d["n"])) * bar, -17)
        if d["kieu"] in ("chinh", "ket"):
            M.put(K.braam(hz(roots[0]) * 2, 2.4, j, 0.6), t, -15)
        moc.append(dict(kieu=d["kieu"], bat_dau=round(t, 3), so_o=d["n"], goc=roots))
        k += d["n"]
    pts = [q for m, d in zip(moc, doan) for a, b in [d.get("muc", MUC[d["kieu"]])] for q in ((m["bat_dau"] - 0.01, a), (m["bat_dau"] + d["n"] * bar - 0.03, b))]
    for X in (M, L, S, D, B):
        X.env([(0, pts[0][1])] + pts + [(T, pts[-1][1])])
    hall = K.verb(D.y, 2.8, 1.0, 3200, seed=5)
    D.put(hall, 0, -15)
    nhac = K.ff(M.y, "highpass=f=48:poles=2") if C.get("cat_tram", True) else M.y          # nhường dải dưới 48 Hz cho bè trầm của mình
    nhac = K.warm(nhac, C.get("tram", 2.0), C.get("cao", -3.5), body=0)
    low = np.stack([K.X.lp(c, 9000) for c in L.y]) + S.y
    day = np.stack([K.X.lp(c, 120) for c in low])                        # dưới 120 Hz né mạnh và nhanh: trống và trầm cùng dải, lệch pha là triệt tiêu nhau đúng lúc gõ
    low = K.duck(day, D.y, 14.0, 0.001, 0.07, -22) + K.duck(low - day, D.y, 5.0, 0.003, 0.14, -22)
    nhac = K.duck(nhac, D.y, 2.0, 0.003, 0.12, -20)
    g = C.get("muc", {})
    for i, (n, at, d, v) in enumerate(C.get("not", [])):                  # nốt kèn đặt theo giây, để khớp mốc hình
        f = float(librosa.note_to_hz(n))
        for o, w in ((1, 0), (0.5, -1)):
            B.put(K.horn(f * o, d, 0.018 if d < 0.4 else 0.03, 0.07 if d < 0.4 else 0.35, 6.0, seed=2000 + 7 * i + int(4 * o)), at, -12 + v + w)
    B.put(K.verb(B.y, 2.6, 1.0, 3500, seed=8), 0, -11)
    ken = K.duck(B.y, D.y, 2.5, 0.003, 0.12, -20)
    stems = dict(nhac=nhac * K.db(g.get("nhac", 0)), ken=ken * K.db(g.get("ken", 0)), tram=low * K.db(g.get("tram", 0)), trong=D.y * K.db(g.get("trong", 0)))
    for m in moc:                                                        # hút hơi ngay trước cú kết để cú đó bật hẳn lên
        if m["kieu"] == "ket" and C.get("hut", 0.11):
            h, e = C.get("hut", 0.11), m["bat_dau"]
            w = K.db(np.interp(np.arange(N1 := next(iter(stems.values())).shape[1]) / SR, [e - h - 0.03, e - h, e - 0.012, e - 0.004], [0, -22, -22, 0]))
            stems = {n: x * w[:N1] for n, x in stems.items()}
    y = K.fade(sum(stems.values()), 0.02, C.get("tat", 2.5))
    y = K.master(y, C.get("lufs", -14.0), -1.2)
    out.mkdir(parents=True, exist_ok=True)
    K.save(out / f"{C['ten']}.wav", y)
    for n, x in stems.items():
        K.sf.write(out / f"{C['ten']}_{n}.wav", x.T, SR, subtype="FLOAT")
    (out / f"{C['ten']}_moc.json").write_text(json.dumps(dict(bpm=C["bpm"], bar=bar, doan=moc), ensure_ascii=False, indent=1), encoding="utf-8")
    print(C["ten"], f"{y.shape[1] / SR:.1f} s, LUFS và đỉnh {K.loud(y)}, dải tần {K.bands(y)}")
    print("   độ to từng thành phần (LUFS):", {n: round(K.loud(x)[0], 1) for n, x in stems.items() if np.abs(x).max() > 1e-6})
    r = lambda a, b: round(float(20 * np.log10(np.sqrt((y[:, int(a * SR):int(b * SR)] ** 2).mean()) + 1e-6)), 1)
    print("   nhạc so với lưới (ms, độ rõ, cent):", [(m["kieu"], *khop(M.y, bar, lead, m["bat_dau"], m["bat_dau"] + m["so_o"] * bar)) for m in moc if m["so_o"] > 1])
    print("   chỗ chỏi: trầm", choi(M.y, L.y, moc, bar) or "không", "| kèn", choi(M.y, B.y, moc, bar) or "không")
    print("   từng đoạn (dB):", [(m["kieu"], m["bat_dau"], r(m["bat_dau"], m["bat_dau"] + m["so_o"] * bar)) for m in moc])
    return y


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build(json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))

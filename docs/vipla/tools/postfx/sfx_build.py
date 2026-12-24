"""Dựng thư viện tiếng động: lấy bản sinh tốt nhất của Stable Audio 3 (theo listen.py) và tiếng tổng hợp bằng mã, cắt gọn, chốt mức, ghi tệp và mục lục.

    "$PFX_PY" docs/vipla/tools/postfx/sfx_build.py <thư mục bản thô sfx/raw>

Mọi tệp: WAV 48 kHz 24 bit stereo, đỉnh −1 dBFS (nền −12). `anchor` trong mục lục là giây của cú đập (hoặc chỗ dừng của tiếng dâng) để đặt trúng khung hình."""
import json
import pathlib
import sys

import numpy as np

import mixkit as K
from mixkit import SR, X, tt

RAW = pathlib.Path(sys.argv[1])
LIB = pathlib.Path(__file__).resolve().parents[2] / "library"
RANK = json.loads((RAW / "rank.json").read_text(encoding="utf-8"))
LED = {r["file"]: r for r in map(json.loads, open(RAW / "ledger.jsonl", encoding="utf-8"))}
CAT = []


def trim(y, head=0.004, thr=0.012, fout=0.06):
    """Bỏ im lặng hai đầu, giữ đuôi tới khi tắt."""
    m = np.abs(y).max(0)
    on = np.nonzero(m > m.max() * thr)[0]
    a, b = max(0, on[0] - int(head * SR)), min(y.shape[1], on[-1] + int(0.05 * SR))
    return K.fade(y[:, a:b], 0.002, min(fout, (b - a) / SR / 4))


def put(path, y, use, anchor="cú đập", src="mã", lic="của Vipla (tổng hợp bằng mã)", peak=-1.0, **kw):
    y = K.st(y)
    y = y / np.abs(y).max() * K.db(peak)
    m = np.abs(y).max(0)
    if anchor == "cú đập":
        h = SR // 500
        e = np.sqrt((m[:len(m) // h * h].reshape(-1, h) ** 2).mean(1))
        a = float(np.argmax(e > e.max() * 0.5)) * h / SR
    elif anchor == "đỉnh":
        a = float(np.argmax(np.convolve(m, np.ones(960) / 960, "same"))) / SR
    elif anchor == "cuối":
        a = y.shape[1] / SR
    else:
        a = 0.0
    f = LIB / "sfx" / path
    K.save(f.with_suffix(".wav"), y)
    CAT.append(dict(file=f"sfx/{path}.wav", use=use, seconds=round(y.shape[1] / SR, 2), anchor=round(a, 3), source=src, licence=lic, **kw))


def sa3(path, i, use, n=2, anchor="cú đập", fn=None, peak=-1.0, thr=0.012, fout=0.06):
    """Lấy n bản đứng đầu bảng xếp hạng của nhóm i."""
    for k, r in enumerate(RANK[i][:n]):
        L = LED[r["file"]]
        y = trim(K.load(RAW / r["file"]), thr=thr, fout=fout)
        put(f"{path}_{k + 1:02d}", fn(y) if fn else y, use, anchor, "Stable Audio 3 small-sfx", "Stability AI Community License", peak, prompt=L["prompt"], seed=L["seed"], clap=r["clap"])


def metal(f0, d, seed, clicky=1.0, body=1.0):
    """Kim loại đập: mốt không hoà âm, tiếng tách, thân trầm, ngàm bập lần hai."""
    r, t = np.random.default_rng(seed), tt(d)
    out = []
    for c in range(2):
        y = sum(a * np.sin(2 * np.pi * f0 * m * r.uniform(0.996, 1.004) * t + r.uniform(0, 6)) * np.exp(-t / (q * d)) for m, a, q in ((1, 1, .22), (1.52, .7, .17), (2.31, .65, .13), (3.87, .5, .09), (5.33, .4, .06), (7.9, .25, .04), (11.2, .15, .025)))
        n = r.standard_normal(len(t))
        ck = X.hp(n, 2600) * np.exp(-t / 0.005) * 1.2 * clicky
        k = int(0.042 * SR)
        lk = np.r_[np.zeros(k), (X.bp(n, 1300, 6000) * np.exp(-t / 0.009))[:-k]] * 0.7 * clicky
        bd = np.sin(2 * np.pi * (62 * t + 2.2 * (1 - np.exp(-t / 0.028)))) * np.exp(-t / 0.13) * 1.6 * body
        out.append(np.tanh(1.4 * (0.5 * y + ck + lk + bd)))
    return K.fade(np.array(out), 0, 0.05)


def bell(f, d=2.4, bright=1.0, seed=0):
    t, r = tt(d), np.random.default_rng(seed)
    return np.array([sum(a * np.sin(2 * np.pi * f * m * (1 + c * 0.0006) * t + r.uniform(0, 6)) * np.exp(-t / (q * d / 2.4)) for m, a, q in ((1, 1, .9), (2.0, .45 * bright, .55), (3.01, .28 * bright, .32), (4.23, .16 * bright, .18), (6.8, .1 * bright, .08))) for c in (-1, 1)]) * np.clip(t / 0.003, 0, 1)


def shimmer(d, seed, up=True, notes=(0, 3, 7, 10, 12, 15, 19, 22, 24), f0=587.33, n=46):
    """Lấp lánh: chùm chuông thuỷ tinh chạy lên cùng một vệt gió sáng."""
    r = np.random.default_rng(seed)
    T = K.Track(d + 1.6)
    for k in range(n):
        u = (k + r.random()) / n
        q = notes[min(len(notes) - 1, int((u if up else 1 - u) * len(notes) * 0.99))]
        T.put(bell(f0 * 2 ** (q / 12) * r.choice([1, 2, 4], p=[.25, .5, .25]), 0.9, 0.7, k), u * d, -20 + 8 * np.sin(np.pi * u) + r.uniform(-4, 2), r.uniform(-0.8, 0.8))
    t = tt(d + 0.4)
    u = np.clip(t / d, 0, 1)
    air = np.array([X.hp(r.standard_normal(len(t)), 5200) for _ in "lr"]) * np.sin(np.pi * np.clip(t / (d + 0.4), 0, 1)) ** 2 * 0.05
    T.put(air)
    return T.y + K.verb(T.y, 2.2, 0.5, 11000, seed=seed)[:, :T.y.shape[1]]


# ---- lớp trầm, va đập
sa3("impact/sub-boom", "impact-sub-boom", "Cú trầm dài: nổ, chốt cảnh, hiện logo", 2, fout=0.8)
sa3("impact/braam-ai", "impact-braam", "Kèn trầm gằn: cú nhấn trailer", 2, "đỉnh", fout=0.4)
put("impact/braam_re_01", K.braam(36.71, 3.4, 4), "Kèn trầm giọng Rê, sạch, chồng được lên nhạc Rê thứ hoặc Rê trưởng", key="D")
put("impact/braam_re_02", K.braam(36.71, 2.2, 9, 1.4, (1, 2, 3, 5)), "Kèn trầm giọng Rê, ngắn và sáng hơn", key="D")
put("impact/sub-drop_re_01", K.sub(36.71, 3.0, 2.6, 1.1), "Cú trầm rơi xuống nốt Rê, để dưới mọi cú đập lớn", key="D")
put("impact/sub-drop_re_02", K.sub(36.71, 1.4, 3.2, 0.4), "Cú trầm rơi ngắn cho cú đập vừa", key="D")
for k, (f, d, u) in enumerate(((46, 2.0, "Trống lớn cả dàn, cú chính"), (58, 1.4, "Trống lớn, nhịp dồn"), (92, 0.8, "Trống nhỏ, móc kép"))):
    put(f"impact/taiko_{k + 1:02d}", K.taiko(f, d, seed=9 + k), u)
y = K.taiko(46, 2.0, seed=9)
T_ = K.Track(4.0).put(y).put(K.sub(36.71, 3.0, 2.6, 1.1), 0, -1).put(metal(210, 1.2, 5), 0, -5)
put("impact/logo-lock_01", T_.y + K.verb(T_.y, 2.8, 0.45, 5200, seed=3)[:, :T_.y.shape[1]], "Cú khớp lớn trọn gói: trống, trầm, kim loại, vang. Dùng khi logo hoặc robot khoá vào nhau", key="D")

# ---- cơ khí
sa3("mech/plate-slam", "mech-plate-slam", "Tấm giáp đập vào khung", 3)
sa3("mech/metal-lock", "impact-metal-lock", "Khoá thép bập, gọn", 3)
sa3("mech/snap-click", "mech-click-small", "Chốt nhựa nhỏ bấm vào lỗ, tiếng gần", 3)
sa3("mech/servo", "mech-servo-move", "Động cơ khớp quay một nhịp", 3, "đầu")
for k, (f, d, c, b, u) in enumerate(((420, 0.9, 1, 1, "Giáp lớn"), (1500, 0.45, 1, .35, "Viền thép, sáng và gọn"), (640, 0.7, 1, .8, "Khung"), (240, 1.5, .8, 1.3, "Khối nặng"))):
    put(f"mech/clank_{k + 1:02d}", metal(f, d, 40 + k, c, b), f"Kim loại đập bằng mã: {u}")

# ---- gió, dâng
sa3("whoosh/fast", "whoosh-fast", "Vật nhỏ bay vụt qua máy", 3, "đỉnh")
sa3("whoosh/heavy", "whoosh-heavy", "Khối lớn quét qua, máy quay lùi nhanh", 3, "đỉnh")
sa3("riser/tension-ai", "riser-tension", "Dâng căng rồi tắt", 2, "đỉnh")
sa3("riser/reverse-ai", "riser-reverse", "Chập chờn đảo ngược hút vào", 2, "đỉnh")
for k, (d, o, u) in enumerate(((1.52, 2.0, "3,5 phách ở 138 BPM"), (3.0, 2.0, "3 giây"), (6.0, 2.5, "6 giây"))):
    put(f"riser/synth_re_{k + 1:02d}", K.riser(d, 73.42, o, 1 + k), f"Dâng giọng Rê, tắt phụt đúng cuối, dài {u}", "cuối", key="D")
put("riser/suck-in_01", K.swell(K.braam(73.42, 1.0, 2), 0.87), "Hút ngược trước cú đập, hai phách ở 138 BPM", "cuối", key="D")
put("riser/suck-in_02", K.swell(metal(420, 0.9, 41), 0.5), "Hút ngược kim loại, nửa giây", "cuối")

# ---- năng lượng
sa3("energy/arc", "energy-arc", "Tia điện nổ lách tách", 4, "đầu")
sa3("energy/charge", "energy-charge", "Lõi năng lượng nạp dần", 2, "cuối", fout=0.02)
sa3("energy/burst", "energy-burst", "Sóng năng lượng bung ra", 3)
sa3("energy/sparks", "spark-shower", "Mưa tia lửa rơi", 3, "đầu")

# ---- giao diện, bản vẽ
sa3("ui/glitch", "ui-glitch", "Nhiễu hình chớp nhoáng", 4, "đầu")
sa3("ui/scan", "ui-blueprint-draw", "Máy quét chạy nét", 2, "đầu")
r, t = np.random.default_rng(4), tt(1.1)
u = t / 1.1
on = K.Track(1.8).put(np.sin(2 * np.pi * np.cumsum(180 + 1500 * u ** 0.5) / SR) * np.exp(-t / 0.35) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * t))), 0, -8)
for k, q in enumerate((0, 7, 12, 19)):
    on.put(bell(587.33 * 2 ** (q / 12), 1.0, 0.8, k), 0.05 + 0.055 * k, -9, (-1) ** k * 0.4)
put("ui/hologram-on_01", on.y + K.verb(on.y, 1.6, 0.4, 9000, seed=1)[:, :on.y.shape[1]], "Hình chiếu bật lên", "đầu", key="D")
tk = K.Track(1.5)
for k in range(26):
    tk.put(X.bp(r.standard_normal(960), 2500, 9000) * np.exp(-np.arange(960) / 90) + 0.5 * np.sin(2 * np.pi * r.choice([2349, 3520, 4699]) * np.arange(960) / SR) * np.exp(-np.arange(960) / 160), k * 1.35 / 26 + r.uniform(0, 0.02), -6 + r.uniform(-8, 0), r.uniform(-.8, .8))
put("ui/blueprint-ticks_01", tk.y + K.verb(tk.y, 1.0, 0.35, 9000, seed=2)[:, :tk.y.shape[1]], "Nét vẽ kỹ thuật chạy, tích tắc nhỏ", "đầu")

# ---- lấp lánh
put("shine/sweep-up_re_01", shimmer(1.1, 5), "Vệt sáng quét qua logo, Rê thứ", "đầu", key="Dm")
put("shine/sweep-up_re_02", shimmer(1.1, 6, notes=(0, 4, 7, 11, 12, 16, 19, 23, 24)), "Vệt sáng quét qua logo, Rê trưởng", "đầu", key="D")
g = K.Track(3.0).put(bell(2349.3, 2.6, 1.3, 1), 0, -4).put(bell(1174.7, 2.6, 0.8, 2), 0, -8).put(bell(3520, 1.6, 1, 3), 0.03, -10, 0.4)
put("shine/glint_re_01", g.y + K.verb(g.y, 2.4, 0.5, 12000, seed=6)[:, :g.y.shape[1]], "Một chấm loé ở góc logo", key="D")

# ---- nền, đuôi
sa3("ambience/hangar", "ambience-hangar", "Nền xưởng lớn, ù trầm, 11 giây", 2, "đầu", peak=-12, fout=1.0)
sa3("tail/debris", "tail-debris", "Bụi vụn rơi sau cú đập", 2, "đầu", thr=0.03)

(LIB / "sfx").mkdir(parents=True, exist_ok=True)
(LIB / "sfx/catalog.json").write_text(json.dumps(CAT, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(CAT), "tệp", round(sum(p.stat().st_size for p in (LIB / "sfx").rglob("*.wav")) / 1e6, 1), "MB")

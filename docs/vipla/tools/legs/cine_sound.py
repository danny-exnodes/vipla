"""Tiếng động cho bản lắp ráp kiểu bom tấn: tổng hợp bằng mã, rơi đúng khung của từng cú đóng. Không dùng mẫu thu sẵn, không lấy tiếng của phim nào.

    "$VIPLA_PY" docs/vipla/tools/legs/cine_sound.py <ra.wav>      đọc mốc qua cine_events.py

Viên gạch âm thanh (lọc, nhiễu, trộn, giới hạn đỉnh) dùng lại từ D:/Projects/Danny/claude-film-lab/tools/audio/sfx.py."""
import pathlib
import sys
import wave

import cine_events
import parts as P

P.low()
import numpy as np  # noqa: E402

sys.dont_write_bytecode = True
sys.path.insert(0, "D:/Projects/Danny/claude-film-lab/tools/audio")
import sfx as X  # noqa: E402

SR = X.SR
E = cine_events.load()
sec = lambda f: (f - 1 + E["lead"]) / E["fps"]                         # tệp tiếng gồm cả đoạn dẫn vào


def clank(size, kind, seed):
    """Kim loại đập: vài mốt không hoà âm tắt nhanh, tiếng "tách" ở đầu, thân trầm theo cỡ mảnh."""
    r = X.rng_for(seed, "clank")
    b = float(np.clip(size / 90, 0.08, 1))
    d = 0.25 + 0.75 * b
    t = X.t_(d)
    f0 = {"giap": 420, "servo": 300, "khung": 520, "thep": 1500}[kind] * (1.5 - 0.75 * b) * r.uniform(0.92, 1.08)
    y = sum(a * np.sin(2 * np.pi * f0 * m * t + r.uniform(0, 6)) * np.exp(-t / (tau * (0.35 + b))) for m, a, tau in ((1, 1, 0.16), (1.51, 0.7, 0.12), (2.37, 0.6, 0.09), (3.93, 0.45, 0.06), (5.42, 0.35, 0.045), (8.1, 0.2, 0.03)))
    click = X.hp(X.noise(d, r), 2500) * np.exp(-t / 0.006) * 0.9
    lock = np.zeros_like(t)                                            # tiếng ngàm bập thứ hai, 45 ms sau
    k = X.nsamp(0.045)
    lock[k:] = (X.bp(X.noise(d, r), 1200, 5200) * np.exp(-t / 0.010))[:-k] * 0.5
    body = np.sin(2 * np.pi * (58 + 60 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.12) * 1.5 * b ** 1.2
    return X.fade(X.norm(np.tanh(1.3 * (0.55 * y + click + lock + body))), 0, 0.03)


def whoosh(d, size, seed):
    r = X.rng_for(seed, "whoosh")
    n = X.nsamp(d)
    u = np.linspace(0, 1, n)
    f = 260 + 2300 * u ** 2.2
    x = X.lp(r.standard_normal(n), 420)
    y = x * np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * X.bp(r.standard_normal(n), 300, 1400)
    return X.norm(y * u ** 2.0 * np.clip((1 - u) / 0.06, 0, 1))


def boom(d=2.6):
    t = X.t_(d)
    y = np.sin(2 * np.pi * (34 * t + 60 * 0.07 * (1 - np.exp(-t / 0.07)))) * np.exp(-t / 0.75)
    n = X.lp(X.noise(d, X.rng_for(3, "boom")), 900) * np.exp(-t / 0.18) * 0.8
    return X.fade(X.norm(np.tanh(1.8 * (y + n))), 0, 0.3)


def bullet(put, b):
    """Thời gian chậm: mọi tiếng tụt xuống, tim đập trầm, rồi ở mỗi servo có tiếng khoá mục tiêu, bảng bung ra, chữ chạy, kim quét."""
    a, z = sec(b["dong_bang"] - 8), sec(b["chay_lai"])
    d = 2.2
    u = np.linspace(0, 1, X.nsamp(d))
    f = 420 * np.exp(-3.1 * u) + 26                                    # băng từ bị hãm
    put(X.norm(np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.503) / SR) + 0.35 * X.lp(X.noise(d, X.rng_for(5, "slow")), 700)) * np.clip(u / 0.04, 0, 1) * (1 - u) ** 1.3, a, 0.55)
    q = a + 1.6
    while q < z - 1.2:                                                 # nhịp tim 50 nhịp/phút
        for dt, g in ((0, 0.34), (0.26, 0.22)):
            t = X.t_(0.45)
            put(np.sin(2 * np.pi * (44 * t + 1.6 * (1 - np.exp(-t / 0.03)))) * np.exp(-t / 0.12), q + dt, g)
        q += 1.2
    t = X.t_(z - a)                                                    # tiếng ngân mỏng, rất nhỏ
    put(X.fade(sum(np.sin(2 * np.pi * f0 * t + 0.6 * np.sin(2 * np.pi * r * t)) for f0, r in ((220, .13), (331, .17), (497, .11))) / 3, 2.0, 1.0), a, 0.045)
    tone = lambda f0, d, tau: np.sin(2 * np.pi * f0 * X.t_(d)) * np.exp(-X.t_(d) / tau) * np.clip(X.t_(d) / 0.002, 0, 1)
    for i, s in enumerate(b["servo"]):
        h, r = sec(s["toi"]), X.rng_for(i, "hud")
        put(whoosh(0.95, 60, 900 + i), h - 0.95, 0.20, 0.3 * (-1) ** i)
        for k, f0 in enumerate((1480, 1480, 2220)):                    # khoá mục tiêu: tít tít tíít
            put(tone(f0, 0.16 if k < 2 else 0.3, 0.05 if k < 2 else 0.12), h - 0.16 + 0.09 * k, 0.12)
        n = X.nsamp(0.5)                                               # bảng bung ra
        u = np.linspace(0, 1, n)
        put(X.norm(np.sin(2 * np.pi * np.cumsum(240 + 1500 * u ** 0.6) / SR) * 0.6 + X.bp(r.standard_normal(n), 1800, 7000) * 0.7) * np.sin(np.pi * u ** 0.55) ** 1.4, h + 0.30, 0.19)
        for k in range(26):                                            # chữ chạy
            put(tone(2600 + 1500 * r.random(), 0.03, 0.006), h + 0.70 + 0.045 * k + 0.02 * r.random(), 0.05, r.uniform(-0.5, 0.5))
        n = X.nsamp(1.9)                                               # mô tơ quay theo kim đồng hồ
        u = np.linspace(0, 1, n)
        ph = np.cumsum(210 + 230 * np.abs(np.sin(2 * np.pi * u * 1.0)) ** 0.7) / SR
        put(X.norm(X.bp(0.6 * (2 * (ph % 1) - 1) + 0.3 * np.sin(2 * np.pi * 6.02 * ph) + 0.1 * r.standard_normal(n), 350, 4200)) * np.clip(u / 0.06, 0, 1) * np.clip((1 - u) / 0.1, 0, 1), h + 1.27, 0.085)
        put(X.norm(np.sin(2 * np.pi * np.cumsum(np.linspace(1500, 260, X.nsamp(0.3))) / SR)) * np.linspace(1, 0, X.nsamp(0.3)) ** 1.5, sec(s["roi"]) - 0.3, 0.11)


def main(out):
    T = (E["frames"] + E["lead"]) / E["fps"]
    B, L = X.stereo(T + 0.02), []
    put = lambda x, at, g, pan=0.0: X.add(B, np.asarray(x, np.float32)[: max(0, len(B) - X.nsamp(max(at, 0)))], at=max(0, at), gain=g, pan=pan)
    t = X.t_(T)                                                        # nền trầm, dâng dần trong từng cảnh, hụt đi ngay trước cú chốt
    bed = np.sin(2 * np.pi * 36.7 * t) + 0.6 * np.sin(2 * np.pi * 55.1 * t + np.sin(2 * np.pi * 0.21 * t)) + 1.5 * X.lp(X.noise(T, X.rng_for(1, "bed")), 160)
    F, big = t * E["fps"] + 1 - E["lead"], [b for b in E["booms"] if b["manh"] >= 1]
    env = np.full_like(t, 0.35)
    for c in E["canh"]:
        hit = [b["f"] for b in big if c["start"] < b["f"] <= c["end"]]
        if hit and c["start"] > 1:
            u = (F - c["start"]) / (hit[-1] - 4 - c["start"])
            env = np.where((u >= 0) & (u < 1), 0.35 + 0.55 * u ** 2, np.where((u >= 1) & (F < hit[-1]), 0.05, env))
    b = E["bullet"]
    slow = (F > b["dong_bang"]) & (F < b["chay_lai"])
    env = np.where(slow, 0.16, env)
    put(X.fade(X.norm(bed) * X.lp(env, 12), 0.6, 1.2), 0, 0.30)
    bullet(put, b)
    for q, b in enumerate(big):                                        # tiếng dâng trước mỗi cú chốt lớn
        d = min(2.6, sec(b["f"]) - 0.05)
        u = np.linspace(0, 1, X.nsamp(d))
        put(X.norm(np.sin(2 * np.pi * np.cumsum(90 + 900 * u ** 3) / SR) * u ** 3 + 0.7 * X.hp(X.noise(d, X.rng_for(q, "rise")), 2500) * u ** 4), sec(b["f"]) - d - 0.03, 0.22)
    for i, e in enumerate(E["su_kien"]):
        pan = 0.55 * np.sin(i * 2.4)
        s = np.clip(e["co_mm"] / 90, 0.1, 1)
        put(whoosh(sec(e["dong"]) - sec(e["bay"]), e["co_mm"], i), sec(e["bay"]), (0.08 + 0.11 * s) * e["manh"], pan)
        g = (0.20 + 0.42 * s) * e["manh"] ** 0.6
        put(clank(e["co_mm"], e["vat"], i), sec(e["dong"]), g, pan * 0.6)
        L.append((sec(e["dong"]), e["ten"], g))
    for c in E["canh"][1:]:                                            # mảnh hiện ra: chùm tiếng điện tử ngắn, cao dần
        r = X.rng_for(c["start"], "hien")
        for q in range(16):
            tt = X.t_(0.2)
            put(np.sin(2 * np.pi * (1300 + 70 * q + 500 * r.random() - 2200 * tt) * tt) * np.exp(-tt / 0.05), sec(c["start"] + 2 + 2.4 * q), 0.04, r.uniform(-0.7, 0.7))
    for i, c in enumerate(E["may_quay"][1:]):                          # máy quay lướt tới chỗ ráp kế tiếp: luồng gió trầm, mạnh nhất ở giữa đường
        r = X.rng_for(i, "luot")
        d = sec(c["toi"]) - sec(c["di"]) + 0.25
        u = np.linspace(0, 1, X.nsamp(d))
        w = X.norm(X.lp(r.standard_normal(len(u)), 520) + 0.35 * X.bp(r.standard_normal(len(u)), 500, 1900)) * np.sin(np.pi * u) ** 2.2
        put(w, sec(c["di"]), 0.17 + 0.05 * min(d, 1.6), 0.4 * (-1) ** i)
    c = E["may_quay"][0]                                               # bản vẽ hiện ra: tiếng quét đi lên
    u = np.linspace(0, 1, X.nsamp(1.3))
    put(X.norm(np.sin(2 * np.pi * np.cumsum(180 + 1300 * u ** 1.4) / SR) * 0.5 + 0.6 * X.hp(X.noise(1.3, X.rng_for(2, "ve")), 3000)) * np.sin(np.pi * u ** 0.7) ** 1.5, sec(c["di"] + 2), 0.13)
    for b in E["booms"]:
        put(boom(2.6 if b["manh"] >= 1 else 1.8), sec(b["f"]), 0.62 * b["manh"])
    wet = np.zeros_like(B)                                             # phòng lớn: vài tiếng vọng thưa, trầm dần
    for ms, g in ((37, .20), (71, .16), (113, .12), (179, .09), (263, .06), (389, .04)):
        q = X.nsamp(ms / 1000)
        wet[q:] += g * B[:-q, ::-1]
    B = B + np.stack([X.lp(wet[:, c], 3800) for c in (0, 1)], 1)
    B = X.limit(B * (0.9 / max(0.35, np.percentile(np.abs(B), 99.9))), 0.74)[: X.nsamp(T)]
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(B, -1, 1) * 32767).astype("<i2").tobytes())
    print(out, round(len(B) / SR, 2), "s; đỉnh dB", round(20 * np.log10(np.abs(B).max()), 1), "RMS dB", round(20 * np.log10(np.sqrt((B ** 2).mean())), 1), len(L), "cú đóng")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))

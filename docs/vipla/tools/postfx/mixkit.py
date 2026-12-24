"""Đồ nghề dựng âm thanh: đọc, co giãn đúng nhịp, căn cú gõ, tổng hợp cú nhấn điện ảnh, vang, né nhau, chốt độ to. Mảng (2, n), 48 kHz.

Viên gạch cơ bản (lọc, nhiễu, trống) dùng lại từ claude-film-lab/tools/audio/sfx.py."""
import pathlib
import re
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly

sys.dont_write_bytecode = True
sys.path.insert(0, "D:/Projects/Danny/claude-film-lab/tools/audio")
import sfx as X  # noqa: E402

SR = 48000
X.SR == SR or sys.exit("sfx.py không chạy ở 48 kHz")
db = lambda g: 10 ** (g / 20)
st = lambda x: x if np.ndim(x) == 2 else np.stack([x, x])
tt = lambda d: np.arange(int(d * SR + 0.5)) / SR


def load(f, a=0.0, b=None):
    y, r = sf.read(f, always_2d=True, dtype="float64")
    y = y.T if y.shape[1] == 2 else np.repeat(y.T, 2, 0)
    if r != SR:
        y = resample_poly(y, 160, 147, axis=1) if r == 44100 else sys.exit(f"tần số lạ {r}")
    return y[:, int(a * SR):None if b is None else int(b * SR)]


def ff(y, af):
    """Chạy một bộ lọc ffmpeg trên mảng."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", af, "-f", "f64le", "-ar", str(SR), "-ac", "2", "-"], input=y.T.astype("<f8").tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, "<f8").reshape(-1, 2).T.copy()


def stretch(y, tempo=1.0, semis=0.0):
    """Đổi nhịp và cao độ độc lập (rubberband); tempo > 1 là nhanh hơn."""
    return ff(y, f"rubberband=tempo={tempo:.6f}:pitch={2 ** (semis / 12):.6f}:transients=crisp:pitchq=quality")


def onset(y, t, w=0.12):
    """Vị trí chính xác của cú gõ gần giây t: chỗ năng lượng 2 ms vọt mạnh nhất."""
    m, a, h = y.mean(0), max(0, int((t - w) * SR)), SR // 500
    s = m[a:a + int(2 * w * SR)]
    e = np.sqrt((s[:len(s) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-5
    i = max(range(5, len(e) - 5), key=lambda i: np.log(e[i:i + 5].mean() / e[i - 5:i].mean()) * e[i:i + 5].mean() ** 0.5)
    return a / SR + i * h / SR


class Track:
    """Rãnh trộn dài T giây; at là giây mà điểm neo (anchor, giây trong mẫu) rơi vào."""
    def __init__(s, T):
        s.y = np.zeros((2, int(T * SR)))

    def put(s, x, at=0.0, g=0.0, pan=0.0, anchor=0.0):
        x = st(np.asarray(x, float)) * db(g)
        x = x * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]])
        i = int(round((at - anchor) * SR))
        a, b = max(0, i), min(s.y.shape[1], i + x.shape[1])
        if b > a:
            s.y[:, a:b] += x[:, a - i:b - i]
        return s

    def env(s, pts, floor=-90):
        """Đường âm lượng: [(giây, dB), …]."""
        t = np.arange(s.y.shape[1]) / SR
        g = db(np.interp(t, *zip(*pts)))
        s.y *= np.where(g <= db(floor), 0, g)
        return s


def fade(y, fin=0.0, fout=0.0):
    y = st(y).copy()
    n = y.shape[1]
    if fin:
        k = min(n, int(fin * SR))
        y[:, :k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    if fout:
        k = min(n, int(fout * SR))
        y[:, -k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    return y


def verb(y, t60=2.4, mix=1.0, bright=6000, pre=0.02, seed=0, low=120):
    """Vang phòng lớn: nhiễu tắt dần hai tai độc lập, dải cao tắt nhanh hơn; trả về riêng phần ướt."""
    r, t = np.random.default_rng(seed), tt(t60 * 1.3)
    out = []
    for c in range(2):
        n = r.standard_normal(len(t))
        ir = X.lp(n, bright) * 10 ** (-3 * t / (t60 * 0.55)) * 0.6 + X.lp(n, bright / 4) * 10 ** (-3 * t / t60)
        ir = X.hp(ir, low) * np.clip(t / 0.03, 0, 1)
        ir /= np.sqrt((ir ** 2).sum())
        out.append(fftconvolve(st(y)[c], np.r_[np.zeros(int(pre * SR)), ir]))
    return np.array(out) * mix


def duck(y, key, depth=6.0, att=0.005, rel=0.18, thr=-30):
    """Né: y nhỏ đi tối đa depth dB theo độ to của key."""
    n, h = y.shape[1], SR // 1000
    k = np.abs(st(key)).max(0)[:n]
    k = np.pad(k, (0, n - len(k)))
    e = k[:n // h * h].reshape(-1, h).max(1)
    g, o, a, r = 0.0, np.empty(len(e)), 1 - np.exp(-0.001 / att), 1 - np.exp(-0.001 / rel)
    for i, v in enumerate(np.clip((20 * np.log10(e + 1e-6) - thr) / 24, 0, 1)):
        g += (v - g) * (a if v > g else r)
        o[i] = g
    return y * db(-depth * np.interp(np.arange(n) / h, np.arange(len(o)), o))


def width(y, w):
    """Độ rộng hai tai; dưới 150 Hz luôn giữ giữa."""
    m, s = (y[0] + y[1]) / 2, (y[0] - y[1]) / 2
    s = X.hp(s, 150) * w
    return np.array([m + s, m - s])


# ------------------------------------------------------------------ cú nhấn điện ảnh, tổng hợp bằng mã
def sat(x, k):
    return np.tanh(k * x) / np.tanh(k)


def sub(f=36.71, d=2.6, drop=2.2, tau=0.9):
    """Cú trầm rơi: cao độ trượt nhanh xuống f rồi ngân."""
    t = tt(d)
    p = f * t + f * drop * 0.045 * (1 - np.exp(-t / 0.045))
    return fade(sat(np.sin(2 * np.pi * p), 1.6) * np.exp(-t / tau) * np.clip(t / 0.002, 0, 1), 0, 0.2)


def taiko(f=55, d=1.6, hard=1.0, seed=0):
    """Dàn trống lớn: nhiều tay đánh lệch nhau vài mili giây, thân trầm trượt cao độ, da trống và dùi."""
    r = np.random.default_rng(seed)
    y = np.zeros((2, int((d + 0.05) * SR)))
    for i in range(7):
        t, q = tt(d), f * r.uniform(0.94, 1.09)
        ph = 2 * np.pi * (q * t + q * 0.9 * 0.03 * (1 - np.exp(-t / 0.03)))
        b = np.sin(ph) * np.exp(-t / 0.42) + 0.5 * np.sin(1.59 * ph) * np.exp(-t / 0.20) + 0.3 * np.sin(2.3 * ph + 1) * np.exp(-t / 0.11)
        s = X.bp(r.standard_normal(len(t)), 700, 4200) * np.exp(-t / 0.018) * 0.8 * hard + X.lp(r.standard_normal(len(t)), 500) * np.exp(-t / 0.07) * 1.3
        k, p = int(abs(r.normal(0, 0.007)) * SR), r.uniform(-0.7, 0.7)
        y[:, k:k + len(t)] += (b + s) * np.array([[1 - max(p, 0)], [1 + min(p, 0)]])
    return fade(sat(y / np.abs(y).max(), 1.8), 0, 0.1)


def dan_trong(f=46, nguoi=10, d=2.8, dui=420, lech=0.010, ngan=1.0, seed=0):
    """Dàn trống da lớn kiểu trống trận: nhiều người cùng đánh, dùi bọc nỉ, da chùng. Âm bồi theo mặt trống thật (1; 1,59; 2,14; 2,30…), cao độ chùng xuống sau cú đánh, không bẻ méo nên không chát."""
    r, t = np.random.default_rng(seed), tt(d)
    y = np.zeros((2, len(t) + int(0.06 * SR)))
    for i in range(nguoi):
        q = f * r.uniform(0.955, 1.05)
        ph = 2 * np.pi * (q * t + q * 0.30 * 0.030 * (1 - np.exp(-t / 0.030)))
        b = sum(a * r.uniform(0.7, 1.2) * np.sin(m * ph) * np.exp(-t / (u * ngan)) for m, a, u in ((1, 1.0, 0.62), (1.594, 0.40, 0.30), (2.136, 0.24, 0.20), (2.296, 0.18, 0.17), (2.653, 0.12, 0.12), (2.918, 0.08, 0.10)))
        n = r.standard_normal(len(t))
        b = b + X.lp(X.lp(n, dui), dui) * np.exp(-t / 0.016) * 3.2 + X.bp(n, 90, 320) * np.exp(-t / 0.07) * 0.5         # tiếng nỉ chạm da, tiếng bụng trống
        k, p = int(min(abs(r.normal(0, lech)), 0.05) * SR), r.uniform(-0.8, 0.8)
        y[:, k:k + len(t)] += b * np.clip(t / 0.0025, 0, 1) * r.uniform(0.65, 1) * np.array([[1 - max(p, 0)], [1 + min(p, 0)]])
    m, e = (y[0] + y[1]) / 2, (y[0] - y[1]) / 2
    e = X.hp(e, 90)                                                      # dưới 90 Hz luôn ở giữa cho chắc
    y = np.array([m + e, m - e])
    return fade(np.tanh(1.15 * y / np.abs(y).max()), 0, 0.25)


def braam(f=36.71, d=3.2, seed=0, bright=1.0, notes=(1, 2, 3, 4)):
    """Kèn đồng khổng lồ: răng cưa chồng lệch giọng, mở lọc nhanh rồi khép, bẻ méo."""
    r, t = np.random.default_rng(seed), tt(d)
    env = np.clip(t / 0.035, 0, 1) * np.exp(-np.clip(t - 0.35, 0, None) / (d * 0.32))
    y = []
    for c in range(2):
        x = np.zeros_like(t)
        for m in notes:
            for dt in (-9, -3, 4, 10):
                q = f * m * 2 ** ((dt + r.uniform(-2, 2)) / 1200)
                w = q * t + 0.0009 * q * np.sin(2 * np.pi * 4.6 * t + r.uniform(0, 6)) + r.uniform(0, 1)
                x += (2 * (w % 1) - 1) / m ** 0.7
        x /= np.abs(x).max()
        lo, mi, hi = X.lp(x, 260), X.lp(x, 1100), X.lp(x, 4200 * bright)
        o = np.clip(t / 0.05, 0, 1) * np.exp(-t / (d * 0.22))
        y.append(sat(lo * 0.9 + mi * (0.35 + 0.65 * o) + hi * 0.55 * o ** 2, 2.6) * env)
    return fade(np.array(y), 0, 0.3)


def riser(d, f0=73.4, octs=2.0, seed=0, curve=2.2, noise=0.8):
    """Dâng: răng cưa trượt lên, nhiễu mở lọc, rung nhanh dần, tắt phụt đúng điểm cuối."""
    r, t = np.random.default_rng(seed), tt(d)
    u = t / d
    out = []
    for c in range(2):
        x = sum(2 * ((np.cumsum(f0 * m * 2 ** (octs * u ** 1.5) * 2 ** (dt / 1200)) / SR + r.random()) % 1) - 1 for m in (1, 1.5, 2) for dt in (-8, 7))
        n = r.standard_normal(len(t))
        bands = [X.bp(n, a, b) for a, b in ((300, 900), (900, 2600), (2600, 7000), (7000, 14000))]
        z = sum(b / b.std() * np.clip(u * 4.4 - i * 0.9, 0, 1) for i, b in enumerate(bands))
        trem = 1 - 0.55 * u * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * np.cumsum(6 + 22 * u ** 2) / SR)))
        out.append((0.5 * X.lp(x / 6, 3200) + noise * 0.16 * z) * u ** curve * X.lp(trem, 90))
    return fade(X.norm(np.array(out)), 0, 0.006)


def swell(y, d):
    """Đảo ngược đuôi vang của một tiếng thành cú hút vào; hết đúng ở cuối."""
    w = verb(y, t60=d * 1.4, pre=0)[:, :int(d * SR)]
    return fade(X.norm(w[:, ::-1]), 0.1, 0.004)


def chord(notes, d, bright=2600, att=0.02, seed=0, tau=2.2):
    """Dàn dây – kèn dày: răng cưa nhiều giọng, lọc khép dần."""
    r, t = np.random.default_rng(seed), tt(d)
    y = []
    for c in range(2):
        x = np.zeros_like(t)
        for f in notes:
            for dt in (-11, -4, 3, 9):
                x += (2 * ((f * 2 ** ((dt + r.uniform(-2, 2)) / 1200) * t + r.random()) % 1) - 1) * (110 / max(f, 55)) ** 0.35
        o = np.exp(-t / (tau * 0.45))
        y.append((X.lp(x, bright) * o + X.lp(x, bright / 4) * (1 - o)) * np.clip(t / att, 0, 1) * np.exp(-t / tau))
    return fade(X.norm(np.array(y)), 0, 0.4)


def growl(f, d, bright=6.0, drive=3.0, att=0.006, rel=0.05, tau=None, seed=0, wob=0.0):
    """Bass gầm: một sin ở f làm nền, răng cưa lệch giọng qua lọc thấp ở bright × f rồi bẻ méo. Hài âm 2f–6f giúp loa nhỏ vẫn nghe ra tiếng trầm."""
    r, t = np.random.default_rng(seed), tt(d)
    env = np.clip(t / att, 0, 1) * (np.exp(-t / tau) if tau else 1) * np.clip((d - t) / rel, 0, 1)
    base = 0.55 * np.sin(2 * np.pi * f * t) + 0.55 * np.sin(4 * np.pi * f * t + 0.6)
    y = []
    for c in range(2):
        x = sum(2 * ((f * m * 2 ** (dt / 1200) * t + r.random()) % 1) - 1 for m, dt in ((1, -6), (1, 7), (2, -4), (2, 5)))
        lo = X.lp(X.lp(x / 2.2, f * bright), f * bright * 1.4)
        if wob:
            lo = lo * (0.65 + 0.35 * np.sin(2 * np.pi * wob * t - np.pi / 2))
        z = np.tanh(drive * 0.8 * (base + lo + 0.22))                    # lệch tâm để sinh cả hài chẵn, loa nhỏ nghe ra
        y.append(X.hp(z - z.mean(), 24))
    y = np.array(y)
    m, s = y.mean(0), (y[0] - y[1]) / 2
    s = X.hp(s, 180)
    y = np.array([m + s, m - s]) * env
    return y / np.abs(y).max()


def horn(f, d, att=0.05, rel=0.09, bright=9.0, seed=0, players=5):
    """Kèn trầm hợp xướng (trombone, horn): nhiều người thổi lệch giọng vài cent, tiếng mở sáng dần lúc bật rồi dịu, rung nhẹ khi ngân."""
    r, t = np.random.default_rng(seed), tt(d + rel)
    env = np.clip(t / att, 0, 1) ** 0.7 * np.clip((d + rel - t) / rel, 0, 1) * (0.82 + 0.18 * np.exp(-t / 0.25))
    vib = 1 + 0.0022 * np.sin(2 * np.pi * 5.1 * t + r.uniform(0, 6)) * np.clip((t - 0.35) / 0.4, 0, 1)
    y = np.zeros((2, len(t)))
    for i in range(players):
        dt, pan, late = r.normal(0, 5), r.uniform(-0.7, 0.7), r.uniform(0, 0.012)
        ph = np.cumsum(f * 2 ** (dt / 1200) * vib * (1 - 0.012 * np.exp(-np.clip(t - late, 0, None) / 0.03))) / SR + r.random()
        y += (2 * (ph % 1) - 1) * np.array([[1 - max(pan, 0)], [1 + min(pan, 0)]])
    y /= players * 0.6
    o = np.clip(t / (att * 1.6), 0, 1) * (0.6 + 0.4 * np.exp(-t / 0.35))
    lo, hi = np.stack([X.lp(X.lp(c, f * 2.2), f * 3) for c in y]), np.stack([X.lp(c, f * bright) for c in y])
    return np.tanh(1.7 * (0.6 * lo + 1.0 * hi * o)) * env


def warm(y, low=4.0, high=-4.0, fl=110, fh=4500, body=0.0):
    """Ngả âm sắc về phía trầm: nâng kệ dưới fl, hạ kệ trên fh; body (dB) trộn thêm hài âm sinh từ dải 30–110 Hz để loa điện thoại cũng nghe được."""
    z = ff(y, f"bass=g={low}:f={fl}:t=q:w=0.6,treble=g={high}:f={fh}:t=q:w=0.6")
    if body:
        b = np.stack([X.lp(X.hp(c, 30), 110) for c in np.repeat(y.mean(0, keepdims=True), 2, 0)])
        h = np.stack([X.lp(X.hp(np.tanh(3.5 * c / (np.abs(b).max() + 1e-9)) + 0.35 * np.abs(c) / (np.abs(b).max() + 1e-9), 90), 320) for c in b])
        z = z + h * np.abs(b).max() * db(body - 6)
    return z


# ------------------------------------------------------------------ đo và chốt
def bands(y):
    """Năng lượng từng dải so với tổng, dB: hạ trầm 20–45, trầm 45–90, thân 90–180, trung thấp 180–500, trung 500–2k, cao 2–6k, rất cao 6–16k."""
    m = y.mean(0)
    P, q = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2, np.fft.rfftfreq(len(m), 1 / SR)
    T = P[(q > 20) & (q < 16000)].sum()
    return [round(float(10 * np.log10(P[(q >= a) & (q < b)].sum() / T + 1e-9)), 1) for a, b in ((20, 45), (45, 90), (90, 180), (180, 500), (500, 2000), (2000, 6000), (6000, 16000))]


def loud(y):
    """(LUFS tích hợp, đỉnh thật dBFS) theo EBU R128."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"], input=y.T.astype("<f8").tobytes(), capture_output=True).stderr.decode("utf-8", "replace").rsplit("Summary", 1)[1]
    return float(re.search(r"I:\s+(-?[\d.]+)", p)[1]), float(re.search(r"Peak:\s+(-?[\d.]+|-inf)", p)[1])


def master(y, lufs=-14.0, peak=-1.2, glue=True):
    """Nén keo nhẹ, đưa về đúng độ to, chặn đỉnh thật ở 192 kHz."""
    y = np.stack([X.hp(c, 24) for c in y])
    if glue:
        y = ff(y / max(1, np.abs(y).max()), "acompressor=threshold=-16dB:ratio=1.8:attack=25:release=160:knee=6:makeup=1")
    g = lufs - loud(y)[0]
    for _ in range(6):
        z = ff(y, f"volume={g:.3f}dB,aresample=192000,alimiter=limit={db(peak):.5f}:attack=3:release=60:level=false:latency=1,aresample={SR}")
        e = lufs - loud(z)[0]
        if abs(e) < 0.1:
            break
        g += e * 0.9
    return z[:, :y.shape[1]]


def save(f, y, bits=24):
    pathlib.Path(f).parent.mkdir(parents=True, exist_ok=True)
    sf.write(f, y.T, SR, subtype=f"PCM_{bits}")
    return f

"""Tiếng của tập 3: nhạc chính thức, tiếng động bám từng cú khớp trong events.json, lời đọc. Mọi mốc viết theo giây kịch bản rồi qua plan.T().

    source docs/vipla/tools/postfx/env.sh; "$PFX_PY" docs/vipla/tools/body/sound.py <ra.wav>
Biến EP3_NHAC đổi tệp nhạc (mặc định: bài chính thức "Người gác thành phố" bản 4)."""
import json
import os
import pathlib
import sys

import numpy as np
from scipy.signal import butter, sosfiltfilt

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "postfx"), str(HERE)]
sys.dont_write_bytecode = True
import mixkit as K  # noqa: E402

ROOT = HERE.parents[3]
LIB, V, EP = ROOT / "docs/vipla/library", ROOT / "docs/vipla/armors/Tusker/whole-robot/video", ROOT / "env/cache/ep3"
MUSIC = os.environ.get("EP3_NHAC", str(LIB / "music/ost/vipla-ost_nguoi-gac-thanh-pho.wav"))
END = 127.0
_neo = json.loads(pathlib.Path(os.environ["EP3_MOC"]).read_text(encoding="utf-8"))["neo"] if os.environ.get("EP3_MOC") else [[0, 0], [1, 1]]
_a, _b = np.array(_neo, float).T


def T(t):
    i = min(max(np.searchsorted(_a, t, "right") - 1, 0), len(_a) - 2)
    return float(_b[i] + (t - _a[i]) * (_b[i + 1] - _b[i]) / (_a[i + 1] - _a[i]))


VO = [("E3-01", .6), ("E3-02", 7), ("E3-03", 15), ("E3-04", 19), ("E3-05", 21), ("E3-06", 24), ("E3-07", 28.8), ("E3-08", 32), ("E3-09", 33.5), ("E3-10", 35), ("E3-11", 38.8), ("E3-12", 43.2), ("E3-13", 50.5), ("E3-14", 55.8), ("E3-15", 58),
      ("E3-16", 62.6), ("E3-17", 68.6), ("E3-18", 76.8), ("E3-19", 80.8), ("E3-20", 87), ("E3-21", 93), ("E3-22", 97), ("E3-23", 108.2), ("E3-24", 113), ("E3-25", 119.2), ("E3-26", 122.8)]
CAT = {c["file"][4:-4]: c for c in json.loads((LIB / "sfx/catalog.json").read_text(encoding="utf-8"))}
_c = {}


def smp(n):
    if n not in _c:
        y = K.load(LIB / f"sfx/{n}.wav")
        _c[n] = y / max(np.abs(y).max(), 1e-6)
    return _c[n]


def main(out):
    L = T(END) + .05
    fx, vo, rng = K.Track(L), K.Track(L), np.random.default_rng(5)
    put = lambda n, t, g, pan=0.0: fx.put(smp(n), at=max(T(t), 0), g=g, pan=pan, anchor=min(CAT[n]["anchor"], T(t)))
    ev = json.loads((EP / "events.json").read_text(encoding="utf-8"))["ev"]
    for j, e in enumerate(ev):                                         # mỗi cú khớp: cỡ mảnh quyết định tiếng
        t, c, pan = e["kich_ban"], e["co"], float(np.clip(e["p"][0] / -260, -.45, .45))
        k = -5 if e["ch"] == "arm2" else 0
        pick = lambda *q: q[(j + int(rng.integers(0, 2))) % len(q)]
        if e["ten"] == "h_jaw_cap_r":
            continue
        if c < 16:
            put(pick("mech/snap-click_01", "mech/snap-click_02", "mech/snap-click_03"), t, -15 + k, pan)
        elif c < 40:
            put(pick("mech/clank_02", "mech/clank_03", "mech/metal-lock_01"), t, -19 + k, pan)
            put(pick("mech/snap-click_01", "mech/snap-click_03"), t, -17 + k, pan)
        else:
            put(pick("mech/plate-slam_01", "mech/plate-slam_02", "mech/plate-slam_03"), t, -13 + k, pan)
            put(pick("mech/clank_01", "mech/clank_03"), t, -20 + k, pan)
            put(pick("whoosh/fast_01", "whoosh/fast_02", "whoosh/fast_03"), t - .32, -22 + k, -pan)

    def tach(t, g=0):                                                  # tiếng "tách" chủ đề: giây 27, 90 và 118
        put("mech/snap-click_02", t, -4 + g)
        put("mech/metal-lock_01", t, -11 + g)
        put("mech/snap-click_01", t + .045, -10 + g)
    for t, q in {1.1: [("ui/scan_01", -22)], 6.1: [("ui/blueprint-ticks_01", -17), ("ui/hologram-on_01", -19)], 7.6: [("ui/blueprint-ticks_01", -20)], 9.1: [("ui/blueprint-ticks_01", -20)], 12.0: [("energy/burst_01", -12), ("riser/reverse-ai_01", -15)],
                 14.0: [("riser/suck-in_02", -10), ("energy/burst_02", -9), ("impact/sub-boom_01", -8), ("tail/debris_01", -14), ("whoosh/heavy_01", -12)], 16.0: [("shine/glint_re_01", -20)], 18.0: [("shine/glint_re_01", -20)], 20.0: [("shine/glint_re_01", -20)], 22.0: [("shine/glint_re_01", -20)],
                 24.0: [("shine/glint_re_01", -18)], 26.8: [("whoosh/heavy_02", -13)], 32.5: [("mech/clank_04", -9), ("impact/sub-drop_re_02", -11)], 34.15: [("mech/servo_02", -20)], 36.5: [("mech/clank_04", -13)], 37.15: [("mech/servo_03", -22)],
                 45.5: [("shine/glint_re_01", -18)], 50.0: [("whoosh/heavy_03", -13), ("mech/clank_04", -6), ("impact/sub-drop_re_01", -8), ("tail/debris_02", -18)], 50.9: [("ui/scan_02", -22)], 57.95: [("mech/servo_01", -15)], 60.4: [("mech/servo_03", -17)],
                 64.0: [("mech/metal-lock_01", -7), ("shine/sweep-up_re_01", -17), ("impact/sub-drop_re_02", -10)], 72.0: [("mech/metal-lock_01", -9), ("shine/glint_re_01", -18)], 74.0: [("whoosh/heavy_01", -14), ("mech/clank_04", -6), ("impact/sub-drop_re_01", -8)],
                 80.75: [("shine/glint_re_01", -19)], 85.0: [("mech/clank_01", -8), ("impact/sub-drop_re_02", -10)], 92.0: [("whoosh/heavy_02", -16)], 99.1: [("mech/servo_01", -12)], 100.0: [("impact/sub-boom_02", -9), ("energy/burst_03", -16)], 100.5: [("mech/servo_02", -17), ("whoosh/heavy_01", -20)],
                 102.1: [("mech/servo_01", -17), ("whoosh/heavy_03", -19)], 104.0: [("mech/servo_03", -16)], 106.5: [("mech/servo_02", -18)], 107.5: [("mech/servo_01", -18), ("whoosh/heavy_02", -20)], 110.1: [("mech/servo_03", -17)], 112.0: [("impact/sub-drop_re_01", -11), ("shine/glint_re_01", -17)],
                 116.9: [("whoosh/heavy_01", -18)], 118.0: [("impact/sub-drop_re_01", -9), ("shine/sweep-up_re_01", -20)]}.items():
        for n, g in q:
            put(n, t, g)
    tach(27.0, 3)
    tach(90.0, 3)
    tach(118.0, 3)
    log = []
    for i, (k, t) in enumerate(VO):
        y = K.load(V / f"vo/{k}.wav")
        a = np.flatnonzero(np.abs(y).max(0) > .012)
        y = y[:, max(0, a[0] - 480):a[-1] + 4800]
        y = K.fade(y, .004, .05)
        rms = np.sqrt((y ** 2).mean())
        y = y * (10 ** (-19.5 / 20) / rms)                             # mọi câu to đều nhau
        s = T(t)
        log.append((k, s, y.shape[1] / K.SR))
        vo.put(y, at=s)
    for (k, s, d), (k2, s2, _) in zip(log, log[1:]):
        if s + d > s2 - .1:
            sys.exit(f"lời {k} đè lên {k2}")
    v = K.ff(vo.y, "highpass=f=75,equalizer=f=230:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,acompressor=threshold=-20dB:ratio=3:attack=6:release=120:makeup=2.2,alimiter=limit=0.8:level=0")
    v = v[:, : vo.y.shape[1]]
    v = np.pad(v, ((0, 0), (0, vo.y.shape[1] - v.shape[1])))
    m = K.load(MUSIC)[:, : vo.y.shape[1]]
    m = np.pad(m, ((0, 0), (0, vo.y.shape[1] - m.shape[1]))) * K.db(-1.0)
    low = lambda x: sosfiltfilt(butter(4, 170, fs=K.SR, output="sos"), x, axis=1)
    split = lambda x, a, b, rel: (lambda l: K.duck(l, v, depth=a, att=.06, rel=rel, thr=-34) + K.duck(x - l, v, depth=b, att=.05, rel=rel, thr=-34))(low(x))
    m = split(m, 5.0, 12.0, .45)                                       # dải trầm né ít để trống vẫn chắc, dải giữa né sâu để nghe rõ lời
    f = split(fx.y, 3.0, 11.0, .25)
    f = f + K.verb(f, t60=1.3, mix=.10)[:, : f.shape[1]]
    bp = lambda x: sosfiltfilt(butter(3, (300, 4000), "band", fs=K.SR, output="sos"), x, axis=1)
    hon = lambda a, b: 10 * np.log10((bp(v[:, a:b]) ** 2).mean() / (bp((m + f)[:, a:b]) ** 2).mean())
    for k, s, d in log:                                                # câu nào nền còn lấn thì hạ riêng dải giữa của nền dưới câu đó, tối đa 5 dB
        a, b = int(s * K.SR), int((s + d) * K.SR)
        g = min(5.0, 9.5 - hon(a, b))
        if g > 0:
            r = int(.12 * K.SR)
            w = np.interp(np.arange(m.shape[1]), [a - r, a, b, b + 2 * r], [0, 1, 1, 0])
            e = (10 ** (-g / 20) - 1) * w
            m, f = m + (m - low(m)) * e, f + (f - low(f)) * e
    y = K.master(m + f + v, lufs=-14.0, peak=-1.4)
    K.save(out, y)
    seg = lambda x, a, b: 10 * np.log10((x[:, int(T(a) * K.SR):int(T(b) * K.SR)] ** 2).mean() + 1e-12)
    print("LUFS, đỉnh thật:", K.loud(y))
    near = []
    for k, s, d in log:
        a, b = int(s * K.SR), int((s + d) * K.SR)
        r = hon(a, b)
        near.append(r)
        if r < 9:
            print(f"  {k}: lời chỉ hơn nền {r:.1f} dB trong dải 300-4000 Hz")
    print("lời hơn nền trong dải tiếng nói, thấp nhất và trung vị:", round(min(near), 1), round(float(np.median(near)), 1))
    print("tiếng động so với nhạc (dB) ở 28–38, 52–64, 100–108:", [round(seg(f, a, b) - seg(m, a, b), 1) for a, b in ((28, 38), (52, 64), (100, 108))])
    (EP / "vo-time.json").write_text(json.dumps([dict(id=k, start=round(s, 3), dur=round(d, 3)) for k, s, d in log]), encoding="utf-8")


main(sys.argv[1])

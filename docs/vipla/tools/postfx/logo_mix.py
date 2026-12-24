"""Hoà âm cho bản demo hậu kỳ logo: tiếng động lấy từ thư viện, đặt đúng khung, nhạc né tiếng, chốt −14 LUFS.

    "$PFX_PY" docs/vipla/tools/postfx/logo_mix.py <thư mục nhạc> <thư mục ra> [tên bản nhạc …]

Từ 24/12 Danny muốn ấm và trầm hơn: bớt các tiếng chói (nhiễu hình, tia lửa, tia điện, lấp lánh), hạ giọng tiếng kim loại, đệm trống trầm dưới mỗi cú ráp."""
import json
import pathlib
import sys

import numpy as np

import mixkit as K

M, O = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
LIB = pathlib.Path(__file__).resolve().parents[2] / "library"
CAT = {c["file"][4:-4]: c for c in json.loads((LIB / "sfx/catalog.json").read_text(encoding="utf-8"))}
NAMES = sys.argv[3:] or ["b2-tram"]
HA = {"ui/glitch": -7, "energy/sparks": -6, "energy/arc": -5, "ui/": -3, "shine/": -4, "mech/metal-lock": -4}      # dB bớt theo nhóm tiếng chói
T, sec = 11.0, lambda f: (f - 1) / 30
CLICK, SWEEP = 164, 226
D, S = K.Track(T), K.Track(T)                                            # khô, gửi vang


def fx(n, f, g, pan=0.0, wet=-14, semis=0.0, cut=None):
    """Đặt tiếng n sao cho điểm neo rơi đúng khung f."""
    y = K.load(LIB / "sfx" / f"{n}.wav")
    a = CAT[n]["anchor"]
    g += next((v for k, v in HA.items() if n.startswith(k)), 0)
    if n.startswith("mech/"):
        semis -= 4                                                       # kim loại nặng hơn
    if semis:
        y = K.stretch(y, 1.0, semis)
    if cut:
        y = K.fade(y[:, :int(cut * K.SR)], 0, 0.08)
    D.put(y, sec(f), g, pan, a)
    S.put(y, sec(f), g + wet, -pan * 0.5, a)


# bản vẽ
fx("ambience/hangar_01", 1, -8, wet=-40)
fx("ui/hologram-on_01", 2, -15)
fx("ui/blueprint-ticks_01", 9, -22, -0.2)
fx("ui/scan_01", 9, -22, 0.2)
# ráp lớp: gió tới, đập đúng khung, nhiễu hình
for i, (side, f, lay) in enumerate((("L", 52, "core"), ("R", 60, "core"), ("L", 71, "gold"), ("R", 79, "gold"), ("L", 91, "plate"), ("R", 100, "plate"))):
    p = -0.5 if side == "L" else 0.5
    fx(f"whoosh/fast_{i % 3 + 1:02d}", f - 4, -17, p)
    a, b = {"core": ("mech/clank_03", "mech/metal-lock_01"), "gold": ("mech/clank_02", "mech/metal-lock_02"), "plate": ("mech/plate-slam_01", "mech/clank_01")}[lay]
    fx(a, f, -9 if lay != "plate" else -6, p * 0.7)
    fx(b, f, -13, p * 0.5, semis=0.7 * (side == "R"))
    fx("impact/sub-drop_re_02", f, -13 if lay != "plate" else -9, 0, -30)
    D.put(K.taiko(64 - 3 * i, 0.7, 0.35, seed=200 + i), sec(f), -11 + 0.8 * i, p * 0.2)
    fx(f"ui/glitch_{i % 4 + 1:02d}", f, -23, -p * 0.6)
# hai mảnh lại gần: động cơ, nạp, tia điện dày dần
fx("mech/servo_01", 110, -19, -0.3)
fx("mech/servo_02", 128, -20, 0.3)
fx("energy/charge_01", CLICK - 6, -12)
for k, f in enumerate((124, 134, 142, 149, 154)):
    fx(f"energy/arc_{k % 4 + 1:02d}", f, -22 + k * 1.8, (-1) ** k * 0.5, cut=min(1.0, (CLICK - 7 - f) / 30))
fx("riser/suck-in_02", CLICK - 6, -15)
# cú khớp
fx("impact/logo-lock_01", CLICK, -2.5)
fx("mech/plate-slam_02", CLICK, -6)
fx("mech/metal-lock_03", CLICK, -8, 0.1)
fx("energy/burst_01", CLICK, -7)
fx("impact/sub-boom_01", CLICK, -7, 0, -40)
fx("energy/sparks_01", CLICK + 3, -13, 0.35)
fx("energy/sparks_02", CLICK + 8, -17, -0.35)
fx("tail/debris_01", CLICK + 18, -20)
fx("whoosh/heavy_01", 175, -9)
# chữ
for i, f in enumerate((196, 201, 206, 211, 216)):
    p = -0.4 + 0.2 * i
    fx("mech/clank_01", f, -13 + i * 0.6, p, semis=i * 1.0 - 2)
    fx("impact/taiko_03", f, -13 + i * 0.8, p * 0.4)
    D.put(K.taiko(60, 0.6, 0.35, seed=220 + i), sec(f), -12 + 0.6 * i, p * 0.2)
    fx(f"energy/sparks_{i % 3 + 1:02d}", f, -25, p)
fx("impact/logo-lock_01", 216, -10)
# vệt sáng
fx("shine/sweep-up_re_01", SWEEP, -18)
fx("shine/glint_re_01", SWEEP + 34, -18, 0.15)

D.put(K.verb(S.y, 2.6, 1.0, 4500, seed=11))
sfx = K.warm(K.fade(D.y, 0.02, 0.7), 2.0, -3.0, fh=4200)
hush = K.Track(T)                                                       # lặng trước cú khớp: cả tiếng lẫn nhạc
hush.y[:] = sfx
hush.env([(0, 0), (sec(CLICK) - 0.215, 0), (sec(CLICK) - 0.19, -26), (sec(CLICK) - 0.012, -26), (sec(CLICK) - 0.004, 0), (T, 0)])
sfx = hush.y
O.mkdir(parents=True, exist_ok=True)
K.save(O / "logo_sfx.wav", K.master(sfx, -17, -1.2, False))
g = -17 - K.loud(sfx)[0]
for n in NAMES:
    mu = K.load(M / f"logo-music_{n}.wav")
    mix = K.duck(mu, sfx * K.db(g), 5.0, thr=-24) * K.db(-1.0) + sfx * K.db(g)
    y = K.master(mix, -14, -1.2)
    K.save(O / f"logo_full_{n}.wav", y)
    print(n, "LUFS, đỉnh", K.loud(y), "nhạc", round(K.loud(mu)[0], 1), "tiếng", round(K.loud(sfx * K.db(g))[0], 1), "dải tần", K.bands(y))

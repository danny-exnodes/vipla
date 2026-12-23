"""Chân trái VPII đời 3: khung gối HAI TRỤC + giáp mô-đun, vẽ cùng một chỗ bằng trường khoảng cách (geo.py, lõi Rust).

    "$VIPLA_PY" docs/vipla/tools/armor-modules/leg2.py [--pitch 0.4 nháp | 0.28 bản gửi] [--no-export]

Nguồn kích thước: docs/R&D/06 §4, 07 §4 và kit của Danny. Khối gối DÀI: hai trục cách 26 mm, lùi sau 8 mm; đầu trên nằm
trong đùi, đầu dưới nằm trong vòm ống chân, hai vỏ phủ lên một phần khối. Cung răng mô đun 1, r = 13, chia đôi góc. Servo gối
nằm ngang trong đùi; hai servo cổ chân trong ống chân, mỗi servo một thanh đẩy. Mảnh đùi trước do khối gối kéo xuống 9,8 mm.
Bảng THIGH, SHIN giữ dáng ngoài; shin_d() cho biết khoảng hở từ một điểm của khung tới mặt ngoài ống chân.
Hệ chân: w dọc trục gối (+ = phía ngoài), y trước, z lên, gốc ở tâm gối cũ. Ống chân, khối gối, càng đùi đối xứng qua w = 0.
Giữ nguyên khớp hông hiện có (giá hông VPII)."""
import argparse
import json
import math
import pathlib
import shutil
import sys
import time

import numpy as np
import scipy.ndimage as nd
import trimesh

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(HERE.parent / "frame")]
from geo import *  # noqa: E402,F403
import leg_modules as L1  # noqa: E402
from kin_common import rmat  # noqa: E402

VP = ROOT / "docs/vipla/frames/VPII"
OUT = ROOT / "docs/vipla/armors/Tusker/vpii-modular/leg2_L"
LINER, SKIN, REC, CLR, GAP = 1.3, 1.5, 1.6, 0.35, 0.45
JJ = {j["name"]: L1.Joint(j) for j in json.loads((VP / "joints.json").read_text(encoding="utf-8"))["joints"]}
K, HP, AK = JJ["knee_L"], JJ["hip_pitch_L"], JJ["ankle_pitch_L"]
R3 = np.stack([K.a, K.f, K.u])
leg = lambda p: R3 @ (np.asarray(p, float) - K.c)
wld = lambda q: K.c + R3.T @ np.asarray(q, float)
PU, PL = np.array([-8.0, 13.0]), np.array([-8.0, -13.0])          # trục trên, trục dưới (y, z)
S0 = PU + [0, 32.0]                                              # trục servo gối
A0 = leg(AK.c)
AN = np.array([A0[1], A0[2]])                                    # tâm cổ chân (y, z); w ≈ 0
SA = [np.array([-17.6, -32.5]), np.array([-18.2, -48.1])]        # trục hai servo cổ chân
RAD = math.pi / 180
W, Yl, Zl = (sum(E_ * float(R3[i, k]) for k, E_ in enumerate((X, Y, Z))) - float(R3[i] @ K.c) for i in range(3))
WYZ = (W, Yl, Zl)


# ------------------------------------------------------------------ hình cơ bản
def loop_dist(loops, g, rough, inside, band=4.0):
    """Khoảng cách có dấu tới các đường gấp khúc kín; đúng tới dưới ô lưới trong dải ±band, ngoài dải lấy giá trị thô."""
    from scipy.spatial import cKDTree
    V, N = np.concatenate(loops), np.concatenate([np.roll(q, -1, 0) for q in loops])
    B = np.concatenate([np.roll(q, 1, 0) for q in loops])
    d = np.abs(rough).ravel()
    m = d < band
    q = g[m]
    i = cKDTree(V).query(q)[1]
    e = np.full(len(q), 1e9)
    for a, b in ((V[i], N[i]), (B[i], V[i])):
        u = b - a
        t = np.clip(((q - a) * u).sum(1) / np.maximum((u * u).sum(1), 1e-12), 0, 1)
        e = np.minimum(e, np.hypot(*(q - a - t[:, None] * u).T))
    d[m] = e
    return np.where(inside.ravel(), -d, d).reshape(rough.shape)


def poly(pts, r=1.0, H=0.2, deg=1.0):
    """Hàm (a, b) → khoảng cách tới đường cong kín, bo góc r. Đỉnh ghi (a, b, 1) là góc, (a, b) là điểm lượn."""
    from contourpy import contour_generator
    from matplotlib.path import Path
    Q = L1.spline([(p[0] * deg, *p[1:]) for p in pts])
    Q = Q[np.r_[True, np.hypot(*np.diff(Q, axis=0).T) > 1e-6]]
    lo = Q.min(0) - 10
    n = np.ceil((Q.max(0) + 10 - lo) / H).astype(int)
    g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 2) * H + lo
    edt = lambda m: (nd.distance_transform_edt(~m) - nd.distance_transform_edt(m)) * H
    m = Path(Q).contains_points(g).reshape(n)
    D = loop_dist([Q], g, edt(m), m)
    for c in ((-r, r) if r else ()):                              # co vào rồi nở ra: bo mọi góc bán kính r
        m = D < c
        loops = [q[:-1] * H + lo for q in contour_generator(z=D.T).lines(c) if len(q) > 3]
        D = loop_dist(loops, g, edt(m), m) + c
    t = Tab(lo, (H, H), nd.gaussian_filter(D, 0.6))
    return lambda a, b: lookup2(a * deg if deg != 1 else a, b, t)


def seg2(a, b, p, q):
    """Khoảng cách tới đoạn thẳng p–q trong mặt phẳng (a, b)."""
    d = np.subtract(q, p).astype(float)
    t = clip(((a - float(p[0])) * d[0] + (b - float(p[1])) * d[1]) / float(d @ d), 0, 1)
    return hypot(a - float(p[0]) - t * d[0], b - float(p[1]) - t * d[1])


def rod(P, Q, r, x=WYZ):
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    d = Q - P
    t = clip(sum((x[i] - P[i]) * d[i] for i in range(3)) / float(d @ d), 0, 1)
    return sqrt(sum((x[i] - P[i] - t * d[i]) ** 2 for i in range(3))) - r


def ballat(P, r, x=WYZ):
    return sqrt(sum((x[i] - float(P[i])) ** 2 for i in range(3))) - r


def bx(c, h, r=0.6, x=WYZ):
    q = [abs(x[i] - float(c[i])) - (h[i] - r) for i in range(3)]
    return sqrt(sum(vmax(v, 0) ** 2 for v in q)) + vmin(vmax(*q), 0) - r


def ngon(y, z, R, n, off=0.0):
    a = (atan2d(z, y) - off) % (360 / n) - 180 / n
    return hypot(y, z) * cos(a * RAD) - R * math.cos(math.pi / n)


def sec(y, z, lo, hi):
    if hi - lo > 180:
        return -sec(y, z, hi, lo + 360)
    a, b = math.radians(lo), math.radians(hi)
    return smax(y * math.sin(a) - z * math.cos(a), z * math.cos(b) - y * math.sin(b))


NT = 26


def gear(y, z, ph=0.0, r=13.0, n=NT):
    """Cung răng mô đun 1 (26 răng, bán kính chia 13), sườn răng khoảng 21°, cao 1,7 mm, ăn khớp 1,4 mm."""
    return hypot(y, z) - r + 0.15 - 0.85 * clip(1.6 * cos((atan2d(z, y) - ph) * (RAD * n)) - 0.12, -1, 1)


# ------------------------------------------------------------------ động học
def rot(P, deg):
    """Quay quanh trục w đi qua P (y, z), hệ chân."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    M = np.eye(4)
    M[1:3, 1:3] = [[c, -s], [s, c]]
    P = np.asarray(P, float)
    M[1:3, 3] = P - M[1:3, 1:3] @ P
    return M


def tr(y, z):
    M = np.eye(4)
    M[1, 3], M[2, 3] = y, z
    return M


ap = lambda M, p: (M @ np.r_[p, 1.0])[:3]
B4 = np.eye(4)
B4[:3, :3] = R3
B4[:3, 3] = -R3 @ K.c
B4i = np.linalg.inv(B4)
pt = lambda P, r, a: np.asarray(P, float) + r * np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
E12, L21, D15 = 12.0, 21.0, 15.6                                 # con trượt: chốt P2 trên khối, thanh nối, độ lệch đường trượt
YS = PU[0] + D15                                                 # y của đường trượt
P2 = lambda f: pt(PU, E12, -9.6 - f)
CR, LV, CA0, LA0 = 6.0, 9.0, 215.0, 191.0                        # tay servo gối, tay đòn trên khối, góc của chúng lúc duỗi
KROD = float(np.linalg.norm(pt(S0, CR, CA0) - pt(PU, LV, LA0)))
AL = [np.array([s * 8.6, AN[0] - 11.8, AN[1] - 3.0]) for s in (1, -1)]      # đầu dưới hai thanh đẩy (trên bàn chân)
AH, AW, AR = 10.4, 13.0, 170.0                                               # tay servo cổ chân, vị trí w của thanh
AH0 = [np.r_[s * AW, pt(SA[i], AH, AR)] for i, s in enumerate((1, -1))]
AROD = [float(np.linalg.norm(AH0[i] - AL[i])) for i in range(2)]


# hình ngoài ống chân theo z: mép trước, mép sau, nửa bề ngang, số mũ siêu elip
SHIN = [[-112, -104, -96, -90, -84, -74, -62, -50, -38, -27, -16, -4, 8],
        [3.4, 3.0, 1.6, -1.4, -4.0, -3.4, 3.2, 7.2, 9.8, 13.0, 17.2, 20.4, 22],
        [-38.4, -38.2, -37.6, -36.6, -36.2, -36.6, -37.5, -38.6, -39.4, -39.0, -36.5, -32.5, -28],
        [16.9, 16.8, 16.4, 15.4, 14.8, 15.6, 17.6, 18.9, 19.2, 18.8, 18.2, 18.0, 18.0],
        [2.5, 2.5, 2.5, 2.5, 2.5, 2.6, 3.0, 3.2, 3.2, 3.0, 3.1, 3.2, 3.2]]


# giới hạn đùi theo z: mép trước, mép sau, mép ngoài, mép trong (chỉ thu vào, khung vẫn được chừa đủ chỗ)
THIGH = [[12, 26, 38, 50, 62, 74, 86, 94],
         [28, 28, 28, 28, 28, 27.5, 26, 25],
         [-34, -30.5, -31, -32.3, -34, -36, -37.5, -37.5],
         [19.4, 22.5, 23.5, 24, 24.3, 24.5, 25, 23],
         [-18.4, -23.5, -26, -26.5, -25.5, -25.5, -25, -18]]


def squeeze(v, o, hi, lo):
    """Co hai phía của v quanh o để max ≤ hi, min ≥ lo."""
    return o + np.where(v > o, (v - o) * min(1, (hi - o) / (v.max() - o)), (v - o) * min(1, (lo - o) / (v.min() - o)))


def shin_d(q):
    """Khoảng cách gần đúng tới mặt ngoài ống chân tại các điểm (w, y, z) hệ chân, âm = bên trong."""
    q = np.atleast_2d(q)
    g = np.linspace(-130, 20, 1501)
    fy, by, hw, n = (np.interp(q[:, 2], g, nd.gaussian_filter1d(np.interp(g, SHIN[0], v), 35, mode="nearest")) for v in SHIN[1:])
    c0, hd = (fy + by) / 2, (fy - by) / 2
    F = lambda w, y: (np.maximum(abs(w) / hw, 1e-3) ** n + np.maximum(abs(y - c0) / hd, 1e-3) ** n) ** (1 / n) - 1
    e, f = 1e-3, F(q[:, 0], q[:, 1])
    return f / np.hypot((F(q[:, 0] + e, q[:, 1]) - f) / e, (F(q[:, 0], q[:, 1] + e) - f) / e)


SFR = np.array([3.7, 6.8])                                        # mảnh trượt trước cổ chân đi (y, z) khi mũi chân lên hết


def slide(f):
    """Vị trí z của chốt con trượt khi khối gối quay f độ so với đùi."""
    p = P2(f)
    return p[1] + math.sqrt(L21 ** 2 - (YS - p[0]) ** 2)


def solve(fn, a0, lo, hi):
    a = np.linspace(a0 + lo, a0 + hi, 721)
    v = np.array([fn(t) for t in a])
    i = np.where(np.sign(v[:-1]) != np.sign(v[1:]))[0]
    if not len(i):
        return None
    i = i[np.argmin(abs(a[i] - a0))]
    return a[i] - v[i] * (a[i + 1] - a[i]) / (v[i + 1] - v[i])


def align(P, Q, p, q):
    """Đưa thanh dựng sẵn từ p → q (lúc nghỉ) tới P → Q."""
    d0, d1 = np.subtract(q, p), np.subtract(Q, P)
    d0, d1 = d0 / np.linalg.norm(d0), d1 / np.linalg.norm(d1)
    v, c = np.cross(d0, d1), d0 @ d1
    S = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    M = np.eye(4)
    M[:3, :3] = np.eye(3) + S + S @ S / (1 + c)
    M[:3, 3] = np.asarray(P) - M[:3, :3] @ np.asarray(p)
    return M


def about(c, axis, deg):
    M = np.eye(4)
    M[:3, :3] = rmat(axis, deg)
    M[:3, 3] = c - M[:3, :3] @ c
    return M


HIPSGN = 1.0 if rmat(HP.a, 1.0)[2, 1] > 0 else -1.0


def pose(hip=0.0, knee=0.0, ank=0.0, roll=0.0, hroll=0.0):
    """Góc (độ, dương = gập): hip nâng đùi, knee gập gối, ank mũi chân lên, roll nghiêng bàn chân, hroll dạng chân.
    Trả về (khâu → ma trận thế giới, góc servo)."""
    f, T = knee / 2, {}
    HR = about(JJ["hip_roll_L"].c, [0, 1, 0], hroll)             # dạng chân trái: bàn chân đi ra −x
    T["hipyoke"] = HR
    TH = HR @ about(HP.c, HP.a, HIPSGN * hip)
    put = lambda n, M: T.__setitem__(n, TH @ B4i @ M @ B4)
    T["thigh"] = TH
    z = lambda p, w=0.0: np.r_[w, p]
    put("slider", tr(0, slide(f) - slide(0)))
    kb = rot(PU, -f)
    put("block", kb)
    sh = kb @ rot(PL, -f)
    put("shin", sh)
    c = solve(lambda a: np.linalg.norm(pt(S0, CR, a) - pt(PU, LV, LA0 - f)) - KROD, CA0, -100, 100)
    assert c is not None, "thanh đẩy gối không với tới"
    put("khorn", rot(S0, c - CA0))
    put("krod", align(z(pt(S0, CR, c)), z(pt(PU, LV, LA0 - f)), z(pt(S0, CR, CA0)), z(pt(PU, LV, LA0))))
    put("klink", align(z(P2(f)), z([YS, slide(f)]), z(P2(0)), z([YS, slide(0)])))
    an = rot(AN, ank)
    put("ankle", sh @ an)
    ft = an @ about(np.array([0, *AN]), [0, 1, 0], roll)
    put("foot", sh @ ft)
    put("sfront", sh @ tr(*(SFR / math.sin(math.pi / 4) * math.sin(math.radians(max(ank, 0))))))
    info = dict(servo_knee=c - CA0)
    for i, s in enumerate((1, -1)):
        b = ap(ft, AL[i])
        hp = lambda a: np.r_[s * AW, pt(SA[i], AH, a)]
        c = solve(lambda a: np.linalg.norm(hp(a) - b) - AROD[i], AR, -85, 85)
        info[f"servo_ankle{i}"] = None if c is None else c - AR
        c = AR if c is None else c
        put(f"ahorn{i}", sh @ rot(SA[i], c - AR))
        put(f"arod{i}", sh @ align(hp(c), b, AH0[i], AL[i]))
    return T, info


# ------------------------------------------------------------------ hình
def build(p=0.35):
    P = {}

    def out(n, link, col, e, lo, hi, mn=20.0, world=False, fine=1.0):
        """Hộp lo–hi trong hệ chân (hoặc thế giới); lưới luôn theo trục thế giới."""
        if not world:
            c = np.array([wld([a, b, d]) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for d in (lo[2], hi[2])])
            lo, hi = c.min(0), c.max(0)
        p_ = p * fine
        s_ = Solid(e, lo, hi, p_, min_mm3=mn)
        P[n] = (link, col, s_)
        if len(s_.v) and ((s_.v.min(0) < np.asarray(lo) + p_).any() or (s_.v.max(0) > np.asarray(hi) - p_).any()):
            print("  CẢNH BÁO", n, "chạm hộp dựng: hình bị cắt", (s_.v.min(0) - lo).round(1), (hi - s_.v.max(0)).round(1))

    aw = abs(W)
    yu, zu, yl, zl = Yl - PU[0], Zl - PU[1], Yl - PL[0], Zl - PL[1]
    ru, rl = hypot(yu, zu), hypot(yl, zl)
    ya, za = Yl - AN[0], Zl - AN[1]
    ra = hypot(ya, za)
    cap = seg2(Yl, Zl, PU, PL) - 12.0                             # vùng dài quanh hai trục gối

    # ======================== KHUNG
    L0, C0 = pt(PU, LV, LA0), pt(S0, CR, CA0)
    # --- đùi: hai tấm bên thon, đầu dưới là cung răng, đầu trên ôm trục hông
    t = clip((Z - 188) / 14, 0, 1)
    t = t * t * (3 - 2 * t)
    wp = interp(Zl, [-20, 23, 36, 60, 90], [13.0, 13.0, 18.6, 18.6, 18.6], 2.5)
    lat = (1 - t) * (W - wp) + t * (-(X + 58.4))
    med = (1 - t) * (-W - wp) + t * (X + 18.7)
    hy, hz = Y - HP.c[1], Z - HP.c[2]
    rh = hypot(hy, hz)
    h0 = leg([-40, HP.c[1], HP.c[2]])[1:]
    side = poly([(PU[0] - 8, PU[1]), (PU[0] - 8, PU[1] + 8), (-22, 33, 1), (-24, 39, 1), (-24, 51, 1), (h0[0] - 10.5, 64), (h0[0] - 11, h0[1]), (h0[0] - 7, h0[1] + 8.6),
                 (h0[0], h0[1] + 11), (h0[0] + 7, h0[1] + 8.6), (h0[0] + 11, h0[1]), (h0[0] + 12, 63), (13, 52, 1), (8.5, 34, 1), (1, 23), (PU[0] + 8, PU[1]), (PU[0], PU[1] - 8)])
    win = poly([(-6, 54.5, 1), (6, 54.5, 1), (h0[0] + 4.5, 61, 1), (h0[0] - 4.5, 61, 1)], 1.2)
    win2 = poly([(-9, 25, 1), (-3, 26.5, 1), (5, 35.5, 1), (-6, 35.5, 1)], 1.2)
    S, Q = side(Yl, Zl), vmin(win(Yl, Zl), win2(Yl, Zl))

    def plate(s, outline, holes, gr, flat=0.0):
        """Tấm bên dày 2,2: viền nổi 0,55 quanh mép và quanh cửa sổ (s: khoảng cách tới giữa tấm, + = phía ngoài)."""
        body = smax(vmax(vmin(gr, outline), -holes), abs(s) - 1.1, 0.4)
        return smax(body, -allof(outline + 2.4, 2.2 - holes, 0.55 + flat - s, k=0.3), 0.3)

    gu = vmax(gear(yu, zu), sec(yu, zu, -142, -78))              # cung răng: chỉ phần ăn khớp khi gập
    boss = lambda s: allof(rh - 6.2, abs(s - 0.9) - 1.0, k=0.4)
    cage = bx([-3.0, S0[0] - 5.8, S0[1]], [15.8, 13.2, 7.7])
    inn = bx([-3.0, S0[0] - 5.8, S0[1]], [14.4, 11.75, 6.2], 0.2)
    tie = anyof(rod([-19, S0[0] - 14, S0[1] + 11.5], [19, S0[0] - 14, S0[1] + 11.5], 2.2), rod([-19, 7, 56], [19, 7, 56], 2.2),
                bx([0, S0[0] - 5.8, S0[1] + 8.4], [18.8, 11, 1.2]), *[bx([q_ * 11, 3.4, 23.9], [5.0, 6.8, 1.4]) for q_ in (1, -1)])
    hipvol = allof(rh - 21.4, X + 22.0, -55.8 - X)                # khoảng giá hông quét
    bridge = allof(anyof(cage, tie, k=1.2), -inn, -rod([5, *S0], [30, *S0], 9.6), -hipvol, k=0.3)
    fr_th = anyof(smax(plate(lat, S, Q, gu), 1.6 - ru), smax(plate(med, S, Q, gu), 1.6 - ru), boss(lat), boss(med), bridge, k=0.8)
    krun = allof(seg2(Yl, Zl, C0 + [0, 6], L0 + [-0.5, 5]) - 5.0, abs(W - 15.6) - 2.1, k=0.3)      # thanh đẩy gối quét qua
    fr_th = allof(fr_th, 1.6 - rh, 1.7 - ru, -krun, -allof(abs(ru - 9) - 2.0, sec(yu, zu, 135, 202), 11.2 - W, k=0.3), k=0.25)      # + đường đi của chốt tay đòn
    lo, hi = [-27, -30, -6], [27, 22, 92]
    out("f_thigh", "thigh", "K", fr_th, lo, hi, 60)
    out("f_rails", "thigh", "M", vmin(*[rod([s * 8, YS, 24], [s * 8, YS, 57], 1.0) for s in (1, -1)]), [-10, 5, 21], [10, 10, 60], 5)
    out("f_kservo", "thigh", "S", anyof(bx([-3.0, S0[0] - 5.8, S0[1]], [14.25, 11.6, 6.05], 0.8), rod([8, *S0], [10, *S0], 3), k=0.2), lo, hi)

    z0 = slide(0)
    # --- khối gối: hai má trong, ống giữa, tay đòn cho thanh đẩy, tai kéo con trượt
    cheek = poly([(-17.3, 14, 1), (-13, 21.6, 1), (-3, 21.6, 1), (4, 16, 1), (10, 5, 1), (10, -8, 1), (3, -17, 1), (-4, -21.6, 1), (-12, -21.6, 1), (-17.3, -14, 1), (-15, 0, 1)], 1.5)(Yl, Zl)
    ch = allof(cheek, abs(aw - 9.6) - 1.3, -allof(cheek + 2.6, aw - 8.9, k=0.3), k=0.4)
    core = anyof(allof(seg2(Yl, Zl, PU + [3, -3], PL + [3, 3]) - 5.2, aw - 9, k=0.4), allof(seg2(Yl, Zl, PU, P2(0)) - 3.2, abs(aw - 4.2) - 1.3, k=0.4), k=1.0)
    lvp = allof(seg2(Yl, Zl, PU, L0) - 3.2, abs(W - 9.6) - 1.3, k=0.4)
    pins = [rod([-14.4, *q], [14.4, *q], 1.5) for q in (PU, PL)]
    room = allof(seg2(Yl, Zl, P2(0), [YS, z0 + 6]) - 4.2, aw - 2.6, k=0.2)
    fr_kb = anyof(allof(anyof(ch, core, lvp, rod([9, *L0], [15.6, *L0], 1.4), *pins, k=0.6), -room, k=0.25), rod([-4.5, *P2(0)], [4.5, *P2(0)], 1.0), k=0.15)
    out("f_block", "block", "K", fr_kb, [-20, -28, -28], [20, 27, 28])
    out("f_klink", "klink", "M", allof(anyof(seg2(Yl, Zl, P2(0), [YS, z0]) - 1.6, hypot(Yl - P2(0)[0], Zl - P2(0)[1]) - 2.6, hypot(Yl - YS, Zl - z0) - 2.6, k=1), aw - 1.8, *[1.15 - hypot(Yl - e_[0], Zl - e_[1]) for e_ in (P2(0), (YS, z0))], k=0.3), [-4, 0, 0], [4, 14, 40], 5)
    out("f_khorn", "khorn", "V", anyof(allof(anyof(hypot(Yl - S0[0], Zl - S0[1]) - 8.6, seg2(Yl, Zl, S0, C0) - 3, k=1), abs(W - 13.1) - 1.0, k=0.4), rod([13, *C0], [15.8, *C0], 1.0), k=0.3), [9, -20, 30], [20, 5, 60], 5)
    out("f_krod", "krod", "M", allof(anyof(rod([15.6, *C0], [15.6, *L0], 1.0), *[allof(hypot(Yl - e_[0], Zl - e_[1]) - r_, abs(W - 15.6) - 1.2, k=0.3) for e_, r_ in ((C0, 2.6), (L0, 2.9))], k=0.5), 1.15 - hypot(Yl - C0[0], Zl - C0[1]), 1.55 - hypot(Yl - L0[0], Zl - L0[1]), k=0.15), [12, -22, 2], [19, -5, 48], 5)

    # tấm bên khối gối: khối đa giác dài, che cung răng; hai đầu chui dưới vỏ đùi và vòm ống chân
    kp = poly([(-12.5, 20.6, 1), (-3.5, 20.6, 1), (3.4, 14, 1), (7.0, 8.6, 1), (11.4, 8.6, 1), (11.9, -5, 1), (10.4, -13.6, 1), (3.0, -15, 1), (-3.5, -20.6, 1), (-12.5, -20.6, 1), (-17.8, -11, 1), (-18.5, -4.5, 1), (-18.5, 4.5, 1), (-17.8, 11, 1)], 0.8)(Yl, Zl)
    notch = allof(anyof(hypot(Yl - L0[0], Zl - L0[1]) - 3.2, allof(Yl + 12.6, L0[1] - Zl, k=0.3), k=0.3), -W)
    for n_, s_ in (("out", 1), ("in", -1)):
        sw = s_ * W
        side_k = allof(kp, 14.5 - sw, sw - 16.0, kp + 1.0 - (16.0 - sw) * 1.6, -allof(abs(kp + 3.6) - 0.6, 15.4 - sw, k=0.2), -notch, *[1.6 - q_ for q_ in (ru, rl)], k=0.3)
        out(f"knee_plate_{n_}", "block", "M", side_k, [-18, -22, -24], [18, 14, 24], fine=0.6)

    # --- con trượt mang giáp đùi trước
    car = anyof(bx([0, YS, z0 + 11], [11.5, 3.0, 6.0]), allof(seg2(Yl, Zl, [YS, z0], [YS, z0 + 8]) - 3.0, abs(aw - 3.6) - 1.2, k=0.3),
                bx([0, YS + 9.6, z0 + 11], [5, 9.1, 3.2]), rod([-5, YS, z0], [5, YS, z0], 1.0), k=0.8)
    out("f_carriage", "slider", "K", allof(car, 1.15 - hypot(aw - 8, Yl - YS), k=0.2), [-14, 0, 24], [14, 30, 54], 10)

    # --- hình ngoài ống chân: siêu elip theo bảng, đầy ngay dưới gối rồi thon hẳn về cổ chân (theo kit), khung nằm gọn bên trong
    fy, by, hw, n = (interp(Zl, SHIN[0], v_, 3.5) for v_ in SHIN[1:])
    c0, hd = (fy + by) * 0.5, (fy - by) * 0.5
    lq = lambda v: E(LOG, (vmax(v, 1e-3),))
    qa, qb = aw / hw, abs(Yl - c0) / hd
    pw = lambda q_, m: exp(lq(q_) * m)
    s = pw(qa, n) + pw(qb, n)
    g = pw(s, 1 / n - 1)
    D2 = D2r = (pw(s, 1 / n) - 1) / sqrt((pw(qa, n - 1) * g / hw) ** 2 + (pw(qb, n - 1) * g / hd) ** 2 + 1e-6)

    # --- ống chân: hai tấm bên từ cung răng dưới, giữ hai servo, thon về cổ chân
    wq = interp(Zl, [-110, -98, -84, -70, -57, -28, -20, 10], [9.6, 9.6, 9.9, 11.4, 14.2, 14.2, 13.0, 13.0], 2.5)
    shp = poly([(PL[0] - 8, PL[1]), (PL[0] - 8, PL[1] - 7), (-23.5, -27, 1), (-25, -36), (-24.5, -54, 1), (-22.8, -72), (AN[0] - 4.5, AN[1] + 14), (AN[0] - 4.8, AN[1] - 2), (AN[0], AN[1] - 5.6),
                (AN[0] + 5.5, AN[1] - 2), (AN[0] + 6, AN[1] + 12), (-10.2, -76), (-6.8, -58, 1), (-5.2, -44), (-3, -32), (0.5, -21), (PL[0] + 8, PL[1]), (PL[0], PL[1] + 8)])(Yl, Zl)
    w1 = poly([(-19.8, -64, 1), (-12.6, -64, 1), (-15.0, -82, 1), (-18.9, -82, 1)], 1.3)(Yl, Zl)
    sv = [allof(bx([-s * 14, SA[i][0] + 3.0, SA[i][1]], [6, 8.2, 4.8], 1.5), s * W, k=0.2) for i, s in enumerate((1, -1))]
    pl = plate(aw - wq, shp, vmin(w1, *sv), vmax(gear(yl, zl, 180 / NT), sec(yl, zl, 78, 142)), 2 * clip((Zl + 62) / 4, 0, 1))
    cg, ih = [], []
    for i, s in enumerate((1, -1)):
        c = [-s * 1.4, SA[i][0] + 5.8, SA[i][1]]
        cg.append(bx(c, [13.9, 13.1, 7.6]))
        swing = allof(vmin(hypot(Yl - SA[i][0], Zl - SA[i][1]) - 6.6, vmax(hypot(Yl - SA[i][0], Zl - SA[i][1]) - 14.6, sec(Yl - SA[i][0], Zl - SA[i][1], 104, 250))), abs(s * W - 13.6) - 2.9, k=0.3)
        ih += [-allof(12.1 + s * W, SA[i][0] + 9.0 - Yl, abs(Zl - SA[i][1]) - 7.75, k=0.3),       # góc trước để hở: sát mặt trong giáp
               -bx(c, [12.8, 11.75, 6.2], 0.2), -rod([s * 8, *SA[i]], [s * 15.4, *SA[i]], 9.4), -swing, -allof(seg2(Yl, Zl, AH0[i][1:] + [1.6, 0], AL[i][1:] + [3.0, 5]) - 3.3, abs(s * W - 11.4) - 4.4, k=0.3)]
        out(f"f_aservo{i}", "shin", "S", bx(c, [12.62, 11.6, 6.05], 0.8), [-18, -36, -62], [18, 6, -18])
        out(f"f_ahorn{i}", f"ahorn{i}", "V", allof(anyof(hypot(Yl - SA[i][0], Zl - SA[i][1]) - 5.5, seg2(Yl, Zl, SA[i], AH0[i][1:]) - 2.0, k=1), abs(s * W - 12.0) - 1.0, k=0.4), [-18, -40, -66], [18, -4, -14], 5)
        out(f"f_arod{i}", f"arod{i}", "M", anyof(rod(AH0[i], AL[i], 1.0), ballat(AH0[i], 1.7), ballat(AL[i], 2.0), k=0.6), [-18, -42, -116], [18, -14, -18], 5)
    ties = anyof(*cg, rod([-13, -16, -61], [13, -16, -61], 2.0), k=1.0)
    fr_sh = allof(anyof(allof(anyof(pl, ties, k=0.8), *ih, k=0.25), allof(ra - 5.0, abs(aw - 9.7) - 1.3, k=0.4), k=0.8), 1.7 - rl, 1.6 - ra, D2r + REC + LINER + CLR, k=0.25)
    out("f_shin", "shin", "K", fr_sh, [-20, -46, -112], [20, 6, 4], 60)

    # --- cổ chân chữ thập + khung bàn chân
    cross = anyof(allof(ra - 4.6, aw - 7.9, k=0.5), allof(hypot(W, za) - 4.6, abs(ya) - 5.6, k=0.5), rod([-9.8, *AN], [9.8, *AN], 1.5), rod([0, AN[0] - 9, AN[1]], [0, AN[0] + 9, AN[1]], 1.5), k=0.8)
    out("f_cross", "ankle", "V", cross, [-16, AN[0] - 12, AN[1] - 8], [16, AN[0] + 12, AN[1] + 8], 10)
    fork = allof(vmin(hypot(W, za) - 4.4, vmax(aw - 4.4 + 0.10 * za, za)), abs(abs(ya) - 7.5) - 1.3, 2.0 - Z, k=0.5)
    base = allof(poly([(-73, -24), (-75, 0), (-74, 30), (-60, 40), (-46, 30), (-45, 0), (-47, -24), (-60, -29)])(X, Y), abs(Z - 3.2) - 1.4, k=0.4)
    lug = anyof(*[rod([s * 6.4, AN[0] - 7.5, AN[1] - 13], AL[i], 2.0) for i, s in enumerate((1, -1))], k=0.5)
    fr_ft = allof(anyof(base, fork, allof(aw - 5.2, abs(ya) - 8.8, abs(Z - 13) - 9.5, k=0.6), lug, k=1.0), 1.6 - hypot(W, za), 1.8 - Z, *[-ballat(q, 3.1) for q in AL], k=0.25)
    sock = [allof(anyof(ballat(q, 3.4), rod(q, [q[0] * 0.75, q[1] + 3, q[2] - 5.5], 1.8), k=0.8), Zl - q[2] - 1.2, -ballat(q, 2.15), -allof(abs(W - q[0]) - 1.3, q[2] + 0.2 - Zl), k=0.2) for q in AL]
    fr_ft = anyof(fr_ft, *sock, k=0.3)
    out("f_foot", "foot", "K", fr_ft, [-20, -50, -148], [20, 34, -96], 30)

    # ======================== GIÁP ĐÙI (mặt trơn của bản chân 1, giữ dáng Danny đã xem)
    sp = P["f_thigh"][2].v[::3].astype(float)
    q = np.hypot((sp - K.c) @ K.f, (sp - K.c) @ K.u)
    kr = P["f_krod"][2].v.astype(float)                         # thanh đẩy gối: thân đùi nới ra ngoài nó 2 mm
    u_ = (kr - K.c) @ K.u
    kr = np.concatenate([kr[u_ > 24] + [-1.5, 0, 0], kr[u_ > 24] + [0, -2, 0], kr[(u_ > 8) & (u_ <= 24)] - 1.4 * R3[0], kr[(u_ > 8) & (u_ <= 24)] + [0.7, -1.5, 0]])
    con = trimesh.util.concatenate([trimesh.load(VP / f"segments/{n}.stl") for n in ("thigh_L", "pelvis")])
    con = trimesh.intersections.slice_mesh_plane(con, [-1, 0, 0], [-10.0, 0, 0], cap=False)
    hipn = np.array([[x_, HP.c[1] + 21.6 * math.cos(a_), HP.c[2] + 21.6 * math.sin(a_)] for x_ in (-54.0, -46, -36, -24.2) for a_ in np.arange(2.6, 5.2, 0.12)])      # giá hông quét phía sau

    def knee_end(m_, base):
        """Đầu gối của đùi: mặt cắt siêu elip ôm khối gối, chuyển dần sang mặt trơn cũ từ z' = 12 đến 46."""
        r_, T_ = np.arange(5, 60, 0.1), np.radians(m_.t)
        for i_, z_ in enumerate(m_.z):
            t_ = np.clip((z_ - K.c[2] - 12) / 34, 0, 1)
            t_ = t_ * t_ * (3 - 2 * t_)
            q_ = np.stack([m_.c[i_, 0] - r_[:, None] * np.sin(T_), m_.c[i_, 1] + r_[:, None] * np.cos(T_), np.full((len(r_), len(T_)), z_)], -1) - K.c
            v_ = (abs(q_ @ R3[0] - 0.5) / 18.9) ** 4 + (abs(q_ @ R3[1] + 4.3) / 29.7) ** 4
            x_, y_ = -base[i_] * np.sin(T_), base[i_] * np.cos(T_)      # siết mặt cũ theo bốn phía: trước, sau, ngoài, trong
            c_ = (np.r_[m_.c[i_], z_] - K.c) @ R3.T
            y_ = squeeze(y_ + c_[1], -2.0, *[np.interp(z_ - K.c[2], THIGH[0], v) for v in THIGH[1:3]]) - c_[1]
            x_ = -(squeeze(-x_ + c_[0], -1.0, *[np.interp(z_ - K.c[2], THIGH[0], v) for v in THIGH[3:5]]) - c_[0])
            a_ = np.arctan2(-x_, y_) % (2 * math.pi)
            o_ = np.argsort(a_)
            base[i_] = np.interp(T_, a_[o_], np.hypot(x_, y_)[o_], period=2 * math.pi)
            base[i_] = (1 - t_) * r_[(v_ < 1).sum(0) - 1] + t_ * base[i_]
        return nd.gaussian_filter(base, [2.0, 0.5], mode=("nearest", "wrap"))

    Lm = L1.Limb(con, 128, 238, np.concatenate([sp[(q > 30) & (sp[:, 2] < 233)], kr, hipn]), mod=knee_end)
    if Lm.short > 0.05:
        print('  vỏ đùi còn thiếu chỗ cho khung', round(Lm.short, 2), 'mm')
    mk = lambda M: Tab((Lm.z[0], 0.0), (1.0, 3.0), np.concatenate([M, M[:, :1]], 1))
    cx, cy = interp(Z, Lm.z, Lm.c[:, 0]), interp(Z, Lm.z, Lm.c[:, 1])
    ey0 = Y - cy
    th = atan2d(cx - X, ey0)
    tt, rr = th % 360, lookup2(Z, th % 360, mk(Lm.r))
    D = (hypot(X - cx, ey0) - rr) / sqrt(1 + lookup2(Z, tt, mk(Lm.gz)) ** 2 + (lookup2(Z, tt, mk(Lm.gt)) / vmax(rr, 5)) ** 2)
    # mép dưới đùi: một đường đa giác liền, phía trước thấp phủ đầu chụp gối, vát lên phía sau qua trục trên (nhìn ngang)
    ray = lambda P0, deg: [P0[0] + 60 * math.cos(deg * RAD), P0[1] + 60 * math.sin(deg * RAD)]
    cut = lambda P0, deg, sg: sg * ((Zl - P0[1]) * math.cos(deg * RAD) - (Yl - P0[0]) * math.sin(deg * RAD))
    TE, SE = (-21.5, 14.2), (-20.2, -18.0)                       # góc sau của vỏ đùi, của vòm ống chân
    low = poly([(60, 1.4, 1), (4, 3.4, 1), (-11, 4.6, 1), (*TE, 1), (*ray(TE, 150), 1), (-73, 130, 1), (60, 130, 1)], 1.0, 0.25)(Yl, Zl)
    D = smax(D, where(Yl - TE[0] - 3, cut(TE, 150, 1) - 5.0 * clip((Yl + 25) / 2.5, 0, 1) * clip((aw - 14.6) / 1.4, 0, 1), const(-9.0)), 4.0)
    core = allof(aw - 16.35, vmin(ru - 14.2, vmax(Yl - 14, Zl - 11, -8 - Yl)), k=0.3)                    # khoảng trống cho khối gối quay bên trong
    lug_l, lug_m = allof(rh - 17.0, X + 56.2), allof(rh - 14.5, -21.6 - X)
    top = anyof(-sec(hy, hz, -6, 162), lug_l, lug_m, k=1.5)
    dtop = allof(top, -allof(rh - 23.0, X + 22.6, -55.6 - X), -core)
    dom = allof(dtop, low)
    clr, hub = CLR - fr_th, allof(rh - 7.2, X + 54.5, -60.6 - X)
    # khoảng chuyển động của cơ cấu trong đùi: con trượt, cần đỡ mảnh trước, thanh đẩy và tay servo
    krun = allof(seg2(Yl, Zl, C0 + [-1, 5], L0 + [0.3, 1.5]) - 3.7, abs(W - 15.0) - 2.2, k=0.3)
    mech = anyof(bx([0, YS + 3, 34], [14, 12, 28]), bx([0, YS + 14, z0 + 6.4], [6, 9, 9.4]), krun, allof(hypot(Yl - S0[0], Zl - S0[1]) - 9.8, abs(W - 12.2) - 2.8), k=0.5)
    ribs = 0.3 * (0.5 + 0.5 * clip(2.5 * cos((th * (RAD * 13.5) + Z * 0.866) * (2 * math.pi / 2.6)), -1, 1)) * clip((-dom - 2) / 3, 0, 1) * clip((-th - 20) / 6, 0, 1)
    pz = lambda pts, r=0.8: poly(pts, r, 0.2, RAD * 27)
    FO = [(56, 250, 1), (56, 199, 1), (64, 190, 1), (64, 110, 1)]
    FI = [(-32, 110, 1), (-32, 186, 1), (-25, 195, 1), (-25, 250, 1)]
    SEAM = [(112, 250, 1), (112, 204, 1), (124, 192, 1), (124, 177, 1), (152, 160, 1), (152, 110, 1)]
    SI = [(262, 110, 1), (256, 168), (236, 184), (205, 192), (186, 212), (172, 250, 1)]
    dz = R3.T @ np.array([0, 0, slide(0) - slide(45)])            # mảnh trước trượt qua: lớp lót hạ xuống nhường chỗ
    f_in = pz(FO + FI)
    for t_ in (0.35, 0.7, 1.0):
        q = [c_ + float(dz[k] * t_) for k, c_ in enumerate((X, Y, Z))]
        sweep = allof(-(at(D, q) + SKIN + 0.15), f_in(at(th, q), q[2]) + GAP - 0.25) if t_ == 0.35 else vmin(sweep, allof(-(at(D, q) + SKIN + 0.15), f_in(at(th, q), q[2]) + GAP - 0.25))
    dl = smax(allof(dom, 6.0 + 11.0 * clip((Yl + 1) / 6, 0, 1) * clip((16.2 - aw) / 1.5, 0, 1) - Zl), -sweep, 0.3)
    shell = allof(D + REC + ribs, dl, -hub, -(vmax(D + REC, dtop, -sweep) + LINER), clr, -mech)
    LO, HI = [-80, -44, 138], [-4, 56, 246]
    out("thigh_liner_front", "thigh", "C", allof(shell, 0.05 - ey0), LO, HI, 60, True)
    out("thigh_liner_back", "thigh", "C", allof(shell, 0.05 + ey0), LO, HI, 200, True)
    skin = allof(D, -(D + SKIN), dom, clr)
    f0 = pz(FO + FI)(th, Z)
    o0 = pz(FO[::-1] + SEAM)(th, Z)
    r0 = pz(SEAM + SI)(where(th + 60, th + 360, th), Z)
    i0 = pz([(-32, 184, 1), (-32, 110, 1), (-98, 110, 1), (-104, 168), (-75, 178)])(th, Z)
    g0 = pz([(-42, 192, 1), (-56, 186, 1), (-68, 158, 1), (-54, 158, 1), (-40, 176, 1)])(th, Z)
    s0 = pz([(79, 219), (95, 219), (95, 185), (79, 185)], 1.0)(th, Z)
    ln = pz([(69, 240, 1), (69, 172), (84, 158), (105, 168), (105, 240, 1)], 1.0)(th, Z)
    vt = pz([(-13, 172, 1), (0, 183, 1), (12, 183, 1), (25, 172, 1), (18.5, 172, 1), (9.5, 179, 1), (2.5, 179, 1), (-6.5, 172, 1)], 0.3)(th, Z)
    out("thigh_front", "slider", "T", allof(D, -(D + SKIN), dom, f0 + GAP, -vmax(vt, -0.6 - D)), LO, HI, 60, True)
    out("thigh_outer", "thigh", "T", allof(skin, o0 + GAP, -s0, -krun, -vmax(abs(ln) - 0.55, -0.55 - D)), LO, HI, 60, True, fine=0.75)
    out("thigh_rear", "thigh", "T", allof(skin, r0 + GAP, -krun), LO, HI, 60, True)
    out("thigh_inner", "thigh", "T", allof(skin, i0 + GAP, GAP - g0, GAP - f0, GAP - r0), LO, HI, 60, True)
    out("thigh_wedge", "thigh", "V", allof(D - 0.4, -(D + SKIN), dom, clr, g0 + 0.1), LO, HI, 15, True, fine=0.7)
    out("thigh_slot", "thigh", "C", allof(D + 0.45, -(D + SKIN), s0 + 0.35, dom, clr), LO, HI, 15, True, fine=0.7)

    # ======================== CHỤP GỐI (gắn trên khối; đầu trên nằm dưới giáp đùi, đầu dưới phủ ngoài ống chân)
    dg = (Yl - interp(Zl, [-34, -28, -20, -10, -3, 3, 7, 12, 17, 24, 32], [17.4, 20.4, 23.7, 26.4, 27.7, 29.1, 30.3, 31.3, 31.9, 32.0, 31.8], 2.0) + 0.003 * W ** 2 + 0.000012 * W ** 2 * W ** 2) * 0.96
    sh = poly([(-16.4, -5), (-15.4, 9, 1), (-9.5, 22.5, 1), (9.5, 22.5, 1), (15.4, 9, 1), (16.4, -5), (14.5, -16), (7.5, -27, 1), (-7.5, -27, 1), (-14.5, -16)], 1.0)(W, Zl)
    rim = interp(Zl, [-32, -23, -20, -15, -8, 1.2, 2.2, 6, 9, 12, 15, 18, 26], [15.2, 15.2, 14.3, 13.0, 12.2, 12.0, 26.4, 27.8, 28.7, 29.4, 29.8, 29.9, 29.9], 0.4)
    guard = allof(dg, -vmax(dg + 1.6, sh + 1.7), sh, rim - Yl, -vmax(abs(sh + 3.4) - 0.55, -0.55 - dg), k=0.5)
    # khoảng mảnh đùi trước quét qua khi gập (nhìn từ khối gối): chụp gối chừa đúng khoảng này
    fbody = allof(D, low, f_in(th, Z) - 0.6)
    for f_ in (0, 4, 8, 12, 17, 22, 27, 32, 37, 42, 47.5):
        m_ = B4i @ tr(0, slide(0) - slide(f_)) @ rot(PU, -f_) @ B4      # điểm trên khối gối → toạ độ của mảnh đùi trước lúc nghỉ
        q = [sum(c_ * float(m_[k, i]) for i, c_ in enumerate((X, Y, Z))) + float(m_[k, 3]) for k in range(3)]
        sweep_ = at(fbody, q) if f_ == 0 else vmin(sweep_, at(fbody, q))
    # lõi che trước khối gối: tấm gấp khúc nằm sau chụp gối, hai đầu cong đồng tâm với hai trục, lộ ra khi gập thay cho hốc rỗng
    arcU = [pt(PU, 22.5, a_) for a_ in (33, 20, 8, -8)]
    arcL = [pt(PL, 19.2, a_) for a_ in (14, 0, -13, -27, -41, -52)]
    line = [*arcU, *arcL]
    face = line_ = None
    for u_, v_ in zip(line[:-1], line[1:]):
        e_ = seg2(Yl, Zl, u_, v_)
        line_ = e_ if line_ is None else vmin(line_, e_)
    slat = 0.35 * clip(2.5 * cos(Zl * (2 * math.pi / 4.2)) - 1.2, 0, 1) * clip((12.2 - aw) / 0.8, 0, 1)           # khía ngang
    face = allof(line_ - 0.85 + slat, aw - interp(Zl, [-30, -17, -8], [9.0, 10.4, 13.8]), vmin(sh + 2.4, Yl - rim + 0.8, 1.6 - Zl), vmin(dg + 2.15, 1.6 - Zl), vmin(D2r + 3.3, -16.6 - Zl), vmin(D + 3.3, Zl - 16.4), k=0.4)
    ribs_ = allof(seg2(Yl, Zl, (7.2, -2), (12.4, -1.2)) - 4.0, abs(aw - 11.9) - 0.8, k=0.3)
    out("knee_core", "block", "M", allof(anyof(face, ribs_, k=0.8), 0.1 - fr_kb), [-18, 0, -34], [18, 24, 34], fine=0.8)
    out("knee_guard", "block", "T", allof(guard, 0.35 - sweep_), [-21, 4, -31], [21, 37, 27], fine=0.5)

    # ======================== GIÁP ỐNG CHÂN: mặt cắt siêu elip theo bảng, bắp chân đầy ngay dưới gối, không thắt hai đầu
    D2 = smax(D2, where(Yl - SE[0] - 3, -cut(SE, 205, 1), const(-9.0)), 3.0)
    D2 = smax(D2, where(Yl + 26, -cut((-34.5, -24.8), 236, 1), const(-9.0)), 7.0)
    core2 = allof(aw - 16.35, vmin(rl - 11.8, vmax(rl - 14.6, -(Yl + 8))), k=0.3)
    # mép trên ống chân: vòm đa giác ôm trục dưới, phía trước chui dưới chụp gối, phía sau hạ dần
    fsh = poly([(60, -24, 1), (26, -21.5), (12, -17.6), (4.5, -11.5), (0.5, -5.6, 1), (-4, -3.0, 1), (-12, -3.0, 1), (-16.8, -7.4, 1), (-18.0, -15.5, 1), (*SE, 1), (*ray(SE, 205), 1), (-74, -140, 1), (60, -140, 1)], 1.0, 0.25)(Yl, Zl)
    hem = -96.0 - 0.006 * W ** 2 - Zl                             # mép dưới: hai bên hạ thấp che má càng cổ chân
    d2 = allof(-core2, fsh, hem)
    rods = [rod(AH0[i] + [0, d_, 0], AL[i] + [e_, d_, 0], 1.35) for i in (0, 1) for d_ in (0, 2.5) for e_ in (-1.2, 1.2)]
    horns = [allof(hypot(Yl - SA[i][0], Zl - SA[i][1]) - AH - 2.2, s_ * W - 14.8, -s_ * W, k=0.2) for i, s_ in enumerate((1, -1))]
    cl2 = CLR - vmin(fr_sh, *rods, *horns, *[bx([-s_ * 1.4, SA[i][0] + 5.8, SA[i][1]], [12.62, 11.6, 6.05]) for i, s_ in enumerate((1, -1))])
    LO, HI, ec = [-27, -56, -104], [27, 30, 12], Yl - c0
    th2 = atan2d(W, ec)
    pc = lambda pts, r=0.8: poly(pts, r, 0.2, RAD * 24)
    sfm = pc([(-46, -73, 1), (-46, -112, 1), (46, -112, 1), (46, -73, 1), (17, -65, 1), (-17, -65, 1)])
    sfs = [allof(-(at(D2, (X_ := [c_ - float(R3[1, k] * SFR[0] + R3[2, k] * SFR[1]) * t_ for k, c_ in enumerate((X, Y, Z))])) + SKIN + 0.15), sfm(at(th2, X_), at(Zl, X_)) + GAP - 0.25) for t_ in (0.33, 0.67, 1.0)]
    d3 = smax(smax(d2, hem + 10 * clip((ec - 2) / 8, 0, 1) + 5.0 * clip((-ec - 6) / 6, 0, 1), 0.3), -vmin(*sfs), 0.3)       # phía trước lớp lót ngắn hơn: mảnh trượt che, bàn chân ngửa lên được
    shell = shin_shell = allof(D2 + REC, d3, -core2, -(D2 + REC + LINER), cl2)
    out("shin_liner_front", "shin", "C", allof(shell, 0.05 - ec), LO, HI, 60)
    out("shin_liner_back", "shin", "C", allof(shell, 0.05 + ec), LO, HI, 60)
    skin = allof(D2, -(D2 + SKIN), d2, cl2)
    # dấu trục gối: vành vàng bát giác chìm trên vòm
    oc = lambda r_: ngon(yl, zl, r_, 8, 22.5)
    mark = allof(oc(7.4), -oc(4.3), -(D2 + 0.7), k=0.2)
    half = pc([(-60, -130, 1), (91, -130, 1), (91, -56, 1), (98, -47, 1), (98, -34, 1), (112, -26, 1), (150, -12, 1), (150, 20, 1), (-60, 20, 1)])(abs(th2), Zl)      # đường ghép trước/sau, gấp khúc, thoát ra mép sau (âm = mảnh trước)
    up = vmin(*[sfm(th2, Zl - SFR[1] * t_) for t_ in (0, 0.5, 1)])                # chỗ mảnh trượt cổ chân đi qua
    out("shin_front", "shin", "T", allof(skin, half + GAP, GAP - up, -mark), LO, HI)
    cr = pc([(-27, -28.4, 1), (27, -28.4, 1), (33, -37, 1), (21, -52, 1), (13, -57, 1), (-13, -57, 1), (-21, -52, 1), (-33, -37, 1)])(th2, Zl)
    lift = interp(Zl, [-62, -55, -43, -28], [1.3, 1.6, 2.8, 4.2], 2.0)
    out("shin_crest", "shin", "T", allof((D2 - lift) * 0.97, -(D2 - 0.12), cr, k=0.7), [-22, -4, -68], [22, 28, -22], fine=0.7)
    out("shin_slide", "sfront", "T", allof(D2, -(D2 + SKIN), hem, sfm(th2, Zl) + GAP), LO, HI)
    leaf = pc([(180, -46, 1), (171, -58), (167, -74), (170, -110, 1), (190, -110, 1), (193, -74), (189, -58)])(th2 % 360, Zl)
    loop = pc([(128, -34), (150, -38), (161, -60), (156, -84), (122, -90), (112, -72), (112, -48)], 1.0)(abs(th2), Zl)
    out("shin_calf", "shin", "T", allof(skin, GAP - half, GAP - leaf, -mark, -vmax(abs(loop) - 0.55, -0.55 - D2)), LO, HI, fine=0.75)

    for n_, s_ in (("out", 1), ("in", -1)):
        out(f"knee_ring_{n_}", "shin", "V", allof(oc(7.1), -oc(4.6), D2 - 0.1, -(D2 + 0.7), -s_ * W, k=0.35), [-24, -20, -24], [24, 4, 0], 3, fine=0.5)

    # ======================== CỔ CHÂN: chỏm cầu tối cố định với ống chân, che khớp chữ thập
    rs = sqrt(W ** 2 + ya ** 2 + za ** 2)
    ball = allof(rs - 15.1, 13.9 - rs, -3.4 + 2.8 * clip((ya - 3.5) / 4.5, 0, 1) * clip((9.2 - aw) / 1.8, 0, 1) - 3.0 * clip((ya - 2) / 4, 0, 1) * clip((aw - 9.2) / 1.8, 0, 1) - za, CLR - fr_sh, 0.12 - vmax(D2, -(D2 + SKIN), hem), 0.25 - shin_shell, k=0.3)
    chan = allof(ya + 4.5, 4.0 - aw, k=0.8)                       # hai rãnh sau cho thanh đẩy
    out("ankle_ball", "shin", "M", allof(ball, -chan, k=0.3), [-20, AN[0] - 20, AN[1] - 8], [20, AN[0] + 20, AN[1] + 20], 150, fine=0.75)
    # chỏm trong gắn với bàn chân, đồng tâm nên quay mọi hướng không chạm: che trụ bàn chân
    cup = allof(rs - 13.6, 12.4 - rs, za - 1.0 - 0.10 * abs(ya) - 4.0 * clip(ya / 6, 0, 1) + 8.4 * clip(ya / 5, 0, 1) * clip((aw - 6.9) / 1.8, 0, 1), -13.0 - za, k=0.3)
    out("ankle_cup", "foot", "M", allof(cup, -chan, CLR - fr_ft), [-20, AN[0] - 20, AN[1] - 18], [20, AN[0] + 20, AN[1] + 10], 150, fine=0.75)

    # ======================== BÀN CHÂN: thấp và gọn (không còn servo bên trong)
    ys = [-37, -30, -20, -5, 10, 25, 40, 52, 60, 65]
    tab = lambda v: interp(Y, ys, v, 4.5)
    xl = tab([-78, -79.5, -80.5, -81, -81.5, -82, -81, -78, -74, -70])
    xm = tab([-42, -40.5, -39.5, -39, -39, -39.5, -41, -44, -48, -52])
    zt = tab([37, 38, 40, 40, 36, 28.5, 23.5, 20, 17.5, 16])
    cx, hx, zb = (xl + xm) * 0.5, (xm - xl) * 0.5, -1.0

    def plan(c_, h_, y0, y1):
        m = where(10 - Y, vmax((Y - 10) / (y1 - 10), 0) ** 2.7, vmax((10 - Y) / (10 - y0), 0) ** 4.5)
        return ((vmax(abs(X - c_) / h_, 1e-3) ** 2.7 + m) ** (1 / 2.7) - 1) * 18

    t = clip((Z - 5) / 32, 0, 1) ** 1.3
    xa, xb = xl + 6 * t, xm - 5 * t
    roof = (Z - zt + 0.014 * (X + 60) ** 2) * 0.88
    body = allof(smax(plan((xa + xb) * 0.5, (xb - xa) * 0.5, -35.5, 63.5), roof, 11) + 1.2, zb - Z)
    rim = allof(16.0 - rs, vmax(za + 4.6, za + 4.2 + 0.23 * ya), k=1.2)        # cổ giày: thấp dần về phía trước để gập được 45°
    cf, SZ = CLR - fr_ft, 5.2 + 2.6 / (1 + exp((Y + 6) / 6))
    LO, HI = [-88, -42, -4], [-33, 72, 46]
    out("foot_sole", "foot", "M", allof(plan(cx, hx + 0.8, -36.5, 65), zb - Z, Z - SZ + GAP, -vmax(body + SKIN - 0.05, zb + 1.6 - Z), cf), LO, HI, 60, True)
    s1 = Y - (40 - 0.25 * (Z - 10) - 0.010 * (X - cx) ** 2)
    s2 = Y - (23 - 0.45 * (Z - 20) - 0.004 * (X - cx) ** 2)
    band = 2.6
    shell = allof(body + REC, rim, -(vmax(body + REC, rim) + LINER), 4 - Z, cf)
    out("foot_liner_front", "foot", "C", allof(shell, 0.05 - s2), LO, HI, 60, True)
    out("foot_liner_back", "foot", "C", allof(shell, 0.05 + s2), LO, HI, 60, True)
    skin = allof(body, -(body + SKIN), rim, SZ + GAP - Z, cf)
    out("foot_toe", "foot", "T", allof(skin, band - s1), LO, HI, 60, True, fine=0.75)
    out("foot_instep", "foot", "T", allof(skin, s1 + 0.25, band - s2), LO, HI, 60, True, fine=0.75)
    out("foot_heel", "foot", "T", allof(skin, s2 + 0.25), LO, HI, 60, True, fine=0.75)
    out("foot_strap", "foot", "V", allof(body + 0.4, -(body + SKIN), rim, SZ + GAP - Z, cf, s1 - band + 0.35, 0.6 - s1), LO, HI, 5, True, fine=0.7)

    # --- giá hông cũ (chỉ để kiểm va chạm và dựng ảnh)
    h = 0.5
    m = trimesh.load(VP / "links/hipyoke_L.stl")
    vx = m.voxelized(h).fill()
    M = np.pad(vx.matrix, 8)
    f = (nd.distance_transform_edt(~M) - nd.distance_transform_edt(M)) * h
    out("f_hipyoke", "hipyoke", "K", grid3(X, Y, Z, Tab(vx.transform[:3, 3] - 8 * h, (h,) * 3, f)), m.bounds[0] - 1, m.bounds[1] + 1, 5, True)
    return P


def simplify(m, tol=0.012):
    """Gộp tam giác gần đồng phẳng (sai lệch ≤ tol mm): tệp nhỏ hơn nhiều, mặt bóng đều."""
    import manifold3d as m3
    q = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
    assert q.status() == m3.Error.NoError, q.status()
    q = q.simplify(tol).to_mesh()
    return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)


ARM = lambda n: not n.startswith("f_")
# mối ghép có chủ ý (trục xuyên lỗ, răng ăn khớp, chốt): không tính là va chạm
JOINED = {frozenset(x) for x in (
    ("f_block", "f_klink"), ("f_klink", "f_carriage"), ("f_carriage", "f_rails"), ("f_khorn", "f_krod"),
    ("f_krod", "f_block"), ("f_cross", "f_shin"), ("f_cross", "f_foot"), ("f_kservo", "f_khorn"), ("f_carriage", "thigh_front"), ("f_thigh", "f_shin"),
    ("f_block", "knee_guard"), ("f_thigh", "f_rails"),
    *[(f"f_ahorn{i}", f"f_{o}") for i in (0, 1) for o in (f"arod{i}", f"aservo{i}")], *[(f"f_arod{i}", "f_foot") for i in (0, 1)])}


def where_hit(P, a, b, A, B):
    """Tâm vùng chạm, toạ độ hệ chân lúc nghỉ của khối a."""
    sa, sb = P[a][2], P[b][2]
    q = sa.v @ (np.linalg.inv(B) @ A)[:3, :3].T + (np.linalg.inv(B) @ A)[:3, 3]
    from scipy.spatial import cKDTree
    d, i = cKDTree(sb.v).query(q)
    n = np.cross(sb.v[sb.t[:, 1]] - sb.v[sb.t[:, 0]], sb.v[sb.t[:, 2]] - sb.v[sb.t[:, 0]])
    vn = np.zeros_like(sb.v)
    for c in range(3):
        np.add.at(vn, sb.t[:, c], n)
    m = ((q - sb.v[i]) * vn[i]).sum(1) < 0
    m &= d > 0.05
    m &= d < 4
    return np.round([leg(x) for x in sa.v[m][:1]] if not m.any() else leg(sa.v[m].mean(0)), 1).tolist()


def check(P, poses, tol=0.12):
    N = list(P)
    lk = [P[n][0] for n in N]
    T, info = [], []
    for q in poses:
        t, i = pose(**q)
        T.append([t[l] for l in lk])
        info.append(i)
    pr = [(i, j) for i in range(len(N)) for j in range(i + 1, len(N)) if frozenset((N[i], N[j])) not in JOINED]
    d, res = collide([P[n][2] for n in N], np.array(T), pr), []
    for c, (i, j) in enumerate(pr):
        v = d[:, c] if lk[i] != lk[j] else d[:1, c]               # cùng khâu: chỉ cần kiểm lúc nghỉ
        k = int(v.argmax())
        if v[k] > tol:
            res.append((round(float(v[k]), 2), N[i], N[j], {a: round(b, 1) for a, b in poses[k].items() if b}, where_hit(P, N[i], N[j], T[k][i], T[k][j])))
    return sorted(res, key=lambda r: -r[0]), info


def exposure(P, poses):
    """Tỉ lệ khung lộ (8 hướng, nâng 15°), không tính giá hông."""
    N = [n for n in P if n != "f_hipyoke"]
    T = np.array([[pose(**q)[0][P[n][0]] for n in N] for q in poses])
    v = visible([P[n][2] for n in N], T, center=(-50, 5, 125)).astype(float)
    v = 100 * v / v.sum(1, keepdims=True)
    return [(round(float(sum(r[i] for i, n in enumerate(N) if not ARM(n))), 2), {n: round(float(r[i]), 2) for i, n in enumerate(N) if not ARM(n) and r[i] > 0.08}) for r in v]


def roll_max(ank):
    """Giới hạn nghiêng bàn chân (độ) theo góc gập cổ chân: 12° ở giữa tầm, giảm dần còn 5° ở hai đầu tầm."""
    return 12 - 7 * min(1, max(0, (-15 - ank) / 10, (ank - 25) / 20))


def poses_all():
    q = [dict()] + [dict(knee=k) for k in range(5, 96, 5)] + [dict(ank=a) for a in range(-25, 46, 5)] + [dict(hip=h) for h in range(-15, 61, 5)]
    q += [dict(roll=k_ * roll_max(a), ank=a) for k_ in (-1, -0.6, 0.6, 1) for a in (-25, -20, -15, -8, 0, 10, 20, 30, 38, 45)]
    q += [dict(hip=h, knee=k, ank=a) for h in (0, 30, 60) for k in (30, 60, 90) for a in (-20, 0, 25, 45)]
    seen = set()
    for p in json.loads((VP / "poses.json").read_text(encoding="utf-8")).values():      # mọi tư thế mẫu, cả chân phải lấy gương
        for s, sg in (("L", -1), ("R", 1)):
            g = lambda b: p.get(f"{b}_{s}", 0)
            v = dict(hip=g("hip_pitch") * sg, knee=abs(g("knee")), ank=g("ankle_pitch") * sg, hroll=abs(g("hip_roll")))
            k = tuple(round(x / 3) for x in v.values())
            if k not in seen:
                seen.add(k)
                q.append(v)
    return q


def main():
    sys.stdout.reconfigure(line_buffering=True)                     # chạy hỏng vẫn thấy đã tới bước nào
    ag = argparse.ArgumentParser()
    ag.add_argument("--pitch", type=float, default=0.35)
    ag.add_argument("--no-export", action="store_true")
    a = ag.parse_args()
    t = time.time()
    P = build(a.pitch)
    print(f"dựng {len(P)} khối: {time.time() - t:.1f} s")
    for n, (l, c, s) in P.items():
        if s.bodies != 1:
            print("  ", n, "số khối rời:", s.bodies, len(s.t))
    t = time.time()
    Q = poses_all()
    res, info = check(P, Q)
    print(f"kiểm {len(Q)} tư thế: {time.time() - t:.1f} s; cặp lún > 0,12 mm: {len(res)}")
    for r in res[:45]:
        print("  ", *r)
    for k in ("servo_knee", "servo_ankle0", "servo_ankle1"):
        v = [i[k] for i in info]
        w = [x for x in v if x is not None]
        print("  ", k, "không với tới:", len(v) - len(w), "tầm", round(min(w)), round(max(w)))
    t = time.time()
    xp = [dict(), dict(knee=45), dict(knee=90), dict(hip=60, knee=90, ank=45)]
    ep = exposure(P, xp)
    print(f"đo lộ khung: {time.time() - t:.1f} s")
    for q, e in zip(xp, ep):
        print("  ", q, e)
    if a.no_export:
        return
    tmp = OUT.with_name(OUT.name + ".tmp")                          # ghi ra chỗ tạm, đủ hết mới thay: chạy hỏng giữa chừng không trộn bản cũ với bản mới
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    man = {}
    for n, (l, c, s) in P.items():
        m = simplify(s.mesh())
        m.export(tmp / f"{n}.stl")
        man[n] = dict(link=l, color=c, bodies=s.bodies, watertight=bool(m.is_watertight), volume_cm3=round(float(m.volume) / 1000, 2))
    F = {f"b{i:02d}": dict(hip=0.62 * 3 * i, knee=3 * i, ank=0.38 * 3 * i) for i in range(31)}
    ps = dict(rest={}, bend45=dict(hip=30, knee=45, ank=15), bend90=dict(hip=60, knee=90, ank=30), knee90=dict(knee=90), toe=dict(ank=-25), heel=dict(ank=45), **F)
    info = json.dumps(dict(modules=man, poses={k: {l: M.tolist() for l, M in pose(**q)[0].items()} for k, q in ps.items()}, collisions=res,
                   exposure=[[q, *e] for q, e in zip(xp, ep)], n_poses=len(Q)), ensure_ascii=False)
    (tmp / "modules.json").write_text(info, encoding="utf-8")
    shutil.rmtree(OUT, ignore_errors=True)
    tmp.rename(OUT)
    print("ĐÃ XUẤT", len(man), "khối")


if __name__ == "__main__":
    main()

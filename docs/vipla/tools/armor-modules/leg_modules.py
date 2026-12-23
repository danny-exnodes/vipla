"""Giáp mô-đun chân trái VPII (mẫu thử thiết kế, 2026-12-22): vẽ từng mảnh bằng mặt toán học, không khoét lưới concept.

    "$VIPLA_PY" docs/vipla/tools/armor-modules/leg_modules.py --vp docs/vipla/frames/VPII --out <thư mục> [--pitch 0.3]

Nguyên tắc (Danny 2026-12-22: concept chỉ là tham chiếu, kích thước được tăng giảm để bọc khung, mép phải liền một đường):
  - Thân chi = mặt trơn r(θ, z) (Fourier bậc 3 của concept, làm mượt, nới ra chỗ khung cần), không lấy lưới concept.
  - Mỗi khâu có LỚP LÓT tối kín hai đầu bọc hết khung, MÔ-ĐUN trắng/vàng nằm ngoài lớp lót.
  - Mọi mép là đường thiết kế: đa giác bo góc trên mặt chi, cung tròn đồng tâm với trục khớp, mặt phẳng qua trục khớp.
    Giáp hai bên khớp nằm trong hai cung góc tách nhau ≥ tầm gập nên không chạm nhau, không phải khoét theo vùng quét.
  - Khớp gối, cổ chân: trống tròn xoay quanh trục khớp (cố định với khâu trên), rãnh giữa có lưỡi che của khâu dưới.
Khối tính bằng trường khoảng cách trên lưới voxel, dựng mặt bằng marching cubes, mép bo nhẹ 0,4 mm."""
import argparse, json, pathlib
import numpy as np
import trimesh
import scipy.ndimage as nd
from skimage import measure

LINER, SKIN, REC, CLR = 1.3, 1.5, 1.6, 0.3   # lót dày, mô-đun dày, lót lùi so với mặt ngoài, khe với khung
GAP = 0.45                                    # nửa khe giữa hai mô-đun kề nhau
FIL = 0.45                                    # bo mép


# Mảnh đùi TRƯỚC trượt xuống phía gối khi gập, che khe mở ra phía trên chụp gối (đo trên video kit của Danny:
# docs/R&D/06; hành trình đề xuất 9,3 mm).
SL_MM, SLIDE = 9.0, np.array([0.0, 0.10, -0.995])


def smax(a, b, k=FIL):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.maximum(a, b) + h * h * k * 0.25


def smin(a, b, k=FIL):
    return -smax(-a, -b, k)


def allof(*f):
    r = f[0]
    for g in f[1:]:
        r = smax(r, g)
    return r


class Joint:
    """Hệ khớp: w dọc trục (+ = phía ngoài, −x), φ = 0 phía trước, +90 phía trên."""
    def __init__(s, j):
        s.c = np.array(j["pivot"], float); a = np.array(j["axis"], float); a /= np.linalg.norm(a)
        s.a = a if a[0] < 0 else -a
        f = np.array([0, 1.0, 0]) if abs(s.a[1]) < 0.9 else np.array([1.0, 0, 0]); f = f - (f @ s.a) * s.a; s.f = f / np.linalg.norm(f)
        u = np.cross(s.a, s.f); s.u = u if u[2] > 0 else -u

    def __call__(s, X):
        d = [X[i] - s.c[i] for i in range(3)]
        w = sum(d[i] * s.a[i] for i in range(3)); y = sum(d[i] * s.f[i] for i in range(3)); z = sum(d[i] * s.u[i] for i in range(3))
        return w, y, z, np.hypot(y, z)


def sector(y, z, lo, hi):
    """Âm bên trong cung góc φ ∈ [lo, hi] (độ, hi − lo ≤ 180): giao hai nửa mặt phẳng qua trục khớp."""
    if hi - lo > 180:                                                      # cung lõm: phần bù của cung còn lại
        return -sector(y, z, hi, lo + 360)
    a, b = np.radians(lo), np.radians(hi)
    return smax(-(z * np.cos(a) - y * np.sin(a)), z * np.cos(b) - y * np.sin(b))


def past(y, z, r, f, r1=130.0):
    """Biên góc phụ thuộc bán kính φ = f(r): âm ở phía φ nhỏ hơn. Khi khớp quay, r giữ nguyên, nên hai khâu chỉ cần cách
    nhau đủ góc ở từng r — mép được cong tự do (bắp chân bo tròn) mà vẫn không chạm."""
    ph = np.degrees(np.arctan2(z, y)) % 360; F = f(np.clip(r, 15, r1))
    d = (ph - F + 180) % 360 - 180
    return np.radians(d) * r / np.sqrt(1 + (np.radians((f(r + .5) - f(r)) * 2) * r) ** 2)


def spline(P, n=24, tight=0.0):
    """Đường khép kín Catmull-Rom qua các đỉnh; đỉnh ghi (u, z, 1) là góc nhọn (bo bán kính nhỏ)."""
    P = [tuple(p) + (0,) * (3 - len(p)) for p in P]; m = len(P); out = []
    for i in range(m):
        p0, p1, p2, p3 = (np.array(P[(i + k) % m][:2], float) for k in (-1, 0, 1, 2))
        t1 = np.zeros(2) if P[i][2] else (p2 - p0) / 2
        t2 = np.zeros(2) if P[(i + 1) % m][2] else (p3 - p1) / 2
        L = np.linalg.norm(p2 - p1)                                  # tiếp tuyến không dài hơn cạnh: không tự lượn
        t1 = t1 * min(1, L / (np.linalg.norm(t1) + 1e-9)); t2 = t2 * min(1, L / (np.linalg.norm(t2) + 1e-9))
        if P[i][2] and P[(i + 1) % m][2]:
            t1 = t2 = p2 - p1
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append((2*t**3-3*t**2+1)*p1 + (t**3-2*t**2+t)*t1 + (-2*t**3+3*t**2)*p2 + (t**3-t**2)*t2)
    return np.array(out)


class Poly:
    """Khoảng cách có dấu (âm bên trong) tới một đường khép kín trên mặt trải (θ·Rref, z), bo góc r."""
    H = 0.2

    def __init__(s, pts, Rref, r=1.5):
        from matplotlib.path import Path
        Q = spline([((p[0] * np.pi / 180 * Rref), *p[1:]) for p in pts]); s.R = Rref
        s.lo = Q.min(0) - 14; n = np.ceil((Q.max(0) + 14 - s.lo) / s.H).astype(int)
        g = np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1]), indexing="ij"), -1).reshape(-1, 2) * s.H + s.lo
        M = Path(Q).contains_points(g).reshape(n)
        sd = lambda M: (nd.distance_transform_edt(~M) - nd.distance_transform_edt(M)) * s.H
        D = sd(M); D = sd(D < -r) - r; D = sd(D < r) + r               # mở rồi đóng: bo cả góc lồi lẫn góc lõm
        s.D = nd.gaussian_filter(D, 1.5)

    def __call__(s, th, z):
        best = None
        for k in (-360, 0, 360):
            u = (th + k) * np.pi / 180 * s.R
            v = nd.map_coordinates(s.D, [(u - s.lo[0]) / s.H, (z - s.lo[1]) / s.H], order=1, mode="nearest")
            best = v if best is None else np.minimum(best, v)
        return best


class Limb:
    """Mặt chi trơn r(θ, z) quanh đường tâm; θ = 0 trước, + ra phía ngoài (−x)."""
    def __init__(s, seg, z0, z1, need, order=3, sz=6.0, scale=None, mod=None):
        s.z = np.arange(z0, z1 + .1, 1.0); s.t = np.arange(0, 360, 3.0); T = np.radians(s.t)
        cen = []
        for z in s.z:
            sec = seg.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
            cen.append(None if sec is None else (sec.bounds[0] + sec.bounds[1])[:2] / 2)
        ok = np.array([c is not None for c in cen]); C = np.array([c if c is not None else (0, 0) for c in cen])
        C = np.stack([np.interp(s.z, s.z[ok], C[ok, i]) for i in (0, 1)], 1)
        pf = np.stack([np.polyval(np.polyfit(s.z[ok], C[ok, i], 3), s.z) for i in (0, 1)], 1); s.c = pf
        d = np.stack([-np.sin(T), np.cos(T), 0 * T], 1); R = np.full((len(s.z), len(T)), np.nan)
        for i, z in enumerate(s.z):
            o = np.tile([*s.c[i], z], (len(T), 1))
            loc, ri, _ = seg.ray.intersects_location(o, d, multiple_hits=True)
            for r_, k in zip(np.linalg.norm(loc - o[ri], axis=1), ri):
                R[i, k] = np.nanmax([R[i, k], r_])
        F = np.stack([np.ones_like(T)] + [f(k * T) for k in range(1, order + 1) for f in (np.cos, np.sin)], 1)
        co = np.full((len(s.z), F.shape[1]), np.nan)
        for i in range(len(s.z)):
            m = ~np.isnan(R[i])
            if m.sum() > 80:
                co[i] = np.linalg.lstsq(F[m], R[i][m], rcond=None)[0]
        g = ~np.isnan(co[:, 0]); co = np.stack([np.interp(s.z, s.z[g], co[g, k]) for k in range(co.shape[1])], 1)
        co = nd.gaussian_filter1d(co, sz, axis=0, mode="nearest"); base = co @ F.T
        if scale is not None:
            base = base * scale(s.z)[:, None]
        if mod is not None:
            base = mod(s, base)
        # nới ra chỗ khung cần: bán kính cần theo (z, θ), làm trơn mà không thấp hơn nhu cầu
        N = np.zeros_like(base); q = need[(need[:, 2] >= z0) & (need[:, 2] <= z1)]
        iz = np.clip(np.round(q[:, 2] - z0).astype(int), 0, len(s.z) - 1); e = q[:, :2] - s.c[iz]
        rr = np.hypot(*e.T); it = (np.degrees(np.arctan2(-e[:, 0], e[:, 1])) / 3).round().astype(int) % len(T)
        np.maximum.at(N, (iz, it), rr + REC + LINER + CLR + 0.1)
        s.r = base.copy(); W = [6.0, 5.0]
        for _ in range(40):
            d_ = np.maximum(N - s.r, 0)
            if d_.max() < 0.05:
                break
            b = nd.gaussian_filter(nd.maximum_filter(d_, size=(9, 7), mode=("nearest", "wrap")), W, mode=("nearest", "wrap"))
            s.r += b * 0.8
        s.grow = s.r - base; s.short = float(np.maximum(N - s.r, 0).max())
        s.gz, s.gt = np.gradient(s.r, 1.0, np.radians(3.0))

    def __call__(s, X):
        z = X[2]; f = z - s.z[0]
        cx, cy = (np.interp(z, s.z, s.c[:, i]) for i in (0, 1))
        ex, ey = X[0] - cx, X[1] - cy; rho = np.hypot(ex, ey); th = np.degrees(np.arctan2(-ex, ey))
        g = lambda A: nd.map_coordinates(np.concatenate([A, A[:, :1]], 1), [np.clip(f, 0, len(s.z) - 1), (th % 360) / 3], order=1)
        r = g(s.r); D = (rho - r) / np.sqrt(1 + g(s.gz) ** 2 + (g(s.gt) / np.maximum(r, 5)) ** 2)
        return D, th


class Grid:
    def __init__(s, lo, hi, p):
        s.lo, s.p = np.array(lo, float), p
        s.ax = [np.arange(lo[i], hi[i] + p, p, np.float32) for i in range(3)]
        s.X = np.meshgrid(*s.ax, indexing="ij")

    def dist(s, meshes, cap=6.0):
        """Khoảng cách tới khung (0 bên trong), lưới thô 0,5 mm nội suy lại."""
        h = 0.5; n = [int((a[-1] - a[0]) / h) + 2 for a in s.ax]; M = np.zeros(n, bool)
        for m in meshes:
            v = m.voxelized(h).fill(); q = np.round((v.points - s.lo) / h).astype(int)
            k = ((q >= 0) & (q < n)).all(1); M[tuple(q[k].T)] = True
        D = nd.distance_transform_edt(~M).astype(np.float32) * h - h / 2
        return nd.map_coordinates(D, [(X - l) / h for X, l in zip(s.X, s.lo)], order=1, mode="nearest")

    def mesh(s, f, min_mm3=40.0):
        f = np.pad(np.nan_to_num(np.clip(f, -3, 3), nan=3.0), 1, constant_values=3.0)
        f = nd.gaussian_filter(f.astype(np.float32), 0.75)                 # khử răng cưa ở mép (≈ 0,2 mm)
        v, t, _, _ = measure.marching_cubes(f, 0.0, spacing=(s.p,) * 3)
        m = trimesh.Trimesh(v + s.lo - s.p, t[:, ::-1], process=True)
        if m.volume < 0:
            m.invert()
        b = [q for q in m.split(only_watertight=False) if abs(q.volume) > min_mm3]
        return trimesh.util.concatenate(b) if b else m, len(b)


def build(vp, pitch):
    F = pathlib.Path(vp)
    J = {j["name"]: Joint(j) for j in json.loads((F / "joints.json").read_text(encoding="utf-8"))["joints"]}
    E = {l: trimesh.load(F / "envelopes" / f"{l}.stl") for l in ("hipyoke_L", "thigh_L", "shin_L", "ankle_L", "foot_L")}
    # cột bắt giáp kiểu cũ chìa ra sau cổ chân (cách trục cổ chân < 24 mm): bỏ, thiết kế mới không dùng
    H = json.loads((F / "hardpoints.json").read_text(encoding="utf-8")); info0 = []
    for h in H:
        p_, n_ = np.array(h["pos"]), np.array(h["normal"])
        if h["link"] == "shin_L" and p_[2] < 58 and n_[1] < -0.5:
            cyl = trimesh.creation.cylinder(radius=4.2, segment=[p_ + n_ * 8, [p_[0], -10.6, p_[2]]], sections=48)
            E["shin_L"] = E["shin_L"].difference(cyl, engine="manifold"); info0.append((h["id"], cyl))
    S = {l: trimesh.sample.sample_surface(E[l], 80000, seed=0)[0] for l in E}
    con = trimesh.load(F / "concept.stl")
    slab = lambda lo, hi: trimesh.intersections.slice_mesh_plane(trimesh.intersections.slice_mesh_plane(
        con, [0, 0, 1], [0, 0, lo], cap=False), [-1, 0, 0], [-9.0, 0, 0], cap=False)
    HIP, KN, AN = J["hip_pitch_L"], J["knee_L"], J["ankle_pitch_L"]
    P, info = {}, dict(posts_removed=[i for i, _ in info0])
    info["slides"] = [dict(name="thigh_front_L_slide", parent="thigh_L", child="thigh_front_L", kind="S", axis=SLIDE.tolist(), pivot=KN.c.tolist(),
                           slide=dict(driver="knee_L", deg0=0.0, mm_per_deg=0.10, max_mm=float(SL_MM)))]
    info["_cyl"] = [c for _, c in info0]
    out = lambda name, link, col, g, f, mn=40.0: P.__setitem__(name, (link, col, *g.mesh(f, mn)))

    def halves(name, link, col, g, f, side, mn=40.0):
        """Tách trước/sau (side > 0 = trước) để ôm vào khung, khe 0,1 mm."""
        out(name + "_front", link, col, g, allof(f, 0.05 - side), mn); out(name + "_back", link, col, g, allof(f, 0.05 + side), mn)

    def ribs(th, z, R, step=2.6, depth=0.3):
        """Gân chéo nông trên lớp lót (gợi vân carbon, đủ to để in): độ lõm tại mỗi điểm."""
        u = np.where(th % 360 > 180, th % 360 - 360, th % 360) * np.pi / 180 * R
        return depth * (0.5 + 0.5 * np.clip(2.5 * np.cos(2 * np.pi * (u * 0.5 + z * 0.866) / step), -1, 1))

    # ================= hằng số khớp
    KW, KR = (-16.5, 21.5), 19.0                    # trống gối: khoảng w, bán kính
    AW, AR = (-15.0, 16.8), 15.2                    # trống cổ chân
    G_IN, G_OUT = KR + 0.6, KR + 6.5                # chụp gối
    HR = 22.4                                       # trống hông

    def ngon(y, z, R, n=10, off=0.0):
        """Đa giác đều n cạnh nội tiếp bán kính R (đỉnh chạm R nên vẫn nằm trong vùng quay)."""
        a_ = np.arctan2(z, y) - np.radians(off); k = 2 * np.pi / n
        return np.hypot(y, z) * np.cos((a_ % k) - k / 2) - R * np.cos(k / 2)

    def drum(g, jt, w0, w1, R, frame, slot, tongue_g, other, poly=False):
        """Trống tròn xoay kín hai đầu (khâu trên) có rãnh giữa cho càng khâu dưới + lưỡi che trong rãnh (khâu dưới)."""
        w, y, z, r = jt(g.X)
        body = allof(r - R if not poly else ngon(y, z, R), w0 - w, w - w1)
        inner = np.maximum.reduce([r - (R - 1.5) if not poly else ngon(y, z, R) + 1.5, w0 + 1.5 - w, w - (w1 - 1.5)])
        sl = allof(slot[0] - w, w - slot[1], sector(y, z, slot[2], slot[3]))
        dr = allof(body, -inner, -sl, CLR + 0.15 - frame)
        if tongue_g is None:
            return dr, None
        t = allof(r - (R - 1.95), (R - 3.3) - r, slot[0] - 1.4 - w, w - slot[1] - 1.4, sector(y, z, *tongue_g), CLR + 0.1 - other, CLR - frame)
        return dr, t

    # ================= ĐÙI
    qk = lambda p: np.hypot((p - KN.c) @ KN.f, (p - KN.c) @ KN.u); qa = lambda p: np.hypot((p - AN.c) @ AN.f, (p - AN.c) @ AN.u)
    need = S["thigh_L"][(qk(S["thigh_L"]) > 21) & (S["thigh_L"][:, 2] < 233)]
    seg = trimesh.load(F / "segments" / "thigh_L.stl")
    # đoạn concept đùi bị cắt chéo ở háng: lấy cả concept phía trái, z 150..238
    both = trimesh.util.concatenate([seg, trimesh.load(F / "segments" / "pelvis.stl")])
    both = trimesh.intersections.slice_mesh_plane(both, [-1, 0, 0], [-10.0, 0, 0], cap=False)
    L = Limb(both, 136, 238, need)
    info["thigh_grow_max"] = round(float(L.grow.max()), 1); info["thigh_short"] = round(L.short, 2)
    g = Grid((-78, -38, 128), (-6, 56, 246), pitch)
    D, th = L(g.X); fr = g.dist([E["thigh_L"]]); X = g.X
    kw, ky, kz, kr = KN(X); hw, hy, hz, hr = HIP(X)
    # vùng của đùi quanh gối: cung đồng tâm + mặt phẳng qua trục (phía sau tới φ = 142°)
    # mép sau đùi φt(r); mép sau bắp chân φs(r) = φt(r) + 93 → gập được 90° mà không chạm ở mọi bán kính
    RT = np.arange(0, 140, 1.0); FT = nd.gaussian_filter1d(np.interp(RT, [15, 20, 26, 33, 40, 50, 60, 75, 100, 120], [137, 137, 135, 141, 137, 132, 130, 140, 165, 178]), 3.0)
    fold = lambda r: np.interp(r, RT, FT)
    a43 = np.radians(44); front = -(kz * np.cos(a43) - ky * np.sin(a43))
    rear = np.where(ky > 6, -9.0, past(ky, kz, kr, fold)); kz_out = allof(KR + 0.7 - kr, front)
    D = smax(D, rear, 5.0)
    # đầu trên: mở về trước–trên cho cổ giá hông; hai bên ôm má khung bằng vấu tròn
    lat = allof(hr - 17.0, -56.4 - (-X[0]) if False else X[0] + 56.2); med = allof(hr - 14.5, -21.6 - X[0])
    top = smin(-sector(hy, hz, -6, 152), smin(lat, med), 1.5)
    cup = allof(hr - (HR + 0.6), X[0] + 22.6, -55.6 - X[0])         # khoang trống hông
    dom = allof(kz_out, top, -cup)
    skin = allof(D, -(D + SKIN), dom, CLR - fr)
    R = 27.0
    # các đường mép (θ°, z): trước = 0, ngoài = 90, sau = 180, trong = −90
    # Ba mảnh quanh đùi, ghép bằng đường gấp khúc. Mảnh trước rộng dần xuống dưới: khi trượt XUỐNG, vai của nó rời vai
    # mảnh bên nên khe mở đều ra, không cạnh nào vướng.
    FO = [(56, 250, 1), (56, 199, 1), (64, 190, 1), (64, 120, 1)]; FI = [(-32, 120, 1), (-32, 186, 1), (-25, 195, 1), (-25, 250, 1)]
    SEAM = [(112, 250, 1), (112, 204, 1), (124, 192, 1), (124, 164, 1), (131, 156, 1), (131, 120, 1)]
    FR = Poly(FO + FI, R, 0.8)
    A = Poly(FO[::-1] + SEAM, R, 0.8)
    SI = [(-98, 120, 1), (-104, 168), (-124, 184), (-155, 192), (-174, 212), (-188, 250, 1)]      # mép sau–trong lượn
    B = Poly(SEAM + [(a_ + 360, *b_) for a_, *b_ in SI], R, 0.8)
    C_ = Poly([(-32, 184, 1), (-32, 120, 1), (-98, 120, 1), (-104, 168), (-75, 178)], R)
    SL = Poly([(79, 219), (95, 219), (95, 185), (79, 185)], R, 3.0)
    A0, B0, C0, SL0 = (f(th, X[2]) for f in (A, B, C_, SL))
    cy = np.interp(X[2], L.z, L.c[:, 1]); vis = np.clip((np.abs(((th + 90 + 180) % 360) - 180) - 95) / 6, 0, 1)
    hub = allof(hr - 4.7, X[0] + 55.0, -57.4 - X[0])                       # hõm cho ụ ổ trục giá hông
    dl = dom
    for t in (0.34, 0.67, 1.0):                                            # chỗ mảnh trước trượt qua: lớp lót chừa ra
        q = [X[k] - SLIDE[k] * SL_MM * t for k in range(3)]; Dq, tq = L(q)
        dl = smax(dl, -allof(-(Dq + SKIN + 0.12), FR(tq, q[2]) + GAP - 0.25))
    halves("thigh_liner", "thigh_L", "C", g, allof(-hub, D + REC + ribs(th, X[2], 27.0) * (1 - vis) * np.clip((-dl - 2.0) / 3.0, 0, 1), dl, -(np.maximum(D + REC, dl) + LINER), CLR - fr), X[1] - cy, 150)
    gold = Poly([(-42, 192, 1), (-56, 186, 1), (-70, 150, 1), (-54, 150, 1), (-40, 174, 1)], R, 0.8)(th, X[2])
    ln = Poly([(69, 240, 1), (69, 180), (84, 168), (105, 178), (105, 240, 1)], R, 4.0)(th, X[2])     # đường chỉ quanh khe đèn
    groove = -np.maximum(np.abs(ln) - 0.35, -0.55 - D)
    out("thigh_outer", "thigh_L", "T", g, allof(skin, A0 + GAP, -SL0, groove))
    out("thigh_rear", "thigh_L", "T", g, allof(skin, B0 + GAP))
    F0 = FR(th, X[2]); frs = np.minimum.reduce([nd.map_coordinates(fr, [np.clip((X[k] + SLIDE[k] * SL_MM * t - g.lo[k]) / g.p, 0, fr.shape[k] - 1) for k in range(3)], order=1) for t in (0.5, 1.0)])
    vent = Poly([(8, 166, 1), (20, 176, 1), (32, 176, 1), (44, 166, 1), (38, 166, 1), (30, 172, 1), (22, 172, 1), (14, 166, 1)], R, 0.3)(th, X[2])
    out("thigh_front", "thigh_front_L", "T", g, allof(skin, F0 + GAP, CLR - frs, KR + 0.45 - KN([X[k] + SLIDE[k] * SL_MM for k in range(3)])[3], -np.maximum(vent, -0.6 - D)))
    out("thigh_inner", "thigh_L", "T", g, allof(skin, C0 + GAP, -(gold - GAP), GAP - F0, GAP - B0), 60)
    out("thigh_wedge", "thigh_L", "V", g, allof(D - 0.4, -(D + SKIN), dom, CLR - fr, gold + 0.1), 20)
    out("thigh_slot", "thigh_L", "C", g, allof(D + 0.45, -(D + SKIN), SL0 + 0.35, dom, CLR - fr), 20)

    # ================= GỐI
    g = Grid(KN.c - 29, KN.c + 29, min(pitch, 0.22)); w, y, z, r = KN(g.X)
    ft, fs = g.dist([E["thigh_L"]]), g.dist([E["shin_L"]])
    dr, _ = drum(g, KN, *KW, KR, ft, (-13.0, 17.5, 138, 300), None, fs, poly=True)     # cửa sau mở: chỗ càng ống chân đi qua
    halves("knee_drum", "thigh_L", "M", g, dr, y)
    # chụp gối: khối tròn xoay, dày thêm ở gờ giữa, viền khiên bo góc, quay ½ góc gối
    ph = np.degrees(np.arctan2(z, y)); mid = (KW[0] + KW[1]) / 2
    crown = G_OUT + 1.6 - 0.016 * (w - mid) ** 2 - 0.0016 * np.clip(np.abs(ph + 4) - 6, 0, None) ** 2
    sh = Poly([(-2, 18.3), (30, 17.0), (41, 10.0, 1), (41, -10.0, 1), (30, -17.0), (-2, -18.3), (-34, -15.0), (-49, -6.0, 1), (-49, 6.0, 1), (-34, 15.0)], KR + 3, 2.5)
    shd = sh(ph, w - mid); core = allof(r - (crown - 1.7), shd + 1.6)     # rỗng mặt trong: thành 1,7
    gr = -np.maximum(np.abs(shd + 3.4) - 0.35, (crown - 0.55) - r)
    guard = allof(r - crown, G_IN - r, shd, -core, gr)
    tabs = []
    # khâu giữa: hai má bát giác quay trên trục gối, có tay đỡ vòng ra trước giữ chụp gối
    for nm, s_, w_ in (("out", 1, KW[1]), ("in", -1, KW[0])):
        q = s_ * (w - w_) - 0.35                                            # khe 0,35 với trống
        oc = ngon(y, z, 18.6, 8, 22.5)
        arm = allof(np.abs(ph + 4) * np.pi / 180 * 20 - 8.0, r - (G_IN + 0.9), 8 - r)
        plate = allof(smin(oc, arm, 4.0), -q, q - 2.0)
        lip = allof(arm, G_IN + 0.0 - r, -(q + 5.5), q - 2.0)               # vành ôm dưới chụp gối
        tabs.append(allof(lip - 0.12, -(q + 6), q - 3))
        inset = allof(ngon(y, z, 13.2, 8, 22.5), 1.1 - q); bolt = allof(ngon(y, z, 5.2, 6), 1.1 - q)
        out(f"knee_side_{nm}", "kneecap_L", "M", g, allof(smin(plate, lip), -smax(inset, -bolt), -allof(r - 1.6, -9 - q)))
        out(f"knee_ring_{nm}", "kneecap_L", "V", g, allof(ngon(y, z, 12.9, 8, 22.5), -ngon(y, z, 9.4, 8, 22.5), 1.1 - q, q - 2.1), 5)

    out("knee_guard", "kneecap_L", "T", g, allof(guard, -tabs[0], -tabs[1]))   # ngàm của hai má cắm vào vành trong chụp gối

    # ================= ỐNG CHÂN
    need = S["shin_L"][(qk(S["shin_L"]) > 21) & (qa(S["shin_L"]) > 16.5)]
    L = Limb(slab(12, 170), 40, 140, need, scale=lambda z: 1 - 0.05 * np.exp(-((z - 105) / 22) ** 2))
    info["shin_grow_max"] = round(float(L.grow.max()), 1); info["shin_short"] = round(L.short, 2)
    g = Grid((-86, -44, 34), (-18, 48, 146), pitch); D, th = L(g.X); X = g.X; fr = g.dist([E["shin_L"]])
    kw, ky, kz, kr = KN(X); aw, ay, az, ar = AN(X)
    a52 = np.radians(-52); fr_ = kz * np.cos(a52) - ky * np.sin(a52)
    calf = np.where(ky > 6, -9.0, -past(ky, kz, kr, lambda r: fold(r) + 93))
    D = smax(D, calf, 9.0)
    neck = allof(KR - 1.6 - kr, -7.2 - kw, kw - 5.9, sector(ky, kz, -128, -66))                       # cổ lót chui vào rãnh trống gối, che càng ống chân
    dom = allof(smin(KR + 0.7 - kr, neck), fr_, AR + 0.7 - ar, sector(ay, az, 24, 163))
    cy = np.interp(X[2], L.z, L.c[:, 1])
    halves("shin_liner", "shin_L", "C", g, allof(D + REC, dom, -(np.maximum(D + REC, dom) + LINER), CLR - fr), X[1] - cy, 100)
    skin = allof(D, -(D + SKIN), dom, KR + 0.7 - kr, CLR - fr); R = 24.0
    # nẹp sau (carbon) hình lá, đường chia ngang lượn, đường chia trước/sau ở hai bên
    leaf = Poly([(180, 108, 1), (170, 92), (166, 72), (168, 50), (166, 30, 1), (194, 30, 1), (192, 50), (194, 72), (190, 92)], R, 1.0)(th, X[2])
    lz = 84 + 7.0 * np.cos(np.radians(th)) - 3.0 * np.cos(np.radians(2 * th))        # đường chia trên/dưới
    half = np.minimum(np.abs(th - 90), np.abs(th + 90)) * np.pi / 180 * R             # đường chia trước/sau
    front = np.where(np.abs(th) < 90, -half, half)
    up, dn = lz - X[2], X[2] - lz
    out("shin_front_upper", "shin_L", "T", g, allof(skin, front + GAP, up + GAP))
    bar = Poly([(-8, 74, 1), (8, 74, 1), (5.5, 52, 1), (-5.5, 52, 1)], R, 1.0)(th, X[2])
    out("shin_front_lower", "shin_L", "T", g, allof(skin, front + GAP, dn + GAP, -(bar - 0.3)))
    c2 = Poly([(124, 112), (148, 103), (163, 76), (160, 46), (120, 40), (102, 60), (102, 104)], R, 4.0)(th, X[2])
    out("shin_calf", "shin_L", "T", g, allof(skin, -front + GAP, -(leaf - GAP), -np.maximum(np.abs(c2) - 0.35, -0.55 - D)))
    out("shin_bar", "shin_L", "V", g, allof(D - 0.3, -(D + SKIN), bar, dom, CLR - fr), 5)

    # ================= CỔ CHÂN
    g = Grid(AN.c - 24, AN.c + 24, min(pitch, 0.22)); w, y, z, r = AN(g.X); fs, fa = g.dist([E["shin_L"]]), g.dist([E["ankle_L"]])
    dr, tg = drum(g, AN, *AW, AR, fs, (-11.8, 8.1, -196, 7), (-183, -6), fa)
    face = np.minimum(AW[1] - w, w - AW[0]); gro = np.minimum(np.abs(r - 11.8) - 0.45, np.abs(r - 7.2) - 0.4)
    dr = smax(dr, -np.maximum(gro, face - 0.7))
    halves("ankle_drum", "shin_L", "M", g, dr, y); out("ankle_tongue", "ankle_L", "M", g, tg)
    for nm, s, w_ in (("out", 1, AW[1]), ("in", -1, AW[0])):
        q = s * (w - w_); out(f"ankle_ring_{nm}", "shin_L", "V", g, allof(r - 11.2, 7.8 - r, -q, q - 1.0), 5)

    # ================= BÀN CHÂN: khối giày theo mặt cắt dọc y
    g = Grid((-98, -44, -6), (-36, 72, 52), pitch); X = g.X; Y, Z = X[1], X[2]
    ff, fa = g.dist([E["foot_L"]]), g.dist([E["ankle_L"]])
    ys = np.array([-37, -30, -20, -5, 10, 25, 40, 52, 60, 64.])
    ip = lambda v: np.interp(Y, np.linspace(-37, 64, 200), nd.gaussian_filter1d(np.interp(np.linspace(-37, 64, 200), ys, v), 9, mode="nearest"))
    xl = ip([-90, -91, -91, -91, -90, -87, -83, -79, -75, -73]); xm = ip([-47, -45, -43.5, -43, -42.5, -42, -42, -44, -47, -49])
    zt = ip([42, 43, 45, 45, 37.5, 29.5, 24.5, 21, 18.5, 17])
    cx, hx = (xl + xm) / 2, (xm - xl) / 2; zb = -2.2
    yn = np.where(Y > 10, (Y - 10) / 54.5, (10 - Y) / 47.0); pw = np.where(Y > 10, 2.6, 5.0)
    plan = ((np.abs((X[0] - cx) / hx) ** 2.6 + yn ** pw) ** (1 / 2.6) - 1) * 18          # đường bao đế
    # thân giày: đường bao trên thu vào theo chiều cao (bên ngoài thu nhiều hơn, vai tròn), nóc theo zt(y)
    t = np.clip((Z - 7) / 38, 0, 1); xl2, xm2 = xl + 12 * t ** 1.15, xm - 1.5 * t
    c2, h2 = (xl2 + xm2) / 2, (xm2 - xl2) / 2; yn2 = np.where(Y > 10, (Y - 10) / 52.5, (10 - Y) / (46.8 - 1.5 * t))
    side = ((np.abs((X[0] - c2) / h2) ** 2.6 + yn2 ** pw) ** (1 / 2.6) - 1) * 18
    roof = (Z - (zt - 0.012 * (X[0] - (c2 + 2)) ** 2)) * 0.88
    body = allof(smax(side, roof, 12.0) + 1.0, zb - Z)
    aw, ay, az, ar = AN(X)
    dom = allof(AR + 0.7 - ar, sector(ay, az, -169, -25))                  # cổ giày: cung tròn quanh cổ chân + hai mặt phẳng
    sg = lambda v: 1 / (1 + np.exp(-v))
    SZ = 5.5 + 5.2 * sg((21 - Y) / 5) * sg((-64 - X[0]) / 4)                 # mép đế: lượn lên ở gót ngoài để bọc giá servo
    f_in = np.minimum(ff, fa)
    out("foot_sole", "foot_L", "M", g, allof(plan - 0.6, zb - Z, Z - SZ + GAP, -np.maximum(body + SKIN - 0.05, zb + 1.6 - Z), CLR - f_in), 60)
    skin = allof(body, -(body + SKIN), dom, SZ + GAP - Z, CLR - f_in)
    s1 = Y - (40 - 0.25 * (Z - 10) - 0.010 * (X[0] - cx) ** 2)              # đường mũi giày
    s2 = Y - (17 - 0.45 * (Z - 20) - 0.004 * (X[0] - cx) ** 2)              # đường mu/gót
    band = 2.6
    halves("foot_liner", "foot_L", "C", g, allof(body + REC, dom, -(np.maximum(body + REC, dom) + LINER), 4 - Z, CLR - f_in), s2, 60)
    out("foot_toe", "foot_L", "T", g, allof(skin, -s1 + band))
    out("foot_instep", "foot_L", "T", g, allof(skin, s1 + GAP - 0.2, -s2 + band))
    out("foot_heel", "foot_L", "T", g, allof(skin, s2 + GAP - 0.2))
    out("foot_strap", "foot_L", "V", g, allof(body + 0.4, -(body + SKIN), dom, SZ + GAP - Z, CLR - f_in, s1 - band + 0.35, -s1 + 0.6), 10)

    # ================= TRỐNG HÔNG (khâu giá hông)
    g = Grid(np.array([-60, HIP.c[1] - 26, HIP.c[2] - 26]), np.array([-18, HIP.c[1] + 26, HIP.c[2] + 26]), pitch)
    w, y, z, r = HIP(g.X); x = g.X[0]; fh = g.dist([E["hipyoke_L"]]); fth = g.dist([E["thigh_L"]])
    out("hip_drum", "hipyoke_L", "M", g, allof(r - HR, HR - 1.3 - r, x + 23.4, -54.8 - x, sector(y, z, 23, 166), CLR - fh))
    return P, info


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--vp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--pitch", type=float, default=0.4); a = ap.parse_args()
    o = pathlib.Path(a.out); o.mkdir(parents=True, exist_ok=True)
    for f in o.glob("*.stl"):
        f.unlink()
    P, info = build(a.vp, a.pitch); man = {}
    fc = o / "frame_changes"; fc.mkdir(exist_ok=True)                      # bản khung in đã bỏ cột cũ
    lk = trimesh.load(pathlib.Path(a.vp) / "links" / "shin_L.stl")
    for c in info.pop("_cyl"):
        lk = lk.difference(c, engine="manifold")
    lk.export(fc / "shin_L.stl")
    for n, (link, col, m, nb) in P.items():
        m.export(o / f"{n}.stl")
        man[n] = dict(link=link, color=col, bodies=nb, watertight=bool(m.is_watertight), volume_cm3=round(m.volume / 1000, 2),
                      size=[round(float(v), 1) for v in m.extents])
        print(f"{n:18s} {link:10s} {col} khối {nb} kín {m.is_watertight} {m.volume/1000:6.2f} cm³ {man[n]['size']}")
    (o / "modules.json").write_text(json.dumps(dict(info=info, modules=man), indent=1, ensure_ascii=False), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()

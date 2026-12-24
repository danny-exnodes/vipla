"""Lấp lỗ vít trên hình: chép lưới các khối có lỗ vít, gắn thêm nắp che miệng lỗ. Chỉ dùng cho video đang ẩn vít, không phải thay đổi thiết kế: STL, docs/R&D và npz gốc giữ nguyên.

    "$VIPLA_PY" docs/vipla/tools/legs/fill_holes.py [khối ...]      → env/cache/legs4/filled/ (không vào git)

Trục lỗ lấy từ chính khối vít (trục đối xứng quay). Dọc mỗi trục, cả hai phía, quét tia song song trục để tìm mặt ngoài quanh miệng lỗ, rồi đặt nắp theo đúng độ cao mặt đó.
Lỗ mà chốt, trục, tay quay hay thân servo thật sự nằm trong thì để nguyên; hốc lục giác trên trụ khung là ổ chốt giáp nên cũng để nguyên."""
import json
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402

CACHE = P.ROOT / "env/cache/legs4"
OUT = CACHE / "filled"
NT, DR, RMAX = 96, 0.05, 4.2                                         # số tia một vòng, bước bán kính, bán kính quét (mm)
TH = np.arange(NT) * 2 * np.pi / NT + 0.0123                         # lệch nhẹ để tia không trúng cạnh lưới
RR = np.arange(0.05, RMAX, DR)
REACH = 5.0                                                          # tìm miệng lỗ xa hơn hai đầu vít chừng này
R_LID = 3.1                                                          # miệng lỗ vít rộng nhất (chỗ đầu vít), kể cả vát
UP, DOWN = 0.004, 0.002                                              # nắp cao hơn mặt 4 µm, mép chìm 2 µm: không nhấp nháy với mặt gốc, dốc mép chừng 1,5° nên không thành viền
LAP = np.arange(0, 0.23, 0.055)                                      # nắp trùm ra ngoài miệng lỗ tới 0,22 mm
# chỗ nắp tròn chưa đủ: (khối, vít mốc, phía miệng theo trục thế giới gần trục vít nhất) → ô x0 x1 y0 y1 quanh vít theo frame(), hoặc None = cả mặt phẳng tròn
PATCH = {("servo_clamp_mid", "screw_clamp_3", -1): (-6.1, 2.4, -2.15, 2.3),         # hốc đầu vít khoét cung tròn vào bậc cao 1,2 mm: đắp lại bậc thẳng, trùm cả miệng vít 4
         ("knee_horn", "screw_horn", 1): None,                                      # mặt kim loại phẳng: một đĩa liền, một pháp tuyến, thay chín nắp
         ("ankle_horn_upper", "screw_horn_upper", 1): None,                         # moay ơ kim loại hai servo cổ chân, mặt nhìn ra trước
         ("ankle_horn_lower", "screw_horn_lower", 1): None,
         ("thigh_bone", "hip_mid", -1): None,                                       # mặt bích hông, hai mặt: bốn lỗ vít và lỗ giữa chung một đĩa
         ("thigh_bone", "hip_mid", 1): None}
LOG = "-v" in sys.argv


class Mesh:
    def __init__(s, f):
        d = np.load(f)
        s.d = {k: d[k] for k in d.files}
        s.v, s.t = s.d["v"].astype(float), s.d["t"]
        s.lo, s.hi = s.v.min(0), s.v.max(0)

    def near(s, c, a, z0, z1, r):
        """Hộp bao có gần đoạn trục không."""
        q = c + np.linspace(z0, z1, 40)[:, None] * a
        return bool(((q > s.lo - r) & (q < s.hi + r)).all(1).any())


def axis(v, t):
    """Tâm, trục đối xứng quay và hai đầu của một vít."""
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    w = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    m = ((a + b + c) / 4 * w[:, None]).sum(0) / w.sum()
    a, b, c = a - m, b - m, c - m
    w = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    s = a + b + c
    C = sum(np.einsum("i,ij,ik->jk", w, x, x) for x in (a, b, c, s)) / 20
    e, E = np.linalg.eigh(C)
    x = E[:, 0 if e[1] - e[0] > e[2] - e[1] else 2]
    z = (v - m) @ x
    return m, x, float(z.min()), float(z.max())


def frame(a):
    x = np.cross(a, [0, 0, 1.0] if abs(a[2]) < 0.9 else [0, 1.0, 0])
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(a, x), a])


def cast(m, F, c, Q):
    """Tia song song F[2] qua các điểm Q (n,2) quanh c. Trả về (tia, z, hướng mặt, tam giác) của mọi chỗ cắt."""
    v = (m.v - c) @ F.T
    q = v[m.t]
    r = np.abs(Q).max() + 1e-6
    k = np.flatnonzero((q[..., :2].min(1) < r).all(1) & (q[..., :2].max(1) > -r).all(1))
    q = q[k]
    A, B, C = q[:, 0], q[:, 1], q[:, 2]
    det = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1])
    ok = np.abs(det) > 1e-10
    A, B, C, det, k = A[ok], B[ok], C[ok], det[ok], k[ok]
    lo, hi = np.minimum(np.minimum(A, B), C)[:, :2], np.maximum(np.maximum(A, B), C)[:, :2]
    out = []
    for i in range(0, len(Q), 256):
        p = Q[i:i + 256]
        I, J = np.nonzero(((p[:, None] >= lo) & (p[:, None] <= hi)).all(2))
        d = p[I] - A[J, :2]
        e1, e2 = B[J] - A[J], C[J] - A[J]
        u = (d[:, 0] * e2[:, 1] - e2[:, 0] * d[:, 1]) / det[J]
        w = (e1[:, 0] * d[:, 1] - d[:, 0] * e1[:, 1]) / det[J]
        h = (u >= 0) & (w >= 0) & (u + w <= 1)
        out.append(np.c_[I[h] + i, (A[J, 2] + u * e1[:, 2] + w * e2[:, 2])[h], np.sign(det[J])[h], k[J][h]])
    return np.concatenate(out) if out else np.zeros((0, 4))


def inside(m, F, c, Q, Z):
    """Điểm (Q, Z) có nằm trong khối không: tổng hướng mặt phía trên."""
    h = cast(m, F, c, Q)
    n = np.zeros((len(Q), len(Z)))
    np.add.at(n, h[:, 0].astype(int), h[:, 2:3] * (h[:, 1:2] > Z[None]))
    return n > 0.5


RING = np.stack([np.outer(RR, np.cos(TH)), np.outer(RR, np.sin(TH))], -1)          # (r, θ, 2)


def mouths(m, F, c, z0, z1):
    """Các miệng lỗ nhìn từ phía +F[2]: [dict(R, K = hệ số mặt chuẩn bậc hai, good = phần vành liền mặt, err)]."""
    h = cast(m, F, c, RING.reshape(-1, 2))
    h = h[(h[:, 2] > 0) & (h[:, 1] > z0 - REACH) & (h[:, 1] < z1 + REACH)]
    if not len(h):
        return []
    h = h[np.argsort(h[:, 0], kind="stable")]
    ray = h[:, 0].astype(int)
    slot = np.arange(len(h)) - np.searchsorted(ray, ray)
    TOP = np.full((len(RR) * NT, slot.max() + 1), 1e3)                # mọi mặt ngửa trên mỗi tia
    TOP[ray, slot] = h[:, 1]
    TOP = TOP.reshape(len(RR), NT, -1)
    i0, i1, n3 = int(0.6 / DR), int(R_LID / DR), int(0.3 / DR)
    I, J, K = np.argwhere(TOP[i0:i1, ::NT // 2] < 900).T
    if not len(I):
        return []
    I, J = I + i0, J * (NT // 2)

    def step(i, j, last, tol):
        x = TOP[i, j]
        k = np.abs(x - last[:, None]).argmin(1)
        x = x[np.arange(len(x)), k]
        return np.where(np.abs(x - last) < tol, x, np.nan)
    Z = np.full((len(I), n3 + 1, NT), np.nan)                         # mỗi hàng: một mặt, lần theo góc rồi lần ra ngoài
    last = TOP[I, J, K]
    for q in range(NT):
        j = (J + q) % NT
        x = step(I, j, last, 0.2)
        Z[np.arange(len(I)), 0, j] = x
        last = np.where(np.isfinite(x), x, last)
    for n in range(1, n3 + 1):
        for j in range(NT):
            Z[:, n, j] = step(I + n, j, np.nan_to_num(Z[:, n - 1, j], nan=-1e3), 0.12)
    with np.errstate(invalid="ignore"):
        bend, slope = np.abs(Z[:, n3] - 2 * Z[:, n3 // 2] + Z[:, 0]), np.abs(Z[:, n3] - Z[:, 0])
        good = (bend < 0.03) & (slope < 0.14)
        flat = ((bend < 0.012) & good).mean(1)
        level = np.nanmean(np.where(good, Z[:, 0], np.nan), 1)
    share = good.mean(1)
    found = []
    for q in np.argsort(I, kind="stable"):
        if share[q] < 0.6:                                             # miệng lỗ sát mép hoặc sát vách chỉ có hơn nửa vành là phẳng
            continue
        z = np.nanmean(Z[q, 0])
        if any(abs(z - f["z"]) < 0.35 for f in found):
            continue
        k = np.flatnonzero((I >= I[q]) & (I <= I[q] + 8) & (np.abs(level - z) < 0.2))
        if share[q] < 0.8 and flat[k].max() < 0.8:
            k = k[I[k] <= I[q] + 2]                                    # sát vách: nới nữa thì chạm vách
        q = max(k, key=lambda k: (min(flat[k], 0.97), -I[k]))          # nới bán kính tối đa 0,4 mm cho qua phần mép bo
        r = RR[I[q]:I[q] + n3 + 1, None]
        X, Y, W = (r * np.cos(TH)).ravel(), (r * np.sin(TH)).ravel(), Z[q].ravel()
        use = (np.isfinite(Z[q]) & good[q]).ravel()
        B = np.stack([np.ones_like(X), X, Y, X * X, X * Y, Y * Y], 1)
        for _ in range(4):                                             # mặt chuẩn khớp với vành [R, R + 0,3], bỏ điểm lệch
            w = 0.1 * np.sqrt(use.sum())                               # ghìm độ cong đều: vành hẹp không đủ để đoán độ vồng ở giữa
            C = np.linalg.lstsq(np.vstack([B[use], [0, 0, 0, w, 0, w]]), np.r_[W[use], 0], rcond=None)[0]
            e = np.abs(B @ C - W)
            use = np.nan_to_num(e, nan=9) < max(0.02, 2.5 * np.median(e[use]))
        f = dict(R=RR[I[q]], z=z, K=C, good=flat[q], err=float(np.median(e[use])))
        found.append(f)
        f["kin"] = (np.abs(TOP[:6, ::8] - C[0]).min(2) < 0.12).mean() > 0.3        # giữa đã kín
        p = np.array([[f["R"] * k * np.cos(t), f["R"] * k * np.sin(t)] for k in (0.2, 0.4, 0.6, 0.8) for t in TH[::12]])
        g = np.stack([(f["R"] + 0.15) * np.cos(TH[::4]), (f["R"] + 0.15) * np.sin(TH[::4])], 1)
        f["kin"] |= inside(m, F, c, g, np.array([C[0] - 0.3])).mean() < 0.75       # dưới vành phải là nhựa: loại rãnh, khe
        f["kin"] |= inside(m, F, c, p, np.array([C[0] + 0.12])).mean() > 0.1       # có vấu nhô lên giữa miệng: không phải lỗ
        if C[0] > z1:
            f["kin"] |= bool(inside(m, F, c, np.array([[0.01, 0.01]]), np.linspace(z1, C[0] - 0.05, 40)).any())      # giữa miệng và vít có nhựa: không thông tới vít
    return [f for f in found if not f["kin"]]


def lid(m, F, c, f):
    """Lưới nắp: vành theo mặt thật quanh miệng lỗ, giữa là mặt trơn (mặt chuẩn + phần lệch vành tắt dần vào tâm)."""
    K = f["K"]
    base = lambda x, y: K[0] + K[1] * x + K[2] * y + K[3] * x * x + K[4] * x * y + K[5] * y * y
    u = np.stack([np.cos(TH), np.sin(TH)], 1)
    h = cast(m, F, c, ((f["R"] + LAP)[:, None, None] * u).reshape(-1, 2))
    h = h[h[:, 2] > 0]
    ray = h[:, 0].astype(int)
    e = h[:, 1] - base(*((f["R"] + LAP[ray // NT])[:, None] * u[ray % NT]).T)
    R, res, tri = np.full(NT, f["R"]), np.zeros(NT), np.full(NT, -1)
    for j in range(NT):
        for n in range(len(LAP)):
            k = np.flatnonzero(ray == n * NT + j)
            k = k[np.abs(e[k] - (res[j] if n else 0)) < (0.03 if n else 0.3)]                # góc nào mặt cong hoặc hết sớm thì trùm ít lại
            if not len(k):
                break
            k = k[np.abs(e[k] - res[j]).argmin()]
            R[j], res[j], tri[j] = f["R"] + LAP[n], e[k], h[k, 3]
    for j in np.flatnonzero((R < np.roll(R, 1)) & (R < np.roll(R, -1))):              # một tia trượt đúng cạnh lưới: lấy theo hai tia bên, không để khe
        a, b = j - 1, (j + 1) % NT
        R[j], res[j] = min(R[a], R[b]), (res[a] + res[b]) / 2
    q = R[:, None] * u
    C = np.fft.rfft(res) / NT
    C[1:] *= 2
    C[13:] = 0
    wave = lambda s: sum((C[k] * np.exp(1j * k * (TH - TH[0]))).real * s ** k for k in range(13))
    S = [0.95, 0.8, 0.6, 0.4, 0.2]
    mid = C[0].real
    if np.abs(res - np.roll(res, 3)).max() > 0.12:                 # miệng lỗ cắt ngang bậc hoặc mép bo: kéo tiết diện vành thẳng qua lỗ, theo hướng hai bên vành khớp nhau nhất
        i = np.arange(NT // 2 + 1)
        p = min(range(NT), key=lambda p: np.abs(res[(p + i) % NT] - res[(p - i) % NT]).mean())
        prof = (res[(p + i) % NT] + res[(p - i) % NT]) / 2
        cut = lambda t: np.interp(np.arccos(np.clip(t, -1, 1)), i * 2 * np.pi / NT, prof)
        wave = lambda s: cut(s * np.cos(TH - TH[p]))
        S, mid = np.r_[0.97, np.arange(0.9, 0.05, -0.1)], float(cut(0))
    V = [np.c_[q, base(*q.T) + res - DOWN]]
    for s in S:
        x, y = (s * f["R"] * u).T
        V.append(np.stack([x, y, base(x, y) + wave(s) + UP], 1))
    V = np.vstack(V + [[[0, 0, K[0] + mid + UP]]])
    j, T = np.arange(NT), []
    j1 = (j + 1) % NT
    N = len(V) // NT
    for n in range(N - 1):
        a, b = n * NT, (n + 1) * NT
        T += [np.stack([a + j, a + j1, b + j1], 1), np.stack([a + j, b + j1, b + j], 1)]
    a = (N - 1) * NT
    T.append(np.stack([a + j, a + j1, np.full(NT, len(V) - 1)], 1))
    ok = tri[tri >= 0]
    lab = np.bincount(m.d["lab"][ok]).argmax() if len(ok) else 0
    return V @ F + c, np.vstack(T), int(lab), float((tri >= 0).mean())


def level(m, F, c, Q, z, tol):
    """Độ cao mặt ngửa gần z nhất dưới mỗi điểm Q (nan nếu lệch quá tol)."""
    h = cast(m, F, c, Q)
    h = h[h[:, 2] > 0]
    h = h[np.argsort(-np.abs(h[:, 1] - z), kind="stable")]
    Z = np.full(len(Q), np.nan)
    Z[h[:, 0].astype(int)] = h[:, 1]
    return np.where(np.abs(Z - z) < tol, Z, np.nan)


def patch(m, F, c, z, box):
    """Tấm đắp trên ô chữ nhật: bốn mép theo mặt thật, giữa nội suy Coons nên bậc chạy thẳng qua chỗ bị khoét. Trả về (V, T)."""
    from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter
    x0, x1, y0, y1 = box
    nx, ny = int((x1 - x0) / 0.08) + 1, int((y1 - y0) / 0.08) + 1
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    Z = level(m, F, c, np.c_[X.ravel(), Y.ravel()] + 1e-5, z + 0.6, 0.9).reshape(ny, nx)
    a, b, l, r = Z[0], Z[-1], Z[:, 0], Z[:, -1]
    if not all(np.isfinite(e).all() for e in (a, b, l, r)):
        raise SystemExit("mép tấm đắp không nằm trên mặt khối")
    u, w = np.linspace(0, 1, nx)[None], np.linspace(0, 1, ny)[:, None]
    coons = lambda a, b, l, r: (1 - w) * a + w * b + (1 - u) * l[:, None] + u * r[:, None] - (1 - w) * ((1 - u) * a[0] + u * a[-1]) - w * ((1 - u) * b[0] + u * b[-1])
    e = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y))
    k = np.interp(e, [0, 0.5], [0, 1])                                  # sát mép theo đúng mặt thật, vào trong dùng mép đã làm trơn: nhiễu lưới ở mép không kéo thành sọc
    C = (1 - k) * coons(a, b, l, r) + k * coons(*(gaussian_filter1d(x, q, mode="nearest") for x, q in ((a, 2.5), (b, 2.5), (l, 8), (r, 8))))
    C += k * gaussian_filter(maximum_filter(np.nan_to_num(np.maximum(Z - C, 0)) * (k > 0.3), 9), 2.5)       # mặt gốc còn nhô lên chỗ nào thì nâng êm chỗ đó
    C += np.interp(e, [0, 0.25], [-DOWN, UP])
    if LOG:
        print(f"tấm đắp {nx}x{ny}: mặt gốc nhô qua nhiều nhất {np.nanmax(Z - C):.3f} mm, đắp dày nhất {np.nanmax(C - Z):.3f} mm", flush=True)
    i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)).ravel()
    return np.c_[X.ravel(), Y.ravel(), C.ravel()] @ F + c, np.vstack([np.c_[i, i + 1, i + nx + 1], np.c_[i, i + nx + 1, i + nx]])


def disc(m, F, c, z):
    """Đĩa phẳng trùm cả mặt tròn, rộng tới chỗ bắt đầu bo mép. Trả về (V, T, bán kính)."""
    R = np.arange(0.5, 20, 0.05)
    u = np.stack([np.cos(TH), np.sin(TH)], 1)
    P = (R[:, None, None] * u).reshape(-1, 2)
    Z = level(m, F, c, P, z, 0.3)
    B = np.c_[np.ones(len(P)), P]
    use = np.isfinite(Z) & (np.abs(Z - z) < 0.03)
    for _ in range(4):
        K = np.linalg.lstsq(B[use], Z[use], rcond=None)[0]
        d = Z - B @ K
        use = np.abs(d) < 0.01
    ok = (np.abs(d) < 0.01).reshape(len(R), NT)
    n = np.flatnonzero(ok.mean(1) > 0.97).max()                         # vành ngoài cùng còn phẳng
    up = UP + max(0, np.nanpercentile(d[use], 99.5))
    V = np.r_[[[0, 0, K[0] + up]], np.c_[R[n] * u, K[0] + R[n] * u @ K[1:] + up]]
    if LOG:
        print(f"đĩa phẳng bán kính {R[n]:.2f} mm, cao hơn mặt {up:.3f} mm", flush=True)
    j = np.arange(NT)
    return V @ F + c, np.c_[np.zeros(NT, int), 1 + j, 1 + (j + 1) % NT], R[n]


def main():
    PT = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))["parts"]
    FX = json.loads((CACHE / "fix/fix.json").read_text(encoding="utf-8"))["parts"]
    M = {n: Mesh(CACHE / f"{n}.npz") for n in PT}
    MF = {n: Mesh(CACHE / f"fix/{n}.npz") for n in FX}
    AX = {n: axis(M[n].v, M[n].t) for n in PT if PT[n]["group"] == "V"}
    # lỗ vít không có vít trong chân: bảy lỗ M2 còn lại trên tay quay gối, lỗ luồn đầu vít giữa mặt bích hông
    c, a, z0, z1 = AX["screw_horn"]
    l, _, y0, y1 = AX["screw_link"]
    d = l - c - a * ((l - c) @ a)
    for k in range(1, 8):
        w = k * np.pi / 4
        AX[f"horn_{k}"] = (c + a * ((l - c) @ a) + d * np.cos(w) + np.cross(a, d) * np.sin(w), a, y0, y1)
    H = [AX[f"screw_hip_{k}"] for k in range(1, 5)]
    AX["hip_mid"] = (np.mean([h[0] for h in H], 0), H[0][1], H[0][2], H[0][3])
    want = [x for x in sys.argv[1:] if not x.startswith("-")]
    done = {}
    for pre, S in (("", M), ("fix/", MF)):
        G = PT if not pre else FX
        W = dict(M, **MF) if pre else M                                # lắp ráp mẫu trước: khối mẫu trước thay khối cùng tên
        body = {n: x for n, x in W.items() if (FX if pre and n in FX else PT)[n]["group"] not in "VB"}
        for n, m in S.items():
            if G[n]["group"] in "VB" or want and pre + n not in want:
                continue
            L = []
            for ax, (c, a, z0, z1) in AX.items():
                if not m.near(c, a, z0 - REACH, z1 + REACH, 0.5) or ax.startswith("horn_") and n != "knee_horn" or ax == "hip_mid" and n != "thigh_bone":
                    continue
                for s in (1, -1):
                    F = frame(a * s)
                    b0, b1 = (z0, z1) if s > 0 else (-z1, -z0)
                    for f in mouths(m, F, c, b0, b1):
                        r = f["R"] - 0.3
                        Q = np.array([[r * k * np.cos(t), r * k * np.sin(t)] for k in (0.05, 0.45, 0.8) for t in np.arange(8) * np.pi / 4 + 0.1])
                        Z = f["K"][0] - np.array([0.1, 0.4, 0.8, 1.3])
                        who = {o: round(float(x), 2) for o, y in body.items() if o != n and y.near(c, a * s, f["K"][0] - 2, f["K"][0], 1) and (x := inside(y, F, c, Q, Z).mean()) > 0.08}
                        V, T, lab, cov = lid(m, F, c, f)
                        if LOG:
                            print(f"{pre + n:22s} {ax:24s} {s:+d} z {f['K'][0]:6.2f} [{b0:.1f} {b1:.1f}] R {f['R']:.2f} tốt {f['good']:.2f} lệch {f['err']:.3f} vành {cov:.2f} {'để hở: ' + str(who) if who else '' if cov > 0.75 else 'bỏ: vành hụt'}", flush=True)
                        if not who and cov > 0.75:                     # vành hụt quá một phần tư: không phải miệng lỗ
                            L.append((V, T, lab))
            for (o, ax, side), box in PATCH.items():
                if o != n:
                    continue
                c, a, z0, z1 = AX[ax]
                F = frame(a * side * np.sign(a[np.abs(a).argmax()]))
                near = [((V - c) @ F.T, T[-1], q) for q, (V, T, _) in enumerate(L)]
                near = [(V[-1], q) for V, t, q in near if np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]])[2] > 0]      # tâm các nắp cùng phía
                z = next(p[2] for p, q in near if np.hypot(*p[:2]) < 0.3)                       # nắp của chính vít mốc
                V, T, r = disc(m, F, c, z) if box is None else (*patch(m, F, c, z, box), 0)
                gone = [q for p, q in near if abs(p[2] - z) < 0.1 and (np.hypot(*p[:2]) < r if box is None else box[0] < p[0] < box[1] and box[2] < p[1] < box[3])]
                lab = L[gone[0]][2]
                L = [x for q, x in enumerate(L) if q not in gone] + [(V, T, lab)]
                if LOG:
                    print(f"{pre + n}: tấm đắp ở {ax} thay {len(gone)} nắp", flush=True)
            if not L:
                (OUT / f"{pre}{n}.npz").unlink(missing_ok=True)
                continue
            x = dict(m.d)
            v, t, lab = [x["v"]], [x["t"]], [x["lab"]]
            k = len(x["v"])
            for V, T, g in L:
                v.append(V.astype(x["v"].dtype))
                t.append((T + k).astype(x["t"].dtype))
                lab.append(np.full(len(T), g, x["lab"].dtype))
                k += len(V)
            if "uv" in x:
                from scipy.spatial import cKDTree
                x["uv"] = np.concatenate([x["uv"], x["uv"][cKDTree(x["v"]).query(np.concatenate(v[1:]))[1]]])
            x["v"], x["t"], x["lab"] = np.concatenate(v), np.concatenate(t), np.concatenate(lab)
            f = OUT / f"{pre}{n}.npz"
            f.parent.mkdir(parents=True, exist_ok=True)
            np.savez(f, **x)
            done[pre + n] = len(L)
    OUT.mkdir(parents=True, exist_ok=True)
    js = OUT / "filled.json"
    old = json.loads(js.read_text(encoding="utf-8")) if want and js.exists() else {}
    js.write_text(json.dumps({**{k: v for k, v in old.items() if k not in want}, **done}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(sum(done.values()), "nắp trên", len(done), "khối:", done)


if __name__ == "__main__":
    main()

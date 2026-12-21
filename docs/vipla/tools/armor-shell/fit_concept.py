"""Đặt khối 3D của concept (mesh từ ảnh, ví dụ Hunyuan3D) lên khung: đặc hoá, chia vùng cơ thể, nắn từng chi theo trục
chi của khung, nối lại thành một khối "concept trên khung", rồi chia khối đó theo khâu để làm mặt ngoài của vỏ giáp.

    python fit_concept.py --frame <frames/VPI> --mesh <concept.glb> --out <thư mục> [--pitch 0.5] [--height 468]

Ra trong <out>:
    concept_on_frame.stl      khối concept đã nắn lên khung (toạ độ lắp ráp)
    outer/<khâu>.stl          phần khối đó thuộc về từng khâu (mặt ngoài vỏ giáp của khâu)
    fit.json                  mốc đo trên concept, phép biến đổi từng vùng, thể tích

Cách nắn (concept đứng thẳng, nhìn về +Y sau khi xoay):
  1. Đặc hoá: voxel bề mặt, lấp lỗ theo lát trên cả 3 trục rồi lấy đa số (lưới AI thường hở).
  2. Mốc: đáy háng (chân tách nhau), nách (tay tách thân), cổ (thân hẹp nhất phía trên), đáy bàn tay.
  3. Vùng: đầu, thân, tay phải/trái (gồm ngà), chân phải/trái.
  4. Mỗi chi: dựng trục (khớp đường thẳng qua tâm các lát), xoay cho trùng trục chi của khung (qua tâm bao các khâu),
     co giãn dọc trục cho bằng chiều dài chi của khung, đặt đầu chi vào đầu chi của khung. Thân + đầu: nắn theo chiều cao
     (háng → háng khung, cổ → cổ khung). Không co giãn ngang: giữ nguyên độ dày và dáng của concept."""
import argparse, json, os, sys
import numpy as np
import trimesh
import manifold3d as m3
import scipy.ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_shell as S


def load_concept(path, height):
    g = trimesh.load(path)
    g = g.to_geometry() if hasattr(g, "to_geometry") else g
    v = g.vertices
    v = np.c_[-v[:, 0], v[:, 2], v[:, 1]]                         # glTF Y-up → Z-up, quay 180° quanh Z: nhìn về +Y
    m = trimesh.Trimesh(v, g.faces, process=True)
    s = height / (m.bounds[1, 2] - m.bounds[0, 2]); m.apply_scale(s)
    m.apply_translation([-(m.bounds[0, 0] + m.bounds[1, 0]) / 2, -(m.bounds[0, 1] + m.bounds[1, 1]) / 2, -m.bounds[0, 2]])
    return m


def solidify(m, pitch):
    V = m.voxelized(pitch); S0 = nd.binary_dilation(V.matrix)
    lo = np.asarray(V.transform[:3, 3], float)
    def fill_axis(A, ax):
        out = np.zeros_like(A)
        for k in range(A.shape[ax]):
            idx = [slice(None)] * 3; idx[ax] = k
            out[tuple(idx)] = nd.binary_fill_holes(A[tuple(idx)])
        return out
    fz, fy, fx = fill_axis(S0, 2), fill_axis(S0, 1), fill_axis(S0, 0)
    A = ((fz & fy) | (fz & fx) | (fx & fy)) | S0
    A = nd.binary_erosion(A)                                       # bù lớp nở thêm ở bước đầu
    return A, lo


def comps(sl, min_px):
    lab, n = nd.label(sl)
    out = []
    for i in range(1, n + 1):
        msk = lab == i
        if msk.sum() >= min_px:
            out.append(msk)
    return out


def landmarks(A, lo, p):
    Z = A.shape[2]; zc = lambda k: lo[2] + (k + 0.5) * p
    x0 = int(round((0 - lo[0]) / p))
    min_px = int(30 / p / p)
    crotch = arm_lo = arm_hi = None
    for k in range(Z):
        cs = comps(A[:, :, k], min_px)
        cross = [c for c in cs if c[:x0].any() and c[x0:].any()]  # thành phần vắt qua x = 0: thân
        if cross and crotch is None and zc(k) > 60:
            crotch = zc(k)
        side = [c for c in cs if not (c[:x0].any() and c[x0:].any())]
        if cross and len(side) >= 2:
            arm_lo = zc(k) if arm_lo is None else arm_lo
            arm_hi = zc(k)
    # cổ: thân hẹp nhất trong 20% trên cùng
    top = int(np.nonzero(A.any((0, 1)))[0].max())
    widths = [(A[:, :, k].any(1).sum(), k) for k in range(int(top * 0.82), int(top * 0.93))]
    neck = zc(min(widths)[1])
    return dict(crotch=crotch, arm_lo=arm_lo, arm_hi=arm_hi, neck=neck, top=zc(top))


def regions(A, lo, p, L, shoulder_x, hand_x=85.0):
    Z = A.shape[2]; zc = lo[2] + (np.arange(Z) + 0.5) * p
    X = lo[0] + (np.arange(A.shape[0]) + 0.5) * p
    lab = np.zeros(A.shape, np.uint8)                              # 1 đầu, 2 thân, 3 tay phải, 4 tay trái, 5 chân phải, 6 chân trái, 7 ngà
    x0 = int(round((0 - lo[0]) / p)); min_px = int(8 / p / p)
    for k in range(Z):
        sl = A[:, :, k]
        if not sl.any():
            continue
        z = zc[k]
        if z >= L["neck"]:
            lab[:, :, k][sl] = 1; continue
        if z < L["crotch"]:                                       # dưới háng: chân, trừ bàn tay buông xuống (xa trục chân)
            lab[:, :, k][sl & (X[:, None] >= 0)] = 5; lab[:, :, k][sl & (X[:, None] < 0)] = 6
            for c in comps(sl, min_px):
                xm = X[np.nonzero(c)[0]].mean()
                if abs(xm) > hand_x:
                    lab[:, :, k][c] = 3 if xm > 0 else 4
            continue
        lab[:, :, k][sl] = 2
        cs = comps(sl, min_px)
        sides = {1: [], -1: []}
        for c in cs:
            if not (c[:x0].any() and c[x0:].any()):                 # thành phần không vắt qua giữa: tay (hoặc ngà)
                xm = X[np.nonzero(c)[0]].mean()
                sides[1 if xm > 0 else -1].append(c)
        for sg, cl in sides.items():
            cl.sort(key=lambda c: -c.sum())
            for i, c in enumerate(cl):                              # lớn nhất là tay, nhỏ hơn là ngà (dựng lại bằng mã)
                lab[:, :, k][c] = (3 if sg > 0 else 4) if i == 0 else 7
        if z > L["arm_hi"]:                                         # vai: phần ngoài ngưỡng x thuộc tay
            lab[:, :, k][sl & (X[:, None] > shoulder_x)] = 3
            lab[:, :, k][sl & (X[:, None] < -shoulder_x)] = 4
    return lab


def axis_fit(mask, lo, p):
    """Trục của một chi: khớp đường thẳng qua tâm các lát z. Trả về (điểm trên cùng, điểm dưới cùng)."""
    ks = np.nonzero(mask.any((0, 1)))[0]
    pts = []
    for k in ks:
        sl = mask[:, :, k]
        if sl.sum() < 20:
            continue
        ix, iy = np.nonzero(sl)
        pts.append([lo[0] + (ix.mean() + 0.5) * p, lo[1] + (iy.mean() + 0.5) * p, lo[2] + (k + 0.5) * p])
    P = np.array(pts); c = P.mean(0)
    d = np.linalg.svd(P - c)[2][0]; d = d if d[2] > 0 else -d
    t = (P - c) @ d
    return c + d * t.max(), c + d * t.min()


def frame_axis(envtm, links):
    cs = [envtm[l].bounds.mean(0) for l in links]
    tops = [envtm[l].bounds[1, 2] for l in links]; bots = [envtm[l].bounds[0, 2] for l in links]
    c = np.mean(cs, 0)
    P = np.array(cs); d = np.linalg.svd(P - c)[2][0] if len(cs) > 1 else np.array([0, 0, 1.0]); d = d if d[2] > 0 else -d
    top = c + d * (max(tops) - c[2]) / d[2]; bot = c + d * (min(bots) - c[2]) / d[2]
    return top, bot


def limb_transform(c_top, c_bot, f_top, f_bot):
    """Biến đổi affine: trục concept (top→bot) thành trục khung (top→bot); co giãn chỉ dọc trục."""
    cu = c_top - c_bot; Lc = np.linalg.norm(cu); cu /= Lc
    fu = f_top - f_bot; Lf = np.linalg.norm(fu); fu /= Lf
    R = trimesh.geometry.align_vectors(cu, fu)[:3, :3]
    Sax = np.eye(3) + (Lf / Lc - 1) * np.outer(fu, fu)          # giãn dọc trục khung
    A = Sax @ R
    t = f_top - A @ c_top
    M = np.eye(4); M[:3, :3] = A; M[:3, 3] = t
    return M, Lf / Lc


def torso_transform(L, f_crotch, f_neck, f_y):
    """Thân + đầu: map z tuyến tính háng→háng khung, cổ→cổ khung; dịch y cho tâm thân trùng tâm thân khung."""
    sz = (f_neck - f_crotch) / (L["neck"] - L["crotch"])
    M = np.eye(4); M[2, 2] = sz; M[2, 3] = f_crotch - sz * L["crotch"]; M[1, 3] = f_y
    return M, sz


def mask_to_man(mask, lo, p):
    from skimage import measure
    if not mask.any():
        return m3.Manifold()
    v, f, _, _ = measure.marching_cubes(np.pad(mask, 1).astype(np.float32), 0.5)
    v = (v - 1) * p + lo + p / 2
    tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(tm, lamb=0.5, nu=-0.53, iterations=10)
    return S.to_man(tm)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--mesh", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--pitch", type=float, default=0.5); ap.add_argument("--height", type=float, default=468.0)
    ap.add_argument("--shoulder-x", type=float, default=62.0)
    a = ap.parse_args()
    os.makedirs(f"{a.out}/outer", exist_ok=True)
    rig, H, envtm, poses = S.load_frame(os.path.abspath(a.frame))
    m = load_concept(a.mesh, a.height)
    A, lo = solidify(m, a.pitch); p = a.pitch
    L = landmarks(A, lo, p)
    lab = regions(A, lo, p, L, a.shoulder_x)
    print("mốc concept (mm):", {k: round(v, 1) for k, v in L.items()}, flush=True)
    # mốc khung
    f_crotch = min(envtm[l].bounds[1, 2] for l in ("thigh_R", "thigh_L"))           # đỉnh đùi
    f_neck = envtm["neck"].bounds[0, 2] + 4
    f_y = float(np.mean([envtm[l].bounds[:, 1].mean() for l in ("chest", "abdomen")]))
    info, pieces = dict(landmarks=L), []
    Mt, sz = torso_transform(L, f_crotch, f_neck, 0.0)
    # dịch y: tâm thân concept (lát ngực) về tâm thân khung
    torso_c = np.nonzero(lab == 2); ty = lo[1] + (torso_c[1].mean() + 0.5) * p
    Mt[1, 3] = f_y - ty
    pieces.append(S.xf(mask_to_man(lab == 2, lo, p), Mt))
    # đầu: cổ concept → cổ khung, đỉnh concept → đỉnh đầu khung + 8 mm (mũ phải trùm hết đầu khung)
    f_top = envtm["head"].bounds[1, 2] + 8.0
    sh = (f_top - f_neck) / (L["top"] - L["neck"])
    Mh = np.diag([sh, sh, sh, 1.0]); Mh[2, 3] = f_neck - sh * L["neck"]; Mh[1, 3] = Mt[1, 3] * sh
    hb = envtm["head"].bounds.mean(0)
    hc = np.nonzero(lab == 1); hx, hy = lo[0] + (hc[0].mean() + 0.5) * p, lo[1] + (hc[1].mean() + 0.5) * p
    Mh[0, 3] = hb[0] - sh * hx; Mh[1, 3] = hb[1] - sh * hy
    pieces.append(S.xf(mask_to_man(lab == 1, lo, p), Mh))
    info["head"] = dict(scale=sh)
    info["torso"] = dict(z_scale=sz, y_shift=float(Mt[1, 3]))
    limbs = {3: ("arm_R", ["uarm_R", "uarm2_R", "farm_R", "hand_R"]), 4: ("arm_L", ["uarm_L", "uarm2_L", "farm_L", "hand_L"]),
             5: ("leg_R", ["thigh_R", "shin_R", "foot_R"]), 6: ("leg_L", ["thigh_L", "shin_L", "foot_L"])}
    for rid, (name, links) in limbs.items():
        msk = lab == rid
        c_top, c_bot = axis_fit(msk, lo, p)
        f_top, f_bot = frame_axis(envtm, links)
        Mk, sc = limb_transform(c_top, c_bot, f_top, f_bot)
        pieces.append(S.xf(mask_to_man(msk, lo, p), Mk))
        info[name] = dict(concept_axis=[c_top.tolist(), c_bot.tolist()], frame_axis=[f_top.tolist(), f_bot.tolist()], length_scale=sc)
        print(f"   {name}: dài ×{sc:.2f}", flush=True)
    body = m3.Manifold.batch_boolean(pieces, m3.OpType.Add)
    S.to_tm(body).export(f"{a.out}/concept_on_frame.stl")
    # chia theo khâu: mỗi voxel của khối mới về khâu có bao gần nhất (tư thế nghỉ)
    B, blo, _ = S.voxels(body, 1.0)
    grid = np.stack(np.meshgrid(*[blo[i] + (np.arange(B.shape[i]) + 0.5) for i in range(3)], indexing="ij"), -1)
    armored = [l for l in envtm if l != "base"]
    dist = np.full(B.shape, np.inf); owner = np.full(B.shape, -1, int)
    for i, l in enumerate(armored):
        E, elo, _ = S.voxels(S.to_man(envtm[l]), 1.0)
        full = np.zeros(B.shape, bool)
        off = np.round((elo - blo)).astype(int)
        sl_b = [slice(max(0, off[d]), min(B.shape[d], off[d] + E.shape[d])) for d in range(3)]
        sl_e = [slice(s.start - off[d], s.stop - off[d]) for d, s in enumerate(sl_b)]
        full[tuple(sl_b)] = E[tuple(sl_e)]
        dt = nd.distance_transform_edt(~full)
        better = dt < dist; dist[better] = dt[better]; owner[better] = i
    vol = {}
    for i, l in enumerate(armored):
        reg = (owner == i) & B
        if reg.sum() < 50:
            continue
        cell = nd.binary_dilation(owner == i, iterations=1)            # ô của khâu, nới 1 mm để không hở giữa hai khâu
        cm = mask_to_man(cell, blo, 1.0)
        part = body ^ cm
        if part.volume() > 100:
            S.to_tm(part).export(f"{a.out}/outer/{l}.stl"); vol[l] = round(part.volume() / 1000, 1)
    info["outer_cm3"] = vol
    json.dump(info, open(f"{a.out}/fit.json", "w"), indent=1, default=float)
    print("khối ngoài theo khâu (cm³):", vol)


if __name__ == "__main__":
    main()

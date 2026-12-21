"""Bước 1 của khung VPII: tìm bộ xương (tâm khớp giải phẫu) trên khối 3D của concept, không dựa vào khung cũ.

    python skeleton.py --mesh <concept.glb> --out <frames/VPII> [--height 468] [--pitch 1.0]

Concept được đặt đứng, nhìn +Y, chân chạm z = 0 (như fit_concept.py), đặc hoá thành lưới voxel rồi chia vùng: đầu, thân,
tay phải/trái, chân phải/trái. Với mỗi chi: lấy đường tâm qua các lát vuông góc trục chi, đo diện tích tiết diện dọc
theo đường tâm, đặt khớp ở chỗ thắt (tiết diện nhỏ nhất cục bộ) trong khoảng tỉ lệ giải phẫu:
    chân: háng (đỉnh chân), gối (35–65 % từ trên), cổ chân (75–95 %);
    tay:  vai (đỉnh tay), khuỷu (35–60 %), cổ tay (70–90 %);
    thân: eo (thắt nhỏ nhất giữa háng và nách), gốc cổ, đầu.
Ghi skeleton.json (toạ độ mm, kèm tiết diện ở mỗi khớp) và concept.stl (khối concept đặt chuẩn, dùng làm đích)."""
import argparse, json, os, sys
import numpy as np
import trimesh
import scipy.ndimage as nd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "armor-shell"))
import fit_concept as FC
import make_shell as S


def centerline(mask, lo, p, top_down=True):
    """Tâm các lát theo z của một chi (chi gần thẳng đứng). Trả về mảng [(x, y, z, diện tích mm²)] từ trên xuống."""
    ks = np.nonzero(mask.any((0, 1)))[0]
    out = []
    for k in ks:
        sl = mask[:, :, k]
        n = sl.sum()
        if n < 5:
            continue
        ix, iy = np.nonzero(sl)
        out.append([lo[0] + (ix.mean() + 0.5) * p, lo[1] + (iy.mean() + 0.5) * p, lo[2] + (k + 0.5) * p, n * p * p])
    a = np.array(out)
    return a[::-1] if top_down else a


def pick(cl, z0, z1, min_area=150.0):
    """Chỗ thắt: điểm có tiết diện nhỏ nhất (đã làm mượt) với z trong [z0, z1], bỏ lát quá nhỏ (mép, vụn)."""
    area = nd.uniform_filter1d(cl[:, 3], 7)
    m = (cl[:, 2] >= z0) & (cl[:, 2] <= z1) & (area >= min_area)
    if not m.any():
        m = (cl[:, 2] >= z0) & (cl[:, 2] <= z1)
    i = np.nonzero(m)[0][np.argmin(area[m])]
    return cl[i, :3], float(area[i]), float(cl[i, 2])


def remove_chin_hook(body, lo, p, L, r_mm=6.0):
    """Hunyuan3D dựng sai chi tiết nhỏ ở cằm (concept chỉ có mẩu ống ngắn) thành một ống dài cong xuống thành vòng như
    cái móc trước ngực. Bỏ mọi phần mảnh (mở hình thái bằng quả cầu Ø12) trong hộp trước cổ: |x| < 22, z từ 0,81 đến
    0,91 chiều cao, y > 12 mm. Ngực, cổ, cằm dày hơn Ø12 nên giữ nguyên. Trả về (khối mới, thể tích đã bỏ mm³)."""
    idx = np.indices(body.shape)
    X = lo[0] + (idx[0] + 0.5) * p; Y = lo[1] + (idx[1] + 0.5) * p; Z = lo[2] + (idx[2] + 0.5) * p
    top = L["top"]
    box = (np.abs(X) < 22) & (Z > 0.81 * top) & (Z < 0.91 * top) & (Y > 12)
    r = max(1, int(round(r_mm / p)))
    z, y, x = np.ogrid[-r:r + 1, -r:r + 1, -r:r + 1]
    thin = body & ~nd.binary_opening(body, (x * x + y * y + z * z) <= r * r) & box
    out = body & ~thin
    cc, n = nd.label(out)
    if n > 1:
        out = cc == (np.argmax(nd.sum(out, cc, range(1, n + 1))) + 1)
    return out, float((body & ~out).sum() * p ** 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mesh", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--height", type=float, default=468.0); ap.add_argument("--pitch", type=float, default=1.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    m = FC.load_concept(a.mesh, a.height)
    A, lo = FC.solidify(m, a.pitch); p = a.pitch
    L = FC.landmarks(A, lo, p)
    lab = FC.regions(A, lo, p, L, 62.0)
    body = A & (lab != 7)                                         # đích: concept không ngà (ngà dựng bằng mã)
    cc, n = nd.label(body)
    if n > 1:                                                     # bỏ mẩu ngà vụn còn sót (< 5 cm³)
        sizes = nd.sum(body, cc, range(1, n + 1)) * p ** 3
        body = np.isin(cc, [i + 1 for i, v in enumerate(sizes) if v >= 5000])
    body, cut = remove_chin_hook(body, lo, p, L)
    S.to_tm(FC.mask_to_man(body, lo, p)).export(f"{a.out}/concept.stl")
    sk = dict(source=os.path.basename(a.mesh), height_mm=a.height, landmarks=L, joints={}, sections_mm2={})
    J, Sx = sk["joints"], sk["sections_mm2"]
    for side, rid_leg, rid_arm in (("R", 5, 3), ("L", 6, 4)):
        leg = centerline(lab == rid_leg, lo, p)
        J[f"hip_{side}"] = leg[0, :3].tolist()
        H = a.height                                              # cửa sổ chiều cao theo tỉ lệ giải phẫu người
        for nm, z0, z1 in (("knee", 0.24 * H, 0.33 * H), ("ankle", 0.04 * H, 0.12 * H)):
            q, ar, t = pick(leg, z0, z1); J[f"{nm}_{side}"] = q.tolist(); Sx[f"{nm}_{side}"] = round(ar)
        arm = centerline(lab == rid_arm, lo, p)
        armz = arm[arm[:, 2] <= L["arm_hi"]]                      # bỏ vòm vai phía trên nách
        J[f"shoulder_{side}"] = armz[0, :3].tolist()
        for nm, z0, z1 in (("elbow", 0.58 * H, 0.70 * H), ("wrist", 0.485 * H, 0.52 * H)):   # dưới 0,485H là lòng bàn tay (cẳng tay có khối ốp to hơn bàn tay)
            q, ar, t = pick(armz, z0, z1); J[f"{nm}_{side}"] = q.tolist(); Sx[f"{nm}_{side}"] = round(ar)
        J[f"hand_tip_{side}"] = arm[-1, :3].tolist()
    torso = centerline(lab == 2, lo, p)
    z = torso[:, 2]
    m_mid = (z > L["crotch"] + 10) & (z < L["arm_lo"] + 0.5 * (L["arm_hi"] - L["arm_lo"]))
    if m_mid.any():
        i = np.nonzero(m_mid)[0][np.argmin(nd.uniform_filter1d(torso[:, 3], 7)[m_mid])]
        J["waist"] = torso[i, :3].tolist(); Sx["waist"] = round(torso[i, 3])
    J["neck"] = [float(torso[0, 0]), float(torso[0, 1]), float(L["neck"])]
    head = centerline(lab == 1, lo, p)
    J["head_top"] = head[0, :3].tolist()
    # kiểm đối xứng trái phải (gương qua x = 0)
    sym = {}
    for k in list(J):
        if k.endswith("_R"):
            r, l = np.array(J[k]), np.array(J[k[:-1] + "L"])
            sym[k[:-2]] = round(float(np.linalg.norm(r * [-1, 1, 1] - l)), 1)
    sk["symmetry_error_mm"] = sym
    json.dump(sk, open(f"{a.out}/skeleton.json", "w"), indent=1, default=float)
    for k, v in J.items():
        print(f"{k:12s} {np.round(v, 1)}  tiết diện {Sx.get(k, '')}")
    print("lệch đối xứng (mm):", sym)


if __name__ == "__main__":
    main()

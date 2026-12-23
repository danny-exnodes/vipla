"""Bước 3 của khung VPII: đặt 24 mô-đun khớp vào trong khối concept co vào MARGIN mm (chỗ cho vỏ giáp).

Mỗi khớp có tâm từ skeleton.json và trục theo quy ước 24 khớp của VPI (cùng loại servo). Hai phương án:
  direct : servo nằm ngay tại khớp (modules.direct), tìm góc quay quanh trục, chiều đặt, dịch tâm ≤ MAX_SHIFT.
  remote : khớp chỉ còn bản lề/ổ trục gọn; servo đặt trong khâu cha hoặc khâu con (chỗ dày hơn):
           - khớp gập (trục vuông góc với chi): trục servo song song trục khớp, truyền bằng cặp bánh răng thẳng
             tỉ số 1 (giữ nguyên tầm quay của servo, không giới hạn góc như thanh đẩy);
           - khớp xoay dọc chi (yaw): servo nằm đồng trục, lùi vào trong chi, truyền bằng trục nối.
Chọn phương án có điểm (vừa − 2 × chồng lấn) cao hơn. Sau lượt đặt đầu, chạy thêm ROUNDS lượt "đặt lại từng khớp
khi các khớp khác giữ nguyên" để gỡ tranh chấp chỗ (ví dụ hai khớp cổ). Tối ưu bên phải; bên trái là ảnh gương.

Kết quả: frames/VPII/joints.json, modules_fit.md, modules_preview.stl
Lệnh:  "$VIPLA_PY" docs/vipla/tools/frame/place_modules.py --vp docs/vipla/frames/VPII"""
import argparse
import json
import pathlib
import sys

import numpy as np
import trimesh
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import modules as M  # noqa: E402

MARGIN = 3.5          # vỏ giáp resin: thành ~1,2 + khe 0,2 + lớp tạo dáng
MARGIN_THIN = 2.0     # vỏ mỏng tối thiểu (thành 1,2 + khe 0,2 + 0,6 dư) — chỉ để báo cáo, chưa dùng để chọn
PITCH = 1.0
MAX_SHIFT = 16.0
FIT_OK = 0.95
REACH = (14.0, 130.0) # khoảng cách tâm servo dời đi tới tâm khớp; thêm giới hạn: ≤ chiều dài khâu − LINK_CLEAR
LINK_CLEAR = 10.0     # servo dời đi không được vượt qua khớp kế tiếp của khâu đó
GEAR_T = 4.0          # bề dày bánh răng
GEAR_R = 6.0          # bán kính vòng chia bánh răng truyền (m0,5 × 24 răng); số bánh lẻ/chẵn chỉ đổi chiều quay
TRAIN_OFF = 7.0       # chuỗi bánh răng nằm cách tâm khớp 7 mm theo trục (ngoài bản lề rộng 14)
ROUNDS = 2
CLASH_W = 2.0
VERBOSE = False
PASSIVE = {"ua_yaw"}   # khớp xoay bắp tay: ổ xoay có ma sát, không servo (cánh tay quá ngắn cho 3 servo nối tiếp, xem báo cáo)
ZONE_MIN = {"knee": 40.0, "elbow": 40.0}
ZONE_KEEP = 44.0      # tâm hộp servo dời đi cách tâm gối/khuỷu ≥ 44 mm (vùng khớp ~28 + nửa hộp ~16)
ZONE_PIVOTS = []      # tâm gối/khuỷu (bên phải), đặt trong main   # servo dời đi phải nằm ngoài vùng giáp khớp đồng trục (joint_armor.py)
FORCE_REMOTE = {"elbow": "child"}      # ép kiểu remote. Vai remote (2026-12-21) thử 3 cách đều chặn bắp tay khi giơ tay
# (servo ở nách, giữa ngực, sau bả vai): bỏ; vai gập dùng horn hướng thẳng ra khâu con dọc trục (xem bảng khớp, cột axial)
SHAFT_IN = {}                           # servo dời vào trong thân dọc trục khớp (thử với vai 2026-12-21: hai servo vai chạm nhau giữa ngực)
REMOTE_DIRS = {"sh_pitch": [(0.0, -np.sin(np.radians(a)), np.cos(np.radians(a))) for a in (20, 40, 60, 80, 100)]}
# hướng dời servo cho phép (vuông góc trục khớp): vai gập dời lên – ra sau (vùng cơ thang/bả vai). Dời về phía tâm ngực
# (mặc định) thì servo nằm ở nách và chặn bắp tay khi giơ tay ngang (thu tầm sh_roll −150° → −4°, 2026-12-21)
POSE_RANGE = {}   # tầm góc mỗi khớp dùng trong poses.json (khung VPI), đặt trong main


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def orth(a, d):
    d = unit(d)
    return unit(np.asarray(a, float) - np.dot(a, d) * d)


class Allowed:
    def __init__(self, mesh, margins):
        vg = mesh.voxelized(PITCH).fill()
        inside = np.pad(vg.matrix, 2)
        self.origin = vg.transform[:3, 3] - 2 * PITCH
        dist = ndimage.distance_transform_edt(inside) * PITCH
        self.ok = {m: dist >= m for m in margins}
        self.shape = np.array(inside.shape)
        self.side_x = None
        self.hard = None

    def _idx(self, pts):
        idx = np.rint((pts - self.origin) / PITCH).astype(int)
        good = np.all((idx >= 0) & (idx < self.shape), axis=1)
        return idx[good], good

    def frac(self, pts, occ=None, margin=MARGIN):
        ii, good = self._idx(pts)
        f = self.ok[margin][ii[:, 0], ii[:, 1], ii[:, 2]].sum() / len(pts)
        c = 0.0
        if occ is not None:
            c = occ[ii[:, 0], ii[:, 1], ii[:, 2]].sum() / len(pts)
            if self.side_x is not None:              # mô-đun bên phải không được lấn qua mặt giữa x = 0 (chỗ của bên trái)
                c += float(np.mean(pts[:, 0] < self.side_x))
            if self.hard is not None:                # khối quét của khớp cùng nhánh: phạt nặng
                c += 10.0 * self.hard[ii[:, 0], ii[:, 1], ii[:, 2]].sum() / len(pts)
        return f, c

    def occ_from(self, ptss):
        occ = np.zeros(self.shape, bool)
        for p in ptss:
            ii, _ = self._idx(p)
            occ[ii[:, 0], ii[:, 1], ii[:, 2]] = True
        return occ


def _mesh(manifold):
    m = manifold.to_mesh()
    return np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)


def sample(manifold, n=None, seed=0):
    pts = trimesh.Trimesh(*_mesh(manifold)).voxelized(PITCH).fill().points
    if n and len(pts) > n:
        pts = pts[np.random.default_rng(seed).choice(len(pts), n, replace=False)]
    return pts


def disc_pts(r, t, step=1.0):
    """Điểm mẫu của đĩa bán kính r, dày t, trục +Z, mặt dưới ở z=0."""
    g = np.arange(-r, r + 1e-6, step)
    xx, yy = np.meshgrid(g, g)
    keep = xx ** 2 + yy ** 2 <= r * r
    xy = np.c_[xx[keep], yy[keep]]
    zs = np.arange(step / 2, t, step)
    return np.vstack([np.c_[xy, np.full(len(xy), z)] for z in zs])


def train_pts(a, b, ax, end, step):
    """Điểm mẫu của hộp bánh răng (đúng như build_frame): dải tròn đầu bán kính GEAR_R+2 từ a tới b, dày GEAR_T+2,
    bắt đầu cách tâm khớp TRAIN_OFF−1 theo trục."""
    g = disc_pts(GEAR_R + 2.0, GEAR_T + 2.0, step)
    L = np.linalg.norm(b - a)
    u = unit(b - a)
    out = []
    for t in np.arange(0.0, L + 1e-6, step):
        Mg = M.frame_to_world(a + u * t + ax * end * (TRAIN_OFF - 1.0), ax, 0, end < 0)
        out.append(transform(g, Mg))
    p = np.vstack(out)
    return np.unique(np.round(p / step) * step, axis=0)


def related(rows, a, b):
    """Hai khớp cùng một nhánh: khâu của khớp này nằm phía dưới (khâu con, cháu...) của khớp kia hoặc ngược lại."""
    par = {q["child"]: q["parent"] for q in rows}
    def below(link, top):
        while link in par:
            if link == top:
                return True
            link = par[link]
        return link == top
    if below(a["parent"], b["child"]):
        return "below"          # khớp a nằm dưới khớp b: a quay theo khâu con của b → tránh phần khâu cha của b
    if below(b["parent"], a["child"]):
        return "above"          # a nằm trên b: tránh phần khâu con của b (phần quay)
    return ""


def sides(rec, pts, r):
    """Tách điểm mô-đun thành (phần thuộc khâu cha, phần thuộc khâu con)."""
    piv = np.array(rec["pivot"], float)
    if rec["module"] == "direct":
        Mx = np.array(rec["module_M"]); q = (pts - piv) @ Mx[:3, :3]
        C = M.SERVOS[rec["servo"]]["C"]
        child = (q[:, 2] > -0.5) | (q[:, 2] < -C - M.WALL - 0.5)
    else:
        Mh = np.array(rec["hinge_M"]); q = (pts - piv) @ Mh[:3, :3]
        core = (np.hypot(q[:, 0], q[:, 1]) < 6.6) & (np.abs(q[:, 2]) < 10.5)
        servo_child = rec["servo_in"] == "child"
        child = ~core if servo_child else core
    return pts[~child], pts[child]


def revolve(pts, pivot, axis, step=12.0, rng=(0.0, 360.0)):
    """Khâu con quay quanh trục khớp: mô-đun phía khâu con phải tránh khối quét của mô-đun này trong tầm quay dùng tới
    (rng, độ; lấy từ các tư thế mẫu)."""
    out = []
    lo, hi = rng
    for a in np.r_[np.arange(lo, hi, step), hi]:
        R = trimesh.transformations.rotation_matrix(np.radians(a), axis, pivot)
        out.append(pts @ R[:3, :3].T + R[:3, 3])
    return np.unique(np.round(np.vstack(out) / PITCH) * PITCH, axis=0)


def transform(pts, Mx):
    return pts @ Mx[:3, :3].T + Mx[:3, 3]


def joint_table(sk):
    """24 khớp VPII (bên phải + khớp giữa thân). axial = khớp xoay dọc chi.
    Chiều trục theo đúng quy ước VPI (hip_roll −Y, ua_yaw và wrist hướng xuống dọc chi) để dùng lại poses.json của VPI."""
    J = {k: np.array(v, float) for k, v in sk["joints"].items()}
    hip, knee, ankle = J["hip_R"], J["knee_R"], J["ankle_R"]
    sh_top, elb, wri, tip = J["shoulder_R"], J["elbow_R"], J["wrist_R"], J["hand_tip_R"]
    waist, neck, top = J["waist"], J["neck"], J["head_top"]
    uarm = elb - sh_top
    sh = sh_top + 18.0 * unit(uarm)   # điểm "vai" của bộ xương là đỉnh cánh tay; tâm khớp thấp hơn ~ nửa bề dày tay
    thigh, shin, farm = knee - hip, ankle - knee, wri - elb
    X, Y, Z = np.eye(3)
    cr = np.cross(unit(uarm), unit(farm))
    elbow_ax = unit(cr) if np.linalg.norm(cr) > 0.15 else orth(X, farm)
    elbow_ax = elbow_ax if elbow_ax[0] > 0 else -elbow_ax
    foot = ankle + [0, 30, -35]
    rows = [
        # name, servo, parent, child, pivot, axis, axial, điểm phía khâu con
        ("hip_roll", "STS3032", "pelvis", "hipyoke", hip + [-10, 0, 22], -Y, False, hip),
        ("hip_pitch", "STS3032", "hipyoke", "thigh", hip, X, False, knee),
        ("knee", "STS3032", "thigh", "shin", knee, orth(X, shin), False, ankle),
        ("ankle_pitch", "SCS0009", "shin", "ankle", ankle, orth(X, shin), False, foot),
        ("ankle_roll", "SCS0009", "ankle", "foot", ankle + [0, 0, -20], Y, False, foot),
        ("waist_yaw", "STS3032", "pelvis", "abdomen", waist, Z, True, waist + [0, 0, 40]),
        ("crunch", "STS3032", "abdomen", "chest", waist + [0, 0, 34], X, False, neck),
        ("neck_yaw", "SCS0009", "chest", "neck", neck + [0, 0, -15], Z, True, neck),
        ("neck_pitch", "SCS0009", "neck", "head", neck + [0, 0, 10], X, False, top),
        ("sh_pitch", "STS3032", "chest", "shyoke", sh + [-8, 0, -8], X, True, sh),   # khâu con nằm dọc trục x: horn bắt thẳng vào
        # giá vai, không cần giá chữ U (giá chữ U cũ chĩa lên khỏi đỉnh vai 19 mm, 2026-12-21)
        ("sh_roll", "STS3032", "shyoke", "uarm", sh, orth(Y, uarm), False, elb),
        ("ua_yaw", "SCS0009", "uarm", "uarm2", sh + 0.3 * uarm, unit(uarm), True, elb),
        ("elbow", "SCS0009", "uarm2", "farm", elb, elbow_ax, False, wri),
        ("wrist", "SCS0009", "farm", "hand", wri, unit(farm), True, tip),
    ]
    out = []
    for name, servo, parent, child, piv, ax, axial, cpt in rows:
        central = name in ("waist_yaw", "crunch", "neck_yaw", "neck_pitch")
        if central:
            piv = piv.copy(); piv[0] = 0.0
        sfx = "" if central else "_R"
        out.append(dict(name=name + sfx, servo=servo,
                        parent=parent + ("" if central or parent in ("pelvis", "chest") else "_R"),
                        child=child + sfx, pivot=piv, axis=unit(ax), axial=axial, central=central,
                        child_pt=np.asarray(cpt, float), passive=name in PASSIVE))
    for r in out:   # điểm phía khâu cha = tâm khớp có child là parent của khớp này
        pj = next((q for q in out if q["child"] == r["parent"]), None)
        r["parent_pt"] = pj["pivot"] if pj is not None else r["pivot"] + [0, 0, -40.0]
    return out


class Kit:
    def __init__(self):
        self.direct = {sv: M.direct(sv) for sv in M.SERVOS}
        self.d_full = {sv: sample(self.direct[sv]["envelope"]) for sv in M.SERVOS}
        self.d_fast = {sv: sample(self.direct[sv]["envelope"], 1500) for sv in M.SERVOS}
        self.pod = {sv: M.pod(sv) for sv in M.SERVOS}
        self.p_full = {sv: sample(self.pod[sv]["envelope"]) for sv in M.SERVOS}
        self.p_fast = {sv: sample(self.pod[sv]["envelope"], 1000) for sv in M.SERVOS}
        self.hinge = M.hinge(width=20.0, r=6.5)   # lõi + hai càng (càng r 6,5 ở |z| 7–10) như build_frame
        self.h_full = sample(self.hinge["envelope"])
        self.h_fast = sample(self.hinge["envelope"], 400)


def score(f, c, s=0.0):
    return f - CLASH_W * c - 0.002 * s


def place_direct(al, occ, kit, r, fast=True):
    pts = kit.d_fast[r["servo"]] if fast else kit.d_full[r["servo"]]
    rng = np.arange(-MAX_SHIFT, MAX_SHIFT + 0.1, 4.0)
    shifts = np.array([[dx, dy, dz] for dx in ([0.0] if r["central"] else rng) for dy in rng for dz in rng
                       if dx * dx + dy * dy + dz * dz <= MAX_SHIFT ** 2 + 1e-6])
    best = None
    for flip in ((False,) if r["axial"] else (False, True)):     # khớp dọc chi: horn quay về khâu con
        for th in range(0, 360, 15):
            loc = transform(pts, M.frame_to_world([0, 0, 0], r["axis"], th, flip))
            for s in shifts:
                f, c = al.frac(loc + r["pivot"] + s, occ)
                sc = score(f, c, np.linalg.norm(s))
                if best is None or sc > best[0]:
                    best = (sc, th, flip, s)
    _, th0, flip, s0 = best
    for th in th0 + np.arange(-10, 11, 5):     # dò mịn
        loc = transform(pts, M.frame_to_world([0, 0, 0], r["axis"], th, flip))
        for d in np.array(np.meshgrid([-2, 0, 2], [-2, 0, 2], [-2, 0, 2])).reshape(3, -1).T:
            if r["central"] and d[0]:
                continue
            s = s0 + d
            if np.linalg.norm(s) > MAX_SHIFT + 1e-6:
                continue
            f, c = al.frac(loc + r["pivot"] + s, occ)
            sc = score(f, c, np.linalg.norm(s))
            if sc > best[0]:
                best = (sc, th, flip, s)
    _, th, flip, s = best
    Mx = M.frame_to_world(r["pivot"] + s, r["axis"], th, flip)
    world = transform(kit.d_full[r["servo"]], Mx)
    f, c = al.frac(world, occ)
    rec = dict(module="direct", servo=r["servo"], pivot=np.round(r["pivot"] + s, 2).tolist(),
               axis=np.round(r["axis"], 4).tolist(), theta_deg=float(th), flip=bool(flip),
               shift_mm=round(float(np.linalg.norm(s)), 1), fit=round(float(f), 3), clash=round(float(c), 3),
               module_M=np.round(Mx, 5).tolist(), axial=bool(r["axial"]))
    meshes = [(kit.direct[r["servo"]]["envelope"], Mx)]
    return rec, world, meshes


def place_remote(al, occ, kit, r):
    """Ổ trục/bản lề tại khớp + servo dời vào khâu cha hoặc khâu con."""
    sv, ax = r["servo"], r["axis"]
    best_h = None
    for d in np.array(np.meshgrid(*[np.arange(-6, 6.1, 2)] * 3)).reshape(3, -1).T:
        if r["central"] and d[0]:
            continue
        f, c = al.frac(transform(kit.h_fast, M.frame_to_world(r["pivot"] + d, ax, 0, False)), occ)
        sc = score(f, c, np.linalg.norm(d))
        if best_h is None or sc > best_h[0]:
            best_h = (sc, d)
    hp = r["pivot"] + best_h[1]
    Mh = M.frame_to_world(hp, ax, 0, False)
    h_world = transform(kit.h_full, Mh)
    best = None
    for side, target in (("parent", r["parent_pt"]), ("child", r["child_pt"])):
        if FORCE_REMOTE.get(r["name"].rstrip("_RL"), "any") not in ("any", side):
            continue
        if np.linalg.norm(target - hp) < 1e-6:
            continue
        if r["axial"]:
            dirs = [unit(target - hp)]
        else:
            t = target - hp
            t = t - np.dot(t, ax) * ax
            if np.linalg.norm(t) < 1e-6:
                continue
            dirs = [unit(t)]
            if r["name"].rstrip("_RL") in REMOTE_DIRS:
                dirs = [orth(np.array(v), ax) for v in REMOTE_DIRS[r["name"].rstrip("_RL")]]
        for u in dirs:
            d_max = min(REACH[1], np.linalg.norm(target - hp) - LINK_CLEAR)
            d_min = ZONE_MIN.get(r["name"].rstrip("_RL"), REACH[0])
            for d in np.arange(d_min, d_max + 0.1, 3.0):
                if r["axial"]:      # lệch khỏi trục chi thì nối bằng cặp bánh răng thay cho trục thẳng
                    lat = unit(np.cross(u, [0.3, 0.5, 0.8])); lat2 = np.cross(u, lat)
                    offs = [lat * a + lat2 * b for a in (-4.0, 0.0, 4.0) for b in (-4.0, 0.0, 4.0)]
                else:
                    lat = unit(np.cross(u, ax))
                    offs = [ax * oa + lat * ol for oa in (-6.0, -3.0, 0.0, 3.0, 6.0) for ol in (-4.0, 0.0, 4.0)]
                for off in offs:
                    c0 = hp + u * d + off
                    if any(np.linalg.norm(c0 - zp) < ZONE_KEEP for zp in ZONE_PIVOTS if np.linalg.norm(zp - hp) > 10.0):
                        continue                 # hộp servo không nằm trong vùng giáp đồng trục của gối/khuỷu khác
                    for th in range(0, 180, 30):
                        Mp = M.frame_to_world(c0, ax if not r["axial"] else u, th, False)
                        pts = [transform(kit.p_fast[sv], Mp)]
                        q = (pts[0] - hp) @ Mh[:3, :3]      # hộp servo không được lấn bản lề, càng, hộp bánh răng
                        if np.any((np.hypot(q[:, 0], q[:, 1]) < 9.5) & (np.abs(q[:, 2]) < 13.0)):
                            continue
                        if not r["axial"]:      # chuỗi bánh răng nhỏ nằm ở một đầu theo trục khớp
                            for end in (+1, -1):
                                gp = train_pts(hp, c0, ax, end, 2.0)
                                allp = np.vstack(pts + [gp, transform(kit.h_fast, Mh)])
                                f, c = al.frac(allp, occ)
                                sc = score(f, c)
                                if best is None or sc > best[0]:
                                    best = (sc, side, c0, Mp, d, end, th)
                        else:
                            allp = np.vstack(pts + [transform(kit.h_fast, Mh)])
                            f, c = al.frac(allp, occ)
                            sc = score(f, c)
                            if best is None or sc > best[0]:
                                best = (sc, side, c0, Mp, d, 0, th)
    if best is None:
        return None
    _, side, c0, Mp, d, end, th = best
    p_world = transform(kit.p_full[sv], Mp)
    parts = [h_world, p_world]
    meshes = [(kit.hinge["envelope"], Mh), (kit.pod[sv]["envelope"], Mp)]
    n_gears = None
    if not r["axial"]:
        parts.append(train_pts(hp, c0, ax, end, 1.0))
        L = np.linalg.norm(c0 - hp)
        n_gears = int(np.ceil(L / (2 * GEAR_R))) + 1
        u = unit(c0 - hp)
        for k in range(n_gears):
            cen = hp + u * min(k * 2 * GEAR_R, L) + ax * end * TRAIN_OFF
            meshes.append((M.disc(GEAR_R + 1.0, 0.0, GEAR_T), M.frame_to_world(cen, ax, 0, end < 0)))
    world = np.vstack(parts)
    f, c = al.frac(world, occ)
    rec = dict(module="remote", servo=sv, pivot=np.round(hp, 2).tolist(), axis=np.round(ax, 4).tolist(),
               shift_mm=round(float(np.linalg.norm(best_h[1])), 1), servo_in=side,
               servo_center=np.round(c0, 2).tolist(), servo_axis=np.round(Mp[:3, 2], 4).tolist(),
               drive=("trục nối đồng trục" if np.linalg.norm(np.cross(unit(c0 - hp), r["axis"])) < 0.02
                      else "trục nối + cặp bánh răng lệch tâm") if r["axial"] else f"chuỗi {n_gears} bánh răng m0,5 Ø{2 * GEAR_R:.0f} tỉ số 1",
               offset_mm=round(float(d), 1), n_gears=n_gears,
               fit=round(float(f), 3), clash=round(float(c), 3),
               hinge_M=np.round(Mh, 5).tolist(), pod_M=np.round(Mp, 5).tolist(), axial=bool(r["axial"]),
               train=None if r["axial"] else dict(a=np.round(hp, 3).tolist(), b=np.round(c0, 3).tolist(),
                                                  end=int(end), r=GEAR_R, t=GEAR_T, off=TRAIN_OFF))
    return rec, world, meshes


def place_passive(al, occ, kit, r):
    """Ổ xoay bị động (lõi Ø10 dài 14 + vòng ôm Ø20): chỉ tìm dịch tâm."""
    env = M.disc(10.0, -7.0, 7.0)
    pts = sample(env)
    best = None
    for d in np.array(np.meshgrid(*[np.arange(-8, 8.1, 2)] * 3)).reshape(3, -1).T:
        Mh = M.frame_to_world(r["pivot"] + d, r["axis"], 0, False)
        f, c = al.frac(transform(pts, Mh), occ)
        sc = score(f, c, np.linalg.norm(d))
        if best is None or sc > best[0]:
            best = (sc, d, Mh, f, c)
    _, d, Mh, f, c = best
    rec = dict(module="passive", servo=None, pivot=np.round(r["pivot"] + d, 2).tolist(), axis=np.round(r["axis"], 4).tolist(),
               shift_mm=round(float(np.linalg.norm(d)), 1), fit=round(float(f), 3), clash=round(float(c), 3),
               hinge_M=np.round(Mh, 5).tolist(), axial=True, servo_in="none")
    return rec, transform(pts, Mh), [(env, Mh)]


def place(al, occ, kit, r):
    if r.get("passive"):
        return place_passive(al, occ, kit, r)
    if r["name"].rstrip("_RL") in SHAFT_IN:
        # servo đồng trục, lùi vào trong thân theo trục khớp, nối bằng trục (vai gập: trục x chĩa vào ngực). Dời servo
        # vuông góc với trục thì nó nằm ở nách và chặn bắp tay khi giơ tay ngang (thu tầm sh_roll −150° → −4°, 2026-12-21)
        inward = -r["axis"] if r["axis"] @ (np.array([0.0, r["pivot"][1], r["pivot"][2]]) - r["pivot"]) < 0 else r["axis"]
        r = dict(r, axial=True, parent_pt=r["pivot"] + inward * SHAFT_IN[r["name"].rstrip("_RL")])
    if r["name"].rstrip("_RL") in FORCE_REMOTE:
        alt = place_remote(al, occ, kit, r)
        if alt:
            alt[0]["direct_fit"] = None
            return alt
    d = place_direct(al, occ, kit, r)
    choice, alt = d, None
    if d[0]["fit"] < FIT_OK or d[0]["clash"] > 0.01:
        alt = place_remote(al, occ, kit, r)
        if VERBOSE:
            print(f"   {r['name']}: direct {d[0]['fit']:.3f}/{d[0]['clash']:.3f}; remote "
                  + (f"{alt[0]['fit']:.3f}/{alt[0]['clash']:.3f} ({alt[0]['servo_in']}, {alt[0]['offset_mm']} mm)" if alt else "không có"))
        if alt and score(alt[0]["fit"], alt[0]["clash"]) > score(d[0]["fit"], d[0]["clash"]):
            choice = alt
            alt[0]["direct_fit"] = d[0]["fit"]
    return choice


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vp", required=True)
    ap.add_argument("-v", action="store_true")
    ap.add_argument("--poses", default=str(pathlib.Path(__file__).parents[2] / "frames" / "VPI" / "poses.json"))
    a = ap.parse_args()
    global VERBOSE
    VERBOSE = a.v
    for ang in json.loads(pathlib.Path(a.poses).read_text(encoding="utf-8")).values():
        for k, v in ang.items():
            lo, hi = POSE_RANGE.get(k, (0.0, 0.0))
            POSE_RANGE[k] = (min(lo, v), max(hi, v))
    vp = pathlib.Path(a.vp)
    sk = json.loads((vp / "skeleton.json").read_text(encoding="utf-8"))
    al = Allowed(trimesh.load(vp / "concept.stl"), (MARGIN, MARGIN_THIN))
    kit = Kit()
    rows = joint_table(sk)
    ZONE_PIVOTS.extend([r["pivot"] for r in rows if r["name"].rstrip("_RL") in ("knee", "elbow")])
    # khớp khó trước: xếp theo độ vừa khi đặt servo tại khớp mà chưa có khớp nào khác (thấp → trước)
    empty = np.zeros(al.shape, bool)
    alone = [place_direct(al, empty, kit, r)[0]["fit"] for r in rows]
    order = sorted(range(len(rows)), key=lambda i: alone[i])
    print("thứ tự:", [f"{rows[i]['name']}:{alone[i]:.2f}" for i in order], flush=True)
    res = {}
    for rnd in range(1 + ROUNDS):
        for i in order:
            r = rows[i]
            # khi đặt khớp i: mô-đun các khớp khác (bên phải + gương bên trái) là vật cản mềm; với khớp nằm trên cùng
            # nhánh (khớp này ở phía trên hay phía dưới khớp kia) thì khối quét theo tầm góc là vật cản cứng
            soft, hard = [], []
            for k, v in res.items():
                if k == r["name"]:
                    continue
                rk = rows[[q["name"] for q in rows].index(k)]
                soft.append(v[1])
                if not rk["central"]:
                    soft.append(v[1] * [-1, 1, 1])
                rel = related(rows, r, rk)
                if rel:
                    rg = POSE_RANGE.get(k, (0.0, 0.0))
                    side = sides(v[0], v[1], rk)[0 if rel == "below" else 1]
                    if len(side):
                        hard.append(revolve(side, np.array(v[0]["pivot"]), rk["axis"], 10.0,
                                            (min(rg[0], -rg[1]), max(rg[1], -rg[0]))))
            occ = al.occ_from(soft)
            al.hard = al.occ_from(hard) if hard else None
            al.side_x = None if r["central"] else 1.0
            res[r["name"]] = place(al, occ, kit, r)
            al.side_x = None
            al.hard = None
        summary = " ".join(f"{k}:{v[0]['fit']:.2f}/{v[0]['clash']:.2f}" for k, v in res.items())
        print(f"lượt {rnd}: {summary}", flush=True)

    joints, meshes = [], []
    refl = np.diag([-1.0, 1, 1, 1])
    for r in rows:
        rec, world, ms = res[r["name"]]
        rec = dict(rec)
        rec["fit_thin"] = round(float(al.frac(world, margin=MARGIN_THIN)[0]), 3)
        joints.append(dict(id=len(joints) + 1, name=r["name"], parent=r["parent"], child=r["child"], **rec))
        wm = [_world_mesh(m, Mx) for m, Mx in ms]
        meshes += wm
        if not r["central"]:
            L = dict(rec)
            for k in ("pivot", "axis", "servo_center", "servo_axis"):
                if k in L:
                    L[k] = (np.array(L[k]) * [-1, 1, 1]).tolist()
            S = np.diag([-1.0, 1, 1, 1]); Sy = np.diag([1.0, -1, 1, 1])   # gương thế giới + đảo y riêng (mô-đun đối xứng y)
            for k in ("module_M", "hinge_M", "pod_M"):
                if k in L:
                    L[k] = np.round(S @ np.array(L[k]) @ Sy, 5).tolist()
            if L.get("train"):
                L["train"] = dict(L["train"], a=(np.array(L["train"]["a"]) * [-1, 1, 1]).tolist(),
                                  b=(np.array(L["train"]["b"]) * [-1, 1, 1]).tolist())
            L.pop("theta_deg", None); L.pop("flip", None)
            L["mirror_of"] = r["name"]
            wl = world * [-1, 1, 1]
            L["fit"] = round(float(al.frac(wl)[0]), 3)
            L["fit_thin"] = round(float(al.frac(wl, margin=MARGIN_THIN)[0]), 3)
            joints.append(dict(id=len(joints) + 1, name=r["name"][:-2] + "_L", parent=r["parent"].replace("_R", "_L"),
                               child=r["child"].replace("_R", "_L"), **L))
            for m in wm:
                mm = m.copy(); mm.apply_transform(refl); mm.invert()
                meshes.append(mm)
    out = dict(units="mm, deg", frame="Z up, robot faces +Y, +X = robot's right; rest pose = concept pose",
               margin_mm=MARGIN, fit_ok=FIT_OK, note="bên trái là ảnh gương bên phải qua mặt x = 0",
               servo_assumed=M.SERVOS["STS3032"]["assumed"], joints=joints)
    (vp / "joints.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    trimesh.util.concatenate(meshes).export(vp / "modules_preview.stl")
    write_report(vp, joints)


def _world_mesh(manifold, Mx):
    m = trimesh.Trimesh(*_mesh(manifold))
    m.apply_transform(Mx)
    return m


def write_report(vp, joints):
    lines = ["# VPII — độ vừa của mô-đun khớp (bước 3)", "",
             f"Vùng được phép: concept co vào {MARGIN} mm (cột \"vừa\"); cột \"vỏ mỏng\" là co vào {MARGIN_THIN} mm.",
             f"Cột \"chồng\": phần mô-đun lấn vào khối quét (trong tầm góc của các tư thế mẫu) của mô-đun khác: đây là ước"
             " lượng thận trọng (quét đối xứng, cả khối mô-đun); kết luận va chạm cuối cùng do `frame_check.py` mô phỏng 134 tư thế.",
             f"Đạt khi ≥ {FIT_OK:.0%} thể tích mô-đun nằm trong concept co {MARGIN_THIN} mm (vỏ giáp mỏng nhất: thành 1,4 + khe 0,3)"
             " và chồng ≤ 5 %. Cột \"vừa\" (lề 3,5) cho biết chỗ còn đủ dày cho trụ chốt của giáp.",
             "Kích thước servo theo người bán; trục ra, horn, ổ đỡ là giả định (`tools/frame/modules.py`).",
             "Bên trái là ảnh gương bên phải. `remote` = servo dời vào khâu cha/con, truyền bằng bánh răng hoặc trục nối.", "",
             "| # | Khớp | Servo | Mô-đun | Vừa | Vỏ mỏng | Chồng | Dịch tâm | Ghi chú |",
             "|---|---|---|---|---|---|---|---|---|"]
    n_ok = n_thin = 0
    for j in joints:
        ok = j["fit_thin"] >= FIT_OK and j["clash"] <= 0.05
        n_ok += j["fit"] >= FIT_OK and j["clash"] <= 0.05
        n_thin += ok
        note = ""
        if j["module"] == "passive":
            note = "ổ xoay bị động có ma sát, không servo (chỉnh tay)"
        elif j["module"] == "remote":
            note = (f"servo trong khâu {'cha' if j['servo_in'] == 'parent' else 'con'}, cách {j['offset_mm']} mm, "
                    f"{j['drive']}" + (f"; đặt tại khớp chỉ vừa {j['direct_fit']:.0%}" if j.get("direct_fit") is not None
                                         else "; chọn sẵn (khớp gập tầm rộng)"))
        lines.append(f"| {j['id']} | {j['name']} | {j['servo']} | {j['module']} | {j['fit']:.1%} | "
                     f"{j['fit_thin']:.1%}{'' if ok else ' ✗'} | {j['clash']:.1%} | {j['shift_mm']} | {note} |")
    lines += ["", f"**Đạt {n_thin}/{len(joints)} khớp** (lề {MARGIN_THIN} mm); {n_ok}/{len(joints)} còn đủ lề {MARGIN} mm.", ""]
    (vp / "modules_fit.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"đạt {n_thin}/{len(joints)} (lề {MARGIN_THIN}); {n_ok}/{len(joints)} còn lề {MARGIN}")


if __name__ == "__main__":
    main()

"""Bước 4b + 5 của khung VPII: dựng thân từng khâu từ mô-đun khớp, nối bằng thanh, sinh lỗ bắt giáp.

Mỗi khâu = các phần mô-đun thuộc nó + thanh nối (cây khung nhỏ nhất qua các điểm gắn) + thanh tới đầu mút (mũi bàn
tay, mũi/gót bàn chân, đỉnh đầu). Quy ước phần của từng khớp (hệ riêng: trục khớp = +Z):

  direct  : khâu cha giữ hộp servo (kèm thân servo trong bao), trụ ổ đỡ; khâu con giữ đĩa horn và
            - khớp xoay dọc chi, horn quay về phía khâu con: khâu con bắt thẳng vào đĩa horn;
            - còn lại: giá chữ U (hai càng ở hai đầu trục + thanh bắc ngoài vòng quay của hộp servo, bán kính R_b),
              càng phía ổ đỡ là chi tiết rời (lắp sau khi bỏ servo vào hộp).
            Thanh của khâu cha đi ra khỏi hộp theo hướng ngang trục, ra ngoài vòng R_b + 6 rồi mới tới đích.
  remote  : khâu giữ servo có hộp servo + hộp bánh răng (một đầu trục) + càng đối diện; khâu kia giữ lõi bản lề.
            Khớp xoay dọc chi (cổ tay): khâu cha có hộp servo và vòng ổ trục, khâu con có lõi trục.

Kết quả (frames/VPII): envelopes/<khâu>.stl (bao, có cả thân servo: để kiểm va chạm và khoét giáp),
links/<khâu>.stl (chi tiết in: đã khoét hốc servo, lỗ bắt giáp), parts/ (càng rời, bánh răng), hardpoints.json,
joints.json (bổ sung range_deg, kind, ratio, id theo VPI), poses.json + kin_check.py (chép từ VPI), frame_report.json.
Lệnh:  "$VIPLA_PY" docs/vipla/tools/frame/build_frame.py --vp docs/vipla/frames/VPII --vpi docs/vipla/frames/VPI"""
import argparse
import json
import math
import pathlib
import itertools
import os
import shutil
import sys

import numpy as np
import trimesh
import manifold3d as m3

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import modules as M  # noqa: E402
import kin_common as KCOM  # noqa: E402

BEAM_R = 5.0
BEAM_R_TORSO = 6.0
TORSO = {"pelvis", "abdomen", "chest"}
HOLE = "D3.1x5"
HOLE_D, HOLE_DEPTH = 3.1, 5.0
HP_STEP = 14.0          # khoảng cách mẫu dọc thanh khi tìm lỗ bắt giáp
HP_MIN_GAP = 12.0       # hai lỗ cùng hướng trên một khâu cách nhau tối thiểu
HP_REACH = 62.0         # mặt ngoài concept xa nhất tính từ thanh mà vẫn dựng trụ (cột) bắt giáp
POST_BACK = 5.4         # đầu cột cách mặt ngoài concept ≥ 5,4 mm trên cả vòng chân trụ: giáp 1,4 + trụ đỡ của giáp (khe 0,2 + lỗ sâu 3 + da 0,6) + dư
EXT_LEN = 4.6           # vùng trụ đỡ của giáp phía trên đầu cột: khoét theo tư thế như cột, bị cắt thì bỏ lỗ
POST_R = 3.5            # cột Ø7, lỗ Ø3,1 sâu 5 ở đầu cột
HP_PER_DIR = 6          # tối đa số lỗ mỗi hướng mỗi khâu
FORK_T = 3.0
CORE_CLEAR = 0.3
INSIDE = None           # concept co vào CLIP (manifold), đặt trong main
DEPTH = None            # hàm độ sâu trong concept (mm), đặt trong main
EXIT_ROTATE = False     # xoay thanh ra của hộp servo để không lộ ngoài concept (thử nghiệm: làm hỏng vai, tắt)
PARENT_BACK = {"sh_roll", "ankle_roll"}   # khâu cha bắt vào lưng hộp servo, không có thanh ra phía đối diện giá chữ U: thanh đó chĩa lên
                            # khỏi đỉnh vai 19 mm ở mọi hướng giá (gờ vai, 2026-12-21)
OUT_W = 30.0            # phạt phần giá chữ U lộ ra ngoài concept (mm³), so với chạm (mm³·tư thế). 3 → 30 ngày 2026-12-21:
                        # mục tiêu che phủ toàn bộ khung (giá chữ U vai chĩa lên khỏi vai, càng cổ chân chĩa ra ngoài)
CLIP = 1.8              # thanh/cột của khung nằm trong concept co vào 1,8 mm (giáp 1,4 + khe 0,3 + 0,1)


# ---------------------------------------------------------------- hình cơ bản
def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                               tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    me = man.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def xf(m, Mx):
    return m.transform([list(map(float, Mx[i, :4])) for i in range(3)])


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return m3.Manifold.cube(tuple(hi - lo)).translate(tuple(lo))


def disc(r, z0, z1, c=(0.0, 0.0), n=40):
    return m3.Manifold.cylinder(z1 - z0, r, r, n).translate((c[0], c[1], z0))


def rod(a, b, r, n=24, caps=True):
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    if L < 1e-6:
        return m3.Manifold.sphere(r, n)
    c = m3.Manifold.cylinder(L, r, r, n)
    R = trimesh.geometry.align_vectors([0, 0, 1], (b - a) / L)
    R[:3, 3] = a
    if not caps:
        return xf(c, R)
    return xf(c, R) + m3.Manifold.sphere(r, n).translate(tuple(a)) + m3.Manifold.sphere(r, n).translate(tuple(b))


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def tpt(Mx, p):
    return Mx[:3, :3] @ np.asarray(p, float) + Mx[:3, 3]


def tdir(Mx, d):
    return Mx[:3, :3] @ np.asarray(d, float)


def local_dir(Mx, d):
    return Mx[:3, :3].T @ np.asarray(d, float)


# ---------------------------------------------------------------- bánh răng thân khai m0,5
def gear_2d(z, m=0.5, bore=2.0, pa=20.0, n_pts=8):
    """Biên dạng bánh răng thân khai (đa giác 2D) và lỗ trục."""
    rp = z * m / 2; ra = rp + m; rf = rp - 1.25 * m; rb = rp * math.cos(math.radians(pa))
    def inv(a): return math.tan(a) - a
    a_p = math.acos(rb / rp)
    half = math.pi / (2 * z) + inv(a_p)                   # nửa góc bề dày răng tại vòng cơ sở
    pts = []
    for k in range(z):
        c = 2 * math.pi * k / z
        prof = []
        for i in range(n_pts + 1):
            r = rb + (ra - rb) * i / n_pts if rb > rf else rf + (ra - rf) * i / n_pts
            r = max(r, rb)
            al = math.acos(min(1.0, rb / r))
            th = half - inv(al)
            prof.append((r, th))
        left = [(r * math.cos(c - th), r * math.sin(c - th)) for r, th in prof]
        right = [(r * math.cos(c + th), r * math.sin(c + th)) for r, th in reversed(prof)]
        root_a = c - half - 0.0
        pts.append((rf * math.cos(root_a - math.pi / (2 * z) * 0.5), rf * math.sin(root_a - math.pi / (2 * z) * 0.5)))
        pts += left + right
        root_b = c + half
        pts.append((rf * math.cos(root_b + math.pi / (2 * z) * 0.5), rf * math.sin(root_b + math.pi / (2 * z) * 0.5)))
    return pts, bore


def gear_solid(z, t, m=0.5, bore=2.0):
    pts, bore = gear_2d(z, m, bore)
    cs = m3.CrossSection([pts]).simplify(0.001)
    g = m3.Manifold.extrude(cs, t)
    return g - disc(bore / 2, -1, t + 1)


# ---------------------------------------------------------------- phần của từng khớp
def link_targets(J, segs, ends):
    """Điểm đích của mỗi khâu (hướng thân khâu): tâm đoạn concept nếu có, không thì tâm các khớp của khâu."""
    pts = {}
    for j in J:
        for l in (j["parent"], j["child"]):
            pts.setdefault(l, []).append(np.array(j["pivot"], float))
    out = {}
    for l, ps in pts.items():
        if l in segs:
            out[l] = segs[l]
        elif l in ends:
            out[l] = np.mean([ends[l]] + ps, axis=0)
        else:
            out[l] = np.mean(ps, axis=0)
    return out


def joint_parts(j, target, u_off=None):
    """Trả về dict: parts[khâu] = list các khối (toạ độ thật), attach[khâu] = list điểm gắn thanh, pockets[khâu],
    loose = list (tên, khối) chi tiết rời, gears = list (tên, khối)."""
    P, Cc = j["parent"], j["child"]
    if j["module"] == "passive":                       # ổ xoay bị động: vòng ôm ở khâu cha, lõi ở khâu con
        Mh = np.array(j["hinge_M"])
        out = dict(parts={P: [], Cc: []}, attach={P: [], Cc: []}, pockets={P: [], Cc: []}, avoid={P: [], Cc: []},
                   loose=[], gears=[], notes=["ổ xoay bị động: lõi Ø10 trong vòng Ø20, ma sát bằng vòng O-ring Ø10×1,5 (?)"])
        ring = disc(10.0, -7.0, -1.0) - disc(5.0 + CORE_CLEAR, -8, 0)
        out["parts"][P].append(xf(ring, Mh)); out["parts"][Cc].append(xf(disc(5.0, -7.0, 7.0), Mh))
        out["attach"][P].append(tpt(Mh, [0, 0, -7.0])); out["attach"][Cc].append(tpt(Mh, [0, 0, 7.0]))
        return out
    sv = M.SERVOS[j["servo"]]
    A, B, C = sv["A"], sv["B"], sv["C"]
    W, FIT = M.WALL, M.FIT
    if u_off is None:
        u_off = j.get("bracket_off_deg", 0.0)
    P, Cc = j["parent"], j["child"]
    out = dict(parts={P: [], Cc: []}, attach={P: [], Cc: []}, pockets={P: [], Cc: []}, avoid={P: [], Cc: []},
               loose=[], gears=[], notes=[])
    if j["module"] == "direct":
        Mx = np.array(j["module_M"])
        x0, x1 = -sv["shaft_off"], A - sv["shaft_off"]
        zh = sv["horn_t"]
        r_rot = max(sv["horn_d"] / 2 + 1.0, 8.0)
        zi = -C - W - M.IDLER_T                                   # mặt ngoài trụ ổ đỡ
        pod = box([x0 - W, -B / 2 - W, -C - W], [x1 + W, B / 2 + W, -0.5])
        stub = disc(M.IDLER_D / 2, zi, -C - W + 0.01)
        corners = np.array([[x, y] for x in (x0 - W, x1 + W) for y in (-B / 2 - W, B / 2 + W)])
        R_pod = float(np.linalg.norm(corners, axis=1).max())
        R_b = R_pod + 4.5                                         # thanh bắc Ø7 quay ngoài góc hộp servo, khe 1 mm
        out["parts"][P] += [xf(pod, Mx), xf(stub, Mx)]
        pocket = box([x0 - FIT, -B / 2 - FIT, -C - FIT], [x1 + FIT, B / 2 + FIT, 1.0])
        out["pockets"][P].append(xf(pocket, Mx))
        out["pockets"][Cc].append(xf(disc(sv["horn_d"] / 2 + 0.2, -0.1, zh + 0.1), Mx))   # chỗ horn trong càng
        dc = local_dir(Mx, target[Cc] - np.array(j["pivot"]))
        dp = local_dir(Mx, target[P] - np.array(j["pivot"]))
        horn = disc(r_rot, 0.0, zh + M.CLEVIS_T)
        axial_c = bool(j.get("axial"))                    # khớp xoay dọc chi: horn luôn quay về khâu con (place_modules)
        if axial_c:
            out["parts"][Cc].append(xf(horn, Mx))
            out["attach"][Cc].append(tpt(Mx, [0, 0, zh + M.CLEVIS_T]))
            out["avoid"][P].append(xf(disc(r_rot + 1.0, -0.4, zh + M.CLEVIS_T + 30), Mx))
        else:
            u = unit(dc[:2])
            ca, sa = math.cos(math.radians(u_off)), math.sin(math.radians(u_off))
            u = np.array([ca * u[0] - sa * u[1], sa * u[0] + ca * u[1]])   # xoay hướng giá chữ U để tránh khâu khác
            ub = np.r_[u * R_b, 0.0]
            zt0, zt1 = zh, zh + M.CLEVIS_T
            zb0, zb1 = zi - M.CLEVIS_T - 0.3, zi - 0.3
            arm_t = m3.Manifold.batch_hull([disc(r_rot, zt0, zt1), disc(4.5, zt0, zt1, c=tuple(ub[:2]))])
            arm_b = m3.Manifold.batch_hull([disc(r_rot, zb0, zb1), disc(4.5, zb0, zb1, c=tuple(ub[:2]))])
            bar = disc(3.5, zb0, zt1, c=tuple(ub[:2]))
            out["parts"][Cc] += [xf(horn + arm_t + bar, Mx)]
            out["loose"].append((f"{Cc}__cang_{j['name']}", xf(arm_b, Mx), Cc))
            out["parts"][Cc].append(xf(arm_b, Mx))                # trong bao (để kiểm va chạm), in rời
            out["attach"][Cc].append(tpt(Mx, [ub[0], ub[1], (zb0 + zt1) / 2]))
            # chỗ dành cho giá chữ U quay: hình vành khăn, chỉ trong cung góc giá thật sự đi qua (tầm tư thế ± 15°)
            lo_, hi_ = j.get("pose_range", [-180.0, 180.0])
            sgn = 1.0 if Mx[:3, 2] @ np.asarray(j["axis"], float) > 0 else -1.0
            a0 = math.atan2(u[1], u[0])
            angs = np.radians(np.linspace(min(lo_, hi_) - 15, max(lo_, hi_) + 15, 24)) * sgn + a0
            Rw = R_b + 12.0
            wedge = m3.CrossSection([[(0.0, 0.0)] + [(Rw * math.cos(t), Rw * math.sin(t)) for t in angs]])
            if sgn < 0 or True:
                wedge = m3.CrossSection([[(0.0, 0.0)] + [(Rw * math.cos(t), Rw * math.sin(t)) for t in sorted(angs)]])
            wedge = m3.Manifold.extrude(wedge, zt1 - zb0 + 2.0).translate((0.0, 0.0, zb0 - 1.0))
            ring = disc(R_b + 6.0, zb0 - 0.5, zt1 + 0.5) - disc(R_pod + 0.5, zb0 - 1, zt1 + 1)
            avoid_local = ring ^ wedge if max(lo_, hi_) - min(lo_, hi_) < 300 else ring
            out["avoid"][P].append(xf(avoid_local, Mx))
            out["notes"].append("càng phía ổ đỡ in rời, bắt vào thanh bằng 2 chốt Ø2 (?)")
        # thanh khâu cha: đi ngang trục ra ngoài vòng quay rồi mới tới đích
        pc = np.array([(x0 + x1) / 2, 0.0, -C / 2])
        if axial_c or j["name"].rstrip("_RL") in PARENT_BACK:
            out["attach"][P].append(tpt(Mx, [pc[0], 0, -C - W]))
        else:
            up = -u                                   # thanh khâu cha ra phía đối diện thanh bắc của giá chữ U
            exit_pt = np.r_[up * (R_b + 6.0 + BEAM_R), pc[2]]
            if DEPTH is not None:                     # thanh ra ló khỏi concept: rút ngắn (vẫn ngoài vòng quay giá chữ U)
                for ext in (6.0, 4.0, 2.5, 1.5):
                    cand = np.r_[up * (R_b + ext + BEAM_R), pc[2]]
                    if DEPTH(tpt(Mx, cand)) >= BEAM_R + CLIP + 0.5:
                        exit_pt = cand
                        break
            if DEPTH is not None and not axial_c and EXIT_ROTATE:                     # đầu thanh phải nằm trong concept (không lộ ra ngoài giáp)
                need = BEAM_R + CLIP + 0.5
                a0 = math.atan2(up[1], up[0])
                for da in (0, 20, -20, 40, -40, 60, -60, 80, -80):
                    aa = a0 + math.radians(da)
                    cand = np.r_[math.cos(aa) * (R_b + 6.0 + BEAM_R), math.sin(aa) * (R_b + 6.0 + BEAM_R), pc[2]]
                    mid = (cand + pc) / 2
                    dcx = unit(dc[:2])
                    if da and float(np.dot(dcx, [math.cos(aa), math.sin(aa)])) > math.cos(math.radians(120)):
                        continue                      # không đi về phía thân khâu con (khâu con quay quanh đây)
                    if da and (rod(pc, cand, BEAM_R, 16) ^ avoid_local).volume() > 0.3:
                        continue                      # thanh khâu cha không được nằm trên đường quay của giá chữ U
                    if DEPTH(tpt(Mx, cand)) >= need and DEPTH(tpt(Mx, mid)) >= need:
                        exit_pt = cand
                        break
            out["parts"][P].append(rod(tpt(Mx, pc), tpt(Mx, exit_pt), BEAM_R))
            out["attach"][P].append(tpt(Mx, exit_pt))
    else:
        Mh = np.array(j["hinge_M"]); Mp = np.array(j["pod_M"])
        S = P if j["servo_in"] == "parent" else Cc
        O = Cc if S == P else P
        pod = box([-A / 2 - W, -B / 2 - W, -C / 2 - W], [A / 2 + W, B / 2 + W, C / 2 + W])
        # hốc servo mở ở mặt quay xa nhất khỏi các hướng thanh nối đi ra (về khớp và về thân khâu), để thanh còn bám vào thành
        c0 = tpt(Mp, [0, 0, 0])
        S_ = P if j["servo_in"] == "parent" else Cc
        outs = [unit(local_dir(Mp, np.array(j["pivot"]) - c0)), unit(local_dir(Mp, target[S_] - c0))]
        faces = [(ax_, sg_) for ax_ in range(3) for sg_ in (1, -1)]
        ax_, sg_ = min(faces, key=lambda f: max(sg_f * o[f[0]] for o in outs for sg_f in (f[1],)))
        lo_ = np.array([-A / 2 - FIT, -B / 2 - FIT, -C / 2 - FIT]); hi_ = -lo_
        if sg_ > 0:
            hi_[ax_] = [A, B, C][ax_] / 2 + W + 1.0
        else:
            lo_[ax_] = -([A, B, C][ax_] / 2 + W + 1.0)
        pocket = box(lo_, hi_)
        out["parts"][S].append(xf(pod, Mp)); out["pockets"][S].append(xf(pocket, Mp))
        out["attach"][S].append(tpt(Mp, [0, 0, 0]))
        hp = np.array(j["pivot"], float)
        if j.get("train"):
            tr = j["train"]; a, b = np.array(tr["a"]), np.array(tr["b"])
            end, off, gr, gt = tr["end"], tr["off"], tr["r"], tr["t"]
            la, lb = local_dir(Mh, a - hp), local_dir(Mh, b - hp)
            zg0, zg1 = (off - 1.0, off + gt + 1.0) if end > 0 else (-off - gt - 1.0, -off + 1.0)
            house = m3.Manifold.batch_hull([disc(gr + 2.0, zg0, zg1, c=tuple(la[:2])), disc(gr + 2.0, zg0, zg1, c=tuple(lb[:2]))])
            zf0, zf1 = (-off - FORK_T, -off) if end > 0 else (off, off + FORK_T)
            span = lb[:2] - la[:2]
            fe = la[:2] + unit(span) * min(np.linalg.norm(span), 14.0)
            fork = m3.Manifold.batch_hull([disc(6.5, zf0, zf1, c=tuple(la[:2])), disc(5.0, zf0, zf1, c=tuple(fe))])
            out["parts"][S] += [xf(house, Mh), xf(fork, Mh)]
            zc = (zf0 + zf1) / 2
            fork_end = tpt(Mh, [fe[0], fe[1], zc])
            out["parts"][S].append(rod(fork_end, tpt(Mp, [0, 0, 0]), 3.0))
            core = disc(5.0, -(off - 1.0 - CORE_CLEAR), off - 1.0 - CORE_CLEAR)
            out["parts"][O].append(xf(core, Mh))
            out["attach"][O].append(hp.copy())
            out["avoid"][S].append(xf(disc(9.0, -(off - 1.0), off - 1.0), Mh))
            # bánh răng: đường gấp khúc a → b, mỗi đoạn đúng 2r (răng ăn khớp), số đoạn chẵn
            L = np.linalg.norm(b - a)
            nseg = max(2, int(math.ceil(L / (2 * gr))))
            nseg += nseg % 2
            s = L / nseg
            h = math.sqrt(max(0.0, (2 * gr) ** 2 - s * s))
            uu = unit(lb[:2] - la[:2]); vv = np.array([-uu[1], uu[0]])
            zgear = (off + 0.0) if end > 0 else (-off - gt)
            for k in range(nseg + 1):
                c2 = la[:2] + uu * s * k + vv * (h if k % 2 else 0.0)
                g = gear_solid(int(round(2 * gr / 0.5)), gt - 0.4).translate((c2[0], c2[1], zgear + 0.2))
                out["gears"].append((f"{j['name']}__banhrang_{k}", xf(g, Mh)))
            out["notes"].append(f"chuỗi {nseg + 1} bánh răng m0,5 z{int(2 * gr / 0.5)}, trục Ø2 (thép), lệch zig-zag {h:.1f} mm")
        else:   # khớp xoay dọc chi: vòng ổ trục ở khâu cha, lõi trục ở khâu con
            ring = disc(10.0, -7.0, -1.0) - disc(5.0 + CORE_CLEAR, -8, 0)
            core = disc(5.0, -7.0, 7.0)
            out["parts"][S].append(xf(ring, Mh)); out["parts"][O].append(xf(core, Mh))
            out["parts"][S].append(rod(tpt(Mh, [0, 9.3, -4]), tpt(Mp, [0, 0, 0]), 2.9))
            out["attach"][O].append(tpt(Mh, [0, 0, 7.0]))
            out["notes"].append("trục nối Ø3 (thép) từ servo xuống lõi cổ tay, cặp bánh răng lệch tâm ở đầu servo (?)")
    return out


def rmat(a, deg):
    a = unit(a); t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def world(J, ang):
    """Ma trận thế giới của mỗi khâu ở tư thế ang (như kin_check.Rig)."""
    by_child = {j["child"]: j for j in J}
    parent = {"pelvis": "base", **{j["child"]: j["parent"] for j in J}}
    order = ["base", "pelvis"]
    while len(order) < len(parent) + 1:
        for c, p in parent.items():
            if c not in order and p in order:
                order.append(c)
    T = {"base": np.eye(4), "pelvis": np.eye(4)}
    for g in order[2:]:
        j = by_child[g]
        T[g] = T[parent[g]] @ KCOM.joint_matrix(j, ang)            # quay, theo (follow) hoặc trượt (slide)
    return T


def patch_kin_check(kc):
    """Bản kin_check của VPII: biến đổi khớp lấy từ tools/frame/kin_common.py (hiểu khớp theo và khớp trượt)."""
    old = ('R = rmat(j["axis"], ang.get(j["name"], 0.0)); c = np.asarray(j["pivot"], float)\n'
           '            M = np.eye(4); M[:3, :3] = R; M[:3, 3] = c - R @ c\n')
    assert old in kc, "kin_check của VPI đã đổi: sửa patch_kin_check"
    kc = kc.replace(old, "M = joint_matrix(j, ang)\n")
    tools = str(pathlib.Path(__file__).resolve().parent).replace("\\", "/")   # bản sao kin_check ở thư mục khác vẫn tìm được
    hdr = ("import sys as _sys\n_sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'frame'))\n"
           f"_sys.path.append({tools!r})\n"
           "from kin_common import joint_matrix  # noqa: E402\n")
    return kc.replace("\nclass Rig:", "\n" + hdr + "\n\nclass Rig:", 1)


def reconnect(fixed, rods, rb, min_vol=1500.0):
    """Khâu bị tách thành nhiều khối (thanh bị khoét chỗ dành): nối khối nhỏ vào khối lớn nhất bằng thanh ngắn nhất."""
    for _ in range(6):
        bl = sorted([q for q in (fixed + rods).decompose() if q.volume() > min_vol], key=lambda q: -q.volume())
        if len(bl) <= 1:
            break
        A = to_tm(bl[0]); B = to_tm(bl[1])
        pa = A.vertices[::max(1, len(A.vertices) // 3000)]
        from scipy.spatial import cKDTree
        d, i = cKDTree(B.vertices).query(pa)
        k = int(np.argmin(d))
        p, q = pa[k], B.vertices[i[k]]
        cp, cq = np.asarray(A.centroid), np.asarray(B.centroid)    # đầu thanh lùi vào trong mỗi khối 2 mm cho chắc
        rods = rods + rod(p + unit(cp - p) * 2.0, q + unit(cq - q) * 2.0, rb * 0.8)
    return rods


def hex_hole(p0, p1, af):
    """Lỗ lục giác (khoảng cách hai cạnh đối = af) từ p0 tới p1."""
    return to_man(trimesh.creation.cylinder(radius=af / math.sqrt(3), segment=[p0, p1], sections=6))


def nbody(m, min_vol=1500.0):
    """Số khối liền đáng kể của một khâu (bỏ mẩu cột bắt giáp bị cắt rời: sẽ bị loại khi xuất)."""
    return len([q for q in m.decompose() if q.volume() > min_vol])


def coarse(m, clear, pitch=0.4):
    """Khối quét dạng voxel (nở thêm `clear` mm), dựng lại mặt bằng marching cubes: số tam giác có giới hạn,
    tránh lưới phình to khi hợp hàng trăm bản sao."""
    import scipy.ndimage as nd
    from skimage import measure
    sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "armor-shell"))
    import make_shell as MS
    V, lo, pitch = MS.voxels(m, pitch)
    r = max(1, int(math.ceil(clear / pitch)))
    z, y, x = np.ogrid[-r:r + 1, -r:r + 1, -r:r + 1]
    V = nd.binary_dilation(np.pad(V, r + 1), (x * x + y * y + z * z) <= r * r)
    lo = lo - (r + 1) * pitch
    v, f, _, _ = measure.marching_cubes(np.pad(V, 1).astype(np.float32), 0.5)
    v = (v - 1) * pitch + lo + pitch / 2
    out = to_man(trimesh.Trimesh(v, f[:, ::-1], process=True))
    return out if out.status() == m3.Error.NoError else grow(m, clear)


def dense_poses(poses, steps=(0.25, 0.5, 0.75)):
    """Chuyển động liên tục: thêm các tư thế xen giữa (nội suy tuyến tính) từ tư thế nghỉ tới mỗi tư thế tĩnh, và giữa
    hai khung liên tiếp của chuỗi động tác motion_f*. Khoét theo tập này thì khi chạy thật giữa các tư thế cũng không chạm."""
    out = dict(poses)
    stat = [k for k in poses if not k.startswith("motion_")]
    mot = sorted([k for k in poses if k.startswith("motion_")])
    for k in stat:
        for t in steps:
            out[f"{k}@{t}"] = {j: v * t for j, v in poses[k].items()}
    prev = {}
    for k in mot:
        cur = poses[k]
        for t in (0.5,):
            keys = set(prev) | set(cur)
            out[f"{k}@{t}"] = {j: prev.get(j, 0.0) + (cur.get(j, 0.0) - prev.get(j, 0.0)) * t for j in keys}
        prev = cur
    return out


def grow(m, g):
    out = m
    for ax in range(3):
        for sg in (-g, g):
            t = [0.0, 0.0, 0.0]; t[ax] = sg
            out = out + m.translate(tuple(t))
    return out


def carve(links, prot, carv, J, poses, tol=0.3, clear=0.6, rounds=3, log=None, dry=False, carv_keep=None, loose_m=None):
    """Khoét phần thanh/cột (carv) theo khâu chạm nó qua các tư thế; phần mô-đun (prot) giữ nguyên.
    Mỗi vòng: tìm mọi cặp chạm qua mọi tư thế; với mỗi cặp, chọn khâu có phần thanh lấn nhiều hơn, khoét một lần theo
    hợp các vị trí của khâu kia (ở các tư thế chạm) nới `clear` mm. Chạm giữa hai phần mô-đun: trả về danh sách."""
    Ts = [world(J, {})] + [world(J, a) for a in poses.values()]
    names = ["dung_yen"] + list(poses)
    hard = {}
    carv_keep = carv_keep or {}
    loose_m = loose_m or {}
    for rnd in range(rounds):
        full = {l: prot[l] + carv[l] for l in links}
        coll = {}
        for k, T in enumerate(Ts):
            Q = {l: xf(full[l], T.get(l, np.eye(4))) for l in links}
            bb = {l: np.array(Q[l].bounding_box()) for l in links}
            for x, y in itertools.combinations(links, 2):
                A, B = bb[x], bb[y]
                if (A[:3] > B[3:]).any() or (B[:3] > A[3:]).any():
                    continue
                v = (Q[x] ^ Q[y]).volume()
                if v > tol:
                    coll.setdefault((x, y), []).append((v, k))
        changed = 0
        hard = {}
        for (x, y), lst in coll.items():
            v, kw = max(lst)
            T = Ts[kw]
            Txy = np.linalg.inv(T.get(x, np.eye(4))) @ T.get(y, np.eye(4))
            cx = (carv[x] ^ xf(full[y], Txy)).volume()
            cy = (carv[y] ^ xf(full[x], np.linalg.inv(Txy))).volume()
            px = (prot[x] ^ xf(prot[y], Txy)).volume()
            if px > tol:
                hard[(x, y)] = (round(px, 1), names[kw])
            if (cx <= tol and cy <= tol) or dry:
                continue
            done = False
            for tgt, oth in ((x, y), (y, x)) if cx >= cy else ((y, x), (x, y)):
                if (carv[tgt] ^ xf(full[oth], np.linalg.inv(T.get(tgt, np.eye(4))) @ T.get(oth, np.eye(4)))).volume() <= tol:
                    continue
                cb = np.array(carv[tgt].bounding_box())
                clip = box(cb[:3] - 2.0, cb[3:] + 2.0)           # chỉ giữ phần khâu kia gần chỗ cần khoét: lưới nhẹ
                sw = m3.Manifold.batch_boolean([xf(full[oth], np.linalg.inv(Ts[k].get(tgt, np.eye(4))) @ Ts[k].get(oth, np.eye(4))) ^ clip
                                                for _, k in lst], m3.OpType.Add)
                trial = carv[tgt] - coarse(sw, clear)
                lm = loose_m.get(tgt, m3.Manifold())
                if nbody(prot[tgt] + trial - lm) > nbody(prot[tgt] + carv[tgt] - lm):
                    continue                                       # khoét làm đứt khâu: không làm
                carv[tgt] = trial
                full[tgt] = prot[tgt] + carv[tgt]
                changed += 1; done = True
                break
            if not done:
                hard[(x, y)] = (round(max(cx, cy, px), 1), names[kw])
        # giữ đối xứng sau mỗi vòng: phải = phải ∩ gương(trái), trái = gương(phải); khâu giữa = nó ∩ gương nó
        MXv = (1.0, 0.0, 0.0)
        for l in links:
            lm = loose_m.get(l, m3.Manifold())
            if l.endswith("_R") and l[:-2] + "_L" in carv:
                cand = carv[l] ^ carv[l[:-2] + "_L"].mirror(MXv)
                if nbody(prot[l] + cand - lm) <= nbody(prot[l] + carv[l] - lm):
                    carv[l] = cand
                carv[l[:-2] + "_L"] = carv[l].mirror(MXv)
            elif not l.endswith("_L"):
                # khâu giữa: phần thanh giữ đối xứng, nhưng cột bắt giáp giữ nguyên dù không có cột gương (trước đây bị xoá
                # hết: hông/bụng/đầu mất gần hết lỗ, 2026-12-21)
                cand = carv[l] ^ carv[l].mirror(MXv)
                if l in carv_keep:
                    cand = cand + (carv[l] ^ carv_keep[l])
                if nbody(prot[l] + cand - lm) <= nbody(prot[l] + carv[l] - lm):
                    carv[l] = cand
        if log:
            log(f"khoét vòng {rnd}: {len(coll)} cặp chạm, khoét {changed}; chạm mô-đun–mô-đun {len(hard)} cặp: "
                + "; ".join(f"{x}×{y} {v[0]} mm³ ({v[1]})" for (x, y), v in sorted(hard.items(), key=lambda t: -t[1][0])), flush=True)
        if not changed:
            break
    return carv, hard


def choose_bracket_dirs(J, target, poses, offs=(0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180, 15, -15, 45, -45,
                                                75, -75, 105, -105), log=None):
    """Mỗi khớp direct có giá chữ U: chọn góc xoay của giá (và thanh khâu cha ở phía đối diện) để phần mô-đun của hai
    khâu không chạm phần mô-đun của khâu khác ở mọi tư thế. Bên trái lấy gương của bên phải (cùng góc)."""
    Ts = [world(J, {})] + [world(J, a) for a in poses.values()]
    base = {j["name"]: joint_parts(j, target, 0.0) for j in J}
    chosen = {}
    def others_prot(skip):
        d = {}
        for n, r in base.items():
            if n == skip:
                continue
            for l, ps in r["parts"].items():
                d.setdefault(l, []).extend(ps)
        return {l: m3.Manifold.batch_boolean(ps, m3.OpType.Add) for l, ps in d.items() if ps}
    for rnd in range(2):
        for j in J:
            if j["module"] != "direct" or j.get("axial") or j["name"].endswith("_L"):
                continue
            pairs = [j] + [q for q in J if q["name"] == j["name"][:-2] + "_L"]
            best = None
            for o in offs:
                rs = {q["name"]: joint_parts(q, target, -o if q["name"].endswith("_L") else o) for q in pairs}
                score = 0.0
                for q in pairs:
                    op = others_prot(q["name"])
                    mine = {l: m3.Manifold.batch_boolean(ps, m3.OpType.Add) for l, ps in rs[q["name"]]["parts"].items() if ps}
                    for ti, T in enumerate(Ts):
                        w = 1e5 if ti == 0 else 1.0              # chạm ở tư thế nghỉ: không chấp nhận
                        for l, m in mine.items():
                            Ml = xf(m, T.get(l, np.eye(4))); bm = np.array(Ml.bounding_box())
                            for k, mk in op.items():
                                Mk = xf(mk, T.get(k, np.eye(4))); bk = np.array(Mk.bounding_box())
                                if (bm[:3] > bk[3:]).any() or (bk[:3] > bm[3:]).any():
                                    continue
                                score += w * (Ml ^ Mk).volume()
                if INSIDE is not None:                # phần mô-đun lộ ra ngoài concept (sẽ lộ ra ngoài giáp): phạt
                    for q in pairs:
                        for ps in rs[q["name"]]["parts"].values():
                            for m_ in ps:
                                score += OUT_W * (m_ - INSIDE).volume()
                if best is None or score < best[0] - 1.0:
                    best = (score, o, rs)
                if score < 1.0:
                    break
            for q in pairs:
                base[q["name"]] = best[2][q["name"]]
                chosen[q["name"]] = float(-best[1] if q["name"].endswith("_L") else best[1])
            if log:
                log(f"   giá chữ U {j['name']}: xoay {best[1]:+d}°, chạm còn {best[0]:.0f} mm³·tư thế", flush=True)
    return {k: v for k, v in chosen.items() if v}


def mst(points):
    n = len(points)
    if n < 2:
        return []
    P = np.array(points)
    D = np.linalg.norm(P[:, None] - P[None], axis=2)
    used = {0}; edges = []
    while len(used) < n:
        best = None
        for i in used:
            for k in range(n):
                if k not in used and (best is None or D[i, k] < best[0]):
                    best = (D[i, k], i, k)
        edges.append((best[1], best[2])); used.add(best[2])
    return edges


# ---------------------------------------------------------------- lỗ bắt giáp
def hardpoints(link, env_full, seg_tm, env_link, others):
    dirs = {"+X": [1, 0, 0], "-X": [-1, 0, 0], "+Y": [0, 1, 0], "-Y": [0, -1, 0], "+Z": [0, 0, 1], "-Z": [0, 0, -1]}
    cands = []
    tm = to_tm(env_full)                       # mọi mặt của khâu (thanh, hộp servo, càng) đều có thể mọc cột
    pts, fi = trimesh.sample.sample_surface_even(tm, 2500, seed=1)
    nrm = tm.face_normals[fi]
    for name, d in dirs.items():
        d = np.array(d, float)
        m = nrm @ d > 0.85
        for p in pts[m]:
            cands.append((name, p, d))
    if not cands:
        return [], [], []
    pos = np.array([c[1] for c in cands]); dv = np.array([c[2] for c in cands])
    inside = seg_tm.contains(pos + dv * 0.5)     # gốc cột phải ở trong khối giáp (vùng khớp đồng trục là rỗng)
    # mặt trong của giáp trong tầm với: tia theo pháp tuyến trúng đoạn concept của khâu trong HP_REACH
    # khoảng tới mặt ngoài concept: nhỏ nhất trên cả vòng chân trụ đỡ của giáp (tâm + 6 tia ở bán kính 3,8 mm),
    # để trụ Ø7 của mảnh giáp nằm trọn trong vỏ kể cả khi mặt giáp nghiêng
    hit = np.full(len(pos), np.inf)
    helper = np.where(np.abs(dv[:, 0:1]) < 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 1.0, 0]]))
    e1 = np.cross(dv, helper); e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(dv, e1)
    offs = [np.zeros_like(dv)] + [(math.cos(t) * e1 + math.sin(t) * e2) * 3.8 for t in np.radians(np.arange(0, 360, 60))]
    for o in offs:
        loc, ri, _ = seg_tm.ray.intersects_location(pos + o + dv * 0.5, dv, multiple_hits=False)
        hh = np.full(len(pos), np.inf)
        if len(ri):
            hh[ri] = (np.asarray(loc).reshape(-1, 3) - (pos[ri] + o[ri])) @ np.zeros(3) + np.einsum(
                "ij,ij->i", np.asarray(loc).reshape(-1, 3) - (pos[ri] + o[ri]), dv[ri])
        hit = np.minimum(hit, hh)
    keep = []
    for i, (name, p, d) in enumerate(cands):
        if not inside[i] or not (POST_BACK + 1.0 < hit[i] < HP_REACH):
            continue
        tip = p + d * max(0.0, hit[i] - POST_BACK)
        post = rod(p - d * 1.0, tip, POST_R, 16, caps=False) if hit[i] - POST_BACK > 0.5 else None
        # cột + đầu lỗ không được chạm phần mô-đun của chính khâu hay bao các khâu khác
        probe = rod(p + d * 0.6, tip + d * 6.0, POST_R + 0.3, 12, caps=False)
        if (probe ^ env_link).volume() > 0.5 or any((probe ^ o).volume() > 0.05 for o in others):
            continue
        pull = rod(tip + d * 0.6, tip + d * 45.0, POST_R + 0.6, 12, caps=False)   # mảnh rút ra theo +d không vướng khung
        if (pull ^ env_link).volume() > 0.5:
            continue
        keep.append((name, tip, d, hit[i], post))
    out, posts, exts = [], [], []
    for name in dirs:
        ks = sorted([k for k in keep if k[0] == name], key=lambda k: k[3])
        chosen = []
        for k in ks:
            if len(chosen) < HP_PER_DIR and all(np.linalg.norm(k[1] - q[1]) >= HP_MIN_GAP for q in chosen):
                chosen.append(k)
        for i, k in enumerate(chosen):
            out.append(dict(id=f"{link}.{name}.{i}", link=link, pos=np.round(k[1], 2).tolist(),
                            normal=np.array(dirs[name], float).tolist(), hole=HOLE,
                            post_mm=round(float(max(0.0, k[3] - POST_BACK)), 1)))
            posts.append(k[4])
            exts.append(rod(k[1], k[1] + k[2] * EXT_LEN, POST_R + 0.5, 12, caps=False))
    return out, posts, exts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vp", required=True); ap.add_argument("--vpi", required=True)
    ap.add_argument("--skip-carve", action="store_true", help="bỏ bước khoét theo tư thế (chạy nhanh để xem chạm mô-đun)")
    ap.add_argument("--caps", default="", help="thư mục mảnh nửa góc (joint_armor.py): khung tránh chúng ở mọi tư thế")
    a = ap.parse_args()
    vp, vpi = pathlib.Path(a.vp), pathlib.Path(a.vpi)
    JJ = json.loads((vp / "joints.json").read_text(encoding="utf-8"))
    J = [j for j in JJ["joints"] if not j.get("follow")]
    FJ = [j for j in JJ["joints"] if j.get("follow")]          # khớp "theo" của mảnh nửa góc (joint_armor.py)
    old = {j["name"]: j for j in json.loads((vpi / "joints.json").read_text(encoding="utf-8"))["joints"]}
    for j in J:                                    # trường VPI để dùng lại kin_check, keepout, make_shell
        o = old[j["name"]]
        j.update(id=o["id"], kind=o["kind"], ratio=1.0, range_deg=o["range_deg"])
    J.sort(key=lambda j: j["id"])
    sk = json.loads((vp / "skeleton.json").read_text(encoding="utf-8"))
    sg = json.loads((vp / "segments.json").read_text(encoding="utf-8"))
    seg_tm = {p.stem: trimesh.load(p) for p in (vp / "segments").glob("*.stl")}
    segc = {k: np.asarray(v.center_mass) for k, v in seg_tm.items()}
    toe = np.array(sg["feet"]["toe"]); heel = np.array(sg["feet"]["heel"])
    ends = {"hand_R": np.array(sk["joints"]["hand_tip_R"]) + [0, 0, 8], "hand_L": np.array(sk["joints"]["hand_tip_L"]) + [0, 0, 8],
            "foot_R": toe, "foot_L": toe * [-1, 1, 1], "head": np.array(sk["joints"]["head_top"]) - [0, 0, 22]}
    target = link_targets(J, segc, ends)
    from scipy import ndimage as ndi
    ctm = trimesh.load(vp / "concept.stl")
    cvg = ctm.voxelized(1.0).fill(); cin = np.pad(cvg.matrix, 2); corg = cvg.transform[:3, 3] - 2.0
    cdist = ndi.distance_transform_edt(cin)
    def depth(q):
        i = np.rint(np.asarray(q) - corg).astype(int)
        if (i < 0).any() or (i >= np.array(cdist.shape)).any():
            return 0.0
        return float(cdist[tuple(i)])
    global DEPTH, INSIDE
    DEPTH = depth
    sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "armor-shell"))
    import make_shell as MS
    INSIDE = MS.erode(to_man(ctm), CLIP, pitch=0.5)

    poses = json.loads((vpi / "poses.json").read_text(encoding="utf-8"))
    rngs = {}
    for ang in poses.values():
        for k, v in ang.items():
            lo, hi = rngs.get(k, (0.0, 0.0)); rngs[k] = (min(lo, v), max(hi, v))
    for j in J:
        j.pop("bracket_off_deg", None)
        j["pose_range"] = [round(v, 1) for v in rngs.get(j["name"], (0.0, 0.0))]
    u_off = choose_bracket_dirs(J, target, poses, log=print)
    for j in J:
        if j["name"] in u_off:
            j["bracket_off_deg"] = u_off[j["name"]]
    parts, attach, pockets, avoid, loose, gears, notes = {}, {}, {}, {}, [], [], {}
    for j in J:
        r = joint_parts(j, target, u_off.get(j["name"], 0.0))
        if j["name"] in u_off:
            r["notes"].append(f"giá chữ U xoay {u_off[j['name']]:+.0f}° so với hướng khâu con để tránh khâu khác")
        for k, dst in (("parts", parts), ("attach", attach), ("pockets", pockets), ("avoid", avoid)):
            for l, v in r[k].items():
                dst.setdefault(l, []).extend(v)
        loose += r["loose"]; gears += r["gears"]; notes[j["name"]] = r["notes"]
    # đầu mút: kéo vào trong concept tới khi cách mặt ≥ bán kính thanh + CLIP (thanh không lộ ra ngoài giáp)
    sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "armor-shell"))
    import make_shell as MS
    def pull_in(q, c, need):
        q = np.asarray(q, float); c = np.asarray(c, float)
        for t in np.linspace(0, 1, 41):
            r_ = q + (c - q) * t
            if depth(r_) >= need:
                return r_
        return c
    extra = {"hand_R": [ends["hand_R"]], "hand_L": [ends["hand_L"]], "foot_R": [toe, heel],
             "foot_L": [toe * [-1, 1, 1], heel * [-1, 1, 1]], "head": [ends["head"]]}
    for l in extra:
        rb_ = BEAM_R_TORSO if l in TORSO else BEAM_R
        extra[l] = [pull_in(q, segc.get(l, q), rb_ + CLIP + 0.5) for q in extra[l]]
    inside = INSIDE
    bb = np.array(inside.bounding_box())
    outside = box(bb[:3] - 60, bb[3:] + 60) - inside
    links = sorted(set(parts) | set(attach))
    capm = {}
    if a.caps and pathlib.Path(a.caps).exists():
        for cp in sorted(pathlib.Path(a.caps).glob("*.stl")):
            capm[cp.stem] = to_man(trimesh.load(cp))
    env, beams_of = {}, {}
    for l in links:
        pts = attach.get(l, []) + extra.get(l, [])
        beams_of[l] = [(pts[i], pts[k]) for i, k in mst(pts)]
    # thanh nối bị khoét chỗ dành cho phần quay của khâu kề; phần mô-đun giữ nguyên
    carv_rods = {}
    loose_m = {}
    for nm, sl, owner in loose:
        loose_m[owner] = loose_m.get(owner, m3.Manifold()) + sl
    prot0 = {l: m3.Manifold.batch_boolean(parts.get(l, []), m3.OpType.Add) if parts.get(l) else m3.Manifold() for l in links}
    for l in links:
        rb = BEAM_R_TORSO if l in TORSO else BEAM_R
        others = m3.Manifold.batch_boolean([prot0[o] for o in links if o != l] + avoid.get(l, []) + [outside], m3.OpType.Add)
        segs = []
        for p, q in beams_of[l]:                   # thanh đi xuyên phần mô-đun của khâu khác: vòng qua một điểm trung gian
            best = None
            p, q = np.asarray(p, float), np.asarray(q, float)
            t = unit(q - p); n1 = unit(np.cross(t, [0.3, 0.5, 0.81])); n2 = np.cross(t, n1)
            cands = [None] + [((p + q) / 2 + (math.cos(a_) * n1 + math.sin(a_) * n2) * d)
                              for d in (6.0, 10.0, 14.0, 18.0) for a_ in np.radians(np.arange(0, 360, 45))]
            lo_ = np.minimum(p, q) - 30.0; hi_ = np.maximum(p, q) + 30.0
            local = others ^ box(lo_, hi_)                 # chỉ phần vật cản quanh thanh: tính nhanh
            for w in cands:
                rs = [rod(p, q, rb)] if w is None else [rod(p, w, rb), rod(w, q, rb)]
                v = sum((r_ ^ local).volume() for r_ in rs) + (0 if w is None else 1.0)
                if best is None or v < best[0]:
                    best = (v, rs)
                if v < 0.3:
                    break
            segs += best[1]
        rods = m3.Manifold.batch_boolean(segs, m3.OpType.Add) if segs else m3.Manifold()
        pl = parts.get(l, [])
        lm = loose_m.get(l, m3.Manifold())
        for av in avoid.get(l, []):                # chỉ khoét chỗ dành nếu khâu (không tính càng rời) vẫn liền một khối
            trial = rods - av
            if nbody(m3.Manifold.batch_boolean(pl + [trial], m3.OpType.Add) - lm) <= nbody(m3.Manifold.batch_boolean(pl + [rods], m3.OpType.Add) - lm):
                rods = trial
        rods = reconnect(m3.Manifold.batch_boolean(pl, m3.OpType.Add) - lm if pl else m3.Manifold(), rods, rb)
        if os.environ.get("VIPLA_DEBUG"):
            fx = m3.Manifold.batch_boolean(pl, m3.OpType.Add) - lm if pl else m3.Manifold()
            print("   khâu", l, "khối (mô-đun + thanh, bỏ càng rời):", nbody(fx + rods), "| mô-đun riêng:", nbody(fx), flush=True)
        env[l] = m3.Manifold.batch_boolean(pl + [rods], m3.OpType.Add)
        carv_rods[l] = rods
    # lỗ bắt giáp
    H = []
    EXT = {}
    KEEP_POSTS = {}
    seg_hp = {p.stem: trimesh.load(p) for p in (vp / "segments_ja").glob("*.stl")} if (vp / "segments_ja").exists() else {}
    refl = np.diag([-1.0, 1, 1, 1])
    for l in links:                                # bên phải + giữa thân; bên trái là gương (giáp trái/phải đối xứng)
        if l not in seg_tm or l.endswith("_L"):
            continue
        others = [env[o] for o in links if o != l] + list(capm.values())
        base = env[l]
        for nm, s, owner in loose:                 # không mọc cột trên chi tiết rời hay chỗ sẽ khoét hốc
            if owner == l:
                base = base - s
        for pk in pockets.get(l, []):
            base = base - pk
        hs, posts, exts = hardpoints(l, base, seg_hp.get(l, seg_tm[l]), env[l], others)
        H += hs
        print(f"   lỗ đề xuất {l}: {len(hs)}", flush=True)
        if not l.endswith("_R"):                   # khâu giữa thân: cột bắt giáp không phải đối xứng (xem carve)
            kp = [q for q in posts if q is not None] + list(exts)
            if kp:
                KEEP_POSTS[l] = m3.Manifold.batch_boolean(kp, m3.OpType.Add)
        pp = [q for q in posts if q is not None]
        if pp:
            env[l] = env[l] + m3.Manifold.batch_boolean(pp, m3.OpType.Add)
        for h, e in zip(hs, exts):
            EXT[h["id"]] = e
        if exts:
            env[l] = env[l] + m3.Manifold.batch_boolean(exts, m3.OpType.Add)
        if l.endswith("_R"):
            lm = l[:-2] + "_L"
            for h in hs:
                H.append(dict(h, id=h["id"].replace(l, lm, 1).replace(".+X.", ".tmpX.").replace(".-X.", ".+X.").replace(".tmpX.", ".-X."),
                              link=lm, pos=(np.array(h["pos"]) * [-1, 1, 1]).round(2).tolist(),
                              normal=(np.array(h["normal"]) * [-1, 1, 1]).tolist()))
            if pp or exts:
                pm = xf(m3.Manifold.batch_boolean(pp + exts, m3.OpType.Add), refl)
                env[lm] = env[lm] + pm
            for h in H[-len(hs):] if hs else []:
                src = h["id"].replace(lm, l, 1).replace(".+X.", ".tmpX.").replace(".-X.", ".+X.").replace(".tmpX.", ".-X.")
                if src in EXT:
                    EXT[h["id"]] = EXT[src].mirror((1.0, 0.0, 0.0))
    # khoét theo tư thế: thanh nối và cột bắt giáp là phần khoét được; phần mô-đun giữ nguyên
    # thanh nối và cột bắt giáp khoét được, miễn khâu vẫn liền một khối; phần mô-đun giữ nguyên.
    # Chạm còn lại → giới hạn tầm của tư thế (frame_check.py --clamp-out)
    prot = {l: m3.Manifold.batch_boolean(parts.get(l, []), m3.OpType.Add) if parts.get(l) else m3.Manifold() for l in links}
    carv_all = {l: env[l] - prot[l] for l in links}
    for cn, cm in capm.items():                  # mảnh nửa góc: vật cản cố định khi khoét (không khoét chúng)
        prot[cn] = cm; carv_all[cn] = m3.Manifold()
    carv_all, hard = carve(links + list(capm), prot, carv_all, J + FJ, dense_poses(poses), log=print, loose_m=loose_m, rounds=1 if a.skip_carve else 3, dry=a.skip_carve, carv_keep=KEEP_POSTS)
    # vùng trụ đỡ của giáp (phần kéo dài trên đầu cột) bị khoét theo tư thế → lỗ đó sẽ bị quét: bỏ lỗ
    lost = []
    for h in list(H):
        e = EXT.get(h["id"])
        if e is None:
            continue
        v0 = e.volume()
        if v0 > 0 and (carv_all[h["link"]] ^ e).volume() < 0.9 * v0:
            lost.append(h["id"]); H.remove(h)
    for l in links:
        es = [EXT[h] for h in EXT if h.split(".")[0] == l]
        if es:
            carv_all[l] = carv_all[l] - m3.Manifold.batch_boolean(es, m3.OpType.Add)
    import collections as _co
    print(f"lỗ bỏ vì vùng trụ đỡ bị quét: {len(lost)}; còn {len(H)}; theo khâu {dict(_co.Counter(x.split('.')[0] for x in lost))}", flush=True)
    for l in links:                                # giữ đối xứng: bên phải chỉ giữ phần còn lại ở cả hai bên
        if l.endswith("_R") and l[:-2] + "_L" in carv_all:
            lm = loose_m.get(l, m3.Manifold())
            cand = carv_all[l] ^ carv_all[l[:-2] + "_L"].mirror((1.0, 0.0, 0.0))
            if nbody(prot[l] + cand - lm) <= nbody(prot[l] + carv_all[l] - lm):
                carv_all[l] = cand
    for l in links:                                # giao hai bên có thể làm đứt thanh: nối lại (chạm phát sinh → thu tầm tư thế)
        lm = loose_m.get(l, m3.Manifold())
        carv_all[l] = reconnect(prot[l] - lm, carv_all[l], BEAM_R_TORSO if l in TORSO else BEAM_R)
    # thanh và cột không được lộ ra ngoài giáp: cắt theo concept co vào CLIP mm (giữ nếu cắt làm đứt khâu)
    clipped = []
    for l in links:
        lm = loose_m.get(l, m3.Manifold())
        cand = carv_all[l] ^ inside
        n0 = nbody(prot[l] + carv_all[l] - lm)
        if nbody(prot[l] + cand - lm) <= n0:
            if (carv_all[l] - cand).volume() > 1.0:
                clipped.append(l)
            carv_all[l] = cand
        else:
            # cắt cả khâu làm đứt khâu (thường do một thanh chạy sát mặt ở chỗ hẹp): cắt từng mẩu lộ ra một,
            # mẩu nào cắt mà không làm đứt khâu thì cắt (2026-12-21: thanh cụt lộ trên vai, cạnh cổ chân, dưới đế)
            cur = carv_all[l]
            for c in sorted((carv_all[l] - inside).decompose(), key=lambda q: -q.volume()):
                if c.volume() < 1.0:
                    continue
                if nbody(prot[l] + (cur - c) - lm) <= n0:
                    cur = cur - c
            if (carv_all[l] - cur).volume() > 1.0:
                clipped.append(l + " (từng mẩu)")
            carv_all[l] = cur
    print("cắt phần thanh lộ ra ngoài:", clipped, flush=True)
    for l in links:                                # bên trái = gương bên phải, rồi khoét lại một vòng (thanh nối mới)
        if l.endswith("_L") and l[:-2] + "_R" in carv_all:
            carv_all[l] = carv_all[l[:-2] + "_R"].mirror((1.0, 0.0, 0.0))
    if not a.skip_carve:
        carv_all, hard2 = carve(links + list(capm), prot, carv_all, J + FJ, dense_poses(poses), log=print,
                                loose_m=loose_m, rounds=2, carv_keep=KEEP_POSTS)
        hard.update(hard2)
    for l in links:
        if l.endswith("_L") and l[:-2] + "_R" in carv_all:
            carv_all[l] = carv_all[l[:-2] + "_R"].mirror((1.0, 0.0, 0.0))
        env[l] = prot[l] + carv_all[l]
    rep = dict(links={}, loose=[], gears=0, hardpoints=0, notes=notes,
               module_clash=[dict(a=x, b=y, mm3=v, pose=pn) for (x, y), (v, pn) in sorted(hard.items(), key=lambda t: -t[1][0])])
    MX = (1.0, 0.0, 0.0)
    prts = {}
    for l in sorted(links, key=lambda q: q.endswith("_L")):      # bên trái làm sau: là gương của bên phải
        if l.endswith("_L") and l[:-2] + "_R" in prts:
            r = l[:-2] + "_R"
            env[l] = env[r].mirror(MX)
            prts[l] = prts[r].mirror(MX)
        else:
            prt = env[l]
            for pk in pockets.get(l, []):
                prt = prt - pk
            for h in H:
                if h["link"] == l:
                    p, n = np.array(h["pos"]), np.array(h["normal"])
                    prt = prt - hex_hole(p + n * 1.0, p - n * HOLE_DEPTH, HOLE_D)   # lỗ lục giác: chốt lục giác không xoay
            for nm, s_, owner in loose:
                if owner == l:
                    prt = prt - s_
            bl = sorted(prt.decompose(), key=lambda q: -q.volume())
            tiny = [q for q in bl if q.volume() < 2000.0]
            if tiny and len(bl) > len(tiny):
                prt = m3.Manifold.batch_boolean([q for q in bl if q.volume() >= 2000.0], m3.OpType.Add)
                rep.setdefault("dropped", {})[l] = [round(q.volume(), 1) for q in tiny]
            prts[l] = prt
    # lỗ nằm trên cột đã bị bỏ thì bỏ luôn
    H0 = H
    H = [h for h in H if (m3.Manifold.sphere(2.5, 12).translate(tuple(h["pos"])) ^ prts[h["link"]]).volume() > 1.0]
    print("lỗ bỏ vì cột đã bị bỏ:", dict(_co.Counter(h["link"] for h in H0 if h not in H)), flush=True)
    for d in ("envelopes", "links", "parts"):
        pd = vp / d
        if pd.exists():
            shutil.rmtree(pd)
        pd.mkdir()
    for l in links:
        to_tm(env[l]).export(vp / "envelopes" / f"{l}.stl")
        to_tm(prts[l]).export(vp / "links" / f"{l}.stl")
        rep["links"][l] = dict(volume_cm3=round(prts[l].volume() / 1000, 2), bodies=len(prts[l].decompose()),
                               holes=sum(h["link"] == l for h in H))
    # chi tiết rời và bánh răng: bên trái là gương bên phải
    def mir_name(nm):
        return nm.replace("_R", "_L")
    outp = {nm: s_ for nm, s_, owner in loose if not owner.endswith("_L")}
    outp.update({nm: g for nm, g in gears if "_L" not in nm})
    for nm in list(outp):
        if "_R" in nm:
            outp[mir_name(nm)] = outp[nm].mirror(MX)
    for nm, s_ in sorted(outp.items()):
        to_tm(s_).export(vp / "parts" / f"{nm}.stl")
    rep["loose"] = sorted(n for n in outp if "banhrang" not in n)
    rep["gears"] = sum("banhrang" in n for n in outp)
    rep["hardpoints"] = len(H)
    (vp / "hardpoints.json").write_text(json.dumps(H, indent=1, ensure_ascii=False), encoding="utf-8")
    JJ["joints"] = J + FJ
    (vp / "joints.json").write_text(json.dumps(JJ, indent=1, ensure_ascii=False), encoding="utf-8")
    kc = (vpi / "kin_check.py").read_text(encoding="utf-8")     # bản VPII: hiểu khớp "theo" (follow, mảnh nửa góc)
    kc = patch_kin_check(kc)
    (vp / "kin_check.py").write_text(kc, encoding="utf-8")
    shutil.copy(vpi / "poses.json", vp / "poses_vpi.json")     # bộ tư thế gốc của VPI (khoét khung theo bộ này)
    if not (vp / "poses.json").exists():                       # poses.json của VPII = bản thu tầm (frame_check --clamp-out)
        shutil.copy(vpi / "poses.json", vp / "poses.json")
    tot = sum(v["volume_cm3"] for v in rep["links"].values())
    rep["frame_volume_cm3"] = round(tot, 1)
    (vp / "frame_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    for l, v in rep["links"].items():
        print(f"{l:10s} {v['volume_cm3']:7.2f} cm³  khối {v['bodies']}  lỗ {v['holes']}")
    print("tổng", round(tot, 1), "cm³; lỗ bắt giáp", len(H), "; chi tiết rời", len(rep["loose"]), "; bánh răng", rep["gears"])


if __name__ == "__main__":
    main()

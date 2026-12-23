"""Giáp khớp đồng trục + mảnh nửa góc (poleyn / couter) cho khớp gập của VPII. Thiết kế:
docs/superpowers/specs/2026-12-20-sliding-armor-design.md

Với mỗi khớp gập (gối, khuỷu), trong hệ riêng của khớp (z = trục khớp, x = hướng khâu con lúc nghỉ):
  - Vùng khớp Z: khối tròn xoay bán kính R0(z) + 0,5 quanh trục, |z| ≤ hw (nửa bề rộng chi ở khớp). Phần concept
    trong Z bị bỏ khỏi đoạn của khâu cha và khâu con; thay bằng các lớp vỏ tròn xoay lồng nhau:
      khâu cha  : vành [R−1,4, R], R = R0 (vùng thường) hoặc R0 − 1,7 (dưới mảnh nửa góc), góc 90°…270° (nửa phía cha)
      khâu con  : vành [R−1,4, R], R = R0 − 1,7 (khớp gập một chiều) hoặc R0 − 3,4 (hai chiều), nửa phía con + lấn
                  sang phía cha 25° ở phía khép (luồn dưới vỏ khâu cha khi gập)
      mảnh nửa góc: vành [R0 − 1,4, R0] ở phía mở (có khe khi gập), rộng ±(½ tầm mở + 15°), cùng hai đĩa che hai bên
                  (rondel) ở |z| ∈ [hw − 1,4, hw], tâm có lỗ trục Ø3,2; quay quanh trục khớp bằng ½ góc khớp
                  (bộ vi sai bánh răng thẳng m0,5 trên mặt trong đĩa: hai bánh cố định với khâu cha và khâu con,
                  cặp bánh trung gian trên mảnh, cho góc mảnh = trung bình hai góc).
    Mặt tròn xoay quay trên chính nó → không va chạm, không cần khoét; các lớp lồng nhau → không hở khi gập.
  - Bên trái là gương bên phải.

Kết quả: frames/VPII/segments_ja/<khâu>.stl (đoạn concept đã thay vùng khớp, cho make_shell),
armors/Tusker/vpii/caps/<mảnh>.stl (mảnh nửa góc, đã là vỏ), joints.json thêm khớp theo (follow) cho khâu mảnh,
frames/VPII/joint_armor.json (thông số từng khớp).
Lệnh:  "$VIPLA_PY" docs/vipla/tools/frame/joint_armor.py --vp docs/vipla/frames/VPII --armor docs/vipla/armors/Tusker/vpii"""
import argparse
import json
import math
import pathlib
import shutil

import numpy as np
import trimesh
import manifold3d as m3

WALL = 1.4
STEP = 1.7            # thành 1,4 + khe 0,3 giữa hai lớp
OVER = 15.0           # độ chồng thêm của mảnh nửa góc mỗi phía (°)
W_MAX = 55.0          # nửa bề rộng lớn nhất của mảnh nửa góc (°)
R_NEAR = 0.75         # bán kính vùng khớp ≤ 0,75 × khoảng cách tới khớp bên cạnh
RONDEL_NEAR = 0.55    # bán kính đĩa che ≤ 0,55 × khoảng cách tới khớp bên cạnh
TUCK = 25.0           # khâu con luồn dưới khâu cha ở phía khép (°)
AXLE_D = 3.2
# khớp: (khớp phía khâu con, tên mảnh nửa góc hoặc None). Khuỷu: chỉ lớp đồng trục, không mảnh nửa góc — cánh tay
# concept quá ngắn (ổ xoay bắp tay cách khuỷu ~30 mm), mảnh và đĩa che chạm cơ cấu vai/bắp tay khi giơ tay.
JOINTS = {"knee": ("ankle_pitch", "kneecap"), "elbow": ("wrist", None)}


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    me = man.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def xf(m, M):
    return m.transform([list(map(float, M[i, :4])) for i in range(3)])


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame(j, child_pt):
    c = np.array(j["pivot"], float); ez = unit(j["axis"])
    d = np.asarray(child_pt, float) - c
    ex = unit(d - (d @ ez) * ez); ey = np.cross(ez, ex)
    M = np.eye(4); M[:3, 0] = ex; M[:3, 1] = ey; M[:3, 2] = ez; M[:3, 3] = c
    return M


def profile(P, M, hw_frac=0.92):
    """R0(z): bán kính concept quanh trục ở hai hướng vuông góc với chi (φ = ±90°), theo từng z (bước 1 mm)."""
    q = (P - M[:3, 3]) @ M[:3, :3]
    r = np.hypot(q[:, 0], q[:, 1]); phi = np.degrees(np.arctan2(q[:, 1], q[:, 0])); z = q[:, 2]
    zs, R = [], []
    for zz in np.arange(-40, 40.1, 1.0):
        s = (np.abs(z - zz) < 0.6) & (r < 45)
        vals = []
        for ph in (90.0, -90.0):
            t = s & (np.abs(((phi - ph + 180) % 360) - 180) < 12)
            if t.sum() > 3:
                vals.append(np.percentile(r[t], 98))
        if len(vals) == 2 and min(vals) > 8:
            zs.append(zz); R.append(float(np.mean(vals)))
    zs, R = np.array(zs), np.array(R)
    # nửa bề rộng: đoạn z liền quanh 0 có bán kính ≥ hw_frac · lớn nhất
    keep = R >= 0.65 * R.max()
    i0 = int(np.argmin(np.abs(zs)))
    lo = hi = i0
    while lo > 0 and keep[lo - 1]:
        lo -= 1
    while hi < len(zs) - 1 and keep[hi + 1]:
        hi += 1
    zs, R = zs[lo:hi + 1], R[lo:hi + 1]
    R = np.convolve(np.pad(R, 2, mode="edge"), np.ones(5) / 5, mode="valid")    # làm mượt
    return zs, R


def ring(zs, R, r_off, z0, z1, a0, a1, wall=WALL):
    """Vành tròn xoay: bán kính ngoài R(z) + r_off, dày wall, z ∈ [z0, z1], góc a0…a1 (°, ngược chiều kim đồng hồ)."""
    sel = (zs >= z0 - 1e-6) & (zs <= z1 + 1e-6)
    z, Ro = zs[sel], R[sel] + r_off
    if len(z) < 2:
        return m3.Manifold()
    outer = list(zip(Ro, z)); inner = list(zip(Ro - wall, z))[::-1]
    poly = [(float(x), float(y)) for x, y in outer + inner]
    span = (a1 - a0) % 360 or 360
    m = m3.Manifold.revolve(m3.CrossSection([poly]), 96, span)
    return m.rotate((0.0, 0.0, float(a0)))


def solid_rev(zs, R, r_off, z0, z1):
    sel = (zs >= z0 - 1e-6) & (zs <= z1 + 1e-6)
    z, Ro = zs[sel], R[sel] + r_off
    poly = [(0.0, float(z[0]))] + [(float(a), float(b)) for a, b in zip(Ro, z)] + [(0.0, float(z[-1]))]
    return m3.Manifold.revolve(m3.CrossSection([poly]), 96, 360.0)


def disc(r, z0, z1, hole=0.0):
    d = m3.Manifold.cylinder(z1 - z0, r, r, 96).translate((0.0, 0.0, z0))
    if hole:
        d = d - m3.Manifold.cylinder(z1 - z0 + 2, hole / 2, hole / 2, 24).translate((0.0, 0.0, z0 - 1))
    return d


def build(j, child_pt, P, seg_parent, seg_child, near, with_cap=True):
    """near: khoảng cách từ tâm khớp tới khớp gần nhất của khâu cha/khâu con (mm): giới hạn cỡ vùng khớp để
    mảnh nửa góc và đĩa che không chạm cơ cấu của khớp bên cạnh."""
    M = frame(j, child_pt)
    zs, R = profile(P, M)
    R = np.minimum(R, R_NEAR * near)
    hw = float(min(-zs[0], zs[-1]))
    lo, hi = j.get("pose_range", [0.0, 0.0])
    sgn = 1.0                                         # θ > 0 quay khâu con ngược chiều kim đồng hồ quanh +z
    open_pos = lo < -5      # phía φ = +90° mở khi θ < 0
    open_neg = hi > 5       # phía φ = −90° mở khi θ > 0
    bilateral = open_pos and open_neg
    # một mảnh nửa góc, ở phía mở nhiều hơn (phía còn lại: khe hở chỉ lộ khi gập ngược, như khớp hai chiều của Gunpla)
    if bilateral:
        if abs(lo) >= hi:
            open_neg = False
        else:
            open_pos = False
    w_pos = min(abs(lo) / 2 + OVER, W_MAX) if open_pos else 0.0
    w_neg = min(hi / 2 + OVER, W_MAX) if open_neg else 0.0
    zin = hw - WALL - 0.3                              # vành nằm trong hai đĩa che hai bên
    caps_sectors = []
    if not with_cap:
        open_pos = open_neg = False
    if open_pos:
        caps_sectors.append((90 - w_pos, 90 + w_pos))
    if open_neg:
        caps_sectors.append((-90 - w_neg, -90 + w_neg))
    # khâu cha: nửa trên 90…270, hạ STEP dưới mảnh nửa góc
    par = []
    a, b = 90.0, 270.0
    cuts = sorted([(s0 % 360, s1 % 360) for s0, s1 in caps_sectors])
    # chia cung 90…270 theo các cung của mảnh
    marks = [90.0, 270.0] + [x for s in caps_sectors for x in s]
    marks = sorted(set(m_ for m_ in [x % 360 if x % 360 >= 90 else x % 360 + 360 for x in marks] if 90 <= m_ <= 270))
    for s0, s1 in zip(marks[:-1], marks[1:]):
        mid = (s0 + s1) / 2
        under = any(in_arc(mid, c0, c1) for c0, c1 in caps_sectors)
        par.append(ring(zs, R, -STEP if under else 0.0, -zin, zin, s0, s1))
    parent_rings = m3.Manifold.batch_boolean([p for p in par if not p.is_empty()], m3.OpType.Add)
    # khâu con: nửa dưới −90…90 (+ lấn TUCK ở phía khép)
    c0_, c1_ = -90.0, 90.0
    if not open_pos:
        c1_ += TUCK
    if not open_neg:
        c0_ -= TUCK
    child_rings = ring(zs, R, -(2 * STEP if bilateral else STEP), -zin + STEP if bilateral else -zin,
                       zin - STEP if bilateral else zin, c0_, c1_)
    # mảnh nửa góc: vành ngoài ở các phía mở + hai đĩa che hai bên (rondel)
    caps = []
    r_side = min(float(np.interp(hw, zs, R)), RONDEL_NEAR * near)
    for s0, s1 in caps_sectors:
        caps.append(ring(zs, R, 0.0, -hw, hw, s0, s1))
    if with_cap:
        rond = disc(r_side, hw - WALL, hw, AXLE_D) + disc(r_side, -hw, -hw + WALL, AXLE_D)
        cap = m3.Manifold.batch_boolean(caps + [rond], m3.OpType.Add)
    else:
        cap = m3.Manifold()
    # vùng khớp (bỏ khỏi đoạn concept của hai khâu)
    zone = solid_rev(zs, R, 0.5, -hw - 0.5, hw + 0.5)
    zone_w = xf(zone, M)
    new_par = (seg_parent - zone_w) + xf(parent_rings, M)
    new_chi = (seg_child - zone_w) + xf(child_rings, M)
    info = dict(hw_mm=round(hw, 1), R0_mm=[round(float(R.min()), 1), round(float(R.max()), 1)], bilateral=bilateral,
                cap_sectors_deg=[[round(s0, 1), round(s1, 1)] for s0, s1 in caps_sectors], pose_range=[lo, hi],
                frame_M=np.round(M, 5).tolist())
    return new_par, new_chi, xf(cap, M), info


AXIAL = ["waist_yaw", "neck_yaw", "ua_yaw_R", "wrist_R", "sh_pitch_R"]   # khớp có khâu con nằm dọc trục quay (2026-12-21):
# mặt tách phẳng + cổ tròn xoay. Vai gập (sh_pitch) cũng vậy: cánh tay chìa theo trục x của khớp. Eo từng bị bỏ do nhầm
# (lỗ hông mất là lỗi cột khâu giữa không đối xứng trong build_frame, đã sửa).
AX_R_J = {"neck_yaw": 24.0, "sh_pitch_R": 40.0}   # bán kính vùng chia lại riêng (cổ nhỏ: không kéo vai/thang theo đầu)
AX_R, AX_H = 48.0, 25.0                          # vùng chia lại quanh tâm khớp: bán kính, nửa chiều dài dọc trục
COLLAR_IN, COLLAR_OUT = 8.0, 2.0                 # cổ của khâu con luồn vào dưới vỏ khâu cha 8 mm, lấn sang khâu con 2 mm


def axial_seam(j, Psurf, seg_parent, seg_child):  # Psurf: lưới concept
    """Khớp xoay dọc trục (cổ tay, xoay bắp tay, xoay eo): quay quanh trục giữ nguyên toạ độ dọc trục, nên nếu hai khâu
    tách nhau đúng bằng mặt phẳng vuông góc trục qua tâm khớp thì giáp hai bên không bao giờ chạm nhau dù hình gì.
    Chia lại concept quanh khớp theo mặt phẳng đó (khe 0,3 mm), rồi thêm cổ tròn xoay của khâu con luồn dưới vỏ khâu cha
    (bán kính ngoài = bán kính concept nhỏ nhất ở mỗi lát − 2,0 mm: vỏ 1,4 + khe 0,3 + 0,3): khe tách không lộ khung."""
    axr = AX_R_J.get(j["name"], AX_R)
    c = np.array(j["pivot"], float); ez = unit(j["axis"])
    cc = np.array(to_tm(seg_child).centroid)
    s = 1.0 if (cc - c) @ ez > 0 else -1.0; ez = ez * s                 # u > 0: phía khâu con
    ex = unit(np.cross(ez, [0.0, 0.0, 1.0]) if abs(ez[2]) < 0.9 else np.cross(ez, [1.0, 0.0, 0.0])); ey = np.cross(ez, ex)
    M = np.eye(4); M[:3, 0] = ex; M[:3, 1] = ey; M[:3, 2] = ez; M[:3, 3] = c
    us, Rs = [], []                                     # bán kính concept nhỏ nhất quanh trục: bắn 72 tia từ trục ra
    th = np.radians(np.arange(0, 360, 5.0))
    dirs = np.outer(np.cos(th), ex) + np.outer(np.sin(th), ey)
    for uu in np.arange(-COLLAR_IN, COLLAR_OUT + 0.01, 1.0):
        o = c + ez * uu
        loc, ri, _ = Psurf.ray.intersects_location(np.tile(o, (len(th), 1)), dirs, multiple_hits=False)
        if len(ri) == len(th):
            us.append(uu); Rs.append(min(float(np.linalg.norm(np.asarray(loc) - o, axis=1).min()), axr - 2.0))
    us, Rs = np.array(us), np.array(Rs)
    zone = xf(m3.Manifold.cylinder(2 * AX_H, axr, axr, 96).translate((0.0, 0.0, -AX_H)), M)
    U = seg_parent + seg_child
    hp = xf(m3.Manifold.cube((4 * AX_R, 4 * AX_R, 2 * AX_H), True).translate((0.0, 0.0, -AX_H - 0.15)), M)   # u < −0,15
    hc = xf(m3.Manifold.cube((4 * AX_R, 4 * AX_R, 2 * AX_H), True).translate((0.0, 0.0, AX_H + 0.15)), M)    # u > 0,15
    new_p = (seg_parent - zone) + (U ^ zone ^ hp)
    new_c = (seg_child - zone) + (U ^ zone ^ hc)
    collar = m3.Manifold()
    if len(us) >= 3:
        Ro = np.convolve(np.pad(Rs, 1, mode="edge"), np.ones(3) / 3, mode="valid") - 2.0
        Ro = np.full_like(Ro, Ro.min())                                   # trụ tròn đều: quay êm, dễ in
        collar = xf(ring(us, Ro + 0.0, 0.0, us[0], us[-1], 0.0, 360.0), M)
        new_c = new_c + collar
    info = dict(kind="axial", collar_R_mm=round(float(Ro.min()), 1) if len(us) >= 3 else None,
                collar_u_mm=[float(us[0]), float(us[-1])] if len(us) else None)
    return new_p, new_c, info


def in_arc(x, a, b):
    x, a, b = x % 360, a % 360, b % 360
    return a <= x <= b if a <= b else (x >= a or x <= b)


def merge(arm):
    """Đưa mảnh nửa góc vào bộ giáp sau make_shell: assembly/, armor_map.json, shell_report.json, runner_spec.json."""
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "armor-shell"))
    import make_shell as MS
    amap = json.loads((arm / "armor_map.json").read_text(encoding="utf-8"))
    rep = json.loads((arm / "shell_report.json").read_text(encoding="utf-8"))
    spec = json.loads((arm / "runner_spec.json").read_text(encoding="utf-8"))
    rep["parts"] = [p for p in rep["parts"] if not p.get("cap")]
    names = {"kneecap": "Giáp gối nửa góc", "elbowcap": "Giáp khuỷu nửa góc"}
    L = spec.setdefault("V", dict(title="Giáp Tusker · vàng (mảnh nửa góc)", color="#c9a227", parts=[]))
    L["parts"] = [q for q in L["parts"] if "caps" not in q[2]]
    for cp in sorted((arm / "caps").glob("*.stl")):
        tm = trimesh.load(cp)
        fn = cp.name
        shutil.copy(cp, arm / "assembly" / fn)
        amap[fn] = cp.stem
        base, side = cp.stem.rsplit("_", 1)
        w = MS.wall_rays(tm)
        rep["parts"].append(dict(file=fn, name=f"{names.get(base, base)} {'phải' if side == 'R' else 'trái'}", link=cp.stem,
                                 dir="+Y", color="V", pins=0, cross_removed_mm3=0.0, seam_pins=0, pin_ids=[], pins_lost=[],
                                 volume_cm3=round(tm.volume / 1000, 2), mass_g=round(tm.volume / 1000 * 1.15, 1),
                                 wall_mm_p1_p5_p50=w, thin_removed_mm3=0.0, watertight=bool(tm.is_watertight),
                                 sha256="", cap=True, failures=[],
                                 warnings=["gắn bằng trục khớp: trục thép Ø3 xuyên hai đĩa che hai bên và lõi bản lề; quay ½ góc khớp nhờ bộ vi sai bánh răng"]))
        L["parts"].append([f"V{len(L['parts']) + 1}", names.get(base, base), f"assembly/{fn}", "trục khớp"])
    (arm / "armor_map.json").write_text(json.dumps(amap, indent=1, ensure_ascii=False), encoding="utf-8")
    (arm / "shell_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    (arm / "runner_spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    print("đã thêm", len(list((arm / "caps").glob("*.stl"))), "mảnh nửa góc vào bộ giáp")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vp", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--merge", action="store_true", help="sau make_shell: đưa mảnh nửa góc vào bộ giáp")
    ap.add_argument("--poses", default=str(pathlib.Path(__file__).parents[2] / "frames" / "VPI" / "poses.json"))
    a = ap.parse_args()
    vp, arm = pathlib.Path(a.vp), pathlib.Path(a.armor)
    if a.merge:
        merge(arm)
        return
    JJ = json.loads((vp / "joints.json").read_text(encoding="utf-8"))
    J = [j for j in JJ["joints"] if not j.get("follow")]
    by = {j["name"]: j for j in J}
    rng = {}
    for ang in json.loads(pathlib.Path(a.poses).read_text(encoding="utf-8")).values():
        for k, v in ang.items():
            lo, hi = rng.get(k, (0.0, 0.0)); rng[k] = (min(lo, v), max(hi, v))
    for j in J:                                       # tầm góc dùng trong tư thế mẫu (quyết định phía mở của khớp)
        j.setdefault("pose_range", [round(v, 1) for v in rng.get(j["name"], (0.0, 0.0))])
    sk = json.loads((vp / "skeleton.json").read_text(encoding="utf-8"))
    concept = trimesh.load(vp / "concept.stl")
    P = concept.voxelized(1.0).fill().points
    src, dst = vp / "segments", vp / "segments_ja"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    capdir = arm / "caps"
    if capdir.exists():
        shutil.rmtree(capdir)
    capdir.mkdir(parents=True)
    report, follow = {}, []
    MX = (1.0, 0.0, 0.0)
    for base, (child_j, cap_name) in JOINTS.items():
        j = by[base + "_R"]
        child_pt = by[child_j + "_R"]["pivot"]
        sp = to_man(trimesh.load(dst / f"{j['parent']}.stl")); sc = to_man(trimesh.load(dst / f"{j['child']}.stl"))
        others = [np.array(q["pivot"]) for q in J if q["name"] != j["name"] and
                  (q["child"] in (j["parent"], j["child"]) or q["parent"] in (j["parent"], j["child"]))]
        near = min(np.linalg.norm(np.array(j["pivot"]) - o) for o in others)
        npar, nchi, cap, info = build(j, child_pt, P, sp, sc, near, with_cap=cap_name is not None)
        info["near_mm"] = round(float(near), 1)
        jl = by[base + "_L"]
        for side, (pm, cm, capm, jj) in (("R", (npar, nchi, cap, j)),
                                          ("L", (npar.mirror(MX), nchi.mirror(MX), cap.mirror(MX), jl))):
            to_tm(pm).export(dst / f"{jj['parent']}.stl")
            to_tm(cm).export(dst / f"{jj['child']}.stl")
            if cap_name is None:
                continue
            cl = f"{cap_name}_{side}"
            to_tm(capm).export(capdir / f"{cl}.stl")
            follow.append(dict(name=f"{cl}_follow", parent=jj["parent"], child=cl, pivot=jj["pivot"], axis=jj["axis"],
                               follow=jj["name"], ratio=0.5, kind="F",
                               range_deg=[r / 2 for r in jj.get("range_deg", jj["pose_range"])],
                               module="cap", servo=None))
        report[base] = info
    for name in AXIAL:
        j = by[name]
        sp = to_man(trimesh.load(dst / f"{j['parent']}.stl")); sc = to_man(trimesh.load(dst / f"{j['child']}.stl"))
        npar, nchi, info = axial_seam(j, concept, sp, sc)
        sides = [(j, npar, nchi)]
        if name.endswith("_R"):
            sides.append((by[name[:-2] + "_L"], npar.mirror(MX), nchi.mirror(MX)))
        for jj, pm, cm in sides:
            to_tm(pm).export(dst / f"{jj['parent']}.stl")
            to_tm(cm).export(dst / f"{jj['child']}.stl")
        report[name[:-2] if name.endswith("_R") else name] = info
    nid = max(j["id"] for j in J) + 1
    for k, f in enumerate(follow):
        f["id"] = nid + k
    JJ["joints"] = J + follow
    (vp / "joints.json").write_text(json.dumps(JJ, indent=1, ensure_ascii=False), encoding="utf-8")
    (vp / "joint_armor.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in report.items():
        if v.get("kind") == "axial":
            print(k, "xoay dọc trục: mặt tách phẳng, cổ R", v["collar_R_mm"], "u", v["collar_u_mm"])
        else:
            print(k, v["hw_mm"], v["R0_mm"], "hai chiều" if v["bilateral"] else "một chiều", v["cap_sectors_deg"])


if __name__ == "__main__":
    main()

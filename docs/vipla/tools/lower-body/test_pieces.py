"""Mảnh in thử của cả robot: thước lỗ, mỗi cỡ chốt chẻ một mối, gân ép, tai chụp vai, chén bi, một ổ khoá xoay; rồi các mối nửa dưới đã có từ trước.
make_print.py gọi build(). Mỗi mối cắt từ STL hiện tại bằng một hộp quanh chỗ hai mảnh lấn nhau (ngạnh hoặc gân ép), nên luôn khớp mẫu đang dùng; không lấn nhau thì dừng.

Mảnh cũ của nửa dưới (vpii-modular/lower-body/test-pieces) dùng lại nếu còn khớp khối hiện tại; khối đã đổi hình thì cắt lại đúng vùng đó."""
import manifold3d as m3
import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

import parts as P
import pose

OLD = P.TUSKER / "vpii-modular/lower-body/test-pieces"
# (bàn, thứ tự thử, mối nối, mảnh có chốt, mảnh nhận, nửa cạnh hộp mm, câu hỏi, cần thêm, ghi lại)
SPLIT = "Chốt bấm vào có gãy không, giữ được không, rút ra bấm lại 5 lần còn giữ không?"
JOINTS = [
    (1, 2, "chot-che-1,4", "h_neck_rod_l", ["h_neck_post"], 5.0, "Chốt chẻ Ø1,4 (nhỏ nhất). " + SPLIT, "", "gãy hay không, giữ được không, sau mấy lần"),
    (1, 2, "chot-che-1,6", "t_sternum_sleeve", ["t_sternum"], 5.0, "Chốt chẻ Ø1,6. " + SPLIT, "", "gãy hay không, giữ được không, sau mấy lần"),
    (1, 2, "chot-che-2,0-ngan", "t_side_badge", ["t_lower"], 5.0, "Chốt chẻ Ø2,0 loại ngắn, uốn 3,0 % (nhiều nhất ở nửa trên). " + SPLIT, "", "gãy hay không, giữ được không, sau mấy lần"),
    (1, 2, "chot-che-2,0-dai", "t_drum", ["t_chest_core"], 5.5, "Chốt chẻ Ø2,0 loại dài, dùng nhiều nhất (khoảng 120 chốt). " + SPLIT, "", "gãy hay không, giữ được không, sau mấy lần"),
    (1, 2, "chot-che-2,6", "a_upper_rear", ["a_upper_arm"], 6.0, "Chốt chẻ Ø2,6. " + SPLIT, "", "gãy hay không, giữ được không, sau mấy lần"),
    (1, 2, "chot-che-dia-chan", "foot_disc_out", ["foot_base"], 5.5, "Chốt chẻ uốn nhiều nhất cả robot (3,9 %, giới hạn tính 4 %). " + SPLIT, "", "gãy hay không, giữ được không, sau mấy lần"),
    (1, 3, "gan-ep-tam-vang-dui", "thigh_gold", ["thigh_bone"], 20.0, "Tấm vàng đùi chỉ giữ bằng ba gân ép 0,05 đến 0,08 mm: có chặt không, sau vài ngày còn chặt không?", "", "lực rút ngày 1 và sau vài ngày"),
    (1, 3, "tai-chup-vai", "a_cap_pin_front", ["a_cap", "a_cap_lid"], 5.0, "Chốt Ø1,2 ép vào tai chụp vai có nứt tai không? Nắp trong quay trơn trên chốt không?", "chốt thép Ø1,2 × 4,85", "nứt hay không, quay trơn không"),
    (1, 3, "chot-con-lan", "a_cap_groove_pin", ["a_upper_arm"], 4.5, "Chốt Ø1,0 ép vào má bắp tay có chặt không, đẩy sâu thêm 1 mm bằng que Ø0,8 được không?", "chốt thép Ø1,0 × 4,3; que Ø0,8", "chặt không, đẩy được không"),
    (1, 3, "chen-bi", "ball_stud_up", ["ankle_cup_upper_foot"], 9.0, "Chén miệng 2,90 bấm qua bi Ø3 có nứt không, có xoay trơn và không tuột không?", "chốt bi Ø3 thân Ø1,6, dây thép Ø1,2", "nứt hay không, lực giữ ngày 1 và sau vài ngày"),
    (2, 4, "khoa-xoay", "t_crunch_lock_ring", ["t_chest_core", "t_crunch_flange", "t_crunch_cover_disc"], 14.5, "Khoá xoay dùng ở 8 chỗ: xoay một phần tư vòng, bấm và giữ được không? Đĩa che có chỉ vào hết khi khoá đã đóng không?", "chốt thép Ø3 × 3,85 và Ø2 × 3,85", "xoay được không, giữ được không"),
    (2, 4, "luoi-giap", "a_blade_tip", ["a_blade_low"], 11.0, "Chuôi mũi lưỡi giáp có trượt vào và bấm không, có rơ không?", "", "bấm được không, rơ bao nhiêu"),
]
WHOLE_PIECE = {"thigh_gold", "foot_disc_out", "ankle_cup_upper_foot", "h_neck_rod_l", "t_sternum_sleeve", "t_side_badge", "a_upper_rear", "t_crunch_lock_ring", "t_crunch_flange", "t_crunch_cover_disc"}      # nhỏ: in cả mảnh thật
HALF = {"thigh_bone": 6.0}                                           # hộp cắt riêng cho mảnh nhận to
GAUGE = [("1,0", 1.0), ("1,2", 1.2), ("1,6", 1.6), ("2,0", 2.0), ("3,0", 3.0), ("4,0", 4.0)]
PLUS = [0.0, 0.03, 0.06, 0.10, 0.15]
SEAT = [9.00, 9.03, 9.06, 9.10]


def solid(m):
    return m3.Manifold(m3.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def mesh(g):
    q = g.to_mesh()
    t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False)
    t.merge_vertices()
    return t


def cut(n, c, half):
    """Phần của khối n trong hộp quanh c; nhiều mẩu rời thì giữ mẩu gần c nhất trong các mẩu đủ to."""
    g = solid(P.mesh(n))
    if n in WHOLE_PIECE:
        return g
    h = HALF.get(n, half)
    g = g ^ m3.Manifold.cube([2 * h] * 3).translate((np.asarray(c) - h).tolist())
    L = [q for q in g.decompose() if q.volume() > 3]
    if not L:
        raise SystemExit(f"DỪNG: hộp cắt của {n} rỗng")
    return min(L, key=lambda q: np.linalg.norm(mesh(q).vertices - c, axis=1).min() - 1e-3 * q.volume())


def way(a):
    """Hướng tháo của khối a trong hệ của chính nó: bước nhỏ nhất đưa nó vào."""
    i = min((i for i, s in enumerate(pose.ORDER[:pose.N], 1) if a in s["parts"] and pose.exit_dir(i) is not None), key=lambda i: len(pose.ORDER[i - 1]["parts"]))
    return pose.pose(pose.ORDER[i - 1].get("pose_deg", {}))[pose.BODY[a]][:3, :3].T @ pose.exit_dir(i)


def seat(a, b):
    """Tâm chỗ hai khối lấn nhau (ngạnh, gân ép); nhiều chỗ thì lấy chỗ lấn nhiều nhất.
    Ngạnh đã bấm xong thì nằm lọt trong hốc, không lấn: rút khối a ra tới 1 mm theo hướng tháo để ngạnh cấn vào lỗ."""
    d, g, h = way(a), solid(P.mesh(a)), solid(P.mesh(b))
    o, s = max(((g.translate((s * d).tolist()) ^ h, s) for s in (0.0, 0.2, 0.4, 0.7, 1.0)), key=lambda t: t[0].volume())
    L = sorted(o.decompose(), key=lambda q: -q.volume())
    if not L or o.volume() < 0.002:
        raise SystemExit(f"DỪNG: {a} và {b} không lấn nhau: không phải mối bấm hay ép")
    c = [np.array(q.bounding_box()).reshape(2, 3).mean(0) - s * d for q in L]
    near = [k for k in c if np.linalg.norm(k - c[0]) < 4]             # hai nửa ngạnh của cùng một chốt
    return np.mean(near, axis=0), o.volume()


def text(t, size, at):
    p = TextPath((0, 0), t, size=size, prop=FontProperties(family="Segoe UI", weight="bold"))
    o = m3.CrossSection()
    for q in p.to_polygons():
        if len(q) > 3:
            q = q[:-1] if np.allclose(q[0], q[-1]) else q
            a = (q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)).sum()
            c = m3.CrossSection([q if a > 0 else q[::-1]])
            o = (o - c) + (c - o)                                    # chẵn lẻ: lỗ trong chữ số 0, 6, 9
    return o.extrude(1.0).translate((*at, 0))


def gauge():
    """Thước lỗ dày 4 mm: mỗi hàng một cỡ chốt, mỗi cột nới thêm 0 đến 0,15 mm; hàng cuối là ổ bi Ø9."""
    W, T = 74.0, 4.0
    holes, marks, y = [], [], 5.0
    for t, d in reversed(GAUGE):
        y += max(d, 3.4) / 2 + 1.2
        for i, a in enumerate(PLUS):
            holes.append(m3.Manifold.cylinder(T + 2, (d + a) / 2, (d + a) / 2, 96).translate((19 + 11.5 * i, y, -1)))
        marks.append(text(t, 4.0, (3, y - 1.5)))
        y += max(d, 3.4) / 2 + 1.2
    for i, a in enumerate(PLUS):
        marks.append(text(f"+{a:.2f}"[1:] if a else "0", 3.0, (16.5 + 11.5 * i, y + 0.8)))
    y += 6
    s = y + 6.2
    for i, d in enumerate(SEAT):
        x = 11 + 17.3 * i
        holes += [m3.Manifold.cylinder(T, d / 2, d / 2, 128).translate((x, s, 1.0)), m3.Manifold.cylinder(T + 2, 3.2, 3.2, 64).translate((x, s, -1))]
        marks.append(text(f"{d:.2f}".replace(".", ","), 3.0, (x - 3.4, s + 6.2)))
    g = m3.Manifold.cube((W, s + 11, T))
    return mesh(g - m3.Manifold.batch_boolean(holes, m3.OpType.Add) - m3.Manifold.batch_boolean(marks, m3.OpType.Add).translate((0, 0, T - 0.4)))


def build(up, find, spill, old_table):
    """[(bàn, thứ tự, mối nối, tên tệp, khối hoặc None, lưới đã quay sang hướng in, câu hỏi, cần thêm, ghi lại, nguồn)]"""
    rows = [(1, 1, "thuoc-lo", "thuoc-lo", None, gauge(), "Chốt nào vừa lỗ nào? Lỗ in ra nhỏ đi bao nhiêu? Ổ bi Ø9 vừa ổ nào?", "chốt thép Ø1,0 · 1,2 · 1,6 · 2 · 3 · 4, ổ bi 9 mm, thước cặp", "với mỗi cỡ chốt: lỗ chặt nhất đẩy được bằng tay, và lỗ đầu tiên thấy rơ", "vẽ mới")]
    # thanh thử răng trục SCS0009 (bộ thân dưới) bỏ từ 24/12/2026: robot thử servo SG90, mem:decisions/cheap-servos
    for plate, order, name, a, hosts, half, ask, need, note in JOINTS:
        c, v = seat(a, hosts[0])
        print(f"  {name}: {a} vào {hosts[0]} tại {c.round(1)}, lấn {v:.3f} mm³", flush=True)
        for n in [a, *hosts]:
            if P.group(n) in ("S", "CK"):
                continue                                             # chốt thép: mua, không in
            rows.append((plate, order, name, f"{name}--{n}", n, up(n, mesh(cut(n, c, half))), ask, need, note, "cắt từ mẫu hiện tại"))
    for order, joint, ask, need, note in old_table:
        names = sorted(f for f in OLD.glob("*.stl") if f.stem.startswith(joint + "--"))
        if not names or joint in ("ball-cup",):
            continue
        pcs = {f.stem.split("--")[1]: trimesh.load(f) for f in names}
        for m in pcs.values():
            m.merge_vertices()
        cand = [np.eye(4)] + [find(m, P.mesh(n)) for n, m in pcs.items()]      # các mảnh của một mẫu nối nằm chung một hệ trục
        M = min(cand, key=lambda M: sorted(spill(m, P.mesh(n), M) for n, m in pcs.items())[0] + sum(spill(m, P.mesh(n), M) for n, m in pcs.items()))
        for n, m in pcs.items():
            lost, q = spill(m, P.mesh(n), M), m.copy()
            q.apply_transform(M)
            src = "bộ thân dưới, còn khớp"
            if lost > 0.005:                                         # khối đã đổi hình: cắt lại đúng vùng cũ
                lo, hi = q.bounds
                g = solid(P.mesh(n)) ^ m3.Manifold.cube((hi - lo + 0.02).tolist()).translate((lo - 0.01).tolist())
                q, src = mesh(max(g.decompose(), key=lambda k: k.volume())), f"cắt lại: khối đã đổi hình ({lost * 100:.1f} % mảnh cũ nằm ngoài)"
            rows.append((2, 4 + order, joint, f"{joint}--{n}", n, up(n, q), ask, need, note, src))
    return rows

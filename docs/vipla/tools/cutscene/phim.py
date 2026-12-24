"""Đoạn phim thử 6 giây "nhát chém" (180 khung, 30 khung/giây), khớp giây 96–102 của nhạc; kiếm chạm đúng khung 120.

    blender -b robot.blend -t 4 -P docs/vipla/tools/cutscene/phim.py -- <thư mục tạm> <A|B|C> <thư mục ra> [tỉ lệ %] [khung đầu] [khung cuối] [bước] [--that]

A 0–55 cận mặt, robot ngẩng lên · B 56–111 toàn cảnh sau lưng, bầy quái thú lao tới, vung kiếm · C 112–179 chém, chậm lại"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from canh import *
from that import da_that, dung_that, giap_that, khoi_that, pho_that, tach_den, troi_that

a = [x for x in sys.argv[sys.argv.index("--") + 1:] if x != "--that" and not x.startswith("--mau=")]
MAU = next((int(x[6:]) for x in sys.argv if x.startswith("--mau=")), 0)       # số mẫu mỗi điểm ảnh, kiểu thật
SHOT, OUT, PCT = a[1], a[2], int(a[3]) if len(a) > 3 else 100
CUT = dict(A=(0, 55), B=(56, 111), C=(112, 179))[SHOT]
K0, K1, BUOC = (int(a[4]) if len(a) > 4 else CUT[0]), (int(a[5]) if len(a) > 5 else CUT[1]), int(a[6]) if len(a) > 6 else 1
F0, F1, HIT = max(0, CUT[0] - 2), min(179, CUT[1] + 2), 120
AN = json.load(open(S + "/anim.json"))
sc = lambda M: Matrix([[*r[:3], r[3] * U] for r in M[:3]] + [[0, 0, 0, 1]])
muot = lambda x: x * x * (3 - 2 * x)
kep = lambda x, u, v: min(1, max(0, (x - u) / (v - u)))


def khoa(o, M, k, cu):
    q = M.to_quaternion()
    if o.name in cu:
        q.make_compatible(cu[o.name])
    cu[o.name] = q
    o.rotation_mode, o.location, o.rotation_quaternion = "QUATERNION", M.translation, q
    o.keyframe_insert("location", frame=k), o.keyframe_insert("rotation_quaternion", frame=k)


def robot_dong():
    cu, P = {}, {b: D.objects["khau_" + b] for b in AN["khung"][0]["khau"] if "khau_" + b in D.objects}
    for k in range(F0, F1 + 1):
        A = AN["khung"][k]
        khoa(D.objects["robot"], sc(A["root"]), k, cu)
        for b, o in P.items():
            khoa(o, sc(A["khau"][b]), k, cu)


def diem(b, p, k):
    """Toạ độ cảnh của điểm p (đơn vị cảnh, lúc đứng thẳng) trên khâu b ở khung k."""
    A = AN["khung"][k]
    return sc(A["root"]) @ sc(A["khau"][b]) @ Vector(p)


def dang_chay(p, r, run=1.0, ham=22):
    c = lambda d, A: A * run * math.sin(p + d)
    return {"vaiT": (c(0, 34), 0, 0), "cangT": (c(1.2, -28) - 8, 0, 0), "vaiP": (c(2.5, 34), 0, 0), "cangP": (c(3.7, -28) - 8, 0, 0), "duiT": (c(3.4, 32), 0, 0), "ongT": (c(4.4, 26), 0, 0), "duiP": (c(5.6, 32), 0, 0), "ongP": (c(6.6, 26), 0, 0),
            "hong": (c(3.2, 7), 0, 0), "nguc": (c(0.5, 9), 0, 4 * math.sin(p / 2 + r)), "co": (c(2.6, 9) - 6, 0, 6 * math.sin(p / 2 + r)), "dau": (c(3.1, 8) + 4, 0, 0), "ham": (-ham - 9 * math.sin(p * 0.7 + r), 0, 0),
            "duoi1": (8 + c(1, 8), 0, 12 * math.sin(p / 2)), "duoi2": (0, 0, 18 * math.sin(p / 2 - 0.8)), "duoi3": (0, 0, 22 * math.sin(p / 2 - 1.6))}


def quai(s, ham, seed=0):
    """Quái thú diễn theo hàm(khung) -> (vị trí, góc (x, y, z) độ, dáng)."""
    ao, cu = beast(0, 0, 0, s, {}), {}
    ao.name = f"quai{seed}"
    B3 = {n: ao.pose.bones[n].bone.matrix_local.to_3x3() for n in dang_chay(0, 0)}
    for k in range(F0, F1 + 1):
        vt, g, pose = ham(k)
        khoa(ao, Matrix.Translation(vt) @ Euler([math.radians(v) for v in g]).to_matrix().to_4x4(), k, cu)
        for n, e in pose.items():
            p, R = ao.pose.bones[n], B3[n]
            q = (R.inverted() @ Euler([math.radians(v) for v in e]).to_matrix() @ R).to_quaternion()
            if n in cu:
                q.make_compatible(cu[n])
            cu[n] = q
            p.rotation_mode, p.rotation_quaternion = "QUATERNION", q
            p.keyframe_insert("rotation_quaternion", frame=k)
    ao.scale = (s,) * 3
    return ao


def bay(n, y0, dy, v, seed, x_rong=2.4):
    g = np.random.default_rng(seed)
    for i in range(n):
        x, y, s, ph, sp = (-1, 1)[i % 2] * g.uniform(0.8, x_rong), y0 + i * dy + g.uniform(-0.4, 0.4), g.uniform(0.6, 0.95), g.uniform(0, 6), g.uniform(0.9, 1.1)
        quai(s, lambda k, x=x, y=y, ph=ph, sp=sp: ((x + 0.12 * math.sin(k / 17 + ph), y - v * sp * (k - CUT[0]) / 30, 0.10 * abs(math.sin(ph + k * 0.17 * sp))), (0, 0, 180 + 5 * math.sin(k / 23 + ph)), dang_chay(ph + k * 0.34 * sp, ph)), seed * 100 + i)


def hien(o, k):
    """Chỉ hiện ở đúng khung k."""
    for f, h in ((k - 1, True), (k, False), (k + 1, True)):
        o.hide_render = h
        o.keyframe_insert("hide_render", frame=f)


def may(ham, lens, fst=2.8):
    """ham(k) -> (vị trí, điểm nhìn, nghiêng độ, điểm lấy nét)."""
    c = D.cameras.new("c")
    o, cu = obj("c", c), {}
    c.lens, c.sensor_width, c.clip_start, c.clip_end, SC.camera = lens, 36, 0.02, 400, o
    c.dof.use_dof, c.dof.aperture_fstop = True, fst
    for k in range(F0, F1 + 1):
        vt, nhin, ng, net = ham(k)
        q = (Vector(nhin) - Vector(vt)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), math.radians(ng))
        khoa(o, Matrix.Translation(vt) @ q.to_matrix().to_4x4(), k, cu)
        c.dof.focus_distance = (Vector(net) - Vector(vt)).length
        c.dof.keyframe_insert("focus_distance", frame=k)
    quay_lua(o)


def vat_kiem(k0, k1, dai=7):
    """Vệt sáng đi đúng theo lưỡi kiếm: quét từ mút tới giữa lưỡi qua các khung vừa rồi."""
    m = D.materials.new("vet")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"                                  # kiểu DITHERED làm vệt sáng lấm tấm
    nt = m.node_tree
    nt.nodes.clear()
    o, em, tr, mx, at = node(nt, "OutputMaterial"), node(nt, "Emission"), node(nt, "BsdfTransparent"), node(nt, "MixShader"), node(nt, "Attribute", attribute_name="a")
    em.inputs[0].default_value, em.inputs[1].default_value = (0.35, 0.72, 1, 1), 6 if THAT else 26
    nt.links.new(at.outputs["Fac"], mx.inputs[0]), nt.links.new(tr.outputs[0], mx.inputs[1]), nt.links.new(em.outputs[0], mx.inputs[2]), nt.links.new(mx.outputs[0], o.inputs[0])
    X1, X2 = (np.array(AN["kiem_min"][n]) for n in ("mut", "giua"))
    lay = lambda X, x: np.array([np.interp(x * 8, np.arange(len(X)), X[:, i]) for i in range(3)])
    for k in range(k0, k1 + 1):
        V, F, W, n, lop = [], [], [], 48, 5
        for i in range(n + 1):
            u = i / n
            p, q = lay(X1, k - dai * (1 - u)), lay(X2, k - dai * (1 - u))
            toc = np.linalg.norm(lay(X1, k - dai * (1 - u) + 0.25) - lay(X1, k - dai * (1 - u) - 0.25)) * 2
            for j in range(lop):
                w = j / (lop - 1)
                V.append((p + (q - p) * w * 0.75).tolist())
                W.append(float(np.clip(toc / 0.28, 0, 1) * u ** 1.6 * (1 - w) ** 2.2) * (0.38 if THAT else 1))
                if i and j:
                    e = i * lop + j
                    F.append((e - lop - 1, e - 1, e, e - lop))
        me = D.meshes.new("vet")
        me.from_pydata(V, [], F)
        me.attributes.new("a", "FLOAT", "POINT").data.foreach_set("value", W)
        me.materials.append(m)
        o_ = obj("vet", me)
        o_.visible_shadow = False
        hien(o_, k)


def toe_lua(c, n, k0, k1, huong, v, m, seed, nhip, song=1.1, to=0.012):
    """Tia lửa bắn ra từ điểm c, rơi theo trọng lực, tắt dần; nhip(khung) là thời gian đã trôi (giây) có tính làm chậm."""
    g = np.random.default_rng(seed)
    d = g.standard_normal((n, 3))
    d = d / np.linalg.norm(d, axis=1, keepdims=True) * 0.75 + np.array(huong)
    v0, L, W = d * v * g.uniform(0.25, 1, (n, 1)) ** 1.5, song * g.uniform(0.3, 1, n), to * g.uniform(0.4, 1, n)
    for k in range(k0, k1 + 1):
        t = nhip(k)
        s = t < L
        if not s.any():
            continue
        e = np.exp(-2.2 * t)
        p = np.array(c) + v0 * (1 - e) / 2.2 + [0, 0, -0.9 * t * t]
        vt = v0 * e + [0, 0, -1.8 * t]
        p[:, 2] = np.maximum(p[:, 2], 0.02)
        w = np.cross(vt, np.array(c) + [6, 1, 0] - p)
        w = w / (np.linalg.norm(w, axis=1, keepdims=True) + 1e-6) * (W * np.clip(1 - t / L, 0, 1) ** 0.5)[:, None]
        q = np.concatenate([p - w, p + w, p + vt * 0.045 + w * 0.2, p + vt * 0.045 - w * 0.2], 1)[s].reshape(-1, 3)
        me = D.meshes.new("tl")
        me.from_pydata(q.tolist(), [], [(i, i + 1, i + 2, i + 3) for i in range(0, len(q), 4)])
        me.materials.append(m)
        o = obj("tl", me)
        o.visible_shadow = False
        hien(o, k)


def tan(c, n, r, seed, troi=(0.35, -0.25, 0.7)):
    """Tàn lửa bay lơ lửng, trôi theo gió nóng."""
    i = len(D.objects)
    sparks(c, n, r, D.materials.get("tan") or emis("tan", (1, 0.35, 0.07), 26), 0.007, 2.5, seed, troi)
    o = D.objects["tl"] if "tl" in D.objects else D.objects[-1]
    o.name = f"tan{seed}"
    for k in (F0, F1):
        o.location = Vector(troi) * ((k - F0) / 30)
        o.keyframe_insert("location", frame=k)


def anh_kinh(k, x, e, rong=0.30, cao=1.9, mau=(0.62, 0.78, 1)):
    """Dải đèn mảnh đặt đúng hướng phản chiếu để mặt kính đen có vệt bóng chạy qua ở khung k; chỉ tạo ánh bóng, không rọi sáng giáp."""
    SC.frame_set(k)
    M, cam_ = D.objects["h_visor"].matrix_world, SC.camera.matrix_world.translation
    n, p = (M.to_3x3() @ Vector((6 * x, 1, 0))).normalized(), M @ Vector((x, 0.095, -0.03))
    v = (p - cam_).normalized()
    l = area(p + (v - 2 * v.dot(n) * n) * 3, p, rong, e, mau, 1).data
    l.shape, l.size, l.size_y, l.diffuse_factor = "ELLIPSE", rong, cao, 0


THAT = "--that" in sys.argv                                              # phố, giáp, trời, ánh sáng kiểu thật (that.py + hau_ky.py)
if THAT:
    pho_that(str(pathlib.Path(__file__).resolve().parents[4] / "env/cache/cutscene/nha")), troi_that(), giap_that(), robot_dong()
    smoke = khoi_that
    goc_area = area
    area = lambda loc, at, size, e, col, spec=0.12: goc_area(loc, at, size * 1.5, e * (0.42 if e < 1000 else 0.25), tuple(0.5 * c + 0.5 * max(col) * 0.85 for c in col), 1.0)      # đèn to, dịu, bớt màu: bóng mềm, ánh phản chiếu đúng vật lý
    goc_sun = sun
    sun = lambda d, e, col, ang=2: goc_sun(d, e * 0.75, col, 6)
else:
    city(), world(), fog(), robot_dong()
rung = lambda k, bien, g=np.random.default_rng(4).standard_normal((200, 3)): Vector((g[k] * 0.5 + g[k - 1] * 0.5) * bien)

if SHOT == "A":
    dau = lambda k: diem("head", (0, 0.32, 4.42), min(179, max(0, k)))
    may(lambda k: (Vector((-1.75, 3.9, 3.35)) + Vector((0.30, -0.55, 0.22)) * muot(kep(k, 0, 58)) + rung(k, 0.004), dau(k) * 0.6 + dau(k - 5) * 0.4 + Vector((0.10, 0, -0.10)), -3, dau(k) + Vector((0, 0.2, 0))), 62, 2.2)
    for x, y, z, r in ((-2.9, -13, 0, 1.0), (2.9, -9, 0, 0.9), (3.0, -17, 0, 1.4), (-1.6, -20, 0, 1.2)):
        fire(x, y, z, r)
    for x, y, r, h in ((-5, -16, 2, 17), (6, -20, 2.4, 20)):
        smoke(x, y, r, h)
    area((2.6, 3.4, 5.6), (0, 0.2, 4.1), 1.6, 150, (0.72, 0.84, 1)), area((-1.2, -3.2, 5.6), (0, 0, 4.2), 1.6, 520, (0.45, 0.68, 1), 0.6)
    l = area((-2.4, 3.6, 2.4), (0, 0.2, 4.0), 1.4, 150, (1, 0.34, 0.09), 0.4).data
    g = np.random.default_rng(3)
    for k in range(F0, F1 + 1, 2):
        l.energy = 150 * g.uniform(0.6, 1.35)
        l.keyframe_insert("energy", frame=k)
    tan((0, 0.5, 4.0), 260, 2.6, 21)
    anh_kinh(34, -0.022, 14), anh_kinh(34, 0.036, 5, 0.14, 1.9, (1, 0.5, 0.2))
elif SHOT == "B":
    bay(15, 9.5, 1.25, 3.2, 5)
    quai(1.12, lambda k: ((0.75, 14.2 - 8.6 * (k - 56) / 56, 0.14 * abs(math.sin(k * 0.16))), (0, 0, 180 + 3 * math.sin(k / 15)), dang_chay(k * 0.32, 1, 1.1, 30)), 1)
    quai(3.4, lambda k: ((-1.4, 41 - 1.6 * (k - 56) / 56, 0), (0, 0, 180), dang_chay(k * 0.07, 2, 0.5, 26)), 2)
    for x, y, z, r in ((-2.9, 11.5, 0, 0.8), (2.9, 15, 0, 1.0), (-2.8, 21, 0, 1.2), (2.8, 27, 0, 1.5), (-2.9, 34, 0, 1.6)):
        fire(x, y, z, r)
    for x, y, r, h in ((-6, 22, 1.6, 16), (7, 30, 2.2, 20), (-13, 34, 2.6, 22), (14, 18, 1.5, 15)):
        smoke(x, y, r, h)
    if THAT:
        for x, y, z, r in ((3.2, 9.5, 0, 0.9), (-4.6, 17, 4.6, 0.9), (5.2, 24, 6.2, 1.2), (-3.3, 27, 0, 1.5), (4.4, 13.5, 2.6, 0.7), (-6, 33, 9, 1.6)):      # nhà cháy hai bên phố
            fire(x, y, z, r, 1.6)
    area((-3, 24, 9), (0, 14, 1), 6, 2600, (1, 0.36, 0.12), 0.05), area((3, 16, 8), (0, 9, 1.5), 4, 1300, (0.55, 0.72, 1), 0.05), sun((0.35, -0.75, -0.55), 1.4, (0.55, 0.70, 1))
    area((-1, 52, 14), (-1, 36, 6), 10, 9000, (1, 0.30, 0.10), 0.02), area((-4.5, -5.5, 6.5), (0, 0, 2.6), 3, 520, (0.62, 0.78, 1)), area((3.0, 5.5, 1.2), (0, 0, 2.2), 2.4, 420, (1, 0.40, 0.13), 0.05)
    tan((0, 5, 2.5), 700, 8, 22)
    may(lambda k: (Vector((-3.1, -9.0, 0.95)) + Vector((1.0, 0.9, 0.15)) * muot(kep(k, 50, 118)) + rung(k, 0.010), Vector((0.25, 2.2, 2.5)), 2.8 - 2 * kep(k, 56, 111), (0, 0, 2.6)), 30, 2.8)
else:
    nhip = lambda k: 0 if k <= HIT else (min(k - HIT, 7) * 0.12 + max(0, k - HIT - 7) * 0.55) / 30                # khựng lại 7 khung rồi chạy chậm
    c0 = Vector(AN["kiem"][HIT + 1]["mut"]) + Vector((0, 0.38, 0.0))           # ngay trước mũi kiếm, cách mặt robot để tia lửa không che

    def con_chinh(k):
        """Chồm tới, trúng kiếm ở khung 120, văng sang trái rồi đổ xuống."""
        n = dang_chay(4.4, 1, 0.5, 38)
        choi_ = {**n, "vaiP": (-62, 0, 18), "vaiT": (-48, 0, -14), "cangT": (-30, 0, 0), "cangP": (-22, 0, 0), "co": (16, 0, 6), "dau": (16, 0, 8), "nguc": (12, 0, 4), "duiT": (-26, 0, 0), "duiP": (-34, 0, 0), "ham": (-44, 0, 0)}
        dau_ = c0 + Vector((-0.10, 0.10, -0.12))
        goc = Euler([math.radians(v) for v in (24, 0, 184)]).to_matrix()
        vt = dau_ - goc @ (Vector((0, 2.35, 2.05)) * 1.12)
        if k <= HIT:
            u = (HIT - k) / 30
            return vt + Vector((0.1, 6.2, -0.9)) * u - Vector((0, 0, 4.0)) * u * u, (24 - 40 * u, 0, 184), choi_
        t = nhip(k)
        w = muot(kep(t, 0, 0.9))
        vo = {**choi_, "co": (16 - 40 * w, 0, 6 + 46 * w), "dau": (16 - 20 * w, 0, 8 + 40 * w), "nguc": (12 - 18 * w, 0, 4 + 26 * w), "vaiP": (-62 + 50 * w, 0, 18), "vaiT": (-48 + 20 * w, 0, -40 * w), "ham": (-44 + 14 * w, 0, 0), "duoi1": (20 * w, 0, -30 * w), "duoi2": (0, 0, -30 * w)}
        p = vt + Vector((-2.6, 1.7, 0.75)) * t + Vector((0, 0, -1.15)) * t * t
        return Vector((p.x, p.y, max(p.z, -0.35))), (24 - 26 * w, -58 * w, 184 + 44 * w), vo

    quai(1.12, con_chinh, 1)
    bay(9, 8.0, 1.5, 2.4, 7)
    for x, y, z, r in ((-2.9, 8.8, 0, 0.9), (-8.2, 3.0, 0, 1.0), (-9, -1.5, 0, 1.3), (-2.9, 14, 0, 1.2)):
        fire(x, y, z, r)
    for x, y, r, h in ((-17, 4, 2.2, 18), (-15, -7, 1.8, 15), (-12, 12, 2, 18)):
        smoke(x, y, r, h)
    vat_kiem(113, 128)
    toe_lua(c0, 520, HIT, 179, (-0.55, 0.45, 0.25), 7.5, emis("tl1", (1, 0.42, 0.10), 14 if THAT else 26), 8, lambda k: nhip(k) + 0.05)
    toe_lua(c0, 160, HIT, 150, (-0.3, 0.2, 0.2), 9.0, emis("tl2", (0.45, 0.75, 1), 14 if THAT else 30), 9, lambda k: nhip(k) + 0.05, 0.5)
    toe_lua(c0, 240, HIT, 179, (-0.4, 0.3, 0.1), 3.2, emis("tl3", (1, 0.30, 0.06), 9) if THAT else emis("tl3", (1, 0.16, 0.03), 30), 10, lambda k: nhip(k) + 0.02, 1.6, 0.011 if THAT else 0.03)
    l = D.lights.new("no", "POINT")
    l.color = (0.55, 0.82, 1)
    obj("no", l, c0 + Vector((-0.5, 0.1, 0.2)))
    for k, e in ((HIT - 2, 0), (HIT, 1100), (HIT + 2, 700), (HIT + 7, 320), (HIT + 22, 0)):
        l.energy = e
        l.keyframe_insert("energy", frame=k)
    sun((-0.5, -0.6, -0.6), 1.3, (0.55, 0.70, 1)), area((5, -2.5, 6), (0, 0.5, 2.6), 3, 520, (0.65, 0.8, 1)), area((-4.2, 4.2, 1.0), (0, 1, 2.4), 2.4, 480, (1, 0.42, 0.14), 0.05)
    tan((0, 2, 2.2), 420, 5, 23)
    may(lambda k: (Vector((7.9, 2.9, 1.0)) + Vector((-0.9, 0.4, 0.1)) * muot(kep(k, 112, 179)) + rung(k, 0.085 * math.exp(-(k - HIT) / 7) if k >= HIT else 0.006), Vector((0.05, 1.5, 2.62)), 3, (0.6, 0.6, 3)), 28, 3.2)

if THAT:
    da_that(), tach_den()
r = dung_that(OUT + "/k_", PCT, MAU or (24 if PCT < 100 else 40)) if THAT else dung(OUT + "/k_", pct=PCT, mau=24 if PCT < 100 else 48)
r.use_motion_blur, r.motion_blur_shutter = True, 0.5
SC.frame_start, SC.frame_end, SC.frame_step = K0, K1, BUOC
print("DUNG CANH", round(time.time() - t0, 1), "s", flush=True)
t1 = time.time()
bpy.ops.render.render(animation=True)
print("RENDER", round(time.time() - t1, 1), "s")

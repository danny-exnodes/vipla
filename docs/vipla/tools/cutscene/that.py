"""Vật liệu và phố trông thật cho phim ngắn (Danny 24/12/2026: "thành phố chưa thật, màu sắc, ánh sáng và chất liệu nhìn vẫn còn rất nhựa").

Dùng trong Blender, sau `from canh import *`:
    giap_that()          sơn giáp: cạnh mòn lộ kim loại, khe đọng bụi, vết ố, xước mảnh, độ bóng không đều
    pho_that(thư mục)    phố theo tỉ lệ 1 đơn vị = 6 m; mặt tiền lấy từ ảnh sinh tại máy (kinh, can-ho, cu, khach-san, mat-pho .png)
    troi_that()          trời đêm có ánh cháy ở chân trời, để giáp có thứ thật mà phản chiếu
    dung_that(ra, ...)   Cycles + OptiX, xuất EXR nửa chính xác kèm lớp độ sâu; sương, quầng sáng, màu làm ở hau_ky.py"""
import numpy as np

import canh
from canh import *


class Nut:
    """Viết nút vật liệu cho gọn."""

    def __init__(s, nt):
        s.nt = nt

    def __call__(s, k, **p):
        return node(s.nt, k, **p)

    def noi(s, a, b):
        s.nt.links.new(a, b)

    def toan(s, op, *v):
        n = s("Math", operation=op)
        for i, x in enumerate(v):
            s.dat(n.inputs[i], x)
        return n.outputs[0]

    def dat(s, cong, x):
        if hasattr(x, "is_output"):
            s.noi(x, cong)
        else:
            cong.default_value = x

    def bac(s, x, a, b, c=0.0, d=1.0):
        """Đổi khoảng a..b thành c..d, mượt hai đầu."""
        n = s("MapRange", interpolation_type="SMOOTHSTEP")
        for i, v in enumerate((x, a, b, c, d)):
            s.dat(n.inputs[i], v)
        return n.outputs[0]

    def nhieu(s, vec, scale, detail=5, rough=0.55, dist=0.0):
        n = s("TexNoise")
        s.noi(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = scale, detail, rough, dist
        return n.outputs[0]

    def tron(s, t, a, b):
        n = s("Mix", data_type="RGBA")
        s.dat(n.inputs[0], t), s.dat(n.inputs[6], a), s.dat(n.inputs[7], b)
        return n.outputs[2]


def do_cong():
    """Ghi vào từng đỉnh độ lồi (+) hay lõm (−) của mặt, để biết chỗ nào mòn, chỗ nào đọng bụi."""
    for me in {o.data for o in D.objects if o.type == "MESH" and o.parent and o.parent.name.startswith("khau_")}:
        if "cong" in me.attributes:
            continue
        n, m = len(me.vertices), len(me.edges)
        P, E, N = np.empty(n * 3, np.float32), np.empty(m * 2, np.int32), np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", P), me.edges.foreach_get("vertices", E), me.vertices.foreach_get("normal", N)
        P, N, E = P.reshape(-1, 3), N.reshape(-1, 3), E.reshape(-1, 2)
        d = P[E[:, 1]] - P[E[:, 0]]
        c = ((N[E[:, 1]] - N[E[:, 0]]) * d).sum(1) / (np.linalg.norm(d, axis=1) + 1e-6)
        k = np.bincount(E.ravel(), minlength=n)
        v = np.bincount(E.ravel(), np.repeat(c, 2), n) / np.maximum(k, 1)
        for _ in range(3):                                               # lan nhẹ ra xung quanh cho vết mòn có bề rộng
            v = 0.45 * v + 0.55 * np.bincount(E.ravel(), v[E[:, ::-1].ravel()], n) / np.maximum(k, 1)
        me.attributes.new("cong", "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))


def giap_that():
    do_cong()
    #            màu sơn                kim loại, nhám gốc, lớp bóng, mức mòn, mức bẩn
    KIEU = dict(white=(None, 0.0, 0.30, 0.45, 1.0, 1.0), gold=((0.50, 0.265, 0.075), 0.90, 0.30, 0.10, 0.7, 0.9), gunmetal=((0.23, 0.225, 0.215), 1.0, 0.33, 0.0, 0.5, 0.9),
                light=((0.38, 0.385, 0.38), 1.0, 0.36, 0.0, 0.4, 0.9), steel=((0.40, 0.41, 0.42), 0.9, 0.32, 0.0, 0.4, 0.9), dark_metal=((0.085, 0.083, 0.077), 1.0, 0.38, 0.0, 0.4, 0.9),
                black=((0.010, 0.0105, 0.0115), 0.0, 0.40, 0.12, 0.6, 0.8), satin=((0.006, 0.0065, 0.0075), 0.0, 0.45, 0.0, 0.3, 0.9), carbon=(None, 0.0, 0.32, 0.35, 0.25, 0.6))
    for m in list(D.materials):
        ten = m.name.split(".")[0]
        if ten not in KIEU or not m.use_nodes:
            continue
        mau, kl, nham, bong, mon, ban = KIEU[ten]
        b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
        N = Nut(m.node_tree)
        goc = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
        vec = N("TexCoord").outputs["Object"]
        rd = N("ObjectInfo").outputs["Random"]
        lech = N("VectorMath", operation="ADD")                          # mỗi khối một mẫu nhiễu khác nhau
        N.noi(vec, lech.inputs[0])
        cb = N("CombineXYZ")
        [N.noi(N.toan("MULTIPLY", rd, k), cb.inputs[i]) for i, k in enumerate((37.0, 91.0, 53.0))]
        N.noi(cb.outputs[0], lech.inputs[1])
        v = lech.outputs[0]
        cong = N("Attribute", attribute_name="cong").outputs["Fac"]
        to, vua, min_ = N.nhieu(v, 2.2, 4), N.nhieu(v, 11, 8, 0.65, 0.4), N.nhieu(v, 60, 6, 0.7)
        # vệt nước chảy dọc theo trục z
        mp = N("Mapping")
        mp.inputs["Scale"].default_value = (26, 26, 1.6)
        N.noi(v, mp.inputs[0])
        vet = N.bac(N.nhieu(mp.outputs[0], 1.0, 5, 0.6), 0.56, 0.74)
        # xước mảnh: nhiễu kéo dài theo hai hướng
        xuoc = 0
        for goc_, tl in (((0.4, 0.9, 0.3), (3, 160, 160)), ((1.2, 0.2, 0.8), (170, 4, 170))):
            q = N("Mapping")
            q.inputs["Rotation"].default_value, q.inputs["Scale"].default_value = goc_, tl
            N.noi(v, q.inputs[0])
            x = N.bac(N.nhieu(q.outputs[0], 1.0, 2, 0.5), 0.70, 0.76)
            xuoc = x if xuoc == 0 else N.toan("MAXIMUM", xuoc, x)
        xuoc = N.toan("MULTIPLY", xuoc, N.bac(to, 0.48, 0.66))
        mon_ = N.toan("MULTIPLY", N.bac(N.toan("ADD", cong, N.toan("MULTIPLY", N.toan("SUBTRACT", vua, 0.5), 0.75)), 0.34, 0.54), mon)       # cạnh lồi, lởm chởm theo nhiễu
        khe = N.bac(N.toan("ADD", N.toan("MULTIPLY", cong, -1.0), N.toan("MULTIPLY", N.toan("SUBTRACT", vua, 0.5), 0.22)), 0.02, 0.26)
        bui = N.toan("MINIMUM", N.toan("MULTIPLY", N.toan("ADD", N.toan("MULTIPLY", khe, 0.85), N.toan("ADD", N.toan("MULTIPLY", N.bac(to, 0.46, 0.70), 0.40), N.toan("MULTIPLY", vet, 0.42))), ban), 0.92)
        son = goc if goc is not None else N.tron(N.toan("MULTIPLY", rd, 0.5), (*mau, 1), (*[c * 0.86 for c in mau], 1))
        c1 = N.tron(bui, son, (0.050, 0.043, 0.036, 1))
        c2 = N.tron(N.toan("MULTIPLY", xuoc, 0.55), c1, (0.30, 0.30, 0.30, 1))
        N.noi(N.tron(mon_, c2, (0.36, 0.345, 0.33, 1)), b.inputs["Base Color"])
        N.dat(b.inputs["Metallic"], N.toan("MAXIMUM", N.toan("MULTIPLY", mon_, 0.95), kl))
        r = N.toan("ADD", nham, N.toan("ADD", N.toan("MULTIPLY", N.toan("SUBTRACT", vua, 0.5), 0.34), N.toan("ADD", N.toan("MULTIPLY", bui, 0.38), N.toan("MULTIPLY", N.toan("SUBTRACT", min_, 0.5), 0.12))))
        N.dat(b.inputs["Roughness"], N.toan("MAXIMUM", N.toan("MINIMUM", r, 0.95), 0.12))
        N.dat(b.inputs["Coat Weight"], N.toan("MULTIPLY", N.toan("SUBTRACT", 1.0, N.toan("MINIMUM", N.toan("ADD", bui, mon_), 1.0)), bong))
        N.dat(b.inputs["Coat Roughness"], N.bac(vua, 0.3, 0.75, 0.05, 0.24))
        bp = N("Bump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.16, 0.004
        N.noi(N.toan("ADD", N.toan("MULTIPLY", min_, 0.25), N.toan("SUBTRACT", N.toan("MULTIPLY", vua, 0.35), N.toan("ADD", N.toan("MULTIPLY", xuoc, 0.6), N.toan("MULTIPLY", mon_, 0.8)))), bp.inputs["Height"])
        if b.inputs["Normal"].is_linked:
            N.noi(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
        N.noi(bp.outputs[0], b.inputs["Normal"])
    canh.kinh_den()


def anh(N, tep, uv, mau="sRGB"):
    im = N("TexImage", interpolation="Cubic")
    im.image = D.images.load(tep, check_existing=True)
    im.image.colorspace_settings.name = mau
    N.noi(uv, im.inputs[0])
    return im


def vl_nha(ten, tep, sang, cat=(0, 0, 1, 1), tang=6, am=1.0):
    """Mặt tiền từ ảnh: chỗ sáng trong ảnh thành cửa sổ phát sáng, mỗi khoang sáng tắt khác nhau; chỗ tối làm màu và độ gồ ghề."""
    m, nt, b = mat(ten, (0.05,) * 3, 0.6)
    N = Nut(nt)
    uv = N("UVMap").outputs[0]
    fr, mp = N("VectorMath", operation="FRACTION"), N("Mapping")         # chỉ lặp phần ảnh nằm trọn khung cat (x0, y0, x1, y1 tính từ góc trên trái)
    N.noi(uv, fr.inputs[0]), N.noi(fr.outputs[0], mp.inputs[0])
    mp.inputs["Location"].default_value, mp.inputs["Scale"].default_value = (cat[0], 1 - cat[3], 0), (cat[2] - cat[0], cat[3] - cat[1], 1)
    c = anh(N, tep, mp.outputs[0]).outputs[0]
    bw = N("RGBToBW")
    N.noi(c, bw.inputs[0])
    rn = N("Attribute", attribute_name="rn").outputs["Fac"]
    mau = N("SeparateColor")
    N.noi(c, mau.inputs[0])
    sg = N.toan("MAXIMUM", N.toan("MULTIPLY", N.bac(N.toan("SUBTRACT", mau.outputs[0], mau.outputs[2]), 0.05, 0.22, 0.0, am), N.bac(bw.outputs[0], 0.22, 0.46)), N.bac(bw.outputs[0], 0.62, 0.90))      # chỗ có đèn: ngả vàng hoặc rất sáng; tường xám, tường vàng thì không
    # mỗi phòng sáng tắt, ấm lạnh khác nhau, để ảnh lặp lại trên nhà cao mà không lộ
    se, o_ = N("SeparateXYZ"), N("CombineXYZ")
    N.noi(uv, se.inputs[0])
    [N.dat(o_.inputs[i], N.toan("FLOOR", N.toan("MULTIPLY", se.outputs[i], (1, tang)[i]))) for i in (0, 1)]
    N.dat(o_.inputs[2], N.toan("MULTIPLY", rn, 977.0))
    wn = N("TexWhiteNoise", noise_dimensions="3D")
    N.noi(o_.outputs[0], wn.inputs[0])
    sg = N.toan("MAXIMUM", sg, N.toan("MULTIPLY", N.bac(N.toan("SUBTRACT", mau.outputs[2], mau.outputs[0]), 0.10, 0.28), N.bac(bw.outputs[0], 0.08, 0.25)))      # đèn huỳnh quang xanh trong tiệm
    phong = N.bac(wn.outputs[0], 0.10, 0.75, 0.05, 1.8)
    vm = N("VectorMath", operation="SCALE")
    N.noi(c, vm.inputs[0]), N.dat(vm.inputs["Scale"], 1.0)
    N.noi(vm.outputs[0], b.inputs["Base Color"])
    ngam = N("VectorMath", operation="MULTIPLY")
    N.noi(c, ngam.inputs[0]), N.noi(N.tron(wn.outputs[0], (1.25, 0.92, 0.62, 1), (0.92, 1.0, 1.12, 1)), ngam.inputs[1])
    N.noi(ngam.outputs[0], b.inputs["Emission Color"])
    N.dat(b.inputs["Emission Strength"], N.toan("ADD", 0.11, N.toan("MULTIPLY", sg, N.toan("MULTIPLY", N.toan("MULTIPLY", phong, N.bac(rn, 0.12, 1.0, 0.1, 1.0)), sang))))      # 0,11: ánh đêm có sẵn trong ảnh, để tường khuất đèn vẫn thấy chi tiết
    N.dat(b.inputs["Roughness"], N.bac(bw.outputs[0], 0.0, 0.25, 0.22, 0.75))
    bp = N("Bump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.5, 0.02
    N.noi(bw.outputs[0], bp.inputs["Height"]), N.noi(bp.outputs[0], b.inputs["Normal"])
    return m


def be_tong(ten="be tong", mau=(0.105, 0.10, 0.094), ti=1.0):
    m, nt, b = mat(ten, mau, 0.85)
    N = Nut(nt)
    p = N("NewGeometry").outputs["Position"]
    a, c = N.nhieu(p, 1.7 * ti, 9, 0.65), N.nhieu(p, 14 * ti, 8, 0.7)
    N.noi(N.tron(N.bac(a, 0.35, 0.68), (*[x * 0.42 for x in mau], 1), (*[x * 1.25 for x in mau], 1)), b.inputs["Base Color"])
    N.dat(b.inputs["Roughness"], N.bac(a, 0.35, 0.65, 0.55, 0.95))
    bp = N("Bump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.6, 0.02
    N.noi(c, bp.inputs["Height"]), N.noi(bp.outputs[0], b.inputs["Normal"])
    return m


def pho_that(thu_muc, tu=-9, den=26):
    """1 đơn vị = 6 m: robot cao 28 m, nhà 24–100 m, đường rộng 37 m."""
    canh.SANG_LUA = 3.2                                                  # lửa còn thấy sắc cam, không cháy trắng
    g = np.random.default_rng(17)
    T = lambda n: f"{thu_muc}/{n}.png"
    LOAI = [("kinh", 2.5, 2.7, 7.0, (0, 0.123, 1, 0.826), 4), ("can-ho", 2.2, 3.2, 5.0, (0.064, 0.019, 0.9375, 0.874), 6), ("cu", 2.2, 1.6, 5.0, (0.024, 0.2033, 0.985, 0.6723), 3), ("khach-san", 2.7, 3.3, 6.0, (0.02, 0.1136, 0.975, 0.8946), 6)]       # ảnh, bề ngang và chiều cao thật của phần lặp (đơn vị), độ sáng cửa sổ, phần lặp, số tầng
    VL = [vl_nha("mt " + n, T(n), e, c, t) for n, _, _, e, c, t in LOAI] + [vl_nha("mt pho", T("mat-pho"), 4.0, (0, 0.0916, 0.98, 0.8136), 1, 0.0), be_tong()]
    V, F, UV, RN, MI = [], [], [], [], []

    def hop(x0, x1, y0, y1, z0, z1, vl, kx=1, kz=1, r=0.5, nap=True):
        n, o = len(V), g.integers(0, 4) * 0.25 + (g.random() < 0.5) * 0.0
        V.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        for q, w in (((0, 1, 5, 4), x1 - x0), ((1, 2, 6, 5), y1 - y0), ((2, 3, 7, 6), x1 - x0), ((3, 0, 4, 7), y1 - y0)):
            F.append([n + i for i in q]), RN.append(r), MI.append(vl)
            a = max(0.25, round(w / kx * 4) / 4)                         # co giãn chút ít cho mép nhà rơi đúng khoang cửa
            UV.extend([(o, z0 / kz), (o + a, z0 / kz), (o + a, z1 / kz), (o, z1 / kz)])
        if nap:
            F.append([n + i for i in (4, 5, 6, 7)]), RN.append(0), MI.append(5), UV.extend([(0, 0)] * 4)

    BT = 5
    for sx in (-1, 1):
        for cot in range(4):
            y, x0 = tu * 4.0, 3.55 + cot * 5.4
            while y < den * 4.0:
                d = g.uniform(3.0, 4.6)
                gan = -9 < y < 8 and cot < 2                             # quảng trường để đánh nhau và đặt máy quay
                if not gan:
                    k = int(g.choice(4, p=(0.30, 0.28, 0.24, 0.18)))
                    _, kx, kz = LOAI[k][:3]
                    xa = min(1, max(0, (y - 12) / 40))
                    H = float(np.clip(g.gamma(5, 1.0) * (0.85 + 0.45 * cot + 0.9 * xa) + 2.2, 3.2, 19))
                    if k == 2:
                        H = min(H, 6.5)
                    w, r = g.uniform(3.6, 4.8), g.random()
                    X = lambda a, b: (sx * a, sx * b) if sx > 0 else (sx * b, sx * a)
                    a, b_ = X(x0, x0 + w)
                    hop(a, b_, y, y + d, 0, 0.85, 4, 2.07, 0.85, g.uniform(0.3, 1))                        # tầng trệt
                    a2, b2 = X(x0 - 0.10, x0 + w + 0.05)
                    hop(a2, b2, y - 0.05, y + d + 0.05, 0.85, 0.91, BT)                                    # mái hiên
                    lui, z = 0.0, 0.91
                    for t in range(1 if H < 8 else int(g.integers(1, 4))):
                        z1 = H if H < 8 or t == 2 else min(H, z + (H - z) * g.uniform(0.45, 0.8))
                        a, b_ = X(x0 + lui, x0 + w - lui)
                        hop(a, b_, y + lui, y + d - lui, z, z1, k, kx, kz, r)
                        a2, b2 = X(x0 + lui - 0.05, x0 + w - lui + 0.05)
                        hop(a2, b2, y + lui - 0.05, y + d - lui + 0.05, z1, z1 + 0.10, BT)                 # gờ mái
                        z, lui = z1 + 0.10, lui + g.uniform(0.25, 0.5)
                        if z >= H:
                            break
                    for _ in range(g.integers(3, 8)):                                                      # phòng thang máy, bồn nước, máy lạnh trên mái
                        s, h = g.uniform(0.10, 0.42), g.uniform(0.10, 0.45)
                        u, v = x0 + lui + g.uniform(0.3, max(0.4, w - 2 * lui - 0.5)), y + lui + g.uniform(0.3, max(0.4, d - 2 * lui - 0.5))
                        a, b_ = X(u, u + s)
                        hop(a, b_, v, v + s * g.uniform(0.6, 1.4), z, z + h, BT)
                    if H > 9:
                        a, b_ = X(x0 + w / 2, x0 + w / 2 + 0.05)
                        hop(a, b_, y + d / 2, y + d / 2 + 0.05, z, z + g.uniform(1.2, 2.6), BT)
                y += d + (g.uniform(0.05, 0.25) if g.random() < 0.75 else 1.8)
        a, b_ = (3.02, 3.55) if sx > 0 else (-3.55, -3.02)
        hop(a, b_, tu * 4.0, den * 4.0, 0, 0.035, BT)                                                       # vỉa hè
    me = D.meshes.new("pho")
    me.from_pydata(V, [], F)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32).ravel())
    me.attributes.new("rn", "FLOAT", "FACE").data.foreach_set("value", np.array(RN, np.float32))
    [me.materials.append(m) for m in VL]
    me.polygons.foreach_set("material_index", np.array(MI, np.int32))
    obj("pho", me)
    # mặt đường: vũng nước phẳng loáng, vạch sơn mòn
    q = D.meshes.new("dat")
    q.from_pydata([(-120, -80, 0), (120, -80, 0), (120, 160, 0), (-120, 160, 0)], [], [(0, 1, 2, 3)])
    m, nt, b = mat("duong", (0.03,) * 3, 0.5)
    N = Nut(nt)
    p = N("NewGeometry").outputs["Position"]
    # nhựa đường bằng nhiễu: ảnh sinh ra bị phối cảnh nên không dùng được. Đá dăm, vết vá, vết nứt, vệt bánh xe, vũng nước
    meo = N("VectorMath", operation="ADD")
    nv = N("TexNoise")
    nv.inputs["Scale"].default_value, nv.inputs["Detail"].default_value = 1.3, 6
    N.noi(p, nv.inputs["Vector"]), N.noi(p, meo.inputs[0])
    sc_ = N("VectorMath", operation="SCALE")
    N.noi(nv.outputs[1], sc_.inputs[0]), N.dat(sc_.inputs["Scale"], 0.55), N.noi(sc_.outputs[0], meo.inputs[1])
    nut = N("TexVoronoi", feature="DISTANCE_TO_EDGE")
    nut.inputs["Scale"].default_value = 0.75
    N.noi(meo.outputs[0], nut.inputs["Vector"])
    nut_ = N.toan("MULTIPLY", N.bac(nut.outputs[0], 0.0, 0.012, 1.0, 0.0), N.bac(N.nhieu(p, 0.33, 3), 0.48, 0.58))
    va = N("TexVoronoi", feature="F1", distance="CHEBYCHEV")             # mảng vá vuông vức, đậm nhạt khác nhau
    va.inputs["Scale"].default_value = 0.42
    N.noi(p, va.inputs["Vector"])
    vm = N("SeparateColor")
    N.noi(va.outputs["Color"], vm.inputs[0])
    dam, loang = N.nhieu(p, 75, 3, 0.8), N.nhieu(p, 1.9, 9, 0.68, 0.4)
    do = N.toan("ADD", N.toan("MULTIPLY", dam, 0.42), N.toan("ADD", N.toan("MULTIPLY", loang, 0.62), N.toan("MULTIPLY", vm.outputs[0], 0.16)))
    c = N.tron(nut_, N.tron(N.bac(do, 0.38, 0.86), (0.007, 0.0073, 0.008, 1), (0.060, 0.058, 0.055, 1)), (0.002, 0.002, 0.002, 1))
    nuoc = N.bac(N.toan("ADD", N.nhieu(p, 0.42, 6, 0.55, 0.3), N.toan("MULTIPLY", N.toan("SUBTRACT", loang, 0.5), 0.14)), 0.475, 0.535)
    se = N("SeparateXYZ")
    N.noi(p, se.inputs[0])
    ax = N.toan("ABSOLUTE", se.outputs[0])
    vach = N.toan("MULTIPLY", N.toan("LESS_THAN", N.toan("ABSOLUTE", N.toan("SUBTRACT", ax, 1.02)), 0.014), N.toan("LESS_THAN", N.toan("FRACT", N.toan("MULTIPLY", se.outputs[1], 0.62)), 0.42))
    vach = N.toan("MAXIMUM", vach, N.toan("LESS_THAN", N.toan("ABSOLUTE", N.toan("SUBTRACT", ax, 2.92)), 0.014))
    vach = N.toan("MULTIPLY", vach, N.bac(N.nhieu(p, 9, 8, 0.75), 0.42, 0.62, 1.0, 0.10))
    toi = N("VectorMath", operation="SCALE")
    N.noi(c, toi.inputs[0]), N.dat(toi.inputs["Scale"], N.bac(nuoc, 0, 1, 1.0, 0.35))
    N.noi(N.tron(N.toan("MULTIPLY", vach, 0.8), toi.outputs[0], (0.36, 0.35, 0.31, 1)), b.inputs["Base Color"])
    N.dat(b.inputs["Roughness"], N.tron(nuoc, N.toan("ADD", 0.34, N.toan("MULTIPLY", loang, 0.40)), (0.030, 0.030, 0.030, 1)))
    bp = N("Bump")
    bp.inputs["Distance"].default_value = 0.014
    N.dat(bp.inputs["Strength"], N.bac(nuoc, 0, 1, 0.75, 0.015))
    N.dat(bp.inputs["Height"], N.toan("SUBTRACT", do, nut_)), N.noi(bp.outputs[0], b.inputs["Normal"])
    q.materials.append(m)
    obj("dat", q)
    # đèn đường: cột, cần, chụp, bóng; phần lớn đã tắt vì trận đánh
    cot_vl, _, _ = mat("cot den", (0.035, 0.036, 0.038), 0.45, 0.8)
    bong, _, _ = mat("bong den", emit=(1, 0.58, 0.26), e=90)
    for i, y in enumerate(np.arange(tu * 4 + 1, 70, 3.4)):
        for sx in (-1, 1):
            if -8 < y < 7.5 and sx * 1 > -2 and g.random() < 0.5:
                continue
            for (x0, x1, y0, y1, z0, z1), vl in (((3.12, 3.16, -0.02, 0.02, 0, 1.55), cot_vl), ((2.62, 3.16, -0.015, 0.015, 1.52, 1.55), cot_vl), ((2.52, 2.78, -0.04, 0.04, 1.50, 1.53), cot_vl), ((2.55, 2.75, -0.03, 0.03, 1.492, 1.499), bong)):
                a, b_ = sorted((sx * x0, sx * x1))
                e = D.meshes.new("den")
                e.from_pydata([(a, y0, z0), (b_, y0, z0), (b_, y1, z0), (a, y1, z0), (a, y0, z1), (b_, y0, z1), (b_, y1, z1), (a, y1, z1)], [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
                tat = vl is bong and g.random() < 0.35
                e.materials.append(cot_vl if tat else vl)
                o = obj("den", e, (0, y, 0))
                if vl is bong and not tat and -20 < y < 45:
                    l = D.lights.new("dd", "SPOT")
                    l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = 42, (1, 0.60, 0.29), 2.3, 0.8, 0.08
                    obj("dd", l, (sx * 2.65, y, 1.48))
    gach_vun(g, VL[5])


def gach_vun(g, vl, n=420):
    """Gạch đá, bê tông vỡ rải trên đường: khối méo, to nhỏ lẫn lộn, dày ở sát vỉa hè."""
    mau = []
    for i in range(7):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        bpy.ops.object.modifier_add(type="SUBSURF")
        o.modifiers[-1].subdivision_type, o.modifiers[-1].levels, o.modifiers[-1].render_levels = "SIMPLE", 3, 3
        bpy.ops.object.modifier_apply(modifier=o.modifiers[-1].name)
        P = np.array([v.co[:] for v in o.data.vertices])
        for _ in range(7):                                               # chém phẳng nhiều phía cho ra cạnh vỡ
            h = g.standard_normal(3)
            h /= np.linalg.norm(h)
            q = np.maximum(P @ h - g.uniform(0.26, 0.48), 0)
            P -= q[:, None] * h
        o.data.vertices.foreach_set("co", (P + g.normal(0, 0.008, P.shape)).ravel())
        o.data.materials.append(vl)
        mau.append(o.data)
        D.objects.remove(o)
    for i in range(n):
        s = 0.035 * g.pareto(2.2) + 0.018
        s = min(s, 0.42)
        x = g.choice((-1, 1)) * (3.0 - abs(g.normal(0, 0.75))) if g.random() < 0.75 else g.uniform(-2.8, 2.8)
        y = g.uniform(-9, 30)
        if abs(x) < 1.7 and -2.2 < y < 3.2:                              # chừa chỗ robot đứng
            s = min(s, 0.03)
        o = obj("vun", mau[i % 7], (x, y, s * 0.22))
        o.scale, o.rotation_euler = (s * g.uniform(0.7, 1.6), s * g.uniform(0.7, 1.4), s * g.uniform(0.4, 0.9)), (g.uniform(-0.3, 0.3), g.uniform(-0.3, 0.3), g.uniform(0, 6.3))


def troi_that(chay=(1.0, 0.36, 0.11), manh=1.0):
    w = SC.world or D.worlds.new("w")
    SC.world, w.use_nodes = w, True
    nt = w.node_tree
    nt.nodes.clear()
    N = Nut(nt)
    o, bg = N("OutputWorld"), N("Background")
    v = N("TexCoord").outputs["Generated"]
    se = N("SeparateXYZ")
    N.noi(v, se.inputs[0])
    z = se.outputs[2]
    mp = N("Mapping")
    mp.inputs["Scale"].default_value = (1, 1, 2.6)
    N.noi(v, mp.inputs[0])
    may, may2 = N.nhieu(mp.outputs[0], 2.1, 12, 0.62, 0.5), N.nhieu(mp.outputs[0], 5.5, 10, 0.6, 0.3)
    day_ = N.toan("ADD", N.toan("MULTIPLY", N.bac(may, 0.36, 0.70), 0.7), N.toan("MULTIPLY", N.bac(may2, 0.36, 0.70), 0.3))
    chan = N.bac(z, 0.0, 0.42, 1.0, 0.0)
    lua = N.toan("MULTIPLY", N.toan("MULTIPLY", chan, chan), N.toan("ADD", 0.25, N.toan("MULTIPLY", day_, 1.1)))       # bụng mây hắt ánh cháy
    a, b, c = N("VectorMath", operation="SCALE"), N("VectorMath", operation="SCALE"), N("VectorMath", operation="ADD")
    a.inputs[0].default_value, b.inputs[0].default_value = chay, (0.10, 0.145, 0.235)
    N.dat(a.inputs["Scale"], N.toan("MULTIPLY", lua, 0.60 * manh)), N.dat(b.inputs["Scale"], N.toan("ADD", 0.16, N.toan("MULTIPLY", day_, 0.62)))
    N.noi(a.outputs[0], c.inputs[0]), N.noi(b.outputs[0], c.inputs[1]), N.noi(c.outputs[0], bg.inputs[0]), N.noi(bg.outputs[0], o.inputs[0])


def tach_den():
    """Đèn phụ chỉ rọi robot và quái, không rọi mặt đường, nhà cửa (kẻo đường trắng loá); mọi đèn đều đổ bóng."""
    c = D.collections.new("canh nen")
    for n in ("dat", "pho"):
        c.objects.link(D.objects[n])
    for o in c.collection_objects:
        o.light_linking.link_state = "EXCLUDE"
    for o in D.objects:
        if o.type == "LIGHT":
            o.data.use_shadow = True
            if o.data.type == "AREA":
                o.light_linking.receiver_collection = c


def da_that():
    """Da quái: đá núi lửa nhiều cỡ vảy, chỗ bóng chỗ nhám, khe nứt đỏ sẫm dần tới lõi vàng thay cho vệt cam đều."""
    m = D.materials.get("da")
    if not m:
        return
    nt = m.node_tree
    nt.nodes.clear()
    N = Nut(nt)
    o, b = N("OutputMaterial"), N("BsdfPrincipled")
    N.noi(b.outputs[0], o.inputs[0])
    me = next(x.data for x in D.objects if x.type == "MESH" and m.name in x.data.materials)
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    co = N("VectorMath", operation="MULTIPLY")                           # toạ độ lúc chưa cử động: vảy và khe nứt dính theo da, không trôi khi quái chạy
    N.noi(N("TexCoord").outputs["Generated"], co.inputs[0])
    co.inputs[1].default_value = np.ptp(P.reshape(-1, 3), 0).tolist()
    p = co.outputs[0]
    meo, k = N("VectorMath", operation="ADD"), N("VectorMath", operation="SCALE")
    nv = N("TexNoise")
    nv.inputs["Scale"].default_value, nv.inputs["Detail"].default_value = 3.5, 5
    N.noi(p, nv.inputs["Vector"]), N.noi(nv.outputs[1], k.inputs[0]), N.dat(k.inputs["Scale"], 0.22), N.noi(p, meo.inputs[0]), N.noi(k.outputs[0], meo.inputs[1])

    def vay(scale, a, b_):
        v = N("TexVoronoi", feature="DISTANCE_TO_EDGE")
        v.inputs["Scale"].default_value = scale
        N.noi(meo.outputs[0], v.inputs["Vector"])
        return v.outputs[0], N.bac(v.outputs[0], a, b_)

    d1, v1 = vay(5.0, 0.0, 0.16)
    _, v2 = vay(17.0, 0.0, 0.22)
    n1, n2 = N.nhieu(p, 2.3, 7, 0.62), N.nhieu(p, 48, 6, 0.72)
    cao = N.toan("ADD", N.toan("MULTIPLY", v1, 0.60), N.toan("ADD", N.toan("MULTIPLY", v2, 0.24), N.toan("MULTIPLY", n2, 0.20)))
    N.noi(N.tron(N.bac(N.toan("ADD", N.toan("MULTIPLY", n1, 0.7), N.toan("MULTIPLY", n2, 0.35)), 0.38, 0.72), (0.006, 0.0055, 0.006, 1), (0.062, 0.050, 0.044, 1)), b.inputs["Base Color"])
    N.dat(b.inputs["Roughness"], N.toan("SUBTRACT", N.bac(n1, 0.35, 0.68, 0.42, 0.88), N.toan("MULTIPLY", v2, 0.10)))
    bp = N("Bump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.75, 0.05
    N.noi(cao, bp.inputs["Height"]), N.noi(bp.outputs[0], b.inputs["Normal"])
    vung = N.bac(N.nhieu(p, 1.5, 4), 0.50, 0.70)                         # chỉ vài vùng còn cháy bên trong
    loi, rim = N.bac(d1, 0.0, 0.020, 1.0, 0.0), N.bac(d1, 0.0, 0.085, 1.0, 0.0)
    N.noi(N.tron(loi, (0.70, 0.030, 0.004, 1), (1.0, 0.33, 0.05, 1)), b.inputs["Emission Color"])
    N.dat(b.inputs["Emission Strength"], N.toan("MULTIPLY", vung, N.toan("ADD", N.toan("MULTIPLY", loi, 7.0), N.toan("MULTIPLY", N.toan("MULTIPLY", rim, rim), 0.8))))


def khoi_that(x, y, r, h):
    """Cột khói: vài tấm mờ luôn quay về máy quay, viền loang theo nhiễu, chân khói ửng ánh lửa. Nhẹ hơn khói thể tích hàng chục lần khi dựng Cycles."""
    m = D.materials.get("khoi that")
    if not m:
        m = D.materials.new("khoi that")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        N = Nut(nt)
        o, mx, tr, em = N("OutputMaterial"), N("MixShader"), N("BsdfTransparent"), N("Emission")
        uv, rd = N("TexCoord").outputs["UV"], N("ObjectInfo").outputs["Random"]
        se = N("SeparateXYZ")
        N.noi(uv, se.inputs[0])
        u, v = se.outputs[0], se.outputs[1]
        t = N("Value")
        t.outputs[0].default_value = 0
        t.outputs[0].driver_add("default_value").driver.expression = "frame*0.0011"
        cb = N("CombineXYZ")
        N.dat(cb.inputs[0], N.toan("ADD", N.toan("MULTIPLY", u, 1.7), N.toan("MULTIPLY", rd, 31))), N.dat(cb.inputs[1], N.toan("SUBTRACT", N.toan("MULTIPLY", v, 3.4), N.toan("MULTIPLY", t.outputs[0], 6))), N.dat(cb.inputs[2], t.outputs[0])
        cuon = N.nhieu(cb.outputs[0], 1.5, 11, 0.60, 0.9)
        rong = N.toan("ADD", 0.13, N.toan("MULTIPLY", v, 0.34))
        lech = N.toan("ABSOLUTE", N.toan("SUBTRACT", N.toan("ADD", u, N.toan("MULTIPLY", N.toan("SUBTRACT", cuon, 0.5), 0.34)), N.toan("ADD", 0.5, N.toan("MULTIPLY", N.toan("POWER", v, 1.6), 0.10))))
        vien = N.bac(N.toan("DIVIDE", lech, rong), 0.35, 1.0, 1.0, 0.0)
        a_ = N.toan("MULTIPLY", N.toan("MULTIPLY", vien, N.bac(cuon, 0.30, 0.62, 0.25, 1.0)), N.toan("MULTIPLY", N.bac(v, 0.45, 1.0, 0.85, 0.0), N.bac(v, 0.0, 0.04)))
        N.noi(N.tron(N.bac(v, 0.0, 0.38), N.tron(N.bac(cuon, 0.35, 0.65), (0.030, 0.014, 0.007, 1), (0.30, 0.10, 0.028, 1)), N.tron(N.bac(cuon, 0.35, 0.68), (0.007, 0.008, 0.011, 1), (0.034, 0.033, 0.036, 1))), em.inputs[0])
        N.dat(mx.inputs[0], a_), N.noi(tr.outputs[0], mx.inputs[1]), N.noi(em.outputs[0], mx.inputs[2]), N.noi(mx.outputs[0], o.inputs[0])
    g = np.random.default_rng(int(abs(x * 13 + y * 7)) + 3)
    for i in range(3):
        k = 1 - 0.18 * i
        me = D.meshes.new("khoi")
        b = r * 3.4 * k
        me.from_pydata([(-b, 0, 0), (b, 0, 0), (b, 0, h * 1.25 * k), (-b, 0, h * 1.25 * k)], [], [(0, 1, 2, 3)])
        me.uv_layers.new().data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
        me.materials.append(m)
        q = obj("khoi", me, (x + g.uniform(-0.5, 0.5) * r, y + i * 0.8, 0))
        q.visible_shadow = q.visible_diffuse = False
        canh.TAM.append(q)


def dung_that(out, pct=100, mau=64):
    r, c = SC.render, SC.cycles
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = "CYCLES", 1920, 1080, pct, out
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "GPU", mau, True, 0.03
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPTIX", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 5, 2, 4, 24, 6, False, False
    c.use_light_tree = False                                             # đo 24/12: bật thì mỗi khung lâu gấp đôi mà hình không khác
    for m in D.materials:                                                # cửa sổ, khe nứt, tia lửa chỉ để nhìn; ánh sáng thật đã có đèn riêng
        if m.name.startswith(("mt ", "da", "tl", "tan", "vet", "khoi", "lua")):
            m.cycles.emission_sampling = "NONE"
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.type == "AMBIENT_OCCLUSION":
                n.samples = 2
    r.use_persistent_data = True
    r.image_settings.media_type = "MULTI_LAYER_IMAGE" if hasattr(r.image_settings, "media_type") else r.image_settings.media_type
    r.image_settings.file_format, r.image_settings.color_depth, r.image_settings.exr_codec = "OPEN_EXR_MULTILAYER", "16", "DWAA"
    vl = bpy.context.view_layer
    vl.use_pass_z = True
    vl.use_pass_mist = True
    SC.world.mist_settings.start, SC.world.mist_settings.depth, SC.world.mist_settings.falloff = 0, 120, "LINEAR"
    return r

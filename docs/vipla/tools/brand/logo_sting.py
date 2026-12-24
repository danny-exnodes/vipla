"""Đoạn diễn hoạt 3D logo VIPLA (11 giây): bản vẽ hiện ra → hai mảnh ráp lớp → khớp bấm vào nhau → chữ VIPLA đóng xuống → vệt sáng quét.

    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/brand/logo_sting.py -- <thư mục khung> <đầu-cuối|a,b,c> [pct] [samples]

Đọc docs/vipla/brand/logo/v2/logo-outline.json (trace_logo.py). Ghi mốc cho logo_sting_sound.py vào sting-events.json. Logo đứng trong mặt XZ, nhìn về −Y."""
import json
import math
import pathlib
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise

A = sys.argv[sys.argv.index("--") + 1:]
D = pathlib.Path(__file__).resolve().parents[2] / "brand/logo/v2"
MESH = np.load(D / "logo-mesh.npz")
G = {k: np.array(v) for k, v in json.loads((D / "logo-outline.json").read_text()).items()}
FPS, N = 30, 330
CLICK, SWEEP = 164, 226
JOINT = Vector((-0.41, 0, -0.22))                                      # tâm khớp cầu của hai mảnh
HIT = [("core", "L", 52), ("core", "R", 60), ("gold", "L", 71), ("gold", "R", 79), ("plate", "L", 91), ("plate", "R", 100)]
LET = [("V", 196), ("I", 201), ("P", 206), ("L", 211), ("A", 216)]
rnd = random.Random(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene
SC.render.resolution_x, SC.render.resolution_y = 1920, 1080
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
smooth = lambda x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(clamp(x))
out3 = lambda x: 1 - (1 - clamp(x)) ** 3
RX = Matrix.Rotation(math.radians(90), 4, "X")


# ------------------------------------------------------------------ khoá hình
class Keys:
    """Gom khoá theo khung rồi ghi một lần."""
    def __init__(s, o):
        s.o, s.c = o, {}
        o.rotation_mode = "QUATERNION"

    def put(s, path, f, v):
        s.c.setdefault(path, {})[f] = tuple(v) if hasattr(v, "__len__") else (v,)

    def mat(s, f, M):
        l, q, k = M.decompose()
        old = s.c.get("rotation_quaternion", {})
        if old and q.dot(Quaternion(old[max(old)])) < 0:
            q.negate()
        s.put("location", f, l[:]), s.put("rotation_quaternion", f, q[:]), s.put("scale", f, k[:])

    def write(s):
        from bpy_extras import anim_utils
        a = bpy.data.actions.new(s.o.name)
        ad = s.o.animation_data_create()
        ad.action = a
        ad.action_slot = a.slots.new(id_type="OBJECT", name=s.o.name)
        bag = anim_utils.action_ensure_channelbag_for_slot(a, ad.action_slot)
        for path, K in s.c.items():
            F = sorted(K)
            for i in range(len(K[F[0]])):
                c = bag.fcurves.new(path, index=i)
                c.keyframe_points.add(len(F))
                c.keyframe_points.foreach_set("co", np.c_[F, [K[f][i] for f in F]].astype(np.float32).ravel())
                for q in c.keyframe_points:
                    q.interpolation = "CONSTANT" if path == "hide_render" else "LINEAR"
                c.update()


def link(name, data, mat=None):
    o = bpy.data.objects.new(name, data)
    SC.collection.objects.link(o)
    if mat:
        data.materials.append(mat)
    return o


# ------------------------------------------------------------------ vật liệu
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def math_(N_, K, op, a, b=None, c=None):
    n = N_.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            K.new(x, n.inputs[i])
    return n.outputs[0]


PULSE = []                                                             # nút giá trị: bán kính vòng sáng chạy trong viền vàng


def pulse(N_, K, b, col, gain, width):
    """Vòng sáng lan ra từ khớp, chạy trong vật liệu (theo toạ độ thế giới)."""
    g, v = N_.new("ShaderNodeNewGeometry"), N_.new("ShaderNodeValue")
    d = N_.new("ShaderNodeVectorMath")
    d.operation = "DISTANCE"
    K.new(g.outputs["Position"], d.inputs[0])
    d.inputs[1].default_value = JOINT
    x = math_(N_, K, "DIVIDE", math_(N_, K, "SUBTRACT", d.outputs["Value"], v.outputs[0]), width)
    e = math_(N_, K, "MULTIPLY", math_(N_, K, "EXPONENT", math_(N_, K, "MULTIPLY", math_(N_, K, "MULTIPLY", x, x), -1.0)), gain)
    b.inputs["Emission Color"].default_value = (*col, 1)
    K.new(e, b.inputs["Emission Strength"])
    PULSE.append(v)


def white():
    m, n, k, b = new_mat("sứ trắng")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.90, 0.92, 0.95, 1), 0.26
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, 0.06
    pulse(n, k, b, (0.35, 0.75, 1.0), 0.28, 0.45)
    return m


def gold():
    m, n, k, b = new_mat("vàng")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (1.0, 0.53, 0.15, 1), 0.19, 1.0
    pulse(n, k, b, (1.0, 0.55, 0.16), 9.0, 0.55)
    return m


def carbon(name="carbon", lift=1.0, scale=15.0):
    """Sợi carbon dệt chéo 2/2 phủ bóng."""
    m, n, k, b = new_mat(name)
    tc, sx = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    k.new(tc.outputs["Object"], sx.inputs[0])
    M = lambda op, a, b_=None, c=None: math_(n, k, op, a, b_, c)
    r = math.sqrt(0.5) * scale
    u, v = M("MULTIPLY", M("ADD", sx.outputs[0], sx.outputs[1]), r), M("MULTIPLY", M("SUBTRACT", sx.outputs[0], sx.outputs[1]), r)
    warp = M("LESS_THAN", M("FLOORED_MODULO", M("ADD", M("FLOOR", u), M("FLOOR", v)), 4.0), 2.0)
    hump = lambda x: M("SINE", M("MULTIPLY", M("FRACT", x), math.pi))
    h = M("ADD", M("MULTIPLY", warp, hump(u)), M("MULTIPLY", M("SUBTRACT", 1.0, warp), hump(v)))
    mx = n.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    k.new(M("MULTIPLY", h, M("ADD", M("MULTIPLY", warp, 0.65), 0.35)), mx.inputs["Factor"])
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = (0.006 * lift, 0.007 * lift, 0.009 * lift, 1), (0.055 * lift, 0.062 * lift, 0.075 * lift, 1)
    k.new(mx.outputs["Result"], b.inputs["Base Color"])
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.35, 0.02
    k.new(h, bp.inputs["Height"])
    k.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = 0.34, 0.45
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, 0.04
    return m


def glow(name, gain):
    """Phát sáng theo màu của từng vật; alpha là độ sáng."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, k = m.node_tree.nodes, m.node_tree.links
    n.clear()
    oi, e, tr, ad, o = (n.new("ShaderNode" + x) for x in ("ObjectInfo", "Emission", "BsdfTransparent", "AddShader", "OutputMaterial"))
    k.new(oi.outputs["Color"], e.inputs["Color"])
    k.new(math_(n, k, "MULTIPLY", oi.outputs["Alpha"], gain), e.inputs["Strength"])
    k.new(e.outputs[0], ad.inputs[0]), k.new(tr.outputs[0], ad.inputs[1]), k.new(ad.outputs[0], o.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    return m


def steel():
    m, n, k, b = new_mat("thép")
    b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = (0.20, 0.23, 0.28, 1), 1.0, 0.28
    return m


def cell():
    m, n, k, b = new_mat("ô sáng")
    b.inputs["Base Color"].default_value, b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (0, 0, 0, 1), (0.05, 0.45, 1.0, 1), 5.0
    return m


STEEL, CELL = steel(), cell()
WHITE, GOLD, CARB, CARBF = white(), gold(), carbon("carbon thân", 0.8), carbon("carbon mặt", 1.5)
LINE, HOT = glow("nét bản vẽ", 2.2), glow("tia lửa", 15.0)
CY, OR = (0.045, 0.42, 1.0), (1.0, 0.42, 0.10)


# ------------------------------------------------------------------ khối
def solid(name, loops, inset, thick, bev, mat):
    """Đùn đường viền thành tấm dày, bo mép; inset: thu viền vào."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution, c.offset = "2D", "BOTH", thick / 2 - bev, bev, 4, -bev - inset
    for p in loops:
        s = c.splines.new("POLY")
        s.points.add(len(p) - 1)
        s.points.foreach_set("co", np.c_[p, np.zeros(len(p)), np.ones(len(p))].ravel())
        s.use_cyclic_u, s.use_smooth = True, len(p) > 20
    return link(name, c, mat)


def wire(name, p, y, r, cyclic=False, mat=None, pitch=None):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", r, 2
    s = c.splines.new("POLY")
    s.points.add(len(p) - 1)
    s.points.foreach_set("co", np.c_[p[:, 0], np.full(len(p), y), p[:, 1], np.ones(len(p))].ravel())
    s.use_cyclic_u = cyclic
    return link(name, c, mat or LINE)


def draw_on(o, f0, f1):
    c = o.data
    for f, v in ((f0, 0.0), (f1, 1.0)):
        c.bevel_factor_end = v
        c.keyframe_insert("bevel_factor_end", frame=f)


def plate(name, side, mat):
    V, T = MESH[side + "_v"], MESH[side + "_t"]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], T.tolist())
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(50))
    return link(name, me, mat)


def honeycomb(name, side):
    """Lõi tổ ong như ruột bản in 3D: ô thép, vài ô vàng, vài ô phát sáng xanh."""
    V, F, L = [], [], []
    for c in MESH[side + "_hex"]:
        k = rnd.random()
        lab = 2 if k < 0.10 else 1 if k < 0.26 else 0
        h, R0, n = (0.030 if lab == 2 else rnd.choice((0.035, 0.055, 0.070))), 0.118, len(V)
        for rad, z in ((R0, 0.0), (R0, h - 0.012), (R0 - 0.012, h), (R0 * 0.55, h), (R0 * 0.50, h - 0.02)):
            V += [(c[0] + rad * math.cos(a * math.pi / 3), c[1] + rad * math.sin(a * math.pi / 3), z) for a in range(6)]
        for q in range(4):
            for a in range(6):
                F.append((n + 6 * q + a, n + 6 * q + (a + 1) % 6, n + 6 * q + 6 + (a + 1) % 6, n + 6 * q + 6 + a))
                L.append(lab if lab != 2 or q > 2 else 0)
        F.append(tuple(n + 24 + a for a in range(6)))
        L.append(lab)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    for m in (STEEL, GOLD, CELL):
        me.materials.append(m)
    me.polygons.foreach_set("material_index", L)
    return link(name, me)


HALF, KH = {}, {}
for s in "LR":
    HALF[s] = link("nửa " + s, None)
    KH[s] = Keys(HALF[s])
SHAPE = {"L": G["left"], "R": G["right"]}


def Offset(p, d):
    """Thu viền vào d (đủ dùng cho đường cong trơn, bỏ điểm bị lộn)."""
    a, b = np.roll(p, 1, 0), np.roll(p, -1, 0)
    t = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
    area2 = np.sum(p[:, 0] * b[:, 1] - b[:, 0] * p[:, 1])
    n = np.c_[-t[:, 1], t[:, 0]] * np.sign(area2)
    q = p + n * d
    ok = [np.linalg.norm(p - x, axis=1).min() > d * 0.985 for x in q]
    return q[ok]


LAY = {}                                                               # (lớp, nửa) → (vật, y của tâm lớp)
for s, p in SHAPE.items():
    for lay, inset, th, bev, y, m in (("core", 0.035, 0.56, 0.03, 0.33, CARB), ("gold", 0.0, 0.10, 0.02, 0.0, GOLD), ("plate", 0.052, 0.24, 0.055, -0.18, WHITE if s == "L" else CARBF)):
        if lay == "plate":
            o = plate(f"{lay} {s}", "left" if s == "L" else "right", m)
        elif lay == "gold":                                             # khung vàng rỗng ruột, nhìn thấy lõi cho tới khi tấm mặt đóng xuống
            q = np.array(Offset(p, 0.17))
            o = solid(f"{lay} {s}", [p, q], inset, th, bev, m)
        else:
            o = solid(f"{lay} {s}", [p], inset, th, bev, m)
            hc = honeycomb("tổ ong " + s, "left" if s == "L" else "right")
            hc.parent, hc.location = o, (0, 0, th / 2 - 0.002)
            hc.name = "tổ ong " + s
        o.parent = HALF[s]
        LAY[lay, s] = (o, y)
WORD = {}
for n, _ in LET:
    loops = [G["P"], G["P_hole"]] if n == "P" else [G[n]]
    c = (G[n].min(0) + G[n].max(0)) / 2
    e = link("chữ " + n, None)
    for lay, inset, th, bev, y, m in (("gold", 0.0, 0.10, 0.012, 0.0, GOLD), ("plate", 0.024, 0.18, 0.026, -0.12, WHITE)):
        o = solid(f"{lay} {n}", [q - c for q in loops], inset, th, bev, m)
        o.rotation_mode = "QUATERNION"
        o.parent, o.location, o.rotation_quaternion = e, (0, y, 0), RX.to_quaternion()
    WORD[n] = (e, Vector((c[0], 0, c[1])))

# ------------------------------------------------------------------ hai nửa: tách ra, trôi lại gần, sập vào nhau
SEP, NEAR = 1.55, 0.27


def half(s, f):
    """Tư thế của một nửa so với chỗ đã khớp."""
    d = -1 if s == "L" else 1
    if f < CLICK - 6:
        u = smooth((f - 100) / (CLICK - 6 - 100))
        x = SEP + (NEAR - SEP) * u
    elif f < CLICK:
        x = NEAR * (1 - ((f - CLICK + 6) / 6) ** 2.6)
        u = 1.0
    else:
        t = f - CLICK
        x, u = -0.035 * math.exp(-t / 3.2) * math.cos(t * 1.15), 1.0      # nén rồi nảy nhẹ
    w = 1 - u
    M = Matrix.Translation((d * x, 0.35 * w * d + 0.03 * w * math.sin(f / 17 + d), 0.10 * w * math.sin(f / 21 + 2 * d) - 0.05 * d * w))
    M = M @ Matrix.Rotation(math.radians(-13 * d * w), 4, "Z") @ Matrix.Rotation(math.radians(4 * w * math.sin(f / 26)), 4, "X") @ Matrix.Rotation(math.radians(3.5 * d * w), 4, "Y")
    for lay, q, t0 in HIT:                                               # giật lùi khi một lớp đóng vào
        if q == s and f >= t0:
            t = f - t0
            M = Matrix.Translation((0, (0.16 if lay != "core" else -0.16) * math.exp(-t / 4) * math.sin(0.4 + t * 0.7), 0)) @ M
    return M


for s in "LR":
    for f in range(0, N + 2):
        KH[s].mat(f, half(s, f))
    KH[s].write()

FLY, SLAM = 17, 4
for lay, s, t0 in HIT:
    o, y = LAY[lay, s]
    d = -1 if s == "L" else 1
    c = Vector((*SHAPE[s].mean(0), 0))
    c = Vector((c[0], 0, c[1]))
    far, ax, ang, hov = {"core": (Vector((d * 5, 9, -2.0)), Vector((0.3, 0.2 * d, 1)), 150, Vector((0, 1.0, 0))),
                         "gold": (Vector((d * 6, -1.0, 5.0)), Vector((1, 0.2, 0.5 * d)), 200, Vector((0, -0.95, 0))),
                         "plate": (Vector((d * 9, -3.2, -1.2)), Vector((0.25, 0.1, 1)), -170 * d, Vector((0, -1.15, 0)))}[lay]
    K = Keys(o)
    base = Matrix.Translation((0, y, 0)) @ RX
    a = t0 - FLY - SLAM
    K.put("hide_render", 0, 1.0), K.put("hide_render", a, 0.0)
    for f in range(a, t0 + 1):
        if f <= t0 - SLAM:
            e = out3((f - a) / FLY)
            off, th = far * (1 - e) + hov * e, ang * (1 - e) + 7 * e
        else:
            e = ((f - t0 + SLAM) / SLAM) ** 2
            off, th = hov * (1 - e), 7 * (1 - e)
        R = Matrix.Rotation(math.radians(th), 4, ax.normalized())
        K.mat(f, Matrix.Translation(off + c) @ R @ Matrix.Translation(-c) @ base)
    K.write()

for i, (n, t0) in enumerate(LET):
    e, c = WORD[n]
    K = Keys(e)
    a = t0 - 13 - SLAM
    K.put("hide_render", 0, 1.0), K.put("hide_render", a, 0.0)
    for q in e.children:
        k2 = Keys(q)
        k2.put("hide_render", 0, 1.0), k2.put("hide_render", a, 0.0)
        k2.write()
    far, hov = Vector(((i - 2) * 1.6, -7.5, -1.5)), Vector((0, -1.7, 0))
    for f in range(a, t0 + 26):
        if f <= t0 - SLAM:
            g = out3((f - a) / 13)
            off, th = far * (1 - g) + hov * g, 200 * (1 - g) + 16 * g
        elif f <= t0:
            g = ((f - t0 + SLAM) / SLAM) ** 2
            off, th = hov * (1 - g), 16 * (1 - g)
        else:
            t = f - t0
            off, th = Vector((0, 0.10 * math.exp(-t / 3) * math.sin(t * 1.1), 0)), 0
        K.mat(f, Matrix.Translation(c + off) @ Matrix.Rotation(math.radians(th), 4, "X") @ Matrix.Scale(clamp((f - a + 1) / 5), 4))
    K.write()

# ------------------------------------------------------------------ bản vẽ
KL = []


def ink(o, f0, f1, a, off0, off1, col=CY, draw=True):
    """Nét tự vẽ từ f0 tới f1, sáng a, rồi tắt trong off0..off1."""
    if draw:
        draw_on(o, f0, f1)
    K = Keys(o)
    K.put("hide_render", 0, 1.0), K.put("hide_render", f0, 0.0), K.put("hide_render", off1, 1.0)
    for f, v in ((f0, a * 1.9), (f1, a * 1.3), (f1 + 12, a), (off0, a), (off1, 0.0)):
        K.put("color", f, (*col, v))
    K.write()


for s, p in SHAPE.items():
    q = np.roll(p, -200 if s == "L" else 90, 0)
    for j, (y, r, a) in enumerate(((-0.27, 0.012, 1.0), (0.61, 0.007, 0.35))):
        o = wire(f"nét {s}{j}", np.r_[q, q[:1]], y, r)
        o.parent = HALF[s]
        ink(o, 3 + 5 * j + (4 if s == "R" else 0), 40 + 5 * j, a, 88, 108)
    for j in range(0, 720, 60):                                         # cạnh nối mặt trước với mặt sau
        c = bpy.data.curves.new("cạnh", "CURVE")
        c.dimensions, c.bevel_depth = "3D", 0.005
        w = c.splines.new("POLY")
        w.points.add(1)
        for i, y in enumerate((-0.27, 0.61)):
            w.points[i].co = (p[j, 0], y, p[j, 1], 1)
        o = link("cạnh", c, LINE)
        o.parent = HALF[s]
        ink(o, 24 + j // 60, 36 + j // 60, 0.30, 84, 100)
th = np.linspace(0, 2 * math.pi, 181)
J2 = np.array([JOINT.x, JOINT.z])
for s, r, a in (("R", 0.437, 0.9), ("L", 0.68, 0.9), ("L", 1.15, 0.22), ("R", 1.85, 0.14)):
    o = wire("vòng khớp", J2 + r * np.c_[np.cos(th + 1), np.sin(th + 1)], -0.30, 0.008 if a > 0.5 else 0.004)
    o.parent = HALF[s]
    ink(o, 14, 46, a, 104, 122)
seg = lambda a, b, n=2: np.linspace(a, b, n)
for s, a, b in (("R", (J2[0] - 0.75, J2[1]), (J2[0] + 3.9, J2[1])), ("R", (J2[0], J2[1] - 0.75), (J2[0], J2[1] + 0.75)), ("L", (-3.9, 2.18), (0.4, 2.18)), ("R", (0.3, 2.18), (3.9, 2.18)), ("L", (-3.4, -2.18), (1.0, -2.18)),
                ("L", (-3.6, 2.7), (-0.75, -3.0)), ("R", (3.6, 2.7), (0.75, -3.0)), ("L", (-1.35, 2.7), (0.35, -0.7)), ("R", (1.35, 2.7), (-0.35, -0.7))):
    o = wire("nét dựng", seg(a, b), -0.28, 0.004)
    o.parent = HALF[s]
    ink(o, 1 + rnd.randrange(10), 32, 0.28, 84, 104)
for i in range(-14, 15):                                               # lưới nền
    for P in (seg((i * 0.8, -7), (i * 0.8, 7)), seg((-11.2, i * 0.5), (11.2, i * 0.5))):
        ink(wire("lưới", P, 2.6, 0.004), 1, 20, 0.055, 96, 150, draw=False)

# ------------------------------------------------------------------ năng lượng chạy trong khe, vòng sốc, tia lửa
seam = G["seam"]
o = wire("năng lượng khe", seam, 0.16, 0.034, mat=HOT)
draw_on(o, CLICK - 1, CLICK + 15)
K = Keys(o)
K.put("hide_render", 0, 1.0), K.put("hide_render", CLICK - 1, 0.0)
for f, a, w in ((CLICK - 1, 0.55, 1.0), (CLICK + 10, 0.42, 0.8), (CLICK + 34, 0.12, 0.1), (SWEEP - 10, 0.055, 0.0), (SWEEP + 18, 0.13, 0.0), (SWEEP + 44, 0.06, 0.0), (N, 0.06, 0.0)):
    K.put("color", f, (0.10 + 0.90 * (1 - w), 0.55 - 0.29 * (1 - w), 1.0 - 0.98 * (1 - w), a))
K.write()


def ring(f0, c, r1, life, a, col, thick=0.02, nrm=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=thick, major_segments=128, minor_segments=8)
    o = bpy.context.object
    o.data.materials.append(HOT)
    K = Keys(o)
    K.put("hide_render", 0, 1.0), K.put("hide_render", f0, 0.0), K.put("hide_render", f0 + life, 1.0)
    R = (nrm or Vector((0, -1, 0))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for f in range(f0, f0 + life + 1):
        u = (f - f0) / life
        r = 0.1 + r1 * (1 - (1 - u) ** 3)
        K.mat(f, Matrix.Translation(c) @ R @ Matrix.Diagonal((r, r, 1.0 + r * 0.2, 1)))
        K.put("color", f, (*col, a * (1 - u) ** 2.2))
    K.write()


me = bpy.data.meshes.new("tia")
V = [(0, 0, -1)] + [(0.5 * math.cos(t), 0.5 * math.sin(t), 0.45) for t in (0, 2.09, 4.19)] + [(0, 0, 1)]
me.from_pydata(V, [], [(0, 2, 1), (0, 3, 2), (0, 1, 3), (4, 1, 2), (4, 2, 3), (4, 3, 1)])
me.materials.append(HOT)


def sparks(f0, c, n, v0, life, size, col=OR, plane=0.35, spread=0.05):
    """Tia lửa bắn ra trong mặt logo, rơi theo trọng lực, kéo dài theo hướng bay."""
    for _ in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        v = Vector((math.cos(a), rnd.uniform(-1.3, 0.5) * plane, math.sin(a))) * v0 * rnd.uniform(0.25, 1.0) ** 1.4
        p = c + Vector((rnd.gauss(0, spread), rnd.gauss(0, spread), rnd.gauss(0, spread)))
        T, z, hot = int(life * rnd.uniform(0.45, 1.0)), size * rnd.uniform(0.5, 1.3), rnd.uniform(0.4, 1.0)
        o = link("tia", me)
        K = Keys(o)
        K.put("hide_render", 0, 1.0), K.put("hide_render", f0, 0.0), K.put("hide_render", f0 + T, 1.0)
        for f in range(f0, f0 + T + 1):
            t = f - f0
            L = clamp(v.length * 0.9, 0.02, 0.5)
            K.mat(f, Matrix.Translation(p) @ v.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((z, z, max(z, L * 0.55), 1)))
            w = hot * (1 - t / T) ** 1.3
            K.put("color", f, (1.0, col[1] + 0.42 * w, col[2] + 0.5 * w * w, w))
            p = p + v
            v = v * 0.93 + Vector((0, 0, -0.0042))
        K.write()


for lay, s, t0 in HIT:
    M = half(s, t0)
    c = Vector((*SHAPE[s].mean(0), 0))
    ring(t0, M @ Vector((c[0], -0.1, c[1])), 1.9, 13, 0.10, CY if lay != "plate" else OR, 0.008)
    P = SHAPE[s]
    for _ in range(9):
        q = P[rnd.randrange(720)]
        sparks(t0, M @ Vector((q[0], 0, q[1])), 4, 0.14, 20, 0.010)
sparks(CLICK, JOINT, 210, 0.42, 46, 0.0085, spread=0.25)
for _ in range(30):
    q = seam[rnd.randrange(len(seam))]
    sparks(CLICK + 2 + rnd.randrange(9), Vector((q[0], -0.1, q[1])), 3, 0.2, 34, 0.008)
ring(CLICK, JOINT + Vector((0, -0.3, 0)), 9.0, 24, 0.75, (0.35, 0.75, 1.0), 0.012)
ring(CLICK + 3, JOINT + Vector((0, -0.2, 0)), 5.5, 22, 0.45, OR, 0.010)
ring(CLICK + 1, JOINT, 7.0, 20, 0.30, (0.6, 0.85, 1.0), 0.010, Vector((0.25, -0.5, 1)))
for n, t0 in LET:
    c = WORD[n][1]
    ring(t0, c + Vector((0, -0.15, 0)), 1.3, 12, 0.10, OR, 0.010)
    sparks(t0, c + Vector((0, -0.1, -0.5)), 26, 0.24, 26, 0.015, spread=0.35)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1)
dust = bpy.context.object
dust.data.materials.append(LINE)
dm = dust.data
bpy.data.objects.remove(dust)
for i in range(260):                                                   # bụi lơ lửng, thành đốm mờ khi ra ngoài nét
    p = Vector((rnd.uniform(-6, 6), rnd.uniform(-6.5, 3), rnd.uniform(-4.4, 4)))
    o = link("bụi", dm)
    v, ph = Vector((rnd.gauss(0, 0.004), rnd.gauss(0, 0.004), rnd.uniform(0.001, 0.006))), rnd.uniform(0, 6)
    K, z = Keys(o), rnd.uniform(0.004, 0.012)
    warm = rnd.random() < 0.35
    for f in range(0, N + 9, 8):
        kick = out3((f - CLICK) / 40) * 1.6 * math.exp(-(p - JOINT).length / 3) if f > CLICK else 0     # cú sốc thổi bụi ra xa
        K.mat(f, Matrix.Translation(p + v * f + (p - JOINT).normalized() * kick) @ Matrix.Scale(z, 4))
        K.put("color", f, (*((1, 0.6, 0.3) if warm else (0.45, 0.7, 1)), 0.22 * (0.6 + 0.4 * math.sin(f / 13 + ph)) * clamp(f / 40) * (1 - 0.6 * smooth((f - 180) / 40))))
    K.write()

for v in PULSE:                                                        # vòng sáng chạy trong viền vàng: cú khớp, rồi nhịp cuối
    q = v.outputs[0]
    for f, r in ((0, -9), (CLICK - 1, -1.0), (CLICK + 22, 7.5), (LET[-1][1] - 1, 7.5), (LET[-1][1], -1.0), (LET[-1][1] + 24, 9.0)):
        q.default_value = r
        q.keyframe_insert("default_value", frame=f)


# ------------------------------------------------------------------ đèn, sàn, nền
def area(name, loc, tgt, size, e, col):
    L = bpy.data.lights.new(name, "AREA")
    L.shape, L.size, L.size_y, L.energy, L.color = "RECTANGLE", *size, e, col
    o = link(name, L)
    o.visible_camera = False
    LAMPS.append(o)
    o.matrix_world = Matrix.Translation(loc) @ (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    return o


LAMPS = []


def dim(o, *K):
    e = o.data.energy
    for f, k in K:
        o.data.energy = e * k
        o.data.keyframe_insert("energy", frame=f)


key = area("chính", (-6.5, -7, 6.5), (-0.6, 0, -0.6), (4, 3), 1500, (1, 0.96, 0.90))
fill = area("phụ", (9, -10, -2), (0.5, 0, -1.2), (3, 9), 430, (0.50, 0.74, 1))
topl = area("trên", (0, 1.5, 10), (0, 0, 0), (12, 3), 1100, (0.85, 0.93, 1))
rimL = area("viền xanh", (-9, 6, 1), (0, 0, -0.5), (2, 10), 1700, (0.16, 0.48, 1))
rimR = area("viền cam", (9, 6, 1), (0, 0, -0.5), (2, 10), 1500, (1, 0.42, 0.12))
low = area("dưới", (0, -7, -4.2), (0, 0, 0), (9, 1), 160, (0.4, 0.65, 1))
for o, a in ((key, 0.24), (fill, 0.20), (topl, 0.35), (rimL, 0.55), (rimR, 0.5), (low, 0.6)):     # mở màn gần tối, sáng dần khi ráp, bừng lên sau cú khớp
    dim(o, (1, a * 0.3), (45, a), (100, a + (0.75 - a) * 0.75), (CLICK - 12, a + (0.6 - a) * 0.6), (CLICK - 1, a + (0.5 - a) * 0.5), (CLICK + 30, 1.0))
sw = area("vệt quét", (-30, -31, -1), (-30, 0, -1), (1.7, 26), 2600, (1, 0.97, 0.92))               # phản chiếu trên mặt bóng thành vệt sáng chạy ngang
sw.rotation_mode = "QUATERNION"
r = Matrix.Rotation(math.radians(16), 4, "Y")
q0 = (r @ sw.matrix_world.to_quaternion().to_matrix().to_4x4()).to_quaternion()
K = Keys(sw)
K.put("hide_render", 0, 1.0), K.put("hide_render", SWEEP - 4, 0.0), K.put("hide_render", SWEEP + 36, 1.0)
for f in range(SWEEP - 4, SWEEP + 37):
    x = -17 + 34 * smooth((f - SWEEP + 4) / 40)
    K.mat(f, Matrix.Translation((x, -31, -1)) @ q0.to_matrix().to_4x4())
K.write()
fl = bpy.data.lights.new("chớp", "POINT")
fl.color, fl.shadow_soft_size = (0.55, 0.82, 1), 0.25
fo = link("chớp", fl)
fo.visible_glossy = False
fo.location = JOINT + Vector((0.05, -0.9, 0.0))
for f, e in ((0, 0), (118, 0), (CLICK - 6, 14), (CLICK - 1, 40), (CLICK, 420), (CLICK + 2, 110), (CLICK + 9, 26), (CLICK + 26, 0)):
    fl.energy = e
    fl.keyframe_insert("energy", frame=f)

bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, -4.42))
m, n_, k_, b = new_mat("sàn")
b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.006, 0.008, 0.012, 1), 0.16
nt, mr = n_.new("ShaderNodeTexNoise"), n_.new("ShaderNodeMapRange")
nt.inputs["Scale"].default_value = 30
k_.new(nt.outputs[0], mr.inputs[0])
mr.inputs[3].default_value, mr.inputs[4].default_value = 0.10, 0.26
k_.new(mr.outputs[0], b.inputs["Roughness"])
floor = bpy.context.object
floor.data.materials.append(m)
g_, ln, mr2, tb, ms = (n_.new("ShaderNode" + x) for x in ("NewGeometry", "VectorMath", "MapRange", "BsdfTransparent", "MixShader"))
ln.operation = "LENGTH"
k_.new(g_.outputs["Position"], ln.inputs[0]), k_.new(ln.outputs["Value"], mr2.inputs[0])
mr2.inputs[1].default_value, mr2.inputs[2].default_value, mr2.interpolation_type = 6.0, 17.0, "SMOOTHSTEP"        # sàn tan dần vào nền, không có đường chân trời
k_.new(mr2.outputs[0], ms.inputs[0]), k_.new(b.outputs[0], ms.inputs[1]), k_.new(tb.outputs[0], ms.inputs[2])
k_.new(ms.outputs[0], next(x for x in n_ if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
lit = bpy.data.collections.new("nhận đèn")                              # sàn chỉ phản chiếu logo, không phản chiếu các tấm đèn
for o in SC.collection.objects:
    if o.type in ("MESH", "CURVE") and o != floor:
        lit.objects.link(o)
for o in LAMPS:
    o.light_linking.receiver_collection = lit
w = bpy.data.worlds.new("nền")
SC.world = w
w.use_nodes = True
n_, k_ = w.node_tree.nodes, w.node_tree.links
tc, vm, mr, mx, lp, m2 = (n_.new("ShaderNode" + x) for x in ("TexCoord", "VectorMath", "MapRange", "Mix", "LightPath", "Mix"))
vm.operation, mx.data_type, m2.data_type = "DISTANCE", "RGBA", "RGBA"
k_.new(tc.outputs["Window"], vm.inputs[0])
vm.inputs[1].default_value = (0.5, 0.56, 0)
k_.new(vm.outputs["Value"], mr.inputs[0])
mr.inputs[1].default_value, mr.inputs[2].default_value, mr.interpolation_type = 0.05, 0.75, "SMOOTHSTEP"
k_.new(mr.outputs[0], mx.inputs["Factor"])
mx.inputs["A"].default_value, mx.inputs["B"].default_value = (0.011, 0.020, 0.040, 1), (0.0015, 0.002, 0.004, 1)
k_.new(lp.outputs["Is Camera Ray"], m2.inputs["Factor"])
m2.inputs["A"].default_value = (0.012, 0.016, 0.024, 1)
k_.new(mx.outputs["Result"], m2.inputs["B"])
k_.new(m2.outputs["Result"], n_["Background"].inputs["Color"])

# ------------------------------------------------------------------ máy quay: một cú liền
CAM = bpy.data.cameras.new("máy")
CAM.lens, CAM.sensor_width, CAM.clip_start = 50, 36, 0.05
CAM.dof.use_dof = True
co = link("máy", CAM)
SC.camera = co
#        khung  vị trí                 nhìn tới               nghiêng  khẩu độ
SHOT = [(1, (-6.2, -5.6, -2.6), (-1.9, 0, 0.5), -9, 0.16), (50, (-4.6, -14.0, -2.2), (-0.1, 0, 0.0), -4, 0.45), (100, (3.9, -14.4, 1.1), (0.0, 0, 0.0), 3, 0.6),
        (CLICK - 14, (1.25, -3.9, 0.75), (-0.36, 0, -0.2), 7, 0.13), (CLICK, (0.85, -3.3, 0.50), (-0.40, 0, -0.2), 5, 0.13)]
END = [(CLICK, SHOT[-1][1], SHOT[-1][2], 5, 0.13), (LET[2][1], (0.5, -21.0, 0.2), (0, 0, -1.12), 0, 2.5), (N, (0, -19.8, -0.9), (0, 0, -1.12), 0, 3.0)]


def hermite(T, P, f):
    """Đường cong mềm qua các mốc, dừng êm ở hai đầu."""
    P = np.array(P, float)
    i = min(max(int(np.searchsorted(T, f, "right")) - 1, 0), len(T) - 2)
    tan = lambda j: np.zeros_like(P[0]) if j in (0, len(T) - 1) else (P[j + 1] - P[j - 1]) / (T[j + 1] - T[j - 1])
    h = T[i + 1] - T[i]
    u = clamp((f - T[i]) / h)
    return (2 * u**3 - 3 * u**2 + 1) * P[i] + (u**3 - 2 * u**2 + u) * h * tan(i) + (3 * u**2 - 2 * u**3) * P[i + 1] + (u**3 - u**2) * h * tan(i + 1)


K = Keys(co)
SHAKE = [(t, 0.035) for *_, t in HIT] + [(CLICK, 0.20)] + [(t, 0.075) for _, t in LET]
for f in range(0, N + 2):
    if f < CLICK:
        v = hermite([s[0] for s in SHOT], [(*s[1], *s[2], s[3], math.log(s[4])) for s in SHOT], f)
    else:
        a, b, c = END
        pk = lambda s: np.array((*s[1], *s[2], s[3], math.log(s[4])), float)
        u = clamp((f - CLICK - 5) / (b[0] - CLICK - 5))                     # khựng lại 5 khung rồi lùi vọt ra
        e = 1 - (1 - u) ** 3.2 if u > 0 else 0.0
        e = e * smooth(u * 3.5) if u < 1 / 3.5 else e
        v = pk(a) + (pk(b) - pk(a)) * e
        v = v + (pk(c) - pk(b)) * smooth((f - LET[1][1]) / (N - LET[1][1]) * 0.5 + 0.0) * 2 * (f > LET[1][1])
    p, t = Vector(v[:3]), Vector(v[3:6])
    amp = sum(a * math.exp(-(f - q) / 5) for q, a in SHAKE if f >= q)
    dist = (p - t).length
    j = Vector([noise.noise(Vector((f * 0.9, 3.1 + 5.3 * k, 7.7))) for k in range(3)]) * amp   # không dùng noise_vector: nó ra số khác nhau ở mỗi lần mở Blender
    j = j * min(dist, 11) * 0.10
    M = Matrix.Translation(p + j) @ (t + j * 0.4 - p).to_track_quat("-Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(v[6]) + amp * 0.10 * noise.noise(Vector((f * 0.8, 9.2, 1)))  , 4, "Z")
    K.mat(f, M)
    CAM.dof.focus_distance, CAM.dof.aperture_fstop = dist - 0.25, math.exp(v[7])
    CAM.dof.keyframe_insert("focus_distance", frame=f), CAM.dof.keyframe_insert("aperture_fstop", frame=f)
K.write()

from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

JS = []                                                                # vị trí khớp trên hình ở từng khung, để toả tia sáng ở hậu kỳ
for f in range(1, N + 1):
    SC.frame_set(f)
    v = world_to_camera_view(SC, co, JOINT)
    JS.append((round(v.x, 4), round(1 - v.y, 4)))
(D / "sting-events.json").write_text(json.dumps(dict(joint=JS, fps=FPS, frames=N, hit=HIT, click=CLICK, letters=LET, sweep=SWEEP, fly=FLY + SLAM)), encoding="utf-8")

# ------------------------------------------------------------------ dựng
r = SC.render
r.engine, r.resolution_x, r.resolution_y, r.fps = "CYCLES", 1920, 1080, FPS
r.resolution_percentage = int(A[2]) if len(A) > 2 else 100
r.use_persistent_data, r.use_motion_blur, r.motion_blur_shutter = True, True, 0.5
r.threads_mode, r.threads = "FIXED", 4
P_ = bpy.context.preferences.addons["cycles"].preferences
P_.compute_device_type = "OPTIX"
P_.get_devices()
for d in P_.devices:
    d.use = d.type == "OPTIX"
assert any(d.use for d in P_.devices), "không có GPU OptiX"
C = SC.cycles
C.device, C.samples, C.use_denoising, C.denoiser, C.adaptive_threshold, C.max_bounces, C.transparent_max_bounces = "GPU", int(A[3]) if len(A) > 3 else 96, True, "OPTIX", 0.02, 8, 24
C.sample_clamp_indirect = 6
SC.view_settings.view_transform, SC.view_settings.look = "AgX", "AgX - High Contrast"
r.image_settings.file_format, r.image_settings.color_depth = "PNG", "16"
SC.frame_start, SC.frame_end = 1, N
out = pathlib.Path(A[0])
out.mkdir(parents=True, exist_ok=True)
if A[0].endswith(".blend"):
    raise SystemExit
import time
t = time.time()
F = [int(x) for x in A[1].split(",")] if "-" not in A[1] else range(int(A[1].split("-")[0]), int(A[1].split("-")[1]) + 1)
k = 0
for f in F:
    q = out / f"f{f:05d}.png"
    if q.exists():
        continue
    SC.frame_set(f)
    r.filepath = str(q.with_suffix(".part.png"))
    bpy.ops.render.render(write_still=True)
    pathlib.Path(r.filepath).replace(q)
    k += 1
print("XONG", k, "khung", round((time.time() - t) / max(k, 1), 2), "s/khung", flush=True)

"""Mockup logo VIPLA trên hộp và các vật liệu, cùng bộ ảnh logo 3D cho sổ hướng dẫn logo.

    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/brand/mockups.py -- <thư mục ra> <tên,tên|all|3d|mock> [pct] [samples]
    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/brand/mockups.py -- <thư mục ra> glb

Đơn vị: 1 = 1 cm. Mực in là một lớp mỏng cắt đúng theo đường viền logo (logo-outline.json) nên nét ở mọi cỡ; khắc và chạm nổi là khối thật.
Ảnh hộp lấy từ brand/guideline/art/box_art.jpg (box_art.html). Kích thước vật trong ảnh chỉ để minh hoạ."""
import json
import math
import pathlib
import random
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT = pathlib.Path(A[0]).resolve()
PCT, SPP = int(A[2]) if len(A) > 2 else 100, int(A[3]) if len(A) > 3 else 160
D = pathlib.Path(__file__).resolve().parents[2]
G = {k: np.array(v) for k, v in json.loads((D / "brand/logo/v2/logo-outline.json").read_text()).items()}
MESH = np.load(D / "brand/logo/v2/logo-mesh.npz")
WORD = [["V"], ["I"], ["P", "P_hole"], ["L"], ["A"]]
SC = None


def srgb(h):
    return tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))


BLACK, WHITE, GOLD, BRIGHT = srgb("#131418"), (0.86, 0.87, 0.88), srgb("#B5832A"), srgb("#D9A63F")


def reset():
    global SC
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SC = bpy.context.scene


def link(o):
    SC.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ vật liệu
def mat(name, col=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, coat=0.0, **k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rough, metal
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = coat, 0.05
    for n, v in k.items():
        b.inputs[n.replace("_", " ")].default_value = v
    return m


def tree(m):
    n, k = m.node_tree.nodes, m.node_tree.links
    return n, k, n["Principled BSDF"]


def bump(m, h, strength, dist, into="Normal"):
    n, k, b = tree(m)
    p = n.new("ShaderNodeBump")
    p.inputs["Strength"].default_value, p.inputs["Distance"].default_value = strength, dist
    k.new(h, p.inputs["Height"])
    k.new(p.outputs["Normal"], b.inputs[into])


def noise(m, scale, stretch=(1, 1, 1), detail=6.0):
    n, k, _ = tree(m)
    t, v, z = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise")
    v.inputs["Scale"].default_value = stretch
    z.inputs["Scale"].default_value, z.inputs["Detail"].default_value = scale, detail
    k.new(t.outputs["Object"], v.inputs[0]), k.new(v.outputs[0], z.inputs[0])
    return z.outputs[0]


def ramp(m, x, *stops, into="Base Color"):
    n, k, b = tree(m)
    r = n.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for q, (p, c) in zip(e, stops):
        q.position, q.color = p, (*c, 1) if len(c) == 3 else c
    k.new(x, r.inputs[0])
    if into:
        k.new(r.outputs[0], b.inputs[into])
    return r.outputs[0]


def M_(m, op, a, b=None, c=None):
    n, k, _ = tree(m)
    q = n.new("ShaderNodeMath")
    q.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float, np.floating)):
            q.inputs[i].default_value = x
        else:
            k.new(x, q.inputs[i])
    return q.outputs[0]


def carbon(scale=15.0, lift=1.0):
    """Sợi carbon dệt chéo 2/2 phủ bóng; scale: số sợi trên một đơn vị dài."""
    m = mat("carbon", rough=0.34, metal=0.45, coat=1.0)
    n, k, b = tree(m)
    tc, sx = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    k.new(tc.outputs["Object"], sx.inputs[0])
    F = lambda op, x, y=None: M_(m, op, x, y)
    r = math.sqrt(0.5) * scale
    u, v = F("MULTIPLY", F("ADD", sx.outputs[0], sx.outputs[1]), r), F("MULTIPLY", F("SUBTRACT", sx.outputs[0], sx.outputs[1]), r)
    warp = F("LESS_THAN", F("FLOORED_MODULO", F("ADD", F("FLOOR", u), F("FLOOR", v)), 4.0), 2.0)
    hump = lambda x: F("SINE", F("MULTIPLY", F("FRACT", x), math.pi))
    h = F("ADD", F("MULTIPLY", warp, hump(u)), F("MULTIPLY", F("SUBTRACT", 1.0, warp), hump(v)))
    ramp(m, F("MULTIPLY", h, F("ADD", F("MULTIPLY", warp, 0.65), 0.35)), (0, (0.006 * lift, 0.007 * lift, 0.009 * lift)), (1, (0.055 * lift, 0.062 * lift, 0.075 * lift)))
    bump(m, h, 0.35, 0.3 / scale)
    return m


# ------------------------------------------------------------------ hình logo
def groups(kind):
    """[(tên, các vòng, có phải mảnh vàng không)], tâm ở (0, 0), bề rộng 1."""
    g = [(["left"], False), (["right"], True)] + ([(w, False) for w in WORD] if kind == "logo" else [])
    P = np.concatenate([G[n] for w, _ in g for n in w])
    lo, hi = P.min(0), P.max(0)
    return [([(G[n] - (lo + hi) / 2) / (hi - lo)[0] for n in w], r) for w, r in g]


def rrect(w, h, r, n=10):
    P = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        P += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return np.array(P)


def slab(name, loops, thick, m, bev=0.0, z=0.0, parent=None, res=3):
    """Tấm cắt theo đường viền, mặt trên ở cao độ z."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode, c.extrude, c.bevel_depth, c.bevel_resolution, c.offset = "2D", "BOTH", max(thick / 2 - bev, 0), bev, res, -bev
    for p in loops:
        s = c.splines.new("POLY")
        s.points.add(len(p) - 1)
        s.points.foreach_set("co", np.c_[p, np.zeros(len(p)), np.ones(len(p))].ravel())
        s.use_cyclic_u, s.use_smooth = True, len(p) > 20
    c.materials.append(m)
    o = link(bpy.data.objects.new(name, c))
    o.location.z = z - thick / 2
    o.parent = parent
    return o


def ink(kind, w, main, right=None, at=(0, 0), z=0.0, thick=0.004, bev=0.0, parent=None, rot=0.0):
    """Logo in hoặc đắp trên mặt phẳng, đáy ở cao độ z."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    R = np.array([[c, s], [-s, c]])
    return [slab("mực", [q * w @ R + at for q in L], thick, (right or main) if r else main, bev, z + thick, parent) for L, r in groups(kind)]


def holes(kind, w, at=(0, 0)):
    return [q * w + at for L, _ in groups(kind) for q in L]


def empty(loc=(0, 0, 0), rot=(0, 0, 0)):
    e = link(bpy.data.objects.new("nhóm", None))
    e.location, e.rotation_euler = loc, [math.radians(a) for a in rot]
    return e


def box(name, size, m, loc=(0, 0, 0), bev=0.05, parent=None):
    """Hộp, đáy ở loc."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name, o.scale, o.location = name, size, Vector(loc) + Vector((0, 0, size[2] / 2))
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev:
        b = o.modifiers.new("bo", "BEVEL")
        b.width, b.segments = bev, 3
        o.data.shade_smooth()
        o.modifiers.new("pháp tuyến", "WEIGHTED_NORMAL")
    o.data.materials.append(m)
    o.parent = parent
    return o


# ------------------------------------------------------------------ đèn, nền, máy quay
def area(loc, tgt, size, e, col=(1, 1, 1)):
    L = bpy.data.lights.new("đèn", "AREA")
    L.shape, L.size, L.size_y, L.energy, L.color = "RECTANGLE", *size, e, col
    o = link(bpy.data.objects.new("đèn", L))
    o.visible_camera = False
    o.matrix_world = Matrix.Translation(loc) @ (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    return o


def studio(s, floor, world=0.35, key=1.0, tint=(1, 1, 1), back=1.5, soft=1.0, fill=1.0, low=1.9):
    """s: cỡ vật (cm). Bàn rộng, đèn tấm lớn bên trái, đèn viền phía sau (back: độ cao; thấp thì không hắt bóng lên mặt phẳng nằm). soft: cỡ đèn chính; low: độ cao đèn chính, thấp thì nổi rõ khối."""
    w = bpy.data.worlds.new("nền")
    SC.world, w.use_nodes = w, True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*(world * c for c in tint), 1)
    if floor:
        bpy.ops.mesh.primitive_plane_add(size=s * 40)
        bpy.context.object.data.materials.append(floor)
    k = s * s * key
    area((-1.6 * s, (-0.9 if low > 1 else 0.9) * s, low * s), (0, 0, 0.2 * s), (1.3 * s * soft, 1.0 * s * soft), 26 * k, (1, 0.97, 0.93))
    area((1.9 * s, -0.4 * s, 1.0 * s), (0, 0, 0.2 * s), (0.7 * s, 1.6 * s), 7 * k * fill, (0.88, 0.94, 1))
    area((0.2 * s, 2.0 * s, back * s), (0, 0, 0.1 * s), (2.6 * s, 0.7 * s), 17 * k, (1, 1, 1))


def camera(loc, tgt, lens=70, fstop=8.0, focus=None):
    c = bpy.data.cameras.new("máy")
    c.lens, c.sensor_width, c.clip_start, c.clip_end = lens, 36, 0.05, 5000
    o = link(bpy.data.objects.new("máy", c))
    o.matrix_world = Matrix.Translation(loc) @ (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop, c.dof.focus_distance = True, fstop, (Vector(focus or tgt) - Vector(loc)).length
    SC.camera = o


def table(col, rough=0.6):
    m = mat("bàn", col, rough)
    bump(m, noise(m, 6.0), 0.05, 0.05)
    return m


# ------------------------------------------------------------------ mockup
def m_box():
    """Hộp sản phẩm: giấy in bốn màu, cán mờ."""
    W, H, T, px, X, Y = 24.0, 32.0, 9.0, 80.0, 2640.0, 3280.0
    art = bpy.data.images.load(str(D / "brand/guideline/art/box_art.jpg"))
    m = mat("giấy cán mờ", rough=0.42, coat=0.15)
    n, k, b = tree(m)
    t = n.new("ShaderNodeTexImage")
    t.image = art
    k.new(t.outputs[0], b.inputs["Base Color"])
    bump(m, noise(m, 9.0), 0.02, 0.02)

    def one(loc, rot):
        e = empty(loc, rot)
        o = box("hộp", (W, T, H), m, bev=0.12, parent=e)
        uv = o.data.uv_layers.active or o.data.uv_layers.new()
        for f in o.data.polygons:
            a = f.normal
            for li in f.loop_indices:
                x, y, z = o.data.vertices[o.data.loops[li].vertex_index].co
                z += H / 2 if z < H else 0
                z = o.data.vertices[o.data.loops[li].vertex_index].co.z + H / 2
                if a.y < -0.5:
                    p = (x + W / 2) * px, (H - z) * px
                elif a.x > 0.5:
                    p = 1920 + (y + T / 2) * px, (H - z) * px
                elif a.z > 0.5:
                    p = (x + W / 2) * px, 2560 + (T / 2 - y) * px
                else:
                    p = 1960 + (y + T / 2) * 8, 1200 + z * 8
                uv.data[li].uv = p[0] / X, 1 - p[1] / Y
        return e
    one((-13, 0, 0), (0, 0, -28))
    one((22, -4, 4.5), (-90, 0, 24))
    studio(38, table((0.42, 0.43, 0.45)), 0.42, 1.0)
    camera((4, -146, 64), (2.5, 0, 14.6), 76, 16)


def m_carton():
    """Thùng vận chuyển: carton nâu, in một màu đen."""
    m = mat("carton", rough=0.85)
    x = noise(m, 1.1, (1, 1, 14), 9)
    ramp(m, x, (0.25, (0.33, 0.205, 0.11)), (0.75, (0.45, 0.295, 0.165)))
    bump(m, x, 0.12, 0.05)
    k, tape = mat("mực đen", (0.022, 0.021, 0.021), 0.7), mat("băng dính", (0.40, 0.27, 0.14), 0.45, coat=0.15)
    e = empty((0, 0, 0), (0, 0, -33))
    W, T, H = 38, 28, 24
    box("thùng", (W, T, H - 0.3), m, bev=0.25, parent=e)
    for s in (-1, 1):
        box("nắp", (W - 0.1, T / 2 - 0.12, 0.3), m, (0, s * (T / 4 + 0.02), H - 0.3), 0.1, e)
    box("băng", (W + 0.06, 5, 0.02), tape, (0, 0, H), 0, e)
    for s in (-1, 1):
        box("băng", (0.02, 5, 6), tape, (s * (W / 2 + 0.012), 0, H - 6 + 0.02), 0, e)
    f = empty((0, -T / 2 - 0.005, H / 2), (90, 0, 0))
    f.parent = e
    ink("logo", 15, k, z=0.0, thick=0.006, parent=f)
    g = empty((W / 2 + 0.005, 0, 8.5), (90, 0, 90))
    g.parent = e
    ink("mark", 9, k, z=0.0, thick=0.006, parent=g)
    studio(34, table((0.36, 0.37, 0.38)), 0.42, 1.0, back=1.15)
    camera((8, -138, 58), (0.5, 0, 10.2), 74, 16)


def m_card():
    """Danh thiếp: ép nhũ vàng trên giấy đen, in mực trên giấy trắng."""
    rnd = random.Random(4)
    blk, wht = mat("giấy đen", (0.012, 0.012, 0.014), 0.72), mat("giấy trắng", (0.80, 0.79, 0.77), 0.75)
    for m in (blk, wht):
        bump(m, noise(m, 55.0, detail=8), 0.10, 0.01)
    foil = mat("nhũ vàng", (1.0, 0.66, 0.24), 0.22, 1.0)
    bump(foil, noise(foil, 20.0), 0.03, 0.01)
    W, H, T = 9.0, 5.4, 0.045
    e = empty((-3.0, 0.4, 0), (0, 0, 14))
    for i in range(14):
        a = empty((rnd.uniform(-.03, .03), rnd.uniform(-.03, .03), 0), (0, 0, rnd.uniform(-.5, .5)))
        a.parent = e
        slab("thẻ", [rrect(W, H, 0.02, 2)], T, blk, 0.004, (i + 1) * T, a)
    ink("mark", 3.0, foil, z=14 * T + 0.0005, thick=0.002, parent=a)
    f = empty((4.7, -2.2, 0), (0, 0, -11))
    for i in range(4):
        a = empty((rnd.uniform(-.04, .04), rnd.uniform(-.04, .04), 0), (0, 0, rnd.uniform(-.7, .7)))
        a.parent = f
        slab("thẻ", [rrect(W, H, 0.02, 2)], T, wht, 0.004, (i + 1) * T, a)
    ink("logo", 3.1, mat("mực đen", BLACK, 0.5), mat("mực vàng", GOLD, 0.45), z=4 * T + 0.0005, thick=0.001, parent=a)
    studio(12, table((0.17, 0.175, 0.185), 0.5), 0.42, 0.9)
    camera((2.0, -19, 25), (0.9, -0.75, 0), 55, 9)


def m_metal():
    """Kim loại: khắc laser trên nhôm anốt đen, khắc sâu tô đen trên đồng thau xước."""
    al = mat("nhôm anốt đen", (0.014, 0.015, 0.018), 0.38, 0.55)
    bump(al, noise(al, 160.0, detail=3), 0.06, 0.003)
    las = mat("vết khắc laser", (0.66, 0.67, 0.69), 0.42, 0.9)
    bump(las, noise(las, 60.0, (1, 14, 1)), 0.15, 0.003)
    br = mat("đồng thau xước", (0.86, 0.60, 0.27), 0.27, 1.0, Anisotropic=0.7)
    s = noise(br, 9.0, (0.25, 60, 1), 5)
    ramp(br, s, (0.2, (0.20,) * 3), (0.8, (0.38,) * 3), into="Roughness")
    bump(br, s, 0.05, 0.004)
    fill = mat("sơn đen lòng khắc", (0.01, 0.01, 0.011), 0.35)
    e = empty((-3.6, 0.35, 0), (0, 0, 9))
    slab("tấm nhôm", [rrect(6.6, 7.6, 0.45)], 0.3, al, 0.035, 0.3, e)
    ink("logo", 4.6, las, z=0.3, thick=0.0008, parent=e)
    f = empty((4.0, -0.3, 0), (0, 0, -7))
    slab("đáy khắc", [rrect(6.2, 6.0, 0.45)], 0.2, fill, 0.03, 0.22, f)
    slab("tấm đồng", [rrect(6.4, 6.2, 0.5)] + holes("mark", 4.7), 0.12, br, 0.012, 0.32, f)
    studio(11, table((0.055, 0.058, 0.064), 0.45), 0.22, 1.0)
    camera((1.0, -17, 20.5), (0.15, -0.2, 0.1), 54, 9)


def m_carbon():
    """Tấm carbon phủ bóng: in trắng và vàng."""
    e = empty((0, 0, 0), (0, 0, -12))
    c = carbon(7.0, 1.25)
    slab("tấm carbon", [rrect(15, 10.5, 0.7)], 0.3, c, 0.06, 0.3, e)
    ink("logo", 7.0, mat("mực trắng", WHITE, 0.3, coat=0.5), mat("mực vàng", BRIGHT, 0.3, coat=0.5), z=0.3, thick=0.006, parent=e)
    studio(14, table((0.50, 0.51, 0.53), 0.5), 0.34, 1.0, back=0.35)
    camera((3.0, -25, 23), (0.2, -0.3, 0), 55, 9)


def decal(g, i, side, u, lo, hi):
    """Chiếu chữ V đen lên vật liệu thứ i của vỏ g, từ phía ngoài vào."""
    m = g.data.materials[i] = g.data.materials[i].copy()
    n, k, bs = tree(m)
    geo, sep = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeSeparateXYZ")
    k.new(geo.outputs["Position"], sep.inputs[0])
    w = 1.75 * u
    c = Vector((0, lo[1] + 0.435 * (hi - lo)[1], lo[2] + 0.292 * (hi - lo)[2]))
    com, t, mx = n.new("ShaderNodeCombineXYZ"), n.new("ShaderNodeTexImage"), n.new("ShaderNodeMix")
    k.new(M_(m, "ADD", M_(m, "MULTIPLY", M_(m, "SUBTRACT", sep.outputs[1], c.y), side / w), 0.5), com.inputs[0])
    k.new(M_(m, "ADD", M_(m, "MULTIPLY", M_(m, "SUBTRACT", sep.outputs[2], c.z), 1 / w), 0.5), com.inputs[1])
    k.new(com.outputs[0], t.inputs[0])
    t.image, t.extension, t.interpolation = bpy.data.images.load(str(D / "brand/logo/v2/files/vipla-mark_dark.png")), "CLIP", "Cubic"
    nx = n.new("ShaderNodeSeparateXYZ")
    k.new(geo.outputs["Normal"], nx.inputs[0])
    face = M_(m, "GREATER_THAN", M_(m, "MULTIPLY", nx.outputs[0], float(side)), 0.2)
    mx.data_type = "RGBA"
    old = bs.inputs["Base Color"]
    if old.is_linked:
        k.new(old.links[0].from_socket, mx.inputs["A"])
    else:
        mx.inputs["A"].default_value = old.default_value
    mx.inputs["B"].default_value = (*BLACK, 1)
    k.new(M_(m, "MULTIPLY", t.outputs["Alpha"], face), mx.inputs["Factor"])
    k.new(mx.outputs["Result"], old)


def m_armor():
    """Giáp đùi Tusker: decal nước màu đen trên sơn trắng bóng."""
    lib = str(D / "armors/Tusker/lower-body/blender/VPII-Tusker-lower-body-layers.blend")
    with bpy.data.libraries.load(lib, link=False) as (a, b):
        b.collections = [c for c in a.collections if c in ("Đùi · phải", "Hông · phải", "Gối · phải", "Ống chân · phải", "Khung chậu · phải", "Khung chậu · giữa")]
    for c in b.collections:
        SC.collection.children.link(c)
    bpy.context.view_layer.update()
    g = [o for o in SC.objects if "Vỏ đùi ngoài" in o.name]
    assert len(g) == 1, [o.name for o in g]
    g = g[0]
    P = np.array([g.matrix_world @ v.co for v in g.data.vertices])
    lo, hi = P.min(0), P.max(0)
    side = 1 if (lo + hi)[0] > 0 else -1
    print("vỏ đùi", lo.round(2), hi.round(2), "phía", side)
    u = (hi - lo)[2] / 11.56                                               # chiều cao vỏ thật 115,6 mm: u là 1 cm trong cảnh này
    for i in [i for i, x in enumerate(g.data.materials) if "trắng" in x.name]:
        decal(g, i, side, u, lo, hi)
    mid = Vector(((lo + hi) / 2)[0:3])
    s = 12 * u
    studio(s, None, 0.24, 1.7)
    for o in list(SC.objects):
        if o.name.startswith("đèn"):
            o.location = Matrix.Rotation(math.radians(90 * side), 4, "Z") @ o.location + mid
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = (mid - o.location).to_track_quat("-Z", "Y")
    camera(mid + Vector((side * 30, -13, 3.5)) * u, mid + Vector((0, 0.3, -2.3)) * u, 96, 11, focus=(hi[0] if side > 0 else lo[0], mid.y, mid.z))
    SC.camera.data.dof.aperture_fstop = 11 / max(u, 1e-6) if u < 1 else 11
    w_ = SC.world.node_tree
    lp, bg = w_.nodes.new("ShaderNodeLightPath"), w_.nodes.new("ShaderNodeMix")
    bg.data_type = "RGBA"
    w_.links.new(lp.outputs["Is Camera Ray"], bg.inputs["Factor"])
    bg.inputs["A"].default_value, bg.inputs["B"].default_value = (0.32, 0.33, 0.34, 1), (0.10, 0.108, 0.12, 1)
    w_.links.new(bg.outputs["Result"], w_.nodes["Background"].inputs[0])


def m_resin():
    """Nhựa resin in 3D: logo nổi và logo chìm."""
    m = mat("resin xám", (0.33, 0.345, 0.36), 0.46)
    n, k, _ = tree(m)
    tc, sp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    k.new(tc.outputs["Object"], sp.inputs[0])
    bump(m, M_(m, "SINE", M_(m, "MULTIPLY", M_(m, "ADD", sp.outputs[1], M_(m, "MULTIPLY", sp.outputs[2], 3.0)), 2 * math.pi / 0.03)), 0.05, 0.002)
    e = empty((-3.45, 0.3, 0), (0, 0, 8))
    slab("tấm", [rrect(6.3, 6.3, 0.6)], 0.4, m, 0.06, 0.4, e)
    ink("mark", 4.6, m, z=0.395, thick=0.16, bev=0.025, parent=e)
    f = empty((3.5, -0.3, 0), (0, 0, -8))
    slab("đáy", [rrect(6.1, 6.1, 0.55)], 0.3, m, 0.02, 0.30, f)
    slab("tấm", [rrect(6.3, 6.3, 0.6)] + holes("mark", 4.6), 0.20, m, 0.018, 0.4, f)
    studio(11, table((0.10, 0.105, 0.115), 0.6), 0.05, 1.5, back=0.4, soft=0.3, fill=0.5, low=0.62)
    camera((0.8, -17.5, 19), (0.05, -0.2, 0.1), 54, 9)


def m_acrylic():
    """Bảng mica trong đứng trên đế đen: in trắng mặt sau, đèn hắt từ đế."""
    ac = mat("mica trong", (0.97, 0.985, 0.99), 0.01, Transmission_Weight=1.0, IOR=1.49)
    base = mat("đế đen", (0.012, 0.012, 0.014), 0.32, coat=0.3)
    f = empty((0, 0, 1.55), (90, 0, 0))
    slab("tấm mica", [rrect(13, 11.6, 0.6) + (0, 5.3)], 0.5, ac, 0.03, 0.25, f)
    wh, go = (mat(n_, c, 0.5, Emission_Color=(*c, 1), Emission_Strength=0.55) for n_, c in (("mực trắng", WHITE), ("mực vàng", BRIGHT)))
    ink("logo", 7.6, wh, go, at=(0, 6.0), z=0.256, thick=0.004, parent=f)
    box("đế", (15.5, 5.0, 1.6), base, bev=0.12)
    g = empty((0, -2.5, 0.8), (90, 0, 0))
    ink("mark", 0.95, mat("khắc vàng", (1.0, 0.60, 0.22), 0.3, 1.0), z=0.0, thick=0.004, parent=g)
    area((0, 0, 1.7), (0, 0, 9), (12, 0.35), 110, (0.80, 0.90, 1))
    studio(15, mat("mặt bàn tối", (0.012, 0.013, 0.016), 0.30), 0.09, 0.8)
    camera((9.5, -47, 17.5), (0, 0, 6.6), 72, 11)


def m_patch():
    """Vải: miếng thêu trên vải bố."""
    def weave(m, s, st):
        n, k, _ = tree(m)
        tc, sp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
        k.new(tc.outputs["Object"], sp.inputs[0])
        w = [M_(m, "ABSOLUTE", M_(m, "SINE", M_(m, "MULTIPLY", sp.outputs[i], math.pi * s))) for i in (0, 1)]
        chk = M_(m, "LESS_THAN", M_(m, "FLOORED_MODULO", M_(m, "ADD", M_(m, "FLOOR", M_(m, "MULTIPLY", sp.outputs[0], s)), M_(m, "FLOOR", M_(m, "MULTIPLY", sp.outputs[1], s))), 2.0), 1.0)
        h = M_(m, "ADD", M_(m, "MULTIPLY", w[0], chk), M_(m, "MULTIPLY", w[1], M_(m, "SUBTRACT", 1.0, chk)))
        bump(m, M_(m, "ADD", h, M_(m, "MULTIPLY", noise(m, 1.5), 1.2)), st, 0.35 / s)
        return h

    def thread(name, col, ang, s=13.0):
        """Chỉ thêu: sọc sát nhau, óng theo hướng chỉ."""
        m = mat(name, col, 0.42, Sheen_Weight=0.35)
        n, k, _ = tree(m)
        tc, sp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
        k.new(tc.outputs["Object"], sp.inputs[0])
        a = math.radians(ang)
        v = M_(m, "ADD", M_(m, "MULTIPLY", sp.outputs[0], -math.sin(a) * s), M_(m, "MULTIPLY", sp.outputs[1], math.cos(a) * s))
        h = M_(m, "ABSOLUTE", M_(m, "SINE", M_(m, "MULTIPLY", M_(m, "ADD", v, M_(m, "MULTIPLY", noise(m, 9.0), 0.5)), math.pi)))
        dark = tuple(c * 0.55 for c in col)
        ramp(m, h, (0.0, dark), (0.5, col))
        bump(m, h, 0.7, 0.35 / s)
        return m
    cv = mat("vải bố", (0.30, 0.29, 0.26), 0.9)
    h = weave(cv, 9.0, 0.8)
    ramp(cv, h, (0.0, (0.15, 0.145, 0.13)), (0.8, (0.33, 0.32, 0.285)))
    tw = mat("nền miếng thêu", (0.013, 0.014, 0.017), 0.8)
    weave(tw, 22.0, 0.7)
    e = empty((0, 0, 0.0), (0, 0, -9))
    slab("miếng", [rrect(8.0, 8.3, 1.0, 24)], 0.16, tw, 0.03, 0.17, e)
    ed = rrect(7.95, 8.25, 1.0, 24)                                       # viền vắt sổ: ống có gân chéo, mỗi gân là một vòng chỉ
    d = np.r_[0, np.cumsum(np.hypot(*(np.roll(ed, -1, 0) - ed).T))]
    ribs, per, ring = 300, 8, 14
    q = np.linspace(0, d[-1], ribs * per, endpoint=False)
    ce = np.c_[np.interp(q, d, np.r_[ed[:, 0], ed[0, 0]]), np.interp(q, d, np.r_[ed[:, 1], ed[0, 1]])]
    t = np.roll(ce, -4, 0) - np.roll(ce, 4, 0)
    nr = np.c_[t[:, 1], -t[:, 0]] / np.hypot(*t.T)[:, None]
    an = np.arange(ring) / ring * 2 * math.pi
    ph = np.abs(np.sin(math.pi * (np.arange(ribs * per)[:, None] / per + 0.5 * np.cos(an)[None])))
    rad = 0.115 + 0.030 * ph
    V = np.concatenate([ce[:, None] + (nr[:, None] * (rad * np.cos(an))[..., None]), (0.13 + rad * np.sin(an))[..., None]], -1).reshape(-1, 3)
    N = ribs * per
    F = [(i * ring + j, i * ring + (j + 1) % ring, (i + 1) % N * ring + (j + 1) % ring, (i + 1) % N * ring + j) for i in range(N) for j in range(ring)]
    me = bpy.data.meshes.new("viền")
    me.from_pydata(V.tolist(), [], F)
    me.shade_smooth()
    me.materials.append(mat("chỉ viền", BRIGHT, 0.5, Sheen_Weight=0.35))
    link(bpy.data.objects.new("viền", me)).parent = e
    ink("logo", 5.5, thread("chỉ trắng", (0.78, 0.78, 0.76), 62), thread("chỉ vàng", BRIGHT, -62), z=0.165, thick=0.085, bev=0.035, parent=e)
    studio(12, cv, 0.24, 0.95)
    camera((2.0, -18.5, 20.5), (0.1, -0.25, 0), 60, 8)


def m_wood():
    """Gỗ: đốt laser."""
    def wood(name, a, b_, shift):
        m = mat(name, rough=0.5, coat=0.08)
        n, k, _ = tree(m)
        z = noise(m, 0.5, (0.16, 3.2, 1), 8)
        f = noise(m, 5.0, (0.5, 22, 1), 6)
        x = M_(m, "ADD", M_(m, "MULTIPLY", M_(m, "ADD", M_(m, "MULTIPLY", M_(m, "SINE", M_(m, "ADD", M_(m, "MULTIPLY", z, 26.0), shift)), 0.5), 0.5), 0.5), M_(m, "MULTIPLY", f, 0.45))
        ramp(m, x, (0.12, a), (0.85, b_))
        bump(m, f, 0.10, 0.01)
        return m
    wl = wood("óc chó", (0.075, 0.034, 0.016), (0.215, 0.110, 0.055), 0.0)
    burn = mat("vết đốt", (0.010, 0.006, 0.004), 0.85)
    bump(burn, noise(burn, 40.0, (1, 8, 1)), 0.4, 0.01)
    e = empty((0, 0, 0), (0, 0, -11))
    slab("đáy", [rrect(14.6, 9.6, 0.7)], 0.9, burn, 0.05, 0.95, e)
    slab("tấm gỗ", [rrect(15, 10, 0.8)] + holes("logo", 7.0), 0.10, wl, 0.012, 1.0, e)
    slab("thân gỗ", [rrect(15, 10, 0.8)], 0.86, wl, 0.03, 0.9, e)
    studio(14, table((0.50, 0.49, 0.47), 0.6), 0.28, 0.95)
    camera((3.0, -25, 23), (0.2, -0.2, 0.4), 55, 9)


# ------------------------------------------------------------------ logo 3D
def off_mats():
    return dict(core=carbon(13.0, 0.8), rim=mat("vàng", (1.0, 0.53, 0.15), 0.19, 1.0), left=mat("sứ trắng", (0.90, 0.92, 0.95), 0.26, coat=1.0), right=carbon(13.0, 1.5), word=mat("sứ trắng", (0.90, 0.92, 0.95), 0.26, coat=1.0))


def logo3d(M, kind="logo", gap=0.0, e=None):
    """Logo 3D đúng cấu tạo trong đoạn diễn hoạt: lõi 0,56 · viền 0,10 · tấm mặt 0,24 (đơn vị: chữ V rộng 6,33). gap: khoảng tách lớp."""
    e = e or empty()

    def inset(p, d):
        a, b = np.roll(p, 1, 0), np.roll(p, -1, 0)
        t = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
        s = np.sign(np.sum(p[:, 0] * b[:, 1] - b[:, 0] * p[:, 1]))
        q = p + np.c_[-t[:, 1], t[:, 0]] * s * d
        return q[[np.linalg.norm(p - x, axis=1).min() > d * 0.985 for x in q]]
    for s, w in (("left", -1), ("right", 1)):
        p = G[s]
        h = empty((0, 0, 0))
        h.parent = e
        slab("lõi " + s, [inset(p, 0.035)], 0.56, M["core"], 0.03, -0.05 - gap, h, 4)
        slab("viền " + s, [p, inset(p, 0.17)], 0.10, M["rim"], 0.02, 0.05, h, 4)
        me = bpy.data.meshes.new("mặt " + s)
        me.from_pydata(MESH[s + "_v"].tolist(), [], MESH[s + "_t"].tolist())
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(50))
        me.materials.append(M[s])
        o = link(bpy.data.objects.new("mặt " + s, me))
        o.location.z, o.parent = 0.18 + gap, h
    if kind == "logo":
        for w in WORD:
            slab("viền " + w[0], [G[n] for n in w], 0.10, M["rim"], 0.012, 0.05, e, 4)
            slab("chữ " + w[0], [G[n] for n in w], 0.18, M["word"], 0.05, 0.21, e, 4)
    return e


def light3d(k=1.0, world=0.25):
    w = bpy.data.worlds.new("nền")
    SC.world, w.use_nodes = w, True
    w.node_tree.nodes["Background"].inputs[0].default_value = (world, world, world * 1.04, 1)
    area((-6.5, 6.5, 8), (0, -1, 0), (5, 4), 900 * k, (1, 0.97, 0.93))
    area((8, 1, 6), (0, -1, 0), (2.5, 9), 420 * k, (0.86, 0.93, 1))
    area((0, 9, 1.5), (0, 0, 0), (12, 2.5), 700 * k)
    area((0, -9, 3), (0, -1, 0), (9, 1.5), 460 * k)


def cam3d(ang=0.0, up=0.0, tgt=(0, -0.99, 0), dist=30, lens=138):
    a, u = math.radians(ang), math.radians(up)
    loc = Vector(tgt) + dist * Vector((math.sin(a) * math.cos(u), math.sin(u), math.cos(a) * math.cos(u)))
    c = bpy.data.cameras.new("máy")
    c.lens, c.sensor_width, c.clip_end = lens, 36, 500
    o = link(bpy.data.objects.new("máy", c))
    z = (loc - Vector(tgt)).normalized()
    x = Vector((0, 1, 0)).cross(z).normalized()
    o.matrix_world = Matrix.Translation(loc) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    SC.camera = o


def one(c, rough, metal=0.0, coat=0.0, **k):
    m = mat("một màu", c, rough, metal, coat, **k)
    return dict.fromkeys(("core", "rim", "left", "right", "word"), m)


def d_front():
    logo3d(off_mats()), light3d(), cam3d()


def d_angle():
    logo3d(off_mats()), light3d(), cam3d(-32, 14, dist=31)


def d_mark():
    logo3d(off_mats(), "mark"), light3d(), cam3d(30, 16, (0, 0, 0), 25)


def d_layers():
    logo3d(off_mats(), "mark", gap=3.1), light3d(), cam3d(-50, 18, (0, 0, 0), 42)


def d_black():
    logo3d(one((0.012, 0.012, 0.014), 0.36, coat=0.4)), light3d(1.5, 0.45), cam3d(-32, 14, dist=31)


def d_white():
    logo3d(one((0.80, 0.80, 0.80), 0.55)), light3d(0.75, 0.22), cam3d(-32, 14, dist=31)


def d_gold():
    logo3d(one((1.0, 0.68, 0.28), 0.22, 1.0)), light3d(1.1, 0.35), cam3d(-32, 14, dist=31)


MOCK = dict(box=m_box, carton=m_carton, card=m_card, metal=m_metal, carbon=m_carbon, armor=m_armor, resin=m_resin, acrylic=m_acrylic, patch=m_patch, wood=m_wood)
THREE = {"3d-front": d_front, "3d-angle": d_angle, "3d-mark": d_mark, "3d-layers": d_layers, "3d-black": d_black, "3d-white": d_white, "3d-gold": d_gold}


def render(name):
    r = SC.render
    three = name in THREE
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", *((2000, 2000) if three else (2560, 1440) if name == "box" else (2400, 1800)), PCT
    r.film_transparent = three
    r.threads_mode, r.threads = "FIXED", 4
    P = bpy.context.preferences.addons["cycles"].preferences
    P.compute_device_type = "OPTIX"
    P.get_devices()
    for d in P.devices:
        d.use = d.type == "OPTIX"
    assert any(d.use for d in P.devices), "không có GPU OptiX"
    C = SC.cycles
    C.device, C.samples, C.use_denoising, C.denoiser, C.adaptive_threshold = "GPU", SPP, True, "OPTIX", 0.01
    C.max_bounces, C.transmission_bounces, C.transparent_max_bounces, C.sample_clamp_indirect, C.caustics_refractive = 12, 12, 16, 8, False
    SC.view_settings.view_transform, SC.view_settings.look = "Khronos PBR Neutral", "None"
    SC.view_settings.exposure = 0.0 if three else 0.6
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA" if three else "RGB"
    r.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)


OUT.mkdir(parents=True, exist_ok=True)
if A[1] == "glb":
    reset()
    P = dict(core=mat("Carbon", (0.02, 0.022, 0.026), 0.35, 0.3), rim=mat("Vàng", (1.0, 0.53, 0.15), 0.22, 1.0), left=mat("Trắng", (0.88, 0.90, 0.92), 0.28), right=mat("Carbon mặt", (0.03, 0.033, 0.04), 0.3, 0.3), word=mat("Trắng", (0.88, 0.90, 0.92), 0.28))
    e = logo3d(P)
    e.scale = (0.01,) * 3                                                 # chữ V rộng 63 mm khi mở bằng đơn vị mét
    e.rotation_euler.x = math.radians(90)
    bpy.ops.export_scene.gltf(filepath=str(OUT / "vipla-logo_3d.glb"), export_format="GLB", export_apply=True)
    raise SystemExit
names = [n for x in A[1].split(",") for n in {"all": [*MOCK, *THREE], "mock": [*MOCK], "3d": [*THREE]}.get(x, [x])]
for nm in names:
    t = time.time()
    reset()
    ({**MOCK, **THREE})[nm]()
    render(nm)
    print("XONG", nm, round(time.time() - t, 1), "s", flush=True)

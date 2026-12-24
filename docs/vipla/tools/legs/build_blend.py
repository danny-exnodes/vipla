"""Dựng tệp Blender của hai chân.

    "$FILM_BLENDER" -b --factory-startup -P docs/vipla/tools/legs/build_blend.py -- video      → legs4/blender/VPII-Tusker-legs-lap-rap.blend
    "$FILM_BLENDER" -b --factory-startup -P docs/vipla/tools/legs/build_blend.py -- layers     → legs4/blender/VPII-Tusker-legs-tach-lop.blend

1 đơn vị Blender = 100 mm. Chân phải dùng chung lưới, gốc có scale x = −1. Mỗi khối là con của "khâu" (empty) nên lắp ráp và chuyển động độc lập nhau."""
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT, CACHE = ROOT / "docs/vipla/armors/Tusker/legs4", ROOT / "env/cache/legs4"
MODE = sys.argv[sys.argv.index("--") + 1]
U = 0.01
SC = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
DOC = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))
PT = DOC["parts"]
FIX = None
if MODE == "fix":                                                     # thêm khối của mẫu trước khi khoét ("old:"), phần nhựa bị khoét ("cut:") và bản tô nóng ("hot:")
    FIX = json.loads((CACHE / "fix/fix.json").read_text(encoding="utf-8"))
    NEW = list(PT)
    for n, p in FIX["parts"].items():
        PT["old:" + n] = dict(p, npz=f"fix/{n}")
    for n, c in FIX["cuts"].items():
        PT["cut:" + n] = dict(link=c["link"], group="do", paint={"x": 0}, code={"L": "", "R": ""}, vn=n, what="", hold="đã khoét bỏ", npz=f"fix/{n}")
    for n, g in (("knee_drum_out", "do"), ("knee_post_frame", "do"), ("ankle_column", "do"), ("ankle_core", "do")):
        PT["hot:" + n] = dict(PT["old:" + n], group=g)
    PT["hot:front_plate"] = dict(PT["front_plate"], group="vang", npz="front_plate")

# ------------------------------------------------------------------ vật liệu: dùng lại bộ của researcher (docs/R&D/leg-sliding/build/render_blender.py)
src = (ROOT / "docs/R&D/leg-sliding/build/render_blender.py").read_text(encoding="utf-8")
NS = dict(bpy=bpy, np=np, math=math, U=U, Matrix=Matrix, SC=SC)
exec(src[src.index("# ------------------------------------------------------------------ textures"):src.index("TINT = {")], NS)
exec(src[src.index("FINISH = {"):src.index("# ------------------------------------------------------------------ meshes")], NS)
MT, FINISH = NS["materials"](), NS["FINISH"]
new = lambda *a, **k: NS["material"](*a, **k)[0]
# màu quy ước của khung trong video, không phải màu sơn thật: khung resin và servo đều đen, để nguyên thì không đọc được hình
MT["frame"] = new("quy_uoc_khung", (0.115, 0.135, 0.165), rough=0.38, coat=0.25, coat_rough=0.2)
MT["servo"] = new("quy_uoc_servo", (0.40, 0.022, 0.028), rough=0.38, coat=0.3, coat_rough=0.2)
MT["rod"] = new("quy_uoc_thanh_day", (0.72, 0.47, 0.13), metallic=0.9, rough=0.3)
MT["do"] = new("chi_cho_ket", (0.85, 0.02, 0.015), rough=0.45, coat=0.2)
q = next(x for x in MT["do"].node_tree.nodes if x.type == "BSDF_PRINCIPLED")
q.inputs["Emission Color"].default_value, q.inputs["Emission Strength"].default_value = (1, 0.03, 0.015, 1), 1.6
MT["do"].cycles.emission_sampling = "NONE"
MT["vang"] = new("chi_cho_truot", (0.95, 0.55, 0.06), rough=0.4, coat=0.2)
MT["steel"] = new("quy_uoc_thep", (0.62, 0.63, 0.64), metallic=1, rough=0.28)
LAYER = {"S": "4 Servo", "A": "3 Khung", "CK": "5 Trục, thanh, ray", "V": "6 Vít", "B": "6 Vít", "H": "2 Lớp đen và chi tiết", "G": "1 Giáp trắng", "do": "7 Tô chỉ chỗ", "vang": "7 Tô chỉ chỗ"}


def mats(n, p):
    g = p["group"]
    if g in ("do", "vang"):
        return [MT[g]] * max(1, len(p["paint"]))
    if g == "A":
        return [MT["frame"]] * max(1, len(p["paint"]))
    if g == "S":
        return [MT["servo"]] * max(1, len(p["paint"]))
    if g in ("CK", "V"):
        return [MT["rod" if n in ("knee_link", "ankle_rod_upper", "ankle_rod_lower") else "steel"]] * max(1, len(p["paint"]))
    if g == "B":
        return [MT["white"]] * max(1, len(p["paint"]))
    return [MT[FINISH.get(a) or next((k for k in ("centre", "valley") if a.endswith("_" + k)), c)] for a, (c, _) in p["paint"].items()]


def mesh(n, p):
    f = f"{p.get('npz', n)}.npz"                                       # cảnh cho video: vít ẩn nên dùng lưới đã lấp lỗ vít (fill_holes.py), chỉ để nhìn
    d = np.load(CACHE / "filled" / f if MODE in ("cine", "bullet", "canh", "fix") and (CACHE / "filled" / f).exists() else CACHE / f)
    v, t = d["v"] * U, d["t"]
    c = (v.min(0) + v.max(0)) / 2                                     # gốc vật đặt giữa khối: phóng to, xoay tại chỗ chứ không quanh gốc sàn
    me = bpy.data.meshes.new(n)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", (v - c).astype(np.float32).ravel())
    me.loops.add(3 * len(t))
    me.loops.foreach_set("vertex_index", t.ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(t), 3, dtype=np.int32))
    for m in mats(n, p):
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.minimum(d["lab"], max(0, len(p["paint"]) - 1)))
    if "uv" in d:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", d["uv"][t.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    return me, np.array([[a, b, c] for a in (v[:, 0].min(), v[:, 0].max()) for b in (v[:, 1].min(), v[:, 1].max()) for c in (v[:, 2].min(), v[:, 2].max())]) / U, c / U


def m4(M):
    X = np.eye(4)
    X[:3] = np.asarray(M, float)[:3]
    return X


def tr(v):
    X = np.eye(4)
    X[:3, 3] = v
    return X


def scaled(M):
    X = np.array(M, float)
    X[:3, 3] *= U
    return Matrix(X.tolist())


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or SC.collection).children.link(c)
    return c


ME, BOX, MID = {}, {}, {}
for n, p in PT.items():
    ME[n], BOX[n], MID[n] = mesh(n, p)
OBJ, LINK, TOP = {}, {}, {}
for s, name in (("L", "Chân trái"), ("R", "Chân phải")):
    top = coll(name)
    TOP[s] = bpy.data.objects.new(f"{name} (gốc)", None)
    top.objects.link(TOP[s])
    if s == "R":
        TOP[s].scale = (-1, 1, 1)
    lay = {k: coll(f"{name} · {k}", top) for k in sorted(set(LAYER.values()))}
    rig = coll(f"{name} · khâu", top)
    for b in DOC["links"]:
        e = LINK[s, b] = bpy.data.objects.new(f"{s}_{b}", None)
        e.empty_display_size, e.rotation_mode, e.parent = 0.05, "QUATERNION", TOP[s]
        rig.objects.link(e)
    for n, p in PT.items():
        o = OBJ[s, n] = bpy.data.objects.new(f"{p['code'][s]} {p['vn']} ({s})", ME[n])
        o["khoi"], o["ma"], o["ten"], o["trang_thai"] = n, p["code"][s], p["vn"], p["hold"] or "in được"
        o.rotation_mode, o.parent = "QUATERNION", LINK[s, p["link"]]
        o.location = MID[n] * U
        lay[LAYER[p["group"]]].objects.link(o)


# ------------------------------------------------------------------ khoá hình
class Track:
    """Gom khoá của một vật rồi ghi một lần (nhanh hơn keyframe_insert hàng chục lần)."""
    def __init__(s, o):
        s.o, s.k, s.vis, s.sc = o, {}, {}, {}
        s.mid = tr(MID[o["khoi"]]) if "khoi" in o else np.eye(4)      # khoá ghi theo hệ chân, vật có gốc ở giữa khối

    def key(s, f, M):
        s.k[int(round(f))] = np.array(M, float)

    def write(s):
        from bpy_extras import anim_utils
        if not (s.k or s.vis or s.sc):
            return
        a = bpy.data.actions.new(s.o.name)
        ad = s.o.animation_data_create()
        ad.action = a
        slot = a.slots.new(id_type="OBJECT", name=s.o.name)
        ad.action_slot = slot
        bag = anim_utils.action_ensure_channelbag_for_slot(a, slot)

        def curve(path, i, F, V, mode="LINEAR"):
            c = bag.fcurves.new(path, index=i)
            c.keyframe_points.add(len(F))
            c.keyframe_points.foreach_set("co", np.c_[F, V].astype(np.float32).ravel())
            for q in c.keyframe_points:
                q.interpolation = mode
            c.update()
        if s.k:
            F = sorted(s.k)
            L, Q = [], []
            for f in F:
                l, q, _ = scaled(s.k[f] @ s.mid).decompose()
                if Q and q.dot(Q[-1]) < 0:
                    q.negate()
                L.append(l[:])
                Q.append(q)
            for i in range(3):
                curve("location", i, F, [l[i] for l in L])
            for i in range(4):
                curve("rotation_quaternion", i, F, [q[i] for q in Q])
        if s.vis:
            F = sorted(s.vis)
            for p in ("hide_render", "hide_viewport"):
                curve(p, 0, F, [float(s.vis[f]) for f in F], "CONSTANT")
        if s.sc:
            F = sorted(s.sc)
            for i in range(3):
                curve("scale", i, F, [s.sc[f] for f in F])


ease = lambda x: x * x * (3 - 2 * x)


def lerp(A, B, t):
    A, B = Matrix(A.tolist()), Matrix(B.tolist())
    l0, q0, _ = A.decompose()
    l1, q1, _ = B.decompose()
    return np.array(Matrix.LocRotScale(l0.lerp(l1, t), q0.slerp(q1, t), None))


# ------------------------------------------------------------------ đèn, nền, máy quay
def rig(name="Máy quay", lens=70.0):
    piv = bpy.data.objects.new("Bàn xoay máy quay", None)
    c = bpy.data.cameras.new(name)
    cam = bpy.data.objects.new(name, c)
    g = coll("Máy quay và đèn")
    c.lens, c.sensor_width, c.clip_start, c.clip_end = lens, 36.0, 0.1, 300
    cam.parent = piv
    SC.camera = cam
    for o in (piv, cam):
        g.objects.link(o)
    for n, (side, back, up), size, e in (("top", (-150, -450, 950), (900, 500), 460), ("key", (-800, -500, 250), (240, 1300), 270), ("fill", (800, -350, 200), (180, 1300), 200), ("front", (100, -1300, 350), (1000, 900), 230),
                                         ("rimL", (-600, 650, 250), (160, 1200), 150), ("rimR", (600, 650, 250), (160, 1200), 150)):
        L = bpy.data.lights.new("đèn " + n, "AREA")
        L.shape, L.size, L.size_y, L.energy = "RECTANGLE", size[0] * U, size[1] * U, e
        o = bpy.data.objects.new("đèn " + n, L)
        a = np.array([side, back, up], float) * U                    # trong hệ bàn xoay: x phải, −y về máy quay
        z = a / np.linalg.norm(a)
        x = np.cross([0, 0, 1.0], z)
        x /= np.linalg.norm(x)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a
        o.matrix_basis = Matrix(M.tolist())
        o.parent = piv
        g.objects.link(o)
    w = bpy.data.worlds.new("nền")
    SC.world = w
    w.use_nodes = True
    N, K = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    lp, tc, sx, mr, mx, gr = (N.new("ShaderNode" + k) for k in ("LightPath", "TexCoord", "SeparateXYZ", "MapRange", "Mix", "Mix"))
    mx.data_type = gr.data_type = "RGBA"
    K.new(tc.outputs["Window"], sx.inputs[0])
    K.new(sx.outputs["Y"], gr.inputs["Factor"])
    gr.inputs["A"].default_value, gr.inputs["B"].default_value = (0.018, 0.021, 0.025, 1), (0.052, 0.059, 0.068, 1)
    mx.inputs["A"].default_value = (0.13, 0.135, 0.14, 1)
    K.new(lp.outputs["Is Camera Ray"], mx.inputs["Factor"])
    K.new(gr.outputs["Result"], mx.inputs["B"])
    K.new(mx.outputs["Result"], bg.inputs["Color"])
    return piv, cam


def dark(objs):
    """Phòng tối điện ảnh: nền gần đen, viền xanh lạnh và cam ấm, sàn bóng tối. Gọi sau rig(); đèn chỉ chiếu vào objs."""
    for n, e, c in (("top", 480, (0.85, 0.93, 1)), ("key", 420, (1, 0.93, 0.85)), ("fill", 190, (0.6, 0.8, 1)), ("front", 260, (1, 1, 1)), ("rimL", 760, (0.22, 0.55, 1)), ("rimR", 700, (1, 0.45, 0.14))):
        L = bpy.data.lights["đèn " + n]
        L.energy, L.color = e, c
    for m in SC.world.node_tree.nodes:
        if m.type == "MIX":
            a, b = m.inputs["A"], m.inputs["B"]
            if not a.is_linked and not b.is_linked:
                a.default_value, b.default_value = (0.0025, 0.003, 0.0045, 1), (0.012, 0.016, 0.024, 1)
            elif not a.is_linked:
                a.default_value = (0.035, 0.04, 0.05, 1)
    fm = bpy.data.materials.new("sàn bóng")
    fm.use_nodes = True
    s = next(x for x in fm.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    s.inputs["Base Color"].default_value, s.inputs["Roughness"].default_value = (0.006, 0.007, 0.009, 1), 0.24
    me = bpy.data.meshes.new("sàn")
    me.from_pydata([(200 * math.cos(a), 200 * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 180, endpoint=False)], [], [tuple(range(180))])   # tròn: chân trời luôn nằm ngang
    me.materials.append(fm)
    SC.collection.objects.link(bpy.data.objects.new("sàn", me))
    lit = bpy.data.collections.new("chỉ chiếu vào mảnh")               # đèn không in vệt sáng lên sàn
    for o in objs:
        lit.objects.link(o)
    for n in ("rimL", "rimR", "top", "key", "fill", "front"):
        bpy.data.objects["đèn " + n].light_linking.receiver_collection = lit


WIN = dict(cx=0.655, hw=0.315, hh=0.445)                            # vùng hình: cột chữ bên trái 31 % khung luôn trống


def view(az, el):
    a, e = math.radians(az), math.radians(el)
    d = np.array([-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])       # từ đích tới máy quay; 0 = trước, 90 = phía ngoài chân trái
    z = -d
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(x, z), d])                          # phải, lên, về phía máy quay


def fit(P, views, W=1920, H=1080, lens=70.0, win=WIN):
    """Đích và khoảng cách để MỌI điểm nằm trọn trong vùng hình ở mọi góc: không bao giờ cắt cận."""
    f = lens / 36.0 * W
    T, D = (P.min(0) + P.max(0)) / 2, 900.0
    hw, hh = win["hw"] * W, win["hh"] * H
    for _ in range(60):
        S = np.zeros(3)
        r = 0
        for az, el in views:
            R = view(az, el)
            q = (P - T) @ R.T
            z = D - q[:, 2]
            u, v = f * q[:, 0] / z, f * q[:, 1] / z
            r = max(r, np.ptp(u) / 2 / hw, np.ptp(v) / 2 / hh, abs(u).max() / hw * 0.999, abs(v).max() / hh * 0.999)
            S += ((u.max() + u.min()) / 2 * R[0] + (v.max() + v.min()) / 2 * R[1]) * D / f / len(views)
        T = T + 0.7 * S
        D = max(D * (0.4 + 0.6 * r if r > 1 else max(0.9, r)), 150.0)          # không gần hơn 150 mm
    D *= 1.02
    for az, el in views:
        R = view(az, el)
        q = (P - T) @ R.T
        assert (D - q[:, 2]).min() > 10 and abs(f * q[:, 0] / (D - q[:, 2])).max() < hw * 1.03 and abs(f * q[:, 1] / (D - q[:, 2])).max() < hh * 1.03, "cắt hình"
    return T, D


def place(piv, cam, T, D, az, el):
    """Bàn xoay đứng tại đích, chỉ xoay theo phương ngang; máy quay nghiêng xuống theo el."""
    R = view(az, 0)
    piv.matrix_basis = Matrix(np.block([[np.stack([R[0], -R[2], [0, 0, 1.0]], 1), (T * U)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]).tolist())
    e = math.radians(el)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = [1, 0, 0], [0, math.sin(e), math.cos(e)], [0, -math.cos(e), math.sin(e)]
    M[:3, 3] = np.array([0, -math.cos(e), math.sin(e)]) * D * U
    cam.matrix_basis = Matrix(M.tolist())


def key_camera(piv, cam, shots):
    """shots: [(khung đầu, khung cuối, T, D, az0, az1, el)] — cắt cứng giữa cảnh, xoay chậm trong cảnh."""
    cam.data.shift_x = -(WIN["cx"] - 0.5)
    piv.rotation_mode = "XYZ"
    for a, b, T, D, z0, z1, el in shots:
        for k in range(9):
            t = k / 8
            place(piv, cam, T, D, z0 + (z1 - z0) * t, el)
            f = round(a + (b - a) * t)
            r = piv.rotation_euler.copy()
            if k and abs(r.z - last) > math.pi:
                r.z += 2 * math.pi * round((last - r.z) / (2 * math.pi))
                piv.rotation_euler = r
            last = r.z
            for o, p in ((piv, "location"), (piv, "rotation_euler"), (cam, "location"), (cam, "rotation_euler")):
                o.keyframe_insert(p, frame=f)
    for o in (piv, cam):
        for l in o.animation_data.action.layers:
            for st in l.strips:
                for bag in st.channelbags:
                    for c in bag.fcurves:
                        ends = {b for _, b, *_ in shots}
                        for q in c.keyframe_points:
                            q.interpolation = "CONSTANT" if round(q.co[0]) in ends else "LINEAR"


def engine(samples=48):
    r = SC.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = "CYCLES", 1920, 1080, 100, 30
    r.use_persistent_data = True
    r.threads_mode, r.threads = "FIXED", 4                            # nhường CPU cho researcher
    SC.cycles.device, SC.cycles.samples, SC.cycles.use_denoising = "GPU", samples, True
    SC.cycles.use_adaptive_sampling, SC.cycles.adaptive_threshold = True, 0.03
    try:
        SC.cycles.denoiser = "OPTIX"
    except TypeError:
        pass
    SC.cycles.max_bounces = 6
    SC.view_settings.view_transform = "Standard"
    r.image_settings.file_format = "PNG"


# hướng tách từng mảnh: dịch theo (phải, lên, về máy quay) của góc nhìn 38°, lấy từ hình tách mảnh của researcher
psrc = (ROOT / "docs/R&D/leg-sliding/build/pictures.py").read_text(encoding="utf-8")
SPREAD = eval(psrc[psrc.index("SPREAD = {") + 9:psrc.index("}", psrc.index("SPREAD = {")) + 1])
STEPS = json.loads((OUT / "assembly-path.json").read_text(encoding="utf-8"))["steps"]


def burst():
    R = view(38, 6)
    o = {n: v[0] * R[0] + v[1] * R[1] + v[2] * R[2] for n, v in SPREAD.items()}
    for s in STEPS:                                                    # servo, vít, trục, thanh: rút theo đúng hướng lắp
        for n in s["parts"]:
            if n in o or n not in PT or PT[n]["group"] == "A" or s["knee"]:
                continue
            v = m4(s["path"][0][n])[:3, 3]
            if len(s["parts"]) <= 4 and np.linalg.norm(v) > 5:
                o[n] = v / np.linalg.norm(v) * {"S": 34, "V": 42, "B": 60}.get(PT[n]["group"], 30)
    return o


def corners(n, M):
    return BOX[n] @ M[:3, :3].T + M[:3, 3]


def save(name, note):
    t = bpy.data.texts.new("ĐỌC TRƯỚC")
    t.write(note)
    f = OUT / "blender" / name
    f.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True)
    print("lưu", f, f.stat().st_size // 2**20, "MB", flush=True)


# ------------------------------------------------------------------ tệp 1: tách lớp hai chân
def layers():
    B, I = burst(), np.eye(4)
    TOP["L"].location.x, TOP["R"].location.x = -175 * U, 175 * U      # đẩy hai chân ra xa để tách lớp không đè nhau
    order = {"G": 0, "H": 1, "V": 2, "B": 0, "CK": 3, "S": 3, "A": 4}
    for (s, n), o in OBJ.items():
        if n not in B:
            continue
        k = Track(o)
        a = 10 + 14 * order[PT[n]["group"]]
        for i in range(13):
            k.key(a + 5 * i, tr(B[n] * ease(i / 12)))
        k.write()
        o["tach_mm"] = [round(float(x), 1) for x in B[n]]
    SC.frame_start, SC.frame_end = 1, 150
    P0 = np.concatenate([corners(n, tr(B.get(n, np.zeros(3)))) for n in PT])
    P = np.concatenate([P0 + [-175, 0, 0], P0 * [-1, 1, 1] + [175, 0, 0]])
    piv, cam = rig()
    WIN.update(cx=0.5, hw=0.48, hh=0.46)
    T, D = fit(P, [(0, 6), (20, 6)], win=WIN)
    key_camera(piv, cam, [(1, 150, T, D, 0, 20, 6)])
    engine(96)
    for f, t in ((1, "Hoàn chỉnh"), (150, "Tách lớp")):
        SC.timeline_markers.new(t, frame=f)
    save("VPII-Tusker-legs-tach-lop.blend", """VPII Tusker: hai chân đời 4, tách lớp.
Kéo thanh thời gian 1 → 150: giáp trắng tách trước, rồi lớp đen, vít, trục và servo; khung ở giữa.
Mỗi chân có 6 bộ sưu tập theo lớp: bật tắt con mắt để xem từng lớp. Chọn một khối: thuộc tính tuỳ chỉnh ghi mã, tên, trạng thái in, hướng tách.
Muốn cử động: xoay hoặc đặt ma trận các empty "L_knee_block", "L_shin"… (xem kinematics.json); tệp lap-rap đã có sẵn chuyển động đúng.
Màu khung xanh xám, servo đỏ, thanh đẩy vàng là màu quy ước để dễ đọc; bản in thật màu đen.""")


# ------------------------------------------------------------------ tệp 2: video lắp ráp + chuyển động
def video():
    TL = json.loads((OUT / "video/timeline.json").read_text(encoding="utf-8"))
    MO = json.loads((CACHE / "motion.json").read_text(encoding="utf-8"))
    SCN = {s["id"]: s for s in TL["scenes"]}
    KNEE = {int(k): {b: m4(M) for b, M in v.items()} for k, v in MO["knee"].items()}
    I = np.eye(4)
    K = {k: Track(o) for k, o in OBJ.items()}
    LK = {k: Track(o) for k, o in LINK.items()}
    now, seen, VIT = {}, {}, set()
    shots, box = [], {s["id"]: [] for s in TL["scenes"]}              # điểm bao mọi mảnh hiện trên hình, theo cảnh
    CUT = {"S04": [(32, 0), (35, 0)], "S05": [(45, 1), (49, 0)], "S06": [(52, 1), (55, 0), (62, 0)], "S07": [(69, 1), (79, 0)], "S08": [(0, 0), (5, 0)]}      # bước mở đầu cú máy, solo?
    cam_box, detail = {}, []
    F_IN = [n for n in STEPS[34]["parts"]]
    BASE = {17: ["shin_bone"], 20: ["ankle_horn_lower"], 21: ["ankle_horn_upper"], 32: ["shin_shell"], 45: ["knee_block"], 52: ["ankle_cross", "ball_stud_up", "ball_stud_lo"], 69: ["foot_core"], 0: ["thigh_bone"]}

    def first(i, n):
        s = STEPS[i]["path"][0]
        M = m4(s[n])
        if i == 81:
            M[:3, 3] *= 1.6
        return M

    def bench(i, n):
        """Vị trí trên bàn gá: chỗ bắt đầu của bước lắp chính kế tiếp có mảnh n."""
        for j in list(range(i + 1, len(STEPS))):
            if not STEPS[j]["bench"] and n in STEPS[j]["parts"]:
                return first(j, n)
        return I

    def show(n, f, M, pop=True):
        k = K["L", n]
        k.key(f, M)
        now[n] = M
        seen[n] = f
        k.vis[1] = k.vis.get(1, 1)
        k.vis[f] = 0
        if pop:
            k.sc.update({1: 1.0, f - 1: 1.0, f: 0.02, f + 6: 1.0})

    def hold(n, f):
        K["L", n].key(f, now[n])

    # --- S01, S02, S11, S12: vật ở đúng chỗ
    for n in PT:
        for s in "LR":
            K[s, n].vis[1] = 0
            K[s, n].key(1, I)
        K["R", n].vis[SCN["S02"]["start"]] = 1
        K["R", n].vis[SCN["S11"]["start"]] = 0
    a, b = SCN["S01"]["start"], SCN["S01"]["end"]
    PL = np.concatenate([corners(n, I) for n in PT])
    BOTH = np.concatenate([PL, PL * [-1, 1, 1]])
    box["S01"] = box["S12"] = [BOTH]
    B = burst()
    a = SCN["S02"]["start"]
    order = {"G": 0, "H": 1, "V": 2, "B": 0, "CK": 3, "S": 3, "A": 4}
    for n in PT:
        if n in B:
            t0 = a + 20 + 26 * order[PT[n]["group"]]
            for i in range(17):
                K["L", n].key(t0 + 5 * i, tr(B[n] * ease(i / 16)))
            K["L", n].key(SCN["S02"]["end"], tr(B[n]))
        else:
            K["L", n].key(SCN["S02"]["end"], I)                       # khoá đứng yên, nếu không khung trôi dần tới chỗ lắp ngay từ khung 1
        K["L", n].vis[SCN["S03"]["start"]] = 1
        box["S02"].append(corners(n, I))
        box["S02"].append(corners(n, tr(B.get(n, np.zeros(3)))))

    # --- lắp ráp
    lower, away = [], []
    for sc in TL["scenes"]:
        if not sc["steps"]:
            continue
        sid, live = sc["id"], set(now)
        cuts = {i: k for k, (i, _) in enumerate(CUT.get(sid, [(sc["steps"][0]["step"], 0)]))}
        solo = [q for _, q in CUT.get(sid, [(0, 0)])]
        cur = None
        if sid == "S08":                                               # cẳng chân ra khỏi hình, dựng đùi
            lower = list(now)
            for n in lower:
                hold(n, sc["start"] - 1)
                K["L", n].vis[sc["start"]] = 1
            live = set()
        if sid == "S09":
            for n in lower:
                K["L", n].vis[sc["start"]] = 0
                now[n] = first(81, n)
                K["L", n].key(sc["start"], now[n])
            live = set(now)
        if sid == "S04":                                               # khung nhấc lên, chờ phía trên miệng vỏ
            for n in F_IN:
                hold(n, sc["start"])
                now[n] = first(34, n)
                for i in range(7):
                    K["L", n].key(sc["start"] + 2 + 2 * i, lerp(I, now[n], ease(i / 6)))
        for x in sc["steps"]:
            i, f0, f1 = x["step"], x["start"], x["end"]
            st = STEPS[i]
            if i in cuts:                                              # sang cú máy mới
                if cur is not None:
                    cam_box[cur][1] = f0 - 1
                cur = (sid, cuts[i])
                box[cur] = []
                fa = sc["start"] if cuts[i] == 0 else f0
                cam_box[cur] = [fa, sc["end"]]
                if cuts[i] and solo[cuts[i] - 1]:
                    for n in away:
                        K["L", n].vis[fa] = 0
                    away = []
                if solo[cuts[i]]:
                    away = [n for n in now if n not in lower or sid != "S08"]
                    for n in away:
                        K["L", n].vis[fa] = 1
                else:
                    away = []
            off = {n: bench(i, n) for n in st["parts"]} if st["bench"] else {}
            for n in BASE.get(i, []):
                if n not in now:
                    M = off.get(st["parts"][0], I) if st["bench"] else I
                    show(n, sc["start"] if x is sc["steps"][0] else f0, bench(i, n) if st["bench"] else I)
            seq = [{n: (off.get(n, I) @ m4(M)) for n, M in q.items()} for q in st["path"]]
            if st["bench"] and len(seq) == 2:                          # trên bàn gá: bay vào từ gần hơn để cụm nhỏ hiện to
                seq[0] = {n: tr((seq[0][n] - seq[1][n])[:3, 3] * 0.5) @ seq[1][n] for n in seq[0]}
            if i == 81:
                seq = [{n: first(81, n) for n in seq[0]}, seq[-1]]
            if st["knee"]:                                             # gập gối, lồng vòng, duỗi lại
                g, h = f0 + 34, f1 - 30
                for kk, T in KNEE.items():
                    for b in DOC["links"]:
                        LK["L", b].key(f0 + 34 * kk / 90, T[b])
                        LK["L", b].key(f1 - 30 * kk / 90, T[b])
                for n in now:
                    T = KNEE[90][PT[n]["link"]]
                    box[cur].append(corners(n, T @ now[n]))
                for n in st["parts"]:
                    T = KNEE[90][PT[n]["link"]]
                    w = [np.linalg.inv(T) @ q[n] @ T for q in seq]
                    show(n, g - 6, w[0])
                    for j, M in enumerate(w):
                        K["L", n].key(g + (h - g) * j / (len(w) - 1), M)
                    now[n] = I
                    box[cur].append(corners(n, T @ w[0]))
                continue
            fresh = [n for n in st["parts"] if n not in now]
            for n in fresh:
                show(n, f0, seq[0][n])
            move = [n for n in st["parts"] if n not in fresh and np.abs(now[n] - seq[0][n]).max() > 0.02]
            g = f0
            if move:                                                   # đưa về chỗ bắt đầu trước, rồi mới đi theo đường lắp thật
                g = f0 + min(14, (f1 - f0) // 3)
                for n in move:
                    A = now[n]
                    for j in range(7):
                        K["L", n].key(f0 + (g - f0) * j / 6, lerp(A, seq[0][n], ease(j / 6)))
            elif fresh:
                g = f0 + min(5, (f1 - f0) // 3)
            for n in st["parts"]:
                hold(n, f0) if n not in fresh and n not in move else None
                Q = [q[n] for q in seq]
                m = max(2, (f1 - g) // 2)
                for j in range(m + 1):
                    u = ease(j / m) * (len(Q) - 1)
                    c = min(int(u), len(Q) - 2)
                    K["L", n].key(g + (f1 - g) * j / m, lerp(Q[c], Q[c + 1], u - c))
                now[n] = Q[-1]
                for q in Q[::max(1, len(Q) // 6)] + [Q[-1]]:
                    box[cur].append(corners(n, q))
            detail.append((f0, f1, np.concatenate([corners(n, M) for n in st["parts"] for M in (seq[-1][n], lerp(seq[-1][n], seq[0][n], 0.25) if len(seq) == 2 else seq[len(seq) // 2][n])])))
            for n in now:
                if (sid != "S08" or n not in lower) and n not in away:
                    box[cur].append(corners(n, now[n]))
    bad = [n for n in PT if n not in now or np.abs(now[n] - I).max() > 0.05]
    assert not bad, f"khối chưa về chỗ: {bad}"

    if MODE == "canh":                                                 # vít không hiện ở cảnh cho video
        for (s, n), k in K.items():
            if PT[n]["group"] == "V":
                k.vis = {1: 1}
                VIT.add(n)

    # --- chuyển động
    a = SCN["S11"]["start"]
    for n in PT:
        for s in "LR":
            K[s, n].key(a, I)
            K[s, n].vis[a] = int(n in VIT)
    for (s, b), t in LK.items():
        t.key(1, I)
        t.key(a - 1, I)
        for j, X in enumerate(MO["move"][s]):
            t.key(a + 2 * j, m4(X[b]))
        t.key(SCN["S12"]["start"], I)
    for s in "LR":
        for X in MO["move"][s][::8]:
            for n in PT:
                box["S11"].append(corners(n, m4(X[PT[n]["link"]])) * [1 if s == "L" else -1, 1, 1])
    for t in [*K.values(), *LK.values()]:
        t.write()

    AZ = dict(S01=(-35, 35, 5), S02=(34, 42, 6), S03=(-28, -8, 6), S04=(28, 48, 8), S05=(125, 150, 10), S06=(-30, -8, 8), S07=(40, 62, 12), S08=(-50, -20, 5), S09=(-35, -10, 5), S10=(40, 62, 5), S11=(52, 40, 4), S12=(-150, 40, 5))
    piv, cam = rig()
    for s in TL["scenes"]:
        L = [k for k in cam_box if k[0] == s["id"]] or [None]
        for k in L:
            z0, z1, el = AZ[s["id"]]
            a, b = cam_box[k] if k else (s["start"], s["end"])
            if k:                                                      # xoay liên tục qua các cú máy trong cùng cảnh
                h = lambda f: z0 + (z1 - z0) * (f - s["start"]) / (s["end"] - s["start"])
                z0, z1 = h(a), h(b)
            P = np.concatenate(box[k or s["id"]])
            T, D = fit(P, [(z, el) for z in np.linspace(z0, z1, 5 if abs(z1 - z0) < 60 else 13)])
            shots.append((a, b, T, D, z0, z1, el))
            print(k or s["id"], a, b, "máy quay cách", round(D), "mm", flush=True)
        SC.timeline_markers.new(f"{s['id']} {s['ten']}", frame=s["start"])
    if MODE == "canh":
        z = min(float(P[:, 2].min()) for P in box["S11"])
        up = max(6.0, 6.0 - z)                                          # mũi chân chúi xuống 18° không được chạm sàn: treo cả hai chân lên cho đủ
        shots = [(a, b, T + [0, 0, up], D, *q) for a, b, T, D, *q in shots]
        for s in "LR":
            TOP[s].location.z = up * U
        dark(list(OBJ.values()))
        print("nhấc chân", round(up, 1), "mm", flush=True)
    key_camera(piv, cam, shots)
    # máy quay thứ hai: cận cảnh vuông của mảnh đang lắp, để content-creator đặt vào ô phụ nếu muốn; hình chính vẫn luôn đủ toàn cụm
    c2 = bpy.data.cameras.new("Cận cảnh (ô phụ)")
    o2 = bpy.data.objects.new("Cận cảnh (ô phụ)", c2)
    bpy.data.collections["Máy quay và đèn"].objects.link(o2)
    c2.lens, c2.sensor_width, c2.clip_start = 70.0, 36.0, 0.1
    for f0, f1, P in detail:
        a, b, _, _, z0, z1, el = next(q for q in shots if q[0] <= f0 <= q[1])
        z = z0 + (z1 - z0) * ((f0 + f1) / 2 - a) / (b - a)
        T, D = fit(P, [(z, el)], 1080, 1080, 70.0, dict(cx=0.5, hw=0.36, hh=0.36))
        R = view(z, el)
        X = np.eye(4)
        X[:3, :3], X[:3, 3] = R.T, (T + R[2] * D) * U
        o2.matrix_world = Matrix(X.tolist())
        for q in ("location", "rotation_euler"):
            o2.keyframe_insert(q, frame=f0)
            o2.keyframe_insert(q, frame=f1)
    for l in o2.animation_data.action.layers:
        for st in l.strips:
            for bag in st.channelbags:
                for c in bag.fcurves:
                    for q in c.keyframe_points:
                        q.interpolation = "CONSTANT"
    SC.frame_start, SC.frame_end = 1, TL["frames"]
    engine(48)
    if MODE == "canh":
        for l, h in (("S01", "S01"), ("S11", "S12")):
            print(l, SCN[l]["start"], SCN[h]["end"])
        return save("VPII-Tusker-legs-canh-toi.blend", "Cảnh mở đầu (S01), chuyển động (S11) và kết (S12) cho video tập 2: nền tối, vít ẩn, lỗ vít đã lấp trên hình. Các cảnh S02–S10 trong tệp này không dùng.")
    save("VPII-Tusker-legs-lap-rap.blend", f"""VPII Tusker: video lắp ráp chân. {TL['frames']} khung, 30 hình/giây. Mốc cảnh S01…S12 nằm trên thanh thời gian; chú thích từng bước ở legs4/video/timeline.json.
Đường đi của mỗi mảnh là đường lắp đã kiểm va chạm, không phải bay thẳng cho đẹp. Cột trái 31 % khung hình để trống cho chữ; không mảnh nào ra ngoài khung.
Muốn đổi thời lượng: sửa plan_video.py rồi chạy lại build_blend.py, đừng kéo khoá bằng tay.""")


# ------------------------------------------------------------------ tệp 3: chân kẹt khi đủ giáp, và ba chỗ sửa
def fix():
    MO = json.loads((CACHE / "motion.json").read_text(encoding="utf-8"))
    I = np.eye(4)
    OLD = ["old:" + n for n in FIX["parts"]]
    GONE = {n for n in NEW if n in FIX["parts"]} | {n for n in NEW if n not in FIX["parts"] and PT[n]["link"] in ("front_slide", "slide_wire")} | {"arch_side_in", "arch_side_out", "wire_stop", "slide_rod_1", "slide_rod_2", "front_plate", "slide_wire"}
    FOOT = {"foot", "ankle_cross"}                                     # khâu đổi ở lượt khoét mu bàn chân; còn lại đổi ở lượt gối
    T1, T2, B0, B1, END = 560, 622, 690, 745, 915
    K = {k: Track(o) for k, o in OBJ.items()}
    LK = {k: Track(o) for k, o in LINK.items()}
    when = lambda n: T2 if PT[n]["link"] in FOOT else T1

    def vis(n, keys, sides="LR"):
        for s in sides:
            K[s, n].vis.update({f: v for f, v in keys})
    for s, n in OBJ:
        K[s, n].key(1, I)
    for n in NEW:
        vis(n, [(1, 1), (when(n), 0)] if n in GONE else [(1, 0)])
    for n in OLD:
        vis(n, [(1, 0), (when(n), 1)])
    for n in PT:
        if n.startswith("hot:"):
            vis(n, [(1, 1)])
    # chỗ chạm nháy đỏ đúng lúc kẹt, rồi giữ đỏ tới khi khoét; chỉ chân trái cử động
    for n, on in (("knee_drum_out", (147, 166, 186)), ("knee_post_frame", (147, 166, 186)), ("ankle_column", (209, 224, 239)), ("ankle_core", (209, 224, 239))):
        for a, b in ((on[0], on[0] + 6), (on[1], on[1] + 6), (on[2], T1 - 20)):
            vis("hot:" + n, [(a, 0), (b, 1)], "L")
            vis("old:" + n, [(a, 1), (b, 0)], "L")
    # phần nhựa bị khoét: hiện đỏ đúng chỗ, rồi rút ra ngoài và biến mất
    for n, c in FIX["cuts"].items():
        t = T1 if c["nhom"] == "goi" else T2
        m = MID["cut:" + n]
        d = np.array([0, 0.35, 1.0]) if c["nhom"] == "ban_chan" else np.array([0.15 * np.sign(m[0] + 50), -1.0, 0])
        d = d / np.linalg.norm(d) * 22
        for s in "LR":
            k = K[s, "cut:" + n]
            k.vis.update({1: 1, t: 0, t + 52: 1})
            for i in range(9):
                k.key(t + 20 + 4 * i, tr(d * ease(i / 8)))
            k.sc.update({1: 1.0, t + 36: 1.0, t + 52: 0.02})
    for (s, b), t in LK.items():
        t.key(1, I)
        if s == "L" and b in FIX["move"]["1"]:
            for f, X in FIX["move"].items():
                t.key(int(f), m4(X[b]))
        t.key(B0, I)
        if s == "L":                                                   # gập 90°, tấm trước trượt theo đúng dây kéo
            D = {int(k): m4(X[b]) for k, X in MO["knee"].items()}
            for k, X in sorted(D.items()):
                u = math.acos(1 - 2 * k / 90) / math.pi                # nghịch của đường cong lên xuống êm
                t.key(B0 + (B1 - B0) * u, X)
            t.key(809, D[90])
            t.key(811, I)
    vis("hot:front_plate", [(B0 - 14, 0), (811, 1)], "L")
    vis("front_plate", [(B0 - 14, 1), (811, 0)], "L")
    for (s, n), k in K.items():                                        # vít không hiện ở cảnh cho video
        if PT[n]["group"] == "V":
            k.vis = {1: 1}
    for t in [*K.values(), *LK.values()]:
        t.write()
    P = [corners(n, I) for n in NEW] + [corners("old:" + n, I) for n in FIX["parts"]]
    side = [np.concatenate(P), np.concatenate(P) * [-1, 1, 1]]
    X90 = {b: m4(X) for b, X in MO["knee"]["90"].items()}
    P90 = np.concatenate([corners(n, X90[PT[n]["link"]]) for n in NEW])
    WAY = [(1, 28), (105, 44), (165, 132), (451, 150), (590, 146), (640, 62), (810, 48)]
    az = lambda f: next(z0 + (z1 - z0) * ease((f - a) / (b - a)) for (a, z0), (b, z1) in zip(WAY, WAY[1:]) if a <= f <= b)
    piv, cam = rig()
    T, D = fit(np.concatenate([*side, P90]), [(z, 6) for z in range(28, 151, 12)])
    print("cảnh kẹt + sửa: máy quay cách", round(D), "mm", flush=True)
    F = [*range(1, 810, 3), 810]
    T2_, D2 = fit(np.concatenate(side), [(z, 5) for z in (188, 180, 172)])
    low = min([corners(n, m4(X[PT[n]["link"]]))[:, 2].min() for X in MO["knee"].values() for n in NEW] + [corners(n, m4(X[PT[n]["link"]]))[:, 2].min() for X in FIX["move"].values() for n in NEW if PT[n]["link"] in X])
    up = max(6.0, 6.0 - float(low))                                     # mũi chân chúi xuống khi gối gập: treo cả hai chân đủ cao so với sàn
    T, T2_ = T + [0, 0, up], T2_ + [0, 0, up]
    for s in "LR":
        TOP[s].location.z = up * U
    dark(list(OBJ.values()))
    print("nhấc chân", round(up, 1), "mm", flush=True)
    key_camera(piv, cam, [(a, b, T, D, az(a), az(b), 6) for a, b in zip(F, F[1:])] + [(811, END, T2_, D2, 190, 172, 5)])
    for n, f in (("E2-03 gối kẹt ở 19°", 1), ("E2-04 đứng yên", 270), ("E2-05 khoét, khoét, trượt", 451), ("E2-06 nhìn từ sau", 811)):
        SC.timeline_markers.new(n, frame=f)
    SC.frame_start, SC.frame_end = 1, END
    engine(64)
    save("VPII-Tusker-legs-ket-va-sua.blend", """VPII Tusker, video tập 2, câu E2-03 đến E2-06. 915 khung, 30 hình/giây.
1–450: chân đủ giáp trước khi khoét. Gối dừng ở 19,4°, mũi chân dừng ở 0,4°: đó là góc chạm thật; khối tô đỏ là cặp chạm đầu tiên.
451–810: phần nhựa bị khoét (đỏ) là hiệu thật giữa mẫu trước và mẫu sau; tấm trước đùi (vàng) trượt theo dây kéo khi gối gập 90°.
811–915: nhìn từ sau, mẫu sau khi khoét.""")


if MODE in ("cine", "bullet"):
    from mathutils import Vector
    exec(compile((HERE / "build_cine.py").read_text(encoding="utf-8"), "build_cine.py", "exec"))
    if MODE == "bullet":
        exec(compile((HERE / "build_bullet.py").read_text(encoding="utf-8"), "build_bullet.py", "exec"))
{"layers": layers, "video": video, "canh": video, "fix": fix, "cine": globals().get("cine"), "bullet": globals().get("cine")}[MODE]()

"""Dựng cảnh Blender của tập 3 từ state.npz, events.json (plan.py) và ghost.npz (ghost.py). Mọi khoá hình ghi sẵn vào tệp .blend.

    "$FILM_BLENDER" -b --factory-startup -t 4 --python-exit-code 1 -P docs/vipla/tools/body/build_blend.py -- env/cache/ep3/tap3.blend"""
import json
import math
import pathlib
import random
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "lower-body"))
import bl_scene as B
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector

T0 = time.time()
EP, SC, U, PT = B.ROOT / "env/cache/ep3", B.SC, B.U, B.PT
Z, E, GH = np.load(EP / "state.npz"), json.loads((EP / "events.json").read_text(encoding="utf-8")), np.load(EP / "ghost.npz")
NF, OBJ, CUTS = E["frames"], [tuple(k) for k in E["obj"]], set(E["cuts"])
rnd = random.Random(7)
INTERP = {k: bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items[k].value for k in ("CONSTANT", "LINEAR")}


def coll(name):
    c = bpy.data.collections.new(name)
    SC.collection.children.link(c)
    return c


def thin(X, tol):
    """Bớt khoá: chỉ giữ khung mà nội suy thẳng lệch quá tol."""
    X = X.reshape(len(X), -1)
    keep, st = {0, len(X) - 1}, [(0, len(X) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2:
            continue
        u = np.linspace(0, 1, b - a + 1)[:, None]
        e = np.abs(X[a:b + 1] - (X[a] + (X[b] - X[a]) * u)).max(1)
        m = int(e.argmax())
        if e[m] > tol:
            keep.add(a + m)
            st += [(a, a + m), (a + m, b)]
    return np.array(sorted(keep))


def curves(idb, kind, tracks, hold=()):
    """tracks: [(đường dẫn, khung, giá trị n × k, hằng?)]. hold: khung không được nội suy sang khung sau (điểm cắt cảnh)."""
    a = bpy.data.actions.new(idb.name)
    ad = idb.animation_data_create()
    ad.action = a
    slot = a.slots.new(id_type=kind, name=idb.name)
    ad.action_slot = slot
    bag = anim_utils.action_ensure_channelbag_for_slot(a, slot)
    for path, F, V, const in tracks:
        F, V = np.asarray(F), np.asarray(V, np.float32)
        V = V.reshape(len(F), -1)
        I = np.full(len(F), INTERP["CONSTANT" if const else "LINEAR"], np.int32)
        for h in hold:
            I[F == h] = INTERP["CONSTANT"]
        for i in range(V.shape[1]):
            c = bag.fcurves.new(path, index=i)
            c.keyframe_points.add(len(F))
            c.keyframe_points.foreach_set("co", np.c_[F, V[:, i]].astype(np.float32).ravel())
            c.keyframe_points.foreach_set("interpolation", I)
            c.update()


def steps(v):
    """Khung mà cờ đổi giá trị."""
    return np.r_[0, np.flatnonzero(np.diff(v)) + 1]


# ---------------------------------------------------------------- vật liệu
B.engine(64, False)
SC.view_settings.view_transform, SC.view_settings.look = "AgX", "AgX - Medium High Contrast"
FR, ST = B.new("khung", (0.115, 0.135, 0.165), rough=0.38), B.new("thep", (0.62, 0.63, 0.64), metallic=1, rough=0.28)
GL = B.new("kinh", (0.004, 0.004, 0.005), rough=0.05)


def mats(n):
    g, k = PT[n]["group"], max(1, len(PT[n]["paint"]))
    return [GL] * k if n == "h_visor" else [FR] * k if g in "AS" else [ST] * k if g == "CK" else B.paint_mats(n)


def node(N, kind, op=None, **v):
    x = N.new("ShaderNode" + kind)
    if op:
        x.operation = op
    for i, q in v.items():
        x.inputs[int(i[1:])].default_value = q
    return x


def flashable(m):
    """Viền loé theo màu vật: alpha 1 là tắt, 0 là sáng nhất. Kính đen của miệng không qua đây."""
    m.cycles.emission_sampling = "NONE"
    N, K = m.node_tree.nodes, m.node_tree.links
    out = next(x for x in N if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
    base = out.inputs["Surface"].links[0].from_socket
    oi, lw, em, ad = node(N, "ObjectInfo"), node(N, "LayerWeight"), node(N, "Emission"), node(N, "AddShader")
    lw.inputs["Blend"].default_value = 0.35
    a, c, b = node(N, "Math", "SUBTRACT", _0=1.0), node(N, "Math", "MULTIPLY_ADD", _1=4.5, _2=0.22), node(N, "Math", "MULTIPLY")
    K.new(oi.outputs["Alpha"], a.inputs[1])
    K.new(lw.outputs["Facing"], c.inputs[0])
    K.new(a.outputs[0], b.inputs[0])
    K.new(c.outputs[0], b.inputs[1])
    K.new(oi.outputs["Color"], em.inputs["Color"])
    K.new(b.outputs[0], em.inputs["Strength"])
    K.new(base, ad.inputs[0])
    K.new(em.outputs[0], ad.inputs[1])
    K.new(ad.outputs[0], out.inputs["Surface"])


# ---------------------------------------------------------------- robot
MIRROR = bpy.data.objects.new("Gương bên phải", None)
SC.collection.objects.link(MIRROR)
MIRROR.scale = (-1, 1, 1)
RB, ME, OB = coll("Robot"), {}, {}
for n in dict.fromkeys(n for _, n in OBJ):
    ME[n], _ = B.mesh(n, mats(n))
for m in {m for me in ME.values() for m in me.materials} - {GL}:
    flashable(m)
hide = lambda v: (v < 0.003).astype(np.float32)
nk = 0
for i, (s, n) in enumerate(OBJ):
    o = OB[i] = bpy.data.objects.new(f"{s}_{n}", ME[n])
    RB.objects.link(o)
    o.rotation_mode = "QUATERNION"
    if s == "R":
        o.parent = MIRROR
LOC, QUA, SS, CC = Z["loc"], Z["quat"], Z["S"], Z["C"]
for i, o in OB.items():
    F = thin(np.c_[LOC[i], QUA[i] * 60], 0.02)
    Fs, Fc, h = thin(SS[i][:, None], 0.004), thin(CC[i], 0.01), hide(SS[i])
    Fh = steps(h)
    curves(o, "OBJECT", [("location", F, LOC[i][F] * U, False), ("rotation_quaternion", F, QUA[i][F], False), ("scale", Fs, np.repeat(np.maximum(SS[i][Fs], .003)[:, None], 3, 1), False),
                         ("color", Fc, CC[i][Fc], False), ("hide_render", Fh, h[Fh], True), ("hide_viewport", Fh, h[Fh], True)])
    nk += len(F)
print("robot", len(OB), "vật,", nk, "khoá,", round(time.time() - T0, 1), "s", flush=True)


# ---------------------------------------------------------------- bản vẽ xanh
def tubes(name, seg, r):
    """Mỗi đoạn thành ống ba cạnh (hair curves làm OptiX treo khi máy quay chuyển động, xem tools/legs/build_cine.py)."""
    A, d = seg[:, 0].astype(float), (seg[:, 1] - seg[:, 0]).astype(float)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    x = np.cross(d, np.where(np.abs(d[:, 2:3]) < 0.8, [[0, 0, 1.0]], [[1.0, 0, 0]]))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(d, x)
    V = np.stack([seg[:, e] + (math.cos(t) * x + math.sin(t) * y) * r for e in (0, 1) for t in (0.5, 0.5 + 2.0944, 0.5 + 4.18879)], 1).reshape(-1, 3) * U
    T = np.array([(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)])
    T = (np.arange(len(seg))[:, None, None] * 6 + T).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(T.size)
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    return me


INK = bpy.data.materials.new("ban_ve")
INK.use_nodes = True
INK.cycles.emission_sampling = "NONE"
N, K = INK.node_tree.nodes, INK.node_tree.links
N.clear()
out, tr_, em, ad, geo, sep = (node(N, k) for k in ("OutputMaterial", "BsdfTransparent", "Emission", "AddShader", "NewGeometry", "SeparateXYZ"))
cut, ink = node(N, "Value"), node(N, "Value")
cut.name, ink.name = "cao", "do_sang"
em.inputs["Color"].default_value = (0.06, 0.40, 1.0, 1)
oi_, mu3 = node(N, "ObjectInfo"), node(N, "Math", "MULTIPLY")
d_, on, ed, mu, mu2 = node(N, "Math", "SUBTRACT"), node(N, "Math", "GREATER_THAN", _1=0.0), node(N, "MapRange"), node(N, "Math", "MULTIPLY"), node(N, "Math", "MULTIPLY")
for i, v in enumerate((0.0, 0.35, 6.0, 1.0)):                          # mép đang vẽ sáng gấp sáu
    ed.inputs[i + 1].default_value = v
for a, b in ((geo.outputs["Position"], sep.inputs[0]), (cut.outputs[0], d_.inputs[0]), (sep.outputs["Z"], d_.inputs[1]), (d_.outputs[0], on.inputs[0]), (d_.outputs[0], ed.inputs[0]), (on.outputs[0], mu.inputs[0]), (ed.outputs[0], mu.inputs[1]),
             (mu.outputs[0], mu2.inputs[0]), (ink.outputs[0], mu2.inputs[1]), (mu2.outputs[0], mu3.inputs[0]), (oi_.outputs["Alpha"], mu3.inputs[1]), (mu3.outputs[0], em.inputs["Strength"]), (tr_.outputs[0], ad.inputs[0]), (em.outputs[0], ad.inputs[1]), (ad.outputs[0], out.inputs["Surface"])):
    K.new(a, b)
inv = Z["inv"]
fk = lambda t: int(np.searchsorted(inv, t))
for nd, keys in ((cut, [(0, 2.0), (6.2, 2.0), (10.8, 4.95), (26.9, 4.95), (27.0, 2.0), (28.4, 6.4), (116, 6.4)]), (ink, [(0, 1.0), (10.9, 1.0), (11.6, 2.6), (12.0, 3.4), (12.1, .22), (116, .22)])):
    for t, v in keys:
        nd.outputs[0].default_value = v
        nd.outputs[0].keyframe_insert("default_value", frame=fk(t))
GC, GM = coll("Bản vẽ"), {}
for i, (s, n) in enumerate(OBJ):
    if n not in GH or not Z["G"][i].any():
        continue
    if n not in GM:
        GM[n] = tubes("net_" + n, GH[n] - np.array(E["mid"][i], np.float32), 0.13)
        GM[n].materials.append(INK)
    o = bpy.data.objects.new(f"net {s}_{n}", GM[n])
    GC.objects.link(o)
    o.rotation_mode = "QUATERNION"
    o.visible_shadow = o.visible_diffuse = False
    if s == "R":
        o.parent = MIRROR
    r, q, h = Z["rloc"][i], Z["rquat"][i], 1 - Z["G"][i]
    F, Fh = thin(np.c_[r, q * 60], 0.05), steps(h)
    ons = [f for f in np.flatnonzero(np.diff(h) < 0) + 1]              # hiện dần trong nửa giây khi vào chương
    Fa, Va = [0], [1.0]
    for f in ons:
        Fa, Va = Fa + [f - 1, f, f + 16], Va + [1.0, 0.0, 1.0]
    dense = min(1.0, 900 / len(GH[n]))                                 # mảnh dày nét thì vẽ nhạt hơn
    curves(o, "OBJECT", [("location", F, r[F] * U, False), ("rotation_quaternion", F, q[F], False), ("color", Fa, [(1, 1, 1, v * (.2 + .8 * dense)) for v in Va], False), ("hide_render", Fh, h[Fh], True), ("hide_viewport", Fh, h[Fh], True)])
print("bản vẽ", len(GC.objects), "vật", round(time.time() - T0, 1), "s", flush=True)


# ---------------------------------------------------------------- tia lửa, vòng sáng, rung máy
def emissive(name, k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    o, e, i, u = node(N, "OutputMaterial"), node(N, "Emission"), node(N, "ObjectInfo"), node(N, "Math", "MULTIPLY", _1=k)
    q, d = node(N, "BsdfTransparent"), node(N, "AddShader")            # cộng sáng lên nền: tắt thì trong suốt, không thành vệt đen
    for a, b in ((i.outputs["Color"], e.inputs["Color"]), (i.outputs["Alpha"], u.inputs[0]), (u.outputs[0], e.inputs["Strength"]), (q.outputs[0], d.inputs[0]), (e.outputs[0], d.inputs[1]), (d.outputs[0], o.inputs["Surface"])):
        L.new(a, b)
    return m


def spark_mesh(seed, n):
    r, V, F = random.Random(seed), [], []
    for _ in range(n):
        d = np.array([r.gauss(0, 1), r.gauss(0, 1), r.gauss(0.25, 0.9)])
        d /= np.linalg.norm(d)
        a = np.cross(d, [0.3, 0.5, 0.8])
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        s, l, w, k = r.uniform(0.45, 1.0), r.uniform(0.05, 0.2), r.uniform(0.005, 0.011), len(V)
        V += [d * s + a * w, d * s - a * w * 0.5 + b * w * 0.87, d * s - a * w * 0.5 - b * w * 0.87, d * (s + l)]
        F += [(k, k + 1, k + 3), (k + 1, k + 2, k + 3), (k + 2, k, k + 3), (k, k + 2, k + 1)]
    me = bpy.data.meshes.new(f"tia_{seed}")
    me.from_pydata([v.tolist() for v in V], [], F)
    return me


FX, SP, RI = coll("Hiệu ứng"), emissive("tia_lua", 20.0), emissive("vong_sang", 6.0)
SM = [spark_mesh(k, 30) for k in range(4)]
for me in SM:
    me.materials.append(SP)
bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.012, major_segments=96, minor_segments=6)
RG = bpy.context.object
rm = RG.data
rm.materials.clear()
rm.materials.append(RI)
bpy.data.objects.remove(RG)
amp = np.zeros(NF + 120)
cut_after = lambda f: min([c - 1 for c in CUTS if c > f] + [NF])


def spark(P, d, f, b, ring):
    P, end = np.array(P, float), min(cut_after(f), f + 15)
    o = bpy.data.objects.new(f"tia {f}", SM[len(FX.objects) % 4])
    FX.objects.link(o)
    o.rotation_euler = [rnd.uniform(0, 6) for _ in range(3)]
    F, k = [f - 1, f, f + 3, f + 8, f + 14], np.array([.01, 4, 16, 26, 31]) * b * U
    curves(o, "OBJECT", [("scale", F, np.repeat(k[:, None], 3, 1), False), ("location", F, (P + np.array([[0, 0, z] for z in (0, 0, .6, -2, -8)])) * U, False),
                         ("color", [f - 1, f, f + 6, f + 14], [(1, .62, .22, 0), (1, .75, .40, 1), (1, .45, .10, .55), (.9, .2, .02, 0)], False), ("hide_render", [0, f, end + 1], [1, 0, 1], True)])
    if ring:
        r = bpy.data.objects.new(f"vòng {f}", rm)
        FX.objects.link(r)
        r.rotation_mode = "QUATERNION"
        r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(list(d)))
        r.location = P * U
        q = np.array([.01, 4, 8 + 20 * b])
        curves(r, "OBJECT", [("scale", [f - 1, f, f + 9], np.c_[q, q, q * .6] * U, False), ("color", [f - 1, f, f + 9], [(.4, .75, 1, 0), (.4, .75, 1, .7 * min(b, 1)), (.2, .5, 1, 0)], False), ("hide_render", [0, f, min(end, f + 9) + 1], [1, 0, 1], True)])


BOOM = [(12.0, (0, 0, 330), 1.0), (14.0, (0, 0, 250), 1.2), (27.0, (0, 0, 180), .5), (32.5, (-30, 0, 235), .6), (36.5, (30, 0, 235), .5), (50.0, (0, 10, 292), 1.1), (64.0, None, .8), (74.0, None, 1.1), (85.0, (0, 5, 408), .8), (90.0, None, .7), (100.0, None, 1.4)]
hits = []
for j, e in enumerate(E["ev"]):
    f, b = round(e["t"] * E["fps"]), min(1.0, 0.3 + e["co"] / 95)
    quick = e["ch"] == "arm2"
    if e["ten"] != "h_jaw_cap_r" and (not quick or j % 2 == 0):
        spark(e["p"], e["d"], f, b * (.6 if quick else 1), ring=not quick and e["co"] > 14)
    if e["ten"] == "h_jaw_cap_r":
        spark(e["p"], e["d"], f, .45, ring=True)
    amp[f: f + 12] += (0.15 + 0.8 * b * b) * np.exp(-np.arange(12) / 3.2)
    hits.append((f, e["p"], .6))
for t, P, k in BOOM:
    f = fk(t)
    amp[f: f + 26] += 2.6 * k * np.exp(-np.arange(26) / 6.0)
    if P:
        hits.append((f, P, 1.6 * k))
        for q in range(2):
            spark(np.array(P) + [0, 0, 8 * (q - .5)], [0, 0, 1], f, 1.3 * k, ring=q == 1)
pl = bpy.data.lights.new("loé va chạm", "POINT")
pl.color, pl.shadow_soft_size = (1, 0.55, 0.2), 0.12
po = bpy.data.objects.new("loé va chạm", pl)
SC.collection.objects.link(po)
po.visible_glossy = False
P_, En = np.zeros((NF + 1, 3)), np.zeros(NF + 1)
hits.sort(key=lambda q: q[0])
for f in range(NF + 1):
    near = [q for q in hits if q[0] <= f < q[0] + 9]
    if near:
        v = np.array(near[-1][1], float)
        P_[f], En[f] = [v[0] * 1.5, v[1] + 70, v[2] + 16], 13 * near[-1][2] * min(3.0, amp[f])
Fp, Fe = thin(P_, .01), thin(En[:, None], .05)
curves(po, "OBJECT", [("location", Fp, P_[Fp] * U, True)])
curves(pl, "LIGHT", [("energy", Fe, En[Fe], False)])

# ---------------------------------------------------------------- sàn, đèn, máy quay
fl = bpy.data.meshes.new("san")
fl.from_pydata([(-600, -600, 0), (600, -600, 0), (600, 600, 0), (-600, 600, 0)], [], [(0, 1, 2, 3)])
NEN = (0.010, 0.014, 0.020)
fm = B.new("san", (0.012, 0.014, 0.017), rough=0.28)
N, K = fm.node_tree.nodes, fm.node_tree.links                          # sàn tan dần vào nền theo khoảng cách: không còn đường chân trời
out = next(x for x in N if x.type == "OUTPUT_MATERIAL")
g_, ln, mr, mx, bg = node(N, "NewGeometry"), node(N, "VectorMath", "LENGTH"), node(N, "MapRange"), node(N, "MixShader"), node(N, "Emission")
bg.inputs["Color"].default_value, mr.interpolation_type = (*NEN, 1), "SMOOTHSTEP"
mr.inputs[1].default_value, mr.inputs[2].default_value = 5.0, 26.0
for a, b in ((g_.outputs["Position"], ln.inputs[0]), (ln.outputs["Value"], mr.inputs[0]), (mr.outputs[0], mx.inputs[0]), (out.inputs["Surface"].links[0].from_socket, mx.inputs[1]), (bg.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs["Surface"])):
    K.new(a, b)
fl.materials.append(fm)
FL = bpy.data.objects.new("san", fl)
SC.collection.objects.link(FL)
FL.location.z = -0.02
W = bpy.data.worlds.new("nen")
SC.world = W
W.use_nodes = True
W.node_tree.nodes["Background"].inputs[0].default_value = (*NEN, 1)
hold = [c - 1 for c in CUTS]


def keyed(o, M, extra=(), tol=.05):
    """Khoá vật theo dãy ma trận (mm); không nội suy qua điểm cắt."""
    L, Q = M[:, :3, 3], []
    for m in M:
        q = Matrix(m[:3, :3].tolist()).to_quaternion()
        if Q and q.dot(Q[-1]) < 0:
            q.negate()
        Q.append(q.copy())
    Q = np.array([q[:] for q in Q])
    F = np.array(sorted({*thin(np.c_[L, Q * 400], tol).tolist(), *hold, *CUTS}))
    o.rotation_mode = "QUATERNION"
    curves(o, "OBJECT", [("location", F, L[F] * U, False), ("rotation_quaternion", F, Q[F], False), *extra], hold)


for i, size in enumerate([*E["lights"], (430, 12), (10, 220)]):
    L = bpy.data.lights.new(f"den {i}", "AREA")
    L.shape, L.size, L.size_y = "RECTANGLE", size[0] * U, size[1] * U
    o = bpy.data.objects.new(f"đèn {i}", L)
    SC.collection.objects.link(o)
    if i == 8:
        L.spread = math.radians(24)                                    # dải sáng hẹp
    o.visible_camera, o.visible_glossy = False, i not in (4, 5)      # đèn viền không soi bóng xuống sàn
    keyed(o, Z["lm"][i], tol=1.0)
    e = Z["le"][i]
    F = np.array(sorted({*thin(e[:, None], .3).tolist(), *hold, *CUTS}))
    curves(L, "LIGHT", [("energy", F, e[F], False)], hold)
NOFLOOR = bpy.data.collections.new("Sàn không nhận đèn viền")
NOFLOOR.objects.link(FL)
NOFLOOR.collection_objects[0].light_linking.link_state = "EXCLUDE"
for i in (1, 4, 5, 6, 7):                                                # đèn 1 cao quá, chân đèn cắt sàn thành vệt sáng ở góc trái
    bpy.data.objects[f"đèn {i}"].light_linking.receiver_collection = NOFLOOR
cam = bpy.data.cameras.new("Máy quay")
cam.lens, cam.sensor_width, cam.clip_start, cam.clip_end = 60, 36, 0.1, 400
co = bpy.data.objects.new("Máy quay", cam)
SC.collection.objects.link(co)
SC.camera = co
M, f = Z["cam"].copy(), np.arange(NF + 1)
k = np.minimum(3, amp[: NF + 1]) * Z["cam_h"] / 380
M[:, :3, 3] += np.stack([np.sin(f * 2.9), np.sin(f * 3.7 + 1), np.sin(f * 4.3 + 2)], 1) * (0.45 * k)[:, None]
keyed(co, M, tol=.02)

r = SC.render
r.resolution_x, r.resolution_y, r.fps = 1920, 1080, E["fps"]
SC.frame_start, SC.frame_end = 0, NF
SC.cycles.max_bounces, SC.cycles.transparent_max_bounces = 5, 40
r.motion_blur_position, r.use_motion_blur, r.motion_blur_shutter = "START", True, 0.5
for o in bpy.data.objects:
    if o.type == "MESH":
        o.cycles.use_deform_motion = False
dst = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.save_as_mainfile(filepath=str(dst if dst.is_absolute() else B.ROOT / dst), compress=False)
print("XONG", len(bpy.data.objects), "vật", round(time.time() - T0, 1), "s", flush=True)

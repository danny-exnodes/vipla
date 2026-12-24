"""Tệp Blender tách lớp của cả thân dưới VPII Tusker, và ba hình trong pictures/. Chạy sau view_prep.py.

    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/lower-body/build_layers.py [-- --no-pictures]
        → lower-body/blender/VPII-Tusker-lower-body-layers.blend, lower-body/pictures/*.png

1 đơn vị Blender = 100 mm. Bên phải dùng chung lưới với bên trái, vật có scale x = −1. Gốc mỗi vật ở giữa khối.
Tách lớp: thuộc tính "tach_lop" (0 đến 1) của vật "TÁCH LỚP"; khoá hình 1 = lắp xong, 60 = tách hết. Vị trí từng vật tính từ thuộc tính này bằng driver."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import bl_scene as B  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import texts as T  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EX = json.loads((B.CACHE / "explode.json").read_text(encoding="utf-8"))
SC, U = B.SC, B.U
NAMES = dict(white="Sơn trắng bóng", gold="Sơn vàng ánh kim", carbon="Sơn carbon", mesh="Sơn đen hạt mịn", strap="Sơn dải đen", centre="Lưới giữa đĩa", black="Đen mờ", gunmetal="Kim loại tối", valley="Kim loại tối, đáy rãnh",
             dark_metal="Kim loại rất tối", light="Kim loại sáng", satin="Đen bán bóng", glint="Bạc nhăn")
SOLID = dict(white=(0.80, 0.84, 0.83), gold=(0.75, 0.45, 0.10), carbon=(0.05, 0.055, 0.065), mesh=(0.07, 0.075, 0.075), strap=(0.10, 0.10, 0.11), centre=(0.16, 0.16, 0.15), black=(0.03, 0.03, 0.035), gunmetal=(0.33, 0.32, 0.29),
             valley=(0.14, 0.14, 0.13), dark_metal=(0.20, 0.195, 0.18), light=(0.60, 0.61, 0.60), satin=(0.035, 0.036, 0.04), glint=(0.6, 0.6, 0.6))
for k, m in B.MT.items():
    m.name, m.diffuse_color = NAMES[k], (*SOLID[k], 1)               # màu của chế độ xem Solid
# khung và servo đen: vật liệu riêng để đổi màu cả lớp một lần; chế độ Solid hiện màu quy ước cho dễ đọc
FRAME, SERVO = B.new("Khung, resin đen", (0.016, 0.018, 0.022), rough=0.45, spec=0.4), B.new("Servo, nhựa đen", (0.010, 0.010, 0.012), rough=0.35, spec=0.45)
FRAME.diffuse_color, SERVO.diffuse_color = (0.10, 0.20, 0.36, 1), (0.50, 0.05, 0.05, 1)


def mats(n):
    g, q = B.PT[n]["group"], B.paint_mats(n)
    return [{"A": FRAME, "S": SERVO}.get(g, m) if m == B.MT["black"] else m for m in q]


def coll(name, parent):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        parent.children.link(c)
    return c


ctl = bpy.data.objects.new("TÁCH LỚP", None)
SC.collection.objects.link(ctl)
ctl.empty_display_type, ctl.empty_display_size, ctl.location = "SPHERE", 0.15, (0, 0, 3.6)
ctl["tach_lop"] = 0.0
ctl.id_properties_ui("tach_lop").update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description="0 = lắp xong, 1 = tách hết")
for f, v in ((1, 0.0), (60, 1.0)):
    ctl["tach_lop"] = v
    ctl.keyframe_insert('["tach_lop"]', frame=f)
SC.frame_start, SC.frame_end = 1, 60
SC.render.fps = 30
for f, t in ((1, "Lắp xong"), (60, "Tách hết")):
    SC.timeline_markers.new(t, frame=f)


def drive(o, off):
    """location = chỗ lắp + tach_lop × off; biểu thức đơn giản nên Blender không hỏi quyền chạy Python."""
    for i, d in enumerate(off):
        if abs(d) < 0.05:
            continue
        q = o.driver_add("location", i).driver
        q.type = "SCRIPTED"
        v = q.variables.new()
        v.name, v.targets[0].id, v.targets[0].data_path = "t", ctl, '["tach_lop"]'
        q.expression = f"{o.location[i]:.6f} + t * {d * U:.6f}"


SIDE, OB, BOX = {"L": "trái", "R": "phải", "M": "giữa"}, {}, []
for i, m in enumerate(T.MODULE, 1):
    top = coll(f"{i} {m}", SC.collection)
    for s in "LRM":
        for lay in ("1 Giáp", "2 Khung", "3 Servo và cơ khí"):
            for n, p in B.PT.items():
                if p["module"] != m or p["layer"] != lay or s not in p["code"]:
                    continue
                c = coll(f"{m} · {SIDE[s]} · {lay}", coll(f"{m} · {SIDE[s]}", top))
                me = bpy.data.meshes.get(n)
                if not me:
                    me, mid = B.mesh(n, mats(n))
                    me["tam_mm"] = mid.tolist()
                mid = np.array(me["tam_mm"])
                k = -1 if s == "R" else 1
                o = OB[p["code"][s]] = bpy.data.objects.new(f"{p['code'][s]} {p['vn']}", me)
                o.location, o.scale = [mid[0] * U * k, mid[1] * U, mid[2] * U], (k, 1, 1)
                o["ma"], o["ten"], o["khoi"], o["ben"], o["lop"], o["vat_lieu"], o["hoan_thien"], o["giu_bang"] = p["code"][s], p["vn"], n, SIDE[s], lay[2:], p["material"], p["finish"], p["held"]
                c.objects.link(o)
                off = np.array(EX["move"][n]) * [k, 1, 1]
                drive(o, off)
                if n != "stand_tube":
                    v = np.empty(3 * len(me.vertices), np.float32)
                    me.vertices.foreach_get("co", v)
                    v = v.reshape(-1, 3).astype(float)[::7] / U * [k, 1, 1] + mid * [k, 1, 1]
                    BOX.append((v, off))
assert len(OB) == sum(p["copies"] for p in B.PT.values()), len(OB)
TUBE = OB[B.PT["stand_tube"]["code"]["M"]]                            # ống giá đỡ và nút che chiếm cùng một chỗ: tệp mở ra ở dạng rời giá, ống ẩn
TUBE.hide_render = True
TUBE.hide_set(True)


# máy quay, đèn, nền
def view(az, el):
    a, e = np.radians(az), np.radians(el)
    c, r = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]), np.array([-np.cos(a), -np.sin(a), 0])
    return np.stack([r, np.cross(c, r), c])


def aim(az, el, k, w, h, lens=None, dist=1500.0, edge=0.06):
    """Đặt máy quay sao cho mọi đỉnh ở mức tách k nằm gọn trong hình w × h điểm ảnh, chừa lề edge."""
    R, P = view(az, el), np.concatenate([v + d * k for v, d in BOX])
    T = (P.min(0) + P.max(0)) / 2
    for _ in range(30):                                              # phối cảnh: lặp để cân hai phía
        q = (P - T) @ R.T
        s = q[:, :2] / (1 - q[:, 2:] / dist if lens else 1)
        m = (s.min(0) + s.max(0)) / 2
        T = T + m @ R[:2]
    px = min(w * (1 - 2 * edge) / np.ptp(s[:, 0]), h * (1 - 2 * edge) / np.ptp(s[:, 1]))
    B.camera(R, T, w / px, h / px, px, dist, 36 * dist * px / max(w, h) if lens else None)
    return R


B.engine(192, False)
R = aim(32, 8, 0, 1500, 1900, True)
B.lights([((-500, 900, 700), 900, 600, 190, (1, 1, 1)), ((900, 200, 500), 400, 900, 90, (1, 0.98, 0.95)), ((-900, -100, 300), 400, 900, 60, (0.95, 0.98, 1)), ((0, 700, -900), 1200, 300, 110, (1, 1, 1))], (0.3, 0.31, 0.33))
nt = SC.world.node_tree
N, L = nt.nodes, nt.links
bg = N["Background"]
lp, mx = N.new("ShaderNodeLightPath"), N.new("ShaderNodeMix")
mx.data_type = "RGBA"
mx.inputs["A"].default_value, mx.inputs["B"].default_value = (0.62, 0.63, 0.66, 1), (0.125, 0.143, 0.162, 1)      # ánh sáng môi trường, màu nền
L.new(lp.outputs["Is Camera Ray"], mx.inputs["Factor"])
L.new(mx.outputs["Result"], bg.inputs["Color"])
st = coll("Máy quay và đèn", SC.collection)
for o in [SC.camera, *SC.camera.children]:
    SC.collection.objects.unlink(o)
    st.objects.link(o)
SC.frame_set(1)
t = bpy.data.texts.new("ĐỌC TRƯỚC")
t.write(f"""VPII Tusker: thân dưới (hai chân, hông, khung chậu), {len(OB)} khối. Mô hình máy tính bản 2026-12-24, chưa in.
Robot ở dạng rời giá đỡ: nút che {OB[B.PT["stand_plug"]["code"]["M"]].name.split()[0]} đậy lỗ, ống giá đỡ {TUBE.name.split()[0]} đang ẩn vì chiếm cùng chỗ. Đặt lên giá thì ẩn nút che, bật con mắt và máy ảnh của ống.
Tách lớp: kéo thanh thời gian 1 → 60, hoặc xoá khoá hình rồi chỉnh thuộc tính "tach_lop" (0 đến 1) của vật "TÁCH LỚP".
Bộ sưu tập: cụm → bên → lớp (1 Giáp, 2 Khung, 3 Servo và cơ khí). Bật tắt con mắt để xem từng lớp.
Chọn một khối: thuộc tính tuỳ chỉnh ghi mã, tên, vật liệu, cách hoàn thiện, cách giữ.
Chế độ Rendered: màu sơn. Chế độ Solid: khung xanh, servo đỏ là màu quy ước cho dễ đọc.
Bên phải là ảnh gương dùng chung lưới với bên trái. Để in, lấy STL trong print/stl, đừng xuất từ tệp này.
Tệp này không có khớp: muốn xem chuyển động thì dùng kinematics.json của mẫu gốc.""")
f = B.OUT / "blender/VPII-Tusker-lower-body-layers.blend"
f.parent.mkdir(parents=True, exist_ok=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(f), compress=True)
print("LƯU", f, round(f.stat().st_size / 2 ** 20, 1), "MB,", len(OB), "khối", flush=True)

if "--no-pictures" not in A:
    (B.OUT / "pictures").mkdir(exist_ok=True)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.object
    floor.is_shadow_catcher = True
    for name, az, el, k, w, h, lens in (("assembled-front", 32, 8, 0, 1500, 1900, True), ("assembled-back", 148, 8, 0, 1500, 1900, True), ("exploded", EX["az"], EX["el"], 1, 2300, 2150, None)):
        SC.frame_set(60 if k else 1)
        floor.hide_render = bool(k)
        if k:                                                        # các mảnh rải rộng hơn vùng đèn: tăng ánh sáng môi trường
            mx.inputs["A"].default_value = (0.72, 0.74, 0.77, 1)
        aim(az, el, k, w, h, lens)
        B.shoot(B.OUT / f"pictures/{name}.png")
        print("HÌNH", name, flush=True)

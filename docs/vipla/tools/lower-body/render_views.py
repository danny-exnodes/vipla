"""Dựng các hình nhỏ cho bản vẽ PDF (Blender, GPU): từng khối, từng cụm đã lắp, từng công đoạn, hình bìa. Chạy sau view_prep.py. Hình nào có đầu vào (lưới, màu, chỗ đặt, hướng nhìn, mã script) không đổi thì dùng lại, so bằng sha256.

    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/lower-body/render_views.py -- [part|best|module|step|cover ...] [--force]

Ra env/cache/<bộ>/drawings/img/<loại>/<tên>.png nền trong suốt, và <tên>.json: điểm ảnh/mm, góc dưới trái (mm) của hình trên mặt phẳng nhìn. Hình công đoạn có thêm <tên>_id.png: màu của mỗi điểm là số của khối.
Màu trong bản vẽ: giáp giữ màu sơn nhưng đen được làm sáng lên; đổi màu cho dễ đọc thì chỉ có khung đen (xanh xám), servo (đỏ), trục và chốt (thép). Trong hình công đoạn, mảnh đang lắp giữ màu, mảnh có từ trước nhạt đi.
Hình bìa và bản đồ cụm dùng đúng màu sơn."""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import bl_scene as B  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHAT, FORCE = [a for a in A if not a.startswith("--")] or ["part", "best", "module", "step", "cover", "map"], "--force" in A
IMG = B.CACHE / "img"


def view(az, el):                                                    # giống flat.view; flat.py cần scipy nên không nạp trong Blender
    a, e = np.radians(az), np.radians(el)
    c, r = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]), np.array([-np.cos(a), -np.sin(a), 0])
    return np.stack([r, np.cross(c, r), c])


sha = lambda b: hashlib.sha256(b).hexdigest()[:16]
BASE = sha(b"".join(f.read_bytes() for f in (pathlib.Path(__file__), pathlib.Path(B.__file__), B.ROOT / "docs/R&D/leg-sliding/build/render_blender.py")))
SHA = {n: sha((B.CACHE / f"mesh/{n}.npz").read_bytes()) for n in B.PT}
KEY = ""
CORNERS = [(40, 18), (-40, 18), (140, 18), (-140, 18)]
B.engine(48, True)
B.camera(view(40, 18), (0, 0, 0), 10, 10, 10)
B.lights([((-500, 900, 700), 900, 600, 95, (1, 1, 1)), ((900, 200, 500), 400, 900, 45, (1, 0.98, 0.95)), ((-900, -100, 300), 400, 900, 30, (0.95, 0.98, 1))], (0.62, 0.64, 0.67))
# màu quy ước của bản vẽ
Q = {"A": B.new("ve_khung", (0.17, 0.25, 0.36), rough=0.5), "S": B.new("ve_servo", (0.50, 0.05, 0.05), rough=0.5), "CK": B.new("ve_thep", (0.55, 0.56, 0.57), metallic=0.5, rough=0.35)}
for k, c in dict(black=(0.055, 0.058, 0.066), satin=(0.06, 0.063, 0.07), gunmetal=(0.33, 0.32, 0.29), valley=(0.13, 0.13, 0.12), dark_metal=(0.17, 0.165, 0.155), light=(0.60, 0.61, 0.60)).items():
    b = B.principled(B.MT[k])
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value *= 0.5
for k, f in dict(mesh=5.0, strap=3.5, carbon=3.0, centre=1.5).items():
    for x in B.MT[k].node_tree.nodes:
        if x.type == "MIX":
            for s in ("A", "B"):
                x.inputs[s].default_value = [min(1, v * f + 0.012) for v in x.inputs[s].default_value[:3]] + [1]

GLOSS = dict(white=(0.80, 0.83, 0.83), gold=(0.75, 0.45, 0.10), carbon=(0.10, 0.11, 0.13), mesh=(0.09, 0.095, 0.095), strap=(0.10, 0.10, 0.11), steel=(0.42, 0.43, 0.44), glint=(0.5, 0.5, 0.5), centre=(0.16, 0.16, 0.15))
PALE = {}


def draw_mats(n):
    """Vật liệu trong bản vẽ: servo và trục chốt theo màu quy ước, khung đen thành xanh xám, còn lại màu sơn."""
    g = B.PT[n]["group"]
    if g in ("S", "CK"):
        return [Q[g]] * len(B.PT[n]["paint"])
    return [Q["A"] if g == "A" and m is B.MT["black"] else m for m in B.paint_mats(n)]


def pale(m):
    """Bản nhạt của một vật liệu: pha hai phần ba màu xám sáng, không vân, không bóng."""
    if m.name not in PALE:
        k = next((k for k, v in B.MT.items() if v is m), None)
        c = GLOSS.get(k) or B.principled(m).inputs["Base Color"].default_value[:3]
        PALE[m.name] = B.new("nhat_" + m.name, tuple(0.34 * a + 0.66 * b for a, b in zip(c, (0.56, 0.58, 0.60))), rough=0.65)
    return PALE[m.name]


ME, C, OB, BOX = {}, {}, {}, {}
for n, p in B.PT.items():
    ME[n], C[n] = B.mesh(n, draw_mats(n))
    o = OB[n] = bpy.data.objects.new(n, ME[n])
    B.SC.collection.objects.link(o)
    o.hide_render = True
    v = np.empty(3 * len(ME[n].vertices), np.float32)
    ME[n].vertices.foreach_get("co", v)
    BOX[n] = v.reshape(-1, 3).astype(float) / B.U + C[n]             # đỉnh, mm


def put(n, M=np.eye(4)):
    M = np.array(M, float)
    X = M.copy()
    X[:3, 3] = M[:3, :3] @ C[n] + M[:3, 3]
    OB[n].matrix_world = B.scaled(X)
    OB[n].hide_render = False
    return BOX[n] @ M[:3, :3].T + M[:3, 3]


MIRROR = np.diag([-1.0, 1, 1, 1])


def put_right(n, M=np.eye(4)):
    """Mảnh bên phải: ảnh gương của mảnh bên trái đang đặt ở M."""
    if "R_" + n not in OB:
        OB["R_" + n] = bpy.data.objects.new("R_" + n, ME[n])
        B.SC.collection.objects.link(OB["R_" + n])
    M = np.array(M, float)
    X = M.copy()
    X[:3, 3] = M[:3, :3] @ C[n] + M[:3, 3]
    OB["R_" + n].matrix_world = B.scaled(MIRROR @ X)
    OB["R_" + n].hide_render = False
    return (BOX[n] @ M[:3, :3].T + M[:3, 3]) * [-1, 1, 1]


_id = bpy.data.materials.new("so_khoi")
_id.use_nodes = True
_t = _id.node_tree
_t.nodes.clear()
_a, _e, _o = _t.nodes.new("ShaderNodeObjectInfo"), _t.nodes.new("ShaderNodeEmission"), _t.nodes.new("ShaderNodeOutputMaterial")
_t.links.new(_a.outputs["Color"], _e.inputs["Color"])
_t.links.new(_e.outputs[0], _o.inputs["Surface"])


def shoot_ids(path, ids):
    """Chụp lại đúng khung hình vừa rồi, mỗi khối một màu phẳng: điểm ảnh (R, G, B) của khối số i là (i // 256, i % 256, 255)."""
    s, c, L = B.SC, B.SC.cycles, B.SC.view_layers[0]
    old = s.view_settings.view_transform, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width, s.render.dither_intensity
    for k, i in ids.items():
        OB[k].color = (i // 256 / 255, i % 256 / 255, 1, 1)
    L.material_override = _id
    s.view_settings.view_transform, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width, s.render.dither_intensity = "Raw", 1, False, "BOX", 0.01, 0
    B.shoot(path)
    L.material_override = None
    s.view_settings.view_transform, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width, s.render.dither_intensity = old


def frame(kind, name, R, P, most, lim=(6, 45), pad=1.0):
    """Chụp vừa khít các điểm P; cạnh dài khoảng most điểm ảnh."""
    q = P @ R.T
    lo, hi = q.min(0), q.max(0)
    w, h = hi[:2] - lo[:2] + 2 * pad
    px = float(np.clip(most / max(w, h), *lim))
    B.camera(R, R.T @ ((lo + hi) / 2), w, h, px)
    f = IMG / kind / f"{name}.png"
    B.shoot(f)
    W, H = B.SC.render.resolution_x, B.SC.render.resolution_y
    m = (lo[:2] + hi[:2]) / 2
    f.with_suffix(".json").write_text(json.dumps(dict(key=KEY, px=px, lo=[float(m[0] - W / px / 2), float(m[1] - H / px / 2)], w=W / px, h=H / px)), encoding="utf-8")


def todo(kind, name, parts, *more):
    """Hình này có phải dựng lại không: so khoá của mọi đầu vào với khoá ghi cạnh hình cũ."""
    global KEY
    for o in OB.values():
        o.hide_render = True
    (IMG / kind).mkdir(parents=True, exist_ok=True)
    KEY = sha(json.dumps([BASE, [[n, SHA[n], B.PT[n]["group"], B.PT[n]["paint"]] for n in parts], more]).encode())
    f = IMG / kind / f"{name}.json"
    return FORCE or not f.exists() or not f.with_suffix(".png").exists() or json.loads(f.read_text(encoding="utf-8")).get("key") != KEY


for n, p in B.PT.items():
    if "part" in WHAT and todo("part", n, [n]):
        frame("part", n, view(40, 18), put(n), 1000)
    if "best" in WHAT and p["group"] in "AGH" and todo("best", n, [n], p["out"]):   # hình 3D của tờ chi tiết: giáp nhìn vào mặt ngoài, khung nhìn từ trước
        az, el = max(CORNERS, key=lambda c: np.dot(view(*c)[2], p["out"])) if p["group"] != "A" and p["out"] else (40, 18)
        frame("best", n, view(az, el), put(n), 900)
MODS = list(dict.fromkeys(p["module"] for p in B.PT.values()))
for i, m in enumerate(MODS):
    q = [n for n, p in B.PT.items() if p["module"] == m and n != "stand_tube"]      # ống giá đỡ và nút che chiếm cùng một chỗ: hình không có giá thì chỉ có nút che
    if "module" in WHAT and todo("module", f"m{i}", q):
        frame("module", f"m{i}", view(40, 18), np.concatenate([put(n) for n in q]), 1100)
if "step" in WHAT:
    own = {n: list(ME[n].materials) for n in ME}
    light = {n: [pale(m) for m in L] for n, L in own.items()}
    for s in json.loads((B.CACHE / "steps.json").read_text(encoding="utf-8")):
        if not todo("step", f"s{s['k']:02d}", s["place"], s["place"], s["az_el"], s["twin"]):
            continue
        P, live = [], {n for n, q in s["place"].items() if q["new"]} | {n for m in s["moves"] for n in m["parts"]}
        names = list(s["place"])
        for n, q in s["place"].items():
            for i, m in enumerate((own if n in live else light)[n]):
                ME[n].materials[i] = m
            P.append(put(n, q["M"]))
            if n in s["twin"]:
                P.append(put_right(n, q["M"]))
        frame("step", f"s{s['k']:02d}", view(*s["az_el"]), np.concatenate(P), 1300)
        shoot_ids(IMG / "step" / f"s{s['k']:02d}_id.png", {**{n: i + 1 for i, n in enumerate(names)}, **{"R_" + n: 65001 if n in live else 65000 for n in s["twin"]}})
    for n, L in own.items():
        for i, m in enumerate(L):
            ME[n].materials[i] = m
if {"cover", "map"} & set(WHAT):
    for n, p in B.PT.items():                                        # đúng màu sơn cho mọi khối
        for i, m in enumerate(B.paint_mats(n)):
            ME[n].materials[i] = m
    B.SC.view_settings.exposure = 0.3                                # giáp trắng cho ra trắng
    for name, az in (("front", 32), ("back", 148)):
        if "cover" in WHAT and todo("cover", name, B.PT, az):
            P = []
            for n, p in B.PT.items():
                if n == "stand_tube":
                    continue
                P.append(put(n))
                if p["copies"] == 2:
                    P.append(put_right(n))
            frame("cover", name, view(az, 8), np.concatenate(P), 2400, (1, 20))
    if "map" in WHAT and (B.CACHE / "map.json").exists():
        U = json.loads((B.CACHE / "map.json").read_text(encoding="utf-8"))["units"]
        if todo("map", "units", [n for u in U for n in u["parts"]], U):
            P, R, at = [], view(28, 6), []
            for u in U:
                M = np.eye(4)
                M[:3, 3] = [-u["move"][0], 0, u["move"][1]]
                L = [put(n, M) for n in u["parts"]]
                P += L + [put_right(n, M) for n in u["parts"] if B.PT[n]["copies"] == 2]
                q = np.concatenate(L) @ R.T
                at.append([q[:, :2].min(0).tolist(), q[:, :2].max(0).tolist()])
            frame("map", "units", R, np.concatenate(P), 3000, (1, 20))
            f = IMG / "map/units.json"
            f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), "units": at}), encoding="utf-8")
print("XONG", {k.name: len(list(k.glob("*.png"))) for k in IMG.iterdir()}, flush=True)

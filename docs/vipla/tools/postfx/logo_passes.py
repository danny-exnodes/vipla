"""Dựng lại cảnh logo thành EXR tuyến tính nhiều lớp cho hậu kỳ HDR (màu thô, phát sáng, độ sâu) và nướng bảng màu AgX.

    "$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/postfx/logo_passes.py -- <thư mục ra> <đầu-cuối|a,b,c> [pct] [samples] [--bang-mau]

Lấy nguyên cảnh từ tools/brand/logo_sting.py (không sửa tệp đó, không ghi đè sting-events.json chính thức).
Khung xong ghi f00001.exr…; khung đã có thì bỏ qua. Mốc và toạ độ màn hình của khớp, hai nửa, chữ ghi vào <ra>/track.json."""
import json
import pathlib
import sys
import time

import bpy
import numpy as np

HERE = pathlib.Path(__file__).resolve()
SRC = HERE.parents[1] / "brand/logo_sting.py"
A = sys.argv[sys.argv.index("--") + 1:]
OUT = pathlib.Path(A[0]).resolve()
OUT.mkdir(parents=True, exist_ok=True)

code = SRC.read_text(encoding="utf-8")
cut = code.index("# ------------------------------------------------------------------ dựng\n")
code = code[:cut].replace('(D / "sting-events.json").write_text(', "_keep(")
KEEP = []
g = {"__file__": str(SRC), "__name__": "canh_logo", "_keep": lambda s, **k: KEEP.append(s)}
exec(compile(code, str(SRC), "exec"), g)
SC, FPS, N = g["SC"], g["FPS"], g["N"]

# ------------------------------------------------------------------ toạ độ màn hình cho hậu kỳ
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

V = g["Vector"]
tr = json.loads(KEEP[0])
pts = {"socket": [], "ball": [], "letters": [], "core_L": [], "core_R": []}
cam, half, J = g["co"], g["half"], g["JOINT"]
uv = lambda p: (lambda v: (round(v.x, 5), round(1 - v.y, 5), round(v.z, 3)))(world_to_camera_view(SC, cam, p))
a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
cL, cR = (V((*g["SHAPE"][s].mean(0), 0)) for s in "LR")
for f in range(1, N + 1):
    SC.frame_set(f)
    L, R = half("L", f), half("R", f)
    pts["socket"].append([uv(L @ (J + V((0.45 * np.cos(t), -0.2, 0.45 * np.sin(t))))) for t in a])
    pts["ball"].append([uv(R @ (J + V((0.40 * np.cos(t), -0.2, 0.40 * np.sin(t))))) for t in a])
    pts["core_L"].append(uv(L @ V((cL[0], -0.2, cL[1])))), pts["core_R"].append(uv(R @ V((cR[0], -0.2, cR[1]))))
    pts["letters"].append([uv(g["WORD"][n][1] + V((0, -0.2, -0.45))) for n, _ in g["LET"]])
tr.update(pts)
seam = g["seam"][:: max(1, len(g["seam"]) // 60)]
SC.frame_set(N)
tr["seam_end"] = [uv(V((q[0], -0.1, q[1]))) for q in seam]
(OUT / "track.json").write_text(json.dumps(tr), encoding="utf-8")

# ------------------------------------------------------------------ bảng màu AgX: lưới 64³, trục vào là log2
vs = SC.view_settings
vs.view_transform, vs.look = "AgX", "AgX - High Contrast"
if "--bang-mau" in A:
    n, lo, hi = 64, -12.0, 8.0
    e = 2.0 ** (lo + (hi - lo) * np.arange(n) / (n - 1))
    e[0] = 0.0
    B, G_, R_ = np.meshgrid(e, e, e, indexing="ij")
    px = np.stack([R_, G_, B, np.ones_like(R_)], -1).reshape(512, 512, 4).astype(np.float32)
    im = bpy.data.images.new("lut", 512, 512, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    im.pixels.foreach_set(px.ravel())
    im.update()
    s = SC.render.image_settings
    s.file_format, s.color_depth, s.color_mode = "PNG", "16", "RGB"
    im.save_render(str(OUT / "agx_hc_64.png"), scene=SC)
    (OUT / "agx_hc_64.json").write_text(json.dumps(dict(n=n, log2_min=lo, log2_max=hi, note="hàng dưới lên; R nhanh nhất, rồi G, B")))
    print("BANG MAU xong", flush=True)

# ------------------------------------------------------------------ dựng
r = SC.render
r.engine, r.resolution_x, r.resolution_y, r.fps = "CYCLES", 1920, 1080, FPS
r.resolution_percentage = int(A[2]) if len(A) > 2 and A[2].isdigit() else 100
r.use_persistent_data, r.use_motion_blur, r.motion_blur_shutter = True, True, 0.5
r.threads_mode, r.threads = "FIXED", 4
P = bpy.context.preferences.addons["cycles"].preferences
P.compute_device_type = "OPTIX"
P.get_devices()
for d in P.devices:
    d.use = d.type == "OPTIX"
assert any(d.use for d in P.devices), "không có GPU OptiX"
C = SC.cycles
C.device, C.use_denoising, C.denoiser = "GPU", True, "OPTIX"
C.samples = int(A[3]) if len(A) > 3 and A[3].isdigit() else 96
C.adaptive_threshold, C.max_bounces, C.transparent_max_bounces, C.sample_clamp_indirect = 0.02, 8, 24, 6
vl = bpy.context.view_layer
vl.use_pass_emit, vl.use_pass_z = True, True
s = r.image_settings
if hasattr(s, "media_type"):
    s.media_type = "MULTI_LAYER_IMAGE"
s.file_format, s.color_depth, s.exr_codec = "OPEN_EXR_MULTILAYER", "16", "DWAA"
F = [int(x) for x in A[1].split(",")] if "-" not in A[1] else range(int(A[1].split("-")[0]), int(A[1].split("-")[1]) + 1)
t, k = time.time(), 0
for f in F:
    q = OUT / f"f{f:05d}.exr"
    if q.exists() or f < 1:
        continue
    SC.frame_set(f)
    r.filepath = str(OUT / f"part_{f:05d}.exr")
    bpy.ops.render.render(write_still=True)
    pathlib.Path(r.filepath).replace(q)
    k += 1
    if k % 20 == 0:
        print("khung", f, round((time.time() - t) / k, 2), "s/khung", flush=True)
print("XONG", k, "khung", round((time.time() - t) / max(k, 1), 2), "s/khung", flush=True)

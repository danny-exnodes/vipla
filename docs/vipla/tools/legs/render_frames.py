"""Dựng khung hình bằng GPU từ tệp .blend, bỏ qua khung đã có (chạy lại được).

    "$FILM_BLENDER" -b <tệp.blend> -P render_frames.py -- <thư mục> <đầu-cuối|a,b,c> [--pct 100] [--samples 48] [--step 1]"""
import argparse
import pathlib
import sys
import time

import bpy

a = argparse.ArgumentParser()
a.add_argument("out", type=pathlib.Path)
a.add_argument("frames")
a.add_argument("--pct", type=int, default=100)
a.add_argument("--samples", type=int, default=48)
a.add_argument("--step", type=int, default=1)
a.add_argument("--shift", type=int, default=0, help="dựng khung f + shift nhưng đặt tên theo f (đoạn dẫn vào có khung âm)")
a.add_argument("--fresh", action="store_true", help="nạp lại cảnh ở mỗi khung: chậm hơn, cần cho cảnh có vật phát sáng bật tắt (giữ dữ liệu cũ thì vật thành đen)")
a.add_argument("--detail", action="store_true", help="máy quay cận cảnh, hình vuông 1080")
a = a.parse_args(sys.argv[sys.argv.index("--") + 1:])
SC = bpy.context.scene
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
assert any(d.use for d in p.devices), "không có GPU OptiX"
SC.cycles.device, SC.cycles.samples, SC.render.resolution_percentage = "GPU", a.samples, a.pct
if a.fresh:
    SC.render.use_persistent_data = False
if a.detail:
    SC.camera = bpy.data.objects["Cận cảnh (ô phụ)"]
    SC.render.resolution_x = SC.render.resolution_y = 1080
a.out.mkdir(parents=True, exist_ok=True)
F = [int(x) for x in a.frames.split(",")] if "-" not in a.frames else list(range(int(a.frames.split("-")[0]), int(a.frames.split("-")[1]) + 1, a.step))
t, n = time.time(), 0
for f in F:
    q = a.out / f"f{f:05d}.png"
    if q.exists():
        continue
    SC.frame_set(f + a.shift)
    SC.render.filepath = str(q.with_suffix(".part.png"))
    bpy.ops.render.render(write_still=True)
    pathlib.Path(SC.render.filepath).replace(q)
    n += 1
print("XONG", n, "khung", round((time.time() - t) / max(n, 1), 2), "s/khung", flush=True)

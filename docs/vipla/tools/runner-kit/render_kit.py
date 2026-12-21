"""Ảnh 3D cho bản vẽ (chạy trong Blender):
  blender -b --python render_kit.py -- --spec runner_spec.json --layouts <thư mục runner> --out <thư mục ảnh>
Sinh runner_<X>.png (cả runner) và <số>.png (từng mảnh) — runner_drawing.py và part_sheets.py tự chèn nếu có."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser(); ap.add_argument("--spec", required=True); ap.add_argument("--layouts", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args(argv); os.makedirs(a.out, exist_ok=True)
for L, sp in json.load(open(a.spec)).items():
    h = sp.get("color", "#9aa0a8").lstrip("#"); c = tuple(0.35 + 0.65 * int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    render.render([(f"{a.layouts}/{L}_runner.stl", c, L)], f"{a.out}/runner_{L}.png", yaw=30, pitch=55, res=(1400, 1100), margin=1.05)
    for pid, name, path, *_ in sp["parts"]:
        render.render([(path, c, pid)], f"{a.out}/{pid}.png", yaw=35, pitch=28, res=(700, 600), margin=1.12)

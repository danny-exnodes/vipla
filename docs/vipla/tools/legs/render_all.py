"""Dựng toàn bộ clip theo cảnh bằng GPU, mã hoá bằng NVENC, xoá khung PNG sau khi mã hoá xong. Chạy lại thì bỏ qua clip đã có.

    "$VIPLA_PY" docs/vipla/tools/legs/render_all.py <thư mục tạm> [--samples 64] [--only S03,S04] [--detail]"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess

import parts as P

P.low()
a = argparse.ArgumentParser()
a.add_argument("tmp", type=pathlib.Path)
a.add_argument("--samples", default="64")
a.add_argument("--only", default="")
a.add_argument("--detail", action="store_true")
a = a.parse_args()
TL = json.loads((P.OUT / "video/timeline.json").read_text(encoding="utf-8"))
BL, HERE = os.environ["FILM_BLENDER"], pathlib.Path(__file__).resolve().parent
for s in TL["scenes"]:
    if a.only and s["id"] not in a.only.split(",") or a.detail and not s["steps"]:
        continue
    f0, f1 = (s["steps"][0]["start"], s["end"]) if a.detail else (s["start"], s["end"])
    o = P.OUT / "video/clips" / (f"{s['id']}_can-canh.mp4" if a.detail else f"{s['id']}.mp4")
    if o.exists():
        continue
    o.parent.mkdir(parents=True, exist_ok=True)
    d = a.tmp / o.stem
    r = subprocess.run([BL, "-b", str(P.OUT / "blender/VPII-Tusker-legs-lap-rap.blend"), "-t", "4", "-P", str(HERE / "render_frames.py"), "--", str(d), f"{f0}-{f1}", "--samples", a.samples, *(["--detail"] if a.detail else [])], capture_output=True, text=True, encoding="utf-8", errors="replace")
    n = len(list(d.glob("f?????.png")))
    if n != f1 - f0 + 1:
        raise SystemExit(f"{s['id']}: thiếu khung {n}\n{r.stdout[-1500:]}")
    t = o.with_suffix(".part.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(TL["fps"]), "-start_number", str(f0), "-i", str(d / "f%05d.png"), "-c:v", "h264_nvenc", "-preset", "p7", "-rc", "vbr", "-cq", "15", "-b:v", "0", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-vf", "scale=out_color_matrix=bt709:out_range=tv", str(t)], check=True)
    q = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(t)], capture_output=True, text=True).stdout.strip().strip(",")
    assert int(q) == n, (s["id"], q, n)
    t.replace(o)
    shutil.rmtree(d)
    print(o.name, n, "khung", o.stat().st_size // 2**20, "MB |", [x for x in r.stdout.splitlines() if x.startswith("XONG")], flush=True)

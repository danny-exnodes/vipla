"""Painted pictures of the leg in motion (the thigh stands still), one row per knee angle, one column per direction. Blender through ../build/render_blender.py.

    "$VIPLA_PY" pose_pictures.py <folder 'hi' of assemble.py --temp> out.png --knee 0 30 60 100 --from 90 35 150 [--size 110] [--height 150] [--samples 48] [--geometry <folder>]
--from: 0 = front, 90 = outer side, 180 = rear, negative = inner side. --size = millimetres across one picture, --height = middle of the picture above the floor."""
import argparse
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "build")]
import pictures as P  # noqa: E402
import sim  # noqa: E402

LIGHTS = [("top", (-150, -450, 950), (900, 500), 460), ("key", (-800, -500, 250), (240, 1300), 270), ("fill", (800, -350, 200), (180, 1300), 200), ("front", (100, -1300, 350), (1000, 900), 230),
          ("rimL", (-600, 650, 250), (160, 1200), 110), ("rimR", (600, 650, 250), (160, 1200), 110)]


def camera(az, el, target, size, mm, dist=1500):
    a, e = np.radians(az), np.radians(el)
    d = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])               # towards the camera; the outer side of the left leg looks to -x
    c, f = np.asarray(target, float) + dist * d, size * dist / mm
    x = np.cross(-d, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(-d, x), -d])
    return dict(width=size, height=size, K=[[f, 0, size / 2 - .5], [0, f, size / 2 - .5], [0, 0, 1]], Rt=np.c_[R, -R @ c].tolist(), crop=[0, 0, size, size], scale=1)


if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("hi", type=pathlib.Path)
    q.add_argument("out")
    q.add_argument("--knee", type=float, nargs="+", default=[0, 30, 60, 100])
    q.add_argument("--from", dest="az", type=float, nargs="+", default=[90, 35, 150])
    q.add_argument("--size", type=float, default=110)
    q.add_argument("--height", type=float, default=150)
    q.add_argument("--samples", type=int, default=48)
    q.add_argument("--pixels", type=int, default=620)
    q.add_argument("--elevation", type=float, default=6)
    q.add_argument("--geometry", default=str(sim.DEFAULT))
    a = q.parse_args()
    L = sim.Leg(a.geometry, hip_servo=False)
    man = json.loads((a.hi / "manifest.json").read_text(encoding="utf-8"))
    man["parts"] = [p for p in man["parts"] if p["kind"] != "ghost"]
    tmp, font = a.hi.parent / "poses", ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 20)

    def row(t):
        T, d, r = L.mech.pose(knee=t)[0], tmp / f"{pathlib.Path(a.out).stem}-{t:g}", []
        d.mkdir(parents=True, exist_ok=True)
        for p in man["parts"]:
            z = dict(np.load(a.hi / f"{p['name']}.npz"))
            z["v"] = sim.ap(T[L.body[p["name"]]], z["v"]).astype(np.float32)
            np.savez(d / f"{p['name']}.npz", **z)
        (d / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
        for az in a.az:
            f, j = d / f"{az:g}.png", d / f"{az:g}.json"
            f.unlink(missing_ok=True)
            j.write_text(json.dumps({**camera(az, a.elevation, (-52, -5 - t / 8, a.height), a.pixels, a.size), "legs": [np.eye(4).tolist()], "mode": "beauty", "samples": a.samples, "lights": LIGHTS, "floor": False,
                                     "ambient": .22, "backdrop": (.05, .057, .066), "hi": str(d), "out": str(f)}))
            z = subprocess.run([str(P.BLENDER), "-b", "--factory-startup", "-P", str(HERE.parent / "build/render_blender.py"), "--", str(j)], capture_output=True, text=True, errors="replace")
            if not f.exists():
                raise SystemExit(z.stdout[-1500:] + z.stderr[-1500:])
            im = Image.open(f).convert("RGB")
            ImageDraw.Draw(im).text((10, 8), f"knee {t:g}°, from {az:g}°", font=font, fill=(235, 235, 235))
            r.append(np.asarray(im))
        for x in d.glob("*.npz"):
            x.unlink()
        return np.concatenate(r, 1)
    with ThreadPoolExecutor(3) as e:
        Image.fromarray(np.concatenate(list(e.map(row, a.knee)))).save(a.out)

"""Picture poses.png: the whole leg in eight poses, outer side above, three-quarter front below. The thigh stands still.

    "$VIPLA_PY" poses.py <folder 'hi' of assemble.py --temp> [--samples 48]"""
import argparse
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "build")]
import pictures as P  # noqa: E402
import sim  # noqa: E402

POSES = [("Straight", {}), ("Knee 45°", dict(knee=45)), ("Knee 90°", dict(knee=90)), ("Step: knee 45°, toe up 12°, roll out 6°", dict(knee=45, ankle_pitch=12, ankle_roll=6)),
         ("Toe up 18°", dict(ankle_pitch=18)), ("Toe down 18°", dict(ankle_pitch=-18)), ("Roll out 9°", dict(ankle_roll=9)), ("Roll in 9°", dict(ankle_roll=-9))]
VIEWS = [90, 35]
W, H, S, BAR = 560, 860, 2.75, 40                            # px of one picture, px per mm, height of the label strip

if __name__ == "__main__":
    q = argparse.ArgumentParser()
    q.add_argument("hi", type=pathlib.Path)
    q.add_argument("--samples", type=int, default=48)
    a = q.parse_args()
    L = sim.Leg(hip_servo=False)
    man = json.loads((a.hi / "manifest.json").read_text(encoding="utf-8"))
    man["parts"] = [p for p in man["parts"] if p["kind"] != "ghost"]

    def one(i):
        T, d = L.mech.pose(**{k: float(v) for k, v in POSES[i][1].items()})[0], a.hi.parent / "poses" / str(i)
        (d / "hi").mkdir(parents=True, exist_ok=True)
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for p in man["parts"]:
            z = dict(np.load(a.hi / f"{p['name']}.npz"))
            z["v"] = sim.ap(T[L.body[p["name"]]], z["v"]).astype(np.float32)
            lo, hi = np.minimum(lo, z["v"].min(0)), np.maximum(hi, z["v"].max(0))
            np.savez(d / "hi" / f"{p['name']}.npz", **z)
        (d / "hi/manifest.json").write_text(json.dumps(man), encoding="utf-8")
        r = [P.render({**P.look(az, 5, (lo + hi) / 2, 1500, 1500 * S, (W, H)), "legs": [np.eye(4).tolist()], "mode": "beauty", "samples": a.samples, "lights": P.LIGHTS, "floor": False, "ambient": .3, "backdrop": (.05, .057, .066)}, f"v{az}", d).convert("RGB") for az in VIEWS]
        for x in (d / "hi").glob("*.npz"):
            x.unlink()
        return r
    with ThreadPoolExecutor(3) as e:
        R = list(e.map(one, range(len(POSES))))
    o = Image.new("RGB", (4 * W, 2 * (BAR + 2 * H)), (14, 16, 19))
    d = ImageDraw.Draw(o)
    for i, r in enumerate(R):
        x, y = i % 4 * W, i // 4 * (BAR + 2 * H)
        d.text((x + W / 2, y + 7), POSES[i][0], font=P.font(22), fill=(235, 235, 235), anchor="ma")
        for k, im in enumerate(r):
            o.paste(im, (x, y + BAR + k * H))
    o.save(HERE / "poses.png", optimize=True)
    print(o.size)

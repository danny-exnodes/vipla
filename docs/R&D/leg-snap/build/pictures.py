"""Pictures of the finished leg: beside the concept through its own cameras, x-ray, exploded view.

    "$VIPLA_PY" pictures.py [full side2 back xray exploded] [--samples 256] [--temp <folder>]
Needs the full meshes that assemble.py leaves in <temp>/hi. Writes out/compare-*.png, out/xray.png, out/exploded.png."""
import argparse
import json
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from assemble import OUT, TEMP  # noqa: E402
from kit import CAM, F_leg, HERE, ROOT  # noqa: E402

BLENDER = os.environ.get("FILM_BLENDER", "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")
CROP = {"full": (350, 590, 870, 1450), "side2": (400, 590, 760, 1450), "back": (290, 590, 840, 1450)}
# name, position (to the right of the picture, away from the camera, up) in mm, size in mm, power
LIGHTS = [("top", (-150, -450, 950), (900, 500), 460), ("key", (-800, -500, 250), (240, 1300), 270), ("fill", (800, -350, 200), (180, 1300), 200), ("front", (100, -1300, 350), (1000, 900), 230),
          ("rimL", (-600, 650, 250), (160, 1200), 110), ("rimR", (600, 650, 250), (160, 1200), 110)]


def font(n):
    return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", n)


def legs(cam):
    """Build world -> concept world of both legs, with the small per-view stance correction the scorer uses. The right leg is the mirror image."""
    return [(np.array(CAM["stance"][cam][s]) @ np.linalg.inv(F_leg)).tolist() for s in "LR"]


def render(job, name, temp):
    d = temp / "render"
    d.mkdir(parents=True, exist_ok=True)
    f, o = d / f"{name}.json", d / f"{name}.png"
    f.write_text(json.dumps({**job, "hi": str(temp / "hi"), "out": str(o)}), encoding="utf-8")
    o.unlink(missing_ok=True)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(HERE / "render_blender.py"), "--", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not o.exists():
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    return Image.open(o).convert("RGB")


def job(view, scale, samples, **k):
    v = CAM["views"][view]
    return {**dict(width=1104, height=1472, K=v["K"], Rt=np.c_[v["R"], v["t"]].tolist(), crop=CROP[view], scale=scale, legs=legs(view), mode="beauty", samples=samples, lights=LIGHTS), **k}


def compare(view, samples, temp):
    x0, y0, x1, y1 = CROP[view]
    S = min(1.9, 990 / (x1 - x0))
    b = render(job(view, S, samples), view, temp)
    a = Image.open(ROOT / CAM["views"][view]["image"]).convert("RGB").crop(CROP[view]).resize(b.size, Image.LANCZOS)
    o = Image.new("RGB", (a.width + b.width + 8, a.height + 34), (0, 0, 0))
    o.paste(a, (0, 34))
    o.paste(b, (a.width + 8, 34))
    d = ImageDraw.Draw(o)
    d.text((10, 5), "Concept", font=font(20), fill=(235, 235, 235))
    d.text((a.width + 18, 5), "Prototype, same camera", font=font(20), fill=(235, 235, 235))
    o.save(OUT / f"compare-{view}.png", optimize=True)
    print(view, o.size)


# ------------------------------------------------------------------ own cameras (one leg)
def look(az, el, target, dist, f, size):
    """Camera at azimuth az (0 = in front, 90 = outer side of the left leg) and elevation el; size of the picture in px."""
    a, e = np.radians(az), np.radians(el)
    d = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    c, z = np.asarray(target, float) + dist * d, -d
    x = np.cross(z, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z])
    return dict(width=size[0], height=size[1], K=[[f, 0, size[0] / 2 - 0.5], [0, f, size[1] / 2 - 0.5], [0, 0, 1]], Rt=np.c_[R, -R @ c].tolist(), crop=[0, 0, *size], scale=1)


def to_px(cam, p):
    q = np.array(cam["Rt"]) @ np.r_[p, 1]
    return (cam["K"][0][0] * q[0] / q[2] + cam["K"][0][2], cam["K"][1][1] * q[1] / q[2] + cam["K"][1][2])


def centre(temp, name):
    v = np.load(temp / "hi" / f"{name}.npz")["v"]
    return (v.min(0) + v.max(0)) / 2


def tag(d, xy, at, text, colour=(225, 230, 235), left=False, size=19):
    """Label at xy with a thin line to the point 'at'."""
    f = font(size)
    w = max(d.textlength(t, font=f) for t in text.split("\n"))
    n = text.count("\n") + 1
    x, y = xy
    d.line([(x + w + 5 if left else x - 5, y + size * 0.72), at], fill=(150, 160, 170), width=1)
    d.ellipse([at[0] - 2, at[1] - 2, at[0] + 2, at[1] + 2], fill=(235, 235, 235))
    d.multiline_text((x, y), text, font=f, fill=colour, spacing=2)


def xray(samples, temp):
    W, H = 640, 1500
    I = [np.eye(4).tolist()]
    views = [("From the front and inside", -40), ("From the outer side", 90), ("From behind", 180)]
    o = Image.new("RGB", (3 * W, H + 100), (9, 11, 14))
    d = ImageDraw.Draw(o)
    P = {n: centre(temp, n) for n in ("ghost_hip_servo", "knee_servo", "ankle_servo_upper", "ankle_servo_lower", "knee_link", "ankle_rod_upper", "ankle_rod_lower", "knee_block", "ankle_cross", "shin_bone", "thigh_bone", "foot_base", "foot_riser")}
    for i, (t, az) in enumerate(views):
        cam = look(az, 4, (-54, 4, 134), 1500, 8000, (W, H))
        im = render({**cam, "legs": I, "mode": "xray", "samples": samples, "lights": LIGHTS, "floor": False, "ambient": 0.25}, f"xray{i}", temp)
        o.paste(im, (i * W, 60))
        d.text((i * W + 20, 18), t, font=font(24), fill=(235, 235, 235))
        px = lambda n, dx=0, dy=0: (lambda q: (q[0] + i * W + dx, q[1] + 60 + dy))(to_px(cam, P[n]))                 # dx, dy: to a spot that is not covered
        if i == 0:
            for n, y, s, o_ in (("ghost_hip_servo", 120, "Hip servo STS3032\n(pelvis, assumed)", (0, 0)), ("thigh_bone", 330, "Thigh bone", (-70, 0)), ("knee_servo", 420, "Knee servo\nSTS3032", (-50, -35)), ("knee_link", 690, "Knee link", (0, 0)),
                                ("ankle_servo_upper", 830, "Ankle servos\nSCS0009", (22, -8)), ("ankle_servo_lower", 830, "", (12, 40)), ("ankle_rod_lower", 1180, "Ankle rods", (0, 0))):
                tag(d, (14, y), px(n, *o_), s or "Ankle servos\nSCS0009", left=True, size=18)
        if i == 1:
            for n, y, s in (("knee_block", 700, "Knee block,\ntwo axes"), ("ankle_rod_upper", 1060, "Ankle rods"), ("ankle_cross", 1230, "Ankle cross")):
                tag(d, (W + 14, y), px(n), s, left=True, size=18)
        if i == 2:
            for n, y, s in (("shin_bone", 1010, "Shin bone"), ("foot_riser", 1300, "Foot riser"), ("foot_base", 1380, "Foot base")):
                tag(d, (2 * W + 14, y), px(n, *((25, -50) if n == "shin_bone" else (0, 0))), s, left=True, size=18)
    x = 20
    for c, s in (((158, 38, 48), "servos"), ((120, 62, 172), "hip servo, in the pelvis"), ((62, 120, 196), "bones"), ((236, 133, 48), "knee block, ankle cross"), ((236, 210, 48), "link and rods"), ((90, 172, 104), "foot riser"),
                 ((48, 156, 150), "foot base"), ((62, 178, 196), "servo clamps, lock, cap"), ((200, 205, 210), "metal")):
        d.rectangle([x, H + 70, x + 16, H + 86], fill=c)
        d.text((x + 23, H + 64), s, font=font(19), fill=(215, 220, 225))
        x += 48 + int(d.textlength(s, font=font(19)))
    o.save(OUT / "xray.png", optimize=True)
    print("xray", o.size)


# exploded view: shift of every shell on the picture (right, up, towards the camera), mm. The frame stays together in the middle
SPREAD = {"thigh_shell_outer": (78, 0, 40), "hip_well": (112, 8, 60), "hip_disc": (138, 8, 80), "thigh_slot": (125, -22, 60), "thigh_shell_inner": (-78, -8, 0), "thigh_gold": (-114, -10, 10), "thigh_gap": (-62, 24, 10), "hip_strut": (-122, 20, 20),
          "thigh_inner_black": (-66, 28, 0), "thigh_carbon_front": (-168, 0, 30), "thigh_carbon_rear": (192, 8, 0), "arch_side_out": (52, 0, -60), "arch_side_in": (-40, 0, -60), "front_plate": (-92, -18, 60), "knee_cap": (-128, -34, 80), "knee_skirt": (-62, -30, 60),
          "knee_hub_out": (62, 0, 60), "knee_disc_out": (92, 0, 80), "knee_hub_in": (-30, -6, 0), "knee_disc_in": (-50, -14, 0), "knee_drum_out": (162, 6, 40), "knee_drum_in": (172, -18, 40), "knee_barrel": (0, 0, 0), "knee_barrel_gap": (0, 0, 0), "knee_link_bar": (0, 0, 0),
          "knee_post_frame": (192, -14, 0), "knee_post_insert": (212, -14, 10), "cup_liner_out": (124, -40, 60), "cup_liner_inn": (208, -40, 40), "shin_shell": (100, -6, 0), "calf_strip": (152, -6, 0), "ankle_core": (58, -2, 0), "ankle_disc_out": (128, 0, 60), "ankle_disc_in": (-36, 2, 0),
          "ankle_column": (178, 2, 0), "toe_cap": (-96, -8, 60), "foot_strap": (-84, 8, 50), "instep_plate": (-74, 28, 40), "foot_core": (54, -8, 0), "heel_shell": (104, -10, -10), "heel_tab": (130, -6, -10), "foot_disc_out": (150, -16, 60),
          "foot_disc_in": (-44, -6, 0), "sole_welt": (0, -13, 0), "sole_outsole": (0, -24, 0)}


def exploded(samples, temp):
    W, H = 2000, 1330
    cam = look(38, 6, (-54, 4, 126), 1700, 7050, (W, H))
    R = np.array(cam["Rt"])[:3, :3]
    mv = {n: (r * R[0] - u * R[1] - t * R[2]).tolist() for n, (r, u, t) in SPREAD.items()}
    im = render({**cam, "legs": [np.eye(4).tolist()], "mode": "exploded", "samples": samples, "lights": LIGHTS, "floor": False, "move": mv, "ambient": 0.16, "backdrop": (0.035, 0.040, 0.047)}, "exploded", temp)
    d = ImageDraw.Draw(im)
    d.text((24, 18), "One leg taken apart: shells in their finish, frame and servos in signal colours", font=font(26), fill=(235, 235, 235))
    im.save(OUT / "exploded.png", optimize=True)
    print("exploded", im.size)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", nargs="*", default=["full", "side2", "back", "xray", "exploded"])
    a.add_argument("--samples", type=int, default=256)
    a.add_argument("--temp", type=pathlib.Path, default=TEMP)
    a = a.parse_args()
    for w in a.what:
        if w in CROP:
            compare(w, a.samples, a.temp)
        else:
            {"xray": xray, "exploded": exploded}[w](a.samples, a.temp)

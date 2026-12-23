"""Concept cameras for the straight leg: project world or leg points into the concept images.

    from project import project, leg_to_world
    uv = project("side2", leg_to_world("side2", "L", [[0, -8, 0]]))

Views: full, side2, back, e8001. Data and conventions: cameras.json (same folder).
Run the file itself to redraw camera-check.png.
"""
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
CAM = json.loads((HERE / "cameras.json").read_text(encoding="utf-8"))


def _hom(p):
    p = np.atleast_2d(np.asarray(p, float))
    return np.c_[p, np.ones(len(p))]


def project(view, points_world):
    """World mm (n, 3) -> pixels (n, 2). Pixel (0, 0) is the centre of the top-left pixel."""
    q = _hom(points_world) @ np.array(CAM["views"][view]["P"]).T
    return q[:, :2] / q[:, 2:]


def px_per_mm(view, points_world):
    """Local scale at each point, for lengths parallel to the image plane."""
    v = CAM["views"][view]
    P = np.array(v["P"])
    return np.array(v["K"])[0, 0] / (_hom(points_world) @ P[2])


def leg_to_world(view, side, points_leg):
    """Leg coordinates (w outer +, y front, z up) -> world mm in the concept stance. side: 'L' or 'R'; view may be 'mean'."""
    return (_hom(points_leg) @ np.array(CAM["stance"][view][side]).T)[:, :3]


def _check():
    from PIL import Image, ImageDraw
    root = HERE.parents[2]
    L, r = CAM["concept_points_leg"], CAM["disc_radius_mm"]
    wax = {k: np.array([np.cos(np.radians(a["azimuth"])) * np.cos(np.radians(a["elevation"])),
                        np.sin(np.radians(a["azimuth"])) * np.cos(np.radians(a["elevation"])),
                        np.sin(np.radians(a["elevation"]))]) for k, a in CAM["disc_axis_deg"].items()}
    A = np.array(CAM["stance"]["mean"]["R"])[:3, :3]
    t = np.linspace(0, 2 * np.pi, 73)
    crop = {"full": (350, 600, 870, 1450), "side2": (400, 600, 740, 1450), "back": (290, 600, 840, 1450), "e8001": (330, 900, 960, 1472)}
    vis = {"full": ("R+", "L-"), "side2": ("L+", "R-"), "back": ("L+", "L-", "R+", "R-"), "e8001": ("R+", "L-")}
    S = 2
    tiles = []
    for v, box in crop.items():
        im = Image.open(root / CAM["views"][v]["image"]).convert("RGB").crop(box)
        im = im.point(lambda q: min(255, int((q / 255) ** 0.65 * 290))).resize(((box[2] - box[0]) * S, (box[3] - box[1]) * S), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        pix = lambda q: [tuple((np.asarray(a) - box[:2] + 0.5) * S) for a in q]
        for tag in vis[v]:
            sd, out = tag[0], tag[1] == "+"
            for jn, rr in (("kn", (r["knee_ring1"], r["knee_ring2"])), ("an", (r["ankle_ring1"], r["ankle_ring2"])), ("hp", (r["hip_rim"],))):
                if jn == "hp" and not out:
                    continue
                c = np.array(L["hp"] if jn == "hp" else L[f"{jn}_{'out' if out else 'in'}face"])
                n = A.T @ wax[jn]
                a = np.cross(n, [0, 1.0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
                for q in rr:
                    d.line(pix(project(v, leg_to_world(v, sd, c + q * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b)))), fill=(0, 255, 0), width=2)
                x, y = pix(project(v, leg_to_world(v, sd, c)))[0]
                d.line([(x - 6, y), (x + 6, y)], fill=(255, 0, 255), width=2); d.line([(x, y - 6), (x, y + 6)], fill=(255, 0, 255), width=2)
            for k, p in L.items():
                if ("_out" in k and out or "_in" in k and not out) and "face" not in k or k == "heelbot":
                    x, y = pix(project(v, leg_to_world(v, sd, p)))[0]
                    d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(0, 220, 255), width=2)
        for sd in "RL":     # sole outlines on the floor
            for s, e in ((CAM["sole_right_leg"]["pad"], 2.4), (CAM["sole_right_leg"]["heel"], 4.0)):
                g = np.radians(CAM["sole_right_leg"]["toe_out_deg"])
                cs, sn = (np.sign(f(t)) * np.abs(f(t)) ** (2 / e) for f in (np.cos, np.sin))
                X = np.array([*s["centre"], 0]) + s["half_len"] * cs[:, None] * [np.sin(g), np.cos(g), 0] + s["half_wid"] * sn[:, None] * [np.cos(g), -np.sin(g), 0]
                d.line(pix(project(v, X * ([-1, 1, 1] if sd == "L" else [1, 1, 1]))), fill=(255, 170, 0), width=2)
        tiles.append(im)
    H = max(i.height for i in tiles)
    o = Image.new("RGB", (sum(i.width for i in tiles) + 10 * (len(tiles) - 1), H))
    x = 0
    for i in tiles:
        o.paste(i, (x, 0)); x += i.width + 10
    o.quantize(200).save(HERE / "camera-check.png", optimize=True)
    print(o.size)


if __name__ == "__main__":
    _check()

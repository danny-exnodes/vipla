"""Carbon weave for the leg: draws a 2/2 twill with a chosen tow width and compares it with the concept.
Run from the project root:  "$VIPLA_PY" "docs/R&D/leg-straight/finish_weave.py"
Writes finish_weave.png next to this file. weave(tow_mm, w_mm, h_mm, dpi, angle) can also draw decal artwork."""
import pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, zoom, rotate

NEAR = 4.79          # px/mm of the close-up concept view at the thigh (3.0 px/mm in the full view / 0.626)
BLUR = 0.64          # sigma in px, from the 10-90 % edge width of 1.65 px measured in the concept
HERE = pathlib.Path(__file__).parent
SRC = "docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001.png"


def weave(tow, w, h, dpi=600, light=62, dark=14):
    """grey image of a 2/2 twill, stripes at 45 deg; tow = width of one yarn in mm"""
    s = dpi / 25.4
    y, x = np.mgrid[:int(h * s), :int(w * s)] / s
    i, j = np.floor(x / tow).astype(int), np.floor(y / tow).astype(int)
    warp = ((i + j) % 4) < 2                       # warp yarn on top
    u, v = (x / tow) % 1, (y / tow) % 1
    across = np.where(warp, u, v)                  # rounded yarn: bright in the middle, dark at its sides
    g = np.where(warp, light, dark) * (0.55 + 0.45 * np.sin(np.pi * across))
    return g


def as_seen(g, dpi):
    k = NEAR / (dpi / 25.4)
    return gaussian_filter(zoom(gaussian_filter(g, 0.5 / k), k, order=1), BLUR)


if __name__ == "__main__":
    Z, size = 8, (40, 60)                          # enlargement, crop size in concept px
    im = np.asarray(Image.open(SRC).convert("L")).astype(float)
    tiles = [("concept, thigh front", im[1197:1257, 556:596])]
    for tow, lab in ((0.31, "Tamiya 12681, tow 0.31"), (0.6, "custom, tow 0.60"), (3.2, "real 3K cloth, tow 3.2")):
        g = as_seen(weave(tow, 14, 18), 600)
        g = g[:size[1], :size[0]]
        tiles.append((lab, g))
    W, H = size[0] * Z, size[1] * Z
    sheet = Image.new("L", (len(tiles) * (W + 12) + 12, H + 62), 255)
    d = ImageDraw.Draw(sheet)
    for n, (lab, g) in enumerate(tiles):
        t = Image.fromarray(np.clip(g * 2.2, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        x0 = 12 + n * (W + 12)
        sheet.paste(t, (x0, 34))
        d.text((x0, 8), lab, fill=0, font_size=20)
    d.line((12, H + 46, 12 + int(5 * NEAR * Z), H + 46), fill=0, width=4)
    d.text((20 + int(5 * NEAR * Z), H + 34), "5 mm on the model (at 4.79 px/mm)", fill=0, font_size=18)
    sheet.save(HERE / "finish_weave.png", optimize=True)
    print(sheet.size)

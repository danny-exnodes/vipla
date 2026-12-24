"""GET /api/concept: concept pictures with the camera that took them; GET /api/concept/<view>/image: the picture, read from where the camera file points, never copied.

A module fits if kinematics.json says in 'frame' that its world is the concept stance: P then takes its millimetres to pixels, pixel = P times (x, y, z, 1), pixel (0, 0) = centre of the first one.
Camera file: cameras.json of the module folder, else the one of the leg."""
import json
import pathlib

import numpy as np
from PIL import Image

from .server import ApiError, Reply

REPO = pathlib.Path(__file__).resolve().parents[4]
LEG = REPO / "docs/R&D/leg-straight/cameras.json"
STANCE = "concept stance"
LABELS = {"full": "Trước chéo", "side2": "Bên", "back": "Sau", "e8001": "Ảnh gốc"}


def views(model):
    """-> ({name: (picture file, P, [width, height])}, reason why there is none)"""
    if STANCE not in str((model.kin or {}).get("frame", "")):
        return {}, "Cụm này không có góc máy concept: kinematics.json không ghi hệ trục theo thế đứng của concept"
    f = next(x for x in (model.root / "cameras.json", LEG) if x.exists() or x == LEG)
    out, wrong = {}, []
    try:
        table = json.loads(f.read_text(encoding="utf-8"))["views"]
        for n, v in table.items():
            image, P = (REPO / v["image"]).resolve(), np.array(v["P"], float)
            if P.shape != (3, 4) or not np.isfinite(P).all() or not image.is_relative_to(REPO) or image.suffix.lower() != ".png" or not image.is_file():
                wrong.append(n)
                continue
            with Image.open(image) as im:
                out[n] = image, P.tolist(), list(im.size)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return {}, f"Không đọc được file góc máy {f.name}: {type(e).__name__}"
    return out, "" if out else f"Không có ảnh concept dùng được: {', '.join(wrong) or 'file góc máy trống'}"


def get_concept(app, req):
    V, why = views(app.model)
    return dict(reason=why, views=[dict(name=n, label=LABELS.get(n, n), image=f"/api/concept/{n}/image", P=P, size=size) for n, (_, P, size) in V.items()])


def get_image(app, req):
    v = views(app.model)[0].get(req.args["view"])
    if v is None:
        raise ApiError(404, "không có ảnh concept này")
    return Reply(v[0].read_bytes(), "image/png")


ROUTES = [("GET", "/api/concept", get_concept), ("GET", "/api/concept/<view>/image", get_image)]

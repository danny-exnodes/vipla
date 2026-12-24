"""Quick pictures of module folders or of the joined robot, beside the concept pictures.

    "$VIPLA_PY" view.py <folder> [more folders] [--out picture.png] [--angle 35,15] [--stance view|mean] [--no-concept]

A folder: a module folder, its out folder, a merged robot, or a folder of kit.save(). Colours come from the manifest, also those of painted areas; parts with copies 2 are drawn on both sides; stubs are left out.
Rows: full, side2, back (concept left, model right, same camera and same cut-out), then a free angle: degrees to the robot's left of straight ahead, degrees from above.
stance 'view' shifts everything to where each picture shows it (../ref/poses.json; in 'back' the arms too), 'mean' = one rigid robot."""
import argparse
import json
import os
import pathlib
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np
from PIL import Image, ImageDraw

import kit
import score

VIEWS = ("full", "side2", "back")
HEIGHT = 620                                                 # px of one panel
MORE = {"steel": (178, 184, 190), "aluminium": (190, 194, 198)}
UNKNOWN = (200, 60, 160)                                     # a colour the manifest does not give, or one nobody knows


def parts(folder):
    f = pathlib.Path(folder)
    f = f if (f / "manifest.json").exists() else f / "out"
    if not (f / "manifest.json").exists():
        sys.exit(f"no manifest.json in {folder}")
    man, out = json.loads((f / "manifest.json").read_text(encoding="utf-8")), []
    for p in man["parts"]:
        s = next((q for q in (f / "stl" / p["file"], f / p["file"]) if q.exists()), None)
        if s is None:
            print(f"  not drawn, no STL: {p['name']}")
        elif not p.get("stub"):
            arm = p["name"].startswith("a_") or "arm" in (p.get("module"), p.get("zone"))
            side = ("L", "R") if int(p.get("copies", 2 if arm else 1)) == 2 else ("C",)
            for n, c, _, v, t in score.areas(p, s):          # a painted part once per area
                out.append(dict(name=n, v=v.astype(float), t=t, rgb=kit.COLOURS.get(c, MORE.get(c, UNKNOWN)), known=c in kit.COLOURS or c in MORE, arm=arm, sides=side))
    return out


def scene(P, view, stance):
    """All triangles with both sides: vertices, triangles, part of each triangle"""
    V, T, of, n = [], [], [], 0
    for i, p in enumerate(P):
        for sd in p["sides"]:
            M = kit.pose(view, sd if p["arm"] else "C", "blade" if any(b in p["name"] for b in kit.BLADE) else "", stance) if view else np.eye(4)
            M = M @ kit.MIRROR if sd == "R" else M
            V.append(p["v"] @ M[:3, :3].T + M[:3, 3])
            T.append(p["t"] + n)
            of.append(np.full(len(p["t"]), i))
            n += len(p["v"])
    return np.concatenate(V), np.concatenate(T).astype(np.int32), np.concatenate(of)


def free_camera(V, angle):
    """Like the concept camera 'full', but round the middle of the parts at this angle"""
    a, b = np.radians(angle)
    back = np.array([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])              # from the robot to the camera; its left is x < 0
    right = np.cross([0, 0, 1.0], back)
    right /= np.linalg.norm(right)
    R, mid = np.array([right, -np.cross(back, right), -back]), (V.min(0) + V.max(0)) / 2
    return np.diag([3000.0, 3000.0, 1.0]) @ np.c_[R, -R @ (mid + 1500 * back)]


def window(P, V, margin=0.04):
    """x0, y0, x1, y1 of the parts in the picture, with a margin"""
    q = np.c_[V, np.ones(len(V))] @ P.T
    q = q[:, :2] / q[:, 2:]
    lo, hi = q.min(0), q.max(0)
    d = margin * (hi - lo).max() + 4
    return *(lo - d), *(hi + d)


def draw(P, V, T, of, rgb, box):
    """Panel of HEIGHT px, two samples per pixel each way; light from the camera's upper left"""
    k = 2 * HEIGHT / (box[3] - box[1])
    w = int(round((box[2] - box[0]) * k / 2)) * 2
    C = np.array([[k, 0, -k * box[0]], [0, k, -k * box[1]], [0, 0, 1]]) @ P
    score.W, score.H = w, 2 * HEIGHT
    ib, zb = score.raster(V, T, C)
    hit = ib >= 0
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    R = P[:, :3] / np.linalg.norm(P[2, :3])
    look = R[2]
    right = R[0] - (R[0] @ look) * look
    down = R[1] - (R[1] @ look) * look
    light = -look - 0.55 * right / np.linalg.norm(right) - 0.75 * down / np.linalg.norm(down)
    shade = 0.42 + 0.58 * np.clip(np.abs(N @ look) * 0.35 + np.clip(N @ (light / np.linalg.norm(light)), 0, 1) * 0.65, 0, 1)
    col = (np.array(rgb, float)[of] * 0.82 + 42) * shade[:, None]
    im = np.full((*ib.shape, 3), (70, 74, 82), float)
    im[hit] = col[ib[hit]]
    part = np.where(hit, of[np.maximum(ib, 0)], -1)
    edge = np.zeros(ib.shape, bool)
    for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])):
        edge[a] |= part[a] != part[b]
    im[edge] *= 0.45
    return Image.fromarray(im.clip(0, 255).astype(np.uint8)).resize((w // 2, HEIGHT), Image.LANCZOS)


def concept(view, box):
    im = np.array(Image.open(kit.ROOT / kit.REF["views"][view]["image"]).convert("RGB")).astype(float)
    im = Image.fromarray(np.minimum(255, (im / 255) ** 0.75 * 270).astype(np.uint8))
    w = int(round((box[2] - box[0]) * HEIGHT / (box[3] - box[1])))
    return im.transform((w, HEIGHT), Image.EXTENT, box, Image.BICUBIC)


def picture(P, out, angle=(35, 15), stance="view", with_concept=True):
    if not P:
        sys.exit("no parts to draw")
    rgb, rows = [p["rgb"] for p in P], []
    for v in VIEWS:
        V, T, of = scene(P, v, stance)
        M = np.array(kit.CAM["views"][v]["P"])
        box = window(M, V)
        rows.append((v, [concept(v, box)] * with_concept + [draw(M, V, T, of, rgb, box)]))
    V, T, of = scene(P, None, stance)
    M = free_camera(V, angle)
    rows.append((f"free {angle[0]:g}, {angle[1]:g}", [draw(M, V, T, of, rgb, window(M, V))]))
    blocks = []
    for name, ims in rows:
        b = Image.new("RGB", (sum(i.width for i in ims) + 4 * (len(ims) - 1), HEIGHT + 16))
        x = 0
        for i in ims:
            b.paste(i, (x, 16))
            x += i.width + 4
        ImageDraw.Draw(b).text((3, 2), name, fill=(255, 255, 255))
        blocks.append(b)
    lines = [blocks[:2], blocks[2:]]                         # two rows of two
    sheet = Image.new("RGB", (max(sum(b.width + 10 for b in r) for r in lines), 2 * (HEIGHT + 22)))
    for j, r in enumerate(lines):
        x = 0
        for b in r:
            sheet.paste(b, (x, j * (HEIGHT + 22)))
            x += b.width + 10
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{out.stem}.{os.getpid()}.tmp.png")
    sheet.save(tmp)
    os.replace(tmp, out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--out", default="")
    ap.add_argument("--angle", default="35,15")
    ap.add_argument("--stance", default="view", choices=("view", "mean"))
    ap.add_argument("--no-concept", action="store_true")
    a = ap.parse_args()
    P = [p for f in a.folders for p in parts(f)]
    if grey := sorted({p["name"] for p in P if not p["known"]}):
        print(f"  no known colour in the manifest, drawn magenta: {', '.join(grey)}")
    f = pathlib.Path(a.folders[0]).resolve()
    out = a.out or kit.UB.parents[2] / f"env/cache/upper-body/view/{f.parent.name if f.name == 'out' else f.name}.png"
    picture(P, out, tuple(map(float, a.angle.split(","))), a.stance, not a.no_concept)
    print(f"written: {out}, {len(P)} parts")

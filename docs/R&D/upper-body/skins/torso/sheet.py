"""Score and pictures of the saved torso skins beside the concept.   "$VIPLA_PY" sheet.py   writes score.json, score-*.png (concept, model, differences), sheet-*.png (concept | model)
"alone" = only the parts of this folder; "with stand-ins" = plus a plain dark core, spine rod, neck column and the finished pelvis, because the frame is not made yet."""
from build import *
import score
from PIL import Image
BOXES = {"full": (420, 170, 760, 640), "side2": (430, 170, 740, 630), "back": (400, 160, 720, 600)}


def shade(meshes, P, W, H, rest=()):
    """picture of meshes in camera P (3 x 4, picture px)"""
    V, F, C, n = [], [], [], 0
    for m, c, M in [(m, COLOURS[m.colour], np.eye(4)) for m in meshes] + list(rest):
        V.append(np.asarray(m.v, float) @ M[:3, :3].T + M[:3, 3]); F.append((m.t[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else m.t) + n); C.append(np.tile(np.array(c, float), (len(m.t), 1))); n += len(m.v)
    V, F, C = np.concatenate(V), np.concatenate(F).astype(np.int32), np.concatenate(C); old = score.W, score.H; score.W, score.H = W, H
    try: ib, _ = score.raster(V, F, P)
    finally: score.W, score.H = old
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); d = P[2, :3] / np.linalg.norm(P[2, :3]); r = P[0, :3] - d * (P[0, :3] @ d); r /= np.linalg.norm(r)
    l = -d * .6 + np.array([0, 0, .8]) - r * .4; l /= np.linalg.norm(l); h = (l - d) / np.linalg.norm(l - d); I = np.clip(C * (.30 + .62 * np.clip(N @ l, 0, 1) + .12 * np.clip(-N @ d, 0, 1))[:, None] + 90 * np.clip(N @ h, 0, 1)[:, None] ** 40, 0, 255)
    im = np.full((H, W, 3), 60.); im[ib >= 0] = I[ib[ib >= 0]]; return Image.fromarray(im.astype(np.uint8))


def beside(meshes, view, path, s=3):
    """concept | model in the camera and pose of that picture; blue-grey = the other modules of ref/outer.stl"""
    x, y, X1, Y1 = BOXES[view]; W, H = (X1 - x) * s, (Y1 - y) * s; P = np.array([[s, 0, -s * x], [0, s, -s * y], [0, 0, 1.]]) @ np.array(kit.CAM["views"][view]["P"]); Q = kit.pose(view, "C")
    rest = [(m, (120, 150, 190), kit.pose(view, "L") if m.zone == "arm" else Q) for n, m in score.standin().items() if n != "torso"] + [(m, (120, 150, 190), kit.pose(view, "R") @ kit.MIRROR) for m in score.standin().values() if m.zone == "arm"]
    c = Image.open(kit.ROOT / kit.REF["views"][view]["image"]).convert("RGB").crop(BOXES[view]).resize((W, H), 3); c = Image.fromarray((np.minimum(1, (np.asarray(c) / 255.) ** .6 * 1.05) * 255).astype("uint8"))
    o = Image.new("RGB", (2 * W, H)); o.paste(c, (0, 0)); o.paste(shade([], P, W, H, [(m, COLOURS[m.colour], Q) for m in meshes] + rest), (W, 0)); o.save(path)


if __name__ == "__main__":
    M = kit.load(HERE); d = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))["parts"]; A = both(M, {p["name"]: p["copies"] for p in d}); B = {**A, **standin()}; R = {}
    for tag, m in (("alone", A), ("with stand-ins", B)):
        for st in ("view", "mean"): print(tag); R[f"{tag}, {'picture poses' if st == 'view' else 'fixed cameras'}"] = score.run(m, zone="torso", stance=st, spots=12, out=HERE / f"score-{'alone' if tag == 'alone' else 'standins'}-{'pose' if st == 'view' else 'fixed'}.png")
    (HERE / "score.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    for v in BOXES: beside(list(B.values()), v, HERE / f"sheet-{v}.png")

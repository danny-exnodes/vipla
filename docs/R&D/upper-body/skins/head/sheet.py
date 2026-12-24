"""Pictures of the head skins: concept beside a shaded render from the same three cameras, score sheet, and free views."""
import json, pathlib, sys
import numpy as np, scipy.ndimage as nd
from PIL import Image, ImageDraw
import kit, score

CROP = {"full": (500, 20, 710, 300), "side2": (400, 20, 680, 260), "back": (470, 15, 645, 195)}


def tint(m): return np.array({"carbon": (44, 47, 54), "black": (24, 24, 27), "white": (232, 233, 235), "gunmetal": (132, 130, 126), "gold": (184, 146, 84)}.get(m.colour, kit.COLOURS[m.colour]), float)


def shade(meshes, P, size, eye):
    """Two lights, highlight and a dark rim in the gaps (from the depth picture)."""
    score._C.get("f") or score.draw(list(meshes)[:1], "back", "view"); w, h = size
    V = np.concatenate([m.v for m in meshes]).astype(float); n = np.cumsum([0] + [len(m.v) for m in meshes]); F = np.concatenate([m.t + k for m, k in zip(meshes, n)]).astype(np.int32); of = np.repeat(np.arange(len(meshes)), [len(m.t) for m in meshes])
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V); [np.add.at(vn, F[:, i], N) for i in range(3)]; N = vn[F].sum(1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    ib, zb = score._C["f"](V, F, P, 0, 0, w, h); hit = ib >= 0; ib = np.maximum(ib, 0); q = N[ib]; c = V[F].mean(1)[ib]; d = eye - c; d /= np.linalg.norm(d, axis=-1)[..., None]
    f = d[h // 2, w // 2]; r = np.cross(f, [0, 0, 1.0]) * -1; r /= np.linalg.norm(r); L = f * .55 + np.array([0, 0, .9]) - r * .5; L /= np.linalg.norm(L); H = L + d; H /= np.linalg.norm(H, axis=-1)[..., None]
    a = .30 + .62 * np.clip(q @ L, 0, 1) + .12 * np.clip((q * d).sum(-1), 0, 1); s = np.clip((q * H).sum(-1), 0, 1) ** 40; z = np.where(hit, 1 / np.maximum(zb, 1e-9), 0); zf = np.where(hit, z, z.max()); ao = np.clip((zf - nd.gaussian_filter(zf, 6)) / 2.2, 0, .55)
    col = np.stack([tint(m) for m in meshes])[of[ib]] * (a * (1 - ao))[..., None] + 90 * (s * (1 - ao))[..., None]; return np.where(hit[..., None], np.clip(col, 0, 255), 14).astype(np.uint8)


def picture(meshes, v, k=4):
    x0, y0, x1, y1 = CROP[v]; P = np.array(kit.CAM["views"][v]["P"]) @ kit.pose(v); A = np.array([[k, 0, -k * x0], [0, k, -k * y0], [0, 0, 1.0]]); eye = kit.ray(v, [[0, 0]])[0]; s = (k * (x1 - x0), k * (y1 - y0))
    im = Image.open(kit.ROOT / kit.REF["views"][v]["image"]).convert("RGB").crop((x0, y0, x1, y1)).resize(s, 3); return np.concatenate([np.array(im), shade(meshes, A @ P, s, eye)], 1)


def free(meshes, az, el, size=(620, 620), k=9.0, c=(0, 11, 432)):
    """Free view: az 0 = from the front, 90 = from the robot's left, el up."""
    a, e = np.radians(az), np.radians(el); f = np.array([-np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); D = 900.0; eye = np.array(c) + f * D; r = np.cross(f, [0, 0, 1.0]) * -1; r /= np.linalg.norm(r); u = np.cross(f, r) ; u *= np.sign(u[2])
    R = np.stack([r, -u, -f]); Kc = np.array([[k * D, 0, size[0] / 2], [0, k * D, size[1] / 2], [0, 0, 1.0]]); return shade(meshes, Kc @ np.c_[R, -R @ eye], size, eye)


def frame():
    """What the head builder has so far: dark parts that show through the openings."""
    f = score.UB / "head/out/manifest.json"; o = {}
    for p in json.loads(f.read_text(encoding="utf-8"))["parts"] if f.exists() else []:
        if not p.get("stub"): o["frame:" + p["name"]] = kit.Mesh(*kit.read_stl(f.parent / "stl" / p["file"]), name=p["name"], colour="black", zone="head", ref="neck", link="", cover="")
    return o


def armour(M, stance="view"):
    """Score of the armour alone: pixels where the picture shows the neck do not count (below z 404.5 they belong to the torso)."""
    keep = dict(score._C); n = [kit.PARTS[i]["index"] for i in ("neck", "neck_hose")]
    for v in score.VIEWS: score._C[v] = np.where(np.isin(score.ref(v), n), 255, score.ref(v))
    r = score.run({k: m for k, m in M.items() if m.link != "neck"}, "head", stance=stance); [score._C.update({v: keep[v]}) for v in score.VIEWS if v in keep]; return r


def sheet(M, O):
    O = pathlib.Path(O); L = [*M.values(), *frame().values()]
    for v in CROP: Image.fromarray(picture(L, v)).save(O / f"look-{v}.png")
    Image.fromarray(np.concatenate([np.concatenate([free(L, a, e) for a, e in r], 1) for r in (((0, 0), (90, 0), (-90, 0)), ((-35, 12), (145, 12), (180, 8)))])).save(O / "look-free.png")
    r = {s: score.run(M, "head", stance=s, out=str(O / "score.png") if s == "view" else None, quiet=True) for s in ("view", "mean")}; r["armour_only"] = {q: armour(M, q) for q in ("view", "mean")}; r["with_frame"] = score.run({**M, **frame()}, "head", quiet=True)
    print("with the frame of head/out:", {v: (round(o["sil"] * 100, 1), round(o["colour"] * 100, 1)) for v, o in r["with_frame"]["views"].items()}); (O / "score.json").write_text(json.dumps(r, indent=1), encoding="utf-8"); return r

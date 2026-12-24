"""Score the pelvis zone against the concept (copy of the idea of build/score.py, for whole pictures: full, side2, back).

    "$VIPLA_PY" score_pelvis.py <folder with manifest.json> [--stance view|mean] [--leg <folder>] [--drop thigh_inner_black hip_strut] [--out sheet.png] [--json r.json]
    import score_pelvis as sp; r = sp.run(meshes, out="C:/.../p.png")            # meshes from kit.build() / kit.load()

Each mesh needs: colour (a class), link ('pelvis' or anything else = moves with the leg), ref (id in pelvis-ref.json, optional; the name is tried too).
A mesh with all x < 1 is also drawn mirrored on the right. The frozen leg is drawn too; a leg part whose name is in your folder is replaced by yours.
stance 'view': parts with link 'pelvis' stand 11.6 mm to the robot's right and 2.1 mm lower in 'full' (fit-yaw.json); 'mean': no correction.
Counted: pixels of the pelvis map, plus your parts drawn over background or over the leg. Not counted: 255 (forearm, hand, blade, abdomen) and
pixels where the frozen leg hides the zone (listed as leg_covers_mm2)."""
import argparse, json, pathlib, sys
import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from skimage.measure import label
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "build")]
import kit, score
from kit import CAM, CLASSES, ROOT
from locate import SHIFT
REF = json.load(open(HERE / "pelvis-ref.json", encoding="utf-8"))
IDS = {p["id"]: p["index"] for p in REF["parts"]}; NAME = {v: k for k, v in IDS.items()}
VIEWS = {"full": ("full_L", "full_R"), "side2": ("side2", "side2_far"), "back": ("back_L", "back_R")}
MIR = np.diag([-1.0, 1, 1, 1])
S_ = {"full": 2.85, "side2": 2.92, "back": 2.93}               # px per mm in the middle of the zone
LEG = HERE.parent / "build/out/stl"
H, W = 1472, 1104

def _draw(ms, M, box):
    x0, y0, x1, y1 = box
    V = np.concatenate([np.asarray(m.v, float) for m in ms]); o = np.cumsum([0] + [len(m.v) for m in ms])
    T = np.concatenate([m.t + k for m, k in zip(ms, o)]).astype(np.int32); of = np.repeat(np.arange(len(ms)), [len(m.t) for m in ms])
    ib, zb = score._raster(V, T, M, x0, y0, x1 - x0, y1 - y0)
    return np.where(ib >= 0, of[ib], -1), zb

def render(meshes, leg, view, stance, box):
    """-> class, label (part index, 1000+ own unknown, 2000 = frozen leg)"""
    P = np.array(CAM["views"][view]["P"]); T = np.eye(4)
    if view == "full" and stance == "view": T[:3, 3] = SHIFT
    pel, oth = [m for m in meshes if m.link == "pelvis"], [m for m in meshes if m.link != "pelvis"]
    half = lambda L: [m for m in L if m.v[:, 0].max() <= 1.0]
    jobs = [(pel, P @ T, 0), (half(pel), P @ T @ MIR, 0)]
    for k in VIEWS[view]:                                       # kit.camera takes left-leg coordinates and holds the mirror for the right leg
        M = kit.camera(k, stance)[0]
        jobs += [(oth if k == VIEWS[view][0] else half(oth), M, 0), (leg, M, 1)]
    h, w = box[3] - box[1], box[2] - box[0]
    zb = np.zeros((h, w)); cls = np.zeros((h, w), int); lab = np.zeros((h, w), int)
    num = {m.name: 1000 + i for i, m in enumerate(meshes)}
    for ms, M, is_leg in jobs:
        if not ms: continue
        k, z = _draw(ms, M, box); g = (k >= 0) & (z > zb)
        c = np.array([CLASSES.index(m.colour) for m in ms]); l = np.array([2000 if is_leg else IDS.get(m.ref or m.name, IDS.get(m.name, num[m.name])) for m in ms])
        zb[g], cls[g], lab[g] = z[g], c[k[g]], l[k[g]]
    return cls, lab

def one(meshes, leg, view, stance):
    x0, y0, x1, y1 = box = REF["window"][view]; s = S_[view]
    R, C = (np.array(Image.open(HERE / f"{n}-{view}.png")).astype(int)[y0:y1, x0:x1] for n in ("part", "class"))
    cls, lab = render(meshes, leg, view, stance, box)
    mine, isleg = (lab > 0) & (lab != 2000), lab == 2000
    own = (R > 0) & (R < 200)
    area = (own & ~isleg) | (mine & ((R == 0) | (R == 200)))
    q, c = np.where(C == 255, 0, C), cls
    co = score.COARSE; a, b = (q > 0) & area, (c > 0) & area
    r = dict(area_mm2=round(area.sum() / s ** 2, 1), sil=round(float((a & b).sum() / max(1, (a | b).sum())), 4), colour=round(float((q == c)[area].mean()) if area.any() else 0, 4),
             dark=round(float((co[q] == co[c])[area].mean()) if area.any() else 0, 4), leg_covers_mm2=round((own & isleg).sum() / s ** 2, 1))
    r["part_iou"] = {}
    for i in np.unique(R[own]):
        A, B = (R == i) & area, (lab == i) & area; r["part_iou"][NAME[i]] = [round(A.sum() / s ** 2, 1), round(float((A & B).sum() / max(1, (A | B).sum())), 3)]
    e1, e2 = (score.edges(k, area)[0] for k in (q, np.where(area, c, 0)))
    if len(e1) and len(e2):
        d = np.minimum(np.r_[cKDTree(e2).query(e1)[0], cKDTree(e1).query(e2)[0]] / s, 10); r["border_mm"] = [round(float(d.mean()), 2), round(float(np.percentile(d, 95)), 2)]
    bad = nd.binary_opening(area & (q != c), np.ones((3, 3))); L = label(np.where(bad, R * 5000 + lab + 1, 0), background=0, connectivity=1); sp = []
    nm = lambda i: "nothing" if i == 0 else "leg" if i in (200, 2000) else NAME[i] if i in NAME else meshes[i - 1000].name
    for j, sl in enumerate(nd.find_objects(L), 1):
        g = L[sl] == j
        if g.sum() / s ** 2 > 2:
            cy, cx = nd.center_of_mass(g); sp.append(dict(view=view, px=[round(cx + sl[1].start + x0), round(cy + sl[0].start + y0)], mm2=round(float(g.sum() / s ** 2), 1), want=nm(int(R[sl][g][0])).replace("nothing", "background"), got=nm(int(lab[sl][g][0]))))
    im = np.array(Image.open(ROOT / CAM["views"][view]["image"]).convert("RGB"))[y0:y1, x0:x1] / 255.; im = (np.minimum(1, im ** .55 * 1.1) * 255).astype(np.uint8)
    col = score.RGB; d = np.repeat((col[q].mean(2) * .6 + 40)[..., None], 3, 2); d[~area] *= .45
    d[area & (q > 0) & (c > 0) & (q != c)] = (255, 150, 20); d[area & (q > 0) & (c == 0)] = (225, 30, 40); d[area & (q == 0) & (c > 0)] = (40, 90, 255)
    rd = col[c].astype(float); e = np.zeros(lab.shape, bool); e[1:] |= lab[1:] != lab[:-1]; e[:, 1:] |= lab[:, 1:] != lab[:, :-1]; rd[e] = rd[e] * .5
    return r, sp, np.concatenate([im, rd.astype(np.uint8), d.astype(np.uint8)], 1)

def run(src, stance="view", leg=LEG, drop=(), out=None, quiet=False, views=tuple(VIEWS)):
    src = src if isinstance(src, dict) else kit.load(src); ms = list(src.values())
    lg = [m for n, m in (leg if isinstance(leg, dict) else kit.load(leg)).items() if n not in src and n not in drop and m.v[:, 2].max() > 150]
    res = dict(stance=stance, views={}, spots=[]); pics = []
    for v in views:
        r, sp, p = one(ms, lg, v, stance); res["views"][v] = r; res["spots"] += sp; pics.append(p)
    res["mean"] = {k: round(float(np.mean([r[k] for r in res["views"].values()])), 4) for k in ("sil", "colour", "dark")}
    res["spots"] = sorted(res["spots"], key=lambda q: -q["mm2"])[:15]
    if out:
        S = 2; o = Image.new("RGB", (max(p.shape[1] for p in pics) * S, sum(p.shape[0] * S + 16 for p in pics)))
        y = 0
        for v, p in zip(views, pics):
            r = res["views"][v]; ImageDraw.Draw(o).text((4, y + 2), f"{v}  sil {r['sil']*100:.1f}  colour {r['colour']*100:.1f}  dark {r['dark']*100:.1f} | concept, built, errors: orange wrong colour, red missing, blue sticks out", fill=(255, 255, 255))
            o.paste(Image.fromarray(p).resize((p.shape[1] * S, p.shape[0] * S), 0), (0, y + 16)); y += p.shape[0] * S + 16
        o.save(out)
    if not quiet:
        for v, r in [*res["views"].items(), ("MEAN", res["mean"])]: print(f"{v:6s} sil {r['sil']*100:5.1f}  colour {r['colour']*100:5.1f}  dark {r['dark']*100:5.1f}", {k: r[k] for k in ("border_mm", "leg_covers_mm2", "area_mm2") if k in r})
        for q in res["spots"][:10]: print("   wrong", q)
    return res

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("folder"); a.add_argument("--stance", default="view", choices=("view", "mean")); a.add_argument("--leg", default=str(LEG))
    a.add_argument("--drop", nargs="*", default=[]); a.add_argument("--out"); a.add_argument("--json"); a = a.parse_args()
    r = run(a.folder, a.stance, a.leg, a.drop, a.out)
    if a.json: json.dump(r, open(a.json, "w"), indent=1)

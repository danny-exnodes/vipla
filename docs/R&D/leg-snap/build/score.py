"""Compare built parts with the concept images through the calibrated cameras.

    "$VIPLA_PY" score.py <folder with manifest.json> [--zone knee] [--views full_R side2] [--stance view|mean] [--out sheet.png] [--big] [--json out.json]
    import score; r = score.run(meshes, zone="knee", out="C:/.../knee.png")          # meshes from kit.build(), or a folder

Measures, per view instance (px and mm are measured in the image, 1 px = 0.33-0.37 mm):
  sil     IoU of the outline area (leg against background)
  colour  share of the visible zone area that has the right colour class; dark = the same with carbon/mesh/black merged and gunmetal/light merged
  outline, border, seam   distance in mm, mean / 95th percentile, both directions, capped at 10 mm:
          outline = leg against background, border = change of colour, seam = split between two parts of the same colour
Zone score: every other zone is taken as perfect. A zone part drawn over a pixel of another zone is an error only if it stands higher in the
painter's order of parts-ref.json and lies on the near half of the leg; otherwise it is hidden there. Pixels marked 255 (hand, pelvis, ...) never count."""
import argparse
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numba as nb
import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
from skimage.measure import label

import kit
from kit import BOX, CLASSES, COLOURS, HERE, PARTS, REF, ROOT, VIEWS, ZONES, camera, pt, px_mm

CAP = 10.0
H, W = 1472, 1104
P_CLS = np.array([0] + [CLASSES.index(p["colour"]) for p in REF["parts"]])
P_ZONE = np.array([0] + [ZONES.index(p["zone"]) + 1 for p in REF["parts"]])
P_NAME = [""] + [p["id"] for p in REF["parts"]]
COARSE = np.array([0, 1, 2, 2, 2, 3, 3, 4])                  # white | dark | metal | gold
RGB = np.array([(70, 74, 82)] + [COLOURS[c] for c in CLASSES[1:]], np.uint8)
DEFAULT = {"thigh": list(VIEWS), None: list(VIEWS)[:6]}       # the close-up shows the same camera as full: used for the thigh only
APART = ("side2_far",)                                       # listed, but left out of MEAN: this view contradicts the other five by 1-3.5 mm (README)
WEIGHT = {"full_R": 1.2, "full_L": 1.2, "side2": 1.0, "back_L": 0.8, "back_R": 0.8}            # votes for paint(): full wins, then side2, then back


@nb.njit(nogil=True, cache=True, fastmath=True)
def _raster(V, T, M, x0, y0, w, h):
    """z-buffer over the window; returns per pixel the index of the nearest triangle (-1 = none) and 1 / depth."""
    n = len(V)
    q = np.empty((n, 3))
    for i in range(n):
        x, y, z = V[i, 0], V[i, 1], V[i, 2]
        d = 1.0 / (M[2, 0] * x + M[2, 1] * y + M[2, 2] * z + M[2, 3])
        q[i, 0] = (M[0, 0] * x + M[0, 1] * y + M[0, 2] * z + M[0, 3]) * d - x0
        q[i, 1] = (M[1, 0] * x + M[1, 1] * y + M[1, 2] * z + M[1, 3]) * d - y0
        q[i, 2] = d
    zb = np.zeros((h, w))
    ib = np.full((h, w), -1, np.int32)
    for t in range(len(T)):
        a, b, c = T[t, 0], T[t, 1], T[t, 2]
        ax, ay, bx, by, cx, cy = q[a, 0], q[a, 1], q[b, 0], q[b, 1], q[c, 0], q[c, 1]
        u0, u1 = max(0, int(np.ceil(min(ax, bx, cx)))), min(w - 1, int(np.floor(max(ax, bx, cx))))
        if u0 > u1:
            continue
        v0, v1 = max(0, int(np.ceil(min(ay, by, cy)))), min(h - 1, int(np.floor(max(ay, by, cy))))
        if v0 > v1:
            continue
        ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(ar) < 1e-12:
            continue
        ia = 1.0 / ar
        for v in range(v0, v1 + 1):
            for u in range(u0, u1 + 1):
                l0 = ((bx - u) * (cy - v) - (by - v) * (cx - u)) * ia
                l1 = ((cx - u) * (ay - v) - (cy - v) * (ax - u)) * ia
                l2 = 1.0 - l0 - l1
                if l0 >= -1e-6 and l1 >= -1e-6 and l2 >= -1e-6:
                    d = l0 * q[a, 2] + l1 * q[b, 2] + l2 * q[c, 2]
                    if d > zb[v, u]:
                        zb[v, u] = d
                        ib[v, u] = t
    return ib, zb


_REFS = {}


def reference(view):
    if view not in _REFS:
        L = np.array(Image.open(HERE / f"ref/part-{view}.png")).astype(np.int32)
        im = np.array(Image.open(ROOT / REF["views"][view]["image"]).convert("RGB")).astype(float)
        _REFS[view] = L, np.minimum(255, (im / 255) ** 0.55 * 290).astype(np.uint8)
    return _REFS[view]


def window(view, zone, pad=40):
    """Crop (x0, y0, x1, y1) around the zone in a view, or None if the zone is not visible there."""
    L, _ = reference(view)
    m = (L > 0) & (L < 255)
    if zone:
        m &= P_ZONE[np.where(L < 255, L, 0)] == ZONES.index(zone) + 1
    if m.sum() < 150:
        return None
    y, x = np.nonzero(m)
    return max(0, x.min() - pad), max(0, y.min() - pad), min(W, x.max() + 1 + pad), min(H, y.max() + 1 + pad)


class Scene:
    """All meshes in one array."""
    def __init__(s, meshes):
        M = list(meshes.values())
        if not M:
            raise ValueError("no parts to score")
        o = np.cumsum([0] + [len(m.v) for m in M])
        s.V = np.concatenate([m.v for m in M]).astype(np.float64)
        s.T = np.concatenate([m.t + k for m, k in zip(M, o)]).astype(np.int32)
        s.of = np.repeat(np.arange(len(M)), [len(m.t) for m in M])
        s.cls = np.array([CLASSES.index(m.colour) for m in M])
        s.zone = np.array([ZONES.index(m.zone) + 1 for m in M])
        s.ref = np.array([PARTS[m.ref]["index"] if m.ref else 0 for m in M])
        s.names = [m.name for m in M]


def edges(A, ok):
    """Pixel pairs with different labels. Returns points (n, 2) x, y and the two labels; ok: per-pixel mask, both sides must be true."""
    P, La, Lb = [], [], []
    for ax in (0, 1):
        a, b = (A[:-1], A[1:]) if ax == 0 else (A[:, :-1], A[:, 1:])
        k = (ok[:-1] & ok[1:]) if ax == 0 else (ok[:, :-1] & ok[:, 1:])
        y, x = np.nonzero((a != b) & k)
        P.append(np.c_[x + 0.5 * (ax == 1), y + 0.5 * (ax == 0)])
        La.append(np.c_[y, x])
        Lb.append(np.c_[y + (ax == 0), x + (ax == 1)])
    return np.concatenate(P), np.concatenate(La), np.concatenate(Lb)


def _kinds(cls, part, touch, ok):
    """Edge points split in outline / border / seam. touch: pixels that belong to the zone under test."""
    p, a, b = edges(cls * 4096 + part, ok)
    g = lambda q, i: q[i[:, 0], i[:, 1]]
    ca, cb, t = g(cls, a), g(cls, b), g(touch, a) | g(touch, b)
    return {"outline": p[t & ((ca == 0) != (cb == 0))], "border": p[t & (ca != cb) & (ca > 0) & (cb > 0)], "seam": p[t & (ca == cb) & (ca > 0)]}


def one(sc, view, zone, stance, win=None):
    """Score one view instance; returns the numbers and the images needed for the sheet."""
    win = win or window(view, zone)
    if win is None:
        return None
    x0, y0, x1, y1 = map(int, win)
    M, _ = camera(view, stance)
    ib, zb = _raster(sc.V, sc.T, M, x0, y0, x1 - x0, y1 - y0)
    R, I = (q[y0:y1, x0:x1] for q in reference(view))
    hit = ib >= 0
    k = np.where(hit, sc.of[ib], 0)
    r_cls, r_part, r_zone = (np.where(hit, q[k], 0) for q in (sc.cls, sc.ref, sc.zone))
    r_lab = np.where(hit & (r_part == 0), 1000 + k, r_part)
    ign, Q = R == 255, np.where(R == 255, 0, R)
    q_cls, q_zone = P_CLS[Q], P_ZONE[Q]
    if zone:
        z = ZONES.index(zone) + 1
        other = (Q > 0) & (q_zone != z)
        keep = (r_zone == z) & (~other | (r_part > Q))       # a zone part above the reference part in painter's order: spill ...
        y, x = np.nonzero(keep & other)                      # ... unless it is the far wall seen through an opening: the other zone hides that
        if len(y):
            d = 1 / zb[y, x]
            q = np.linalg.solve(M[:, :3], np.c_[(x + x0) * d, (y + y0) * d, d].T - M[:, 3:]).T
            e = kit.near_half(view, 0, c=(0.0, -14.0), stance=stance)
            keep[y, x] = kit.ev(e, q) < 0
        own = (Q > 0) & ~other
        C_cls = np.where(keep | own, r_cls, np.where(other, q_cls, 0))
        C_lab = np.where(keep | own, r_lab, np.where(other, Q, 0))
        area = (own | keep) & ~ign
    else:
        C_cls, C_lab, area = r_cls, r_lab, ((Q > 0) | hit) & ~ign
        own = Q > 0
    centre = pt(BOX[zone][0], np.mean(BOX[zone][1:], 0)) if zone else kit.F_knee[:3, 3]
    s = px_mm(view, centre, stance)
    iou = lambda a, b: float((a & b).sum()) / max(1, int((a | b).sum()))
    a_ref, a_ren = (Q > 0) & area, (C_cls > 0) & area
    out = dict(px_per_mm=round(s, 3), area_mm2=round(float((own & ~ign).sum()) / s ** 2, 1), sil=iou(a_ref, a_ren),
               colour=float((q_cls == C_cls)[area].mean()), dark=float((COARSE[q_cls] == COARSE[C_cls])[area].mean()))
    cnt = {"class": {}, "part": {}}                          # intersections and unions in mm2, for pooling over the views
    for c in range(1, 8):
        a, b = (q_cls == c) & area, (C_cls == c) & area
        if a.any() or b.any():
            cnt["class"][CLASSES[c]] = [float((a & b).sum()) / s ** 2, float((a | b).sum()) / s ** 2]
    for p in np.unique(Q[area]):
        if p and (not zone or P_ZONE[p] == z):
            a, b = (Q == p) & area, (C_lab == p) & area
            cnt["part"][P_NAME[p]] = [float((a & b).sum()) / s ** 2, float((a | b).sum()) / s ** 2]
    # borders
    e_ref = _kinds(q_cls, Q, own & ~ign, ~ign)
    touch = own | (keep if zone else hit)
    e_ren = _kinds(C_cls, C_lab, touch & ~ign, ~ign)
    e_all = _kinds(C_cls, C_lab, touch, np.ones_like(ign))   # also what the render shows inside the ignored area: valid targets
    d_ign = nd.distance_transform_edt(~ign) if ign.any() else np.full(ign.shape, 1e9)
    dist = {}
    for n in ("outline", "border", "seam"):
        a, b, t = e_ref[n], e_ren[n], e_all[n]
        d1 = (cKDTree(t).query(a)[0] if len(t) else np.full(len(a), 1e9)) if len(a) else np.zeros(0)
        d2 = (cKDTree(a).query(b)[0] if len(a) else np.full(len(b), 1e9)) if len(b) else np.zeros(0)
        if len(b):                                           # the true edge may lie under the hand or pelvis: unknown, not an error
            d2 = d2[d2 <= d_ign[np.rint(b[:, 1]).astype(int).clip(0, len(ign) - 1), np.rint(b[:, 0]).astype(int).clip(0, ign.shape[1] - 1)]]
        d = np.minimum(np.r_[d1, d2] / s, CAP)
        dist[n] = d
        out[n] = [round(float(d.mean()), 3), round(float(np.percentile(d, 95)), 3)] if len(d) else None
    # largest wrong areas
    bad = area & (q_cls != C_cls)
    bad = nd.binary_opening(bad, np.ones((3, 3)))
    L = label(np.where(bad, Q * 5000 + C_lab + 1, 0), background=0, connectivity=1)          # one spot = one (wanted, got) pair
    spots = []
    for j, sl in enumerate(nd.find_objects(L), 1):
        g = L[sl] == j
        if g.sum() / s ** 2 >= 1.0:
            cy, cx = nd.center_of_mass(g)
            a, b = int(Q[sl][g][0]), int(C_lab[sl][g][0])
            nm = "nothing" if b == 0 else sc.names[b - 1000] if b >= 1000 else P_NAME[b]
            spots.append(dict(view=view, px=[round(float(cx + sl[1].start + x0), 1), round(float(cy + sl[0].start + y0), 1)], mm2=round(float(g.sum()) / s ** 2, 1),
                              want=P_NAME[a] or "background", got=nm))
    img = dict(I=I, touch=touch, ib=ib, q_cls=q_cls, Q=Q, C_cls=C_cls, C_lab=C_lab, ign=ign, area=area, r_cls=r_cls, s=s)
    return dict(view=view, out=out, cnt=cnt, dist=dist, spots=spots, img=img)


# ------------------------------------------------------------------ pictures
def _shade(sc, r):
    ib, c = r["img"]["ib"], r["img"]["r_cls"]
    im = RGB[0][None, None] * np.ones((*ib.shape, 1), float)
    m = ib >= 0
    t = sc.T[ib[m]]
    a, b, d = sc.V[t[:, 0]], sc.V[t[:, 1]], sc.V[t[:, 2]]
    n = np.cross(b - a, d - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    M = camera(r["view"])[0]
    f = kit._unit(M[2, :3])
    n *= -np.sign(n @ f)[:, None]
    l = kit._unit(-f + np.array([0, 0, 0.9]) + 0.5 * np.cross(f, [0, 0, 1]))
    k = 0.42 + 0.58 * np.clip(n @ l, 0, 1)
    col = RGB[c[m]].astype(float)
    im[m] = np.minimum(255, col * k[:, None] + 60 * np.clip(n @ l, 0, 1)[:, None] ** 12 + 10)
    return im.astype(np.uint8)


def _lines(L, S):
    """Mask of label changes at S times the size, one line pixel wide."""
    h, w = int(L.shape[0] * S), int(L.shape[1] * S)
    y, x = (np.minimum((np.arange(n) / S).astype(int), k - 1) for n, k in ((h, L.shape[0]), (w, L.shape[1])))
    q = L[np.ix_(y, x)]
    e = np.zeros((h, w), bool)
    e[1:] |= q[1:] != q[:-1]
    e[:, 1:] |= q[:, 1:] != q[:, :-1]
    return e


def panels(sc, r, S, title):
    g = r["img"]
    h, w = g["ib"].shape
    size = (int(w * S), int(h * S))
    up = lambda a, m=Image.LANCZOS: np.array(Image.fromarray(a).resize(size, m))
    ref_l = _lines(np.where(g["ign"], 99, g["q_cls"]), S)
    ren_l = _lines(g["C_cls"] * 4096 + g["C_lab"], S) & up(nd.binary_dilation(g["touch"]).astype(np.uint8), Image.NEAREST).astype(bool)
    a = up(g["I"])
    a[ref_l & ~ren_l] = (0, 210, 230)
    a[ren_l] = (255, 50, 50)
    b = up(_shade(sc, r))
    b[ref_l] = (0, 210, 230)
    lum = np.array([90, 225, 120, 130, 100, 165, 195, 190])[g["q_cls"]]
    d = np.repeat(lum[..., None], 3, 2).astype(np.uint8)
    d[~g["area"]] = d[~g["area"]] // 2 + 20
    A, q, c = g["area"], g["q_cls"], g["C_cls"]
    d[A & (q == c) & (g["Q"] != g["C_lab"])] = (185, 160, 215)     # right colour, other part
    d[A & (q > 0) & (c > 0) & (q != c)] = (255, 150, 20)            # wrong colour
    d[A & (q > 0) & (c == 0)] = (225, 30, 40)                        # missing
    d[A & (q == 0) & (c > 0)] = (40, 90, 255)                        # sticks out
    d[g["ign"]] = (40, 20, 34)
    d = up(d, Image.NEAREST)
    im = Image.fromarray(np.concatenate([a, b, d], 1))
    o = Image.new("RGB", (im.width, im.height + 15), (0, 0, 0))
    o.paste(im, (0, 15))
    ImageDraw.Draw(o).text((3, 2), title, fill=(255, 255, 255))
    return o


def _title(r):
    o = r["out"]
    f = lambda n: "-" if o[n] is None else f"{o[n][0]:.2f}/{o[n][1]:.1f}"
    return f"{r['view']}  sil {o['sil'] * 100:.1f}  colour {o['colour'] * 100:.1f}  outline {f('outline')}  border {f('border')}  seam {f('seam')} mm"


def sheet(sc, rs, path, limit=1960):
    """One picture of at most about 2000 x 2000: per view the concept with borders (red = built, cyan = concept), the render, the error map."""
    for S in (6, 5, 4, 3.5, 3, 2.5, 2, 1.75, 1.5, 1.25, 1, 0.8, 0.65, 0.5):
        x = y = hh = 0
        pos = []
        for r in rs:
            h, w = r["img"]["ib"].shape
            k = S * (0.63 if r["view"].startswith("close") else 1)
            w, h = 3 * int(w * k), int(h * k) + 15
            if x and x + w > limit:
                x, y, hh = 0, y + hh + 6, 0
            pos.append((x, y, k))
            x, hh = x + w + 8, max(hh, h)
        if max(p[0] + 3 * int(r["img"]["ib"].shape[1] * p[2]) for p, r in zip(pos, rs)) <= limit and y + hh <= limit:
            break
    P = [panels(sc, r, p[2], _title(r)) for r, p in zip(rs, pos)]
    o = Image.new("RGB", (max(p[0] + i.width for p, i in zip(pos, P)), max(p[1] + i.height for p, i in zip(pos, P)) + 16), (12, 12, 14))
    for p, i in zip(pos, P):
        o.paste(i, p[:2])
    ImageDraw.Draw(o).text((4, o.height - 13), "left: red = built, cyan = concept | right: orange wrong colour, red missing, blue sticks out, violet right colour but other part, dark = not counted", fill=(200, 200, 200))
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    o.save(path)


# ------------------------------------------------------------------ painting a surface with the concept's part split
def paint(src, weights=None, stance="view", spread=4, reach=3.0):
    """Colour a closed guide surface (one Mesh or a dict) with the concept: every triangle gets the part that most views show there.
    Returns {part id: Mesh}: open patches for run(patches, zone), which tells how well this surface can score at best, and for rim().
    Keep the patches of the other zones when scoring (without them one looks through the holes at the far wall). Let the surface
    reach a little into the neighbouring zones, so that the border of your zone is found too."""
    import scipy.sparse as sp
    m = list(src.values()) if isinstance(src, dict) else [src]
    sc = Scene({i: q for i, q in enumerate(m)})
    n, V = len(sc.T), np.zeros((len(sc.T), len(P_CLS)), np.float32)
    for v, w in (weights or WEIGHT).items():
        g = one(sc, v, None, stance, (0, 0, W, H))["img"]
        k = (g["ib"] >= 0) & (g["Q"] > 0)
        np.add.at(V, (g["ib"][k], g["Q"][k]), w)
    A = sp.csr_matrix((np.ones(3 * n, np.float32), (sc.T.ravel(), np.repeat(np.arange(n), 3))), shape=(len(sc.V), n))
    use = np.nonzero(V.any(0))[0]
    S = V[:, use]
    for _ in range(spread):
        S = S + (A.T @ (A @ S)) / 36
    best, got = use[S.argmax(1)], S.max(1) > 0
    c = sc.V[sc.T].mean(1)
    d, i = cKDTree(c[got]).query(c[~got])
    best[~got] = np.where(d < reach, best[got][i], 0)
    out = {}
    for p in np.unique(best):
        q = REF["parts"][p - 1] if p else dict(id="none", colour="black", zone="thigh")
        u, t = np.unique(sc.T[best == p], return_inverse=True)
        out[q["id"]] = kit.Mesh(sc.V[u], t.reshape(-1, 3), 1, name=q["id"], colour=q["colour"], zone=q["zone"], link="", ref=q["id"] if p else "")
    return out


def rim(patch, smooth=0.8, min_len=4.0, step=0.5):
    """Outlines of a painted patch as ordered 3D points in world, longest first: [(n, 3), ...]. smooth: Gauss along the outline in mm.
    Feed them to wrap(), prism(), or use loc(F, points) to read heights and angles."""
    e = np.sort(patch.t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1)
    e, k = np.unique(e, axis=0, return_counts=True)
    N = {}
    for a, b in e[k == 1]:
        N.setdefault(a, []).append(b)
        N.setdefault(b, []).append(a)
    out = []
    while N:
        a = next(iter(N))
        L = [a]
        while N.get(L[-1]):
            b = N[L[-1]].pop()
            N[b].remove(L[-1])
            L.append(b)
        for q in set(L):
            if not N.get(q):
                N.pop(q, None)
        P = patch.v[np.array(L)].astype(float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        if s[-1] >= min_len:
            g = np.arange(0, s[-1], step)
            out.append(nd.gaussian_filter1d(np.stack([np.interp(g, s, P[:, j]) for j in range(3)], 1), smooth / step, axis=0, mode="wrap" if L[0] == L[-1] else "nearest"))
    return sorted(out, key=len, reverse=True)


# ------------------------------------------------------------------ main entry
def _pool(rs):
    """Mean over the views (each view counts the same, side2_far not at all) and IoU pooled over the views by area."""
    rs = [r for r in rs if r["view"] not in APART] or rs
    m = {k: round(float(np.mean([r["out"][k] for r in rs])), 4) for k in ("sil", "colour", "dark")}
    for n in ("outline", "border", "seam"):
        d = [r["dist"][n] for r in rs if len(r["dist"][n])]
        m[n] = [round(float(np.mean([q.mean() for q in d])), 3), round(float(np.percentile(np.concatenate(d), 95)), 3)] if d else None
    for k in ("class", "part"):
        t = {}
        for r in rs:
            for n, (i, u) in r["cnt"][k].items():
                a = t.setdefault(n, [0, 0])
                a[0] += i
                a[1] += u
        m[f"{k}_iou"] = {n: round(i / u, 3) if u else 0.0 for n, (i, u) in sorted(t.items(), key=lambda q: -q[1][1])}
        m[f"{k}_mm2"] = {n: round(u, 1) for n, (i, u) in t.items()}
    return m


def run(src, zone=None, views=None, stance="view", out=None, big=False, quiet=False, only=False, spots=8):
    """Score meshes (dict from kit.build / kit.load) or a folder. zone None = the whole leg, with the four zones listed as well.
    only=True: drop the parts of other zones first. Returns a dict with 'mean', 'views', 'spots' (and 'zones' for the whole leg)."""
    t0 = time.time()
    meshes = src if isinstance(src, dict) else kit.load(src)
    if only and zone:
        meshes = {n: m for n, m in meshes.items() if m.zone == zone}
    sc = Scene(meshes)
    todo = [v for v in (views or DEFAULT.get(zone, DEFAULT[None])) if window(v, zone)]
    with ThreadPoolExecutor(8) as ex:
        rs = list(ex.map(lambda v: one(sc, v, zone, stance), todo))
        zz = {}
        if zone is None:
            for z in ZONES:
                zv = [v for v in (views or DEFAULT.get(z, DEFAULT[None])) if window(v, z)]
                if zv:
                    zz[z] = _pool(list(ex.map(lambda v: one(sc, v, z, stance), zv)))
    res = dict(zone=zone or "leg", stance=stance, triangles=len(sc.T), mean=_pool(rs), views={r["view"]: r["out"] for r in rs},
               spots=sorted((q for r in rs for q in r["spots"]), key=lambda q: -q["mm2"])[:spots])
    if zz:
        res["zones"] = zz
    if out:
        sheet(sc, rs, out)
        if big:
            for r in rs:
                h, w = r["img"]["ib"].shape
                panels(sc, r, min(6.0, 1950 / (3 * w), 1900 / h), _title(r)).save(str(pathlib.Path(out).with_suffix("")) + f"_{r['view']}.png")
    res["seconds"] = round(time.time() - t0, 2)
    if not quiet:
        show(res)
    return res


def show(res):
    f = lambda q: "     -     " if q is None else f"{q[0]:5.2f} /{q[1]:5.2f}"
    print(f"--- {res['zone']}  stance={res['stance']}  {res['triangles']:,} triangles  {res['seconds']} s")
    print(f"{'':11s}  sil%  colour%  dark%   outline mm    border mm     seam mm   (mean / p95)")
    for n, o in [*res["views"].items(), ("MEAN", res["mean"])]:
        print(f"{n + ' *' * (n in APART):11s} {o['sil'] * 100:5.1f}   {o['colour'] * 100:5.1f}   {o['dark'] * 100:5.1f}  {f(o['outline'])}  {f(o['border'])}  {f(o['seam'])}")
    for z, o in res.get("zones", {}).items():
        print(f"  {z:9s} {o['sil'] * 100:5.1f}   {o['colour'] * 100:5.1f}   {o['dark'] * 100:5.1f}  {f(o['outline'])}  {f(o['border'])}  {f(o['seam'])}")
    if set(res["views"]) & set(APART):
        print("  * listed only, not in MEAN: this view contradicts the others")
    print("class IoU:", "  ".join(f"{k} {v:.2f}" for k, v in res["mean"]["class_iou"].items()))
    print("part IoU: ", "  ".join(f"{k} {v:.2f}" for k, v in res["mean"]["part_iou"].items()))
    for q in res["spots"]:
        print(f"   wrong {q['mm2']:7.1f} mm2 at {q['view']} px {q['px']}: want {q['want']}, got {q['got']}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("folder")
    a.add_argument("--zone", choices=ZONES)
    a.add_argument("--views", nargs="+", choices=list(VIEWS))
    a.add_argument("--stance", default="view", choices=("view", "mean"))
    a.add_argument("--only", action="store_true", help="ignore the parts of other zones in the folder")
    a.add_argument("--out")
    a.add_argument("--big", action="store_true", help="also write one large picture per view")
    a.add_argument("--json")
    a = a.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    r = run(a.folder, a.zone, a.views, a.stance, a.out, a.big, only=a.only)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

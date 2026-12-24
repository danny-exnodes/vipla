"""Compare built parts above the waist with the concept pictures full, side2 and back.

    "$VIPLA_PY" score.py <module folder or folder of kit.save()> [more folders] [--zone arm] [--stance view|mean] [--out sheet.png] [--json r.json]
    "$VIPLA_PY" score.py --selftest
    import score; r = score.run(meshes, zone="arm", out="x.png")

sil = overlap of the outline area, colour = share of the area with the right colour class, dark = the same with carbon, mesh and black merged and
gunmetal and light merged, covers = colour when parts with 'cover' set (added cover pieces) count as right. outline, border, seam = distance in mm,
mean / 95th percentile, capped at 10. Arm parts lie at x < 0; they are drawn mirrored on the right as well.
stance 'view' (default) puts the parts where each picture shows them (../ref/poses.json); 'mean' = one rigid robot for all pictures. Give both numbers.
A zone alone: pixels of the other zones count only where your part stands in front of ../ref/outer.stl. Pixels of pelvis and legs never count."""
import argparse, json, pathlib, sys
import numpy as np
import scipy.ndimage as nd
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree
import kit
from kit import CLASSES, COLOURS, PARTS, REF, REFDIR, UB, ZONES

H, W, CAP, S = 1472, 1104, 10.0, 2.95                      # S: px per mm in the middle of the robot
P_CLS = np.array([0] + [CLASSES.index(p["colour"]) for p in REF["parts"]]); P_ZONE = np.array([0] + [ZONES.index(p["zone"]) + 1 for p in REF["parts"]]); P_NAME = ["background"] + [p["id"] for p in REF["parts"]]
COARSE = np.array([0, 1, 2, 2, 2, 3, 3, 4]); RGB = np.array([(70, 74, 82)] + [COLOURS[c] for c in CLASSES[1:]], np.uint8); VIEWS = ("full", "side2", "back")
_C = {}


def areas(row, path):
    """[(name, colour, ref, v, t)] of one manifest row: a painted part once per area. 'paint' = {area: [colour, ref]}, the number of the area of a triangle is in the attribute bytes of the STL."""
    v, t = kit.read_stl(path); P = list((row.get("paint") or {}).items())
    if len(P) < 2: return [(row["name"], row.get("colour") or "", row.get("ref") or "", v, t)]
    a = np.frombuffer(pathlib.Path(path).read_bytes(), kit._STL, offset=84)["a"]; a = np.where(a < len(P), a, 0)
    return [(n, c, r, v, t[a == i]) for i, (n, (c, r)) in enumerate(P) if (a == i).any()]


def load(folder):
    """kit.load, with every painted part split into its areas"""
    f = pathlib.Path(folder); f = f if (f / "manifest.json").exists() else f / "out"; M = kit.load(f); o = {}
    for p in json.loads((f / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        if (m := M.get(p["name"])) is None: continue
        twice = m.zone != "arm" and p.get("copies") == 2                                           # torso parts saved as the left one only; draw() doubles the arms alone
        for n, c, r, v, t in areas(p, next(q for q in (f / p["file"], f / "stl" / p["file"]) if q.exists())):
            if twice: v, t = np.concatenate([v, v * np.float32([-1, 1, 1])]), np.concatenate([t, t[:, ::-1] + len(v)])
            c = {"steel": "light", "aluminium": "light"}.get(c, c); r = r or (m.ref if n == p["name"] else ""); o[f"{p['name']}/{n}"] = kit.Mesh(v, t, 1, name=n, colour=c if c in COLOURS else "black", zone=m.zone, link=m.link, ref=r if r in PARTS else "", cover=m.cover)
    return o


def raster(V, T, M):
    """z-buffer of the leg score (numba), loaded once"""
    if "f" not in _C:
        import importlib.util
        old = sys.modules.get("kit"); sys.modules["kit"] = sys.modules["kit_leg"]            # only its rasteriser is used
        try:
            src = (UB.parent / "hip-pelvis/build/score.py").read_text(encoding="utf-8"); a = src.index("@nb.njit"); b = src.index("_REFS = {}")
            g = {"np": np}; exec("import numba as nb\n" + src[a:b].replace("cache=True, ", ""), g); _C["f"] = g["_raster"]
        finally: sys.modules["kit"] = old
    return _C["f"](V, T, M, 0, 0, W, H)


def ref(v):
    if v not in _C: _C[v] = np.array(Image.open(REFDIR / f"part-{v}.png")).astype(np.int32)
    return _C[v]


def draw(meshes, view, stance):
    """-> index of the mesh per pixel (-1 = none), 1 / depth"""
    V, T, of, n = [], [], [], 0
    P = np.array(kit.CAM["views"][view]["P"])
    for i, m in enumerate(meshes):
        arm = m.zone == "arm"; w = "blade" if any(b in m.name for b in kit.BLADE) else ""
        for sd in ("L", "R") if arm else ("C",):
            M = kit.pose(view, sd, w, stance) @ (kit.MIRROR if sd == "R" else np.eye(4)); V.append(np.asarray(m.v, float) @ M[:3, :3].T + M[:3, 3]); T.append(m.t + n); of.append(np.full(len(m.t), i)); n += len(m.v)
    ib, zb = raster(np.concatenate(V), np.concatenate(T).astype(np.int32), P); return np.where(ib >= 0, np.concatenate(of)[ib], -1), zb


def standin():
    """outer.stl cut in left arm, torso, head (whole triangles): hides what lies behind the other zones"""
    if "o" not in _C:
        v, t = kit.read_stl(REFDIR / "outer.stl"); x, z = v[:, 0], v[:, 2]; lim = np.interp(z, [200, 225, 236, 246, 260, 276, 290, 330, 395, 400, 401], [72, 74, 76, 72, 65, 60, 62, 50, 44, 60, 999]); arm = (np.abs(x) > lim) & (z > 178)
        k = np.where(arm, np.where(x < 0, 1, 3), np.where(z > 412, 2, 0)); k = np.where(z < 178, 9, k)[t]; k = np.where((k == k[:, :1]).all(1), k[:, 0], np.where((k == 9).any(1), 9, 0)); _C["o"] = {q: kit.Mesh(v, t[k == j], name=q, zone=q) for j, q in ((0, "torso"), (1, "arm"), (2, "head"))}
    return _C["o"]


def edges(A, ok):
    P, a, b = [], [], []
    for ax in (0, 1):
        p, q = (A[:-1], A[1:]) if ax == 0 else (A[:, :-1], A[:, 1:]); k = (ok[:-1] & ok[1:]) if ax == 0 else (ok[:, :-1] & ok[:, 1:]); y, x = np.nonzero((p != q) & k)
        P.append(np.c_[x + .5 * (ax == 1), y + .5 * (ax == 0)]); a.append(p[y, x]); b.append(q[y, x])
    return np.concatenate(P), np.concatenate(a), np.concatenate(b)


def compare(Q, lab, cls, cov, area):
    """Q reference part, lab / cls built part label and class, cov = cover pieces, area = counted pixels"""
    qc = P_CLS[Q]; a, b = (Q > 0) & area, (cls > 0) & area; iou = lambda a, b: float((a & b).sum() / max(1, (a | b).sum())); n = max(1, area.sum()); same = (qc == cls) & area
    o = dict(area_mm2=round(float(a.sum()) / S**2), sil=iou(a, b), colour=float(same.sum() / n), dark=float(((COARSE[qc] == COARSE[cls]) & area).sum() / n), covers=float((same | (cov & (qc > 0) & area)).sum() / n))
    kinds = []
    for L, c in ((Q, qc), (lab, cls)):
        p, i, j = edges(c * 4096 + L, area | nd.binary_dilation(area)); ci, cj = i // 4096, j // 4096
        kinds.append(dict(outline=p[(ci == 0) != (cj == 0)], border=p[(ci != cj) & (ci > 0) & (cj > 0)], seam=p[ci == cj]))
    for k in kinds[0]:
        a, b = kinds[0][k], kinds[1][k]; d = np.r_[cKDTree(b).query(a)[0] if len(a) and len(b) else np.full(len(a), 99.), cKDTree(a).query(b)[0] if len(a) and len(b) else np.full(len(b), 99.)]; d = np.minimum(d / S, CAP); o[k] = [round(float(d.mean()), 2), round(float(np.percentile(d, 95)), 2)] if len(d) else None
    return o


def one(meshes, view, zone, stance):
    R = ref(view); ign = R == 255; Q = np.where(ign, 0, R); k, zb = draw(meshes, view, stance); hit = k >= 0; k = np.maximum(k, 0)
    f = lambda q: np.where(hit, np.array(q)[k], 0); cls = f([CLASSES.index(m.colour) for m in meshes]); lab = f([PARTS[m.ref]["index"] if m.ref else 1000 + i for i, m in enumerate(meshes)]); cov = f([bool(getattr(m, "cover", "")) for m in meshes]).astype(bool)
    own = Q > 0
    if zone:
        z = ZONES.index(zone) + 1; other = (Q > 0) & (P_ZONE[Q] != z); own &= ~other; _, zo = draw([m for n, m in standin().items() if n != zone], view, stance)
        with np.errstate(divide="ignore"): front = hit & (1 / np.maximum(zb, 1e-9) < 1 / np.maximum(zo, 1e-9) - 1.0)
        hide = other & ~front; cls, lab = np.where(hide, 0, cls), np.where(hide, 0, lab); area = (own | (cls > 0)) & ~ign
    else: area = (own | hit) & ~ign
    o = compare(Q, lab, cls, cov, area); bad = nd.binary_opening(area & (P_CLS[Q] != cls), np.ones((3, 3))); L, n = nd.label(bad); sp = []
    for j, sl in enumerate(nd.find_objects(L), 1):
        g = L[sl] == j; m = g.sum() / S**2
        if m > 8:
            cy, cx = nd.center_of_mass(g); a = np.bincount(Q[sl][g]).argmax(); b = np.bincount(lab[sl][g]).argmax(); sp.append(dict(view=view, px=[round(cx + sl[1].start), round(cy + sl[0].start)], mm2=round(float(m), 1), want=P_NAME[a], got="nothing" if b == 0 else meshes[b - 1000].name if b >= 1000 else P_NAME[b]))
    return o, sp, (Q, cls, lab, area)


def picture(rs, path):
    T = []
    for v, (o, _, (Q, c, lab, area)) in rs.items():
        im = np.array(Image.open(kit.ROOT / REF["views"][v]["image"]).convert("RGB")).astype(float); im = np.minimum(255, (im / 255) ** .55 * 290).astype(np.uint8); q = P_CLS[Q]; r = RGB[c].copy(); e = np.zeros(c.shape, bool); L = c * 4096 + lab; e[1:] |= L[1:] != L[:-1]; e[:, 1:] |= L[:, 1:] != L[:, :-1]; r[e] = (0, 0, 0); im[e & area] = (255, 50, 50)
        d = np.repeat(np.array([40, 225, 120, 130, 100, 165, 195, 190])[q][..., None], 3, 2).astype(np.uint8); d[~area] //= 3
        for m, col in (((q > 0) & (c > 0) & (q != c), (255, 150, 20)), ((q > 0) & (c == 0), (225, 30, 40)), ((q == 0) & (c > 0), (40, 90, 255))): d[m & area] = col
        y, x = np.nonzero(area); b = slice(max(0, y.min() - 15), y.max() + 15), slice(max(0, x.min() - 15), x.max() + 15); p = Image.fromarray(np.concatenate([im[b], r[b], d[b]], 1)); t = Image.new("RGB", (p.width, p.height + 16)); t.paste(p, (0, 16)); ImageDraw.Draw(t).text((3, 2), f"{v}: outline {o['sil']*100:.1f} %  colour {o['colour']*100:.1f} %  | orange wrong colour, red missing, blue sticks out", fill=(255, 255, 255)); T.append(t)
    o = Image.new("RGB", (max(t.width for t in T), sum(t.height + 4 for t in T))); y = 0
    for t in T: o.paste(t, (0, y)); y += t.height + 4
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True); o.save(path)


def run(src, zone=None, views=VIEWS, stance="view", out=None, quiet=False, spots=8):
    m = src if isinstance(src, dict) else load(src); m = [q for q in m.values() if not zone or q.zone == zone]
    if not m: raise ValueError("no parts to score")
    rs = {v: one(m, v, zone, stance) for v in views}; r = dict(zone=zone or "upper body", stance=stance, views={v: q[0] for v, q in rs.items()}, mean={k: round(float(np.mean([q[0][k] for q in rs.values()])), 4) for k in ("sil", "colour", "dark", "covers")}, spots=sorted((s for q in rs.values() for s in q[1]), key=lambda s: -s["mm2"])[:spots])
    if out: picture(rs, out)
    if not quiet:
        print(f"--- {r['zone']}  stance={stance}   outline %  colour %  dark %  covers as shell %   outline / border / seam mm (mean, p95)")
        for v, o in r["views"].items(): print(f"{v:6s} {o['sil']*100:6.1f} {o['colour']*100:6.1f} {o['dark']*100:6.1f} {o['covers']*100:6.1f}   {o['outline']} {o['border']} {o['seam']}")
        print("mean  ", *(f"{r['mean'][k]*100:6.1f}" for k in ("sil", "colour", "dark", "covers")))
        for s in r["spots"]: print(f"   wrong {s['mm2']:7.1f} mm2 at {s['view']} {s['px']}: want {s['want']}, got {s['got']}")
    return r


def selftest():
    ok = True
    for v in VIEWS:
        R = ref(v); Q = np.where(R == 255, 0, R); c = np.array(Image.open(REFDIR / f"class-{v}.png")); assert (np.where(c == 255, 0, c) == P_CLS[Q]).all(), "class and part masks differ"
        for z in (None, *ZONES):
            a = Q > 0 if z is None else (Q > 0) & (P_ZONE[Q] == ZONES.index(z) + 1); o = compare(np.where(a, Q, 0), np.where(a, Q, 0), np.where(a, P_CLS[Q], 0), a & False, a); g = o["sil"] == 1 and o["colour"] == 1 and all(o[k] in (None, [0.0, 0.0]) for k in ("outline", "border", "seam")); ok &= g
            print(v, z or "all", "outline", o["sil"] * 100, "colour", o["colour"] * 100, "ok" if g else "WRONG")
        B = np.roll(Q, 6, 1); o = compare(Q, B, P_CLS[B], Q < 0, (Q > 0) | (B > 0)); g = o["colour"] < .97 and 0.3 < o["outline"][0] < 2.1; ok &= g; print(v, "moved 2 mm sideways: outline", round(o["sil"] * 100, 1), "colour", round(o["colour"] * 100, 1), "miss mm", o["outline"], "seen" if g else "NOT SEEN")
    return ok


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("folders", nargs="*"); a.add_argument("--zone", choices=ZONES); a.add_argument("--stance", default="view", choices=("view", "mean")); a.add_argument("--out"); a.add_argument("--json"); a.add_argument("--selftest", action="store_true"); a = a.parse_args(); sys.stdout.reconfigure(encoding="utf-8")
    if a.selftest: sys.exit(not selftest())
    M = {}; [M.update(load(f)) for f in a.folders]; r = run(M, a.zone, stance=a.stance, out=a.out)
    if a.json: pathlib.Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

"""Xếp các chi tiết lên khung nhựa (runner) kiểu Gunpla: đánh số A1, A2…, cuống phun (gate), thẻ số nổi.

Dùng chung cho khung Mk-II (runner A–D) và cho giáp (runner E trở đi, bên local):
    python runner.py --spec runner_spec.json --out <thư mục>
runner_spec.json: {"A": {"title": "...", "color": "#hex", "parts": [["A1", "ten", "duong/dan.stl"], ...]}, ...}
Kết quả mỗi runner: <X>_runner.stl (cả khung in được), <X>_layout.json (vị trí, hướng, gate, thẻ số)."""
import argparse, json, math, os
import numpy as np
import trimesh
import manifold3d as m3
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from shapely.geometry import Polygon
from shapely.ops import unary_union

M = m3.Manifold
BAR = 4.0          # thanh runner 4 x 4 mm
GAP = 7.0          # khe giữa chi tiết và thanh (chỗ cho cuống phun)
GATE_D = 1.6       # cuống phun Ø1,6
TAG = (9.0, 6.0, 1.6)
MAXW = 220.0       # chiều rộng tối đa runner (vừa bàn in 220-235)


def to_man(tm):
    return M(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    mesh = man.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)


def best_orientation(tm):
    """Mặt phẳng lớn nhất nằm dưới (hướng tháo khuôn / hướng in); hoà thì chọn thấp nhất."""
    best = None
    for d in [(0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]:
        d = np.array(d, float)
        R = trimesh.geometry.align_vectors(d, [0, 0, -1])
        t = tm.copy(); t.apply_transform(R)
        zmin = t.bounds[0, 2]
        fz = t.triangles[:, :, 2].max(1)
        sel = (t.face_normals[:, 2] < -0.999) & (fz < zmin + 0.05)
        area = t.area_faces[sel].sum()
        h = t.extents[2]
        key = (round(area, 0), -h)
        if best is None or key > best[0]:
            best = (key, R)
    return best[1]


def text_shape(s, x, y, size):
    tp = TextPath((0, 0), s, size=size, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    polys = [Polygon(p) for p in tp.to_polygons() if len(p) > 2]
    g = None
    for p in polys:                    # even-odd: holes of letters
        g = p if g is None else g.symmetric_difference(p)
    minx, miny, maxx, maxy = g.bounds
    from shapely import affinity
    return affinity.translate(g, x - (minx + maxx) / 2, y - (miny + maxy) / 2)


def extrude(geom, z0, h):
    out = M()
    geoms = geom.geoms if hasattr(geom, "geoms") else [geom]
    for g in geoms:
        if g.area < 0.01:
            continue
        from shapely.geometry.polygon import orient
        g = orient(g, 1.0)                       # outer CCW, holes CW (Positive fill rule)
        cs = m3.CrossSection([list(g.exterior.coords)[:-1]] + [list(r.coords)[:-1] for r in g.interiors])
        out = out + M.extrude(cs, h).translate((0, 0, z0))
    return out


def pack(items, width=MAXW):
    """FFDH (first-fit decreasing height): items = [(id, w, d)] -> {id: (x, y, rot90)}, W, H, shelves."""
    use = width - 2 * (BAR + GAP)
    rec = []
    for pid, w, d in items:
        W, D, rot = (w, d, False) if w >= d else (d, w, True)
        if W > use:
            W, D, rot = D, W, not rot
        rec.append((pid, W, D, rot))
    rec.sort(key=lambda t: -t[2])
    shelves = []                         # [y, height, x_next]
    pos = {}
    y = BAR + GAP
    for pid, W, D, rot in rec:
        for sh in shelves:
            if sh[2] + W <= BAR + GAP + use + 1e-6 and D <= sh[1] + 1e-6:
                pos[pid] = (sh[2], sh[0], rot); sh[2] += W + 2 * GAP; break
        else:
            if shelves:
                y = shelves[-1][0] + shelves[-1][1] + GAP + BAR + GAP
            shelves.append([y, D, BAR + GAP + W + 2 * GAP])
            pos[pid] = (BAR + GAP, y, rot)
    used_w = max(sh[2] for sh in shelves) - 2 * GAP + GAP + BAR
    H = shelves[-1][0] + shelves[-1][1] + GAP + BAR
    return pos, max(used_w, 60), H, [(sh[0], sh[1]) for sh in shelves]


def build_runner(letter, spec, outdir):
    parts = []
    for pid, name, path in spec["parts"]:
        tm = trimesh.load(path, force="mesh")
        R = best_orientation(tm)
        t = tm.copy(); t.apply_transform(R)
        t.apply_translation(-t.bounds[0])
        parts.append(dict(id=pid, name=name, tm=t, R=R))
    pos, W, H, rows = pack([(p["id"], p["tm"].extents[0], p["tm"].extents[1]) for p in parts])
    zbar = 0.0          # thanh runner nằm sát bàn in
    frame = M.cube((W, BAR, BAR)).translate((0, 0, zbar)) + M.cube((W, BAR, BAR)).translate((0, H - BAR, zbar))
    frame = frame + M.cube((BAR, H, BAR)).translate((0, 0, zbar)) + M.cube((BAR, H, BAR)).translate((W - BAR, 0, zbar))
    bars_y = []
    for (y0, sh) in rows[:-1]:
        yb = y0 + sh + GAP
        frame = frame + M.cube((W, BAR, BAR)).translate((0, yb, zbar)); bars_y.append(yb)
    bars_y = [0.0] + bars_y + [H - BAR]
    layout, body = [], [frame]
    for p in parts:
        x, y, rot = pos[p["id"]]
        t = p["tm"].copy()
        if rot:  # quay 90° quanh Z
            t.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1]))
            t.apply_translation(-t.bounds[0])
        t.apply_translation((x, y, 0))
        man = to_man(t)
        body.append(man)
        # gates: nearest bars below and above the part, 1–2 gates each side
        lo, hi = t.bounds
        below = max(b for b in bars_y if b + BAR <= lo[1] + 1e-6)
        above = min(b for b in bars_y if b >= hi[1] - 1e-6)
        gates = []
        nx = 2 if hi[0] - lo[0] > 40 else 1
        for side, ybar in (("-", below + BAR), ("+", above)):
            for k in range(nx):
                gx = lo[0] + (hi[0] - lo[0]) * ((k + 1) / (nx + 1))
                gz = zbar + BAR / 2
                src = np.array([gx, ybar, gz])
                cp, dist, tri = trimesh.proximity.closest_point(t, [src])
                cp = cp[0]
                if abs(cp[1] - ybar) > GAP + 6 or cp[2] > BAR + zbar + 6:
                    continue
                v = cp - src; L = np.linalg.norm(v)
                g = M.cylinder(L + 0.6, GATE_D / 2, GATE_D / 2 * 0.75, 12)
                zax = v / L
                xa = np.cross([0, 0, 1], zax) if abs(zax[2]) < 0.99 else np.array([1, 0, 0])
                xa = xa / np.linalg.norm(xa); ya = np.cross(zax, xa)
                Rm = np.stack([xa, ya, zax], 1)
                g = g.transform([list(map(float, Rm[i])) + [float(src[i])] for i in range(3)])
                body.append(g); gates.append([float(c) for c in src] + [float(c) for c in cp])
        # number tag on the bar below the part
        tx = lo[0] + 2 + TAG[0] / 2
        ty = below + BAR / 2
        tag = M.cube(TAG, True).translate((tx, ty, zbar + TAG[2] / 2 + BAR - TAG[2]))
        txt = extrude(text_shape(p["id"], tx, ty, 4.2), zbar + BAR, 0.6)
        body += [tag, txt]
        layout.append(dict(id=p["id"], name=p["name"], x=x, y=y, rot90=bool(rot), bbox=[float(v) for v in t.bounds.ravel()],
                           size_mm=[round(float(v), 1) for v in t.extents], volume_cm3=round(float(t.volume) / 1000, 2),
                           gates=gates, tag=[tx, ty], orient=p["R"].tolist()))
        p["placed"] = t
    run = M.batch_boolean(body, m3.OpType.Add)
    os.makedirs(outdir, exist_ok=True)
    to_tm(run).export(f"{outdir}/{letter}_runner.stl")
    for p in parts:
        p["placed"].export(f"{outdir}/{letter}_{p['id']}_tren_runner.stl")
    json.dump(dict(letter=letter, title=spec["title"], color=spec.get("color", "#9aa0a8"), size_mm=[W, H],
                   bars_y=bars_y, parts=layout), open(f"{outdir}/{letter}_layout.json", "w"), indent=1, ensure_ascii=False)
    print(letter, f"{W:.0f} x {H:.0f} mm", len(parts), "chi tiết")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    S = json.load(open(a.spec))
    for L, sp in S.items():
        build_runner(L, sp, a.out)

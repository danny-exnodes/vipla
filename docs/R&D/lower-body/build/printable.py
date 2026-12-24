"""Makes the collected parts printable on a resin printer, after repairs.py and before every test. Only the parts named below change, the sources of the shapes stay as they are.
    "$VIPLA_PY" printable.py          -> ../out/stl/<part>.stl, ../out/printable.json (reason, volume added and taken off, slit area before and after), texts, volumes and paint areas in the manifest
1. Slits under 0.15 mm inside one part (two walls of the same part face each other) are filled: resin would clog them. Slots of split pegs (0.3 mm and more) stay.
2. Thin places: horn of knee_drum_out, rear lip of the four ankle ball cups.
3. Bearing seats, holes of the two steel links, length of plain steel pins, paint areas, one hidden contact on the way in of thigh_gold.
Run again only after collect.py and repairs.py (it stops on a folder that has it already)."""
import json
import time

import manifold3d as mf
import numpy as np
import trimesh
from numba import njit
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter
from skimage.measure import marching_cubes

import repairs as RE
import slits as SL

add, cyl, box, F = RE.add, RE.cyl, RE.box, RE.F
REACH = 0.14                                                 # half of the widest slit that is filled
SLITS = ("thigh_slot", "hip_drum", "collar_half_inn", "collar_half_out", "ankle_ring_inn", "arch_side_in", "arch_side_out", "knee_skirt", "front_plate")


# ------------------------------------------------------------------ 1. slits
def tm(g):
    k = g.to_mesh()
    return trimesh.Trimesh(np.asarray(k.vert_properties)[:, :3], np.asarray(k.tri_verts), process=False)


@njit(cache=True)
def crossings(T, o, h, W):
    nx, ny, nz = W.shape
    for t in range(len(T)):
        a, b, c = T[t, 0], T[t, 1], T[t, 2]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if ar == 0:
            continue
        x0, x1 = max(0, int(np.ceil((min(a[0], b[0], c[0]) - o[0]) / h))), min(nx - 1, int(np.floor((max(a[0], b[0], c[0]) - o[0]) / h)))
        y0, y1 = max(0, int(np.ceil((min(a[1], b[1], c[1]) - o[1]) / h))), min(ny - 1, int(np.floor((max(a[1], b[1], c[1]) - o[1]) / h)))
        for i in range(x0, x1 + 1):
            x = o[0] + i * h
            for j in range(y0, y1 + 1):
                y = o[1] + j * h
                u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / ar
                v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / ar
                if u < 0 or v < 0 or u + v > 1:
                    continue
                k = max(0, int(np.ceil((a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]) - o[2]) / h)))
                if k < nz:
                    W[i, j, k] += -1 if ar > 0 else 1        # face looking up: the solid ends


def inside(tri, o, h, n):
    W = np.zeros(n, np.int8)
    crossings(tri, o, h, W)
    return np.cumsum(W, 2, dtype=np.int8) > 0


def sites(m, seed, K=60000, tau=0.28, wide=0.15):
    """Random rays from the surface into the open: places where the opposite wall of the same part is nearer than tau, in groups that have rays under 'wide'. -> points, normals, widths, area under 'wide' (one side)"""
    p, n, w, co = SL.rays(m, K, seed=seed, tmax=0.4)
    h = (co < -0.7) & (w < tau)
    p, n, w = p[h], n[h], w[h]
    keep = np.zeros(len(p), bool)
    for c in SL.clusters(p, 0.45):
        if (w[c] < wide).sum() >= 3:
            keep[c] = True
    return p[keep], n[keep], w[keep], float((w[keep] < wide).sum() * m.area / K / 2)


def plug(m, p, n, w, h=0.04, off=0.0):
    """What fills the slits at these places: everything a ball of radius REACH cannot get into, flush with the mouth of the slit, and two grid steps into the walls"""
    o = p.min(0) - 0.5 + np.array([0.00713, 0.00391, 0.00577]) + off
    occ = inside(np.asarray(m.triangles, float), o, h, tuple(np.ceil((p.max(0) + 0.5 - o) / h).astype(int)))
    far = edt(~occ) >= REACH / h                             # middles of balls that fit into the open
    closed = occ | ~(edt(~far) <= REACH / h if far.any() else np.zeros_like(occ))
    q = np.concatenate([p + n * w[:, None] * s for s in (0, 0.25, 0.5, 0.75, 1)])
    at = np.zeros_like(occ)
    at[tuple(np.round((q - o) / h).astype(int).T)] = True
    d = edt(~at) * h
    slit = (closed & ~occ & (d < 0.45)) | ((d < 0.1) & closed)
    g = slit | ((edt(~slit) <= 2.3) & closed & (edt(closed) >= 1.5))
    v, t, _, _ = marching_cubes(gaussian_filter(np.pad(g, 2).astype(np.float32), 0.6), 0.5)
    v = ((v - 2) * h + o).astype(np.float32)
    s = mf.Manifold(mf.Mesh(v, t[:, ::-1].astype(np.uint32)))
    s = s if s.volume() > 0 else mf.Manifold(mf.Mesh(v, t.astype(np.uint32)))
    assert s.status() == mf.Error.NoError, s.status()
    return s.simplify(0.012)


def fill(g, rounds=4):
    """-> filled solid, slit area under 0.15 before, after"""
    areas = []
    for r in range(rounds + 1):
        m = tm(g)
        p, n, w, a = sites(m, 11 + r)
        areas.append(a)
        if a < 0.2 or r == rounds:
            break
        P = [plug(m, p[c], n[c], w[c], 0.04 if np.ptp(p[c], 0).prod() < 1500 else 0.05, 0.013 * r) for c in SL.clusters(p, 1.2) if len(c) >= 3]
        g = add(g, *P).simplify(0.0008)
        X = []
        for b in tm(g).split(only_watertight=False):         # hollows closed on all sides
            if b.volume < 0:
                b.invert()
                y = mf.Manifold(mf.Mesh(np.asarray(b.vertices, np.float32), np.asarray(b.faces, np.uint32)))
                if y.status() == mf.Error.NoError and y.volume() > 1e-7:
                    X += [y.translate((s * e).tolist()) for e in np.eye(3) for s in (-0.004, 0.004)]
        g = add(g, *X)
    return g, areas[0], areas[-1]


# ------------------------------------------------------------------ 2. and 3. single places
def near(g, d):
    """g with d mm of air round it"""
    V = np.array([v for v in np.ndindex(3, 3, 3) if v != (1, 1, 1)]) - 1.0
    return add(g, *[g.translate((d * v / np.linalg.norm(v)).tolist()) for v in V])


def horn(G):
    """The thin horn at the lower end of knee_drum_out gets 0.65 mm where it is thinner, added on its upper side towards knee_block; 0.1 mm of air stays there"""
    up, T = np.array([0.0, 0.56, 0.83]), np.arange(0.05, 0.651, 0.05)
    q = (G["knee_drum_out"] ^ box([-58, -6, 136.5], [-54.5, 0, 142])).simplify(0.003)
    e = q
    for t in T:
        e = e ^ q.translate((up * t).tolist())
    thin = (q - add(e, *[e.translate((-up * t).tolist()) for t in T])) ^ box([-57.6, -4.6, 137.2], [-55.2, -1.2, 140.6])
    thin = add(*[c for c in thin.decompose() if c.volume() > 0.01])
    grow = lambda t: add(*[thin.translate((up * s).tolist()) for s in np.arange(0, t + 1e-6, 0.025)])
    a = add(q, grow(0.7) - grow(1.7).translate((up * 0.7).tolist())) - near(G["knee_block"] ^ box([-60, -7, 134], [-52, 3, 144]), 0.08)
    h, o = 0.03, np.array([-58.5007, -6.5013, 136.0003])      # only what a ball of 0.5 mm fits into: no spikes at the edges of the horn; one grid step under the old surface
    occ = inside(np.asarray(tm(a).triangles, float), o, h, (150, 240, 220))
    m = edt(~(edt(occ) >= 0.25 / h)) <= 0.25 / h - 1
    v, t, _, _ = marching_cubes(gaussian_filter(m.astype(np.float32), 0.8), 0.5)
    v = (v * h + o).astype(np.float32)
    g = max((mf.Manifold(mf.Mesh(v, k.astype(np.uint32))) for k in (t, t[:, ::-1])), key=lambda g: g.volume())
    G["knee_drum_out"] = add(G["knee_drum_out"], g.simplify(0.008) ^ box([-58.4, -5.2, 136.6], [-54.8, -0.5, 141.2]))


CUPS = {  # ball centre (name in 'rods' of kinematics.json), direction from the ball to its stud
    "ankle_cup_upper_horn": ("ankle_rod_upper", "ball_on_horn", (-0.229618, 0.963956, 0.134401)), "ankle_cup_upper_foot": ("ankle_rod_upper", "ball_on_foot", (0.962186, 0.272392, 0)),
    "ankle_cup_lower_horn": ("ankle_rod_lower", "ball_on_horn", (-0.187948, 0.921374, 0.340214)), "ankle_cup_lower_foot": ("ankle_rod_lower", "ball_on_foot", (-0.962186, -0.272392, 0))}


def cups(G):
    """Hole behind the ball 2.77 instead of 2.0: seen from the ball seat (3.1) it ended in a lip of 0.12 mm, now 0.6"""
    for n, (rod, end, d) in CUPS.items():
        p = np.array(ROD[rod][end])
        G[n] = G[n] - cyl(p, p - 4 * np.array(d), 1.385, n=96)


def seats(G):
    """Four bearing seats of hip_yoke 9.03 instead of 9.00"""
    G["hip_yoke"] = G["hip_yoke"] - add(cyl([-33, 0, 0], [-13.898, 0, 0], 4.515, "hip", n=192), cyl([-32, -14.802, 262], [-32, 7, 262], 4.515, n=192))


def links(G):
    """Holes 0.05 wider than their pins"""
    for n, u in (("roll_link", np.array([0, 1.0, 0])), ("pitch_link", F["hip"][:3, 0])):
        a, b = (np.array(v) for k, v in ROD[n].items() if k.startswith("on_"))
        G[n] = G[n] - add(*[cyl(p - 2 * u, p + 2 * u, r, n=96) for p, r in ((a, 0.825), (b, 1.025))])


def pins(G):
    """Bought lengths. knee pins: 0.35 mm of room at each end in the carriers; sole pins: 0.08 mm at each end between foot_base and sole_welt"""
    for n in ("knee_pin_upper", "knee_pin_lower"):
        G[n] = G[n] ^ box([-12.5, -40, -40], [12.5, 40, 40], "knee")
    for n, x, y in (("sole_pin_1", 1.18, (-6.57, -0.57)), ("sole_pin_2", -3.70, (6.77, 12.77)), ("sole_pin_3", 5.0, (6.77, 12.77))):
        G[n] = cyl([x, y[0], 9.0], [x, y[1], 9.0], 1.0, "foot")


def way_of_gold(G):
    """thigh_carbon_front: the hidden tip behind the gold panel stood 0.25 mm in the way of the peg of thigh_gold"""
    d = -F["knee"][:3, 0]
    W = box([-20.4, 5.8, 26.6], [-18.3, 7.0, 29.4], "knee")
    s = add(*[G["thigh_gold"].translate((d * t).tolist()) ^ W for t in np.arange(0.2, 7, 0.1)]).simplify(0.004)
    G["thigh_carbon_front"] = G["thigh_carbon_front"] - (near(s, 0.05) ^ W)


SHAPES = {horn: ("knee_drum_out",), cups: tuple(CUPS), seats: ("hip_yoke",), links: ("roll_link", "pitch_link"), pins: ("knee_pin_upper", "knee_pin_lower", "sole_pin_1", "sole_pin_2", "sole_pin_3"), way_of_gold: ("thigh_carbon_front",)}
WITH = ("knee_block", "thigh_gold")                          # only read
WHY = {**{n: "slits under 0.15 mm between two walls of this part filled, flush with their mouth" for n in SLITS},
       "knee_drum_out": "thin horn at the lower end (0.16 mm at its thinnest) thickened on its upper side", **{n: "hole behind the ball 2.77 instead of 2.0: lip 0.6 mm instead of 0.12" for n in CUPS},
       "hip_yoke": "four bearing seats 9.03 instead of 9.00", "roll_link": "holes 1.65 and 2.05 instead of 1.6 and 2.0", "pitch_link": "holes 1.65 and 2.05 instead of 1.6 and 2.0",
       **{n: "standard length 25.0 instead of 25.4" for n in ("knee_pin_upper", "knee_pin_lower")}, **{f"sole_pin_{i}": "standard length 6.0 instead of 5.9" for i in (1, 2, 3)},
       "thigh_carbon_front": "hidden tip cut back 0.3 mm: the peg of thigh_gold passes without a snag",
       "knee_barrel_gap": "paint only: straight border between black and gunmetal", "buttock_shell": "paint only: the stud behind the small hole of buttock_rim and the ring round it are gunmetal, no white spot shows through"}
TEXT = {"hip_yoke": ("both bearing pairs", "both bearing pairs in seats of 9.03 (bearing 9.00): open them with a light ream if the print is tight"), "roll_link": ("two holes", "holes 1.65 (crank pin) and 2.05 (arm pin),"), "pitch_link": ("two holes", "holes 1.65 (crank pin) and 2.05 (arm pin),"),
        **{n: ("3 x 25.4", "3 x 25") for n in ("knee_pin_upper", "knee_pin_lower")}, **{f"sole_pin_{i}": ("2 x 5.9", "2 x 6") for i in (1, 2, 3)}, **{n: ("mouth 2.90 over the ball 3.0", "mouth 2.90 over the ball 3.0, hole 2.77 behind it") for n in CUPS},
        "buttock_shell": ("snap into buttock_rim", "snap into buttock_rim; paint the upper outer stud and the ring round it dark, it can be seen through a small hole of buttock_rim")}


# ------------------------------------------------------------------ paint areas with a clean border
def split(T, f):
    """Triangles cut along f = 0 (value of a place), shape unchanged -> triangles, index of the old triangle"""
    v = np.array([f(T[:, i].astype(float)) for i in range(3)]).T
    v[np.abs(v) < 2e-3] = 0
    out, src = [], []
    for i in np.arange(len(T)):
        s = np.sign(v[i])
        if not ((s > 0).any() and (s < 0).any()):
            out.append(T[i])
            src.append(i)
            continue

        def cut(a, b):                                       # the same place from both sides of an edge
            if tuple(T[i, a]) > tuple(T[i, b]):
                a, b = b, a
            t = v[i, a] / (v[i, a] - v[i, b])
            return (T[i, a].astype(float) * (1 - t) + T[i, b].astype(float) * t).astype("<f4")
        poly = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            poly.append((T[i, a], s[a]))
            if s[a] * s[b] < 0:
                poly.append((cut(a, b), 0))
        for side in (1, -1):
            q = [p for p, w in poly if w * side >= 0]
            for k in range(1, len(q) - 1):
                out.append(np.array([q[0], q[k], q[k + 1]]))
                src.append(i)
    return np.array(out, "<f4"), np.array(src)


def paint(n, f, on):
    """Area 1 of part n = where f > 0 and on(centre, normal); area 0 the rest"""
    file = RE.STL / f"{n}.stl"
    old = np.fromfile(file, RE.REC, offset=84)
    T, src = split(old["v"], f)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).astype(float)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    c = T.astype(float).mean(1)
    a = np.zeros(len(T), RE.REC)
    a["v"], a["n"], a["a"] = T, N, ((f(c) > 0) & on(c, N)).astype("<u2")
    b = b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes()
    m = trimesh.load(trimesh.util.wrap_as_stream(b), file_type="stl")
    assert m.is_watertight and m.body_count == 1, n
    file.write_bytes(b)
    return len(a), float(m.volume), [round(float(m.area_faces[a["a"] == k].sum()), 1) for k in (0, 1)] if len(m.faces) == len(a) else None


def border_of_the_plate():
    """knee_barrel_gap: gunmetal below z = -4 of the knee frame, as in the source"""
    I = np.linalg.inv(F["knee"])[:3]
    return paint("knee_barrel_gap", lambda p: -4.0 - (p @ I[2, :3] + I[2, 3]), lambda c, n: np.ones(len(c), bool))


STUD = np.array([-42.7091, -18.2, 267.1]), np.array([0.07975, 0.99682, 0.0])      # split stud 2 of buttock_shell


def dark_stud():
    """buttock_shell: stud 2 and the inner side of the shell up to 1.5 mm from its axis"""
    p, d = STUD
    r = lambda q: 1.5 - np.linalg.norm((q - p) - ((q - p) @ d)[:, None] * d, axis=1)
    out = np.array([0.857, 0.514, 0.0])                      # from the outer face of the shell inwards
    return paint("buttock_shell", r, lambda c, n: ((c - p) @ d > 1.0) & ~((n @ out < -0.3) & ((c - [-43.75, -16.25, 267.1]) @ out < 0.3)))


# ------------------------------------------------------------------
def run():
    man = json.loads((RE.OUT / "manifest.json").read_text(encoding="utf-8"))
    assert "repairs" in man and "printable" not in man, "run collect.py and repairs.py first, then this once"
    names = [*SLITS, *(n for v in SHAPES.values() for n in v)]
    S = {n: RE.read(n) for n in (*names, *WITH)}
    G, old, r = {n: g for n, (g, _) in S.items()}, {n: g for n, (g, _) in S.items()}, {}
    for n in SLITS:
        t = time.time()
        G[n], a, b = fill(G[n])
        r[n] = dict(slit_area_under_015_mm2=[round(a, 2), round(b, 2)])
        print(n, r[n], round(time.time() - t), "s", flush=True)
    for f in SHAPES:
        f(G)
    P = {p["name"]: p for p in man["parts"]}
    for n in names:
        colours = [c for c, _ in P[n]["paint"].values()]
        crumbs, tri, vol, tol = RE.write(n, G[n], S[n][1], colours.index("black") if n in SLITS and len(colours) > 1 and "black" in colours else None)      # a filled slit between two colours stays a dark line
        r[n] = dict(why=WHY[n], membrane_only=False, taken_off_mm3=round((old[n] - G[n]).volume(), 3), added_mm3=round((G[n] - old[n]).volume(), 3), volume_mm3=[round(old[n].volume(), 2), round(vol, 2)], crumbs_dropped_mm3=[c for c in crumbs if abs(c) > 1e-4], needles_merged_within_mm=tol, **r.get(n, {}))
        P[n].update(volume_mm3=round(vol, 1), triangles=tri)
        print(n, r[n], flush=True)
    for n, f in (("knee_barrel_gap", border_of_the_plate), ("buttock_shell", dark_stud)):
        tri, vol, area = f()
        r[n] = dict(why=WHY[n], membrane_only=False, paint_only=True, taken_off_mm3=0.0, added_mm3=0.0, paint_areas_mm2=area)
        P[n].update(triangles=tri)
        print(n, r[n], flush=True)
    P["buttock_shell"]["paint"]["buttock_shell_stud"] = ["gunmetal", ""]
    for n, (a, b) in TEXT.items():
        assert a in P[n]["what"], n
        P[n]["what"] = P[n]["what"].replace(a, b, 1)
    man["printable"] = "build/printable.py, list in printable.json"
    for f in (RE.OUT / "manifest.json", RE.STL / "manifest.json"):
        f.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    (RE.OUT / "printable.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


ROD = json.loads((RE.OUT / "kinematics.json").read_text(encoding="utf-8"))["rods"]
if __name__ == "__main__":
    RE.low()
    run()

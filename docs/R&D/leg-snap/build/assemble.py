"""The complete straight leg: all shells, inner frame, servos. Joins studs and trims, removes overlaps, checks, saves, scores.

    source env/activate.sh
    "$VIPLA_PY" "docs/R&D/leg-snap/build/assemble.py" [--pitch 0.25] [--steps base slide save check walls score] [--temp <folder>]
Steps: base = the straight leg without sliding armour, kept in <temp>/base.pkl (needed once, and after every change of a zone or frame file);
slide = sliding armour on top of it (knee_slide.py, ankle_slide.py), then all connections made to plug and snap (snap_upper.py, snap_lower.py); save = out/stl (simplified) and the full meshes for the renderer in <temp>/hi; check = overlaps, gaps, bodies; walls = wall thickness;
score = out/score.json, out/overlay.png. check and walls work on the simplified files that are saved, and write out/report.json.

Words: a SOLID is one printed or bought piece; a PAINT AREA is a part of its surface with one colour class (label = id in ref/parts-ref.json).
Every triangle knows its paint area: it is stored in the two attribute bytes of the STL (index in 'paint' of manifest.json); load() reads it back.
World mm, LEFT leg, mean concept stance. The right leg is the mirror image (x -> -x of every part)."""
import argparse
import json
import pathlib
import pickle
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manifold3d as mf  # noqa: E402
import numba as nb  # noqa: E402
import numpy as np  # noqa: E402
import scipy.ndimage as nd  # noqa: E402
import trimesh  # noqa: E402

import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
import kit  # noqa: E402
import ankle_slide  # noqa: E402
import connections  # noqa: E402
import snap_lower  # noqa: E402
import knee_slide  # noqa: E402
import snap_upper  # noqa: E402
import zone_foot as ZF  # noqa: E402
import zone_knee as ZK  # noqa: E402
import zone_shin as ZS  # noqa: E402
import zone_thigh as ZT  # noqa: E402
from kit import F_leg, HERE, Mesh, build, ev, loc  # noqa: E402

OUT = HERE / "out"
TEMP = pathlib.Path("C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/snap-merge/asm")
TOL = 0.03                                                   # simplification of the saved files, mm
FINE = {"ankle_horn_upper": 0.003, "ankle_horn_lower": 0.003}  # finer for the cranks: their bore has teeth of a quarter millimetre
# printed as one piece with their carrier and painted: carrier <- trims (the zone files let them sink 0.05 into it)
WELD = {"shin_bone": ["shin_head"], "ankle_core": ["ankle_fork", "ankle_fork_in", "shin_lining"], "foot_core": ["ankle_cup", "heel_liner"], "cup_liner_out": ["cup_rim_out", "cup_strut_out"],
        "cup_liner_inn": ["cup_rim_inn", "cup_strut_inn"], "knee_cap_slot": ["knee_cap_bracket"], "knee_skirt": ["knee_cap_seat"], "thigh_slot": ["thigh_slot_insert"]}
PRESS = {**snap_lower.PRESS}
RELIEF, AIR = 0.1, 0.05                                      # air made where two solids overlap or two shells come closer than AIR, mm


def man(m):
    return mf.Manifold(mf.Mesh(np.asarray(m.v, np.float32), np.asarray(m.t, np.uint32))).as_original()


def bb(g):
    b = np.array(g.bounding_box())
    return b[:3], b[3:]


def largest(g):
    """The main body, and the volumes of what was dropped (only those above 0.005 mm3)."""
    d = sorted(g.decompose(), key=lambda q: -q.volume())
    return d[0], [round(q.volume(), 2) for q in d[1:] if q.volume() > 0.005]


def close(a, b, r=0.0):
    (p, q), (s, t) = bb(a), bb(b)
    return bool((p - r < t).all() and (s - r < q).all())


class Solid:
    """g: manifold, ids: {original id: paint area}, plus the data of the main part."""
    def __init__(s, m, what=""):
        s.name, s.colour, s.zone, s.link, s.what = m.name, m.colour, m.zone, m.link, what
        s.g = man(m)
        s.paint = {m.name: (m.colour, m.ref)}
        s.ids = {s.g.original_id(): m.name}

    def join(s, m, label=None, g=None):
        g = man(m) if g is None else g.as_original()
        s.ids[g.original_id()] = label or s.name
        s.g = s.g + g

    def cut(s, g):
        s.g = s.g - g

    def mesh(s):
        """(vertices, triangles, paint area of each triangle)"""
        k = s.g.to_mesh()
        t = np.asarray(k.tri_verts).astype(np.int32)
        r = np.asarray(k.run_index) // 3
        names = list(s.paint)
        lab = np.zeros(len(t), np.uint16)
        for i, o in enumerate(k.run_original_id):
            lab[r[i]:r[i + 1]] = names.index(s.ids.get(int(o), s.name))
        return np.asarray(k.vert_properties)[:, :3].astype(np.float32), t, lab


def keep_base(S, extra, path):
    """Assembled solids with their paint areas, on disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(([(vars(s) | dict(g=None, ids=None), *s.mesh()) for s in S.values()], extra)))


def get_base(path):
    L, extra = pickle.loads(path.read_bytes())
    S = {}
    for d, V, T, lab in L:
        s = Solid.__new__(Solid)
        vars(s).update(d)
        o = np.argsort(lab, kind="stable")
        areas, first = np.unique(lab[o], return_index=True)
        i0 = mf.Manifold.reserve_ids(len(areas))
        ids = [i0 + i for i in range(len(areas))]
        s.g = mf.Manifold(mf.Mesh(V, T[o].astype(np.uint32), run_index=np.r_[first, len(T)].astype(np.uint32) * 3, run_original_id=np.array(ids, np.uint32)))
        assert s.g.status() == mf.Error.NoError, s.name
        s.ids = {i: list(s.paint)[a] for i, a in zip(ids, areas)}
        S[s.name] = s
    return S, extra


def trim_stud(g, m, shell, q, skin=0.4):
    """Slanted studs can reach through the wall of their shell with one corner: cuts them 'skin' below its outer face. Returns (stud, removed mm3)."""
    F = getattr(m, "F", FU.Fk)
    d, p = F[:3, :3] @ m.d, kit.pt(F, m.root)
    lo, hi = m.bounds(8.0)
    k = build([kit.Part("long", "black", "thigh", m.stud(4.0), lo, hi, F=F, ref="", pitch=0.6, sigma=0.4)], q, quiet=True)["long"]
    out = [c for c in (man(k) - shell).decompose() if c.volume() > 1e-3 and (np.asarray(c.to_mesh().vert_properties)[:, :3].mean(0) - p) @ d > m.hit]
    v = g.volume()
    a, b, _ = FU.basis(d)
    for c in out:                                            # a little wider than the stud, so that no slivers stay at its sides
        for u in (a + b, a - b, b - a, -a - b):
            g = g - c.translate((0.12 * u - skin * d).tolist())
    return largest(g)[0], round(v - g.volume(), 2)


def shell_parts(q):
    return [p for z in (ZT, ZK, ZS, ZF) for p in z.parts(q)]


def assemble(q, log=print):
    """{name: Solid} with studs joined, holes cut, trims welded and the last touching places relieved; list of what was relieved."""
    P, FP = shell_parts(q), [*FU.parts(q), *FL.parts(q)]
    M = build(P + FP, q)
    info = {**{p.name: "sits on: " + getattr(p, "sits_on", "") for p in P}, **FU.INFO, **FL.INFO}
    S = {n: Solid(m, info.get(n, "")) for n, m in M.items()}
    frame = {p.name for p in FP}
    for base, trims in WELD.items():
        for t in trims:
            S[base].join(M[t], t)
            S[base].paint[t] = (M[t].colour, M[t].ref)
            del S[t]
    host = {t: b for b, L in WELD.items() for t in L}
    done, way = [], FL.drive_way()                           # way of the ankle rods and horns over the whole box of ankle angles
    for n in FL.IN_THE_WAY:
        v = S[n].g.volume()
        S[n].cut(way)
        done.append(dict(cut=n, beside="way of the ankle drive", removed_mm3=round(v - S[n].g.volume(), 3)))
    for n, g in FL.cover_pockets().items():                  # hidden faces of the ankle covers: straight pose and snapping on the rods, not the ankle movement
        v = S[n].g.volume()
        S[n].cut(g)
        done.append(dict(cut=n, beside="ankle rods and foot lever, straight pose and assembly", removed_mm3=round(v - S[n].g.volume(), 3)))
    tie = [FL.studs(), FU.studs()]
    for _, cut in tie:
        for n, L in cut.items():
            for m in build(L, q, quiet=True).values():
                S[host.get(n, n)].cut(man(m))
    names = list(S)
    room = []                                                # free space between frame and shells, before the studs join them
    for a in (n for n in names if n in frame):
        for b in (n for n in names if n not in frame):
            if close(S[a].g, S[b].g, 0.5):
                g = float(S[a].g.min_gap(S[b].g, 0.5))
                if g < 0.5 - 1e-6:
                    room.append([a, b, round(g, 3)])
    room.sort(key=lambda r: r[2])
    mounts = {f"stud_{m.name}": m for m in [*FL.mounts(), *FU.mounts()]}
    trimmed = []
    for add, _ in tie:
        for n, L in add.items():
            for m in build(L, q, quiet=True).values():
                s = S[host.get(n, n)]
                if m.name in mounts:
                    g, v = trim_stud(man(m), mounts[m.name], s.g, q)
                    if v:
                        trimmed.append((m.name, v))
                    s.join(m, g=g)
                else:
                    s.join(m)
    log("studs that would have come out on the visible side, now cut back:", trimmed)
    rank = {n: (0 if n in frame else 1, kit.CLASSES.index(S[n].colour) if n not in frame else 0) for n in names}
    for i, a in enumerate(names):                            # air at the last touching places: the darker, hidden shell gives way, never the frame
        for b in names[i + 1:]:
            if (a, b) in PRESS or (b, a) in PRESS or not close(S[a].g, S[b].g, RELIEF):
                continue
            x = S[a].g ^ S[b].g
            v = x.volume()
            shells = a not in frame and b not in frame
            if v < 5e-4 and not (shells and S[a].g.min_gap(S[b].g, AIR) < AIR - 1e-6):
                continue
            keep, give = (a, b) if rank[a] <= rank[b] else (b, a)
            if shells:                                       # everywhere the two come close
                (p0, p1), (q0, q1) = bb(S[a].g), bb(S[b].g)
                lo, hi = np.maximum(p0, q0), np.minimum(p1, q1)
            else:
                lo, hi = bb(x)
            c = mf.Manifold.cube((hi - lo + 1.0).tolist()).translate((lo - 0.5).tolist())
            k = S[keep].g ^ c
            u = np.array([(x_, y_, z_) for x_ in (-1, 0, 1) for y_ in (-1, 0, 1) for z_ in (-1, 0, 1) if abs(x_) + abs(y_) + abs(z_) != 2], float)
            u[1:] /= np.maximum(np.linalg.norm(u[1:], axis=1, keepdims=True), 1e-9)
            S[give].cut(mf.Manifold.batch_boolean([k.translate((RELIEF * d).tolist()) for d in u], mf.OpType.Add))
            done.append(dict(cut=give, beside=keep, overlap_mm3=round(v, 3)))
    # way of the front carbon onto the leg: the hidden top rear edge of the suit would catch it
    d = FU.Fk[:3, :3] @ (np.asarray(FU.D_CF, float) / np.linalg.norm(FU.D_CF))
    c, suit = S["thigh_carbon_front"].g, S["thigh_inner_black"]
    v = suit.g.volume()
    for t in np.arange(0.2, 8.01, 0.2):
        x = c.translate((d * t).tolist()) ^ suit.g
        if x.volume() > 1e-4:
            lo, hi = bb(x)
            box = mf.Manifold.cube((hi - lo + 0.4).tolist()).translate((lo - 0.2).tolist())
            k = c.translate((d * t).tolist()) ^ box
            suit.cut(mf.Manifold.batch_boolean([k.translate((0.08 * u).tolist()) for u in np.r_[np.zeros((1, 3)), np.eye(3), -np.eye(3)]], mf.OpType.Add))
    done.append(dict(cut="thigh_inner_black", beside="way of thigh_carbon_front", removed_mm3=round(v - suit.g.volume(), 3)))
    # way of the shin shell when the knee bends: it needs room in the hidden, tucked-in edge of the skirt (the skirt turns with the knee block, the shin about the lower axis)
    skirt, v = S["knee_skirt"], S["knee_skirt"].g.volume()
    p, ax = FU.Fk[:3, :3] @ [0, *FU.L] + FU.Fk[:3, 3], FU.Fk[:3, 0]
    lo, hi = bb(skirt.g)
    box = mf.Manifold.cube((hi - lo + 1.0).tolist()).translate((lo - 0.5).tolist())
    u = np.array([(x_, y_, z_) for x_ in (-1, 0, 1) for y_ in (-1, 0, 1) for z_ in (-1, 0, 1) if abs(x_) + abs(y_) + abs(z_) != 2], float)
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1.0)
    way = []
    for a in np.radians(np.arange(0.25, FU.FLEX / 2 + 0.01, 0.25)):                          # half of the knee angle; + about the outer axis = foot to the rear (F_knee has determinant -1)
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
        k = S["shin_shell"].g.transform(np.c_[R, p - R @ p]) ^ box
        if not k.is_empty():
            way += [k.translate((0.33 * w).tolist()) for w in u]
    skirt.cut(mf.Manifold.batch_boolean(way, mf.OpType.Add))
    done.append(dict(cut="knee_skirt", beside="way of shin_shell when the knee bends", removed_mm3=round(v - skirt.g.volume(), 3)))
    # the hip servo of the pelvis (assumed place, straight pose) needs a notch in the hidden top of the suit
    ghost = man(build(FU.ghosts()[:1], q, quiet=True)["ghost_hip_servo"])
    v = suit.g.volume()
    up = [np.array([0, 0, h]) for h in np.arange(0.0, 16.1, 1.0)]                             # open to the top, so that no spike is left above it
    suit.cut(mf.Manifold.batch_boolean([ghost.translate((0.4 * u + h).tolist()) for u in np.r_[np.zeros((1, 3)), np.eye(3), -np.eye(3)] for h in up], mf.OpType.Add))
    done.append(dict(cut="thigh_inner_black", beside="hip servo of the pelvis", removed_mm3=round(v - suit.g.volume(), 3)))
    log("hip servo against the leg after the notch, mm3:", {n: round((s.g ^ ghost).volume(), 2) for n, s in S.items() if (s.g ^ ghost).volume() > 1e-3})
    crumbs = {}
    for n, s in S.items():
        s.g, c = largest(s.g)
        if c:
            crumbs[n] = c
        s.frame = n in frame
    log(f"{len(S)} solids, {len(done)} touching places relieved, crumbs dropped: {crumbs}")
    return S, done, crumbs, room


# ------------------------------------------------------------------ paint areas that are not separate shapes
# sunk centre plate of the discs: same metal, but with a fine woven relief. disc: frame, centre (y, z), radius
CENTRE = {"knee_disc_out": (FU.Fk, (-8.2, -0.55), 5.6), "knee_disc_in": (FU.Fk, (-7.6, -0.35), 5.5), "hip_disc": (ZT.F_HIP, (0, 0), 6.9), "ankle_disc_out": (kit.F_ankle, (0.2, 0), 4.85),
          "ankle_disc_in": (kit.F_ankle, (0.2, 0), 4.85)}
# valleys between the bright crests of the discs (radius from, to): darkened metal. Taken from the turned profiles of the zone files
_KNEE = [r for r, _ in ZK.RINGS]
_ANKLE = [10.3, 8.5, 5.75]
VALLEY = {"knee_disc_out": [(b, a - 0.8) for a, b in zip(_KNEE, _KNEE[1:])], "knee_disc_in": [(b / 1.02, (a - 0.8) / 1.02) for a, b in zip(_KNEE, _KNEE[1:])],
          "ankle_disc_out": [(b, a - 0.8) for a, b in zip(_ANKLE, _ANKLE[1:])], "ankle_disc_in": [(b, a - 0.8) for a, b in zip(_ANKLE, _ANKLE[1:])], "hip_disc": [(7.2, 9.4)]}


GOLD_EDGE = 0.7                                              # width of the darkened front edge of the gold panel, only where it faces that view


def paint_extra(name, V, T, lab, paint):
    """Adds the areas that are only painted: U panel of the outer thigh shell (for the scorer, also white) and its inner face at the hip opening (black)."""
    if name == "thigh_shell_outer":
        c = loc(F_leg, V[T].mean(1))
        u = ev(ZT.region(ZT.U_PANEL, 10), c) < 0
        deep = (ev(ZT.OUT, c) < -1.0) & (c[:, 2] > 62) & (ev(ZT._hip(kit.hypot(kit.Y, kit.Z)), c) > 15.3)
        lab = np.where(deep, len(paint) + 1, np.where(u, len(paint), lab)).astype(np.uint16)
        paint = {**paint, "hip_shell_u": ("white", "hip_shell_u"), "thigh_shell_outer_inside": ("black", "")}
    if name == "thigh_gold":                                 # side face of its front edge: no gold may show in the front view of the other leg
        c, n = loc(F_leg, V[T].mean(1)), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        d = kit.ray("full_R", [[560, 900]])[1][0]
        edge = ev(ZT.line([(143.0, 12), (143.9, 16.8), (147.6, 30), (151.6, 44.6), (152.6, 49)], 160), c) < GOLD_EDGE
        lab = np.where(edge & (n @ d < -0.02), len(paint), lab).astype(np.uint16)
        paint = {**paint, "thigh_gold_edge": ("black", "")}
    if name == "thigh_carbon_front":                         # inner face at the knee: black, it can be seen past the front plate
        c, n = loc(FU.Fk, V[T].mean(1)), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) @ FU.Fk[:3, :3]
        to = np.c_[-1 - c[:, 0], -8 - c[:, 1]]
        inside = (n[:, :2] * to).sum(1) > 0.6 * np.linalg.norm(n, axis=1) * np.linalg.norm(to, axis=1)
        lab = np.where(inside & (c[:, 2] < 45), len(paint), lab).astype(np.uint16)
        paint = {**paint, "thigh_carbon_front_inside": ("black", "")}
    if name == "foot_strap":                                 # crumpled silver mark of the concept: metallic paint or a decal on the strap
        c = loc(kit.F_foot, V[T].mean(1))
        x = c[:, 0] + 4.0
        lab = np.where((np.abs(x + 0.8 * np.sin(2.1 * c[:, 1])) < 7.5) & (c[:, 2] > 15.0) & (np.abs(c[:, 1] - 34.6 + 0.012 * x ** 2 + 0.25 * np.sin(2.3 * x)) < 1.4), len(paint), lab).astype(np.uint16)
        paint = {**paint, "foot_strap_glint": ("mesh", "foot_strap")}
    if name == "sole_welt":                                  # light glossy line between shoe and sole
        c = loc(kit.F_foot, V[T].mean(1))
        top = ev(ZF.sole()[1], c) - ZF.V["white_low"] - ZF.GAP_WELT
        lab = np.where((c[:, 2] > top - 0.55) & (ev(ZF.sole()[0], c) > ZF.sole()[3]["white"] - 0.5), len(paint), lab).astype(np.uint16)
        paint = {**paint, "sole_welt_line": ("black", "sole_welt")}
    for shell, d, spots in snap_upper.ARCH.values():         # ends of the pegs that hold the black arch: black, they lie in its holes
        if name == shell:
            c, d = loc(FU.Fk, V[T].mean(1)), np.array(d) / np.linalg.norm(d)
            t = [((np.array(p) - c) @ d, np.linalg.norm(np.cross(c - p, d), axis=1)) for p in spots]
            lab = np.where(np.logical_or.reduce([(u > 0.3) & (u < 5) & (r < 1.45) for u, r in t]), len(paint), lab).astype(np.uint16)
            paint = {**paint, f"{name}_pegs": ("black", "")}
    if name in CENTRE:
        F, c, r = CENTRE[name]
        p = loc(F, V[T].mean(1))
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) @ F[:3, 0]
        side = np.sign(loc(F, V).mean(0)[0]) if name != "hip_disc" else 1
        lab = np.where((np.hypot(p[:, 1] - c[0], p[:, 2] - c[1]) < r) & (n * side > 0), len(paint), lab).astype(np.uint16)
        q = np.hypot(p[:, 1] - c[0], p[:, 2] - c[1])
        flat = np.abs(n) > 0.9 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
        ring = np.logical_or.reduce([(q > lo) & (q < hi) for lo, hi in VALLEY[name]]) & flat & (n * side > 0)
        lab = np.where(ring, len(paint) + 1, lab).astype(np.uint16)
        paint = {**paint, f"{name}_centre": (paint[name][0], name), f"{name}_valley": (paint[name][0], name)}
    return lab, paint


# ------------------------------------------------------------------ files
_STL = kit._STL


def shells(V, T):
    """Number of the closed surface each triangle belongs to (as trimesh split counts them; manifold3d does not report tiny inner bubbles as bodies), and their volumes."""
    m = trimesh.Trimesh(V, T, process=False)
    k = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(T))
    p = np.asarray(V, float)[T]
    return k, np.bincount(k, np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])) / 6)


def no_slivers(V, T, lab, limit=0.01):
    """Without closed surfaces of practically no volume, left over by the boolean operations."""
    u, i = np.unique(np.ascontiguousarray(V, np.float32).view("V12").ravel(), return_inverse=True)
    k, v = shells(u.view(np.float32).reshape(-1, 3), i.reshape(-1)[T])
    keep = (np.abs(v) > limit)[k]
    return V, T[keep], lab[keep]


def write_stl(path, V, T, lab):
    a = np.zeros(len(T), _STL)
    a["v"] = V[T]
    n = np.cross(a["v"][:, 1] - a["v"][:, 0], a["v"][:, 2] - a["v"][:, 0])
    a["n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    a["a"] = lab
    path.write_bytes(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes())


def split(name, V, T, lab, paint, meta):
    """One kit.Mesh per paint area, as score.py wants them."""
    o = {}
    for i, (n, (colour, ref)) in enumerate(paint.items()):
        k = lab == i
        if k.any():
            u, t = np.unique(T[k], return_inverse=True)
            o[n] = Mesh(V[u], t.reshape(-1, 3), 1, name=n, colour=colour, ref=ref, solid=name, **meta)
    return o


def load(folder=OUT / "stl", whole=False):
    """Meshes of a saved folder: {paint area: Mesh}, or {solid: Mesh} with whole=True."""
    folder, o = pathlib.Path(folder), {}
    for p in json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        V, T = kit.read_stl(folder / p["file"])
        meta = dict(zone=p["zone"], link=p["link"])
        if whole:
            o[p["name"]] = Mesh(V, T, p["bodies"], name=p["name"], colour=p["colour"], ref=p["ref"], **meta)
        else:
            b = (folder / p["file"]).read_bytes()
            lab = np.frombuffer(b, _STL, len(T), 84)["a"]
            o.update(split(p["name"], V, T, lab, {k: tuple(v) for k, v in p["paint"].items()}, meta))
    return o


def carbon_uv(V):
    """Unrolled coordinates in mm (round the limb, up) for the weave."""
    p = loc(F_leg, V)
    thigh = p[:, 2] > -8
    c = np.where(thigh[:, None], ZT.C, ZS.AX0)
    r = np.where(thigh, ZT.RM, 16.0)
    a = np.arctan2(p[:, 1] - c[:, 1], p[:, 0] - c[:, 0])
    a = np.where(thigh, (a - np.radians(154.5)) % (2 * np.pi), (a + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi)        # cut in the joint of the two thigh panels; no jump on the calf strip
    return np.c_[a * r, p[:, 2]].astype(np.float32)


def save(S, temp, q):
    d, hi = OUT / "stl", temp / "hi"
    for f in (d, hi):
        f.mkdir(parents=True, exist_ok=True)
        for x in [*f.glob("*.stl"), *f.glob("*.npz")]:
            x.unlink()
    L = []
    assert set(S) == set(connections.WHAT), set(S) ^ set(connections.WHAT)
    for n, s in S.items():
        s.what = connections.WHAT[n]
        full = s.g
        s.g = full.simplify(0.0005)                           # only the slivers that the mesher leaves; more shows as facets in the reflections
        V, T, lab = no_slivers(*s.mesh())
        lab, paint = paint_extra(n, V, T, lab, s.paint)
        extra = dict(uv=carbon_uv(V)) if any(c == "carbon" for c, _ in paint.values()) else {}
        np.savez(hi / f"{n}.npz", v=V, t=T, lab=lab, **extra)
        s.volume = float(full.volume())
        for tol in (k * FINE.get(n, TOL) for k in (1, 0.7, 0.5, 0.25, 0)):          # a finer step if the simplified mesh pinches itself
            s.g = largest(full.simplify(tol))[0] if tol else full
            V, T, lab = no_slivers(*s.mesh())
            lab, _ = paint_extra(n, V, T, lab, s.paint)
            write_stl(d / f"{n}.stl", V, T, lab)
            u, t = kit.read_stl(d / f"{n}.stl")
            m = kit.Mesh(u, t)
            if m.tm().is_watertight and len(man(m).decompose()) == 1 and len(shells(u, t)[1]) == 1:
                break
            print(f"  {n}: pinched at tolerance {tol:.3f}")
        L.append(dict(file=f"{n}.stl", name=n, colour=s.colour, zone=s.zone, link=s.link, ref=s.paint[n][1], bodies=len(s.g.decompose()), kind="frame" if s.frame else "shell", what=s.what,
                      volume_mm3=round(s.volume, 1), triangles=len(T), paint={k: list(v) for k, v in paint.items()}))
    for m in build(FU.ghosts()[:1], q, quiet=True).values():  # the servo in the pelvis that turns the thigh: only for the x-ray picture
        np.savez(hi / f"{m.name}.npz", v=m.v, t=m.t, lab=np.zeros(len(m.t), np.uint16))
        G = [dict(name=m.name, kind="ghost", paint={m.name: [m.colour, ""]}, zone="thigh")]
    note = f"built at {q} mm, simplified to {TOL} mm. Paint areas: attribute bytes of each STL triangle = index in 'paint' ({{area: [colour class, id in parts-ref.json]}})"
    for f, P in ((d, L), (hi, L + G)):
        doc = dict(frame="world mm, left leg, mean concept stance; the right leg is its mirror image", note=note, parts=P)
        (f / "manifest.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(f.stat().st_size for f in d.iterdir()) / 1e6
    print(f"saved {len(L)} solids, {sum(p['triangles'] for p in L):,} triangles, {n:.1f} MB in {d}")


# ------------------------------------------------------------------ checks on the saved files
def check():
    M = load(whole=True)
    G = {n: man(m) for n, m in M.items()}
    doc = {p["name"]: p for p in json.loads((OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
    r = dict(solids=len(M), not_watertight=[], several_bodies={}, press_fits=[], overlaps=[], touching_or_close=[])
    for n, m in M.items():
        t = m.tm()
        if not t.is_watertight or not t.is_winding_consistent or t.volume <= 0 or G[n].status() != mf.Error.NoError:
            r["not_watertight"].append(n)
        k = max(len(G[n].decompose()), len(shells(m.v, m.t)[1]))
        if k != 1:
            r["several_bodies"][n] = k
    N, pairs = list(G), 0
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            pairs += 1
            if not close(G[a], G[b], 0.3):
                continue
            v = float((G[a] ^ G[b]).volume())
            fit = PRESS.get((a, b)) or PRESS.get((b, a))
            if v > 1e-3:
                (r["press_fits"] if fit else r["overlaps"]).append([a, b, round(v, 4), *([fit] if fit else [])])
            else:
                g = float(G[a].min_gap(G[b], 0.3))
                if g < 0.3 - 1e-6:
                    r["touching_or_close"].append([a, b, round(g, 3)])
    r["pairs_tested"] = pairs
    r["overlaps"].sort(key=lambda q: -q[2])
    r["touching_or_close"].sort(key=lambda q: q[2])
    r["volume_cm3"] = {n: round(G[n].volume() / 1000, 3) for n in N}
    kinds = {"shell": 0, "frame_resin": 0}
    for n, p in doc.items():
        if p["kind"] == "shell":
            kinds["shell"] += p["volume_mm3"] / 1000
        elif "resin" in p["what"]:
            kinds["frame_resin"] += p["volume_mm3"] / 1000
    r["resin_cm3_per_leg"] = {k: round(v, 1) for k, v in kinds.items()}
    print({k: r[k] for k in ("solids", "pairs_tested", "not_watertight", "several_bodies", "press_fits", "resin_cm3_per_leg")})
    print("overlaps", *r["overlaps"], sep="\n  ")
    print("closest", *r["touching_or_close"][:40], sep="\n  ")
    return r


@nb.njit(parallel=True, cache=True)
def _fill(V, T, lo, h, nx, ny, nz):
    """Voxel occupancy of a closed mesh: crossings of vertical rays."""
    o = np.zeros((nx, ny, nz), np.int8)
    for t in range(len(T)):
        a, b, c = V[T[t, 0]], V[T[t, 1]], V[T[t, 2]]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if ar == 0:
            continue
        s = 1 if ar > 0 else -1
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        for i in range(max(0, int(np.ceil((x0 - lo[0]) / h))), min(nx - 1, int(np.floor((x1 - lo[0]) / h))) + 1):
            for j in range(max(0, int(np.ceil((y0 - lo[1]) / h))), min(ny - 1, int(np.floor((y1 - lo[1]) / h))) + 1):
                x, y = lo[0] + i * h, lo[1] + j * h
                u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / ar
                v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / ar
                w = 1 - u - v
                if u >= 0 and v >= 0 and w >= 0:
                    z = u * a[2] + v * b[2] + w * c[2]
                    k = int(np.ceil((z - lo[2]) / h))
                    if k < nz:
                        o[i, j, max(k, 0)] -= s
    for i in nb.prange(nx):
        for j in range(ny):
            n = 0
            for k in range(nz):
                n += o[i, j, k]
                o[i, j, k] = 1 if n > 0 else 0
    return o


def wall(m, limits=(0.6, 0.8, 1.0, 1.2)):
    """Share of the volume in walls thinner than each limit (what a ball of that diameter cannot reach, rounded edges excluded), with the largest such place;
    'min_wall' = largest tested diameter for which less than 0.5 % of the volume and no place over 1 mm3 is lost."""
    V = m.v.astype(np.float64) + np.array([1.3e-4, 2.7e-4, 0])
    ext = np.ptp(V, axis=0)
    h = max(0.1, float((np.prod(ext + 1.2) / 3.0e7) ** (1 / 3)))
    lo = V.min(0) - 0.6
    n = np.ceil((V.max(0) + 0.6 - lo) / h).astype(int) + 1
    occ = _fill(V, m.t, lo, h, *map(int, n)) > 0
    D = nd.distance_transform_edt(np.pad(occ, 1))[1:-1, 1:-1, 1:-1] * h - h / 2
    vol, r = occ.sum() * h ** 3, dict(voxel=round(h, 3))
    best = 0.0
    for d in limits:
        core = D > d / 2 - 0.6 * h
        lost = occ & ~(nd.distance_transform_edt(~core) * h <= d / 2 + 0.12 + 0.4 * h) if core.any() else occ
        lab, k = nd.label(lost)
        sz = np.bincount(lab.ravel())[1:] * h ** 3 if k else np.zeros(1)
        i = int(sz.argmax())
        big, share = float(sz[i]), float(lost.sum() * h ** 3 / vol)
        if share < 0.005 and big < 1.0:
            best = d
        r[f"thinner_than_{d}"] = dict(percent=round(100 * share, 2), largest_mm3=round(big, 2), at=(lo + np.array(nd.center_of_mass(lab == i + 1)) * h).round(1).tolist() if big > 0.05 else None)
    r["min_wall"] = f">= {best}" if best else f"< {limits[0]}"
    return r


def walls():
    M, o = load(whole=True), {}
    doc = {p["name"]: p for p in json.loads((OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
    for n, m in M.items():
        if doc[n]["kind"] == "frame" and "resin" not in doc[n]["what"]:
            continue                                         # bought parts and metal
        o[n] = wall(m)
        print(f"{n:22s} min wall {o[n]['min_wall']:7s} " + "  ".join(f"<{k[13:]}: {v['percent']:.2f}% {v['largest_mm3']} mm3 {v['at'] or ''}" for k, v in o[n].items() if k.startswith("thin")), flush=True)
    return o


def score_leg():
    import score
    M = load()
    r = score.run(M, None, out=OUT / "overlay.png", spots=40)
    # numbers that belong beside MEAN whenever it is quoted
    r["close_up"] = {v: {k: o[k] for k in ("sil", "colour")} for v, o in score.run(M, None, views=["close_R", "close_L"], quiet=True)["views"].items()}
    r["one_fixed_pose"] = {k: v for k, v in score.run(M, None, stance="mean", quiet=True)["mean"].items() if k in ("sil", "colour")}
    r["notes"] = ["MEAN: five views, each with its own small pose correction of the leg (up to 1.55 deg, up to 5.5 mm at the hip); one_fixed_pose: without it",
                  "close_up is not in MEAN: same camera as the front picture, enlarged", "areas behind hand and pelvis are not counted"]
    base = json.loads((HERE / "baseline.json").read_text(encoding="utf-8"))
    r["shells_only"] = {k: v for k, v in score.run({n: m for n, m in M.items() if n not in FRAME}, None, quiet=True).items() if k in ("mean", "zones")}
    b = base.get("result", base)
    r["builder_baseline"] = dict(mean=b.get("mean"), views=b.get("views"))
    (OUT / "score.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r


FRAME = set()

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser()
    a.add_argument("--pitch", type=float, default=0.25)
    a.add_argument("--steps", nargs="+", default=["base", "slide", "save", "check", "walls", "score"])
    a.add_argument("--temp", type=pathlib.Path, default=TEMP)
    a = a.parse_args()
    t0 = time.time()
    f = OUT / "report.json"
    rep = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if "base" in a.steps:
        S, *extra = assemble(a.pitch)
        keep_base(S, extra, a.temp / "base.pkl")
    if "slide" in a.steps:
        S, (done, crumbs, room) = get_base(a.temp / "base.pkl")
        print(*done, sep="\n")
        print("frame to shells:", *room[:30], sep="\n  ")
        slide = knee_slide.apply(S)
        (OUT / "knee-slide.json").write_text(json.dumps(slide, ensure_ascii=False, indent=1), encoding="utf-8")
        ankle = ankle_slide.apply(S)
        (OUT / "ankle-slide.json").write_text(json.dumps(ankle, ensure_ascii=False, indent=1), encoding="utf-8")
        snap = snap_upper.apply(S)
        (OUT / "snap-upper.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
        snap = snap_lower.apply(S)
        (OUT / "snap-lower.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
        if "save" not in a.steps:
            raise SystemExit("slide needs save")
        save(S, a.temp, a.pitch)
        old = lambda x: any(isinstance(q, str) and q.startswith(("screw_", "set_")) and q not in S for q in (x.values() if isinstance(x, dict) else x))      # parts of the base that snap_*.py took out
        done, room = [x for x in done if not old(x)], [x for x in room if not old(x)]
        rep = dict(pitch=a.pitch, simplify_tolerance=TOL, welded=WELD, relieved=done, crumbs_dropped_mm3=crumbs, clearance_frame_to_shells_mm=room, held_without_fastener=FL.HELD)
    FRAME = {p["name"] for p in json.loads((OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"] if p["kind"] == "frame"}
    PRESS |= {(q[0], q[1]): q[2] for q in json.loads((OUT / "snap-upper.json").read_text(encoding="utf-8"))["press"]}
    if "check" in a.steps:
        rep["check"] = check()
    if "walls" in a.steps:
        rep["walls"] = walls()
    if "score" in a.steps:
        r = score_leg()
        rep["score_mean"] = {k: r["mean"][k] for k in ("sil", "colour", "dark", "outline", "border")}
    f.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{time.time() - t0:.0f} s")

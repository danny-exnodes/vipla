"""Verification of frame_upper.py against all shells.

    "$VIPLA_PY" frame_upper_check.py <temp folder> [--rays] [--ways] [--fine]
Without flags: overlaps, clearances, link closure, wall thickness, studs, assembly order, score, then out/frame-upper.json and out/frame-upper.png.
--rays  only: measure 'hit' and 'end' of every mount (numbers for mounts() in frame_upper.py)
--ways  only: straight ways out for the thigh shells, by voxels (0.35 mm)
Coordinates of all results: Fk (knee frame, see frame_upper.py)."""
import json
import math
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manifold3d as mf  # noqa: E402
import numba as nb  # noqa: E402
import numpy as np  # noqa: E402
import frame_upper as FU  # noqa: E402
import kit  # noqa: E402
import score  # noqa: E402
import zone_foot  # noqa: E402
import zone_knee  # noqa: E402
import zone_shin  # noqa: E402
import zone_thigh  # noqa: E402
from kit import COLOURS, F_leg, HERE, build, loc, pt, save  # noqa: E402

Fk, F_HIP = FU.Fk, FU.F_HIP
IK = np.linalg.inv(Fk)


# ------------------------------------------------------------------ geometry
def solid(m, perm=(0, 1, 2)):
    """Mesh (world) -> manifold in Fk; perm permutes the axes for sections."""
    v = (np.asarray(m.v, float) @ IK[:3, :3].T + IK[:3, 3])[:, list(perm)]
    s = np.linalg.det(IK[:3, :3]) * np.linalg.det(np.eye(3)[list(perm)])
    t = np.asarray(m.t)[:, ::-1] if s < 0 else np.asarray(m.t)
    return mf.Manifold(mf.Mesh(np.ascontiguousarray(v, np.float32), np.ascontiguousarray(t, np.uint32)))


def bb(m):
    return np.array(m.bounding_box())


def near(a, b, r=0.0):
    A, B = bb(a), bb(b)
    return np.linalg.norm(np.maximum(A[:3] - B[3:], B[:3] - A[3:]).clip(0)) <= r


def vol(a, b):
    return (a ^ b).volume() if near(a, b) else 0.0


def shell_parts(q):
    return [p for z in (zone_thigh, zone_knee, zone_shin, zone_foot) for p in z.parts(q)]


def edited(S, q=0.3, studs=True):
    """Shell solids with the holes (and studs) that frame_upper asks for."""
    S, info = dict(S), {}
    add, cut = FU.studs()
    for n, L in cut.items():
        for m in build(L, q, quiet=True).values():
            S[n] = S[n] - solid(m)
    for n, L in add.items() if studs else ():
        for k, m in build(L, q, quiet=True).items():
            m = solid(m)
            info[k] = dict(host=n, joined_mm3=round(vol(m, S[n]), 2))
            S[n] = S[n] + m
        info[k]["host_bodies"] = len([b for b in S[n].decompose() if b.volume() > 0.5])
    return S, info


# ------------------------------------------------------------------ rays
@nb.njit(parallel=True, cache=True)
def _hit(A, p, d, out):
    for i in nb.prange(len(A)):
        out[i] = -1.0
        ax, ay, az = A[i, 0, 0], A[i, 0, 1], A[i, 0, 2]
        e1x, e1y, e1z = A[i, 1, 0] - ax, A[i, 1, 1] - ay, A[i, 1, 2] - az
        e2x, e2y, e2z = A[i, 2, 0] - ax, A[i, 2, 1] - ay, A[i, 2, 2] - az
        hx, hy, hz = d[1] * e2z - d[2] * e2y, d[2] * e2x - d[0] * e2z, d[0] * e2y - d[1] * e2x
        a = e1x * hx + e1y * hy + e1z * hz
        if abs(a) < 1e-12:
            continue
        f = 1 / a
        sx, sy, sz = p[0] - ax, p[1] - ay, p[2] - az
        u = f * (sx * hx + sy * hy + sz * hz)
        if u < 0 or u > 1:
            continue
        qx, qy, qz = sy * e1z - sz * e1y, sz * e1x - sx * e1z, sx * e1y - sy * e1x
        v = f * (d[0] * qx + d[1] * qy + d[2] * qz)
        if v >= 0 and u + v <= 1:
            out[i] = f * (e2x * qx + e2y * qy + e2z * qz)


class Rays:
    def __init__(s, meshes):
        s.names = list(meshes)
        s.A = np.concatenate([loc(Fk, m.v)[m.t] for m in meshes.values()]).astype(np.float32)
        s.own = np.repeat(np.arange(len(s.names)), [len(m.t) for m in meshes.values()])
        s.o = np.empty(len(s.A))

    def __call__(s, p, d, n=16):
        _hit(s.A, np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d), s.o)
        k = np.nonzero(s.o > 1e-6)[0]
        k = k[np.argsort(s.o[k])][:n]
        return [(s.names[s.own[i]], round(float(s.o[i]), 2)) for i in k]


def rays(S):
    R = Rays(S)
    for m in FU.mounts():
        a, b, d = FU.basis(m.d)
        rim = [q[0] for r in (m.r, 0.6 * m.r) for k in range(12) for q in [R(m.root + r * (a * math.cos(k * math.pi / 6) + b * math.sin(k * math.pi / 6)), d, 1)] if q]
        hit = next((t for n, t in R(m.root, d) if n == m.host), None)
        print(f"{m.name:16s} {m.host:20s} hit {hit} (now {m.hit})  first wall under the rim {min(rim, key=lambda q: q[1]) if rim else None} (tower ends at {m.end})")


def walls(m, n=5000):
    """Wall thickness at random surface points (ray inwards along the normal), mm: 1 % and 5 % points and the share below 1.2."""
    A = loc(Fk, m.v)[m.t].astype(float)
    nr = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    nr *= np.sign(np.linalg.det(IK[:3, :3]))
    ar = np.linalg.norm(nr, axis=1)
    k = np.random.default_rng(0).choice(len(A), n, p=ar / ar.sum())
    B, o, t = A.astype(np.float32), np.empty(len(A)), []
    for i in k:
        d = -nr[i] / ar[i]
        _hit(B, A[i].mean(0) + 0.02 * d, d, o)
        q = o[o > 0.05]
        t.append((q.min() + 0.02) if len(q) else np.nan)
    t = np.array(t)
    c = A[k].mean(1)
    thin = c[t < 1.2]
    return dict(p1=round(float(np.nanpercentile(t, 1)), 2), p5=round(float(np.nanpercentile(t, 5)), 2), share_below_1_2=round(float(np.mean(t < 1.2)), 4)), thin


# ------------------------------------------------------------------ assembly
STEPS = (0.5, 1, 2, 3, 4.5, 6, 8, 10, 13, 16, 20, 25, 31, 38, 46, 56, 70)
O, I_, FR, RE = (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)
HIPD, POST = tuple(Fk[:3, :3].T @ F_HIP[:3, 0]), (0, -0.7507, 0.6607)
ORDER = [  # step, parts, way OUT (assembly goes the other way)
    ("knee servo", "knee_servo", O), ("4 ear screws", "screw_ear_1 screw_ear_2 screw_ear_3 screw_ear_4", O), ("horn with its screw", "knee_horn screw_horn", I_),
    ("link with sleeve (hangs on the horn)", "knee_link link_sleeve", I_), ("link screw", "screw_link", I_),
    ("black arch", "knee_arch", FU.D_ARCH), ("black suit", "thigh_inner_black", RE), ("slot tray with bracket", "knee_cap_slot knee_cap_bracket", FR), ("gap strip", "thigh_gap", I_),
    ("rear carbon", "thigh_carbon_rear", FU.D_CR), ("front carbon", "thigh_carbon_front", FU.D_CF), ("hip strut", "hip_strut", I_), ("white inner shell", "thigh_shell_inner", FU.D_IN),
    ("gold panel", "thigh_gold", I_), ("white outer shell with hip well, slot tray and insert", "thigh_shell_outer hip_well thigh_slot thigh_slot_insert", FU.D_OUT),
    ("knee module from below: shin head, block, lower pin, rear barrel, bar, outer sleeve", "shin_head knee_block knee_pin_lower knee_barrel_gap knee_barrel knee_link_bar knee_drum_out", (0, -0.2, -1)),
    ("upper pin", "knee_pin_upper", O), ("link dowel", "link_dowel", I_), ("outer neck", "knee_hub_out", O), ("inner neck", "knee_hub_in", (-1, -0.3, -0.15)),
    ("outer carrier", "carrier_out", O), ("inner carrier with sleeve", "carrier_in knee_drum_in", I_), ("carrier screws outer", "screw_carrier_upper_out screw_carrier_lower_out", O),
    ("carrier screws inner", "screw_carrier_upper_in screw_carrier_lower_in", I_), ("outer disc", "knee_disc_out", O), ("inner disc", "knee_disc_in", I_), ("skirt with gasket", "knee_skirt knee_cap_seat", FR),
    ("cap", "knee_cap", FR), ("centre post", "knee_post_frame", POST), ("post inlay", "knee_post_insert", POST),
    ("shin shell with strip and cups, from below", "shin_shell calf_strip cup_liner_out cup_liner_inn cup_rim_out cup_rim_inn cup_strut_out cup_strut_inn", (0.04, -0.5, -1)),
    ("cup screw outer", "screw_cup_out", O), ("cup screw inner", "screw_cup_in", I_), ("leg on the hip servo: 4 screws", "screw_hip_1 screw_hip_2 screw_hip_3 screw_hip_4", HIPD), ("hip disc", "hip_disc", HIPD)]


def way(group, fixed, d, A):
    """Largest overlap (mm3) with the parts already mounted on the straight way out."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    B = {n: bb(A[n]) for n in fixed}
    lo, hi = np.min([b[:3] for b in B.values()], 0), np.max([b[3:] for b in B.values()], 0)
    worst = (0.0, None, {})
    for t in STEPS:
        v, w, out = 0.0, {}, True
        for n in group:
            m = A[n].translate(tuple(d * t))
            b = bb(m)
            out &= not ((b[:3] < hi).all() and (lo < b[3:]).all())
            for f, c in B.items():
                if (b[:3] < c[3:]).all() and (c[:3] < b[3:]).all():
                    x = (m ^ A[f]).volume()
                    if x > 0.05:
                        v += x
                        w[f"{n} > {f}"] = round(x, 2)
        if v > worst[0]:
            worst = (round(v, 2), t, w)
        if out:
            break
    return worst


def assembly(A):
    have, R = ["thigh_bone"], []
    for step, g, d in ORDER:
        g = g.split()
        w = way(g, have, d, A)
        r = dict(step=step, parts=g, way_out=[round(float(v), 2) for v in d], worst_overlap_mm3=w[0], at_mm=w[1], ok=bool(w[0] < 0.3), touching=w[2])
        if g[0].startswith("screw"):                                                       # room for a driver, dia 3.8, 60 long
            u, r["driver_overlap_mm3"] = np.array(d, float) / np.linalg.norm(d), {}
            for n in g:
                v = np.asarray(A[n].to_mesh().vert_properties)[:, :3]
                c = v[(v @ u) > (v @ u).max() - 0.2].mean(0) + 0.1 * u
                a, b, _ = FU.basis(u)
                q = mf.Manifold.cylinder(60, 1.9, 1.9, 32).transform(np.c_[a, b, u, c])
                r["driver_overlap_mm3"][n] = round(sum(vol(q, A[f]) for f in have), 2)
            r["ok"] &= max(r["driver_overlap_mm3"].values()) < 0.3
        R.append(r)
        have += g
        print(f"  {'ok  ' if r['ok'] else 'FAIL'} {step:84s} {w[0]:6.2f} mm3 {w[2] or ''}", flush=True)
    return R


def ways(S, B):
    """For every thigh shell: directions (of 700) in which it leaves without entering another part by more than a voxel."""
    import scipy.ndimage as nd
    from PIL import Image, ImageDraw
    H, LO, N = 0.35, np.array([-34.0, -50, -52]), np.array([201, 241, 521])

    def occ(m):
        b = m.bounding_box()
        k0, k1 = max(0, int((b[2] - LO[2]) / H)), min(N[2] - 1, int((b[5] - LO[2]) / H) + 1)
        L = np.zeros((max(0, k1 - k0 + 1), N[1], N[0]), bool)
        for k in range(k0, k1 + 1):
            for p in m.slice(LO[2] + k * H + 1e-4).to_polygons():
                im = Image.new("1", (int(N[0]), int(N[1])))
                ImageDraw.Draw(im).polygon([tuple(a) for a in (np.asarray(p) - LO[:2]) / H], fill=1, outline=0)
                L[k - k0] ^= np.array(im)
        return k0, L
    A = {**B, **S}
    V = {n: occ(m) for n, m in A.items()}
    i = np.arange(700) + 0.5
    ph, th = np.arccos(1 - 2 * i / 700), math.pi * (1 + 5 ** 0.5) * i
    D = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
    have = ["thigh_bone"]
    for step, g, d in ORDER:
        g = g.split()
        if not g[0].startswith("screw"):
            F = np.zeros(N[::-1], bool)
            for n in have:
                k, L = V[n]
                F[k:k + len(L)] |= L
            E = nd.distance_transform_edt(F) * H
            P = np.concatenate([np.asarray(A[n].to_mesh().vert_properties)[:, :3] for n in g])
            P = P[np.random.default_rng(0).permutation(len(P))[:5000]]
            w = np.zeros(len(D))
            for t in STEPS:
                q = np.rint((P[None] + D[:, None] * t - LO) / H).astype(int)
                m = ((q >= 0) & (q < N)).all(-1)
                q = np.where(m[..., None], q, 0)
                w = np.maximum(w, np.where(m, E[q[..., 2], q[..., 1], q[..., 0]], 0).max(1))
            k = w < 0.36
            print(f"{step:60s} {k.sum():4d} of 700 free; mean {np.round(D[k].mean(0) / np.linalg.norm(D[k].mean(0)), 2) if k.any() else '-'}; used {np.round(np.array(d) / np.linalg.norm(d), 2)}", flush=True)
        have += g


# ------------------------------------------------------------------ picture
TINT = {"thigh_bone": (0.27, 0.51, 0.78), "knee_block": (0.93, 0.55, 0.18), "carrier_out": (0.62, 0.42, 0.75), "carrier_in": (0.62, 0.42, 0.75), "shin_head": (0.35, 0.68, 0.38), "shin_bone": (0.35, 0.68, 0.38),
        "knee_servo": (0.33, 0.36, 0.42), "knee_horn": (0.86, 0.75, 0.3), "knee_link": (0.85, 0.2, 0.25)}
METAL = (0.72, 0.76, 0.8)


def tint(n):
    return TINT.get(n, METAL)


def picture(MS, MB, path, extra=None):
    """X-ray over the concept images and four sections."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, PathPatch
    from matplotlib.path import Path
    f = plt.figure(figsize=(19.4, 11.4), facecolor="white")
    g = f.add_gridspec(2, 5, width_ratios=[1, 1, 1, 1.12, 1.12], hspace=0.2, wspace=0.13, left=0.01, right=0.99, top=0.89, bottom=0.055)
    names = [n for n in MB if not n.startswith("ghost")]
    sc = score.Scene({n: MB[n] for n in names})
    for i, (v, t) in enumerate((("full_L", "from the front, left leg"), ("side2", "from the side"), ("back_L", "from behind"))):
        c = kit.uv(v, pt(Fk, [[3, -4, 44]]))[0]
        h, w = 500, 215
        x0, y0 = int(c[0] - w / 2), int(c[1] - h / 2)
        ib, _ = score._raster(sc.V, sc.T, kit.camera(v)[0], x0, y0, w, h)
        S3 = 3
        M = np.diag([S3, S3, 1.0]) @ kit.camera(v)[0]
        ib, _ = score._raster(sc.V, sc.T, M, x0 * S3, y0 * S3, w * S3, h * S3)
        hit = ib >= 0
        tr = sc.T[np.where(hit, ib, 0)]
        a, b, d = (sc.V[tr[..., k]] for k in range(3))
        n = np.cross(b - a, d - a)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        ax = kit.camera(v)[0][2, :3]
        ax = ax / np.linalg.norm(ax)
        l = -ax + np.array([0, 0, 0.8])
        sh = 0.45 + 0.6 * np.clip(-np.sign(n @ ax) * (n @ (l / np.linalg.norm(l))), 0, 1)
        col = np.array([tint(k) for k in names])[sc.of[np.where(hit, ib, 0)]] * sh[..., None]
        from PIL import Image
        im = np.array(Image.fromarray(score.reference(v)[1][y0:y0 + h, x0:x0 + w]).resize((w * S3, h * S3), Image.LANCZOS)) / 255 * 0.75 + 0.2
        o = sc.of[np.where(hit, ib, 0)] * hit + hit
        ed = np.zeros_like(hit)
        ed[1:] |= o[1:] != o[:-1]
        ed[:, 1:] |= o[:, 1:] != o[:, :-1]
        im = np.where(hit[..., None], 0.12 * im + 0.88 * col, im)
        im[ed] *= 0.35
        p = f.add_subplot(g[:, i])
        p.imshow(im.clip(0, 1))
        p.set_title("Seen through the concept,\n" + t, fontsize=12)
        p.axis("off")
    cuts = [("y", -8.0, (-30, 30, -26, 34), "Across both knee axes (y = -8)", (0, 2, 1)), ("x", -6.2, (-34, 26, -26, 34), "Through the inner lugs and gear teeth (x = -6.2)", (1, 2, 0)),
            ("x", -11.7, (-34, 28, -5, 57), "Through the link (x = -11.7)", (1, 2, 0)), ("z", 44.0, (-31, 31, -36, 26), "Through the servo shaft (z = 44)", (0, 1, 2))]
    for i, (a, c, lim, t, perm) in enumerate(cuts):
        p = f.add_subplot(g[i // 2, 3 + i % 2])
        for D, own in ((MS, False), (MB, True)):
            for n, m in D.items():
                q = solid(m, perm)
                b = q.bounding_box()
                if n.startswith("ghost") or not b[2] < c < b[5]:
                    continue
                pl = q.slice(c).to_polygons()
                if not len(pl):
                    continue
                V = np.concatenate([np.r_[k, k[:1]] for k in pl])
                C = np.concatenate([[1] + [2] * (len(k) - 1) + [79] for k in pl])
                fc = tint(n) if own else tuple(v / 255 for v in COLOURS[m.colour])
                p.add_patch(PathPatch(Path(V, C), fc=fc, ec="k", lw=0.5 if own else 0.25))
        p.set_xlim(lim[0], lim[1])
        p.set_ylim(lim[2], lim[3])
        p.set_aspect("equal")
        p.set_facecolor((0.95, 0.96, 0.98))
        p.grid(lw=0.3, color="0.8")
        p.set_axisbelow(True)
        p.set_title(t, fontsize=11)
        p.set_xlabel({"y": "x: inner side - outer side, mm", "x": "y: rear - front, mm", "z": "x: inner side - outer side, mm"}[a], fontsize=9)
        p.tick_params(labelsize=8)
    L = [("thigh bone", "thigh_bone"), ("knee block", "knee_block"), ("disc carriers", "carrier_in"), ("shin head", "shin_head"), ("servo STS3032", "knee_servo"), ("servo horn", "knee_horn"), ("link", "knee_link"), ("pins, screws", "x")]
    f.legend(handles=[Patch(fc=tint(k), ec="k", lw=0.5, label=t) for t, k in L] + [Patch(fc=(0.91, 0.92, 0.93), ec="k", lw=0.5, label="shells: concept colours")], loc="upper center", ncol=9, fontsize=11, frameon=False)
    f.savefig(path, dpi=100)
    plt.close(f)


# ------------------------------------------------------------------ main
MIN_CM3 = dict(thigh_bone=15, knee_block=4, carrier_out=0.9, carrier_in=0.9, shin_head=2, knee_servo=7.5, knee_horn=0.4, knee_link=0.2)      # guards against parts that vanish in the mesher


def main(tmp, q):
    t0 = time.time()
    B = build(FU.parts(q), q)
    save(B, tmp / "out")
    SM = build(shell_parts(q), q)
    sound = kit.check(B, clash=False)["problems"]                                           # open meshes, loose bodies
    sound += [f"{n}: only {B[n].tm().volume / 1000:.2f} cm3, expected at least {v}" for n, v in MIN_CM3.items() if B[n].tm().volume < 1000 * v]
    if sound:
        raise SystemExit(f"frame parts are broken, nothing else was checked: {sound}")
    f = {n: solid(m) for n, m in B.items()}
    s, _ = edited({n: solid(m) for n, m in SM.items()}, studs=False)
    res = dict(pitch=q, sound="all frame parts watertight, one body each, volumes as expected", frame="Fk of frame_upper.py = knee frame, x outer +, y front, z up, knee disc centre at y -8 z 0; mm")

    # overlaps and clearances
    N = list(f)
    ov = [(round(vol(f[a], f[b]), 2), a, b) for i, a in enumerate(N) for b in N[i + 1:]] + [(round(vol(f[a], s[b]), 2), a, b) for a in N for b in s]
    res["overlaps_mm3"] = [x for x in sorted(ov, reverse=True) if x[0] > 0.02]
    print("overlaps", res["overlaps_mm3"])
    gap = lambda a, b, r=1.5: round(a.min_gap(b, r), 2) if near(a, b, r) else r
    main_ = ["thigh_bone", "knee_block", "carrier_out", "carrier_in", "shin_head", "knee_servo", "knee_horn", "knee_link"]
    g = sorted((gap(f[a], s[b]), a, b) for a in main_ for b in s if near(f[a], s[b], 1.5))
    res["clearance_to_shells_mm"] = {a: dict((b, x) for x, k, b in g if k == a and x < 1.0) for a in main_}
    res["screw_heads_to_shells_mm"] = sorted((gap(f[a], s[b], 1.0), a, b) for a in N if a not in main_ for b in s if near(f[a], s[b], 1.0) and gap(f[a], s[b], 1.0) < 0.3)
    mov = [("thigh_bone", "knee_block"), ("knee_block", "shin_head"), ("thigh_bone", "shin_head"), ("thigh_bone", "knee_link"), ("knee_block", "knee_link"), ("carrier_in", "knee_link"), ("thigh_bone", "knee_servo"), ("knee_servo", "knee_link"),
           ("thigh_bone", "knee_horn"), ("knee_link", "screw_horn"), ("carrier_in", "knee_block"), ("carrier_out", "knee_block")]
    res["clearance_inside_mm"] = {f"{a} - {b}": gap(f[a], f[b]) for a, b in mov}
    print("smallest gaps to shells", g[:12])
    print("inside", res["clearance_inside_mm"])

    # link closure from the built meshes: centres of the two holes against dowel and sleeve
    mid = lambda n: loc(Fk, B[n].v).min(0) / 2 + loc(Fk, B[n].v).max(0) / 2
    a, b = mid("link_dowel")[1:], mid("link_sleeve")[1:]
    crank = np.linalg.norm(b - FU.S)
    k = (FU.PH - FU.PB) / FU.LINK
    lever = lambda c, p, sgn: abs((p - c)[0] * k[1] - (p - c)[1] * k[0])
    res["link"] = dict(hole_distance_mm=round(FU.LINK, 3), pin_distance_measured_mm=round(float(np.linalg.norm(a - b)), 3), closure_error_mm=round(abs(float(np.linalg.norm(a - b)) - FU.LINK), 3),
                       crank_mm=round(float(crank), 3), arm_mm=FU.ARM, crank_deg=FU.CRANK_DEG, arm_deg=FU.ARM_DEG, tilt_of_the_link_deg=round(math.degrees(math.atan2(0.4, FU.LINK)), 2),
                       lever_at_servo_mm=round(float(lever(FU.S, FU.PH, 1)), 2), lever_at_block_mm=round(float(lever(FU.U, FU.PB, 1)), 2), pin_on_block_yz=np.round(FU.PB, 3).tolist(), pin_on_horn_yz=np.round(FU.PH, 3).tolist(), servo_shaft_yz=np.round(FU.S, 3).tolist())
    print("link", res["link"])

    # walls, volumes, cable, hip servo
    res["walls"] = {}
    for n in ("thigh_bone", "knee_block", "carrier_out", "carrier_in", "shin_head"):
        res["walls"][n], thin = walls(B[n])
        print("walls", n, res["walls"][n], "thin at", np.round(thin[:: max(1, len(thin) // 6)], 1).tolist()[:6])
    res["volume_cm3"] = {n: round(float(m.tm().volume) / 1000, 3) for n, m in B.items()}
    G = {n: solid(m) for n, m in build(FU.ghosts(), 0.3, quiet=True).items()}
    al = {**s, **f}
    res["cable_path"] = dict(diameter=3.2, overlaps_mm3={n: round(vol(G["ghost_cable"], m), 2) for n, m in al.items() if vol(G["ghost_cable"], m) > 0.02}, smallest_gap_mm=min(gap(G["ghost_cable"], m) for m in al.values()))
    res["hip_servo_as_assumed"] = {n: round(vol(G["ghost_hip_servo"], m), 1) for n, m in al.items() if vol(G["ghost_hip_servo"], m) > 0.05 and not n.startswith("screw_hip")}
    print("cable", res["cable_path"], "hip servo against", res["hip_servo_as_assumed"])
    try:                                                                                    # the other half of the frame, if it is there
        import frame_lower as FL
        LB = build(FL.parts(q), q, quiet=True)
        x = {f"{a} - {b}": round(vol(f[a], solid(m)), 2) for b, m in LB.items() for a in N if vol(f[a], solid(m)) > 0.02}
        res["overlaps_with_frame_lower_mm3"] = x
        c = solid(LB["shin_bone"]).translate((0, 0, 0)) + f["shin_head"]
        res["shin_bone_joined"] = dict(bodies=len([b for b in c.decompose() if b.volume() > 0.5]))
        print("frame_lower", x, res["shin_bone_joined"])
    except Exception as e:
        LB = {}
        res["overlaps_with_frame_lower_mm3"] = f"not checked: {type(e).__name__} {e}"
        print(res["overlaps_with_frame_lower_mm3"])

    # studs and assembly on coarser shells
    qs = 0.42
    A = {n: solid(m) for n, m in build(shell_parts(qs), qs, quiet=True).items()}
    A, res["studs"] = edited(A)
    st = {k: v for k, v in res["studs"].items() if v["joined_mm3"] < 1.0 or v.get("host_bodies", 1) != 1}
    print("studs", len(res["studs"]), "weak or loose:", st)
    fs = {n: solid(m) for n, m in build(FU.parts(0.3), 0.3, quiet=True).items()}
    res["stud_overlaps_with_frame_mm3"] = [x for x in sorted(((round(vol(A[n], m), 2), n, k) for n in {v["host"] for v in res["studs"].values()} for k, m in fs.items()), reverse=True) if x[0] > 0.05]
    print("studded shells against the frame", res["stud_overlaps_with_frame_mm3"])
    res["assembly"] = assembly({**A, **fs})
    print("time", round(time.time() - t0))

    # taking the knee servo out of the finished leg: hip disc, outer shell, gold, inner shell and rear carbon come off first, the rest stays
    al = {**A, **fs}
    off = ["hip_disc", "thigh_shell_outer", "hip_well", "thigh_slot", "thigh_slot_insert", "thigh_gold", "thigh_shell_inner", "thigh_carbon_rear"]
    have = [n for _, g_, _ in ORDER for n in g_.split() if n not in off] + ["thigh_bone"]
    res["servo_service"] = dict(taken_off_first=off, steps=[])
    for g_, d in ((["hip_disc"], HIPD), (off[1:5], FU.D_OUT), (["thigh_gold"], I_), (["thigh_shell_inner"], FU.D_IN), (["thigh_carbon_rear"], FU.D_CR), (["screw_link"], I_), (["screw_horn"], I_), (["screw_ear_1", "screw_ear_2", "screw_ear_3", "screw_ear_4"], O), (["knee_servo"], O)):
        left = [n for n in have if n not in g_] + off[off.index(g_[-1]) + 1:] if g_[0] in off else [n for n in have if n not in g_]
        w = way(g_, left, d, al)
        res["servo_service"]["steps"].append(dict(parts=g_, way_out=[round(float(v), 2) for v in d], worst_overlap_mm3=w[0], touching=w[2]))
        have = [n for n in have if n not in g_]
        print("  service", g_[0], w)

    # score with and without the frame
    S = zone_thigh.for_score(SM)
    r0, r1 = score.run(S, None, quiet=True), score.run({**S, **B}, None, quiet=True)
    res["score_whole_leg"] = {k: dict(shells=r0["mean"][k], with_frame=r1["mean"][k], change=round(r1["mean"][k] - r0["mean"][k], 4)) for k in ("sil", "colour", "dark")}
    res["score_views"] = {v: {k: [round(r["views"][v][k], 4) for r in (r0, r1)] for k in ("sil", "colour")} for v in r0["views"]}
    al = {**S, **B}
    sc, cnt = score.Scene(al), {}
    for v in score.DEFAULT[None]:
        ib, _ = score._raster(sc.V, sc.T, kit.camera(v)[0], 0, 0, score.W, score.H)
        L = score.reference(v)[0]
        k = ib >= 0
        o = np.where(k, sc.of[np.where(k, ib, 0)], -1)
        own = o >= len(S)
        mm = kit.px_mm(v) ** 2
        want = score.P_CLS[np.where(L == 255, 0, L)]
        cnt[v] = dict(on_the_leg=round(float((own & (L > 0) & (L < 255)).sum()) / mm, 1), of_that_over_dark_parts=round(float((own & (L > 0) & (L < 255) & np.isin(want, (2, 3, 4))).sum()) / mm, 1),
                      over_background=round(float((own & (L == 0)).sum()) / mm, 1), in_ignored_area=round(float((own & (L == 255)).sum()) / mm, 1))
    res["visible_frame_mm2"] = cnt
    print("score", res["score_whole_leg"])
    print("visible", cnt)
    a = lambda p: dict(leg=loc(F_leg, pt(F_HIP, p)).round(2).tolist(), world=pt(F_HIP, p).round(2).tolist())
    res["hip"] = dict(axis_direction_world=F_HIP[:3, 0].round(4).tolist(), axis_direction_leg=(np.linalg.inv(F_leg[:3, :3]) @ F_HIP[:3, 0]).round(4).tolist(), disc_face=a([0, 0, 0]), horn_outer_face=a([FU.HIP_PLATE[0], 0, 0]), case_bottom=a([FU.HIP_PLATE[0] - 33.1, 0, 0]))
    picture(SM, {**B, **{n: m for n, m in LB.items() if n == "shin_bone"}}, HERE / "out/frame-upper.png")
    (HERE / "out/frame-upper.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tmp = pathlib.Path(sys.argv[1])
    if "--rays" in sys.argv:
        rays(build(shell_parts(0.3), 0.3))
    elif "--ways" in sys.argv:
        ways(edited({n: solid(m) for n, m in build(shell_parts(0.42), 0.42).items()}, studs=False)[0], {n: solid(m) for n, m in build(FU.parts(0.3), 0.3).items()})
    else:
        main(tmp, 0.24 if "--fine" in sys.argv else 0.3)

"""Verification of frame_lower.py: overlaps, clearances, rod closure, walls, assembly order, score, picture.

    "$VIPLA_PY" frame_lower_check.py [step ...] [--pitch 0.3]      # steps: gaps rods walls score picture (default: all, some minutes)
Every step writes its numbers into out/frame-lower.json; the assembly order is in build_order.py and insert_frame.py; picture writes out/frame-lower.png. Lengths in mm, volumes in mm3."""
import json
import math
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402
import scipy.ndimage as nd  # noqa: E402
from scipy.optimize import fsolve  # noqa: E402
import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
import kit  # noqa: E402
import score  # noqa: E402
import zone_foot  # noqa: E402
import zone_knee  # noqa: E402
import zone_shin  # noqa: E402
import zone_thigh  # noqa: E402
from kit import COLOURS, F_ankle, F_foot, F_leg, build, check, ev, loc, pt  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "out"
RES = {}
RESIN = ["shin_bone", "servo_clamp_top", "servo_clamp_mid", "ankle_cross", "foot_riser", "foot_base"]


# ------------------------------------------------------------------ meshes
def man(m):
    return mf.Manifold(mf.Mesh(m.v, m.t.astype(np.uint32)))


def bb(g):
    b = g.bounding_box()
    return np.array(b[:3]), np.array(b[3:])


def zones(q, names=("thigh", "knee", "shin", "foot")):
    M = {}
    for n in names:
        z = dict(thigh=zone_thigh, knee=zone_knee, shin=zone_shin, foot=zone_foot)[n]
        try:
            P = z.parts(q)
        except TypeError:
            P = z.parts()
        M.update(build(P, q, quiet=True))
    return M


def mounted(M, q, sources):
    """Shells with the studs joined and the passages cut."""
    G = {n: man(m) for n, m in M.items()}
    for add, cut in sources:
        for D, sign in ((cut, -1), (add, 1)):
            for n, L in D.items():
                if n in G:
                    for m in build(L, q, quiet=True).values():
                        G[n] = G[n] - man(m) if sign < 0 else G[n] + man(m)
    return G


def table(A, B, lim, same=False):
    """[(a, b, overlap volume, smallest gap)] of all pairs closer than lim."""
    R, BA, BB, K = [], {n: bb(g) for n, g in A.items()}, {n: bb(g) for n, g in B.items()}, list(A)
    for i, a in enumerate(K):
        for b in K[i + 1:] if same else B:
            if (BA[a][0] - lim < BB[b][1]).all() and (BB[b][0] - lim < BA[a][1]).all():
                v = float((A[a] ^ B[b]).volume())
                g = 0.0 if v > 1e-4 else float(A[a].min_gap(B[b], lim))
                if v > 1e-4 or g < lim - 1e-6:
                    R.append((a, b, round(v, 3), round(g, 2)))
    return R


JOINTS = {("foot_base", h.host) for h in FL.mounts()} | {(f"ankle_hub_{t}", s) for t in ("out", "in") for s in ("ankle_column", f"ankle_disc_{t}")}     # plug joints: play 0.05


def gaps(q):
    B = build(FL.parts(q), q, quiet=True)
    c = check(B)
    print("frame alone:", c)
    M = zones(q, ("knee", "shin", "foot"))
    FB, G = {n: man(m) for n, m in B.items()}, mounted(M, q, [FL.studs(), FU.studs()])
    for D, K in ((FB, dict.fromkeys(FL.IN_THE_WAY, FL.drive_way())), (G, FL.cover_pockets())):              # the cuts of assemble.py
        for n, k in K.items():
            D[n] = D[n] - k
    split = {n: len(g.decompose()) for n, g in G.items() if len(g.decompose()) != M[n].bodies}
    T = table(FB, G, 1.0)
    U = {n: man(m) for n, m in build(FU.parts(q), q, quiet=True).items()}
    TU, TI = table(FB, U, 1.0), table(FB, FB, 0.6, True)
    TG = table({n: man(m) for n, m in build(FL.ghosts(), q, quiet=True).items()}, {**FB, **G, **U}, 1.0)
    fixed = lambda r: (r[0], r[1]) in JOINTS or "screw" in r[0] or "ball_stud" in r[0]
    clr, joints = [r for r in T if not fixed(r)], [r for r in T if fixed(r)]
    RES["frame_alone"] = c
    RES["overlap_with_shells_mm3"] = dict(clearance_pairs=round(sum(r[2] for r in clr), 3), plug_joints_and_screws=round(sum(r[2] for r in joints), 3), pairs=[r for r in T if r[2] > 0])
    RES["clearance_to_shells_mm"] = {f"{a} - {b}": g for a, b, v, g in sorted(clr, key=lambda r: r[3])}
    RES["play_in_joints_mm"] = {f"{a} - {b}": g for a, b, v, g in sorted(joints, key=lambda r: r[3])}
    RES["to_frame_upper"] = {f"{a} - {b}": dict(overlap=v, gap=g) for a, b, v, g in TU}
    RES["inside_frame_mm"] = {f"{a} - {b}": g for a, b, v, g in sorted(TI, key=lambda r: r[3])}
    RES["cable_way_mm"] = {b: g for a, b, v, g in TG}
    RES["shells_split_by_the_mounts"] = split
    RES["volume_cm3"] = {n: round(g.volume() / 1000, 2) for n, g in FB.items() if g.volume() > 300}
    RES["resin_cm3"] = round(sum(FB[n].volume() for n in RESIN) / 1000, 1)
    for k in ("overlap_with_shells_mm3", "to_frame_upper", "cable_way_mm", "shells_split_by_the_mounts", "volume_cm3", "resin_cm3"):
        print(k, RES[k])
    print("smallest clearances", list(RES["clearance_to_shells_mm"].items())[:14])


# ------------------------------------------------------------------ rods: closure of the straight pose and first-order motion
def rods(q):
    A, ft = np.linalg.inv(F_leg) @ F_ankle, np.linalg.inv(F_ankle) @ F_foot
    r = {}

    def rot(u, a):
        c, s = math.cos(a), math.sin(a)
        K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0.0]])
        return np.eye(3) + s * K + (1 - c) * K @ K

    def foot(p, pitch, roll):
        c = np.array([0, 0, FL.Z_ROLL])
        return A[:3, :3] @ (rot((1, 0, 0), pitch) @ (rot((0, 1, 0), roll) @ (p - c) + c)) + A[:3, 3]

    S = {"up": FL.UP, "lo": FL.LO}
    P0 = {k: ft[:3, :3] @ FL.FEET[k] + ft[:3, 3] for k in S}
    L = {k: float(np.linalg.norm(np.subtract(*FL.rod_ends(s)))) for k, s in S.items()}

    def crank(s, a):
        a = a + s.rest
        return s.p([s.side * FL.R_CRANK * math.cos(a), FL.SV["shaft"] + FL.R_CRANK * math.sin(a), FL.EYE_H])

    def solve(a_up, a_lo):
        x = fsolve(lambda v: [np.linalg.norm(crank(S[k], a) - foot(P0[k], *v)) - L[k] for k, a in (("up", a_up), ("lo", a_lo))], [0.02, -0.02], xtol=1e-7)
        return np.degrees(x)
    x0, e = solve(0, 0), math.radians(1)
    Jp, Jr = (solve(e, e) - solve(-e, -e)) / 2, (solve(e, -e) - solve(-e, e)) / 2
    for k, s in S.items():
        a, b = FL.rod_ends(s)
        u, ax_f = (b - a) / np.linalg.norm(b - a), (np.linalg.inv(F_leg) @ F_foot)[:3, 0]
        ang = lambda v: round(math.degrees(math.acos(float(np.clip(v @ u, -1, 1)))), 1)
        free = L[k] - 2 * FL.R_EYE
        r[k] = dict(length_between_balls=round(L[k], 2), crank_to_rod_deg=ang(s.M[:3, 0] * s.side), eye_tilt_at_horn_deg=round(abs(90 - ang(s.M[:3, 2])), 1), eye_tilt_at_foot_deg=round(abs(90 - ang(ax_f)), 1),
                    buckling_load_N=round(math.pi ** 2 * 200e3 * math.pi * FL.D_ROD ** 4 / 64 / free ** 2, 0), in_front_of_pitch_axis=round(float(P0[k][1]), 2), beside_roll_axis=round(float(P0[k][0] - FL.XC), 2))
    r["straight_pose_solved_from_rod_lengths"] = dict(pitch_deg=round(float(x0[0]), 6), roll_deg=round(float(x0[1]), 6))
    r["per_servo_degree_pitch_roll"] = dict(both_arms_same_way=[round(float(v), 3) for v in Jp], arms_opposite=[round(float(v), 3) for v in Jr])
    r["force_at_crank_N"] = {n: round(t * 98.07 / FL.R_CRANK, 1) for n, t in dict(rated=0.75, stall=2.3).items()}
    r["ankle_pitch_torque_kgcm_at_rated"] = round(2 * 0.75 / FL.R_CRANK * float(np.mean([P0[k][1] for k in S])), 2)
    RES["rods"] = r
    print(json.dumps(r, indent=1))


# ------------------------------------------------------------------ walls: share of a part lost when it is opened with a ball
def walls(q):
    P = {p.name: p for p in FL.parts(q)}
    fr = dict(shin_bone=F_leg, servo_clamp_top=F_leg, servo_clamp_mid=F_leg, ankle_cross=F_ankle, foot_riser=F_foot, foot_base=F_foot)
    W = {}
    for n, F in fr.items():
        h = 0.25 if n in ("shin_bone", "foot_base") else 0.16
        v = loc(F, build([P[n]], 0.4, quiet=True)[n].v)
        lo, hi = v.min(0) - 1, v.max(0) + 1
        g = [np.arange(lo[i], hi[i], h) for i in range(3)]
        occ = np.zeros([len(a) for a in g], bool)
        for k in range(0, len(g[0]), 24):
            G = np.stack(np.meshgrid(g[0][k:k + 24], g[1], g[2], indexing="ij"), -1)
            occ[k:k + 24] = (ev(P[n].shape, pt(F, G.reshape(-1, 3))) < 0).reshape(G.shape[:3])
        W[n] = {}
        for d in (1.2, 2.0):
            r = d / 2 - 0.03
            lost = occ & ~(nd.distance_transform_edt(~(nd.distance_transform_edt(occ) * h > r)) * h <= r + 0.12)
            lab, m = nd.label(lost)
            sz = nd.sum(lost, lab, range(1, m + 1)) * h ** 3 if m else np.zeros(0)
            W[n][f"thinner_than_{d}"] = dict(percent=round(100 * float(lost.sum() / occ.sum()), 1), largest_mm3_at=[
                (round(float(sz[a]), 1), (lo + np.array(nd.center_of_mass(lost, lab, int(a) + 1)) * h).round(1).tolist()) for a in np.argsort(-sz)[:3]])
        print(n, W[n], flush=True)
    RES["walls"] = W


# ------------------------------------------------------------------ score
def scores(q):
    M = zones(q)
    G, H = mounted(M, q, [FL.studs()]), {}
    for n, m in M.items():
        k = G[n].to_mesh()
        H[n] = kit.Mesh(np.asarray(k.vert_properties)[:, :3], np.asarray(k.tri_verts).astype(np.int32), m.bodies, name=m.name, colour=m.colour, zone=m.zone, link=m.link, ref=m.ref)
    B, U = build(FL.parts(q), q, quiet=True), build(FU.parts(q), q, quiet=True)
    al, fs = {**H, **B}, zone_thigh.for_score
    f = lambda r: {"MEAN": r["mean"], **r["views"], **{"zone " + z: o for z, o in r["zones"].items()}}
    a, b, c = (f(score.run(x, None, quiet=True)) for x in (fs(M), {**fs(H), **B}, {**fs(H), **B, **U}))
    row = lambda o: [round(100 * o["sil"], 2), round(100 * o["colour"], 2)]
    RES["score"] = {k: dict(shells=row(a[k]), with_lower_frame=row(b[k]), with_both_frames=row(c[k]), change_by_lower_frame=[round(100 * (b[k][i] - a[k][i]), 3) for i in ("sil", "colour")]) for k in a}
    RES["score_note"] = "[outline IoU %, colour %]; whole leg, all four zones; from the second column on the shells carry the studs and holes of frame_lower.studs()"
    S, vis, nm = score.Scene(al), {}, list(al)
    for v in score.DEFAULT[None]:
        ib, _ = score._raster(S.V, S.T, kit.camera(v)[0], 0, 0, score.W, score.H)
        o = np.where(ib >= 0, S.of[np.where(ib >= 0, ib, 0)], -1)
        for i in np.unique(o[o >= 0]):
            if nm[int(i)] in B:
                vis.setdefault(nm[int(i)], {})[v] = round(float((o == i).sum()) / kit.px_mm(v) ** 2, 2)
    RES["visible_frame_mm2"] = vis
    for k, v in RES["score"].items():
        print(f"{k:12s} {v}")
    print("visible frame, mm2:", vis)


# ------------------------------------------------------------------ picture
TINT = {"shin_bone": (70, 130, 200), "shin_head": (120, 190, 140), "servo_clamp": (90, 190, 210), "ankle_servo": (80, 86, 104), "ankle_horn": (215, 185, 70), "ankle_rod": (215, 50, 60), "ankle_cross": (240, 145, 45), "ankle_hub": (150, 95, 190),
        "foot_riser": (105, 175, 80), "foot_base": (45, 135, 125), "ghost": (220, 120, 210)}


def tint(n):
    return next((tuple(v / 255 for v in c) for k, c in TINT.items() if n.startswith(k)), (0.72, 0.76, 0.8))


def picture(q):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, PathPatch
    from matplotlib.path import Path
    from PIL import Image
    M = zones(q, ("knee", "shin", "foot"))
    G = mounted(M, q, [FL.studs(), FU.studs()])
    B = build(FL.parts(q) + [p for p in FU.parts(q) if p.name == "shin_head"], q, quiet=True)
    gh = build(FL.ghosts(), q, quiet=True)
    fig = plt.figure(figsize=(23.5, 11.2), facecolor="white")
    gs = fig.add_gridspec(2, 6, width_ratios=[1.3, 1.3, 1.3, 1.1, 1.1, 1.1], hspace=0.2, wspace=0.13, left=0.005, right=0.993, top=0.87, bottom=0.05)
    names, sc = list(B), score.Scene(B)
    for i, (v, t) in enumerate((("full_L", "from the front, left leg"), ("side2", "from the side"), ("back_L", "from behind"))):
        c = kit.uv(v, pt(F_leg, [[2, -8, -78]]))[0]
        h, w, S3 = 440, 215, 3
        x0, y0 = int(c[0] - w / 2), int(c[1] - h / 2)
        ib, _ = score._raster(sc.V, sc.T, np.diag([S3, S3, 1.0]) @ kit.camera(v)[0], x0 * S3, y0 * S3, w * S3, h * S3)
        hit = ib >= 0
        tr = sc.T[np.where(hit, ib, 0)]
        a, b, d = (sc.V[tr[..., k]] for k in range(3))
        n = np.cross(b - a, d - a)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        ax = kit.camera(v)[0][2, :3]
        ax = ax / np.linalg.norm(ax)
        li = -ax + np.array([0, 0, 0.8])
        sh = 0.45 + 0.6 * np.clip(-np.sign(n @ ax) * (n @ (li / np.linalg.norm(li))), 0, 1)
        col = np.array([tint(k) for k in names])[sc.of[np.where(hit, ib, 0)]] * sh[..., None]
        im = np.array(Image.fromarray(score.reference(v)[1][y0:y0 + h, x0:x0 + w]).resize((w * S3, h * S3), Image.LANCZOS)) / 255 * 0.75 + 0.2
        o = sc.of[np.where(hit, ib, 0)] * hit + hit
        ed = np.zeros_like(hit)
        ed[1:] |= o[1:] != o[:-1]
        ed[:, 1:] |= o[:, 1:] != o[:, :-1]
        im = np.where(hit[..., None], 0.1 * im + 0.9 * col, im)
        im[ed] *= 0.35
        p = fig.add_subplot(gs[:, i])
        p.imshow(im.clip(0, 1))
        p.set_title("Seen through the concept,\n" + t, fontsize=13)
        p.axis("off")
    cuts = [(F_leg, 0, 2.0, (-46, 12, -84, -17), "Through both ankle servos (x = 2)"), (F_leg, 2, -41.0, (-22, 28, -46, 8), "Upper servo, yoke, outer rod (z = -41)"), (F_leg, 2, -66.0, (-22, 28, -46, 8), "Lower servo (z = -66)"),
            (F_ankle, 0, FL.XC, (-26, 34, -34, 26), "Ankle: tongue, cross, riser (x = 0.8)"), (F_ankle, 1, 0.0, (-24, 24, -34, 20), "Ankle: along the pitch pin (y = 0)"), (F_foot, 0, 1.6, (-30, 62, -2, 66), "Foot: base, riser, studs (x = 1.6)")]
    for i, (F, k, val, lim, t) in enumerate(cuts):
        p = fig.add_subplot(gs[i // 3, 3 + i % 3])
        oth = [j for j in range(3) if j != k]
        I = np.linalg.inv(F)
        R = np.r_[I[oth], I[k:k + 1]]
        for D, own in ((G, False), (B, True), (gh, True)):
            for n, m in D.items():
                m = (m if isinstance(m, mf.Manifold) else man(m)).transform(R)
                b = m.bounding_box()
                pl = m.slice(val).to_polygons() if b[2] < val < b[5] else []
                if not len(pl):
                    continue
                V = np.concatenate([np.r_[z, z[:1]] for z in pl])
                C = np.concatenate([[1] + [2] * (len(z) - 1) + [79] for z in pl])
                p.add_patch(PathPatch(Path(V, C), fc=tint(n) if own else tuple(v / 255 for v in COLOURS[M[n].colour]), ec="k", lw=0.5 if own else 0.25, alpha=0.75 if n.startswith("ghost") else 1))
        p.set_xlim(lim[0], lim[1])
        p.set_ylim(lim[2], lim[3])
        p.set_aspect("equal")
        p.set_facecolor((0.95, 0.96, 0.98))
        p.grid(lw=0.3, color="0.8")
        p.set_axisbelow(True)
        p.set_title(t, fontsize=11)
        p.set_xlabel(("x: inner side - outer side, mm", "y: rear - front, mm")[oth[0]], fontsize=9)
        p.tick_params(labelsize=8)
    L = [("shin bone", "shin_bone"), ("shin head (frame_upper)", "shin_head"), ("servo clamps", "servo_clamp"), ("servos SCS0009", "ankle_servo"), ("horns", "ankle_horn"), ("push rods", "ankle_rod"), ("ankle cross", "ankle_cross"), ("hubs", "ankle_hub"),
         ("foot riser", "foot_riser"), ("foot base", "foot_base"), ("pins, screws, balls", "x"), ("way of the cables", "ghost")]
    fig.legend(handles=[Patch(fc=tint(k), ec="k", lw=0.5, label=t) for t, k in L] + [Patch(fc=(0.91, 0.92, 0.93), ec="k", lw=0.5, label="shells: concept colours")], loc="upper center", ncol=7, fontsize=12, frameon=False)
    fig.savefig(OUT / "frame-lower.png", dpi=82)
    plt.close(fig)


STEPS = dict(gaps=gaps, rods=rods, walls=walls, score=scores, picture=picture)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    pitch = float(a[a.index("--pitch") + 1]) if "--pitch" in a else 0.3
    f = OUT / "frame-lower.json"
    if f.exists():
        RES.update(json.loads(f.read_text(encoding="utf-8")))
    for k in ("assembly", "assembly_failures", "insertion_into_shin_shell"):
        RES.pop(k, None)
    RES["pitch"] = pitch
    RES["parts"] = [dict(name=p.name, link=p.link, colour=p.colour, what=p.what) for p in FL.parts(pitch)]
    RES["shell_mounts"] = {f"{m.host}: {m.name}": dict(kind=m.kind, on=m.body, through=list(m.through)) for m in FL.mounts()}
    RES["print_as_one"], RES["held_without_fastener"] = FL.MERGE, FL.HELD
    for s in [s for s in a if s in STEPS] or list(STEPS):
        t = time.time()
        print("==", s, flush=True)
        STEPS[s](pitch)
        f.write_text(json.dumps(RES, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
        print(f"   {time.time() - t:.0f} s", flush=True)

"""Outer armour of the LEFT arm (x < 0): shoulder pad and lip, upper arm, forearm, cuff, blade, hand plates. Run: "$VIPLA_PY" build.py [pitch]"""
import json, math, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS", "RAYON_NUM_THREADS"): os.environ.setdefault(k, "2")
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[1]
os.environ.setdefault("LSB_CACHE", str(UB.parents[2] / "env/cache/upper-body/lsb"))
sys.path[:0] = [str(UB / "tools"), str(UB / "contract")]
import numpy as np
import scipy.ndimage as nd
import kit, lib
from kit import *
HERE = pathlib.Path(__file__).resolve().parent      # again: kit has a HERE of its own
TMP = UB.parents[2] / "env/cache/upper-body/skin-arm"; TMP.mkdir(parents=True, exist_ok=True)
D2 = math.pi / 180


# ---------------------------------------------------------------- smooth surfaces through the soft solid
def patches():
    """{part id: (centres of its triangles, normals)} of the left arm of outer.stl, painted from the pictures"""
    f = TMP / "patches.npz"
    if not f.exists():
        import paint, score
        X_ = paint.paint({"arm": score.standin()["arm"], "torso": score.standin()["torso"]}); o = {}
        for n, m in X_.items():
            if m.zone == "arm":
                q = m.v[m.t].astype(float); a = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); o[n] = np.c_[q.mean(1), a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)]
        np.savez(f, **o)
    return dict(np.load(f))


def polar_fit(ids, F, c, z, lam, P, cut=None, nth=120):
    """Smooth radius table R[angle, height] around the line (w, y) = c of frame F through the triangles of the parts ids"""
    q = loc(F, np.concatenate([P[i][:, :3] for i in ids])); n = np.concatenate([P[i][:, 3:] for i in ids]) @ np.linalg.inv(F[:3, :3]).T
    q[:, :2] -= c; r = np.hypot(q[:, 0], q[:, 1]); ok = (n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]) / r > 0.35
    if cut is not None: ok &= cut(q, r)
    q, r = q[ok], r[ok]; t = np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360; i = np.round(t / 360 * nth).astype(int) % nth; j = np.round((q[:, 2] - z[0]) / (z[1] - z[0])).astype(int)
    k = (j >= 0) & (j < len(z)); N, S = np.zeros((nth, len(z))), np.zeros((nth, len(z))); np.add.at(N, (i[k], j[k]), 1); np.add.at(S, (i[k], j[k]), r[k]); has = N > 0
    e = nd.distance_transform_edt(~np.r_[has, has, has], sampling=(1.0, z[1] - z[0]), return_distances=False, return_indices=True)[:, nth:2 * nth]
    S = np.where(has, S / np.maximum(N, 1), 0); S = S[e[0] % nth, e[1]]
    return kit.fair(S, has, lam, 0.004), has


def limb(R, F, c, z):
    """Smooth radius table -> world expression"""
    return kit.put(kit.polar(np.linspace(0, 360, len(R) + 1) - 180, z, np.r_[np.roll(R, len(R) // 2, 0), np.roll(R, len(R) // 2, 0)[:1]], c), F)


# ---------------------------------------------------------------- frames of the limbs, z = up along the limb, x = outward, y = front
def frame(o, d):
    d = lib.unit(d); w = np.array([-1.0, 0, 0]); w = lib.unit(w - (w @ d) * d); M = np.eye(4); y = np.cross(w, d); y *= np.sign(y[1])
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = w, y, d, o; return M


C = json.loads((UB / "contract/contract.json").read_text(encoding="utf-8"))
FU = frame([-69.3, -17.1, 345], [0.31906, 0.15228, 0.93542])               # twist axis of the contract
FE = frame([-82.5, -23.4, 306.3], np.subtract([-82.5, -23.4, 306.3], [-104.6, 8, 233]))      # elbow -> wrist


# ---------------------------------------------------------------- pictures
def shot(ms, view, crop, zoom=2.0, side=None, stance="view"):
    """Shaded picture of meshes in the concept camera, cropped like the concept (crop = x0, y0, x1, y1 px of the picture). Arm parts are mirrored too."""
    import score
    P0 = np.array(kit.CAM["views"][view]["P"]); x0, y0, x1, y1 = crop; W, H = int((x1 - x0) * zoom), int((y1 - y0) * zoom); P = np.diag([zoom, zoom, 1.0]) @ np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.0]]) @ P0; VV, TT, CC, NN, n = [], [], [], [], 0
    for m in ms:
        w = "blade" if any(b in m.name for b in kit.BLADE) else ""
        for sd in ("L", "R") if m.zone == "arm" else ("C",):
            A = kit.pose(view, sd, w, stance) @ (kit.MIRROR if sd == "R" else np.eye(4)); v = np.asarray(m.v, float) @ A[:3, :3].T + A[:3, 3]; q = v[m.t]; a = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (-1 if sd == "R" else 1)
            N = np.zeros_like(v); [np.add.at(N, m.t[:, k], a) for k in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
            VV.append(v); TT.append(m.t + n); CC.append(np.tile(np.array(kit.COLOURS[m.colour], float) / 255, (len(m.t), 1))); NN.append(N[m.t].mean(1)); n += len(v)
    score.raster(np.zeros((3, 3)), np.array([[0, 1, 2]], np.int32), P0); ib, zb = score._C["f"](np.concatenate(VV), np.concatenate(TT).astype(np.int32), P, 0, 0, W, H); N, Cc = np.concatenate(NN), np.concatenate(CC); hit = ib >= 0; i = np.maximum(ib, 0); n = N[i]
    R = P0[:, :3]; f = R[2] / np.linalg.norm(R[2]); r = lib.unit(np.cross(f, [0, 0, 1.0])); u = np.cross(r, f); nv = np.stack([n @ r, n @ u, -(n @ f)], -1); ref = 2 * nv[..., 2:] * nv - [0, 0, 1]
    dif = 0.42 + 0.40 * np.clip(nv @ lib.unit(np.array([-0.25, 0.8, 0.55])), 0, 1) + 0.18 * np.clip(nv[..., 2], 0, 1); sp = lambda d, k: np.clip(ref @ lib.unit(np.array(d, float)), 0, 1) ** k; strip = np.exp(-((ref[..., 0] + 0.62) / 0.05) ** 2) * (np.abs(ref[..., 1]) < 0.75) + np.exp(-((ref[..., 0] - 0.62) / 0.05) ** 2) * (np.abs(ref[..., 1]) < 0.75)
    im = Cc[i] * dif[..., None] + (0.35 * sp((0.1, 0.8, 0.5), 30) + 0.16 * strip)[..., None]; e = np.zeros(hit.shape, bool); lz = np.where(zb > 0, 1 / np.maximum(zb, 1e-9), 1e4); e[1:] |= np.abs(np.diff(lz, axis=0)) > 1.2; e[:, 1:] |= np.abs(np.diff(lz, axis=1)) > 1.2; im[e] *= 0.55; im[~hit] = (0.11, 0.13, 0.17)
    return Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))


CROPS = {"full": (190, 150, 560, 930), "side2": (530, 190, 830, 930), "back": (190, 170, 520, 930)}


def concept(view, crop, zoom=2.0):
    im = Image.open(kit.ROOT / kit.REF["views"][view]["image"]).convert("RGB").crop(crop); return im.resize((int((crop[2] - crop[0]) * zoom), int((crop[3] - crop[1]) * zoom)), 3)


def beside(ms, path, views=("full", "side2", "back"), zoom=1.6, crops=CROPS, ghost=()):
    T = [];
    for v in views: T += [concept(v, crops[v], zoom), shot([*ms, *ghost], v, crops[v], zoom)]
    o = Image.new("RGB", (sum(t.width for t in T) + 4 * len(T), max(t.height for t in T))); x = 0
    for t in T: o.paste(t, (x, 0)); x += t.width + 4
    o.save(path)


# ---------------------------------------------------------------- base surfaces: pad = star-shaped around PC, limbs = polar tables
PC, POUT = np.array([-64.0, -10.0, 366.0]), lib.unit([-0.80, 0.0, 0.60])     # centre of the shoulder dome, direction of its map centre
PF = np.stack([POUT, [0, 1.0, 0], lib.unit(np.cross([0, 1.0, 0], POUT)) * -1], 1); PF[:, 2] *= np.sign(PF[2, 2])      # columns: out, front, up
LM = 9


def _sh(d):
    """real spherical harmonics up to LM at unit vectors (n, 3); degree per column"""
    x, y, z = d.T; P = {(0, 0): np.ones_like(x)}; A, B = [np.ones_like(x)], [np.zeros_like(x)]
    for m in range(1, LM + 1): A.append(A[-1] * x - B[-1] * y); B.append(A[-2] * y + B[-1] * x)
    for m in range(LM + 1):
        P[m, m] = np.full_like(x, math.prod(range(1, 2 * m, 2)) or 1.0)
        if m < LM: P[m + 1, m] = z * (2 * m + 1) * P[m, m]
        for l in range(m + 2, LM + 1): P[l, m] = (z * (2 * l - 1) * P[l - 1, m] - (l + m - 1) * P[l - 2, m]) / (l - m)
    c, L = [], []
    for l in range(LM + 1):
        for m in range(l + 1):
            k = math.sqrt((2 * l + 1) * math.factorial(l - m) / math.factorial(l + m))
            for T in ([A[m]] if m == 0 else [A[m], B[m]]): c.append(k * P[l, m] * T); L.append(l)
    return np.stack(c, 1), np.array(L, float)


def dome_fit(q, lam=2e-3):
    """coefficients of the radius over the direction, fitted to world points q"""
    d = q - PC; r = np.linalg.norm(d, axis=1); B, L = _sh((d / r[:, None]) @ PF[:, [1, 2, 0]]); w = np.ones(len(r))
    for _ in range(3): c = np.linalg.solve((B * w[:, None]).T @ B / len(r) + lam * np.diag((L * (L + 1)) ** 2 / 400 + 1e-4), (B * w[:, None]).T @ r / len(r)); w = 1 / (1 + ((B @ c - r) / 0.8) ** 2)
    return c


def dome_r(c, d): return _sh(d @ PF[:, [1, 2, 0]])[0] @ c


def dome_uv(d):
    """unit directions -> map (front, up) in mm at radius 26"""
    q = d @ PF; a = np.arctan2(np.hypot(q[..., 1], q[..., 2]), q[..., 0]) * 26; h = np.maximum(np.hypot(q[..., 1], q[..., 2]), 1e-9); return q[..., 1] / h * a, q[..., 2] / h * a


def dome_dir(u, v):
    a = np.hypot(u, v); k = np.where(a > 1e-9, np.sin(a / 26) / np.maximum(a, 1e-9), 1 / 26); return np.stack([np.cos(a / 26), u * k, v * k], -1) @ PF.T


CU, CF = (3.0, -1.5), (1.0, -2.5); ZU, ZF = np.arange(-52, 16.1, 1.0), np.arange(-88, 26.1, 1.0)      # axes and heights of the limb maps
FH = frame([-103.0, 9.0, 233], [3.4, -5.0, 27.0]); CH, ZH = (0.5, 1.0), np.arange(-34, 4.1, 1.0)          # hand: wrist -> knuckles


def territory(F, c, z, nth=120):
    """smallest radius table of the outer face of the arm territory around a limb axis (99 where there is none)"""
    import trimesh
    t = trimesh.load(UB / "contract/territory-arm.stl"); p, i = trimesh.sample.sample_surface(t, 900000, seed=1); q = loc(F, p); n = t.face_normals[i] @ np.linalg.inv(F[:3, :3]).T; q[:, :2] -= c; r = np.hypot(q[:, 0], q[:, 1])
    j = np.round(q[:, 2] - z[0]).astype(int); k = ((n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]) / r > 0.1) & (j >= 0) & (j < len(z)); a = np.round(np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 360 / 360 * nth).astype(int) % nth
    T = np.full((nth, len(z)), 99.0); np.minimum.at(T, (a[k], j[k]), r[k]); return T


def bases():
    f = TMP / "bases.npz"
    if not f.exists():
        P = patches(); p = P["shoulder_pad"]; p = p[p[:, 2] > 345]
        RU, hu = polar_fit(["upper_arm_front", "upper_arm_rear"], FU, CU, ZU, 900.0, P); RF, hf = polar_fit(["forearm_shell", "forearm_strip", "forearm_vent"], FE, CF, ZF, 5000.0, P)
        RH, hh = polar_fit(["hand_shell", "hand_frame", "wrist"], FH, CH, ZH, 60.0, P, cut=lambda q, r: (r < 19) & (q[:, 2] > -24) & (np.abs(np.degrees(np.arctan2(q[:, 1], q[:, 0])) - 140) > 50))
        a = (np.arange(len(RH)) * 360 / len(RH) + 60 + 180) % 360 - 180; RH = RH + 1.8 * np.where(abs(a) < 80, np.cos(a / 80 * np.pi / 2) ** 2, 0)[:, None]      # both pictures show the hand wider towards the rear
        # the chest side of the upper arm draws back to the territory border, faded out smoothly
        d = np.maximum(0, RU + 0.45 - territory(FU, CU, ZU)); a = np.arange(len(RU)) * 3; d[(a < 95) | (a > 235)] = 0; d[:, ZU < -14] = 0; RU = RU - nd.gaussian_filter(nd.maximum_filter(d, (11, 9), mode=("wrap", "nearest")), (4.0, 3.2), mode=("wrap", "nearest"))
        np.savez(f, dome=dome_fit(p[:, :3]), RU=RU, hu=hu, RF=RF, hf=hf, RH=RH, hh=hh)
    return dict(np.load(f))


# ---------------------------------------------------------------- clean outlines on the surfaces
def outline(pts, r=1.0, scale=(1.0, 1.0), grow=0.0):
    """Closed smooth curve through points (a, b); a third value marks a corner, rounded with r. Returns a shapely polygon in mm."""
    from scipy.interpolate import CubicSpline
    from shapely.geometry import Polygon
    p = np.array([q[:2] for q in pts], float) * scale; k = [i for i, q in enumerate(pts) if len(q) > 2]; n = len(p); o = []
    if not k: k = [0]
    for a, b in zip(k, k[1:] + [k[0] + n]):
        q = p[np.arange(a, b + 1) % n]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** 0.5)]; per = len(k) == 1 and len(pts[k[0]]) < 3
        o.append(q[:-1] if len(q) == 2 else CubicSpline(s, q, bc_type="periodic" if per else "natural")(np.linspace(0, s[-1], 14 * len(q)))[:-1])
    g = Polygon(np.concatenate(o)).buffer(0)
    if r: g = g.buffer(-r, 24).buffer(2 * r, 24).buffer(-r, 24)
    return g.buffer(grow, 24) if grow else g


def table(g, h=0.08):
    """signed distance table of a shapely polygon without holes"""
    from shapely.geometry import MultiPolygon
    L = list(g.geoms) if isinstance(g, MultiPolygon) else [g]; t = kit.poly_table([np.array(q.exterior.coords)[:-1] for q in L], h=h, margin=9); return t


def on_limb(g, F, c, rho, z, mid=0.0):
    """World region: polygon in (angle from mid * rho(height), height), both mm, on a limb around the axis c of frame F, cut square to that axis"""
    w, y, h = kit.local(F); w, y, k, s = w - c[0], y - c[1], math.cos(mid * D2), math.sin(mid * D2); return lookup2(atan2d(y * k - w * s, w * k + y * s) * D2 * interp(h, z, rho), h, table(g))


def limb_poly(pts, rho, z, mid=0.0, r=1.0, grow=0.0): return outline([((q[0] - mid) * D2 * float(np.interp(q[1], z, rho)), *q[1:]) for q in pts], r, grow=grow)


def on_dome(g):
    q = [(X - PC[0]) * PF[0, i] + (Y - PC[1]) * PF[1, i] + (Z - PC[2]) * PF[2, i] for i in range(3)]; h = hypot(q[1], q[2]) + 1e-4; a = atan2d(h, q[0]) * (D2 * 26) / h; return lookup2(q[1] * a, q[2] * a, table(g))


def dome(c):
    """world expression of the shoulder dome, true distance near its surface"""
    lo, hi, h = np.array([-105.0, -52, 325]), np.array([-38.0, 32, 412]), 0.5; f = TMP / "dome.npy"; n = np.round((hi - lo) / h).astype(int) + 1
    if not f.exists():
        G = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3) - PC; r = np.maximum(np.linalg.norm(G, axis=1), 1e-3); d = G / r[:, None]
        R = np.concatenate([dome_r(c, q) for q in np.array_split(d, 40)]); D = (r - R).reshape(n); g = np.sqrt(sum(q ** 2 for q in np.gradient(D, h))); np.save(f, (D / np.clip(g, 1, 2)).astype(np.float32))
    return kit.grid3(X, Y, Z, kit.Tab(lo, (h,) * 3, np.load(f)))


def skin(outer, area, t=2.5, r=0.6, lift=0.0):
    """plate: outer surface moved out by lift, cut by area, thickness t, edges rounded with r"""
    return smax(smax(outer - lift, area, 1.17 * r), -(outer + t), 0.5)


GAP = 0.35

# ---------------------------------------------------------------- outlines read off the unrolled pictures (angle 0 = outer, 90 = front, 180 = inner, 270 = rear)
PAD = [(0, 35.5), (10, 34.6), (20, 32.2), (29, 29.2), (35.5, 25.8, 1), (39, 19.5), (40.4, 12.5), (41.8, 6.5), (45, 2), (46.3, -2.5), (45, -8), (41, -15), (34, -23.3), (26, -29), (18, -32.2), (11.5, -33), (6.8, -31.8, 1),
       (5.6, -25.4, 1), (-8.8, -22.4, 1), (-11.8, -26.3, 1), (-17, -24.8), (-23, -20.6), (-30, -13.8), (-35.5, -6), (-38, 1.5), (-37.2, 10), (-34, 18), (-28.5, 24.5), (-20, 29.5), (-10, 33.8)]
BLOCK = [(6.6, -36.2, 1), (5.1, -25.9, 1), (-8.6, -22.9, 1), (-12.4, -29.4, 1)]
# the top edge stays under the pad and its lip for twist -45..45 and roll 0..90, so it is up to 5 mm lower than in the picture at angle 84-100
UF = [(61.8, -2, 1), (72, 1.0), (84, 1.6), (97, 1.9), (109, 3.4), (121, 4.2), (150, 4.3), (185, 4.3), (213, 4.6), (228, 4.9), (240, 4.1), (252, 3.1), (264, 2.6), (276, 2.2), (288, 1.9), (300, 0.2), (310, -5), (316.5, -12), (317, -18), (311, -25), (303, -31), (298, -33.9, 1), (277, -33.6, 1),
      (267, -29.5), (257, -23.4), (247, -21.8, 1), (238, -23.4), (228, -27.5), (219, -32.6, 1), (200, -32.6), (175, -34), (150, -35.2), (128, -34.2, 1), (112, -29.2), (95, -27.8), (80, -27.9), (69, -29.6), (55.5, -30.2, 1), (53, -26), (56.6, -18), (59.7, -10)]
UR = [(-19.5, -7), (-16, -3.6), (-8, -2.1), (10, -1.4), (35, -1.2), (60.6, -2.4, 1), (58.4, -10), (55.2, -18), (51.0, -27.2, 1), (30, -27.2), (8, -26.8), (-8, -26.4), (-16, -24.4), (-19.5, -19)]
FOLDU = [(240, 12), (243, 0), (246, -12), (247.5, -30)]
FP = [(29, -16, 1), (32, -10.9, 1), (43, -11.2, 1), (60, -18.6), (76, -24.0), (89.5, -27.8, 1), (93, -36), (96.5, -44.5, 1), (81.5, -52, 1), (59, -47), (38, -41.2, 1), (34.5, -34), (31, -24)]
FR = [(3, -17.5), (-4, -11), (-13, -7), (-24, -5.8), (-38, -6.8), (-51, -8.8), (-56.5, -13, 1), (-61, -20), (-64.5, -26.6, 1), (-104.5, -26.6, 1), (-110, -19.5), (-115, -13.5, 1), (-126, -10.8), (-140, -10.6), (-158, -12), (-180, -14), (-200, -15.6), (-215, -19), (-226, -25, 1), (-228.5, -35),
      (-226, -44.5, 1), (-212, -50.5), (-200, -55.2), (-193, -62), (-190, -72), (-189, -81.4, 1), (-150, -82), (-100, -82), (-50, -81), (-9, -80, 1), (-6, -60), (-4, -40, 1), (2.5, -39.4, 1), (3, -28)]
FS = [(4.4, -18.4, 1), (28.2, -18.4, 1), (30.2, -24), (33.6, -34), (37, -41.6, 1), (58, -47.6), (81, -52.8, 1), (85, -53.6), (90, -62), (88, -72), (77, -78.6), (62, -81.4), (45, -81.8, 1), (20, -81.2), (-7.5, -80, 1), (-4.6, -60), (-2.6, -40.4, 1), (3.8, -40.0, 1), (4.4, -28)]
VENT = [(1.5, -40.8, 1), (34.8, -41.4, 1), (38, -53), (40.5, -67, 1), (3, -66.4, 1), (1.5, -55)]
HB = [(76, -1.9, 1), (78, -7), (89, -12.5), (102, -16), (112, -17.8, 1), (104, -22), (91, -26.4, 1), (79, -26, 1), (57, -22.2, 1), (33, -24), (10, -23.4), (-20, -24.3), (-42, -23.4), (-70, -21.4, 1), (-73, -17), (-67, -12.5), (-62, -8.4, 1), (-40, -8.2), (-19, -7.6, 1), (-17, -11.6, 1), (22.5, -11.6, 1), (24.5, -4.6, 1), (38, -2.6), (55, -1.7)]
HK = [(78, -26.5, 1), (57, -22.55, 1), (33, -24.35), (10, -23.75), (-20, -24.65), (-42, -23.75), (-69, -21.75, 1), (-66, -28.6, 1), (-40, -30.2), (0, -30.8), (30, -30.2), (58, -28.8)]
HKG = [[(-22, -23), (-31, -32)], [(5, -22), (9, -32)], [(33, -22), (50, -32)]]
# joints of the fingers on the back of each finger, as seen in full (right hand) and side2; the thumb in full and back (left hand)
FINGERS = {"index": [((354, 795), (531, 795)), ((369, 829), (521, 820)), ((386, 853), (516, 848)), ((397, 872), (517, 858))], "middle": [((335, 803), (553, 802)), ((354, 843), (546, 838)), ((370, 867), (546, 862)), ((384, 881), (546, 871))],
           "ring": [((320, 810), (573, 807)), ((340, 850), (570, 838)), ((353, 864), (569, 850)), ((367, 875), (569, 858))], "pinky": [((305, 810), (592, 806)), ((318, 838), (590, 833)), ((331, 851), (589, 843)), ((343, 861), (589, 850))],
           "thumb": [((377, 731), (313, 722)), ((396, 755), (330, 742)), ((404, 778), (335, 759)), ((413, 808), (342, 783))]}
# blade: height z, centre x, y (full + side2), width seen in full, side2, back (mm, horizontal)
BLADE = [(236, -117.4, 1.2, 8.8, 8.6, 8.8), (244, -117.3, -2.5, 9.6, 9.6, 9.4), (252, -117.1, -6.2, 10.8, 11.0, 10.3), (264, -116.95, -11.9, 11.2, 11.4, 11), (280, -116.5, -18.8, 11.2, 10.6, 11.3), (300, -115.2, -27.0, 11.1, 8.7, 11.2), (320, -113.9, -34.1, 11, 8.4, 11.5), (340, -112.0, -40.3, 10.7, 7.8, 10.9), (360, -109.9, -44.9, 9.6, 7.7, 7.7), (372, -107.7, -47.2, 9.0, 6.7, 6.6), (384, -105.4, -49.1, 8.0, 5.5, 5.5), (392, -103.7, -50.0, 7.2, 4.7, 4.9), (400, -101.1, -50.7, 5.9, 3.2, 3.9), (406, -99.1, -51.1, 4.6, 2.2, 3.6), (411, -97.1, -51.2, 2.6, 1.3, 2.2), (415, -95.4, -51.3, 0.6, 0.5, 0.5)]
CUFF = (np.array([-117.8, 1.9, 233.4]), lib.unit([0.02, -0.41, 0.91]))      # centre and axis (up into the blade), triangulated
FOLDF = [(-84, -20), (-81, -36), (-81.5, -45), (-89, -57), (-99, -69), (-104, -86)]


def fold(pts, F, c, rho, z, mid):
    """surface through a line on the limb: negative where the angle is larger than on the line"""
    p = np.array(sorted(pts, key=lambda q: q[1]), float); w, y, h = kit.local(F); w, y, k, s = w - c[0], y - c[1], math.cos(mid * D2), math.sin(mid * D2)
    return (interp(h, p[:, 1], p[:, 0] - mid, 3.0) - atan2d(y * k - w * s, w * k + y * s)) * D2 * interp(h, z, rho)


def servo_room(name, gap=0.4):
    """case and front boss of a servo of the contract grown by gap, world expression (ears are not in it)"""
    s = C["servos"][name]; q = lib.SERVO[s["type"]]; m = [(q["x"][0] + q["x"][1]) / 2, 0, (q["z"][0] + q["z"][1]) / 2]; f = [(q["x"][1] - q["x"][0]) / 2 + gap, q["half"] + gap, (q["z"][1] - q["z"][0]) / 2 + gap]
    return kit.put(vmin(box(m, f, 0.3), vmax(hypot(Y, Z) - q["front"][0][1] - gap, X * -1 + q["x"][1] - 1, X - gap)), np.array(s["matrix"]))


def servos(): return vmin(*[servo_room(n) for n in C["servos"] if n.startswith("a_")])


def on_surface(F, c, R, z, a, h, out=0.0):
    """world point at angle a, height h of a limb table, out mm above the skin"""
    r = float(nd.map_coordinates(np.r_[R, R[:1]], [[(a % 360) / 360 * len(R)], [(h - z[0]) / (z[1] - z[0])]], order=1)[0]) + out; return pt(F, [[c[0] + r * math.cos(a * D2), c[1] + r * math.sin(a * D2), h]])[0]


def bar(p, q, r, e=0.3):
    """round bar with flat ends, edges rounded; and the height along it"""
    p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; V = [X - p[0], Y - p[1], Z - p[2]]; h = sum(V[i] * float(d[i]) for i in range(3)); s = sum((V[i] - h * float(d[i])) ** 2 for i in range(3))
    return smax(sqrt(s) - r, abs(h - L / 2) - L / 2, 1.17 * e), h, sqrt(s)


def shoulder(b):
    D = dome(b["dome"]); g = outline(PAD, 1.3); white = on_dome(g); srv = servos()
    # the arm keeps off the chest: |x| 44.3 inside r 34 around the pitch axis, 49.3 outside
    edge = vmax(X + 44.4, vmin(X + 49.4, hypot(Y + 8.3, Z - 374.4) - 33.9)); blk = outline(BLOCK, 0.9)
    keep = lambda e: vmax(e, edge, -srv)
    pad = keep(skin(D, white, 2.5, 0.7)); off = GAP - white; low = keep(vmin(skin(D, vmax(on_dome(g.buffer(2.7, 24)), off), 2.6, 0.45, -0.7), skin(D, vmax(on_dome(blk), off), 3.0, 0.5, 0.35)))
    lo, hi = [-104, -51, 326], [-39, 31, 411]; return [Part("shoulder_pad", "white", "arm", pad, lo, hi, link="shoulder"), Part("pad_lip", "black", "arm", low, lo, hi, link="shoulder")]


def upper_arm(b):
    S = limb(b["RU"], FU, CU, ZU); rho = np.full(len(ZU), 19.5); srv = servos(); f = limb_poly(UF, rho, ZU, 187, 1.2); g = limb_poly(UR, rho, ZU, 20, 1.2); W, G = on_limb(f, FU, CU, rho, ZU, 187), on_limb(g, FU, CU, rho, ZU, 20)
    white = skin(S, W, 2.5, 0.7, 0.3); cut = fold(FOLDU, FU, CU, rho, ZU, 185); white = smax(white, GAP - G, 0.3); front, rear = smax(white, GAP / 2 - cut, 0.35), smax(white, cut + GAP / 2, 0.35)
    p, q, e = on_surface(FU, CU, b["RU"], ZU, 38, -5.6, 0.0), on_surface(FU, CU, b["RU"], ZU, 31, -20, 0.1), on_surface(FU, CU, b["RU"], ZU, 23.5, -31, 0.7)
    c, h, r = bar(p, q, 3.55, 0.6); L = float(np.linalg.norm(q - p)); rib = abs((h - 0.6) % 1.4 - 0.7) - 0.22; c = smax(c, -vmax(rib, 3.25 - r, h - 10.2, 1.2 - h), 0.08); col, _, _ = bar(q - (q - p) / L * 3.0, q + (q - p) / L * 0.2, 3.85, 0.4); rod_, _, _ = bar(q, e, 1.4, 0.3)
    gold = skin(S, G, 2.5, 0.7, -0.1)
    lo, hi = [-108, -50, 295], [-44, 16, 362]; cyl = vmax(vmin(c, col, rod_), -S)
    return [Part("upper_arm_front", "white", "arm", vmax(front, -srv), lo, hi, link="arm_lower"), Part("upper_arm_back", "white", "arm", vmax(rear, -srv), lo, hi, link="arm_lower", ref="upper_arm_front", min_mm3=40),
            Part("upper_arm_rear", "gold", "arm", vmax(gold, -srv), lo, hi, link="arm_lower"), Part("upper_arm_cylinder", "gunmetal", "arm", vmax(cyl, -srv), lo, hi, link="arm_lower")]


def forearm(b):
    S = limb(b["RF"], FE, CF, ZF); rho = np.array([np.mean(b["RF"][:, j]) for j in range(len(ZF))]); rho = nd.gaussian_filter1d(rho, 3); srv = servos(); P_ = lambda q, m, r=1.0: on_limb(limb_poly(q, rho, ZF, m, r), FE, CF, rho, ZF, m)
    white = skin(S, P_(FR, -112, 1.0), 2.5, 0.7)
    front = skin(S, P_(FP, 62, 0.9), 2.5, 0.7, 0.25); v = limb_poly(VENT, rho, ZF, 20, 2.3); V = on_limb(v, FE, CF, rho, ZF, 20)
    bc = {q.name: q.shape for q in blade_cuff(b)}; far = vmin(bc["cuff"] - GAP, bc["blade"] - 0.5); p, n = bolt_place(b); dish, _, _ = bar(p - 2.6 * n, p + 4 * n, 3.3, 0.2); w, y, h = kit.local(FE); a = atan2d(y - CF[1], w - CF[0]); slot = vmax(abs((a - 24) * D2 * interp(h, ZF, rho)) - 3.3, h + 78.4); FSR = vmax(P_(FS, 40, 1.0), -slot); white = smax(white, -vmin(far, FSR - GAP), 0.3); front = smax(front, GAP - FSR, 0.3); gold = smax(skin(S, FSR, 2.5, 0.7), -vmin(V - GAP, far, dish), 0.4)
    cut = fold(FOLDF, FE, CF, rho, ZF, -90); outer, inner = smax(white, cut + GAP / 2, 0.35), smax(white, GAP / 2 - cut, 0.35)
    t = a * D2 * 12; mesh = lambda s: abs((t * 0.75 + h * s * 0.66) % 2.4 - 1.2) - 0.3; rim = V + 1.5
    vent = smax(skin(S, vmax(V, GAP - bc["blade"]), 2.5, 0.45, 0.25), -vmax(rim, -(S + 0.75)), 0.25); vent = smax(vent, -vmax(rim + 0.35, vmin(mesh(1), mesh(-1)), -(S + 1.15)), 0.1)
    lo, hi = [-122, -47, 222], [-66, 24, 330]; k = lambda e: vmax(e, -srv)
    return [Part("forearm_shell_outer", "white", "arm", k(outer), lo, hi, link="forearm", ref="forearm_shell"), Part("forearm_shell_inner", "white", "arm", k(inner), lo, hi, link="forearm", ref="forearm_shell"), Part("forearm_shell_front", "white", "arm", k(front), lo, hi, link="forearm", ref="forearm_shell"),
            Part("forearm_strip", "gold", "arm", k(gold), lo, hi, link="forearm"), Part("forearm_vent", "carbon", "arm", k(vent), lo, hi, link="forearm")]


def blade_shape():
    """lens section from the three widths at every height -> world expression, chord coordinate, half chord"""
    from scipy.interpolate import PchipInterpolator
    from scipy.optimize import least_squares
    N = [np.array(n) / np.hypot(*n) for n in ((0.8665, 0.4991), (0.1387, 0.9903), (1.0, 0.02))]; T = np.array(BLADE); A, x = [], [5.5, 3.5, 0.5]
    def width(q, n): a, b = abs(q[0]), abs(q[1]); c, d = abs(n[0] * math.cos(q[2]) + n[1] * math.sin(q[2])), abs(-n[0] * math.sin(q[2]) + n[1] * math.cos(q[2])); return 2 * (b * d + a * a * c * c / (4 * b * d) if a * c < 2 * b * d else a * c)
    for r in T: x = least_squares(lambda q: [*[(width(q, n) - w) * g for n, w, g in zip(N, r[3:], (1.2, 1, 0.6))], 0.6 * (q[2] - 0.55), 0.35 * (q[1] - 0.36 * r[3])], x).x; A.append([abs(x[0]), abs(x[1]), x[2]])
    A = np.array(A); zz = np.linspace(T[0, 0], T[-1, 0], 400); f = lambda v, s: interp(Z, zz, PchipInterpolator(T[:, 0], v)(zz), s)
    cx, cy, a, h, t = f(T[:, 1], 5.0), f(T[:, 2], 5.0), f(A[:, 0], 2.5), f(A[:, 1], 2.5), f(A[:, 2], 8.0); u, v = (X - cx) * cos(t) + (Y - cy) * sin(t), (Y - cy) * cos(t) - (X - cx) * sin(t)
    m = 1.06 * h; q = u / a; k = 2 * m * u / (a * a); e = vmax(abs(v) - m * (1 - q * q), (abs(v) - m * (q + 1) * 1.5)) / sqrt(1 + k * k)
    return smax(e, abs(u) - (a - 0.35), 0.8), u / a, v, A


def bolt_place(b):
    p = on_surface(FE, CF, b["RF"], ZF, 24, -78.4, -0.2); n = lib.unit(p - pt(FE, [[*CF, -78.4]])[0]); return p, n


def wrist_cyl():
    """height along the wrist axis (down into the hand) and distance from it"""
    j = C["joints"]["wrist"]; V = [X - j["point"][0], Y - j["point"][1], Z - j["point"][2]]; x = sum(q * float(t) for q, t in zip(V, lib.unit(j["axis"]))); return x, sqrt(V[0] ** 2 + V[1] ** 2 + V[2] ** 2 - x * x)


def blade_cuff(b):
    e, u, v, _ = blade_shape(); o, d = CUFF; q = [X - o[0], Y - o[1], Z - o[2]]; h = sum(q[i] * float(d[i]) for i in range(3)); w = lib.unit(np.cross([0.55, -0.84, 0], d)); w = w if w[0] < 0 else -w; k = np.cross(d, w); a, c = sum(q[i] * float(w[i]) for i in range(3)), sum(q[i] * float(k[i]) for i in range(3))
    ell = lambda A, B: (lambda r: r * (r - 1) / (hypot(a / (A * A), c / (B * B)) + 1e-3))(hypot(a / A, c / B) + 1e-4)
    x, rr = wrist_cyl(); turn = vmax(rr - 11.9, 3.3 - x)      # space of the turning hand
    bl = smax(vmax(smax(e, -(h + 3.3), 0.4), vmin(-(h - 4.9), ell(4.95, 3.9))), 1.0 - turn, 0.3)
    ring = smax(ell(6.0, 4.95), abs(h) - 4.55, 0.5); ring = smax(ring, -vmax(ell(5.1, 4.05), -(h + 3.45), 0.85 - turn), 0.35); ring = smax(ring, -vmax(abs(ell(4.4, 3.35)) - 0.2, h + 4.25), 0.1)
    p, n = bolt_place(b); boss, hb, rb = bar(p - 2.2 * n, p + 1.0 * n, 2.7, 0.45); boss = smax(boss, -vmax(abs(rb - 1.75) - 0.2, 2.75 - hb), 0.1); arm, _, _ = bar(p - 1.2 * n, o + 0.5 * d, 1.5, 0.3)
    ring = vmin(ring, boss, vmax(arm, -ell(5.6, 4.55))); ring = smax(ring, -turn, 0.9)
    return [Part("blade", "white", "arm", bl, [-126, -60, 226], [-88, 14, 421], link="forearm"), Part("cuff", "gold", "arm", ring, [-128, -8, 224], [-108, 12, 243], link="forearm")]


def finger_points():
    o = {}
    for n, L in FINGERS.items(): s = "back_L" if n == "thumb" else "side2"; o[n] = np.array([kit.triangulate([("full_R", a), ("full_R", a), (s, c)])[0] for a, c in L])
    return o


def hand(b):
    S = limb(b["RH"], FH, CH, ZH); rho = nd.gaussian_filter1d(b["RH"][:, :].mean(0), 3); P_ = lambda q, r: on_limb(limb_poly(q, rho, ZH, 15, r), FH, CH, rho, ZH, 15); lo, hi = [-124, -10, 196], [-74, 38, 244]
    x, rr = wrist_cyl(); room = vmax(11.5 - rr, x - 7.4)      # the cuff stands here
    back = smax(skin(S, P_(HB, 0.8), 2.2, 0.4, 0.15), -room, 0.8); kn = skin(S, P_(HK, 0.6), 2.2, 0.35, 0.0)
    for g in HKG: q = [((a - 15) * D2 * float(np.interp(z, ZH, rho)), z) for a, z in g]; w, y, h = kit.local(FH); w, y, m, n = w - CH[0], y - CH[1], math.cos(15 * D2), math.sin(15 * D2); kn = smax(kn, -vmax(lookup2(atan2d(y * m - w * n, w * m + y * n) * D2 * interp(h, ZH, rho), h, kit.poly_table([np.array(q)], False, 0.08, 9)) - 0.22, -(S + 0.8)), 0.45)
    out = [Part("hand_back", "white", "arm", back, lo, hi, link="hand", ref="hand_shell"), Part("knuckle_plate", "white", "arm", kn, lo, hi, link="hand", ref="hand_shell")]
    core = smax(smax(S + 1.4, -room, 0.8), vmax(kit.local(FH)[2] + 1.0, -kit.local(FH)[2] - 29.5), 2.0); wd = dict(index=3.0, middle=3.1, ring=3.0, pinky=2.7, thumb=2.8)
    for n, Q in finger_points().items():
        up = np.array([-0.55, 0.75, 0.35]) if n == "thumb" else np.array([-1.0, 0.1, -0.1]); W = wd[n]
        for i in range(3):
            A, B = Q[i], Q[i + 1]; L = float(np.linalg.norm(B - A)); d = (B - A) / L; k = lib.unit(up - (up @ d) * d); s = np.cross(d, k); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = d, s, k, (A + B) / 2 - 2.3 * k
            a0, a1 = (-L / 2 + (0.4 if n == "thumb" else 1.3 if i else 1.0), L / 2 + (1.6 if i == 2 else -0.7)); H, c = (a1 - a0) / 2, (a1 + a0) / 2; tw = W * (1 - 0.06 * i)
            full = box([c, 0, 0], [H, tw, 2.35], 1.25 if i < 2 else 1.9); pl = smax(full, -(Z + 0.5), 0.4); pl = smax(pl, -box([c, 0, -0.9], [H - 1.0 if i == 2 else H + 2, tw - 1.0, 2.2], 0.6), 0.2)
            z = 6 + L / 2; out.append(Part(f"finger_{n}_{i + 1}", "white", "arm", pl, [-z] * 3, [z] * 3, link="hand", ref="hand_shell", F=M)); inner = kit.put(smax(box([-0.4, 0, -0.35], [L / 2 + 0.6, tw - 0.75, 1.9], 1.1), X - (L / 2 + (0.6 if i == 2 else 0)), 0.3), M); core = vmin(core, inner)
    t = finger_points()["thumb"][0] + np.array([1.2, -1.4, -0.8]); core = vmin(core, kit.rod(np.array([-98.5, 12.0, 226.5]), t, 3.4))
    for n, Q in finger_points().items():
        if n != "thumb": core = vmin(core, kit.rod(Q[0] + [2.2, 0, 0.5], Q[0] + (Q[0] - Q[1]) * 0.45 + [3.4, 0, 0], 2.1))
    return out, Part("hand_core", "black", "arm", core, [-124, -10, 172], [-74, 40, 244], link="hand", ref="hand_frame")


def ghosts(M):
    """visible frame of the arm as painted patches of the soft solid, only for pictures and score; no core within 0.8 mm of a limb plate of M"""
    from scipy.spatial import cKDTree
    f = TMP / "ghost.npz"
    if not f.exists():
        import paint, score
        X_ = paint.paint({"arm": score.standin()["arm"], "torso": score.standin()["torso"]}); np.savez(f, **{f"{n}__{k}": v for n, m in X_.items() if n in ("shoulder_joint", "elbow_joint", "arm_piston", "arm_hose", "elbow_disc", "forearm_frame", "wrist") for k, v in (("v", m.v), ("t", m.t))}, core__v=score.standin()["arm"].v, core__t=score.standin()["arm"].t)
    d = np.load(f); o = {}; near = cKDTree(np.concatenate([m.v for n, m in M.items() if m.link not in ("shoulder", "hand")]))
    for n in sorted({k.split("__")[0] for k in d}):
        v, t = d[n + "__v"].astype(float), d[n + "__t"]; q = v[t]; a = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = np.zeros_like(v); [np.add.at(N, t[:, k], a) for k in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        w = v - N * (2.6 if n == "core" else 0.6); q = w[t]; t = t[(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * N[t[:, 0]]).sum(1) > 0]      # thin places fold over: drop them
        if n == "core": c = w[t].mean(1); t = t[(c[:, 2] > 236) & (c[:, 0] < -46) & (near.query(c)[0] > 0.8)]
        o["ghost_" + n] = kit.Mesh(w, t, name="ghost_" + n, colour="black" if n == "core" else kit.PARTS[n]["colour"], zone="arm", link="", ref="elbow_joint" if n == "core" else n)
    return o


# ---------------------------------------------------------------- how the parts go on. from = direction the part comes from: (frame, angle) on a limb, or a world vector
def _dir(F, a): return (F[:3, 0] * math.cos(a * D2) + F[:3, 1] * math.sin(a * D2)).round(3).tolist()


ORDER = [("pad_lip", POUT.round(3).tolist(), "one ring, no seam", "black ring under the rim of the pad, with the raised block in the notch; goes on before the pad"),
         ("shoulder_pad", POUT.round(3).tolist(), "one cap, no seam (the concept draws none)", "drops into the ring of the lip from outside"),
         ("upper_arm_front", _dir(FU, 150), "half 1 of the white upper-arm shell", "front and chest side; meets half 2 on the line rear_fold of the concept (FOLDU), its front edge ends beside the gold plate"),
         ("upper_arm_back", _dir(FU, 275), "half 2 of the white upper-arm shell", "rear side; line rear_fold (FOLDU) from the top edge to the tip of the elbow notch"),
         ("upper_arm_rear", _dir(FU, 20), "cover piece", "gold plate, last on the upper arm, closes the front edge of half 1"),
         ("upper_arm_cylinder", _dir(FU, 32), "cover piece", "grey cylinder detail, lies on the gold plate"),
         ("forearm_shell_inner", _dir(FE, 195), "half 1 of the white forearm shell", "body side; line rear_fold of the concept (FOLDF) from the elbow notch to the wrist"),
         ("forearm_shell_outer", _dir(FE, 318), "half 2 of the white forearm shell", "outer rear side; line rear_fold (FOLDF); its front edge ends beside the strip"),
         ("forearm_shell_front", _dir(FE, 62), "own plate", "front panel, borders are the panel lines of the concept"),
         ("forearm_strip", _dir(FE, 35), "cover piece", "gold strip, closes the border between front panel and half 2"),
         ("forearm_vent", _dir(FE, 20), "insert", "carbon insert in the window of the strip"),
         ("cuff", _dir(FE, 24), "one piece with its bolt", "gold cuff; the bolt sits in the dish of the strip and carries the blade"),
         ("blade", CUFF[1].round(3).tolist(), "one piece", "root stands 7 mm deep in the cup of the cuff, comes from above along the cuff axis"),
         ("hand_back", _dir(FH, 10), "one plate", "back of the hand"), ("knuckle_plate", lib.unit(np.array(_dir(FH, 4)) - 0.25 * FH[:3, 2]).round(3).tolist(), "one plate", "knuckles, three grooves, no cut")]


def seams(M):
    o = {n: dict(body=M[n].link, colour=M[n].colour, material="resin, painted", comes_from=d, division=w, note=t) for n, d, w, t in ORDER}
    o["forearm_vent"]["paint"] = "rim grey, mesh carbon"; F = [n for n in M if n.startswith("finger")]
    for n in F: o[n] = dict(body="hand", colour="white", material="resin, painted", comes_from=lib.unit(-np.array([1.0, -0.1, 0.1])).round(3).tolist() if "thumb" not in n else lib.unit([-0.55, 0.75, 0.35]).round(3).tolist(), division="one plate", note="cap on the back of one finger link, may be one piece with it")
    o["hand_core"] = dict(body="hand", colour="black", material="-", division="-", note="NOT armour: proposal for the shape of the hand under the plates, stand-in for pictures")
    return dict(unit="mm, world, LEFT arm, rest pose", gap_between_parts=GAP, order=[q[0] for q in ORDER] + F, lines=dict(FOLDU=dict(frame=FU.round(5).tolist(), axis=CU, points_angle_height=FOLDU), FOLDF=dict(frame=FE.round(5).tolist(), axis=CF, points_angle_height=FOLDF)), parts=o)


def check(M):
    """closed solids, gaps at rest, servos, territory near the chest, every joint through its range, way in of every part"""
    import manifold3d as mf
    m = {n: mf.Manifold(mf.Mesh(q.v, q.t.astype(np.uint32))).simplify(0.02) for n, q in M.items() if n != "hand_core"}; J = C["joints"]; o = dict(closed={n: q.status() == mf.Error.NoError and M[n].bodies == 1 for n, q in m.items()}); N = list(m)
    G = {(a, b): round(lib.gap(m[a], m[b], 1.0), 2) for i, a in enumerate(N) for b in N[i + 1:]}; o["gaps_under_0.3"] = {f"{a} / {b}": g for (a, b), g in G.items() if g < 0.3}
    sv = {k: lib.put(lib.servo(s["type"], s.get("ears") == "on"), s["matrix"]) for k, s in C["servos"].items() if k.startswith("a_")}; o["servo_gap"] = {k: min((round(lib.gap(m[n], q, 5), 2), n) for n in N) for k, q in sv.items()}
    T = lib.load(UB / "contract/territory-arm.stl", 0.02); o["outside_territory_mm3_inside_x_-56"] = {n: round(q, 1) for n in N if (q := (m[n] - T).trim_by_plane((1, 0, 0), -56.0).volume()) > 0.5}
    K = ["shoulder_roll", "arm_twist", "elbow", "wrist"]; o["joint_clash_mm3"] = {}
    for i, j in enumerate(K):
        kids = {J[x]["child"] for x in K[i:]}; mv = [n for n in N if M[n].link in kids]; fx = [n for n in N if n not in mv]; a0, a1 = J[j]["range"]
        for a in np.linspace(a0, a1, int((a1 - a0) / 7.5) + 1):
            A = lib.rot(J[j]["point"], J[j]["axis"], float(a))
            for n in mv:
                q = lib.put(m[n], A)
                for f in fx:
                    if (g := lib.gap(q, m[f], 0.5)) < 0: o["joint_clash_mm3"][f"{j} {a:.0f}: {n} / {f}"] = round(-g, 1)
    o["way_in_clash_mm3"] = {}
    for i, (n, d, _, _) in enumerate(ORDER):
        on = {**{q[0]: m[q[0]] for q in ORDER[:i] if M[q[0]].link == M[n].link}, **{k: q for k, q in sv.items() if C["servos"][k].get("body") == M[n].link}}
        for t in (0.6, 1.2, 2, 3, 5, 8, 12, 18, 25):
            q = m[n].translate((np.array(d) * t).tolist())
            for k, f in on.items():
                if (g := lib.gap(q, f, 0.5)) < -0.05: o["way_in_clash_mm3"][f"{n} at {t} mm / {k}"] = round(-g, 1)
    return o


if __name__ == "__main__":
    import shutil, score
    pitch = float(sys.argv[1]) if len(sys.argv) > 1 else 0.2; b = bases(); H, core = hand(b); M = build([*shoulder(b), *upper_arm(b), *forearm(b), *blade_cuff(b), *H, core], pitch)
    out = HERE if pitch <= 0.2 else TMP / "draft"; out.mkdir(exist_ok=True); new = out / "stl.new"; shutil.rmtree(new, ignore_errors=True); kit.save(M, new); shutil.rmtree(out / "stl", ignore_errors=True); new.rename(out / "stl")
    (out / "seams.json").write_text(json.dumps(seams(M), indent=1), encoding="utf8"); c = check(M); c["volume_mm3"] = {n: round(float(m.tm().volume)) for n, m in M.items()}; c["pitch"] = pitch; (out / "check.json").write_text(json.dumps(c, indent=1), encoding="utf8")
    print(json.dumps({k: v if k != "closed" else [n for n, q in v.items() if not q] or "all" for k, v in c.items()}, indent=0))
    G = ghosts(M); beside([*M.values(), *G.values()], out / "beside.png"); r = {s: score.run({**M, **G}, "arm", stance=s, out=str(out / f"score-{s}.png"), spots=12) for s in ("view", "mean")}
    (out / "score.json").write_text(json.dumps(r, indent=1), encoding="utf8")

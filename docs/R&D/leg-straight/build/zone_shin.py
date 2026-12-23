"""Shin zone of the straight-leg prototype: white shell, carbon calf strip, dark lining behind the hem arches.

    "$VIPLA_PY" zone_shin.py [out folder] [pitch]        # build, score, check
    from zone_shin import parts; build(parts())          # list of Part, each with .sits_on

The skin is a smooth radius table R(theta, z) (zone_shin_body.json, B-spline in z, Fourier in theta) fitted to the white outlines of five
views. All edges and grooves are curves (theta, z) on that skin, read back from the concept pictures: theta in degrees around the vertical
axis (w 1.5, y -20) of F_shin, 0 = outer, 90 = front, -90 = rear, 180 = inner side."""
import functools
import json
import pathlib
import sys

import numpy as np
from scipy.interpolate import BSpline, PchipInterpolator
from scipy.spatial import cKDTree

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit  # noqa: E402
from geo import Tab, X, Y, Z, clip, grid3, hypot, smax, smin, sqrt, vmax, vmin  # noqa: E402
from kit import F_shin, Part, build, check, save  # noqa: E402

ZONE = "shin"
RAD = np.pi / 180

# ------------------------------------------------------------------ numbers
T_WALL, T_LIP, T_THIN, LIP_R = 1.5, 1.7, 1.1, 0.85            # skin, thickness at the lips, at the front V and front hem, outer lip radius
GAP = 0.35                                                    # white shell to carbon strip: dark line, seen width about 0.6 with the lip
# top edge of the white shell, all round (closed)
TOP = [(92, -37.3), (84, -36.45), (78, -34.95), (72, -31.95), (66, -27.85), (60, -22.8), (55.5, -19.3), (52.7, -17.8), (50, -17.35), (46, -18.6), (40, -20.85),
       (34, -22.7), (27, -23.9), (20, -24.1), (12, -24.2), (6, -24.0), (0, -23.4), (-6, -22.1), (-11, -20.2), (-16.2, -17.5), (-21.2, -14.5), (-25.8, -11.8),
       (-30, -9.4), (-34.5, -8.0), (-39, -7.5), (-43.5, -8.2), (-47.5, -10.1), (-52, -13.1), (-56.5, -16.2), (-61.5, -18.7), (-67, -19.5), (-75, -19.6), (-82.8, -19.4),
       (-88.7, -17.5), (-94, -13.9), (-99.2, -10.8), (-105.2, -8.6), (-112, -7.2), (-120, -6.2), (-130, -5.7), (-139, -5.8), (-146.5, -6.9), (-152.5, -9.1), (-158, -12.9),
       (-163.5, -16.9), (-169, -20.0), (-175.5, -22.1), (-183, -22.8), (-190, -22.5), (-197, -21.6), (-204, -20.5), (-210, -19.2), (-216, -17.75), (-221, -16.7),
       (-225, -16.65), (-229, -18.1), (-234, -21.6), (-240, -25.9), (-245.5, -30.3), (-251.6, -33.95), (-258.8, -36.3)]
# lower edge (closed); the calf window cuts through it at the rear
HEM = [(90, -105.1), (84, -105.6), (78, -106.8), (71, -108.7), (65, -109.9), (59, -109.7), (53.3, -106.7), (47.7, -101.3), (41.5, -96.9), (35.5, -94.1), (29.3, -92.4),
       (21.4, -91.1), (12, -90.4), (0, -89.95), (-12, -90.0), (-22, -90.5), (-30, -91.4), (-38, -93.0), (-46, -95.6), (-53.8, -99.3), (-60.5, -101.5), (-70, -101.5), (-90, -100.5),
       (-101, -100.2), (-107, -99.5), (-114, -98.1), (-122, -96.2), (-130, -94.2), (-138, -92.1), (-146.5, -90.0), (-156, -88.8), (-168, -88.05), (-180, -87.8), (-192, -88.2),
       (-199, -89.0), (-204.6, -90.15), (-210.7, -92.1), (-217, -95.4), (-222.2, -99.8), (-225.7, -104.2), (-229.7, -107.5), (-235, -108.55), (-240, -108.0), (-246, -106.9), (-253, -105.85), (-262, -105.25)]
# calf window: z, inner edge, outer edge (degrees)
STRIP = [(-34.8, -77.3, -73.7), (-36, -77.2, -73.8), (-38, -77.8, -73.5), (-42, -80.7, -71.0), (-46, -84.8, -67.7), (-50, -89.4, -63.6), (-54, -94.2, -59.8), (-58, -98.3, -57.0),
         (-62, -101.2, -55.9), (-66, -102.5, -56.0), (-70, -102.8, -56.8), (-74, -102.6, -57.8), (-78, -102.3, -58.9), (-82, -102.0, -59.9), (-86, -101.8, -60.9),
         (-90, -101.6, -61.7), (-94, -101.6, -62.4), (-98, -101.8, -63.0), (-104, -102.0, -63.5)]
T_LINING, LINING_TOP = 0.85, -84.0                            # dark skin inside the hem; it touches the ankle collar, assemble.py joins the two
STRIP_BOTTOM, STRIP_WIDE, STRIP_DEEP, T_STRIP = -98.6, 0.35, 1.1, 0.9       # lower end; window cut wider by this (its white wall shows); panel below the skin
# front panel groove, from the outer hem arch over the top to the inner hem arch
GROOVE = [(24, -92.5), (24.5, -86), (25.5, -78), (27, -70), (28, -64), (30.5, -60.3), (35, -57.8), (42, -55), (50, -52.4), (57, -50.6), (62, -50.1), (70, -49.9), (80, -49.9), (90, -49.8),
          (100, -49.4), (110, -49.0), (120, -48.7), (127, -48.9), (133, -49.6), (140, -51.0), (148, -53.4), (155, -56.4), (159.5, -59.6), (162, -64), (163, -70), (163.5, -78), (163.5, -86), (163.5, -91)]
SEAM_REAR = [(-161.5, -14), (-161, -27.4), (-159.5, -34), (-158, -42), (-157.5, -50), (-156.5, -58), (-156, -66), (-156, -74), (-155.5, -82), (-154.5, -92)]        # faint line, inner side only
NOTCH = [[(-64.0, -18.5), (-64.8, -24), (-65.6, -30), (-66.2, -35.2)], [(-86.6, -18.5), (-86.2, -24), (-85.8, -30.5)]]                                 # two faint lines under the notch
CREASE = [[(57, -50.4), (55, -56), (54, -63), (55.2, -74), (58.8, -86), (63.5, -95), (68.3, -102.3)], [(126.5, -48.9), (126, -56), (125.6, -66), (124.8, -76), (123, -88), (120, -101.4)]]
SCREWS = [(68.4, -102.4), (55.6, -47.6), (119.9, -101.4), (131.9, -45.2)]


# ------------------------------------------------------------------ skin
_b = json.loads((HERE / "zone_shin_body.json").read_text())
AX0 = np.array(_b["axis"])
_K, _zk, _c = _b["K"], np.array(_b["knots"]), np.array(_b["coef"])
_t = np.r_[[_zk[0]] * 3, _zk, [_zk[-1]] * 3]
_spl = BSpline(_t, _c.T, 3)                                   # z -> (2K+1) Fourier coefficients


def radius(th, z):
    """Skin radius in mm at theta (degrees), z (arrays of one shape)."""
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
    c = _spl(np.clip(z, _zk[0] + 1e-6, _zk[-1] - 1e-6))
    k, t = np.arange(1, _K + 1), th[..., None] * RAD
    return (c * np.concatenate([np.ones((*th.shape, 1)), np.cos(k * t), np.sin(k * t)], -1)).sum(-1)


def skin(th, z, depth=0.0):
    """Point of the skin in F_shin, moved inward by depth along the normal."""
    f = lambda a, b: np.stack([AX0[0] + radius(a, b) * np.cos(np.asarray(a) * RAD), AX0[1] + radius(a, b) * np.sin(np.asarray(a) * RAD), np.broadcast_to(b, np.shape(a))], -1)
    th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
    p = f(th, z)
    if np.any(depth):
        p = p - np.asarray(depth)[..., None] * normal(th, z)
    return p


def normal(th, z, e=0.05):
    f = lambda a, b: np.stack([radius(a, b) * np.cos(a * RAD), radius(a, b) * np.sin(a * RAD), b * np.ones_like(a)], -1)
    n = np.cross(f(th + e, z) - f(th - e, z), f(th, z + e) - f(th, z - e))
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


# ------------------------------------------------------------------ distance tables: skin distance and, at the foot point, distance to each curve
LO, HI, H = np.array([-27.0, -50.0, -117.0]), np.array([30.0, 14.0, 2.0]), 0.5
G = [np.arange(LO[i], HI[i] + H, H) for i in range(3)]
TH, ZZ = np.arange(-180, 180, 0.5), np.arange(-118, 4.01, 0.25)
BAND = 5.0


@functools.lru_cache(1)
def _foot():
    """Per grid node: signed distance to the skin and the foot point (theta, z)."""
    P = np.stack(np.meshgrid(*G, indexing="ij"), -1).reshape(-1, 3)
    r, t = np.hypot(P[:, 0] - AX0[0], P[:, 1] - AX0[1]), np.degrees(np.arctan2(P[:, 1] - AX0[1], P[:, 0] - AX0[0]))
    D = r - radius(t, P[:, 2])                                # coarse: radial distance, used far from the skin
    near = np.abs(D) < 2.2 * BAND
    a, b = np.meshgrid(TH, ZZ, indexing="ij")
    S = skin(a.ravel(), b.ravel())
    N = normal(a.ravel(), b.ravel())
    d, i = cKDTree(S).query(P[near], workers=-1)
    q = P[near] - S[i]
    dn = (q * N[i]).sum(1)
    f = P[near] - dn[:, None] * N[i]                          # foot on the tangent plane of the nearest sample
    ft, fz = np.degrees(np.arctan2(f[:, 1] - AX0[1], f[:, 0] - AX0[0])), f[:, 2]
    T, F = t.copy(), P[:, 2].copy()
    T[near], F[near], D[near] = ft, fz, dn
    return D.reshape([len(g) for g in G]), T, F


def _table(v):
    return grid3(X, Y, Z, Tab(LO, (H, H, H), np.clip(v.reshape([len(g) for g in G]), -9, 9)))


def _curve(pts, closed=False, step=0.1):
    """Smooth dense curve (theta, z) through control points: monotone cubic over the chord length."""
    p = np.array(pts, float)
    if closed:
        p = np.r_[p, p[:1] - [360 * np.sign(p[0, 0] - p[-1, 0]), 0]] if abs(p[0, 0] - p[-1, 0]) > 180 else np.r_[p, p[:1]]
        n = len(p) - 1
        p = np.r_[p[n - 4:n] - (p[n] - p[0]), p, p[1:5] + (p[n] - p[0])]
    s = np.r_[0, np.cumsum(np.hypot(np.diff(p[:, 0]) * 0.3, np.diff(p[:, 1])))]
    lo, hi = (s[4], s[-5]) if closed else (s[0], s[-1])
    g = np.linspace(lo, hi, int((hi - lo) / step) + 2)
    from scipy.interpolate import make_interp_spline
    return make_interp_spline(s, p, 3)(g) if len(p) > 3 else np.c_[np.interp(g, s, p[:, 0]), np.interp(g, s, p[:, 1])]


def _field(curve, inside=None):
    """Distance in mm from the foot point of every grid node to a curve on the skin, as an expression; signed (negative inside) when
    inside(theta, z) -> bool is given."""
    a, b = np.meshgrid(np.r_[TH, 180.0], ZZ, indexing="ij")
    d = cKDTree(skin(curve[:, 0], curve[:, 1])).query(skin(a.ravel(), b.ravel()), workers=-1)[0]
    if inside is not None:
        d = np.where(inside(a.ravel(), b.ravel()), -d, d)
    return _from_skin(d.reshape(a.shape))


def _line(pts, ext=(0, 0), step=0.1):
    """Distance to a drawn line on the skin. Built from two smooth signed tables (sideways, lengthwise), so that a narrow groove stays clean
    on the coarse grid. ext: mm by which the line runs on straight past its first and last point."""
    c = _curve(pts, step=step)
    S = skin(c[:, 0], c[:, 1])
    a, b = _unit(S[0] - S[5]), _unit(S[-1] - S[-6])
    k = np.arange(8, 0, -step)[:, None]
    L = np.r_[S[0] + a * k, S, S[-1] + b * k[::-1]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    s0, s1 = s[len(k)] - ext[0], s[len(k) + len(S) - 1] + ext[1]
    t = np.gradient(L, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    q = skin(np.degrees(np.arctan2(L[:, 1] - AX0[1], L[:, 0] - AX0[0])), L[:, 2])         # foot of the extension on the skin
    n = normal(np.degrees(np.arctan2(L[:, 1] - AX0[1], L[:, 0] - AX0[0])), L[:, 2])
    side = np.cross(n, t)
    aa, bb = np.meshgrid(np.r_[TH, 180.0], ZZ, indexing="ij")
    P = skin(aa.ravel(), bb.ravel())
    d, i = cKDTree(q).query(P, workers=-1)
    lat = np.clip(np.copysign(d, ((P - q[i]) * side[i]).sum(1)), -2, 2)                  # signed near the line; far away its sign can jump,
    along = np.maximum(s0 - s[i], s[i] - s1)                                              # so the plain distance keeps the solid whole there
    return vmax(abs(_from_skin(lat.reshape(aa.shape))), _from_skin(along.reshape(aa.shape)), _from_skin(d.reshape(aa.shape)) - 1)


def _unit(v):
    return v / np.linalg.norm(v)


def _from_skin(d):
    """Grid table of a value given on the skin (rows TH + 180, columns ZZ), read at the foot point of every node."""
    from scipy.ndimage import map_coordinates
    _, T, F = _foot()
    return _table(map_coordinates(d, [((T + 180) % 360) / (TH[1] - TH[0]), (F - ZZ[0]) / (ZZ[1] - ZZ[0])], order=1, mode="nearest"))


def _below(curve):
    """inside() for a curve that runs round the limb: True below it. Where it leans back, the crossing count decides."""
    c = np.r_[curve, curve[:1] + [[np.round((curve[-1, 0] - curve[0, 0]) / 360) * 360, 0]]] if abs(curve[-1, 0] - curve[0, 0]) > 180 else curve
    t0, z0, t1, z1 = c[:-1, 0], c[:-1, 1], c[1:, 0], c[1:, 1]

    def f(t, z):
        n = np.zeros(len(t), int)                             # crossings of the vertical ray upwards
        ut = np.unique(t)
        for u in ut:
            m = t == u
            zz = []
            for k in (-720, -360, 0, 360, 720):
                h = (t0 <= u + k) != (t1 <= u + k)
                if h.any():
                    zz += (z0[h] + (u + k - t0[h]) / (t1[h] - t0[h]) * (z1[h] - z0[h])).tolist()
            for q in zz:
                n[m] += z[m] < q
        return n % 2 == 1
    return f


def _strip_curve():
    p = np.array(STRIP)
    z = np.linspace(p[0, 0], p[-1, 0], 400)
    a, b = (PchipInterpolator(-p[:, 0], p[:, k])(-z) for k in (1, 2))
    return np.r_[np.c_[a, z], np.c_[np.linspace(a[-1], b[-1], 80), np.full(80, z[-1])], np.c_[b[::-1], z[::-1]], np.c_[np.linspace(b[0], a[0], 20), np.full(20, z[0])]]


@functools.lru_cache(1)
def fields():
    """All expressions in F_shin: D skin (negative inside), top/hem (negative on the shell side), strip (negative in the window), lines."""
    top, hem, st = _curve(TOP, True), _curve(HEM, True), _strip_curve()
    zz, a, b = -np.array(STRIP)[:, 0], np.array(STRIP)[:, 1], np.array(STRIP)[:, 2]
    fa, fb = PchipInterpolator(zz, a), PchipInterpolator(zz, b)
    w = lambda t, z: (z < STRIP[0][0]) & (z > STRIP[-1][0]) & (t > fa(-np.clip(z, STRIP[-1][0], STRIP[0][0]))) & (t < fb(-np.clip(z, STRIP[-1][0], STRIP[0][0])))
    up = _below(hem)
    a_, z_ = np.meshgrid(np.r_[TH, 180.0], ZZ, indexing="ij")
    bump = lambda c, w: np.clip((w - np.abs((a_ - c + 180) % 360 - 180)) / 14 + 0.5, 0, 1)
    v = np.maximum(bump(93, 40) * (z_ > -60), bump(93, 38) * (z_ <= -60))                  # front V edge and front of the hem: thin lips
    return dict(D=_table(_foot()[0]), top=_field(top, _below(top)), hem=_field(hem, lambda t, z: ~up(t, z)), strip=_field(st, w),
                lip=_from_skin(T_LIP + (T_THIN - T_LIP) * v),
                groove=_line(GROOVE), seam=_line(SEAM_REAR), notch=vmin(*[_line(c) for c in NOTCH]), crease=vmin(*[_line(c) for c in CREASE]))


# ------------------------------------------------------------------ shapes
def _shell(D, area, t, lip, r_out, r_in=0.3, lip_w=1.6):
    s = clip(area / lip_w + 1, 0, 1)
    d = t + (lip - t) * s * s * (3 - 2 * s)
    return smax(smax(D, area, 1.17 * r_out), -(D + d), 1.17 * r_in)


def _engrave(e, D, line, width, depth, r):
    return smax(e, -vmax(line - width / 2, -(D + depth)), 1.17 * r)


def _dimple(e, th, z, dia=1.7, depth=0.35):
    R = ((dia / 2) ** 2 + depth ** 2) / (2 * depth)
    c = skin(np.array([th]), np.array([float(z)]))[0] + normal(np.array([float(th)]), np.array([float(z)]))[0] * (R - depth)
    return smax(e, R - sqrt((X - float(c[0])) ** 2 + (Y - float(c[1])) ** 2 + (Z - float(c[2])) ** 2), 0.2)


def _part(name, colour, shape, sits_on, zlo=-112.0, zhi=-3.0, **k):
    p = Part(name, colour, ZONE, shape, [-26, -49, zlo], [29, 13, zhi], F=F_shin, link="shin", **k)
    p.sits_on = sits_on
    return p


def shapes():
    """The solids as expressions in F_shin."""
    f = fields()
    D = f["D"]
    white = smax(smax(f["top"], f["hem"], 1.0), STRIP_WIDE - f["strip"], 1.4)          # below the rim, above the hem, outside the calf window
    shell = _shell(D, white, T_WALL, f["lip"], LIP_R)
    shell = _engrave(shell, D, f["groove"], 0.65, 0.4, 0.2)
    shell = _engrave(shell, D, f["seam"], 0.5, 0.28, 0.15)
    shell = _engrave(shell, D, f["notch"], 0.5, 0.15, 0.12)
    shell = _engrave(shell, D, f["crease"], 0.6, 0.1, 0.15)
    for t, z in SCREWS:
        shell = _dimple(shell, t, z)
    win = f["strip"] - STRIP_WIDE
    g = 0.12 + (GAP - 0.12) * clip((D + 1.7) / 0.3, 0, 1)                                       # dark gap at the front, snug 0.12 at the back: no light through
    strip = _shell(D + STRIP_DEEP, vmax(win + g, STRIP_BOTTOM - Z), T_STRIP, T_STRIP, 0.25, 0.1)
    ears = vmax(D + T_WALL + 0.45, -(D + T_WALL + 1.25), win - 1.6, vmax(Z + 43, -56 - Z))      # ledge behind the shell: panel goes in from inside
    core = vmax(D + STRIP_DEEP + 0.4, -(D + T_WALL + 1.25), win + GAP + 0.6, vmax(Z + 43, -56 - Z))
    strip = smin(strip, smin(ears, core, 0.3), 0.3)
    s = clip(win / 1.2, 0, 1)                                                                   # 1 beside the window, 0 behind the strip
    out = D + (STRIP_DEEP + T_STRIP + 0.1) - (STRIP_DEEP + T_STRIP + 0.1 - T_WALL - 0.15) * s
    lining = vmax(out, -(out + T_LINING), f["hem"] + 0.8, Z - LINING_TOP)
    return {"shin_shell": shell, "calf_strip": strip, "shin_lining": lining}


def parts(pitch=0.35):
    s = shapes()
    return [_part("shin_shell", "white", s["shin_shell"], "inner frame"), _part("calf_strip", "carbon", s["calf_strip"], "shin_lining"),
            _part("shin_lining", "mesh", s["shin_lining"], "shin_shell", ref="ankle_core")]


def filler():
    """Test body only: a dark core 2.6 behind the skin that reaches 1.5 past the edges. It stands for the knee skirt, ankle core and frame, so
    that a hair-thin gap between this zone and its neighbours is not read as open background."""
    f = fields()
    return Part("test_filler", "black", ZONE, vmax(f["D"] + 2.6, f["top"] - 1.5, f["hem"] - 1.5), [-26, -49, -113], [29, 13, -3], F=F_shin, ref="")


def report(M, folder=HERE / "out"):
    """Overlay sheet and score file."""
    import score
    res = {"as_built": score.run(M, ZONE, out=folder / "shin-overlay.png"), "with_dark_filler": score.run({**M, **build([filler()], 0.5, quiet=True)}, ZONE)}
    for k, mesh in (("as_built", M), ("with_dark_filler", {**M, **build([filler()], 0.5, quiet=True)})):
        sc = score.Scene(mesh)
        for v in score.DEFAULT[None]:
            c = score.one(sc, v, ZONE, "view")["cnt"]["part"]
            res[k]["views"][v]["part_iou"] = {n: round(i / u, 3) for n, (i, u) in c.items() if u}
    res["note"] = "with_dark_filler: same parts plus a dark test body behind the edges (filler() in zone_shin.py), see there"
    (folder / "shin-score.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/lsb/shin/zone")
    pitch = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35
    M = build(parts(pitch), pitch)
    save(M, out)
    r = report(M)
    print({k: {v: o["part_iou"] for v, o in r[k]["views"].items()} for k in ("as_built", "with_dark_filler")})
    print(check(M), {n: (len(m.t), round(float(m.tm().volume))) for n, m in M.items()})

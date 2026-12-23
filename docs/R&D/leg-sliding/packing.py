"""Straight-pose packing check: do the inner frame and its servos fit inside the concept leg?
Run from the project root:  "$VIPLA_PY" "docs/R&D/leg-straight/packing.py"      (writes packing.png + packing.json next to this file)

Leg coordinates as in leg2.py, LEFT leg, mm: w sideways (+ = outer), y front, z up; the knee-disc centre is put at (y -8, z 0), the
centre of the present knee block. Concept outline = pixel edges read from side2 (depth) and back (width), steepest-gradient snapped.
Scale A = 3.34 px/mm in both views (doc 08). Scale B = 3.02 px/mm side, 2.957 px/mm back (robot 468 mm tall)."""
import json
import math
import pathlib
import sys

import numpy as np
from scipy.optimize import differential_evolution
from scipy.spatial import cKDTree

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCALES = {"A": (3.34, 3.34), "B": (3.02, 2.957)}
SKIN, GAP = 1.5, 0.3
NEED = SKIN + GAP                                            # outer surface -> bare part: one skin + assembly gap
KD, AD = (609.4, 974.0), (641.1, 1319.0)                    # disc centres in side2, px
KB, AB = (435.0, 977.0), (386.0, 1305.0)                    # mid-points of the disc pairs in back, px
# side2 rows: y_px, front, back          back rows: y_px, outer, inner (image-left leg)
SH_S = np.array([[1040, 552, 684], [1050, 548, 688], [1060, 549, 691], [1070, 553, 694], [1085, 560.4, 697.4], [1100, 564, 699], [1115, 569, 698.9], [1125, 573.5, 697.6],
                 [1137, 575.5, 695.5], [1150, 577.8, 691.6], [1162, 579.8, 688], [1175, 581.2, 684.4], [1187, 581.8, 680.6], [1200, 581.8, 678.4],
                 [1212, 581.3, 676.5], [1225, 580, 675.5], [1237, 578, 675.5], [1250, 575, 676.6], [1262, 572, 678.6], [1275, 568.7, 678.5], [1286, 567.5, 678]])
SH_B = np.array([[1032, 366, 479], [1044, 363, 480], [1056, 360, 481], [1068, 358, 481], [1080, 356, 481], [1092, 356, 481], [1104, 356, 480], [1116, 356, 478],
                 [1128, 357, 475], [1140, 358, 471], [1152, 359, 465], [1164, 360, 459], [1176, 360, 453], [1188, 360, 449], [1200, 359, 445], [1212, 358, 441],
                 [1224, 357, 439], [1236, 355, 436], [1248, 352, 432], [1260, 350, 426], [1272, 349, 424]])
TH_S = np.array([[690, 491, 664], [715, 484, 669], [740, 481, 662], [760, 480, 657], [780, 480, 654], [800, 481, 655], [820, 483, 657], [840, 486, 658],
                 [860, 489, 658], [880, 493, 656.5], [905, 498, 653]])
TH_B = np.array([[700, 399, 564], [720, 394, 564], [740, 390, 564], [760, 387, 559], [780, 384, 555], [800, 382, 552], [820, 379, 547], [840, 378, 540], [860, 378, 531],
                 [880, 378, 527], [900, 381, 521], [915, 385, 515]])
# white-shell rims seen from the side, px (x, y)
RIM_SH = [(560, 1085), (572, 1060), (590, 1030), (605, 1038), (620, 1046), (632, 1048.5), (645, 1045), (655, 1035), (658.5, 998), (663, 998)]
RIM_TH = [(497, 905), (530, 935), (555, 955), (562, 957), (570, 952), (580, 940), (590, 928), (605, 919), (620, 915.5), (632, 920), (640, 935), (644, 942)]
HEM = [(567, 1286), (597, 1310), (603, 1300), (610, 1280), (620, 1258), (635, 1246), (655, 1246), (668, 1258), (677, 1274)]
FOOT_TOP = [(459, 1402), (462, 1392), (470, 1383), (490, 1373), (520, 1358), (527, 1350), (547, 1328), (568, 1303), (590, 1320), (607, 1345), (635, 1356),
            (650, 1363), (668, 1345), (675, 1310), (690, 1345), (694, 1385), (694, 1412)]
FLOOR_PX = 1416.0
TILT = math.cos(math.atan2(KB[0] - AB[0], AB[1] - KB[1]))    # back view: leg axis leans 8.5 deg
# datasheet drawings 01, 03, 04 in figures/servo-drive: L, T, case height without gear dome, with dome, with spline, shaft offset, ears (total length, from, to)
SV = {"STS3032": (23.0, 12.0, 27.5, 27.5, 31.9, 5.79, (32.0, 20.5, 22.0)), "SCS0009": (23.3, 12.1, 21.45, 25.25, 28.45, 5.7, (32.5, 16.8, 18.4)), "SC-2304": (23.5, 8.0, 23.4, 23.4, 26.8, 5.85, (29.5, 16.3, 19.3))}
AX = dict(w=np.array([1., 0, 0]), y=np.array([0, 1., 0]), z=np.array([0, 0, 1.]))


# ------------------------------------------------------------------ concept surface
def side(x, y, sc):
    s = SCALES[sc][0]
    return -8 + (KD[0] - np.asarray(x, float)) / s, (KD[1] - np.asarray(y, float)) / s


class Surf:
    """Lofted superellipse sections (exponent n; n = 2 is an ellipse) with separate outer and inner half-widths."""

    def __init__(self, S, B, sc, n):
        ss, sb = SCALES[sc]
        LS, LB = AD[1] - KD[1], AB[1] - KB[1]
        self.yf, self.z = side(S[:, 1], S[:, 0], sc)
        self.yb = side(S[:, 2], S[:, 0], sc)[0]
        yb_px = KB[1] - self.z * ss / LS * LB               # same station along the leg in the back view
        ax = KB[0] + (KB[1] - yb_px) * (KB[0] - AB[0]) / LB
        self.wo = (ax - np.interp(yb_px, B[:, 0], B[:, 1])) / sb * TILT
        self.wi = (np.interp(yb_px, B[:, 0], B[:, 2]) - ax) / sb * TILT
        self.n = n
        o = np.argsort(self.z)
        for k in ("z", "yf", "yb", "wo", "wi"):
            setattr(self, k, getattr(self, k)[o])
        zz = np.arange(self.z[0], self.z[-1], .5)
        a = np.linspace(0, 2 * np.pi, 360, endpoint=False)
        c, s = np.cos(a), np.sin(a)
        C, S_ = np.sign(c) * abs(c) ** (2 / n), np.sign(s) * abs(s) ** (2 / n)
        g = [np.interp(zz, self.z, v)[:, None] for v in (self.yf, self.yb, self.wo, self.wi)]
        self.pts = np.stack([np.where(C > 0, C * g[2], C * g[3]), (g[0] + g[1]) / 2 + S_ * (g[0] - g[1]) / 2, np.repeat(zz[:, None], len(a), 1)], -1).reshape(-1, 3)
        self.tree = cKDTree(self.pts)

    def F(self, P, off=0.0):
        P = np.atleast_2d(P)
        yf, yb, wo, wi = (np.interp(P[:, 2], self.z, v) for v in (self.yf, self.yb, self.wo, self.wi))
        h = np.where(P[:, 0] > 0, wo, wi) - off
        return ((abs(P[:, 0]) / h) ** self.n + (abs(P[:, 1] - (yf + yb) / 2) / ((yf - yb) / 2 - off)) ** self.n) ** (1 / self.n) - 1

    def clear(self, P):
        """Distance from each point to the outer surface, + inside, - outside."""
        P = np.atleast_2d(P)
        return self.tree.query(P)[0] * np.where(self.F(P) < 0, 1, -1)

    def quick(self, P):
        """First-order distance, for the search only; results are re-measured with clear()."""
        P, e = np.atleast_2d(P), 1e-3
        f = self.F(P)
        return -f / np.maximum(np.hypot((self.F(P + [e, 0, 0]) - f) / e, (self.F(P + [0, e, 0]) - f) / e), 1e-6)

    def at(self, z):
        return [float(np.interp(z, self.z, v)) for v in (self.yf, self.yb, self.wo, self.wi)]


# ------------------------------------------------------------------ parts as point clouds
def box(c, L, T, H, eL, eT, eH, k=5):
    g = np.linspace(-.5, .5, k)
    G = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)
    G = G[(abs(G) > .499).any(1)]
    return np.asarray(c, float) + G[:, :1] * L * eL + G[:, 1:2] * T * eT + G[:, 2:] * H * eH


def tube(P, Q, r, k=14):
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    d = (Q - P) / np.linalg.norm(Q - P)
    u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [0, 1., 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)
    t = np.linspace(0, 1, k)[:, None, None]
    return (P + t * (Q - P) + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)).reshape(-1, 3)


class Servo:
    """c = centre of the box L x T x (case + dome). Long side along eL (shaft offset towards +eL), shaft along eH."""

    def __init__(self, kind, c, eL, eH):
        self.L, self.T, h0, self.H, self.Hs, self.off, ears = SV[kind]
        self.kind, self.c, self.eL, self.eH = kind, np.asarray(c, float), np.asarray(eL, float), np.asarray(eH, float)
        self.eT = np.cross(self.eH, self.eL)
        base = self.c - self.eH * self.H / 2
        self.shaft = self.c + self.off * self.eL + self.eH * self.H / 2
        self.tip = self.shaft + self.eH * (self.Hs - self.H)
        q = [box(base + self.eH * h0 / 2, self.L, self.T, h0, self.eL, self.eT, self.eH)]
        if self.H > h0:
            q.append(tube(base + self.off * self.eL + self.eH * h0, self.shaft, self.T / 2, 3))
            q.append(tube(base + (self.off - 7.1) * self.eL + self.eH * h0, self.shaft - 7.1 * self.eL, 2.0, 3))
        self.body = np.concatenate(q)
        self.ears = box(base + self.eH * (ears[1] + ears[2]) / 2, ears[0], min(self.T, 11.0), ears[2] - ears[1], self.eL, self.eT, self.eH)


def hits(a, b, m=0.0):
    """Two servo boxes closer than m? (separating axes; both boxes always share the w axis or are axis-parallel)"""
    d = b.c - a.c
    for e in (a.eL, a.eT, a.eH, b.eL, b.eT, b.eH):
        r = sum(abs(e @ s_.eL) * s_.L + abs(e @ s_.eT) * s_.T + abs(e @ s_.eH) * s_.H for s_ in (a, b)) / 2
        if abs(d @ e) >= r + m - 1e-6:
            return False
    return True


# ------------------------------------------------------------------ shin layouts
LEV = 7.0                                                    # crank = foot lever (1:1); 9 for the present rear rods
UP, FW = AX["z"], AX["y"]


def layout(name, p, ank, kind):
    """-> servos, rods [(P, Q)]. Rod foot = ankle axis + lever (front +, rear -). Rod centre 1 mm inside the spline tip, as in leg2.py."""
    Hs, H, L, T = SV[kind][4], SV[kind][3], SV[kind][0], SV[kind][1]
    sv, rods = [], []
    if name.startswith("stack"):                             # shafts sideways, one above the other (present idea)
        y1, z1, y2, dz, wr, t, w1, w2 = p
        f = -1 if name.endswith("rear") else 1
        lev = 9.0 if f < 0 else LEV
        eL = np.array([0, f * math.cos(t), math.sin(t)])
        for s, y, z, w in ((1, y1, z1, w1), (-1, y2, z1 - dz, w2)):
            a = Servo(kind, [-s * (Hs - H) / 2 + w, y, z], eL, [s, 0, 0])
            sv.append(a)
            rods.append((a.tip + [-s, f * lev, 0], np.array([s * wr, ank[0] + f * lev, ank[1] - 2.0])))
    elif name == "side by side":                             # shafts forward, cases next to each other
        y1, z1, wr = p
        for s in (1, -1):
            a = Servo(kind, [s * (T / 2 + .6), y1, z1], UP, FW)
            sv.append(a)
            rods.append((a.tip + [s * LEV, -1, 0], np.array([s * wr, ank[0] + LEV, ank[1] - 2.0])))
    elif name == "column":                                   # shafts forward, one case above the other, cranks to opposite sides
        y1, z1, y2, dz, wr, t, cr = p
        c, s_ = math.cos(t), math.sin(t)
        eH, eL = np.array([0, c, -s_]), np.array([0, s_, c])
        for s, y, z in ((1, y1, z1), (-1, y2, z1 - dz)):
            a = Servo(kind, [0, y, z], eL, eH)
            sv.append(a)
            rods.append((a.tip + [s * cr, -1, 0], np.array([s * wr, ank[0] + cr, ank[1] - 2.0])))
    elif name == "one in calf":
        y1, z1, wr, w1, t = p
        a = Servo(kind, [w1 - (Hs - H) / 2, y1, z1], [0, math.cos(t), math.sin(t)], [1, 0, 0])
        sv, rods = [a], [(a.tip + [-1, LEV, 0], np.array([wr, ank[0] + LEV, ank[1] - 2]))]
    return sv, rods


BND = {"stack rear (now)": [(-20, 2), (-60, -30), (-20, 2), (12, 20), (6.5, 9), (-.4, .4), (-3, 3), (-3, 3)],
       "stack front": [(-24, 0), (-60, -30), (-24, 0), (12, 20), (6.5, 9), (-.4, .4), (-3, 3), (-3, 3)],
       "side by side": [(-24, 0), (-62, -34), (6.5, 9)], "column": [(-24, -8), (-46, -33), (-24, -8), (24, 32), (6.5, 7.5), (-.25, .25), (7, 8.5)],
       "one in calf": [(-24, 0), (-62, -30), (0, 8), (-3, 3), (-.4, .4)]}


def rim_z(y, sc, rim=RIM_SH):
    a = np.array(side(*np.array(rim, float).T, sc)).T
    o = np.argsort(a[:, 0], kind="stable")
    return np.interp(y, a[o, 0], a[o, 1])


def score(name, p, ank, kind, sf, sc, parts=False):
    sv, rods = layout(name, p, ank, kind)
    dist = sf.clear if parts else sf.quick
    b = np.concatenate([s.body for s in sv])
    cb = float(dist(b).min())
    cs = float(min(dist(tube(s.shaft, s.tip, 4.0, 3)).min() for s in sv))                     # horn hub dia 8
    r = np.concatenate([tube(*q, 1.0) for q in rods])
    cr = float(dist(r[r[:, 2] > ank[1] + 16]).min())                                          # rod inside the white shell only
    rz = np.where(b[:, 1] > -1.6 * 3.02 / SCALES[sc][0], rim_z(-1.6, sc), rim_z(b[:, 1], sc))    # the black liner hides the front V
    top = float((rz - b[:, 2]).min())                                                         # cases stay below the white rim
    pen = 0.0
    if len(sv) == 2:
        if hits(*sv, 1.2):
            pen += 5 + abs(sv[0].T + 1.2 - abs(sv[0].c[2] - sv[1].c[2]))
        for i, s in enumerate(sv):                                                            # rod of one servo against the other case and hub
            R = tube(*rods[1 - i], 1.0, 24) - s.c
            pen += 4 * max(0, np.minimum.reduce([s.L / 2 - abs(R @ s.eL), s.T / 2 - abs(R @ s.eT), s.H / 2 - abs(R @ s.eH)]).max() + .5)
            h, q = (R + s.c - s.shaft) @ s.eH, R + s.c - s.shaft
            m = (h > 0) & (h < s.Hs - s.H)
            pen += 4 * max(0, 4.5 - np.sqrt(((q - h[:, None] * s.eH) ** 2).sum(1))[m].min()) if m.any() else 0
    if parts:
        e = np.concatenate([s.ears for s in sv])
        return dict(z_range=[round(float(b[:, 2].min()), 1), round(float(b[:, 2].max()), 1)], body=round(cb, 2), hub=round(cs, 2), rod=round(cr, 2), ears=round(float(dist(e).min()), 2), below_rim=round(top, 2), conflict=round(float(pen), 2))
    return -(min(cb, cs, cr) - 4 * max(0, .5 - top) - pen)


def best_layout(a):
    sc, n, name, kind = a
    sf, ank = Surf(SH_S, SH_B, sc, n), np.array([float(v) for v in side(*AD, sc)])
    r = min((differential_evolution(lambda p: score(name, p, ank, kind, sf, sc), BND[name], seed=k, maxiter=150, popsize=12, tol=1e-5, polish=False) for k in (1, 2)), key=lambda r: r.fun)
    q = score(name, r.x, ank, kind, sf, sc, True)
    q = dict(clearance=round(min(q["body"], q["hub"], q["rod"]), 2), p=[round(float(v), 3) for v in r.x], **q)
    sv, rods = layout(name, r.x, ank, kind)
    P = np.concatenate([*[s.body for s in sv], *[tube(s.shaft, s.tip, 4.0, 3) for s in sv], *[tube(*q_, 1.0, 40) for q_ in rods], shank(ank, name)])
    q["shank"] = round(float(sf.clear(w)[(w[:, 2] > ank[1] + 16) & (w[:, 2] < -25)].min()), 2) if len(w := shank(ank, name)) else None
    for d in ("top", "bottom"):
        q["insert_" + d] = insertion(sf, sc, P, d)
    return f"{sc} n{n} {name} {kind}", q


# ------------------------------------------------------------------ insertion of the shank frame into a one-piece white shell
def insertion(sf, sc, P, direction, gap=0.3, ver=False):
    """Search (dz, dy, tilt) from fully outside to seated: P may never enter the wall (1.5 mm) of the white shell. Returns (reached, how far)."""
    hem = np.array(side(*np.array(HEM, float).T, sc)).T
    hem = hem[np.argsort(hem[:, 0])]
    c0 = np.array([-14.0, -55.0])
    D = np.arange(0, 118, 2.0)
    Y = np.arange(-24, 25, 1.0)
    T = np.radians(np.arange(-24, 25, 3.0))
    sg = 1 if direction == "top" else -1

    def free(d, y, t):
        c, s = math.cos(t), math.sin(t)
        q = P.copy()
        yy, zz = P[:, 1] - c0[0], P[:, 2] - c0[1]
        q[:, 1], q[:, 2] = c0[0] + c * yy - s * zz + y, c0[1] + s * yy + c * zz + sg * d
        top = rim_z(q[:, 1], sc)
        nb = (q[:, 1] < -19) & (abs(q[:, 0]) < 3.7 + 2.5 * np.clip((q[:, 2] + 21) / 13, 0, 1))      # rear notch
        top = np.where(nb, np.minimum(top, -21.5), top)
        z0 = np.interp(q[:, 1], hem[:, 0], hem[:, 1])
        m = (q[:, 2] < top + gap) & (q[:, 2] > z0 - gap)
        if not m.any():
            return True
        k = q[m]
        return not ((sf.F(k, -gap) < 0) & (sf.F(k, SKIN + gap) > 0)).any()

    seen = {(0, int(abs(Y).argmin()), int(abs(T).argmin()))}
    if not free(0, 0, 0):
        return False, "seated position itself touches the wall"
    todo, best = list(seen), 0
    while todo:
        i, j, k = todo.pop()
        best = max(best, i)
        if i == len(D) - 1:
            return True, "out"
        for a, b, c in ((1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 1, 0), (1, -1, 0), (1, 0, 1), (1, 0, -1)):
            q = (i + a, j + b, k + c)
            if q in seen or not (0 <= q[0] < len(D) and 0 <= q[1] < len(Y) and 0 <= q[2] < len(T)):
                continue
            seen.add(q)
            if free(D[q[0]], Y[q[1]], T[q[2]]):
                todo.append(q)
    return False, f"stuck after {D[best]:.0f} mm"


# ------------------------------------------------------------------ foot volume
def foot_clear(P, sc, hw=((-34, 9), (-28, 12), (-14, 13), (10, 15), (28, 16), (42, 14), (50, 8))):
    """Signed clearance (approx.) in the foot body: side profile from side2, half-width by y (mm at scale B, estimated)."""
    s = SCALES[sc][0]
    f = 3.02 / s
    a = np.array(side(*np.array(FOOT_TOP, float).T, sc)).T
    a = a[np.argsort(a[:, 0], kind="stable")]
    z0 = (KD[1] - FLOOR_PX) / s
    ay = side(AD[0], AD[1], sc)[0]
    q = np.linspace(a[0, 0], a[-1, 0], 160)
    zt = np.interp(q, a[:, 0], a[:, 1])
    h = np.array(hw) * f
    d_top = np.array([np.where(True, np.hypot(q - p[1], zt - p[2]), 0).min() * (1 if p[2] < np.interp(p[1], a[:, 0], a[:, 1]) else -1) for p in P])
    d_w = np.interp(P[:, 1] - ay, h[:, 0], h[:, 1], left=0, right=0) - abs(P[:, 0])
    d_z = P[:, 2] - z0 - 0.0
    return np.minimum.reduce([d_top, d_w, d_z])


# ------------------------------------------------------------------ report
def fit_all():
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(sc, n, name, kind) for sc in "AB" for n in (2.0, 2.2) for name in BND for kind in ("SCS0009", "SC-2304")]
    with ProcessPoolExecutor(12) as ex:
        res = dict(ex.map(best_layout, jobs))
    for k, v in res.items():
        print(f"  {k:32s}", {a: b for a, b in v.items() if a != "p"})
    return res


def foot_fit(sc):
    ay, az = (float(v) for v in side(*AD, sc))
    out = {}
    for kind in ("SCS0009", "SC-2304"):
        best = None
        for nm, eL, eH in (("shaft up, long fore-aft", "y", "z"), ("shaft up, long sideways", "w", "z"), ("shaft fore-aft, long sideways", "w", "y"),
                           ("shaft fore-aft, long up", "z", "y"), ("shaft sideways, long fore-aft", "y", "w"), ("shaft sideways, long up", "z", "w")):
            def f(p):
                c, s = math.cos(p[2]), math.sin(p[2])
                rot = lambda v: np.array([v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]])
                a = Servo(kind, [0, p[0], p[1]], rot(AX[eL]), rot(AX[eH]))
                q = a.body
                d = np.hypot(q[:, 1] - ay, q[:, 2] - az).min()      # keep out of the ankle joint: 6 mm
                return -(foot_clear(q, sc).min() - max(0, 6 - d))
            r = differential_evolution(f, [(ay - 25, ay + 45), (az - 30, az + 5), (-.8, .8)], seed=2, maxiter=50, popsize=10, tol=1e-4)
            if best is None or -r.fun > best[0]:
                best = (round(-r.fun, 2), nm, [round(float(r.x[0] - ay), 1), round(float(r.x[1] - az), 1), round(math.degrees(r.x[2]))])
        out[kind] = best
    return out


def present_frame():
    """Clearance of the present leg2_L frame parts to the concept surface (knee centres made equal)."""
    import trimesh
    sys.path[:0] = [str(ROOT / "docs/vipla/tools/armor-modules"), str(ROOT / "docs/vipla/tools/frame")]
    import leg_modules as L1
    J = {j["name"]: L1.Joint(j) for j in json.loads((ROOT / "docs/vipla/frames/VPII/joints.json").read_text(encoding="utf-8"))["joints"]}
    K = J["knee_L"]
    R = np.stack([K.a, K.f, K.u])
    D = ROOT / "docs/vipla/armors/Tusker/vpii-modular/leg2_L"
    out = {}
    for sc in "AB":
        st, ss = Surf(TH_S, TH_B, sc, 2.2), Surf(SH_S, SH_B, sc, 2.2)
        for nm, sf in ([(q, st) for q in ("f_thigh", "f_kservo", "f_khorn", "f_krod", "f_rails", "f_carriage", "f_hipyoke")] + [(q, ss) for q in ("f_shin", "f_aservo0", "f_aservo1", "f_arod0", "f_arod1")]):
            m = trimesh.load(D / f"{nm}.stl")
            q = (np.vstack([m.vertices, m.triangles_center]) - K.c) @ R.T
            q = q[(q[:, 2] > sf.z[0] + 1) & (q[:, 2] < sf.z[-1] - 1)]
            if len(q) > 25000:
                q = q[:: len(q) // 25000 + 1]
            c = sf.clear(q)
            i = int(c.argmin())
            out[f"{sc} {nm}"] = dict(min=round(float(c[i]), 2), at=[round(float(v), 1) for v in q[i]], share_below_need=round(float((c < NEED).mean()), 3))
    return out


def knee_options(sc, r_disc=12.0, T=0.098):
    """Side silhouette of pins + gear sectors + link roots outside the disc and outside both white shells; tooth stress (Lewis)."""
    from shapely.geometry import Point, Polygon, box as sbox
    from shapely.ops import unary_union
    f = 3.02 / SCALES[sc][0]
    th = Polygon([tuple(float(v) for v in side(x, y, sc)) for x, y in RIM_TH] + [(-27, 60), (33, 60)])
    sh = Polygon([tuple(float(v) for v in side(x, y, sc)) for x, y in RIM_SH] + [(-38, -45), (2, -60), (6, -45)])
    lew = {10: .201, 12: .245, 13: .261, 14: .276, 15: .289, 16: .295, 20: .322, 24: .337, 26: .346}
    C = Point(-8, 0)
    vis = lambda g: g.difference(unary_union([C.buffer(r_disc * f, 64), th.buffer(0), sh.buffer(0)]))
    rows = []
    for p, m, z in ((0, None, None), (10, .5, 20), (12, .5, 24), (12, .75, 16), (12, 1.0, 12), (13, 1.0, 13), (16, .8, 20), (16, 1.0, 16), (26, 1.0, 26)):
        r = p / 2
        g = []
        for s in (1, -1):
            c = Point(-8, s * r)
            g += [c.buffer(3.4 if p else 5.0, 48), sbox(-8 - 5, min(0, s * 22) if p == 0 else min(s * r, s * 22), -8 + 5, max(0, s * 22) if p == 0 else max(s * r, s * 22))]
            if p:
                w = Polygon([(-8, s * r)] + [(-8 + 40 * math.sin(math.radians(a)), s * r - s * 40 * math.cos(math.radians(a))) for a in range(-64, 65, 4)])
                g.append(c.buffer(r + m, 64).intersection(w))
        u = unary_union(g)
        core = unary_union([g_ for i, g_ in enumerate(g) if i % (3 if p else 2) != 1])        # pins and sectors only (links are inside the shells or painted dark)
        v = vis(core)
        reach = max(math.hypot(x + 8, y) for x, y in core.convex_hull.exterior.coords)
        F = T / (r / 1000) if p else 0.0
        rows.append(dict(p=p, module=m, teeth=z, reach=round(reach, 1), hidden_by_disc=bool(reach <= r_disc * f), visible_mm2=round(v.area, 1),
                         tooth_force_N=round(F, 1), lewis_MPa_both=round(F / (5.0 * m * lew[z]), 1) if p else None, lewis_MPa_stall=round(3.4 * F / (5.0 * m * lew[z]), 1) if p else None,
                         wall_between_pins=round(p - 3.0, 1) if p else None))
    return rows


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    J = dict()
    print("== dimensions")
    for sc in "AB":
        s, b = SCALES[sc]
        ank = [round(float(v), 1) for v in side(*AD, sc)]
        J[f"dim {sc}"] = d = dict(shin_side=round(math.dist(KD, AD) / s, 1), shin_back=round(math.dist(KB, AB) / b, 1), ankle_yz=ank, ankle_height=round((FLOOR_PX - AD[1]) / s, 1),
                                  knee_disc=round(72 / s, 1), ankle_disc=round(61 / s, 1), hip_disc_above_knee=round((KD[1] - 672) / s, 1), hip_disc_forward=round((KD[0] - 581) / s, 1),
                                  knee_width=round(120 / b, 1), ankle_width=round(80 / b, 1))
        print(sc, d)
        sf = Surf(SH_S, SH_B, sc, 2)
        J[f"shin {sc}"] = T = [[z] + [round(v, 1) for v in sf.at(z)] for z in ((-25, -33, -42, -50, -60, -70, -80, -86, -92, -98) if sc == "B" else (-23, -30, -38, -45, -54, -63, -72, -78, -83, -88))]
        for r in T:
            print("   z %4d front %5.1f back %6.1f outer %5.1f inner %5.1f | depth %.1f width %.1f" % (*r, r[1] - r[2], r[3] + r[4]))
        st = Surf(TH_S, TH_B, sc, 2)
        J[f"thigh {sc}"] = T = [[z] + [round(v, 1) for v in st.at(z)] for z in (24, 32, 40, 48, 56, 64, 72, 80)]
        for r in T:
            print("   thigh z %4d front %5.1f back %6.1f outer %5.1f inner %5.1f | depth %.1f width %.1f" % (*r, r[1] - r[2], r[3] + r[4]))
    print("== present frame against the concept surface")
    J["present"] = present_frame()
    for k, v in J["present"].items():
        print("  ", k, v)
    print("== shin layouts (worst clearance to the OUTER surface; need %.1f)" % NEED)
    J["shin_layouts"] = fit_all()
    print("== servo in the foot")
    J["foot"] = {sc: foot_fit(sc) for sc in "AB"}
    print("  ", J["foot"])
    print("== knee options")
    for sc in "AB":
        J[f"knee {sc}"] = knee_options(sc)
        for r in J[f"knee {sc}"]:
            print("  ", sc, r)
    print("== thigh servo STS3032, shaft sideways, long side fore-aft")
    for sc in "AB":
        for n in (2.0, 2.2):
            st = Surf(TH_S, TH_B, sc, n)
            def f(p):
                a = Servo("STS3032", [p[1], p[0], p[2]], [0, -1, 0], [1, 0, 0])
                return -min(st.clear(a.body).min(), st.clear(tube(a.shaft, a.tip + 2 * a.eH, 5)).min())
            r = differential_evolution(f, [(-20, 20), (-8, -4), (36, 46)], seed=1, maxiter=40)
            J[f"thigh servo {sc} n{n}"] = v = dict(clear=round(-r.fun, 2), y=round(float(r.x[0]), 1), w=round(float(r.x[1]), 1), z=round(float(r.x[2]), 1))
            print("  ", sc, n, v)
    print("== rearmost position of the knee servo case (z = 45, w = -4), n = 2")
    for sc in "AB":
        st, r = Surf(TH_S, TH_B, sc, 2.0), {}
        for need in (NEED, NEED + 1.2):
            ok = [y for y in np.arange(-20, 12, .25) if st.clear(Servo("STS3032", [-4, y, 45], [0, -1, 0], [1, 0, 0]).body).min() >= need]
            r[f"need {need:.1f}"] = [float(ok[0]), float(ok[-1])] if ok else None
        J[f"knee servo y {sc}"] = r
        print("  ", sc, r)
    print("== thigh frame through a closed 1.5 mm thigh shell, straight up / straight down (z 23..93); spare room beyond skin + gap")
    for sc in "AB":
        st, kt = Surf(TH_S, TH_B, sc, 2.0), J[f"thigh servo {sc} n2.0"]
        k = Servo("STS3032", [kt["w"], kt["y"], kt["z"]], [0, -1, 0], [1, 0, 0])
        parts_ = np.concatenate([k.body, tube(k.shaft, k.tip, 9, 3), *[box([s_ * 9, -8, 14], 11, 52, 5, AX["y"], AX["z"], AX["w"]) for s_ in (1, -1)],
                                 *[tube([-14.4, -8, e], [14.4, -8, e], 6.75, 6) for e in (6, -6)]])
        r = {}
        for nm, sel in (("out through the top", lambda z: parts_[:, 2] <= z), ("out through the bottom", lambda z: parts_[:, 2] >= z)):
            v = []
            for z in range(int(st.z[0]) + 2, int(st.z[-1]) - 1, 5):
                q = parts_[sel(z)].copy()
                if len(q):
                    q[:, 2] = z
                    v.append((max((float(st.clear(q + [0, d, 0]).min()) - NEED) for d in range(-3, 13)), z))      # may shift fore-aft while passing
            r[nm] = [round(min(v)[0], 1), f"tightest at z {min(v)[1]}"]
        J[f"thigh insertion {sc}"] = r
        print("  ", sc, r)
    print("== clearance by height, column layout + side plates, inside of a 1.5 mm skin")
    for sc, kind in (("B", "SCS0009"), ("B", "SC-2304"), ("A", "SC-2304")):
        sf, ank = Surf(SH_S, SH_B, sc, 2.0), np.array([float(v) for v in side(*AD, sc)])
        q = J["shin_layouts"][f"{sc} n2.0 column {kind}"]
        sv, rods = layout("column", q["p"], ank, kind)
        pts = dict(case=np.concatenate([a_ for v in sv for a_ in (box(v.c - v.eH * (v.H - SV[kind][2]) / 2, v.L, v.T, SV[kind][2], v.eL, v.eT, v.eH, 13), v.body, tube(v.shaft, v.tip, 4, 3))]), rod=np.concatenate([tube(*v, 1.0, 120) for v in rods]), plate=shank(ank))
        T = []
        for z in range(-30, int(ank[1] + 24), -8):
            r = {k: round(float(sf.clear(v[abs(v[:, 2] - z) < 4]).min()) - SKIN, 1) for k, v in pts.items() if (abs(v[:, 2] - z) < 4).any()}
            T.append(dict(z=z, **r))
            print("  ", sc, kind, T[-1])
        J[f"by height {sc} {kind}"] = T
    J = json.loads(json.dumps(J, default=float))
    (HERE / "packing.json").write_text(json.dumps(J, indent=1), encoding="utf-8")
    draw(J)


def shank(ank, name="column"):
    """Two flat resin side plates, 2.0 thick, from the lower knee pin to the ankle cheeks. Column layout: straight, they flank the cases.
    Other layouts: the plates can only start under the cases. Discs and foot are fitted afterwards."""
    q = []
    z0 = -6.0 if name == "column" else -62.0
    for z in np.linspace(z0, ank[1] + 6, 40):
        t = (z + 6) / (ank[1] + 6)
        y, hd = -8 + t * (ank[0] + 8), np.interp(z, [ank[1] + 6, -90, -60, -6], [4.2, 4.0, 5.0, 5.5])
        q += [[s * w, y + e * hd, z] for s in (1, -1) for w in (6.5, 8.5) for e in (-1, -.5, 0, .5, 1)]
    return np.array(q)


def draw(J):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon as MP, Rectangle
    from PIL import Image, ImageEnhance
    from scipy.spatial import ConvexHull
    sc, n, kind = "B", 2.0, "SCS0009"
    sf, st = Surf(SH_S, SH_B, sc, n), Surf(TH_S, TH_B, sc, n)
    ank = np.array([float(v) for v in side(*AD, sc)])
    sv, rods = layout("column", J["shin_layouts"][f"{sc} n{n} column {kind}"]["p"], ank, kind)
    kt = J[f"thigh servo {sc} n{n}"]
    ks = Servo("STS3032", [kt["w"], kt["y"], kt["z"]], [0, -1, 0], [1, 0, 0])
    W, K_, G, S_, M_, HOT = "#eef0f2", "#2b2f36", "#8b95a1", "#2a78d6", "#c58a1a", "#e0402a"
    zfl = (KD[1] - FLOOR_PX) / SCALES[sc][0]
    fig = plt.figure(figsize=(20, 13))

    def hull(ax, P, i, j, sgn=1, **k):
        q = np.stack([sgn * P[:, i], P[:, j]], 1)
        ax.add_patch(MP(q[ConvexHull(q).vertices], closed=True, **k))

    pic = "docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001_%s.png"
    tr = lambda L: np.array(side(*np.array(L, float).T, sc)).T
    krod = np.array([[ks.tip[0] - 1, ks.shaft[1] + 6, ks.shaft[2]], [ks.tip[0] - 1, -8 + 9, 6]])
    for view, rect in (("side", [.03, .05, .25, .9]), ("rear", [.30, .05, .185, .9])):
        ax = fig.add_axes(rect)
        i = 1 if view == "side" else 0
        im = Image.open(ROOT / (pic % ("side2" if view == "side" else "back"))).convert("RGB")
        if view == "side":
            s_, c0, z0 = SCALES[sc][0], KD, 8.0
        else:
            im = im.rotate(math.degrees(math.atan2(KB[0] - AB[0], AB[1] - KB[1])), Image.BICUBIC, center=KB)
            s_, c0, z0 = SCALES[sc][1], KB, 0.0
        im = ImageEnhance.Brightness(im).enhance(1.35)
        e = [z0 + (0 - c0[0]) / s_, z0 + (im.width - c0[0]) / s_, (c0[1] - im.height) / s_, c0[1] / s_]
        ax.imshow(np.asarray(im), extent=e, alpha=.8, interpolation="bilinear", zorder=0)
        for v in sv + [ks]:
            hull(ax, v.body, i, 2, -1, fc=S_, ec="k", alpha=.62, zorder=3)
            hull(ax, tube(v.shaft, v.tip, 2.2, 3), i, 2, -1, fc="#ffd23e", ec="k", zorder=4)
        for P, Q in [*rods, krod]:
            ax.plot([-P[i], -Q[i]], [P[2], Q[2]], color=HOT, lw=3.2, zorder=5, solid_capstyle="round")
            for q in (P, Q):
                ax.plot(-q[i], q[2], "o", color=HOT, mec="k", ms=7, zorder=6)
        if view == "side":
            for (y, z), r in (((-8, 0), 11.9), (tuple(ank), 10.1), ((1.4, 100), 13)):
                ax.add_patch(Circle((-y, z), r, fc="none", ec=M_, lw=2.4, zorder=4))
            for z in (6, -6):
                ax.add_patch(Circle((8, z), 1.5, fc="w", ec="k", zorder=7)); ax.add_patch(Circle((8, z), 6.75, fc="none", ec="w", ls=":", lw=1.4, zorder=6))
            ax.add_patch(Circle((-ank[0], ank[1]), 1.5, fc="w", ec="k", zorder=7))
            for (x, z, t) in ((16.4, -102.7, "ankle axis\ntoday"), (7.3, 78.1, "hip pitch\naxis today")):
                ax.plot(x, z, "x", color="#00c2a8", ms=13, mew=3, zorder=8); ax.text(x + 3, z + 2, t, fontsize=10, color="#00c2a8", weight="bold", zorder=8)
            p = shank(ank); hull(ax, p, 1, 2, -1, fc="#00c2a8", ec="k", alpha=.22, zorder=2)
            ax.axhline(zfl, color="w", lw=1)
        else:
            p = shank(ank)
            for q in (p[p[:, 0] > 0], p[p[:, 0] < 0]):
                hull(ax, q, 0, 2, -1, fc="#00c2a8", ec="k", alpha=.45, zorder=2)
            for f_ in (sf, st):
                ax.plot(-f_.wo, f_.z, color="#ffd23e", lw=1.6); ax.plot(f_.wi, f_.z, color="#ffd23e", lw=1.6)
        ax.set_aspect("equal"); ax.set_ylim(-155, 118)
        ax.set_xlim(*((-55, 45) if view == "side" else (-38, 36)))
        ax.set_title("SIDE over the concept (3.02 px/mm)" if view == "side" else "REAR over the concept (2.957 px/mm)", fontsize=12)
        ax.set_ylabel("z, mm")
    zs = [("thigh, knee servo", ks.c[2], st), ("upper ankle servo", sv[0].c[2], sf), ("lower ankle servo", sv[1].c[2], sf), ("below the servos", -76, sf), ("waist", -86, sf)]
    for k, (t, z, f_) in enumerate(zs):
        ax = fig.add_axes([.515 + .163 * (k % 3), .675 - .325 * (k // 3), .15, .265])
        yf, yb, wo, wi = f_.at(z)
        a = np.linspace(0, 2 * np.pi, 200)
        for off, fc, ec in ((0, "w", "k"), (SKIN, "#e9edf1", G)):
            x = np.where(np.cos(a) > 0, (wo - off) * np.cos(a), (wi - off) * np.cos(a))
            ax.add_patch(MP(np.stack([-x, (yf + yb) / 2 + ((yf - yb) / 2 - off) * np.sin(a)], 1), closed=True, fc=fc, ec=ec, lw=1.4))
        for v in sv + [ks]:
            if abs(v.c[2] - z) < 6:
                hull(ax, v.body, 0, 1, -1, fc=S_, ec="k", alpha=.6)
                hull(ax, tube(v.shaft, v.tip, 2.2, 3), 0, 1, -1, fc="#ffd23e", ec="k")
        for P, Q in (rods if f_ is sf else [krod]):
            u = (z - P[2]) / (Q[2] - P[2])
            if -.1 <= u <= 1:
                q = P + max(u, 0) * (Q - P)
                ax.add_patch(Circle((-q[0], q[1]), 1, fc=HOT, ec="k"))
        if f_ is sf:
            p = shank(ank); p = p[abs(p[:, 2] - z) < 1.6]
            for q in (p[p[:, 0] > 0], p[p[:, 0] < 0]):
                hull(ax, q, 0, 1, -1, fc="#00c2a8", ec="k", alpha=.7)
        ax.set_aspect("equal"); ax.set_xlim(-33, 33); ax.set_ylim(-42, 38); ax.grid(alpha=.25)
        ax.set_title(f"{t}\nz {z:.0f}: {wo + wi:.1f} x {yf - yb:.1f} mm", fontsize=10.5)
    ax = fig.add_axes([.515 + .163 * 2, .36, .15, .275]); ax.axis("off")
    ax.text(0, .98, "blue  servo case (true drawing size)\nyellow  spline\nred  steel rods, dia 2\ngreen  shank side plates, 2.0 thick\ngold rings  concept discs\nwhite dots  knee and ankle pins\nwhite band  1.5 mm skin\n\nSections: front up, outer side left,\nplain ellipses.", va="top", fontsize=11)
    for k, (p, m) in enumerate(((0, None), (10, .5), (12, .75), (16, 1.0), (26, 1.0))):
        ax = fig.add_axes([.515 + .097 * k, .05, .09, .25])
        ax.add_patch(MP(np.concatenate([tr(RIM_TH), [[-24, 36], [32, 36]]]) * [-1, 1], closed=True, fc=W, ec=G))
        ax.add_patch(MP(np.concatenate([tr(RIM_SH), [[-34, -28], [-36, -36], [8, -40]]]) * [-1, 1], closed=True, fc=W, ec=G))
        ax.add_patch(Circle((8, 0), 11.9, fc="#f3e3c0", ec=M_, lw=2))
        for s in ((1, -1) if p else (0,)):
            ax.add_patch(Circle((8, s * p / 2), 1.5 if p else 2.5, fc=K_, zorder=5))
            if p:
                t = np.radians(np.arange(-64, 65, 4)); r = p / 2 + m
                q = np.stack([8 + r * np.sin(t), s * p / 2 - s * r * np.cos(t)], 1)
                ax.add_patch(MP(np.concatenate([[[8, s * p / 2]], q]), closed=True, fc=S_ if s > 0 else HOT, alpha=.6, ec="k"))
                ax.add_patch(Circle((8, s * p / 2), 3.4, fc="none", ec="k"))
        ax.set_aspect("equal"); ax.set_xlim(-12, 28); ax.set_ylim(-32, 32); ax.set_xticks([]); ax.set_yticks([])
        ax.set_title("one axis" if not p else f"p = {p}, module {m:g}", fontsize=10.5)
    fig.text(.755, .318, "Knee options, side view: pins, bosses and gear sectors against the concept disc (24 mm)", ha="center", fontsize=11.5)
    fig.savefig(HERE / "packing.png", dpi=72, facecolor="white")
    print("wrote packing.png")


if __name__ == "__main__":
    main()

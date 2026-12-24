"""Pelvis armour (left half; centre parts whole). World mm of the leg kit, x < 0 = robot left. See README.md for the kit.

    "$VIPLA_PY" zone_pelvis.py [--pitch 0.4] [--raw]      -> ../out-armour/stl + manifest.json, score sheet
Pelvis cameras: pR / pL = picture 'full' (robot right side mirrored / robot left side) with the 11.6 mm shift, pS = side2, pBL = back."""
import argparse, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; HP = HERE.parent
sys.path[:0] = [str(HERE), str(HP / "concept")]
import kit
from kit import *
from scipy.interpolate import RBFInterpolator
OUT = HP / "out-armour"
# ------------------------------------------------------------ cameras
_P = {v: np.array(CAM["views"][v]["P"]) for v in ("full", "side2", "back")}; _T = np.eye(4); _T[:3, 3] = (11.6, 0, -2.1); _M = np.diag([-1., 1, 1, 1])
_f = {v: CAM["views"][v]["K"][0][0] for v in _P}
PCAM = {"pR": (_P["full"] @ _T @ _M, _f["full"]), "pL": (_P["full"] @ _T, _f["full"]), "pS": (_P["side2"], _f["side2"]), "pBL": (_P["back"], _f["back"]), "pBR": (_P["back"] @ _M, _f["back"])}
_c0 = kit.camera
kit.camera = camera = lambda v, stance="view": PCAM[v] if v in PCAM else _c0(v, stance)
REFP = {p["id"]: p for p in json.load(open(HP / "concept/pelvis-ref.json", encoding="utf-8"))["parts"]}
C0 = (0.0, 6.0); FP = np.diag([-1., 1, 1, 1])                # polar frame: angle 0 = robot left, 90 = front, -90 = rear
def ang(p): p = np.atleast_2d(p); return np.degrees(np.arctan2(p[:, 1] - C0[1], -p[:, 0]))
def dens(p, h=3.):
    p = np.asarray(p, float); o = [p[:1]]
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / h))); o.append(a + (b - a) * np.arange(1, n + 1)[:, None] / n)
    return np.concatenate(o)
sym = lambda e: at(e, (-abs(X), Y, Z))
def tab2(a, b, xs, ys, D, smooth=0.): return lookup2(a, b, Tab((xs[0], ys[0]), (xs[1] - xs[0], ys[1] - ys[0]), nd.gaussian_filter(D, smooth) if smooth else D))
# ------------------------------------------------------------ guide surfaces
R0 = json.load(open(OUT / "tools/zone_pelvis_rear.json"))          # rear surface y(x, z) of concept.stl
_x, _z, _y = np.array(R0["x"]), np.array(R0["z"]), np.array(R0["y"], float)
def rear_table():
    y = _y.copy()
    for r in y:
        g = np.isfinite(r); r[~g] = np.interp(_x[~g], _x[g], r[g])
    i, j = np.meshgrid(np.arange(-52, .6, .5), np.arange(222, 286.1, .5), indexing="ij")
    from scipy.ndimage import map_coordinates
    D = map_coordinates(y, [(j - _z[0]) / (_z[1] - _z[0]), (i - _x[0]) / (_x[1] - _x[0])], order=1, mode="nearest")
    return i[:, 0], j[0], D
rx, rz, RD = rear_table()
def rear_guide(smooth_mm=2.0, push=0.0):
    """negative inside the body (in front of the rear skin), distance-like"""
    D = nd.gaussian_filter(np.concatenate([RD, RD[::-1][1:]]), smooth_mm / .5)[:len(rx)] + push
    g = np.sqrt(1 + np.gradient(D, .5, axis=0) ** 2 + np.gradient(D, .5, axis=1) ** 2)
    A, G = (lookup2(-abs(X), Z, Tab((rx[0], rz[0]), (.5, .5), q)) for q in (D, g))
    return (A - Y) / G
# belt skin: radius over (angle, height)
_pts = [(22, 290, 41.8), (26, 289, 41.6), (30, 287.5, 41), (35, 285.8, 41), (40, 283.8, 40.2), (45, 281.8, 39.4), (50, 279.5, 39.6), (54, 278, 39.6), (57, 275.8, 39),
        (24, 284, 43.6), (29, 282.2, 42.6), (35, 279.5, 42.8), (40, 276.9, 42.7), (43, 274.6, 42.6), (46, 271.9, 42.6), (47, 269.3, 42.6), (49, 266.2, 41.4),
        (18, 274.6, 43.8), (25, 272.9, 42.7), (32, 270.9, 42), (37, 269.1, 42.3), (43, 267.4, 42.3), (59, 272, 37.8), (62, 268.8, 37.9), (52, 266.1, 40.3), (56, 262, 39.6),
        (0, 274, 42.9), (0, 278, 42.9), (0, 282, 41.7), (0, 286, 39.8), (0, 290, 37.7), (10, 278, 43.2), (10, 282, 42.1), (10, 286, 40.8), (10, 290, 38.4), (-10, 274, 43.5), (-10, 278, 42.6), (-10, 282, 40.9), (-10, 286, 38.3), (-10, 290, 35.3),
        (-20, 270, 42.7), (-20, 274, 41.6), (-20, 278, 40.3), (-20, 282, 38.5), (-20, 286, 36.1), (-20, 290, 33.1), (-30, 270, 41.4), (-30, 274, 40.3), (-30, 278, 39.1), (-30, 282, 37.4), (-30, 286, 35.1), (-30, 290, 31.7),
        (-40, 266, 42.1), (-40, 270, 41.3), (-40, 274, 40.3), (-40, 278, 39.1), (-40, 282, 37.4), (-40, 286, 34.8)]
def _rearpts():
    o = []
    for x in np.arange(-24, .1, 3):
        for z in range(258, 286, 4):
            y = float(np.interp(z, rz, RD[int(round((x + 52) / .5))])); t = math.degrees(math.atan2(y - C0[1], -x)); r = math.hypot(x, y - C0[1])
            if t < -49: o.append((t, z, r))
    return o
def belt_table():
    P = np.array(_pts + _rearpts()); f = RBFInterpolator(P[:, :2] / [12, 6], P[:, 2], smoothing=.15, kernel="thin_plate_spline")
    th, z = np.linspace(-180, 180, 181), np.arange(256, 297, 1.); T, H = np.meshgrid(th.clip(-90, 66), z.clip(262, 292), indexing="ij")
    return th, z, nd.gaussian_filter(f(np.c_[T.ravel(), H.ravel()] / [12, 6]).reshape(T.shape), (1, 1))
_bt = belt_table(); _bt[2][:] += .55 * np.exp(-((_bt[0][:, None] + 15) / 9) ** 2 - ((_bt[1][None] - 278.5) / 5) ** 2)      # room for the ear of the roll servo
BELT = put(polar(*_bt, c=C0), FP)
# crotch tongue: profile in y, z and a crowned front
PROF = [(43.0, 290), (43.2, 260), (43.0, 252), (41.9, 248.6), (39.9, 243.5), (38.2, 238.3), (36.2, 234.4), (33.7, 231.5), (30.8, 229.6), (27, 228), (20, 226.2), (12.4, 225.1), (8, 225), (8, 290)]
CROTCH = polygon(PROF, Y, Z, r=.4, smooth=.8) + X * X * .0132
RC = vmax(vmin(16 - Y, Z - 232), 10.8 - Y)                     # the tongue has no rear wall
_wz = np.array([(224, 3.0), (227.5, 4.0), (229.3, 5.1), (231, 5.9), (232.9, 6.7), (234.8, 7.2), (236.7, 7.8), (239, 8.4), (241.2, 9.0), (243.4, 9.7), (246, 10.5), (248.6, 11.1), (251.2, 11.7), (253, 13.2), (258, 18.6), (262.4, 14.9), (264.8, 13.2), (266, 12.4), (270, 12.4)])
WIDTH = (abs(X) - interp(Z, _wz[:, 0], _wz[:, 1], .4)) * .8
# ------------------------------------------------------------ outlines
def L3(v, px, surf): return lift(v, dens(px), surf)[0]
def belt_lines():
    z_of = lambda P: (ang(P), P[:, 2])
    def curve_(items, s):
        t, z = np.concatenate([np.c_[z_of(P)] for P in items]).T; o = np.argsort(t); t, z = t[o], z[o]
        g = np.arange(t[0], t[-1] + .5, 1.); w = np.exp(-.5 * ((g[:, None] - t[None]) / s) ** 2) + 1e-12
        # local linear fit: no shrinking at the ends
        m = (w * t).sum(1) / w.sum(1); n = (w * z).sum(1) / w.sum(1); k = (w * (t - m[:, None]) * (z - n[:, None])).sum(1) / ((w * (t - m[:, None]) ** 2).sum(1) + 1e-6)
        return np.c_[g, n + k * (g - m)]
    f = lambda t, z: np.stack([-np.cos(np.radians(t)) * 41, C0[1] + 41 * np.sin(np.radians(t)), z], 1)
    T = lambda L: f(*np.array(L, float).T)
    lim = lambda P, a, b: P[(ang(P) > a) & (ang(P) < b)]
    top = curve_([T([(22, 290), (26, 289), (29, 288), (31, 287.1), (34, 286.2), (36, 285.3), (39, 284.2), (42, 283.1), (45, 281.8), (48, 280.6), (50, 279.5), (52, 278.3)]), lim(L3("pS", [(604, 539), (600, 537), (585, 536), (568, 537)], BELT), -12, 21), lim(L3("pBL", [(456, 546), (465, 546), (500, 561), (521, 571)], BELT), -90, -20), lim(L3("pBR", [(671, 546), (662, 547), (630, 561), (610, 571)], BELT), -90, -20)], 2.0)
    wg = curve_([T([(20, 285.1), (22, 284.5), (24, 283.9), (27, 283), (29, 282.2), (32, 280.9), (35, 279.5), (37, 278.2), (40, 276.9), (42, 275.7), (43.5, 274.6), (45, 273.3), (46, 271.9), (46.7, 270.6), (47.2, 269.3), (48, 267), (48.3, 265)]), lim(L3("pS", [(601, 551), (580, 551), (560, 553)], BELT), -12, 20), lim(L3("pBL", [(449, 560), (457, 560), (467, 565), (485, 582), (502, 593)], BELT), -90, -14), lim(L3("pBR", [(675, 559), (667, 561), (657, 571), (645, 586), (630, 596)], BELT), -90, -14)], 1.2)
    low = curve_([T([(18, 274.6), (22, 273.7), (25, 272.9), (27, 272.2), (29, 271.6), (32, 270.9), (35, 270), (37, 269.1), (40, 268.2), (43, 267.4), (45, 266.6), (48, 266.2)]), lim(L3("pS", [(593, 584), (575, 583), (560, 585)], BELT), -10, 20), lim(L3("pBL", [(441, 590), (457, 594), (480, 605), (500, 615)], BELT), -90, -14), lim(L3("pBR", [(680, 591), (670, 592), (650, 602), (632, 615)], BELT), -90, -14)], 2.0)
    wg[:, 1] -= .5 * np.clip((-8 - wg[:, 0]) / 8, 0, 1); low[:, 1] -= 1.2 * np.clip((24 - low[:, 0]) / 10, 0, 1) * np.clip((low[:, 0] + 50) / 15, 0, 1)
    k = .4 * np.clip((17 - top[:, 0]) / 6, 0, 1) * np.clip((top[:, 0] + 22) / 8, 0, 1); top[:, 1] -= k; wg[:, 1] -= .7 * np.clip((17 - wg[:, 0]) / 6, 0, 1) * np.clip((wg[:, 0] + 20) / 8, 0, 1)
    wg[:, 1] += .3 * np.clip((wg[:, 0] + 5) / 8, 0, 1); low[:, 1] += .4 * np.clip((-20 - low[:, 0]) / 10, 0, 1)
    end = L3("pR", [(584, 588), (585, 594), (582, 600), (575, 609), (571, 615), (567, 618)], BELT)
    rear = L3("pBL", [(521, 571), (503, 597), (500, 615)], BELT)
    return top, wg, low, np.c_[ang(end), end[:, 2]], np.c_[ang(rear), rear[:, 2]]
BL = belt_lines()
RA = 41 * RAD
def region(tz, grow=0., smooth=.3):
    """closed outline in (angle, height) -> world region, radial cut"""
    P = np.asarray(tz, float) * [RA, 1]; x, y, z = local(FP)
    return lookup2(atan2d(y - C0[1], x) * RA, z, poly_table([P], h=.12, margin=14, smooth=smooth)) - grow
def lineat(c, t): return np.interp(t, c[:, 0], c[:, 1])
def belt_regions():
    top, wg, low, end, rear = BL
    t0, t1 = rear[:, 0].min(), 50.5
    b_rear = lambda c, lo_, hi_: np.array([(t, lineat(c, t)) for t in np.arange(lo_, hi_, 1.)])
    r_top, r_mid, r_low = rear[0], rear[np.argmin(abs(rear[:, 1] - lineat(wg, -62)))], rear[-1]
    allb = np.concatenate([b_rear(top, r_top[0], 51), end, b_rear(low, r_low[0], 47)[::-1], rear[::-1]])
    wgs = wg[wg[:, 0] > r_low[0] + .5]
    gold = np.concatenate([wgs, b_rear(low, r_low[0], 47.5)[::-1], [(r_low[0], r_low[1]), (r_low[0] - .3, lineat(wg, r_low[0]) - .3)]])
    return allb, gold, low
R_ALL, R_GOLD, _low = belt_regions()
def below_low(d):
    """negative above (low edge of the gold - d)"""
    t = np.linspace(-120, 120, 241); d = d(t) if callable(d) else d; return tab2(atan2d(Y - C0[1], -X), X * 0, t, np.array([0., 1.]), np.repeat((np.interp(t, _low[:, 0], _low[:, 1]) - d)[:, None], 2, 1)) - Z
def pc(v, id_, side, grow=0., smooth=.8): return cone(v, [np.array(p, float) for p in REFP[id_]["views"][v_name(v)][side]], grow, smooth=smooth)
v_name = lambda v: "back" if v[:2] == "pB" else {"pR": "full", "pL": "full", "pS": "side2", "pBL": "back", "full_R": "full", "full_L": "full", "back_L": "back"}[v]
for _i in range(9): PCAM[f"pB{_i}"] = (_c0("back_L")[0] * (1 - _i / 8) + _P["back"] * _i / 8, _f["back"])
def butt_area(id_):
    """outline in the back picture: outer edge where the leg really stands (back_L), inner edge where the concept has it beside the rear plate (pBL, about 4.6 mm further in)"""
    if id_ == "buttock_rim": return vmin(*(pc(f"pB{i}", id_, "L") for i in range(7)))      # 1 mm less: stays clear of the belt carrier
    e = vmin(*(pc(f"pB{i}", id_, "L") for i in range(9))); a, b = np.array(BUTT_IN), np.array(BUTT_LOW)
    return smax(smax(e, (X - interp(Z, a[:, 0], a[:, 1], .6)) * .93, .4), (interp(X, b[:, 0], b[:, 1], .6) - Z) * .95, .4)
# smooth limits (z, x) beside the rear plate at 5 deg inward and (x, z) above the thigh at 10 deg rearward: without them the cuts leave steps in the edge
BUTT_IN = [(215, -4.8), (224, -5.0), (227, -5.4), (230, -6.2), (233, -7.25), (236, -8.35), (239, -9.35), (242, -10.2), (245, -11.15), (248, -12.4), (252, -14.2), (256, -16), (262, -16), (280, -16)]
BUTT_LOW = [(-50, 219), (-34, 221), (-28, 226.6), (-26, 226.1), (-23.5, 225.55), (-20.5, 224.9), (-17.5, 224.2), (-14.5, 223.4), (-12, 222.95), (-9.5, 223.05), (-7.5, 223.8), (-5.7, 225.3), (0, 230)]
def butt_clear(P, gap=.35):
    """shell and rim give way to the rear plate and the belt carrier over roll -5..20 (both turn about x -32, z 262)"""
    Q = vmin(P["rear_plate"][2], vmax(P["belt_liner"][2], Y + 12)); S = []
    for a in (-5, -3.75, -2.5, -1.25, 0, 2.5, 5, 10, 15, 20):
        c, s_ = math.cos(a * RAD), math.sin(a * RAD); S.append(at(Q, (c * (X + 32) + s_ * (Z - 262) - 32, Y, c * (Z - 262) - s_ * (X + 32) + 262)))
    w = vmin(*S)
    for n in ("buttock_shell", "buttock_rim"): P[n][2] = vmax(P[n][2], gap - w)
def butt_table():
    """buttock: smooth cubic through the rear skin of concept.stl (the dent at its lower edge left out), 0.9 mm further back"""
    i, j = np.meshgrid(rx, rz, indexing="ij"); u, v = (i + 25) / 17, (j - 247) / 22
    B = np.stack([u ** a * v ** b for a in range(5) for b in range(5 - a)], -1); g = (i > -43) & (i < -9) & (j > 229) & (j < 269) & ~((j < 241) & (i > -29))
    e = np.array([(x, z_, y_ - .06 * (x + 20)) for x in range(-36, -7, 4) for z_, y_ in ((221, -20.), (224, -22.6), (227, -24.6), (230, -26.1), (235, -27.5))]).repeat(12, 0)      # lower edge turned in, inside side2
    B2 = np.stack([((e[:, 0] + 25) / 17) ** a * ((e[:, 1] - 247) / 22) ** b for a in range(5) for b in range(5 - a)], -1); c = np.linalg.lstsq(np.r_[B[g], B2], np.r_[RD[g], e[:, 2]], rcond=None)[0]; q = np.stack([np.clip(u, -1.2, 1.1) ** a * np.clip(v, -1.2, 1.1) ** b for a in range(5) for b in range(5 - a)], -1) @ c
    print("  buttock fit: rms", round(float(np.sqrt(((q - RD)[g] ** 2).mean())), 2), "y at x -20:", [(z, round(float(q[64, np.argmin(abs(rz - z))]), 1)) for z in (226, 232, 238, 246, 256, 266)]); return q
def rear_guide_t(D, push):
    D = D + push; g = np.sqrt(1 + np.gradient(D, .5, axis=0) ** 2 + np.gradient(D, .5, axis=1) ** 2)
    A, G = (lookup2(-abs(X), Z, Tab((rx[0], rz[0]), (.5, .5), q)) for q in (D, g)); return (A - Y) / G
BUTT = rear_guide_t(butt_table(), -.9); REAR = rear_guide(1.6, -.8)
def raw_parts():
    """skins without seats and cuts: name -> (colour, link, expression, lo, hi)"""
    P = {}; add = lambda n, c, l, e, lo, hi: P.__setitem__(n, [c, l, e, lo, hi])
    lohi = ([-50, -34, 254], [-10, 48, 297]); rg, ra = region(R_GOLD), region(R_ALL)
    add("belt_white", "white", "pelvis", vmin(shell(BELT, vmax(ra, .08 - rg), 1.2, 1.3, lip_r=.4), allof(BELT + 1, -(BELT + 2.8), ra + .15, -(ra + 1.5), 1.5 - rg, -45 * RA - THB, THB - 38 * RA, k=.2)), *lohi)
    add("belt_gold", "gold", "pelvis", shell(BELT + .15, rg + .08, 1.05, 1.05, lip_r=.3), *lohi)
    inner = BELT + 1.35
    lip = vmax(below_low(lambda t: np.interp(t, [-42, -18], [1.8, 3.3])), -below_low(-2.), THB - 43.5 * RA, -86 * RA - THB)            # black lip that shows under the gold
    add("belt_liner", "black", "pelvis", allof(inner, -(inner + 1.2), vmin(region(R_ALL, -1.65), lip), THB - 46 * RA), *lohi)
    add("crotch_plate", "white", "pelvis", sym(vmax(allof(CROTCH, -(CROTCH + 1.6), WIDTH - .15, Z - UPPER, k=.6), RC)), [-21, 6, 222], [21, 46, 268])
    gl = image_line("pR", [np.array([(600, 668), (608, 662), (613, 659), (621, 649), (624, 647), (638, 648), (652, 648.5)], float)])
    P["crotch_plate"][2] = groove(P["crotch_plate"][2], CROTCH, sym(vmax(gl, X)), .55, .45)
    side = allof(CROTCH + 1.7, -(CROTCH + 15), WIDTH + .5, -(WIDTH + 1.7), Z - 256)
    wall = vmin(allof(FRONT, -(FRONT + 1.2), 5 - abs(X), FRONT_AREA), allof(CROTCH + 1.7, -(CROTCH + 2.9), WIDTH + .6, Z - 262.6, Z - UPPER + 1, 228 - Z))
    add("front_cover", "black", "pelvis", sym(vmax(anyof(side, wall), RC)), [-34, 0, 222], [34, 45, 272])
    for n, px, w, r in (("hip_hose", [(558, 628), (582, 668), (588, 684), (588, 692), (580, 697)], 2.6, .6), ("hip_piston", [(584, 680), (569, 702)], 8.5, .9)):
        add(n, "light" if "rod" in n else "gunmetal", "pelvis", allof(FRONT - r, -(FRONT + .6), image_line("pR", [np.array(px, float)]) - w / 2 / 2.85, FRONT_AREA + .3, X + 5), [-34, 0, 222], [0, 45, 272])
    add("rear_plate", "white", "pelvis", sym(allof(REAR, -(REAR + 1.6), pc("pBL", "rear_plate", "C", .35), Y + 4, k=.6)), [-24, -36, 224], [24, 0, 284])
    plug = vmin(vmax(REAR, abs(X) - 5.1, abs(Z - 250) - 5.1, Y + 29.1), vmax(abs(X) - 4.95, abs(Z - 250) - 4.95, Y + 20, -31 - Y)); hollow = vmax(abs(X) - 3.9, abs(Z - 250) - 3.9, -29.5 - Y)
    add("stand_plug", "white", "pelvis", vmax(plug, -hollow), [-7, -36, 243], [7, -18, 257])
    bs = allof(BUTT, -(BUTT + 1.5 + clip(vmin(-37.5 - X, 258 - Z) * .5, 0, 3)), butt_area("buttock_shell"), Y + 11, k=.6); add("buttock_shell", "white", "yoke", bs, [-50, -38, 214], [0, 0, 278])
    sh, ri = butt_area("buttock_shell"), butt_area("buttock_rim")
    br = vmin(sh + 1.6, vmax(ri, vmin(-36 - X, 260 - Z), 246 - Z), vmax(sh, ri - 2.2, 246 - Z, -36 - X)); add("buttock_rim", "gunmetal", "yoke", allof(BUTT + 1.6, -(BUTT + 2.8), br, Y + 12), [-46, -36, 218], [0, 0, 278])
    wing = allof(REAR + 1.7, -(REAR + 2.8), sym(pc("pBL", "rear_plate", "C", 1.2)), Y + 4, Z - 270, X + .15)
    P["belt_liner"][2] = vmin(P["belt_liner"][2], wing); P["belt_liner"][3:] = [-50, -36, 222], [0, 48, 297]
    band = lambda d0, d1: vmax(below_low(d1), -below_low(d0)); th = atan2d(Y - C0[1], -X) * RA
    add("belt_rail", "gunmetal", "pelvis", allof(BELT + .95, -(BELT + 2.0), band(1.8, 2.8), -(th + 6 * RA), th - 46 * RA, k=.1), *lohi)
    w, y, z = local(F_HIP); ra_ = hypot(y, z); an = atan2d(z, y); XR = (-26.5, -19.)
    arc = lambda a0, a1, r: vmax(a0 - an, an - a1) * (RAD * r)
    drum = allof(ra_ - 14.6, 13.4 - ra_, w - XR[1], XR[0] - w, arc(-20, 78, 14))
    fork = vmax(abs(w + 23) - 7.2, -6.6 - y, y - 13.6, 8.4 - z, z - 12.4, vmin(-y - 1.5, 4.3 - abs(w + 23)) * 1.0)
    core = anyof(drum, fork, k=.3); see = vmin(cone("full_L", [np.array(q, float) for q in REFP["hip_drum"]["views"]["full"]["L"]], .0), 0 * X + 99)
    see = vmax(see, 12.9 - ra_, drum - .05)
    add("hip_drum", "light", "yoke", vmax(core, see), [-50, -12, 222], [-16, 32, 266]); add("hip_drum_core", "black", "yoke", vmax(core, .02 - see), [-50, -12, 222], [-16, 32, 266])
    up, lo_ = (triangulate([("full_R", a), ("full_L", b)])[0] for a, b in (((552, 625), (688.5, 634)), ((551, 660), (695.5, 672))))
    d = (lo_ - up) / np.linalg.norm(lo_ - up); q0, q1 = up + d * 1, up + d * 24                  # rod of the two hips in 'full'; stands on the drum part, turns with the yoke
    add("hip_rod_front", "light", "yoke", cyl_(q0, q1, .95), [-50, 0, 222], [-16, 34, 268])
    P["hip_drum_core"][2] = vmin(P["hip_drum_core"][2], *(vmax(abs(w + 27.4) - 2.8, abs(z - c) - .8, y - loc(F_HIP, up + d * 8)[1] - .3, 9.5 - y) for c in (9, 11.4)))
    add("crotch_strut", "gunmetal", "pelvis", allof(BELT_STRUT, -(BELT_STRUT + 1.5), cone("pR", [np.array(STRUT_PX, float)])), [-32, 17, 250], [-8, 46, 280])
    for a in (((575, 597), (603, 633)), ((569, 604), (600, 645))): P["crotch_strut"][2] = groove(P["crotch_strut"][2], BELT_STRUT, image_line("pR", [np.array(a, float)]), .6, .45)
    return P
FRONT = (Y - 32.5 + X * X * .007) * .93                       # skin of the black front cover
FRONT_AREA = vmax(Z - 268, 236 - Z, abs(X) - 30, vmin(abs(X) - 23, 246 - Z), sym(cone("pR", [np.array([(557.5, 560), (660, 560), (660, 760), (559, 760)], float)])))      # leaves the rod of the yoke in sight
_u = np.array([-.975, -.136, .174]); F_HIP = kit._frame(np.array([-57.541, 6.668, 245.8]), _u, np.array([0, 0, 1.]))      # local X outer, Y front, Z up
STRUT_PX = [(580, 592), (590, 597), (600, 616), (601, 628), (591, 641), (569, 615)]
BELT_STRUT = (X * .33 + Y * .9 + Z * .28 - float(np.dot([.33, .9, .28], (-19.5, 38.9, 265.4)))) + 1.7
_hu = sorted([(0, 262.3), (4.3, 262.6), (6.3, 263), (7.9, 264), (9.6, 265), (10.8, 265.5), (12, 265.4), (13.2, 264.9), (30, 264.9)])
UPPER = interp(abs(X), *np.array(_hu).T, .3)
THB = atan2d(Y - C0[1], -X) * RA
_S = {}
def sweep_dist(*keys):
    """distance to the swept volumes (arm/sweep.py): pel = thigh + yoke seen from the pelvis, yoke = thigh seen from the yoke, pfix / yfix = fixed solids"""
    if not _S: _S.update(np.load(SWEEP))
    D = np.min([_S[k] for k in keys], 0); return grid3(-abs(X), Y, Z, Tab(_S["lo"], (float(_S["h"]),) * 3, D))
FRAME = "D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/tools/frame.pkl"      # snapshot of frame_pelvis.build() (arm/snap.py)
SWEEP = "D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/tools/sweep.npz"
def cut_parts(P, gap=.35):
    """moving room: gap; fixed frame: only what the 0.5 mm voxels need (the armour may touch it)"""
    for n, q in P.items():
        if n == "stand_plug": continue
        a, b = ("pel", "pfix") if q[1] == "pelvis" else ("yoke", "yfix")
        q[2] = vmax(smax(q[2], gap - sweep_dist(a), .3), -.2 - sweep_dist(b))
    return P
def seats(P):
    """pegs, bosses, clips to the frame (out-frame/keepout.json: 3.1 mm holes along y) and clearances between neighbours"""
    f = lambda n, e: P[n].__setitem__(2, e(P[n][2])); ax = abs(X); V = np.array
    peg = lambda x, z, y0, y1: cyl_((x, y0, z), (x, y1, z), 1.48)
    f("front_cover", lambda e: vmin(e, sym(vmin(vmax(cyl_((-4, 31.6, 260), (-4, 45, 260), 2.7), CROTCH + 1.8), peg(-4, 260, 27.1, 33)))))
    f("rear_plate", lambda e: vmin(vmax(e, vmin(5.2 - ax, 5.2 - abs(Z - 250))), sym(vmin(vmax(cyl_((-11.5, -26.95, 261), (-11.5, -33, 261), 2.6), REAR + .4), peg(-11.5, 261, -28.5, -21.2)))))
    eye = vmin(cyl_((-14, 24.7, 272), (-14, 26.6, 272), 3.1), cyl_((-14.5, 25.75, 272), (-21, 28.5, 272), 1.35), cyl_((-21, 28.5, 272), (-31, 32, 272.5), 1.5))
    f("belt_liner", lambda e: vmax(vmin(e, vmax(eye, BELT + 1.4), vmax(cyl_((-11.5, -25.7, 261), (-11.5, -26.9, 261), 4), REAR + 1.7)), -vmax(abs(X) - 7.3, abs(Z - 250) - 7.3), -cyl_((-14, 20, 272), (-14, 30, 272), 1.56), -cyl_((-11.5, -20, 261), (-11.5, -27.6, 261), 1.56)))
    f("crotch_strut", lambda e: vmin(e, cyl_((-14, 26.7, 272), (-14, 29, 272), 2.5), peg(-14, 272, 20.2, 28), cyl_((-14, 28.2, 272), (-20, 36.6, 269), 1.3)))
    w, y, z = local(F_HIP)
    b = lambda w0, w1, y0, y1, z0, z1: vmax(w0 - w, w - w1, y0 - y, y - y1, z0 - z, z - z1)
    hook = lambda w0, w1, t: vmin(b(w0, w1, -22.98 - t, -22.98, 1.5, 13.1), b(w0, w1, -22.98 - t, -17.3, 11.9, 13.1), b(w0, w1, -18.4, -17.3, 10.8, 13.1))
    # two hooks over the upper rail of the servo tray; the inner one is thin and carries the catch under the rail lip; the outer one carries the post to the shell
    clip_ = vmin(hook(-34.2, -30.6, 1.3), hook(-41.5, -38, .95), b(-41.5, -38, -23.5, -22.68, 8.45, 9.25), b(-41.5, -30.6, -24.3, -22.98, 1.5, 4.6), vmax(b(-34.2, -30.6, -45, -23.2, 5.8, 10.4), BUTT + 2.0))
    zpin = lambda rr, z0, z1: vmax(hypot(w + 32.3, y + 13.6) - rr, z0 - z, z - z1)
    f("buttock_rim", lambda e: vmin(e, clip_, b(-34.2, -30.6, -17.6, -11.9, 11.95, 13.1), zpin(1.0, 10.75, 12.1)))      # tongue and peg that lock the drum part
    f("hip_drum_core", lambda e: vmax(vmin(e, b(-34.3, -28.6, -16.0, -3.0, 10.68, 11.85)), -zpin(1.07, 9, 14)))
    sd = sweep_dist("pfix"); off = vmin(*(at(sd, (X - .96 * t, Y, Z + .29 * t)) for t in np.arange(0, 13, .8)))      # belt carrier comes off sideways: its rear wing must pass the frame
    f("belt_liner", lambda e: vmax(e, vmin(-.05 - off, -17 - Y)))
    q = P["crotch_strut"][2]; way = sym(vmin(*(at(q, (X, Y - t, Z)) for t in np.arange(0, 9, .8))))      # the strut comes off to the front
    f("front_cover", lambda e: vmax(e, .12 - way))
    # clearances: the first part gives way to the second
    for a, c, g in (("crotch_strut", "crotch_plate", .1), ("crotch_strut", "front_cover", .1), ("crotch_strut", "belt_white", .1), ("crotch_strut", "belt_gold", .1), ("front_cover", "belt_liner", .15), ("front_cover", "belt_gold", .1), ("front_cover", "belt_white", .1),
                    ("belt_liner", "belt_white", .05), ("belt_liner", "belt_gold", .05), ("belt_liner", "rear_plate", .05), ("belt_white", "rear_plate", .08), ("belt_gold", "rear_plate", .08), ("buttock_rim", "buttock_shell", .05), ("crotch_strut", "belt_liner", .1)):
        f(a, lambda e, q=P[c][2]: vmax(e, g - q))
    return P
PAINT = {"hip_rod_front": "hip_drum", "hip_hose": "front_cover", "hip_piston": "front_cover", "belt_rail": "belt_liner", "hip_drum_core": "hip_drum"}      # relief painted on its carrier: one print
# (outer part, carrier, depth of the carrier's rear face under the guide, guide, push direction, number of studs)
PAIRS = [("belt_white", "belt_liner", 2.55, BELT, (-.93, -.1, .35), 3), ("belt_gold", "belt_liner", 2.55, BELT, (-1, 0, 0), 3), ("crotch_plate", "front_cover", 2.9, CROTCH, (0, 1, 0), 2),
         ("buttock_shell", "buttock_rim", 2.8, BUTT, (-.08, -1, 0), 3), ("crotch_strut", "front_cover", 0, None, (0, 1, 0), 0)]
STUDS = []
def cyl_(p, q, r0, r1=None):
    p, q = np.asarray(p, float), np.asarray(q, float); L = float(np.linalg.norm(q - p)); d = (q - p) / L; V = (X, Y, Z)
    t = sum((V[i] - float(p[i])) * float(d[i]) for i in range(3)); rr = sqrt(sum((V[i] - float(p[i]) - t * float(d[i])) ** 2 for i in range(3)) + 1e-6)
    return allof(rr - r0, t - L, -t, k=.15)
def place(P, M, pair, clear):
    """stud places: room for a 1.9 mm radius land in both skins and a free tip behind the carrier"""
    a, b, dep, G, d, n = pair; d = kit._unit(np.array(d, float)); V = M[a].v[::3].astype(float); V = V[(V[:, 0] < -4.5) if a not in ("belt_white", "belt_gold", "buttock_shell") else slice(None)]
    V = V[abs(ev(G, V)) < .25]; V = V[np.random.default_rng(0).permutation(len(V))[:6000]]
    g = np.stack([ev(G, V + e) - ev(G, V - e) for e in np.eye(3) * .3], 1); g /= np.linalg.norm(g, axis=1)[:, None]; c = g @ d; V, c = V[c > .62], c[c > .62]
    u = kit._unit(np.cross(d, [0, 0, 1])); w = np.cross(d, u); ok = np.ones(len(V), bool); EA, EB = P[a][2], P[b][2]
    for k in range(9):
        o = (0 if k == 8 else 1.9) * (u * math.cos(k * math.pi / 4) + w * math.sin(k * math.pi / 4)); f = .55 if a.startswith("belt") else .8
        def proj(depth):                                     # point under the stud land at that depth below the guide
            Q = V + o - d * (depth / c)[:, None]
            for _ in range(4): Q = Q - d * ((ev(G, Q) + depth) / c)[:, None]
            return Q
        ok &= (ev(EA, proj(f)) < -.12) & (ev(EB, proj(dep - .6)) < -.12)
    tip = V - d * ((dep / c) + 1.2)[:, None]; lk = ("pel", "pfix") if P[a][1] == "pelvis" else ("yoke", "yfix")
    s_ = np.min([ev(sweep_dist(*lk), tip + e) for e in np.eye(3) * .01], 0); ok &= s_ > 1.45
    for x in STUDS: ok &= np.linalg.norm(np.cross(V - x["p"], x["d"]), axis=1) > 4
    V, c, s_ = V[ok], c[ok], s_[ok]; out = []
    if len(V):
        k = [int(np.argmax(np.linalg.norm(V - V.mean(0), axis=1)))]
        while len(k) < n:
            D = np.min([np.linalg.norm(V - V[j], axis=1) for j in k], 0)
            if D.max() < 5: break
            k.append(int(D.argmax()))
        out = [dict(outer=a, carrier=b, p=V[j], d=d, depth=float(dep / c[j]), free_behind=float(s_[j])) for j in k]
    return out, len(V)
def add_studs(P, pitch):
    M = scoremesh({n: q for n, q in P.items() if n in {k for x in PAIRS for k in x[:2]}}, pitch); STUDS.clear()
    for pair in PAIRS:
        if pair[3] is None: continue
        L, m = place(P, M, pair, None)
        if pair[0] == "buttock_shell":                       # places kept: the slots of module.py and the way of the rim were checked with them
            L = [dict(x, p=np.array(x["p"]), d=np.array(x["d"])) for x in json.load(open(OUT / "tools/studs.json")) if x["outer"] == pair[0]]
        print(f"  studs {pair[0]} -> {pair[1]}: {len(L)} of {pair[5]} ({m} places)", [np.round(x['p'], 1).tolist() for x in L]); STUDS.extend(L)
        for x in L:
            f = (lambda e: sym(e)) if pair[0] == "crotch_plate" else (lambda e: e); p, d, D = x["p"], x["d"], x["depth"]
            st = vmin(cyl_(p - d * .5, p - d * (D + 1.2), .95), sqrt(sum((v - float(q)) ** 2 for v, q in zip((X, Y, Z), p - d * (D + .65)))) - 1.2)
            st = vmax(st, pair[3] + .45); P[pair[0]][2] = vmin(P[pair[0]][2], f(st)); P[pair[1]][2] = vmax(P[pair[1]][2], -f(vmin(cyl_(p + d, p - d * (D + 3), 1.02), cyl_(p - d * (D + .02), p - d * (D + 3), 1.4))))
    return P
def roll_sweep(ms, step=1.25):
    """distance field of the yoke armour over roll -5..20, same grid as the sweep file"""
    import trimesh
    lo, h = np.asarray(_S["lo"]), float(_S["h"]); G = np.zeros(_S["pel"].shape, bool); pts = []
    for m in ms:
        t = m.tm(); p, i = trimesh.sample.sample_surface(t, int(t.area * 14), seed=2); pts += [p, p - t.face_normals[i] * .4]
    p = np.concatenate(pts) - [-32, 0, 262]
    for a in np.arange(-5, 20.1, step):
        c, s_ = math.cos(a * RAD), math.sin(a * RAD); k = np.rint((np.stack([c * p[:, 0] + s_ * p[:, 2] - 32, p[:, 1], c * p[:, 2] - s_ * p[:, 0] + 262], 1) - lo) / h).astype(int)
        k = k[((k >= 0) & (k < G.shape)).all(1)]; G[tuple(k.T)] = True
    G = nd.binary_closing(np.pad(G, 2), np.ones((3, 3, 3)))[2:-2, 2:-2, 2:-2]
    return (nd.distance_transform_edt(~G) * h - .25).astype(np.float32)
def finish(P, pitch):
    """order: outline -> cut by the swept room -> seats -> studs; the seats touch the frame, so they only get the moving room"""
    cut_parts(P); seats(P)
    for n in ("front_cover", "rear_plate", "belt_liner", "crotch_strut"): P[n][2] = vmax(P[n][2], .3 - sweep_dist("pel"))
    butt_clear(P)
    M = scoremesh({n: P[n] for n in ("buttock_shell", "buttock_rim", "hip_drum", "hip_drum_core", "hip_rod_front")}, pitch); _S["butt"] = roll_sweep(M.values())
    for n, q in P.items():
        if q[1] == "pelvis": q[2] = vmax(q[2], .3 - sweep_dist("butt"))
    P["hip_drum"][2], P["hip_drum_core"][2] = (vmax(P[n][2], .08 - yoke_sdf(), .3 - sweep_dist("yoke")) for n in ("hip_drum", "hip_drum_core"))
    P["hip_rod_front"][2] = vmax(P["hip_rod_front"][2], .08 - yoke_sdf(), .3 - sweep_dist("yoke"))
    return add_studs(P, pitch)
def yoke_sdf(h=.2):
    """fine distance to the yoke near its web (for the fork of the drum)"""
    if "ys" not in _S:
        import trimesh, pickle
        F = pickle.load(open(FRAME, "rb"))["hip_yoke"]; lo, hi = np.array([-48., -14, 236]), np.array([-14., 26, 266]); n = np.ceil((hi - lo) / h).astype(int); m = trimesh.Trimesh(F[1], F[2], process=False)
        p, i = trimesh.sample.sample_surface(m, int(m.area * 120), seed=0); G = np.zeros(n, bool)
        for d in (.1, .3, .5, .7): k = np.floor((p - m.face_normals[i] * d - lo) / h).astype(int); k = k[((k >= 0) & (k < n)).all(1)]; G[tuple(k.T)] = True
        G = nd.binary_fill_holes(nd.binary_closing(G, iterations=2)); _S["ys"] = Tab(lo + h / 2, (h,) * 3, ((nd.distance_transform_edt(~G) - nd.distance_transform_edt(G)) * h - np.where(G, -h / 2, h / 2)).astype(np.float32))
    return grid3(X, Y, Z, _S["ys"])
def frame_meshes():
    import pickle
    o = {}
    for n, (b, v, f) in pickle.load(open(FRAME, "rb")).items():
        if b in ("yoke_way", "pel_way", "thigh") or n == "stand_tube": continue
        c = "gunmetal" if n == "hip_disc" else "light" if any(k in n for k in ("shaft", "link", "pin")) else "black"
        o[n] = Mesh(v, f, name=n, colour=c, zone="thigh", link="pelvis" if b in ("pelvis", "roll_horn", "roll_link") else b, ref="")
    return o
DETAIL = ("hip_rod_front", "hip_hose", "hip_piston", "belt_rail")
def leg_meshes():
    """frozen leg + changed thigh parts of the frame snapshot; the thigh behind the cut in the buttock shell is painted white"""
    import pickle, score_pelvis as sp
    L = kit.load(sp.LEG); F = pickle.load(open(FRAME, "rb"))
    for n, (b, v, f) in F.items():
        if b == "thigh": L[n] = Mesh(v, f, name=n, colour="gunmetal" if n == "hip_disc" else "black", zone="thigh", link="thigh", ref="")
    m = L["thigh_inner_black"]; import trimesh
    t = trimesh.Trimesh(m.v, m.t, process=False)
    for _ in range(8):
        if t.edges_unique_length.max() < .8: break
        v, f = trimesh.remesh.subdivide(t.vertices, t.faces, np.nonzero(np.linalg.norm(np.diff(t.triangles[:, [0, 1, 2, 0]], axis=1), axis=2).max(1) > .8)[0]); t = trimesh.Trimesh(v, f, process=False)
    g = (ev(pc("back_L", "buttock_shell", "L"), t.triangles_center) < 0) & (t.triangles_center[:, 1] < -8) & (t.face_normals[:, 1] < .2)
    L["thigh_inner_black"] = Mesh(t.vertices, t.faces[~g], name="thigh_inner_black", colour="black", zone="thigh", link="thigh", ref="")
    return L, Mesh(t.vertices, t.faces[g], name="paint_inner_black", colour="white", zone="thigh", link="thigh", ref="buttock_shell")
def scoremesh(P, pitch):
    ps = [Part(n, c, "thigh", e, lo, hi, link=l, ref="", pitch=.5 if n in DETAIL else 1) for n, (c, l, e, lo, hi) in P.items()]
    M = build(ps, pitch)
    return {n: m for n, m in M.items() if len(m.t)}
RIBS = {"front_cover": [(s_ * 4, 260, 27.9, 31.2) for s_ in (-1, 1)], "rear_plate": [(s_ * 11.5, 261, -25.4, -22.0) for s_ in (-1, 1)], "crotch_strut": [(-14, 272, 21.0, 24.3)]}
def export(M, pitch):
    """print parts: paint reliefs joined to their carrier, exact fixed frame taken off (touching allowed), biggest body kept"""
    import pickle, manifold3d as mf
    man = lambda v, f: (lambda q: q if q.volume() > 0 else mf.Manifold(mf.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)[:, ::-1].copy())))(mf.Manifold(mf.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32))))
    F = pickle.load(open(FRAME, "rb")); mir = lambda m: m.mirror((1, 0, 0)); fix = {}
    for side in ("pelvis", "yoke"):
        q = [man(v, f) for n, (b, v, f) in F.items() if b == side and n not in ("stand_tube",)]; q = mf.Manifold.batch_boolean(q, mf.OpType.Add); fix[side] = q + mir(q) if side == "pelvis" else q
    out = {}
    for n, m in M.items():
        if n in PAINT: continue
        q = man(m.v, m.t)
        for a, b in PAINT.items():
            if b == n and a in M: q = q + man(M[a].v, M[a].t)
        v0 = q.volume(); q = q - fix[m.link]
        for x, z, y0, y1 in RIBS.get(n, []):                   # crush ribs of the 3 mm pegs, 0.08 mm oversize: put on after the frame is taken off
            for a in (.5, 2.6, 4.7): q = q + mf.Manifold.cylinder(y1 - y0, .13, .13, 12).rotate((-90, 0, 0)).translate((x + 1.5 * math.cos(a), y0, z + 1.5 * math.sin(a)))
        d = sorted(q.decompose(), key=lambda k: -k.volume()); v1 = q.volume(); q = d[0]
        t = q.to_mesh(); import trimesh; t = max(trimesh.Trimesh(np.asarray(t.vert_properties)[:, :3], np.asarray(t.tri_verts), process=False).split(only_watertight=False), key=lambda k: k.volume)
        out[n] = Mesh(t.vertices, t.faces, 1, name=n, colour=m.colour, zone="thigh", link=m.link, ref="")
        print(f"  {n:15s}{q.volume():8.0f} mm3, frame took {v0 - v1:6.1f}, dropped bits {[round(k.volume(), 1) for k in d[1:]]}")
    return out
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--pitch", type=float, default=.4); a.add_argument("--raw", action="store_true"); a.add_argument("--out", default=str(OUT / "score.png")); a = a.parse_args()
    import score_pelvis as sp
    OUT.mkdir(exist_ok=True); P = raw_parts(); M = scoremesh(P if a.raw else finish(P, a.pitch), a.pitch); print(check(M, clash=False)["problems"])
    save(M, OUT / ("raw" if a.raw else "stl"))
    if not a.raw: save(export(M, a.pitch), OUT / "print", "left half; belt, strut, buttock and drum parts are printed twice (mirror x -> -x)")
    L, paint = leg_meshes(); sp.run({**M, **frame_meshes(), "paint_inner_black": paint}, leg=L, out=a.out)

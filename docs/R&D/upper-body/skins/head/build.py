"""Outer skins of the head (step 7). World mm, straight pose. Built whole and mirror-symmetric, then cut in left (x < 0) and right.

    "$VIPLA_PY" guide.py; "$VIPLA_PY" keep.py          # once: smooth guide surface, room for chest and neck
    "$VIPLA_PY" build.py [--pitch 0.4] [--out folder]  # stl/, manifest.json, score sheets

Side borders are curves in (y, z), seen square from the side; front and rear borders in (|x|, z); the crown strip in (|x|, y). d = depth below the guide."""
import argparse, json, math, os, pathlib, sys
os.environ["NUMBA_NUM_THREADS"] = "2"; os.environ.setdefault("RAYON_NUM_THREADS", "2")
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[1]; sys.path[:0] = [str(UB / "tools"), str(UB / "contract")]
import numpy as np
import lib                                                      # sets low priority and thread limits
from kit import *
from geo import grid3, smin, where
from scipy.interpolate import CubicSpline
HERE = pathlib.Path(__file__).resolve().parent               # kit has its own

T, GAP, R = 2.5, 0.35, 0.35                                      # body thickness, dark gap, edge rounding
AX = abs(X)
_t = lambda f: (lambda d: Tab(d["lo"], (float(d["h"]),) * 3, d["F"]))(np.load(HERE / f))
G = grid3(X, Y, Z, _t("guide.npz"))                             # signed distance to the smooth head
_f = (Y - 38.2) * 0.995 - (Z - 411) * 0.1
CHINBOX = allof(_f, AX * 0.843 + Y * 0.537 - 24.95, 400.6 - Z + (36 - Y) * 0.1, Z - 414, k=0.5) + 6.0 * clip((34.5 - Y) / 11, 0, 1) ** 2
_s = (Y - 37.9) * 0.927 - (Z - 404.9) * 0.375        # chin after the concept (24 Dec 07:00): flat underside, front face leaning back below the white lip
GV = smax(G, _f, 0.9); GJ = smax(smax(smin(GV, CHINBOX, 0.8), _s, 0.3), 401.1 + (37 - Y) * 0.15 - Z, 0.3)                       # the face below the visor: a chin with a flat front and flat cheeks
_c = [vmax(AX - 13.9, 0), vmax(-Y - 11.3, 0)]
BOXY = vmax(sqrt(_c[0] ** 2 + _c[1] ** 2) + vmin(vmax(AX - 13.9, -Y - 11.3), 0) - 3.5, abs(Z - 441.5) - 8.5, Y + 2)      # squarer rear corner, as full and side2 show it
G = smin(G, BOXY, 1.5)
KEEP = grid3(X, Y, Z, _t("keep.npz"))                           # < 0: chest or neck passes here
EAR, KNEE = (7.3, 436.7), (-6.0, 453.8)                        # (y, z) of the ear disc and of the knuckle above it
PIN, HOLE, BOLT = (27.6, 409.4), (23.6, 434.2), (16.3, 422.3)


_M = json.loads((UB / "contract/contract.json").read_text(encoding="utf-8"))["servos"]["h_neck_pitch_servo"]["matrix"]; _s = lib.SERVO["SCS0009"]; _w = local(np.array(_M))
_b = lambda x, y, z: vmax(*(abs(_w[i] - (a + b) / 2) - (b - a) / 2 for i, (a, b) in enumerate((x, y, z))))
SERVO = vmin(_b(_s["x"], (-_s["half"], _s["half"]), _s["z"]), _b(_s["ear_x"], (-_s["ear_half"], _s["ear_half"]), _s["ear_z"]))       # case and ears of the pitch servo


def spline(pts, n=10):
    """Closed outline: smooth curve through the points, sharp where a point ends with 'c'."""
    P, c = np.array([p[:2] for p in pts], float), [len(p) > 2 for p in pts]; k = c.index(True) if any(c) else 0
    P, c = np.roll(P, -k, 0), c[k:] + c[:k]; P, c = np.r_[P, P[:1]], c + [True]; out, a = [], 0
    for b in range(1, len(P)):
        if c[b]:
            q = P[a:b + 1]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** .5)]
            out.append(q[:1] if len(q) == 2 else CubicSpline(s, q, bc_type="natural")(np.concatenate([np.linspace(s[i], s[i + 1], n, endpoint=False) for i in range(len(s) - 1)]))); a = b
    return np.concatenate(out)


side = lambda pts, r=0.0: polygon(spline(pts), Y, Z, r=r)
half = lambda pts: np.r_[(q := spline([(*pts[0][:2], "c"), *pts[1:-1], (*pts[-1][:2], "c")])), (q * [-1, 1])[::-1]]
front = lambda pts, r=0.0: polygon(half(pts), X, Z, r=r)          # half outline from the middle, mirrored
off = lambda *regions, gap=GAP: vmax(*(gap - r for r in regions))                                       # outside all these regions, with the gap
disc = lambda c, r: hypot(Y - c[0], Z - c[1]) - r


def slab(region, top=0.0, t=T, r=R, G=G):
    """Skin from 'top' above the guide to t below that, inside the region, with rounded edges."""
    return smax(smax(G - top, region, 1.17 * r), -(G - top + t), 0.3)


# ------------------------------------------------------------------ borders
HELMET = side([(-26, 454.0, "c"), (-12, 454.6), (-5, 455.4), (0, 456.6), (5, 457.8), (10, 458.0), (15, 457.3), (20.0, 455.3), (24.1, 451.5), (27.0, 446.8), (28.1, 442.1), (27.5, 439.0), (25.6, 437.4), (23.2, 436.6),
               (21.6, 435.1), (21.3, 433.3), (22.6, 431.4), (26, 428.9), (29.5, 426.2), (31.8, 423.3), (33.1, 420.7), (34.4, 418.8), (36, 418.0), (37.7, 418.3), (39.2, 419.5), (41, 420.0), (50, 420.0, "c"), (50, 480, "c"), (-26, 480, "c")])
JAW = side([(8.9, 425.4, "c"), (14.6, 430.0, "c"), (17.6, 430.4, "c"), (21.9, 428.0, "c"), (22.8, 424.6), (23.2, 420.9), (24.8, 417.6), (27.8, 414.7), (30.9, 412.0), (33.1, 409.8), (34.7, 409.2), (36.4, 409.8), (37.6, 410.3, "c"), (50, 410.3, "c"),
            (50, 404.4, "c"), (34, 404.4, "c"), (30, 406.8), (26, 408.9), (22, 411.0), (17, 413.6), (12.6, 415.9), (10.2, 417.6, "c"), (8.9, 420.4, "c")], r=0.9)
LIP = side([(8.4, 416.6, "c"), (11, 414.7), (15, 412.6), (18, 411.0), (22, 408.5), (25, 406.2), (28, 403.9), (30.5, 402.6), (33, 401.6), (38, 401.0), (50, 401.0, "c"), (50, 407, "c"), (34, 407, "c"), (26, 412, "c"), (10, 420, "c")])
PANEL = side([(-26, 433.6, "c"), (-15, 433.4), (-11, 432.0), (-6, 428.0), (-1, 423.4), (3, 419.8), (5.6, 417.3), (8.0, 415.4, "c"), (12, 420, "c"), (22, 428.7, "c"), (26.5, 426.6), (31.7, 422.6, "c"), (36, 424, "c"), (32, 460, "c"), (-26, 462, "c")])
BAND = side([(-26, 440.8, "c"), (-14.2, 439.0), (-3.0, 434.8, "c"), (-1.4, 436, "c"), (-1.4, 447.4, "c"), (-26, 447.0, "c")])
NOTCH = vmin(disc(PIN, 1.55), vmax(abs(Y - PIN[0]) - 1.55, Z - PIN[1]))             # slot for the pin of the lip, open downwards
OPEN = side([(22.4, 428.2, "c"), (31.7, 422.6), (33.3, 418.6, "c"), (50, 420.0, "c"), (50, 410.5, "c"), (38, 410.6), (35, 409.4), (31, 412.2), (27.5, 415.2), (24, 419), (22.7, 424)])      # visor opening
REAR = front([(0, 457.6), (5, 457.2), (8.5, 456.3), (11.7, 454.6), (14.4, 451.9), (16.4, 448.9), (17.1, 445), (17.1, 438), (17.0, 432), (16.6, 425.5, "c"), (15.3, 425.5, "c"), (14.6, 428.6), (12.2, 431.6), (9.0, 432.4), (6, 431.5), (0, 431.3, "c")])
CROWN = polygon(half([(0, 36.0, "c"), (6.0, 35.6, "c"), (7.1, 34.2, "c"), (7.2, 30), (8.2, 25.5), (9.5, 20), (9.9, 12), (9.9, 2), (8.6, -4.0, "c"), (0, -4.6, "c")]), X, Y)
BROW = vmax(front([(0, 470, "c"), (6.9, 470, "c"), (6.9, 454), (6.7, 440), (6.4, 428), (6.2, 416, "c"), (0, 416, "c")]), 25 - Y)
TAIL = vmax(front([(0, 470, "c"), (8.4, 470, "c"), (8.2, 462), (7.2, 455, "c"), (0, 455, "c")]), Y + 3)
CHIN = vmax(front([(0, 404.9, "c"), (5.5, 404.9, "c"), (12, 403.6, "c"), (12, 398, "c"), (0, 398, "c")]), (34.4 - Y - 0.5 * (405.5 - Z)) * 0.9)
WINDOW = vmax(front([(0, 409.5, "c"), (4.6, 409.5, "c"), (4.9, 408.9, "c"), (4.0, 406.9, "c"), (0, 406.9, "c")]), 27 - Y)
REARSIDE = vmax(REAR, Y + 2 + 5 * clip((Z - 435) / 2, 0, 1))
FRAME = front([(0, 440.8), (6, 440.5), (11, 439.3), (15.5, 436.6), (20, 433, "c"), (20, 425, "c"), (0, 425, "c")])              # raised arch round the lower slot

# ------------------------------------------------------------------ knuckle, barrels: turned parts
S1 = np.eye(4); S1[:3, :3] = [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]
frame = lambda o, a, up=(0, 0, 1.0): K._frame(np.asarray(o, float), np.asarray(a, float), np.asarray(up, float))
F_ear, F_kn = frame([0, *EAR], [-1, 0, 0]), frame([0, *KNEE], [-1, 0, 0])
F_back = frame([-16.2, -7.5, 451.7], [0, -0.981, 0.195])         # local x runs backward along the short barrel
F_boss = frame([-16.3, -7.5, 454.6], [0, -0.985, 0.17])
F_mouth = frame([-6.8, 39.5, 400.3], [0, 0.974, -0.228])   # local x runs forward to the tip
TONGUE = front([(0, 457.6, "c"), (7.3, 457.6, "c"), (6.5, 452.5, "c"), (0, 452.5, "c")])
_boss, BARREL = (put(vmax(hypot(Y, Z) - 5.0, -X - a, X - 20), F) for F, a in ((F_boss, 1), (F_back, -1.0)))
KNUCKLE_ROOM = vmin(vmax(disc(KNEE, 4.9), 15.9 - AX), at(_boss, (-X, Y, Z)), BARREL)


PIN2 = vmin(*(rod([k * 6.3, 34.2, 408.6], [k * 6.1, 37.3, 421], 0.6) for k in (-1, 1)))


def parts(cap=False):
    P = []
    def add(name, colour, e, lo, hi, ref, link="head", halves=False, cover=""):
        e = smax(smax(e, 0.62 - KEEP, 0.4), 0.35 - SERVO, 0.1) if link == "head" else e
        for s, k in (("_l", -1), ("_r", 1)) if halves else (("", 0),):
            a = vmax(e, k * -X + 0.05) if k else e; l, h = list(lo), list(hi)
            if k: (h if k < 0 else l)[0] = 0.5 * -k
            P.append(Part("h_" + name + s, colour, "head", a, l, h, link=link, ref=ref, sigma=0.6, min_mm3=8)); P[-1].cover = cover
    ear_out = off(disc(EAR, 10.35)); covers = CROWN - GAP if cap else vmin(CROWN - GAP, BROW - 0.2, TAIL - 0.2)
    low = clip((421.8 - Z) / 0.3, 0, 1) if not cap else 0.0
    helmet = slab(vmax(HELMET, off(REARSIDE), -(KNUCKLE_ROOM - GAP)))
    helmet = smax(helmet, -vmax(covers, -(G + 1.05 + 1.5 * low)), 0.2); helmet = smax(helmet, -vmax(disc(HOLE, 0.95), -(G + 1.1)), 0.15)
    add("helmet", "white", helmet, [-26, -24, 414], [26, 48, 472], "helmet", halves=not cap)
    lid = lambda r, top, more=0.0: slab(r, top, top + 0.95 + more, 0.25)
    add("crown_strip", "gold", lid(CROWN, 0.3 * clip((Y + 4) / 24, 0.1, 1)), [-13, -10, 440], [13, 42, 472], "crown_strip")
    if not cap: add("brow_plate", "white", lid(vmax(BROW, off(CROWN), HELMET), 0.0, 1.5 * low), [-9, 24, 414], [9, 48, 470], "helmet", cover="hides the middle seam of the helmet in front")
    if not cap: add("tail_plate", "white", lid(vmax(TAIL, off(CROWN, REARSIDE)), 0.15), [-10, -22, 450], [10, 0, 471], "helmet", cover="hides the middle seam behind the crown strip")
    # carbon side: higher outer field, step along an arc over the ear, collar round the ear disc
    rr = hypot(Y - EAR[0], Z - EAR[1]); step = clip((rr - 15.6) / 0.5, 0, 1); ring = clip((13.2 - rr) / 0.4, 0, 1); up = clip((Z - 428) / 6, 0, 1); up = up * up * (3 - 2 * up); fr = clip((Y + 2) / 10, 0, 1); fr = fr * fr * (3 - 2 * fr); top = -0.6 - 1.1 * (1 - step) * up + 2.8 * ring * up * fr
    panel = smax(smax(G - top, vmax(PANEL, off(HELMET, JAW, LIP, BAND, REARSIDE), -(KNUCKLE_ROOM - GAP)), 1.17 * R), -(G + 0.6 + T), 0.3)
    panel = smax(vmax(panel, 8 - rr), -vmax(rr - 10.7, 20.1 - AX), 0.2)
    add("side_panel", "carbon", vmax(panel, 6 - AX), [-26, -24, 410], [26, 38, 462], "side_panel", halves=True)
    add("rear_band", "gold", vmax(slab(vmax(BAND, off(vmax(REAR, Y + 2)), 10.35 + GAP - rr, -(KNUCKLE_ROOM - GAP)), -0.2), 6 - AX), [-26, -24, 430], [26, 10, 452], "rear_band", halves=True)
    # rear panel: trapezoid tongue with slot, raised arch with a second slot
    rear = vmin(slab(REARSIDE, -0.8), slab(vmax(TONGUE, REARSIDE), 0.1, T + 0.4)); slot = front([(0, 452.4, "c"), (6.3, 452.4, "c"), (5.1, 448.4, "c"), (0, 448.4, "c")]); slot2 = front([(0, 437.0, "c"), (4.0, 437.0, "c"), (4.0, 434.0, "c"), (0, 434.0, "c")])
    rear = vmin(rear, slab(vmax(FRAME, REARSIDE), 0.45, T + 0.7)); rim = front([(0, 438.2, "c"), (5.0, 438.2, "c"), (5.0, 433.0, "c"), (0, 433.0, "c")]); rear = smax(rear, -vmax(abs(rim) - 0.25, -(G + 0.3)), 0.15)
    line = polygon([(5.2, 460), (7.4, 460), (6.5, 452.5), (5.9, 452.5)], AX, Z); rear = smax(rear, -vmax(abs(front([(0, 470, "c"), (7.4, 470, "c"), (7.2, 458, "c"), (5.4, 447.9, "c"), (0, 447.9, "c")])) - 0.22, -(G + 0.95)), 0.15)
    rear = smax(smax(rear, -slot, 0.2), -slot2, 0.2); both = vmin(slot, slot2); bar = vmax(AX - 2.5, 433.5 - Z, Z - 452.9)
    vent = vmax(vmin(allof(both - 1.0, G + 2.4, k=0.2), vmax(bar, G + 3.7)), -(G + 4.7)); rear = vmax(rear, 0.12 - vmax(vmin(both - 1.0, bar), G + 2.4))
    add("rear_vent", "black", vmax(vent, Y + 8), [-8, -24, 430], [8, -8, 456], "rear_panel")
    rear = vmax(rear, KNUCKLE_ROOM * -1 + GAP)
    add("rear_panel", "carbon", rear, [-19, -24, 420], [19, 0, 460], "rear_panel")
    # face
    jaw = slab(vmax(JAW, off(CHIN), -NOTCH, 10.7 - rr), G=GJ); jaw = smax(jaw, -vmax(WINDOW, -(GJ + 0.9)), 0.15); jaw = smax(jaw, -vmax(disc(BOLT, 3.2), -(G + 0.9), 10 - AX), 0.15)
    add("jaw", "white", smax(jaw, 0.12 - PIN2, 0.1), [-26, 4, 399], [26, 48, 434], "jaw")
    lip = slab(vmax(LIP, off(JAW, CHIN)), -0.7, G=GJ); pin = allof(disc(PIN, 1.15), G + 0.1, -(G + 3.2), k=0.3)
    add("jaw_lip", "gunmetal", vmin(lip, vmax(pin, 8 - AX)), [-26, 4, 396], [26, 48, 422], "jaw_lip")
    chin = slab(CHIN, 0.45, 3.0, 0.25, G=GJ); mesh = 0.3 * vmin(abs(sin((X + Z) * 2.6)), abs(sin((X - Z) * 2.6))); chin = smax(chin, -vmax(front([(0, 404.0, "c"), (4.6, 404.0, "c"), (5.3, 401.8, "c"), (0, 401.8, "c")]), 30 - Y, -(GJ + 0.35 - mesh)), 0.15)
    add("chin_plate", "gold", chin, [-10, 24, 398], [10, 48, 410], "chin_plate")
    rb = hypot(Y - BOLT[0], Z - BOLT[1]); add("jaw_bolt", "gold", allof(rb - 3.0, G - 0.25 + 0.35 * clip(1.2 - 3 * abs(rb - 1.9), 0, 1), -(G + 0.8), 10 - AX, k=0.25), [-26, 11, 417], [26, 21, 428], "jaw_bolt", halves=True)
    ribs = 0.35 * clip(2 * sin(X * (360 / 1.3 * RAD)), -1, 1); block = allof(GV + 1.5 + ribs, AX - 5.3, 24 - Y, k=0.4)
    strut = vmax(PIN2, off(HELMET, gap=0.2))                      # two straight 1.2 mm pins that stand in pockets of the jaw
    add("visor_strut", "gunmetal", strut, [-9, 28, 404], [9, 44, 423], "", halves=True)
    lens = lambda c, r, d: vmax(hypot(Y - c[0], Z - c[1]) - r, G + d, 8 - AX)
    visor = vmin(vmax(G + 3.3), block, lens((27.6, 420.6), 2.0, 2.3)); visor = smax(visor, -vmax(disc((27.6, 420.6), 1.1), -(G + 2.9)), 0.2)
    plate = vmax(side([(30.8, 415.1, "c"), (35.0, 413.4, "c"), (35.0, 416.2, "c"), (30.8, 417.9, "c")]), G + 2.0, -(G + 3.9), 5.6 - AX); accent = allof(plate, k=0.25); visor = vmax(visor, 0.12 - plate)
    add("visor_plate", "gold", accent, [-16, 30, 412], [16, 38, 420], "visor", halves=True)
    add("visor", "black", vmax(visor, -(G + 4.9), where(-(G + 2.85), vmax(OPEN - 2, off(HELMET, JAW, gap=0.3)), OPEN - 1.6), -vmax(abs(AX - 6.2) - 0.9, 34.2 + (Z - 408.6) * 0.25 - 0.85 - Y)), [-24, 16, 404], [24, 46, 434], "visor")
    # ear discs: concentric rings, fine diamond pattern in the middle
    ear = put(stepped_disc(23.8, 20.4, [(10.35, -0.9), (9.75, -0.15), (8.3, -1.3), (7.6, -2.0), (7.0, -0.2), (5.9, -1.0), (5.3, -1.6)], 0.22), F_ear); knurl = vmax(hypot(Y - EAR[0], Z - EAR[1]) - 4.9, 0.25 - vmax(abs(sin((Y + Z) * 2.6)), abs(sin((Y - Z) * 2.6))) * 0.5)
    E1 = smax(ear, -vmax(-(-X - 22.05), knurl), 0.1)
    dk = put(stepped_disc(20.4, 16.2, [(4.85, -0.8), (4.1, 0), (3.2, -1.1), (2.5, -0.3), (1.4, -1.1)], 0.2), F_kn); boss = put(revolve([(-1, 0), (-1, 4.0), (0.5, 4.5), (3.4, 4.5), (3.4, 3.8), (2.7, 3.5), (2.7, 0)], 0.2), F_boss); kr = smax(smin(dk, boss, 0.9), -put(vmax(hypot(Y, Z) - 3.5, 2.7 - X), F_boss), 0.15)
    barrel = put(revolve([(3.7, 0), (3.7, 4.6), (12.6, 4.75), (12.6, 0)], 0.2), F_back); cap = put(revolve([(12.9, 0), (12.9, 4.8), (13.7, 4.8), (13.7, 4.55), (14.2, 4.55), (14.2, 4.85), (18.8, 4.65), (18.8, 3.8), (17.6, 3.5), (17.6, 0)], 0.15), F_back)
    for s, F in (("_l", None), ("_r", S1)):
        kn = smin(dk, put(revolve([(1.2, 0), (1.2, 4.2), (1.7, 4.6), (3.4, 4.6), (3.4, 0)], 0.2), F_back), 0.6) if F is None else kr          # left: neck of the short barrel, right: round cap with rim
        if F is None: kn = smax(kn, 0.12 - put(vmax(hypot(Y, Z) - 4.8, 3.6 - X), F_back), 0.1)
        m = (lambda e: e) if F is None else (lambda e: at(e, (-X, Y, Z))); q = -1 if F is None else 1
        for n, c, e, lo, hi in (("ear_disc", "gunmetal", E1, [19, -5, 424], [25, 19, 448]), ("ear_barrel_joint", "gunmetal", kn, [10, -16, 446], [24, 0, 462])):
            P.append(Part("h_" + n + s, c, "head", m(e), [min(q * lo[0], q * hi[0]), *lo[1:]], [max(q * lo[0], q * hi[0]), *hi[1:]], link="head", ref=n, sigma=0.4)); P[-1].cover = ""
    P += [Part("h_ear_barrel", "white", "head", barrel, [-23, -30, 448], [-10, -8, 466], link="head", ref="ear_barrel", sigma=0.4), Part("h_ear_barrel_cap", "gunmetal", "head", cap, [-23, -32, 448], [-10, -14, 468], link="head", ref="ear_barrel", sigma=0.4)]
    # mouth barrel on the robot's left, stepped, gold tip with a bore
    mb = put(revolve([(-3, 0), (-3, 4.75), (0, 5.1), (2.6, 4.9), (2.6, 4.65), (3.2, 4.65), (3.2, 4.8), (10.5, 3.2), (10.5, 0)], 0.15), F_mouth); mb = smax(mb, 38.9 - Y, 0.5)     # stands clear in front of the chin, on a tapered arm below it
    u = clip((42 - Y) / 16, 0, 1); mb = smin(mb, allof(hypot(X + 6.8 - 1.5 * u, Z - 397.6 - 4.6 * u * u) - 3.0 + 1.2 * u, Y - 42, 26 - Y, k=1.5), 1.5); mb = smax(mb, 0.15 - vmin(lip, chin), 0.2)
    tip = put(revolve([(10.8, 0), (10.8, 3.1), (16.4, 1.5), (17.0, 1.3), (17.0, 0.75), (14.8, 0.75), (14.8, 0)], 0.15), F_mouth)
    P += [Part("h_mouth_barrel", "white", "head", mb, [-13, 22, 392], [1, 53, 412], link="head", ref="mouth_barrel", sigma=0.4), Part("h_mouth_barrel_tip", "gold", "head", tip, [-11, 46, 390], [-1, 60, 403], link="head", ref="mouth_barrel_tip", sigma=0.4)]
    # neck: stacked rings in front, carbon sleeve behind, seam under the two side rods, two hoses
    r = hypot(X, Y); th = abs(atan2d(X, Y)); ringed = 12.5 - 0.7 * clip(2.2 * abs(sin((Z - 404.9) * (180 / 2.7 * RAD))) * -1 + 1.2, 0, 1)
    tube = lambda out, area: allof(r - out, 11.0 - r, Z - 423.7, 405.1 - Z, area, k=0.25)
    rod3 = vmin(rod([-12.0, 1.5, 406], [-11.6, -3.5, 423], 0.95), rod([12.0, 1.5, 406], [11.6, -3.5, 423], 0.95)); hs = lambda k: rod([k * 7.2, -10.3, 405.6], [k * 9.0, -8.8, 423.2], 0.95)
    lim = 97 + (Z - 414) * 1.4
    neck = [("neck_front", "black", vmax(tube(ringed, (th - lim) * 0.2 + 0.05), GAP - rod3), "neck"), ("neck_rear", "carbon", vmax(tube(12.3, (lim - th) * 0.2 + 0.05), GAP - rod3, 0.1 - vmin(hs(-1), hs(1))), "neck"), ("neck_rods", "gunmetal", rod3, "neck"), ("neck_hoses", "gold", vmin(hs(-1), hs(1)), "neck_hose")]
    P += [Part("h_" + n, c, "head", vmax(e, r - 13, Z - 423.8, 405 - Z), [-14, -14, 404], [14, 14, 425], link="neck", ref=ref, sigma=0.4) for n, c, e, ref in neck]
    return P


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--pitch", type=float, default=0.2); a.add_argument("--out", default=str(HERE)); a.add_argument("--only", default=""); a.add_argument("--cap", action="store_true", help="helmet in one piece, no covers"); a = a.parse_args(); O = pathlib.Path(a.out); (O / "stl").mkdir(parents=True, exist_ok=True)
    P = [p for p in parts(a.cap) if a.only in p.name]; M = build(P, a.pitch); cov = {p.name: getattr(p, "cover", "") for p in P}
    for n, m in M.items(): m.cover = cov[n]
    if not a.only:
        old = {f.name for f in (O / "stl").glob("*.stl")}; save(M, O / "stl", "head skins, step 7"); L = json.loads((O / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]; (O / "stl/manifest.json").unlink()
        [(O / "stl" / f).unlink() for f in old - {p["file"] for p in L}]
        for p in L: p.update(cover=cov[p["name"]], file="stl/" + p["file"])
        (O / "manifest.json").write_text(json.dumps(dict(frame="world mm, straight pose, middle and left x < 0, right x > 0", parts=L), indent=1), encoding="utf-8")
    import sheet; sheet.sheet(M, O)
    print(json.dumps(check(M)))

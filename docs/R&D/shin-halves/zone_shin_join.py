"""Copy of look/zone_shin_halves.py for the joined proposal; only change: no thin tongue of the halves under the plate edge below z -83.6.
Outer armour of the left shin as separate solids: two halves, front plate, calf strip from outside, crest under the knee V, spear on the upper calf.

    "$VIPLA_PY" zone_shin_halves.py [pitch]        # -> out/stl + manifest.json, out/clash.json
Same skin and curves as ../../leg-snap/build/zone_shin.py (read only). theta: 0 outer, 90 front, -90 rear, 180 inner. Depths in mm below that skin.
Look model: no pegs or snaps yet."""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent / "look"
SCR = pathlib.Path("C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/shin-join")
os.environ.setdefault("LSB_CACHE", str(SCR / "cache"))
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / "leg-snap/build"))
import numpy as np  # noqa: E402
import shapely  # noqa: E402
import shapely.geometry as sg  # noqa: E402

import kit  # noqa: E402
import zone_shin as ZS  # noqa: E402
from geo import X, Y, Z, clip, smax, vmax, vmin  # noqa: E402

MM = 0.35                                                    # mm per degree, only for rounding the corners of the outlines
GAP, AIR = 0.35, 0.10                                        # seen gap between two armour pieces; play below an overlay
T_OVER, T_UNDER = 0.95, 0.85                                 # overlay plate; half beneath it
RAISE = 0.5                                                  # the crest stands proud by this
STRIP_DEEP = 0.35                                            # calf strip lies this deep in its window
# joint plane of the halves: x = 1.5 at y 0 (front centre), 7.0 at y -40 (rear, middle of spear and strip)
JOINT = X - 1.5 + Y * (5.5 / 40)
# crest: lower edge, outer side then tip then inner side; its upper edge is the knee V itself
CREST = [(55.5, -15), (57, -21.5), (61, -28), (66.5, -34), (72, -38.8), (77, -43.2), (80.5, -48.5), (82.8, -55), (86, -62), (91, -67.5), (96, -62), (99.2, -55), (101.5, -48.5), (105, -43.2), (110.5, -38.4), (116.5, -33.4), (122, -27.4), (126.5, -21), (128.5, -15)]
BLADE = [(86.6, -42.5), (85.6, -46), (86.4, -52), (91, -61), (95.4, -52), (96.4, -46), (95.4, -42.5), (91, -40.8)]           # gunmetal inlay in the crest
SPEAR = [(-57.5, -12), (-59, -18), (-61.5, -22), (-64.5, -26.5), (-66.8, -31), (-68.2, -34.5), (-75.6, -40.5), (-82.6, -34.5), (-84, -31), (-86.4, -26.5), (-89.3, -22), (-91.8, -18), (-93.5, -12)]
WAIST = [(-31, -83.6, -67.2), (-36, -83.2, -67.7), (-40, -83.6, -67.4), (-44, -85.2, -66.2), (-47.5, -87.4, -65.2)]      # calf strip: these rows replace the needle tip of STRIP above -50


def region(pts, r_out=0.8, r_in=0.8):
    """Signed distance on the skin to a closed outline (theta, z), negative inside, corners rounded."""
    g = shapely.affinity.scale(sg.Polygon(pts), MM, 1, origin=(0, 0)).buffer(-r_out).buffer(r_out + r_in).buffer(-r_in)
    c = np.array(g.exterior.segmentize(0.1).coords) / [MM, 1]
    big = shapely.affinity.scale(g, 1 / MM, 1, origin=(0, 0))
    return ZS._field(c, lambda t, z: shapely.contains_xy(big, t, z))


def outlines():
    c = lambda p: [tuple(q) for q in ZS._curve(p)]
    plate = c(ZS.GROOVE)
    s = np.array(WAIST + [q for q in ZS.STRIP if q[0] <= -50])
    z = np.linspace(s[0, 0], s[-1, 0], 300)
    from scipy.interpolate import PchipInterpolator as P
    a, b = (P(-s[:, 0], s[:, k])(-z) for k in (1, 2))
    # curved flanks, sharp only at the tips
    k = CREST.index((91, -67.5))
    crest = c(CREST[:k + 1]) + c(CREST[k:])
    k = SPEAR.index((-75.6, -40.5))
    spear = c(SPEAR[:k]) + [SPEAR[k]] + c(SPEAR[k + 1:])
    return dict(blade=BLADE, plate=plate + [(163.5, -114), (24, -114)], crest=crest, spear=spear, strip=[*zip(a, z), *zip(b[::-1], z[::-1])])


def step(e, w=1.2):
    s = clip(e / w, 0, 1)
    return s * s * (3 - 2 * s)


def shapes():
    f, o = ZS.fields(), {k: region(v) for k, v in outlines().items()}
    D, top, hem = f["D"], f["top"], f["hem"]
    P, C, S, B = o["plate"], o["crest"], o["spear"], o["strip"]
    r = 1.17 * ZS.LIP_R
    lay = lambda e, a, b: vmax(e + a, -(e + b))              # layer between depth a and b
    area = smax(top, hem, 1.0)
    lip = clip(area / 1.6 + 1, 0, 1)
    wall = ZS.T_WALL + (f["lip"] - ZS.T_WALL) * step(lip, 1.0)

    # ---- overlays
    P1 = smax(smax(P, hem, 1.0), GAP - C, 0.8)
    deep = T_OVER + (wall - T_OVER) * step(-85.6 - Z, 1.0) * step(-1.3 - P, 1.0)                               # the plate alone below z -86: there the ankle collar needs the room
    plate = smax(smax(D, P1, r), -(D + deep), 0.3)
    ledge = vmax(lay(D, T_OVER + AIR, T_OVER + AIR + 0.75), P + 1.2, C - 2.0)                    # the plate runs on below the crest: no joint in the gap
    neck = vmax(lay(D, 0.55, T_OVER + 0.5), P + 1.2, C - 2.0, 0.9 - C)
    plate = vmin(plate, ledge, neck)
    for l, w, d, q in ((f["crease"], 0.6, 0.1, 0.15),):
        plate = ZS._engrave(plate, D, l, w, d, q)
    crest = smax(smax(D - RAISE, smax(C, top, 1.0), r), -(D + T_OVER), 0.3)
    crest = smax(crest, -vmax(o["blade"] - GAP * 0.6, -(D + 0.1)), 0.25)                          # pocket, floor 0.85
    blade = smax(smax(D - RAISE - 0.35, o["blade"], 0.6), -(D + 0.05), 0.1)
    spear = smax(smax(D - 0.3, smax(S, top, 1.0), r), -(D + T_OVER), 0.3)
    B1 = vmax(B, ZS.STRIP_BOTTOM - Z)
    strip = smax(smax(D + STRIP_DEEP, smax(B1, 0.5 - S, 0.5), 0.6), -(D + STRIP_DEEP + T_OVER), 0.2)
    sb = STRIP_DEEP + T_OVER
    strip = vmin(strip, vmax(lay(D, T_OVER + AIR, T_OVER + AIR + 0.75), B + 1.2, S - 2.0), vmax(lay(D, 0.7, sb + 0.2), B + 1.2, S - 2.0, 0.7 - S))

    # ---- the halves: skin with windows, a step below every window
    win = vmin(P, C, S, B)
    upper = smax(smax(D, area, r), GAP - win, r)
    base = vmax(D + T_OVER + AIR, area + 0.3)
    base = vmax(base, vmin(D + sb + AIR, 0.15 - B))
    under = step(1.6 - win, 1.6)                             # 1 below an overlay and 0-1.6 beside it
    tt = wall + (T_OVER + AIR + T_UNDER - wall) * under + STRIP_DEEP * step(1.6 - B, 1.6)
    tt = tt + (1.6 - tt) * step(-82.6 - Z, 1.0) * step(1.6 - P, 1.0)                              # shelf below the plate edge beside the ankle collar
    half = smax(vmin(upper, base), -(D + tt), 0.3)
    keep = lambda e, *w: vmax(e, -vmax(*w))                  # e without the zone w
    half = keep(half, P + 1.05, C - 2.2)                     # ledge of the plate
    half = keep(half, B + 1.05, S - 2.2)                     # ledge of the strip
    half = keep(half, C - 0.15, -3.2 - top)                  # the thin rim at the knee V is crest alone
    half = keep(half, S - 0.15, -2.6 - top)                  # same at the notch
    half = keep(half, P - 0.1, Z + 83.6)                    # collar zone: plate alone
    half = keep(half, B - 0.15, Z + 84.0)
    half = ZS._engrave(half, D, f["seam"], 0.5, 0.28, 0.15)
    for t, z in ZS.SCREWS:
        if z < -80:
            plate = ZS._dimple(plate, t, z)
        else:
            half = ZS._dimple(half, t, z)
    return dict(shin_half_out=vmax(half, 0.03 - JOINT), shin_half_inn=vmax(half, JOINT + 0.03), shin_front_plate=plate, calf_strip=strip, shin_crest=crest, calf_spear=spear, crest_blade=blade)


COLOUR = dict(calf_strip="carbon", shin_crest="carbon", calf_spear="gunmetal", crest_blade="gunmetal")
REF = dict(shin_half_out="shin_shell", shin_half_inn="shin_shell", shin_front_plate="shin_shell", calf_strip="calf_strip", shin_crest="", calf_spear="", crest_blade="")
ON = dict(shin_half_out="frame", shin_half_inn="frame", shin_front_plate="both halves", calf_strip="both halves", shin_crest="both halves, front plate", calf_spear="both halves, calf strip", crest_blade="crest")


def build(pitch):
    P = []
    for n, e in shapes().items():
        p = kit.Part(n, COLOUR.get(n, "white"), "shin", e, [-26, -49, -112], [29, 13, -3], F=kit.F_shin, link="shin", ref=REF[n])
        P.append(p)
    return kit.build(P, pitch)


if __name__ == "__main__":
    M = build(float(sys.argv[1]) if len(sys.argv) > 1 else 0.3)
    kit.save(M, pathlib.Path(os.environ["JOIN_FINE"]) / "solids" if os.environ.get("JOIN_FINE") else HERE.parent / "solids", "look model of the left shin armour, no pegs yet")
    print({n: (m.bodies, round(m.tm().volume), m.tm().is_watertight) for n, m in M.items()})

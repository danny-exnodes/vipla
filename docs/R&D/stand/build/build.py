"""build.py: display stand of VPII Tusker with room for battery, 6 V converter and servo boards. Coordinates of the robot: mm, x = its right-left axis, -y = behind it, z = 0 under the feet.
Writes out/stl, out/bought (dummies of bought things, never printed) and out/manifest.json. No screws, no glue: beams, split pegs and spring tongues."""
import json, pathlib, re, shutil
import manifold3d as mf
import numpy as np
import trimesh
R = pathlib.Path(__file__).resolve().parents[4]; OUT = R / "docs/R&D/stand/out"; SNAP = R / "docs/R&D/upper-body/snapshots/5-cap-spine-blade/stl"
M, CS, MIT = mf.Manifold, mf.CrossSection, mf.JoinType.Miter
# ---------------------------------------------------------------- sizes (envelope.json gives the limits)
Z0, DECK, LOW, TOP = -42.0, -27.0, -7.0, 4.0                 # underside; deck, 4 mm under the lowest toe; lid in front, lid behind
XW, YR, YM, YF = 100.0, -210.0, -76.0, 66.0                  # half width; rear edge, joint box to deck, front edge
T, G = 2.4, 0.15                                             # wall; gap per side of plugged parts
PY, PZ, SQ = -188.0, 250.0, 5.1                              # axis of the post, axis of the arm, half socket for a 10 mm tube
SEAT, POST_TOP, ARM_END = -22.0, 243.0, -181.0
FL = Z0 + T
BX, BW, BH, BD = 72.0, 13.0, 10.4, 40.0                      # beams of the deck: middle, half width, height, depth in the box
PACK, BUCK, ESP, BUS = (70, 56, 37), (60, 53, 27), (63, 26, 14), (42, 33, 14)       # bought things, sizes from shop pages; ESP width and all heights of boards are to be measured


def box(x0, x1, y0, y1, z0, z1): return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))
def both(s): return s + s.mirror((1, 0, 0))
def poly(p):
    p = np.array(p, float); q = np.roll(p, -1, 0); return CS([p if (p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() > 0 else p[::-1]])
def pts(cs): return np.vstack([np.asarray(q) for q in cs.to_polygons()])
def ext(cs, z0, z1): return M.extrude(cs, z1 - z0).translate((0, 0, z0))
def plate(cs, z0, z1, c=0.0):
    """Convex outline, upper edge chamfered by c"""
    if not c: return ext(cs, z0, z1)
    a, b = pts(cs), pts(cs.offset(-c, MIT))
    return M.hull_points(np.vstack([np.c_[a, np.full(len(a), z)] for z in (z0, z1 - c)] + [np.c_[b, np.full(len(b), z1)]]))
def rod(r, h, r2=None): return M.cylinder(h, r, r if r2 is None else r2, 48)
def along_x(s): return s.rotate((0, 90, 0))                  # z -> x
def turn(s, rows): return s.transform(np.c_[np.array(rows, float), np.zeros(3)])
def tongue(wall, L=20.0, w=6.0, t=1.8, hook=1.0):
    """Spring tongue in the wall at +x of a square socket along z, root at z = 0, free end at z = L, nose 3 mm before the end -> (cut, add)"""
    nose = along_x(rod(.7, hook, 1.4)).translate((SQ - hook, 0, L - 3)) + along_x(rod(1.4, .5)).translate((SQ, 0, L - 3))
    return box(SQ - .01, SQ + wall + 1, -w / 2 - .6, w / 2 + .6, 1, L + .6), box(SQ, SQ + t, -w / 2, w / 2, -.5, L) + nose
def strain(t, y, L): return round(150 * t * y / L ** 2, 2)
def split_pegs(at, z, down=5.2):
    """Pegs hanging from z, split, lip 0.35 under a 2.4 mm floor; hole 4.3"""
    s = M()
    for x, y in at: s += (rod(2.0, down).translate((0, 0, -down)) + rod(1.5, .9, 2.35).translate((0, 0, -down)) + rod(2.35, .5, 2.0).translate((0, 0, -down + .9)) - box(-.5, .5, -3, 3, -down - 1, -.4)).translate((x, y, z))
    return s
parts, bought, clicks = {}, {}, []
def part(n, s, colour, what, kind="shell"): parts[n] = (s, colour, kind, what)

# ---------------------------------------------------------------- box
rear = poly([(-XW, YM), (-XW, YR + 8), (-XW + 8, YR), (XW - 8, YR), (XW, YR + 8), (XW, YM)])
def prof(d):                                                 # everything below the lid surface lowered by d
    return turn(M.extrude(poly([(-300, -90), (-300, TOP - d), (-104, TOP - d), (-96, LOW - d), (0, LOW - d), (0, -90)]), 300), [(0, 0, 1), (1, 0, 0), (0, 1, 0)]).translate((-150, 0, 0))
tub = (ext(rear, Z0, 20) - ext(rear.offset(-T, MIT), FL, 30)) ^ prof(T)
wall = lambda *a: box(*a) ^ prof(T + .6)
tub += wall(-97.7, 97.7, -148, -148 + T, FL - .1, 9) + both(wall(9.5, 9.5 + T, -207.8, -145.6, FL - .1, 9))                     # battery bay x < 0 (robot's left), converter bay x > 0
tub += box(-9.6, 9.6, PY - 9.6, PY + 9.6, FL - .1, 16) + box(-1.5, 1.5, YR + 1, PY - 9, FL - .1, 0)                             # socket of the post
tub = tub - box(-SQ, SQ, PY - SQ, PY + SQ, SEAT, 20) - box(-3.9, 3.9, PY - 3.9, PY + 3.9, FL, SEAT + 1) - box(-6, 6, PY - 3.9, -140, FL, SEAT - 3)
cut, add = tongue(4.5); tub = tub - cut.translate((0, PY, -20)) - box(9.4, 12, PY - 3.6, PY + 3.6, -19, .6) + add.translate((0, PY, -20)); clicks.append(("base_tub", "tongue into the 3 mm hole of post_tube", 1.0, strain(1.8, 1.0, 17)))
zb0, zb1 = FL + G, FL + G + BH
tub += both(wall(BX - BW - G - T, BX + BW + G + T, YM - BD - .5 - T, YM - .1, FL - .1, zb1 + G + T))                             # sleeves for the beams
tub -= both(box(BX - BW - G, BX + BW + G, YM - BD - .5, YM + 1, FL, zb1 + G) + box(BX - 4.6, BX + 4.6, YM - 34.4, YM - 28, zb1, zb1 + 9))
tub -= along_x(rod(10.1, 8)).translate((94, -132, -20)) + along_x(rod(2.5, 9)).translate((-101, -196, -8)) + box(-103, -97, -198.5, -193.5, -8, 9)     # switch; notch for the cable of the 12 V brick
tub -= box(-60, 60, -148.1, -145, -16, 9)                                                                                      # wires over the wall to both bays
for x, y in ((-91, -190), (91, -190), (-90, -124), (90, -124)): tub -= rod(2.6, 9).translate((x, y, Z0 - 3))                     # push-in rubber feet
for i in range(6): tub -= box(27 + 11 * i, 30 + 11 * i, -198, -160, Z0 - 1, FL + 1)                                             # air under converter and battery
for i in range(5): tub -= box(-80 + 13 * i, -77 + 13 * i, -192, -164, Z0 - 1, FL + 1)
LX = [(24, YR, 1), (84, YR, 1), (-40, YM, -1), (40, YM, -1)]
for x, y, s in LX:                                           # windows for the hooks of the lid
    z = (TOP if y == YR else LOW); a, b = sorted((y - s, y + s * 3)); tub -= box(x - 4.3, x + 4.3, a, b, z - 14.6, z - 11.6)
PEG_P = [(x, y) for x in (22, 82) for y in (-203, -153)]; PEG_C = [(x, y) for x in (-48, 48) for y in (-141, -83)]
for x, y in PEG_P + PEG_C: tub -= rod(2.15, 9).translate((x, y, Z0 - 3))
part("base_tub", tub, "black", "resin or printed plastic; box behind the robot: bays for battery and converter, socket of the post, two sleeves for the deck")

lid = (plate(rear, Z0, TOP, 1.2) ^ prof(0)) - prof(T)
lid += (ext(rear.offset(-T - G, MIT) - rear.offset(-T - G - 1.8, MIT), Z0, 20) ^ prof(T - .1)) - prof(T + 3)
HX = (-90.0, -14.0, -205.2, -132.0)                          # opening above the battery
lid -= box(-9.9, 9.9, PY - 9.9, PY + 9.9, -20, 20)
for i in range(6): lid -= box(27 + 11 * i, 30 + 11 * i, -196, -154, -20, 20)
lid -= box(-94, -11.8, -207.7, -130, -20, TOP - T) + both(box(94, 98, -148.4, -145.2, -20, TOP - T) + box(9.2, 12.2, -208, -205, -20, TOP - T)) + box(-1.8, 1.8, -208, -205, -20, TOP - T)      # room for hatch and inner walls
for x, y, s in LX:
    z = TOP if y == YR else LOW; y0 = y + s * (T + G); a, b = sorted((y0, y0 + s * 1.4))
    lid += box(x - 4, x + 4, a, b, z - 16, z - T + .1) + M.hull_points([(x + i * 3.6, y0 - s * d, z - h) for i in (-1, 1) for d, h in ((-.4, 11.9), (-.4, 15.8), (.9, 12.0), (.9, 12.8))])
clicks.append(("base_lid", "four hooks into windows of base_tub", .9, strain(1.4, .9, 10)))
lid = lid - box(HX[0], HX[1], HX[2], HX[3], -20, 20) - box(HX[0] - 1.9, HX[1] + 1.9, HX[2] - 1.9, HX[3] + 1.9, TOP - 1.2, 20)
lid -= box(-60, -44, HX[3] - 1, HX[3] + 1.4, -20, TOP - 1.7)                                                                   # catch for the spring of the hatch: undercut in the front edge
part("base_lid", lid, "gunmetal", "resin or printed plastic; lid with slots above the converter, opening above the battery, four hooks")

g = .2; hatch = box(HX[0] - 1.9 + g, HX[1] + 1.9 - g, HX[2] - 1.9 + g, HX[3] + 1.9 - g, TOP - 1.2, TOP) + box(HX[0] + g, HX[1] - g, HX[2] + g, HX[3] - g, TOP - T, TOP - 1.1)
hatch -= box(-60, -44, HX[3] - 9, HX[3] + 5, TOP - 1.2 - 5, TOP + 1)                                                            # finger notch with the spring in it
sp = box(-59.4, -44.6, HX[3] - 4.0, HX[3] - 2.6, TOP - 12, TOP - .4) + box(-59.4, -44.6, HX[3] - 9.1, HX[3] - 2.6, TOP - 12, TOP - 10.6) + box(-59.4, -44.6, HX[3] - 10.4, HX[3] - 9.0, TOP - 12, TOP - .1)
sp += M.hull_points([(x, HX[3] - 2.7, z) for x in (-58, -46) for z in (TOP - 6, TOP - 1.9)] + [(x, HX[3] + .8, z) for x in (-58, -46) for z in (TOP - 2.6, TOP - 1.9)])
hatch += sp
for x in (-78, -26): hatch += box(x - 5, x + 5, HX[2] - 1.9, HX[2] + 4, TOP - T - 1.5, TOP - T - .1) + box(x - 5, x + 5, HX[2] + g, HX[2] + 4, TOP - T - .2, TOP - T + .1)
clicks.append(("battery_hatch", "U-shaped spring at the finger notch, nose under the front edge of the opening", .8, strain(1.4, .8, 16)))
hatch -= sum((box(-80 + 9 * i, -77.5 + 9 * i, -190, -166, -20, 20) for i in range(7)), M())
part("battery_hatch", hatch, "black", "resin or printed plastic; hatch above the battery: two tabs behind, one spring in front, air slots")

# ---------------------------------------------------------------- deck
out = poly([(-XW, YM + .1), (-XW, 34), (-70, YF), (70, YF), (XW, 34), (XW, YM + .1)])
hollow = ext(out.offset(-T, MIT), Z0 - 1, DECK - T)
deck = plate(out, Z0, DECK, 1.6)
ribs = both(box(BX - BW, BX - BW + T, YM, YF, Z0 + 1.5, DECK - 1) + box(BX + BW - T, BX + BW, YM, YF, Z0 + 1.5, DECK - 1) + box(12, 13.8, YM, YF, Z0 + 5, DECK - 1)) + sum((box(-XW, XW, y - .9, y + .9, Z0 + 5, DECK - 1) for y in (-42, -8, 26)), M())
deck = deck - (hollow - ribs)
bx = lambda x0, x1, y0, y1, z0, z1: both(box(BX + x0, BX + x1, y0, y1, z0, z1))
deck += bx(-BW, BW, YM - BD, YM + 34, zb0, zb1) - bx(-BW + T, BW - T, YM - BD - 1, YM + 40, zb0 + T, zb1 - T)
deck -= bx(-4.6, 4.6, YM - 36.6, YM - 12, zb1 - T - .1, zb1 + 1)                                                               # latch in the roof of each beam
deck += bx(-4, 4, YM - 36, YM - 11.9, zb1 - 1.8, zb1)
hook = lambda x: M.hull_points([(x + i * 3.6, y, z) for i in (-1, 1) for y, z in ((YM - 34, zb1 - .3), (YM - 28.6, zb1 - .3), (YM - 28.6, zb1 + 1.2), (YM - 30.4, zb1 + 1.2))])
deck += both(hook(BX)); clicks.append(("base_deck", "one latch per beam, pressed down through the window of the sleeve", 1.2, strain(1.8, 1.2, 18.5)))
for x in (-86, 86): deck = deck + rod(5, 8).translate((x, 30, Z0)) - rod(2.6, 8).translate((x, 30, Z0 - 1))
foot = trimesh.load(SNAP / "sole_outsole.stl"); f = foot.vertices[foot.vertices[:, 2] < 2][:, :2]
from scipy.spatial import ConvexHull
f = f[ConvexHull(f).vertices]; sole = poly(f).offset(2.5, MIT) ^ out.offset(-1.5, MIT)
mid = f.mean(0); RP = [(mid[0], -14.0), (mid[0], 34.0)]
for x, y in RP: deck -= both(rod(2.2, 9).translate((x, y, DECK - 4)))
def logo(path, size, at):
    """The official mark, taken from its SVG as it is (absolute M, L, H, V, C, Z), read by somebody who stands in front of the robot"""
    s = path.read_text(encoding="utf-8"); w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s).groups()); loops = []
    for d in re.findall(r'<path[^>]* d="([^"]+)"', s):
        for c, a in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
            v = [float(q) for q in re.findall(r"-?\d*\.?\d+", a)]
            if c == "M": loops.append([v[:2]]); v = v[2:]; c = "L"
            if c == "L": loops[-1] += [v[i:i + 2] for i in range(0, len(v), 2)]
            elif c == "H": loops[-1] += [[q, loops[-1][-1][1]] for q in v]
            elif c == "V": loops[-1] += [[loops[-1][-1][0], q] for q in v]
            elif c == "C":
                for i in range(0, len(v), 6):
                    p = np.array([loops[-1][-1], v[i:i + 2], v[i + 2:i + 4], v[i + 4:i + 6]]); t = np.linspace(0, 1, 9)[1:, None]
                    loops[-1] += ((1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]).tolist()
            elif c not in "Zz": raise ValueError(f"SVG command {c}")
    k, r = size / w, CS()
    for q in loops: c = poly([(at[0] - (x - w / 2) * k, at[1] + (y - h / 2) * k) for x, y in q]); r = (r - c) + (c - r)      # even-odd rule of the file
    return r
mark = logo(R / "docs/vipla/brand/logo/v2/files/vipla-mark_white.svg", 62, (0, 20)); deck -= ext(mark, DECK - .6, DECK + 1)
part("base_deck", deck, "gunmetal", "resin or printed plastic; floor under the robot, two hollow beams go 40 mm into base_tub; engraved official mark")
part("logo_paint", ext(mark, DECK - .55, DECK - .35), "white", "paint in the engraved mark, not a printed part", "paint")

rise = plate(sole, DECK, 0, 1.0) - ext(sole.offset(-1.8, MIT), DECK - 1, -2.0)
for x, y in RP: rise += rod(4.5, 25).translate((x, y, DECK)) + rod(2.0, 4.4, 1.8).rotate((180, 0, 0)).translate((x, y, DECK + 2)) + box(x - .9, x + .9, -28, 48, DECK + 8, -1) ^ ext(sole.offset(-1, MIT), DECK, -1)
part("foot_riser", rise, "black", "resin or printed plastic; under each foot while the robot stands still; take away before it moves", "shell")

# ---------------------------------------------------------------- post
W, D, WB, HB = 8.6, 80.0, 6.2, 6.0                           # half width of the sleeves; from the corner to the brace, along both tubes; half width and half height of the brace
MOUTH_Y, MOUTH_Z = PY + D + 14, PZ - D - 14                  # open ends of the two sleeves
side = lambda cs, w: turn(M.extrude(cs, 2 * w), [(0, 0, 1), (1, 0, 0), (0, 1, 0)]).translate((-w, 0, 0))             # outline in (y, z), 2 w wide in x
def bevel(cs, w, c=1.2, n=6): return sum((side(cs.offset(-c * k / n, MIT), w - c + c * k / n) for k in range(n + 1)), M())    # edges bevelled in steps of one print layer
rect = lambda y0, y1, z0, z1: poly([(y0, z0), (y1, z0), (y1, z1), (y0, z1)])
corner = poly([(PY - W, MOUTH_Z), (PY + W, MOUTH_Z), (PY + W, PZ + W), (PY - W + 9, PZ + W), (PY - W, PZ + W - 9)])
sleeves = corner + rect(PY - W + 9, MOUTH_Y, PZ - W, PZ + W); k = HB / 2 ** .5
brace = poly([(PY + D + k, PZ - k), (PY + D - k, PZ + k), (PY - k, PZ - D + k), (PY + k, PZ - D - k)])
web = (sleeves + brace).offset(7, mf.JoinType.Round, 2, 48).offset(-7, mf.JoinType.Round, 2, 48)                                       # round inner corners, radius 7: no notch where the bars meet
fork = bevel(sleeves, W) + bevel(web ^ poly([(PY, PZ), (MOUTH_Y, PZ), (PY, MOUTH_Z)]).offset(6, MIT), WB)
fork -= box(-SQ, SQ, ARM_END, MOUTH_Y + 1, PZ - SQ, PZ + SQ) + box(-SQ, SQ, PY - SQ, PY + SQ, MOUTH_Z - 1, POST_TOP) + box(-3.9, 3.9, PY - 3.9, ARM_END + 1, PZ - 3.9, PZ + 3.9) + box(-3.9, 3.9, PY - 3.9, PY + 3.9, POST_TOP - 1, PZ + 3.9)
fork -= box(-SQ - .25, SQ + .25, -150, MOUTH_Y - 14, PZ - SQ - .25, PZ + SQ + .25) + box(-SQ - .25, SQ + .25, PY - SQ - .25, PY + SQ + .25, MOUTH_Z + 14, 210)       # the tubes touch at both ends of the long holes only
cut, add = tongue(3.5); a1 = lambda s: turn(s, [(0, 1, 0), (0, 0, 1), (1, 0, 0)]).translate((0, -173, PZ)); a2 = lambda s: turn(s, [(0, -1, 0), (-1, 0, 0), (0, 0, -1)]).translate((0, PY, 233))
assert np.linalg.det([(0, -1, 0), (-1, 0, 0), (0, 0, -1)]) > 0 and np.linalg.det([(0, 1, 0), (0, 0, 1), (1, 0, 0)]) > 0
fork = fork - a1(cut) - a2(cut) + a1(add) + a2(add); clicks.append(("post_fork", "tongues into the 3 mm holes of post_tube and stand_arm", 1.0, strain(1.8, 1.0, 17)))
part("post_fork", fork, "black", "tough resin or printed plastic, one piece, printed lying on its side; three-way fork: sleeve on the post, sleeve on the arm, slanting brace between them; wires turn inside", "frame")
sq = lambda y0, y1: box(-5, 5, y0, y1, PZ - 5, PZ + 5) - box(-4, 4, y0 - 1, y1 + 1, PZ - 4, PZ + 4)
old = trimesh.load(SNAP / "stand_tube.stl"); old = M(mf.Mesh(old.vertices.astype(np.float32), old.faces.astype(np.uint32)))
arm = (old ^ box(-6, 6, -58, 0, 240, 260)) + sq(ARM_END + .2, -57.9) - rod(1.5, 3).translate((0, -156, PZ + 3.5))
part("stand_arm", arm, "steel", "square steel tube 10 x 10 x 1, takes the place of stand_tube: longer, the hole for the pelvis stays; one more 3 mm hole", "bought")
post = box(-5, 5, PY - 5, PY + 5, SEAT, POST_TOP - .2) - box(-4, 4, PY - 4, PY + 4, -60, 300) - along_x(rod(1.5, 3)).translate((3.5, PY, -3)) - rod(1.5, 3).rotate((90, 0, 0)).translate((0, PY - 3.5, 216))
part("post_tube", post, "steel", "square steel tube 10 x 10 x 1 with two 3 mm holes", "bought")

# ---------------------------------------------------------------- trays for the boards
def cradle(cx, cy, w, d, z, up=4.0, pcb=1.6):
    s = M()
    for i in (-1, 1):
        for j in (-1, 1):
            x, y = cx + i * w / 2, cy + j * d / 2; q = lambda c, k, a, b: sorted((c + k * a, c + k * b))
            s += box(*q(x, i, -3, 0), *q(y, j, -3, 0), z - .1, z + up) + (box(*q(x, i, -6, 1.8), *q(y, j, -6, 1.8), z - .1, z + up + 3) - box(*q(x, i, -7, .25), *q(y, j, -7, .25), z - 1, z + up + 4))
        y = cy + i * (d / 2 + .25); a, b = sorted((y, y + i * 1.2))
        s += box(cx - 4, cx + 4, a, b, z - .1, z + up + pcb + 1.8) + M.hull_points([(cx + k * 4, y + i * e, z + up + pcb + h) for k in (-1, 1) for e, h in ((.3, .15), (-.6, .15), (.3, 1.7))])
    return s
PC, EC, UC = (56.0, -178.0), (-14.0, -94.0), (-26.0, -126.0)
tp = box(18, 86.5, -207, -149, FL, FL + 2) + cradle(*PC, BUCK[0], BUCK[1], FL + 2) + split_pegs(PEG_P, FL + .1)
for i in range(6): tp -= box(27 + 11 * i, 30 + 11 * i, -198, -160, FL - 1, FL + 2.1)
part("tray_power", tp, "black", "resin or printed plastic; holds the 6 V converter; print only after the real board has been measured")
tc = box(-52, 52, -145.2, -78.8, FL, FL + 2) + cradle(*EC, ESP[0], ESP[1], FL + 2) + cradle(*UC, BUS[0], BUS[1], FL + 2) + split_pegs(PEG_C, FL + .1) - box(23, 46, -138, -86, FL - 1, FL + 3) - box(-2.5, 7, -146, -138, FL - 1, FL + 3)
part("tray_control", tc, "black", "resin or printed plastic; holds servo adapter and ESP32 board; print only after the real boards have been measured")

# ---------------------------------------------------------------- bought things, for room only
bought["battery"] = box(-14 - PACK[0] - 3, -17, -204.9, -204.9 + PACK[1], FL + .1, FL + .1 + PACK[2])
for n, c, s in (("converter", PC, BUCK), ("esp32", EC, ESP), ("servo_adapter", UC, BUS)): bought[n] = box(c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, FL + 6, FL + 7.6) + box(c[0] - s[0] / 2 + 3.2, c[0] + s[0] / 2 - 3.2, c[1] - s[1] / 2 + 3.2, c[1] + s[1] / 2 - 3.2, FL + 6, FL + 6 + s[2])
bought["switch"] = along_x(rod(10, 34)).translate((66, -132, -20)) + along_x(rod(11.6, 2)).translate((100, -132, -20))
bought["fuse"] = box(24, 45, -136, -104, FL + .1, FL + 14)
bought["rubber_feet"] = sum((rod(5, 3).translate((x, y, Z0 - 3)) + rod(2.5, 3).translate((x, y, Z0 - .1)) for x, y in ((-91, -190), (91, -190), (-90, -124), (90, -124), (-86, 30), (86, 30))), M())

shutil.rmtree(OUT / "stl", ignore_errors=True); shutil.rmtree(OUT / "bought", ignore_errors=True)
man = dict(frame="robot, mm", parts=[], clicks=[dict(part=a, what=b, bend_mm=c, strain_percent=d) for a, b, c, d in clicks])
def save(folder, n, s):
    m = s.to_mesh(); t = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False); (OUT / folder).mkdir(parents=True, exist_ok=True); t.export(OUT / folder / f"{n}.stl"); return t
for n, (s, colour, kind, what) in parts.items():
    big = [q for q in s.decompose() if q.volume() > .5]
    if len(big) != 1 and kind != "paint": print("!!", n, "consists of", [round(q.volume(), 1) for q in big])
    t = save("stl", n, s); b = t.bounds
    man["parts"].append(dict(file=f"{n}.stl", name=n, colour=colour, zone="stand", link="stand", kind=kind, module="stand", what=what, copies=2 if n == "foot_riser" else 1, volume_mm3=round(s.volume(), 1), size_mm=(b[1] - b[0]).round(1).tolist(), bodies=len(big)))
    print(f"{n:15s} {str((b[1]-b[0]).round(1).tolist()):24s} {s.volume()/1000:7.1f} cm3")
for n, s in bought.items(): save("bought", n, s)
(OUT / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
S = {**{n: q[0] for n, q in parts.items()}, "foot_riser_R": parts["foot_riser"][0].mirror((1, 0, 0)), **{"(" + n + ")": s for n, s in bought.items()}}; N = list(S); bad = 0
for i, a in enumerate(N):
    for b in N[i + 1:]:
        v = (S[a] ^ S[b]).volume()
        if v > .05: bad += 1; print("overlap", a, b, round(v, 2), np.round(np.array((S[a] ^ S[b]).bounding_box()), 1).tolist())
print("overlaps", bad, "| clicks", [(a, d) for a, _, _, d in clicks])

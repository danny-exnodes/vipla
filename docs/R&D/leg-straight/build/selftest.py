"""Checks of the tool against cases with a known answer:  "$VIPLA_PY" selftest.py"""
import numpy as np

import score
from kit import *

ok = True


def test(name, got, want, tol):
    global ok
    good = abs(got - want) <= tol
    ok &= good
    print(f"{'ok  ' if good else 'FAIL'} {name}: {got:.3f}, expected {want:.3f} +- {tol}")


# 1. a flat disc that looks straight at the side2 camera, used as its own reference, then moved by 1 mm across the picture
v, R = "side2", 13.0
c = F_knee[:3, 3]
o, d = ray(v, uv(v, c))
right = ray(v, uv(v, c) + [[300, 0]])[1][0] - d[0]
right -= (right @ d[0]) * d[0]
right /= np.linalg.norm(right)
M = np.eye(4)
M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = -d[0], np.cross(-d[0], right), right, c


def disc(shift, colour="gunmetal", grow=0.0):
    F = M.copy()
    F[:3, 3] += shift * right
    return build([Part("disc", colour, "knee", revolve([(0, 0), (0, R + grow), (1, R + grow), (1, 0)]), [-1, -16, -16], [2, 16, 16], F=F, ref="knee_disc_out")], 0.2, True)


L0, im = score.reference(v)
pic = score.one(score.Scene(disc(0)), v, "knee", "view", (300, 700, 900, 1250))["img"]
L = np.zeros_like(L0)
L[700:1250, 300:900] = np.where(pic["ib"] >= 0, PARTS["knee_disc_out"]["index"], 0)
score._REFS[v] = (L, im)
s = px_mm(v, c)
test("disc diameter in the picture, mm", 2 * np.sqrt((L > 0).sum() / np.pi) / s, 2 * R, 0.06)
a = score.run(disc(0), "knee", [v], quiet=True)["mean"]
test("same disc: outline IoU", a["sil"], 1, 1e-9)
test("same disc: outline distance, mm", a["outline"][0], 0, 1e-9)
a = score.run(disc(1.0), "knee", [v], quiet=True)["mean"]
lens = 2 * R * R * np.arccos(1 / (2 * R)) - 0.5 * np.sqrt(4 * R * R - 1)
test("moved 1 mm: outline IoU", a["sil"], lens / (2 * np.pi * R * R - lens), 0.006)
test("moved 1 mm: mean outline distance", a["outline"][0], 2 / np.pi, 0.06)
test("moved 1 mm: 95 % distance", a["outline"][1], np.cos(0.05 * np.pi / 2), 0.12)
a = score.run(disc(0, grow=0.7), "knee", [v], quiet=True)["mean"]
test("0.7 mm larger: mean outline distance", a["outline"][0], 0.7, 0.05)
a = score.run(disc(0, "white"), "knee", [v], quiet=True)["mean"]
test("wrong colour: colour share", a["colour"], 0, 1e-9)
test("wrong colour: outline IoU", a["sil"], 1, 1e-9)
score._REFS.clear()

# 2. cameras: right leg = mirror image, projection and its inverse
p = pt(F_leg, [[5, 3, -40]])
for v in VIEWS:
    o, d = ray(v, uv(v, p))
    test(f"{v}: ray passes through the projected point, mm", float(np.linalg.norm(np.cross(p[0] - o, d[0]))), 0, 1e-6)
q, miss = triangulate([(v, uv(v, p)[0]) for v in ("full_L", "side2", "back_L")])
test("triangulate returns the point, mm", float(np.linalg.norm(q - p[0])), 0, 1e-6)

# 3. cutting along an image outline: a plate cut with cone() must show that outline again
poly = ref_polys("side2", "knee_cap")
plate = put(box((0, 0, 0), (1.5, 60, 60)), F_leg)
m = build([Part("cap", "white", "knee", allof(plate, cone("side2", poly), k=0.1), *wbox(F_leg, [-3, -60, -60], [3, 60, 60]), ref="knee_cap")], 0.25, True)
r = score.one(score.Scene(m), "side2", None, "view", (380, 800, 800, 1150))["img"]
have, want = r["C_lab"] == PARTS["knee_cap"]["index"], r["Q"] == PARTS["knee_cap"]["index"]
test("cone cut seen again: IoU with the concept outline", (have & want).sum() / (have | want).sum(), 1, 0.03)

# 4. numpy evaluation equals the Rust field, meshes closed, right way out
e = put(shell(loft(critic("shin")), vmax(Z + 40, -92 - Z)), F_leg)
m = build([Part("s", "white", "shin", e, *wbox(F_leg, [-30, -55, -98], [30, 14, -30]), ref="shin_shell")], 0.3, True)["s"]
test("field value at mesh vertices, mm (95 %)", float(np.percentile(np.abs(ev(e, m.v)), 95)), 0, 0.12)
test("watertight and positive volume", float(m.tm().is_watertight and m.tm().volume > 0), 1, 0)
print("ALL OK" if ok else "SOME CHECKS FAILED")

"""Do the wires get from the stand tube into the body? On the whole robot at rest, stand_plug left out. Ends with 1 if not. About 20 s.
    "$VIPLA_PY" "docs/R&D/hip-pelvis/build/wire_check.py" [folder with manifest.json and stl/]        # default ../../upper-body/whole/out
1. a bundle as wide as the bore of the tube (8 x 8, 0.05 of air) goes straight through the end wall of the socket; 2. the wall still stops the tube on all four sides;
3. the widest ball that gets from the tube to the wire channel of the belly (0, -14, 293; ../../upper-body/contract/CONTRACT.md), to the waist servo and to both hips, on voxels of 0.5 mm. Joints stand still, wires are not modelled."""
import json, pathlib, sys
import manifold3d as mf, numpy as np, trimesh
from PIL import Image, ImageDraw
from scipy import ndimage as nd
R = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[2] / "upper-body/whole/out"
LO, HI, H = np.array([-46., -36, 222]), np.array([46., 36, 322]), .5; N = ((HI - LO) / H).astype(int); occ = np.zeros(N, bool); bad = []
def box(lo, hi): return mf.Manifold.cube(tuple(np.subtract(hi, lo))).translate(tuple(lo))
def solid(f): t = trimesh.load(f); return mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))
def fill(m):
    b = np.array(m.bounding_box()); zs = LO[2] + (np.arange(N[2]) + .5) * H
    if (b[:3] > HI).any() or (b[3:] < LO).any(): return
    for k in np.nonzero((zs > b[2]) & (zs < b[5]))[0]:
        acc = np.zeros((N[1], N[0]), np.int8)
        for p in m.slice(float(zs[k])).to_polygons():         # outer outlines count +1, holes -1
            p = np.asarray(p); a = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); im = Image.new("1", (N[0], N[1]))
            ImageDraw.Draw(im).polygon([((x - LO[0]) / H - .5, (y - LO[1]) / H - .5) for x, y in p], fill=1); acc += np.array(im).astype(np.int8) * (1 if a > 0 else -1)
        occ[:, :, k] |= (acc > 0).T
def say(ok, *t): print("ok     " if ok else "NOT OK ", *t); bad.append(not ok)
G = {p["name"]: (solid(R / "stl" / p["file"]), p.get("copies", 1)) for p in json.loads((R / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["name"] != "stand_plug"}
P, tube = G["pelvis_frame"][0], G["stand_tube"][0]
bundle = box((-3.95, -28, 246.05), (3.95, 2.5, 253.95)); hit = {n: round((bundle ^ m).volume(), 2) for n, (m, c) in G.items()}; hit = {n: v for n, v in hit.items() if v > .01}
say(not hit, "bundle 7.9 x 7.9 through the end wall", hit or "free")
for n, b in dict(left=box((-6, -9, 246), (-4, 9, 254)), right=box((4, -9, 246), (6, 9, 254)), below=box((-4, -9, 244), (4, 9, 246)), above=box((-4, -9, 254), (4, 9, 256))).items():
    v = (tube.translate((0, .6, 0)) ^ b ^ P).volume(); say(v > 1.5, f"tube pushed 0.6 deeper meets the wall {n}:", round(v, 2), "mm3")      # 0.5 mm into 8 x 1 mm of wall = 4 mm3 without bevel
say(len(P.decompose()) == 1 and P.status() == mf.Error.NoError, "pelvis_frame is one closed body")
for n, (m, c) in G.items():
    for q in ([m, m.mirror((1, 0, 0))] if c == 2 else [m]): fill(q)
D = nd.distance_transform_edt(~occ) * H; ix = lambda p: tuple(((np.array(p) - LO) / H).astype(int)); S = ix((0, -20, 250))
def goal(p, r=2): i = np.array(ix(p)); w = D[tuple(slice(a - r, a + r + 1) for a in i)]; return tuple(i - r + np.array(np.unravel_index(w.argmax(), w.shape)))      # roomiest voxel within 1 mm: the points are only about the middle of a cable
for n, g, need in (("waist servo cable", (0, 9, 254.5), 3.5), ("belly wire channel", (0, -14, 293), 4.5), ("hip pitch servo, left", (-10.6, -.9, 231.2), 2.5), ("hip pitch servo, right", (10.6, -.9, 231.2), 2.5), ("hip roll servo, left", (-20.6, 20.5, 275), 3.5), ("hip roll servo, right", (20.6, 20.5, 275), 3.5)):
    a, b, g = 0., 9., goal(g)
    for _ in range(12):
        c = (a + b) / 2; L = nd.label(D >= c / 2)[0]; a, b = (c, b) if L[S] and L[S] == L[g] else (a, c)
    say(a >= need, f"tube to {n}: widest ball {a:.1f} mm, needed {need}")
print("NOT OK" if any(bad) else "OK"); sys.exit(any(bad))

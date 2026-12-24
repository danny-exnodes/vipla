"""Blender side of 'checks.py seen': rays from the joint line to a far eye.   blender -b --factory-startup -P seen_blender.py -- in.npz out.json"""
import json, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a, b = sys.argv[sys.argv.index("--") + 1:]
D = np.load(a); T = BVHTree.FromPolygons(D["v"].tolist(), D["t"].tolist()); L = D["L"]; out = []
for az in range(0, 360, 15):
    for el in (-10, 0, 20, 40, 60):
        r, e = np.radians(az), np.radians(el); d = np.array([np.sin(r) * np.cos(e), np.cos(r) * np.cos(e), np.sin(e)])
        free = np.array([T.ray_cast(Vector(p + d * .03), Vector(d))[0] is None for p in L[:, :3]])
        if free.any(): z = L[free]; out.append((round(float(z[:, 3].sum()), 1), az, el, z[:, :3].min(0).round(1).tolist(), z[:, :3].max(0).round(1).tolist()))
json.dump(sorted(out, reverse=True), open(b, "w"))

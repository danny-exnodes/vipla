"""Nét bản vẽ xanh của giáp và mảnh che (nhóm G, H), cho tập 3: cạnh gấp > 40° và vòng ngang mỗi 9 mm trên mặt ngoài. Ra env/cache/ep3/ghost.npz: <khối> n × 2 × 3 mm.

    env/venv/Scripts/python.exe -X utf8 docs/vipla/tools/body/ghost.py"""
import json
import pathlib

import numpy as np
import trimesh

ROOT = pathlib.Path(__file__).resolve().parents[4]
CACHE = ROOT / "env/cache/whole-robot/drawings"
PT = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))
out = {}
for n, p in PT.items():
    if p["group"] not in "GH" or n.startswith(("leg", "stand")):
        continue
    q = np.load(CACHE / f"mesh/{n}.npz")
    m = trimesh.Trimesh(q["v"].astype(float), q["t"], process=True)
    e = m.vertices[m.face_adjacency_edges[m.face_adjacency_angles > np.radians(40)]]
    e = e[np.linalg.norm(e[:, 0] - e[:, 1], axis=1) > 0.25]
    lo, hi = m.bounds
    c, g = (lo + hi) / 2, []
    for z in np.arange(np.ceil(lo[2] / 9) * 9 + 0.013, hi[2], 9.0):
        s, f = trimesh.intersections.mesh_plane(m, (0, 0, 1), (0, 0, z), return_faces=True)
        if len(s):
            d = (s.mean(1) - c) * [1, 1, 0]
            s = s[(m.face_normals[f] * d).sum(1) > 0]
            g.append(s[np.linalg.norm(s[:, 0] - s[:, 1], axis=1) > 0.12])
    a = np.concatenate([e, *g]).astype(np.float32)
    out[n] = a if len(a) < 9000 else a[np.argsort(-np.linalg.norm(a[:, 0] - a[:, 1], axis=1))[:9000]]      # mảnh quá nhiều nét vụn: giữ nét dài
np.savez_compressed(ROOT / "env/cache/ep3/ghost.npz", **out)
print(len(out), "khối,", sum(len(a) for a in out.values()), "nét; nhiều nhất", sorted(((len(a), n) for n, a in out.items()), reverse=True)[:5])

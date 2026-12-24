"""Nét bản vẽ (blueprint) của từng khối, cho đoạn lắp ráp: cạnh gấp của mọi khối, cộng lưới cắt lớp trên mặt ngoài của giáp.

    "$VIPLA_PY" docs/vipla/tools/legs/blueprint_lines.py      → env/cache/legs4/blueprint.npz  (<khối>_e, <khối>_g: n × 2 × 3, mm)

_e: cạnh có góc gấp > 32°. _g: vòng ngang mỗi 6 mm và kinh tuyến mỗi 15° quanh trục chân (bàn chân: lát cắt dọc và ngang 6 mm)."""
import json
import pathlib

import numpy as np
import trimesh

ROOT = pathlib.Path(__file__).resolve().parents[4]
CACHE = ROOT / "env/cache/legs4"
PT = json.loads((CACHE / "parts.json").read_text(encoding="utf-8"))["parts"]
FOOT = ("foot_", "heel_", "sole_", "toe_", "instep_")


def grid(m, foot):
    """Lát cắt mặt ngoài: chỉ giữ đoạn nằm trên mặt quay ra xa trục, bỏ mặt trong của vỏ."""
    lo, hi = m.bounds
    c = (lo + hi) / 2
    planes = [((0, 0, z), (0, 0, 1)) for z in np.arange(np.ceil(lo[2] / 6) * 6 + 0.01, hi[2], 6.0)]
    if foot:
        planes += [((0, y, 0), (0, 1, 0)) for y in np.arange(np.ceil(lo[1] / 6) * 6 + 0.01, hi[1], 6.0)]
        planes += [((x, 0, 0), (1, 0, 0)) for x in np.arange(np.ceil(lo[0] / 6) * 6 + 0.01, hi[0], 6.0)]
    else:
        planes += [(c, (np.cos(a), np.sin(a), 0)) for a in np.radians(np.arange(0, 180, 15) + 0.3)]
    out = []
    for o, n in planes:
        s, f = trimesh.intersections.mesh_plane(m, n, o, return_faces=True)
        if len(s):
            d = s.mean(1) - c
            d[:, 2] *= 0.25 if not foot else 1.0
            out.append(s[(m.face_normals[f] * d).sum(1) > 0])
    return np.concatenate(out) if out else np.empty((0, 2, 3))


def main(names):
    d = {}
    for n, (npz, outer, foot) in names.items():
        q = np.load(CACHE / f"{npz}.npz")
        m = trimesh.Trimesh(q["v"], q["t"], process=True)
        e = m.vertices[m.face_adjacency_edges[m.face_adjacency_angles > np.radians(32)]]
        d[n + "_e"] = e[np.linalg.norm(e[:, 0] - e[:, 1], axis=1) > 0.05].astype(np.float32)
        d[n + "_g"] = (grid(m, foot) if outer else np.empty((0, 2, 3))).astype(np.float32)
    np.savez_compressed(CACHE / "blueprint.npz", **d)
    k = sorted(((len(d[n + "_e"]), len(d[n + "_g"]), n) for n in names), reverse=True)
    print("nét", sum(a + b for a, b, _ in k), "nhiều nhất", k[:6])


if __name__ == "__main__":
    from parts import low
    low()
    main({n: (("filled/" if (CACHE / f"filled/{n}.npz").exists() else "") + p.get("npz", n), p["group"] in "GH", n.startswith(FOOT)) for n, p in PT.items() if p["group"] not in ("V", "B")})

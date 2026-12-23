"""Kiểm độc lập chân đời 4 trên STL: kín, chồng lấn mọi cặp (kể cả khớp nối), thành mỏng, tháo ngược theo thứ tự lắp."""
import itertools
import json
import os
import pathlib
from concurrent.futures import ProcessPoolExecutor

import manifold3d as m3
import numpy as np
import trimesh

D = pathlib.Path(os.environ.get("LEG4_DIR") or pathlib.Path(__file__).resolve().parents[2] / "armors/Tusker/vpii-modular/leg4_L")      # LEG4_DIR: kiểm một bản khác
MAN = {p["name"]: p for p in json.loads((D / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
_C = {}


def mesh(n):
    m = trimesh.load(D / f"stl/{n}.stl")
    m.merge_vertices()
    return m


def solid(n):
    if n not in _C:
        m = mesh(n)
        _C[n] = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
    return _C[n]


def hit(a, b, t=(0, 0, 0)):
    """Thể tích giao (mm³) khi a dời t."""
    A, B = solid(a).translate([float(x) for x in t]), solid(b)
    p, q = A.bounding_box(), B.bounding_box()
    if any(p[i] > q[i + 3] or q[i] > p[i + 3] for i in range(3)):
        return 0.0
    return float((A ^ B).volume())


def part(n):
    m = mesh(n)
    p, f = trimesh.sample.sample_surface(m, 2500, seed=1)
    nn = m.face_normals[f]
    loc, ri, _ = m.ray.intersects_location(p - nn * 0.01, -nn, multiple_hits=False)
    d = np.linalg.norm(loc - p[ri], axis=1)
    return n, dict(watertight=bool(m.is_watertight), bodies=int(m.body_count), ok=solid(n).status() == m3.Error.NoError, wall_p1=round(float(np.percentile(d, 1)), 2), thin=round(float((d < 0.8).mean() * 100), 1), cm3=float(m.volume) / 1000)


def pairs(ch):
    return [(a, b, round(v, 3)) for a, b in ch if (v := hit(a, b)) > 0.05]


def step(a):
    """Tháo nhóm parts theo hướng d khỏi các mảnh đã có; trả về chỗ chạm nặng nhất, đã trừ phần chồng sẵn."""
    name, parts, d, rest = a
    w = (0.0, None, 0)
    base = {(p, r): hit(p, r) for p in parts for r in rest}
    for s in (0.3, 0.6, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9.5, 11, 13, 15, 18, 21, 25, 30, 36, 43, 52, 63, 76, 92):
        for (p, r), b in base.items():
            v = hit(p, r, np.array(d) * s) - b
            if v > w[0]:
                w = (v, f"{p} × {r}", s)
    return name, round(w[0], 3), w[1], w[2]


def main():
    N = sorted(MAN)
    P = list(itertools.combinations(N, 2))
    O = json.loads((D / "build-order.json").read_text(encoding="utf-8"))["order"]
    # mỗi cụm có đồ gá riêng: đùi (T); cẳng chân (S, K, A) chưa gặp đùi tới bước ghép (E); bước "(bench)" chỉ có mảnh trên bàn
    thigh, lower, bench, S, named = ["thigh_bone"], ["shin_bone"], {"riser": ["ankle_cross"], "knee": ["knee_block"], "shoe": ["foot_core"]}, [], set()
    curved = []
    for o in O:
        g, w, ps = o["group"][0], o["step"], o["parts"]
        named |= set(ps)
        if "positions" in o or "slanting" in w or "snap" in w or "the cup, set to length" in w or ps[0] in ("calf_strip", "ankle_core"):
            curved.append(o["group"] + ": " + w)                                # đường cong hoặc nghiêng: không kiểm được bằng dời thẳng
            tgt = [] if "(bench)" in w or ps[0] in ("calf_strip", "ankle_core") else thigh if g in "TE" else lower
            tgt += [x for x in ps if x not in tgt]
            lower += ["shin_shell", "calf_strip", "ankle_core"] if "one-piece shin shell" in w else []
            continue
        if "(bench)" in w:
            tgt = bench["knee" if g == "K" else "riser" if w.split()[0] in ("riser", "roll", "ankle") else "shoe"]
        else:
            tgt = thigh if g in "TE" else lower
        rest = [x for x in tgt if x not in ps]
        S.append((o["group"] + ": " + w, ps, o["way_out_world"], rest))
        tgt += [x for x in ps if x not in tgt]
    left = sorted(set(N) - named - {"thigh_bone"})
    with ProcessPoolExecutor(8) as ex:
        fp, fs = [ex.submit(pairs, P[i::48]) for i in range(48)], [ex.submit(step, a) for a in S]
        info = dict(ex.map(part, N))
        ov = sorted(sum((f.result() for f in fp), []), key=lambda r: -r[2])
        st = [f.result() for f in fs]
    r = dict(parts=info, overlaps=ov, steps=st, not_in_order=left, curved_not_tested=curved)
    pathlib.Path(os.environ.get("LEG4_OUT") or D / "check.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(N), "khối; hở/nhiều khối/lỗi:", [n for n, i in info.items() if not i["watertight"] or i["bodies"] > 1 or not i["ok"]])
    print(len(P), "cặp; chồng > 0,05 mm³:", ov)
    print("thành p1 < 0,8:", {n: (i["wall_p1"], i["thin"]) for n, i in info.items() if i["wall_p1"] < 0.8 and not n.startswith(("screw", "set_"))})
    b = [x for x in st if x[1] > 0.05]
    print(len(st), "bước tháo; vướng > 0,05 mm³:", len(b), "| bước đi cong không kiểm:", len(curved), "| thiếu trong thứ tự:", left)
    for x in sorted(b, key=lambda x: -x[1]):
        print("  ", x)


if __name__ == "__main__":
    main()

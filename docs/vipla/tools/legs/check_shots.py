"""Kiểm các cú máy cận của đoạn lắp ráp (thay phần khung hình của check_cine.py cho chân trái).

    "$FILM_BLENDER" -b VPII-Tusker-legs-bom-tan.blend -P check_shots.py -- đầu cuối

Ở khung mỗi mảnh vừa đóng: mảnh có nằm trong khung không, máy thấy bao nhiêu phần mặt đang quay về máy.
Mỗi 3 khung: mảnh chờ, mảnh bay có bị cắt khỏi khung hay lấn cột chữ (31 % bên trái) không; chân có lấn cột chữ không."""
import json
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SC = bpy.context.scene
A, B = (int(x) for x in sys.argv[sys.argv.index("--") + 1:][:2])
E = json.loads((pathlib.Path(bpy.data.filepath).parents[1] / "video/cine-events.json").read_text(encoding="utf-8"))
L = [o for o in bpy.data.objects if "khoi" in o and o.type == "MESH"]
side = lambda o: "R" if "phải" in o.parent.parent.name else "L"
EV = {(e["ten"], e["chan"]): e for e in E["su_kien"]}
cam, k = SC.camera, SC.camera.data.lens / 36.0
rng = np.random.default_rng(3)
G = {}
for o in L:
    me = o.data
    if me.name not in G:
        v = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", t)
        t = t.reshape(-1, 3)
        a, b, c = (v[t[:, i]] for i in range(3))
        n = np.cross(b - a, c - a)
        s = np.linalg.norm(n, axis=1)
        q = rng.choice(len(t), 160, p=s / s.sum())
        r = rng.random((160, 2))
        r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
        G[me.name] = (v[:: max(1, len(v) // 500)], a[q] + (b - a)[q] * r[:, :1] + (c - a)[q] * r[:, 1:], n[q] / s[q][:, None], BVHTree.FromPolygons(v.tolist(), t.tolist()))


def uv(P):
    C = np.array(cam.matrix_world.inverted())
    p = P @ C[:3, :3].T + C[:3, 3]
    return k * p[:, 0] / -p[:, 2] - cam.data.shift_x + 0.5, k * p[:, 1] / -p[:, 2] / (9 / 16) + 0.5


W = lambda o, P: P @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
rows = []
for (n, s), e in sorted(EV.items(), key=lambda x: x[1]["dong"]):
    if s == "R" or not A <= e["dong"] <= B:
        continue
    SC.frame_set(e["dong"])
    vis = [o for o in L if not o.hide_render]
    me = next(o for o in vis if o["khoi"] == n and side(o) == "L")
    V, P, N, _ = G[me.data.name]
    P, N = W(me, P), N @ np.linalg.inv(np.array(me.matrix_world)[:3, :3])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    c = np.array(cam.matrix_world)[:3, 3]
    d = c - P
    far = np.linalg.norm(d, axis=1)
    d /= far[:, None]
    on = (N * d).sum(1) > 0.05
    hit = 0
    inv = [(G[o.data.name][3], np.linalg.inv(np.array(o.matrix_world))) for o in vis]
    for p, q in zip((P + N * 5e-4 + d * 5e-4)[on], d[on]):
        hit += not any(b.ray_cast(Vector((M[:3, :3] @ p + M[:3, 3]).tolist()), Vector((M[:3, :3] @ q).tolist()))[0] for b, M in inv)
    u, v = uv(W(me, V))
    rows.append((round(100 * hit / max(on.sum(), 1)), n, e["dong"], round(100 * np.ptp(v))))
    if u.min() < 0.31 or u.max() > 1 or v.min() < 0 or v.max() > 1:
        print("NGOAI KHUNG khi đóng:", n, e["dong"], [round(float(x), 2) for x in (u.min(), u.max(), v.min(), v.max())], flush=True)
rows.sort()
print("THAY ít nhất:", [r[:3] for r in rows[:14]], "| trung vị", rows[len(rows) // 2][0] if rows else "", "%", flush=True)
cut, body, low = {}, [], (9, 0)
for f in range(A, B + 1, 3):
    SC.frame_set(f)
    for o in L:
        if o.hide_render:
            continue
        X = W(o, G[o.data.name][0])
        u, v = uv(X)
        low = min(low, (X[:, 2].min(), f))
        e = EV.get((o["khoi"], side(o)))
        if e and f < e["dong"]:
            m = min(u.min() - 0.31, 1 - u.max(), v.min(), 1 - v.max())
            if m < 0 and any(q["toi"] <= f for q in E["may_quay"] if q["di"] <= e["bay"]) and f >= max(q["toi"] for q in E["may_quay"] if q["di"] <= e["bay"]):
                a = cut.setdefault((o["khoi"], side(o)), [f, f, 0])
                a[1], a[2] = f, min(a[2], round(float(m), 3))
        else:
            q = (v > 0) & (v < 1)
            if q.any() and u[q].min() < 0.31:
                body.append((round(float(u[q].min()), 2), f))
print("CAT mảnh chờ/bay ra khỏi vùng hình:", cut, "| chân lấn cột chữ:", len({f for _, f in body}), "khung, sâu nhất", min(body) if body else "-", "| thấp nhất so với sàn", round(low[0] * 100, 1), "mm ở", low[1], flush=True)

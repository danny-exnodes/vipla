"""Đo phần cụm đang ráp bị mảnh khác che trên hình, ở bốn cảnh lắp ráp của đoạn bom tấn.

    "$FILM_BLENDER" -b VPII-Tusker-legs-bom-tan.blend -P check_occlusion.py -- đầu cuối [tệp cine-events.json]

Mỗi mảnh lấy bao lồi của hình chiếu nên số đo hơi cao hơn thật. "chờ" = mảnh chưa rời chỗ; "bay" = mảnh đang bay vào lắp (20–32 khung)."""
import json
import pathlib
import sys

import bpy
import numpy as np

SC = bpy.context.scene
A = sys.argv[sys.argv.index("--") + 1:]
E = json.loads((pathlib.Path(A[2]) if len(A) > 2 else pathlib.Path(bpy.data.filepath).parents[1] / "video/cine-events.json").read_text(encoding="utf-8"))
EV = {(e["ten"], e["chan"]): e for e in E["su_kien"]}
L = [o for o in bpy.data.objects if "khoi" in o and o.type == "MESH"]
side = lambda o: "R" if "phải" in o.parent.parent.name else "L"
V = []
for o in L:
    v = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    V.append(np.c_[v[::max(1, len(v) // 900)], np.ones(len(v[::max(1, len(v) // 900)]))])
W, H = 320, 180
GX, GY = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H, indexing="xy")
cam = SC.camera


def hull(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    out = []
    for Q in (P, P[::-1]):
        h = []
        for p in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        out += h[:-1]
    return np.array(out)


def mask(P):
    h = hull(P)
    m = np.ones((H, W), bool)
    for a, b in zip(h, np.roll(h, -1, 0)):
        m &= (b[0] - a[0]) * (GY - a[1]) - (b[1] - a[1]) * (GX - a[0]) >= 0
    return m


rows = []
for f in range(int(A[0]), int(A[1]) + 1, 4):
    SC.frame_set(f)
    C, k = np.array(cam.matrix_world.inverted()), cam.data.lens / 36.0
    core, wait, fly, dc = np.zeros((H, W), bool), [], [], []
    for o, v in zip(L, V):
        if o.hide_render:
            continue
        p = (v @ np.array(o.matrix_world).T @ C.T)[:, :3]
        q = np.c_[k * p[:, 0] / -p[:, 2] - cam.data.shift_x + 0.5, k * p[:, 1] / -p[:, 2] / (9 / 16) + 0.5]
        m, z = mask(q), -p[:, 2].mean()
        e = EV.get((o["khoi"], side(o)))
        if e is None:                                                   # khung gốc hoặc mảnh dính theo mảnh chủ
            if o["khoi"] in ("shin_bone", "thigh_bone") and (side(o) == "L" or f > 1150):
                core |= m
                dc.append(z)
        elif f >= e["dong"]:
            core |= m
            dc.append(z)
        else:
            (fly if f >= e["bay"] else wait).append((o["khoi"], m, z))
    if not core.any():
        continue
    n, zc = core.sum(), np.mean(dc)
    r = []
    for g in (wait, fly):
        near = np.zeros((H, W), bool)
        for _, m, z in g:
            if z < zc:
                near |= m
        r.append(100 * (near & core).sum() / n)
    s = sorted(((100 * (m & core).sum() / n, name) for name, m, z in wait), reverse=True)[:1]
    rows.append((f, *r, sum(x[0] for x in s), s[0][1] if s else ""))
for i, t in ((1, "mảnh chờ phía trước che"), (2, "mảnh đang bay phía trước che"), (3, "mảnh chờ chồng hình nhiều nhất (kể cả phía sau)")):
    v = np.array([r[i] for r in rows])
    j = int(v.argmax())
    print("CHE", A[:2], t, "| trung bình", round(float(v.mean()), 1), "% | cao nhất", round(float(v[j]), 1), "% ở", rows[j][0], rows[j][4] if i == 3 else "", "| số khung > 5 %:", int((v > 5).sum()), "/", len(v), flush=True)

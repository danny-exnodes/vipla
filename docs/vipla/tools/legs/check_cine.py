"""Kiểm đoạn bom tấn trên mọi khung: không mảnh nào bị cắt, không lấn cột chữ, mảnh đã đóng thì nằm yên đúng chỗ.

    "$FILM_BLENDER" -b VPII-Tusker-legs-bom-tan.blend -P check_cine.py [-- đầu cuối]"""
import json
import pathlib
import sys

import bpy
import numpy as np

SC = bpy.context.scene
# khung âm là đoạn dẫn vào 9 giây
A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [1, SC.frame_end]
E = json.loads((pathlib.Path(bpy.data.filepath).parents[1] / "video/cine-events.json").read_text(encoding="utf-8"))
L = [o for o in bpy.data.objects if "khoi" in o]
BB = np.array([[(*c, 1) for c in o.bound_box] for o in L])
cam, f = SC.camera, SC.camera.data.lens / 36.0
END = np.array([np.nan] * len(L), dtype=object)
bad, worst, seen, last, low = [], np.full(4, 9.0), [], {}, (9e9, 0)
for q in range(int(A[0]), int(A[1]) + 1):
    SC.frame_set(q)
    vis = np.array([not o.hide_render for o in L])
    W = np.array([np.array(o.matrix_world) for o in L])
    P = np.einsum("nij,nkj->nki", W, BB)[..., :3][vis].reshape(-1, 3)
    if not len(P):
        bad.append((q, "khung trống"))
        continue
    low = min(low, (P[:, 2].min() * 100, q))
    C = np.array(cam.matrix_world.inverted())
    p = P @ C[:3, :3].T + C[:3, 3]
    u = f * p[:, 0] / -p[:, 2] - cam.data.shift_x + 0.5
    v = f * p[:, 1] / -p[:, 2] / (9 / 16) + 0.5
    m = np.array([u.min() - 0.31, 1 - u.max(), v.min(), 1 - v.max()])
    size = max(np.ptp(u) / 0.69, np.ptp(v))
    seen.append((q, size))
    worst = np.minimum(worst, m)
    if m.min() < 0:
        bad.append((q, [round(float(x), 3) for x in m]))
    last[q] = {o["khoi"] + str(o.parent.name): np.array(w)[:3, 3] for o, w, h in zip(L, W, vis) if h}
print("KIEM", A, "lề nhỏ nhất (cột chữ, phải, dưới, trên):", worst.round(3), "| khung lỗi", len(bad), bad[:6], "| cỡ hình nhỏ nhất", round(min(s for _, s in seen), 2), "ở", min(seen, key=lambda x: x[1])[0], "| điểm thấp nhất so với sàn", round(float(low[0]), 1), "mm ở", low[1], flush=True)
for d in E["canh"]:                                                    # mảnh đứng yên trong 8 khung cuối cảnh
    a, b = d["end"] - 8, d["end"]
    if a in last and b in last and d["start"] > 1:
        mv = {k: float(np.linalg.norm(last[a][k] - last[b][k]) * 100) for k in last[b] if k in last[a]}
        k = max(mv, key=mv.get)
        print("KIEM", d["ten"], "xê dịch lớn nhất cuối cảnh", round(mv[k], 3), "mm", k, flush=True)

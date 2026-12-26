"""Soát khung hình tập 3: đoạn phải thấy đủ robot (0–27 và 92–116 giây) có mảnh nào ra ngoài khung không; cột chữ bên trái (31 %) có bị lấn không.

    env/venv/Scripts/python.exe -X utf8 docs/vipla/tools/body/check_frame.py"""
import numpy as np

import plan as P

Z = np.load(P.EP / "state.npz")
L, Q, S, inv = Z["loc"], Z["quat"], Z["S"], Z["inv"]


def rot(q, v):
    w, u = q[0], q[1:]
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


bad, col = {}, {}
for f in range(0, P.NF, 9):
    t = inv[f]
    full = t < 26.45 or t >= 92.05
    for i, (s, n) in enumerate(P.OBJ):
        if S[i, f] < .5:
            continue
        p = (rot(Q[i, f].astype(float), P.PTS[n][::6] - P.MID[n]) + L[i, f]) * ([1, 1, 1] if s == "L" else [-1, 1, 1])
        q = P.project(p, t)
        if full and (q.min() < .015 or q[:, 0].max() > .985 or q[:, 1].max() > .985):
            bad.setdefault(round(float(t), 1), []).append((n, q.min(0).round(3).tolist(), q.max(0).round(3).tolist()))
        v = q[(q > 0).all(1) & (q < 1).all(1) & (q[:, 0] < .31)]
        if len(v):
            col.setdefault(round(float(t), 1), []).append((round(float(v[:, 0].min()), 2), round(float(v[:, 1].min()), 2), n))
print("ra ngoài khung ở đoạn phải thấy đủ:", {t: (len(v), v[0]) for t, v in list(bad.items())[:8]} or "không")
print("lấn cột chữ (giây: mép trái nhất, cao nhất, mảnh):", {t: (min(x for x, *_ in v), min(y for _, y, _ in v), min(v)[2]) for t, v in col.items()} or "không")

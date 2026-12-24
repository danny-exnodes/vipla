"""Chuyển động robot: nội suy tư thế khoá, giải chân từng khung để hai bàn chân đứng yên trên đất, mọi khớp trong giới hạn thật.

    "$VIPLA_PY" docs/vipla/tools/cutscene/motion.py <nhat-chem.json> <parts.json> <ra.json>

Tệp khoá: {"khung": số khung, "buoc": [x, y] mm bàn chân phải so với chỗ đứng thẳng, "khoa": [[khung, {khớp: độ}], …], "tre": {khớp: số khung chậm hơn}}"""
import json
import sys

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.optimize import least_squares

import poses as P

C = json.load(open(sys.argv[1], encoding="utf-8"))
N, CHAN = C["khung"], [f"{s}.{j}" for s in "LR" for j in P.LIM]
lo, hi = np.array([P.LIM[k[2:]] for k in CHAN]).T
J = sorted({j for _, q in C["khoa"] for j in q})
moc = [k for k, _ in C["khoa"]]
Q, cu = {}, {j: 0.0 for j in J}
bang = []
for _, q in C["khoa"]:                                                    # khoá nào không nhắc tới khớp thì giữ góc cũ
    cu = {**cu, **q}
    bang.append([cu[j] for j in J])
bang, t = np.array(bang, float), np.arange(N)
for i, j in enumerate(J):
    Q[j] = PchipInterpolator(moc, bang[:, i])(np.clip(t - C.get("tre", {}).get(j, 0), moc[0], moc[-1]))
f0, b = np.array([60.0, 0, 0]), np.array([*C["buoc"], 0.0])               # điểm giữa cổ chân phải lúc đứng thẳng, và chỗ phải đứng


def khung(k, x0):
    q, muon = {j: float(Q[j][k]) for j in J}, np.array([Q[c][k] if c in Q else 0.0 for c in CHAN])

    def X(x):
        T_ = P.mech.pose({**q, **dict(zip(CHAN, map(float, x)))})
        return {n: T_[n] @ P.I0[n] for n in T_}

    def e(x):
        T_ = X(np.clip(x, lo, hi))
        r = np.linalg.inv(T_["foot"]) @ T_["R_foot"]
        p = r[:3, :3] @ f0 + r[:3, 3] - f0 - b
        return np.r_[r[:3, 2][:2] * 150, p * 1.5, r[0, 1] * 60, (x - muon) * 0.10]

    s = least_squares(e, np.clip(x0, lo + 1e-3, hi - 1e-3), bounds=(lo, hi), diff_step=1e-3, max_nfev=12)
    T_ = X(s.x)
    r = np.linalg.inv(T_["foot"]) @ T_["R_foot"]
    return s.x, T_, r, r[:3, :3] @ f0 + r[:3, 3] - f0


body = {p["name"]: p["body"] for p in json.load(open(sys.argv[2]))}
G = lambda n: np.load(f"env/cache/whole-robot/drawings/mesh/{n}.npz")["v"].astype(float) * [-1, 1, 1]
luoi = np.r_[G("a_blade_tip"), G("a_blade_low")]
DIEM = dict(mut=luoi[luoi[:, 2].argmin()], giua=luoi[np.abs(luoi[:, 2] - 320).argmin()], sau=luoi[luoi[:, 2].argmax()])      # ba điểm dọc lưỡi kiếm tay phải
F, x, R, luu = [], np.zeros(len(CHAN)), [], []
for k in range(N):
    x, T_, r, p = khung(k, x)
    root = np.linalg.inv(T_["foot"])
    F.append(dict(root=root.tolist(), khau={n: M.tolist() for n, M in T_.items()}))
    A = root @ T_[body["R_a_blade_tip"]]
    R.append({n: ((A[:3, :3] @ v + A[:3, 3]) / 100).round(4).tolist() for n, v in DIEM.items()})
    luu.append((p, np.degrees(np.arccos(min(1, r[2, 2]))), x))
P_, ng = np.array([a for a, _, _ in luu]), max(a for _, a, _ in luu)
min_ = {n: CubicSpline(t, np.array([r[n] for r in R]))(np.arange(0, N - 0.99, 0.125)).round(4).tolist() for n in DIEM}      # 8 điểm mỗi khung, cho vệt kiếm (Blender không có scipy)
json.dump(dict(khung=F, kiem=R, kiem_min=min_), open(sys.argv[3], "w"))
vuot = {j: (round(float(v.min()), 1), round(float(v.max()), 1)) for j, v in Q.items() if j.split(".")[-1] not in P.LIM and not (P.mech.joints[j][0] - 1e-6 <= v.min() and v.max() <= P.mech.joints[j][1] + 1e-6)}
print("chân phải trượt tối đa", np.ptp(P_, 0).round(2), "mm, cao lệch", np.abs(P_[:, 2]).max().round(2), "mm, nghiêng", round(float(ng), 2), "độ | khớp vượt giới hạn:", vuot or "không")
print("mút kiếm từng 6 khung:", [r_["mut"] for r_ in R[::6]])

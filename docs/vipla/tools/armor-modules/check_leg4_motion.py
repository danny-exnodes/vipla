"""Kiểm độc lập tầm cử động chân đời 4: giải bốn khâu gối và hai thanh đẩy cổ chân, đo thể tích giao giữa các khâu.

    check_leg4_motion.py        khung và servo ở góc đã giao; đủ giáp ở góc nhỏ"""
import itertools
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.optimize import brentq

import check_leg4 as C

K = json.loads((C.D / "kinematics.json").read_text(encoding="utf-8"))
J, R, B = K["joints"], K["rods"], {k: v["parts"] for k, v in K["bodies"].items()}
INTENDED = {frozenset(("ankle_pin_roll", "foot_riser"))}


def rot(k, t):
    k, t = np.asarray(k) / np.linalg.norm(k), np.radians(t)
    S = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * S + (1 - np.cos(t)) * S @ S


def about(j, t):
    X, c = np.eye(4), np.array(J[j]["point"])
    X[:3, :3] = rot(J[j]["axis"], t)
    X[:3, 3] = c - X[:3, :3] @ c
    return X


ap = lambda X, p: X[:3, :3] @ np.asarray(p) + X[:3, 3]


def crank(shaft, a, b, X):
    """Góc tay quay để thanh a (trên tay quay) – b (đã dời theo X) giữ nguyên dài; và ma trận của thanh."""
    a, b = np.array(a), np.array(b)
    L, q = np.linalg.norm(a - b), ap(X, b)
    f = lambda t: np.linalg.norm(ap(about(shaft, t), a) - q) - L
    x = np.arange(-150.5, 151)
    s = [brentq(f, u, v) for u, v in zip(x[:-1], x[1:]) if f(u) * f(v) < 0]
    if not s:
        return None, None
    t = min(s, key=abs)
    p = ap(about(shaft, t), a)
    u, v = (b - a) / L, (q - p) / L
    w = np.cross(u, v)
    n = np.linalg.norm(w)
    M = np.eye(4)
    M[:3, :3] = np.eye(3) if n < 1e-9 else rot(w, np.degrees(np.arctan2(n, u @ v)))
    M[:3, 3] = p - M[:3, :3] @ a
    return t, M


def pose(knee, pitch, roll):
    """knee dương = gập; pitch dương = mũi chân xuống; roll dương = mép ngoài đế ra ngoài."""
    blk = about("knee_upper", knee / 2)
    sh = blk @ about("knee_lower", knee / 2)
    cr = about("ankle_pitch", pitch)
    ft = cr @ about("ankle_roll", roll)
    T = dict(thigh=np.eye(4), servo_knee=np.eye(4), knee_block=blk, shin=sh, servo_ankle_upper=sh, servo_ankle_lower=sh, ankle_cross=sh @ cr, foot=sh @ ft)
    r = R["knee_link"]
    t, M = crank("knee_servo_shaft", r["on_horn"], r["on_block"], blk)
    S = dict(knee=t)
    if t is None:
        return None, S
    T["horn_knee"], T["rod_knee"] = about("knee_servo_shaft", t), M
    for w in ("upper", "lower"):
        r = R[f"ankle_rod_{w}"]
        S[w], M = crank(f"ankle_servo_{w}_shaft", r["ball_on_horn"], r["ball_on_foot"], ft)
        if M is None:
            return None, S
        T[f"horn_ankle_{w}"], T[f"rod_ankle_{w}"] = sh @ about(f"ankle_servo_{w}_shaft", S[w]), sh @ M
    for n, z in K.get("sliders", {}).items():                                  # tấm trượt: dây dài không đổi nối chốt trên khối gối
        a, b, d, L = map(np.array, (z["pin_on_block"], z["pin_on_slider"], z["direction"], z["wire_length"]))
        d, p = d / np.linalg.norm(d), ap(blk, a)
        e = b - p
        k = (e @ d) ** 2 - e @ e + L * L
        if k < 0:
            return None, S
        s = min((-(e @ d) + k ** 0.5, -(e @ d) - k ** 0.5), key=abs)
        T[n] = np.eye(4)
        T[n][:3, 3] = s * d
        u, v = (b - a) / np.linalg.norm(b - a), (b + s * d - p) / L
        w = np.cross(u, v)
        M = np.eye(4)
        M[:3, :3] = np.eye(3) if np.linalg.norm(w) < 1e-9 else rot(w, np.degrees(np.arctan2(np.linalg.norm(w), u @ v)))
        M[:3, 3] = p - M[:3, :3] @ a
        T[z["wire_body"]], S[n] = M, s
    return T, S


def run(a):
    q, full = a
    T, S = pose(*q)
    if T is None:
        return q, full, "không với tới", S
    G = {b: [(n, C.solid(n).transform(T[b][:3, :4].tolist())) for n in P if full or C.MAN[n]["kind"] != "shell"] for b, P in B.items() if b in T}
    hit = []
    for x, y in itertools.combinations(G, 2):
        for (m, u), (n, v) in itertools.product(G[x], G[y]):
            if frozenset((m, n)) in INTENDED:
                continue
            s, t = u.bounding_box(), v.bounding_box()
            if any(s[i] > t[i + 3] or t[i] > s[i + 3] for i in range(3)):
                continue
            w = (u ^ v).volume()
            if w > 0.03:
                hit.append((round(w, 2), m, n))
    return q, full, sorted(hit, reverse=True)[:4], {k: round(v, 1) for k, v in S.items()}


def main():
    if len(sys.argv) > 1:                                                       # "knee,pitch,roll;..." đủ giáp
        with ProcessPoolExecutor(10) as ex:
            for q, _, h, s in ex.map(run, [(tuple(map(float, x.split(","))), 1) for x in sys.argv[1].split(";")]):
                print(q, h or "sạch", s)
        return
    Q = [(k, 0, 0) for k in (-5, 0, *range(10, 101, 10))] + [(0, p, r) for p in (-20, -10, 0, 10, 20) for r in (-10, -5, 0, 5, 10)] + [(k, p, r) for k in (50, 100) for p in (-20, 20) for r in (-10, 10)]
    F = [(k, 0, 0) for k in (3, 8, 13, 16, 20, 25)] + [(0, p, 0) for p in (-3, -1, 1, 3)] + [(0, 0, r) for r in (-3, 3)]
    with ProcessPoolExecutor(8) as ex:
        O = list(ex.map(run, [(q, 0) for q in Q] + [(q, 1) for q in F]))
    for full in (0, 1):
        X = [o for o in O if o[1] == full]
        print("đủ giáp" if full else "khung + servo", len(X), "tư thế; sạch:", sum(o[2] == [] for o in X))
        for q, _, h, s in X:
            if h:
                print("  ", q, h)
    print("tay quay ở các đầu tầm:", {str(o[0]): o[3] for o in O if o[0] in ((100, 0, 0), (-5, 0, 0), (0, -20, -10), (0, -20, 10), (0, 20, -10), (0, 20, 10))})


if __name__ == "__main__":
    main()

"""Way of the finished shin frame (bone, both ankle servos, clamps, horns, hanging rods) out of the one-piece shin shell (with calf strip and collar), upwards.

    "$VIPLA_PY" insert_frame.py [seeds]           # about 1-3 minutes per seed; writes out/insert-path.json, which build_order.py replays on the exact solids
Search with a cloud of poses (side, fore-aft, three tilts) that climbs in 1 mm steps on a distance grid; every pose keeps the pose it came from, so the result is one
connected path. Then the path is tested with the exact solids, 4 positions per step. The rods hang as in the straight pose."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402
import scipy.ndimage as nd  # noqa: E402
from matplotlib.path import Path  # noqa: E402

import assemble as A  # noqa: E402
from kit import F_leg  # noqa: E402

SHELL = ("shin_shell", "calf_strip", "ankle_core")
FRAME = ["shin_bone", "ankle_servo_lower", "ankle_servo_upper", "servo_clamp_top", "servo_clamp_mid",
         *(f"{a}_{b}{c}" for b in ("upper", "lower") for a, c in (("ankle_horn", ""), ("ankle_ball_pin", ""), ("ankle_rod", ""), ("ankle_cup", "_horn"), ("ankle_cup", "_foot")))]
CENTRE, TOP = np.array([1.0, -22, -60]), 130                 # turning point of the pose, F_leg; height at which the frame is free
SIG = np.array([0.35, 0.35, 1.2, 0.5, 0.5])                  # usual step of side, fore-aft (mm), tilt, roll, turn (deg)


def pose(q, z):
    """4x4 in F_leg. q: side, fore-aft, tilt, roll, turn."""
    a, b, c = np.radians(q[2:5])
    R = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]]) @ np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]) @ np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, CENTRE + [q[0], q[1], z] - R @ CENTRE
    return M


def points(g, step):
    """Points on the surface of a solid, about 'step' apart."""
    m = g.to_mesh()
    V, T = np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts)
    e = np.linalg.norm(V[T] - V[np.roll(T, 1, 1)], axis=2).max(1)
    o = [V]
    for k in np.unique(n := np.ceil(e / step).astype(int).clip(1, 60)):
        w = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)]) / k
        o.append(np.einsum("ij,njk->nik", w, V[T[n == k]]).reshape(-1, 3))
    P = np.concatenate(o)
    return P[np.unique(np.floor(P / step).astype(int), axis=0, return_index=True)[1]]


def search(G, seed, h=0.3):
    rng, I = np.random.default_rng(seed), np.linalg.inv(F_leg)[:3]
    S = [G[n].transform(I) for n in SHELL]
    P = np.concatenate([points(G[n].transform(I), 0.7) for n in FRAME])
    lo, hi = np.array([-29.0, -52, -124]), np.array([33.0, 15, 6])
    n = np.ceil((hi - lo) / h).astype(int)
    x, y = np.meshgrid(lo[0] + h * np.arange(n[0]), lo[1] + h * np.arange(n[1]), indexing="ij")
    Q, s = np.c_[x.ravel(), y.ravel()], np.zeros(n, bool)
    for k in range(n[2]):
        for g in S:
            t = np.zeros(len(Q), bool)
            for q in g.slice(lo[2] + h * k).to_polygons():
                t ^= Path(q).contains_points(Q)
            s[:, :, k] |= t.reshape(n[0], n[1])
    D = (np.where(s, 0.5 - nd.distance_transform_edt(s), nd.distance_transform_edt(~s) - 0.5) * h).astype(np.float32)

    def clear(q, z):
        M = pose(q, z)
        return float(nd.map_coordinates(D, ((P @ M[:3, :3].T + M[:3, 3] - lo) / h).T, order=1, mode="constant", cval=9.0).min())
    pop, layers = [(9.0, 9.0, np.zeros(5), -1)], []
    for z in range(1, TOP + 1):
        C = []
        for i, (b, _, q, _) in enumerate(pop):
            for k in range(max(8, 420 // len(pop))):
                r = q if k == 0 else q + rng.normal(size=5) * SIG * rng.choice([0.3, 1.0, 1.6])
                if abs(r[2]) < 45 and abs(r[3]) < 12 and abs(r[4]) < 15:
                    c = clear(r, z)
                    C.append((min(b, c) if z > 3 else 9.0, c, r, i))                    # the first 3 mm leave the designed close seats
        C.sort(key=lambda t: (-min(t[0], 0.6), -t[1]))
        pop = []
        for t in C:
            if all(np.linalg.norm((t[2] - u[2]) / SIG) > 0.8 for u in pop):
                pop.append(t)
            if len(pop) >= 30:
                break
        layers.append(pop)
    k, way = 0, []
    for z in range(TOP, 0, -1):
        b, c, q, j = layers[z - 1][k]
        way.append([z, *np.round(q, 4).tolist()])
        k = j
    return [[0, 0, 0, 0, 0, 0], *way[::-1]], layers[-1][0][0]


def replay(G, way, sub=4):
    """Exact solids on the way out: (largest overlap mm3, parts, height), (smallest gap above 3 mm height, parts, height)."""
    I = np.linalg.inv(F_leg)
    worst, gap = (0.0, "", "", 0.0), (9.0, "", "", 0.0)
    B = {n: A.bb(G[n]) for n in SHELL}
    for a, b in zip(way[:-1], way[1:]):
        for t in np.arange(1, sub + 1) / sub:
            q = np.array(a) * (1 - t) + np.array(b) * t
            M = (F_leg @ pose(q[1:], q[0]) @ I)[:3]
            for n in FRAME:
                g = G[n].transform(M)
                p, r = A.bb(g)
                for m in SHELL:
                    if (p - 1 > B[m][1]).any() or (B[m][0] - 1 > r).any():
                        continue
                    v = float((g ^ G[m]).volume())
                    if v > worst[0]:
                        worst = (round(v, 4), n, m, round(float(q[0]), 2))
                    if q[0] > 3 and t == 1 and (d := float(g.min_gap(G[m], 1.0))) < gap[0]:
                        gap = (round(d, 3), n, m, round(float(q[0]), 2))
    return worst, gap


if __name__ == "__main__":
    G = {n: A.man(m) for n, m in A.load(whole=True).items() if n in (*SHELL, *FRAME)}
    best = None
    for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 2):
        way, c = search(G, seed)
        w, g = replay(G, way)
        print("seed", seed, "clearance on the grid", round(c, 2), "| exact: largest overlap", w, "smallest gap above 3 mm", g, flush=True)
        if best is None or (w[0], -g[0]) < best[0]:
            best = (w[0], -g[0]), dict(way=way, columns=["height mm", "side", "fore-aft", "tilt deg", "roll deg", "turn deg"], worst_overlap=w, smallest_gap_above_3mm=g, shell=SHELL, frame=FRAME)
    (A.OUT / "insert-path.json").write_text(json.dumps(best[1], indent=1), encoding="utf-8")

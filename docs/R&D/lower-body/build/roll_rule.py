"""Smallest outward hip roll that keeps EACH leg on its own side of the middle plane x = 0, from its own knee and hip pitch alone. Then no pose of the other leg can matter, as long as that leg keeps the same rule.
    "$VIPLA_PY" roll_rule.py [table] [prove]      # after repairs.py
table  own_side_smallest_roll and both_knees_alike of ../out/kinematics.json, from the corner points of all moving parts of one leg. MARGIN = distance of the leg from the plane, two legs stay twice that apart
prove  pairs of poses on ../out/stl, both legs, solids cut with each other -> ../out/roll-rule.json"""
import ctypes
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))
OUT = LB / "out"
sys.path.insert(0, str(RD / "workbench"))
from wb.kin import Mechanism  # noqa: E402

KNEE, PITCH, MARGIN, GRID = [0, 15, 30, 45, 60, 75, 90], [-10, 0, 10, 20, 30, 45], 0.25, 0.5      # GRID: entries are rounded up to this
ANKLE = [(t, r) for t in np.linspace(-18, 18, 9) for r in np.linspace(-9, 9, 7)]
ROLL = np.arange(-5, 20.01, 0.05)
JOBS = int(os.environ.get("VIPLA_JOBS", 5))
KIN = json.loads((OUT / "kinematics.json").read_text(encoding="utf-8"))
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"] if b not in ("pelvis", "roll_horn", "roll_link")}      # everything that turns with the hip roll of one side
M = Mechanism(KIN)
_H = {}


def low():
    """below-normal priority; manifold3d starts as many threads as the process may use processors at its first call: two. After that the process may run anywhere again"""
    import manifold3d as mf
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    me, mask, system = ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(), ctypes.c_size_t()
    k.GetProcessAffinityMask(me, ctypes.byref(mask), ctypes.byref(system))
    at = 2 * ((os.getpid() // 4) % (os.cpu_count() // 2))
    k.SetProcessAffinityMask(me, ctypes.c_size_t(3 << at))
    b = mf.Manifold.sphere(5, 400)
    (b ^ b.translate((1, 0, 0))).volume()
    k.SetProcessAffinityMask(me, mask)
    k.SetPriorityClass(me, 0x4000)


def corners():
    """{part: corner points of its convex hull}"""
    if not _H:
        import trimesh
        for n in BODY:
            _H[n] = np.asarray(trimesh.load(OUT / f"stl/{n}.stl").convex_hull.vertices)
    return _H


def bodies():
    import trimesh
    H = corners()
    return {b: np.asarray(trimesh.convex.convex_hull(np.vstack([H[n] for n in H if BODY[n] == b])).vertices) for b in set(BODY.values())}


_B = None


def reach(a):
    """(knee, pitch, ankles) -> largest x of the leg at every roll of ROLL (n rolls), and the ankle angles that give it"""
    global _B
    if _B is None:
        _B = bodies()
    from scipy.spatial import ConvexHull
    c, X = M.ax["hip_roll"][0], []
    for t, r in a[2]:
        T, _ = M._side(dict(knee=a[0], hip_pitch=a[1], ankle_pitch=t, ankle_roll=r, hip_roll=0.0))
        q = np.vstack([p @ T[b][:3, :3].T + T[b][:3, 3] for b, p in _B.items()])[:, [0, 2]] - c[[0, 2]]
        q = q[ConvexHull(q).vertices]
        w = np.radians(ROLL)[:, None]
        X.append((c[0] + q[:, 0] * np.cos(w) + q[:, 1] * np.sin(w)).max(1))      # roll about +y, + = foot outward
    X = np.array(X)
    return X.max(0), [a[2][i] for i in X.argmax(0)]


def need(X, margin=MARGIN):
    return float(ROLL[np.argmax(X <= -margin)]) if (X <= -margin).any() else 99.0


def rule(t, knee, pitch):
    """linear between the four entries round (knee, pitch)"""
    k, p = np.array(list(map(float, t["smallest_roll"]))), np.array(t["hip_pitch"], float)
    V = np.array(list(t["smallest_roll"].values()), float)
    return float(np.interp(np.clip(knee, k[0], k[-1]), k, [np.interp(pitch, p, v) for v in V]))


def table():
    with ProcessPoolExecutor(JOBS, initializer=low) as ex:
        out = {}
        for name, A in (("any_ankle", ANKLE), ("ankles_at_0", [(0.0, 0.0)])):
            R = list(ex.map(reach, [(k, p, A) for k in KNEE for p in PITCH], chunksize=3))
            v = np.ceil(np.array([need(x) for x, _ in R]).reshape(len(KNEE), -1) / GRID - 1e-6) * GRID + 0.0
            out[name] = dict(hip_pitch=PITCH, smallest_roll={k: v[i].tolist() for i, k in enumerate(KNEE)})
        fine = [(float(k), float(p), ANKLE if n == "any_ankle" else [(0.0, 0.0)], n) for n in out for k in np.r_[-1, np.arange(0, 91, 2.5)] for p in np.arange(-10, 45.1, 2.5)]
        for name in out:                                     # between the entries: distance from the plane at the interpolated roll
            J = [q for q in fine if q[3] == name]
            d = [-float(np.interp(rule(out[name], q[0], q[1]), ROLL, x)) for q, (x, _) in zip(J, ex.map(reach, J, chunksize=8))]
            out[name]["smallest_distance_from_the_middle_plane_mm"] = round(min(d), 3)
            print(name, out[name], "worst at", J[int(np.argmin(d))][:2])
    share = {n: round(100 * float(np.mean([[(rule(t, k, p) + 5) / 25 for p in np.arange(-10, 45.1, 1)] for k in range(0, 91)])), 1) for n, t in out.items()}
    KIN["own_side_smallest_roll"] = dict(
        what="THE RULE for two legs: smallest outward hip roll (deg) of a leg from its own knee and own hip pitch; holds for each leg by itself, whatever the other leg does as long as it keeps its own rule. The leg then stays on its side of the middle plane",
        interpolate="linear in knee and in hip pitch between the four entries round the pose (tested every 2.5 deg); the largest of the four is safe too. Knee below 0: row 0. The hip roll must reach the value before knee or pitch go there, also on the way between two poses",
        margin=f"each leg stays {MARGIN} mm or more from the middle plane, two legs {2 * MARGIN} mm apart, without print tolerances and play",
        any_ankle=dict(use="ankle anywhere within +-18 / +-9", **out["any_ankle"]), ankles_at_0=dict(use="only while both angles of this ankle are 0", **out["ankles_at_0"]),
        share_of_the_roll_range_lost_percent=share)
    KIN["both_knees_alike"] = dict(what="kept for older checkers only; use own_side_smallest_roll. Same values as its table any_ankle; between two entries the larger value, for both legs the larger one of the two legs", hip_pitch=PITCH, smallest_roll=out["any_ankle"]["smallest_roll"])
    (OUT / "kinematics.json").write_text(json.dumps(KIN, ensure_ascii=False, indent=1), encoding="utf-8")
    print("share of the roll range -5..20 that is lost, %, mean over knee and pitch:", share)


_S = {}


def meet(a):
    """two poses (pitch, roll, knee, ankle pitch, ankle roll), left and right -> contacts, smallest gap up to 2 mm, pairs calculated"""
    import manifold3d as mf
    import trimesh
    H, l, r = corners(), *a[:2]
    J = ("hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll")
    P = []
    for s, q in enumerate((l, r)):
        T, _ = M._side(dict(zip(J, map(float, q))))
        D = {}
        for n in BODY:
            t = np.diag([-1.0, 1, 1, 1]) @ T[BODY[n]] if s else T[BODY[n]]
            v = H[n] @ t[:3, :3].T + t[:3, 3]
            D[n] = (v.min(0), v.max(0), t)
        P.append(D)

    def solid(n):
        if n not in _S:
            m = trimesh.load(OUT / f"stl/{n}.stl")
            _S[n] = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
        return _S[n]
    out, gap, c = [], 2.0, 0
    x = max(v[1][0] for v in P[0].values()), min(v[0][0] for v in P[1].values())
    G = ({}, {})
    for n, (a0, a1, t) in P[0].items():
        for m, (b0, b1, u) in P[1].items():
            if max((a0 - b1).max(), (b0 - a1).max()) < gap:
                for s, k, w in ((0, n, t), (1, m, u)):
                    if k not in G[s]:
                        G[s][k] = solid(k).transform(w[:3])
                c += 1
                v = float((G[0][n] ^ G[1][m]).volume())
                d = 0.0 if v > 1e-6 else float(G[0][n].min_gap(G[1][m], gap))
                gap = min(gap, max(d, 1e-9))
                if v > 1e-6:
                    out.append((round(v, 3), n, m))
    return a[2], l, r, sorted(out, reverse=True)[:3], round(gap, 3), c, round(-x[0], 3), round(x[1], 3)


def prove():
    t, z = KIN["own_side_smallest_roll"]["any_ankle"], KIN["own_side_smallest_roll"]["ankles_at_0"]
    on = lambda p, k, tab=t, more=0.0: max(-5.0, rule(tab, k, p) + more)
    rng, J = np.random.default_rng(7), []
    with ProcessPoolExecutor(JOBS, initializer=low) as ex:
        grid = [(float(k), float(p)) for k in range(20, 91, 5) for p in (-10, -5, 0, 5, 10, 15, 25, 37, 45)]
        W = {}
        for (k, p), (x, a) in zip(grid, ex.map(reach, [(k, p, ANKLE) for k, p in grid], chunksize=4)):
            i = int(round((on(p, k) + 5) / 0.05))
            W[k, p] = (a[i], float(-x[i]))                   # worst ankle angles on the border of the rule
        q = lambda p, k, more=0.0: (p, on(p, k, more=more), k, *W[k, p][0])
        J += [(q(p, k), q(p, k), "both legs alike on the border, worst ankle angles") for k, p in grid]
        near = sorted(grid, key=lambda g: W[g][1])[:60]
        for k, p in near:                                    # two legs that are nearly alike
            for dk, dp in ((-5, 0), (0, 5), (-10, 5)):
                o = (k + dk, p + dp)
                if o in W:
                    J.append((q(p, k), q(o[1], o[0]), "nearly alike on the border, worst ankle angles"))
        for _ in range(150):                                 # any two poses on the border
            a, b = (near[i] for i in rng.integers(0, len(near), 2))
            J.append((q(a[1], a[0]), q(b[1], b[0]), "two different poses on the border, worst ankle angles"))
        def rnd(border):
            p, k = rng.uniform(-10, 45), rng.uniform(-1, 90)
            r = on(p, k)
            return (p, r if border else rng.uniform(r, 20), k, rng.uniform(-18, 18), rng.uniform(-9, 9))
        J += [(rnd(True), rnd(True), "random, on the border") for _ in range(150)] + [(rnd(False), rnd(False), "random, inside") for _ in range(100)]
        for f in ("table_exact_with_ankle", "nearly_alike_roll_minus5"):      # poses in which the independent check found contacts, roll raised to the rule
            g = RD.parent / "vipla/armors/Tusker/lower-body/check/motion.json"
            for c in json.loads(g.read_text(encoding="utf-8"))["two_legs"][f]["contacts"]:
                two = []
                for h in c["pose_left_right"].split("|"):
                    v = dict(fwd=0.0, out=0.0, knee=0.0, toe=0.0, roll=0.0)
                    for w in h.split():
                        i = next(i for i, s in enumerate(w) if s in "+-")
                        v[w[:i]] = float(w[i:])
                    two.append((v["fwd"], max(v["out"], on(v["fwd"], v["knee"])), v["knee"], v["toe"], v["roll"]))
                J.append((*two, "contacts of the independent check, roll raised to the rule"))
        J += [((p, on(p, k, z), k, 0.0, 0.0),) * 2 + ("both alike on the border of ankles_at_0",) for k, p in grid]
        control = [(q(p, k, -2.0), q(p, k, -2.0), "CONTROL: 2 deg less than the rule") for k, p in near if on(p, k) > -3]
        R = list(ex.map(meet, J + control, chunksize=4))
    r = {}
    for g in dict.fromkeys(q[0] for q in R):
        L = [q for q in R if q[0] == g]
        r[g] = dict(pose_pairs=len(L), with_contact=sum(bool(q[3]) for q in L), smallest_gap_between_the_legs_mm=min(q[4] for q in L), smallest_distance_from_the_middle_plane_mm=min(min(q[6:]) for q in L), part_pairs_calculated=sum(q[5] for q in L), contacts=[dict(left=q[1], right=q[2], mm3=q[3]) for q in L if q[3]][:8])
        print(g, {k: v for k, v in r[g].items() if k != "contacts"}, r[g]["contacts"][:2] if not g.startswith("CONTROL") else "")
    (OUT / "roll-rule.json").write_text(json.dumps(dict(note="gap measured up to 2 mm; pose = hip pitch, hip roll, knee, ankle pitch, ankle roll", groups=r), indent=1), encoding="utf-8")


if __name__ == "__main__":
    low()
    for n in sys.argv[1:] or ["table", "prove"]:
        globals()[n]()

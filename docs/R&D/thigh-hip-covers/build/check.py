"""check.py rest|knee|hip|ways|hold|walls ..."""
from lib import *
from concurrent.futures import ProcessPoolExecutor as PP
import itertools, heapq
NEW = {f.stem for f in (S / "new").glob("*.stl")}; BODY["thigh_spear"] = "thigh"
def W(n): return man(trimesh.load(S / ("new" if n in NEW else "stl") / f"{n}.stl", process=False))
def L(n): return W(n).transform(I[:3])
DIR = np.array([0.12706, -0.99189, 0])                        # way off of the spear, F_leg
def rest(_=0):
    N = [n for n in [*MAN, "thigh_spear"] if n not in ("stand_tube",)]; G = {n: W(n) for n in N}; o = []; old = {n: world(n) for n in NEW if n != "thigh_spear"}
    for a in sorted(NEW):
        for b in N:
            if b == a or (b in NEW and b < a): continue
            v = ov(G[a], G[b]); was = ov(old[a], old[b] if b in old else G[b]) if a in old and b != "thigh_spear" else 0.
            if max(v, was) > 1e-3: o.append((a, b, round(v, 4), "before", round(was, 4)))
    t = W("stand_tube"); o.append(("stand_tube in", "rear_plate", round(ov(t, G["rear_plate"]), 4), "gap", round(t.min_gap(G["rear_plate"], 1.), 3)))
    m = G["rear_plate"]; o.append(("mirror check: spear L x R", round(ov(G["thigh_spear"], G["thigh_spear"].mirror((1, 0, 0))), 4)))
    return o
def knee(k):
    T = pose(knee=float(k)); A = {n: W(n).transform(T[BODY[n]][:3]) for n in ("thigh_spear", "thigh_shell_outer", "thigh_shell_inner")}; o = []
    if not k: return []
    old = {n: world(n).transform(T["thigh"][:3]) for n in ("thigh_shell_outer", "thigh_shell_inner")}
    for n in BODY:
        if BODY[n] not in ("shin", "knee_block", "front_slide", "slide_wire", "servo_ankle_upper", "servo_ankle_lower"): continue
        g = world(n).transform(T[BODY[n]][:3])
        for a, q in A.items():
            d = q.min_gap(g, 1.2)
            if d < 1.19: o.append((k, a, n, round(d, 3), "before", round(old[a].min_gap(g, 1.2), 3) if a in old else ""))
    return o
def hip(a):
    sys.path.insert(0, str(RD / "hip-pelvis/build")); import pictures_hip as PH
    p, r, k = a; T = PH.bodies(p, r, k); P, Q = W("stand_plug"), W("rear_plate"); Q0 = world("rear_plate"); o = []; low = 9
    sp = W("thigh_spear").transform(T["thigh"][:3])
    for n, b in BODY.items():
        if b in ("pelvis", "roll_horn", "roll_link"):
            if n not in ("stand_tube",):
                d = sp.min_gap(W(n), 1.)
                if d < .99: o.append((a, "thigh_spear", n, round(d, 3)))
            continue
        g = W(n).transform(np.asarray(T[b])[:3]); d = P.min_gap(g, 3.); low = min(low, d)
        if d < 1.: o.append((a, "stand_plug", n, round(d, 3)))
        e = Q.min_gap(g, .5)
        if e < .3: o.append((a, "rear_plate", n, round(e, 3), "before", round(Q0.min_gap(g, .5), 3)))
    return o + [(a, "plug nearest <3", round(low, 2))]
def slide(g, d, others, base=.02, far=40):
    by = {}
    for s in np.r_[np.arange(0, 8, .2), np.arange(8, far, 1.)]:
        q = g.translate((np.asarray(d) * s).tolist())
        for m, h in others.items():
            v = ov(q, h)
            if v > base: o = by.setdefault(m, [0, round(float(s), 1), 0]); o[0] = max(o[0], round(v, 3)); o[2] = round(float(s), 1)
    return by
def ways(_=0):
    import pegs; out = {}
    TH = [n for n in BODY if BODY[n] in ("thigh", "servo_knee", "horn_knee", "rod_knee", "knee_block", "shin")]
    G = {n: L(n) for n in TH}; nl = man(trimesh.load(S / "spear_nolobes.stl", process=False)).transform(I[:3]); oth = {n: g for n, g in G.items() if n != "thigh_spear"}
    out["spear off, pegs without lobes"] = slide(nl, DIR, oth)
    import json as j; P = j.loads((S / "pegs.json").read_text()); D = -DIR; ZZ = np.array([0, 0, 1.])
    for n, q in P.items():
        r, slit, h, root, boss, tip = q["q"]; at = boss + h + .06; b = pegs.deflection(r, h)
        z, w = pegs.bent(G["thigh_spear"] ^ cyl(q["p"], D, .97, 9, r + .5), q["p"], D, ZZ, root, at - root, tip + .1, r + h + .15, b); H = G[q["into"]]; X_ = {m: g for m, g in G.items() if m != "thigh_spear"}
        out["bent peg " + n] = dict(worst=max(round(max(ov(w.translate((DIR * s).tolist()), g) for g in X_.values()), 4) for s in np.arange(.0, tip - 1, .2)), strain=round(pegs.strain(r, slit, b, at - root), 2))
    wo, wi = F[:3, :3].T @ np.array([-.982, .125, .143]), F[:3, :3].T @ np.array([.922, -.345, -.176])
    ho = {n: g for n, g in G.items() if n in ("thigh_shell_inner", "arch_side_in", "thigh_carbon_rear", "thigh_bone", "thigh_inner_black")}
    out["outer shell off (after the spear), against inner shell, carbon, bone"] = slide(G["thigh_shell_outer"], wo, ho); old = leg("thigh_shell_outer"); io = {**ho, "thigh_shell_inner": leg("thigh_shell_inner")}
    out["  same with the old shells"] = slide(old, wo, io)
    hi_ = {n: g for n, g in G.items() if n in ("thigh_carbon_rear", "thigh_bone", "thigh_inner_black", "arch_side_out", "knee_servo", "horn_cap", "servo_lock")}
    out["inner shell off (outer already off)"] = slide(G["thigh_shell_inner"], wi, {k: v for k, v in hi_.items() if k != "arch_side_out"}); out["  same with the old shell"] = slide(leg("thigh_shell_inner"), wi, {k: v for k, v in hi_.items() if k != "arch_side_out"})
    PL = {n: W(n) for n in BODY if BODY[n] == "pelvis" and n not in ("stand_tube", "stand_plug")}; out["plug off, to the rear"] = slide(W("stand_plug"), (0, -1, 0), PL, .001); out["  same with the old plug"] = slide(world("stand_plug"), (0, -1, 0), {**PL, "rear_plate": world("rear_plate")}, .001)
    PL["stand_plug"] = W("stand_plug"); out["stand tube off, to the rear (plug away)"] = slide(W("stand_tube"), (0, -1, 0), {k: v for k, v in PL.items() if k != "stand_plug"}, .001)
    return out
def rot(c, a, deg):
    t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); M = np.eye(4); M[:3, :3] = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K; M[:3, 3] = c - M[:3, :3] @ c; return M
def hold(a, TOL=.03, STEP=.05, TURN=.25, FAR=3., CAP=4000):
    name, turn, without = a
    G = {n: W(n) for n in BODY if BODY[n] == BODY[name] and n not in ("stand_tube", *without)}; me = G.pop(name); bb = np.array(me.bounding_box()); lo, hi = bb[:3] - 4, bb[3:] + 4; room = box(lo, hi)
    near = {n: (g ^ room).simplify(.004) for n, g in G.items()}; near = {n: g for n, g in near.items() if g.volume() > 0 and me.min_gap(g, 3.5) < 3.5}; mine = me.simplify(.004); rest_ = {n: (mine ^ g).volume() for n, g in near.items()}; order = list(near); c = (lo + hi) / 2
    def free(k):
        M = np.eye(4)
        for i in range(3):
            if k[3 + i]: M = rot(c, np.eye(3)[i], k[3 + i] * TURN) @ M
        M[:3, 3] += np.array(k[:3]) * STEP; q = mine.transform(M[:3])
        for i, n in enumerate(order):
            if (q ^ near[n]).volume() - rest_[n] > TOL: order.insert(0, order.pop(i)); return n
        return ""
    mv = [(*m, 0, 0, 0) for m in itertools.product((-1, 0, 1), repeat=3) if any(m)]
    if turn: mv = [m for m in mv if sum(map(abs, m)) == 1] + [(0,) * (3 + i) + (s,) + (0,) * (2 - i) for i in range(3) for s in (-1, 1)]
    seen, heap, n, best, by = {(0,) * 6}, [(0., (0,) * 6)], 0, 0., {}; r = dict(part=name, turn=turn, without=without, out=False)
    while heap and n < CAP:
        _, k = heapq.heappop(heap)
        for m in mv:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen or max(map(abs, q[3:])) > 40: continue
            seen.add(q); n += 1; s = free(q)
            if s: by[s] = by.get(s, 0) + 1; continue
            far = float(np.linalg.norm(q[:3])) * STEP; best = max(best, far)
            if far >= FAR: return {**r, "out": True, "way": (np.array(q[:3]) * STEP).round(2).tolist(), "deg": (np.array(q[3:]) * TURN).tolist(), "n": n}
            heapq.heappush(heap, (-far, q))
    return {**r, "all_tried": not heap, "largest_mm": round(best, 2), "n": n, "by": sorted(by, key=by.get, reverse=True)[:4]}
if __name__ == "__main__":
    w = sys.argv[1:]
    with PP(5) as ex:
        J = {}
        if "rest" in w: J["rest"] = [ex.submit(rest)]
        if "ways" in w: J["ways"] = [ex.submit(ways)]
        if "knee" in w: J["knee"] = [ex.submit(knee, k) for k in (15, 30, 45, 60, 70, 75, 80, 83, 86, 88, 90)]
        if "hip" in w: J["hip"] = [ex.submit(hip, (p, r, k)) for p in (-10, 0, 20, 45) for r in (-5, 0, 20) for k in ((0, 90) if r != 0 else (0,))]
        if "hold" in w: J["hold"] = [ex.submit(hold, a) for a in [("thigh_spear", False, []), ("thigh_spear", True, []), ("stand_plug", False, []), ("stand_plug", True, [])]]
        for n, q in J.items():
            print("==", n, flush=True)
            for f in q:
                r = f.result()
                for x in (r.items() if isinstance(r, dict) and n == "ways" else r if isinstance(r, list) else [r]): print("  ", x, flush=True)

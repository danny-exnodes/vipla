"""Mounting ways and hold of the scheme.  tests.py ways|hold  -> ways-scheme.json, hold.json
ways: each part pulled off straight (reverse of mounting), pegs without lobes (their bent state is checked by 'bent'); hold: search in 0.05 mm steps with hooks as printed (method of ../../lower-body/build/escape.py)."""
from scheme import *
from depth import LEG, KIN, body
import sim, heapq, itertools
from concurrent.futures import ProcessPoolExecutor
def frame(bone, q={}):
    T_ = sim.Mechanism(KIN).pose(**q)[0]; F = np.asarray(F_shin); o = {}
    for n in LEG:
        if n in ("shin_shell", "calf_strip", "ankle_core"): continue
        g = bone if n == "shin_bone" else load(n)
        if body(n) in ("ankle_cross", "foot", "rod_ankle_upper", "rod_ankle_lower", "horn_ankle_upper", "horn_ankle_lower", "knee_block", "thigh"):
            g = g.transform((I @ np.linalg.inv(T_["shin"]) @ T_[body(n)] @ F)[:3])
        if g.bounding_box()[2] < 0: o[n] = g
    return o
OFF = [(["front_crest"], (0, 1, 0)), (["rear_spear"], (0, -1, 0)), (["calf_strip"], (0, -1, 0)), (["front_plate"], (0, 1, 0)), (["half_in", "collar_in"], (-1, 0, 0)), (["half_out", "collar_out"], (1, 0, 0))]
def ways(pose):
    P, bone = build(lobes=False); G = frame(bone, pose); out = []; left = dict(P)
    for names, d in OFF:
        for n in names: left.pop(n)
        by = {}; N = {**G, **left}
        for s in np.r_[np.arange(0, 12, .2), np.arange(12, 40, 1.)]:
            for n in names:
                q = P[n].translate((np.array(d, float) * s).tolist())
                for m, g in N.items():
                    v = ov(q, g)
                    if v > .02: o = by.setdefault(f"{n} x {m}", [0, round(float(s), 1), 0]); o[0] = max(o[0], round(v, 2)); o[2] = round(float(s), 1)
        out.append(dict(pose=pose, off=names, way=d, blocked=by))
    return out
TOL, STEP, TURN, FAR, CAP = .03, .05, .25, 3.0, 5000
def hold(a):
    names, turn, without = a
    P, bone = build(); G = {**frame(bone), **P}; G = {n: g for n, g in G.items() if n not in without}
    me = add(*[P[n] for n in names]); bb = np.array(me.bounding_box()); lo, hi = bb[:3] - 4, bb[3:] + 4; room = box(lo, hi)
    near = {n: (g ^ room).simplify(.004) for n, g in G.items() if n not in names}; near = {n: g for n, g in near.items() if g.volume() > 0}
    mine = {n: (me ^ box(np.array(g.bounding_box())[:3] - 3.6, np.array(g.bounding_box())[3:] + 3.6)).simplify(.004) for n, g in near.items()}
    near = {n: g for n, g in near.items() if mine[n].volume() > 0 and mine[n].min_gap(g, 3.5) < 3.5}
    rest = {n: (mine[n] ^ g).volume() for n, g in near.items()}; order = list(near); c = (lo + hi) / 2
    def free(k):
        M = np.eye(4)
        for i in range(3):
            if k[3 + i]: M = rot(c, np.eye(3)[i], k[3 + i] * TURN) @ M
        M[:3, 3] += np.array(k[:3]) * STEP
        for i, n in enumerate(order):
            if (mine[n].transform(M[:3]) ^ near[n]).volume() - rest[n] > TOL: order.insert(0, order.pop(i)); return n
        return ""
    mv = [(*m, 0, 0, 0) for m in itertools.product((-1, 0, 1), repeat=3) if any(m)]
    if turn: mv = [m for m in mv if sum(map(abs, m)) == 1] + [(0,) * (3 + i) + (s,) + (0,) * (2 - i) for i in range(3) for s in (-1, 1)]
    seen, heap, n, best, by = {(0,) * 6}, [(0.0, (0,) * 6)], 0, 0.0, {}
    r = dict(parts=names, without=without, turn=turn, out=False)
    while heap and n < CAP:
        _, k = heapq.heappop(heap)
        for m in mv:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen or max(map(abs, q[3:])) > 40: continue
            seen.add(q); n += 1; s = free(q)
            if s: by[s] = by.get(s, 0) + 1; continue
            far = float(np.linalg.norm(q[:3])) * STEP; best = max(best, far)
            if far >= FAR: return {**r, "out": True, "way": (np.array(q[:3]) * STEP).round(2).tolist(), "deg": (np.array(q[3:]) * TURN).tolist(), "positions": n}
            heapq.heappush(heap, (-far, q))
    return {**r, "all_ways_tried": not heap, "largest_mm": round(best, 2), "positions": n, "stopped_by": sorted(by, key=by.get, reverse=True)[:4]}
def bent(n):
    """Peg with both halves bent, driven through its real hole."""
    P, bone = build(lobes=True); q = PEGS[n]; g = P[q["part"]]; at = q["boss"] + q["h"] + .06
    b = pegs.deflection(q["r"], q["h"]); z, w = pegs.bent(solid(q) - cyl(q["p"], q["d"], -5, .55, 9), q["p"], q["d"], q["side"], q["root"], at - q["root"], q["tip"] + .1, q["r"] + q["h"] + .15, b)
    H = bone if q["into"] == "shin_bone" else P[q["into"]]
    return n, max(round(ov(w.translate((-q["d"] * s).tolist()), H), 4) for s in np.arange(.8 if q["into"] != "shin_bone" else 1.0, q["tip"] - 1, .2))
if __name__ == "__main__":
    a = sys.argv[1]
    if a == "ways":
        with ProcessPoolExecutor(4) as ex: R = sum(ex.map(ways, [dict(ankle_pitch=-18.), {}, dict(ankle_pitch=-18., knee=45.)]), [])
        for r in R: print(r)
        build()
        with ProcessPoolExecutor(4) as ex: B = list(ex.map(bent, [n for n in PEGS if PEGS[n]["lobes"]]))
        print("bent pegs through holes, worst mm3", B); (HERE / "ways-scheme.json").write_text(json.dumps(dict(ways=R, bent=B), indent=0))
    else:
        J = [([n], t, []) for t in (False, True) for n in ("front_crest", "rear_spear", "calf_strip", "front_plate")] + [(["half_out", "collar_out"], t, []) for t in (False, True)] + [(["half_in", "collar_in"], t, []) for t in (False, True)]
        ov_ = ["front_crest", "rear_spear", "calf_strip", "front_plate"]
        J += [(["half_out"], True, ov_ + ["half_in", "collar_in"]), (["calf_strip"], True, ["rear_spear"])]
        with ProcessPoolExecutor(5) as ex: R = []; [(R.append(r), print(r, flush=True)) for r in ex.map(hold, J)]
        (HERE / "hold.json").write_text(json.dumps(R, indent=0))

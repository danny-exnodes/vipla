"""Checks of the split ring.   checks.py ways | gaps | hold | walls | seen   -> checks/<name>.json      Everything in F_ankle of the cross; the ring stands still."""
import heapq, os, subprocess
from concurrent.futures import ProcessPoolExecutor
from ring import *
sys.path.insert(0, str(RD / "leg-snap/motion"))
import sim
BLENDER = os.environ.get("FILM_BLENDER", "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")
SHOE = ["foot_core", "foot_base", "foot_disc_out", "foot_disc_in", "foot_strap", "toe_cap", "instep_plate", "heel_shell", "heel_tab", "sole_pin_1", "sole_pin_2", "sole_pin_3", "sole_welt", "sole_outsole"]
DISCS = ["ankle_disc_out", "ankle_disc_in"]
OLD_SHELL = {"shin_shell", "calf_strip", "ankle_core", "ankle_column", "shin_bone"}
PARTS = [n for n, b in BODY.items() if b in ("shin", "ankle_cross", "foot", "rod_ankle_upper", "rod_ankle_lower", "horn_ankle_upper", "horn_ankle_lower", "servo_ankle_lower") and n not in OLD_SHELL]
ROOM = box((-60, -60, -45), (60, 60, 60))


def scene(pose, without=()):
    T_ = sim.Mechanism(KIN).pose(**pose)[0]; o = {}
    for n in PARTS + SHELLS + ["shin_bone"]:
        if n in without: continue
        g = load(n, NEW if n in SHELLS + ["shin_bone"] else OLD)
        M = I @ np.linalg.inv(T_["ankle_cross"]) @ T_[BODY.get(n, "shin")] @ F
        g = g.transform(M[:3]) ^ ROOM
        if g.volume() > 0: o[n] = g
    return o


def way(a):
    pose, without, name, d, mode = a
    G = scene(pose, without + [name]); P, B = build(), build(0.25)
    ring = {n: P[n] for n in ("ankle_ring_inn", "ankle_ring_out")}
    me = ring[name] if name in ring else load(name)
    others = {**G, **{n: g for n, g in ring.items() if n != name}} if mode != "alone" else dict(G)
    by = {}
    rest = {m: ov(me, h) for m, h in others.items()}
    for s in np.r_[np.arange(0, 12, .1), np.arange(12, 45, .5)]:
        v_ = (np.array(d, float) * s).tolist()
        for m, h in others.items():
            g, k = me, h
            if m in ring and name in ring and s > .05:                    # tongues bent while they pass; the same state on the way on
                g, k = (B[name] if name.endswith("inn") else me), (B[m] if m.endswith("inn") else h)
            v = ov(g.translate(v_), k) - rest[m]
            if v > .02: o = by.setdefault(m, [0, round(float(s), 1), 0]); o[0] = max(o[0], round(v, 2)); o[2] = round(float(s), 1)
    return dict(part=name, way=d, pose=pose, other_half=mode != "alone", instep_off="instep_plate" in without, off=[w for w in ("shoe", "shin armour", "discs") if {"shoe": "foot_core", "shin armour": "shin_half_out", "discs": "ankle_disc_out"}[w] in without], blocked=by)


def gap(q):
    G = scene(q); P = build(); o = {}
    for r in ("ankle_ring_inn", "ankle_ring_out"):
        for n, g in G.items():
            d = P[r].min_gap(g, 1.0)
            if d < 1: o[f"{r} x {n}"] = (round(d, 2), round(ov(P[r], g), 3), str(q))
    old = load("ankle_column")
    for n, g in G.items():
        d = old.min_gap(g, 1.0)
        if d < 1: o[f"old ring x {n}"] = (round(d, 2), round(ov(old, g), 3), str(q))
    return o


def hold(a, TOL=.03, STEP=.05, TURN=.25, FAR=3.0, CAP=60000):
    name, discs = a
    G = scene({}, [] if discs else DISCS); P = build(); P.pop("_lost"); me = P.pop(name); G.update(P)
    G = {n: g for n, g in G.items() if n in CROSS + ["foot_riser", "shin_bone", "ankle_pin_roll"] + list(P)}
    bb = np.array(me.bounding_box()); near = {n: (g ^ box(bb[:3] - 4, bb[3:] + 4)).simplify(.004) for n, g in G.items()}; me = me.simplify(.004)
    near = {n: g for n, g in near.items() if g.volume() > 0 and me.min_gap(g, 3.5) < 3.5}
    rest = {n: (me ^ g).volume() for n, g in near.items()}; order = list(near); c = np.zeros(3)
    def free(k):
        M = np.eye(4)
        for i in range(3):
            if k[3 + i]: M = rot(c, np.eye(3)[i], k[3 + i] * TURN) @ M
        M[:3, 3] += np.array(k[:3]) * STEP
        for i, n in enumerate(order):
            if (me.transform(M[:3]) ^ near[n]).volume() - rest[n] > TOL: order.insert(0, order.pop(i)); return n
        return ""
    mv = [tuple(s if i == j else 0 for j in range(6)) for i in range(6) for s in (-1, 1)]
    seen, heap, n, best, turn, by = {(0,) * 6}, [(0.0, (0,) * 6)], 0, 0.0, 0.0, {}
    while heap and n < CAP:
        _, k = heapq.heappop(heap)
        for m in mv:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen: continue
            seen.add(q); n += 1; s = free(q)
            if s: by[s] = by.get(s, 0) + 1; continue
            far = float(np.linalg.norm(q[:3])) * STEP; best = max(best, far); turn = max(turn, max(map(abs, q[3:])) * TURN)
            if far >= FAR: return dict(part=name, discs_on=discs, out=True, way=(np.array(q[:3]) * STEP).round(2).tolist(), deg=(np.array(q[3:]) * TURN).tolist(), positions=n)
            heapq.heappush(heap, (-far, q))
    return dict(part=name, discs_on=discs, out=False, all_ways_tried=not heap, largest_mm=round(best, 2), largest_turn_deg=turn, positions=n, stopped_by=sorted(by, key=by.get, reverse=True)[:5])


def walls(n):
    m = tm(build()[n]) if n.startswith("ankle_ring") else tm(load(n))
    p, f = trimesh.sample.sample_surface(m, 20000, seed=1); N = m.face_normals[f]; o = p - N * 1e-3; best = np.full(len(p), 99.); ok = np.zeros(len(p), bool)
    loc, i, t = m.ray.intersects_location(o, -N, multiple_hits=False); best[i] = np.linalg.norm(loc - o[i], axis=1); ok[i] = (m.face_normals[t] * N[i]).sum(1) < -.8
    w = np.where(ok & (best < .6))[0]
    return n, dict(share_below_06=round(100 * len(w) / len(p), 2), p1=round(float(np.percentile(best[ok], 1)), 2), where=[[*p[j].round(1).tolist(), round(float(best[j]), 2)] for j in w[np.argsort(best[w])][::max(1, len(w) // 12)][:13]])


def seen(a):
    """Share of the outer joint line that a far eye sees, per direction; standing pose, everything mounted."""
    name, pose = a
    G = scene(pose); P = build(); ring = tm(P["ankle_ring_inn"] + P["ankle_ring_out"]); m = trimesh.util.concatenate([tm(g) for g in G.values()] + [ring])
    L = []
    for part, x in ((P["ankle_ring_inn"], XJ - HALF - .02), (P["ankle_ring_out"], XJ + HALF + .02)):
        M = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)
        for q in part.transform(M).slice(x).to_polygons():
            q = np.array(q); e = np.roll(q, -1, 0) - q
            for u, v in zip(q, e):
                k = max(1, int(np.hypot(*v) / .15)); L += [[x, *(u + v * (j + .5) / k), np.hypot(*v) / k] for j in range(k)]
    L = np.array(L)
    f = SCR / f"seen{pose.get('ankle_pitch', 0):.0f}"; np.savez(f"{f}.npz", v=m.vertices, t=m.faces, L=L)
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(HERE / "seen_blender.py"), "--", f"{f}.npz", f"{f}.json"], capture_output=True, creationflags=0x4000)
    out = json.loads(pathlib.Path(f"{f}.json").read_text())
    return dict(pose=pose, note="azimuth 0 = front, 90 = outer side, 180 = rear; mm of joint edge (both edges counted)", seen=sorted(out, reverse=True))


def pmap(f, J):
    with ProcessPoolExecutor(5, initializer=low) as ex: return list(ex.map(f, J))


if __name__ == "__main__":
    a = sys.argv[1]; low()
    if a == "ways":
        J = []
        for pose in ({}, dict(ankle_pitch=-18.), dict(ankle_pitch=18.)):
            for wo in (DISCS + SHELLS + SHOE, DISCS + SHELLS, DISCS):
                J += [(pose, wo, "ankle_ring_out", (1, 0, 0), "pair"), (pose, wo, "ankle_ring_inn", (-1, 0, 0), "pair")]
            J += [(pose, wo, n, (k, 0, 0), "pair") for wo in (SHELLS, []) for n, k in (("ankle_disc_out", 1), ("ankle_disc_in", -1))]
        for r in (-9., 0., 9.):                                  # shoe stays on, only the instep plate is off
            J += [(dict(ankle_roll=r, ankle_pitch=p), DISCS + SHELLS + ["instep_plate"], n, (k, 0, 0), "pair") for p in (0., 18.) for n, k in (("ankle_ring_out", 1), ("ankle_ring_inn", -1))]
        R = pmap(way, J)
        for r in R: print(r["part"], r["pose"], "off:", r["off"], "instep off" if r["instep_off"] else "", r["blocked"] or "free")
    if a == "gaps":
        W = {}
        for o in pmap(gap, [dict(ankle_pitch=float(p), ankle_roll=float(r)) for p in (-18, -9, 0, 9, 18) for r in (-9, 0, 9)]):
            for k, v in o.items():
                if k not in W or v[0] < W[k][0] or v[1] > W[k][1]: W[k] = v
        R = dict(sorted(W.items(), key=lambda q: q[1][0])); [print(k, v) for k, v in R.items()]
    if a == "hold": R = pmap(hold, [(n, d) for n in ("ankle_ring_inn", "ankle_ring_out") for d in (True, False)]); [print(r) for r in R]
    if a == "walls": R = dict(pmap(walls, ["ankle_ring_inn", "ankle_ring_out", "ankle_column"])); [print(k, v) for k, v in R.items()]
    if a == "seen": R = pmap(seen, [("", {}), ("", dict(ankle_pitch=18.)), ("", dict(ankle_pitch=-18.))]); [print(r["pose"], len(r["seen"]), r["seen"][:12]) for r in R]
    (HERE / f"checks/{a}.json").write_text(json.dumps(R, indent=1), encoding="utf-8")

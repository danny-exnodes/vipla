"""Tests of the saved files stl/ against the rest of the lower body (../../leg-snap/build/out/stl, old one-piece ankle_column; the merged set is tested in ../../lower-body/build). Results in checks/<name>.json
    "$VIPLA_PY" check.py overlaps | order | gaps | hold | pry"""
import os, sys, json, pathlib, itertools, heapq
sys.dont_write_bytecode = True
FINAL = pathlib.Path(__file__).resolve().parent
os.environ.setdefault("LSB_CACHE", "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/shin-final/cache")
sys.path[:0] = [str(FINAL), str(FINAL.parent / "fit")]
from common import *
from depth import LEG, KIN, body
import sim, pegs
from concurrent.futures import ProcessPoolExecutor
R_ = json.loads((FINAL / "parts.json").read_text(encoding="utf-8"))
NEW = [p["name"] for p in R_["parts"]]
ARM = ["shin_half_out", "shin_half_inn", "collar_half_out", "collar_half_inn", "shin_front_plate", "calf_strip", "calf_spear", "shin_crest"]
SHIN = ("shin", "servo_ankle_upper", "servo_ankle_lower")
W = np.asarray(F_shin)
where = lambda n: "shin" if n in NEW else body(n)
_c = {}


def get(n):
    if n not in _c: _c[n] = man(trimesh.load((FINAL / "stl" if n in NEW else STL) / f"{n}.stl", process=False)).transform(I[:3])
    return _c[n]


ALL = [n for n in LEG if n not in R_["removed"] and n not in NEW] + NEW


def scene(q={}, names=None):
    T_ = sim.Mechanism(KIN).pose(**q)[0]; o = {}
    for n in names or ALL:
        g, b = get(n), where(n)
        if b not in SHIN: g = g.transform((I @ np.linalg.inv(T_["shin"]) @ T_[b] @ W)[:3])
        o[n] = g
    return o


def flexed(n, g):
    """Part with its split pegs bent."""
    for q in R_["split_pegs"]:
        if q["part"] != n: continue
        L_ = I[:3, :3]; g = g - pegs.flex(g, L_ @ q["p"] + I[:3, 3], L_ @ q["d"], L_ @ q["side"], q["root"], q["L"], q["end"], q["reach"], q["bend"])
    return g


def low():
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def pmap(f, J, n=5):
    with ProcessPoolExecutor(n, initializer=low) as ex: yield from ex.map(f, J)


def save(n, r): (FINAL / "checks").mkdir(exist_ok=True); (FINAL / f"checks/{n}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")


def overlaps():
    G = scene(); r = []
    for a in NEW:
        for b in ALL:
            if a != b and (b not in NEW or a < b):
                v = ov(G[a], G[b])
                if v > .001: r.append([a, b, round(v, 4)])
    return r


# ---- mounting: every step is tested as the way out, against everything that is mounted before it
BENCH = "bench"
DOWN = dict(ankle_pitch=-18.)
ORDER = [("collar half pushed on the button hole of the outer shin half (bench)", ["collar_half_out"], (-1, 0, 0), {}, ["shin_half_out"]),
         ("collar half pushed on the button hole of the inner shin half (bench)", ["collar_half_inn"], (1, 0, 0), {}, ["shin_half_inn"]),
         ("outer shin half with its collar half from the side; toe 18 deg down", ["shin_half_out", "collar_half_out"], (1, 0, 0), DOWN, None),
         ("inner shin half with its collar half from the side; toe 18 deg down", ["shin_half_inn", "collar_half_inn"], (-1, 0, 0), DOWN, None),
         ("front plate from the front", ["shin_front_plate"], (0, 1, 0), DOWN, None),
         ("calf strip from behind", ["calf_strip"], (0, -1, 0), DOWN, None),
         ("spear from behind, over the tongue of the strip", ["calf_spear"], (0, -1, 0), DOWN, None),
         ("Y crest from the front, over the upper edge of the plate", ["shin_crest"], (0, 1, 0), DOWN, None)]


def step(a):
    i, knee = a; what, parts, d, pose, only = ORDER[i]; pose = {**pose, **(dict(knee=knee) if knee else {})}
    on = only if only is not None else [n for n in ALL if n not in ARM] + [n for s in ORDER[2:i] for n in s[1]]
    if only is not None: pose = {}
    G = scene(pose, on + parts); worst, pairs = (0., None, None, 0), {}
    hooks = [n for n in parts if any(q["part"] == n for q in R_["split_pegs"])]
    M = {n: flexed(n, G[n]) for n in parts}; v = np.array(d, float)
    for s in np.r_[np.arange(.1, 16, .2), np.arange(16, 70, .5)]:
        for n in parts:
            g = M[n].translate((v * s).tolist())
            for m in on:
                x = ov(g, G[m])
                if x > pairs.get((n, m), .02): pairs[n, m] = round(x, 3)
                if x > worst[0]: worst = (round(x, 3), n, m, round(float(s), 1))
    hold = max(((round(ov(G[n].translate((v * s).tolist()), G[m]), 3), n, m, round(float(s), 1)) for n in parts for m in on for s in (.2, .4, .6, .8, 1.)), key=lambda q: q[0])
    D = W[:3, :3] @ v
    return dict(group="F shin armour", step=what, parts=parts, way_out_world=D.round(4).tolist(), pose_deg=pose, worst_overlap_mm3=worst[0], between=list(worst[1:3]) if worst[0] else None, at_mm=worst[3] if worst[0] else None, ok=worst[0] < .05, contacts=[[*k, x] for k, x in pairs.items()],
                snap=[dict(part=q["part"], hook=q["hook"], bend_mm=q["bend"], strain_percent=q["strain"], free_length_mm=q["free_length_mm"]) for q in R_["split_pegs"] if q["part"] in parts], hooks_hold=dict(hooks=hooks, stops=list(hold), ok=hold[0] > .02) if hooks else None, against=on)


def cups_step(a):
    """Cups, plugs, post on the shin frame before the knee block goes on (as in lower-body/build, but without the white shell)."""
    n, d = a; K = np.asarray(__import__("frame_upper").Fk); v = I[:3, :3] @ K[:3, :3] @ np.array(d, float); v /= np.linalg.norm(v)
    seq = ["cup_liner_out", "cup_liner_inn", "cup_plug_out", "cup_plug_in", "knee_post_frame", "knee_post_insert"]
    on = [m for m in ALL if where(m) in SHIN + ("horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower") and m not in ARM + seq] + seq[:seq.index(n)]
    G = scene({}, on + [n]); g0 = G[n]; w = (0., None, 0)
    u = json.loads((RD / "leg-snap/build/out/snap-lower.json").read_text(encoding="utf-8"))["hooks"].get(n, []) if "liner" not in n else []
    if u:
        f = np.load(RD / "leg-snap/build/out/snap-flex.npz"); g0 = g0 - mf.Manifold(mf.Mesh(f[n + "|v"], f[n + "|t"].astype(np.uint32))).transform(I[:3])
    for s in np.arange(.2, 45, .2):
        for m in on:
            x = ov(g0.translate((v * s).tolist()), G[m])
            if x > w[0]: w = (round(x, 3), m, round(float(s), 1))
    return dict(group="S shin", step=n + " on the open shin frame", parts=[n], way_out_world=(W[:3, :3] @ v).round(4).tolist(), pose_deg={}, worst_overlap_mm3=w[0], between=[n, w[1]] if w[0] else None, at_mm=w[2] if w[0] else None, ok=w[0] < .05, snap=[dict(part=n, **h) for h in u], against=on)


def gaps(q):
    G = scene(q); o = {}
    for a in NEW:
        for n in ALL:
            if where(n) in SHIN: continue
            d = get(a).min_gap(G[n], .7)
            if d < .7: o[f"{a} x {n}"] = (round(d, 3), round(ov(get(a), G[n]), 3), q)
    return o


TOL, STEP, TURN, FAR = .03, .05, .25, 3.0


def hold(a):
    """Best-first search over all shifts (0.05 mm) and turns (0.25 deg), hooks as printed; ends when nothing new can be reached."""
    names, without, cap = a
    G = scene({}, [n for n in ALL if n not in without]); me = mf.Manifold.batch_boolean([G[n] for n in names], mf.OpType.Add)
    bb = np.array(me.bounding_box()); lo, hi = bb[:3] - 4, bb[3:] + 4; room = box(lo, hi)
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
    mv = [tuple(s * (j == i) for j in range(6)) for i in range(6) for s in (-1, 1)]
    seen, heap, n, best, by, deg = {(0,) * 6}, [(0.0, (0,) * 6)], 0, 0.0, {}, 0
    r = dict(parts=names, without=without, out=False)
    while heap and n < cap:
        _, k = heapq.heappop(heap)
        for m in mv:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen: continue
            seen.add(q); n += 1; s = free(q)
            if s: by[s] = by.get(s, 0) + 1; continue
            far = float(np.linalg.norm(q[:3])) * STEP; best = max(best, far); deg = max(deg, *map(abs, q[3:]))
            if far >= FAR: return {**r, "out": True, "way_mm": (np.array(q[:3]) * STEP).round(2).tolist(), "deg": (np.array(q[3:]) * TURN).tolist(), "positions": n}
            heapq.heappush(heap, (-far, q))
    return {**r, "all_ways_tried": not heap, "largest_shift_mm": round(best, 2), "largest_turn_deg": deg * TURN, "positions": n, "stopped_by": sorted(by, key=by.get, reverse=True)[:5]}


if __name__ == "__main__":
    a = sys.argv[1]; low()
    if a == "overlaps": r = overlaps(); print(r); save(a, r)
    if a == "order":
        r = []; CU = [("cup_liner_out", (0, .6, 1)), ("cup_liner_inn", (0, .6, 1)), ("cup_plug_out", (1, 0, 0)), ("cup_plug_in", (-1, 0, 0)), ("knee_post_frame", (0, .4, 1)), ("knee_post_insert", (0, -.7507, .6607))]
        A = list(pmap(cups_step, CU)); B = list(pmap(step, [(i, 0.) for i in range(8)] + [(i, 45.) for i in range(2, 8)]))
        for q in A + B: print("ok  " if q["ok"] else "SNAG", q["step"], q["pose_deg"], q["worst_overlap_mm3"], q["between"], (q.get("hooks_hold") or {}).get("stops"), flush=True)
        save(a, dict(on=A + B[:8], again_with_knee_45=B[8:]))
    if a == "gaps":
        J = [dict(ankle_pitch=float(p), ankle_roll=float(r), knee=float(k)) for k in (0, 45, 90) for p in (-18, -9, 0, 9, 18) for r in (-9, 0, 9)] + [dict(knee=float(k)) for k in (15, 30, 60, 75)]; w = {}
        for o in pmap(gaps, J):
            for k, v in o.items():
                if k not in w or v[0] < w[k][0]: w[k] = v
        w = dict(sorted(w.items(), key=lambda q: q[1][0])); save(a, w); [print(k, v) for k, v in list(w.items())[:14]]
    if a == "hold":
        cap = int(sys.argv[2]) if len(sys.argv) > 2 else 60000
        J = [(["calf_spear"], []), (["shin_crest"], []), (["cup_liner_out"], []), (["cup_liner_inn"], []), (["shin_front_plate"], []), (["calf_strip"], []), (["collar_half_out"], []), (["collar_half_inn"], []), (["shin_half_out", "collar_half_out"], []), (["shin_half_inn", "collar_half_inn"], [])]; r = []
        for q in pmap(hold, [(*j, cap) for j in J]): print(q, flush=True); r.append(q); save(a, r)

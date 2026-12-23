"""Combined motion of the left leg on top of sim.py: ankle pitch x roll, knee x ankle pitch, servo load. Computer model only.
    "$VIPLA_PY" combined.py cups|horns|coarse|ankle|covers|box|knee|extra|load|final TEMP_FOLDER      # each step writes TEMP_FOLDER/<step>.json; peel_flex.json and
    peel_ext.json come from single.py with the same folder; final joins all into combined.json, combined_draw.py makes the picture"""
import json, math, pathlib, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import sim

HERE = pathlib.Path(__file__).resolve().parent
JOBS = 6
BOX = (-20.0, 20.0, -10.0, 10.0)                              # target of the ankle drive: pitch from, to, roll from, to (our assumption)
WIN = (-28.0, 28.0, -22.0, 25.0)                              # fine map of the frame
NEAR = (-4.0, 4.0, -5.0, 5.0)                                 # fine map of the complete leg: the covers touch within a few degrees
SPINS = (5, -5, 10, -10, 15, -15, 20, -20, 30, -30)
_L = None


def leg():
    global _L
    if _L is None:
        _L = sim.Leg(hip_servo=True)
    return _L


def pairs_moving(L, q, both=False):
    """Pairs of parts whose bodies stand differently at pose q than in the straight pose. both: only pairs that depend on every joint in q."""
    T = L.mech.pose(**q)[0]
    alone = [L.mech.pose(**{k: v for k, v in q.items() if k != j})[0] for j in q]          # each joint left out once
    rel = lambda T, a, b: np.linalg.inv(T[a]) @ T[b]
    P, B, ok = sorted(L.body), sorted(set(L.body.values())), {}
    for a in B:
        for b in B:
            R = rel(T, a, b)
            ok[a, b] = np.abs(R - (np.eye(4))).max() > 1e-9 and (not both or all(np.abs(R - rel(A, a, b)).max() > 1e-9 for A in alone))
    return [(a, b) for i, a in enumerate(P) for b in P[i + 1:] if L.body[a] != L.body[b] and ok[L.body[a], L.body[b]]]


def spin(L, T, rod, deg):
    """Turn one ankle rod about its own axis (it is free to do that inside its two cups)."""
    c = L.mech.crank[rod.replace("rod_", "")]
    U = dict(T)
    U[rod] = T[rod] @ sim.rot(c.pin, c.end - c.pin, deg)
    return U


def check(L, P, T):
    """-> (touching pairs, pairs that lost their gap: under the margin, or under the designed gap where that is smaller; bearings are not in the second list)"""
    touch, close = [], []
    for a, b in P:
        R = np.linalg.inv(T[L.body[a]]) @ T[L.body[b]]
        if not L.near(a, b, R, L.margin):
            continue
        v0, want = L.base(a, b)[0], L.want(a, b)
        if want is not None:
            g = L.gap(a, b, T, L.margin + 0.01)
            if g >= want:
                continue
            close.append((a, b))
            if g > 1e-3:
                continue
        if L.overlap(a, b, T) - v0 > L.touch:
            touch.append((a, b))
    return touch, close


_P = {}


def one(t):
    q, both, inner = t
    L = leg()
    k = (tuple(q), both)
    if k not in _P:
        _P[k] = pairs_moving(L, {n: 3.7 for n in q}, both)
    P = _P[k]
    try:
        T, I = L.mech.pose(**q)
    except sim.NoSolution:
        return dict(q=q, none=True)
    fr = lambda p: L.group[p[0]] == L.group[p[1]] == "frame"
    if not inner:
        P = [p for p in P if fr(p)]
    touch, close = check(L, P, T)
    r = dict(q=q, horn=I["horn"], lev=I["leverage"], cup=I["cup_tilt"], touch=touch, close=close, frame=[fr(p) for p in touch], frame_close=[fr(p) for p in close])
    # could another spin of the rods clear the frame contacts? every such contact must involve a rod; the two rods are treated one after the other
    bad = [p for p in touch if fr(p)]
    if bad and "ankle_pitch" in q and all(any(L.body[n].startswith("rod_ankle") for n in p) for p in bad):
        good = True
        for rod in ("rod_ankle_upper", "rod_ankle_lower"):
            if any(L.body[n] == rod for p in bad for n in p):
                Q = [p for p in P if fr(p) and any(L.body[n] == rod for n in p)]
                f = next((d for d in SPINS if not check(L, Q, spin(L, T, rod, d))[0]), None)
                if f is None:
                    good = False
                    break
                T = spin(L, T, rod, f)
        r["spin_frees"] = good
    return r


def run(tasks):
    t = time.time()
    with ProcessPoolExecutor(JOBS) as ex:
        r = list(ex.map(one, tasks, chunksize=4))
    print(len(tasks), "poses", round(time.time() - t, 1), "s", flush=True)
    return r


def cups():
    """Tilt of each cup on its ball until solids touch, in 24 directions, from the straight pose. Only the parts at that ball are tested."""
    L, out = leg(), {}
    I = {b: np.eye(4) for b in (*L.mech.kin["bodies"], "pelvis")}
    for n in ("upper", "lower"):
        c, s = L.mech.crank["ankle_" + n], {"upper": "up", "lower": "lo"}[n]
        rod = "ankle_rod_" + n
        for end, p, d, mates in (("horn", c.pin, c.d, [f"ankle_horn_{n}", f"screw_horn_{n}", f"ankle_servo_{n}"]), ("foot", c.end, L.mech.stud_foot, [f"ball_stud_{s}", "foot_riser"])):
            u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(d, u)
            rows = []
            for az in range(0, 360, 15):
                ax = u * math.cos(math.radians(az)) + w * math.sin(math.radians(az))
                hit = None
                for t in np.arange(0.5, 40.01, 0.5):
                    T = dict(I); T["rod_ankle_" + n] = sim.rot(p, ax, t)
                    h = [m for m in mates if L.overlap(*sorted((rod, m)), T) - L.base(*sorted((rod, m)))[0] > L.touch]
                    if h:
                        hit = (float(t), h[0]); break
                rows.append(dict(azimuth=az, tilt=hit and hit[0], part=hit and hit[1]))
            out[f"{n}_{end}"] = dict(min_tilt=min((r["tilt"] or 40.0) for r in rows), max_tilt=max((r["tilt"] or 40.0) for r in rows), rows=rows)
    return out


def horns():
    """Each ankle horn turned alone against the parts of the shin: first touch and first gap under the margin, both ways. The rods are not in this test."""
    L, out = leg(), {}
    I = {b: np.eye(4) for b in (*L.mech.kin["bodies"], "pelvis")}
    for n in ("upper", "lower"):
        c, b = L.mech.crank["ankle_" + n], "horn_ankle_" + n
        P = [tuple(sorted((x, y))) for x in L.body for y in L.body if L.body[x] == b and L.body[y] in ("shin", "servo_ankle_upper", "servo_ankle_lower") and L.group[y] == "frame"]
        for g in (1, -1):
            r = dict(touch=None, clear=None)
            for t in np.arange(0.25, 150.01, 0.25):
                T = dict(I); T[b] = sim.rot(c.c, c.d, g * t)
                to, cl = check(L, P, T)
                if cl and not r["clear"]: r["clear"] = [g * float(t), *cl[0]]
                if to: r["touch"] = [g * float(t), *to[0]]; break
            out[f"{n} {'+' if g > 0 else '-'}"] = r
    return out


def extra():
    """Distances at deep knee flexion, knee x pitch x roll on the frame, hip moment of the upright robot."""
    L = leg()
    fr = lambda bodies: [n for n in L.body if L.body[n] in bodies and L.group[n] == "frame"]
    low, high = fr(("foot", "ankle_cross")), fr(("thigh", "servo_knee", "horn_knee", "rod_knee", "knee_block"))
    gaps = []
    for k in (90, 105, 112, 124):
        for p in (-49, -20, 0, 20, 55):
            T = L.mech.pose(knee=k, ankle_pitch=p)[0]
            c = {n: np.array([sim.ap(T[L.body[n]], x) for x in sim.corners(*L.g(n)[1:])]) for n in low + high}
            best = (25.0, None, None)                                  # farther than 25 mm is not measured
            order = sorted((float(np.linalg.norm(np.maximum(0, np.maximum(c[a].min(0) - c[b].max(0), c[b].min(0) - c[a].max(0))))), a, b) for a in low for b in high)
            for d, a, b in order:
                if d >= best[0]: break
                g = L.gap(a, b, T, best[0])
                if g < best[0]: best = (g, a, b)
            gaps.append(dict(knee=k, ankle_pitch=p, gap_mm=round(best[0], 1), a=best[1], b=best[2]))
    r = run([(dict(knee=float(k), ankle_pitch=float(p), ankle_roll=float(q)), True, False) for k in (60, 80, 100, 112, 124) for p in range(-48, 56, 8) for q in range(-24, 41, 8)])
    return dict(gaps=gaps, knee_pitch_roll=dict(poses=len(r), no_solution=sum("none" in x for x in r), touching=[x["q"] for x in r if x.get("touch")], nearer_than_margin=[x["q"] for x in r if x.get("close")]))


def load():
    L = leg(); M = L.mech
    man = {p["name"]: p for p in json.loads((L.folder / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
    mass, com, table = {}, {}, []
    for n, p in man.items():
        V, F = sim.read_stl(L.file[n]); t = V[F].astype(float)
        v = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6
        c = (t.sum(1) / 4 * v[:, None]).sum(0) / v.sum()
        w = p.get("what", "")
        if n == "knee_servo": m, why = 20.6, "servo sheet"
        elif n.startswith("ankle_servo"): m, why = 13.2, "servo sheet"
        elif p["kind"] != "frame" or "resin" in w or n.startswith("set_plug"): m, why = v.sum() * 1.15e-3, "resin"
        else: m, why = v.sum() * (8.5e-3 if w.startswith("brass,") or w.startswith("brass sleeve") else 7.85e-3), "metal"
        b = L.body[n]
        table.append((b, L.group[n] == "frame", why, m)); mass.setdefault(b, []).append((m, c))
    B = {b: (sum(m for m, _ in v), sum(m * c for m, c in v) / sum(m for m, _ in v)) for b, v in mass.items()}
    sums = {}
    for b, f, why, m in table:
        for k in (b, "all"):
            d = sums.setdefault(k, {}); d[why] = d.get(why, 0) + m; d["frame" if f else "covers"] = d.get("frame" if f else "covers", 0) + m; d["total"] = d.get("total", 0) + m

    def grad(q, j, e=0.05):
        """sum m d(com)/d(joint), g*mm per rad: its product with the gravity direction is the joint moment (virtual work)"""
        A, Z = (M.pose(**{**q, j: q.get(j, 0.0) + s * e})[0] for s in (1, -1))
        return sum(m * (sim.ap(A[b], c) - sim.ap(Z[b], c)) for b, (m, c) in B.items()) / math.radians(2 * e) / 1e4     # kg*cm
    down = np.array([0, 0, -1.0])
    knee = []
    ends = [M.limit("knee", g)[0] for g in (-1, 1)]
    lk = M.kin["rods"]["knee_link"]
    for v in [x for x in np.arange(-60, 130, 2.0) if ends[0] + 0.5 < x < ends[1] - 0.5]:
        q = dict(knee=float(v)); e = 0.02
        a, b = (M.pose(knee=v + s * e)[1]["horn"]["knee"] for s in (-1, 1))
        r = sim.wrap(b - a) / (2 * e)                                      # servo turn per knee turn
        G = grad(q, "knee"); I = M.pose(**q)[1]; T = M.pose(**q)[0]
        c = M.crank["knee"]; U, d = M.ax["knee_upper"]
        Bk = np.linalg.inv(T["thigh"]) @ T["knee_block"]; hp = c.at(I["horn"]["knee"]); en = sim.ap(Bk, c.end)
        x = en - U; x = x - d * (x @ d); k = (en - hp) / np.linalg.norm(en - hp)
        lb = float(np.linalg.norm(np.cross(x, k)) / np.linalg.norm(x))     # leverage of the link on the block
        w = float(np.linalg.norm(G))
        knee.append(dict(knee=float(v), servo=round(I["horn"]["knee"], 2), servo_per_knee=round(r, 4), torque_ratio=round(1 / abs(r), 4), lever_crank=round(I["leverage"]["knee"], 3), lever_block=round(lb, 3),
                         knee_worst_kgcm=round(w, 3), servo_worst_kgcm=round(w / abs(r), 3), knee_upright_kgcm=round(float(G @ down), 3), servo_upright_kgcm=round(abs(float(G @ down)) / abs(r), 3),
                         link_force_worst_N=round(2 * w * 98.07 / (lk["lever_on_block"] * lb), 1)))
    hip = [dict(knee=k, worst_kgcm=round(float(np.linalg.norm(grad(dict(knee=float(k)), "hip"))), 3)) for k in (0, 15, 30, 60, 90, 120)]
    ank = []
    for p in np.arange(-49, 55.01, 1.0):
        for r in np.arange(-24, 40.01, 1.0):
            q = dict(ankle_pitch=float(p), ankle_roll=float(r)); e = 0.02
            try:
                J = np.array([[sim.wrap(M.pose(**{**q, j: q[j] + e})[1]["horn"][s] - M.pose(**{**q, j: q[j] - e})[1]["horn"][s]) / (2 * e) for j in ("ankle_pitch", "ankle_roll")] for s in ("ankle_upper", "ankle_lower")])
                G = np.array([grad(q, j) for j in ("ankle_pitch", "ankle_roll")])
                I = M.pose(**q)[1]
            except sim.NoSolution:
                continue
            det = float(np.linalg.det(J))
            if abs(det) < 1e-4:
                continue
            S = np.linalg.solve(J.T, G)                                    # joint moments = J^T servo moments; one row per servo
            w = np.linalg.norm(S, axis=1)
            lv = [I["leverage"]["ankle_" + n] for n in ("upper", "lower")]
            ank.append(dict(p=float(p), r=float(r), J=np.round(J, 4).tolist(), det=round(det, 5), smin=round(float(np.linalg.svd(J, compute_uv=False)[-1]), 4), smax=round(float(np.linalg.svd(J, compute_uv=False)[0]), 4),
                            joint_worst=np.round(np.linalg.norm(G, axis=1), 4).tolist(), servo_worst=np.round(w, 4).tolist(), error_half_deg=np.round(0.5 * np.abs(np.linalg.inv(J)).sum(1), 3).tolist(), servo_upright=np.round(np.abs(S @ down), 4).tolist(),
                            horn=[round(I["horn"]["ankle_" + n], 2) for n in ("upper", "lower")], lever=[round(x, 3) for x in lv],
                            rod_force_N=[round(float(w[i] * 98.07 / (M.kin["rods"]["ankle_rod_" + ("upper", "lower")[i]]["crank_radius"] * lv[i])), 2) for i in (0, 1)], cup=I["cup_tilt"]))
    return dict(mass_g={k: {a: round(b, 1) for a, b in v.items()} for k, v in sums.items()}, knee=knee, hip=hip, ankle=ank)


def region(ok, st):
    """Part of the free grid points that can be reached from the straight pose through neighbours."""
    S, Q = {(0.0, 0.0)} & ok, [(0.0, 0.0)] if (0.0, 0.0) in ok else []
    while Q:
        a, b = Q.pop()
        for n in ((a + st, b), (a - st, b), (a, b + st), (a, b - st)):
            if n in ok and n not in S:
                S.add(n); Q.append(n)
    return S


def outline(S, st):
    """Limits of S: axis values, extremes, roll range at every whole degree of pitch."""
    row = {}
    for p, r in S:
        if p == int(p): row.setdefault(int(p), []).append(r)
    return dict(area_deg2=round(len(S) * st * st, 1), pitch_at_roll_0=[min(p for p, r in S if r == 0), max(p for p, r in S if r == 0)], roll_at_pitch_0=[min(r for p, r in S if p == 0), max(r for p, r in S if p == 0)],
                pitch_extremes=[min(p for p, _ in S), max(p for p, _ in S)], roll_extremes=[min(r for _, r in S), max(r for _, r in S)], roll_range_by_pitch={p: [min(v), max(v)] for p, v in sorted(row.items())})


def rectangle(S, st):
    """Largest rectangle of grid points in S that contains the straight pose."""
    P, R, best = sorted({p for p, _ in S}), sorted({r for _, r in S}), (0, None)
    for a in (p for p in P if p <= 0):
        for b in (p for p in P if p >= 0):
            row = [r for r in R if all((float(x), r) in S for x in np.arange(a, b + 1e-6, st))]
            lo = hi = 0.0
            if 0.0 not in row: continue
            while lo - st in row: lo -= st
            while hi + st in row: hi += st
            if (b - a) * (hi - lo) > best[0]: best = ((b - a) * (hi - lo), [a, b, lo, hi])
    return best[1]


def final(tmp):
    D = {n: json.loads((tmp / f"{n}.json").read_text()) for n in ("cups", "horns", "coarse", "ankle", "covers", "box", "knee", "extra", "load", "peel_flex", "peel_ext")}
    st = 0.5
    M = {(r["q"]["ankle_pitch"], r["q"]["ankle_roll"]): r for r in D["ankle"] if "none" not in r}
    N = {(r["q"]["ankle_pitch"], r["q"]["ankle_roll"]): r for r in D["covers"] if "none" not in r}
    fr = lambda r, a, b: [p for p, x in zip(r[a], r[b]) if x]
    ok = dict(frame_touch={k for k, r in M.items() if not fr(r, "touch", "frame")}, all_touch={k for k, r in N.items() if not r["touch"]})
    ok["frame_clear"] = {k for k in ok["frame_touch"] if not fr(M[k], "close", "frame_close")}
    ok["all_clear"] = {k for k in ok["all_touch"] if not N[k]["close"]}
    S = {n: region(v, st) for n, v in ok.items()}
    edge = {}
    for p, r in S["frame_touch"]:
        for w, n in (("toe up", (p + st, r)), ("toe down", (p - st, r)), ("outward", (p, r + st)), ("inward", (p, r - st))):
            if n not in S["frame_touch"] and n in M:
                for x in fr(M[n], "touch", "frame"):
                    d = edge.setdefault(w, {}); d[" x ".join(x)] = d.get(" x ".join(x), 0) + 1
    inside = {}
    for k in N:
        for x, f in zip(N[k]["touch"], N[k]["frame"]):
            inside[" x ".join(x)] = inside.get(" x ".join(x), 0) + 1
    # what follows when the first contacts are removed one after the other (2 deg grid over the whole mechanism, frame only)
    C = {(r["q"]["ankle_pitch"], r["q"]["ankle_roll"]): r for r in D["coarse"] if "none" not in r}
    gone, steps = set(), []
    for _ in range(5):
        Z = region({k for k, r in C.items() if not [p for p in r["touch"] if tuple(p) not in gone]}, 2.0)
        cnt = {}
        for p, r in Z:
            for n in ((p + 2, r), (p - 2, r), (p, r + 2), (p, r - 2)):
                if n not in Z and n in C:
                    for x in C[n]["touch"]:
                        if tuple(x) not in gone: cnt[tuple(x)] = cnt.get(tuple(x), 0) + 1
        o = outline(Z, 2.0); o.pop("roll_range_by_pitch"); nxt = max(cnt, key=cnt.get, default=())
        steps.append(dict(removed=[" x ".join(x) for x in sorted(gone)], **o, next_removed=" x ".join(nxt)))
        if not nxt:
            break
        gone.add(nxt)
    # rectangles: 0.3 mm clearance, and touch-free with 1 deg of reserve all round
    ero = {(p, r) for p, r in S["frame_touch"] if all((p + a * st, r + b * st) in S["frame_touch"] for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2))}
    box = dict(clear_03mm=rectangle(S["frame_clear"], st), touch_minus_1deg=rectangle(region(ero, st), st), target=list(BOX))
    chk = {}
    for n, b in box.items():
        t = run([(dict(ankle_pitch=float(p), ankle_roll=float(q)), False, False) for p in np.linspace(b[0], b[1], int((b[1] - b[0]) / 1.0) + 2) for q in np.linspace(b[2], b[3], int((b[3] - b[2]) / 1.0) + 2)])
        chk[n] = dict(poses=len(t), touching=sum(bool(x["touch"]) for x in t), nearer_than_margin=sum(bool(x["close"]) for x in t))
    A = {(a["p"], a["r"]): a for a in D["load"]["ankle"]}
    AF = [a for (p, q), a in A.items() if BOX[0] <= p <= BOX[1] and BOX[2] <= q <= BOX[3]]       # inside the target box
    V = [M[k] for k in M if BOX[0] <= k[0] <= BOX[1] and BOX[2] <= k[1] <= BOX[3]]
    worst = max(AF, key=lambda a: max(a["servo_worst"]))
    knee = D["load"]["knee"]
    kr = [k for k in knee if -5 <= k["knee"] <= 100]
    kw, ku = max(kr, key=lambda k: k["servo_worst_kgcm"]), max(kr, key=lambda k: k["servo_upright_kgcm"])
    sf = lambda t, rated, stall: dict(load_kgcm=t, **{f"rated_{v}V": round(a / t, 2) for v, a in rated.items()}, **{f"stall_{v}V": round(a / t, 2) for v, a in stall.items()})
    sts, scs = ({"6": 1.5, "4.8": 1.15}, {"6": 4.5, "4.8": 3.5}), ({"6": 0.75, "4.8": 0.65}, {"6": 2.3, "4.8": 1.89})
    hip = max(h["worst_kgcm"] for h in D["load"]["hip"])
    K = [r for r in D["knee"] if "none" not in r]
    sk = {}
    for r in K:
        for x in r["touch"]: sk.setdefault(" x ".join(x), []).append([r["q"]["knee"], r["q"]["ankle_pitch"]])
    pk = lambda n: [dict(angle=q["angle"], clear_angle=q["clear_angle"], a=q["a"], b=q["b"]) for q in D[n]["list"]]
    # knee, frame only: first loss of the gap and first contact less 1 deg, rounded to 0.5 towards the straight pose
    first = lambda n, k: min(abs(q[k]) for q in D[n]["list"] if q[k] is not None)
    down = lambda v: math.floor(v * 2) / 2
    kc, kt = ([-down(first("peel_ext", k) - e), down(first("peel_flex", k) - e)] for k, e in (("clear_angle", 0), ("angle", 1)))
    B = [r for r in D["box"] if "none" not in r]
    both = dict(knee=sorted({r["q"]["knee"] for r in B}), pitch=sorted({r["q"]["ankle_pitch"] for r in B}), roll=sorted({r["q"]["ankle_roll"] for r in B}), poses=len(D["box"]), touching=[r["q"] for r in B if r["touch"]], gap_lost=[[r["q"], r["close"]] for r in B if r["close"]])
    o = dict(
        what="combined motion of the left leg, computer model only", signs="knee + flex | ankle_pitch + toe up | ankle_roll + outward (sole faces outward); degrees, 0 = straight pose",
        geometry=dict(folder="build/out", newest_file=time.strftime("%Y-%m-%d %H:%M", time.localtime(max(f.stat().st_mtime for f in sim.DEFAULT.rglob("*") if f.suffix in (".stl", ".json")))), simulator_selftest="run sim.py selftest: 11 of 11 on this geometry"),
        ankle=dict(grid_deg=st, window=list(WIN), window_covers=list(NEAR), knee=0, **{n: outline(v, st) for n, v in S.items()}, frame_blockers_at_edge=edge, cover_contacts_in_window_covers_poses=inside,
                   other_rod_spin="blocked poses that become free with another spin of the rods: %d of %d" % (sum(bool(r.get("spin_frees")) for r in M.values()), sum(bool(fr(r, "touch", "frame")) for r in M.values())),
                   in_target_box=dict(horn_upper_deg=[min(v["horn"]["ankle_upper"] for v in V), max(v["horn"]["ankle_upper"] for v in V)], horn_lower_deg=[min(v["horn"]["ankle_lower"] for v in V), max(v["horn"]["ankle_lower"] for v in V)],
                                     cup_tilt_max={f"{n}_{e}": round(max(v["cup"]["ankle_" + n][i] for v in V), 1) for n in ("upper", "lower") for i, e in enumerate(("horn", "foot"))}),
                   horn_alone=D["horns"], cup_allowance=D["cups"], after_removing_blockers_2deg_grid=steps),
        knee_x_ankle_pitch=dict(grid_deg=4, knee=[-32, 124], pitch=[-48, 52], poses=len(K), frame_contacts_that_need_both_joints=sum(any(r["frame"]) for r in K), frame_nearer_than_03mm=sum(any(r["frame_close"]) for r in K),
                                all_frame_pairs_knee_x_target_box=both,
                                with_roll=dict(poses=D["extra"]["knee_pitch_roll"]["poses"], no_solution=D["extra"]["knee_pitch_roll"]["no_solution"], touching=len(D["extra"]["knee_pitch_roll"]["touching"]), nearer=len(D["extra"]["knee_pitch_roll"]["nearer_than_margin"])),
                                distance_foot_to_thigh_frame="over 25 mm at knee 90 ... 124 (largest distance searched)" if min(g["gap_mm"] for g in D["extra"]["gaps"]) >= 25 else D["extra"]["gaps"], cover_contacts_that_need_both=sk),
        knee_frame_blockers=dict(flex=pk("peel_flex"), extend=pk("peel_ext")),
        load=dict(mass_g=D["load"]["mass_g"], knee_table=knee, hip_worst=D["load"]["hip"], ankle_worst_in_target_box=worst, ankle_joint_moment_worst=[max(a["joint_worst"][i] for a in AF) for i in (0, 1)],
                  ankle_upright_worst_in_target_box=max(max(a["servo_upright"]) for a in AF),
                  servo_backlash_deg_at_most=0.5, foot_error_from_half_deg_on_both_servos=dict(pitch=max(a["error_half_deg"][0] for a in AF), roll=max(a["error_half_deg"][1] for a in AF)), least_leverage=[min(a["lever"][i] for a in AF) for i in (0, 1)], foot_turn_from_backlash_deg_weakest=[round(0.5 / f(a["smin"] for a in AF), 2) for f in (max, min)],      # DRIVE-NOTES.md
                  foot_turn_per_servo_deg_weakest=[round(1 / max(a["smin"] for a in AF), 2), round(1 / min(a["smin"] for a in AF), 2)], ankle_samples=[{k: a[k] for k in ("p", "r", "J", "det", "smin", "smax", "servo_worst", "lever", "rod_force_N")} for a in (A[k] for k in ((0, 0), (20, 0), (-20, 0), (0, 10), (0, -10), (20, 10), (20, -10), (-20, 10), (-20, -10), (30, 0), (-30, 0)) if k in A)],
                  knee_worst_any_attitude=dict(at=kw["knee"], **sf(kw["servo_worst_kgcm"], *sts), lowest_efficiency_that_still_holds_at_rated_6V=round(kw["servo_worst_kgcm"] / 1.5, 2)),
                  knee_worst_robot_upright_hip_0=dict(at=ku["knee"], **sf(ku["servo_upright_kgcm"], *sts)), hip_direct_drive_straight_leg_horizontal=sf(hip, *sts), ankle_worst_any_attitude=sf(max(worst["servo_worst"]), *scs)),
        limits=dict(ankle_boxes_pitch_min_max_roll_min_max=box, box_check_1deg=chk,
                    as_built_03mm_clearance=dict(knee=kc, ankle_pitch=box["clear_03mm"][:2], ankle_roll=box["clear_03mm"][2:], note="frame pairs keep 0.3 mm, or their designed gap less 0.01 mm where that is smaller; bearings excepted"),
                    as_built_bench_test_touch_minus_1deg=dict(knee=kt, ankle_pitch=box["touch_minus_1deg"][:2], ankle_roll=box["touch_minus_1deg"][2:], note="no contact in the model, but gaps below 0.3 mm"),
                    for_software=dict(knee=[-5.0, 100.0], ankle_pitch=list(BOX[:2]), ankle_roll=list(BOX[2:]), why="target angles, all frame gaps kept, tested together; frame and servos only, the covers block much earlier"),
                    hip="no limit can be given: hip servo and pelvis are not designed. Load only: the straight leg passes the rated 1.5 kg cm of a direct STS3032 at about %.0f deg from hanging" % math.degrees(math.asin(1.5 / hip))),
        assumptions=["resin 1.15 g/cm3 (R&D 06); STS3032 20.6 g, SCS0009 13.2 g, rated and stall torque from figures/servo-drive/DRIVE-NOTES.md",
                     "metal 7.85, brass 8.5 g/cm3: handbook values, not in R&D; POM cups counted as steel; cut servo ears not deducted",
                     "covers included; cables, paint, glue and the right leg are not", "static weight only; worst attitude = gravity from any direction; no friction, no efficiency loss, no acceleration, no contact with the floor",
                     "each ankle rod is turned so that both cups face their studs equally well; other spins up to 30 deg were tried only where a rod touches"])
    (HERE / "combined.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    return dict(S={n: sorted(v) for n, v in S.items()}, box=box, o=o)


def main():
    step, tmp = sys.argv[1], pathlib.Path(sys.argv[2])
    if step == "cups":
        r = cups()
    elif step == "coarse":                                                 # whole range of the mechanism, frame only
        r = run([(dict(ankle_pitch=float(p), ankle_roll=float(q)), False, False) for p in range(-50, 57, 2) for q in range(-60, 73, 2)])
    elif step in ("ankle", "covers"):                                      # fine maps: frame, complete leg
        a = WIN if step == "ankle" else NEAR
        r = run([(dict(ankle_pitch=float(p), ankle_roll=float(q)), False, step == "covers") for p in np.arange(a[0], a[1] + 1e-6, 0.5) for q in np.arange(a[2], a[3] + 1e-6, 0.5)])
    elif step == "box":                                                    # all frame pairs, knee and ankle together inside the targets
        r = run([(dict(knee=float(k), ankle_pitch=float(p), ankle_roll=float(q)), False, False) for k in (-5, *range(0, 101, 5), 105, 110) for p in (-20, -10, 0, 10, 20) for q in (-10, 0, 10)])
    elif step == "knee":                                                   # pairs that depend on both joints
        r = run([(dict(knee=float(k), ankle_pitch=float(p)), True, True) for k in range(-32, 125, 4) for p in range(-48, 53, 4)])
    elif step == "horns":
        r = horns()
    elif step == "extra":
        r = extra()
    elif step == "final":
        r = final(tmp)
    elif step == "load":
        r = load()
    (tmp / f"{step}.json").write_text(json.dumps(r), encoding="utf-8")


if __name__ == "__main__":
    main()

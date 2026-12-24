"""runs.py single|random N|ways|named : my poses against all parts of snapshots/2-armour; 4 processes, results in env/cache/upper-body/motion"""
import sys, time, collections, pickle
from multiprocessing import Pool
from core import *; from sampler import *
import core
W = None
def init():
    global W
    low_priority(); W = World()
def add_stand():
    """the stand tube of the manifest is only a stub; the same 10 x 10 section carried on to 300 mm behind"""
    import manifold3d as m3
    m = m3.Manifold.cube((10, 200, 10)).translate((-5, -230, 245)); n = len(PARTS)
    if NAME[-1] == "stand_long": return
    PARTS.append(("stand_long", "pelvis", None, False)); NAME.append("stand_long"); IDX["stand_long"] = n
    k = m.to_mesh(); W.D["stand_long"] = build(np.asarray(k.vert_properties)[:, :3].astype(float)[np.asarray(k.tri_verts)]); W.sol[n] = W.full[n] = m
    D = W.D; body = W.body + ["pelvis"]; W.body = body; W.lo = np.vstack([W.lo, D["stand_long"][1][0]]); W.hi = np.vstack([W.hi, D["stand_long"][2][0]])
    W.I, W.K = np.triu_indices(n + 1, 1); W.bw = [W.btw[body[i], body[k]] for i, k in zip(W.I, W.K)]; W.moving = np.array([len(x) > 0 for x in W.bw]); W.nb = np.array([len(x) for x in W.bw])
def t_single(a):
    j, v = a; q = {j: v}
    m = W.moving & np.array([j in x for x in W.bw]) if j not in t_single.m else t_single.m[j]; t_single.m[j] = m
    try: r, g = W.test(q, m, 0.002), []
    except ValueError as e: return a, [str(e)], [], []
    return a, r, g[:5], broken(q)
t_single.m = {}
def multi():
    if not hasattr(multi, 'm'): multi.m = W.moving & (W.nb > 1) & ~W.legonly      # one joint between them: 'single'; inside one leg: 'leg'
    return multi.m
def t_pose(q):
    r, g = W.test(q, multi(), 1.5, closest=True); return q, r, g
def t_down(a):
    """goes downhill from q for one pair of parts, always inside the rules"""
    n1, n2, q, seed = a; g = np.random.default_rng(seed); i, k = IDX[n1], IDX[n2]; js = sorted(W.btw[W.body[i], W.body[k]])
    def val(q, cut=4.0):
        T = pose(q); d = W.dist(i, k, T, cut); return d if d > 0 else -max(W.volume(i, k, T) - W.restvol(i, k), 0)
    q = dict(q); best = val(q); size = 6.0; bad = 0
    for _ in range(160):
        p = dict(q)
        for j in js:
            if g.random() < .6:
                lo, hi = LIM[j.split(".")[-1]]; p[j] = float(np.clip(p.get(j, 0) + g.normal() * size, lo, hi))
        if broken(p): bad += 1; continue
        v = val(p, max(best, .002))
        if v < best - 1e-9: best, q = v, p; size = min(size * 1.3, 10)
        else: size = max(size * .96, .05)
    return best, n1, n2, {j: round(q.get(j, 0), 3) for j in js}
def t_confirm(a): n1, n2, q = a; return W.confirm(n1, n2, q), n1, n2, q
def t_way(a):
    q0, q1 = a; out = []
    for i in range(21):
        q = {j: q0.get(j, 0) + (q1.get(j, 0) - q0.get(j, 0)) * i / 20 for j in ALLJ}; out.append((broken(q), W.test(q, multi(), 0.002)))
    return out
def t_named(a):
    n, q = a; r, g = W.test(q, multi(), 0.5, closest=True); return n, q, broken(q), r, [x for x in g if W.btw[W.body[IDX[x[1]]], W.body[IDX[x[2]]]].__len__() > 1][:3]
def t_stand(q):
    add_stand(); s = IDX["stand_long"], IDX["stand_tube"], IDX["stand_plug"]; m = W.moving & (np.isin(W.I, s) | np.isin(W.K, s)); r, g = W.test(q, m, 3.0, closest=True); return q, broken(q), r, g[:3]
def LR(**k): return {f"{s}.{j}": v for j, v in k.items() for s in "LR"}
def main():
    what = sys.argv[1]; t0 = time.time(); out = {}
    with Pool(int(os.environ.get('JOBS', 4)), init) as P:
        if what == "single":
            Q = []
            for j in (sys.argv[2:] or [x for x in ALLJ if x[:2] != 'R.']): lo, hi = LIM[j.split(".")[-1]]; Q += [(j, float(v)) for v in range(int(lo), int(hi) + 1)]
            R = []
            for j in dict.fromkeys(x[0] for x in Q):
                part = P.map(t_single, [x for x in Q if x[0] == j], chunksize=6); R += part
                K = {}
                for (jj, v), r, gg, b in part:
                    for c in r: k = tuple(c[:2]) if not isinstance(c, str) else (c, ""); K.setdefault(k, []).append((c[2] if not isinstance(c, str) else 0, v, not b))
                print(j, len(part), "poses:", {k: (max(l), "deg", min(x[1] for x in l), max(x[1] for x in l), "allowed", sum(x[2] for x in l)) for k, l in K.items()} or "no contact", round(time.time() - t0), "s", flush=True)
            by = collections.defaultdict(list)
            for (j, v), r, g, b in R:
                for c in r: by[(j, *c[:2]) if not isinstance(c, str) else (j, c, "")].append((c[2] if not isinstance(c, str) else 0, v, b))
            print(len(Q), "poses, one joint each, 1 degree steps")
            for k, l in by.items(): m = max(l, key=lambda x: x[0]); print(" ", *k, "worst", m[0], "mm3 at", m[1], "| angles", min(x[1] for x in l), "to", max(x[1] for x in l), len(l), "| allowed by the rules:", sum(not x[2] for x in l))
            rb = collections.defaultdict(list)
            for (j, v), r, g, b in R:
                for x in b: rb[j, x].append(v)
            print("angles of one joint alone that the rules forbid:"); [print("  ", *k, min(v), "to", max(v)) for k, v in rb.items() if k[0][:2] != "R."]
        if what == "random":
            n = int(sys.argv[2]); g = np.random.default_rng(2412); Q = [random_pose(g, i % 2 == 1) for i in range(n)]; print(n, "poses made", round(time.time() - t0, 1), "s", flush=True)
            R = P.map(t_pose, Q, chunksize=20); print("tested", round(time.time() - t0, 1), "s", flush=True); pickle.dump(R, open(CACHE + "random.pkl", "wb"))
            by = collections.defaultdict(list); low = collections.defaultdict(list)
            for i, (q, r, gg) in enumerate(R):
                for c in r: by[c[:2]].append((c[2], i))
                for d, a, b in gg: low[a, b].append((d, i))
            print("poses with contact:", sum(bool(x[1]) for x in R), "of", n, "| pushed ones:", sum(bool(x[1]) for x in R[1::2]))
            for k, l in sorted(by.items(), key=lambda t: -max(t[1])[0]): v, i = max(l); print("  ", *k, v, "mm3", len(l), "poses", {j: round(x, 2) for j, x in Q[i].items() if j in core.between(dict((p[0], p[1]) for p in PARTS)[k[0]], dict((p[0], p[1]) for p in PARTS)[k[1]])})
            S = [(a, b, Q[i], 1000 + z) for (a, b), l in low.items() for z, (d, i) in enumerate(sorted(l)[:3])]
            print(len(low), "pairs nearer than 1.5 mm;", len(S), "starts of the downhill search", flush=True)
            S.sort(key=lambda s: s[3]); D = []; lim = time.time() + float(os.environ.get('DOWN', 100))
            for x in P.imap_unordered(t_down, S, chunksize=4):
                D.append(x)
                if time.time() > lim: print("downhill stopped by the clock"); break
            print(len(D), "of", len(S), "searches finished"); D.sort(key=lambda x: x[0]); pickle.dump(D, open(CACHE + "down.pkl", "wb")); print("downhill done", round(time.time() - t0, 1), "s", flush=True)
            hit = {}
            for d in D:
                if d[0] < -0.02: hit.setdefault(d[1:3], d)
            P.terminate(); P2 = Pool(2, init)
            for v, a, b, q in sorted(P2.map(t_confirm, [(a, b, d[3]) for (a, b), d in hit.items()]), key=lambda x: -x[0]): print("  HIT full meshes", v, "mm3", a, b, q)
            seen = set(); print("closest without contact:")
            for d in D:
                if d[1:3] not in seen and -0.02 <= d[0] < .15: seen.add(d[1:3]); print("  ", round(d[0], 3), *d[1:])
        if what == "ways":
            g = np.random.default_rng(77); V = [(random_pose(g, False), random_pose(g, False)) for _ in range(int(sys.argv[2]))]; R = P.map(t_way, V, chunksize=1)
            L = [any(b for b, _ in r) for r in R]; H = [any(c for _, c in r) for r in R]; print(len(V), "ways: leave the rules", sum(L), "| touch", sum(H), "| touch although the rules are kept at every step", sum(h and not l for h, l in zip(H, L)))
            print("steps outside the rules", sum(bool(b) for r in R for b, _ in r), "of", 21 * len(V), "| steps with contact", sum(bool(c) for r in R for _, c in r), "| of those inside the rules", sum(bool(c) and not b for r in R for b, c in r))
            C = collections.Counter(" ".join(x.split()[1:]) if x[:2] in ("L ", "R ") else x for r in R for x in {x for b, _ in r for x in b}); print(C.most_common())
            K = collections.defaultdict(float)
            for r in R:
                for b, c in r:
                    for x in c: K[x[0], x[1]] = max(K[x[0], x[1]], x[2])
            print("contacts", sorted(K.items(), key=lambda t: -t[1])[:14])
        if what == "named":
            N = json.load(open("named.json")); R = P.map(t_named, list(N.items()), chunksize=1)
            for n, q, b, r, g in R: print(f"{n}: rules {'ALLOW' if not b else 'FORBID ' + str(b)} | contacts {sorted(r, key=lambda x: -x[2])[:4] or 'none'} | nearest {[(round(d, 2), a, c) for d, a, c in g[:2]]}")
        if what == "stand":
            S = []
            for w in (-30, -15, 0, 15, 30):
                for hp in (-10, 0): 
                    for k in (0, 60, 90):
                        for ap_ in (-18, 0, 18):
                            for ar in (-9, 9):
                                hr = max(interp(KIN["own_side_smallest_roll"]["any_ankle"], k, hp), -5) + 1e-4; S.append({"waist_yaw": w, **LR(hip_pitch=hp, knee=k, hip_roll=hr, ankle_pitch=ap_, ankle_roll=ar)})
            g = np.random.default_rng(5); S += [random_pose(g, i % 2) for i in range(1500)]
            R = P.map(t_stand, S, chunksize=20); n = len(S) - 1500; print("bounds of stand parts", {x: [np.round(World().D[x][1][0], 1).tolist(), np.round(World().D[x][2][0], 1).tolist()] for x in ("stand_tube", "stand_plug")})
            for nm, X in (("legs hip -10/0, knee 0/60/90, waist turned", R[:n]), ("random inside the rules", R[n:])):
                c = [x for x in X if x[2]]; print(nm, len(X), "poses, touch", len(c)); K = collections.defaultdict(lambda: (0, None))
                for q, b, r, gg in c:
                    for a, b2, v, _ in r:
                        if v > K[a, b2][0]: K[a, b2] = (v, q)
                for k, v in sorted(K.items(), key=lambda t: -t[1][0])[:10]: print("  ", k, v[0], {j: round(x, 1) for j, x in v[1].items() if x and (j in ("waist_yaw", "crunch") or j[0] == ("R" if "R_" in k[0] + k[1] else "L"))})
                m = sorted(((gg[0], {j: round(x, 1) for j, x in q.items() if x}) for q, b, r, gg in X if gg), key=lambda z: z[0][0]); print("   nearest", m[:2])
    print(what, round(time.time() - t0, 1), "s")
if __name__ == "__main__": main()

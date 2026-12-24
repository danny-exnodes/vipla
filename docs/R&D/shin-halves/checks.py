"""Checks of the joined proposal.  checks.py ways | gaps | hold | walls | joint | score   -> checks/<name>.json"""
import sys, json, os
import join
from join import *
import tests, itertools
from tests import frame
from depth import body
from concurrent.futures import ProcessPoolExecutor
def save(n, R): (HERE_J / f"checks/{n}.json").write_text(json.dumps(R, indent=1))
OFF = [(["crest_blade"], (0, 1, 0)), (["shin_crest"], (0, 1, 0)), (["calf_spear"], (0, -1, 0)), (["calf_strip"], (0, -1, 0)), (["shin_front_plate"], (0, 1, 0)), (["shin_half_inn", "collar_half_inn"], (-1, 0, 0)), (["shin_half_out", "collar_half_out"], (1, 0, 0))]
def ways(pose):
    P, bone = build(lobes=False); G = frame(bone, pose); left = dict(P); out = []
    for names, d in OFF:
        for n in names: left.pop(n)
        by = {}; N = {**G, **left}
        for s in np.r_[np.arange(0, 12, .2), np.arange(12, 60, 1.)]:
            for n in names:
                g = P[n].translate((np.array(d, float) * s).tolist())
                for m, h in N.items():
                    v = ov(g, h)
                    if v > .02: o = by.setdefault(f"{n} x {m}", [0, round(float(s), 1), 0]); o[0] = max(o[0], round(v, 2)); o[2] = round(float(s), 1)
        out.append(dict(pose=pose, off=names, way=d, blocked=by))
    return out
def bent(n):
    P, bone = build(); q = PEGS[n]; at = q["boss"] + q["h"] + .06
    b = pegs.deflection(q["r"], q["h"]); z, w = pegs.bent(solid(q) - cyl(q["p"], q["d"], -5, .55, 9), q["p"], q["d"], q["side"], q["root"], at - q["root"], q["tip"] + .1, q["r"] + q["h"] + .15, b)
    H = [bone] if q["into"] == "shin_bone" else [P[q["into"]]] + ([P["shin_crest"]] if n == "inlay" else [])
    return n, max(round(sum(ov(w.translate((-q["d"] * s).tolist()), h) for h in H), 4) for s in np.arange(.8, q["tip"] - .5, .2))
def gaps(q):
    P, bone = build(); G = frame(bone, q); o = {}
    M = [n for n in G if body(n) not in ("shin", "servo_ankle_upper", "servo_ankle_lower")]
    for a, g in P.items():
        for n in M:
            d = g.min_gap(G[n], .8)
            if d < .8: o[f"{a} x {n}"] = (round(d, 2), round(ov(g, G[n]), 3) if d < .02 else 0, str(q))
    return o
def pmap(f, J):
    with ProcessPoolExecutor(5, initializer=low) as ex: return list(ex.map(f, J))
def low():
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
def hold(a):
    tests.build = build
    return tests.hold(a)
def walls(n):
    m = trimesh.load(STLJ / f"{n}.stl"); p, f = trimesh.sample.sample_surface_even(m, 12000, seed=1); N = m.face_normals[f]
    g = man(m); o = p - N * 1e-3; best = np.full(len(p), 99.)
    loc, i, t = m.ray.intersects_location(o, -N, multiple_hits=False); best[i] = np.linalg.norm(loc - o[i], axis=1)
    # opposite face must really face away, otherwise it is a corner
    ok = np.zeros(len(p), bool); ok[i] = (m.face_normals[t] * N[i]).sum(1) < -.8
    q = best[ok]; w = np.where(ok & (best < .6))[0]
    return n, dict(p1=round(float(np.percentile(q, 1)), 2), p5=round(float(np.percentile(q, 5)), 2), share_below_06=round(100 * len(w) / len(p), 2), where=[[*p[j].round(1).tolist(), round(float(best[j]), 2)] for j in w[np.argsort(best[w])][::max(1, len(w) // 8)][:9]])
if __name__ == "__main__":
    a = sys.argv[1]; low()
    if a == "ways":
        R = sum(pmap(ways, [dict(ankle_pitch=-18.), {}, dict(ankle_pitch=-18., knee=45.)]), []); build(); B = pmap(bent, [n for n in PEGS if PEGS[n]["lobes"]])
        [print(r["pose"], r["off"], r["blocked"] or "free") for r in R]; print(B); save(a, dict(ways=R, bent=B))
    if a == "gaps":
        J = [dict(ankle_pitch=float(p), ankle_roll=float(r), knee=float(k)) for k in (0, 45, 90) for p in (-18, 0, 18) for r in (-9, 0, 9)] + [dict(knee=float(k)) for k in (15, 30, 60, 75)]; W = {}
        for o in pmap(gaps, J):
            for k, v in o.items():
                if k not in W or v[0] < W[k][0]: W[k] = v
        W = dict(sorted(W.items(), key=lambda q: q[1][0])); save(a, W); [print(k, v) for k, v in W.items()]
    if a == "hold":
        R = pmap(hold, [([n], True, []) for n in OV] + [(["shin_half_out", "collar_half_out"], True, []), (["shin_half_inn", "collar_half_inn"], True, [])]); save(a, R); [print(r) for r in R]
    if a == "walls":
        R = dict(pmap(walls, [p.stem for p in STLJ.glob("*.stl") if p.stem != "shin_bone"])); save(a, R); [print(k, v) for k, v in R.items()]

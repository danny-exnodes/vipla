"""Copy of look/measure.py on the joined solids (world/)."""
"""Checks of the look model.   "$VIPLA_PY" measure.py [clash] [joint] [score]  -> out/measure.json
clash: shared volume of the new solids with each other and with every other leg part, straight pose.
joint: how much of the joint of the two halves is seen from outside, whole leg present, straight pose: faces on the joint plane, and the rim
of the joint (half surface within 0.15 mm of the plane), from 24 x 7 far cameras (elevation -60 to 60), 0.1 mm pixels; same with the overlays taken off.
score: concept score of the whole leg: present leg, new shin, and new shin with the added pieces painted as in the concept."""
import json
import sys

import zone_shin_join as H
import numpy as np

import assemble as A
import kit
import score
import pictures_join as X

LB = H.HERE.parents[1] / "leg-snap/build/out"
P = {p["name"]: p for p in json.loads((LB / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
LEG = [n for n, p in P.items() if p.get("module", "leg") == "leg"]
OLD = ("shin_shell", "calf_strip", "ankle_core", "shin_bone")
NEW = kit.load(H.HERE.parent / "world")
HALF = ("shin_half_out", "shin_half_inn")


def clash():
    G = {n: A.man(m) for n, m in A.load(LB / "stl", whole=True).items() if n in LEG and n not in OLD}
    N, r = {n: A.man(m) for n, m in NEW.items()}, []
    L = list(N)
    for i, a in enumerate(L):
        for b, g in [(b, N[b]) for b in L[i + 1:]] + list(G.items()):
            if A.close(N[a], g):
                q = N[a] ^ g
                v = q.volume()
                if v > 0.005:
                    c = kit.loc(kit.F_shin, np.array(q.bounding_box()).reshape(2, 3).mean(0)[None])[0]
                    r.append([a, b, round(v, 2), "at F_shin " + str(c.round(1).tolist())])
    return sorted(r, key=lambda q: -q[2])


def joint():
    base = {n: m for n, m in A.load(LB / "stl", whole=True).items() if n in LEG and n not in OLD}
    Fi = np.linalg.inv(kit.F_shin)
    out = {}
    for name, use in (("with overlays", list(NEW)), ("halves only", list(HALF))):
        V, T, K, C, o = [], [], [], [], 0
        for n, m in [(n, NEW[n]) for n in use] + list(base.items()):
            c = m.v[m.t].mean(1) @ Fi[:3, :3].T + Fi[:3, 3]
            k = np.zeros(len(m.t), int)
            if n in HALF:
                j = c[:, 0] - 1.5 + c[:, 1] * 5.5 / 40
                k = np.where(np.abs(j) < 0.15, 1, 0)
            V.append(m.v), T.append(m.t + o), K.append(k), C.append(c)
            o += len(m.v)
        V, T, K, C = np.concatenate(V).astype(float), np.concatenate(T).astype(np.int64), np.concatenate(K), np.concatenate(C)
        hit, worst, seen = {}, (0, None), 0
        for az in range(0, 360, 15):
            for el in range(-60, 61, 20):
                import pictures_join as X
                cam = X.P.look(az, el, X.C, 4000, 40000, (1300, 1700))
                M = np.array(cam["K"]) @ np.array(cam["Rt"])
                ib, _ = score._raster(V, T, M, 0, 0, 1300, 1700)
                i = ib[ib >= 0]
                i = i[K[i] == 1]
                seen += len(i) * 0.01
                if len(i) * 0.01 > worst[0]:
                    worst = (round(len(i) * 0.01, 2), [az, el])
                for t in i:
                    z, f = C[t][2], "front" if C[t][1] > -20 else "rear"
                    key = f"{f} z {int(z // 5 * 5)}"
                    a = hit.setdefault(key, [0, set()])
                    a[0] += 0.01
                    a[1].add((az, el))
        out[name] = dict(sum_mm2_over_168_views=round(seen, 2), worst_view_mm2=worst[0], worst_view_az_el=worst[1], where={k: [round(a, 2), f"{len(s)} views", sorted(s)[:4]] for k, (a, s) in sorted(hit.items())})
    return out


def score_():
    M = {n: m for n, m in A.load(LB / "stl").items() if n in {q for k in LEG for q in P[k]["paint"]}}
    gone = {q for k in OLD for q in P[k]["paint"]}
    base = {n: m for n, m in M.items() if n not in gone}
    r, N = {}, {}
    for n, q in NEW.items():                                 # collar halves keep the painted areas of ankle_core
        if n.startswith("collar"):
            pa, lab = X.areas(q.v, q.t)
            N.update({f"{n}:{k}": v for k, v in A.split(n, q.v, q.t, lab.astype("u2"), pa, dict(zone="foot", link="shin")).items()})
        elif n != "shin_bone":
            N[n] = q
    NEW_ = {**N, "shin_bone": NEW["shin_bone"]}
    plain = {n: kit.Mesh(m.v, m.t, name=n, colour="white", ref="shin_shell", zone="shin", link="shin") if n in ("shin_crest", "calf_spear", "crest_blade") else m for n, m in NEW_.items()}
    for k, S in (("present", M), ("new", {**base, **NEW_}), ("new, added pieces counted as white shell", {**base, **plain})):
        q = score.run(S, None, quiet=True)
        z = score.run(S, "shin", quiet=True)
        r[k] = dict(leg={a: round(100 * q["mean"][a], 2) for a in ("sil", "colour")}, shin_zone={a: round(100 * z["mean"][a], 2) for a in ("sil", "colour")}, views={v: [round(100 * o["sil"], 1), round(100 * o["colour"], 1)] for v, o in q["views"].items()})
    return r


if __name__ == "__main__":
    f = H.HERE.parent / "checks/measure.json"
    R = json.loads(f.read_text()) if f.exists() else {}
    for w in sys.argv[1:] or ["clash", "joint", "score"]:
        R[w] = {"score": score_, "clash": clash, "joint": joint}[w]()
        print(json.dumps(R[w], indent=1))
        f.write_text(json.dumps(R, indent=1))

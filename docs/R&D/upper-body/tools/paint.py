"""Paint a guide surface with the parts seen in the pictures: where each colour zone and border lies in 3D, and the best score this surface can reach.

    "$VIPLA_PY" paint.py [--out ../ref]          # outer.stl + blade, cuff, barrels -> painted.ply, painted.json, painted-check.png
    import paint; patches = paint.paint({"torso": torso_and_head_mesh, "arm": left_arm_mesh})      # {part id: open Mesh}; borders: score.rim(patches[id])

Votes per triangle: full 1.2, side2 1.0, back 0.8 (full wins). Left and right half vote together; triangles no picture shows take the nearest colour."""
import json, pathlib, sys
import numpy as np
import scipy.sparse as sp
from scipy.spatial import cKDTree
import kit, score
from kit import Mesh, PARTS, REF, REFDIR, ZONES

WEIGHT = {"full": 1.2, "side2": 1.0, "back": 0.8}


def paint(src, weights=WEIGHT, stance="view", spread=6, reach=4.0):
    M = list(src.values()); lab = {i: np.zeros((len(m.t), len(score.P_CLS)), np.float32) for i, m in enumerate(M)}; P0 = {v: np.array(kit.CAM["views"][v]["P"]) for v in weights}
    for v, w in weights.items():
        Q = score.ref(v); V, T, of, no, n = [], [], [], [], 0
        for i, m in enumerate(M):
            for sd in ("L", "R") if m.zone == "arm" else ("C",):
                A = kit.pose(v, sd, "", stance) @ (kit.MIRROR if sd == "R" else np.eye(4)); V.append(m.v.astype(float) @ A[:3, :3].T + A[:3, 3]); T.append(m.t + n); of.append(np.full(len(m.t), i)); no.append(np.arange(len(m.t))); n += len(m.v)
        ib, _ = score.raster(np.concatenate(V), np.concatenate(T).astype(np.int32), P0[v]); of, no = np.concatenate(of), np.concatenate(no); h = (ib >= 0) & (Q > 0) & (Q < 255); q, t = Q[h], ib[h]
        for i, m in enumerate(M):
            k = (of[t] == i) & ((score.P_ZONE[q] == 2) == (m.zone == "arm")) & (~np.isin(q, [PARTS[b]["index"] for b in kit.BLADE])); np.add.at(lab[i], (no[t[k]], q[k]), w)
    out = {}
    for i, m in enumerate(M):
        S, nt, c = lab[i], len(m.t), m.v[m.t].mean(1)
        if m.zone != "arm": S = S + S[cKDTree(c).query(c * [-1, 1, 1])[1]]                              # both halves vote together
        A = sp.csr_matrix((np.ones(3 * nt, np.float32), (m.t.ravel(), np.repeat(np.arange(nt), 3))), shape=(len(m.v), nt)); use = np.nonzero(S.any(0))[0]; s = S[:, use]
        for _ in range(spread): s = s + (A.T @ (A @ s)) / 36
        got = s.max(1) > 0; best = use[s.argmax(1)]; d, j = cKDTree(c[got]).query(c[~got]); best[~got] = np.where(d < reach, best[got][j], 0)
        for p in np.unique(best):
            u, t = np.unique(m.t[best == p], return_inverse=True); q = REF["parts"][p - 1] if p else dict(id=f"unseen_{m.zone}", colour="black")
            out[q["id"]] = Mesh(m.v[u], t.reshape(-1, 3), 1, name=q["id"], colour=q["colour"], zone=q.get("zone", m.zone), link="", ref=q["id"] if p else "")
    return out


if __name__ == "__main__":
    O = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else REFDIR; R = REFDIR; v, t = kit.read_stl(R / "outer.stl"); b = score.standin(); k = np.r_[b["torso"].t, b["head"].t]; k = k[(v[k][:, :, 2] > 262).all(1)]     # waist border and the belly in front of the pelvis
    X = paint({"torso": Mesh(v, k, name="middle", zone="torso"), "arm": b["arm"]})
    for n, z, c in (("blade", "arm", "white"), ("cuff", "arm", "gold"), ("barrels", "head", "white")): X[n] = Mesh(*kit.read_stl(R / f"{n}.stl"), 1, name=n, colour=c, zone=z, link="", ref=n if n in PARTS else "mouth_barrel")
    r = {st: score.run(X, stance=st, out=str(O / "painted-check.png") if st == "view" else None, quiet=st != "view") for st in ("view", "mean")}; z = {q: score.run(X, zone=q, quiet=True) for q in ZONES}
    for q in ZONES: print(q, {v: (round(a["sil"] * 100, 1), round(a["colour"] * 100, 1)) for v, a in z[q]["views"].items()})
    info = dict(about="Best score of the corrected outside when painted from the pictures (paint.py). parts: box of each painted zone on the LEFT arm / whole torso and head, mm world.", view={k: r["view"][k] for k in ("views", "mean")}, mean={k: r["mean"][k] for k in ("views", "mean")}, zones={q: z[q]["views"] for q in ZONES}, parts={n: dict(lo=m.v.min(0).round(1).tolist(), hi=m.v.max(0).round(1).tolist(), area_mm2=round(float(m.tm().area))) for n, m in X.items()})
    (O / "painted.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    import trimesh
    T = []
    for m in X.values(): t = m.tm(); t.visual.face_colors = [*kit.COLOURS[m.colour], 255]; T.append(t); T += [t.copy().apply_transform(kit.MIRROR)] if m.zone == "arm" else []
    trimesh.util.concatenate(T).export(O / "painted.ply")

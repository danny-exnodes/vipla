"""Paint the inner faces of the coloured shells black: area <part>_inside, so that no white, gold or metal shows inside a shell.

    "$VIPLA_PY" inside.py <module>... [--piece a,b] [--dry]          # torso arm head

Works on <module>/pieces/*/: the number of the area goes into the attribute bytes of the STL, the shape stays as it is, and 'paint' into piece.json. Can be repeated.
A build.py that writes its STL again loses the paint: run this once more before assemble.py.

A triangle is an inner face if it does not lie on the outer skin (../skins) and
  - the outer skin lies straight behind it, 0.5 to 2.6 mm deep, facing the other way (back of a shell), or
  - it is more than SIDE mm away from the skin and does not face outward, with the outer face of the same part above it (ribs, bosses, pegs).
Edges, cut-back outer faces and spots under 3 mm2 keep the outer colour."""
import argparse, json, pathlib, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
UB = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UB / "tools"))
from wb.pairs import low_priority
STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
BRIGHT, STEP, SIDE = {"white", "gold", "gunmetal", "light", "steel"}, 0.3, 1.25
SOLID = {"h_neck_hose_l", "h_neck_hose_r"}      # rods in a groove, no inside
FACE = {"h_ear_disc_l": 21.2, "h_ear_disc_r": 21.2}      # beyond this |x| everything is the face with its rings


def raw(f): return np.frombuffer(pathlib.Path(f).read_bytes(), STL, offset=84).copy()


def normals(v):
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None], a / 2


def points(v, g):
    n, a = normals(v); k = g.choice(len(v), int(a.sum() / STEP**2 * 3), p=a / a.sum()); r = np.sort(g.random((len(k), 2)), 1)
    return v[k, 0] * r[:, :1] + v[k, 1] * (r[:, 1:] - r[:, :1]) + v[k, 2] * (1 - r[:, 1:]), n[k]


def skin(module):
    """Points on all outer skins of a module about STEP mm apart, with normals"""
    P, N = [], []; g = np.random.default_rng(1)
    for f in sorted((UB / "skins" / module / "stl").glob("*.stl")):
        p, n = points(raw(f)["v"].astype(float), g); P.append(p); N.append(n)
    P, N = np.concatenate(P), np.concatenate(N); Q, M = zip(*(points(raw(UB / f"ref/{f}.stl")["v"].astype(float), g) for f in ("outer", "blade", "cuff", "barrels"))); Q, M = np.concatenate(Q), np.concatenate(M)
    look = lambda P, N: (M[cKDTree(Q).query(P, 6, workers=4)[1]] * N[:, None]).sum(2).mean(1)      # the lumps have a back too: only the closed outside of the concept tells which side is which
    side = np.maximum(look(P, N), look(P * [-1, 1, 1], N * [-1, 1, 1])) if module == "head" else look(P, N)      # the concept has a barrel at the left ear only, the head is alike on both sides
    face = side > 0.4; edge = side > -0.4
    return cKDTree(P[edge]), P[edge], N[edge], cKDTree(P[face]), N[face], P[face]


def inner(v, tree, P, N, face, F, X):
    """-> (inner face, on the skin) per triangle"""
    c, (n, _) = v.mean(1), normals(v); on = np.zeros(len(c), bool); back = on.copy()
    d, i = tree.query(c, 12, workers=4); on = ((d < 0.6) & (np.abs(((c[:, None] - P[i]) * N[i]).sum(2)) < 0.08) & ((N[i] * n[:, None]).sum(2) > 0.6)).any(1)
    for t in np.arange(0.5, 2.61, 0.15):
        w = np.nonzero(~on & ~back)[0]; e, j = face.query(c[w] - t * n[w], 8, workers=4); back[w] = ((e < 0.4) & ((F[j] * n[w][:, None]).sum(2) < -0.6)).any(1)
    d, i = face.query(c, workers=4)
    own = cKDTree(np.concatenate([v[on].reshape(-1, 3), c[on]])).query(X[i], workers=4)[0] < 0.6 if on.any() else on      # material of the part itself stands over the place; if not, it is an open recess
    return ~on & (back | ((d > SIDE) & own & ((F[i] * n).sum(1) < 0.5))), on


def specks(v, hit, area, least=3.0):
    """hit without spots smaller than least mm2"""
    w = np.nonzero(hit)[0]; u, i = np.unique(v[w].reshape(-1, 3), axis=0, return_inverse=True); k = np.repeat(np.arange(len(w)), 3)
    of = connected_components(coo_matrix((np.ones(len(k)), (k, len(w) + i.ravel())), shape=(len(w) + len(u),) * 2), directed=False)[1][:len(w)]
    out = hit.copy(); out[w[np.bincount(of, area[w])[of] < least]] = False; return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modules", nargs="+"); ap.add_argument("--piece"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args(); low_priority()
    for m in a.modules:
        S = skin(m)
        for pj in sorted((UB / m / "pieces").glob("*/piece.json")):
            d = json.loads(pj.read_text(encoding="utf-8")); todo = False
            if not d.get("finished") or (a.piece and pj.parent.name not in a.piece.split(",")): continue
            for p in d["parts"]:
                n = p["name"]; paint = {k: v for k, v in (p.get("paint") or {n: [p["colour"], p.get("ref") or ""]}).items() if k != f"{n}_inside"}; names = list(paint)
                if n in SOLID or not any(c in BRIGHT for c, _ in paint.values()): continue
                f = pj.parent / p.get("file", f"{n}.stl"); T = raw(f); area = T["a"].astype(int)
                if "paint" not in p: area[:] = 0
                old = list(p.get("paint") or {}); area[area == (old.index(f"{n}_inside") if f"{n}_inside" in old else -1)] = 0
                hit, on = inner(T["v"].astype(float), *S); A = normals(T["v"].astype(float))[1]; share = A[on].sum() / A.sum()
                if share < 0.15: print(f"  {m} {n}: only {share:.0%} lies on a skin, not painted"); continue
                hit &= np.isin(area, [i for i, k in enumerate(names) if paint[k][0] in BRIGHT])
                hit &= abs(T["v"][:, :, 0].mean(1)) < FACE.get(n, np.inf)
                hit = specks(T["v"], hit, A) if hit.any() else hit
                print(f"  {m} {n}: {A[hit].sum():.0f} of {A.sum():.0f} mm2 black, on the skin {share:.0%}")
                if a.dry or not hit.any(): continue
                area[hit] = len(names); T["a"] = area; f.write_bytes(f.read_bytes()[:84] + T.tobytes()); p["paint"] = {**paint, f"{n}_inside": ["black", ""]}; todo = True
            if todo: pj.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); main()

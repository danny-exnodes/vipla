"""Tests of the saved files stl/ that the merged set does not repeat (overlaps, motion, holding and ways are tested in ../../lower-body/build).   "$VIPLA_PY" check.py [approved] [thin] [hidden] [pry]   -> checks.json
approved  distance of every surface from the approved shape in ../stl, both ways
thin      places below 0.6 mm near the changed areas, beside the same places of the parts before
hidden    straight pose with the present VPII abdomen: from which directions can the pry notch and the spring arm be seen (share of their surface)
pry       is there room for a flat blade 2.4 x 0.5 x 16 mm with its tip behind the spear"""
import build as C
from build import *
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
CHANGED = list(C.INFO)
KIN = json.loads((HIP / "kinematics.json").read_text(encoding="utf-8")); LOWER = RD / "lower-body/out"
new = lambda n: man(trimesh.load(STL_F / f"{n}.stl", process=False))


def scene(skip=("stand_tube",)):
    """left leg, hip and pelvis with both sides, straight pose: new covers, all others from the merged set"""
    P = json.loads((LOWER / "manifest.json").read_text(encoding="utf-8"))["parts"]; G = {p["name"]: man(trimesh.load((STL_F if p["name"] in CHANGED else LOWER / "stl") / p["file"], process=False)) for p in P if p["name"] not in skip}
    G["thigh_spear"] = new("thigh_spear"); two = {p["name"] for p in P if p["copies"] == 2} | {"thigh_spear"}; return {**G, **{"R_" + n: g.mirror((1, 0, 0)) for n, g in G.items() if n in two}}


def approved(n):
    a, b = (trimesh.load(d / f"{n}.stl", process=False) for d in (STL_F, FINAL.parent / "stl")); r = {}
    for k, p, q in (("new_to_approved", a, b), ("approved_to_new", b, a)):
        s = trimesh.sample.sample_surface(p, 60000, seed=1)[0]; near = cKDTree(trimesh.sample.sample_surface(q, 900000, seed=2)[0]).query(s)[0]; m = near > .06; d = np.zeros(len(s))
        if m.any(): d[m] = trimesh.proximity.closest_point(q, s[m])[1]
        o = d > .03; v = d > .06; g = [[*i, int(c)] for i, c in zip(*(lambda u: (u[0].tolist(), u[1]))(np.unique((s[v] / 3).round().astype(int) * 3, axis=0, return_counts=True)))] if v.any() else []
        r[k] = dict(largest_mm=round(float(d.max()), 3), share_over_003=round(float(o.mean()), 4), over_006_near=sorted(g, key=lambda q: -q[3])[:10])
    return n, r


def thin(a):
    s = importlib.util.spec_from_file_location("thin_", RD / "shin-halves/final/thin.py"); t = importlib.util.module_from_spec(s); s.loader.exec_module(t); n, src = a; g = new(n) if src == "new" else world(n)
    g = g.transform(I[:3]) ^ box((-9, -42, 22), (14, -22, 60)) if "thigh" in n else g ^ box((-14, -36, 236), (14, -6, 278)); return n, src, t.thin(g)


def hidden(_=0):
    """Depth picture (0.3 mm cells) from every direction out of dense surface points; a point counts as seen when nothing lies more than 0.4 mm in front of it."""
    G = scene(); Q = {n: tm(g) for n, g in G.items()}; Q["abdomen"] = trimesh.load(RD.parent / "vipla/frames/VPII/links/abdomen.stl", process=False); A = np.concatenate([trimesh.sample.sample_surface(q, int(q.area * 25), seed=1)[0] for q in Q.values()]).astype(np.float32)
    a, b = NOTCH["u"]; c, x = skin_pt((a + b) / 2, 29.9), np.cross(D_, ZZ); z = box((-1.7, -.6, -1.4), (1.7, 2.4, 1.1)).transform(np.c_[x, D_, ZZ, c]).transform(F[:3]); r = {}
    for k, (z, N) in {"pry notch": (z, ["thigh_shell_outer", "thigh_shell_inner"]), "spring arm": (box((-4.2, -23.2, 272.8), (4.2, -7, 275)), ["rear_plate"])}.items():
        P, V, I_ = [], [], np.linalg.inv(np.r_[np.c_[x, D_, ZZ, c], [[0, 0, 0, 1]]]) @ I
        for n in N:
            s, f = trimesh.sample.sample_surface(Q[n], 400000, seed=3); v = Q[n].face_normals[f]; l = s @ I_[:3, :3].T + I_[:3, 3]
            i = ((l > [-1.6, T_ - .1, -1.4]) & (l < [1.6, 2.2, 1.0])).all(1) if k == "pry notch" else ((s > [-4.2, -23.2, 272.8]) & (s < [4.2, -7, 275])).all(1); P.append(s[i]); V.append(v[i])
        P, V = np.concatenate(P), np.concatenate(V); r[k] = dict(points=len(P))
        for el in (-60, -45, -30, -20, -10, 0, 10, 20, 30, 45, 60, 80):
            best = (0., 0)
            for az in range(0, 360, 30):
                e, t = np.radians(el), np.radians(az); d = np.array([np.cos(e) * np.cos(t), np.cos(e) * np.sin(t), np.sin(e)]); h = np.array([-np.sin(t), np.cos(t), 0]); w = np.cross(d, h); f = V @ d > .02
                if not f.any(): continue
                R = np.array([h, w, d], np.float32); p = P[f] @ R.T; lo = p[:, :2].min(0) - .6; n = np.ceil((p[:, :2].max(0) + .6 - lo) / .3).astype(int); q = A @ R[:2].T; m = ((q > lo) & (q < lo + n * .3)).all(1); ij = np.minimum(((q[m] - lo) / .3).astype(int), n - 1); buf = np.full(n, -1e9); np.maximum.at(buf, tuple(ij.T), A[m] @ R[2])
                best = max(best, (float((buf[tuple(((p[:, :2] - lo) / .3).astype(int).T)] < p[:, 2] + .4).sum() / len(P)), az))
            r[k][f"eye {el:+d} deg"] = [round(best[0], 3), f"from {best[1]} deg (270 = rear)"]
    return r


def pry(_=0):
    sys.path.insert(0, str(RD / "leg-snap/motion")); import sim
    K = json.loads((LEG / "kinematics.json").read_text(encoding="utf-8")); T = sim.Mechanism(K).pose(knee=0.)[0]; assert np.allclose(T["thigh"], np.eye(4))
    G = {n: g.transform(I[:3]) for n, g in scene().items() if not n.startswith("R_")}; B = mf.Manifold.cube((2.4, .5, 16)).translate((-1.2, -.25, -16)); a, b = NOTCH["u"]; c, x = skin_pt((a + b) / 2, 30.4), np.cross(ZZ, D_); rng, best = np.random.default_rng(0), None
    N = {n: g ^ box(c - 20, c + 20) for n, g in G.items()}; N = {n: g for n, g in N.items() if not g.is_empty()}
    for k in range(6000):
        e = ZZ + (rng.normal(size=3) * .25 if k else 0) + D_ * .0; e /= np.linalg.norm(e); u = x + (rng.normal(size=3) * .12 if k else 0); u -= (u @ e) * e; u /= np.linalg.norm(u); t = c + D_ * (T_ + .35) + (x * rng.uniform(-.5, .5) + D_ * rng.uniform(-.35, .45) + ZZ * rng.uniform(-.5, .3) if k else 0)
        g = B.transform(np.c_[u, np.cross(e, u), e, t]); w = 0
        for h in N.values():
            w += float((g ^ h).volume())
            if best and w >= best[0]: break
        if best is None or w < best[0]: best = (w, t.round(2).tolist(), (-e).round(2).tolist(), round(float(t[2] - G["thigh_spear"].bounding_box()[2]), 2), round(float(g.min_gap(G["thigh_spear"], 3)), 2))
        if best[0] < 1e-4: break
    return dict(place="notch in the pocket floor of both thigh shells behind the tip of the spear, blade from below out of the knee recess", pose="straight", tip_F_leg=best[1], blade_comes_along=best[2], tip_behind_the_spear_mm=best[3], gap_to_spear_mm=best[4], blade_overlap_mm3=round(best[0], 4), ok=best[0] < 1e-3)


if __name__ == "__main__":
    do, f = sys.argv[1:] or ["approved", "thin", "hidden", "pry"], FINAL / "checks.json"; R = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    with ProcessPoolExecutor(int(os.environ.get("VIPLA_JOBS", 5))) as ex:
        J = {n: [ex.submit(globals()[n], a) for a in dict(approved=CHANGED, thin=[(n, s) for n in CHANGED for s in ("new", "before") if (n, s) != ("thigh_spear", "before")]).get(n, [0])] for n in do}
        for n, q in J.items():
            R[n] = [x.result() for x in q] if len(q) > 1 else q[0].result(); print("==", n); [print("  ", x) for x in (R[n] if isinstance(R[n], list) else R[n].items())]
    f.write_text(json.dumps(R, indent=1), encoding="utf-8")

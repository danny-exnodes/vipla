"""Repairs for resin printing on finished STL files (pieces a-print, t-print, h-print).
slit: two walls of the same part facing each other closer than 0.15 mm; closed by growing and shrinking 0.11 mm in small cells, only round the measured places.
skin: material thinner than 0.4 mm; what a ball of 0.4 mm cannot reach is taken away with 0.14 mm more all round, so that no feather edge stays. A repair that would pierce the part or cost more than 0.3 mm3 beside it is not made and is listed.
Repairs of frame parts go into piece.json as frame edits (add_*.stl, cut_*.stl). assemble.py does not allow edits of parts of other pieces: these lie complete in repaired/ and build.py --install puts them into the folders of their owners."""
import hashlib, json, pathlib, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[2]; sys.path[:0] = [str(HERE), str(UB / "tools"), str(UB / "arm/pieces/a-wall")]
from slitkit import *
import manifold3d as mf
from wallkit import save, load                       # save keeps the paint areas
Man = mf.Manifold; SLIT, SKIN = .15, .4
KEEP = {"h_visor_plate_r": "0.24 to 0.39 mm wall between the peg slot and the edge: cutting it opens the slot", "a_roll_key": "0.35 mm lip is the click of the lock key", "a_elbow_key": "0.35 mm lip is the click of the lock key"}
SKIP = {"a-pad5"}                                   # pieces that are never touched: finished by their own build.py, which prints them printable
THICK = {"t_breast": .35}                            # thin lip beside a hidden groove: the bottom of the groove is closed with this radius instead of cutting the lip
LOOK = {"h_jaw", "h_jaw_lip", "h_chin_plate"}         # chin, look approved: only films under 0.2 mm go


def add(q): q = list(q); return Man.batch_boolean(q, mf.OpType.Add) if q else Man()
def box(lo, hi): return Man.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))
def soup(m): q = m.to_mesh(); return np.asarray(q.vert_properties, float)[:, :3][np.asarray(q.tri_verts)]
def S(r): return Man.sphere(float(r), 8)
def sha(f): return hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
def largest(m): q = sorted(m.decompose(), key=lambda c: -c.volume()); return q[0], sum(abs(c.volume()) for c in q[1:]), len(q) - 1


def find(m, key, lim, least=.04, dens=25.):
    """places of one kind: [{mm2, lo, hi, w (5, 50, 95 %), p (points)}]"""
    t = Tree(soup(m)); P, N, ar = t.sample(dens, kmax=400000); d = N if key == "slit" else -N; g, c = t.cast(P, d); s = (c < -.85 if key == "slit" else c > .85) & (g < lim); Q = P[s] + d[s] * (g[s] / 2)[:, None]; x = g[s]
    return sorted([dict(mm2=float(ar * len(i) / 2), lo=Q[i].min(0), hi=Q[i].max(0), w=np.percentile(x[i], (5, 50, 95)), p=Q[i]) for i in groups(Q) if ar * len(i) / 2 >= least], key=lambda c: -c["mm2"])


def dots(P, r): return add([Man.cube((2 * r,) * 3, True).translate(tuple(map(float, p))) for p in np.unique(np.round(P / (r * .5)).astype(int), axis=0) * (r * .5)])
def cells(P, a=2.2): k = np.floor(P / a).astype(int); return [P[(k == u).all(1)] for u in np.unique(k, axis=0)]


def fill(m, c, r=.11, pad=.3):
    o = []
    for P in cells(c["p"]):
        lo, hi = P.min(0) - pad, P.max(0) + pad; q = (m ^ box(lo - .4, hi + .4)).simplify(.005); o.append(q.minkowski_sum(S(r)).simplify(.004).minkowski_difference(S(r)) ^ dots(P, pad))
    return add(o)


def shave(m, c, r=.2, beyond=.1, pad=.4):
    """what a ball of radius r cannot reach near the places c and what stands out more than 'beyond' over such balls, with 0.14 mm more all round, straight through, so that no feather edge stays"""
    P = c["p"]; lo, hi = P.min(0) - pad, P.max(0) + pad; q = (m ^ box(lo - .7, hi + .7)).simplify(.005); w = q.minkowski_difference(S(r)); w = w.simplify(.003).minkowski_sum(S(r)) if w.volume() > 0 else w; z = dots(P, pad); far = (q - (w.minkowski_sum(S(beyond)) if w.volume() > 0 else w)) ^ z
    far = add(k for k in far.decompose() if k.volume() > 2e-4)
    return far.simplify(.01).minkowski_sum(S(.14)) ^ m if far.volume() > 1e-5 else far


def blade_lips():
    """a_blade_tip: the two cheeks beside the slot of the click tongue run out to nothing (0.6 to 0 mm); no rib of the socket touches them. Cut off flush with the back of the slot. Frame of the joint: split.py of a-blade2"""
    J = np.load(UB / "arm/pieces/a-blade2/joint.npy")[:3]; return add(box((1.23, *sorted((s * 2., s * 4.))[:1], -12.), (3.2, sorted((s * 2., s * 4.))[1], -3.6)) for s in (1, -1)).transform(J)


def repair(job):
    """-> (name, new solid as arrays or None, report)"""
    n, f, inside = job; t = time.time(); old = load(f); m = largest(old)[0]; R = dict(part=n, volume_before=round(old.volume(), 3), specks=sum(abs(b[0]) < .05 for b in pieces(read(f))[1:]), slits=[], skins=[], left=[]); lim = .2 if n in LOOK else SKIN; row = lambda c, **k: dict(mm2=round(c["mm2"], 2), at=((c["lo"] + c["hi"]) / 2).round(1).tolist(), box=[c["lo"].round(2).tolist(), c["hi"].round(2).tolist()], width=[round(float(x), 3) for x in c["w"]], **k)
    def slits():
        nonlocal m
        for c in find(m, "slit", SLIT): q = largest(m + fill(m, c))[0]; R["slits"].append(row(c, mm3=round(q.volume() - m.volume(), 3))); m = q

    def skins():
        nonlocal m
        for c in [] if n in KEEP else find(m, "skin", lim, .08):
            for beyond in (.1, .05):
                s = shave(m, c, beyond=beyond)
                if s.volume() < 1e-4: continue
                q, lost, _ = largest(m - s)
                if q.genus() > m.genus() or lost > .3 or s.volume() > 3.: continue      # would pierce the part or cost a piece beside it: stays in the list 'left'
                R["skins"].append(row(c, mm3=round(m.volume() - q.volume(), 3))); m = q; break
            else:
                if n in THICK: q = largest(m + fill(m, c, THICK[n], .5))[0]; R["skins"].append(row(c, mm3=round(m.volume() - q.volume(), 3))); m = q
    if n == "a_blade_tip":
        for c in blade_lips().decompose(): b = np.array((m ^ c).bounding_box()).reshape(2, 3); R["skins"].append(dict(mm2=0., at=b.mean(0).round(1).tolist(), box=b.round(2).tolist(), width=[0., .3, .6], mm3=round((m ^ c).volume(), 3), how="cheeks beside the slot cut off")); m = largest(m - c)[0]
    for f in (slits, skins) * 2: f()
    a, b = find(m, "slit", SLIT), find(m, "skin", SKIN, .08); R["left"] = ([row(c, kind="slit") for c in a] + [row(c, kind="skin", **({"why": KEEP[n]} if n in KEEP else {})) for c in b]); R.update(slit_after=round(sum(c["mm2"] for c in a), 2), skin_after=round(sum(c["mm2"] for c in b), 2), volume_after=round(m.volume(), 3), seconds=round(time.time() - t))
    m = clean(m); changed = bool(R["slits"] or R["skins"] or R["specks"]); q = m.to_mesh(); return n, (np.asarray(q.vert_properties, np.float32)[:, :3], np.asarray(q.tri_verts, np.uint32)) if changed else None, R


def owner(M, row):
    """STL of an armour part in the folder of its piece"""
    d = UB / M / "pieces" / row["piece"]; return d / next(p.get("file", f"{p['name']}.stl") for p in json.loads((d / "piece.json").read_text(encoding="utf-8"))["parts"] if p["name"] == row["name"])


def clean(m):
    """without loose specks and closed bubbles under 0.05 mm3"""
    q = m.to_mesh(); V, T = np.asarray(q.vert_properties, float)[:, :3], np.asarray(q.tri_verts); g = coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(V),) * 2); g = connected_components(g, directed=False)[1][T[:, 0]]; W = V[T]; v = np.bincount(g, np.einsum("ij,ij->i", W[:, 0], np.cross(W[:, 1], W[:, 2])) / 6); keep = (np.abs(v) >= .05)[g]
    if keep.all(): return m
    o = Man(mf.Mesh(V.astype(np.float32), T[keep].astype(np.uint32))); return o if o.volume() > 0 and abs(o.volume() - m.volume()) < .2 else m


def effective(M, done, n, old, f):
    """assemble.py cuts after it adds: what of the fill lies in the cut of another piece would vanish and could leave crumbs. Takes that out of the file f. -> mm3 that stay, mm3 taken out"""
    g = load(f); C = [load(UB / M / "pieces" / p / t) for p in json.loads((done / "assemble.json").read_text(encoding="utf-8"))["pieces"] for x in json.loads((UB / M / "pieces" / p / "piece.json").read_text(encoding="utf-8")).get("frame_edits", []) if x["part"] == n for t in x.get("subtract", [])]
    e = g - add(C); k = len(old.decompose()); keep = add(c for c in e.decompose() if c.volume() > 1e-4 and len((old + c).decompose()) <= k and (c - old).volume() > 1e-4); a, b = (g - old).volume(), (keep - old).volume()
    if b > 1e-3: save(keep, f)
    else: f.unlink()
    return round(b, 3), round(a - b, 3)


def stand(M, done, n, fr, e, to):
    """assemble.py tries every piece alone on the bare frame: a repair that lies on the boss of another piece would hang in the air there. The file of that boss is copied into the add list; its owner adds the same solid, so nothing changes.
    -> False if the entry still cannot stand alone"""
    F = load(UB / M / "frame/stl" / fr["file"]); G = {k: load(to / e[k][0]) for k in ("add", "subtract") if k in e};
    loose = [c for k in G for c in G[k].decompose() if (F ^ c).volume() < 1e-5]; have = []
    for p in json.loads((done / "assemble.json").read_text(encoding="utf-8"))["pieces"]:
        d = UB / M / "pieces" / p
        for x in json.loads((d / "piece.json").read_text(encoding="utf-8")).get("frame_edits", []):
            for t in x.get("add", []) if x["part"] == n and d != to else []:
                T = load(d / t)
                if any((T ^ c).volume() > 1e-5 for c in loose): name = t if t in x.get("paint", {}) else f"boss_{n}_{p}_{t}"; shutil.copyfile(d / t, to / name); e.setdefault("add", []).append(name); F = F + T; have.append(name)      # a painted file keeps its name: areas of the same name become one, else the pictures show lines between them
            if set(have) & set(x.get("paint", {})): own = {t: v for t, v in x["paint"].items() if t in have}; e["paint"] = {**own, **{t: v for t, v in e.get("paint", {}).items() if t not in own}}
    X = add([F, *([G["add"]] if "add" in G else [])]); n0 = sum(c.volume() > .05 for c in load(UB / M / "frame/stl" / fr["file"]).decompose()); n1 = sum(c.volume() > .05 for c in X.decompose()); meets = "subtract" not in G or (X ^ G["subtract"]).volume() > 1e-3; print("   ", n, "bosses copied:", have or "none", "| bodies alone", n1, "of", n0, "| cut meets", meets, flush=True)
    return n1 <= n0 and meets


def build(M, done, to, jobs=3, only=None):
    """done: the module assembled WITHOUT the print piece; to: the folder of the print piece"""
    from concurrent.futures import ProcessPoolExecutor, as_completed
    done, to = pathlib.Path(done), pathlib.Path(to); rows = {p["name"]: p for p in json.loads((done / "manifest.json").read_text(encoding="utf-8"))["parts"]}; frame = {p["name"] for p in json.loads((UB / M / "frame/manifest.json").read_text(encoding="utf-8"))["parts"]}
    todo = [(n, str(done / "stl" / p["file"]), None) for n, p in rows.items() if p["what"].startswith("resin") and not p.get("stub") and p.get("piece") not in SKIP and (not only or n in only)]; todo.sort(key=lambda j: -pathlib.Path(j[1]).stat().st_size); rep, edits = [], []
    mine = lambda n: not only or n in only                # with --only the other repairs stay as they are
    for f in [*to.glob("add_*.stl"), *to.glob("cut_*.stl"), *(to / "repaired").glob("*.stl")]: mine(f.stem.removeprefix("add_").removeprefix("cut_")) and f.unlink()
    for f in to.glob("boss_*.stl"): any(f.stem.startswith(f"boss_{n}_") for n in rows if mine(n)) and f.unlink()
    if only: rep = [r for r in json.loads((to / "repairs.json").read_text(encoding="utf-8")) if not mine(r["part"])]; edits = [e for e in json.loads((to / "piece.json").read_text(encoding="utf-8"))["frame_edits"] if not mine(e["part"])]
    (to / "repaired").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(jobs) as ex:
        for h in as_completed([ex.submit(repair, j) for j in todo]):
            n, a, R = h.result(); rep.append(R)
            if a is None: continue
            new = Man(mf.Mesh(*a)); old = load(done / "stl" / rows[n]["file"]); print(f"{n:20s} slits {sum(c['mm2'] for c in R['slits']):6.2f} -> {R['slit_after']:5.2f} mm2, skins cut {sum(c['mm2'] for c in R['skins']):5.2f}, left {R['skin_after']:5.2f}, specks {R['specks']}, volume {R['volume_before']} -> {R['volume_after']}, {R['seconds']} s", flush=True)
            if n in frame:
                e = dict(part=n); grow = new - old; gone = old - new
                if grow.volume() > 1e-3:
                    g = grow.simplify(.001).minkowski_sum(S(.04)) ^ new; f = to / f"add_{n}.stl"; save(add(q for q in g.decompose() if q.volume() > 1e-4), f); R["filled_mm3"], R["not_possible_mm3"] = effective(M, done, n, old, f)
                    if f.exists(): e["add"] = [f.name]
                if gone.volume() > 1e-3: g = gone.simplify(.001).minkowski_sum(S(.02)) - new; save(add(q for q in g.decompose() if q.volume() > 1e-4), to / f"cut_{n}.stl"); e["subtract"] = [f"cut_{n}.stl"]
                if n.startswith("t_spine_"): e["paint"] = {t: ["gunmetal", "spine_column"] for k in ("add", "subtract") for t in e.get(k, [])}      # painted parts: the repair gets the colour of the vertebrae
                if len(e) > 1: R["how"] = "frame edit"; edits.append(e); stand(M, done, n, rows[n], e, to) or print("   STILL HANGS IN THE AIR:", n)
            else:
                o = owner(M, rows[n]); f = to / f"repaired/{n}.stl"; shutil.copyfile(o, f); save(new, f); R.update(how="repaired STL", owner=f"{o.parent.name}/{o.name}", sha_before=sha(o), sha_after=sha(f))
                if sha(done / "stl" / rows[n]["file"]) != sha(o): print("   the module holds another shape than its piece folder:", n)
    p = to / "piece.json"; fin = json.loads(p.read_text(encoding="utf-8")).get("finished", False) if p.exists() else False
    p.write_text(json.dumps(dict(finished=fin, parts=[], frame_edits=sorted(edits, key=lambda e: e["part"]), steps=[]), indent=1), encoding="utf-8"); (to / "repairs.json").write_text(json.dumps(sorted(rep, key=lambda r: r["part"]), indent=1), encoding="utf-8")


def install(M, here, pieces_of=None):
    """repaired/*.stl into the folders of their owners. pieces_of: another folder of pieces, for a test. Refuses a part whose STL is not the one the repair was made from; the old file is kept in before/"""
    root = pathlib.Path(pieces_of or UB / M / "pieces"); bad = 0; (here / "before").mkdir(exist_ok=True) if not pieces_of else None
    for R in json.loads((here / "repairs.json").read_text(encoding="utf-8")):
        if R.get("how") != "repaired STL": continue
        f, new = root / R["owner"], here / f"repaired/{R['part']}.stl"; s = sha(f)
        if s == R["sha_after"]: print("  already there", R["owner"])
        elif s != R["sha_before"]: bad += 1; print("  NOT INSTALLED, the owner has another shape now, build again:", R["owner"])
        else: shutil.copyfile(f, here / f"before/{R['part']}.stl") if not pieces_of else None; shutil.copyfile(new, f); print("  installed", R["owner"])
    return bad


def main(M, here):
    if "--install" in sys.argv: sys.exit(1 if install(M, here, sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else None) else 0)
    build(M, sys.argv[sys.argv.index("--done") + 1], here, only=sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None)

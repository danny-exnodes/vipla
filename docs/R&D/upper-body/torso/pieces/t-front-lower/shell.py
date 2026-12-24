"""Shared by the t-front pieces: the surfaces of skins/torso/build.py, solids from expressions, room of the crunch joint, split pegs, saving."""
import importlib.util, json, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; TOR = HERE.parents[1]; UB = TOR.parent
CACHE = UB.parents[2] / "env/cache/upper-body/t-front"; CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("LSB_CACHE", str(UB.parents[2] / "env/cache/upper-body/lsb")); os.environ.setdefault("NUMBA_NUM_THREADS", "2")
sys.path[:0] = [str(UB / p) for p in ("contract", "tools", "skins/torso", "common")]
import lib, numpy as np, kit                                                   # lib sets low priority and 2 threads
from kit import X, Y, Z, vmax, vmin, smax, hypot, clip
mf = lib.mf; Man = mf.Manifold
_f = UB / "skins/torso/build.py"; _t = _f.read_text(encoding="utf-8"); _a = "    return P\n\n\ndef disc():"; assert _a in _t
S = importlib.util.module_from_spec(importlib.util.spec_from_file_location("torso_skin", _f)); exec(compile(_t.replace(_a, "    globals()['LOC'] = dict(locals())\n" + _a, 1), str(_f), "exec"), S.__dict__)
S.torso(); E = S.LOC                                                           # every surface and border the skins are made of, by its name there


def solid(e, lo, hi, pitch=.3, tol=.01):
    """Manifold of the expression e < 0 in a box."""
    m = kit.build([kit.Part("q", "white", "torso", e, list(lo), list(hi))], pitch, quiet=True)["q"]
    s = Man(mf.Mesh(m.v, m.t.astype(np.uint32))); assert s.status() == mf.Error.NoError; return s.simplify(tol)


A, B = S.on(S.STERN + 1.1, ("F", -2.8, 374), ("F", -3.1, 355)); L = float(np.linalg.norm(B - A)); AX = (B - A) / L; N = np.cross([1., 0, 0], AX); N = lib.unit(N * np.sign(N[1]))      # gold pin: ends, axis downwards, way out
skin = lambda n: lib.load(UB / f"skins/torso/stl/{n}.stl")
frame = lambda n: lib.load(TOR / f"frame/stl/{n}.stl")
box = lambda lo, hi: lib.box(lo, hi)
add = lib.add


def grown(m, r):
    """m thickened by r (sum of moved copies, a little less than r in some directions)."""
    d = np.r_[np.eye(3), -np.eye(3), np.array(list(np.ndindex(2, 2, 2))) * 1.1547 - .57735] * r
    return add([m.translate([float(v) for v in q]) for q in d])


def opened(m, r):
    """m without what is thinner than about 2 r."""
    d = np.r_[np.eye(3), -np.eye(3), np.array(list(np.ndindex(2, 2, 2))) * 1.1547 - .57735] * r; T = lambda q: [q.translate([float(v) for v in t]) for t in d]
    return m ^ add(T(Man.batch_boolean(T(m.simplify(.01)), mf.OpType.Intersect)))


def belly_room(gap=.35, step=1.25):
    """What the abdomen needs in the chest over crunch -25..15 (and one step more): skins and frame, thickened by gap. World position of the straight pose."""
    f = CACHE / f"belly_{gap}_{step}.stl"
    if f.exists(): return lib.load(f)
    A = [skin(n) for n in ("t_belly_1", "t_belly_2", "t_abdomen_side")]; A.append(lib.mirror(A[2]))
    B = json.loads((TOR / "frame/kinematics.json").read_text(encoding="utf-8")); n2 = {p["name"]: p.get("copies", 1) for p in json.loads((TOR / "frame/manifest.json").read_text(encoding="utf-8"))["parts"]}
    for n in B["bodies"]["abdomen"]["parts"]:
        p = TOR / f"frame/stl/{n}.stl"
        if p.exists(): A.append(frame(n)); A += [lib.mirror(A[-1])] if n2.get(n) == 2 else []
    o = []
    for m in A:
        g = grown(m.simplify(.04), gap); o.append(add([lib.put(g, lib.rot((0, 7.58, 323.5), (1, 0, 0), -d)) for d in np.arange(-26.25, 16.3, step)]).simplify(.02))
    r = add(o); lib.save(r, f); return r


def frame_mat(p, d, side):
    """4x4: local x = d, local z as near to side as possible, origin p."""
    return lib.pose(np.asarray(p, float), d, side)


def cyl(p, d, r, a, b, n=48):
    """Cylinder on the axis p + t d, t from a to b."""
    s = [1., 0, 0] if abs(lib.unit(d)[0]) < .8 else [0, 0, 1.]; return lib.put(lib.cyl(r, a, b, 0, n), frame_mat(p, d, s))


def split_peg(p, d, side, dia=2.0, length=4.0, catch=.12):
    """One split peg of the common library. d = way in (from the armour into the host), p = foot. Returns plug, hole, entry for peg_length.py."""
    import joints as J
    q = J.W.split_peg(np.eye(4), dia, length, catch); j = J._peg(q, "pegs"); M = frame_mat(p, d, side); c = J.split_pegs(6, dia, length, catch); e = J.peg_entries(c, M, "?")[0]
    return lib.put(_mf(j.parts["pegs"]), M), lib.put(_mf(j.cut["host"]), M), e


def _mf(m): return m if isinstance(m, Man) else Man(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))


def main_body(m, name, crumb=.3):
    q = sorted(m.decompose(), key=lambda s: -s.volume()); rest = sum(s.volume() for s in q[1:]); print(f"  {name}: {q[0].volume():.0f} mm3, {len(q) - 1} loose pieces {rest:.2f} mm3" + ("  <-- LOOK" if rest > crumb else "")); return q[0]


def save(folder, **parts):
    for n, m in parts.items(): lib.save(m, pathlib.Path(folder) / f"{n}.stl")


def measure(pegs, folder):
    """Free length and strain of the split pegs, measured on the saved STL files; written to pegs.json."""
    sys.path.insert(0, str(UB.parent / "shin-halves/final")); import peg_length
    q = peg_length.measured(pegs, pathlib.Path(folder)); (pathlib.Path(folder) / "pegs.json").write_text(json.dumps(q, indent=1, default=float), encoding="utf-8")
    for e in q: print(f"  peg {e['part']} {e['hook']}: free {e['free_length_mm']} mm of {e['L']}, strain {e['strain']} %")
    return q


def snap(pegs, part, host, n=0):
    q = [e for e in pegs if e["part"] == part]; return {"part": part, "hook": f"split pegs ({n or len(q)})", "bend_mm": round(q[0]["catch"] - .03, 2), "strain_percent": max(e["strain"] for e in q), "overlap_between": [[part, host]]}


def write_piece(folder, d):
    """piece.json; 'finished' keeps the value it has."""
    f = pathlib.Path(folder) / "piece.json"; old = json.loads(f.read_text(encoding="utf-8")).get("finished", False) if f.exists() else False; f.write_text(json.dumps({"finished": old, **d}, indent=1), encoding="utf-8")

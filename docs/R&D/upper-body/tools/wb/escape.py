"""Can a part leave without bending anything? Best-first search in small steps from the rest position, all neighbours present, hooks as printed.
A push in fixed directions misses ways round a corner; this search does not. Rigid shapes, no friction: a computer estimate, not a print test.

Material that already overlaps a neighbour at rest (crush ribs, pressed pins) is cut off the moving parts before the search. So a press fit never blocks,
and its volume never buys a way through a hook. If the parts then leave, only that press fit held them: 'friction_only'. A press fit has to grip, though: overlap that is gone
after a tiny shift is a part drawn a little into its seat, and holds nothing.

The steps lie on a square grid. A tight peg that stands at an angle to the grid cannot move on it at all, so the parts are also pushed straight along the ways of
the build order and along the walls that touch them; a push that gets further than the grid starts a second search on a grid turned to that way."""
import functools
import hashlib
import heapq
import importlib.metadata
import itertools
import json
import pathlib
import time
from types import SimpleNamespace

import numpy as np

from .kin import Mechanism, rot
from .model import CACHE, Model
from .pairs import _solid, low_priority  # noqa: F401  low_priority: initializer for pools of run()

TOL = 0.03                                                   # mm3 of new overlap with one neighbour that counts as blocked
TURN = 0.25                                                  # deg per turning step
MOST = 40                                                    # turning steps from rest about one axis at most
SHIFTS = (0.35, 1.2)                                         # mm; neighbours are cut to what a shift of this size can reach, larger shifts use the whole way
SMALL = 5000                                                 # triangles, pieces below this are not cut further
FINE = 0.004                                                 # mm, simplification of the shapes
LARGE = 0.005                                                # mm3 of overlap at rest from which a pair counts as a press fit; one short crush rib has 0.018
NUDGES = (0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1)          # mm; a pair that is free after such a shift was not pressed
MOVES = [(*m, 0, 0, 0) for m in itertools.product((-1, 0, 1), repeat=3) if any(m)]
TURNS = [m for m in MOVES if sum(map(abs, m)) == 1] + [(0,) * (3 + i) + (s,) + (0,) * (2 - i) for i in range(3) for s in (-1, 1)]


def posed(model, q, keep=()):
    """{solid: Manifold} at the joint angles q; parts that the build order leaves off (closing plug of the stand) are absent unless in 'keep'."""
    off = set((model.order or {}).get("parts_not_placed", [])) - set(keep)
    G = {n: g for n, g in model.solids.items() if n not in off}
    if not q:
        return G
    if not model.kin:
        raise ValueError("no kinematics.json: joint angles are not possible")
    T = Mechanism(model.kin).pose(q)
    return {n: g if np.allclose(M := T[model.body_of(n)], np.eye(4), atol=1e-12) else g.transform(M[:3]) for n, g in G.items()}


def _box(lo, hi):
    from manifold3d import Manifold
    return Manifold.cube(tuple(map(float, np.subtract(hi, lo)))).translate(tuple(map(float, lo)))


def _bb(g):
    b = np.array(g.bounding_box())
    return b[:3], b[3:]


def _cut(g, lo, hi):
    """g inside the box; untouched if it is inside already."""
    a, b = _bb(g)
    return g if (a >= lo).all() and (b <= hi).all() else g ^ _box(lo, hi)


def _meet(m, g, R):
    """m and g cut to where the other one can be after a shift of at most R per axis; None if there is nothing left."""
    for _ in range(2):
        a, b = _bb(m)
        g = _cut(g, a - R, b + R)
        if g.is_empty():
            return None
        a, b = _bb(g)
        m = _cut(m, a - R, b + R)
        if m.is_empty():
            return None
    return m, g


def _tiles(m, g, R):
    """g cut into boxes, each with the part of m that a shift of at most R per axis can bring into it: [(m piece, box, g piece, box, gap at rest)]. The overlaps of the pieces add up to the overlap
    of m and g, and a blocked position is known after one small piece instead of the whole shape."""
    out, todo = [], [(m, g)]
    while todo:
        x = _meet(*todo.pop(), R)
        if not x:
            continue
        m, g = x
        lo, hi = _bb(g)
        k = int((hi - lo).argmax())
        if m.num_tri() + g.num_tri() <= SMALL or hi[k] - lo[k] < 2 * R + 1:
            gap = m.min_gap(g, R * 3 ** .5 + 0.01)
            if gap <= R * 3 ** .5:
                out.append((m, _bb(m), g, (lo, hi), gap))
        else:
            todo += [(m, half) for half in g.split_by_plane(tuple(np.eye(3)[k].tolist()), float(lo[k] + hi[k]) / 2) if not half.is_empty()]
    return out


def _ways(model, names, q):
    """Straight ways out of the build order: for each part its first step that has one, turned with the part to the pose q."""
    T, D = Mechanism(model.kin).pose(q) if q else {}, []
    for n in names:
        for s in (model.order or {}).get("order", []):
            if s.get("way_out_world") and n.removeprefix("R_") in s["parts"]:
                d = np.array(s["way_out_world"], float)
                d = d / np.linalg.norm(d) * ([-1, 1, 1] if n not in model.parts else 1)
                D.append(T[model.body_of(n)][:3, :3] @ d if q else d)
                break
    return D


def _walls(mine, near, e=0.08, most=10):
    """Directions along two touching walls at once: cross products of the normals of what overlaps after a small shift. Pegs and slots of any direction give their axis."""
    N = []
    for n, g in near.items():
        for v in (*np.eye(3), *-np.eye(3)):
            w = mine[n].translate(tuple(map(float, v * e))) ^ g
            if w.volume() < TOL / 3:
                continue
            m = w.to_mesh()
            V, F = np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts)
            N.append(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
    if not N:
        return []
    N = np.concatenate(N)
    A = np.linalg.norm(N, axis=1)
    N, A = N[A > 1e-9] / A[A > 1e-9, None], A[A > 1e-9]
    top = []
    while len(top) < most and A.sum() > 1e-6:                # the largest wall first, then what is not parallel to it
        i = A.argmax()
        near_ = np.abs(N @ N[i]) > 0.9998                    # 1 deg
        v = (N[near_] * (A[near_] * np.sign(N[near_] @ N[i]))[:, None]).sum(0)
        top.append(v / np.linalg.norm(v))
        N, A = N[~near_], A[~near_]
        if not len(A):
            break
    D = []
    for a, b in itertools.combinations(top, 2):
        d = np.cross(a, b)
        if (n := np.linalg.norm(d)) > 0.2 and not any(abs(d @ x) / n > 0.99999 for x in D):
            D.append(d / n)
    return [s * d for d in D for s in (1, -1)]


def _grips(mine, near):
    """Does the overlap at rest hold the parts? Not if a tiny shift one way takes them out of all of it: a pressed pin has material on two sides."""
    for d in MOVES:
        d = np.array(d[:3], float) / np.linalg.norm(d[:3])
        for s in NUDGES:
            if all((mine[n].translate(tuple(map(float, d * s))) ^ g).volume() <= LARGE for n, g in near.items()):
                return False
    return True


def escape(model, names, q={}, turn=False, step=0.05, far=3.0, cap=30000, simplify=True):
    """Can the solids 'names', moving as one piece, get 'far' mm away at the pose q?
    out: yes, 'path' = matrices from rest to there | complete: every reachable position was tried, or a way out was found; False = 'cap' positions were not enough
    largest_shift: mm | stopped_by: neighbours, most frequent first; stoppers: all of them | friction_only: out, and nothing but the press fits 'press' held it
    touched: neighbours with material within tried_shift (mm per axis) of the parts, only these had a say
    simplify=False: the shapes are simplified already
    not_tested: parts without a usable solid, they may be neighbours. turn=True adds steps of 0.25 deg about the three axes, up to 10 deg; if a way goes on beyond that, 'complete' is False."""
    names = list(names)
    for n in names:
        if n not in model.solids:
            p = model.parts.get(n.removeprefix("R_"))
            raise ValueError(f"{n}: {p.problem if p and p.problem else 'no such part'}")
    G = posed(model, q, names)
    me = G[names[0]]
    for n in names[1:]:
        me = me + G[n]
    lo, hi = _bb(me)
    c = (lo + hi) / 2
    reach = far + 0.5 + (np.linalg.norm(hi - lo) / 2 * 3 ** .5 * np.radians(MOST * TURN) if turn else 0)
    order = []                                               # neighbours, the one that stops most often first
    for n, g in G.items():
        a, b = _bb(g)
        if n not in names and not ((a > hi + reach).any() or (b < lo - reach).any()):
            order.append(n)
    neighbours, press, tiles = len(order), {}, {}            # tiles: (neighbour, largest shift) -> pieces, the one that stopped last comes first

    def close(n, R):
        """The parts and neighbour n where they can meet within a shift of R per axis, material that overlaps at rest cut off; None if they cannot."""
        x = _meet(me, G[n], R)
        if not x or R <= SHIFTS[-1] and x[0].min_gap(x[1], R * 3 ** .5 + 0.01) > R * 3 ** .5:       # over long ways the gap costs more than it saves
            return None
        m, g = (s.simplify(FINE) for s in x) if simplify else x
        v = float((m ^ g).volume())
        if v > LARGE:
            press.setdefault(n, round(v, 3))
        m = m - g if v > 1e-6 else m
        return None if m.is_empty() or g.is_empty() else (m, g)

    def pieces(n, R):
        if (n, R) not in tiles:
            x = close(n, R)
            tiles[n, R] = [] if not x else _tiles(*x, R) if R <= SHIFTS[-1] else [(x[0], _bb(x[0]), x[1], _bb(x[1]), 0.0)]
        return tiles[n, R]

    first = {n: x for n in order if (x := close(n, SHIFTS[0]))}         # press fits and touching walls

    def place(k, R):
        M = np.eye(4)
        for i in range(3):
            if k[3 + i]:
                M = rot(c, np.eye(3)[i], k[3 + i] * TURN) @ M
        M[:3, 3] += R @ np.array(k[:3], float) * step
        return M

    def blocked(M):
        nonlocal most
        still = np.array_equal(M[:3, :3], np.eye(3))
        v = M[:3, 3]
        R = reach if turn else next(r for r in (*SHIFTS, far + 0.2) if np.abs(v).max() <= r)
        most, moved = max(most, R), float(np.linalg.norm(v))
        for i, n in enumerate(order):
            over, T = 0.0, pieces(n, R)
            for j, (m, A, g, B, gap) in enumerate(T):
                if still and (moved < gap or not ((A[0] + v < B[1]).all() and (B[0] < A[1] + v).all())):      # a shift smaller than the gap cannot close it
                    continue
                over += ((m.translate(tuple(map(float, v))) if still else m.transform(M[:3])) ^ g).volume()
                if over > TOL:
                    T.insert(0, T.pop(j))
                    order.insert(0, order.pop(i))
                    return n
        return ""

    zero, tried, best, by, most = (0,) * 6, 0, 0.0, {}, 0.0

    def search(R):
        """-> (path, every reachable position tried). A position is tested when its turn comes, not when it is found: a part that is free then walks straight out,
        and for a part that is held the same positions are tested as before."""
        nonlocal tried, best
        came, heap, n, cut = {zero: None}, [(0.0, zero)], 0, False
        while heap and n < cap:
            _, k = heapq.heappop(heap)
            if k != zero:
                n, tried = n + 1, tried + 1
                s = blocked(place(k, R))
                if s:
                    by[s] = by.get(s, 0) + 1
                    continue
                d = float(np.linalg.norm(k[:3])) * step
                best = max(best, d)
                if d >= far - 1e-9:
                    path = []
                    while k is not None:
                        path.append(place(k, R))
                        k = came[k]
                    return path[::-1], True
            for m in TURNS if turn else MOVES:
                t = tuple(x + y for x, y in zip(k, m))
                if max(map(abs, t[3:])) > MOST:
                    cut = True                               # it could turn on: not every position was tried
                elif t not in came:
                    came[t] = k
                    heapq.heappush(heap, (-float(np.linalg.norm(t[:3])) * step, t))
        return [], not heap and not cut

    path, complete = search(np.eye(3))
    done = [np.eye(3)[:, i] for i in range(3)]
    for d in () if path else [*_ways(model, names, q), *_walls({n: x[0] for n, x in first.items()}, {n: x[1] for n, x in first.items()})]:
        if max(abs(d @ e) for e in done) > 0.99999:          # 0.25 deg
            continue
        stop = min(best + 2 * step, far)
        M = np.eye(4)
        for s in np.arange(1, int(np.ceil(stop / step)) + 1) * step:
            M[:3, 3] = d * s
            tried += 1
            if s_ := blocked(M):
                by[s_] = by.get(s_, 0) + 1
                break
        else:                                                # further than the grid: search again on a grid with this way as an axis
            done.append(d)
            x = np.cross(d, np.eye(3)[np.abs(d).argmin()])
            x /= np.linalg.norm(x)
            path, all_ = search(np.column_stack([x, np.cross(d, x), d]))
            complete = complete and all_
            if path:
                complete = True
                break
    out = bool(path)
    raw = {n: x for n in first if out and press and (x := _meet(me, G[n], SHIFTS[0]))}         # with the overlap at rest, that first lacks
    grip = bool(raw) and _grips({n: x[0] for n, x in raw.items()}, {n: x[1] for n, x in raw.items()})
    return dict(out=out, complete=complete, path=path, largest_shift=round(best, 3), stopped_by=sorted(by, key=by.get, reverse=True)[:5], stoppers=sorted(by),
                friction_only=grip, press=press, positions=tried, neighbours=neighbours, touched=sorted(n for n in order if n in first or tiles.get((n, most), True)), tried_shift=most,
                 not_tested=sorted(p.name for p in model.parts.values() if not p.testable))


# ---------------------------------------------------------------- worker pool: solids cannot be pickled, so a job carries paths and the worker loads the shapes
def source(model):
    """What a worker needs to load the same model again: (root, cache, ((replaced part, STL), ...))"""
    home = pathlib.Path(model.root) / "stl"
    return str(model.root), str(model.cache or CACHE), tuple((n, str(p.file)) for n, p in model.parts.items() if p.file.parent != home)


def _job(model, shapes, names, against, far):
    """(names, far, shapes that can come near, ways of the build order) for unit_run; the straight pose. shapes = Engine.shape"""
    reach = far + 0.5                                        # as in escape()
    B = [_bb(model.solids[n]) for n in names]
    lo, hi = np.min([b[0] for b in B], 0), np.max([b[1] for b in B], 0)
    near = []
    for n in sorted(set(against) - set(names)):
        a, b = _bb(model.solids[n])
        if not ((a > hi + reach).any() or (b < lo - reach).any()):
            near.append(n)
    ways = [{"parts": s["parts"], "way_out_world": s["way_out_world"]} for s in (model.order or {}).get("order", []) if s.get("way_out_world") and any(n.removeprefix("R_") in s["parts"] for n in names)]
    return dict(names=list(names), far=far, near={n: list(shapes[n]) for n in near}, mine={n: list(shapes[n]) for n in names}, ways=ways)


def _still_true(model, job, r):
    """Does the remembered result r answer this job? Yes if every neighbour whose material came into play is unchanged, and every other new or changed one is further away than
    the largest shift that was tried."""
    if any(job["near"].get(n) != s for n, s in r["touched"].items()):
        return False
    far = r["tried_shift"] * 3 ** .5
    for n, s in job["near"].items():
        if r["near"].get(n) != s:
            a, b = _bb(model.solids[n])
            for u in job["names"]:
                lo, hi = _bb(model.solids[u])
                if (a - hi).max() < far and (lo - b).max() < far and model.solids[u].min_gap(model.solids[n], far + 0.01) <= far:
                    return False
    return True


def units(engine, asks):
    """asks = [(unit, against, far)]: can the solids of 'unit' (a tuple) leave as one piece in the straight pose if only the solids 'against' stand there?
    -> ({(unit, far): result}, number calculated). A changed part brings back only the searches in which it came into play. The four latest results of a unit are kept, so a change
    that is taken back costs nothing."""
    jobs = {(u, far): _job(engine.model, engine.shape, u, against, far) for u, against, far in asks}
    keys = {a: hashlib.blake2b(json.dumps([j["names"], j["mine"], j["ways"], j["far"], _version()]).encode(), digest_size=16).digest() for a, j in jobs.items()}
    old, out = engine.store.recall(keys.values()), {}
    for a, k in keys.items():
        hit = next((r for r in old.get(k, []) if _still_true(engine.model, jobs[a], r)), None)
        if hit:
            out[a] = hit
    todo = [a for a in jobs if a not in out]
    slow = lambda a: -max([r["seconds"] for r in old.get(keys[a], [])], default=1e3 * sum(engine.model.solids[n].num_tri() for n in a[0]))      # the longest first, unknown ones before
    new = engine.run(unit_run, {keys[a]: jobs[a] for a in sorted(todo, key=slow)}, remember=False)[0]
    for a in todo:
        out[a] = new[keys[a]]
        engine.store.remember(keys[a], [out[a], *old.get(keys[a], [])][:4])
    return out, len(todo)


@functools.cache
def _version():
    return [importlib.metadata.version("manifold3d"), hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()]


@functools.lru_cache(maxsize=600)
def _fine(shape, cache):
    return _solid(shape, cache).simplify(FINE)


def unit_run(cache, job):
    t = time.perf_counter()
    shapes = {**job["mine"], **job["near"]}
    solids = {n: _fine(tuple(s), cache) for n, s in shapes.items()}
    parts = {n: SimpleNamespace(name=n, testable=True) for n, (_, mirrored) in shapes.items() if not mirrored}
    r = escape(SimpleNamespace(solids=solids, parts=parts, kin=None, order=dict(order=job["ways"])), job["names"], far=job["far"], simplify=False)
    return {**r, "path": [M.tolist() for M in r["path"]], "seconds": round(time.perf_counter() - t, 2), "near": job["near"], "touched": {n: job["near"][n] for n in r["touched"]}}


_LAST = {}


def load(src, shas=()):
    """The model of source(); the last one is kept in this process as long as no shape changed."""
    key = (src, shas)
    if key not in _LAST:
        m = Model.load(src[0], src[1])
        for n, f in src[2]:
            m = m.replace(n, f)
        _LAST.clear()
        _LAST[key] = m
    return _LAST[key]


def job(model, names, **k):
    """Picklable; ex.map(run, [job(...), ...]) in a pool with initializer=low_priority."""
    return source(model), tuple(p.sha for p in model.parts.values()), tuple(names), k


def run(a):
    src, shas, names, k = a
    return escape(load(src, shas), names, **k)

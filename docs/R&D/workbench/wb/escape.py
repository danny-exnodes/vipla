"""Can a part leave without bending anything? Best-first search in small steps from the rest position, all neighbours present, hooks as printed.
A push in fixed directions misses ways round a corner; this search does not. Rigid shapes, no friction: a computer estimate, not a print test.

Material that already overlaps a neighbour at rest (crush ribs, pressed pins) is cut off the moving parts before the search. So a press fit never blocks,
and its volume never buys a way through a hook. If the parts then leave, only that press fit held them: 'friction_only'. A press fit has to grip, though: overlap that is gone
after a tiny shift is a part drawn a little into its seat, and holds nothing.

The steps lie on a square grid. A tight peg that stands at an angle to the grid cannot move on it at all, so the parts are also pushed straight along the ways of the build order and in all
other directions (_Pushes); a push that gets further than the grid starts a second search on a grid turned to that way.

Again after a change: the search is the same one, but it does not measure again what it knows. A remembered answer is a list of facts, each about one neighbour at one place: it stops the parts there, or it
does not. A fact holds as long as that neighbour and the parts have the same shape. So what is remembered changes the time, never the answer. Only a way out is taken over as a whole: it is tested, and
free is free."""
import base64
import collections
import functools
import hashlib
import heapq
import importlib.metadata
import itertools
import json
import math
import pathlib
import time
import zlib
from dataclasses import dataclass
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
WALLS = 150                                                  # touching walls whose common directions are tried, the largest ones
SLOTS = 30                                                   # of them, those in whose plane ways are tried
EXACT = 0.012                                                # in cells of directions smaller than this the exact ways along the walls are tried
LEAST = 0.003                                                # smallest cell of directions; 0.17 deg
TRIES = 60                                                   # exact ways tried in one cell
KEEP = 6                                                     # answers remembered for each question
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


def _faces(m, g, e=0.08):
    """Normals, as long as the area, of what m and g have in common after a small shift along each axis: the walls that touch."""
    N = [np.zeros((0, 3), np.float32)]
    for v in (*np.eye(3), *-np.eye(3)):
        w = m.translate(tuple(map(float, v * e))) ^ g
        if w.volume() < TOL / 3:
            continue
        q = w.to_mesh()
        V, F = np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts)
        N.append(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).astype(np.float32))
    return np.concatenate(N)


def _normals(faces, same, most):
    """The directions of the touching walls (rows of _faces) with their areas, the largest first. Normals that differ by less than 'same' (cosine) are one wall. The rows are sorted first: the answer must
    not depend on the order or the names of the neighbours they come from."""
    N = np.concatenate([np.zeros((0, 3)), *faces]).astype(float)
    A = np.linalg.norm(N, axis=1)
    N, A = N[A > 1e-9], A[A > 1e-9]
    i = np.lexsort((*N.T, A))[::-1]
    N, A, top, size = N[i] / A[i, None], A[i], [], []
    while len(top) < most and A.sum() > 1e-6:                # the largest wall first, then what is not parallel to it
        i = A.argmax()
        near = np.abs(N @ N[i]) > same
        v = (N[near] * (A[near] * np.sign(N[near] @ N[i]))[:, None]).sum(0)
        top.append(v / np.linalg.norm(v))
        size.append(A[near].sum())
        N, A = N[~near], A[~near]
    return np.array(top).reshape(-1, 3), np.array(size)


class _Walls:
    """The exact ways along the walls. A tight peg leaves only along two of its walls at once, so its way is the cross product of two normals; between two parallel walls every way in their plane is one.
    faces() is called when it is needed first: for most questions _around() is through before."""
    def __init__(self, faces):
        self.faces = faces

    @functools.cached_property
    def normals(self):
        return _normals(self.faces(), 1 - 5e-7, WALLS)       # 0.06 deg: a mean of two walls would be no way along either

    def rough(self):
        """The common ways of the ten largest walls; here walls that differ by less than 1 deg are one"""
        done = []
        for a, b in itertools.combinations(_normals(self.faces(), 0.9998, 10)[0], 2):
            d = np.cross(a, b)
            if (n := np.linalg.norm(d)) > 0.2 and not any(abs(d @ x) / n > 0.99999 for x in done):
                done.append(d / n)
                yield from (d / n, -d / n)

    @functools.cached_property
    def ways(self):
        """Along two walls, the largest walls first"""
        N, A = self.normals
        i, j = np.triu_indices(len(N), 1)
        D = np.cross(N[i], N[j])
        n = np.linalg.norm(D, axis=1)
        k = np.flatnonzero(n > 0.02)
        k = k[np.argsort(-np.minimum(A[i], A[j])[k] * n[k], kind="stable")]
        D = D[k] / n[k, None]
        _, first = np.unique(np.round(D * np.sign(D[np.arange(len(D)), np.abs(D).argmax(1)])[:, None], 5), axis=0, return_index=True) if len(D) else (0, [])
        D = D[np.sort(first)] if len(D) else D
        return np.concatenate([D, -D], axis=1).reshape(-1, 3)

    def near(self, c, r):
        """Exact ways less than r away from the direction c, the largest walls first. Many walls of a round pin have nearly the same way: three of a kind are enough."""
        D, N, out = self.ways, self.normals[0][:SLOTS], []
        flat = [c - (c @ n) * n for n in N if abs(c @ n) < r]
        for d in [*D[np.linalg.norm(D - c, axis=1) < r], *(d / np.linalg.norm(d) for d in flat)]:
            if sum(np.linalg.norm(d - x) < 5e-4 for x in out[-TRIES:]) < 3:
                out.append(d)
                if len(out) == TRIES:
                    break
        return out

    def axes(self, d):
        """A grid with d as its third axis. The first one stands on a wall along d, if there is one: then the grid can also move in the plane of that wall."""
        N = self.normals[0]
        i = np.flatnonzero(np.abs(N @ d) < 2e-3)
        x = N[i[0]] if len(i) else np.eye(3)[np.abs(d).argmin()]
        x = x - (x @ d) * d if len(i) else np.cross(d, x)
        x /= np.linalg.norm(x)
        return np.column_stack([x, np.cross(d, x), d])


def _grips(names, pair, old=None, known=()):
    """Does the overlap at rest hold the parts? Not if a tiny shift one way takes them out of all of it: a pressed pin has material on two sides.
    pair(neighbour) = (parts, neighbour) cut to where they meet. -> (answer, why): why = for every shift the neighbour that still grips, or the number of the shift that frees the parts.
    old: the 'why' of an earlier answer; only pairs that are not in 'known' are tested again for it."""
    shifts = [tuple(map(float, np.array(d[:3]) / np.linalg.norm(d[:3]) * s)) for d in MOVES for s in NUDGES]
    grip = lambda n, v: (pair(n)[0].translate(v) ^ pair(n)[1]).volume() > LARGE
    if isinstance(old, int) and not any(grip(n, shifts[old]) for n in names if n not in known):
        return False, old
    held, last = [], list(names)
    for i, v in enumerate(shifts):
        n = old[i] if isinstance(old, list) else None
        if n not in names or n not in known:
            n = next((n for n in last if grip(n, v)), None)
            if n is None:
                return False, i
            last.insert(0, last.pop(last.index(n)))
        held.append(n)
    return True, held


# ---------------------------------------------------------------- the parts among their neighbours
class _Room:
    """The parts 'me', moving as one piece, and the solids that may stand round them. G: name -> solid, asked for only when it is needed. enter() begins a question; what was cut for one serves the next."""
    def __init__(self, me, G, step=0.05, turn=False, simplify=True):
        self.me, self.G, self.step, self.turn, self.simplify = me, G, step, turn, simplify
        self.lo, self.hi = _bb(me)
        self.centre = (self.lo + self.hi) / 2
        self.cuts, self.tiles, self.press = {}, {}, {}       # cuts: (neighbour, largest shift) -> close(); tiles: the same -> pieces, the one that stopped last comes first
        self.still = {}                                      # the same pieces in the order in which they were cut

    def enter(self, box, far):
        """box: name -> (low, high corner) of every neighbour that stands there now; far: mm to get away"""
        self.box, self.far, self.most, self.tests, self.hit = box, far, 0.0, 0, None
        self.longest = _reach(far, self.lo, self.hi, self.turn) if self.turn else far + 0.2
        self.order = list(box)                               # the neighbour that stops most often comes first

    def apart(self, n, R):
        """True if their boxes alone show that a shift of R per axis cannot bring neighbour n and the parts together."""
        a, b = self.box[n]
        return bool((a > self.hi + R).any() or (b < self.lo - R).any())

    def meet(self, n, R):
        """The parts and neighbour n where they can meet within a shift of R per axis; None if they cannot."""
        return None if self.apart(n, R) else _meet(self.me, self.G[n], R)

    def close(self, n, R):
        """The same with the material that overlaps at rest cut off."""
        if (n, R) not in self.cuts:
            self.cuts[n, R] = self._close(n, R)
        return self.cuts[n, R]

    def _close(self, n, R):
        x = self.meet(n, R)
        if not x or R <= SHIFTS[-1] and x[0].min_gap(x[1], R * 3 ** .5 + 0.01) > R * 3 ** .5:       # over long ways the gap costs more than it saves
            return None
        m, g = (s.simplify(FINE) for s in x) if self.simplify else x
        v = float((m ^ g).volume())
        if v > LARGE:
            self.press.setdefault(n, round(v, 3))
        m = m - g if v > 1e-6 else m
        return None if m.is_empty() or g.is_empty() else (m, g)

    def pieces(self, n, R, few=False):
        """few: only some positions will be tested, small tiles would cost more than they save"""
        if (n, R) in self.tiles:
            return self.tiles[n, R]
        x = self.close(n, R)
        whole = [(x[0], _bb(x[0]), x[1], _bb(x[1]), 0.0)] if x else []
        if few:
            return whole
        self.tiles[n, R] = _tiles(*x, R) if x and R <= SHIFTS[-1] else whole
        self.still[n, R] = tuple(self.tiles[n, R])
        return self.tiles[n, R]

    def place(self, k, axes):
        """Where the parts are at the grid position k (three shifts, three turns)."""
        M = np.eye(4)
        for i in range(3):
            if k[3 + i]:
                M = rot(self.centre, np.eye(3)[i], k[3 + i] * TURN) @ M
        M[:3, 3] += axes @ np.array(k[:3], float) * self.step
        return M

    def reach(self, v):
        """The largest shift per axis for which the shapes are cut, at a shift v"""
        return self.longest if self.turn else next(r for r in (*SHIFTS, self.longest) if np.abs(v).max() <= r)

    def free(self, way, names):
        """Do these neighbours let the parts through all positions of the way?"""
        R = max(self.reach(M[:3, 3]) for M in way)
        return not any(self.blocked(M, only=names, R=R) for M in way)

    def blocked(self, M, only=None, first=None, R=None):
        """The neighbour that stops the parts at M, "" if none does. only: ask these neighbours and no others; first: ask this one before the others; R: a few tests with the shapes cut for this shift.
        hit: (volume, surface) of one piece of what was in the way the last time."""
        still, few = np.array_equal(M[:3, :3], np.eye(3)), R is not None
        v = M[:3, 3]
        R = R or self.reach(v)
        self.most, self.tests, moved = max(self.most, R), self.tests + 1, float(np.linalg.norm(v))
        if first in self.box:
            self.order.insert(0, self.order.pop(self.order.index(first)))
        for i, n in enumerate(self.order):
            if only is not None and n not in only:
                continue
            over, T = 0.0, self.pieces(n, R, few)
            for j, (m, A, g, B, gap) in enumerate(T):
                if still and (moved < gap or not ((A[0] + v < B[1]).all() and (B[0] < A[1] + v).all())):      # a shift smaller than the gap cannot close it
                    continue
                w = (m.translate(tuple(map(float, v))) if still else m.transform(M[:3])) ^ g
                over += w.volume()
                if over > TOL:
                    self.hit = w.volume(), w.surface_area()
                    T.insert(0, T.pop(j))
                    self.order.insert(0, self.order.pop(i))
                    return n
        return ""

    def stop(self, v, n, want):
        """How far round the shift v neighbour n surely still stops the parts, mm; 0 if it does not stop them at v. A shift by x takes at most x times half its surface from a body.
        want: more than this is enough, the rest is not measured then. The pieces come in a fixed order: the number must not depend on what was asked before."""
        R, r = self.reach(v), 0.0
        self.most, self.tests = max(self.most, R), self.tests + 1
        far, at, W = float(np.linalg.norm(v)), tuple(map(float, v)), []
        for m, A, g, B, gap in self.pieces(n, R) and self.still[n, R]:
            if far < gap or not ((A[0] + v < B[1]).all() and (B[0] < A[1] + v).all()):
                continue
            w = m.translate(at) ^ g
            if (x := w.volume()) > 0:
                W.append((x, w.surface_area()))
                W.sort(key=lambda w: -w[0] / w[1])           # the pieces that give the largest r are the first ones in this order
                V = S = 0.0
                for x, a in W:
                    V, S = V + x, S + a
                    r = max(r, 2 * (V - TOL) / S)
                if r > want:
                    break
        return r

    def touches(self, n, first):
        """Has neighbour n material within the largest shift that was tried?"""
        k = n, self.most
        return n in first or bool(self.tiles[k] if k in self.tiles else self.cuts[k] if k in self.cuts else not self.apart(*k))


def _reach(far, lo, hi, turn):
    return far + 0.5 + (np.linalg.norm(hi - lo) / 2 * 3 ** .5 * np.radians(MOST * TURN) if turn else 0)


# ---------------------------------------------------------------- one grid
ZERO = (0,) * 6


def _steps(k):
    """Distance of a grid position from rest, in steps"""
    return math.sqrt(k[0] * k[0] + k[1] * k[1] + k[2] * k[2])


def _way(came, k):
    way = []
    while k is not None:
        way.append(k)
        k = came[k]
    return way[::-1]


@dataclass
class _Grid:
    """The positions of one square grid that the parts can reach, 'inside', and round them the border: position -> neighbours that stop the parts there, see _stoppers. That is the whole proof that they
    are held: every step out of 'inside' ends in the border. way: to the one furthest away; out: does the way lead 'far' away?"""
    axes: np.ndarray
    inside: set
    border: dict
    way: list
    out: bool = False
    complete: bool = True

    def pack(self):
        names = sorted(set(self.border.values()))
        rows = [(*k[:3], names.index(n)) for k, n in self.border.items()]
        return dict(axes=self.axes.tolist(), names=names, inside=_pack([k[:3] for k in self.inside], "<i2"), border=_pack(rows, "<i2"), way=[k[:3] for k in self.way])

    @classmethod
    def unpack(cls, d):
        full = lambda k: (*k, 0, 0, 0)
        return cls(np.array(d["axes"]), {full(k) for k in _unpack(d["inside"], "<i2", 3).tolist()}, {full(k): d["names"][n] for *k, n in _unpack(d["border"], "<i2", 4).tolist()}, [full(k) for k in d["way"]])


def _pack(rows, kind):
    return base64.b64encode(zlib.compress(np.array(rows, kind).tobytes())).decode()


def _unpack(text, kind, width):
    return np.frombuffer(zlib.decompress(base64.b64decode(text)), kind).reshape(-1, width)


class _Company:
    """Who has to come along if the parts leave after all. 'fixed': neighbours that stay where they are. Where one of them stops the parts, no company gets past. Where only others do, every company that
    gets past has all of those in it. sets: these sets of others, without those that contain another one: whoever takes the larger one along has the smaller one with him.
    enough: a place where one of these stops the parts tells nothing new, so nobody asks who else does."""
    def __init__(self, box, fixed):
        self.enough, self.others, self.sets = {n for n in box if n in fixed}, [n for n in box if n not in fixed], []

    def add(self, names):
        new = frozenset(names)
        if not any(s <= new for s in self.sets):
            self.sets = [s for s in self.sets if not new <= s] + [new]
            if len(new) == 1:
                self.enough |= new


def _stoppers(room, M, was, known, company):
    """The neighbours that stop the parts at M: () none; (n,) n does, and who else is not asked; (*names, "") these and no others.
    was: the same from an earlier answer, None if it does not know the place. It holds for the neighbours in 'known'."""
    was = (None,) if was is None else was
    told = known if not was or was[-1] == "" else ()         # of these it is known whether they do
    yes = {n for n in was if n in known}
    if n := next((n for n in was if n in yes and n in company.enough), None):
        return n,
    if n := room.blocked(M, only=company.enough.difference(told)):
        return n,
    names = [n for n in company.others if n not in company.enough and (n in yes or n not in told and room.blocked(M, only={n}))]
    if names:
        company.add(names)
        return *names, ""
    return ()


def _search(room, axes, cap, company, old=None, known=()):
    """Best-first search from rest. A position is tested when its turn comes, not when it is found: a part that is free then walks straight out, and for a part that is held the same positions
    are tested as before. old: a _Grid with the same axes from an earlier answer; what it says about the neighbours in 'known' is not tested again."""
    came, heap, inside, border, cut, end = {ZERO: None}, [(0.0, ZERO)], {ZERO}, {}, False, ZERO
    while heap and len(inside) + len(border) <= cap:
        _, k = heapq.heappop(heap)
        if k != ZERO:
            was = old and (() if k in old.inside else old.border.get(k))
            if names := _stoppers(room, room.place(k, axes), was, known, company):
                border[k] = names
                continue
            inside.add(k)
            end = max(end, k, key=_steps)
            if _steps(k) * room.step >= room.far - 1e-9:
                return _Grid(axes, inside, border, _way(came, k), out=True)
        for m in TURNS if room.turn else MOVES:
            t = tuple(x + y for x, y in zip(k, m))
            if max(map(abs, t[3:])) > MOST:
                cut = True                                   # it could turn on: not every position was tried
            elif t not in came:
                came[t] = k
                heapq.heappush(heap, (-_steps(t), t))
    return _Grid(axes, inside, border, _way(came, end), complete=not heap and not cut)


# ---------------------------------------------------------------- straight pushes in all directions
def _corner(f, u, v):
    p = np.array([u, v, 1.0]) if f < 3 else np.array([u, v, -1.0])
    return np.roll(p, f % 3 + 1) / np.linalg.norm(p)


@functools.lru_cache(maxsize=20000)
def _cell(f, i, j, k):
    """A square on side f of a cube round the rest position, i, j of 2^k x 2^k: (middle, largest distance of its directions from the middle)"""
    h = 2.0 ** -k
    u, v = (2 * i + 1) * h - 1, (2 * j + 1) * h - 1
    c = _corner(f, u, v)
    return c, max(float(np.linalg.norm(_corner(f, u + a * h, v + b * h) - c)) for a in (-1, 1) for b in (-1, 1))


class _Pushes:
    """Can the parts be pushed straight away from rest, in any direction whatever? The walls alone do not tell: a round pin has more of them than can be tried two by two. So the sphere of directions is cut
    into cells. What stops the parts at one place stops them in a ball round it (_Room.stop); a cell inside such a ball is done, the others are cut smaller. An open direction is always in a cell that is
    left, however small the opening is. For a tight peg it is one single direction, which no middle of a cell hits: in small cells the exact ways along the walls are tried.
    Which neighbour is asked first decides which balls there are. So that the same cells are cut whatever is remembered and whatever the neighbours are called, the order begins with where they are and
    then follows the answers. old: facts of an earlier answer about the neighbours in 'known'."""
    def __init__(self, room, company, walls, old=(), known=()):
        self.room, self.company, self.walls, self.known = room, company, walls, known
        self.order, self.balls, self.many = sorted(room.box, key=lambda n: [*map(float, room.box[n][0]), *map(float, room.box[n][1])]), np.zeros((64, 5)), 0
        self.end = int(np.ceil(room.far / room.step - 1e-9))  # step that counts as away
        self.last = self.deep = 1                            # step at which something was in the way the last time; the same for a smallest cell
        self.old, self.facts, self.shut, self.closed, self.by = dict(old), {}, set(), set(), collections.Counter()
        self.settled = True                                  # is every direction stopped before it is out? If not, nobody may say that the parts are held

    def stop(self, d, k, n, r=0.0):
        """_Room.stop for neighbour n after k steps along d, if it is more than r (part of a unit) times the shift"""
        v = d * (k * self.room.step)
        if not self.room.pieces(n, self.room.reach(v)):
            return 0.0
        key = (*np.round(v * 1e6).astype(int).tolist(), int(r > 0), n)
        if key not in self.facts:
            self.facts[key] = self.old[key] if n in self.known and key in self.old else float(np.float32(self.room.stop(v, n, r * k * self.room.step)))
        return self.facts[key]

    def _first(self, names, d, steps, r=0.0):
        """One of the neighbours 'names' that stops the parts after one of these steps, in all directions up to r beside d"""
        order = self.order
        for k in steps:
            for n in [n for n in order if n in names]:
                x = self.stop(d, k, n, r)
                if x and r and n in self.company.enough:
                    self._ball(d, k * self.room.step, x)
                if x > r * k * self.room.step:
                    order.insert(0, order.pop(order.index(n)))
                    self.last = k
                    self.by[n] += 1
                    return n

    def _ball(self, d, s, x):
        if self.many == len(self.balls):
            self.balls = np.concatenate([self.balls, np.zeros_like(self.balls)])
        self.balls[self.many] = *(d * s), s, x
        self.many += 1

    def _covered(self, c, r):
        """Does one ball of a neighbour in 'enough' stop the parts in all directions up to r beside c?"""
        a = self.balls[:self.many]
        return bool((np.linalg.norm(a[:, :3] - a[:, 3:4] * c, axis=1) + a[:, 3] * r < a[:, 4] * (1 - 1e-6)).any())

    def _stopped(self, d, steps, r=0.0):
        if self._first(self.company.enough, d, steps, r):
            return True
        names = [n for n in self.company.others if n not in self.company.enough and self._first({n}, d, steps, r)]
        if names:
            self.company.add(names)
        return bool(names)

    def open(self, d, most):
        """Can the parts be pushed 'most' steps along d? The step that stopped them the last time comes first, then the last ones: they are the deepest in the obstacle."""
        if d.tobytes() in self.shut:
            return False
        if self._covered(d, 0.0) or self._stopped(d, [*([self.last] if self.last <= most else []), *range(most, 0, -1)]):
            self.shut.add(d.tobytes())
            return False
        return True

    def further(self, most, done):
        """A direction in which the parts can be pushed 'most' steps, or None. done: directions that are not wanted again. The order of the cells is fixed and a cell with an open direction is never done, so
        it is always the same one."""
        self.settled = True
        cells, steps = [(f, i, j, 2) for f in range(6) for i in range(4) for j in range(4)], sorted({most, most // 2, most // 4} - {0}, reverse=True)
        new = lambda d: not any(d @ e > 0 and np.linalg.norm(np.cross(d, e)) < 1e-4 for e in done)
        while cells:
            smaller = []
            for cell in cells:
                c, r = _cell(*cell)
                if cell in self.closed or self._covered(c, r):
                    continue
                if self._stopped(c, steps, r):
                    self.closed.add(cell)
                    continue
                free = not any(self.stop(c, k, n, r) for k in steps for n in self.room.box) and self.open(c, most) and new(c)
                if free or r < EXACT:
                    ways = [d for d in self.walls.near(c, r) if self.open(d, most) and new(d)]
                    if ways:
                        return max(ways, key=lambda d: self._length(d, most))
                    if free:
                        return c
                if r > LEAST:
                    f, i, j, k = cell
                    smaller += [(f, 2 * i + a, 2 * j + b, k + 1) for a in (0, 1) for b in (0, 1)]
                else:
                    self.open(c, most)                       # who has to come along in this direction?
                    if self._stopped(c, [self.deep, *range(1, self.end + 1)], r):
                        self.deep = self.last
                    else:                                    # too small to go on, and at no step of the whole way something stops all of its directions
                        self.settled = False
            cells = smaller

    def _length(self, d, most):
        """How many steps the parts can be pushed along d, 'most' of them are known to be free"""
        while most < self.end and not self.room.blocked(_shift(d * ((most + 1) * self.room.step))):
            most += 1
        return most

    def pack(self):
        names = sorted({k[-1] for k in self.facts})
        return dict(by=names, places=_pack([(*k[:-1], names.index(k[-1])) for k in self.facts], "<i4"), stops=_pack(list(self.facts.values()), "<f4"))

    @staticmethod
    def unpack(proof):
        if not proof.get("by"):
            return {}
        return {(*k, proof["by"][n]): r for (*k, n), r in zip(_unpack(proof["places"], "<i4", 5).tolist(), _unpack(proof["stops"], "<f4", 1)[:, 0].tolist())}


# ---------------------------------------------------------------- the whole answer
def _wide(got):
    """How far a push has to get to be worth a grid, if the grids get 'got' far. The deeper the parts are pushed into an obstacle, the larger is the part of all directions that one test settles. While that
    is enough the push stays where the shapes are cut smallest."""
    return SHIFTS[0] if got <= 0.25 else 1.5 * got + 0.3


def _leave(room, ways, cap, faces, company, proof, known):
    """-> (grids, pushes, mm). First the grid along the axes. Then a grid along every way of the build order and along the ways of the largest walls on which a push gets two steps further than everything so
    far. Then one along any other direction, as long as there is one in which a push gets clearly further (_wide). So in the end the parts are not only stopped on the grids: no straight push in whatever
    direction gets them away. proof: of an earlier answer, for the neighbours in 'known'."""
    known, before = known if proof else (), [_Grid.unpack(g) for g in proof.get("grids", [])]
    walls = _Walls(faces)
    pushes = _Pushes(room, company, walls, _Pushes.unpack(proof), known)
    search = lambda axes: _search(room, axes, cap, company, next((g for g in before if np.array_equal(g.axes, axes)), None), known)
    grids, done = [search(np.eye(3))], []
    got = _steps(grids[0].way[-1]) * room.step
    ways = itertools.chain(ways, walls.rough())              # the walls are looked at only when the build order is through
    while not grids[-1].out:
        most = int(np.ceil(min(got + 2 * room.step, room.far) / room.step - 1e-9))
        if (d := next((d for d in ways if pushes.open(d, most)), None)) is None:
            most = max(most, int(min(_wide(got), room.far) / room.step + 1e-9))
            if (d := pushes.further(most, done)) is None:
                break
        done.append(d)                                       # further than the grids: search again on a grid with this way as an axis
        axes = walls.axes(d)
        if most * room.step >= room.far - 1e-9:
            straight = [(0, 0, k, 0, 0, 0) for k in range(most + 1)]
            grids.append(_Grid(axes, set(straight), {}, straight, out=True))
        else:
            grids.append(search(axes))
        got = max(got, most * room.step, _steps(grids[-1].way[-1]) * room.step)
    return grids, pushes, got


def _answer(room, ways, cap=30000, grip=True, old=(), fixed=None):
    """What escape() returns, but the path in 'proof' and without 'not_tested'. proof: what the same question can be answered from for other shapes: the path, or grids and pushes; the walls; what grips.
    old: earlier answers with the neighbours that are the same as then (none if the parts themselves are not), the one to try first in front. grip=False: 'friction_only' of parts with a press fit
    stays open (None). fixed: neighbours that stay where they are, None = all. company: if the parts are held, each entry a set of others; whatever leaves together with the parts contains one of
    them. That is so for ways on the grids and for straight ones; stoppers are only the names that came up."""
    was, known, path = {}, set(), []
    for r, same in old:                                      # out by the old way?
        P = [_shift(v) for v in r["proof"]["path"]]
        if P and room.free(P[1:], set(room.box) - same):
            was, known, path = r, same, P
            break
    if not path:
        was, known = next(((r, same) for r, same in old if not r["out"]), ({}, set()))
    proof = was.get("proof", {})
    first = {}                                               # neighbours that touch or press -> parts and neighbour cut to where they meet; None: as in the old answer
    for n in room.box:
        if n in known:
            first.update({n: None} if n in proof["first"] else {})
        elif x := room.close(n, SHIFTS[0]):
            first[n] = x
    faces = {n: proof["faces"][n] for n in first if n in known and n in proof["faces"]}

    def walls():
        for n, x in first.items():
            if n not in faces:
                faces[n] = _pack(_faces(*(x or room.close(n, SHIFTS[0]))), "<f4")
        return [_unpack(faces[n], "<f4", 3) for n in first]

    company = _Company(room.box, room.box if fixed is None else fixed)
    if path:
        grids, out, complete, best, by = [], True, True, was["largest_shift"], dict.fromkeys(was["stoppers"], 1)
    else:
        grids, pushes, got = _leave(room, ways, cap, walls, company, proof, known)
        out, best = grids[-1].out, round(got, 3)
        complete = out or pushes.settled and all(g.complete for g in grids)
        path = [room.place(k, grids[-1].axes) for k in grids[-1].way] if out else []
        by = pushes.by + collections.Counter(n for g in grids for names in g.border.values() for n in names if n)
    press = {n: v for n in room.box if (v := was["press"].get(n) if n in known else room.press.get(n))}
    friction, why = False, None
    if out and press:
        friction, why = _grips(list(first), functools.cache(lambda n: room.meet(n, SHIFTS[0])), proof.get("why"), known) if grip else (None, None)
    if known:
        room.most = max(room.most, was["tried_shift"])
    touched = [n for n in room.box if (n in was["touched"] if n in known and room.most == was["tried_shift"] else room.touches(n, first))]
    proof = dict(path=[M[:3, 3].tolist() for M in path], first=list(first), faces={} if out else faces, why=why, **({} if out or room.turn else pushes.pack()),
                 grids=[] if out or room.turn else [g.pack() for g in grids])
    return dict(out=out, complete=complete, path=path, largest_shift=best, stopped_by=sorted(by, key=by.get, reverse=True)[:5], stoppers=sorted(by), friction_only=friction, press=press,
                company=[] if out else sorted(map(sorted, company.sets)), positions=sum(len(g.inside) - 1 + len(g.border) for g in grids) or len(path) - 1, tests=room.tests, neighbours=len(room.box),
                touched=sorted(touched), tried_shift=room.most, proof=proof)


def _shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def escape(model, names, q={}, turn=False, step=0.05, far=3.0, cap=30000, simplify=True):
    """Can the solids 'names', moving as one piece, get 'far' mm away at the pose q?
    out: yes, 'path' = matrices from rest to there | complete: every reachable position and every direction was settled, or a way out was found; False = 'cap' positions were not enough, or a direction is so nearly
    open that the smallest cell does not decide
    largest_shift: mm | stopped_by: neighbours found in the way, most frequent first; stoppers: all that were found | friction_only: out, and nothing but the press fits 'press' held it
    touched: neighbours with material within tried_shift (mm per axis) of the parts, only these had a say
    simplify=False: the shapes are simplified already
    not_tested: parts without a usable solid, they may be neighbours. turn=True adds steps of 0.25 deg about the three axes, up to 10 deg; if a way goes on beyond that, 'complete' is False."""
    names = list(names)
    for n in names:
        if n not in model.solids:
            p = model.parts.get(n.removeprefix("R_"))
            raise ValueError(f"{n}: {p.problem if p and p.problem else 'no such part'}")
    G = posed(model, q, names)
    me = _joined(G, names)
    lo, hi = _bb(me)
    reach, box = _reach(far, lo, hi, turn), {}
    for n, g in G.items():
        a, b = _bb(g)
        if n not in names and not ((a > hi + reach).any() or (b < lo - reach).any()):
            box[n] = a, b
    room = _Room(me, G, step, turn, simplify)
    room.enter(box, far)
    r = _answer(room, _ways(model, names, q), cap)
    return {**{k: v for k, v in r.items() if k != "proof"}, "not_tested": sorted(p.name for p in model.parts.values() if not p.testable)}


def _joined(G, names):
    me = G[names[0]]
    for n in names[1:]:
        me = me + G[n]
    return me


# ---------------------------------------------------------------- worker pool: solids cannot be pickled, so a job carries paths and the worker loads the shapes
def source(model):
    """What a worker needs to load the same model again: (root, cache, ((replaced part, STL), ...))"""
    home = pathlib.Path(model.root) / "stl"
    return str(model.root), str(model.cache or CACHE), tuple((n, str(p.file)) for n, p in model.parts.items() if p.file.parent != home)


class Run:
    """What one check has read and measured so far, so that its next question need not do it again: boxes and distances of the solids, the remembered answers."""
    def __init__(self, engine):
        self.engine, self.solids, self.memo, self.gaps = engine, engine.model.solids, {}, {}
        B = [_bb(g) for g in self.solids.values()]
        self.names, self.at = list(self.solids), {n: i for i, n in enumerate(self.solids)}
        self.lo, self.hi = np.array([b[0] for b in B]), np.array([b[1] for b in B])

    def answers(self, key):
        if key not in self.memo:
            self.memo[key] = self.engine.store.recall([key]).get(key, [])
        return self.memo[key]

    def keep(self, key, r):
        self.memo[key] = [r, *self.answers(key)]

    def nearer(self, u, n, far):
        """Is solid n less than far away from solid u?"""
        i, j = self.at[u], self.at[n]
        if max((self.lo[j] - self.hi[i]).max(), (self.lo[i] - self.hi[j]).max()) >= far:
            return False
        if (u, n, far) not in self.gaps:
            self.gaps[u, n, far] = self.solids[u].min_gap(self.solids[n], far + 0.01) <= far
        return self.gaps[u, n, far]


def _job(run, names, against, far, grip=True, fixed=None):
    """One question for unit_run, the straight pose: the parts, the shapes that can come near with their boxes, the ways of the build order. grip=False: 'friction_only' is not asked for.
    fixed: those of 'against' that stay where they are, None = all; see 'company' in _answer."""
    mine, reach, shape, order = [run.at[n] for n in names], far + 0.5, run.engine.shape, (run.engine.model.order or {}).get("order", [])          # reach as in escape()
    near = np.flatnonzero(((run.lo <= run.hi[mine].max(0) + reach) & (run.hi >= run.lo[mine].min(0) - reach)).all(1))
    near = sorted(n for n in (run.names[i] for i in near) if n in against and n not in names)
    ways = [{"parts": s["parts"], "way_out_world": s["way_out_world"]} for s in order if s.get("way_out_world") and any(n.removeprefix("R_") in s["parts"] for n in names)]
    return dict(names=list(names), far=far, grip=grip, near={n: list(shape[n]) for n in near}, fixed=[n for n in near if fixed is None or n in fixed], mine={n: list(shape[n]) for n in names}, ways=ways, box={n: (run.lo[i].tolist(), run.hi[i].tolist()) for n in near for i in [run.at[n]]})


def _still_true(run, job, r):
    """Does the remembered result r answer this job? Yes if the parts and every neighbour whose material came into play are unchanged, and every other new or changed one is further away than
    the largest shift that was tried."""
    if not r["out"] and any((n in r["fixed"]) != (n in job["fixed"]) for n in r["touched"]):
        return False                                         # the same obstacles, but other ones could come along
    if r["mine"] != job["mine"] or r["ways"] != job["ways"] or job["grip"] and r["friction_only"] is None or any(job["near"].get(n) != s for n, s in r["touched"].items()):
        return False
    return not any(r["near"].get(n) != s and run.nearer(u, n, r["tried_shift"] * 3 ** .5) for n, s in job["near"].items() for u in job["names"])


def _out_anyway(job, answers):
    """The parts are out if a way is known that all their neighbours leave free. Each neighbour by itself lets the parts through or does not, so the answers that found the same way add up, and an
    answer for many neighbours is one for fewer. -> that answer for this job, or None. It does not know what only grips."""
    ways = {}
    for r in answers:
        if r["out"] and r["mine"] == job["mine"] and not job["grip"]:
            _, free = ways.setdefault(json.dumps(r["proof"]["path"]), (r, set()))
            free.update((n, *s) for n, s in r["near"].items())
    for r, free in ways.values():
        if all((n, *s) in free for n, s in job["near"].items()):
            return {**r, "near": job["near"], "touched": {n: s for n, s in job["near"].items() if n in r["touched"]}, "friction_only": None}


def _similar(job, answers):
    """The answers to begin with: the one for the most similar neighbours, and the next one that says the opposite."""
    def changes(r):
        both = [n for n in job["near"] if n in r["near"]]
        return r["mine"] != job["mine"], len(job["near"]) + len(r["near"]) - 2 * len(both), sum(job["near"][n] != r["near"][n] for n in both)
    best = sorted(answers, key=changes)
    return best[:1] + [r for r in best if r["out"] != best[0]["out"]][:1]


def units(engine, asks, also=(), run=None):
    """asks = [(unit, against, far)]: can the solids of 'unit' (a tuple) leave as one piece in the straight pose if only the solids 'against' stand there? A fourth entry False: 'friction_only' is not needed. A fifth one: those of 'against'
    that stay where they are, if the others could come along; then 'company' says who would have to.
    -> ({(unit, far): result}, number calculated). A changed part brings back only the questions in which it came into play, and those are answered from the old answer where that is possible.
    The latest KEEP results of a unit are kept, so a change that is taken back costs nothing.
    also: more questions that will probably come; they are answered beside the others and remembered. run: a Run, if more calls for the same shapes follow."""
    run = run or Run(engine)
    jobs = [_job(run, *a) for a in [*asks, *also]]
    keys = [hashlib.blake2b(json.dumps([j["names"], j["far"], _version()]).encode(), digest_size=16).digest() for j in jobs]
    find = lambda i: next((r for r in run.answers(keys[i]) if _still_true(run, jobs[i], r)), None) or _out_anyway(jobs[i], run.answers(keys[i]))
    todo = {}
    for i, j in enumerate(jobs):
        if not find(i):
            todo.setdefault(tuple(j["names"]), {}).setdefault(json.dumps([j["far"], j["near"], j["grip"], j["fixed"]]), i)
    work = {}
    for u, same in todo.items():                             # one job for all questions about a unit: most neighbours first, that answer may settle the others
        ids = sorted(same.values(), key=lambda i: (jobs[i]["far"], -len(jobs[i]["near"])))
        work[u] = [{**jobs[i], "old": _similar(jobs[i], run.answers(keys[i]))} for i in ids], ids
    slow = lambda u: -sum(max((r["seconds"] for r in j["old"]), default=1e3) for j in work[u][0])          # the longest first, unknown ones before
    new, _ = engine.run(unit_run, {u: work[u][0] for u in sorted(work, key=slow)}, remember=False)
    count = 0
    for u, (_, ids) in work.items():
        for i, r in zip(ids, new[u]):
            if r:
                count += 1
                run.keep(keys[i], r)
        for k in {keys[i] for i in ids}:
            engine.store.remember(k, run.memo[k][:KEEP])
    return {(u, far): find(i) for i, (u, _, far, *_) in enumerate(asks)}, count


@functools.cache
def _version():
    return [importlib.metadata.version("manifold3d"), hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()]


@functools.lru_cache(maxsize=600)
def _fine(shape, cache):
    return _solid(shape, cache).simplify(FINE)


class _Fine:
    """The simplified shapes of some jobs, each loaded when it is asked for: most questions need only a few of them."""
    def __init__(self, shapes, cache):
        self.shapes, self.cache = shapes, cache

    def __getitem__(self, n):
        return _fine(tuple(self.shapes[n]), self.cache)


def unit_run(cache, jobs):
    """Answers to several questions about one unit, None for those that the answers before them settle"""
    G = _Fine({n: s for j in jobs for n, s in (*j["mine"].items(), *j["near"].items())}, cache)
    names, parts = jobs[0]["names"], {n: 0 for n, (_, mirrored) in G.shapes.items() if not mirrored}
    room, out = _Room(_joined(G, names), G, simplify=False), []
    for job in jobs:
        t = time.perf_counter()
        if _out_anyway(job, [r for r in out if r and r["far"] == job["far"]]):
            out.append(None)
            continue
        room.enter({n: tuple(map(np.array, b)) for n, b in job["box"].items()}, job["far"])
        fresh = [r for r in out if r and (r["far"] == job["far"] or not r["out"])]             # held within a short way is held within a long one
        old = [(r, {n for n, s in job["near"].items() if r["near"].get(n) == s} if r["mine"] == job["mine"] else set()) for r in _similar(job, [*fresh, *job["old"]])]
        r = _answer(room, _ways(SimpleNamespace(parts=parts, order=dict(order=job["ways"])), names, {}), grip=job["grip"], old=old, fixed=job["fixed"])
        del r["path"]                                        # it is in the proof
        out.append({**r, "seconds": round(time.perf_counter() - t, 2), "again": bool(old), **{k: job[k] for k in ("near", "mine", "ways", "far", "fixed")}, "touched": {n: job["near"][n] for n in r["touched"]}})
    return out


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

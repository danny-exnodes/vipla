"""Overlap and gap of every pair of solids at given joint angles. Each result is remembered by shape and relative position, so only new situations are calculated.

Volumes in mm3, gaps in mm. A result does not depend on names: a changed file has another hash and can never meet an old result."""
import ctypes
import functools
import hashlib
import importlib.metadata
import json
import os
import pathlib
import sqlite3
import sys
from collections import namedtuple
from concurrent.futures import ProcessPoolExecutor, as_completed

import manifold3d as mf
import numpy as np

from .kin import Mechanism, S
from .model import CACHE, Model, cached, load_solid, read_mesh, solid_of
from .shapes import Claim

Contact = namedtuple("Contact", "a b mm3 gap_mm q")          # gap_mm is 0 for an overlap; q = joint angles as asked for
TOUCH = 1e-6                                                 # mm3, below this an overlap is rounding noise
INLINE = 24                                                  # so few new pairs are quicker here than in the workers
CHUNK = 12
THREADS = 2                                                  # of manifold3d in each worker
VERSION = importlib.metadata.version("manifold3d")
Row = namedtuple("Row", "first second swap flip static")


# ------------------------------------------------------------------ worker processes
def low_priority():
    """Initializer of a pool: below-normal priority, and few threads. manifold3d starts one thread per logical processor in every process; twelve workers then get in each
    other's way and use four times the processor time. It counts the processors once, at its first large job, so the process is held on THREADS of them for that moment only."""
    if sys.platform != "win32":
        os.nice(5)
        return
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    me, mask, system = ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(), ctypes.c_size_t()
    if k.GetProcessAffinityMask(me, ctypes.byref(mask), ctypes.byref(system)):
        cpu = [1 << i for i in range(64) if mask.value >> i & 1]
        at = os.getpid() // 4 * THREADS % len(cpu)           # not all workers on the same two, and still at normal priority: they could be busy for a long time
        if k.SetProcessAffinityMask(me, ctypes.c_size_t(sum({cpu[(at + i) % len(cpu)] for i in range(THREADS)}))):
            ball = mf.Manifold.sphere(5, 400)
            (ball ^ ball.translate((1, 0, 0))).volume()
            k.SetProcessAffinityMask(me, mask)
    k.SetPriorityClass(me, 0x4000)                           # below normal


@functools.lru_cache(maxsize=600)
def _solid(shape, cache):
    sha, mirrored = shape
    V, T, _ = read_mesh(sha, cache)
    m, problem = solid_of(V, T)
    if m is None:
        raise ValueError(f"{sha}: {problem}")
    return m.mirror((1, 0, 0)) if mirrored else m


def _measure(first, second, M, gap):
    """Overlap volume and gap of `first` and `second` moved by M. Without `gap` the distance is not measured (None)."""
    if second.num_tri() > first.num_tri():                   # move the smaller one: every moved triangle costs time
        first, second, M = second, first, np.linalg.inv(M)
    second = second.transform(M[:3])
    a, b = np.array(first.bounding_box()), np.array(second.bounding_box())
    if max((a[:3] - b[3:]).max(), (b[:3] - a[3:]).max()) > (gap or 0.0):
        return 0.0, gap                                      # apart in this frame, although their boxes met in the world frame
    v = float((first ^ second).volume())
    if v > TOUCH:
        return v, 0.0
    return 0.0, None if gap is None else float(first.min_gap(second, gap))


def _work(tasks, cache, gap):
    return [(k, *_measure(_solid(a, cache), _solid(b, cache), M, gap)) for k, a, b, M in tasks]


# ------------------------------------------------------------------ remembered results
class Store:
    """SQLite file; only the main process opens it. A file that is no database any more is started again: it holds nothing that cannot be calculated."""
    def __init__(self, folder):
        folder = pathlib.Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.file = folder / "pairs.sqlite"
        try:
            self._open()
        except sqlite3.OperationalError:                     # locked, or the disk is full: the file itself may be sound
            raise
        except sqlite3.DatabaseError:
            self.db.close()
            for end in ("", "-wal", "-shm"):
                self.file.with_name(self.file.name + end).unlink(missing_ok=True)
            print(f"{self.file} was damaged and is started again", file=sys.stderr)
            self._open()

    def _open(self):
        self.db = sqlite3.connect(self.file, timeout=60, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS pair (key BLOB PRIMARY KEY, mm3 REAL, gap REAL) WITHOUT ROWID")
        self.db.execute("CREATE TABLE IF NOT EXISTS memo (key BLOB PRIMARY KEY, result TEXT) WITHOUT ROWID")
        self.db.commit()

    def recall(self, keys):
        """Results of whole jobs (escape search, way of one pair in an assembly step)."""
        keys, out = list(keys), {}
        for i in range(0, len(keys), 900):
            part = keys[i:i + 900]
            out.update((k, json.loads(t)) for k, t in self.db.execute(f"SELECT key, result FROM memo WHERE key IN ({','.join('?' * len(part))})", part))
        return out

    def remember(self, key, result):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO memo VALUES (?, ?)", (key, json.dumps(result)))

    def get(self, keys):
        keys, out = list(keys), {}
        for i in range(0, len(keys), 900):
            part = keys[i:i + 900]
            out.update((k, (v, g)) for k, v, g in self.db.execute(f"SELECT key, mm3, gap FROM pair WHERE key IN ({','.join('?' * len(part))})", part))
        return out

    def put(self, rows):
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO pair VALUES (?, ?, ?)", rows)

    def close(self):
        self.db.close()


# ------------------------------------------------------------------ engine
class Engine:
    """Pair tests of one model. `store` = folder of the remembered results. stats count each different situation once per call."""
    def __init__(self, model, jobs=12, store=CACHE):
        self.jobs, self.store, self._pool, self._claim = max(1, min(jobs, 12)), Store(store), None, None
        self.stats = {"tested": 0, "remembered": 0}
        self._use(model)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if self._pool:
            self._pool.shutdown(cancel_futures=True)
            self._pool = None
        if self._claim:
            self._claim.close()
        self.store.close()

    def reload(self):
        """Read the module folder again. Workers may stay: they know shapes by hash only."""
        self._use(Model.load(self.model.root, self.model.cache))

    def _use(self, model):
        mech = Mechanism(model.kin) if model.kin else None
        old, self._claim = self._claim, Claim(model)         # its shapes stay in the cache while it is open
        if old:
            old.close()
        self.model, self.mech = model, mech
        self.names = N = list(model.solids)
        self.bodies = [model.body_of(n) for n in N]
        shape = [(model.parts[n].sha, 0) if n in model.parts else (model.parts[n.removeprefix("R_")].sha, 1) for n in N]
        self.shape = dict(zip(N, shape))
        self._shapes = {s: model.solids[n] for n, s in zip(N, shape)}
        hulls = {}                                           # a box around moved hull corners is the exact box of the moved solid
        for n, (sha, mirrored) in zip(N, shape):
            if sha not in hulls:
                p = np.asarray(model.solids[n].hull().to_mesh().vert_properties, float)[:, :3]
                hulls[sha] = p * (-1, 1, 1) if mirrored else p
        groups = {}
        for i, b in enumerate(self.bodies):
            groups.setdefault(b, []).append(i)
        self._hull = {}
        for b, ids in groups.items():
            P = [hulls[shape[i][0]] * ((-1, 1, 1) if shape[i][1] else (1, 1, 1)) for i in ids]
            self._hull[b] = np.array(ids), np.concatenate(P), np.cumsum([0] + [len(p) for p in P[:-1]])
        i, j = np.triu_indices(len(N), 1)
        code = np.array([list(groups).index(b) for b in self.bodies], int)
        apart = code[i] != code[j] if len(N) else np.zeros(0, bool)
        self._moving, self._fixed = (i[apart], j[apart]), (i[~apart], j[~apart])
        self._rows, self._transforms = {}, {}

    # ---------------------------------------------------------------- where everything is
    def transforms(self, q):
        """{body: 4x4}; raises NoSolution. A model without kinematics has only the pose {}."""
        k = tuple(sorted(q.items()))
        if k not in self._transforms:
            if self.mech is None and q:
                raise ValueError("this module has no kinematics.json, so nothing can be moved")
            T = self.mech.pose(q) if self.mech else {}
            self._transforms[k] = {b: T.get(b, np.eye(4)) for b in self._hull}
        return self._transforms[k]

    def _boxes(self, T, memo):
        lo, hi = np.empty((len(self.names), 3)), np.empty((len(self.names), 3))
        for b, (ids, P, start) in self._hull.items():
            k = b, T[b].tobytes()
            if k not in memo:
                X = P @ T[b][:3, :3].T + T[b][:3, 3]
                memo[k] = np.minimum.reduceat(X, start), np.maximum.reduceat(X, start)
            lo[ids], hi[ids] = memo[k]
        return lo, hi

    def _row(self, i, j):
        """Fixed part of a pair: sorted by hash, and mirrored as a whole if the first one is a mirror image, so that left and right share results."""
        r = self._rows.get((i, j))
        if r is None:
            a, b = self.shape[self.names[i]], self.shape[self.names[j]]
            swap = b < a
            if swap:
                a, b = b, a
            flip = bool(a[1])
            if flip:
                a, b = (a[0], 0), (b[0], 1 - b[1])
            r = self._rows[i, j] = Row(a, b, swap, flip, f"{a}{b}{VERSION}".encode())
        return r

    # ---------------------------------------------------------------- tests
    def pose_contacts(self, q, gap=None):
        return self.sweep([q], gap)

    def sweep(self, poses, gap=None):
        """Every overlap (and with `gap` every pair nearer than it) at every pose."""
        reach, seen, tasks, memo = gap or 0.0, [], {}, {}
        for q in poses:
            T = self.transforms(q)
            lo, hi = self._boxes(T, memo)
            rel = {}
            for (I, J), together in ((self._moving, False), (self._fixed, True)):
                near = np.maximum(lo[I] - hi[J], lo[J] - hi[I]).max(1) <= reach if len(I) else np.zeros(0, bool)
                for i, j in zip(I[near].tolist(), J[near].tolist()):
                    r = self._row(i, j)
                    k = "same" if together else (self.bodies[i], self.bodies[j], r.swap, r.flip)
                    if k not in rel:
                        if together:
                            M = np.eye(4)
                        else:
                            A, B = T[self.bodies[i]], T[self.bodies[j]]
                            M = np.linalg.inv(B) @ A if r.swap else np.linalg.inv(A) @ B
                            M = S @ M @ S if r.flip else M
                        rel[k] = M, (np.round(M[:3] * 1e6) + 0.0).tobytes() + repr(None if gap is None else float(gap)).encode()
                    M, text = rel[k]
                    key = hashlib.blake2b(r.static + text, digest_size=16).digest()
                    seen.append((q, i, j, key))
                    if key not in tasks:
                        tasks[key] = r, M
        known = self.store.get(tasks)
        new = {k: v for k, v in tasks.items() if k not in known}
        self.stats["remembered"] += len(known)
        self.stats["tested"] += len(new)
        known.update(self._calculate(new, gap))
        out = []
        for q, i, j, key in seen:
            v, g = known[key]
            if v > 0 or (gap is not None and g < gap):
                out.append(Contact(self.names[i], self.names[j], v, g, q))
        return out

    def _calculate(self, new, gap):
        out = {}
        if len(new) <= INLINE:
            for k, (r, M) in new.items():
                out[k] = _measure(self._own(r.first), self._own(r.second), M, gap)
            self.store.put((k, *v) for k, v in out.items())
            return out
        self._open()
        todo = sorted(((k, r.first, r.second, M) for k, (r, M) in new.items()), key=lambda t: t[1:3])      # neighbours in the list share shapes
        jobs = [self._pool.submit(_work, todo[n:n + CHUNK], self.model.cache, gap) for n in range(0, len(todo), CHUNK)]
        try:
            for f in as_completed(jobs):
                rows = f.result()
                out.update((k, (v, g)) for k, v, g in rows)
                self.store.put(rows)
        except BaseException:
            for f in jobs:
                f.cancel()
            raise
        return out

    def _open(self):
        """The workers. They read the shapes from the cache by hash: whatever is gone from there is written again first."""
        for p in {p.sha: p for p in self.model.parts.values() if p.testable}.values():
            if not cached(p.sha, self.model.cache) and load_solid(p.file, self.model.cache)[0] != p.sha:
                raise OSError(f"{p.file} has changed since it was loaded, and its shape is gone from the cache: load the folder again")
        if self._pool is None:
            self._pool = ProcessPoolExecutor(self.jobs, initializer=low_priority)
        return self._pool

    def run(self, f, jobs, remember=True):
        """{key: f(cache, job)} for jobs = {key: job}, from memory or in the workers, in the order given. f is a function of a module, its result plain JSON.
        The key must hold everything the result depends on. -> (results, number calculated)"""
        known = self.store.recall(jobs) if remember else {}
        pool = self._open() if len(known) < len(jobs) else None
        new = {pool.submit(f, self.model.cache, job): k for k, job in jobs.items() if k not in known}
        try:
            for x in as_completed(new):
                known[new[x]] = x.result()
                if remember:
                    self.store.remember(new[x], known[new[x]])
        except BaseException:
            for x in new:
                x.cancel()
            raise
        return known, len(new)

    def _own(self, shape):
        """A solid by (hash, mirrored), from the solids already in memory."""
        if shape not in self._shapes:                        # mirror image of a part that has no right copy
            self._shapes[shape] = self._shapes[shape[0], 1 - shape[1]].mirror((1, 0, 0))
        return self._shapes[shape]

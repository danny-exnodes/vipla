"""Load a module folder: manifest.json, stl/, and if present kinematics.json and build-order.json. Solids stay in memory; shapes are cached by the hash of the STL."""
import contextlib
import hashlib
import json
import os
import pathlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace as changed

import manifold3d as mf
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .kin import faults, single

CACHE = pathlib.Path(__file__).resolve().parents[4] / "env/cache/workbench"
OPTIONAL = ("kinematics.json", "build-order.json")
FORMAT = 2                                                   # of the cached shapes; an older file is made again
_STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


@dataclass(frozen=True)
class Part:
    name: str
    body: str                                                # body of the left or middle copy
    copies: int                                              # 2 = also mirrored as R_<name>
    sha: str                                                 # SHA-256 of the STL file; the right copy has the same one
    colour: str
    kind: str
    module: str
    what: str
    file: pathlib.Path
    testable: bool                                           # False: no solid in Model.solids, never count it as clear
    problem: str                                             # "" = none; an inside-out mesh was repaired: testable, but named here


def read_stl(data):
    """Binary STL -> (vertices float32, triangles uint32) with equal vertices merged."""
    if len(data) < 84 or len(data) != 84 + 50 * int.from_bytes(data[80:84], "little"):
        raise ValueError("not a complete binary STL")
    a = np.ascontiguousarray(np.frombuffer(data, _STL, offset=84)["v"].reshape(-1, 3)) + np.float32(0)       # + 0 turns -0 into 0
    if not len(a) or not np.isfinite(a).all():
        raise ValueError("empty STL or a corner that is not a number")
    u, i = np.unique(a.view("V12").ravel(), return_inverse=True)
    T = i.reshape(-1, 3).astype(np.uint32)
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    return u.view(np.float32).reshape(-1, 3).copy(), T


def not_placed(order):
    """Parts that the build order leaves off (closing plug of the stand). A part that a step of the same file mounts is there, whatever the list says."""
    d = order if isinstance(order, dict) else {}
    steps, off = d.get("order", []), d.get("parts_not_placed", [])
    names = lambda v: {n for n in v if isinstance(n, str)} if isinstance(v, list) else set()
    mounted = {n.removeprefix("R_") for s in (steps if isinstance(steps, list) else []) if isinstance(s, dict) for n in names(s.get("parts"))}
    return names(off) - mounted


def mesh_path(sha, cache=CACHE):
    return pathlib.Path(cache) / f"{sha}.npz"


def read_mesh(sha, cache=CACHE):
    """(vertices, triangles, "" or what was repaired) from the cache; the triangles are already turned outward. Raises if the file is not there, damaged, or holds another shape."""
    with np.load(mesh_path(sha, cache)) as z:
        _check(z, sha)
        return z["V"], z["T"], str(z["repaired"])


def _check(z, sha):
    if "of" not in z or str(z["of"]) != f"{FORMAT} {sha}":
        raise ValueError(f"the cached shape {sha} is an old one or belongs to another file")


def cached(sha, cache=CACHE):
    """Can read_mesh find this shape? Reads only the name inside the file."""
    try:
        with np.load(mesh_path(sha, cache)) as z:
            _check(z, sha)
        return True
    except Exception:
        return False


def _write_mesh(sha, cache, V, T, repaired):
    f = mesh_path(sha, cache)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f"{sha}.{os.getpid()}-{threading.get_ident()}.tmp")
    with open(tmp, "wb") as h:
        np.savez(h, V=V, T=T, repaired=repaired, flipped=bool(repaired), of=f"{FORMAT} {sha}")      # 'flipped' for programs that were started before 'repaired' came
    for last in (False, False, False, True):
        try:
            return os.replace(tmp, f)                        # a reader never sees half a file
        except PermissionError:                              # Windows: another process has the same shape open
            if last:
                tmp.unlink()
            else:
                time.sleep(0.05)


def module_around(target):
    """The module this new folder would lie in, or None. Nothing is ever written into a module (SPEC R8), neither beside its manifest.json nor beside its out/. A version folder of the cache is none."""
    target = pathlib.Path(target).resolve()
    return next((d for d in (target, *target.parents) if (d / "manifest.json").is_file() or (d / "out/manifest.json").is_file() and not (d / "build.json").is_file()), None)


def solid_of(V, T):
    """(Manifold or None, problem)"""
    try:
        m = mf.Manifold(mf.Mesh(V, T))                       # raises on a bad mesh (manifold3d 4)
        status = m.status().name
    except mf.ManifoldError as e:
        status = str(e)
    if status != "NoError":
        e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]).astype(np.int64)
        k, r = e[:, 0] << 32 | e[:, 1], e[:, 1] << 32 | e[:, 0]
        ids, n = np.unique(np.concatenate([k, r]), return_inverse=True)
        open_ = int((np.bincount(n[:len(k)], minlength=len(ids)) != np.bincount(n[len(k):], minlength=len(ids))).sum() // 2)
        return None, f"not watertight: {open_} open edges ({status})"
    if m.is_empty() or m.volume() == 0:
        return None, "no volume"
    return m, ""


def _volume(V, T):
    t = V[T].astype(float)
    return float(np.einsum("ij,ij->", t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6)


def _shells(solid):
    """Closed surfaces of a solid as [(V, T)], the largest first. A body with a cavity has two."""
    out = []
    for body in solid.decompose():                           # bodies that share an edge or a corner come apart here
        q = body.to_mesh()
        V, T = np.asarray(q.vert_properties)[:, :3].astype(np.float32), np.asarray(q.tri_verts).astype(np.int64)
        e, n = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), len(T)
        _, k = np.unique(e[:, 0] << 32 | e[:, 1], return_inverse=True)
        of = connected_components(coo_matrix((np.ones(3 * n), (np.tile(np.arange(n), 3), n + k)), shape=(n + k.max() + 1,) * 2), directed=False)[1][:n]
        for i in np.unique(of):
            use, t = np.unique(T[of == i], return_inverse=True)
            out.append((V[use], t.reshape(-1, 3).astype(np.uint32)))
    return sorted(out, key=lambda s: -abs(_volume(*s)))


def _join(shells):
    start = np.cumsum([0] + [len(V) for V, _ in shells[:-1]])
    return np.concatenate([V for V, _ in shells]), np.concatenate([T + np.uint32(a) for a, (_, T) in zip(start, shells)])


def outward(solid):
    """-> None, or (V, T, text) with every body turned the right way round if one was not. The sign of the whole volume does not show a small reversed body, and a reversed body overlaps nothing.
    A surface that is turned inward is right only as the wall of a cavity: then the larger surfaces have material all over its inside."""
    good, bad = [], 0
    for V, T in (S := _shells(solid)):
        if _volume(V, T) < 0:
            inside, round_ = solid_of(V, T[:, ::-1].copy())[0], solid_of(*_join(good))[0] if good else None
            if inside is not None and (round_ is None or (inside - round_).volume() > 1e-3):
                T, bad = T[:, ::-1].copy(), bad + 1
        good.append((V, T))
    return (*_join(good), f"{bad} of {len(S)} surfaces of the mesh inside-out, turned outward for the tests") if bad else None


def load_solid(path, cache=CACHE):
    """-> (sha, Manifold or None, problem)"""
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError:
        return "", None, "STL file missing"
    sha = hashlib.sha256(data).hexdigest()
    try:
        V, T, repaired = read_mesh(sha, cache)
        with contextlib.suppress(OSError):
            os.utime(mesh_path(sha, cache))                  # last used now: the oldest shapes go first when room is needed
    except Exception:                                        # not cached yet, or a damaged cache file
        try:
            V, T = read_stl(data)
        except ValueError as e:
            return sha, None, str(e)
        repaired = ""
        m, _ = solid_of(V, T)
        if m is not None and m.volume() < 0:
            T, repaired = T[:, ::-1].copy(), "inside-out mesh, turned outward for the tests"
            m, _ = solid_of(V, T)
        if m is not None and (more := outward(m)):
            V, T, repaired = more[0], more[1], "; ".join(filter(None, (repaired, more[2])))
        _write_mesh(sha, cache, V, T, repaired)
    m, problem = solid_of(V, T)
    return sha, m, problem or repaired


def _right(solid):
    return solid.mirror((1, 0, 0))


def _once(file, pairs):
    """A JSON object as a dict. Of a key that is there twice json keeps the last one and says nothing."""
    d = dict(pairs)
    if len(d) < len(pairs):
        keys = [k for k, _ in pairs]
        raise ValueError(f"{file}: the key {', '.join(sorted({k for k in keys if keys.count(k) > 1}))} is there twice in one object")
    return d


def _count(v):
    """Is v a whole number from 1 upward? The older files of the parts write it as a text now and then."""
    return isinstance(v, str) and v.isdecimal() and int(v) >= 1 or isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 1 and v % 1 == 0


class Model:
    def __init__(self, root, cache, parts, solids, kin, order, missing):
        self.root, self.cache, self.parts, self.solids = root, cache, parts, solids
        self.kin, self.order, self.missing = kin, order, missing
        self._middle = single(kin)[1]

    @classmethod
    def load(cls, root, cache=CACHE):
        root, cache = pathlib.Path(root).resolve(), pathlib.Path(cache)
        read = lambda n: json.loads((root / n).read_text(encoding="utf-8"), object_pairs_hook=lambda kv: _once(n, kv))
        man = read("manifest.json")
        if not isinstance(man, dict) or not isinstance(man.get("parts"), list) or not all(isinstance(p, dict) and isinstance(p.get("name"), str) and isinstance(p.get("file"), str) for p in man["parts"]):
            raise ValueError("manifest.json needs a list 'parts', each part with 'name' and 'file'")
        for p in man["parts"]:
            if wrong := [k for k in ("kind", "module", "what", "link") if not isinstance(p.get(k, ""), str)] + ["copies"] * (not _count(p.get("copies", 1))):
                raise ValueError(f"manifest.json, part {p['name']}: {', '.join(wrong)} cannot be read; copies is a whole number from 1 upward, the others are texts")
        rows, missing = man["parts"], [n for n in OPTIONAL if not (root / n).exists()]
        kin, order = (None if n in missing else read(n) for n in OPTIONAL)
        if OPTIONAL[0] not in missing and (wrong := faults(kin)):                    # before anything asks for a key of it
            raise ValueError("kinematics.json: " + "; ".join(wrong))
        names = [n for p in rows for n in (p["name"], "R_" + p["name"])[:1 + (int(p.get("copies", 1)) == 2)]]
        if twice := sorted({n for n in names if names.count(n) > 1}):
            raise ValueError(f"manifest.json gives one name to two solids: {', '.join(twice)} (copies 2 of x also makes R_x)")
        body = {p: b for b, v in ((kin or {}).get("bodies") or {}).items() for p in v.get("parts", [])}
        with ThreadPoolExecutor(8) as pool:
            got = list(pool.map(lambda p: load_solid(root / "stl" / p["file"], cache), rows))
        parts, solids = {}, {}
        for p, (sha, solid, problem) in zip(rows, got):
            n = p["name"]
            if kin and n not in body:                        # its motion is unknown
                solid, problem = None, "; ".join(filter(None, (problem, "not listed under bodies of kinematics.json")))
            parts[n] = Part(n, body.get(n) or p.get("link") or "pelvis", int(p.get("copies", 1)), sha, p.get("colour", ""), p.get("kind", ""), p.get("module", ""),
                            p.get("what", ""), root / "stl" / p["file"], solid is not None, problem)
            if solid is not None:
                solids[n] = solid
        solids.update({"R_" + n: _right(solids[n]) for n, p in parts.items() if p.copies == 2 and n in solids})
        return cls(root, cache, parts, solids, kin, order, missing)

    def replace(self, name, stl_path):
        """The same model with another shape for one part (and its right copy). All other solids are shared."""
        old = self.parts[name]
        sha, solid, problem = load_solid(stl_path, self.cache)
        parts, solids = dict(self.parts), {n: m for n, m in self.solids.items() if n not in (name, "R_" + name)}
        parts[name] = changed(old, sha=sha, file=pathlib.Path(stl_path).resolve(), testable=solid is not None, problem=problem)
        if solid is not None:
            solids[name] = solid
            if old.copies == 2:
                solids["R_" + name] = _right(solid)
        return Model(self.root, self.cache, parts, solids, self.kin, self.order, self.missing)

    def body_of(self, solid_name):
        if solid_name in self.parts:
            return self.parts[solid_name].body
        body = self.parts[solid_name.removeprefix("R_")].body
        return body if body in self._middle else "R_" + body

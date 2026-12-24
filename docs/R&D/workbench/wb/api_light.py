"""Light shapes for phones and for the showcase, and many poses in one answer.

GET  /api/light               {state: "running" | "done" | "failed", error, done, total, levels: {name: {mm, bytes, triangles}}}; the first question starts the work, which is remembered in the cache
GET  /api/light/pack/<level>  all shapes of the open module in one gzip stream, see pack()
POST /api/light/poses         {"poses": [q, ...]} -> {bodies: names of those that move, q: the poses after the limits, m: per pose and body the first three rows of its 4x4, reasons, forbidden: numbers of the poses the
                              module's own rules do not allow}

A light shape lies at most `mm` beside the exact one and has far fewer triangles. Its normals are taken from the exact surface, so that it shines like it; edges sharper than CREASE stay sharp.
Kept as <hash of the shape>-light-….npz beside the exact shapes: shapes.expendable knows no user of such a name, so these files are the first to go when room is needed, and are made again."""
import gzip
import hashlib
import json
import os
import pathlib
import struct
import threading
import weakref
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

from .model import read_mesh, solid_of
from .server import ApiError, Reply, finite, rules, solids
from .vi import fault

LEVELS = {"phone": 0.3, "fine": 0.1}                         # mm
CREASE, ALIKE = np.cos(np.radians((18, 14)))
INSIDE = 0.8                                                 # mm
STEP = 0.01                                                  # mm, grid of the corners
POSES = 240                                                  # in one question
THREADS = 2
CODE = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()[:8]
JOBS, GUARD = weakref.WeakKeyDictionary(), threading.Lock()  # app -> Work


# ------------------------------------------------------------------ one shape
def corners(V, T):
    """-> unit normal of every triangle, angle of every corner (n x 3)"""
    A = V[T]
    n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    e = np.roll(A, -1, 1) - A
    e /= np.maximum(np.linalg.norm(e, axis=2, keepdims=True), 1e-30)
    return n, np.arccos(np.clip(-(e * np.roll(e, 1, 1)).sum(2), -1, 1))


def normals(V, T, v, t):
    """Normals of the corners of the light shape (v, t), read from the exact one (V, T): at the nearest exact corner the surface that lies most like the light triangle is looked for, and the triangles round it that
    turn away from it by less than CREASE are averaged. -> n x 3 x 3"""
    N, W = corners(V, T)
    g, _ = corners(v, t)
    by = np.argsort(T.ravel(), kind="stable")                # corners of the exact shape, sorted by their point
    many = np.bincount(T.ravel(), minlength=len(V))
    first = np.r_[0, np.cumsum(many)[:-1]]
    A = v[t]
    to = A.mean(1, keepdims=True) - A                        # asked a little inside the triangle: at the corner itself lies the small rounding of an edge that the light shape no longer has, and its slanted normals would make every flat face look dented along its rim
    l = np.linalg.norm(to, axis=2, keepdims=True)
    near = cKDTree(V).query((A + to * np.minimum(0.4, INSIDE / np.maximum(l, 1e-9))).reshape(-1, 3))[1]
    k = many[near]
    row = np.repeat(np.arange(len(near)), k)
    c = by[np.repeat(first[near] - np.r_[0, np.cumsum(k)[:-1]], k) + np.arange(k.sum())]
    n, w = N[c // 3], W.ravel()[c]
    like = (n * np.repeat(g, 3, 0)[row]).sum(1)
    best = np.full(len(near), -2.0)
    np.maximum.at(best, row, like)
    lead = np.zeros((len(near), 3))
    top = like >= best[row] - 1e-6
    lead[row[top]] = n[top]                                  # one of the most alike
    ok = (n * lead[row]).sum(1) > CREASE
    s = np.stack([np.bincount(row[ok], n[ok, i] * w[ok], len(near)) for i in range(3)], 1)
    l = np.linalg.norm(s, axis=1, keepdims=True)
    s = np.where((l > 1e-9) & (best[:, None] > 0), s / np.maximum(l, 1e-30), np.repeat(g, 3, 0))      # nothing alike there: the triangle's own
    return s.reshape(-1, 3, 3)


def joined(n, t):
    """Corners of one point whose normals are nearly alike get one normal: no seams in a round face, and fewer points. n: corners x 3, t: point of each corner"""
    n, left, points = n.copy(), np.arange(len(n)), int(t.max()) + 1 if len(t) else 0
    while len(left):
        first = np.full(points, len(n))
        np.minimum.at(first, t[left], left)
        near = (n[left] * n[first[t[left]]]).sum(1) > ALIKE
        c = left[near]
        s = np.stack([np.bincount(t[c], n[c, i], points) for i in range(3)], 1)
        n[c] = (s / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-30))[t[c]]
        left = left[~near]
    return n


def octahedron(n):
    """Unit vectors as two numbers 0 to 4095"""
    n = n / np.abs(n).sum(-1, keepdims=True)
    p = np.where(n[..., 2:] < 0, (1 - np.abs(n[..., 1::-1])) * np.where(n[..., :2] < 0, -1.0, 1.0), n[..., :2])
    return np.round((p + 1) * 2047.5).astype(np.int64)


def light(V, T, mm):
    """-> dict(origin, step, p: corners on the grid, n: their normals as octahedron(), t: triangles). An open mesh keeps its triangles."""
    V, T = V.astype(float), T.astype(np.int64)
    m, v, t = solid_of(V.astype("f4"), T.astype("u4"))[0], V, T
    if m is not None:
        q = m.simplify(mm).to_mesh()
        v, t = np.asarray(q.vert_properties, float)[:, :3], np.asarray(q.tri_verts, np.int64)
    o = octahedron(joined(normals(V, T, v, t).reshape(-1, 3), t.ravel()))
    lo = v.min(0)
    step = max(STEP, float((v.max(0) - lo).max()) / 65000)
    p = np.round((v - lo) / step).astype(np.int64)[t.ravel()]
    key = np.c_[p, o]
    key, back = np.unique(key, axis=0, return_inverse=True)
    t = back.reshape(-1, 3)
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]        # before the numbering: block() needs every corner to be used
    used, first = np.unique(t.ravel(), return_index=True)
    order = used[np.argsort(first)]                          # numbered as they first come up: small steps, and neighbours lie together for the graphics card
    rank = np.empty(len(key), np.int64)
    rank[order] = np.arange(len(order))
    key, t = key[order], rank[t]
    return dict(origin=lo, step=step, p=key[:, :3], n=key[:, 3:], t=t)


def planes(a, count):
    """Whole numbers as `count` rows of bytes, the lowest first: rows of alike bytes pack well"""
    return b"".join(((a >> 8 * i) & 255).astype(np.uint8).tobytes() for i in range(count))


def block(s):
    """The bytes of one shape: x, y, z as steps from the corner before (two rows of bytes each), the two numbers of the normal (two rows each), and the triangles as distance below the next new corner (three rows)"""
    out = [planes(np.diff(s["p"][:, i], prepend=0) & 0xFFFF, 2) for i in range(3)] + [planes(s["n"][:, i], 2) for i in range(2)]
    t = s["t"].ravel()
    new = np.r_[0, np.maximum.accumulate(t)[:-1] + 1] if len(t) else t
    return b"".join(out) + planes((new - t) & 0xFFFFFF, 3)


def file_of(cache, sha, level):
    return pathlib.Path(cache) / f"{sha}-light-{CODE}-{level}.npz"


def shape(sha, level, cache):
    """-> (what the page must know of it, its bytes), remembered in the cache"""
    f = file_of(cache, sha, level)
    try:
        with np.load(f) as z:
            return json.loads(str(z["head"])), z["data"].tobytes()
    except (OSError, ValueError, KeyError, EOFError):
        pass
    V, T, _ = read_mesh(sha, cache)
    s = light(V, T, LEVELS[level])
    head = dict(v=len(s["p"]), t=len(s["t"]), origin=[round(float(x), 5) for x in s["origin"]], step=s["step"])
    data = block(s)
    tmp = f.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
    with open(tmp, "wb") as h:
        np.savez_compressed(h, head=json.dumps(head), data=np.frombuffer(data, np.uint8))
    try:
        os.replace(tmp, f)
    except PermissionError:                                  # another server is reading the same shape
        tmp.unlink()
    return head, data


# ------------------------------------------------------------------ the whole module
def pack(rows):
    """gzip of: uint32 length of the head, the head as JSON {shapes: [{sha, v, t, origin, step}]} filled up to a multiple of 4, then the blocks in that order"""
    head = json.dumps(dict(shapes=[dict(sha=sha, **h) for sha, h, _ in rows])).encode()
    head += b" " * (-len(head) % 4)
    return gzip.compress(struct.pack("<I", len(head)) + head + b"".join(b for *_, b in rows), 6, mtime=0)


def order_of(model):
    """Armour first and the big pieces before the small ones: a page that shows them as they come has the whole figure early"""
    def size(p):
        b = np.array(model.solids[p.name].bounding_box()) if p.name in model.solids else np.zeros(6)
        return float(np.prod(b[3:] - b[:3]))
    seen, out = set(), []
    for p in sorted(model.parts.values(), key=lambda p: (p.kind != "shell", -size(p), p.name)):
        if p.sha not in seen:
            seen.add(p.sha)
            out.append(p.sha)
    return out


class Work:
    def __init__(self, model):
        self.model, self.state, self.error, self.done, self.stop = model, "running", "", 0, False
        self.shas, self.packs, self.told = order_of(model), {}, False
        self.levels = {n: dict(mm=mm) for n, mm in LEVELS.items()}
        self.total = len(self.shas) * len(LEVELS)
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            for level in LEVELS:                             # the phone first: it has waited longest
                with ThreadPoolExecutor(THREADS) as pool:
                    rows = [(sha, *r) for sha, r in zip(self.shas, pool.map(lambda sha: self.one(sha, level), self.shas))]
                if self.stop:
                    return
                self.packs[level] = data = pack(rows)
                self.levels[level] |= dict(bytes=len(data), triangles=sum(h["t"] for _, h, _ in rows))
            self.state = "done"
        except Exception as e:                               # shown on the page
            self.state, self.error = "failed", f"Không làm được hình nhẹ: {fault(e)}"

    def one(self, sha, level):
        if self.stop:
            return dict(t=0), b""
        r = shape(sha, level, self.model.cache)
        self.done += 1
        return r


def work(app):
    with GUARD:
        w = JOBS.get(app)
        if w is None or w.told or [p.sha for p in w.model.parts.values()] != [p.sha for p in app.model.parts.values()]:
            if w:
                w.stop = True
            w = JOBS[app] = Work(app.model)
        w.told = w.state == "failed"                         # the page has been given the failure; its next question starts anew
        return w


def get_light(app, req):
    w = work(app)
    return dict(state=w.state, error=w.error, done=w.done, total=w.total, levels=w.levels)


def get_pack(app, req):
    level = req.args["level"]
    if level not in LEVELS:
        raise ApiError(404, "không có mức hình nhẹ này")
    w = work(app)
    if level not in w.packs:
        raise ApiError(409, w.error or f"đang làm hình nhẹ: {w.done}/{w.total}")
    return Reply(w.packs[level])


# ------------------------------------------------------------------ poses
def post_poses(app, req):
    Q = req.json().get("poses")
    if not isinstance(Q, list) or not 0 < len(Q) <= POSES or not all(isinstance(q, dict) and all(map(finite, q.values())) for q in Q):
        raise ApiError(400, f"poses phải là danh sách từ 1 đến {POSES} tư thế, mỗi tư thế là {{tên khớp: số độ}}")
    mech, out = app.mech, dict(q=[], reasons={}, forbidden=[])
    if mech is None:
        raise ApiError(409, "thiếu kinematics.json nên không xoay được khớp nào")
    used, T = sorted({s["body"] for s in solids(app.model)}), []
    for i, q in enumerate(Q):
        q, why = app.clamp({n: float(v) for n, v in q.items()})
        out["q"].append(q)
        out["reasons"] |= why
        if rules(mech, q):
            out["forbidden"].append(i)
        P = mech.pose(q)
        T.append([P.get(b, np.eye(4))[:3] for b in used])
    T = np.array(T)                                          # pose, body, 3, 4
    moves = np.abs(T - np.eye(4)[:3]).max((0, 2, 3)) > 1e-9
    T = np.round(T[:, moves], 6).reshape(len(Q), -1, 12)
    return dict(out, bodies=[b for b, m in zip(used, moves) if m], m=T.tolist())


ROUTES = [("GET", "/api/light", get_light), ("GET", "/api/light/pack/<level>", get_pack), ("POST", "/api/light/poses", post_poses)]

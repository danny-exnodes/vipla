"""Strength of one part: linear elasticity on a grid of cubes. mm, N, MPa, strain in %. An estimate, nothing printed or load-tested.

    solve(solid, E, nu, fixed=ball, load={**ball, "force": [x, y, z]}  or  move={**ball, "shift": [x, y, z]}, h=None)       ball = {"point": [x, y, z], "radius": r}

A cube is material if its centre is inside the solid. The held nodes do not move at all. The force is spread over the loaded ball; `shift` is how far that area moves on average along the
direction of the shift, it may turn and slide freely. Cubes have 8 nodes and three inner bending modes, so a wall of four cubes bends like the real one.
Every number is calculated twice, on cubes of h and on cubes a third larger. Whatever makes the number worthless raises StressError with a name in .code (see CODES); there is no result then."""
import functools
import json
import pathlib
import sys
import time

import manifold3d as mf
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_array, csr_array, dia_array
from scipy.sparse.linalg import LinearOperator, cg, splu
from scipy.spatial import cKDTree

RESIN = dict(E=1900.0, nu=0.4)                               # assumed for the tough resin of the plan (leg-snap/CONNECTIONS.md: 1800-2000 MPa, no data sheet yet)
STRAIN_LIMIT = 4.0                                           # %, SPEC section 6
CELLS = 1_500_000                                            # most cubes of material
BOX = 100_000_000                                            # most cubes of the box round the part, one byte each
WALL = 4                                                     # cubes through the thinnest loaded wall
CHANGE = 0.20                                                # largest difference of the strain or of the stiffness between the two grids
CRUMB = 8                                                    # cubes, largest lost piece that is dropped; all together at most 0.1 % of the part
RIM = 2                                                      # cells round the held and the loaded area whose strain comes from the way of holding, not from the part
TRIES = 3                                                    # cell sizes that are tried without a given h
FIRST = 40_000                                               # cubes of the first look, that finds the loaded wall
CODES = ("bad_input", "too_many_cells", "held_area_empty", "loaded_area_empty", "areas_meet", "separate_pieces", "gap_filled", "wall_too_coarse", "not_converged", "grid_not_converged", "too_long")
CHUNK = 4000                                                 # cubes at a time, so that they stay in the fast memory of one core
WARNING = ("Đây là ước tính, chưa in thử. Mặt cong và mặt nghiêng được tính như bậc thang. Chưa tính rão (nhựa lún dần khi bị giữ lâu), chưa tính lớp in. "
           "Ở góc nhọn bên trong, con số còn tăng khi chia ô nhỏ hơn. Coi nhựa là đàn hồi và độ cong là nhỏ.")


class StressError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def vn(v, digits=2):
    return f"{v:.{digits}f}".replace(".", ",")


# ------------------------------------------------------------------ one cube
@functools.lru_cache(maxsize=8)
def cube(nu):
    """-> (K 24x24 for E = 1 and side 1, S 8x6x24: strain at the 8 corners for side 1, C 6x6 for E = 1). Order xx yy zz xy yz zx; corner i has x = bit 0, y = bit 1, z = bit 2 of i."""
    C = np.zeros((6, 6))
    C[:3, :3] = nu
    C[np.arange(3), np.arange(3)] = 1 - nu
    C[np.arange(3, 6), np.arange(3, 6)] = (1 - 2 * nu) / 2
    C /= (1 + nu) * (1 - 2 * nu)
    corner = np.array([[i >> a & 1 for a in range(3)] for i in range(8)]) * 2 - 1

    def strain(at):
        """B 6x24 of the corners and G 6x9 of the inner modes 1 - x^2, 1 - y^2, 1 - z^2, at a point of the cube -1..1; side 1, so d/dx = 2 d/dxi"""
        f = 1 + corner * at
        dN = np.stack([corner[:, a] * f[:, (a + 1) % 3] * f[:, (a + 2) % 3] / 4 for a in range(3)], 1)
        out = []
        for d in (dN, np.diag(-4.0 * np.asarray(at))):
            M = np.zeros((6, len(d), 3))
            for a in range(3):
                M[a, :, a] = d[:, a]
                b = (a + 1) % 3
                M[3 + a, :, a], M[3 + a, :, b] = d[:, b], d[:, a]
            out.append(M.reshape(6, -1))
        return out

    K, Q, D = np.zeros((24, 24)), np.zeros((24, 9)), np.zeros((9, 9))
    for p in corner / 3 ** 0.5:
        B, G = strain(p)
        K, Q, D = K + B.T @ C @ B / 8, Q + B.T @ C @ G / 8, D + G.T @ C @ G / 8
    inner = -np.linalg.solve(D, Q.T)                         # the inner modes follow from the corners
    K = K + Q @ inner
    S = np.stack([B + G @ inner for B, G in map(strain, corner)])
    return (K + K.T) / 2, S, C


# ------------------------------------------------------------------ grid
def need(solid, h):
    """-> (cubes of material, cubes of the box), before anything is allocated"""
    b = np.array(solid.bounding_box())
    return solid.volume() / h ** 3, float(np.prod(np.ceil((b[3:] - b[:3]) / h - 1e-6)))


def smallest_h(solid):
    """Finest grid that is allowed, in steps of 0.001 mm."""
    b = np.array(solid.bounding_box())
    h = np.ceil(1000 * max((solid.volume() / CELLS) ** (1 / 3), (np.prod(b[3:] - b[:3]) / BOX) ** (1 / 3))) / 1000
    while any(n > most for n, most in zip(need(solid, h), (CELLS, BOX))):
        h = round(h + 0.001, 3)
    return float(h)


def _rows(polygons, n, lo, h):
    """One slice, rows along the first coordinate -> (inside n0 x n1, gaps [(i, j, width)] that lie between two neighbouring centres)"""
    P = [np.asarray(p, float) for p in polygons if len(p) > 2]
    inside = np.zeros((n[0], n[1]), bool)
    if not P:
        return inside, np.zeros((0, 3))
    a, b = np.concatenate(P), np.concatenate([np.roll(p, -1, 0) for p in P])
    up = b[:, 1] > a[:, 1]
    lo_, hi_ = np.where(up[:, None], a, b), np.where(up[:, None], b, a)
    first, last = (np.clip(np.ceil((v[:, 1] - lo[1]) / h - 0.5).astype(int), 0, n[1]) for v in (lo_, hi_))
    k = np.repeat(np.arange(len(a)), last - first)           # edge of every crossing
    j = np.arange(len(k)) - np.repeat(np.cumsum(last - first) - (last - first), last - first) + first[k]
    x = lo_[k, 0] + (lo[1] + (j + 0.5) * h - lo_[k, 1]) * (hi_[k, 0] - lo_[k, 0]) / (hi_[k, 1] - lo_[k, 1])
    i = np.clip(np.ceil((x - lo[0]) / h - 0.5).astype(int), 0, n[0])
    way = np.where(up[k], -1, 1)                             # outlines run counter-clockwise: the edge met first goes down
    D = np.zeros((n[0] + 1, n[1]), int)
    np.add.at(D, (i, j), way)
    inside = np.cumsum(D, 0)[:-1] > 0
    o = np.lexsort((-way, x, j))                             # touching outlines: in before out, so that they count as one
    i, j, x, depth = i[o], j[o], x[o], np.cumsum(way[o])
    g = np.flatnonzero((depth[:-1] == 0) & (j[1:] == j[:-1]) & (i[1:] == i[:-1]) & (x[1:] - x[:-1] > 1e-5))
    g = g[(i[g] > 0) & (i[g] < n[0])]
    g = g[inside[i[g] - 1, j[g]] & inside[i[g], j[g]]]
    return inside, np.c_[i[g], j[g], x[g + 1] - x[g]]


def grid(solid, h):
    """-> (inside nx x ny x nz, corner of the box, cubes dropped as crumbs). Raises if it is too large, in pieces, or if it fills a gap of the part."""
    cells, box = need(solid, h)
    if cells > CELLS or box > BOX:
        raise StressError("too_many_cells", f"ô {vn(h, 3)} mm cần khoảng {cells / 1e6:.1f} triệu ô, nhiều nhất là 1,5 triệu. Ô nhỏ nhất dùng được là {vn(smallest_h(solid), 3)} mm.")
    b = np.array(solid.bounding_box())
    n = np.maximum(np.ceil((b[3:] - b[:3]) / h - 1e-6), 1).astype(int)
    lo = (b[:3] + b[3:] - n * h) / 2
    inside, gaps = np.zeros(n, bool), []
    for k in range(n[2]):
        polygons = solid.slice(lo[2] + (k + 0.5) * h).to_polygons()
        inside[:, :, k], g = _rows(polygons, n, lo, h)
        gaps += [(i, j, k, w) for i, j, w in g]
        _, g = _rows([np.asarray(p)[::-1, ::-1] for p in polygons], n[[1, 0]], lo[[1, 0]], h)
        gaps += [(i, j, k, w) for j, i, w in g]
    turned = solid.transform(np.array([[0, 0, 1.0, 0], [1, 0, 0, 0], [0, 1, 0, 0]]))        # (z, x, y): slices across y, rows along z
    for k in range(n[1]):
        _, g = _rows(turned.slice(lo[1] + (k + 0.5) * h).to_polygons(), n[[2, 0]], lo[[2, 0]], h)
        gaps += [(i, k, j, w) for j, i, w in g]
    name, pieces = ndimage.label(inside)
    size, crumbs = np.bincount(name.ravel())[1:], 0
    if pieces > 1:                                           # single cubes left over at a sharp edge are dropped and counted; anything larger is a piece of the part
        small = size <= CRUMB
        if small.sum() == pieces - 1 and size[small].sum() <= size.sum() / 1000:
            crumbs, pieces = int(size[small].sum()), 1
            inside &= name == np.argmax(size) + 1
    if pieces != 1:
        size = np.sort(size)[::-1]
        raise StressError("separate_pieces", f"với ô {vn(h)} mm, mảnh rời thành {pieces} khối (số ô: {', '.join(map(str, size[:5]))}{' …' if pieces > 5 else ''})." + (
            " Bản thân mảnh gồm nhiều khối rời nhau." if len(solid.decompose()) > 1 else " Có chỗ mỏng hơn một ô, hãy dùng ô nhỏ hơn.") if pieces else f"ô {vn(h)} mm quá lớn, không ô nào nằm trong mảnh.")
    _filled(np.array(gaps, float).reshape(-1, 4), inside.shape, lo, h)
    return inside, lo, crumbs


def _filled(gaps, shape, lo, h):
    """A gap without a cube of its own glues both sides together. At the bottom of a notch that is a line of cubes and does no harm; over an area it does."""
    if not len(gaps):
        return
    mark = np.zeros(shape, bool)
    ijk = gaps[:, :3].astype(int)
    mark[tuple(ijk.T)] = True
    name, _ = ndimage.label(mark, np.ones((3, 3, 3)))
    of = name[tuple(ijk.T)]
    for c in np.unique(of):
        at = ijk[of == c].astype(float)
        spread = np.sqrt(12 * np.linalg.eigvalsh(np.cov(at.T))) if len(at) > 8 else np.zeros(3)
        if spread[1] > 3:
            w, p = np.median(gaps[of == c, 3]), lo + (at.mean(0) + 0.5) * h
            raise StressError("gap_filled", f"khe {vn(w)} mm gần điểm ({', '.join(vn(v, 1) for v in p)}) hẹp hơn một ô {vn(h)} mm nên lưới dán hai mặt khe vào nhau, kết quả sẽ cứng hơn thật. Cần ô không quá {vn(w)} mm.")


# ------------------------------------------------------------------ equations
def _ball(P, ball, what, code, h):
    hit = np.linalg.norm(P - ball["point"], axis=1) <= ball["radius"]
    p = P[hit]
    if len(p) < 4 or np.linalg.svd(p - p.mean(0), compute_uv=False)[1] < h / 2:
        raise StressError(code, f"{what} chạm {len(p)} nút lưới, chưa đủ để tính: đặt điểm lên mảnh, tăng bán kính (đang là {vn(ball['radius'])} mm) hoặc dùng ô nhỏ hơn (đang là {vn(h)} mm).")
    return hit


def _blocks(P, conn, held, K, h):
    """Second level of the solver: the part as rigid blocks of some cubes each. Its answer brings the far-reaching bending at once, which would else take thousands of rounds.
    -> (matrix nodes <- blocks, solver of the small system)"""
    side = max(4, round((len(P) / 2500) ** (1 / 3)))
    key = np.floor((P - P.min(0)) / (side * h) + 1e-6).astype(np.int64)
    _, block = np.unique(key @ [1 << 40, 1 << 20, 1], return_inverse=True)
    count = np.bincount(block)
    x = (P - np.stack([np.bincount(block, P[:, a]) / count for a in range(3)], 1)[block]) / (side * h)
    R = np.zeros((len(P), 3, 6))                             # shift of a node when its block moves by one of 3 shifts and 3 turns
    R[:, range(3), range(3)] = 1
    for a in range(3):
        R[:, (a + 1) % 3, 3 + a], R[:, (a + 2) % 3, 3 + a] = -x[:, (a + 2) % 3], x[:, (a + 1) % 3]
    R[held] = 0
    n = 6 * len(count)
    lift = csr_array((R.ravel(), (6 * block[:, None] + np.arange(6)).repeat(3, 0).ravel(), np.arange(0, R.size + 1, 6)), (3 * len(P), n))
    b = block[conn]
    edge = np.flatnonzero((b != b[:, :1]).any(1) | held[conn].any(1))                     # a cube that moves with one block is not strained
    pair, of = np.unique(b[edge][:, :, None] * len(count) + b[edge][:, None, :], return_inverse=True)
    of, A = of.reshape(-1, 64), np.zeros((len(pair), 36))
    for i in range(0, len(edge), CHUNK):
        e = edge[i:i + CHUNK]
        Z = np.zeros((len(e), 24, 48))
        for a in range(8):
            Z[:, 3 * a:3 * a + 3, 6 * a:6 * a + 6] = R[conn[e, a]]
        x = (Z.transpose(0, 2, 1) @ (K @ Z)).reshape(-1, 8, 6, 8, 6).transpose(0, 1, 3, 2, 4).reshape(-1, 36)
        A += csr_array((np.ones(len(x)), of[i:i + CHUNK].ravel(), np.arange(len(x) + 1)), (len(x), len(pair))).T @ x
    row, column = (6 * v[:, None, None] for v in np.divmod(pair, len(count)))
    row, column = np.broadcast_arrays(row + np.arange(6)[:, None], column + np.arange(6))
    A = coo_array((A.ravel(), (row.ravel(), column.ravel())), (n, n)).tocsc()
    s = A.diagonal()
    # positive definite, so no pivoting: with it the factors fill up and take 80 times as long
    return lift, splu(A + dia_array((np.where(s > 0, 1e-9 * s, 1.0)[None], [0]), (n, n)).tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options=dict(SymmetricMode=True)).solve


def _calculate(solid, h, E, nu, fixed, area, way, iterations, tell):
    """One grid, pushed so that the loaded area moves 1 mm along `way` -> dict with the nodes and their strain (1), stress (MPa) and shift (mm) and the force (N)"""
    inside, lo, crumbs = grid(solid, h)
    cell = np.argwhere(inside)
    if abs(len(cell) * h ** 3 / solid.volume() - 1) > 0.15:
        raise StressError("grid_not_converged", f"với ô {vn(h)} mm, thể tích của lưới lệch {vn(100 * abs(len(cell) * h ** 3 / solid.volume() - 1), 0)} % so với mảnh thật: có chỗ mỏng bị mất hoặc bị dày lên. Hãy dùng ô nhỏ hơn.")
    m = np.array(inside.shape) + 1
    corner = np.array([[i >> a & 1 for a in range(3)] for i in range(8)])
    flat = np.stack([np.ravel_multi_index((cell + c).T, m) for c in corner], 1)
    number = np.zeros(int(np.prod(m)), np.int64)
    number[flat] = 1
    nodes = np.flatnonzero(number)
    number[nodes] = np.arange(len(nodes))
    conn, N = number[flat], len(nodes)
    P = lo + np.stack(np.unravel_index(nodes, m), 1) * h
    held, pushed = _ball(P, fixed, "Chỗ giữ", "held_area_empty", h), _ball(P, area, "Chỗ đẩy", "loaded_area_empty", h)
    if (held & pushed).any():
        raise StressError("areas_meet", "chỗ giữ và chỗ đẩy chạm vào nhau: dời một trong hai, hoặc giảm bán kính.")
    K, S, C = cube(nu)
    K, touch = K * E * h, np.bincount(conn.ravel(), minlength=N)
    parts = [(conn[i:i + CHUNK] - (first := conn[i:i + CHUNK].min()), slice(first, conn[i:i + CHUNK].max() + 1)) for i in range(0, len(conn), CHUNK)]       # nodes of neighbours have neighbouring numbers

    def gather(F, f):
        """Adds what each cube has at its corners (cubes x 8 x k, one block per part) to the nodes."""
        for (c, at), x in zip(parts, F):
            for a in range(f.shape[1]):
                f[at, a] += np.bincount(c.ravel(), x[..., a].ravel(), at.stop - at.start)
        return f

    def stiff(u):
        u = u.reshape(-1, 3).copy()
        keep = u[held]
        u[held] = 0
        f = gather(((u[at][c].reshape(-1, 24) @ K).reshape(-1, 8, 3) for c, at in parts), np.zeros((N, 3)))
        f[held] = keep
        return f.ravel()

    share = np.where(pushed, touch, 0) / touch[pushed].sum()
    b = (share[:, None] * way).ravel()
    lift, small = _blocks(P, conn, held, K, h)
    d = np.where(held, 1.0, K[0, 0] * touch)[:, None]

    def rough(r):
        return (r.reshape(-1, 3) / d).ravel() + lift @ small(lift.T @ r)
    done = [0]

    def step(_):
        done[0] += 1
        if done[0] % 10 == 0:
            tell(done[0], len(conn))
    tell(0, len(conn))
    u, fault = cg(LinearOperator((3 * N, 3 * N), matvec=stiff, dtype=float), b, rtol=1e-6, maxiter=iterations, M=LinearOperator((3 * N, 3 * N), matvec=rough, dtype=float), callback=step)
    if fault or not np.isfinite(u).all() or np.linalg.norm(stiff(u) - b) > 1e-5 * np.linalg.norm(b):
        raise StressError("not_converged", f"phép giải chưa hội tụ sau {done[0]} vòng lặp (ô {vn(h)} mm, {len(conn)} ô) nên không có kết quả.")
    u = u.reshape(-1, 3)
    force = 1 / float(share @ u @ way)
    u *= force
    e = gather(((u[at][c].reshape(-1, 24) @ S.reshape(48, 24).T).reshape(-1, 8, 6) / h for c, at in parts), np.zeros((N, 6))) / touch[:, None]
    T = np.zeros((N, 3, 3))
    for a in range(3):
        T[:, a, a] = e[:, a]
        T[:, a, (a + 1) % 3] = T[:, (a + 1) % 3, a] = e[:, 3 + a] / 2
    strain = np.abs(np.linalg.eigvalsh(T)).max(1)
    t = e @ C * E
    mises = np.sqrt(((t[:, 0] - t[:, 1]) ** 2 + (t[:, 1] - t[:, 2]) ** 2 + (t[:, 2] - t[:, 0]) ** 2) / 2 + 3 * (t[:, 3:] ** 2).sum(1))
    return dict(h=h, cells=len(conn), P=P, held=held, pushed=pushed, strain=strain, mises=mises, u=u, force=force, iterations=done[0], crumbs=crumbs)


def _free(r, rim):
    """Nodes farther than `rim` from the held and from the loaded area."""
    far = np.ones(len(r["P"]), bool)
    for area in (r["held"], r["pushed"]):
        far &= cKDTree(r["P"][area]).query(r["P"], distance_upper_bound=rim * (1 + 1e-9))[0] == np.inf
    if not far.any():
        raise StressError("areas_meet", "chỗ giữ và chỗ đẩy quá gần nhau, giữa chúng không còn chỗ nào để đọc độ giãn: dời ra xa hoặc giảm bán kính.")
    return far


# ------------------------------------------------------------------ walls
def _faces(solid, length):
    """Middle, outward normal and area of the triangles of the surface, none longer than about `length`."""
    m = solid.refine_to_length(float(length)).to_mesh()
    X = np.asarray(m.vert_properties, float)[:, :3][np.asarray(m.tri_verts)]
    n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0])
    a = np.linalg.norm(n, axis=1)
    ok = a > 1e-9
    return X[ok].mean(1), n[ok] / a[ok, None], a[ok] / 2


def _thin(solid, at, normal, area, most=200):
    """Thickness that 5 % of this surface stay below: straight through from the surface to the other side."""
    use = np.arange(len(at))
    if len(at) > most:                                       # evenly by area
        c = np.cumsum(area)
        use = np.unique(np.searchsorted(c, (np.arange(most) + 0.5) / most * c[-1]))
    far, d, w = float(np.ptp(np.array(solid.bounding_box()).reshape(2, 3), axis=0).sum()), [], []
    for i in use:
        hit = solid.ray_cast(tuple(at[i] - 1e-4 * normal[i]), tuple(at[i] - far * normal[i]))
        if hit:
            d.append(float(min(np.linalg.norm(np.subtract(x.position, at[i])) for x in hit)))
            w.append(area[i])
    if not d:
        return np.inf
    o = np.argsort(d)
    c = np.cumsum(np.array(w)[o])
    return float(np.array(d)[o][np.searchsorted(c, 0.05 * c[-1])])


def _loaded_wall(solid, r, far):
    """Thinnest wall where the surface is strained at least half as much as anywhere on the surface (inside a block pressed from both ends it can be more)."""
    at, n, a = _faces(solid, max(2 * r["h"], (solid.surface_area() / 40_000) ** 0.5))
    k = cKDTree(r["P"]).query(at)[1]
    s = np.where(far[k], r["strain"][k], 0)
    hot = far[k] & (s >= 0.5 * s.max())
    wall = _thin(solid, at[hot], n[hot], a[hot]) if hot.any() else np.inf
    if not np.isfinite(wall):
        raise StressError("wall_too_coarse", "không đo được thành đang chịu lực nên không biết cỡ ô này có đủ nhỏ không. Dời chỗ giữ và chỗ đẩy ra xa nhau, hoặc giảm bán kính.")
    return wall


# ------------------------------------------------------------------ the question
def _number(v, name, least, most):
    if isinstance(v, bool) or not isinstance(v, (int, float, np.floating, np.integer)) or not least < v < most:
        raise StressError("bad_input", f"{name} phải là một số lớn hơn {least:g} và nhỏ hơn {most:g}")
    return float(v)


def _vector(v, name):
    try:
        p = np.array(v, float)
    except (TypeError, ValueError):
        p = np.zeros(0)
    if p.shape != (3,) or not np.isfinite(p).all() or np.abs(p).max() > 1e6:
        raise StressError("bad_input", f"{name} phải là ba số")
    return p


def question(E, nu, fixed, load, move, h):
    """Checks the input. -> (E, nu, held ball, loaded ball, unit vector, size, h)"""
    E, nu = _number(E, "Độ cứng E (MPa)", 0, 1e6), _number(nu, "Hệ số nở ngang", -1e-9, 0.46)
    if h is not None:
        h = _number(h, "Cỡ ô (mm)", 0, 1e3)
    if (load is None) == (move is None):
        raise StressError("bad_input", "cần đúng một trong hai: lực hoặc độ cong")

    def ball(b, name):
        if not isinstance(b, dict):
            raise StressError("bad_input", f"chưa chọn {name}")
        return dict(point=_vector(b.get("point"), f"Điểm của {name}"), radius=_number(b.get("radius"), f"Bán kính của {name} (mm)", 0, 1e6))
    held, area = ball(fixed, "chỗ giữ"), ball(load or move, "chỗ đẩy")
    v = _vector(load.get("force"), "Lực (N)") if load else _vector(move.get("shift"), "Độ cong (mm)")
    size = float(np.linalg.norm(v))
    if size < 1e-9:
        raise StressError("bad_input", "lực hoặc độ cong phải khác 0")
    return E, nu, held, area, v / size, size, h


def solve(solid, E=RESIN["E"], nu=RESIN["nu"], *, fixed, load=None, move=None, h=None, iterations=20_000, progress=None):
    """-> dict: max_strain_pct (largest stretch or squeeze in any direction, outside the rims), max_mises_mpa, force_n, shift_mm, where, edge_strain_pct (largest one within the rims),
    change_pct (difference to the coarser grid), finer_strain_pct (where the largest strain is heading with ever smaller cubes, if the error shrinks like h), wall_mm (thinnest loaded wall), h, cells, crumbs (cubes dropped at sharp edges), field {points, strain_pct, mises_mpa, shift_mm at every node}, warning.
    progress(phase, iterations, cells) is called now and then and may raise to stop. h=None: chosen so that the thinnest loaded wall gets WALL cells."""
    E, nu, fixed, area, way, size, h = question(E, nu, fixed, load, move, h)
    tell = progress or (lambda *a: None)
    run = lambda h, phase: _calculate(solid, h, E, nu, fixed, area, way, iterations, lambda i, n: tell(phase, i, n))
    if h is not None:
        return _answer(solid, run, h, size, bool(load))
    wall, least = _choose(solid, run, area), smallest_h(solid)
    n = max(WALL, int(np.ceil(2 * wall / min(fixed["radius"], area["radius"]) - 1e-6)))    # the balls need some cubes too
    if wall / n < least:
        raise StressError("too_many_cells", f"thành mỏng nhất đang chịu lực dày khoảng {vn(wall)} mm, cần ô {vn(wall / n, 3)} mm, tức là hơn 1,5 triệu ô. Ô nhỏ nhất dùng được cho mảnh này là {vn(least, 3)} mm.")
    for i in range(TRIES):                                   # smaller cubes where the first ones were not enough
        try:
            grid(solid, _second(wall / n, n))                # quick: a fault of the second grid must not cost the first solution
            return _answer(solid, run, wall / n, size, bool(load))
        except StressError as e:
            n = int(np.ceil(1.5 * n))
            if e.code not in ("grid_not_converged", "wall_too_coarse", "separate_pieces", "gap_filled") or i == TRIES - 1 or wall / n < least:
                raise


def _second(h, n):
    """Cubes of the grid to compare with: a third larger, with a whole number of them through the loaded wall: 3 where the first grid has 4"""
    return h * n / max(WALL - 1, int(0.75 * n + 0.05))


def _answer(solid, run, h, size, by_force):
    fine = run(h, "fine")
    far = _free(fine, RIM * h)
    wall = _loaded_wall(solid, fine, far)
    if wall / h < WALL - 0.05:
        raise StressError("wall_too_coarse", f"thành mỏng nhất đang chịu lực dày {vn(wall)} mm, chỉ được {vn(wall / h, 1)} ô {vn(h)} mm. Cần ít nhất {WALL} ô: đặt cỡ ô không quá {vn(wall / WALL)} mm, hoặc để trống.")
    n = wall / h
    h2 = _second(h, n)
    coarse = run(h2, "coarse")
    top = lambda r, use: float(r["strain"][use].max())
    strain, before = top(fine, far), top(coarse, _free(coarse, RIM * h))
    change, stiffer = abs(strain / before - 1), abs(fine["force"] / coarse["force"] - 1)
    if by_force:                                             # at a given force both the strain and the bend follow from the stiffness
        change = abs(strain / fine["force"] * coarse["force"] / before - 1)
    if max(change, stiffer) > CHANGE:
        raise StressError("grid_not_converged", f"lưới chưa hội tụ: giữa ô {vn(h2)} mm và ô {vn(h)} mm, độ giãn đổi {vn(100 * change, 0)} % và độ cứng đổi {vn(100 * stiffer, 0)} %, mức cho phép là {vn(100 * CHANGE, 0)} %. Hãy dùng ô nhỏ hơn, tốt nhất là chia hết thành {vn(wall)} mm, ví dụ {vn(wall / (int(n + 0.05) + 1), 3)} mm.")
    k = size / fine["force"] if by_force else size
    at = np.flatnonzero(far)[np.argmax(fine["strain"][far])]
    change = max(change, stiffer)
    return dict(max_strain_pct=100 * k * strain, finer_strain_pct=100 * k * strain * (1 + change / (h2 / h - 1)), max_mises_mpa=k * float(fine["mises"][far].max()), force_n=k * fine["force"], shift_mm=k, where=fine["P"][at].tolist(),
                edge_strain_pct=100 * k * float(fine["strain"][~far].max()), change_pct=100 * change, wall_mm=wall, h=h, cells=fine["cells"], crumbs=fine["crumbs"], iterations=fine["iterations"], warning=WARNING,
                field=dict(points=fine["P"], strain_pct=100 * k * fine["strain"], mises_mpa=k * fine["mises"], shift_mm=k * fine["u"]))


def _choose(solid, run, area):
    """Thinnest wall that carries the load, found on a rough grid."""
    at, n, a = _faces(solid, max((solid.volume() / FIRST) ** (1 / 3), 0.2))
    near = np.linalg.norm(at - area["point"], axis=1) <= 2 * area["radius"]
    thin = min(_thin(solid, at[s], n[s], a[s]) if s.any() else np.inf for s in (np.ones(len(at), bool), near))
    least = smallest_h(solid)
    h = max(min(thin / 2, (solid.volume() / 500) ** (1 / 3)), (solid.volume() / FIRST) ** (1 / 3), least)
    for _ in range(12):
        try:
            r = run(h, "first")
            wall = _loaded_wall(solid, r, _free(r, 2 * h))
            if wall / h >= 1.9 or h <= least:                # seen well enough to trust where the load goes
                return wall
            h = max(wall / 2, least)
        except StressError as e:                             # a rough grid loses thin places: try a finer one, up to the finest
            if e.code not in ("separate_pieces", "gap_filled", "grid_not_converged", "held_area_empty", "loaded_area_empty", "areas_meet") or h <= least:
                raise
            if e.code.endswith("empty") and h < area["radius"] / 4:
                raise
            h = max(h / 1.4, least)
    raise StressError("wall_too_coarse", "không tự tìm được cỡ ô cho mảnh này: hãy gõ cỡ ô.")


def verdict(r, limit=STRAIN_LIMIT):
    """over, under, or unclear: smaller cubes would probably pass the limit, or the rim of the held or loaded area is over it."""
    if r["max_strain_pct"] > limit:
        return "over"
    return "unclear" if r["finer_strain_pct"] > limit or r["edge_strain_pct"] > limit else "under"


def surface(solid, r):
    """The part as it is, cut into small triangles, with the strain at every corner -> (V float32, T uint32, strain % float32)"""
    m = solid.refine_to_length(float(max(1.5 * r["h"], (solid.surface_area() / 60_000) ** 0.5))).to_mesh()
    V, f = np.asarray(m.vert_properties, np.float32)[:, :3], r["field"]
    d, k = cKDTree(f["points"]).query(V, k=4)
    w = 1 / np.maximum(d, 1e-6 * r["h"]) ** 2
    return V, np.asarray(m.tri_verts, np.uint32), ((f["strain_pct"][k] * w).sum(1) / w.sum(1)).astype(np.float32)


# ------------------------------------------------------------------ a process of its own, for the page
def main(folder):
    """folder/job.json -> folder/field.bin and folder/result.json, or folder/result.json with a fault. Progress goes to stdout, one JSON line each."""
    from .model import read_mesh, solid_of
    folder = pathlib.Path(folder)
    job = json.loads((folder / "job.json").read_text(encoding="utf-8"))
    last = [0.0]

    def tell(phase, iteration, cells):
        if time.monotonic() - last[0] > 0.3 or not iteration:
            last[0] = time.monotonic()
            print(json.dumps(dict(phase=phase, iteration=iteration, cells=cells)), flush=True)
    try:
        V, T, _ = read_mesh(job["sha"], job["cache"])
        solid, problem = solid_of(V, T)
        if solid is None:
            raise StressError("bad_input", problem)
        r = solve(solid, **job["question"], progress=tell)
        X, T, s = surface(solid, r)
        (folder / "field.bin").write_bytes(np.array([len(X), len(T)], "<u4").tobytes() + X.astype("<f4").tobytes() + T.astype("<u4").tobytes() + s.astype("<f4").tobytes())
        out = dict(result={**{k: v for k, v in r.items() if k != "field"}, "verdict": verdict(r), "limit_pct": STRAIN_LIMIT})
    except StressError as e:
        out = dict(code=e.code, error=str(e))
    except MemoryError:
        out = dict(code="too_many_cells", error="không đủ bộ nhớ cho lưới này, hãy dùng ô lớn hơn.")
    (folder / "result.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])

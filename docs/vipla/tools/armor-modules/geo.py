"""Ngôn ngữ mô tả hình bằng trường khoảng cách, tính bằng lõi Rust (../geo-rs, dựng: bash ../geo-rs/build.sh).

Viết hình bằng biểu thức trên X, Y, Z (âm = bên trong), Python chỉ dựng cây biểu thức; Rust tính trên lưới voxel đa luồng,
làm mượt, dựng lưới tam giác kín. Biểu thức trùng nhau chỉ tính một lần."""
import ctypes as C
import math
import pathlib

import numpy as np

LIB = pathlib.Path(__file__).resolve().parents[4] / "env/tools/rust/vipla_geo.dll"
_l = C.CDLL(str(LIB)); _p = C.c_void_p
_l.vg_build.restype = _p
_l.vg_build.argtypes = [_p, _p, C.c_size_t, C.c_size_t, _p, _p, C.c_size_t, _p, _p, C.c_float, C.c_float, C.c_float, C.c_float, _p]
_l.vg_size.argtypes = [_p, _p]; _l.vg_mesh.argtypes = [_p, _p, _p]; _l.vg_free.argtypes = [_p]
_l.vg_collide.argtypes = [_p, C.c_size_t, _p, C.c_size_t, _p, C.c_size_t, _p]
_l.vg_visible.argtypes = [_p, C.c_size_t, _p, C.c_size_t, _p, C.c_size_t, C.c_float, _p]
CONST, X_, Y_, Z_, ADD, SUB, MUL, DIV, NEG, ABS, MIN, MAX, SMAX, SQRT, SIN, COS, ATAN2D, HYPOT, SEL, TAB1, TAB2, GRID3, POW, ADDI, MULI, MAXI, MINI, MODI, EXP, LOG = range(30)


class E:
    __slots__ = ("op", "a", "k", "tab"); __array_priority__ = 1000; pool = {}

    def __new__(cls, op, a=(), k=0.0, tab=None):
        key = (op, tuple(map(id, a)), float(k), id(tab)); e = cls.pool.get(key)
        if e is None:
            e = object.__new__(cls); e.op, e.a, e.k, e.tab = op, tuple(a), float(k), tab; cls.pool[key] = e
        return e

    def __add__(s, o): return E(ADDI, (s,), o) if num(o) else E(ADD, (s, o))
    __radd__ = __add__
    def __sub__(s, o): return E(ADDI, (s,), -o) if num(o) else E(SUB, (s, o))
    def __rsub__(s, o): return E(ADDI, (E(NEG, (s,)),), o)
    def __mul__(s, o): return E(MULI, (s,), o) if num(o) else E(MUL, (s, o))
    __rmul__ = __mul__
    def __truediv__(s, o): return E(MULI, (s,), 1 / o) if num(o) else E(DIV, (s, o))
    def __rtruediv__(s, o): return E(DIV, (E(CONST, (), o), s))
    def __neg__(s): return E(NEG, (s,))
    def __abs__(s): return E(ABS, (s,))
    def __pow__(s, n): return s * s if n == 2 else E(POW, (s,), n)
    def __mod__(s, n): return E(MODI, (s,), n)


def num(v): return not isinstance(v, E)
def const(v): return E(CONST, (), v)
def ex(v): return const(v) if num(v) else v


X, Y, Z = E(X_), E(Y_), E(Z_)
def vmin(a, *r):
    for b in r: a = E(MINI, (a,), b) if num(b) else E(MINI, (b,), a) if num(a) else E(MIN, (a, b))
    return a
def vmax(a, *r):
    for b in r: a = E(MAXI, (a,), b) if num(b) else E(MAXI, (b,), a) if num(a) else E(MAX, (a, b))
    return a
def clip(a, lo, hi): return vmin(vmax(a, lo), hi)
FIL = 0.45
def smax(a, b, k=FIL): return E(SMAX, (ex(a), ex(b)), k)
def smin(a, b, k=FIL): return -smax(-ex(a), -ex(b), k)
def allof(*f, k=FIL):                      # giao, bo mép
    r = f[0]
    for g in f[1:]: r = smax(r, g, k)
    return r
def anyof(*f, k=FIL):                      # hợp, bo góc lõm
    r = f[0]
    for g in f[1:]: r = smin(r, g, k)
    return r
def sqrt(a): return E(SQRT, (a,))
def sin(a): return E(SIN, (a,))
def cos(a): return E(COS, (a,))
def exp(a): return E(EXP, (a,))
def hypot(a, b): return E(HYPOT, (ex(a), ex(b)))
def atan2d(a, b): return E(ATAN2D, (a, b))
def where(c, a, b): return E(SEL, (c, ex(a), ex(b)))     # c < 0 → a, ngược lại b


class Tab:
    def __init__(s, lo, h, d):
        s.d = np.ascontiguousarray(d, np.float32); s.n = tuple(s.d.shape) + (1,) * (3 - s.d.ndim); s.lo = tuple(lo) + (0.,) * (3 - len(lo)); s.h = tuple(h) + (1.,) * (3 - len(h))


def interp(a, xp, fp, smooth=0.0):
    """Nội suy 1 chiều; smooth: làm trơn đường bằng Gauss (đơn vị của trục x)."""
    import scipy.ndimage as nd
    h = (xp[-1] - xp[0]) / 400; g = np.arange(xp[0] - 3 * smooth, xp[-1] + 3 * smooth + h, h); f = np.interp(g, xp, fp)
    return E(TAB1, (a,), tab=Tab((g[0],), (h,), nd.gaussian_filter1d(f, smooth / h, mode="nearest") if smooth else f))
def lookup2(a, b, t): return E(TAB2, (a, b), tab=t)
def grid3(a, b, c, t): return E(GRID3, (a, b, c), tab=t)


def at(e, P, memo=None):
    """Thay (X, Y, Z) của biểu thức e bằng P: dời hoặc xoay hình."""
    memo = {id(X): ex(P[0]), id(Y): ex(P[1]), id(Z): ex(P[2])} if memo is None else memo
    st = [e]
    while st:
        c = st[-1]
        if id(c) in memo: st.pop(); continue
        w = [q for q in c.a if id(q) not in memo]
        if w: st += w; continue
        memo[id(c)] = E(c.op, [memo[id(q)] for q in c.a], c.k, c.tab); st.pop()
    return memo[id(e)]


def compile_(e):
    order, seen, st = [], set(), [(e, 0)]
    while st:
        c, d = st.pop()
        if d: order.append(c); continue
        if id(c) in seen: continue
        seen.add(id(c)); st.append((c, 1)); st += [(q, 0) for q in c.a if id(q) not in seen]
    # thứ tự có thể trùng khi một nút được đẩy hai lần trước khi thăm: lọc và bảo đảm con đứng trước
    done, o2 = set(), []
    def visit(c):
        s = [c]
        while s:
            q = s[-1]
            if id(q) in done: s.pop(); continue
            w = [r for r in q.a if id(r) not in done]
            if w: s += w
            else: done.add(id(q)); o2.append(q); s.pop()
    visit(e); last = {}
    for i, c in enumerate(o2):
        for q in c.a: last[id(q)] = i
    last[id(e)] = len(o2); free, reg, nreg, code, imm, tabs, ti = [], {}, 1, [], [], [], {}
    for i, c in enumerate(o2):
        a = [reg[id(q)] for q in c.a]
        for q in set(map(id, c.a)):
            if last[q] == i: free.append(reg[q])
        if i == len(o2) - 1: d = 0
        elif free: d = free.pop()
        else: d = nreg; nreg += 1
        reg[id(c)] = d; k = c.k; a += [0] * (3 - len(a))
        if c.tab is not None:
            t = ti.setdefault(id(c.tab), len(tabs))
            if t == len(tabs): tabs.append(c.tab)
            if c.op == GRID3: k = t
            else: a[1 if c.op == TAB1 else 2] = t
        code.append([c.op, d, *a]); imm.append(k)
    return np.array(code, np.int32), np.array(imm, np.float32), nreg, tabs


class Solid:
    """Khối đã dựng: lưới kín + trường khoảng cách để kiểm va chạm."""
    def __init__(s, e, lo, hi, p=0.4, sigma=0.75, min_mm3=20.0, lip=1.6):
        code, imm, nr, tabs = compile_(e); lo = np.array(lo, np.float32) - 3 * p
        n = (np.ceil((np.array(hi) - lo) / p).astype(int) + 4).astype(np.uint32); b = C.c_uint32()
        tm = np.array([[*t.lo, *t.h, *t.n] for t in tabs], np.float32).reshape(-1, 9); td = np.concatenate([t.d.ravel() for t in tabs]) if tabs else np.zeros(1, np.float32)
        s.h = _l.vg_build(code.ctypes.data, imm.ctypes.data, len(code), nr, tm.ctypes.data, td.ctypes.data, len(tabs), lo.ctypes.data, n.ctypes.data, p, sigma, min_mm3, lip, C.byref(b))
        s.bodies = b.value; z = np.zeros(2, np.uint64); _l.vg_size(s.h, z.ctypes.data)
        s.v = np.empty((int(z[0]), 3), np.float32); s.t = np.empty((int(z[1]), 3), np.uint32)
        if len(s.t): _l.vg_mesh(s.h, s.v.ctypes.data, s.t.ctypes.data)

    def __del__(s):
        if getattr(s, "h", None): _l.vg_free(s.h); s.h = None

    def mesh(s):
        import trimesh
        return trimesh.Trimesh(s.v, s.t.astype(np.int64), process=False)


def _hs(S): return (_p * len(S))(*[s.h for s in S])


def collide(S, M, pairs):
    """Độ lún lớn nhất (mm) [tư thế][cặp]. M: [tư thế, khối, 4, 4]."""
    m = np.ascontiguousarray(M[:, :, :3, :], np.float32); q = np.array(pairs, np.uint32).reshape(-1, 2); o = np.empty((len(M), len(q)), np.float32)
    _l.vg_collide(_hs(S), len(S), m.ctypes.data, len(M), q.ctypes.data, len(q), o.ctypes.data); return o


def visible(S, M, res=0.5, elev=15.0, center=(0, 0, 0), views=8):
    """Số điểm ảnh mỗi khối là vật nhìn thấy trước nhất, cộng qua `views` hướng quanh thân. [tư thế][khối]."""
    M = M.copy(); M[:, :, :3, 3] -= np.asarray(center); D = []
    for k in range(views):
        y, e = 2 * math.pi * k / views, math.radians(elev); d = -np.array([math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e)])
        u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); D.append([d, u, np.cross(u, d)])
    D = np.ascontiguousarray(D, np.float32); m = np.ascontiguousarray(M[:, :, :3, :], np.float32); o = np.empty((len(M), len(S)), np.uint32)
    _l.vg_visible(_hs(S), len(S), m.ctypes.data, len(M), D.ctypes.data, views, res, o.ctypes.data); return o


if __name__ == "__main__":                       # tự kiểm: thể tích, tính kín, va chạm, độ che
    import time
    r = lambda c, R: sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - R
    t = time.time(); s = Solid(r((0, 0, 0), 20), [-21] * 3, [21] * 3, 0.3); m = s.mesh(); print("cầu", round(time.time() - t, 3), "s", len(s.t), "tam giác")
    assert m.is_watertight and abs(m.volume / (4 / 3 * math.pi * 8000) - 1) < 0.005 and s.bodies == 1, (m.is_watertight, m.volume)
    rng = np.random.default_rng(0); T = Tab((-10,) * 3, (1.0,) * 3, rng.normal(size=(21, 21, 21))); w = Solid(allof(grid3(X, Y, Z, T), r((0, 0, 0), 9)), [-10] * 3, [10] * 3, 0.5, sigma=0, min_mm3=0)
    assert w.mesh().is_watertight, "nhiễu ngẫu nhiên phải ra lưới kín"
    M = np.tile(np.eye(4), (2, 2, 1, 1)); M[0, 1, 0, 3] = 39; M[1, 1, 0, 3] = 41; d = collide([s, s], M, [(0, 1)]); print("lún", d.ravel())
    assert abs(d[0, 0] - 1) < 0.15 and d[1, 0] == 0                    # hai cầu R20 cách 39 → mỗi mặt lún 1 mm vào khối kia
    q = visible([s, Solid(r((0, 0, 0), 10), [-11] * 3, [11] * 3, 0.4)], np.tile(np.eye(4), (1, 2, 1, 1))); print("thấy", q); assert q[0, 1] == 0 and abs(q[0, 0] / (8 * math.pi * 1600) - 1) < 0.02
    print("ĐẠT")

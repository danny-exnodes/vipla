"""Moving ankle: apply(S) changes the covers of assemble.py so that the ankle turns freely over the box pitch +-18, roll +-9 deg (knee straight). Only cuts, no new part.

    hem and instep   the shin hem rides over the instep plate: its inside is thinned to SKIN, the upper end of the instep is sunk by the rest (sink())
    ankle_core       collar on the shin; the apron under the hem goes, the frame shows there
    ankle_column     stays on the cross (two hubs, holds the roll pin); shorter, pockets for shin bone and rods
    foot_core        pockets for discs, column and collar

All fields live on a 0.25 mm grid in F_foot (X outer, Y toe, Z up); movement from ../motion/sim.py. What was cut and could be closed later: ../OPEN-FOR-SLIDING.md."""
import pathlib
import sys

import manifold3d as mf
import numba as nb
import numpy as np
import scipy.ndimage as nd
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "motion")]
import frame_lower as FL  # noqa: E402
import kinematics as KN  # noqa: E402
import sim  # noqa: E402
from kit import F_foot, F_leg  # noqa: E402

PITCH, ROLL = 18.15, 9.10                                    # box cleared, a little more than the target
GAP = 0.36                                                   # built-in air; 0.30 wanted, the rest is for grid and pose steps
SKIN = 0.60                                                  # wall left at the front of the shin hem
PLATE_TOP = 41.0                                             # upper end of column wall and plate at the rear, z in F_foot: the shin bone swings above it
FRONT_TOP = 43.0                                             # the same for the front wall of the column: rods and shin bone
CORE_LOW = 30.5                                              # lower end of the collar at the front: the paper-thin tips beside the lower rod go
DARK = ["foot_riser", "ankle_cross", "foot_base", "ankle_rod_upper", "ankle_rod_lower", "ball_stud_up", "ball_stud_lo"]      # frame parts that now show: dark bead finish
F, FI = np.asarray(F_foot, float), np.linalg.inv(np.asarray(F_foot, float))
H, LO, N = 0.25, np.array([-20.0, -25.0, 4.0]), (161, 241, 345)
GRID = np.stack(np.meshgrid(*[LO[i] + H * np.arange(N[i]) for i in range(3)], indexing="ij"), -1)
X, Y, Z = (GRID[..., i] for i in range(3))
POSES = [(p, r) for p in np.linspace(-PITCH, PITCH, 21) for r in np.linspace(-ROLL, ROLL, 9)]
RODS = ["ankle_rod_upper", "ankle_rod_lower"]
FOOT = ["foot_riser", "ankle_pin_roll", "ball_stud_up", "ball_stud_lo", "foot_base", "heel_shell", "heel_tab", "foot_disc_out", "foot_disc_in"]
CROSS = ["ankle_cross", "ankle_hub_out", "ankle_hub_in", "ankle_disc_out", "ankle_disc_in", "screw_hub_out", "screw_hub_in", "ankle_pin_pitch"]


# ------------------------------------------------------------------ distance fields
@nb.njit(parallel=True)
def _nearest(D, lo, h, R, t, P, out):
    """out = min(out, D at the moved points P)"""
    nx, ny, nz = D.shape
    for i in nb.prange(len(P)):
        q = np.empty(3)
        ex = 0.0
        for a in range(3):
            v = (R[a, 0] * P[i, 0] + R[a, 1] * P[i, 1] + R[a, 2] * P[i, 2] + t[a] - lo[a]) / h
            m = D.shape[a] - 1.001
            if v < 0:
                ex += v * v
                v = 0.0
            if v > m:
                ex += (v - m) ** 2
                v = m
            q[a] = v
        x, y, z = int(q[0]), int(q[1]), int(q[2])
        u, v, w = q[0] - x, q[1] - y, q[2] - z
        d = 0.0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    d += D[x + a, y + b, z + c] * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
        if ex > 0:
            d = max(d, 0.0) + h * ex ** 0.5
        if d < out[i]:
            out[i] = d


@nb.njit
def _inside(V, T, nx, ny, nz):
    """grid points inside the closed mesh (V in grid steps), counted along z"""
    C = np.zeros((nx, ny, nz + 1), np.int16)
    for t in range(len(T)):
        a, b, c = V[T[t, 0]], V[T[t, 1]], V[T[t, 2]]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(ar) < 1e-14:
            continue
        for i in range(max(0, int(np.ceil(min(a[0], b[0], c[0])))), min(nx - 1, int(np.floor(max(a[0], b[0], c[0])))) + 1):
            for j in range(max(0, int(np.ceil(min(a[1], b[1], c[1])))), min(ny - 1, int(np.floor(max(a[1], b[1], c[1])))) + 1):
                l0 = ((b[0] - i) * (c[1] - j) - (b[1] - j) * (c[0] - i)) / ar
                l1 = ((c[0] - i) * (a[1] - j) - (c[1] - j) * (a[0] - i)) / ar
                if l0 >= 0 and l1 >= 0 and l0 + l1 <= 1:
                    k = int(np.ceil(l0 * a[2] + l1 * b[2] + (1 - l0 - l1) * c[2]))
                    C[i, j, min(max(k, 0), nz)] -= 1 if ar > 0 else -1
    O = np.zeros((nx, ny, nz), np.bool_)
    for i in range(nx):
        for j in range(ny):
            q = 0
            for k in range(nz):
                q += C[i, j, k]
                O[i, j, k] = q > 0
    return O


def field(g, reach=2.5):
    """Signed distance to a manifold in F_foot, clipped at reach."""
    m = g.to_mesh()
    V, T = np.asarray(m.vert_properties)[:, :3].astype(float), np.asarray(m.tri_verts)
    inside = _inside((V - LO) / H + np.array([1.13e-4, 2.17e-4, 0.9e-4]), T, *N)
    p, S = V[T], [V]
    n = np.maximum(1, np.ceil(np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1) / 0.15).astype(int))
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        w = i + j <= k
        u, v, q = i[w] / k, j[w] / k, p[n == k]
        S.append((q[:, None, 0] * (1 - u - v)[:, None] + q[:, None, 1] * u[:, None] + q[:, None, 2] * v[:, None]).reshape(-1, 3))
    S = np.concatenate(S)
    S = S[((S > LO - reach) & (S < LO + H * np.array(N) + reach)).all(1)]
    S = np.unique(np.round(S / 0.05).astype(np.int32), axis=0) * 0.05
    D = np.full(N, reach, np.float32)
    lo, hi = np.maximum(0, np.floor((S.min(0) - reach - LO) / H).astype(int)), np.minimum(N, np.ceil((S.max(0) + reach - LO) / H).astype(int) + 1)
    s = tuple(slice(a, b) for a, b in zip(lo, hi))
    D[s] = np.minimum(cKDTree(S).query(GRID[s].reshape(-1, 3), distance_upper_bound=reach, workers=6)[0], reach).reshape(D[s].shape)
    return np.where(inside, -D, D).astype(np.float32)


def solid(E):
    """The body {E < 0} as a manifold in F_foot."""
    E = np.pad(E, 1, constant_values=9.0).astype(np.float64)
    for shift in (1.1e-5, 1.7e-3, -2.3e-3, 4.1e-3, -5.3e-3):
        v, f, _, _ = marching_cubes(E + shift, 0.0)
        v = (v - 1) * H + LO
        for q in (f, f[:, ::-1]):
            m = mf.Manifold(mf.Mesh(v.astype(np.float32), q.astype(np.uint32)))
            if m.status() == mf.Error.NoError and m.volume() > 0:
                return m
    raise ValueError("level set not closed")


def ball(r):
    n = int(np.ceil(r / H))
    return ((np.indices((2 * n + 1,) * 3) - n) ** 2).sum(0) * H * H <= r * r


def depth_below_skin(D, c=(0.0, -1.0)):
    """Depth below the outer face of the shin shell, along horizontal rays; below the hem the slope of the face above it goes on."""
    az, zs = np.radians(np.arange(-180, 180.1, 1.0)), LO[2] + H * np.arange(N[2])
    rs = np.arange(30.0, 3.0, -0.05)
    R = np.zeros((len(az), len(zs)))
    for i, a in enumerate(az):
        q = np.stack([np.repeat((c[0] + np.cos(a) * rs - LO[0]) / H, len(zs)), np.repeat((c[1] + np.sin(a) * rs - LO[1]) / H, len(zs)), np.tile(np.arange(len(zs)), len(rs))])
        s = nd.map_coordinates(D, q, order=1, mode="nearest").reshape(len(rs), len(zs)) < 0
        R[i] = np.where(s.any(0), rs[s.argmax(0)], 0)
        k = np.nonzero(R[i] > 0)[0]
        if len(k) > 30:
            k = k[k >= k[0] + 5]
            low = zs < zs[k[0]]
            R[i][low] = np.polyval(np.polyfit(zs[k[:16]], R[i][k[:16]], 1), zs[low])
    t = np.degrees(np.arctan2(Y - c[1], X - c[0])) + 180
    return (nd.map_coordinates(nd.gaussian_filter1d(R, 1.0, axis=0), [t, (Z - LO[2]) / H], order=1, mode="nearest") - np.hypot(X - c[0], Y - c[1])) * 0.97


C_FOOT = np.array([-1.0, 0.0, 16.0])                         # rays from here meet the instep plate about square


def sink(V, hem, gap, rounds=6, log=print):
    """Moves the upper end of the instep plate (points V in F_foot) along rays towards C_FOOT until the hem passes with 'gap'. The surface itself is moved, not cut: it stays
    smooth, keeps its groove and its wall. hem = smallest distance to the shin shell over all poses, on the grid. Returns the moved points and the largest depth."""
    q = V - C_FOOT
    h = np.hypot(q[:, 0], q[:, 1])
    r = np.linalg.norm(q, axis=1)
    t = np.stack([np.degrees(np.arctan2(q[:, 1], q[:, 0])) + 180, np.clip(np.degrees(np.arctan2(q[:, 2], h)) + 10, 0, 100)])
    top = (V[:, 2] > 26) & (V[:, 1] > 3)
    i, j = np.meshgrid(np.arange(-24, 25), np.arange(-24, 25), indexing="ij")
    cone = np.maximum(-0.15 * np.maximum(np.hypot(i, j) - 3, 0), -3.0)
    need, d, W = np.full((361, 101), -3.0), np.zeros(len(V)), V
    for _ in range(rounds):
        f = nd.map_coordinates(hem, ((W - LO) / H).T, order=1, mode="nearest")
        on = top & (f < gap)
        if not on.any():
            break
        np.maximum.at(need, (np.rint(t[0][on]).astype(int), np.rint(t[1][on]).astype(int)), (d + gap - f)[on])
        m = nd.gaussian_filter(np.maximum(nd.grey_dilation(np.maximum.accumulate(need, axis=1), structure=cone, mode="nearest"), -0.1), 1.5)
        d = 0.03 * np.logaddexp(0, nd.map_coordinates(m, t, order=3, mode="nearest") / 0.03)              # fades out without an edge
        d *= np.clip((V[:, 1] - 1) / 4, 0, 1)
        W = V - q / r[:, None] * d[:, None]
        log("ankle: upper end of the instep sunk by", round(float(d.max()), 2), "mm; points still nearer than", gap, ":", int((nd.map_coordinates(hem, ((W - LO) / H).T, order=1, mode="nearest")[top] < gap).sum()))
    return W, float(d.max())


# ------------------------------------------------------------------ way of the collar into the shin shell, from below (also used by build_order.py)
COLLAR = np.array([[0, 0, 0, 0, 0, 0], [1.5, -0.43, 0.14, -0.83, 1, 0.36], [3, -0.26, 0.72, 0.3, -0.14, 1.37], [4.5, 0.26, 1.28, 1.22, -2.42, 1.21], [6, 0.47, 1.56, 1.36, -3.52, 1.36]])    # mm below its place, side, fore-aft, tilt, roll, turn


def collar(h):
    x, y, a, b, c = (np.interp(h, COLLAR[:, 0], COLLAR[:, i]) for i in range(1, 6))
    m = np.array([0.4317, -15.7954, -103.0834])                # turning point, F_leg: middle of the collar
    M = FL._turn(m, np.array([0, 0, 1.0]), np.radians(c)) @ FL._turn(m, np.array([0, 1.0, 0]), np.radians(b)) @ FL._turn(m, np.array([1.0, 0, 0]), np.radians(a))
    return F_leg @ np.r_[np.c_[np.eye(3), [x, y, -h]], [[0, 0, 0, 1]]] @ M @ np.linalg.inv(F_leg)


# ------------------------------------------------------------------ the solids with their movement
class Bench:
    def __init__(s, S, log):
        s.S, s.log, s.notes, s._f = S, log, [], {}
        s.body = {n: KN.body(dict(link=q.link, zone=q.zone)) for n, q in S.items()}
        s.mech = sim.Mechanism(dict(joints=KN.joints, rods=KN.rods, frames=dict(foot=F.tolist())))
        s.pose = [s.mech.pose(ankle_pitch=float(p), ankle_roll=float(r), knee=0.0)[0] for p, r in POSES]
        s.low = mf.Manifold.cube([80, 80, 100]).translate([-40, -40, -8])

    def g(s, n):
        return s.S[n].g.transform(FI[:3])

    def field(s, n):
        if n not in s._f:
            s._f[n] = field(s.g(n) ^ s.low)
        return s._f[n]

    def swept(s, by, into, near):
        """Smallest distance to the parts 'by' over all poses, seen from body 'into'; only where the field 'near' < 1.2."""
        k = near < 1.2
        P, out = GRID[k], np.full(int(k.sum()), 6.0, np.float32)
        for b in {s.body[n] for n in by}:
            D, seen = np.minimum.reduce([s.field(n) for n in by if s.body[n] == b]), set()
            for T in s.pose:
                R = FI @ np.linalg.inv(T[b]) @ T[into] @ F
                key = tuple(np.round(R.ravel(), 5))
                if key not in seen:
                    seen.add(key)
                    _nearest(D, LO, H, R[:3, :3].copy(), R[:3, 3].copy(), P, out)
        o = np.full(N, 6.0, np.float32)
        o[k] = out
        return o

    def carve(s, n, E, why, thin=0.6, soft=0.5, label=None):
        """Takes {E < 0} off part n, then what is left thinner than 'thin' beside the cut and loose pieces."""
        D = s.field(n)
        if thin:
            left = (D < 0) & (E >= 0)
            core = nd.distance_transform_edt(left) * H > thin / 2 + H / 2
            drop = left & ~nd.binary_dilation(core, ball(thin / 2 + 2.2 * H)) & nd.binary_dilation((E < 0) & (D < 0.3), ball(1.5))
            if drop.any():
                E = np.minimum(E, np.where(drop, -0.3, np.minimum(nd.distance_transform_edt(~drop) * H - 0.3, 6.0)))
        q = s.S[n]
        cut = solid(nd.gaussian_filter(E.astype(np.float32), soft)).simplify(0.01).transform(F[:3]).as_original()
        if label:
            q.ids[cut.original_id()] = label[0]
            q.paint[label[0]] = label[1:]
        v = q.g.volume()
        P = sorted((q.g - cut).decompose(), key=lambda p: -p.volume())
        q.g = P[0]
        s._f.pop(n, None)
        s.notes.append(dict(part=n, why=why, removed_mm3=round(v - q.g.volume(), 1), of_mm3=round(v, 1), loose_pieces_dropped_mm3=[round(p.volume(), 2) for p in P[1:] if p.volume() > 0.01]))
        s.log("ankle:", s.notes[-1])


def apply(S, log=print):
    """Changes the solids in place; returns a record of the cuts."""
    b = Bench(S, log)
    # 1 shin hem and instep plate: the hem gives its inside down to SKIN, the upper end of the instep is lowered by the rest
    D = b.field("shin_shell")
    deep = depth_below_skin(D)
    b.carve("shin_shell", np.where((Y > 3) & (Z < 60), np.maximum(b.swept(["instep_plate"], "shin", D) - GAP - 0.5, SKIN - deep), 6.0), "instep plate, toe up; inside of the hem only", thin=0, soft=0.4)
    D, q = b.field("instep_plate"), S["instep_plate"]
    hem, v, deep = b.swept(["shin_shell"], "foot", np.abs(D) - 1.0), q.g.volume(), []

    def move(V):
        W, m = sink(np.asarray(V, float) @ FI[:3, :3].T + FI[:3, 3], hem, 0.31, log=log)
        deep.append(m)
        return W @ F[:3, :3].T + F[:3, 3]
    q.g = q.g.warp_batch(move)
    assert q.g.status() == mf.Error.NoError and len(q.g.decompose()) == 1
    b._f.pop("instep_plate", None)
    b.notes.append(dict(part="instep_plate", why="shin hem, toe up; upper end sunk along a smooth depth map, wall kept", deepest_mm=round(deep[0], 2), volume_change_mm3=round(q.g.volume() - v, 1)))
    log("ankle:", b.notes[-1])
    D = b.field("instep_plate")
    b.carve("instep_plate", b.swept(CROSS + RODS, "foot", D) - GAP, "inside: ankle discs and rods", thin=0, soft=0.7)
    # 2 column on the cross, one piece with the rear plate
    c, p = S["ankle_column"], S.pop("ankle_rear_plate")
    g = p.g + p.g.translate((0.25 * F[:3, 1]).tolist())
    b.body.pop(p.name)
    c.join(None, p.name, g)
    c.paint[p.name] = p.paint[p.name]
    D = b.field("ankle_column")
    clean = np.minimum(np.where(Y > 4.6, FRONT_TOP - Z, 6.0), np.where(Y < -4.5, np.maximum(PLATE_TOP - Z, np.abs(X - 1.1) - 4.8), 6.0))
    b.carve("ankle_column", np.minimum(b.swept(["shin_bone", "shin_shell", "calf_strip", *FOOT, *RODS], "ankle_cross", D) - GAP, clean), "shin bone, rods, foot frame", thin=0.8)
    # 3 the collar gives way to everything that moves
    D = b.field("ankle_core")
    tip = np.where((Y > 5) & (Z < CORE_LOW + 3), Z - CORE_LOW, 6.0)
    b.carve("ankle_core", np.minimum(b.swept(["instep_plate"], "shin", D) - GAP - 0.04, np.minimum(np.minimum(tip, b.swept(["toe_cap", *FOOT, *RODS, *CROSS], "shin", D) - GAP), b.swept(["ankle_column"], "shin", D) - GAP - 0.05)), "instep, column, rods, discs")
    core, shell, way = S["ankle_core"], S["shin_shell"].g, []       # its outer rim must pass the shell on the way in
    for h in np.arange(7.0, 0.05, -0.1):
        M = collar(h)
        x = core.g.transform(M[:3]) ^ shell
        if x.volume() > 1e-4:
            way.append(x.transform((FI @ np.linalg.inv(M))[:3]))
    v = core.g.volume()
    cut = solid(field(mf.Manifold.batch_boolean(way, mf.OpType.Add)) - 0.2).simplify(0.01).transform(F[:3])          # 0.2 wider: a smooth cut on the grid instead of slivers
    core.g = sorted((core.g - cut).decompose(), key=lambda p: -p.volume())[0]
    b._f.pop("ankle_core", None)
    b.notes.append(dict(part="ankle_core", why="way into the shin shell", removed_mm3=round(v - core.g.volume(), 1)))
    log("ankle:", b.notes[-1])
    # 4 and the foot core to all others
    D = b.field("foot_core")
    b.carve("foot_core", b.swept(["shin_shell", "calf_strip", "ankle_core", "shin_bone", "ankle_column", *CROSS, *RODS], "foot", D) - GAP - 0.03, "discs, column, collar, hem")
    v = S["foot_core"].g.volume()
    S["foot_core"].cut(solid(np.where(Z > 24, b.field("instep_plate") - 0.12, 6.0)).transform(F[:3]))
    S["foot_core"].g = sorted(S["foot_core"].g.decompose(), key=lambda p: -p.volume())[0]
    b.notes.append(dict(part="foot_core", why="inside of the instep plate", removed_mm3=round(v - S["foot_core"].g.volume(), 1)))
    log("ankle:", b.notes[-1])
    for n in DARK:
        S[n].colour, S[n].paint = "mesh", {k: ("mesh", "") for k in S[n].paint}
    return dict(notes=b.notes, box=dict(pitch=18, roll=9))

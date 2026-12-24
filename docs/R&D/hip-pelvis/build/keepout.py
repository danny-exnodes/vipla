"""Swept room of yoke, flange and thigh over the target range + 0.45 mm, per side; and the module volumes. Writes ../out-frame/keepout*.stl, keepout.json, volume_*.stl
Distance fields on a 0.5 mm grid, minimum over the poses (2.5 deg steps)."""
from frame_pelvis import *
from motion_check import LEG, GONE
import numba as nb, scipy.ndimage as nd, time
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
H = .5
def field(ms, lo, hi, cap=3.):
    """Signed distance (cap mm) of the union of solids on a grid; ms in the frame of the grid."""
    pts = []
    for m in ms:
        t = tm(m); n = int(t.area / .05); pts.append(trimesh.sample.sample_surface(t, n, seed=1)[0].astype(np.float32))
    pts = np.vstack(pts); lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / H).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[i] + H * np.arange(n[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3)
    d = cKDTree(pts).query(G, distance_upper_bound=cap, workers=8)[0].reshape(n); d[~np.isfinite(d)] = cap
    lab, k = nd.label(d > .6); edge = set(np.unique(np.r_[lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()])) - {0}
    out = np.isin(lab, list(edge)); inside = ~nd.binary_dilation(out, iterations=2) & (d > .6); d[inside] *= -1                   # enclosed pockets count as solid
    return d.astype(np.float32), lo
@nb.njit(parallel=True, cache=False)
def sweep(D_, lo0, A, F, lo, inv):
    nx, ny, nz = A.shape; mx, my, mz = F.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = lo0[0] + H * i, lo0[1] + H * j, lo0[2] + H * k; best = A[i, j, k]
                for q in range(inv.shape[0]):
                    M = inv[q]; a = (M[0, 0] * x + M[0, 1] * y + M[0, 2] * z + M[0, 3] - lo[0]) / H; b = (M[1, 0] * x + M[1, 1] * y + M[1, 2] * z + M[1, 3] - lo[1]) / H; c = (M[2, 0] * x + M[2, 1] * y + M[2, 2] * z + M[2, 3] - lo[2]) / H
                    if a < 0 or b < 0 or c < 0 or a >= mx - 1 or b >= my - 1 or c >= mz - 1: continue
                    ia, ib, ic = int(a), int(b), int(c); u, v, w = a - ia, b - ib, c - ic; s = 0.
                    for da in (0, 1):
                        for db in (0, 1):
                            for dc in (0, 1): s += (u if da else 1 - u) * (v if db else 1 - v) * (w if dc else 1 - w) * F[ia + da, ib + db, ic + dc]
                    if s < best: best = s
                A[i, j, k] = best
def mesh(A, lo, iso):
    B = np.pad(A, 1, constant_values=3.); v, f, _, _ = marching_cubes(B, iso); t = trimesh.Trimesh(v * H + lo - H, f[:, ::-1]); m = man(t).simplify(.05); return m
BOX = (np.array([-85., -62, 203]), np.array([16., 82, 300]))
def main():
    t0 = time.time(); P = build(); OUT.mkdir(exist_ok=True)
    new = {n for n, v in P.items() if v[0] == "thigh"}
    th = [T(m, Li) for m in [P[n][1] for n in new] + [old(n) for n in LEG if n not in new and n not in GONE]]
    cut = box((-62, -42, -78), (6, 36, 32)); th = [m ^ cut for m in th]; th = [m for m in th if not m.is_empty()]
    F, l = field(th, (-64, -44, -80), (8, 38, 34)); print("thigh field", F.shape, round(time.time() - t0, 1))
    yk = [T(v[1], Li) for n, v in P.items() if v[0] in ("yoke", "pitch_horn", "pitch_link", "flange")] + [T(p_link(p), Li) for p in (-10, 20, 45)] + [T(T(P["hip_flange"][1], Mp(p)), Li) for p in (-10, 15, 30, 45)]
    FY, ly = field(yk, (-54, -32, -24), (4, 20, 34))
    n = np.ceil((BOX[1] - BOX[0]) / H).astype(int) + 1
    rs = np.arange(-5, 20.1, 2.5); ps = np.arange(-10, 45.1, 2.5)
    Ay = np.full(n, 3., np.float32); sweep(0, BOX[0], Ay, FY, ly, np.array([Li @ np.linalg.inv(Mr(r)) for r in rs]))
    At = np.full(n, 3., np.float32); sweep(0, BOX[0], At, F, l, np.array([Li @ np.linalg.inv(Mr(r) @ Mp(p)) for r in rs for p in ps]))
    print("swept", round(time.time() - t0, 1))
    rl = add(*[r_link(r) for r in (-5, 0, 10, 20)], P["roll_horn"][1])
    k = mesh(np.minimum(Ay, At), BOX[0], .45); st = add(*[v[1] for v in P.values() if v[0] == "pelvis"]); st = add(st, T(st, MIR), rl, T(rl, MIR))
    full = add(k, T(k, MIR), st); tm(full).export(OUT / "keepout.stl"); tm(k).export(OUT / "keepout_moving_left.stl"); tm(st).export(OUT / "keepout_static.stl")
    # contract volumes in the YOKE frame (roll 0), exact solids: what each side sweeps over the pitch range
    q = np.arange(-10, 45.1, 2.5); cr = [T(m, L).simplify(.05) for m in th]; leg = add(*[T(m, Mp(p)) for m in cr for p in q])
    hy = add(*[v[1] for v in P.values() if v[0] in ("yoke", "pitch_horn", "pitch_crank_pin")], *[p_link(p) for p in q], *[p_crankpin(p) for p in q])
    tm(leg).export(OUT / "volume_leg_side.stl"); tm(hy).export(OUT / "volume_hip_side.stl"); print("shared volume of the two sides", round((leg ^ hy).volume(), 3), "mm3; hip side", round(hy.volume()), "leg side", round(leg.volume()))
    bad = [(p, r, round((T(add(*cr), Mr(r) @ Mp(p)) ^ box(BOX[0] + 1, BOX[1] - 1) ).__sub__(k).volume(), 2)) for p, r in ((-10, -5), (0, 0), (22, 8), (45, 20))]; print("solid outside the keep-out, mm3:", bad)
    J = dict(units="mm, world frame of the leg kit, left x < 0", what="keepout.stl = swept room of yokes, flanges and both thighs over pitch -10..45 x roll -5..20 plus 0.45 mm (0.3 gap + grid allowance), joined with the static pelvis frame, servos, roll links (no margin). Cut off at z 203, so below that nothing is shown.",
             files=dict(keepout_moving_left="moving parts only, left", keepout_static="pelvis frame, servos, covers, both sides; armour may touch it", volume_hip_side="yoke side, left, roll 0", volume_leg_side="thigh side over pitch -10..45, left, roll 0; both turn together with roll"),
             range=RANGE, armour_mounts={n: dict(mouth=list(p), hole="3.1 mm round, 5 deep, runs inward along y", outward=[0, d, 0], peg="3.0 mm, 4.5 long") for n, (p, d) in MOUNTS.items()},
             service=dict(roll_cover="slides out to the front, needs 20 mm free at x -36..-9, z 280..283 (both sides)", roll_shaft="28 mm to the front along y at x -32, z 262, after roll_key (slides out sideways, away from the middle)", waist_key="slides out to the front, z 278..280",
                          leg="leg moves 4.4 mm outward along the hip axis, then down; hip_disc comes off outward first"),
             notes=["the hinge of any armour on the yoke: yoke turns about y through (-32, 262)", "waist servo ear and its key reach y 30 at z 272..281, x +-8.6"])
    json.dump(J, open(OUT / "keepout.json", "w"), indent=1); print("keepout", round(full.volume()), "mm3", full.status().name, round(time.time() - t0, 1), "s")
if __name__ == "__main__": main()

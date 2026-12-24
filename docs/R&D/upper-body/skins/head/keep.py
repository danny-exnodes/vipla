"""Room the head must leave free, seen from the head: the chest under every allowed turn and nod, and the neck column under every nod.
    "$VIPLA_PY" keep.py      -> keep.npz: signed distance (negative = forbidden), without any added gap"""
import guide, lib, itertools, os
import numpy as np, scipy.ndimage as nd, trimesh
from guide import HERE, UB

C = lib.read(UB / "contract/contract.json"); J = C["joints"]


def solid_sdf(m, lo, hi, h):
    """Signed distance of a manifold on a grid, by scan lines through slices + distance transform."""
    from PIL import Image, ImageDraw
    n = np.ceil((hi - lo) / h).astype(int); V = np.zeros(n, bool)
    for k in range(n[2]):
        a = np.zeros((n[1], n[0]), bool)
        for p in m.slice(float(lo[2] + h * k)).to_polygons(): im = Image.new("1", (int(n[0]), int(n[1]))); ImageDraw.Draw(im).polygon([tuple(q) for q in ((p - lo[:2]) / h).tolist()], fill=1); a ^= np.array(im)
        V[:, :, k] = a.T
    return (nd.distance_transform_edt(~V) - nd.distance_transform_edt(V)) * h


def poses():
    ok = lambda y, p: p >= (-20 if abs(y) <= 30 else -15 if abs(y) <= 45 else -10)
    return [(y, p) for y, p in itertools.product(range(-60, 61, 6), range(-20, 21, 4)) if ok(y, p)]


if __name__ == "__main__":
    h = 0.5; lo, hi = np.array([-45., -40, 380]), np.array([45., 75, 432]); m = lib.load(UB / "contract/territory-torso.stl", 0.05); S = solid_sdf(m, lo, hi, h); print("chest", (S < 0).sum() * h ** 3)
    L, H, e = np.array([-28., -27, 393]), np.array([28., 60, 430]), 0.7; g = [np.arange(L[i], H[i] + e, e) for i in range(3)]; P = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3); K = np.full(len(P), 99.0)
    for y, p in poses():
        T = lib.fk(J, {"neck_yaw": y, "neck_pitch": p})["head"]; Q = P @ T[:3, :3].T + T[:3, 3]; q = (Q - lo) / h; inside = (q >= 0).all(1) & (q <= np.array(S.shape) - 1).all(1); K[inside] = np.minimum(K[inside], nd.map_coordinates(S, q[inside].T, order=1))
        if y == 0: N = lib.rot(J["neck_pitch"]["point"], J["neck_pitch"]["axis"], p); Q = P @ N[:3, :3].T + N[:3, 3]; r, z = np.hypot(Q[:, 0], Q[:, 1]) - 13.0, np.maximum(Q[:, 2] - 424, 380 - Q[:, 2]); K = np.minimum(K, np.where((r > 0) & (z > 0), np.hypot(r, z), np.maximum(r, z)))
    K = nd.gaussian_filter(K.reshape([len(x) for x in g]), 1.0); np.savez(HERE / "keep.tmp.npz", lo=L, h=e, F=K.astype(np.float32)); os.replace(HERE / "keep.tmp.npz", HERE / "keep.npz"); print("forbidden cm3 in the box", round((K < 0).sum() * e ** 3 / 1e3, 1))

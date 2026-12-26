"""Va chạm lưới thật trong các động tác của tập 3 (giây 57,9–61,4 và 90,5–112): mọi cặp mảnh thuộc hai khâu khác nhau. In cặp nào lấn thêm > 1 mm³ so với tư thế đứng.

    env/venv/Scripts/python.exe -X utf8 docs/vipla/tools/body/check_pose.py"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import manifold3d as m3
import numpy as np

import plan as P

sys.path.insert(0, str(P.ROOT / "docs/vipla/tools/lower-body"))
import pose as K  # noqa: E402

KEYS = [k for k in P.OBJ if P.MOD[k[1]] != "leg" or k[1].startswith(("thigh", "hip"))]
_S = {}


def solid(n):
    if n not in _S:
        d = np.load(P.CACHE / f"mesh/{n}.npz")
        v, inv = np.unique(np.round(d["v"], 5), axis=0, return_inverse=True)
        t = inv.reshape(-1)[d["t"]]
        _S[n] = m3.Manifold(m3.Mesh(vert_properties=v.astype(np.float32), tri_verts=t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])].astype(np.uint32)))
    return _S[n]


def world(q):
    X = [K.pose(q[0]), K.pose(q[1])]
    return {k: (P.MIR if k[0] == "R" else np.eye(4)) @ X[k[0] == "R"][P.BODY[k[1]]] for k in KEYS}


def one(job):
    t, q = job
    W, W0, out = world(q), world(P.joints(0)), {}
    rel = {k: W[k] @ np.linalg.inv(W0[k]) for k in KEYS}              # hai mảnh dời y như nhau thì không cần thử lại
    C = {k: np.array([[P.LO[k[1]][0], P.HI[k[1]][0]][i & 1] * np.eye(3)[0] + [P.LO[k[1]][1], P.HI[k[1]][1]][i >> 1 & 1] * np.eye(3)[1] + [P.LO[k[1]][2], P.HI[k[1]][2]][i >> 2 & 1] * np.eye(3)[2] for i in range(8)]) @ W[k][:3, :3].T + W[k][:3, 3] for k in KEYS}
    lo, hi = np.array([C[k].min(0) for k in KEYS]), np.array([C[k].max(0) for k in KEYS])
    bod = [("" if P.PT[k[1]]["copies"] == 1 else k[0]) + P.BODY[k[1]] for k in KEYS]
    for i, a in enumerate(KEYS):
        for j in np.flatnonzero(((lo[i] < hi[i + 1:]) & (lo[i + 1:] < hi[i])).all(1)) + i + 1:
            b = KEYS[j]
            if bod[i] == bod[j] or t and np.allclose(rel[a], rel[b], atol=1e-6):
                continue
            v = (solid(a[1]).transform(W[a][:3]) ^ solid(b[1]).transform(W[b][:3])).volume()
            if v > .02:
                out["{}:{} × {}:{}".format(*a, *b)] = v
    return t, out


if __name__ == "__main__":
    t0 = time.time()
    bad = [n for n in {k[1] for k in KEYS} if solid(n).is_empty()]
    print("khối không dựng được thành vật đặc (bỏ qua):", bad)
    T = [0, 58.4, 59.2, 60.9, 91.5, 92.6, 99.5, 101.0, 102, 102.75, 103.6, 104.5, 105.2, 107, 108, 108.6, 110.8, 112]
    with ProcessPoolExecutor(2) as ex:
        R = dict(ex.map(one, [(t, P.joints(t)) for t in T]))
    base = R.pop(0)
    for t, o in R.items():
        d = {k: round(v - base.get(k, 0), 1) for k, v in o.items() if v - base.get(k, 0) > 1}
        print(f"{t:6.2f}", "sạch" if not d else sorted(d.items(), key=lambda x: -x[1])[:6])
    print(len(KEYS), "vật,", round(time.time() - t0, 1), "giây")

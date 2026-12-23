"""Fills the dent at the upper front edge of the thigh: writes 'fill_outer' and 'fill_inner' into ../thigh_surface.json. Run after run_fit.py, about 30 s.

    "$VIPLA_PY" fill_front.py [target.json]
Outer skin: in side2 the front outline of the white shell is measured per picture row; the crest is moved forward along the sight line of the right-leg
front view until the gap is closed, and the calmest table through these points is added to the fit. Zero at the hip disc, on the outer and rear side and at the knee.
Inner skin: a soft bump that brings the carbon rim beside the plate corner forward."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np  # noqa: E402
import scipy.sparse as sp  # noqa: E402
from scipy.sparse.linalg import spsolve  # noqa: E402

FILE = pathlib.Path(__file__).resolve().parents[1] / "thigh_surface.json"
doc = json.loads(FILE.read_text(encoding="utf-8"))
if "fill_outer" not in doc:                                  # zone_thigh.py needs the keys
    doc.update(fill_outer=[0.0] * (doc["nt"] * doc["nz"]), fill_inner=[0.0] * (doc["nt"] * doc["nz"]))
    FILE.write_text(json.dumps(doc), encoding="utf-8")
import kit  # noqa: E402
import score  # noqa: E402
import zone_thigh as ZT  # noqa: E402

RIM = dict(amp=3.0, deg=80, z=109, w_deg=20, w_z=4.5)        # bump of the inner skin, mm
D, C, nt, nz = ZT._D, ZT.C, ZT._D["nt"], ZT._D["nz"]
CALM = float(sys.argv[2]) if len(sys.argv) > 2 else 0.03     # weight of a straight panel (whole skin, not only the fill) between crest and groove: no overhang below the plate corner
HZ = (D["zh"] - D["zl"]) / (nz - 3)
WHITE = [kit.PARTS[n]["index"] for n in ("thigh_shell_outer", "hip_shell_u")]
fit = D["outer_fit"]
to_eye = -np.linalg.inv(kit.F_leg[:3, :3]) @ kit.ray("full_R", [[500, 750]])[1][0]        # towards the camera of the right-leg view, leg frame
s2 = np.linalg.inv(kit.F_leg[:3, :3]) @ kit.ray("side2", [[500, 750]])[1][0]
left = np.array([s2[1], -s2[0]]) / np.hypot(*s2[:2])         # left in side2 = forward


def basis(th, z):
    """Rows of the B-spline table at (deg, z)."""
    w = lambda u: np.stack([(1 - u) ** 3, 3 * u ** 3 - 6 * u * u + 4, -3 * u ** 3 + 3 * u * u + 3 * u + 1, u ** 3], -1) / 6
    a, b = (th % 360) / (360 / nt), np.clip((z - D["zl"]) / HZ, 0, nz - 3 - 1e-6)
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    W, V, B, n = w(a - i), w(b - j), np.zeros((len(th), nt * nz)), np.arange(len(th))
    for p in range(4):
        for q in range(4):
            B[n, ((i + p - 1) % nt) * nz + j + q] += W[:, p] * V[:, q]
    return B


def polar(p):
    return np.degrees(np.arctan2(p[:, 1] - C[1], p[:, 0] - C[0])), p[:, 2], np.hypot(p[:, 1] - C[1], p[:, 0] - C[0])


def measure(rows=range(656, 872, 4)):
    """Per row of side2: (gap of the white front outline in mm, + = too far back; point of the built edge in the leg frame)."""
    M = ZT.for_score(kit.build(ZT.parts(0.4), 0.4, quiet=True))
    sc = score.Scene(M)
    g = score.one(sc, "side2", None, "view", (0, 0, score.W, score.H))["img"]
    G, P = [], []
    for v in rows:
        a, b = (np.nonzero(np.isin(g[k][v], WHITE))[0] for k in ("C_lab", "Q"))
        if len(a) and len(b):
            G.append((a.min() - b.min()) / g["s"])
            P.append(kit.loc(kit.F_leg, sc.V[sc.T[g["ib"][v, a.min()]]].mean(0)[None])[0])
    return np.array(G), np.array(P)


def calmest(rows, lam=0.02):
    """Table with the smallest slopes and second differences through the given values: [(basis, values)]."""
    k = lambda c, o, a, b: sp.diags([float(v) for v in c], o, shape=(a, b))
    R = sp.vstack([sp.kron(k((1, 1, -2, 1, 1), (1 - nt, -1, 0, 1, nt - 1), nt, nt), sp.eye(nz)), sp.kron(sp.eye(nt), k((1, -2, 1), (0, 1, 2), nz - 2, nz)),
                   sp.kron(k((1, -1, 1), (1 - nt, 0, 1), nt, nt), k((-1, 1), (0, 1), nz - 1, nz))])
    N, b = lam * (R.T @ R) + 1e-6 * sp.eye(nt * nz), np.zeros(nt * nz)
    a, z = (np.arange(nt) * 360 / nt + 180) % 360 - 180, D["zl"] + np.arange(nz - 2) * HZ
    K = sp.diags(((a > 32) & (a < 100)).astype(float)), sp.diags(((z > 40) & (z < 104)).astype(float)) @ k((1, -2, 1), (0, 1, 2), nz - 2, nz)
    K = np.sqrt(CALM) * 6 * sp.kron(*K)                      # B-spline coefficients: 6 x table values
    for B, y in [*rows, (K, -K @ fit.ravel())]:
        B = sp.csr_matrix(B)
        N, b = N + B.T @ B, b + B.T @ y
    return spsolve(N.tocsc(), b).reshape(nt, nz)


still = np.array([(t, z) for t in range(-180, 181, 8) for z in np.arange(-12, 127, 4.0) if t < 30 or t > 150 or z < 36 or z > 118], float)
D["outer"], D["inner"] = fit, D["inner_fit"]
ZT.FACE, ZT.OUT, ZT.FOOT, ZT.INN = ZT._skins()
for n in range(4):
    gap, P = measure()
    print(f"round {n}: white front outline in side2, gap mean {gap.mean():.2f}, largest {gap.max():.2f}, smallest {gap.min():.2f} mm")
    if n == 3:
        break
    a, z, r = polar(P)
    sunk = basis(a, z) @ D["outer"].ravel() - r              # the rounded crest lies this much below the face
    a, z, r = polar(P + np.outer(np.maximum(gap, 0) / (to_eye[:2] @ left), to_eye))
    B = basis(a, z)
    fill = calmest([(B, r + sunk - B @ fit.ravel()), (basis(*still.T), np.zeros(len(still)))])
    D["outer"] = fit + fill
    ZT.FACE, ZT.OUT, ZT.FOOT, ZT.INN = ZT._skins()
th, zz = (np.arange(nt) * 360 / nt + 180) % 360 - 180, D["zl"] + (np.arange(nz) - 1) * HZ
rim = RIM["amp"] * np.exp(-((th - RIM["deg"]) / RIM["w_deg"]) ** 2 / 2)[:, None] * np.exp(-((zz - RIM["z"]) / RIM["w_z"]) ** 2 / 2)
doc.update(fill_outer=[round(float(v), 3) for v in fill.ravel()], fill_inner=[round(float(v), 3) for v in rim.ravel()])
pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else FILE).write_text(json.dumps(doc), encoding="utf-8")
print(f"largest fill {fill.max():.2f} mm outside, {rim.max():.2f} mm inside")

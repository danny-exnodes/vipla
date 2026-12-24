"""4. Free depth from the approved skin inward (along the skin normal) to the nearest frame part.  -> depth.json, depth.npz
Points of the part surfaces are projected on the skin; smallest depth per cell of 3 deg x 2 mm (cell + neighbours are not blended).
layers: fixed = parts that stand still on the shin (no shell, strip, collar, cups); ankle = foot, cross, rods, cranks over +-18 / +-9; knee = knee block, thigh, over 0..90; collar, cups = the present ones."""
from common import *
import sim
from scipy.spatial import cKDTree
import zone_shin as ZS
from concurrent.futures import ProcessPoolExecutor
KIN = json.loads((RD / "leg-snap/build/out/kinematics.json").read_text(encoding="utf-8"))
BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}
LEG = [n for n, p in MAN.items() if p["module"] == "leg"]
TH = np.arange(-180, 180, 3.0); ZZ = np.arange(-110, -5, 2.0)


def body(n):
    if n in BODY: return BODY[n]
    return {"block": "knee_block", "ankle": "ankle_cross", "core": {"knee": "knee_block", "foot": "ankle_cross"}[MAN[n]["zone"]] if MAN[n]["link"] == "core" else 0}.get(MAN[n]["link"], MAN[n]["link"])


def one(a):
    layer, names, poses = a
    mech = sim.Mechanism(KIN)
    a_, b_ = np.meshgrid(np.arange(-180, 180, 1.0), np.arange(-116, -2, .5), indexing="ij")
    S = ZS.skin(a_.ravel(), b_.ravel()); N = ZS.normal(a_.ravel(), b_.ravel()); tr = cKDTree(S)
    out = np.full((len(TH), len(ZZ)), 99.0); who = np.full(out.shape, "", dtype=object); pose_ = np.full(out.shape, "", dtype=object)
    for n in names:
        m = trimesh.load(STL / f"{n}.stl", process=False)
        P0 = np.r_[np.asarray(m.vertices), trimesh.sample.sample_surface(m, max(3000, int(m.area * 12)), seed=1)[0]]
        P0 = P0[np.random.default_rng(0).permutation(len(P0))[:60000]]
        for q in poses:
            T_ = mech.pose(**q)[0]
            M = I @ np.linalg.inv(T_["shin"]) @ T_[body(n)]
            p = P0 @ M[:3, :3].T + M[:3, 3]
            p = p[(p[:, 2] > -111) & (p[:, 2] < -5) & (np.abs(p[:, 0]) < 28) & (np.abs(p[:, 1] + 20) < 30)]
            if not len(p): continue
            _, i = tr.query(p)
            d = -((p - S[i]) * N[i]).sum(1)
            f = p + d[:, None] * N[i]
            t = np.degrees(np.arctan2(f[:, 1] + 20, f[:, 0] - 1.5))
            it = (np.round((t + 180) / 3).astype(int)) % len(TH); iz = np.round((f[:, 2] + 110) / 2).astype(int)
            ok = (iz >= 0) & (iz < len(ZZ))
            for a, b, c in zip(it[ok], iz[ok], d[ok]):
                if c < out[a, b]: out[a, b] = c; who[a, b] = n; pose_[a, b] = str(q)
    return layer, out, who.astype(str), pose_.astype(str)


if __name__ == "__main__":
    B = {n: body(n) for n in LEG}
    fixed = [n for n in LEG if B[n] in ("shin", "servo_ankle_upper", "servo_ankle_lower") and n not in ARMOUR]
    ank = [n for n in LEG if B[n] in ("ankle_cross", "foot", "horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower") and n not in ("sole_outsole", "sole_welt")]
    knee = [n for n in LEG if B[n] == "knee_block"]; thigh = [n for n in LEG if B[n] in ("thigh", "front_slide", "slide_wire", "servo_knee", "rod_knee", "horn_knee")]
    A = [dict(ankle_pitch=float(p), ankle_roll=float(r)) for p in np.linspace(-18, 18, 7) for r in (-9, 0, 9)]
    K = [dict(knee=float(k)) for k in range(0, 91, 10)]
    J = [("fixed", fixed, [{}]), ("collar", ["ankle_core"], [{}]), ("cups", ["cup_liner_out", "cup_liner_inn"], [{}]), ("ankle", ank, A), ("knee", knee, K), ("thigh", thigh, K)]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, J))
    np.savez(HERE / "depth.npz", th=TH, z=ZZ, **{f"{l}_{k}": v for l, *o in R for k, v in zip(("d", "who", "pose"), o)})

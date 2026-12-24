"""Where can a peg along x (way of the halves) enter shin_bone? For each (y, z): x of the bone face, solid length behind it; corridor r 1.7 free of every other part (ankle +-18/+-9, knee 0..90)."""
from depth import *
import pickle
def swept(names, poses, B):
    mech = sim.Mechanism(KIN); G = {n: load(n) for n in names}; F = np.asarray(F_shin); o = []
    for q in poses:
        T_ = mech.pose(**q)[0]
        for n in names:
            M = I @ np.linalg.inv(T_["shin"]) @ T_[B[n]] @ F
            o.append(G[n].transform(M[:3]) ^ box((-30, -60, -112), (35, 30, 5)))
    return o
if __name__ == "__main__":
    B = {n: body(n) for n in LEG}
    fixed = [n for n in LEG if B[n] in ("shin", "servo_ankle_upper", "servo_ankle_lower") and n not in ARMOUR]
    G = {n: load(n) for n in fixed}
    mov = [n for n in LEG if B[n] in ("ankle_cross", "foot", "horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower")]
    kn = [n for n in LEG if B[n] in ("knee_block", "thigh", "front_slide")]
    W = [g for g in swept(mov, [dict(ankle_pitch=float(p), ankle_roll=float(r)) for p in np.linspace(-18, 18, 5) for r in (-9, 0, 9)], B) + swept(kn, [dict(knee=float(k)) for k in range(0, 91, 15)], B) if g.volume() > 0]
    W = mf.Manifold.batch_boolean(W, mf.OpType.Add)
    print("swept volume", W.volume(), W.num_tri())
    oth = mf.Manifold.batch_boolean([g for n, g in G.items() if n != "shin_bone"], mf.OpType.Add)
    m = W.to_mesh(); np.savez(SCR / "swept.npz", v=np.asarray(m.vert_properties)[:, :3], t=np.asarray(m.tri_verts))
    bone = G["shin_bone"]
    for k, name in ((1, "outer"), (-1, "inner")):
        print(name, "cells: face x / solid length;  '.' = bone hidden by another part or none")
        Y = np.arange(-38, -5, 3.0); print("   z  " + "".join(f"{y:10.0f}" for y in Y))
        for z in np.arange(-24, -90, -3.0):
            r = []
            for y in Y:
                c = cyl((0, y, z), (k, 0, 0), -2, 24, 1.3, n=16)
                b = bone ^ c
                if b.volume() < 1e-6: r.append(".".rjust(10)); continue
                bb = b.bounding_box(); face = bb[3] if k > 0 else -bb[0]
                cor = cyl((0, y, z), (k, 0, 0), face + .05, 24, 1.7, n=16)
                if ov(cor, oth) + ov(cor, W) > 1e-3: r.append("x".rjust(10)); continue
                L = 0
                for s in np.arange(face - .1, face - 14, -.2):      # full cross-section of bone, nothing else
                    d = cyl((0, y, z), (k, 0, 0), s - .2, s, 1.3, n=16)
                    if (bone ^ d).volume() < .97 * d.volume() and s < face - .6: break
                    if s < face - .6: L = face - s + .2
                r.append(f"{face:5.1f}/{L:4.1f}")
            print(f"{z:5.0f} " + "".join(q.rjust(10) for q in r))

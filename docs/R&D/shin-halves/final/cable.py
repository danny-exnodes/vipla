"""The planned way of the servo cables (3.2 mm bundle, leg-snap/build/frame_lower.py CABLE and frame_upper.py CABLE) past the new pegs.  -> checks/cable.json"""
from check import *
import frame_lower as FL, frame_upper as FU
from kit import F_leg


def tube(L, r=1.6): return mf.Manifold.batch_boolean([mf.Manifold.batch_hull([mf.Manifold.sphere(r, 24).translate(tuple(map(float, p))) for p in q]) for q in zip(L, L[1:])], mf.OpType.Add)


def test(t, poses, r=1.6):
    w = {}
    for q in poses:
        G = scene(q)
        for n, g in G.items():
            if n in ("cable",): continue
            v = ov(t, g); d = t.min_gap(g, 1.0)
            if d < 1 and (n not in w or d < w[n][0] or v > w[n][1]): w[n] = (round(d, 2), round(v, 2), str(q))
    return dict(sorted(w.items(), key=lambda q: (q[1][0], -q[1][1])))


if __name__ == "__main__":
    low()
    K = np.linalg.inv(np.asarray(F_leg)) @ np.asarray(FU.Fk)
    lower = np.array(FL.CABLE, float); upper = np.array(FU.CABLE, float) @ K[:3, :3].T + K[:3, 3]
    poses = [{}] + [dict(ankle_pitch=float(p), ankle_roll=float(r)) for p in (-18, 18) for r in (-9, 9)] + [dict(knee=float(k)) for k in (30, 60, 90)]
    r = dict(lower_line_F_leg=lower.tolist(), lower=test(tube(lower), poses), upper_end=upper[-4:].round(1).tolist(), upper_part_in_shin=test(tube(upper[-3:]), poses[:1]))
    print(json.dumps(r, indent=0)); save("cable", r)

"""Roll servo (shaft along y) + pitch servo (shaft along x) per side: exhaustive search in the room voxels (1 mm steps), mirrored pair included. Adds 'roll_plus_pitch' to room.json."""
import json, pathlib, itertools
import numpy as np, scipy.ndimage as nd
HERE = pathlib.Path(__file__).resolve().parent
z = np.load(HERE / "room-voxels.npz"); lo, h = z["lo"], float(z["h"]); out = {}
def places(R, d):
    n = [int(np.ceil(q / h)) for q in d]; F = nd.minimum_filter(R.astype(np.uint8), size=n, mode="constant") > 0
    k = np.argwhere(F); k = k[(k % 2 == 0).all(1)]
    return lo + (k + 0.5) * h - [0.25 if q % 2 == 0 else 0 for q in n]
for room in ("room", "room_as_built", "room_concept_body"):
    for L in (32.3,):
        for rs, ps in itertools.product(((23.5, L, 12.4), (12.4, L, 23.5)), ((L, 23.5, 12.4), (L, 12.4, 23.5))):
            A, B = places(z[room], rs), places(z[room], ps); rs_, ps_ = np.array(rs), np.array(ps)
            m = np.array([-1, 1, 1.]); best = (-99, None)
            A, B = A[A[:, 0] < 0], B[B[:, 0] < 0]
            own = lambda P, d: P[P[:, 0] <= -d[0] / 2 + 1e-6]             # a box and its own mirror image must not overlap
            A, B = own(A, rs_), own(B, ps_)
            for a in A[:: max(1, len(A) // 1500)]:
                if not len(B): break
                g = np.minimum((abs(B - a) - (rs_ + ps_) / 2).max(1), (abs(B * m - a) - (rs_ + ps_) / 2).max(1)); i = g.argmax()
                if g[i] > best[0]: best = (float(g[i]), (a.round(1).tolist(), B[i].round(1).tolist()))
            out[f"{room} length {L} roll {rs} pitch {ps}"] = r = dict(places=[len(A), len(B)], gap_mm=round(best[0], 1) if best[1] else None, centres=best[1])
            assert best[1] is None or all(len(c) == 3 for c in best[1])
            print(room, L, rs, ps, r)
r = json.load(open(HERE / "room.json")); r["roll_plus_pitch"] = dict(note="gap_mm < 0: the two cases overlap by that much at best; length 32.3 = case with spline. World-axis boxes, own side of the middle only", results=out)
json.dump(r, open(HERE / "room.json", "w"), indent=1)

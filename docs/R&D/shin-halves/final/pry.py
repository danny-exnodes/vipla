"""Places to pry: is there room for a flat blade 2.4 x 0.5 mm whose tip is behind the edge of the part?  -> checks/pry.json
Tip points and directions are tried until the blade (16 mm long) touches nothing that is mounted at that moment; pose as given."""
from check import *

A = ARM
SPOTS = {  # part: (tip behind the edge, main direction from which the blade comes, parts already off, pose, words)
 "shin_crest": ((1.5, 1.6, -38.6), (0, .45, 1), [], dict(ankle_pitch=-18., knee=60.), "upper rim of the crest at the bottom of the knee V, open from the knee side"),
 "calf_spear": ((6.3, -37.4, -21.6), (0, .3, 1), [], dict(ankle_pitch=-18.), "upper rim of the spear in the rear notch, open from the knee side"),
 "shin_front_plate": ((.4, -2.0, -50.9), (0, 1, .5), ["shin_crest"], dict(ankle_pitch=-18.), "notch in shin_half_inn above the upper edge of the plate, under the crest"),
 "calf_strip": ((5.8, -40.0, -32.9), (0, -1, .5), ["calf_spear"], dict(ankle_pitch=-18.), "notch in shin_half_inn above the upper edge of the strip, under the spear"),
 "shin_half_out": ((1.9, -4.0, -79.0), (0, 1, 0), ["shin_crest", "shin_front_plate", "calf_spear", "calf_strip"], dict(ankle_pitch=-18.), "notch across the front joint under the plate; twist the blade"),
 "shin_half_inn": ((6.6, -38.0, -60.0), (0, -1, 0), ["shin_crest", "shin_front_plate", "calf_spear", "calf_strip"], dict(ankle_pitch=-18.), "notch across the rear joint under the strip; twist the blade")}


def one(n):
    p, d, off, pose, words = SPOTS[n]; G = scene(pose, [m for m in ALL if m not in off]); d = np.array(d, float) / np.linalg.norm(d); best = None
    B = mf.Manifold.cube((2.4, .5, 16)).translate((-1.2, -.25, 0))
    N = {m: g for m, g in G.items() if (np.array(g.bounding_box())[:3] < np.array(p) + 18).all() and (np.array(g.bounding_box())[3:] > np.array(p) - 18).all()}
    rng = np.random.default_rng(0)
    for k in range(4000):
        e = d + (rng.normal(size=3) * .5 if k else 0); e /= np.linalg.norm(e); u = np.cross([0, 0, 1.] if "half" not in n else [1., 0, 0], e) if abs(e[2]) < .9 else np.cross([0, 1., 0], e); u /= np.linalg.norm(u)
        t = np.array(p) + (rng.uniform(-1, 1, 3) * [1.2, .8, .6] if k else 0)
        g = B.transform(np.c_[u, np.cross(e, u), e, t]); w = 0
        for m, h in N.items():
            w += ov(g, h)
            if best and w >= best[0]: break
        if best is None or w < best[0]: best = (w, t.round(1).tolist(), e.round(2).tolist())
        if best[0] < .001: break
    d_ = float(G[n].min_gap(B.transform(np.c_[u, np.cross(e, u), e, t]), 5))
    return n, dict(place=words, tip_F_shin=best[1], tip_world=(W[:3, :3] @ best[1] + W[:3, 3]).round(1).tolist(), blade_comes_from=best[2], after_removing=off, pose=pose, blade_overlap_mm3=round(best[0], 3), gap_to_part_mm=round(d_, 2), ok=best[0] < .001)


if __name__ == "__main__":
    low(); r = dict(pmap(one, SPOTS, 3)); save("pry", r); [print(k, v) for k, v in r.items()]

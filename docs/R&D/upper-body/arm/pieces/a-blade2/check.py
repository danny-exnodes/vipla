"""Measures the saved STL files of the blade: outside against the uncut blade, walls, tongue, play, lengths, mass. "$VIPLA_PY" check.py"""
from split import *
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.distance import pdist
RHO, E, MU, FLEX = 1.15e-3, 2000., .30, 50.            # assumed resin: g/mm3, MPa, friction, bending stress at break in MPa


def main():
    J = np.load(HERE / "joint.npy"); IJ = np.linalg.inv(J); raw = {k: solid(f) for k, f in dict(low=HERE / "a_blade_low.stl", tip=HERE / "a_blade_tip.stl", old=OLD / "a_blade.stl").items()}; low, tip, old = (put(raw[k], IJ) for k in ("low", "tip", "old"))
    tm = {k: trimesh.load(f) for k, f in dict(low=HERE / "a_blade_low.stl", tip=HERE / "a_blade_tip.stl", old=OLD / "a_blade.stl").items()}
    for k in ("low", "tip"):
        P = np.asarray(raw[k].to_mesh().vert_properties)[:, :3]; h = ConvexHull(P); print(k, "closed", tm[k].is_watertight, "bodies", len(raw[k].decompose()), "longest %.1f mm" % pdist(P[h.vertices]).max(), "volume %.0f mm3, %.2f g" % (raw[k].volume(), raw[k].volume() * RHO))
    print("mass before %.2f g, after %.2f g" % (raw["old"].volume() * RHO, (raw["low"].volume() + raw["tip"].volume()) * RHO))
    both = add(low, tip); out = both - old; hollow = max((box((-20, -20, -30), (20, 20, 30)) - old).decompose(), key=lambda m: -abs(m.bounding_box()[0]) - abs(m.bounding_box()[3]))
    outside = [s for s in (out - grown(hollow, .3)).decompose()]; print("material outside the old outer face: %.4f mm3" % sum(s.volume() for s in outside))
    # outside: points on the skin of the old blade to the new surface, away from the bevel
    p, i = trimesh.sample.sample_surface(tm["old"], 60000, seed=1); n = tm["old"].face_normals[i]; q = p @ IJ[:3, :3].T + IJ[:3, 3]; new = trimesh.util.concatenate([tm["low"], tm["tip"]])
    T = math.radians(SLANT); h = q[:, 2] * math.cos(T) - q[:, 1] * math.sin(T); far = np.abs(h) > .35
    outer_ = np.ones(len(p), bool); w = np.abs(q[:, 2]) < 30; r2 = np.array([0., 0.])
    outer_[w] = np.einsum("ij,ij->i", q[w][:, :2], (n[w] @ IJ[:3, :3].T)[:, :2]) > 0
    d = np.concatenate([np.abs(trimesh.proximity.closest_point(new, c)[1]) for c in np.array_split(p[outer_ & far][:12000], 6)]); print("old outside to new surface: largest %.4f mm, points %d" % (d.max(), len(d)))
    # walls: from the old outside straight inward to the first inner face
    for k in ("low", "tip"):
        m = tm[k]; T_ = math.radians(SLANT); sel = outer_ & (np.abs(q[:, 2]) < 60) & ((h < -.5) if k == "low" else (h > .5)); c, n_, qq = p[sel][:9000], n[sel][:9000], q[sel][:9000]
        loc, ri, _ = m.ray.intersects_location(c - n_ * .01, -n_, multiple_hits=False); t = np.full(len(c), 99.); t[ri] = np.linalg.norm(loc - c[ri], axis=1) ; j = np.abs(qq[:, 2]) < 14
        for nm, u in (("near the joint", j), ("elsewhere", ~j)):
            a = np.where(u)[0][np.argsort(t[u])[:3]]; print(k, "wall", nm, "least", t[a].round(2), "at", qq[a].round(1).tolist())
    # tongue on the file: free length from the bump to where it grows together with the spigot
    prev = AT
    for z in np.arange(AT, 0, .02):
        parts = tip.slice(float(z)).decompose(); t = [s for s in parts if (s ^ rect(2.6, -.3, 2.9, .3)).area() > .1]
        if not t: break
        b = t[0].bounds()
        if b[0] < 1.2: break
        prev = z; th, wd = b[2] - b[0], b[3] - b[1]
    L = prev - AT; s6 = tip.slice(-6.).decompose(); t6 = next(s for s in s6 if s.bounds()[0] > 1.2); b = t6.bounds(); th = b[2] - b[0]; flat = b[2]; P = np.asarray(t6.to_polygons()[0]); bz = tip.slice(float(AT)).bounds()[2]
    inner = min((low.slice(-6.)).to_polygons(), key=lambda p: np.ptp(p[:, 0])); wall = np.asarray(inner)[:, 0].max(); bend = bz - wall + .02
    k = P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]; A = k.sum() / 2; cx = ((P[:, 0] + np.roll(P[:, 0], -1)) * k).sum() / 6 / A; X1 = np.roll(P[:, 0], -1); I = ((P[:, 0] ** 2 + P[:, 0] * X1 + X1 ** 2) * k).sum() / 12 - A * cx ** 2; c = max(flat - cx, cx - b[0])
    strain = 300 * bend * c / L ** 2; Fl = 3 * E * I * bend / L ** 3; up, dn = 50, math.degrees(math.atan2(BUMP, .7)); phi = math.degrees(math.atan(MU)); ax = lambda F, a: F * math.tan(math.radians(a + phi))
    print("tongue: free length %.2f, thickness %.2f, I %.3f mm4, bend %.2f mm, strain %.2f %%, side force %.1f N, push in %.1f N, pull off %.1f N" % (L, th, I, bend, strain, Fl, ax(Fl, dn), ax(Fl, up)))
    # play: how far the tip moves before it meets the lower part by more than the ribs do
    rest = (low ^ tip).volume(); print("touch at rest %.3f mm3 in %d places:" % (rest, len((low ^ tip).decompose())), [np.round(np.array(s.bounding_box()).reshape(2, 3).mean(0), 1).tolist() for s in (low ^ tip).decompose()])
    for n, v in (("x+", (1, 0, 0)), ("x-", (-1, 0, 0)), ("y+", (0, 1, 0)), ("y-", (0, -1, 0)), ("down", (0, 0, -1)), ("up", (0, 0, 1))):
        print("  shift 0.05", n, "overlap %.2f mm3" % (low ^ tip.translate(tuple(.05 * a for a in v))).volume(), end=";")
    for ax_, nm in ((2, "about the way"), (0, "about X"), (1, "about Y")):
        a = [0, 0, 0]; a[ax_] = .5; print("  turn 0.5 deg", nm, "%.2f / %.2f" % ((low ^ tip.rotate(tuple(a))).volume(), (low ^ tip.rotate(tuple(-v for v in a))).volume()), end=";")
    print("\n  wrong way round (half a turn): overlap %.0f mm3" % (low ^ tip.rotate((0, 0, 180))).volume())


if __name__ == "__main__": main()

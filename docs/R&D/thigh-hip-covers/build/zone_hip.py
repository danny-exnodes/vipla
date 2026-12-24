"""Trapezoid plug of the stand socket and its seat in the rear plate. World mm, middle parts.   zone_hip.py [pitch]"""
from lib import *
sys.path.insert(0, str(RD / "hip-pelvis/build"))
import kit, geo
from geo import X, Y, Z, clip, smax, smin, vmax, vmin
T_, AIR, GAP, PROUD = 0.95, 0.10, 0.35, 0.40
DEEP = T_ - PROUD                                            # underside of the plug below the skin of the plate
TOPZ, LOWZ = 258.3, 240.2
# half width of the plug: parallel to the V of the plate
SIDE = [(TOPZ, 11.0), (254, 9.1), (250, 7.6), (246, 6.15), (LOWZ, 4.1)]
TOP = [(-4.5, 256.75), (0, 256.4), (4.5, 256.75)]                # upper edge sags like the neckline of the plate; the hole ends at 255.1
def skin():
    """Rear face of plate + old plug, y(x, z), from rays; smooth fit so that the old joint leaves no trace."""
    m = trimesh.util.concatenate([tm(world("rear_plate")), tm(world("stand_plug"))]); x, z = np.arange(-17, 17.1, .5), np.arange(236, 266.1, .5)
    i, j = np.meshgrid(x, z, indexing="ij"); O = np.c_[i.ravel(), np.full(i.size, -60.), j.ravel()]
    loc, k, _ = m.ray.intersects_location(O, np.tile([0, 1., 0], (len(O), 1)), multiple_hits=False); D = np.full(i.size, np.nan); D[k] = loc[:, 1]; D = D.reshape(i.shape)
    hw = np.interp(z, [236, 244, 250, 256, 260, 266], [5.3, 7.7, 9.9, 12.7, 15.3, 21.6]) - 1.2; D[np.abs(i) > hw] = np.nan          # rounded rim left out
    joint = (np.abs(np.abs(i) - 5.1) < .8) & (np.abs(j - 250) < 6) | (np.abs(np.abs(j - 250) - 5.1) < .8) & (np.abs(i) < 6); D[joint] = np.nan
    g = np.isfinite(D); u, v = i / 17, (j - 251) / 15; B = np.stack([u ** a * v ** b for a in (0, 2, 4) for b in range(6)], -1); c = np.linalg.lstsq(B[g], D[g], rcond=None)[0]; Q = B @ c
    from scipy.ndimage import gaussian_filter as gf
    R = np.where(g, D - Q, 0.); Q = Q + gf(R, 1.2) / np.maximum(gf(g.astype(float), 1.2), 1e-3)
    print("skin fit", np.abs(Q - D)[g].max().round(3), np.sqrt(((Q - D)[g] ** 2).mean()).round(3)); return x, z, Q
def field():
    x, z, Q = skin(); g = np.sqrt(1 + np.gradient(Q, .5, axis=0) ** 2 + np.gradient(Q, .5, axis=1) ** 2)
    A, G = (geo.lookup2(X, Z, geo.Tab((x[0], z[0]), (.5, .5), q)) for q in (Q, g)); return (A - Y) / G
def outline(grow=0., r=1.3):
    from shapely.geometry import Polygon
    s = np.array(SIDE); p = np.r_[s * [1, 1], ][:, ::-1]; p = np.r_[p, (p * [-1, 1])[::-1], TOP]; q = Polygon(p).buffer(-r).buffer(r + grow, 24)
    return geo.lookup2(X, Z, kit.poly_table([np.array(q.exterior.coords)[:-1]], h=.1, margin=10, smooth=0))
def mesh(E, pitch, lo, hi):
    M = kit.build([kit.Part(n, "white", "thigh", e, list(lo), list(hi), F=np.eye(4), link="pelvis") for n, e in E.items()], pitch); return {n: man(m.tm()) for n, m in M.items()}
def build(pitch=.2):
    SK, s = field(), outline(); hole = vmax(abs(X) - 5.12, abs(Z - 250) - 5.12)
    face = smax(smax(SK - PROUD, s, .75), -(SK + DEEP), .25)
    groove = vmax(abs(X) - 2.6, abs(Z - 243.0) - .45, -(SK + -PROUD + .35)); face = smax(face, -groove, .15)         # hold for a finger nail
    cut = vmax(smin(-SK + .04, s - GAP, .8), -(SK + DEEP + AIR), s - 3.0)
    M = mesh(dict(face=face, cut=cut), pitch, (-14, -36, 237), (14, -28, 262)); plate, plug = world("rear_plate"), world("stand_plug")
    skirt = plug ^ box((-6, -30.4, 240), (6, -15, 260)); lay = M["face"].translate((0, .0, 0))
    rim = box((-4.95, -33, 245.05), (4.95, -29, 254.95)) - box((-3.9, -34, 246.1), (3.9, -28, 253.9))                # skirt up to the plate
    new = add(M["face"], skirt - M["cut"] if False else skirt, rim ^ add(M["face"], *[M["face"].translate((0, t, 0)) for t in np.arange(.2, 2.4, .2)]))
    # sink of the old plug face that would stand out in front of the new one
    new = new - (box((-20, -40, 240), (20, -25, 262)) - box((-20, -33.0, 240), (20, -25, 262)))
    new = new + box((-2.2, -27.4, 246.0), (2.2, -22.6, 246.6))      # behind the dimple of the catch the old skirt had only about 0.5 mm
    seat = plate - M["cut"]
    notch = None
    return dict(stand_plug=new, rear_plate=seat), M
if __name__ == "__main__":
    G, M = build(float(sys.argv[1]) if len(sys.argv) > 1 else .25)
    (S / "new").mkdir(exist_ok=True)
    for n, g in G.items():
        q = sorted(g.decompose(), key=lambda g: -g.volume()); print(n, round(q[0].volume(), 1), "loose", [round(x.volume(), 3) for x in q[1:]], np.round(q[0].bounding_box(), 2)); tm(q[0]).export(S / f"new/{n}.stl"); G[n] = q[0]
    x, z, Q = skin(); from scipy.interpolate import RegularGridInterpolator as RG; sk = RG((x, z), Q, bounds_error=False, fill_value=99)
    c = trimesh.sample.sample_surface(tm(M["cut"]), 200000, seed=1)[0]; np.save(S / "seat.npy", c[c[:, 1] > sk(c[:, [0, 2]]) + .3])
    for n in ("stand_tube", "pelvis_frame", "belt_liner", "rear_plate"):
        o = world(n) if n != "rear_plate" else G[n]; print("  plug x", n, round(ov(G["stand_plug"], o), 3), "| plate x", n, round(ov(G["rear_plate"], o), 3) if n != "rear_plate" else "")

"""Splits ankle_column (leg-snap/build/out/stl, read only) into an inner and an outer half.   "$VIPLA_PY" ring.py  -> stl/, parts.json
Joint plane x = XJ, across the hub axis: at the rear it runs in the groove beside the gunmetal rear plate, at the front in the notch of the upper ball cup.
Two spring tongues of the inner half lie on the inside of the front and rear wall and click into blind pockets of the outer half. The outside is not touched."""
from base import *
XJ, HALF = 4.12, 0.03                                         # joint plane, half the joint gap
T, LAP, AIR = 0.75, 0.22, 0.10                                # tongue thickness, slot behind its free part, air beside it in the other half
ROOT0, ROOT, PEAK, TIP = 0.4, 2.5, 6.25, 6.95                 # x: start of the weld, end of it, top of the catch, end of the tongue
H, BACK = 0.32, 50                                            # height of the catch, slope of its holding face against the way off (deg)
SIDES = {"front": dict(s=1, face=7.02, z=(-3.45, -0.7)), "rear": dict(s=-1, face=6.05, z=(-3.45, -0.2))}


def prism(P, z):
    return mf.CrossSection([P]).extrude(z[1] - z[0]).translate([0, 0, z[0]])


def poly(P, s):
    P = [(x, s * y) for x, y in P]
    return P[::-1] if s > 0 else P                              # counter-clockwise


def tongue(q, bend=0.0, grow=0.0):
    """Spring tongue; bend = way of its catch towards the inside."""
    f, L = q["face"], PEAK - ROOT
    b = lambda x: bend * (0 if x < ROOT else ((x - ROOT) / L) ** 2 * (3 - (x - ROOT) / L) / 2 if x < PEAK else 1 + 1.5 * (x - PEAK) / L)
    xs = np.r_[np.linspace(ROOT, PEAK, 12)]
    foot = PEAK - H / np.tan(np.radians(BACK))
    top = [(ROOT0, f + .25), (ROOT - .05, f + .25), (ROOT, f - AIR)] + [(x, f - AIR - b(x)) for x in xs[1:] if x < foot - .1] + [(foot, f - AIR - b(foot)), (PEAK - .06, f - AIR + H - b(PEAK)), (PEAK + .12, f - AIR + H - b(PEAK)), (TIP, f - AIR - .1 - b(TIP))]
    low_ = [(x, f - AIR - T - b(x)) for x in [TIP - .1, PEAK, *xs[::-1][1:]]] + [(ROOT0 + .6, f - AIR - T), (ROOT0, f - .1)]
    P = np.array(top + low_)
    if grow:
        return mf.CrossSection([poly(P.tolist(), q["s"])]).offset(grow, mf.JoinType.Miter).extrude(q["z"][1] - q["z"][0] + 2 * grow).translate([0, 0, q["z"][0] - grow])
    return prism(poly(P.tolist(), q["s"]), q["z"])


def build(bend=0.0):
    col = load("ankle_column")
    inn, out = col ^ box((-20, -20, -20), (XJ - HALF, 20, 30)), col ^ box((XJ + HALF, -20, -20), (20, 20, 30))
    for q in SIDES.values():
        s, f, (z0, z1) = q["s"], q["face"], q["z"]
        y = sorted((s * (f - 1.5), s * (f - AIR + LAP)))
        inn = inn - box((ROOT, y[0], z0 - .3), (XJ + 1, y[1], z1 + .3))                  # slot: the free part may not be cured to its wall
        inn = inn + tongue(q, bend)
        out = out - tongue(q, grow=.08)
    for s, f in ((1, 7.8), (-1, 7.0)):                         # pry notch over the joint at the lower rim, hidden above the riser; 0.7 of the wall stays
        y = sorted((s * f, s * 12)); n = box((XJ - .9, y[0], -13), (XJ + .9, y[1], -11.1)); inn, out = inn - n, out - n
    pick = lambda g: max(g.decompose(), key=lambda p: p.volume())
    r = {"ankle_ring_inn": pick(inn), "ankle_ring_out": pick(out)}
    r["_lost"] = round(inn.volume() + out.volume() - sum(g.volume() for g in r.values()), 3)
    return r


def read_labels(f):
    """Triangles and paint index (attribute bytes) of a binary STL."""
    d = np.frombuffer(pathlib.Path(f).read_bytes()[84:], dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); return d["v"].astype(float), d["a"]


def export(g, f):
    """STL in world mm with the paint index of ankle_column carried over: nearest point of the old surface; new faces are dark."""
    from scipy.spatial import cKDTree
    m = tm(g.transform(F[:3])); v, a = read_labels(OLD / "ankle_column.stl"); old = trimesh.Trimesh(v.reshape(-1, 3), np.arange(3 * len(v)).reshape(-1, 3), process=False)
    p, i = trimesh.sample.sample_surface(old, 400000, seed=1); d, j = cKDTree(np.r_[p, old.triangles_center]).query(m.triangles_center); lab = np.r_[a[i], a][j]; lab[d > .08] = 0
    o = np.zeros(len(m.faces), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); o["n"], o["v"], o["a"] = m.face_normals, m.triangles, lab
    pathlib.Path(f).write_bytes(b"ankle ring".ljust(80, b" ") + np.uint32(len(o)).tobytes() + o.tobytes()); return lab


STRAIN = 150 * T * (H - AIR + .02) / (PEAK - ROOT) ** 2

if __name__ == "__main__":
    P = build(); lost = P.pop("_lost"); col = load("ankle_column")
    print("volume", round(col.volume(), 1), {n: (round(g.volume(), 1), np.round(g.bounding_box(), 2).tolist(), len(g.decompose())) for n, g in P.items()}, "crumbs dropped mm3", lost)
    print("overlap of halves", ov(*P.values()), "strain %", round(STRAIN, 2), "bend mm", round(H - AIR + .02, 2))
    parts = []
    for n, g in P.items():
        lab = export(g, HERE / f"stl/{n}.stl"); print(n, "triangles per paint", np.bincount(lab)); m = trimesh.load(HERE / f"stl/{n}.stl")
        assert m.is_watertight and m.body_count == 1, n
        parts.append(dict(name=n, file=f"{n}.stl", replaces="ankle_column", colour="mesh", zone="foot", link="ankle_cross", ref="ankle_core", kind="shell", side="left, mirror x -> -x for the right", copies=2, material="tough resin",
                          paint={"ankle_column": ["mesh", "ankle_core"], "ankle_rear_plate": ["gunmetal", "ankle_rear_plate"]}, volume_mm3=round(float(m.volume), 1), triangles=len(m.faces), watertight=True, bodies=1,
                          what="inner half with the gunmetal rear plate; two spring tongues, clicks into ankle_ring_out" if n.endswith("inn") else "outer half; two blind pockets for the tongues of ankle_ring_inn"))
    (HERE / "parts.json").write_text(json.dumps(dict(frame="world mm, left leg, same as leg-snap/build/out/stl", held_by="hexagon of the ankle hubs, shut in by ankle_disc_out / ankle_disc_in; tongues close the joint", tongue=dict(strain_percent=round(STRAIN, 2), bend_mm=round(H - AIR + .02, 2), thickness_mm=T, free_length_mm=PEAK - ROOT, catch_mm=round(H - AIR, 2)), parts=parts), indent=1), encoding="utf-8")

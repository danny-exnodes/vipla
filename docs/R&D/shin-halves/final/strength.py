"""Bending strength of shin_bone, section by section, before and after the four peg holes.  -> checks/strength.json
Beam estimate: sections square to z of F_shin every 0.25 mm. 'joined' = all pieces of a section work as one beam; 'apart' = every piece (side plate) bends for itself, the safe side."""
from check import *
import shapely, shapely.geometry as sg, shapely.ops as so


def props(g, z):
    P = None
    for p in g.slice(z).to_polygons():
        q = sg.Polygon(p).buffer(0); P = q if P is None else P.symmetric_difference(q)
    if P is None or P.is_empty: return None
    def I(poly, c):
        Ix = Iy = 0
        for r, s in [(poly.exterior, 1)] + [(h, -1) for h in poly.interiors]:
            x, y = (np.array(r.coords) - c).T; k = x[:-1] * y[1:] - x[1:] * y[:-1]; k = k * np.sign(k.sum()) * s
            Ix += (k * (y[:-1]**2 + y[:-1] * y[1:] + y[1:]**2)).sum() / 12; Iy += (k * (x[:-1]**2 + x[:-1] * x[1:] + x[1:]**2)).sum() / 12
        return Ix, Iy
    L = [q for q in getattr(P, "geoms", [P]) if q.area > .5]
    c = np.array(sg.MultiPolygon(L).centroid.coords[0]); b = np.array(sg.MultiPolygon(L).bounds)
    J = np.sum([I(q, c) for q in L], 0); far = [max(b[3] - c[1], c[1] - b[1]), max(b[2] - c[0], c[0] - b[0])]
    W1 = J / far
    a = [(I(q, np.array(q.centroid.coords[0])), q) for q in L]; W2 = []
    for k in (0, 1):
        s = sum(i[k] for i, _ in a); e = max(max(q.bounds[3 - 2 * k if k == 0 else 2] - q.centroid.coords[0][1 - k], q.centroid.coords[0][1 - k] - q.bounds[1 - k]) for _, q in a); W2.append(s / e)
    return sum(q.area for q in L), *W1, *W2


if __name__ == "__main__":
    new = get("shin_bone"); old = man(trimesh.load(STL / "shin_bone.stl", process=False)).transform(I[:3])
    Z = np.arange(-105, -12, .25); T = {}
    for n, g in (("before", old), ("after", new)): T[n] = np.array([props(g, z) for z in Z])
    KG = 98.07
    LOADS = {"leg hanging, hip pitch 1.72 kg cm": 1.72 * KG, "hip servo stalled 9.1 kg cm": 9.1 * KG}
    r = dict(note="moment taken as constant along the whole bone (safe side); no notch factor in the MPa; tough resin assumed about 35-45 MPa at break in bending, no data sheet", rows={})
    for k, nm in ((1, "bending fore-aft, joined"), (2, "bending sideways, joined"), (3, "bending fore-aft, plates apart"), (4, "bending sideways, plates apart")):
        o = {}
        for n in T:
            i = int(np.argmin(T[n][:, k])); o[n] = dict(weakest_z=float(Z[i]), W_mm3=round(float(T[n][i, k]), 1), **{l: round(float(m / T[n][i, k]), 1) for l, m in LOADS.items()})
        for zz, nm2 in ((-49, "at upper holes"), (-78, "at lower holes")):
            j = np.abs(Z - zz) < 2.4; o[nm2] = {n: round(float(T[n][j, k].min()), 1) for n in T}
        r["rows"][nm] = o
    r["area_mm2"] = {n: dict(weakest=round(float(T[n][:, 0].min()), 1), z=float(Z[T[n][:, 0].argmin()]), upper=round(float(T[n][np.abs(Z + 49) < 2.4, 0].min()), 1), lower=round(float(T[n][np.abs(Z + 78) < 2.4, 0].min()), 1)) for n in T}
    save("strength", r); print(json.dumps(r, indent=0))

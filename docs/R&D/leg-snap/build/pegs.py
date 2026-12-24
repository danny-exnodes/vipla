"""Split pegs that really pass their hole. The catch is two short lobes within +-WINDOW of the bending direction, not a full ring:
the halves of a slit peg only move square to the slit, so a ring beside the slit would stay too wide.
bent() gives the peg with both halves bent like cantilevers; snap_peg_check.py drives it through its real hole."""
import manifold3d as mf
import numpy as np

WINDOW = 30.0                                                # half angle of a lobe, degrees (= half a flat of a hexagonal stud)
SPARE = 0.01                                                 # air of the bent lobe in the hole, mm


def axes(d, side):
    """Rows: bending direction, direction of the slit, way from root to tip (right-handed)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    s = np.asarray(side, float) - (np.asarray(side, float) @ d) * d
    s /= np.linalg.norm(s)
    return np.array([np.cross(s, d), s, d])


def lobes(p, d, side):
    """Two wedges round the axis; ring ^ lobes() = the catch."""
    t = 9 * np.tan(np.radians(WINDOW))
    q = mf.CrossSection([[(0, 0), (9, -t), (9, t)]]) + mf.CrossSection([[(0, 0), (-9, t), (-9, -t)]])
    return q.extrude(80).translate([0, 0, -40]).transform(np.c_[axes(d, side).T, np.asarray(p, float)])


def deflection(r, h, hexagon=False, air=0.05):
    """Way each half must bend until a lobe of height h passes a hole that is 'air' wider than the peg."""
    if hexagon:
        return h - air + SPARE
    w = np.radians(np.linspace(0, WINDOW, 31))
    x, y = (r + h) * np.cos(w), (r + h) * np.sin(w)
    return float((x - np.sqrt((r + air) ** 2 - y ** 2)).max()) + SPARE


def strain(r, slit, d, L, hexagon=False):
    """Largest bending strain in %, true section of one half: 3 d c / L^2 (c = distance of the outermost fibre from the neutral axis)."""
    a = np.radians(60 * np.arange(6))
    s = mf.CrossSection([(np.c_[np.cos(a), np.sin(a)] * 2 * r / 3 ** 0.5).tolist()]) if hexagon else mf.CrossSection.circle(r, 96)
    x, y = np.asarray((s ^ mf.CrossSection.square([20, 20]).translate([-10, slit / 2])).to_polygons()[0], float).T
    k = x * np.roll(y, -1) - np.roll(x, -1) * y
    m = float(((y + np.roll(y, -1)) * k).sum() / k.sum() / 3)
    return float(300 * d * max(y.max() - m, m - y.min()) / L ** 2)


def bent(g, p, d, side, root, L, end, reach, bend):
    """(region, bent peg): what lies in the cylinder of radius 'reach' from root to end of solid g, both halves bent inwards by 'bend' at root + L."""
    M = np.c_[axes(d, side).T, np.asarray(p, float) + root * axes(d, side)[2]]
    I = np.linalg.inv(np.vstack([M, [0, 0, 0, 1]]))[:3]
    zone = mf.Manifold.cylinder(end - root, reach, reach, 48)

    def f(v):
        v = np.array(v, float)
        s = np.clip(v[:, 2] / L, 0, None)
        v[:, 0] -= np.sign(v[:, 0]) * bend * np.where(s < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1))
        return v
    q = (g.transform(I) ^ zone).refine_to_length(0.3).warp_batch(f)
    return zone.transform(M), q.transform(M)


def flex(g, *a):
    """What to take off the solid so that its peg stands bent (its halves reach into their own slit, where nothing else is)."""
    zone, q = bent(g, *a)
    return zone - q

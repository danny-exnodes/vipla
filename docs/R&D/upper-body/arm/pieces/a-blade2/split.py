"""The blade in two parts. Everything is cut out of the finished a_blade.stl, so the outside and the root stay as they are.
Frame J of the joint: X inward to the arm (side of the click and of the key), Y to the front edge, Z = way of the tip, origin in the middle of the blade at the seam."""
import sys, pathlib, math
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[2]; sys.path.insert(0, str(UB / "tools"))
import numpy as np, manifold3d as mf, trimesh
OLD = HERE.parent / "a-fore-blade"
ZC, SPIGOT, SLANT = 324.0, 11.5, 28.0            # height of the seam; length of the spigot below the middle of the seam; slant of the seam, front edge high
WALL, AIR, SEAM, BEVEL = 1.00, 0.05, 0.06, 0.18  # wall round the socket; play of the spigot; gap of the seam; bevel on both edges
KEY = 0.75                                       # depth of the flat: key, and thick wall behind the groove of the click
BORE, FLOOR = 1.30, 3.2                          # radius of the drain bore; the tip is solid up to here (mm over the seam)
TW, TH, TL0, SLIT, BACK = 1.75, 1.45, -3.6, .45, .75   # tongue: half width, thickness, root at this height, slits beside it, room behind it
BUMP, AT = 0.34, -9.6                            # height of the bump over the flat; its height on the tongue
PULL = 0.07                                      # the groove stands this much lower than the bump: the tongue stays bent a little and pulls the seam shut
RIB = 0.02                                       # the ribs are this much higher than the play


def solid(f):
    m = trimesh.load(f, process=False); m.merge_vertices(); return mf.Manifold(mf.Mesh(m.vertices.astype(np.float32), m.faces.astype(np.uint32)))
def add(*m): return mf.Manifold.batch_boolean(list(m), mf.OpType.Add)
def box(lo, hi): return mf.Manifold.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))
def cyl(r, z0, z1, r1=None): return mf.Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, 64).translate((0, 0, z0))
def put(m, M): return m.transform(np.asarray(M, float)[:3])
def rect(x0, y0, x1, y1): return mf.CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))
def largest(m):
    q = sorted(m.decompose(), key=lambda s: -s.volume())
    if len(q) > 1 and q[1].volume() > .05: print("   LOOSE", [round(s.volume(), 2) for s in q[1:5]])
    return q[0]
def grown(m, r):
    d = np.r_[np.eye(3), -np.eye(3), np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) / 3 ** .5]; return add(m, *[m.translate(tuple(r * v)) for v in d])
def outer(cs):
    """outline without holes"""
    return mf.CrossSection([max(cs.to_polygons(), key=lambda p: abs(np.asarray(mf.CrossSection([p]).area())))])
def middle(cs):
    p = np.asarray(outer(cs).to_polygons()[0], float); q = np.roll(p, -1, 0); k = p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]; return ((p + q) * k[:, None]).sum(0) / (3 * k.sum())
def cone(rings):
    """hull through outlines at heights [(z, outline)]"""
    return mf.Manifold.hull_points(np.concatenate([np.c_[np.asarray(p, float), np.full(len(p), z)] for z, c in rings for p in c.to_polygons()]))


def joint(blade, zc=ZC, length=SPIGOT):
    c = lambda z: np.array([*middle(blade.slice(float(z))), z]); o = c(zc); d = c(zc + 1.5) - c(zc - length); d /= np.linalg.norm(d)
    x = np.array([.975, .22, 0]); x -= d * (x @ d); x /= np.linalg.norm(x); J = np.eye(4); J[:3, 0], J[:3, 1], J[:3, 2], J[:3, 3] = x, np.cross(d, x), d, o; return J


def split(blade=None, zc=ZC, slant=SLANT, length=SPIGOT, click=True):
    """-> dict(low, tip in world, J, Q = section of the spigot, ...)"""
    blade = blade or solid(OLD / "a_blade.stl"); J = joint(blade, zc, length); b = put(blade, np.linalg.inv(J)); T = math.radians(slant)
    P = np.eye(4); P[:3, 1], P[:3, 2] = (0, math.cos(T), math.sin(T)), (0, -math.sin(T), math.cos(T))            # plane of the seam in J: +Y (front) high
    IP = np.linalg.inv(P); inp = put(b, IP); at = lambda h: outer(inp.slice(float(h))); big = 60
    hi = lambda z: put(box((-big, -big, z), (big, big, 200)), P)                                                  # everything over the plane
    # section of the spigot: common to all sections over its whole length, so it goes in straight
    Q = None
    for z in np.arange(-length - .3, 4.6 * math.sin(T) + .6, .4): s = outer(b.slice(float(z))).offset(-(WALL + AIR), mf.JoinType.Round); Q = s if Q is None else Q ^ s
    xm = Q.bounds()[2] - KEY; Q = Q ^ rect(-20, -20, xm, 20); H = Q.offset(AIR, mf.JoinType.Round); sock = H.extrude(length + 12).translate((0, 0, -length - 4))     # open below, into the hollow
    # inside of the blade round the joint is filled first
    top = 4.6 * math.sin(T) + FLOOR; zone = box((-20, -20, -length - 1.2), (20, 20, top)); inside = max((box((-20, -20, -length - 6), (20, 20, top + 6)) - b).decompose(), key=lambda m: -abs(m.bounding_box()[0]) - abs(m.bounding_box()[3])); full = add(b, grown(inside, .3) ^ zone)
    # bevel: the skin drawn in by BEVEL at the plane, back on the skin BEVEL deeper
    s0 = at(0).offset(-BEVEL, mf.JoinType.Round); wide = lambda s, r: s.offset(r, mf.JoinType.Round)
    under = cone([(0, s0), (-BEVEL, at(-BEVEL)), (-BEVEL - 6, wide(at(-BEVEL), 6 / 1))]); over = cone([(SEAM, s0), (SEAM + BEVEL, at(SEAM + BEVEL)), (SEAM + BEVEL + 6, wide(at(SEAM + BEVEL), 6))])
    slab = lambda z0, z1: put(box((-big, -big, z0), (big, big, z1)), P); near = slab(-2, 2)
    low = full - hi(0); low -= (near - put(under, P)) ^ slab(-2, 0) ^ slab(-BEVEL - .001, 1)
    tip = full ^ hi(SEAM); tip -= (near - put(over, P)) ^ slab(0, SEAM + BEVEL + .001)
    # socket with a small lead-in; pads and ribs: contact at chosen places only
    mouth = put(cone([(.01, put(sock, IP).slice(0.).offset(.32, mf.JoinType.Round)), (-.35, put(sock, IP).slice(-.35))]), P)
    low -= add(sock, mouth); rim = np.asarray(H.to_polygons()[0], float)
    def on(a):                                                                                                    # point of the socket wall in direction a (degrees, 0 = side of the click)
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); e = np.roll(rim, -1, 0) - rim; D = u[0] * e[:, 1] - u[1] * e[:, 0]; D = np.where(abs(D) < 1e-12, np.inf, D)
        t, s = (rim[:, 0] * e[:, 1] - rim[:, 1] * e[:, 0]) / D, (rim[:, 0] * u[1] - rim[:, 1] * u[0]) / D; return u * t[(s > -1e-9) & (s < 1 + 1e-9)].max(), u
    def rib(a, z0, z1, r=.35):
        p, u = on(a); c = p + u * (r - AIR - RIB); m = mf.Manifold.batch_hull([cyl(r, z0 + .3, z1 - .3), cyl(r - .12, z0, z1)]); return m.translate((*map(float, c), 0))
    # two long ribs opposite the tongue carry the end of the spigot, two short ones beside the root of the tongue carry the mouth
    low = add(low, *[rib(a, -length + .5, -length + 3.6) for a in (138, 222)], *[rib(a, -3.4, -1.2 - 2.4 * (a in (-62,)) * math.sin(T)) for a in (62, -62)])
    pads = []
    s_in = put(sock, IP).slice(0.)
    ring = at(0).offset(-BEVEL - .12, mf.JoinType.Round) - s_in.offset(.34, mf.JoinType.Round)
    for a in (180, 60, -60):
        w = np.radians([a - 9, a + 9]); pads.append((mf.CrossSection([[(0, 0), *[(20 * math.cos(q), 20 * math.sin(q)) for q in w]]]) ^ ring).extrude(SEAM + .2).translate((0, 0, -.2)))
    low = add(low, *[put(p, P) for p in pads])
    # spigot
    sp = Q.extrude(length + 8).translate((0, 0, -length)) - hi(SEAM + .4)
    sp ^= cone([(-length, Q.offset(-.35, mf.JoinType.Round)), (-length + .6, Q), (12, Q)])
    root = put(cone([(SEAM + .1, put(sock, IP).slice(0.).offset(.22, mf.JoinType.Round)), (SEAM, put(sock, IP).slice(0.).offset(.22, mf.JoinType.Round)), (-.3, put(sock, IP).slice(-.3).offset(-.06, mf.JoinType.Round))]), P)
    tip = add(tip, sp, root)
    # drain bore, funnel into the hollow of the tip
    end = inside.slice(float(top + 1.6)); tip -= add(cyl(BORE, -length - 1, top + .1), cone([(top - 2.2, mf.CrossSection.circle(BORE, 48)), (top + .02, end.offset(-.25, mf.JoinType.Round))]))
    info = {}
    if click:
        X0 = xm; z0 = -length - 1; hole = [box((X0 - TH - BACK, -TW - SLIT, z0), (X0 - TH, TW + SLIT, TL0)), box((.6, -1.1, z0), (X0 - TH, 1.1, TL0)), box((X0 - TH - .1, TW, z0), (20, TW + SLIT, TL0)), box((X0 - TH - .1, -TW - SLIT, z0), (20, -TW, TL0))]
        round_ = cyl(BACK / 2, -TW - SLIT, TW + SLIT)                                                             # round end of the slot behind the tongue
        turn = np.array([[1, 0, 0, X0 - TH - BACK / 2], [0, 0, 1, 0], [0, -1, 0, TL0], [0, 0, 0, 1.]]); hole.append(put(round_, turn)); tip -= add(*hole)
        side = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])                               # outline in (x, z), pulled along y
        pr = lambda q, w: put(mf.CrossSection([[(float(a), float(c)) for a, c in q]]).extrude(2 * w).translate((0, 0, -w)), side)
        e = BUMP; bump = [(X0 - .5, AT - 1.0), (X0, AT - .85), (X0 + e, AT - .15), (X0 + e, AT + .15), (X0, AT + .15 + e / math.tan(math.radians(50)) * 1.0), (X0 - .5, AT + .15 + e)]
        up = AT + .15 + e / math.tan(math.radians(50)); g = e + .06
        lim = None                                                                                                # wall of 0.85 mm behind the groove, also at its ends
        for z in np.arange(-length - 1.5, AT + 2, .5): s = outer(b.slice(float(z))).offset(-.85, mf.JoinType.Round); lim = s if lim is None else lim ^ s
        rod = lambda c: c.extrude(length + 4).translate((0, 0, -length - 3)); tip = add(tip, pr(bump, 1.3) ^ cyl(20, -length + .02, 0) ^ rod(lim.offset(-.08, mf.JoinType.Round)))
        # upper flank of the groove parallel to that of the bump, PULL lower
        fl = lambda x: up - (x - X0) / math.tan(math.radians(50)) - PULL
        low -= pr([(X0 - .8, AT - 2.6), (X0 + g, AT - 1.0), (X0 + g, fl(X0 + g)), (X0 + AIR, fl(X0 + AIR)), (X0 - .8, fl(X0 + AIR))], 1.6) ^ rod(lim)
        L = TL0 - AT; bend = BUMP - AIR + .02; info = dict(L=round(L, 2), bend=round(bend, 2), strain=round(150 * bend * TH / L ** 2, 2))
    return dict(low=largest(put(low, J)), tip=largest(put(tip, J)), J=J, P=P, Q=Q, X0=xm, blade=blade, info=info)


if __name__ == "__main__":
    r = split(); print(r["info"], "low", round(r["low"].volume()), "tip", round(r["tip"].volume()), "Q", np.round(r["Q"].bounds(), 2), "overlap", round((r["low"] ^ r["tip"]).volume(), 3)); print(r["J"].round(3))

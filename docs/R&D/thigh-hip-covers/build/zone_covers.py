"""Shape of the rear thigh spear (left leg), its pocket and the changed white shells, as distance fields -> solids in F_leg.   zone_covers.py [pitch]
u = mm round the thigh from the rear joint (+ outer), z = mm above the knee axis along the leg; depths below the white skin."""
from lib import *
import pickle
import kit, zone_thigh as ZT, geo, pegs
from geo import X, Y, Z, clip, smax, smin, vmax, vmin
RR = ZT.RAD * ZT.RM
T_, AIR, FL, GAP = 0.95, 0.10, 0.85, 0.35
# spear outline (u, z): outer flank from the top down, tip, inner flank up. Top edge = edge of the white against the carbon
SPEAR = dict(out=[(6.0, 60), (5.3, 54), (4.3, 48.5), (3.35, 43.5), (2.6, 38.5), (2.1, 33.5), (1.85, 29.5), (1.7, 24)],
             inn=[(-5.7, 60), (-5.45, 54), (-4.95, 48.5), (-4.05, 43.5), (-2.8, 38.5), (-1.7, 33.5), (-1.1, 29.5), (-.85, 24)])
step = lambda e: (lambda s: s * s * (3 - 2 * s))(clip(e, 0, 1))
U = ZT._angle(ZT.SEAM_AT)
SK = ZT.INN + (ZT.OUT - ZT.INN) * step((U + 1.2) / 2.4)
def outline(sp=SPEAR, r=.35):
    from scipy.interpolate import PchipInterpolator as P
    z = np.linspace(60, 24, 120); c = []
    for k in ("out", "inn"):
        a = np.array(sp[k]); c.append(np.c_[P(-a[:, 1], a[:, 0])(-z), z])
    p = np.r_[c[0], c[1][::-1]]
    return geo.lookup2(U, Z, kit.poly_table([p], h=.1, margin=10, smooth=0))
def white_area():
    """Signed distance (negative inside) of the white really seen round the joint, from rays on the two old shells; the joint itself is closed."""
    f = S / "white.npz"
    u, z = np.arange(-11, 11.05, .1), np.arange(20, 64.05, .1)
    if not f.exists():
        from scipy import ndimage as nd
        m = trimesh.util.concatenate([tm(leg("thigh_shell_outer")), tm(leg("thigh_shell_inner"))]); a, h = np.meshgrid(u, z, indexing="ij"); t = np.radians(ZT.SEAM_AT + a.ravel() / RR); d = np.c_[np.cos(t), np.sin(t), 0 * t]
        o = np.c_[ZT.C[0] + 60 * d[:, 0], ZT.C[1] + 60 * d[:, 1], h.ravel()]; loc, i, _ = m.ray.intersects_location(o, -d, multiple_hits=False); q = np.zeros(a.size, bool)
        q[i] = ((loc - o[i]) * -d[i]).sum(1) < 38; q = nd.binary_closing(np.pad(q.reshape(a.shape), 8, mode="edge"), iterations=5)[8:-8, 8:-8]
        s = np.where(q, -nd.distance_transform_edt(q) + .5, nd.distance_transform_edt(~q) - .5) * .1; np.savez(f, s=nd.gaussian_filter(s, 3.0))
    return geo.lookup2(U, Z, geo.Tab((u[0], z[0]), (.1, .1), np.load(f)["s"]))
def fields(raise_=.4, sp=SPEAR):
    s = outline(sp); W0 = vmin(vmax(ZT.region(ZT.SHELL_OUT, 15, r=.9), ZT.FOOT), ZT.region(ZT.SHELL_IN, 225, r=.6)); W = white_area(); W = W + (W0 - W) * step((Z - 37) / 5)
    up = -.05 + (raise_ + .05) * step((Z - 31) / 6)
    spear = smax(smax(SK - up, smax(s, W, .5), .75), -(SK + T_), .25)
    cut = vmax(smin(-SK + .02, s - GAP, .9), -(SK + T_ + AIR), s - 3.5)
    floor = vmax(SK + T_ + AIR, -(SK + T_ + AIR + FL), s - 2.1, W + .15)
    return dict(spear=spear, cut=cut, floor_out=vmax(floor, .1 - U), floor_inn=vmax(floor, U + .1), core=SK + T_ + AIR)
def mesh(E, pitch, lo=(-9, -42, 22), hi=(13, -20, 62)):
    P = [kit.Part(n, "white", "thigh", e, list(lo), list(hi), F=np.eye(4), link="thigh") for n, e in E.items()]
    M = kit.build(P, pitch); return {n: man(m.tm()) for n, m in M.items()}
TH = np.radians(ZT.SEAM_AT); D_ = np.array([-np.cos(TH), -np.sin(TH), 0.])          # way in: square to the skin at the joint
def skin_pt(u, z):
    """Point of the skin above (u, z) on a line along D_."""
    t = np.radians(ZT.SEAM_AT + u / RR); r = np.linspace(20, 42, 2201); q = np.c_[ZT.C[0] + r * np.cos(t), ZT.C[1] + r * np.sin(t), np.full(len(r), z)]
    v = kit.ev(SK, q); i = int(np.argmax(v > 0)); return q[i]
# name: u, z, into, r, slit, h, root, boss end, tip
PEG = {"outer": (2.25, 45.3, "thigh_shell_outer", 1.0, .42, .18, 1.1, 4.4, 5.5), "inner": (-2.0, 40.2, "thigh_shell_inner", .95, .4, .18, 1.1, 4.4, 5.5), "low": (.35, 33.6, "thigh_shell_inner", 1.0, .42, .18, 1.1, 4.7, 5.8)}
ZZ = np.array([0, 0, 1.])
WAY_OUT = F[:3, :3].T @ np.array([-.982, .125, .143]); WAY_INN = F[:3, :3].T @ np.array([.922, -.345, -.176])      # ways off, ../lower-body/out/build-order.json
def solid(p, r, slit, h, root, boss, tip, lobes=True):
    g = cyl(p, D_, .45, tip - .3, r) + cyl(p, D_, tip - .3, tip, r, r - .3); at = boss + h + .06
    if lobes: g = g + ((cyl(p, D_, at - h, at, r, r + h) + cyl(p, D_, at, at + .4, r + h, r)) ^ pegs.lobes(p, D_, ZZ))
    return g - box((-slit / 2, -5, root), (slit / 2, 5, 40)).transform(np.c_[pegs.axes(D_, ZZ).T, p])
def build(pitch=.2, raise_=.4, lobes=True):
    M = mesh(fields(raise_), pitch); core = None
    out, inn = leg("thigh_shell_outer"), leg("thigh_shell_inner")
    out = (out - M["cut"]) + M["floor_out"]; inn = (inn - M["cut"]) + M["floor_inn"]; sp = max(M["spear"].decompose(), key=lambda g: g.volume())
    inn = inn - add(*[M["floor_out"].translate((D_ * s - np.array([s * .6, 0, 0])).tolist()) for s in (.08, .16, .24)])      # tongue keeps 0.2 from the new floor
    info = {}
    for n, (u, z, into, r, slit, h, root, boss, tip) in PEG.items():
        p = skin_pt(u, z); b = cyl(p, D_, 1.5, boss, r + .9); hole = cyl(p, D_, -1, 9, r + .05)
        if n == "low":                                       # through the joint into the tongue of the inner shell: round notch in both floors
            b = cyl(p, D_, 2.9, boss, r + .9); notch = cyl(p, D_, -1, 2.3, r + .2); out = out - notch - cyl(p, D_, 2.6, 9, r + 1.2); inn = inn + b - hole
        elif into.endswith("outer"):
            wide = [cyl(p + WAY_OUT * s, D_, 1.92 - .0, 9, r + 1.2) for s in np.arange(0, 6, .4)]          # way of the boss when the outer shell comes from the side
            inn = inn - add(*wide); out = out + b - hole
        else: inn = inn + b - hole
        s = solid(p, r, slit, h, root, boss, tip, lobes); sp = sp + s
        L = boss + h + .06 - root; bend = pegs.deflection(r, h); info[n] = dict(p=p.round(2).tolist(), into=into, L=round(L, 2), bend=round(bend, 3), strain=round(pegs.strain(r, slit, bend, L), 2), half=round(r - slit / 2, 2), wall=.85)
    G = dict(thigh_spear=sp, thigh_shell_outer=out, thigh_shell_inner=inn)
    for n in G:
        q = sorted(G[n].decompose(), key=lambda g: -g.volume()); info[n] = dict(vol=round(q[0].volume(), 1), loose=[round(x.volume(), 3) for x in q[1:]]); G[n] = q[0]
    return G, info
if __name__ == "__main__":
    G, info = build(float(sys.argv[1]) if len(sys.argv) > 1 else .3)
    for k, v in info.items(): print(k, v)
    (S / "new").mkdir(exist_ok=True)
    for n, g in G.items(): tm(g.simplify(.004).transform(F[:3])).export(S / f"new/{n}.stl"); print(n, np.round(g.bounding_box(), 1))
    q = build(float(sys.argv[1]) if len(sys.argv) > 1 else .3, lobes=False)[0]["thigh_spear"]; tm(q.transform(F[:3])).export(S / "spear_nolobes.stl")
    (S / "pegs.json").write_text(json.dumps({n: {**info[n], "p": skin_pt(*PEG[n][:2]).tolist(), "q": PEG[n][3:]} for n in PEG}))

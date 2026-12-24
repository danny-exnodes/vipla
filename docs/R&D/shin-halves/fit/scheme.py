"""Recommended scheme as simple solids (no styling): two halves, split collar, four overlays; all pegs, holes, catches.  build() -> (parts, pegs, hole-free bone cuts)
F_shin. Joint plane x = 1.5 - 0.1125 y. Peg = (part, holes in, foot p on the axis, direction d, side of bending, r, slit, h, root, boss end, tip) lengths measured from the SKIN along d."""
from common import *
import pegs, zone_shin as ZS
A = 4.5 / 40
JX = lambda y: 1.5 - A * y
OUT = mf.CrossSection([[(JX(15), 15), (JX(-60), -60), (60, -60), (60, 15)]]).extrude(150).translate([0, 0, -130])
INN = mf.CrossSection([[(JX(15), 15), (-60, 15), (-60, -60), (JX(-60), -60)]]).extrude(150).translate([0, 0, -130])
JOINT = mf.CrossSection([[(JX(15) - .03, 15), (JX(-60) - .03, -60), (JX(-60) + .03, -60), (JX(15) + .03, 15)]]).extrude(150).translate([0, 0, -130])      # 0.06 joint
add = lambda *g: mf.Manifold.batch_boolean(list(g), mf.OpType.Add)


def core(d, z0=-112, z1=-4, dz=1.0, dt=3):
    """Everything deeper than d below the skin."""
    t = np.arange(0, 360, dt); z = np.arange(z0, z1 + .1, dz); n, m = len(t), len(z)
    a, b = np.meshgrid(t, z); V = ZS.skin(a.ravel().astype(float), b.ravel(), np.full(a.size, float(d))); V[:, 2] = b.ravel()
    V = np.r_[V, [[*AX, z0], [*AX, z1]]]; i = np.arange(m - 1)[:, None] * n; j = np.arange(n)[None]; k = (j + 1) % n
    q = lambda *s: np.stack([np.broadcast_to(x, (m - 1, n)).ravel() for x in s], 1)
    F = np.r_[q(i + j, i + k, i + k + n), q(i + j, i + k + n, i + j + n), np.c_[np.full(n, m * n), k[0], j[0]], np.c_[np.full(n, m * n + 1), (m - 1) * n + j[0], (m - 1) * n + k[0]]]
    return mf.Manifold(mf.Mesh(V.astype(np.float32), F.astype(np.uint32)))


def skin_at(x, y, z, ax):
    """Point of the skin on the line through (x, y, z) along axis ax (0 = x, 1 = y), side given by the start point."""
    p = np.array([x, y, z], float); f = lambda q: np.hypot(q[0] - 1.5, q[1] + 20) - float(ZS.radius(np.degrees(np.arctan2(q[1] + 20, q[0] - 1.5)), q[2]))
    c = {0: 1.5, 1: -20.0}[ax]; s = np.sign(p[ax] - c); lo, hi = 0.0, 40.0
    for _ in range(50):
        m = (lo + hi) / 2; p[ax] = c + s * m
        if f(p) < 0: lo = m
        else: hi = m
    return p


T_, AIR, FL_ = 0.95, 0.10, 0.85                              # overlay, air, floor of the halves (as in ../look)
S0, S1 = 1.65, 3.7                                           # collar
PEGS = {}


def peg(name, part, into, p, d, side, r, slit, h, root, boss, tip, lobes=True):
    PEGS[name] = dict(part=part, into=into, p=p, d=np.array(d, float), side=np.array(side, float), r=r, slit=slit, h=h, root=root, boss=boss, tip=tip, lobes=lobes)


def solid(q, lobes=True):
    p, d, r, h = q["p"], q["d"], q["r"], q["h"]
    g = cyl(p, d, .5, q["tip"] - .3, r) + cyl(p, d, q["tip"] - .3, q["tip"], r, r - .3)
    if q["lobes"]:
        at = q["boss"] + h + .06
        if lobes:
            g = g + ((cyl(p, d, at - h, at, r, r + h) + cyl(p, d, at, at + .4, r + h, r)) ^ pegs.lobes(p, d, q["side"]))
        M = np.c_[pegs.axes(d, q["side"]).T, p]; g = g - box((-q["slit"] / 2, -5, q["root"]), (q["slit"] / 2, 5, 40)).transform(M)
    return g


def hole(q):
    return cyl(q["p"], q["d"], -1, 30, q["r"] + .05)


def build(lobes=True, holes=True):
    PEGS.clear()
    G = load("shin_shell"); C = {d: core(d) for d in (0, T_, T_ + AIR, T_ + AIR + FL_, 1.5, S0, S1)}
    lay = lambda a, b: C[a] - C[b]
    G = (G ^ C[0]) - C[1.5]                                  # wall only: eyes and bosses gone
    G = add(G, lay(0, 1.5) ^ wedge(-104, -56, -99, -34))     # window closed again
    fp = wedge(25, 162, -112, -50); fc = wedge(66, 114, -50, -5); cs = wedge(-102, -57, -98.6, -36); rc = wedge(-94, -61, -36, -5)
    gap = lambda g, z=-50: g - box((-60, -60, z - .17), (60, 20, z + .17))
    P = {}
    hollow = add(*[m for m in (wedge(24.4, 162.6, -112, -50), wedge(65.4, 114.6, -50.01, -5), wedge(-102.6, -56.4, -112, -36), wedge(-94.6, -60.4, -36.01, -5))])
    rim = G ^ lay(0, T_)
    P["front_plate"] = gap((rim ^ fp) + (G ^ fp ^ box((-60, -60, -112), (60, 20, -83.4))))
    P["front_crest"] = gap(rim ^ fc)
    P["rear_spear"] = gap(rim ^ rc, -36)
    P["calf_strip"] = gap((rim ^ cs) + (G ^ cs ^ box((-60, -60, -112), (60, 20, -83.4))), -36) + ((lay(T_ + AIR, T_ + AIR + FL_) ^ wedge(-86, -69, -38.5, -33.6)) + (lay(0, T_ + AIR + FL_) ^ wedge(-86, -69, -38.5, -36.5)))
    floor = lay(T_ + AIR, T_ + AIR + FL_) ^ box((-60, -60, -83.2), (60, 20, -5)) ^ hollow
    # floor follows the rim of the shell: nothing above the top edge
    rimcut = load("shin_shell").translate((0, 0, -1.2)) + load("shin_shell")
    floor = floor - wedge(60, 120, -41.5, -4) - wedge(-100, -54, -21.0, -4) - wedge(-87, -68, -39, -33.3)
    halves = (G - hollow) + floor
    col = load("ankle_core") - (mf.Manifold.cube((100, 100, 140)).translate((-50, -50, -130)) - C[S0])
    # ---- pegs
    F = np.array([0, -1., 0]); R = -F; X_ = np.array([1., 0, 0]); Zz = np.array([0, 0, 1.])
    for k, h_ in ((1, "out"), (-1, "in")):
        for z, part, into, boss, tip, root in ((-59, "front_plate", "half_", 5.6, 6.9, 1.3), (-92, "front_plate", "collar_", 4.7, 5.9, 1.6), (-46, "front_crest", "half_", 4.6, 5.7, 1.2)):
            x = JX(0) + k * (3.0 if z == -92 else 3.9); peg(f"{part} {z} {h_}", part, into + h_, skin_at(x, 5, z, 1), F, Zz, 1.1, .7, .2, root, boss, tip)
        for z, part, into, boss, tip, root in ((-90, "calf_strip", "collar_", 5.6, 6.9, 1.6), (-30, "rear_spear", "half_", 3.4, 4.4, 1.05)):
            x = JX(-40) + k * (2.9 if z == -30 else 2.0 if k > 0 else 3.4); peg(f"{part} {z} {h_}", part, into + h_, skin_at(x, -45, z, 1), R, Zz, 1.0, .7, .2, root, boss, tip)
        s = skin_at(60 * k, -33.0, -49.0, 0); face = 10.9 if k > 0 else -7.5
        dist = abs(s[0] - face); peg(f"half bone upper {h_}", "half_" + h_, "shin_bone", s, -k * X_, Zz, 1.5, .9, .3, 2.0, dist + 5.0, dist + 6.6)
        s = skin_at(60 * k, -14.0, -78.0, 0); face = 11.2 if k > 0 else -5.5
        dist = abs(s[0] - face); peg(f"half bone lower {h_}", "half_" + h_, "shin_bone", s, -k * X_, Zz, 1.5, .9, .3, 2.0, dist + 4, dist + 4.0, lobes=False)
    for h_, W in (("out", OUT), ("in", INN)):
        P["half_" + h_] = (halves ^ W) - JOINT
        P["collar_" + h_] = (col ^ W) - JOINT
    for h_, k in (("out", 1), ("in", -1)):                    # button: collar half in its shell half, bench joint, 0.8 deep
        s = skin_at(60 * k, -20, -87.3, 0); P["collar_" + h_] = P["collar_" + h_] + cyl(s, (-k, 0, 0), .75, 2.5, 1.2); P["half_" + h_] = P["half_" + h_] - cyl(s, (-k, 0, 0), .65, 2.5, 1.25)
    bone = load("shin_bone")
    for n, q in PEGS.items():
        W = OUT if n.endswith("out") else INN
        if q["into"] != "shin_bone":
            b = cyl(q["p"], q["d"], 1.3 if "half" in q["into"] else 2.0, q["boss"], q["r"] + 1.0)
            b = (b ^ C[T_ + AIR if "half" in q["into"] else S0] ^ W) - JOINT
            P[q["into"]] = P[q["into"]] + b
    for n, q in PEGS.items():
        if q["into"] == "shin_bone": bone = bone - hole(q)
        else: P[q["into"]] = P[q["into"]] - hole(q)
        if q["into"] == "shin_bone" and q["lobes"]:           # groove for the lobes, 0.06 behind the catch
            at = q["boss"] + q["h"] + .06; bone = bone - cyl(q["p"], q["d"], q["boss"], at + .75, q["r"] + q["h"] + .1)
    for n, q in PEGS.items():
        s = solid(q, lobes)
        if q["into"] == "shin_bone": s = s ^ C[.5 if .5 in C else T_]
        P[q["part"]] = P[q["part"]] + s
    for n in P:
        P[n] = max(P[n].decompose(), key=lambda g: g.volume())
    return P, bone


if __name__ == "__main__":
    from depth import LEG, KIN, body
    P, bone = build()
    (HERE / "stl").mkdir(exist_ok=True)
    for n, g in P.items():
        tm(g).export(HERE / f"stl/{n}.stl"); print(n, round(g.volume()), np.round(g.bounding_box(), 1))
    tm(bone).export(HERE / "stl/shin_bone.stl")
    fix = {n: load(n) for n in LEG if n not in ("shin_shell", "calf_strip", "ankle_core", "shin_bone")}; fix["shin_bone"] = bone
    m = np.load(SCR / "swept.npz"); W = mf.Manifold(mf.Mesh(m["v"].astype(np.float32), m["t"].astype(np.uint32)))
    N = list(P)
    print("own", {(a, b): round(ov(P[a], P[b]), 3) for i, a in enumerate(N) for b in N[i + 1:] if ov(P[a], P[b]) > .005})
    print("rest", {(a, b): round(ov(P[a], g), 3) for a in N for b, g in fix.items() if ov(P[a], g) > .005})
    print("swept ankle, knee", W.is_empty(), {a: round(ov(P[a], W), 3) for a in N})
    for n, q in PEGS.items():
        if q["lobes"]:
            L = q["boss"] + q["h"] + .06 - q["root"]; b = pegs.deflection(q["r"], q["h"]); print(f"{n:24s} L {L:.2f} bend {b:.2f} strain {pegs.strain(q['r'], q['slit'], b, L):.2f} %", np.round(q["p"], 1))

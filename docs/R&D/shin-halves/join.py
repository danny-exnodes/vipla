"""Joined proposal: the look solids (look/out/stl) with the pegs of the fit study moved to where the look outlines leave room.
    "$VIPLA_PY" join.py      -> stl/*.stl + overlaps
F_shin. PEGS as in fit/scheme.py; lengths measured from the skin along the way on."""
import os, sys, pathlib
HERE_J = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE_J / "fit"))
from scheme import *
import scheme as S_
FINE = os.environ.get("JOIN_FINE")                          # folder of a finer build, only for the pictures
LOOK = pathlib.Path(FINE) / "solids" if FINE else HERE_J / "solids"; STLJ = HERE_J / "stl"; WORLD = pathlib.Path(FINE) / "world" if FINE else HERE_J / "world"
OV = ["crest_blade", "shin_crest", "calf_spear", "calf_strip", "shin_front_plate"]
A = 5.5 / 40
JX = lambda y: 1.5 - A * y
def side(k, y0=15., y1=-60., JX=JX): return mf.CrossSection([[(JX(y0), y0), (JX(y1), y1), (60*k, y1), (60*k, y0)][::k]]).extrude(150).translate([0, 0, -130])
OUT, INN = side(1), side(-1)
JOINT = mf.CrossSection([[(JX(15) - .03, 15), (JX(-60) - .03, -60), (JX(-60) + .03, -60), (JX(15) + .03, 15)]]).extrude(150).translate([0, 0, -130])
PEGS = S_.PEGS
# the collar is split under the MIDDLE of the calf strip (x 3.5 at y -34); the shell plane would leave the strip no room for a peg on the outer side
JC = lambda y: 1.5 - y * (2.0 / 34)
COUT, CINN = side(1, JX=lambda y: JC(y) + .03), side(-1, JX=lambda y: JC(y) - .03)
def look(n): return man(trimesh.load(LOOK / f"{n}.stl", process=False)).transform(I[:3]).simplify(.0005 if FINE else .003)
FRONT_ROWS = ((-74., "shin_front_plate", "shin_half_", (2.95, 3.6), 1.1, 5.6, 6.9, 1.3), (-92., "shin_front_plate", "collar_half_", 3.0, 1.1, 4.7, 5.9, 1.6), (-44.5, "shin_crest", "shin_half_", 2.9, 1.0, 4.4, 5.4, 1.1))
REAR_ROWS = ((-90., "calf_strip", "collar_half_", (2.7, 2.7), 1.0, 5.6, 6.9, 1.6), (-27.0, "calf_spear", "shin_half_", (1.7, 2.3), 1.0, 3.4, 4.4, 1.05))
def build(lobes=True):
    PEGS.clear(); C = {d: core(d) for d in (0, .3, .5, T_ + AIR)}; C[S0] = core(S0, z0=-118)      # collar reaches down to z -116
    P = {n: look(n) for n in ["shin_half_out", "shin_half_inn"] + OV}
    col = load("ankle_core") - (mf.Manifold.cube((100, 100, 140)).translate((-50, -50, -130)) - C[S0])
    # the slit of the old snap springs in the rear of the collar is filled
    col = col + ((C[S0] - core(3.3)) ^ wedge(-118, -56, -98.5, -86.5))
    pl = P["shin_front_plate"]                                 # plate pushed inwards 0.1: room for the collar at the hem arches
    col = col - add(pl, *[pl.translate(v) for v in ((0, -.12, 0), (.1, 0, 0), (-.1, 0, 0), (0, 0, .1), (0, 0, -.1))])
    F = np.array([0, -1., 0]); R = -F; X_ = np.array([1., 0, 0]); Zz = np.array([0, 0, 1.])
    for k, h_ in ((1, "out"), (-1, "inn")):
        for z, part, into, off, r, boss, tip, root in FRONT_ROWS:
            peg(f"{part} {z:.0f} {h_}", part, into + h_, skin_at(JX(0) + k * (off if np.isscalar(off) else off[k < 0]), 5, z, 1), F, Zz, r, .7 if r > 1 else .6, .2, root, boss, tip)
        for z, part, into, off, r, boss, tip, root in REAR_ROWS:
            peg(f"{part} {z:.0f} {h_}", part, into + h_, skin_at((3.5 if z < -80 else 7.0) + k * off[k < 0], -45, z, 1), R, Zz, r, .6, .2, root, boss, tip)
        s = skin_at(60 * k, -33., -49., 0); face = 10.9 if k > 0 else -7.5; dist = abs(s[0] - face)
        peg(f"bone upper {h_}", "shin_half_" + h_, "shin_bone", s, -k * X_, Zz, 1.5, .9, .3, 2.0, dist + 5., dist + 6.6)
        s = skin_at(60 * k, -14., -78., 0); face = 11.2 if k > 0 else -5.5; dist = abs(s[0] - face)
        peg(f"bone lower {h_}", "shin_half_" + h_, "shin_bone", s, -k * X_, Zz, 1.5, .9, .3, 2.0, dist + 4, dist + 4., lobes=False)
    # the inlay locks the crest on the ledge of the plate, which runs on below the crest
    peg("inlay", "crest_blade", "shin_front_plate", skin_at(JX(0) + .0, 5, -54., 1), F, Zz, .9, .5, .16, .0, 1.95, 2.8)
    P["collar_half_out"] = max((col ^ COUT).decompose(), key=lambda g: g.volume())
    P["collar_half_inn"] = col - add(P["collar_half_out"], P["collar_half_out"].translate((-.06, 0, 0)), P["collar_half_out"].translate((0, 0, -.06)))      # keeps the bit of the front hem that the plane would cut loose
    for h_, k in (("out", 1), ("inn", -1)):
        s = skin_at(60 * k, -20, -87.3, 0); P["collar_half_" + h_] += cyl(s, (-k, 0, 0), .95, 2.5, 1.2); P["shin_half_" + h_] -= cyl(s, (-k, 0, 0), .85, 2.5, 1.25)
    bone = load("shin_bone")
    for n, q in PEGS.items():
        half = "half_" in q["into"]; o = n.endswith("out"); W = (COUT if o else CINN) if "collar" in q["into"] else (OUT if o else INN) - JOINT
        if half:
            sh = "shin_half" in q["into"]; b = cyl(q["p"], q["d"], 1.2 if sh else 1.9, q["boss"], q["r"] + 1.) ^ C[T_ + AIR if sh else S0] ^ W
            if "spear" in n or "strip" in n: b = b ^ (core(1.4) if sh else C[S0])
            P[q["into"]] += b
    for h_ in ("out", "inn"):                                  # 0.1 air between collar half and shell half
        g = P["shin_half_" + h_] ^ box((-60, -60, -112), (60, 0, -82)); c = P["collar_half_" + h_]
        b = cyl(skin_at(60 if h_ == "out" else -60, -20, -87.3, 0), (1, 0, 0), -4, 4, 1.3)
        P["collar_half_" + h_] = add(c - add(g, *[g.translate(v) for v in ((.1, 0, 0), (-.1, 0, 0), (0, .1, 0), (0, -.1, 0), (0, 0, -.1))]), c ^ b)
    P["collar_half_out"] -= box((8, -24, -103), (14, -18, -94.2))        # sharp tail beside the ankle disc
    from tests import frame
    for roll in (-9., 0., 9.):                                # 0.3 air between plate hem and instep with the toe up
        g = frame(bone, dict(ankle_pitch=18., ankle_roll=roll))["instep_plate"] ^ box((-20, -20, -115), (20, 10, -95))
        P["shin_front_plate"] -= add(*[g.translate((.32 * np.array(v) / np.linalg.norm(v)).tolist()) for v in ((0, 0, 1), (0, 1, 0), (0, 1, 1), (0, 2, 1), (0, 1, 2), (1, 1, 1), (-1, 1, 1))])
    near = bone ^ box((-20, -40, -84), (25, -32, -60))        # the inner half slides past the rear bumper of the bone
    P["shin_half_inn"] -= add(*[near.translate((s, -.1, 0)) for s in np.arange(0, 8, .3)])
    for n, q in PEGS.items():
        if q["into"] == "shin_bone":
            bone -= hole(q)
            if q["lobes"]: bone -= cyl(q["p"], q["d"], q["boss"], q["boss"] + q["h"] + .81, q["r"] + q["h"] + .1)
        else: P[q["into"]] -= hole(q)
        if n == "inlay": P["shin_crest"] -= hole(q)
    for n, q in PEGS.items():
        s = solid(q, lobes)
        if q["into"] == "shin_bone": s = s ^ C[T_ + AIR]
        if n == "inlay": s = s + cyl(q["p"], q["d"], -.3, .55, q["r"])
        P[q["part"]] += s
    lost = {}
    for n in P:
        D = P[n].decompose(); g = max(D, key=lambda g: g.volume()); v = P[n].volume() - g.volume()
        if v > .01: lost[n] = round(v, 2)
        P[n] = g
    build.lost = lost
    return P, bone
if __name__ == "__main__":
    from tests import frame
    import json
    # width of the overlays at the peg rows
    L = {n: look(n) for n in OV}
    for n, z in (("shin_crest", -44.5), ("shin_crest", -46), ("calf_spear", -27), ("calf_spear", -29), ("calf_strip", -90), ("shin_front_plate", -74), ("crest_blade", -54)):
        s = L[n].slice(z) if hasattr(L[n], "slice") else 0; print(n, z, "x from", np.round(s.bounds(), 2))
    P, bone = build(); STLJ.mkdir(exist_ok=True)
    for n, g in P.items(): tm(g).export(STLJ / f"{n}.stl"); print(n, round(g.volume()), tm(g).is_watertight, np.round(g.bounding_box(), 1))
    tm(bone).export(STLJ / "shin_bone.stl"); print("loose bits dropped", build.lost)
    import kit                                                 # same solids in world coordinates with names and colours, for measure.py and pictures.py
    COL = dict(calf_strip="carbon", shin_crest="carbon", calf_spear="gunmetal", crest_blade="gunmetal", collar_half_out="mesh", collar_half_inn="mesh", shin_bone="black")
    REF = dict(shin_half_out="shin_shell", shin_half_inn="shin_shell", shin_front_plate="shin_shell", calf_strip="calf_strip", collar_half_out="ankle_core", collar_half_inn="ankle_core")
    W = {}
    for n, g in {**P, "shin_bone": bone}.items():
        m = tm(g.transform(np.asarray(F_shin)[:3])); W[n] = kit.Mesh(m.vertices, m.faces, name=n, colour=COL.get(n, "white"), zone="shin", link="shin", ref=REF.get(n, ""))
    kit.save(W, WORLD, "joined proposal, clips are a first version")
    if FINE: sys.exit()
    G = frame(bone); N = list(P)
    own = {f"{a} x {b}": round(ov(P[a], P[b]), 3) for i, a in enumerate(N) for b in N[i + 1:] if ov(P[a], P[b]) > .005}
    rest = {f"{a} x {b}": round(ov(P[a], g), 3) for a in N for b, g in G.items() if ov(P[a], g) > .005}
    print("own", own); print("frame", rest)
    st = {}
    for n, q in PEGS.items():
        if q["lobes"]:
            le = q["boss"] + q["h"] + .06 - q["root"]; st[n] = round(pegs.strain(q["r"], q["slit"], pegs.deflection(q["r"], q["h"]), le), 2); print(n, "spring", round(le, 2), "strain %", st[n], np.round(q["p"], 1))
    (HERE_J / "checks").mkdir(exist_ok=True); (HERE_J / "checks/overlaps.json").write_text(json.dumps(dict(own=own, frame=rest, strain=st, lost=build.lost), indent=1))

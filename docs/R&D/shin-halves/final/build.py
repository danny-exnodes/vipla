"""Final parts of the left shin armour. Copy of ../join.py (approved shape), changed: crest and inlay are one part with a third catch below, finer slits, thin places of the collar gone,
pry notches, slit pegs free down to their root, 0.35 to the instep, cups with a plain stub in a fork of the halves.
    "$VIPLA_PY" build.py      -> stl/*.stl (world mm, paint area in the attribute bytes, as lower-body/out/stl) + parts.json
F_shin. PEGS as in ../fit/scheme.py; lengths measured from the skin along the way on."""
import os, sys, pathlib, json
sys.dont_write_bytecode = True
HERE_J = pathlib.Path(__file__).resolve().parents[1]
FINAL = pathlib.Path(__file__).resolve().parent
os.environ.setdefault("LSB_CACHE", "C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/shin-final/cache")
sys.path.insert(0, str(HERE_J / "fit"))
from scheme import *
import itertools
from scipy import ndimage as ndi
import scheme as S_
import peg_length
from thin import thin
LOOK, STL_F = HERE_J / "solids", FINAL / "stl"
OV = ["shin_crest", "calf_spear", "calf_strip", "shin_front_plate"]
A = 5.5 / 40
JX = lambda y: 1.5 - A * y
def side(k, y0=15., y1=-60., JX=JX): return mf.CrossSection([[(JX(y0), y0), (JX(y1), y1), (60*k, y1), (60*k, y0)][::k]]).extrude(150).translate([0, 0, -130])
OUT, INN = side(1), side(-1)
JOINT = mf.CrossSection([[(JX(15) - .03, 15), (JX(-60) - .03, -60), (JX(-60) + .03, -60), (JX(15) + .03, 15)]]).extrude(150).translate([0, 0, -130])
PEGS = S_.PEGS
# the collar is split under the MIDDLE of the calf strip (x 3.5 at y -34); the shell plane would leave the strip no room for a peg on the outer side
JC = lambda y: 1.5 - y * (2.0 / 34)
COUT, CINN = side(1, JX=lambda y: JC(y) + .03), side(-1, JX=lambda y: JC(y) - .03)
# the four overlays from the 0.2 mm grid the approved pictures were made of (../zone_shin_join.py 0.2); the 0.3 mm grid leaves ragged edges on them
FINE = {f.stem for f in (LOOK / "fine").glob("*.stl")}
assert FINE == {"calf_spear", "calf_strip", "shin_crest", "crest_blade"}
def look(n): return man(trimesh.load(LOOK / ("fine" if n in FINE else "") / f"{n}.stl", process=False)).transform(I[:3]).simplify(.0005 if n in FINE else .003)
FRONT_ROWS = ((-74., "shin_front_plate", "shin_half_", (2.95, 3.6), 1.1, 5.6, 6.9, 1.2), (-92., "shin_front_plate", "collar_half_", 3.0, 1.1, 4.7, 5.9, 1.6), (-44.5, "shin_crest", "shin_half_", 2.9, 1.0, 4.4, 5.4, 1.1))
REAR_ROWS = ((-90., "calf_strip", "collar_half_", (2.7, 2.7), 1.0, 5.6, 6.9, 1.6), (-27.0, "calf_spear", "shin_half_", (1.7, 2.3), 1.0, 3.65, 4.65, 1.05))
# pry notches, all under an overlay: free space for a 2.4 x 0.5 mm blade. "part#n": corners of the cut
NOTCH = {"shin_half_inn#plate": ((-1.3, -4, -51.2), (2.2, 2, -48.6)), "shin_half_inn#strip": ((5.1, -44, -33.2), (9, -36.5, -30.6)), "shin_half_out#strip": ((4, -44, -33.2), (7.9, -36.5, -30.6)),
         "shin_half_inn#front": ((.1, -9, -80.6), (6, 0, -77.4)), "shin_half_out#front": ((-3, -9, -80.6), (3.4, 0, -77.4)),
         "shin_half_inn#rear": ((5.0, -46, -61.6), (12, -33, -58.4)), "shin_half_out#rear": ((3, -46, -61.6), (8.2, -33, -58.4))}


# split pegs whose slit would end in the body of their part (the skin slopes there): slit and a narrow ring round the peg go down to the root, but leave WALL to the visible skin
RELIEF, RING, WALL = ("calf_spear", "shin_front_plate -92"), .3, .66


def relief(q, C):
    """What to take off the part so that both halves of its split peg stand free from the root on."""
    p, d, r = q["p"], q["d"], q["r"]; M = np.c_[pegs.axes(d, q["side"]).T, p]
    halves = cyl(p, d, 0, 40, r) - box((-q["slit"] / 2, -5, q["root"]), (q["slit"] / 2, 5, 40)).transform(M)
    g = cyl(p, d, q["root"], q["boss"] - .1, r + RING) - halves
    if q["into"] == "shin_half_out" and q["part"] == "calf_spear":      # the edge of the spear is only 0.2 to 0.5 outside this ring: no rib is left there under the skin
        g += box((p[0] + .5, p[1] + q["root"], p[2] - 3), (p[0] + 3, p[1] + q["boss"] - .1, p[2] + .95)) - cyl(p, d, 0, 40, r)
    return g ^ C


def solid_inside(g):
    """Without closed bubbles."""
    q = [m for m in tm(g).split(only_watertight=False) if m.volume > 0]
    return man(max(q, key=lambda m: m.volume))


def trim(g):
    """Takes off what is thinner than 0.6 mm (hidden black edges of the collar)."""
    from skimage.measure import marching_cubes
    o, V, d, lo = thin(g, mask=True, beyond=.27)
    if not o: return g
    H = .075; B = ndi.binary_dilation(V & (d > .2), iterations=2) & ndi.binary_dilation(V & (d > .27), iterations=7)
    v, f, *_ = marching_cubes(np.pad(ndi.gaussian_filter(B.astype(np.float32), .8), 1), .4)
    m = man(trimesh.Trimesh((v[:, ::-1] - 1 + .5) * H + lo, f)); m = m if m.volume() > 0 else man(trimesh.Trimesh((v[:, ::-1] - 1 + .5) * H + lo, f[:, ::-1]))
    return max((g - m).decompose(), key=lambda q: q.volume())


STUB, FORK = dict(out=8.2, inn=6.0), dict(out=(7.9, 6.0), inn=(5.7, 3.8))      # mm below the cup: end of the stub; fork of the shin half


def cups():
    """The two knee cups: the snap prong that went through the eye of the old shell is cut to a plain round stub (2.5 mm). -> cups, forks of the shin halves
    The fork comes from the side with its half, takes the stub between its two arms and stops the cup from turning round its plug and from moving outwards."""
    import snap_lower as SL, frame_upper as FU
    from kit import F_leg
    A = np.linalg.inv(np.asarray(F_leg, float))[:3, :3] @ np.asarray(FU.Fk, float)[:3, :3]; dl = A @ SL.D_CUP; dl /= np.linalg.norm(dl); o, fork = {}, {}
    for k, t, n in ((1, "out", "cup_liner_out"), (-1, "in", "cup_liner_inn")):
        g, e = load(n), SL.EYES[t]; m = tm(g); u = np.cross(dl, [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(dl, u); a = np.radians(np.arange(0, 360, 10))
        S = e - 6 * dl + 2.0 * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)
        loc, i, _ = m.ray.intersects_location(S, np.tile(dl, (len(S), 1)), multiple_hits=False); c = float(np.median((loc - e) @ dl))
        q = max((g - cyl(e, dl, -8, c - 3.5, 2.1) + cyl(e, dl, c - STUB[n[-3:]], c - 2.5, 1.25)).decompose(), key=lambda q: q.volume()); o[n] = q; cups.log[n] = round(g.volume() - q.volume(), 1)
        v = np.cross(dl, [k, 0, 0.]); v /= np.linalg.norm(v); M = np.c_[np.cross(v, dl), v, dl, e]
        f = (box((-1.9, -2.6, c - FORK[n[-3:]][0]), (9, 2.6, c - FORK[n[-3:]][1])) - box((-9, -1.33, -9), (1.35, 1.33, 20))).transform(M)
        b = g - cyl(e, dl, -8, c + .2, 2.1)                   # the cup itself keeps 0.3 of air
        f = f - add(*[b.translate((.3 * np.array(s) / np.linalg.norm(s)).tolist()) for s in itertools.product((-1, 0, 1), repeat=3) if any(s)])
        fork["shin_half_" + ("out" if k > 0 else "inn")] = f
    return o, fork


cups.log = {}


UP_Z = .05
LOW_Y, LOW_R = -14.92, 1.4                                  # lower holes: at least 0.6 of wall in front, 0.08 of air to the bumpers behind


def build(lobes=True):
    PEGS.clear(); C = {d: core(d) for d in (0, .3, .5, T_ + AIR)}; C[S0] = core(S0, z0=-118)      # collar reaches down to z -116
    P = {n: look(n) for n in ["shin_half_out", "shin_half_inn"] + OV}
    blade = look("crest_blade")                              # welded to the crest: the 0.05 of air under it is filled, the groove round it stays
    P["shin_crest"] = add(P["shin_crest"], blade, *[blade.translate((0, -s, 0)) for s in (.06, .12, .18)])
    col = load("ankle_core") - (mf.Manifold.cube((100, 100, 140)).translate((-50, -50, -130)) - C[S0])
    # the slit of the old snap springs in the rear of the collar is filled
    col = col + ((C[S0] - core(3.3)) ^ wedge(-118, -56, -98.5, -86.5))
    pl = P["shin_front_plate"]                                 # plate pushed inwards 0.1: room for the collar at the hem arches
    col = col - add(pl, *[pl.translate(v) for v in ((0, -.12, 0), (.1, 0, 0), (-.1, 0, 0), (0, 0, .1), (0, 0, -.1))])
    F = np.array([0, -1., 0]); R = -F; X_ = np.array([1., 0, 0]); Zz = np.array([0, 0, 1.])
    for k, h_ in ((1, "out"), (-1, "inn")):
        for z, part, into, off, r, boss, tip, root in FRONT_ROWS:
            peg(f"{part} {z:.0f} {h_}", part, into + h_, skin_at(JX(0) + k * (off if np.isscalar(off) else off[k < 0]), 5, z, 1), F, Zz, r, .5 if r > 1 else .42, .2 if r > 1 else .18, root, boss, tip)
        for z, part, into, off, r, boss, tip, root in REAR_ROWS:
            peg(f"{part} {z:.0f} {h_}", part, into + h_, skin_at((3.5 if z < -80 else 7.0) + k * off[k < 0], -45, z, 1), R, Zz, r, .42, .18, root, boss, tip)
        s = skin_at(60 * k, -33., -49., 0); face = 10.9 if k > 0 else -7.5; dist = abs(s[0] - face)
        s[2] += UP_Z                                        # thinner than the lower peg and in the middle of the wall: 0.6 left above and below the hole
        peg(f"bone upper {h_}", "shin_half_" + h_, "shin_bone", s, -k * X_, Zz, 1.35, .9, .3, 2.0, dist + 5., dist + 6.6)
        s = skin_at(60 * k, LOW_Y, -78., 0); face = 11.2 if k > 0 else -5.5; dist = abs(s[0] - face)
        peg(f"bone lower {h_}", "shin_half_" + h_, "shin_bone", s, -k * X_, Zz, LOW_R, .9, .3, 2.0, dist + 4, dist + 4., lobes=False)
    # third catch of the crest, low on its spine: into a boss behind the ledge of the plate
    peg("shin_crest -54 low", "shin_crest", "shin_front_plate", skin_at(JX(0), 5, -54., 1), F, Zz, 1.0, .42, .18, 1.0, 3.7, 4.7)
    # third catch of the spear, on its lower tip: into a boss of the calf strip, through the window of the halves
    peg("calf_spear -35 low", "calf_spear", "calf_strip", skin_at(7.1, -45, -35.5, 1), R, Zz, 1.0, .42, .18, 1.0, 3.7, 4.7)
    P["collar_half_out"] = max((col ^ COUT).decompose(), key=lambda g: g.volume())
    P["collar_half_inn"] = col - add(P["collar_half_out"], P["collar_half_out"].translate((-.06, 0, 0)), P["collar_half_out"].translate((0, 0, -.06)))      # keeps the bit of the front hem that the plane would cut loose
    bits = [g for g in (P["collar_half_inn"] - CINN).decompose() if g.volume() > .05]; build.bits = [round(g.volume(), 3) for g in bits]      # that bit; the rest beyond the plane are fins of 0.01 on the sloping skins
    P["collar_half_inn"] = add(P["collar_half_inn"] ^ CINN, *bits)
    for h_, k in (("out", 1), ("inn", -1)):
        s = skin_at(60 * k, -20, -87.3, 0); P["collar_half_" + h_] += cyl(s, (-k, 0, 0), .95, 2.5, 1.2); P["shin_half_" + h_] -= cyl(s, (-k, 0, 0), .85, 2.5, 1.25)
    P["collar_half_inn"] += (C[S0] - core(4.2)) ^ wedge(186, 238, -92, -82.6) ^ CINN      # slot between two thin skins filled
    bone = load("shin_bone"); cup, fork = cups(); P.update(cup)
    for n, f in fork.items(): P[n] += f ^ C[.5]
    for n, q in PEGS.items():
        if n.endswith("low"):
            b = cyl(q["p"], q["d"], 1.3, q["boss"], 1.65 if "spear" in n else 2.0) ^ C[T_ + AIR]; P[q["into"]] += b
            for h_ in ("out", "inn"): P["shin_half_" + h_] -= cyl(q["p"], q["d"], 0, 9, 1.75 if "spear" in n else 2.4)      # behind the spear tip: no wider than the tip, else a dark slit shows beside it
            continue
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
    for roll in (-9., -4.5, 0., 4.5, 9.):                                # 0.3 air between plate hem and instep with the toe up
        g = frame(bone, dict(ankle_pitch=18., ankle_roll=roll))["instep_plate"] ^ box((-20, -20, -115), (20, 10, -95))
        P["shin_front_plate"] -= add(*[g.translate((.37 * np.array(v) / np.linalg.norm(v)).tolist()) for v in itertools.product((-1, 0, 1), (0, 1, 2), (0, 1, 2)) if v[1] or v[2]])
    near = bone ^ box((-20, -40, -84), (25, -32, -60))        # the inner half slides past the rear bumper of the bone
    P["shin_half_inn"] -= add(*[near.translate((s, -.1, 0)) for s in np.arange(0, 8, .3)])
    for n, q in PEGS.items():
        if q["into"] == "shin_bone":
            bone -= hole(q) if q["lobes"] else cyl(q["p"], q["d"], -1, q["tip"] + .5, q["r"] + .05)      # lower holes end behind the peg: right through they left a paper-thin skin in front
            if q["lobes"]:                                 # groove only where the two lobes stand (+-30 deg), not on the thin sides of the slit
                bone -= cyl(q["p"], q["d"], q["boss"], q["boss"] + q["h"] + .81, q["r"] + q["h"] + .1) ^ add(*[pegs.lobes(q["p"], q["d"], q["side"]).transform(rot(q["p"], q["d"], a)[:3]) for a in (-8, 0, 8)])
        else: P[q["into"]] -= hole(q)
    for n, q in PEGS.items():
        s = solid(q, lobes)
        if q["into"] == "shin_bone": s = s ^ C[T_ + AIR]
        P[q["part"]] += s
        if n.startswith(RELIEF): P[q["part"]] -= relief(q, core(WALL))
    for h_ in ("out", "inn"):                                  # 0.05 of air between the crest and the bosses beside its pegs; the pegs themselves have it already
        q = PEGS[f"shin_crest -44 {h_}"]; p, d = q["p"], q["d"]
        g = (P["shin_crest"] ^ cyl(p, d, 0, 2.6, q["r"] + 2.)) - cyl(p, d, -1, 9, q["r"])
        P["shin_half_" + h_] -= add(*[g.translate(v) for v in ((0, -.06, 0), (.05, 0, 0), (-.05, 0, 0), (0, 0, .05), (0, 0, -.05))])
    for n, (lo, hi) in NOTCH.items(): P[n.split("#")[0]] -= box(lo, hi)
    for n in ("collar_half_out", "collar_half_inn"):
        P[n] = max(P[n].decompose(), key=lambda g: g.volume())
        for _ in range(2): P[n] = trim(P[n])
        P[n] = solid_inside(P[n])
    P["calf_spear"] = trim(P["calf_spear"])                  # needle corner of the upper tip, 0.01 mm3
    lost = {}
    for n in P:
        D = P[n].decompose(); g = max(D, key=lambda g: g.volume()); v = P[n].volume() - g.volume()
        if v > .01: lost[n] = round(v, 2)
        P[n] = g
    build.lost = lost
    return P, bone


INFO = {  # name: colour, state, material and connection, paint areas
 "shin_half_out": ("white", "new, half of shin_shell", "tough resin; round peg and split peg from the side into shin_bone; fork for the stub of cup_liner_out; carries collar_half_out", {}),
 "shin_half_inn": ("white", "new, half of shin_shell", "tough resin; round peg and split peg from the side into shin_bone; fork for the stub of cup_liner_inn; carries collar_half_inn", {}),
 "collar_half_out": ("mesh", "new, half of ankle_core", "tough resin; round button in shin_half_out, pushed in on the bench; shut in by the pegs of front plate and calf strip", {"ankle_fork": ("gunmetal", "ankle_fork"), "ankle_fork_in": ("gunmetal", "ankle_fork"), "shin_lining": ("mesh", "ankle_core")}),
 "collar_half_inn": ("mesh", "new, half of ankle_core", "tough resin; round button in shin_half_inn, pushed in on the bench; shut in by the pegs of front plate and calf strip", {"ankle_fork": ("gunmetal", "ankle_fork"), "ankle_fork_in": ("gunmetal", "ankle_fork"), "shin_lining": ("mesh", "ankle_core")}),
 "shin_front_plate": ("white", "new, front of shin_shell", "tough resin; four split pegs into both shin halves and both collar halves; upper edge shut in by shin_crest", {}),
 "calf_strip": ("carbon", "changed: from outside", "tough resin; two split pegs into both collar halves; upper tongue under calf_spear", {}),
 "calf_spear": ("gunmetal", "new overlay", "tough resin; three split pegs: one into each shin half, one into calf_strip", {}),
 "shin_crest": ("carbon", "new overlay, with inlay crest_blade in one piece", "tough resin; three split pegs: one into each shin half, one into shin_front_plate", {"crest_blade": ("gunmetal", "")}),
 "shin_bone": ("black", "changed: four peg holes", "tough resin; one piece; pockets carry both ankle servos, two hooks close the lower one; two holes on each side for the pegs of the shin halves", {"shin_head": ("black", "")}),
 "cup_liner_out": ("black", "changed: snap prong cut to a plain stub", "tough resin; rail on shin_bone, stub in the fork of shin_half_out; closed by cup_plug_out", {"cup_rim_out": ("light", "cup_rim"), "cup_strut_out": ("light", "cup_strut")}),
 "cup_liner_inn": ("black", "changed: snap prong cut to a plain stub", "tough resin; rail on shin_bone, stub in the fork of shin_half_inn; closed by cup_plug_in", {"cup_rim_inn": ("light", "cup_rim"), "cup_strut_inn": ("light", "cup_strut")})}
REFS = dict(shin_half_out="shin_shell", shin_half_inn="shin_shell", shin_front_plate="shin_shell", calf_strip="calf_strip", collar_half_out="ankle_core", collar_half_inn="ankle_core", cup_liner_out="cup_liner", cup_liner_inn="cup_liner")
SOURCE = dict(collar_half_out="ankle_core", collar_half_inn="ankle_core", shin_bone="shin_bone", cup_liner_out="cup_liner_out", cup_liner_inn="cup_liner_inn")


def labels(n, m):
    """Paint area of every triangle of the world mesh m: index in 'paint' (0 = the part itself)."""
    L = np.zeros(len(m.faces), np.uint16); names = [n, *INFO[n][3]]
    if n == "shin_crest":
        b = tm(look("crest_blade").transform(np.asarray(F_shin)[:3])); _, d, _ = trimesh.proximity.closest_point(b, m.triangles_center)
        L[d < .03] = 1
    elif n in SOURCE:
        import kit
        f = STL / f"{SOURCE[n]}.stl"; V, T_ = kit.read_stl(f); lab = np.frombuffer(f.read_bytes(), kit._STL, len(T_), 84)["a"]; old = list(MAN[SOURCE[n]]["paint"])
        _, d, i = trimesh.proximity.closest_point(trimesh.Trimesh(V, T_, process=False), m.triangles_center)
        L = np.array([names.index(q) if q in names else 0 for q in old], np.uint16)[lab[i]]; L[d > .05] = 0
    return L, names


def write(path, m, lab):
    import kit
    a = np.zeros(len(m.faces), kit._STL); a["v"] = m.triangles; a["n"] = m.face_normals; a["a"] = lab
    path.write_bytes(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes())


def ways_of_pegs():
    """Split pegs in world coordinates, same form as hip-pelvis/out/split-studs.json (for pegs.flex)."""
    R = np.asarray(F_shin); o = []
    for n, q in PEGS.items():
        if not q["lobes"]: continue
        at = q["boss"] + q["h"] + .06; b = pegs.deflection(q["r"], q["h"])
        o.append(dict(hook="split peg " + n, part=q["part"], holes=[q["into"]], p=(R[:3, :3] @ q["p"] + R[:3, 3]).round(4).tolist(), d=(R[:3, :3] @ q["d"]).round(6).tolist(), side=(R[:3, :3] @ q["side"]).round(6).tolist(),
                      root=round(q["root"], 3), L=round(at - q["root"], 3), end=round(q["tip"] + .1, 3), reach=round(q["r"] + q["h"] + .15, 3), bend=round(b, 4), catch=q["h"], strain=round(pegs.strain(q["r"], q["slit"], b, at - q["root"]), 2)))
    return o


def save():
    P, bone = build(); P["shin_bone"] = bone; STL_F.mkdir(exist_ok=True); [f.unlink() for f in STL_F.glob("*.stl")]; L = []
    for n in INFO:
        g = P[n] if n in SOURCE else P[n].simplify(.002 if n in FINE else .008)
        m = tm(g.transform(np.asarray(F_shin)[:3])); m.merge_vertices(); m.update_faces(m.nondegenerate_faces(height=1e-7)); lab, names = labels(n, m); write(STL_F / f"{n}.stl", m, lab)
        k = man(trimesh.load(STL_F / f"{n}.stl", process=False)); c, state, what, extra = INFO[n]
        have = {q: v for i, (q, v) in enumerate({n: (c, REFS.get(n, "")), **extra}.items())}
        L.append(dict(file=f"{n}.stl", name=n, colour=c, zone="knee" if "cup" in n else "shin", link="shin", ref=REFS.get(n, ""), bodies=len(k.decompose()), kind="frame" if n == "shin_bone" else "shell", what=what, volume_mm3=round(k.volume(), 1), triangles=len(m.faces),
                      paint={q: list(v) for q, v in have.items()}, module="leg", side="left, mirror x -> -x for the right", copies=2, watertight=bool(m.is_watertight), state=state))
        print(n, L[-1]["bodies"], L[-1]["watertight"], len(m.faces), round(k.volume()), np.bincount(lab), flush=True)
    r = dict(frame="world mm, left leg, mean concept stance; the right side is its mirror image", body="shin (kinematics.json) for every part here", new=[p["name"] for p in L if p["state"].startswith("new")], changed=[p["name"] for p in L if p["state"].startswith("changed")],
             removed={"shin_shell": "now shin_half_out, shin_half_inn, shin_front_plate, shin_crest, calf_spear", "ankle_core": "now collar_half_out, collar_half_inn"}, parts=L, split_pegs=peg_length.measured(ways_of_pegs(), STL_F), lost=build.lost, cut_off_the_prong_mm3=cups.log)
    (FINAL / "parts.json").write_text(json.dumps(r, indent=1), encoding="utf-8")


if __name__ == "__main__":
    save()

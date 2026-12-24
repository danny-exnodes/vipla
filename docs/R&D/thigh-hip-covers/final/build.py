"""Final covers: spear behind the thigh (left leg) and trapezoid plug of the stand socket, with the parts they sit in. Approved shapes of ../build/zone_covers.py and ../build/zone_hip.py; new here:
pry notch behind the tip of the spear, spring arm that really holds the rear plate, bend and strain of every snap measured on the saved files.
    "$VIPLA_PY" build.py      -> stl/*.stl (world mm, paint area in the attribute bytes) + parts.json
Reads only ../../leg-snap/build/out (both thigh shells) and ../../hip-pelvis/out (rear plate, plug, pelvis frame): never the merged set, which contains these parts already.
F_leg mm: x outer, y front, z up, origin knee.  u = mm round the thigh from the rear joint (+ outer), depths below the white skin."""
import ctypes, importlib.util, json, os, pathlib, sys, tempfile
sys.dont_write_bytecode = True
if sys.platform == "win32": ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)
FINAL = pathlib.Path(__file__).resolve().parent
RD, STL_F = FINAL.parents[1], FINAL / "stl"
LEG, HIP = RD / "leg-snap/build/out", RD / "hip-pelvis/out"
os.environ.setdefault("LSB_CACHE", str(pathlib.Path(tempfile.gettempdir()) / "vipla-covers-cache"))
sys.path.insert(0, str(RD / "leg-snap/build"))
import numpy as np, manifold3d as mf, trimesh
import kit, zone_thigh as ZT, geo, pegs
from geo import X, Y, Z, clip, smax, smin, vmax, vmin
F = np.array(json.loads((LEG / "kinematics.json").read_text(encoding="utf-8"))["frames"]["leg"]); I = np.linalg.inv(F)
SRC = dict(thigh_shell_outer=LEG / "stl", thigh_shell_inner=LEG / "stl", rear_plate=HIP / "stl", stand_plug=HIP / "stl", pelvis_frame=HIP / "stl")


PITCH = 0.15                                                 # grid of the visible pieces: within 0.05 mm of the approved spear (0.2: 0.13)


# ------------------------------------------------------------------ tools
add = lambda *g: mf.Manifold.batch_boolean(list(g), mf.OpType.Add)
def man(m):
    m = trimesh.Trimesh(np.asarray(m.vertices, float), m.faces, process=False); m.merge_vertices()
    return mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
def tm(g):
    m = g.to_mesh(); return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)
def world(n): return man(trimesh.load(SRC[n] / f"{n}.stl", process=False))
def leg(n): return world(n).transform(I[:3])
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())
def cyl(p, d, a, b, r, r2=None, n=48):
    d = np.asarray(d, float) / np.linalg.norm(d); u = np.cross(d, [.3, .2, .93] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u)
    return mf.Manifold.cylinder(b - a, r, r if r2 is None else r2, n).transform(np.c_[u, np.cross(d, u), d, np.asarray(p, float) + a * d])
def main(g): return max(g.decompose(), key=lambda q: q.volume())
def grid(E, pitch, lo, hi):
    M = kit.build([kit.Part(n, "white", "thigh", e, list(lo), list(hi), F=np.eye(4), link="thigh") for n, e in E.items()], pitch); return {n: man(m.tm()) for n, m in M.items()}


# ------------------------------------------------------------------ spear behind the thigh, F_leg
RR = ZT.RAD * ZT.RM
T_, AIR, FL, GAP = 0.95, 0.10, 0.85, 0.35                    # spear, air under it, floor of the pocket, gap round it
# outline (u, z): outer flank from the top down to the tip, inner flank. Top edge = edge of the white against the carbon
SPEAR = dict(out=[(6.0, 60), (5.3, 54), (4.3, 48.5), (3.35, 43.5), (2.6, 38.5), (2.1, 33.5), (1.85, 29.5), (1.7, 24)],
             inn=[(-5.7, 60), (-5.45, 54), (-4.95, 48.5), (-4.05, 43.5), (-2.8, 38.5), (-1.7, 33.5), (-1.1, 29.5), (-.85, 24)])
NOTCH = dict(u=(-1.08, 1.82), top=30.8)                       # pry notch: the pocket floor ends 2 mm above the tip, a blade from below gets behind it
step = lambda e: (lambda s: s * s * (3 - 2 * s))(clip(e, 0, 1))
U = ZT._angle(ZT.SEAM_AT)
SK = ZT.INN + (ZT.OUT - ZT.INN) * step((U + 1.2) / 2.4)
TH = np.radians(ZT.SEAM_AT); D_ = np.array([-np.cos(TH), -np.sin(TH), 0.]); ZZ = np.array([0, 0, 1.])      # way in: square to the skin at the joint
# name: u, z, into, r, slit, catch, root, boss end, tip
PEG = {"outer": (2.25, 45.3, "thigh_shell_outer", 1.0, .42, .18, 1.1, 4.4, 5.5), "inner": (-2.0, 40.2, "thigh_shell_inner", .95, .4, .18, 1.1, 4.4, 5.5), "low": (.35, 33.6, "thigh_shell_inner", 1.0, .42, .18, 1.1, 4.7, 5.8)}
WAY_OUT = F[:3, :3].T @ np.array([-.982, .125, .143])         # way off of the outer shell, ../../lower-body/out/build-order.json


def outline():
    from scipy.interpolate import PchipInterpolator as P
    z, c = np.linspace(60, 24, 120), []
    for k in ("out", "inn"):
        a = np.array(SPEAR[k]); c.append(np.c_[P(-a[:, 1], a[:, 0])(-z), z])
    return geo.lookup2(U, Z, kit.poly_table([np.r_[c[0], c[1][::-1]]], h=.1, margin=10, smooth=0))


def white_area():
    """Signed distance (negative inside) of the white really seen round the joint, from rays on the two shells; the joint itself is closed."""
    from scipy import ndimage as nd
    u, z = np.arange(-11, 11.05, .1), np.arange(20, 64.05, .1)
    m = trimesh.util.concatenate([tm(leg("thigh_shell_outer")), tm(leg("thigh_shell_inner"))]); a, h = np.meshgrid(u, z, indexing="ij"); t = np.radians(ZT.SEAM_AT + a.ravel() / RR); d = np.c_[np.cos(t), np.sin(t), 0 * t]
    o = np.c_[ZT.C[0] + 60 * d[:, 0], ZT.C[1] + 60 * d[:, 1], h.ravel()]; loc, i, _ = m.ray.intersects_location(o, -d, multiple_hits=False); q = np.zeros(a.size, bool)
    q[i] = ((loc - o[i]) * -d[i]).sum(1) < 38; q = nd.binary_closing(np.pad(q.reshape(a.shape), 8, mode="edge"), iterations=5)[8:-8, 8:-8]
    s = np.where(q, -nd.distance_transform_edt(q) + .5, nd.distance_transform_edt(~q) - .5) * .1
    return geo.lookup2(U, Z, geo.Tab((u[0], z[0]), (.1, .1), nd.gaussian_filter(s, 3.0)))


def fields(raise_=.4):
    s = outline(); W0 = vmin(vmax(ZT.region(ZT.SHELL_OUT, 15, r=.9), ZT.FOOT), ZT.region(ZT.SHELL_IN, 225, r=.6)); W = white_area(); W = W + (W0 - W) * step((Z - 37) / 5)
    up = -.05 + (raise_ + .05) * step((Z - 31) / 6)
    spear = smax(smax(SK - up, smax(s, W, .5), .75), -(SK + T_), .25)
    cut = vmax(smin(-SK + .02, s - GAP, .9), -(SK + T_ + AIR), s - 3.5)
    floor = vmax(SK + T_ + AIR, -(SK + T_ + AIR + FL), s - 2.1, W + .15)
    a, b = NOTCH["u"]
    notch = vmax(SK + T_ - .05, -(SK + T_ + AIR + FL + .05), a - U, U - b, Z - NOTCH["top"])
    return dict(spear=spear, cut=cut, floor_out=vmax(floor, .1 - U), floor_inn=vmax(floor, U + .1), notch=notch)


def skin_pt(u, z):
    """Point of the skin above (u, z) on a line along D_."""
    t = np.radians(ZT.SEAM_AT + u / RR); r = np.linspace(20, 42, 2201); q = np.c_[ZT.C[0] + r * np.cos(t), ZT.C[1] + r * np.sin(t), np.full(len(r), z)]
    v = kit.ev(SK, q); return q[int(np.argmax(v > 0))]


def split_peg(p, r, slit, h, root, boss, tip):
    at = boss + h + .06
    g = cyl(p, D_, .45, tip - .3, r) + cyl(p, D_, tip - .3, tip, r, r - .3) + ((cyl(p, D_, at - h, at, r, r + h) + cyl(p, D_, at, at + .4, r + h, r)) ^ pegs.lobes(p, D_, ZZ))
    return g - box((-slit / 2, -5, root), (slit / 2, 5, 40)).transform(np.c_[pegs.axes(D_, ZZ).T, p])


def thigh(pitch=PITCH):
    M = grid(fields(), pitch, (-9, -42, 22), (13, -20, 62)); sp = main(M["spear"])
    out, inn = (leg("thigh_shell_outer") - M["cut"]) + M["floor_out"], (leg("thigh_shell_inner") - M["cut"]) + M["floor_inn"]
    inn = inn - add(*[M["floor_out"].translate((D_ * s - np.array([s * .6, 0, 0])).tolist()) for s in (.08, .16, .24)])      # tongue keeps 0.2 from the new floor
    for n, (u, z, into, r, slit, h, root, boss, tip) in PEG.items():
        p = skin_pt(u, z); b = cyl(p, D_, 1.5, boss, r + .9); hole = cyl(p, D_, -1, 9, r + .05)
        if n == "low":                                       # through the joint into the tongue of the inner shell: round notch in both floors
            out = out - cyl(p, D_, -1, 2.3, r + .2) - cyl(p, D_, 2.6, 9, r + 1.2); inn = inn + cyl(p, D_, 2.9, boss, r + .9) - hole
        elif into.endswith("outer"):                         # way of the boss when the outer shell comes from the side
            inn = inn - add(*[cyl(p + WAY_OUT * s, D_, 1.92, 9, r + 1.2) for s in np.arange(0, 6, .4)]); out = out + b - hole
        else: inn = inn + b - hole
        sp = sp + split_peg(p, r, slit, h, root, boss, tip)
    out, inn = out - M["notch"], inn - M["notch"]
    return {n: g.simplify(.004).transform(F[:3]) for n, g in dict(thigh_spear=sp, thigh_shell_outer=out, thigh_shell_inner=inn).items()}


def spear_pegs():
    """Split pegs in world coordinates, same form as ../../shin-halves/final/parts.json (for pegs.flex)."""
    o, w = [], lambda v: (F[:3, :3] @ v).round(6).tolist()
    for n, (u, z, into, r, slit, h, root, boss, tip) in PEG.items():
        L, b = boss + h + .06 - root, pegs.deflection(r, h)
        o.append(dict(hook=f"split peg thigh_spear {n}", part="thigh_spear", holes=[into], p=(F[:3, :3] @ skin_pt(u, z) + F[:3, 3]).round(4).tolist(), d=w(D_), side=w(ZZ), root=root, L=round(L, 3), end=round(tip + .1, 3), reach=round(r + h + .15, 3), bend=round(b, 4), catch=h, strain=round(pegs.strain(r, slit, b, L), 2)))
    return o


# ------------------------------------------------------------------ plug of the stand socket and its seat in the rear plate, world mm
PROUD = 0.40; DEEP = T_ - PROUD                              # plug above / below the skin of the plate
SIDE = [(258.3, 11.0), (254, 9.1), (250, 7.6), (246, 6.15), (240.2, 4.1)]      # half width of the plug at height z, parallel to the V of the plate
TOP = [(-4.5, 256.75), (0, 256.4), (4.5, 256.75)]            # upper edge sags like the neckline of the plate; the hole ends at 255.1


def skin():
    """Rear face of plate + old plug, y(x, z), from rays; smooth fit so that the old joint leaves no trace."""
    m = trimesh.util.concatenate([tm(world("rear_plate")), tm(world("stand_plug"))]); x, z = np.arange(-17, 17.1, .5), np.arange(236, 266.1, .5)
    i, j = np.meshgrid(x, z, indexing="ij"); O = np.c_[i.ravel(), np.full(i.size, -60.), j.ravel()]
    loc, k, _ = m.ray.intersects_location(O, np.tile([0, 1., 0], (len(O), 1)), multiple_hits=False); D = np.full(i.size, np.nan); D[k] = loc[:, 1]; D = D.reshape(i.shape)
    hw = np.interp(z, [236, 244, 250, 256, 260, 266], [5.3, 7.7, 9.9, 12.7, 15.3, 21.6]) - 1.2; D[np.abs(i) > hw] = np.nan          # rounded rim left out
    joint = (np.abs(np.abs(i) - 5.1) < .8) & (np.abs(j - 250) < 6) | (np.abs(np.abs(j - 250) - 5.1) < .8) & (np.abs(i) < 6); D[joint] = np.nan
    g = np.isfinite(D); u, v = i / 17, (j - 251) / 15; B = np.stack([u ** a * v ** b for a in (0, 2, 4) for b in range(6)], -1); c = np.linalg.lstsq(B[g], D[g], rcond=None)[0]; Q = B @ c
    from scipy.ndimage import gaussian_filter as gf
    return x, z, Q + gf(np.where(g, D - Q, 0.), 1.2) / np.maximum(gf(g.astype(float), 1.2), 1e-3)


def hip(pitch=PITCH):
    """-> stand_plug, rear_plate (without its arm), points of the seat for the paint"""
    from scipy.interpolate import RegularGridInterpolator
    from shapely.geometry import Polygon
    x, z, Q = skin(); g = np.sqrt(1 + np.gradient(Q, .5, axis=0) ** 2 + np.gradient(Q, .5, axis=1) ** 2); A, G = (geo.lookup2(X, Z, geo.Tab((x[0], z[0]), (.5, .5), q)) for q in (Q, g)); sk = (A - Y) / G
    p = np.array(SIDE)[:, ::-1]; q = Polygon(np.r_[p, (p * [-1, 1])[::-1], TOP]).buffer(-1.3).buffer(1.3, 24); s = geo.lookup2(X, Z, kit.poly_table([np.array(q.exterior.coords)[:-1]], h=.1, margin=10, smooth=0))
    face = smax(smax(sk - PROUD, s, .75), -(sk + DEEP), .25)
    face = smax(face, -vmax(abs(X) - 2.6, abs(Z - 243.0) - .45, -(sk - PROUD + .35)), .15)                          # hold for a finger nail
    cut = vmax(smin(-sk + .04, s - GAP, .8), -(sk + DEEP + AIR), s - 3.0)
    M = grid(dict(face=face, cut=cut), pitch, (-14, -36, 237), (14, -28, 262)); plate, plug = world("rear_plate"), world("stand_plug")
    skirt = plug ^ box((-6, -30.4, 240), (6, -15, 260)); rim = box((-4.95, -33, 245.05), (4.95, -29.6, 254.95))      # skirt up to the plate, solid: the ring of the proposal left a closed hollow full of wet resin
    new = add(M["face"], skirt, rim ^ add(M["face"], *[M["face"].translate((0, t, 0)) for t in np.arange(.2, 2.4, .2)])) - box((-20, -40, 240), (20, -33.0, 262))
    new = new + box((-2.2, -27.4, 246.0), (2.2, -22.6, 246.6))      # behind the dimple of the catch the old skirt had only about 0.5 mm
    c = trimesh.sample.sample_surface(tm(M["cut"]), 200000, seed=1)[0]; f = RegularGridInterpolator((x, z), Q, bounds_error=False, fill_value=99)
    return main(new), main(plate - M["cut"]), c[c[:, 1] > f(c[:, [0, 2]]) + .3]


# spring arm of the rear plate: from its neckline forward over the block between the roll servos (top z 273.5, front edge y -9.8); the tooth drops in front of that edge
ARM = dict(half=4.0, z=(273.65, 274.45), root=-22.1, tooth=(-9.62, -9.70), low=272.95, bend=.60)


def arm(lift=0.):
    """lift = mm the tooth is raised (test only), bent like a cantilever from its root"""
    (a, b), (t, u) = ARM["z"], ARM["tooth"]; w = 2 * ARM["half"]
    P = [(-23.9, b), (-23.9, 271.9), (-23.3, 271.9), (ARM["root"], 273.0), (ARM["root"] + .35, a), (t, a), (u, ARM["low"]), (-8.9, ARM["low"]), (-7.9, 273.9), (-7.9, b)]
    g = mf.CrossSection([P]).extrude(w).transform(np.c_[[[0, 0, 1.], [1, 0, 0], [0, 1, 0]], [-ARM["half"], 0, 0]])
    if lift:
        L = t - ARM["root"]
        def f(v):
            v = np.array(v, float); s = np.clip((v[:, 1] - ARM["root"]) / L, 0, None); v[:, 2] += lift * np.where(s < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1)); return v
        g = g.refine_to_length(.5).warp_batch(f)
    return g


def rear_plate_bent(plate):
    """the finished plate with its tooth lifted over the block"""
    zone = box((-ARM["half"] - .1, ARM["root"], 270), (ARM["half"] + .1, -7, 277)); return (plate - zone) + (arm(ARM["bend"]) ^ box((-9, ARM["root"] - .01, 270), (9, -7, 277)))


# ------------------------------------------------------------------ bend and strain on the saved files
def span(g, lo, hi, axis):
    q = g ^ box(lo, hi); b = q.bounding_box(); return (None, None) if q.is_empty() else (b[axis], b[axis + 3])


def snaps(G):
    """Straight-beam strain 1.5 t d / L^2 from sizes measured in the files."""
    pel, plug, plate, o = world("pelvis_frame"), G["stand_plug"], G["rear_plate"], []
    a, b = span(pel, (-.5, -20.1, 243), (.5, -19.9, 247), 2); top = span(pel, (-.5, -25.2, 243), (.5, -24.8, 247), 2)[1]; free = main(box((2.2, -27.4, 244), (2.3, -5, 244.5)) - pel).bounding_box()[4]
    for n, low in (("stand_plug", span(plug, (-.5, -21.8, 240), (.5, -21.2, 247), 2)[0]), ("stand_tube", 245.0)):
        d, L = top - low, free + 25; o.append(dict(part="pelvis_frame", catches=n, hook="spring tongue under the stand socket", bend_mm=round(d, 2), hook_depth_mm=round(d, 2), free_length_mm=round(L, 2), thickness_mm=round(b - a, 2), strain_percent=round(150 * (b - a) * d / L ** 2, 2), releases="by pulling: the catch is a cone"))
    a, b = span(plate, (-.5, -16.1, 270), (.5, -15.9, 277), 2); low = span(plate, (-.5, -9.5, 270), (.5, -9.0, 277), 2)[0]; top = span(pel, (-.5, -10.2, 270), (.5, -9.9, 277), 2)[1]; back = span(plate, (-.5, -21, 273.0), (.5, -7, 273.3), 1)[0]
    edge = span(pel, (-.5, -15, 273.0), (.5, -5, 273.3), 1)[1]; d, L = top - low, back - ARM["root"]
    o.append(dict(part="rear_plate", catches="pelvis_frame", hook="spring arm of the rear plate", bend_mm=ARM["bend"], hook_depth_mm=round(d, 2), free_length_mm=round(L, 2), thickness_mm=round(b - a, 2), strain_percent=round(150 * (b - a) * ARM["bend"] / L ** 2, 2), play_to_the_rear_mm=round(back - edge, 2), air_over_the_block_mm=round(a - top, 2), releases="only by lifting the tooth 0.6 mm from above, abdomen off"))
    return o


# ------------------------------------------------------------------ files
REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
INFO = {  # name: colour, state, material and connection
 "thigh_shell_outer": ("white", "changed: pocket for thigh_spear", None), "thigh_shell_inner": ("white", "changed: pocket for thigh_spear, two peg holes", None),
 "rear_plate": ("white", "changed: seat for the trapezoid plug, spring arm", "resin; two 3 mm pegs with crush ribs in pelvis_frame, through both belt_liner wings; spring arm at the neckline hooks over the block of pelvis_frame"),
 "stand_plug": ("gunmetal", "changed: trapezoid cover", "resin; closes the stand socket when the robot is off the stand; square skirt in the socket, spring tongue of pelvis_frame clicks into it; trapezoid cover in a seat of rear_plate, nail groove below"),
 "thigh_spear": ("gunmetal", "new", "tough resin; three split pegs from behind: one into thigh_shell_outer, two into thigh_shell_inner; comes off before both shells, pry notch behind the tip")}


def save(pitch=PITCH):
    from scipy.spatial import cKDTree
    G = thigh(pitch); G["stand_plug"], plate, seat = hip(pitch); G["rear_plate"] = plate + arm(); STL_F.mkdir(exist_ok=True); [f.unlink() for f in STL_F.glob("*.stl")]; L = []
    old = {p["name"]: p for d in (LEG / "stl", HIP) for p in json.loads((d / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["name"] in INFO}
    for n, (colour, state, what) in INFO.items():
        D = sorted(G[n].decompose(), key=lambda g: -g.volume()); m = tm(D[0]); m = trimesh.Trimesh(np.asarray(m.vertices, np.float32), m.faces, process=False); m.merge_vertices(); m.update_faces(m.nondegenerate_faces(height=1e-7)); a = np.zeros(len(m.faces), REC); a["v"], a["n"] = m.triangles, m.face_normals
        p = {k: v for k, v in old.get(n, {}).items() if k not in ("change", "state")}; paint = {n: [colour, ""]}
        if n not in ("thigh_spear", "stand_plug"):           # paint areas of the old part, nearest triangle that looks the same way
            f = SRC[n] / f"{n}.stl"; q = trimesh.load(f, process=False); d, i = cKDTree(np.c_[q.triangles_center, 2 * q.face_normals]).query(np.c_[m.triangles_center, 2 * m.face_normals]); a["a"] = np.where(d < 2.5, np.fromfile(f, REC, offset=84)["a"][i], 0); paint = dict(p["paint"])
        if n == "rear_plate": paint["rear_plate_seat"] = ["gunmetal", ""]; a["a"][cKDTree(seat).query(m.triangles_center)[0] < .15] = len(paint) - 1
        if n == "rear_plate":                                # the arm lies on the black frame and can be seen from above behind, under the abdomen
            c = m.triangles_center; paint["rear_plate_arm"] = ["black", ""]; a["a"][(abs(c[:, 0]) < ARM["half"] + .01) & (c[:, 1] > -23.2) & (c[:, 2] > 271.8)] = len(paint) - 1
        (STL_F / f"{n}.stl").write_bytes(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes()); G[n] = k = man(trimesh.load(STL_F / f"{n}.stl", process=False)); middle = SRC.get(n) == HIP / "stl"
        L.append({**p, **dict(file=f"{n}.stl", name=n, colour=colour, zone="thigh", link="pelvis" if middle else "thigh", ref=p.get("ref", ""), bodies=len(k.decompose()), kind="shell", what=what or p["what"], volume_mm3=round(k.volume(), 1), triangles=len(m.faces), paint=paint, module="hip" if middle else "leg",
                 side="middle" if middle else "left, mirror x -> -x for the right", copies=1 if middle else 2, watertight=bool(m.is_watertight), state=state)})
        print(n, L[-1]["bodies"], L[-1]["watertight"], len(m.faces), L[-1]["volume_mm3"], "left out", [round(g.volume(), 3) for g in D[1:]], np.bincount(a["a"]), flush=True)
    s = importlib.util.spec_from_file_location("peg_length", RD / "shin-halves/final/peg_length.py"); PL = importlib.util.module_from_spec(s); s.loader.exec_module(PL)
    r = dict(frame="world mm, left leg and middle, mean concept stance; the right side is the mirror image of the left", body={n: "pelvis" if SRC.get(n) == HIP / "stl" else "thigh" for n in INFO}, new=["thigh_spear"], changed=[n for n in INFO if n != "thigh_spear"], parts=L, split_pegs=PL.measured(spear_pegs(), STL_F), snaps=snaps(G),
             way_off_spear_world=(F[:3, :3] @ -D_).round(5).tolist(), order="both thigh shells, then thigh_spear; opening the reverse")
    (FINAL / "parts.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    for q in r["split_pegs"]: print(q["hook"], "bend", q["bend"], "planned", q["L"], q["strain_design"], "% measured", q["free_length_mm"], q["strain"], "%")
    for q in r["snaps"]: print(q)


if __name__ == "__main__":
    save(float(sys.argv[1]) if len(sys.argv) > 1 else PITCH)

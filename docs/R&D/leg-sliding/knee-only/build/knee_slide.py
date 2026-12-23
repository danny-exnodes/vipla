"""Bending knee: apply(S) changes the solids of assemble.py so that the complete knee bends to 90 deg.

    front_plate   slot tray above the kneecap with an apron behind the front carbon. Slides straight down on the thigh on two steel rods; a wire from an eye
                  on the knee block pulls it (slider-crank, both ways, no spring).
    rear          no moving part: the rim of the white shells is cut back in one smooth curve, the black arch is cut to clear the calf. The frame shows there.

Everything is worked out in frame K = F_knee (X outer, Y front, Z up). Motion comes from ../motion/sim.py, so the cutters and the simulation use the same laws.
COVER = angle up to which the dark covers and the frame are cleared; WHITE = the same for the white thigh shells and the arch behind them.
What was cut away and could be closed by sliding armour later: ../OPEN-FOR-SLIDING.md."""
import json
import math
import pathlib
import sys

import manifold3d as mf
import numpy as np
import scipy.ndimage as nd

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "motion")]
import kinematics as KN  # noqa: E402
import sim  # noqa: E402
import zone_knee as ZK  # noqa: E402
from kit import F_foot, F_leg, ev  # noqa: E402
import zone_thigh as ZT  # noqa: E402
from sweep import Field, add, ap, bar, bits, block, box, cube, grid, prism, ring, section, shift, solid, swept, turned  # noqa: E402

K = np.asarray(ZK.Fk, float)
KI = np.linalg.inv(K)
U, L = np.array([-8.0, 6.0]), np.array([-8.0, -6.0])          # knee axes (y, z)
BACK, COVER, WHITE = -5.0, 100.0, 91.0
GAP = 0.30                                                   # air between moving covers

# front plate: eye on the knee block, eye on the plate, both at x = 3.5 (y, z); wire 1.0; rods 1.5 in bores 1.7
CRANK, CRANK_DEG = 16.0, 27.0
EYE = np.array([3.5, U[0] + CRANK * math.cos(math.radians(CRANK_DEG)), U[1] + CRANK * math.sin(math.radians(CRANK_DEG))])
EYE_PLATE = np.array([3.5, 11.0, 26.4])
FRONT_ROD_X, FRONT_ROD_Y, APRON_TOP, APRON_T, APRON_X, WING_TOP = (-3.4, 0.4), 12.2, 34.0, 0.9, (-15.0, 11.5), 27.0
w3 = lambda p: np.round(ap(K, p), 5).tolist()
d3 = lambda d: np.round(K[:3, :3] @ d, 6).tolist()


def sliders():
    """Entry 'sliders' of kinematics.json (world coordinates)."""
    return dict(
        front_slide=dict(kind="slider_crank", wire_body="slide_wire", direction=d3([0, 0, 1.0]), pin_on_block=w3(EYE), pin_on_slider=w3(EYE_PLATE), wire_length=round(float(np.linalg.norm(EYE - EYE_PLATE)), 3),
                         crank_radius=CRANK, guide="two steel rods 1.5 in the plate, bores 1.7 in a block of the thigh bone"))


class Bench:
    """The solids in frame K, with the motion. put() keeps the paint areas of a Solid."""
    def __init__(s, S, log):
        s.S, s.log, s.notes, s._f = S, log, [], {}
        s.g = {n: q.g.transform(KI[:3]) for n, q in S.items()}
        link = {n: KN.body(dict(link=q.link, zone=q.zone)) for n, q in S.items()}
        s.body = link
        s.mech = sim.Mechanism(dict(joints=KN.joints, rods=KN.rods, frames=dict(foot=F_foot.tolist()), sliders=sliders()))
        s._pose = {}

    def pose(s, t, **q):
        k = (round(float(t), 4), *sorted(q.items()))
        if k not in s._pose:
            s._pose[k] = {b: KI @ M @ K for b, M in s.mech.pose(knee=float(t), **q)[0].items()}
        return s._pose[k]

    def rel(s, a, b, th):
        """Matrices body b -> body a."""
        return np.array([np.linalg.inv(s.pose(t)[a]) @ s.pose(t)[b] for t in th])

    def field(s, names):
        k = tuple(sorted(names))
        ids = tuple(id(s.g[n]) for n in k)
        if s._f.get(k, (None,))[0] != ids:
            M = [s.g[n].simplify(0.02) for n in k]
            lo, hi = np.min([box(m)[0] for m in M], 0) - 1.5, np.max([box(m)[1] for m in M], 0) + 1.5
            s._f[k] = ids, Field(M, np.maximum(lo, [-34, -54, -60]), np.minimum(hi, [36, 36, 72])), [s.g[n] for n in k]     # the solids are kept, so that an id is never used twice
        return s._f[k][1]

    def cutter(s, by, target, body, gap=GAP, th=None):
        """Everything of 'target' (a solid on 'body') that comes nearer than gap to the parts 'by' during the motion."""
        th = np.arange(BACK, COVER + 0.1, 1.0) if th is None else th
        lo, hi = box(target)
        out = []
        for ob in sorted({s.body[n] for n in by} - {body}):
            f = s.field([n for n in by if s.body[n] == ob])
            out.append(solid(swept(f, s.rel(ob, body, th), lo - 0.6, hi + 0.6), gap + 0.04))
        own = [n for n in by if s.body[n] == body]           # the same body: no motion, only air
        if own:
            f = s.field(own)
            out.append(solid(swept(f, np.eye(4)[None], lo - 0.6, hi + 0.6), gap + 0.04))
        return add(out) if out else mf.Manifold()

    def put(s, n, g, keep=1):
        """New shape of a part; loose crumbs are dropped and noted."""
        d = bits(g)
        crumbs = [round(q.volume(), 1) for q in d[keep:] if q.volume() > 0.05]
        old = s.g[n].volume() if n in s.g else 0.0
        s.g[n] = add(d[:keep]) if keep > 1 else d[0]
        s.notes.append(dict(part=n, before_mm3=round(old, 1), after_mm3=round(s.g[n].volume(), 1), crumbs_mm3=crumbs))
        s.log(f"  {n:20s} {old:8.1f} -> {s.g[n].volume():8.1f} mm3" + (f"  dropped {crumbs[:6]}" if crumbs else ""))

    def area(s, n, region, name, colour, ref):
        """The part of a cover inside 'region' becomes a paint area of its own, with a clean border."""
        low = (s.g[n] ^ region).as_original()
        s.g[n] = (s.g[n] - region) + low
        s.S[n].ids[low.original_id()] = name
        s.S[n].paint[name] = (colour, ref)

    def give(s, n, by, gap=GAP, th=None, keep=1):
        s.put(n, s.g[n] - s.cutter(by, s.g[n], s.body[n], gap, th), keep)

    def new(s, n, like, colour, ref, body, what, g, frame=False):
        """New part; like = a present Solid whose class is used."""
        q = type(s.S[like]).__new__(type(s.S[like]))
        q.name, q.colour, q.zone, q.link, q.what, q.frame = n, colour, "knee", body, what, frame
        q.paint, q.ids = {n: (colour, ref)}, {}
        s.S[n], s.body[n] = q, body
        s.g[n] = g

    def drop(s, n):
        del s.S[n], s.g[n], s.body[n]

    def on(s, body, but=()):
        return [n for n in s.g if s.body[n] == body and n not in but]

    def back(s):
        for n, q in s.S.items():
            q.g = s.g[n].transform(K[:3])


# ------------------------------------------------------------------ front plate
def front(b):
    slot, bone = b.S["knee_cap_slot"], b.g["thigh_bone"]
    cover = b.field(["thigh_carbon_front", "thigh_shell_outer"])
    xs, ys, yo = np.arange(APRON_X[0], APRON_X[1] + 0.1, 0.5), np.arange(3, 24, 0.05), []
    for x in xs:                                             # the apron follows the inner side of carbon and shell, one line for its whole height
        P = np.array([[x, y, z] for z in np.arange(12.5, APRON_TOP + 0.8, 0.5) for y in ys])
        near = (cover.at(P) < 0.34).reshape(-1, len(ys))
        yo.append(min(ys[r.argmax()] for r in near if r.any()))
    yo = nd.gaussian_filter1d(nd.minimum_filter1d(np.array(yo), 5, mode="nearest"), 1.2, mode="nearest") - 0.05
    apron = section(np.r_[np.c_[xs, yo], np.c_[xs, yo - APRON_T][::-1]]).extrude(APRON_TOP - 10.5).translate([0, 0, 10.5])
    apron = apron - cube([-40, 0, WING_TOP], [-10.5, 40, 60]) - cube([4.4, 0, WING_TOP], [40, 40, 60])       # wings to both sides, hidden behind carbon and white shell while the leg is straight
    for z in np.arange(16.5, 31, 3.0):                       # ribs: shallow grooves across the visible face
        apron = apron - (section(np.r_[np.c_[xs, yo + 1], np.c_[xs, yo - 0.28][::-1]]).extrude(0.9).translate([0, 0, z]) ^ cube([APRON_X[0] + 1, 0, 0], [APRON_X[1] - 1, 40, 60]))
    (x0, x1), y = FRONT_ROD_X, FRONT_ROD_Y
    lugs = cube([x0 - 1.55, y - 1.55, APRON_TOP - 2], [x1 + 1.55, 15.3, APRON_TOP]) + cube([x0 - 1.55, y - 1.55, 8.3], [x1 + 1.55, 15.5, 10.1])
    e = EYE_PLATE
    eye = (bar([2.7, *e[1:]], [4.3, *e[1:]], 1.35) + cube([2.0, e[1], e[2] - 1.35], [4.3, 14.6, e[2] + 1.35])) ^ cube([2.0, 0, 0], [4.3, float(np.interp(3, xs, yo)) - 0.1, 50])
    rods = [bar([x, y, 8.3], [x, y, APRON_TOP], 0.75) for x in FRONT_ROD_X]
    extra = apron + lugs + eye
    hole = bar([0, *e[1:]], [9, *e[1:]], 0.55)
    g = b.g["knee_cap_slot"]
    b.new("front_plate", "knee_cap_slot", "black", "knee_cap_slot", "front_slide", "resin: slot tray with apron, slides on two rods, pulled by the wire", g)
    q = b.S["front_plate"]                                   # keeps the paint areas of the tray
    q.paint = {("front_plate" if k == "knee_cap_slot" else k): v for k, v in slot.paint.items()}
    q.ids = {i: ("front_plate" if k == "knee_cap_slot" else k) for i, k in slot.ids.items()}
    b.drop("knee_cap_slot")
    b.put("front_plate", g + extra - add(rods) - hole)
    for i, r in enumerate(rods):
        b.new(f"slide_rod_{i + 1}", "knee_block", "light", "", "front_slide", "steel rod 1.5, pressed into the lugs of front_plate", r, True)
    r, p = 0.5, [np.r_[5.2, EYE[1:]], np.r_[5.2, e[1:]]]
    wire = bar(*p, r) + add(mf.Manifold.sphere(r, 24).translate(v.tolist()) for v in p) + add(bar([end, *v[1:]], v, r) for end, v in zip((1.9, 2.4), p))
    b.new("slide_wire", "knee_block", "light", "", "slide_wire", "steel wire 1.0, both ends bent square", wire, True)
    c = EYE[1:]
    b.new("wire_stop", "knee_block", "light", "", "slide_wire", "collar 2.4 x 0.7, glued on the end of the wire inside the knee block: keeps it from sliding out", bar([1.9, *c], [2.6, *c], 1.2) - bar([0, *c], [9, *c], 0.5), True)
    lever = mf.Manifold.batch_hull([bar([2.7, *EYE[1:]], [4.3, *EYE[1:]], 1.35), cube([2.7, 0.5, 8.5], [4.3, 4.8, 9.3])]) - bar([0, *EYE[1:]], [9, *EYE[1:]], 0.55)
    b.put("knee_block", b.g["knee_block"] + lever)
    guide = cube([x0 - 1.65, y - 1.65, 11.0], [x1 + 1.65, y + 1.65, 18.5]) + mf.Manifold.batch_hull([cube([-3.6, 3.2, 11.2], [0.6, 3.6, 15]), cube([-3.6, 10.6, 11.2], [0.6, 11, 18.0])]) + cube([-2.4, 5, 11.2], [-0.6, 14.4, 14.8])
    b.put("thigh_bone", bone + guide - cube([-9, y + 1.65, 9], [5, 18, 19]) - add(bar([x, y, 5], [x, y, 40], 0.85) for x in FRONT_ROD_X))


# ------------------------------------------------------------------ rear: rim of the white shells, black arch
CALF = ["shin_shell", "cup_liner_out", "cup_liner_inn", "knee_post_frame", "knee_post_insert", "shin_bone", "ankle_servo_upper"]
DISCS = ["knee_disc_out", "knee_disc_in", "knee_hub_out", "knee_hub_in"]
SPLIT = 3.45                                                 # x of the rear seam between the white shells
RIM = np.arange(234, 313.0, 1.0)                             # azimuth on the thigh skin, deg: 270 = rear, 360 = outer side


def rim(b, th):
    """New lower rim of both white shells at the rear: one smooth curve just above everything the calf and the discs reach on the skin. Returns the heights and the cutter."""
    to_k, z = KI @ F_leg, np.arange(4, 46, 0.1)
    lo, hi = np.array([-24, -40, 2.0]), np.array([24, -8, 48.0])
    near = [swept(b.field([n for n in CALF + DISCS if b.body[n] == ob]), b.rel(ob, "thigh", th), lo, hi) for ob in ("shin", "knee_block")]
    need = np.zeros(len(RIM))
    old = np.full(len(RIM), 99.0)
    for surf, pts, use in ((ZT.INN, ZT.SHELL_IN, RIM <= 287), (ZT.OUT, ZT.SHELL_OUT, RIM >= 287)):
        c = ZT.path(pts, closed=True)
        for i in np.flatnonzero(use):
            u, rr = np.array([math.cos(math.radians(RIM[i])), math.sin(math.radians(RIM[i]))]), np.arange(8, 36, 0.05)
            Q = np.stack([np.tile(ZT.C[0] + rr * u[0], (len(z), 1)), np.tile(ZT.C[1] + rr * u[1], (len(z), 1)), np.repeat(z[:, None], len(rr), 1)], -1)
            e = ev(surf, Q.reshape(-1, 3)).reshape(len(z), -1)
            for depth in (0.0, 0.7):
                P = ap(to_k, Q[np.arange(len(z)), np.abs(e + depth).argmin(1)])
                bad = np.minimum(*[f.at(P) for f in near]) < GAP + 0.06
                if bad.any():
                    need[i] = max(need[i], z[bad].max())
            k = np.abs((c[:, 0] / (ZT.RAD * ZT.RM) - RIM[i] + 180) % 360 - 180) < 1.5
            old[i] = c[k & (c[:, 1] < 40), 1].min()
    want = np.maximum(need + 0.1, old - 0.5)
    h = nd.gaussian_filter1d(nd.maximum_filter1d(want, 3, mode="nearest"), 2.5, mode="nearest")
    h = h + nd.gaussian_filter1d(nd.maximum_filter1d(np.maximum(0, want - h), 9, mode="nearest"), 2.0, mode="nearest")
    b.log("  rear rim, deg: old height -> new", [(int(a), round(float(o), 1), round(float(v), 1)) for a, o, v in zip(RIM[::6], old[::6], h[::6])])
    a = np.radians(RIM)
    n = len(RIM)
    V = np.concatenate([np.c_[ZT.C[0] + r_ * np.cos(a), ZT.C[1] + r_ * np.sin(a), q] for r_, q in ((12, 0 * h), (12, h), (42, h), (42, 0 * h))])
    F = [t for k in range(4) for i in range(n - 1) for t in ((k * n + i, k * n + i + 1, (k + 1) % 4 * n + i + 1), (k * n + i, (k + 1) % 4 * n + i + 1, (k + 1) % 4 * n + i))]
    F += [(0, n, 2 * n), (0, 2 * n, 3 * n), (n - 1, 3 * n - 1, 2 * n - 1), (n - 1, 4 * n - 1, 3 * n - 1)]
    g = None
    for tri in (np.array(F), np.array(F)[:, ::-1]):
        m = mf.Manifold(mf.Mesh(V.astype(np.float32), tri.astype(np.uint32)))
        assert m.status() == mf.Error.NoError, m.status()
        g = m if m.volume() > 0 else g
    return g.transform((KI @ F_leg)[:3])


def rear(b):
    th = np.arange(BACK, WHITE + 0.1, 0.5)
    c = rim(b, th)
    for n in ("thigh_shell_outer", "thigh_shell_inner"):
        b.put(n, b.g[n] - c)
        b.give(n, CALF + DISCS, GAP, th)                     # what is left lies on hidden inner faces
    g, th = b.g["knee_arch"], np.arange(BACK, WHITE + 1.1, 0.5)
    g = g - b.cutter(b.on("knee_block"), g, "thigh", GAP, th) - b.cutter(CALF, g, "thigh", GAP, th) - c
    b.log("  arch pieces", [(round(q.volume(), 1), np.round(box(q), 1).tolist()) for q in bits(g)[:6]])
    b.arch = g


# ------------------------------------------------------------------ covers of knee block and shin
def middle(b):
    """Rear covers of the block sink about 1 mm towards the block; the rest gives way where it must, on hidden faces."""
    b.g["knee_barrel"] = b.g["knee_barrel"].translate([0, 1.0, 0])
    b.g["knee_drum_out"] = b.g["knee_drum_out"].translate([0, 1.1, 0])
    fat = add(b.g["knee_barrel"].translate(v) for v in ([0, .12, 0], [0, -.12, 0], [0, 0, .12], [0, 0, -.12], [.12, 0, 0], [-.12, 0, 0], [0, -.4, 0], [0, -.8, 0], [0, -1.2, 0], [0, -1.6, 0]))    # the last four: its way in
    b.put("knee_barrel_gap", b.g["knee_barrel_gap"] - fat)
    b.put("knee_barrel", b.g["knee_barrel"] - b.g["knee_block"])
    b.put("knee_drum_out", b.g["knee_drum_out"] - b.g["knee_block"] - b.g["carrier_out"])
    b.give("knee_drum_out", ["shin_bone", "thigh_bone"], GAP + 0.03)
    b.give("knee_barrel_gap", ["thigh_bone"])
    b.give("shin_bone", ["knee_barrel"])
    b.give("knee_barrel", ["shin_bone"])
    b.give("cup_liner_inn", ["knee_barrel", "knee_barrel_gap", "knee_hub_in", "knee_skirt", "knee_drum_in"])
    b.give("knee_post_frame", ["knee_barrel"], GAP + 0.03)
    b.give("knee_post_frame", ["knee_drum_out", "knee_barrel_gap", "knee_block", "knee_hub_out", "thigh_bone"])
    b.give("knee_post_insert", ["knee_barrel", "knee_barrel_gap", "thigh_bone"])
    b.give("cup_liner_out", ["knee_hub_out", "carrier_out", "knee_disc_out"])


def thick(g, wall=0.6, h=0.2):
    """The region of a solid where it is at least 'wall' thick, a little larger than the solid there: cutting with it takes knife edges off."""
    lo, hi = box(g)
    f = Field([g], lo - 1.5, hi + 1.5, h)
    return solid(grid(f.lo, h, nd.distance_transform_edt(f.D > 0.04 - wall / 2) * h - wall / 2 - 0.2))


def sides(b):
    """The old arch, split at the rear seam of the white shells: each half is glued into its shell and comes off with it."""
    big = [bits(b.arch ^ cube([x0, -60, -60], [x1, 60, 60]))[0] for x0, x1 in ((-60, SPLIT - 0.15), (SPLIT + 0.15, 60))]
    for n, q in zip(("arch_side_in", "arch_side_out"), big):
        q = bits(q ^ thick(q))[0]
        b.new(n, "knee_arch", "black", "knee_arch", "thigh", "resin: side of the old arch, glued to the white shell", q)
        s = "thigh_shell_inner" if n == "arch_side_in" else "thigh_shell_outer"
        c = b.field([s])
        lo, hi = box(q)
        gap = swept(c, np.eye(4)[None], lo - 1, hi + 1, 0.2)
        own = swept(b.field([n]), np.eye(4)[None], lo - 1, hi + 1, 0.2)
        glue = solid(grid(gap.lo, gap.h, np.maximum(np.maximum(0.06 - gap.D, gap.D - 0.6), own.D - 0.55)))                 # closes the slit between the two down to a glue line
        glue = glue - b.cutter(b.on("knee_block") + b.on("shin"), glue, "thigh")
        for o in b.on("thigh", (n,)):
            glue = glue - b.g[o]
        v = q.volume()
        b.put(n, (q + glue) ^ thick(q + glue))
        b.notes.append(dict(part=n, glue_pads_mm3=round(b.g[n].volume() - v, 1)))
    b.drop("knee_arch")


def apply(S, log=print):
    """Changes the solids in place; returns what kinematics.py needs and a record of all cuts."""
    b = Bench(S, log)
    b.put("thigh_bone", b.g["thigh_bone"] - prism([(-11.3, 14), (-60, 14), (-60, 28.2), (-16.4, 28.2)], -10, 10))          # the two arms that carried only the arch
    front(b)
    middle(b)
    rear(b)
    sides(b)
    # front: room for bending and for 5 deg past straight
    b.give("front_plate", ["thigh_carbon_front", "thigh_shell_outer"], 0.31)
    b.g["_wire"], b.body["_wire"] = b.g["slide_wire"] ^ cube([4.62, -60, -60], [9, 60, 60]), "slide_wire"      # the wire outside its eye swings in a slot of the apron
    b.give("front_plate", ["_wire"], 0.28)
    del b.g["_wire"], b.body["_wire"]
    w = b.g["slide_wire"].simplify(0.01)                     # way in: the wire enters both eyes from the outer side
    b.put("front_plate", b.g["front_plate"] - add(mf.Manifold.batch_hull([q.translate([v, y, z]) for v in (0, 2.6)]) for q in (w ^ cube([4.62, -60, EYE_PLATE[2] - 7], [9, 60, 60]),) for y, z in ((.15, 0), (-.15, 0), (0, .15), (0, -.15))))
    b.give("front_plate", ["knee_cap", "knee_skirt", "knee_hub_in", "knee_hub_out", "knee_block", "thigh_bone", "knee_link", "arch_side_in", "arch_side_out"], 0.32)
    b.give("thigh_carbon_front", ["knee_block", "knee_cap"])
    b.give("knee_hub_in", ["front_plate"])
    b.give("knee_skirt", ["shin_shell", "cup_liner_inn", "screw_clamp_1"], GAP, np.arange(BACK, 0.1, 0.5))
    b.give("knee_skirt", ["shin_shell"], GAP + 0.03, np.arange(0, 22.1, 1.0))
    b.give("cup_liner_out", ["arch_side_out", "arch_side_in", "thigh_bone"])
    b.give("cup_liner_inn", ["arch_side_out", "arch_side_in", "thigh_bone"])
    b.area("knee_barrel_gap", cube([-40, -60, -40], [40, 40, -4.0]), "knee_barrel_gap_edge", "gunmetal", "knee_post_frame")       # takes over the top line of the calf post, whose lip gave way to the barrel
    b.back()
    return dict(sliders=sliders(), notes=b.notes, white_deg=WHITE, cover_deg=COVER)


if __name__ == "__main__":
    print(json.dumps(sliders(), indent=1))

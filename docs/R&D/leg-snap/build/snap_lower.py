"""Shin, ankle and foot with connections that only plug and snap: apply(S) changes the finished solids of assemble.py (after ankle_slide.py). Joint table: ../CONNECTIONS.md.

Rules: loads go through walls, shoulders and steel pins; hooks only keep parts closed; a part is trapped by the next one, the last one snaps.
All shapes are exact solids in the local frames of frame_lower.py (mm). Bending strain of a hook: 1.5 t d / L^2 (t thickness, d deflection, L free length)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import manifold3d as mf  # noqa: E402
import numpy as np  # noqa: E402

import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
import pegs  # noqa: E402
from kit import F_ankle, F_foot, F_leg, loc, pt  # noqa: E402

E3 = np.eye(3)
UP, LO, XC = FL.UP, FL.LO, FL.XC
GONE = ["screw_ear", *(f"screw_clamp_{i}" for i in range(1, 7)), "screw_horn_upper", "screw_horn_lower", *(f"set_{a}_{i}" for a in ("screw", "plug") for i in range(1, 5)),
        "screw_cup_out", "screw_cup_in", "screw_hub_out", "screw_hub_in", "screw_sole_1", "screw_sole_2", "screw_sole_3", *(f"screw_hip_{i}" for i in range(1, 5))]
PRESS = {("ankle_pin_roll", "foot_riser"): "steel pin pressed into the riser", ("ankle_ball_pin_upper", "ankle_horn_upper"): "ball pin pressed into the arm", ("ankle_ball_pin_lower", "ankle_horn_lower"): "ball pin pressed into the arm",
         ("ball_stud_up", "foot_riser"): "ball pin pressed into the lever", ("ball_stud_lo", "foot_riser"): "ball pin pressed into the lever"}
FLEX = {}                                                    # part: what gives way while its hooks bend (world solids); build_order.py takes it off for the way in and out
STRAIN = {}                                                  # hook: (t, deflection, free length, strain %)
SPLIT = []                                                   # split pegs in world coordinates: dict(hook, part, hole, p, d, side, root, L, end, reach, bend); for the bent state and snap_peg_check.py


# ------------------------------------------------------------------ shapes, local coordinates
def union(*g):
    return mf.Manifold.batch_boolean(list(g), mf.OpType.Add)


def _basis(d):
    u, _, d = FL.basis(d)
    return u, np.cross(d, u), d


def cone(p, d, t0, t1, r0, r1, n=48):
    u, v, d = _basis(d)
    return mf.Manifold.cylinder(float(t1 - t0), float(r0), float(r1), n).transform(np.c_[u, v, d, np.asarray(p, float) + t0 * d])


def cyl(p, d, t0, t1, r, n=48):
    return cone(p, d, t0, t1, r, r, n)


def hexa(p, d, t0, t1, af, up=(0, 0, 1)):
    """Hexagonal bar, two corners in the direction 'up' (hexa() of frame_lower.py: up = d x z, with turn = 30: up = z)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    v = np.asarray(up, float) - (np.asarray(up, float) @ d) * d
    v /= np.linalg.norm(v)
    a = np.radians(30 + 60 * np.arange(6))
    q = mf.CrossSection([(np.c_[np.cos(a), np.sin(a)] * af / 3 ** 0.5).tolist()])
    return q.extrude(float(t1 - t0)).transform(np.c_[np.cross(v, d), v, d, np.asarray(p, float) + t0 * d])


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())


def bar(p, d, side, t0, t1, w, h0, h1):
    """Block along d: width w across, from h0 to h1 along 'side' (square to d)."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    s = np.asarray(side, float) - (np.asarray(side, float) @ d) * d
    s /= np.linalg.norm(s)
    c = np.cross(d, s)
    return box((t0, -w / 2, h0), (t1, w / 2, h1)).transform(np.c_[d, c, s, np.asarray(p, float)])


def hull(*q):
    return mf.Manifold.hull_points(np.concatenate([np.asarray(k, float) for k in q]).tolist())


def corners(lo, hi):
    return np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def ring(p, d, t, r, h, w):
    """Snap ring: from r up to r + h at t and back within +-w."""
    return cone(p, d, t - w, t, r, r + h) + cone(p, d, t, t + w, r + h, r)


def tube(p, d, a, b, r0, r1):
    return cyl(p, d, a, b, r1) - cyl(p, d, a - 1, b + 1, r0)


def hook(name, t, d, L):
    STRAIN[name] = (round(t, 2), round(d, 2), round(L, 2), round(150 * t * d / L ** 2, 2))


def peg_hook(name, F, part, holes, p, d, side, r, slit, h, root, at, end, hexagon=False):
    """Notes a split peg: bending until its lobes pass the hole, strain, place in the world (F = its frame)."""
    F, L = np.asarray(F, float), at - root
    bend = pegs.deflection(r, h, hexagon)
    STRAIN[name] = (round(r - slit / 2, 2), round(bend, 2), round(L, 2), round(pegs.strain(r, slit, bend, L, hexagon), 2))
    assert 2 * bend * (1 + 1.5 * (end - at) / L) < slit, name            # the tips do not meet before the lobes are through
    SPLIT.append(dict(hook=name, part=part, holes=holes, p=pt(F, p).ravel().tolist(), d=(F[:3, :3] @ np.asarray(d, float)).tolist(), side=(F[:3, :3] @ np.asarray(side, float)).tolist(), root=float(root), L=float(L), end=float(end + 0.1), reach=r + h + 0.15, bend=bend))


def split_peg(p, d, t0, t1, r, slit, at, h, root, side, w=0.45):
    """Round peg slit from the tip back to 'root', two snap lobes at 'at'. Returns the peg; socket() is its hole."""
    g = cyl(p, d, t0, t1 - 0.3, r) + cone(p, d, t1 - 0.3, t1, r, r - 0.3) + (ring(p, d, at, r, h, w) ^ pegs.lobes(p, d, side))
    return g - bar(p, d, side, root, t1 + 1, slit, -9, 9)


def socket(p, d, t0, t1, r, at, h, w=0.45, air=0.05):
    return cyl(p, d, t0, t1, r + air) + ring(p, d, at, r + air, h, w + 0.05)


# ------------------------------------------------------------------ rods: steel wire 1.2 with two square ends, cups that clip on from the side
R_WIRE, R_NECK, LEG_AT, LEG, NECK_END, BEND, MOUTH = 0.6, 1.4, 4.4, 1.6, 6.6, 0.8, 0.55


def rod_frame(s):
    """[(ball centre, direction to the other ball, direction of the stud, direction of the square end)] of both ends, F_leg."""
    a, b = (np.asarray(v, float).ravel() for v in FL.rod_ends(s))
    u = (b - a) / np.linalg.norm(b - a)
    o = []
    for p, d, k in ((a, s.M[:3, 2], u), (b, (np.linalg.inv(F_leg) @ F_foot)[:3, 0] * (-1 if s.name == "up" else 1), -u)):
        t = (d @ k) * k - d                                  # the square end points away from the stud: nothing sticks out towards crank and lever
        o.append((p, k, np.asarray(d, float), t / np.linalg.norm(t)))
    return o


def _tube(pts, r, n=24):
    k = mf.Manifold.sphere(r, n)
    return union(*(mf.Manifold.batch_hull([k.translate(a.tolist()), k.translate(b.tolist())]) for a, b in zip(pts[:-1], pts[1:])))


def _end(p, k, t, far):
    """Centre line of one square end, from the tip of the leg to the straight part."""
    c = p + (LEG_AT + BEND) * k + BEND * t
    return [p + LEG_AT * k + (LEG - R_WIRE) * t, *(c - BEND * (np.cos(a) * k + np.sin(a) * t) for a in np.linspace(0, np.pi / 2, 7)), p + far * k]


def wire(s):
    (p, k, _, t), (q, m, _, w) = rod_frame(s)
    return _tube([*_end(p, k, t, 9), *_end(q, m, w, 9)[::-1]], R_WIRE - 0.0)


def cup(p, k, d, t):
    """Snap cup with the neck that holds the square end: the leg stands in a cross hole (pull and push), the C-shaped neck clips round the wire."""
    w = -FL.W_EYE / 2                                        # back rim chamfered 0.3: it passes the ankle column
    e = cyl(p, d, w + 0.3, MOUTH, FL.R_EYE) + cone(p, d, w, w + 0.3, FL.R_EYE - 0.3, FL.R_EYE) + cyl(p, k, 1.5, NECK_END, R_NECK)
    e = e - mf.Manifold.sphere(FL.D_BALL / 2 + 0.05, 48).translate(p.tolist())
    e = e - cyl(p, d, 0, 9, 1.45) - cyl(p, d, -9, 0, 1.0)
    e = e - _tube(_end(p, k, t, 12), R_WIRE + 0.03)
    a = LEG_AT - R_WIRE - 0.03                               # way in from the side opposite to the leg
    e = e - bar(p, k, -t, a, a + 2.1, 2 * R_WIRE + 0.06, 0, 4) - bar(p, k, -t, a, NECK_END + 1, 1.05, 0, 4)
    way = _tube(_end(p, k, t, 5.6), R_WIRE + 0.03)
    e = e - union(*(way.translate((-h * t).tolist()) for h in (0.2, 0.4, 0.6, 0.8, 1.0)))        # the bend on its way in
    return sorted(e.decompose(), key=lambda q: -q.volume())[0]


# spline of the SCS0009. Known: 20 teeth, 3.95 outside. ASSUMED until a servo is measured: depth, widths and clearance; choose the clearance with spline_test.py
SPLINE_TEETH, SPLINE_D = 20, 3.95
SPLINE_DEPTH, SPLINE_TIP, SPLINE_ROOT = 0.25, 0.14, 0.42     # tooth of the shaft: radial height, width at its tip and at its foot, mm
SPLINE_CLEAR = 0.03                                          # air between the flanks, square to them, mm per side


def spline(clear=0.0, at=0.0):
    """Cross-section of the shaft of the servo, all faces moved outwards by 'clear' (= bore of the crank). at = direction of the first tooth, deg."""
    a, b = SPLINE_D / 2, SPLINE_D / 2 - SPLINE_DEPTH
    q = []
    for k in range(SPLINE_TEETH):
        m = np.radians(at) + 2 * np.pi * k / SPLINE_TEETH
        for r, w in ((b, -SPLINE_ROOT), (a, -SPLINE_TIP), (a, SPLINE_TIP), (b, SPLINE_ROOT)):
            q.append((r * np.cos(m + w / 2 / r), r * np.sin(m + w / 2 / r)))
    c = mf.CrossSection([q])
    return c.offset(clear, mf.JoinType.Miter, 2.0) if clear else c


def arm(s):
    """Printed crank: 20-tooth bore on the spline (first tooth in the direction of the arm), round boss for the ball pin. Same room as the metal horn of leg-v3."""
    c = FL.SV["shaft"]
    x, y = s.tip
    z0, z1 = FL.ARM
    flat = mf.CrossSection.batch_hull([mf.CrossSection.circle(3.3, 48).translate([0, c]), mf.CrossSection.circle(1.8, 36).translate([x, y])]).extrude(z1 - z0).translate([0, 0, z0])
    g = flat + cyl((0, c, 0), E3[2], z0, HUB_TOP, 3.5) + cyl((x, y, 0), E3[2], z0, z1 + 0.9, 1.5)
    return g - spline(SPLINE_CLEAR, np.degrees(np.arctan2(y - c, x))).extrude(40).translate([0, c, 0]) - cyl((x, y, 0), E3[2], 0, 40, R_PRESS)


def ball_pin(p, d, length):
    return mf.Manifold.sphere(FL.D_BALL / 2, 48).translate(np.asarray(p, float).tolist()) + cyl(p, d, 0, length, 0.8)


HUB_TOP, R_PRESS = 28.6, 0.775                               # top of the hub of the arm; hole for the pressed pin 1.6: 0.025 under size per side


# ------------------------------------------------------------------ white shell: two prongs on the cups through two eyes inside the shell
D_CUP = np.array([0, 0.6, 1.0]) / np.hypot(0.6, 1)           # way of the cups out, FU.Fk
EYES = {"out": np.array([19.2, -18.0, -31.2]), "in": np.array([-14.35, -20.9, -30.0])}      # middle of the eye, F_leg
EYE_L = 1.7                                                  # half length of the eye


def hooks():
    """{part: [hook, bending in mm, strain in %]}: every part with a hook that bends while it is mounted (for build_order.py)."""
    part = {"ear hook of the lower servo (2)": ["shin_bone"], "tongue of the top clamp (2)": ["servo_clamp_top"], "leg of the yoke (2)": ["servo_clamp_mid"], "collar pressed together (2 bumps)": ["ankle_core"],
            "push plug of the out cup": ["cup_plug_out"], "push plug of the in cup": ["cup_plug_in"], "prong of the out cup": ["cup_liner_out"], "prong of the in cup": ["cup_liner_inn"],
            "peg of ankle disc out": ["ankle_disc_out"], "peg of ankle disc in": ["ankle_disc_in"]}
    cups = [f"ankle_cup_{a}_{b}" for a in ("upper", "lower") for b in ("horn", "foot")]
    o = {}
    for k, (_, d, _, e) in STRAIN.items():
        to = part.get(k) or (cups if "cup (4)" in k or "wire (4)" in k else ["sole_outsole"] if "outsole" in k else [k.split()[2]])
        for n in to:
            o.setdefault(n, []).append(dict(hook=k, bend_mm=d, strain_percent=e))
    assert set(o) == set(FLEX), set(o) ^ set(FLEX)
    return o


def apply(S, log=print):
    A = lambda n: S[n]
    gl, gu, ga, gf, gk = (lambda g, F=F: g.transform(np.asarray(F, float)[:3]) for F in (F_leg, UP.F, F_ankle, F_foot, FU.Fk))
    go = lambda g: g.transform(np.asarray(LO.F, float)[:3])

    def add(n, g, label=None):
        S[n].join(None, label, g)

    def new(n, g, colour, zone, link, what, frame=True):
        s = S["ankle_pin_pitch"].__class__.__new__(S["ankle_pin_pitch"].__class__)
        g = g.as_original()
        s.name, s.colour, s.zone, s.link, s.what, s.frame, s.g = n, colour, zone, link, what, frame, g
        s.paint, s.ids = {n: (colour, "")}, {g.original_id(): n}
        S[n] = s

    def remake(n, g, what, **kw):
        o = S[n]
        new(n, g, kw.get("colour", o.colour), o.zone, o.link, what, o.frame)
        S[n].paint = {n: (S[n].colour, o.paint[n][1])}

    def flex(n, g):
        FLEX.setdefault(n, []).append(g)

    FLEX.clear()
    SPLIT.clear()
    for n in GONE:
        S.pop(n)

    # ---- 1 lower servo: peg in the ear hole, two hooks over the ear
    h, top = FL.SV["hole"], FL.SV["ear"]
    y0, y1 = -16.0, -13.0
    sb = A("shin_bone")
    add("shin_bone", go(cyl((0, -h, 0), E3[2], 8, 16.7, 1.2) + cyl((0, -h, 0), E3[2], 8, 18.0, 0.9)))
    for k in (1, -1):
        sb.cut(go(box((min(k * 5.55, k * 9), y0 - 0.3, 8), (max(k * 5.55, k * 9), y1 + 0.3, 24))))
        x = lambda a, b: (min(k * a, k * b), max(k * a, k * b))
        q, t = x(5.9, 7.1), x(5.0, 7.1)
        beam = box((q[0], y0, 7.6), (q[1], y1, 19.9))
        nose = hull(corners((t[0], y0, top[1] + 0.1), (t[1], y1, top[1] + 0.5)), corners((q[0], y0, 19.8), (q[1], y1, 19.9)))
        add("shin_bone", go(beam + nose))
        n = x(4.9, 5.9)
        flex("shin_bone", go(box((n[0], y0 - 0.1, top[1]), (n[1], y1 + 0.1, 20.2))))
    hook("ear hook of the lower servo (2)", 1.2, 0.5, top[1] - 8)

    # ---- 2 clamp at the top of the upper servo: a clip, its two tongues snap into the plates; a bridle stands in front of the upper crank
    c = A("servo_clamp_top")
    p = FL.CLAMP_SCREWS[0][0]
    c.g = c.g + gl(box((-4.6, -5.4, -23.2), (6.9, -2.4, -20.6)))                                         # old bores filled
    s0 = FL.SV["shaft"]
    add("servo_clamp_top", gu(box((-2.6, s0 - 3.4, HUB_TOP + 0.15), (2.6, s0 + 4.6, HUB_TOP + 2.0))))
    for k, xf in ((1, 7.25), (-1, -4.95)):
        x = lambda a, b: (min(xf - k * a, xf - k * b), max(xf - k * a, xf - k * b))
        a, b = x(0.85, 1.5)
        c.cut(gl(box((a, -9.2, -26), (b, 0, -18))))
        q = np.array([xf - k * 0.4, p[1], p[2]])
        add("servo_clamp_top", gl(cyl(q, (k, 0, 0), 0, 0.55, 1.0) + cone(q, (k, 0, 0), 0.55, 1.0, 1.0, 0.55)))
        flex("servo_clamp_top", gl(cyl(q, (k, 0, 0), 0.38, 1.2, 1.3)))
    hook("tongue of the top clamp (2)", 0.85, 0.45, 9.2 + p[1])

    # ---- 3 yoke: its two legs snap into the plates; finger in front of the lower crank
    m = A("servo_clamp_mid")
    for (q, d, w) in FL.CLAMP_SCREWS:
        if w != "mid":
            continue
        add("shin_bone", gl(cyl(q, d, 2.3, 4.2, 1.0)))
        m.cut(gl(cyl(q, d, -3, 0.0, 2.2)))
        add("servo_clamp_mid", gl(cyl(q, d, 0.1, 2.1, 1.3)))
    zc = -40.6
    for k, face in ((1, 9.79), (-1, -7.49)):                 # inner faces of the legs; plates begin at 9.75 / -7.45
        n = hull(corners((min(face, face + k * 0.4), -19.4, zc - 1.9), (max(face, face + k * 0.4), -17.2, zc + 1.9)), corners((min(face - k * 0.55, face), -18.3, zc - 1.7), (max(face - k * 0.55, face), -17.5, zc + 1.7)))
        add("servo_clamp_mid", gl(n))
        x = sorted((face - k * 0.005, face - k * 0.8))
        flex("servo_clamp_mid", gl(box((x[0], -19.6, zc - 2), (x[1], -17.0, zc + 2))))
        x = sorted((face + k * 0.1, face - k * 0.7))
        sb.cut(gl(box((x[0], -19.6, zc - 2.1), (x[1], -17.0, zc + 2.1))))
    hook("leg of the yoke (2)", 2.2, 0.5, 8.0)
    for i, (q, n, where) in enumerate(FL.set_screws()):      # towers stay as stops for the white shell, bores closed
        if where == "yoke":
            add("servo_clamp_mid", gl(cyl(q, -n, 5.15, 9.0, 0.75)))
    finger = go(box((-2.2, s0 - 3.0, HUB_TOP + 0.15), (3.4, s0 + 5.0, HUB_TOP + 2.2)))
    neck = go(box((-2.2, s0 + 4.0, HUB_TOP + 0.15), (3.4, 25.0, HUB_TOP + 2.2))) ^ gl(box((-9, -14, -60), (9, -5.4, -42.0)))
    add("servo_clamp_mid", finger + neck)

    # ---- 4 cranks, ball pins, rods
    for s, n in ((UP, "upper"), (LO, "lower")):
        F = np.asarray(s.F, float)[:3]
        A(f"ankle_servo_{n}").cut(tube((0, s0, 0), E3[2], FL.SV["case"] + 0.02, FL.SV["spline"] + 1, SPLINE_D / 2 - SPLINE_DEPTH, 3.0).transform(F))      # shaft drawn as its core: the teeth would turn with the crank
        b = np.array([*s.tip, FL.EYE_H])
        remake(f"ankle_horn_{n}", arm(s).transform(F), f"tough resin: crank {FL.R_CRANK} on the 20-tooth spline 3.95, teeth in the bore (depth and clearance assumed, see out/test-pieces); kept on by the {'bridle of servo_clamp_top' if n == 'upper' else 'finger of servo_clamp_mid'}, 0.15 in front of the hub")
        new(f"ankle_ball_pin_{n}", ball_pin(b, E3[2], FL.ARM[1] + 0.9 - FL.EYE_H).transform(F), "light", "shin", f"horn_ankle_{n}", "steel ball 3 with plain shank 1.6, one turned piece, pressed into the crank")
        new(f"ankle_rod_{n}", gl(wire(s)), "mesh", "shin", f"rod_ankle_{n}", "spring steel wire 1.2, both ends bent square, blackened")
        for (q, k, d, t), e in zip(rod_frame(s), ("horn", "foot")):
            flex(f"ankle_cup_{n}_{e}", gl(cyl(q, d, 0, 3, FL.D_BALL / 2 + 0.02) + bar(q, k, -t, LEG_AT - R_WIRE - 0.05, NECK_END + 1, 2 * R_WIRE + 0.08, 0, 4)))      # mouth and neck opened
            new(f"ankle_cup_{n}_{e}", gl(cup(q, k, d, t)), "mesh", "shin", f"rod_ankle_{n}", "tough resin or POM: snap cup for the ball 3.0, mouth 2.90; clips on the bent wire end from the side")
    STRAIN["mouth of a ball cup (4)"] = ("mouth 2.90, ball 3.00", 0.05, "ring", round(100 * 0.1 / 2.9, 1))
    STRAIN["neck of a cup round the wire (4)"] = ("wall 0.83, mouth 1.05, wire 1.20", 0.15, "C-ring R 1.03", 2.0)

    for n, g in FL.cover_pockets().items():                  # the necks of the cups are thicker than those of the old rods: way while the rods are snapped on
        v = S[n].g.volume()
        S[n].cut(g)
        log("snap: pocket for the necks in", n, round(v - S[n].g.volume(), 2), "mm3")

    way = {"ankle_cross": [], "foot": [], "shin": []}        # and while the ankle moves, seen from each body
    for p in np.linspace(-18.2, 18.2, 19):
        for r in np.linspace(-9.2, 9.2, 9):
            C, T = FL.ankle_pose(p, r)
            for s in (UP, LO):
                q = T[:3, :3] @ pt(F_foot, FL.FEET[s.name]).ravel() + T[:3, 3], FL.STUD[s.name] * T[:3, :3] @ F_foot[:3, 0]
                g = FL.drive_solids(s, *q, 0.37, False)
                way["shin"].append(g)
                way["ankle_cross"].append(FL.drive_solids(s, *q, 0.49, False).transform(np.linalg.inv(C)[:3]))      # wider: the cups may turn a little about the rod
                way["foot"].append(g.transform(np.linalg.inv(T)[:3]))
    way = {k: union(*v) for k, v in way.items()}
    for n, k in (("ankle_column", "ankle_cross"), ("ankle_core", "shin"), ("shin_bone", "shin"), ("servo_clamp_mid", "shin"), ("servo_clamp_top", "shin"), ("foot_riser", "foot")):
        v = S[n].g.volume()
        S[n].cut(way[k])
        log("snap: way of the rods while the ankle moves, off", n, round(v - S[n].g.volume(), 2), "mm3")

    # ---- 5 foot: ball pins pressed, riser hung on three steel pins under the base plate, closed by welt and outsole
    r = A("foot_riser")
    for n, q, d, face in (("ball_stud_up", FL.FOOT_A, -1, FL.LEVER[1]), ("ball_stud_lo", FL.FOOT_B, 1, FL.LEVER[0])):
        depth = abs(q[0] - face) + FL.BORE
        add("foot_riser", gf(cyl(q, (d, 0, 0), abs(q[0] - face) + 0.25, depth + 0.1, 1.0)))
        r.cut(gf(cyl(q, (d, 0, 0), 0, depth, R_PRESS)))
        remake(n, gf(ball_pin(q, (d, 0, 0), depth - 0.05)), "steel ball 3 with plain shank 1.6, one turned piece, pressed into the lever", colour=A(n).colour)
    base, welt, sole = A("foot_base"), A("sole_welt"), A("sole_outsole")
    for (x, y), z in zip(FL.SOLE_SCREWS, (17.6, 17.0, 17.0)):                                              # old bores
        add("foot_riser", gf(cyl((x, y, 0), E3[2], 11.7, z + 1.0 if y < 0 else 14.55, 1.0)) ^ gf(box((-6, -7, 11.6), (7.3, 14, 18.7))))
        add("sole_welt", gf(cyl((x, y, 0), E3[2], 0, 20, 1.3)) ^ _sheet(welt.g, F_foot, (x, y), 1.4, 1.9))
        add("sole_outsole", gf(cyl((x, y, 0), E3[2], 0, 20, 2.3)) ^ _sheet(sole.g, F_foot, (x, y)))
    for i, ((x, y), k) in enumerate(zip(FL.SOLE_SCREWS, SOLE_WAY)):
        a = lambda u, v: (min(y + k * u, y + k * v), max(y + k * u, y + k * v))
        add("foot_riser", gf(cyl((x, y, 0), E3[2], PIN_Z - 1.75, 12.0, 1.9)))
        r.cut(gf(cyl((x, y, PIN_Z), E3[1], -5, 5, 1.05)))
        base.cut(gf(cyl((x, y, 0), E3[2], 0, 13, 2.0)))
        u, v = a(-3.05, 8.05)
        base.cut(gf(box((x - 1.05, u, 0), (x + 1.05, v, PIN_Z)) + cyl((x, 0, PIN_Z), E3[1], u, v, 1.05)))
        new(f"sole_pin_{i + 1}", gf(cyl((x, y, PIN_Z), E3[1], -2.95, 2.95, 1.0)), "light", "foot", "foot", "plain steel pin 2 x 5.9: carries the shoe on the riser; trapped by the rib of the welt")
        u, v = a(3.1, 7.95)
        rib = gf(box((x - 0.95, u, 4.5), (x + 0.95, v, PIN_Z + 0.3)))
        add("sole_welt", rib - _below(welt.g, F_foot))
    for i, (x, y) in enumerate(PEGS):
        zb, zw = _height(base.g, F_foot, (x, y)), _height(sole.g, F_foot, (x, y), True)
        tip = zb + 3.0
        q, d = (x, y, 0), E3[2]
        welt.cut(gf(cyl(q, d, 0, zb + 3.0, 1.65)))
        base.cut(gf(socket(q, d, zb - 1, tip + 0.15, 1.5, tip - 0.75, 0.2)))
        h_ = 0.2 if tip - zw > 3.6 else 0.17                  # the two short ones get a lower catch
        add("sole_outsole", gf(split_peg(q, d, zw - 0.6, tip, 1.5, 1.2, tip - 0.75, h_, zw + 0.1, E3[1])))
        peg_hook(f"peg {i + 1} of the outsole", F_foot, "sole_outsole", ["foot_base", "sole_welt"], q, d, E3[1], 1.5, 1.2, h_, zw + 0.1, tip - 0.75, tip)

    # ---- 6 ankle axis: hubs with a flange inside the cross, plain pin, discs snap into the hubs and shut the pin in
    for k, t in ((1, "out"), (-1, "in")):
        d = np.array([k, 0, 0.0])
        o = (XC, 0, 0)
        end = abs((FL.HUB_OUT if k > 0 else FL.HUB_IN)[1]) - k * XC                                      # outer end, from XC
        A("ankle_cross").cut(ga(hexa(o, d, 3.9, 5.1, 6.3, E3[2])))
        disc = A(f"ankle_disc_{t}")
        floor = end + 0.15
        tip = 6.75
        at_ = tip + 0.85
        g = (hexa(o, d, 4.05, end, 4.96, E3[2]) ^ cyl(o, d, 4, 20, 2.78)) + hexa(o, d, 4.05, 5.02, 6.2, E3[2]) - cyl(o, d, 0, 20, 1.53) - ring(o, d, at_, 1.53, 0.2, 0.5)
        remake(f"ankle_hub_{t}", ga(g), "tough resin (or brass): hexagon 5.0 with a flange on the inner side of the cross; carries cross, column and disc")
        peg = cyl(o, d, tip + 0.3, floor + 0.2, 1.48) + cone(o, d, tip, tip + 0.3, 1.18, 1.48) + (ring(o, d, at_, 1.48, 0.2, 0.45) ^ pegs.lobes(o, d, E3[1]))
        add(f"ankle_disc_{t}", ga(peg - bar(o, d, E3[1], tip - 1, floor - 0.02, 1.0, -9, 9)))
        peg_hook(f"peg of ankle disc {t}", F_ankle, f"ankle_disc_{t}", [f"ankle_hub_{t}"], o, -d, E3[1], 1.48, 1.0, 0.2, -(floor - 0.02), -at_, -tip)
    remake("ankle_pin_pitch", ga(cyl((XC, 0, 0), (1, 0, 0), -6.7, 6.7, FL.D_PIN / 2)), "plain steel pin 3 x 13.4: shut in between the pegs of the two discs")
    A("ankle_pin_roll").what = "plain steel pin 3 x 12.1, pushed through riser and cross, held by the column"

    # ---- 7 collar in the shin shell: two bumps behind the closed dimples
    core, shell = A("ankle_core"), A("shin_shell")
    for i, (q, n, where) in enumerate(FL.set_screws()):
        deep = _wall(shell.g, q, n)
        add("shin_shell", gl(cyl(q, -n, 0.27, 0.27 + 0.6 if where == "collar" else deep, 0.9)) - _outside(q, n, gl))
        if where == "collar":
            add("ankle_core", gl(cyl(q, -n, deep + 0.5, 5.2, 0.8)))
            add("ankle_core", gl(cyl(q, -n, deep - 0.25, deep + 0.6, 0.7) + cone(q, -n, 0.98, deep - 0.25, 0.4, 0.7)))
            flex("ankle_core", gl(cyl(q, -n, 0.5, deep + 0.25, 1.0)))
        log("snap: wall of the shell at dimple", i + 1, round(deep, 2))
    STRAIN["collar pressed together (2 bumps)"] = ("closed at the top, t 2.0, R 11", 0.55, "closed ring, 1.07 D t / R^2, D = 2 x 0.55", round(107 * 1.1 * 2.0 / 121, 2))

    # ---- 8 cups: rail against turning, push plug, prong through an eye of the white shell
    I = np.linalg.inv(np.asarray(FU.Fk, float))
    for k, t, tt, y, z, yr in ((1, "out", "out", -11.0, -15.4, -7.0), (-1, "in", "inn", -14.0, -14.6, -9.2)):
        cupn, d = f"cup_liner_{tt}", np.array([-k, 0, 0.0])
        o = np.array([k * 10.38, y, z])
        A(cupn).cut(gk(cyl(o, d, -0.5, 1.4, 1.35)))
        add("shin_bone", gk(cyl(o, d, 2.2, 6.6, 1.0)))
        sb.cut(gk(socket(o, d, 1.0, 6.6, 1.3, 5.4, 0.25)))
        head = cyl(o, d, -1.22, -0.02, 1.9)
        new(f"cup_plug_{t}", gk(head + split_peg(o, d, -0.2, 6.4, 1.3, 0.7, 5.4, 0.25, 0.6, E3[1])), "black", "shin", "shin", "tough resin: split push plug, low black head on the floor of the cup well")
        peg_hook(f"push plug of the {t} cup", FU.Fk, f"cup_plug_{t}", ["shin_bone"], o, d, E3[1], 1.3, 0.7, 0.25, 0.6, 5.4, 6.4)
        q = np.array([0, yr, z - 0.2])
        add("shin_bone", gk(bar(q + [k * 8.6, 0, 0], D_CUP, d, -2.6, 2.6, 1.8, -0.42, 0.8)))
        for w in (1, -1):
            c_ = np.cross(D_CUP, d)
            add(cupn, gk(bar(q + [k * 9.2, 0, 0] + w * 1.55 * c_, D_CUP, -d, -2.6, 2.6, 1.1, -0.38, 0.4)))
        # prong and eye
        dl = np.linalg.inv(F_leg)[:3, :3] @ np.asarray(FU.Fk, float)[:3, :3] @ D_CUP
        dl /= np.linalg.norm(dl)
        e = EYES[t]
        side = np.array([k, 0, 0.0])
        probe = (A(cupn).g ^ gl(cyl(e, dl, 0, 25, 0.4))).transform(np.linalg.inv(np.asarray(F_leg, float))[:3])
        v = np.asarray(probe.to_mesh().vert_properties)[:, :3]
        t0 = float(((v - e) @ dl).min())
        log("snap: cup", t, "starts", round(t0, 2), "above the eye")
        tip = EYE_L + 1.5
        g = cyl(e, -dl, -t0 - 0.9, tip - 0.4, 1.25) + cone(e, -dl, tip - 0.4, tip, 1.25, 0.85) + (ring(e, -dl, EYE_L + 0.55, 1.25, 0.3, 0.45) ^ pegs.lobes(e, -dl, (0, 1, 0)))
        g = g + cone(e, -dl, -t0 - 0.9, -t0 + 1.2, 1.8, 1.25)
        peg_hook(f"prong of the {t} cup", F_leg, cupn, ["shin_shell"], e, -dl, (0, 1, 0), 1.25, 0.8, 0.3, -min(t0 - 0.5, 3.0), EYE_L + 0.55, tip)
        g = gl(g - bar(e, -dl, (0, 1, 0), -min(t0 - 0.5, 3.0), 20, 0.8, -9, 9))
        g = g - union(*(A(cupn).g.translate((np.asarray(F_leg)[:3, :3] @ dl * h).tolist()) for h in (0.8, 1.6, 2.4, 3.2)))       # nothing comes out in the visible well
        g = g - union(*(shell.g.translate((np.asarray(F_leg)[:3, :3] @ side * -h).tolist()) for h in (0.0, 0.3)))
        add(cupn, max(g.decompose(), key=lambda q: q.volume()))
        eye = mf.Manifold.batch_hull([cyl(e, dl, -EYE_L, EYE_L, 2.4), cyl(e + 1.0 * side, dl, -EYE_L - 0.6, EYE_L + 1.4, 2.0), cyl(e + 2.2 * side, dl, -EYE_L - 2.4, EYE_L + 2.0, 1.6)])
        eye = gl(eye - cyl(e, dl, -20, 20, 1.3) - cone(e, dl, EYE_L - 0.35, EYE_L + 0.05, 1.3, 1.7)) - _beyond(shell.g, F_leg, side)
        add("shin_shell", eye)
        shell.cut(gl(cyl(e, dl, -EYE_L - 3, EYE_L + 3, 1.3) + cyl(e, dl, -EYE_L - 2.2, -EYE_L, 1.8)))

    # ---- 9 plug studs of the foot shells, of the centre post, of hip_strut and thigh_inner_black: slit, with a catch in the socket
    for m, F, body in [(m, F_foot, "foot_base") for m in FL.mounts()] + [(m, FU.Fk, "shin_bone" if m.name == "post" else "thigh_bone") for m in FU.mounts() if m.name in ("post", "suit", "strut")]:
        W, hexa_ = (lambda g, F=F: g.transform(np.asarray(F, float)[:3])), m.kind == "hex"
        a, b = m.end - m.depth + 0.3, m.end + {"suit": 1.6, "strut": 0.6}.get(m.name, -0.4)      # tip and root of the slit, along m.d from m.root
        rr, w, h_, end = {"disc_out": (1.0, 0.9, 0.14, 0.4), "disc_in": (1.0, 0.8, 0.17, 0.7), "post": (1.5, 1.0, 0.2, 0.7), "suit": (1.5, 1.0, 0.2, 0.7), "strut": (1.0, 0.7, 0.2, 0.7)}.get(m.name, (1.5, 1.2, 0.2, 0.7) if hexa_ else (1.0, 0.7, 0.2, 0.7))
        L, rw = b - a - end, 0.35 if m.name == "disc_out" else 0.45
        at_ = b - L
        side = _basis(m.d)[0]
        g = ring(m.root, m.d, at_, rr, h_, rw) ^ pegs.lobes(m.root, m.d, side)      # hexagon: a lobe on each of the two flats that bend inwards
        base_ = S[body]
        base_.cut(W(ring(m.root, m.d, at_, rr + 0.05, h_, rw + 0.05)))
        S[m.host].cut(W(bar(m.root, m.d, side, a - 1, b, w, -4, 4)) ^ W(cyl(m.root, m.d, a - 1, b, 1.9)))
        add(m.host, W(g - bar(m.root, m.d, side, a - 1, b, w, -4, 4)))
        peg_hook(f"stud of {m.host} ({m.name})", F, m.host, [body, *m.through], m.root, -np.asarray(m.d, float), side, rr, w, h_, -b, -at_, -a, hexa_)

    # ---- 10 hip zone
    import snap_hip
    snap_hip.apply(S, add, new, peg_hook, log)

    for n, w in WHAT.items():
        S[n].what = w
    for n, s in S.items():                                   # one body each, nothing dropped silently
        P = sorted(s.g.decompose(), key=lambda q: -q.volume())
        lost = [round(q.volume(), 3) for q in P[1:] if q.volume() > 0.005]
        if lost:
            log("snap: loose pieces dropped", n, lost)
        s.g = P[0]
    for q in SPLIT:
        flex(q["part"], pegs.flex(S[q["part"]].g, *(q[k] for k in ("p", "d", "side", "root", "L", "end", "reach", "bend"))))
    for k, v in STRAIN.items():
        log("snap: strain", k, v)
    o = {}
    for n, L in FLEX.items():
        m = union(*L).to_mesh()
        o[n + "|v"], o[n + "|t"] = np.asarray(m.vert_properties)[:, :3].astype(np.float32), np.asarray(m.tri_verts)
    np.savez_compressed(pathlib.Path(__file__).resolve().parent / "out/snap-flex.npz", **o)
    return dict(strain_percent=STRAIN, hooks=hooks(), press={" x ".join(k): v for k, v in PRESS.items()}, split_pegs=SPLIT)


WHAT = {"shin_bone": "tough resin, one solid with shin_head of frame_upper.py; pockets carry the servos, two hooks close the lower one",
        "servo_clamp_top": "tough resin clip: two tongues snap into the plates of the bone; closes the upper servo and its crank",
        "servo_clamp_mid": "tough resin yoke: two legs snap over the plates of the bone; closes both servos and the lower crank",
        "ankle_servo_lower": "Feetech SCS0009, upper ear cut off flush; peg in the hole of the lower ear, two hooks over it",
        "foot_riser": "tough resin, three posts through the base plate, each held by a plain steel pin",
        "foot_base": "tough resin, carries the shells of the foot; snap sockets for shells and outsole",
        "sole_welt": "sits on: outsole; its three ribs lock the steel pins", "sole_outsole": "sits on: floor; five split pegs snap through the welt into the base plate",
        "cup_liner_out": "sits on: shin bone (rail, push plug); its prong snaps through an eye of the white shell", "cup_liner_inn": "sits on: shin bone (rail, push plug); its prong snaps through an eye of the white shell",
        "shin_shell": "sits on: the prongs of the two cups, stops of bone and yoke", "ankle_core": "sits on: shin_shell, two bumps behind the closed dimples"}
SOLE_WAY = (1, -1, -1)                                       # side to which each of these pins slides out of its post, y
PIN_Z = 9.0                                                  # height of the three steel pins under the base plate, F_foot
PEGS = [(-7.0, 19.0), (6.0, 21.0), (-6.5, 40.0), (4.5, 42.0), (0.6, -12.5)]


def _height(g, F, xy, top=False):
    """Lower (or upper) face of a solid on a vertical line, F_foot."""
    p = (g.transform(np.linalg.inv(np.asarray(F, float))[:3]) ^ cyl((*xy, 0), E3[2], -5, 30, 1.5)).bounding_box()
    return p[5] if top else p[2]


def _sheet(g, F, xy, r0=2.45, r=3.0):
    """What fills a hole of a slightly curved plate: the room between two planes laid through its upper and its lower face round the hole."""
    F = np.asarray(F, float)
    v = np.asarray((g.transform(np.linalg.inv(F)[:3]) ^ (cyl((*xy, 0), E3[2], -5, 30, r) - cyl((*xy, 0), E3[2], -5, 30, r0))).to_mesh().vert_properties)[:, :3].astype(float)
    mid, q = (v[:, 2].min() + v[:, 2].max()) / 2, []
    for w in (v[v[:, 2] < mid], v[v[:, 2] >= mid]):
        k = np.linalg.lstsq(np.c_[w[:, :2], np.ones(len(w))], w[:, 2], rcond=None)[0]
        c = np.array([(xy[0] + a, xy[1] + b) for a in (-4, 4) for b in (-4, 4)])
        q.append(np.c_[c, c @ k[:2] + k[2]])
    return hull(*q).transform(F[:3])


def _below(g, F):
    """Room under a plate (so that a rib does not come out at its lower side)."""
    q = g.transform(np.linalg.inv(np.asarray(F, float))[:3]).translate([0, 0, -0.05])
    return union(*(q.translate([0, 0, -h]) for h in (0.6, 1.2, 1.8, 2.4, 3.0, 3.6, 4.2))).transform(np.asarray(F, float)[:3])


def _wall(g, p, n):
    """Depth of the inner face under the skin point p, measured beside the old hole."""
    I = np.linalg.inv(np.asarray(F_leg, float))[:3]
    q = g.transform(I) ^ (cyl(p, -n, -1, 4, 1.5) - cyl(p, -n, -1, 4, 0.95))
    v = np.asarray(q.to_mesh().vert_properties)[:, :3]
    return float(np.percentile((p - v) @ n, 90))


def _outside(p, n, gl):
    return gl(cyl(p, n, -0.26, 5, 3))


def _beyond(g, F, side):
    """Everything outside the outer skin of a shell on one side: its solid moved outwards."""
    return union(*(g.translate((np.asarray(F, float)[:3, :3] @ side * h).tolist()) for h in (0.9, 2.0, 3.1, 4.2)))

"""Thigh and knee with connections that only plug and snap. Joint table: ../CONNECTIONS.md: apply(S) changes the solids of assemble.py after knee_slide and ankle_slide.

Every part is held by walls, shoulders and keys; hooks and press-fit pegs only keep the parts closed. All shapes are drawn in K = F_knee (X outer, Y front, Z up), mm.
    servo_lock    plate over both ears of the knee servo: goes in from the outer side, slides 2.4 up under four lips of the thigh bone, a finger drops into a notch
    horn_cap      bridge in front of the horn: 0.15 play, a pin in the centre hole of the horn; two hooks behind the rails of the thigh bone
    link_pin      stepped steel pin in one hole of the horn, held by the bridge
    carriers      blind seats for the plain, longer knee pins; one hook each into the knee block
    slide_wire    lower end bent like a Z (fed through the eye of the lever on the bench), upper end bent square: no collar
    pegs          three crush ribs on every peg of the covers: 0.05 mm interference; split pegs hold the two arch halves on the white shells
bent_state(name) gives a hooked part with its hook bent, for the assembly test. The zone of the hip joint (hip_disc, hip_lock, hip_well, hip_strut, thigh_inner_black) is made in snap_hip.py and snap_lower.py."""
import json
import math
import pathlib

import manifold3d as mf
import numpy as np

import frame_upper as FU
import knee_slide as KS
import pegs
from sweep import bar, box, cube

YS, ZS = float(FU.S[0]), float(FU.S[1])
XH = FU.X_HORN                                               # outer face of the horn (-11.1)
SLIDE = 2.4                                                  # way of the servo lock under its lips
RIB = 0.05                                                   # interference of a crush rib, per side
E_RESIN, STRAIN_OFTEN, STRAIN_RARE = 1800.0, 0.025, 0.04      # ASSUMED tough ABS-like resin: modulus MPa, allowed bending strain

PRESS = {}                                                   # pairs that overlap on purpose: {(a, b): why}; filled by apply(), read by assemble.py
PLAY = 0.15


def hull(*g):
    return mf.Manifold.batch_hull(list(g))


def poly(pts, axis, lo, hi):
    """Prism of a polygon. axis 'x': points (y, z); 'y': points (x, z); 'z': points (x, y)."""
    p = np.asarray(pts, float)
    a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    g = mf.CrossSection([p if a > 0 else p[::-1]]).extrude(hi - lo).translate([0, 0, lo])
    M = {"x": [[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], "y": [[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], "z": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]}[axis]
    return g.transform(np.array(M, float))


def strain(t, d, L):
    """Largest bending strain of a cantilever hook: thickness, deflection, free length."""
    return 1.5 * t * d / L ** 2


STRAIN = {}


# ------------------------------------------------------------------ knee servo
LIPS = [(41.0, 43.3), (55.0, 57.3)]
R_, F_ = -13.75, 5.0                                          # rear and front edge of the plate
X0, X1 = 1.55, 3.45                                          # plate on the ears (their outer face is at 1.5)
FT, FL0, FL1, BARB = 1.1, 46.4, 54.2, 5.95                    # finger: thickness, root and tip (z), y of its barb
FLEX_LOCK = 0.62


def servo_lock(bent=0.0, dz=0.0):
    g = cube([X0, R_, 36.1], [X1, F_, 66.0]) - cube([-9, -30, 30], [30, -9.5, 37.2]) - cube([-9, YS - 6.2, ZS - 5.71 - 0.2], [30, YS + 6.2, ZS + 17.29 + 0.2 + SLIDE])
    g -= cube([-9, F_ - 2.2, 63.9 - 0.4], [30, 30, 80])       # room for the tower of the outer shell
    for a, b in LIPS:                                        # through these notches the plate goes past the lips
        a, b = a + SLIDE, b + SLIDE + 0.15
        g -= cube([-9, -30, a], [30, R_ + 1.2, b]) + cube([-9, F_ - 1.35, a], [30, 30, b])
    g -= cube([-9, F_ - FT - 0.75, FL0], [30, 30, FL1 + 0.5])
    y = F_ - FT
    f = [hull(cube([X0, y - bent * s ** 2 * (3 - s) / 2, FL0 + s * (FL1 - FL0) - 0.01], [X1, y + FT - bent * s ** 2 * (3 - s) / 2, FL0 + s * (FL1 - FL0) + 0.01]),
              cube([X0, y - bent * q ** 2 * (3 - q) / 2, FL0 + q * (FL1 - FL0) - 0.01], [X1, y + FT - bent * q ** 2 * (3 - q) / 2, FL0 + q * (FL1 - FL0) + 0.01])) for s, q in zip(np.linspace(0, 1, 7)[:-1], np.linspace(0, 1, 7)[1:])]
    b = poly([(F_ - 0.4, FL1 - 1.4), (BARB, FL1 - 1.4), (BARB, FL1 - 0.9), (F_, FL1), (F_ - 0.4, FL1)], "x", X0, X1).translate([0, -bent * 0.9, 0])
    return KS.add([g, cube([X0, y, FL0 - 0.5], [X1, F_, FL0 + 0.05]), *f, b]).translate([0, 0, dz])


def bone_for_lock(g):
    """Lips and notch on the thigh bone; the old bores of the ears are closed."""
    for y, z in FU.EAR_HOLES:
        g += bar([-5.1, y, z], [-0.05, y, z], 1.0)
    for a, b in LIPS:
        for e, w in ((R_, -1), (F_, 1)):
            i, o = e - w * 1.1, e + w * 2.6
            g += hull(cube([X1 + 0.1, min(i, o), a], [5.0, max(i, o), b]), cube([X1 + 0.1, min(i + w * .3, o), a + 0.3], [5.4, max(i + w * .3, o), b - 0.3]))
    return g - cube([1.4, 4.0, FL1 - 1.5], [9, BARB + 0.2, FL1 + 0.35])


# ------------------------------------------------------------------ horn, link
XP = XH - 1.80                                               # end of the link pin
XC = XP - PLAY                                               # inner face of the bridge
ARM_T, HOOK = 1.2, 0.65
RAIL_R, RAIL_F = -18.75, 9.65                                # outer faces of the two rails
FLEX_CAP = HOOK + 0.12


def horn_cap(bent=0.0):
    plate = hull(cube([XC - 1.6, -20.2, 41.4], [XC, -14, 49.6]), cube([XC - 1.6, -14, 40.8], [XC, -9, 50.0])) + cube([XC - 1.6, -10.5, 38.3], [XC, 4.8, 50.0]) + cube([XC - 1.6, 4.7, 41.4], [XC, 11.1, 49.6])
    g = plate + bar([XC - 0.1, *FU.S], [XH - PLAY, *FU.S], 2.0) + bar([XC, *FU.S], [XH + 0.95, *FU.S], 1.1)
    for y0, y1, yp in ((-18.1, -14.2, -16.2), (5.3, 9.0, 7.2)):
        g += cube([XC - 0.1, y0, 41.8], [-5.45, y1, 49.2]) + bar([-6, yp, 45.5], [-2.7, yp, 45.5], 0.8) + bar([-6, yp, 45.5], [-3.1, yp, 45.5], 1.0)
    for face, w in ((RAIL_R, -1), (RAIL_F, 1)):
        a = face + w * 0.25
        o = a + w * ARM_T
        s = np.linspace(0, 1, 7)
        g += poly([(XC - 0.05, a - w * 0.45), (XC - 0.05, a + w * 0.2), (XC + 0.45, a + w * 0.2), (XC + 0.45, a)], "z", 42.0, 49.0)      # chamfer at the root
        L = -1.9 - XC
        d = lambda t: w * bent * t ** 2 * (3 - t) / 2
        for p, q in zip(s[:-1], s[1:]):
            g += hull(*(cube([XC + t * L - 0.01, min(a, o) + d(t), 42.0], [XC + t * L + 0.01, max(a, o) + d(t), 49.0]) for t in (p, q)))
        g += poly([(-3.0, a + w * 0.3), (-3.0, face - w * HOOK), (-2.7, face - w * HOOK), (-1.9, a), (-1.9, a + w * 0.3)], "z", 42.0, 49.0).translate([0, d(0.95), 0])
    STRAIN["horn_cap"] = strain(ARM_T, FLEX_CAP, -3.0 - XC)
    return g


def bone_for_cap(g):
    for yp in (-16.2, 7.2):
        g -= bar([-6, yp, 45.5], [-2.4, yp, 45.5], 1.05)
    for face, w in ((RAIL_R, -1), (RAIL_F, 1)):
        i, o = face - w * (HOOK + 0.15), face + w * 2
        g -= cube([-3.1, min(i, o), 41.8], [-1.5, max(i, o), 49.2])
    return g


def link_pin():
    return bar([XP, *FU.PH], [XH - 0.02, *FU.PH], 1.5) + bar([XP + 0.5, *FU.PH], [XH + 1.95, *FU.PH], 0.78)


# ------------------------------------------------------------------ knee pins, disc carriers
PIN_END, SEAT = 12.7, 12.85                                   # half length of the knee pins, bottom of their blind seats
# side: root of the hook (x), catch (x), z range
CLIP = {1: (13.2, 7.0, (-4.4, -1.6)), -1: (13.7, 7.5, (-0.95, 2.25))}
CT, CY, CH = 1.1, 0.10, 0.50                                  # hook: thickness, y of its rear face, height of the catch
FLEX_CLIP = 0.45


def clip(side, bent=0.0):
    xr, xc, (z0, z1) = CLIP[side]
    s = np.linspace(0, 1, 7)
    d = lambda t: -bent * t ** 2 * (3 - t) / 2
    L = xr - xc + 1.1
    g = KS.add(hull(*(cube([xr - t * L - 0.01, CY + d(t), z0], [xr - t * L + 0.01, CY + CT + d(t), z1]) for t in (p, q))) for p, q in zip(s[:-1], s[1:]))
    y, xf = CY + CT, 12.95 if side > 0 else 13.4             # chamfers at the root, then the catch
    g += poly([(xf, CY - 0.4), (xf, y + 0.4), (xf - 0.45, y), (xf - 0.45, CY)], "z", z0, z1)
    g += poly([(xc + 0.35, y - 0.3), (xc + 0.35, y), (xc - 0.05, y + CH), (xc - 0.35, y + CH), (xc - 1.1, y - 0.2), (xc - 1.1, y - 0.3)], "z", z0, z1).translate([0, d(0.9), 0])
    STRAIN["carrier_out" if side > 0 else "carrier_in"] = strain(CT, FLEX_CLIP, (12.9 if side > 0 else 13.35) - xc)
    return g if side > 0 else g.mirror([1, 0, 0])


def slot(side):
    _, xc, (z0, z1) = CLIP[side]
    y = CY + CT + 0.1
    g = poly([(12.0, -0.55), (12.0, y), (xc + 0.45, y), (xc + 0.05, y + CH), (xc - 1.3, y + CH), (xc - 1.3, -0.55)], "z", z0 - 0.15, z1 + 0.15)
    return g if side > 0 else g.mirror([1, 0, 0])


def carrier(g, side, bent=0.0):
    for q in (FU.U, FU.L):
        g += bar([side * 9.84, *q], [side * 15.4, *q], 2.25)
        g -= bar([side * 9.0, *q], [side * SEAT, *q], 1.53)
        for k in range(3):                                   # crush ribs: they hold the pin and centre the carrier
            w = math.radians(30 + 120 * k)
            c = q + (1.5 - RIB * 0.8 + 0.3) * np.array([math.cos(w), math.sin(w)])
            g += bar([side * 10.3, *c], [side * SEAT, *c], 0.3)
    return g + clip(side, bent)


# ------------------------------------------------------------------ front plate
CLIP_Z, CLIP_T, CLIP_H, FLEX_STOP = (4.3, 5.4, 10.12), 0.8, 0.35, 0.45      # slide_stop: base from, base to, top of the lug; arms, height of the hooks, bending


def slide_stop(lug, bent=0.0):
    """Clip under the lower lug of the front plate: a pad stands 0.1 below both rods, two arms hook over the lug. a short peg in the lug stops it to the front and rear.
    lug = (x of its inner side, x of its outer side)."""
    z0, z1, zt = CLIP_Z
    g = cube([lug[0] - 0.1 - CLIP_T, 10.5, z0], [lug[1] + 0.1 + CLIP_T, 12.4, z1]) + cube([lug[0] + 0.7, 10.7, z0], [lug[1] - 0.7, 14.6, 8.25]) + bar([-1.5, 13.6, z0 + 1], [-1.5, 13.6, 9.3], 0.65)
    for face, w in ((lug[0], -1), (lug[1], 1)):
        a = face + w * 0.1
        s, L = np.linspace(0, 1, 7), zt + 0.05 - z1
        d = lambda t: w * bent * t ** 2 * (3 - t) / 2
        for p, q in zip(s[:-1], s[1:]):
            g += hull(*(cube([min(a, a + w * CLIP_T) + d(t), 10.5, z1 + t * L - 0.01], [max(a, a + w * CLIP_T) + d(t), 11.9, z1 + t * L + 0.01]) for t in (p, q)))
        k = zt + 0.05
        g += poly([(a + w * CLIP_T, k - 0.05), (face - w * CLIP_H, k), (face - w * CLIP_H, k + 0.12), (a + w * 0.1, k + 0.21), (a + w * 0.7, k + 0.4), (a + w * CLIP_T, k + 0.4)], "y", 10.5, 11.9).translate([d(1.0), 0, 0])
    STRAIN["slide_stop"] = strain(CLIP_T, FLEX_STOP, zt + 0.05 - z1)
    return g


LUG = []                                                     # filled by apply()

W = KS.EYE_PLATE[1:] - KS.EYE[1:]
W = W / np.linalg.norm(W)                                    # direction of the wire (y, z)
Q = np.array([-W[1], W[0]])                                  # square to it: to the rear and up
XW, XT, TAIL = 5.0, 2.1, 2.3                                 # planes of the wire and of its tail; length of the tail


def wire(turn=0.0, elbow=XT):
    """slide_wire; turn = degrees about its own long direction (90 = tail points along the bore), elbow = x of the lower bend, for threading it in."""
    e, p = KS.EYE[1:], KS.EYE_PLATE[1:]
    line = [np.r_[XT, e + TAIL * Q], np.r_[XT, e], np.r_[XW, e], np.r_[XW, p], np.r_[2.8, p]]
    g = KS.add([bar(a, b, 0.5) for a, b in zip(line[:-1], line[1:])] + [mf.Manifold.sphere(0.5, 24).translate(v.tolist()) for v in line[1:-1]])
    return g.transform(wire_pose(turn, elbow)) if turn or elbow != XT else g


def wire_pose(turn, elbow):
    a = np.r_[0.0, W]
    t = math.radians(turn)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    for sgn in (1, -1):                                  # the sense that turns the tail towards -x
        R = np.eye(3) + math.sin(sgn * t) * k + (1 - math.cos(t)) * k @ k
        if (R @ np.r_[0, Q])[0] <= 1e-9:
            break
    c = np.r_[XT, KS.EYE[1:]]
    return np.c_[R, c - R @ c + [elbow - XT, 0, 0]]


SPRING = 1.7                                                 # the upper end of the wire is held this far aside while the legs are joined


def wire_aside(x):
    """4x4 (frame K): wire turned about its lower eye so that the upper end stands x further out."""
    a, t = np.r_[0.0, Q], math.asin(x / float(np.linalg.norm(KS.EYE_PLATE - KS.EYE)))
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    M, c = np.eye(4), np.r_[XT + 1.4, KS.EYE[1:]]
    for sgn in (1, -1):
        R = np.eye(3) + math.sin(sgn * t) * k + (1 - math.cos(t)) * k @ k
        if (R @ np.r_[0, W])[0] > 0:
            M[:3, :3], M[:3, 3] = R, c - R @ c
    return M


THREAD = [(90.0, x) for x in np.arange(8.2, 4.9, -0.1)] + [(90.0 * (1 - s), 4.9 + (XT - 4.9) * s) for s in np.linspace(0, 1, 61)]


def lever(g):
    e = KS.EYE[1:]
    tip = e + 2.0 * Q
    g = g + bar([2.7, *e], [4.3, *e], 0.7) + hull(bar([2.7, *e], [4.3, *e], 1.35), bar([2.7, *tip], [4.3, *tip], 1.2)) - bar([0, *e], [4.35, *e], 0.55)
    around = cube([2.6, e[0] - 5, e[1] - 5], [4.4, e[0] + 5, e[1] + 5])
    way = KS.add([(wire(*t) ^ around) for t in THREAD])
    way = KS.add([way] + [way.translate(v) for v in ([0, .05, 0], [0, -.05, 0], [0, 0, .05], [0, 0, -.05])])
    return g - (way ^ around)


# ------------------------------------------------------------------ pegs of the covers
NOT_MINE = {"suit", "strut", "hip_f", "hip_r", "post"}        # these studs snap (snap_lower.py, snap_hip.py)
MOVED = {"knee_barrel": 1.0, "knee_drum_out": 1.1}           # knee_slide.middle() pushed these inwards
GONE = {"arch_in", "arch_out", "tray"}


def ribs(m):
    a, b, d = FU.basis(m.d)
    r, reach = 0.3, (FU.HEX_HOLE / 2 if m.kind == "hex" else FU.RND_HOLE) + RIB
    if m.kind != "hex":
        r = 0.2
    g = []
    for w in (90, 210, 330):
        c = m.root + (a * math.cos(math.radians(w)) + b * math.sin(math.radians(w))) * (reach - r)
        g.append(bar(c + d * (m.end - m.depth + min(0.7, 0.25 * m.depth)), c + d * (m.end - 0.1), r))
    return KS.add(g)


SINK, ARCH_R, ARCH_H, ARCH_SLIT = 0.65, 1.2, 0.15, 1.1        # split pegs of the arch: seat of the catch below the far face, radius, catch, slit


def split_peg(p, d, length, r=ARCH_R, bead=ARCH_H, slit=ARCH_SLIT):
    """Split peg from p along d; its two lobes catch on a step SINK below the far face of the arch, its tip ends 0.05 below that face."""
    p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
    a, b, _ = FU.basis(d)
    M = np.c_[a, b, d, p]
    if np.linalg.det(M[:, :3]) < 0:
        M = np.c_[b, a, d, p]
    z = length
    prof = mf.CrossSection([np.array([(0, -0.6), (r, -0.6), (r, z), (0, z)])])
    k = z - SINK + 0.05
    ring = mf.CrossSection([np.array([(0, k), (r, k), (r + bead, k + 0.15), (r + bead, k + 0.25), (r - 0.1, z - 0.05), (0, z - 0.05)])]).revolve(48)
    g = (prof.revolve(48) ^ mf.Manifold.cube([9, 9, k + 9.01], True).translate([0, 0, (k + 0.01 - 9) / 2])) + mf.Manifold.cylinder(z - 0.05 - k, r, r - 0.1, 48).translate([0, 0, k]) + (ring ^ pegs.lobes((0, 0, 0), (0, 0, 1), (0, 1, 0)))
    g -= mf.Manifold.cube([slit, 9, 20], True).translate([0, 0, 10 + 0.05])
    return g.transform(M)


# point on the inner face of the shell under each peg (chosen where arch and shell lie flat on each other), way of the pegs
ARCH = {"arch_side_out": ("thigh_shell_outer", (0.93, -0.36, 0.0), [(20.1, -10.3, 20.2), (16.2, -20.6, 19.2), (18.8, -16.5, 20.2)]),
        "arch_side_in": ("thigh_shell_inner", (-0.80, -0.60, 0.0), [(-21.2, -2.8, 22.1), (-11.1, -28.4, 27.0), (-19.9, -15.9, 23.8)])}


SPLIT = []                                                   # as in snap_lower.py


def slit_side(d):
    """Direction of the slit of split_peg(), same frame as d."""
    a, b, _ = FU.basis(d)
    return b if np.linalg.det(np.c_[a, b, d]) > 0 else a


def seat(arch, shell, p, d):
    """Inner face of the shell and both faces of the arch on the line p + t d, the arch over the whole width of the bead: (t shell, t arch far side, arch thickness)."""
    p = np.asarray(p, float)
    a, b, d = FU.basis(d)
    T = np.array([a, b, d]) if np.linalg.det(np.array([a, b, d])) > 0 else np.array([b, a, d])
    q = lambda g, r: (g ^ bar(p - 5 * d, p + 3 * d, r)).transform(np.c_[T, -T @ p]).bounding_box()
    w, n, s = q(arch, 1.6), q(arch, 0.2), q(shell, 0.2)
    return s[2], w[2], n[5] - n[2]


def touch_rib(target, a, b, push, r=0.35, reach=2.0):
    """Rib from a to b, moved along 'push' until it digs RIB into the target."""
    push = np.asarray(push, float) / np.linalg.norm(push)
    g, lo, hi = bar(a, b, r), 0.0, reach
    if (g ^ target).volume() > 1e-6 or (g.translate((push * reach).tolist()) ^ target).volume() < 1e-6:
        return None
    for _ in range(30):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if (g.translate((push * m).tolist()) ^ target).volume() > 1e-6 else (m, hi)
    return g.translate((push * (lo + RIB)).tolist())


def apply(S, log=print):
    b = KS.Bench(S, log)
    PRESS.clear()
    SPLIT.clear()
    zone = lambda n, z: setattr(b.S[n], "zone", z)
    # servo and horn
    g = bone_for_cap(bone_for_lock(b.g["thigh_bone"]))
    b.put("thigh_bone", g - FU_servo_room())
    for n in [f"screw_ear_{i}" for i in (1, 2, 3, 4)] + ["screw_horn", "screw_link", "link_sleeve", "wire_stop"] + [f"screw_carrier_{q}_{t}" for q in ("upper", "lower") for t in ("out", "in")]:
        b.drop(n)
    b.new("servo_lock", "knee_block", "black", "", "thigh", "resin: plate over the ears of the knee servo, slides under four lips of the thigh bone, finger with barb", servo_lock(), True)
    b.new("horn_cap", "knee_block", "black", "", "thigh", "resin: bridge in front of the knee servo horn, keeps horn, link and link pin in place; two hooks", horn_cap(), True)
    b.new("link_pin", "knee_link", "light", "", "horn_knee", "steel pin 3.0 / 1.56, stepped, smooth: the link turns on it; sits in one hole of the horn, held by horn_cap", link_pin(), True)
    for n in ("servo_lock", "horn_cap", "link_pin"):
        zone(n, "thigh")
    b.S["knee_servo"].what = "Feetech STS3032, uncut; case in the window of the thigh bone, ears under servo_lock"
    b.S["knee_horn"].what = "metal horn 18 x 2 of the servo, centre hole empty; held by horn_cap"
    b.g["link_dowel"] = bar([-5.65, *FU.PB], [-13.1, *FU.PB], 1.5)
    b.S["link_dowel"].what = "steel dowel 3 x 7.6, plain, in a blind hole of the block; knee_hub_in closes over it"
    # knee pins and carriers
    for n, q in (("upper", FU.U), ("lower", FU.L)):
        b.g[f"knee_pin_{n}"] = bar([-PIN_END, *q], [PIN_END, *q], 1.5)
        b.S[f"knee_pin_{n}"].what = "steel pin 3 x 25.4, plain; ends in blind seats of both carriers"
    for s, n in ((1, "carrier_out"), (-1, "carrier_in")):
        b.put(n, carrier(b.g[n], s))
        b.put("knee_block", b.g["knee_block"] - slot(s))
        b.S[n].what = "resin; blind seats for both knee pins, one hook into the knee block, carries the disc"
        for q in ("upper", "lower"):
            PRESS[f"knee_pin_{q}", n] = "three crush ribs on the knee pin"
    # front plate
    b.put("knee_block", lever(b.g["knee_block"]))
    b.g["slide_wire"] = wire()
    b.S["slide_wire"].what = "spring steel wire 1.0: lower end bent like a Z, hooked through the eye on the lever of the knee block; upper end bent square, springs into the eye of the front plate"
    g, y = b.g["front_plate"], KS.FRONT_ROD_Y
    for i, x in enumerate(KS.FRONT_ROD_X):
        g += bar([x, y, 32.2], [x, y, 33.9], 1.0) + bar([x, y, 8.4], [x, y, 10.0], 1.0)
        g -= bar([x, y, 5], [x, y, 33.2], 0.72) + bar([x, y, 33], [x, y, 40], 0.4)          # upper lug closed except for a hole to push the rod out
        b.g[f"slide_rod_{i + 1}"] = bar([x, y, 8.35], [x, y, 33.15], 0.75)
        b.S[f"slide_rod_{i + 1}"].what = "steel rod 1.5, plain, pressed into both lugs of front_plate; stop and push-out hole 0.8 at its upper end"
        PRESS[f"slide_rod_{i + 1}", "front_plate"] = "rod 1.50 in 1.44: 0.03 per side"
    b.put("front_plate", g)
    q = (b.g["front_plate"] ^ cube([-7, 10.4, 8.6], [3.0, 12.0, 9.8])).bounding_box()
    LUG[:] = [round(q[0], 2), round(q[3], 2)]
    b.g["front_plate"] -= bar([-1.5, 13.6, 7.0], [-1.5, 13.6, 9.5], 0.8)      # hole for the peg of slide_stop
    log("   lug of the front plate, x:", LUG)
    b.new("slide_stop", "front_plate", "black", "", b.S["front_plate"].link, "clip under both rods", slide_stop(LUG), True)
    zone("slide_stop", "thigh")
    # pegs of all covers
    for m in FU.mounts():
        if m.name in NOT_MINE | GONE or m.host not in b.g:
            continue
        body = {"shin_head": "shin_bone"}.get(m.body, m.body)
        b.g[m.host] = b.g[m.host] + ribs(m).as_original()
        PRESS[m.host, body] = "crush ribs on the pegs"
    # black arch on the white shells
    for n, (shell, d, spots) in ARCH.items():
        d = np.array(d) / np.linalg.norm(d)
        way = KS.add([b.g[shell].translate((d * t).tolist()) for t in np.arange(0.0, 8.0, 0.15)])      # what would hook behind the shell on the way out
        v = b.g[n].volume()
        b.g[n] = b.g[n] - way
        log("  ", n, "cut free for its way out, mm3:", round(v - b.g[n].volume(), 2))
        old = b.g[n]
        for p in spots:
            t0, t1, thick = seat(old, b.g[shell], p, d)
            p, depth = np.array(p) + d * t0, t0 - t1
            b.g[shell] = b.g[shell] + split_peg(p, -d, depth)
            b.g[n] = b.g[n] - bar(p + d, p - d * (depth + 3), ARCH_R + 0.05) - bar(p - d * (depth - SINK), p - d * (depth + 3), ARCH_R + ARCH_H + 0.1)
            L, bend = depth - SINK + 0.2 - 0.05, pegs.deflection(ARCH_R, ARCH_H)
            STRAIN["split_peg"] = max(STRAIN.get("split_peg", 0), pegs.strain(ARCH_R, ARCH_SLIT, bend, L) / 100)
            q = lambda v, o=0.0: (FU.Fk[:3, :3] @ np.asarray(v, float) + o * FU.Fk[:3, 3]).tolist()
            SPLIT.append(dict(hook=f"split peg {len(SPLIT) + 1} for {n}", part=shell, holes=[n], p=q(p, 1.0), d=q(-d), side=q(slit_side(-d)), root=0.05, L=L, end=depth + 0.05, reach=ARCH_R + ARCH_H + 0.1, bend=bend))
            log("  peg", n, np.round(p, 1), "arch + gap", round(depth, 2), "arch", round(thick, 2))
        b.S[n].what = f"resin: side of the old arch, on {len(spots)} split pegs of {shell}"
        b.notes.append(dict(part=n, pegs=[np.round(p, 2).tolist() for p in spots]))
        b.put(n, b.g[n])
    # inlay tray in the opening of the outer shell
    g, sh = b.g["thigh_slot"], b.g["thigh_shell_outer"]
    v, k = g.volume(), 0
    g = g - KS.add([sh.translate([t, 0, 0]) for t in np.arange(0.0, 4.0, 0.1)])
    log("   thigh_slot cut free for its way out, mm3:", round(v - g.volume(), 2))
    for z in (58.0, 62.0, 66.0, 70.0):
        for y, w in ((3.6, 1), (-7.2, -1)):
            r = touch_rib(sh, [26.2, y, z], [26.9, y, z], [0, w, 0])
            if r is not None:
                g, k = g + r, k + 1
    for y, z, x in ((-0.5, 50.5, 24.5), (-6.5, 50.5, 24.9), (-0.5, 59.0, 24.8), (-6.5, 59.0, 25.6)):
        g += bar([22 + PLAY, y, z], [x, y, z], 1.2)
    b.put("thigh_slot", g)
    log("  ribs on thigh_slot:", k)
    PRESS["thigh_slot", "thigh_shell_outer"] = "crush ribs in the opening"
    b.S["thigh_slot"].what = "sits in the opening of thigh_shell_outer from inside, crush ribs; four feet stand 0.15 before the case of the knee servo"
    b.S["thigh_gap"].what = "round peg with crush ribs in the thigh bone; lies behind the joint of the two carbon panels"
    STRAIN["servo_lock"] = strain(FT, FLEX_LOCK, FL1 - 0.7 - FL0)
    b.back()
    pc = lambda n: round(100 * STRAIN[n], 2)
    long = float(np.linalg.norm(KS.EYE_PLATE - KS.EYE))      # free length of the wire; its lower eye (0.05 air per side, 1.6 long) lets it tilt by 0.1 / 1.6
    hooks = {"servo_lock": [dict(hook="finger with barb", bend_mm=FLEX_LOCK, strain_percent=pc("servo_lock"))], "slide_stop": [dict(hook="two hooks over the lower lug of front_plate", bend_mm=FLEX_STOP, strain_percent=pc("slide_stop"))], "horn_cap": [dict(hook="two hooks behind the rails", bend_mm=round(FLEX_CAP, 2), strain_percent=pc("horn_cap"))],
             **{n: [dict(hook="hook into the front wall of knee_block", bend_mm=FLEX_CLIP, strain_percent=pc(n))] for n in ("carrier_out", "carrier_in")},
             **{v[0]: [dict(hook=f"split pegs for {n}", bend_mm=round(pegs.deflection(ARCH_R, ARCH_H), 2), strain_percent=pc("split_peg"))] for n, v in ARCH.items()},
             "slide_wire": [dict(hook="upper end of the steel wire sprung aside; the play of its lower eye gives part of the way", bend_mm=SPRING, strain_percent=round(150 * 1.0 * (SPRING - 0.1 / 1.6 * long) / long ** 2, 2))]}
    return dict(press=[[*k, v] for k, v in PRESS.items()], hooks=hooks, strain={k: round(v, 4) for k, v in STRAIN.items()}, notes=b.notes, split_pegs=SPLIT, lug=LUG)


def FU_servo_room():
    """Case of the servo with 0.2 air (the lips and fillings must not enter it)."""
    return cube([-5.7, YS - 6.2, ZS - 5.91], [30, YS + 6.2, ZS + 17.49])


def bent_state(name, G):
    """Solid (frame K) of a hooked part with its hook bent out of the way. G = solids in frame K."""
    if name == "servo_lock":
        return servo_lock(FLEX_LOCK)
    if name == "horn_cap":
        return horn_cap(FLEX_CAP)
    if name == "slide_stop":
        return slide_stop(json.loads((pathlib.Path(__file__).resolve().parent / "out/snap-upper.json").read_text(encoding="utf-8"))["lug"], FLEX_STOP)
    if name.startswith("thigh_shell"):                       # split pegs squeezed
        g = G[name].transform(FU.Fk[:3])
        for q in json.loads((pathlib.Path(__file__).resolve().parent / "out/snap-upper.json").read_text(encoding="utf-8"))["split_pegs"]:
            if q["part"] == name:
                g = g - pegs.flex(g, *(q[k] for k in ("p", "d", "side", "root", "L", "end", "reach", "bend")))
        return g.transform(np.linalg.inv(FU.Fk)[:3])
    s = 1 if name == "carrier_out" else -1
    _, xc, (z0, z1) = CLIP[s]
    reach = cube([xc - 2, CY - 0.05, z0 - 0.05], [CLIP[s][0] - 0.36, 2.0, z1 + 0.05])
    return G[name] - (reach if s > 0 else reach.mirror([1, 0, 0])) + clip(s, FLEX_CLIP)

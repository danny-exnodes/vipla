"""Connector library: split peg, press peg, pair of steel pins, quarter-turn lock, snap finger, servo tray. Millimetres, N, degrees.

Every function takes a frame (4x4, Z = the way the plug goes into the socket, z = 0 = the faces that meet) and returns a Joint:
    host_a + joint.plug        host_b - joint.socket_cut
prove(joint) puts both in blocks and drives them: bent plug in, printed plug pulled. Rigid solids and beam formulas only; not printed yet."""
import dataclasses
import heapq
import itertools
import math

import manifold3d as mf
import numpy as np

STRAIN_LIMIT, WALL_LIMIT = 4.0, 0.6                          # %, mm
STEP, PASS_MM3, STOP_MM3 = 0.05, 0.002, 0.03                 # step of all moves; overlap allowed on the way in; overlap that counts as a stop
AIR, SPARE, WINDOW = 0.05, 0.01, 30.0                        # air per side of a peg in its hole; air of a bent spring; half angle of a lobe, degrees
PIN_HOLES = {3.0: 3.04, 2.0: 2.04}                           # steel pin -> hole
RIB_LIMIT = 0.15                                             # mm a crush rib may reach into the wall of its hole; the way in with ribs is not calculated, so more is not accepted


@dataclasses.dataclass
class Joint:
    plug: mf.Manifold                                        # added to one part
    socket_cut: mf.Manifold                                  # removed from the other part (servo_tray: from the part that carries the tray, before the tray is added)
    bent: mf.Manifold                                        # plug with its springs pressed in
    strain: float                                            # largest bending strain, %
    notes: str
    frame: np.ndarray = dataclasses.field(default_factory=lambda: np.eye(4))
    wall: dict = dataclasses.field(default_factory=dict)     # name -> thickness, mm
    way: list = dataclasses.field(default_factory=list)      # local 4x4 of the plug on its way in, last one = seated
    mate: mf.Manifold | None = None                          # bought body the plug grips, instead of a block with socket_cut
    crush: bool = False                                      # ribs overlap the hole on purpose
    axis_free: bool = False                                  # nothing stops a pull along the axis, by design
    bought: bool = False                                     # the plug is bought, not printed
    faults: list = dataclasses.field(default_factory=list)   # found while building, e.g. halves that meet
    catch: float | None = None                               # mm the hook reaches behind its edge, None = no hook


# ------------------------------------------------------------------ shapes
def _box(lo, hi):
    return mf.Manifold.cube(tuple(float(v) for v in np.subtract(hi, lo))).translate(tuple(float(v) for v in lo))


def _cyl(r, z0, z1, r1=None, n=96):
    return mf.Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, n).translate((0, 0, z0))


def _add(*m):
    return mf.Manifold.batch_boolean(list(m), mf.OpType.Add)


def _sector(mid, half, z0, z1, r=40.0):
    """Two opposite wedges round Z."""
    a = np.radians(np.linspace(-half, half, 9))
    p = [(0.0, 0.0), *((r * math.cos(t), r * math.sin(t)) for t in a)]
    q = mf.CrossSection([p]) + mf.CrossSection([[(-x, -y) for x, y in p]])
    return q.extrude(z1 - z0).translate((0, 0, z0)).rotate((0, 0, mid))


def _prism(profile, y0, y1):
    """Outline in (x, z), counter-clockwise, extruded along y."""
    return mf.CrossSection([[(float(x), float(z)) for x, z in profile]]).extrude(y1 - y0).rotate((90, 0, 0)).translate((0, y1, 0))


def _section(r, hexagon):
    """Circle, or hexagon with two flats square to x; r = half the width."""
    if not hexagon:
        return mf.CrossSection.circle(r, 96)
    a = np.radians(30 + 60 * np.arange(6))
    return mf.CrossSection([(np.c_[np.cos(a), np.sin(a)] * 2 * r / 3 ** 0.5).tolist()])


def _bar(r, z0, z1, hexagon, r1=None):
    s = 1.0 if r1 is None else r1 / r
    return _section(r, hexagon).extrude(z1 - z0, scale_top=(s, s)).translate((0, 0, z0))


def _press(g, root, L, bend, way=None):
    """g bent like a cantilever from z = root, moved by 'bend' at root + L: towards x = 0, or along x by the sign 'way'."""
    def f(v):
        v = np.array(v, float)
        s = np.clip((v[:, 2] - root) / L, 0, None)
        v[:, 0] += (-np.sign(v[:, 0]) if way is None else way) * bend * np.where(s < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1))
        return v
    return g.refine_to_length(0.3).warp_batch(f)


def _deflection(r, h, hexagon=False, air=AIR, window=WINDOW):
    """How far a half must bend until a lobe of height h passes a hole that is 'air' wider than the peg."""
    if hexagon:
        return max(h - air, 0) + SPARE
    w = np.radians(np.linspace(0, window, 31))
    x, y = (r + h) * np.cos(w), (r + h) * np.sin(w)
    return max(float((x - np.sqrt((r + air) ** 2 - y ** 2)).max()), 0) + SPARE


def _strain(section, bend, L):
    """Bending strain in % at the root: 3 d c / L^2, c = distance of the outermost fibre from the neutral axis; bends along x."""
    x, y = np.asarray(section.to_polygons()[0], float).T
    k = x * np.roll(y, -1) - np.roll(x, -1) * y
    m = float(((x + np.roll(x, -1)) * k).sum() / k.sum() / 3)
    return float(300 * bend * max(x.max() - m, m - x.min()) / L ** 2)


def _straight(length):
    out = []
    for s in np.arange(length + 0.5, 0, -STEP):
        M = np.eye(4)
        M[2, 3] = -s
        out.append(M)
    return [*out, np.eye(4)]


def _turned(deg, dz=0.0):
    M, a = np.eye(4), math.radians(deg)
    M[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    M[2, 3] = dz
    return M


def _move(m, M):
    return m.transform(np.asarray(M, float)[:3])


def _joint(frame, plug, cut, bent, strain, notes, mate=None, **k):
    F = np.asarray(frame, float)
    if F.shape != (4, 4) or not np.isfinite(F).all() or np.abs(F[:3, :3] @ F[:3, :3].T - np.eye(3)).max() > 1e-4 or np.abs(F[3] - (0, 0, 0, 1)).max() > 1e-9:
        raise ValueError("the frame of a joint may only turn, shift or mirror: another scale changes walls and strain")
    return Joint(_move(plug, F), _move(cut, F), _move(bent, F), strain, notes + "; walls are calculated from the parameters, not measured on the mesh", frame=F, mate=None if mate is None else _move(mate, F), **k)


# ------------------------------------------------------------------ joints
def _split_peg(frame, d, length, catch, hexagon, full_ring=False):
    r, root, at = d / 2, 0.3, length - 0.8
    L = at - root
    slit = max(0.3, min(0.35 * d, d - 1.3))
    bead = lambda q, e: _add(_bar(q, at - 0.25 - e, at - 0.15 - e, hexagon, q + catch), _bar(q + catch, at - 0.15 - e, at + 0.15 + e, hexagon), _bar(q + catch, at + 0.15 + e, at + 0.35 + e, hexagon, q))
    ring = bead(r, 0)
    if not full_ring:                                        # the halves move along x only: a catch beside the slit would stay too wide
        ring = ring ^ (_box((-9, -r / 3 ** 0.5, -1), (9, r / 3 ** 0.5, length + 1)) if hexagon else _sector(0, WINDOW, -1, length + 1))
    peg = _add(_bar(r, -0.6, length - 0.3, hexagon), _bar(r, length - 0.3, length, hexagon, r - 0.3), ring)
    peg = peg - _box((-slit / 2, -9, root), (slit / 2, 9, length + 1))
    bend = _deflection(r, catch, hexagon)
    half = _section(r, hexagon) ^ mf.CrossSection.square((20, 20)).translate((slit / 2, -10))
    cut = _add(_bar(r + AIR, -0.01, length + 0.3, hexagon), bead(r + AIR, 0.05))
    meet = 2 * bend * (1 + 1.5 * (length - at) / L)
    faults = [f"halves meet: they need {meet:.2f} mm, the slit has {slit:.2f}"] if meet >= slit else []
    return _joint(frame, peg, cut, _press(peg, root, L, bend), _strain(half, bend, L), f"two lobes catch {catch - AIR:.2f} mm behind the hole wall" + ("" if hexagon else "; does not stop turning about its axis"),
                  wall={"half of the peg": r - slit / 2}, way=_straight(length), faults=faults, catch=catch - AIR)


def split_peg(frame, d=3.0, length=6.0, catch=0.12, hexagon=False):
    """Peg slit in two halves; two short lobes snap into a groove of the hole. d = width across flats when hexagonal."""
    return _split_peg(frame, d, length, catch, hexagon)


def press_peg(frame, d=3.0, length=5.0, rib=0.05):
    """Round peg with three crush ribs. No catch."""
    r, a = d / 2, 0.2
    peg = _add(_bar(r, -0.6, length - 0.3, False), _bar(r, length - 0.3, length, False, r - 0.3))
    c = r + AIR + rib - a
    ribs = [_cyl(a, 0.7, length - 0.4, n=24).translate((c * math.cos(w), c * math.sin(w), 0)) for w in np.radians([90, 210, 330])]
    return _joint(frame, _add(peg, *ribs), _bar(r + AIR, -0.01, length + 0.3, False), peg, 0.0, "friction only: crush ribs, no catch; another part must stop it along its axis. Crush of the ribs is not calculated",
                  wall={"peg": d}, way=_straight(length), crush=True, faults=[f"ribs of {rib:.2f} mm are more than {RIB_LIMIT} mm, that is not a press fit any more"] if rib > RIB_LIMIT + 1e-9 else [])


def steel_pins(frame, spacing=17.4):
    """Two plain steel pins, 3 mm at the origin and 2 mm at x = spacing; both stand 6 mm out of their part."""
    at = {3.0: 0.0, 2.0: spacing}
    pin = lambda d: _add(_cyl(d / 2, -4, 5.8), _cyl(d / 2, 5.8, 6, d / 2 - 0.2)).translate((at[d], 0, 0))
    pins = _add(*map(pin, at))
    holes = _add(*(_cyl(PIN_HOLES[d] / 2, -0.01, 6.3).translate((x, 0, 0)) for d, x in at.items()))
    return _joint(frame, pins, holes, pins, 0.0, "stops every shift and turn across the pins; free along the pins: another part must stop that way",
                  wall={"between the holes": spacing - sum(PIN_HOLES.values()) / 2}, way=_straight(6), axis_free=True, bought=True)


def quarter_turn(frame, r=7.4, catch=0.3):
    """Hub with two lugs: in through two slots, a quarter turn, two spring fingers of the hub click into the same slots. r = outer radius the socket part needs.
    Proportions of the hip lock (hub 3.6, lugs 5.0 for r = 7.4); the fingers are new, there the click was a bump on a stiff ring."""
    hub, lug, air, deep = r * 3.6 / 7.4, r * 5.0 / 7.4, 0.1, 5.5
    thick, gap, root, at = 1.0, 0.6, 0.3, deep - 0.7
    L, top = at - root, deep + 0.05
    core = _add(_cyl(hub, -0.6, top + 1.1), _cyl(lug, top, top + 1.1) ^ _sector(90, 28, top - 1, top + 2))
    zone = _sector(0, 33, root, top)                         # both fingers with the slits beside them; closed above by the lug disc
    ring = lambda ro, ri, z0, z1: _cyl(ro, z0, z1) - _cyl(ri, z0 - 1, z1 + 1)
    core = core - (ring(hub + 1, hub - thick - gap, root, top) ^ zone)
    f = ring(hub, hub - thick, root - 0.01, deep - 0.15)
    bump = _add(_cyl(hub, at - 0.4, at - 0.4 + catch, hub + catch), _cyl(hub + catch, at - 0.4 + catch, at + 0.2), _cyl(hub + catch, at + 0.2, at + 0.5, hub)) - _cyl(hub - 0.5, 0, deep)
    fingers = _add(f, bump) ^ _sector(0, 28, 0, deep)
    a = np.radians(np.linspace(-28, 28, 25))
    sec = mf.CrossSection([[*((hub * math.cos(t), hub * math.sin(t)) for t in a), *(((hub - thick) * math.cos(t), (hub - thick) * math.sin(t)) for t in a[::-1])]])
    bend = _deflection(hub, catch, air=air, window=28)
    cut = _add(_cyl(hub + air, -0.01, deep + 0.1), _cyl(lug + 0.2, -0.01, deep + 0.1) ^ _sector(0, 30, -1, deep + 1), _cyl(lug + 0.3, deep, top + 1.4))
    pressed = _press(fingers, root, L, bend)
    into = float((pressed ^ core ^ _box((-hub, -hub, root + 0.05), (hub, hub, top))).volume())
    faults = [] if bend * (1 + 1.5 * (deep - 0.15 - at) / L) < gap and into <= PASS_MM3 else ["finger touches the core before it is through"]
    way = [_turned(-90, M[2, 3]) for M in _straight(top + 1.1)] + [_turned(t) for t in np.arange(-89.5, 0.01, 0.5)]
    return _joint(frame, _add(core, fingers), cut, _add(core, pressed), _strain(sec, bend, L), "two lugs carry the pull; two fingers click into the entry slots and stop the turn back; about 2 degrees of play",
                  wall={"finger": thick, "lug": 1.1, "ring outside the lugs": r - lug - 0.3, "core": 2 * (hub - thick - gap)}, way=way, faults=faults, catch=catch - air)


def _finger(length, thick, width, catch, back):
    """Finger along z, hook on the +x side, catching face at z = length; its back leans in by 'back' towards the tip."""
    t, tip = thick / 2, length + 0.3 + catch + 0.3
    return _prism([(-t, -0.6), (t, -0.6), (t, length), (t + catch, length), (t + catch, length + 0.3), (t, tip), (-t + back, tip), (-t + back, length), (-t, 0)], -width / 2, width / 2)


def snap_finger(frame, length=10, thick=1.2, width=4, catch=0.5):
    """Tapered finger with a hook on its +x side; it slides through a straight slot and hooks behind it."""
    t, tip, bend = thick / 2, length + 0.6 + catch, max(catch - AIR, 0) + SPARE
    back = max(min(thick / 2, thick - WALL_LIMIT), 0)        # the room the taper leaves is what the finger bends into
    g = _finger(length + 0.05, thick, width, catch, back)
    w = width / 2 + AIR
    cut = _add(_box((-t - AIR, -w, -0.01), (t + AIR, w, tip + 0.4)), _box((-t - AIR, -w, length), (t + catch + 0.15, w, tip + 0.4)))
    return _joint(frame, g, cut, _press(g, 0, length, bend, -1), 150.0 * bend * thick / length ** 2, f"hook catches {catch - AIR:.2f} mm behind the slot; press the hook back through the pocket to open",
                  wall={"finger at its tip": thick - back, "width of the finger": width}, way=_straight(tip), catch=catch - AIR)


# along the shaft x (0 = bottom of the case), long side y (0 = shaft for STS3032, middle of the case for SCS0009), z = 0 the broad side that lies on the floor
SERVOS = {
    "STS3032": dict(depth=27.5, y=(-5.71, 17.29), high=12.0, ear_x=(20.5, 22.0), ear_y=(-10.21, 21.79), ear_z=(0.0, 12.0), front=[(0.0, 4.5, 27.1, 28.6), (0.0, 3.6, 28.1, 31.2)]),
    "SCS0009": dict(depth=21.45, y=(-11.65, 11.65), high=12.1, ear_x=(16.8, 18.4), ear_y=(-16.25, 16.25), ear_z=(0.55, 11.55), front=[(5.7, 6.03, 21.4, 25.25), (-0.5, 2.9, 21.4, 25.25)]),
}


def servo_tray(frame, model="STS3032"):
    """Tray for a servo lying on its broad side: posts beside both ears, two snap fingers over the case. The tray moves along +Z over the servo,
    that is, the servo drops in along -Z. Shaft side and cable side stay open."""
    s, play, hook, t = SERVOS[model], 0.1, 0.5, 1.2
    h, (y0, y1), (e0, e1), (f0, f1) = s["high"], s["y"], s["ear_x"], s["ear_y"]
    x_axis = lambda y, r, a, b: mf.Manifold.cylinder(b - a, r, r, 64).rotate((0, 90, 0)).translate((a, y, h / 2))
    front = [x_axis(*q) for q in s["front"]]
    servo = _add(_box((0, y0, 0), (s["depth"], y1, h)), _box((e0, f0, s["ear_z"][0]), (e1, f1, s["ear_z"][1])), *front)
    posts = [_box((x, a, -0.6), (x + 2.0, b, h - 0.5)) for a, b in ((f0, y0 - play), (y1 + play, f1)) for x in (e0 - play - 2.0, e1 + play)]
    length, bend, x_mid = h + 0.05, hook + SPARE, e0 / 2 - 1.5
    one, w = _finger(length, t, 8, hook + play, 0), []
    for g in (one, _press(one, 0, length, bend, -1)):
        lo = g.rotate((0, 0, 90)).translate((x_mid, y0 - play - t / 2, 0))
        hi = g.rotate((0, 0, -90)).translate((x_mid, y1 + play + t / 2, 0))
        w.append(_add(lo, hi, *posts))
    top = h + 3
    cut = _add(_box((-play, y0 - play, 0), (s["depth"] + play, y1 + play, top)), _box((e0 - play, f0 - play, 0), (e1 + play, f1 + play, top)),
               _box((x_mid - 4.3, y0 - play - t - 0.9, 0), (x_mid + 4.3, y1 + play + t + 0.9, top)), *(_add(g, _box((q[2], q[0] - q[1], h / 2), (q[3], q[0] + q[1], top))) for g, q in zip(front, s["front"])))
    return _joint(frame, w[0], cut, w[1], 150.0 * bend * t / length ** 2, f"{model}: two fingers hook {hook} mm over the case, posts beside the ears take the turning force; servo sizes from the drawings, not measured",
                  mate=servo, wall={"finger": t, "post": 2.0}, way=_straight(length + 1.5), catch=hook)


# ------------------------------------------------------------------ proof
def blocks(joint):
    """(host of the plug without the plug, the other part), both in the frame of the joint."""
    I = np.linalg.inv(joint.frame)
    plug, cut = _move(joint.plug, I), _move(joint.socket_cut, I)
    b = np.array([plug.bounding_box(), cut.bounding_box()])
    lo, hi = b[:, :3].min(0) - 2, b[:, 3:].max(0) + 2
    a = _box((lo[0], lo[1], -5), (hi[0], hi[1], 0))
    return a, _box((lo[0], lo[1], 0), (hi[0], hi[1], hi[2] - 0.5)) - cut if joint.mate is None else _move(joint.mate, I)


def _escape(hit, flat, far=3.0, cap=30000):
    """Best-first search over 0.05 mm shifts. hit(vector) -> stopped? Returns (out, every way tried, largest shift)."""
    moves = [m for m in itertools.product((-1, 0, 1), repeat=3) if any(m) and not (flat and m[2])]
    seen, heap, best = {(0, 0, 0)}, [(0.0, (0, 0, 0))], 0.0
    while heap and len(seen) < cap:
        _, k = heapq.heappop(heap)
        for m in moves:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen:
                continue
            seen.add(q)
            if hit(np.array(q) * STEP):
                continue
            s = math.dist(q, (0, 0, 0)) * STEP
            best = max(best, s)
            if s >= far:
                return True, False, best
            heapq.heappush(heap, (-s, q))
    return False, not heap, best


def prove(joint, hosts=None):
    """Drives the joint. goes_in: bent plug on its way, printed plug seated. holds: pull in 26 directions, back along its way, fine search for a way out.
    Turning is tested only along 'way'; no tilting, no forces. catch_mm: how far the hook reaches behind its edge; remarks: what to read before the joint is trusted. hosts: real parts instead of blocks, (what carries the plug, what it goes into), in the frame of the joint."""
    I = np.linalg.inv(joint.frame)
    host, other = hosts or blocks(joint)
    printed, bent = _add(host, _move(joint.plug, I)), _add(host, _move(joint.bent, I))
    over = lambda g, M: float((_move(g, M) ^ other).volume())
    problems = list(joint.faults)

    worst, k = max((over(bent, M), i) for i, M in enumerate(joint.way))
    if worst > PASS_MM3:
        problems.append(f"does not go in: {worst:.3f} mm3 overlap at step {k} of {len(joint.way)}")
    rest = over(printed, np.eye(4))
    if rest > PASS_MM3 and not joint.crush:
        problems.append(f"does not sit: {rest:.3f} mm3 overlap when seated")
    goes_in = not problems

    def hit(v):
        M = np.eye(4)
        M[:3, 3] = v
        return over(printed, M) - rest > STOP_MM3
    free, loose = [], []
    for d in itertools.product((-1, 0, 1), repeat=3):
        if any(d) and not any(hit(np.array(d) / math.hypot(*d) * s) for s in np.arange(STEP, 1.21, STEP)):
            free.append(list(d))
            if not (joint.axis_free and d == (0, 0, -1)):
                loose.append(f"pull {list(d)} is not stopped" + (" (friction only)" if joint.crush else ""))
    if not joint.axis_free:
        if not any(over(printed, M) - rest > STOP_MM3 for M in joint.way):
            loose.append("nothing stops the way back" + (" (friction only)" if joint.crush else ""))
    out, complete, shift = _escape(hit, joint.axis_free)
    if out:
        loose.append("the search found a way out")
    elif not complete:
        loose.append("search for a way out not complete")
    problems += loose

    strain_ok = joint.strain <= STRAIN_LIMIT
    if not strain_ok:
        problems.append(f"strain {joint.strain:.1f} % is over {STRAIN_LIMIT} %")
    thin = {n: t for n, t in joint.wall.items() if t < WALL_LIMIT - 1e-9}
    problems += [f"{n}: {t:.2f} mm is under {WALL_LIMIT} mm" for n, t in thin.items()]
    remarks = [f"the catch reaches only {joint.catch:.2f} mm behind its edge, less than the {AIR} mm of air beside it"] if joint.catch is not None and joint.catch < AIR - 1e-9 else []
    remarks += ["the way in is tested without the ribs"] if joint.crush else []
    return dict(goes_in=goes_in, holds=not loose, catch_mm=None if joint.catch is None else round(joint.catch, 3), remarks=remarks, strain_ok=strain_ok, wall_ok=not thin, problems=problems,
                free_ways=free, play_mm=round(shift, 2), worst_mm3=round(worst, 4), strain_percent=round(joint.strain, 2), wall_mm=round(min(joint.wall.values()), 2))

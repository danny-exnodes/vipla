"""Shoulder pad and its black lip, LEFT arm, body shoulder. Run: "$VIPLA_PY" build.py [new]   (new = calculate the swept room again)"""
import sys
from tk import *
LO, HI = [-104, -51, 326], [-39, 31, 411]                    # box of the skin builder: same grid, same outer surface
GL, GH = [-94, -41, 344], [-42, 18, 403]                     # box of the distance fields
WAY = L.unit([-0.79, 0.148, 0.594])                          # way out of pad and lip
E_, E0 = WAY, np.array([-0.8, 0.0, 0.6])                     # pad: leans 8.5 deg to the front, else its front rim hooks behind the lip; lip: straight, else it meets the rear cheek
AX = (-66.0, 369.5)                                          # roll axis (x, z)
# recess for the collar of the upper arm, a surface of revolution about the roll axis: radius over y; it runs out above 21 deg
RHO = np.array([(-34, 23), (-30, 21.4), (-28, 19.95), (-26, 19.6), (-24, 19.3), (-22, 19.1), (-20, 18.95), (-18, 19.0), (-16, 19.2), (-14, 19.4), (-12, 19.5), (-10, 19.3), (-8, 18.9), (-6, 18.0), (-4, 16.95), (-2.5, 16.2), (4, 16.2)], float)


# upper end of the front slot (deg) over y: covers the whole room that comes within 0.62 mm of the outside, in one smooth line
TOP = np.array([(-6, 21), (-0.5, 21), (1.5, 28), (3.5, 36), (4.5, 42.5), (5.5, 47.5), (7, 49), (14, 49)], float)


def shift(t): M = np.eye(4); M[:3, 3] = t * E_; return M


def cheek():
    """Chamfer on the front cheek of the roll joint (a_upper_arm): the disc stood 1 mm out of the pad. Not at the neck."""
    p = [(4.8, 12.2), (5.6, 12.1), (7.3, 11.0), (7.8, 10.1), (9.6, 7.9), (9.6, 20), (4.8, 20)]; a = np.radians(np.linspace(-48, 228, 40))
    ring = mf.CrossSection([[(r, y) for y, r in p]], mf.FillRule.NonZero) if hasattr(mf, "FillRule") else mf.CrossSection([[(r, y) for y, r in p]]); ring = ring if ring.area() > 0 else mf.CrossSection([[(r, y) for y, r in p][::-1]])
    wedge = mf.CrossSection([[(0, 0), *[(40 * math.cos(t), 40 * math.sin(t)) for t in a]]]).extrude(40).rotate((90, 0, 0)).translate((0, 30, 0))
    return (ring.revolve(180).rotate((-90, 0, 0)) ^ wedge).translate((AX[0], 0, AX[1]))


def fields(new):
    """Room swept by everything that rolls (0 to 90, lower half also twisted -45 to 45), and the fixed frame of the shoulder."""
    if new or not (TMP / "W.npy").exists():
        F = frame(body("upper_arm") + ["a_arm_lower"]); up = (add([F[n] for n in body("upper_arm")]) - cheek()).simplify(.02); low = turned(F["a_arm_lower"].trim_by_plane((0, 0, 1), 325).simplify(.02), "arm_twist", range(-45, 46, 5)).simplify(.03)
        np.save(TMP / "W.npy", sdf(turned(up, "shoulder_roll", np.arange(0, 90.1, 1.5)) + turned(low, "shoulder_roll", np.arange(0, 90.1, 1.5)), GL, GH))
        np.save(TMP / "F.npy", sdf(add(list(frame(body("shoulder", ("a_stub_horn", "a_stub_wires", "a_stub_flange"))).values())), GL, GH))
    return np.load(TMP / "W.npy"), np.load(TMP / "F.npy")


def bosses(S):
    """Peg places: name -> (contact point, boss radius, boss length, peg d, peg length, post radius)"""
    a = lambda t, p: np.array(p) + t * E_
    return dict(pad_front=(a(4.5, (-57.2, -4.0, 388.5)), 2.3, 6.1, 2.6, 5.0, 2.3), pad_rear=(a(4.5, (-57.2, -22.8, 388.5)), 2.3, 6.1, 2.6, 5.0, 2.3), pad_low=(a(4.0, (-75.8, -14.0, 364.7)), 1.9, 5.4, 2.0, 4.0, 1.75))


def build(new=False):
    w, f = fields(new); W, Ws, F = field(w, GL), field(nd.gaussian_filter(w, 2.0), GL), field(f, GL); D = SK.dome(SK.bases()["dome"])
    g = SK.outline(SK.PAD, 1.3); white = SK.on_dome(g); edge = vmax(X + 44.4, vmin(X + 49.4, kit.hypot(Y + 8.3, Z - 374.4) - 33.9))
    r, th = kit.hypot(X - AX[0], Z - AX[1]), kit.atan2d(Z - AX[1], AX[0] - X); ramp = vmax(smax(th - 21, 0, 4.0), 0) * .35
    floor = kit.interp(Y, RHO[:, 0], RHO[:, 1], 1.0) + ramp; rec = r - floor                                     # > 0: room of the collar
    rec = vmax(vmin(rec, vmin(Y * -1 - 2.2, th * -1 + 75)), -9); front = smax(vmax(-2.2 - Y, Y - 10.5), (th - kit.interp(Y, TOP[:, 0], TOP[:, 1], 1.0)) * .28, 2.0); slot = smax(vmax(.5 - Ws, .43 - W), front * -1, 1.5)
    deep = np.eye(4); deep[:3, :3] *= 1 / (1 - .6 / 25); deep[:3, 3] = SK.PC - deep[:3, :3] @ SK.PC; slot = vmax(slot, kit.put(slot, deep))      # also what would leave less than 0.65 mm: blunt edges
    cut = lambda o, k: smax(smax(o, rec, k), slot, .4)
    # pad: outer surface of the skin, recess, slots; wall 1.1, at the rim 0.95; walls beside the slots 3 mm deep
    wall = kit.clip((white + 3.2) * 2, 0, 1) * -.15 + 1.1; pad = vmax(cut(smax(D, white, .82), .8), edge)
    pad = vmax(pad, -vmax(D + wall, smax(smax(D, rec, .8), slot, .4) + 1.1), .35 - F, vmin(-(D + 1.2), vmax(vmin(-(D + 3.0), floor - 1.2 - r), Y + 2.2, -30.9 - Y)))
    # lip: ring with a ledge under the rim of the pad
    off = SK.GAP - white; rim = smax(smax(D + .7, vmax(SK.on_dome(g.buffer(2.7, 24)), off), .53), -(D + 1.95), .3); ledge = vmax(D + 1.07, -(D + 1.95), -(white + 2.5), white - 1.2)
    lip = vmax(vmin(rim, ledge), edge, cut(D + .7, .4), .35 - F, 350 - Z, *[.1 - kit.put(pad, shift(t)) for t in (0, .4, .8, 1.3, 2, 3, 4.5)])       # nothing between the slots: the collar passes there
    # posts under the pad
    B = bosses(None); ax = lambda p: (lambda V: (sum(V[i] * float(E_[i]) for i in range(3)), V))([X - float(p[0]), Y - float(p[1]), Z - float(p[2])]); posts = None
    for p, _, _, _, _, rp in B.values():
        t, V = ax(p); rr = kit.sqrt(sum((V[i] - t * float(E_[i])) ** 2 for i in range(3))); q = vmax(rr - rp, .03 - t, t - 14, D + .5, r - floor + .4, .2 - F); posts = q if posts is None else vmin(posts, q)
    P = main_body(solid(vmin(pad, posts), LO, HI), 3); lp = max(solid(lip, LO, HI).decompose(), key=lambda q: q.volume()); inside = solid(vmax(D + 1.08, 380 - Z), LO, HI)
    y0 = frame(["a_yoke", "a_shoulder_roll_servo"]); bump, hole, pegs_ = [], [], []; plug = {"a_shoulder_pad": [], "a_pad_lip": []}
    for n, (p, rb, lb, d, ln, _) in B.items():
        a, h, e = split_peg(p, -E_, [0, 1, 0], d, ln, part="a_shoulder_pad"); bump.append(rod(p, p - lb * E_, rb)); hole.append(h); plug["a_shoulder_pad"].append(a); pegs_.append({**e, "hook": f"split peg {n}"})
    # lip: two spokes to the flange plate of the yoke
    spokes = []; ym = y0["a_yoke"].trim_by_plane((0, 0, 1), 380).simplify(.02); ym += add(bump); swept = add([ym.translate((-t * E0).tolist()) for t in np.arange(-.06, 14, .3)])
    for y, zt in ((0.3, 394.0), (-27.5, 392.4)):
        p = np.array([-49.9, y, 385.6]); a, h, e = split_peg(p, -E0, [0, 1, 0], 2.0, 4.0, part="a_pad_lip"); plug["a_pad_lip"].append(a); hole.append(h + rod(p, p + 2 * E0, 1.15)); pegs_.append({**e, "hook": f"split peg lip y {y}"})
        spokes.append(mf.Manifold.batch_hull([rod(p + .06 * E0, p + 1.7 * E0, 1.9), L.box((-50.6, y - 2, zt - .6), (-48.2, y + 2, zt + .4))]))
    bump = add(bump) - L.put(L.servo("STS3032", True), SK.C["servos"]["a_shoulder_roll_servo"]["matrix"]).scale((1, 1, 1)); lp = main_body(lp + ((add(spokes) ^ inside) - swept), 5)
    lp -= L.box((-70, -40, 340), (-58, -33, L.bounds(lp ^ L.box((-70, -40, 340), (-58, -33, 380)))[0][2] + 2))     # 2 mm free at the rear end: a blade gets under the rim of the pad
    return P, lp, plug, bump, add(hole), pegs_


if __name__ == "__main__":
    P, lp, plug, bump, hole, E = build("new" in sys.argv); print("pad", round(P.volume()), "lip", [round(q.volume(), 1) for q in lp.decompose()])
    pad = P + add(plug["a_shoulder_pad"]); lip = lp + add(plug["a_pad_lip"])
    print("lip in pad", round((lip ^ pad).volume(), 3), "ledge under the way of the pad", [round((pad.translate((t * E_).tolist()) ^ lip).volume(), 2) for t in (.1, .3, .5, 1, 2, 3, 4, 6, 8, 12)])
    parts = [dict(name="a_pad_lip", body="shoulder", kind="shell", colour="black", what="resin; ring under the rim of the pad, two split pegs into the yoke", ref="pad_lip"),
             dict(name="a_shoulder_pad", body="shoulder", kind="shell", colour="white", what="resin; one cap, three split pegs into the yoke", ref="shoulder_pad")]
    sn = lambda n, e: [dict(part=n, hook=e["hook"], bend_mm=e["bend"], strain_percent=e["strain"], overlap_between=[[n, "a_yoke"]])]
    doc = dict(finished=True, parts=parts, frame_edits=[dict(part="a_yoke", add=["yoke_bosses.stl"], subtract=["yoke_holes.stl"]), dict(part="a_upper_arm", subtract=["cheek_chamfer.stl"])])
    here = pathlib.Path(__file__).parent; S = dict(a_pad_lip=lip, a_shoulder_pad=pad, yoke_bosses=bump, yoke_holes=hole, cheek_chamfer=cheek()); write(here, S, doc); E = measured(E, here)
    for e in E: print(e["hook"], e["free_length_mm"], e["strain"], "%")
    doc["steps"] = [dict(step="black lip under the pad, two split pegs into the yoke", parts=["a_pad_lip"], way_out_world=E0.tolist(), snap=[s for e in E if e["part"] == "a_pad_lip" for s in sn("a_pad_lip", e)]),
                    dict(step="shoulder pad over the lip, three split pegs into the yoke", parts=["a_shoulder_pad"], way_out_world=WAY.tolist(), snap=[s for e in E if e["part"] == "a_shoulder_pad" for s in sn("a_shoulder_pad", e)])]
    write(here, S, doc)

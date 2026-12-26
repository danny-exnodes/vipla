"""Neck: ribbed front cover (goes on last, over the window of the neck lock), carbon rear cover with two copper hoses, black plate on the left cheek.   "$VIPLA_PY" build.py
Oval, 31.2 wide (owner, 24 Dec 22:33: option A). The rear half stands 5 mm behind the base of the neck: the wires leave downwards there. Also writes ../../build/keepout-cover.stl: the covers over the whole nod, seen from the head, 0.3 mm larger."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
B = S(); X, Y, Z, OV, vmax, vmin = B.X, B.Y, B.Z, B.OVAL, B.vmax, B.vmin
LO, HI = [-20, -24, 403], [20, 16, 426]
Z0, FACE, HX, HZ = B.NB, 7.56, 8.6, 413.2                                          # top of the neck base; |y| of the faces on the stems; holes of the frame in these faces
FLAT = 12.05                                                                       # |x| of the flats of the base, for the arms of the rear cover
SIDE = {-1: "l", 1: "r"}
WALL_F, WALL_R = 1.95, 1.6                                                         # depth of the inner faces below the oval
inside = lambda t: field(vmax(OV + t, 400 - Z, Z - 430), [-20, -24, 401], [20, 16, 429])


def post_cut():
    """Rib line of the base, flats at its sides, corners of the stems that would leave the covers thinner than 1.1 mm."""
    groove = rod((0, 0, 406.9), (0, 0, 1), 14, -.4, .4, 180) - rod((0, 0, 406.9), (0, 0, 1), 12.55, -1, 1, 180)
    flats = add(*[box((min(k * FLAT, k * 20), -20, 400), (max(k * FLAT, k * 20), 20, Z0 + .05)) for k in (-1, 1)])
    return add(groove, flats, box((-20, -20, Z0), (20, 0, 420.5)) - inside(1.0), box((-20, 0, Z0), (20, 20, 420.5)) - inside(1.45))


def cover(name, s, wall, F):
    """Half of the oval, s = 1 front, -1 rear: thin wall, free of the frame along its way, two split pegs on posts into the holes of the frame."""
    m = skin(name); p = Pegs(name)
    for k in (-1, 1): p.split((k * HX, s * FACE, HZ), (0, s, 0))
    m = m - inside(wall) - add(*[box((min(k * 9.4, k * 20), min(-s * 9, s * 6.05), 420), (max(k * 9.4, k * 20), max(-s * 9, s * 6.05), 430)) for k in (-1, 1)])      # above 420 the stems spread and stand in the outer face themselves
    post = add(*[rod((k * HX, s * FACE, HZ), (0, s, 0), 1.9, 0, 14) for k in (-1, 1)]) ^ inside(.9)
    return m, post, p, room(add(F, box((10.8, -3.3, 409.2), (12.6, 3.3, 417.4))), (0, s, 0), .06)      # with the groove beside the tongue of the right cheek closed


def front(F):
    m, post, p, r = cover("h_neck_front", 1, WALL_F, F)
    return biggest(add(m, post) - r - box((-1, 10, 422.9), (1, 11.9, 424))) + add(*p.plug), p      # notch in the upper edge, behind the chin


HP, HS = 410.4, 420.4                                                              # heights of the split peg and of the stub of a hose
def rear(F):
    """Behind the hoses the wall is thicker inwards; the wire channel stays free."""
    m, post, p, r = cover("h_neck_rear", -1, WALL_R, F); hx, hy = B.HOSE[1]
    thick = add(*[mf.Manifold.batch_hull([rod((k * hx, hy, 0), (0, 0, 1), 2.0, B.N0, B.N1), rod((k * (hx - .6), hy + 1.6, 0), (0, 0, 1), 1.6, B.N0, B.N1)]) for k in (-1, 1)], *[rod((k * hx, hy, z), (0, 1, 0), 1.9, 0, q) for k in (-1, 1) for z, q in ((HP, 5.2), (HS, 3.4))]) ^ inside(.9)
    h = {k: hose(k) for k in (-1, 1)}; hole = add(*[x for k in h for x in (*h[k][1].hole, *h[k][2].hole)]); groove = add(*[rod((k * hx, hy, 0), (0, 0, 1), 1.05, B.N0 - 1, B.N1 + 1) for k in (-1, 1)], *[mf.Manifold.batch_hull([rod((k * hx, hy, 0), (0, 0, 1), 1.05, B.N0 - 1, B.N1 + 1), rod((k * hx, hy - 3, 0), (0, 0, 1), 1.05, B.N0 - 1, B.N1 + 1)]) for k in (-1, 1)])
    m = biggest(add(m, thick, post) - r - groove - hole - box((3, -19.7, 422.9), (5, -17, 424)))
    return m + add(*p.plug), p, h


def hose(k):
    """Gold hose: split peg low, stub high, both through the wall of the rear cover."""
    n = "h_neck_hose_" + SIDE[k]; hx, hy = B.HOSE[k > 0]; a, b = Pegs(n), Pegs(n)
    a.split((hx, hy + .6, HP), (0, -1, 0), 1.6, 3.4); b.plain((hx, hy + .6, HS), (0, -1, 0), 1.2, 1.6); return skin(n) + add(*a.plug, *b.plug), a, b


XP = 17.1                                                                          # outer face of the left cheek of the frame
def plate(F):
    """Mirror image of the right cheek outside the left one: both sides of the head look alike. Hollow behind, two split pegs in the holes beside the pitch lock."""
    c = frame("h_neck_cheek"); c = add(c, rod((14, 0, 436), (1, 0, 0), 2., 0, 6.42), rod((14, 0, 442.6), (1, 0, 0), 2., 0, 6.42)).mirror((1, 0, 0)) ^ box((-30, -30, 421.8), (-10, 30, 450)); c = add(c, rod((0, 0, 436), (-1, 0, 0), 10.57, XP + .05, XP + 1.2) ^ box((-30, -30, 428), (0, 30, 450))); n = "h_neck_plate"; p = Pegs(n)
    H = [b["point"] for b in json.loads((UP / "head/frame/bosses.json").read_text(encoding="utf-8"))["bosses"] if b["name"] in ("ear_left_low", "ear_left_high")]; assert len(H) == 2
    for h in H: p.split((-XP - .05, *h[1:]), (-1, 0, 0), z=(0, 1, 0))
    m = c - room(F, (-1, 0, 0), .06) - box((-XP - .05, -30, 426), (0, 30, 450))
    hollow = rod((0, 0, 436), (-1, 0, 0), 9.2, 0, 20.4 - 1.25) - add(*[rod((0, *h[1:]), (-1, 0, 0), 2.4, 0, 30) for h in H]) - box((-30, -30, 400), (0, 30, 429.5))
    pry = box((-XP - .9, 8.9, 435), (-XP + .1, 11, 437))
    return biggest(m - hollow - pry) + add(*p.plug), p


if __name__ == "__main__":
    cut = post_cut(); L.save(cut, HERE / "cut_post.stl"); post = frame("h_neck_post") - cut; F = add(post, frame("h_neck_cheek"))
    f, pf = front(F); r, pr, h = rear(F); pl, pp = plate(post)
    new = {"h_neck_front": f, "h_neck_rear": r, **{"h_neck_hose_" + SIDE[k]: h[k][0] for k in h}, "h_neck_plate": pl}; new = {n: save(HERE, n, m) for n, m in new.items()}
    W = lambda n, c, w, r: dict(name=n, body="neck", kind="shell", colour=c, what=w, ref=r)
    parts = [W("h_neck_front", "black", "resin; two split pegs into h_neck_post; comes off for the neck lock", "neck"), W("h_neck_rear", "carbon", "resin; two split pegs into h_neck_post", "neck")] + [W("h_neck_hose_" + s, "gold", "resin; split peg and stub into h_neck_rear", "neck_hose") for s in "lr"] + [W("h_neck_plate", "black", "resin; two split pegs into the left cheek of h_neck_post; comes off for the pitch lock", "neck")]
    T = lambda y, z: [[1, 0, 0, 0], [0, 1, 0, round(float(y), 3)], [0, 0, 1, round(float(z), 3)], [0, 0, 0, 1]]
    path = [T(y, 0) for y in np.arange(0, 2, .1)] + [T(y, 0) for y in np.arange(2, 7.6, .5)] + [T(y, -(y - 7.5) * .7) for y in np.arange(8, 13.01, .5)] + [T(y, -3.85) for y in np.arange(14, 71, 1.)]
    steps = [dict(step=f"copper hose {'left' if k < 0 else 'right'} into the rear cover of the neck, on the bench", parts=["h_neck_hose_" + SIDE[k]], way_out_world=[0, -1, 0], against=["h_neck_rear"], before=["h_helmet"], snap=h[k][1].snap(HERE, ["h_neck_rear"])) for k in h]
    steps += [dict(step="rear cover of the neck with its hoses, from behind", parts=["h_neck_rear", "h_neck_hose_l", "h_neck_hose_r"], way_out_world=[0, -1, 0], before=["h_helmet"], snap=pr.snap(HERE, ["h_neck_post"]))]
    steps += [dict(step="black plate onto the left cheek of the neck, over the pitch lock", parts=["h_neck_plate"], way_out_world=[-1, 0, 0], after=["h_pitch_disc", "h_side_panel_l"], before=["h_ear_disc_l"], snap=pp.snap(HERE, ["h_neck_post"]))]
    steps += [dict(step="front cover of the neck, last, head nodded up", parts=["h_neck_front"], path=path, pose_deg={"neck_pitch": 20}, after=["h_neck_disc"], snap=pf.snap(HERE, ["h_neck_post"]))]
    piece(HERE, "--finished" in sys.argv, parts, steps, [dict(part="h_neck_post", subtract=["cut_post.stl"])])
    sw = add(*[new[n] for n in new if n != "h_neck_plate"]) ^ box((-30, -30, 409), (30, 30, 430)); sw = add(*[nod(sw.simplify(.02), a) for a in np.arange(-20, 20.1, 1.)]).simplify(.03).minkowski_sum(mf.Manifold.sphere(.34, 8)).simplify(.02); L.save(sw, UP / "head/build/keepout-cover.stl")
    print("   post bodies", [round(q.volume(), 1) for q in post.decompose()]); wire = add(rod((0, -9.5, 0), (0, 0, 1), 2.2, 409.5, 424), rod((0, -15.6, 0), (0, 0, 1), 2.2, 400, 424)); print("   wire way free:", {n: round((m ^ wire).volume(), 3) for n, m in (*new.items(), ("post", post)) if (m ^ wire).volume() > .001} or "yes")
    M = {**new, "post": post, "cheek": frame("h_neck_cheek"), **{n: frame(n) for n in ("h_pitch_ring", "h_pitch_disc", "h_pitch_flange", "h_neck_ring", "h_neck_disc")}}; N = list(M); print("   rest:", [(a, b, round(q.volume(), 2), bnd(q)) for i, a in enumerate(N) for b in N[i + 1:] for q in (M[a] ^ M[b]).decompose() if q.volume() > .003])
    if "--fast" in sys.argv: sys.exit()
    [walls(m, n) for n, m in M.items() if n in new or n == "post"]

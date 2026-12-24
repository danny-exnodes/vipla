"""Neck: ribbed front cover (goes on last, over the window of the neck lock), carbon rear cover with two copper hoses, two rods in the sides of the post.   "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
Z0, FACE = 409.0, 7.56                                                             # top of the neck base; |y| of the faces on the stems
SIDE = {-1: "l", 1: "r"}


def cover(name, s):
    """Part of a neck half between the stems, s = 1 front, -1 rear: body, room of the frame, two split pegs into the holes of the frame."""
    m = skin(name) ^ box((-30, -30, Z0), (30, 30, 430)); F = add(frame("h_neck_post"), frame("h_neck_cheek")); p = Pegs(name)
    for k in (-1, 1): p.split((k * 8.6, s * FACE, 413.2), (0, s, 0))
    return m, add(room(F, (0, s, 0), .06), box((-30, -6.2, 400), (30, 6.2, 430)), box((-30, -FACE, 400), (30, FACE, 418.6))), p


def front():
    m, r, p = cover("h_neck_front", 1); m = biggest(m - r) - box((-1, 10, 422.9), (1, 11.7, 424)) - add(*[box((min(k * 9.3, k * 12), 7, 400), (max(k * 9.3, k * 12), 8.4, 418.6)) for k in (-1, 1)])      # notch in the upper edge, behind the chin; no feather edges
    return m + add(*p.plug), p


HOSE = lambda k, z: np.array([k * (7.2 + 1.8 * (z - 405.6) / 17.6), -10.3 + 1.5 * (z - 405.6) / 17.6, z])      # middle of a hose, as in the skins
HZ = 410.4, 419.6                                                                  # heights of its split peg and its stub
def rear():
    """Behind the hoses the wall is thickened inwards; the wire channel stays free."""
    m, r, p = cover("h_neck_rear", -1); thick = add(*[rod(HOSE(k, 406), HOSE(k, 423) - HOSE(k, 406), 1.95, 0, 20) for k in (-1, 1)]) ^ box((-30, -30, Z0), (30, 30, 423.7)) ^ rod((0, 0, 400), (0, 0, 1), 12.0, 0, 30)
    m = biggest(add(m, thick) - r - add(*[rod(HOSE(k, 404), HOSE(k, 424) - HOSE(k, 404), 1.05, 0, 21) for k in (-1, 1)]) - rod((0, -9.5, 400), (0, 0, 1), 2.2, 0, 30) - add(box((9.2, -20, 400), (20, 0, 430)), box((-20, -20, 400), (-9.2, 0, 430)), *[box((min(k * x, k * 20), -20, a), (max(k * x, k * 20), 0, b)) for k in (-1, 1) for x, a, b in ((8., 400, 411.6), (8.63, 418.7, 420.5), (7.9, 420.5, 424))], box((-20, -FACE, 400), (20, 0, 430)))) - box((3, -10.9, 422.9), (5, -9, 424))
    h = {k: hose(k) for k in (-1, 1)}; hole = add(*[x for k in h for x in (*h[k][1].hole, *h[k][2].hole)])
    return (m - hole) + add(*p.plug), p, h, hole


def hose(k):
    n = "h_neck_hose_" + SIDE[k]; d = HOSE(k, 423) - HOSE(k, 406); m = rod(HOSE(k, 406), d, .95, 0, 20) ^ rod((0, 0, Z0 + .05), (0, 0, 1), 13., 0, 14.65, 180); a, b = Pegs(n), Pegs(n); back = np.array([0, .6, 0])
    a.split(HOSE(k, HZ[0]) + back + [k * .3, 0, 0], (0, -1, 0), 1.6, 3.4); b.plain(HOSE(k, HZ[1]) + back, (0, -1, 0), 1.2, 1.6)
    return m + add(*a.plug, *b.plug), a, b


R0, R1 = np.array([11.2, 5.2, 409.0]), np.array([11.58, 4.3, 419.8])                # line of the right rod
def side_rod(k):
    """Rod in a channel of the stem; split peg low, stub high, both into the post. Gives part, pegs, channel with holes."""
    s = np.array([k, 1, 1]); a, d = R0 * s, L.unit((R1 - R0) * s); n = "h_neck_rod_" + SIDE[k]; l = float(np.linalg.norm(R1 - R0)); at = lambda t: a + d * t; dn = np.array([-k, 0, 0])
    m = mf.Manifold.batch_hull([rod(a, d, .6, .1, l - .1), rod(a + dn * .1, d, .6, .1, l - .1)]); p, q = Pegs(n), Pegs(n)
    p.split(at(1.5) + dn * .4, (k, 0, 0), 1.4, 3.2); q.plain(at(6.7) + dn * .4, (k, 0, 0), 1.2, 1.8)
    ch = mf.Manifold.batch_hull([rod(a + x, d, .7, 0, l) for x in (dn * -5, dn * .12)])
    return (m ^ rod((0, 0, 400), (0, 0, 1), 13., 0, 30, 180)) + add(*p.plug, *q.plug), p, q, ch, add(*p.hole, *q.hole)


if __name__ == "__main__":
    f, pf = front(); r, pr, h, hh = rear(); rods = {k: side_rod(k) for k in (-1, 1)}
    new = {"h_neck_front": f, "h_neck_rear": r, **{"h_neck_hose_" + SIDE[k]: h[k][0] for k in h}, **{"h_neck_rod_" + SIDE[k]: v[0] for k, v in rods.items()}}; new = {n: save(HERE, n, m) for n, m in new.items()}
    groove = rod((0, 0, 406.9), (0, 0, 1), 14, -.4, .4, 180) - rod((0, 0, 406.9), (0, 0, 1), 12.55, -1, 1, 180)      # rib line of the neck base, as on the sleeve below
    cut = add(groove, hh, *[v[3] + v[4] for v in rods.values()]); L.save(cut, HERE / "cut_post.stl"); up = add(*[v[3] for v in rods.values()]) ^ box((5, 0, 416.9), (30, 30, 430)); L.save(up, HERE / "cut_cheek.stl")
    W = lambda n, c, w, r: dict(name=n, body="neck", kind="shell", colour=c, what=w, ref=r)
    parts = [W("h_neck_front", "black", "resin; two split pegs into h_neck_post; comes off for the neck lock", "neck"), W("h_neck_rear", "carbon", "resin; two split pegs into h_neck_post", "neck")] + [W("h_neck_hose_" + s, "gold", "resin; split peg through h_neck_rear into h_neck_post, stub into h_neck_rear", "neck_hose") for s in "lr"] + [W("h_neck_rod_" + s, "gunmetal", "resin; split peg and stub into h_neck_post", "neck") for s in "lr"]
    T = lambda y, z: [[1, 0, 0, 0], [0, 1, 0, round(float(y), 3)], [0, 0, 1, round(float(z), 3)], [0, 0, 0, 1]]
    path = [T(y, 0) for y in np.arange(0, 2, .1)] + [T(y, 0) for y in np.arange(2, 7.6, .5)] + [T(y, -(y - 7.5) * .7) for y in np.arange(8, 13.01, .5)] + [T(y, -3.85) for y in np.arange(14, 71, 1.)]
    steps = [dict(step="rear cover of the neck from behind", parts=["h_neck_rear"], way_out_world=[0, -1, 0], before=["h_helmet"], snap=pr.snap(HERE, ["h_neck_post"]))]
    steps += [dict(step=f"copper hose {'left' if k < 0 else 'right'}, from behind", parts=["h_neck_hose_" + SIDE[k]], way_out_world=[0, -1, 0], before=["h_helmet"], snap=h[k][1].snap(HERE, ["h_neck_post", "h_neck_rear"])) for k in h]
    steps += [dict(step=f"rod {'left' if k < 0 else 'right'} into the side of the neck", parts=["h_neck_rod_" + SIDE[k]], way_out_world=[k, 0, 0], before=["h_helmet"], snap=v[1].snap(HERE, ["h_neck_post"])) for k, v in rods.items()]
    steps += [dict(step="front cover of the neck, last, head nodded up", parts=["h_neck_front"], path=path, pose_deg={"neck_pitch": 20}, after=["h_neck_disc"], snap=pf.snap(HERE, ["h_neck_post"]))]
    piece(HERE, "--finished" in sys.argv, parts, steps, [dict(part="h_neck_post", subtract=["cut_post.stl"]), dict(part="h_neck_cheek", subtract=["cut_cheek.stl"])])
    post = frame("h_neck_post") - cut; print("   post bodies", [round(q.volume(), 1) for q in post.decompose()], "radius over 13:", {n: round((m - rod((0, 0, 400), (0, 0, 1), 13., 0, 30, 180)).volume(), 3) for n, m in new.items()})
    M = {**new, "post": post, "cheek": frame("h_neck_cheek") - up}; N = list(M); print("   rest:", [(a, b, round(q.volume(), 2), bnd(q)) for i, a in enumerate(N) for b in N[i + 1:] for q in (M[a] ^ M[b]).decompose() if q.volume() > .003])
    if "--fast" in sys.argv: sys.exit()
    [walls(m, n) for n, m in M.items()]

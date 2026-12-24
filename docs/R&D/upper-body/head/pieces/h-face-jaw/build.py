"""Jaw group: jaw, two steel struts, lip, chin plate, two round covers. Put together on the bench, then on the visor forward-up, last the covers from the sides.   "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
B = S(); G, GJ, X, Y, Z, vmax, vmin = B.G, B.GJ, B.X, B.Y, B.Z, B.vmax, B.vmin; AX = abs(X)
LO, HI = [-23, 5, 397], [23, 41, 433]
UPW = np.array([0, 0, 1.])
LP = [((k * 8.2, 30.2, 406.9), 3.4) for k in (-1, 1)] + [((k * 13.6, 17.1, 413.4), 3.4) for k in (-1, 1)]       # pegs of the lip, up into the jaw: root, length
CP = [(k * 2.6, 33.65, 403.75) for k in (-1, 1)]                                     # pegs of the chin plate, back into the lip
MP = [((-5.6, 29.5, 402.0), 3.2), ((-5.2, 35.1, 400.3), 2.4)]                      # only for the old piece h-face-mouth: that barrel is a weapon on the shoulder, not a part of the chin (owner, 24 Dec); no holes for it any more
STRUT = lambda k: (np.array([k * 6.3, 34.2, 408.6]), L.unit(np.array([k * 6.1, 37.3, 421]) - [k * 6.3, 34.2, 408.6]))
KEEP = L.load(UP / "head/build/keepout-neck.stl")
mir = lambda f: add(f(-1), f(1))
def chest_room():
    """Front ring of the neck servo in the chest as the head sees it at the lowest nods, 0.3 mm larger: cuts the hidden rear edge of the lip."""
    f = (frame("h_stub_chest") ^ box((-12, 4, 394), (12, 16, 406))).simplify(.03).minkowski_sum(mf.Manifold.sphere(.32, 8)).simplify(.03)
    return add(*[nod(yaw(f, -y), -a) for y in range(-60, 61) for a in np.arange(least(y), least(y) + 6.1, 2)])


def jaw():
    """Shell of 1.1 mm; full depth along the visor opening, 1.8 behind the bolts, ledge under the lip, bosses for the pegs of the lip."""
    s = skin("h_jaw"); rim = (s ^ field(vmax(-B.JAW - 1.0, B.OPEN - 1.5, 12 - Y, 409.5 - Z), LO, HI)) - (guide("GJ", 1.65) ^ box((-30, 0, 420.3), (30, 60, 440)))
    keep = add(mir(lambda k: rod((0, *BOLT), (k, 0, 0), 4.2, 10, 24)) - guide("GJ", 1.8), mir(lambda k: rod(*STRUT(k), 1.35, -3, 4)), box((-5.8, 30, 404.4), (5.8, 45, 412)) - guide("GJ", 2.0))      # 1.1 behind the window
    under = vmax(B.LIP + .1, vmin(vmax(-B.JAW - 1.0, B.JAW - .2, GJ + 1.0), vmax(-B.JAW - 1.0, B.JAW - 2.2, GJ + 1.8)), -(GJ + 2.65), Y - 25.4, 8.9 - AX)
    rear = vmax(vmin(vmax(9.9 - Y, GJ + 1.0), GJ + 1.85), 7.0 - Y, Y - 11.6, 420.0 - Z, Z - 426.0, -(GJ + 2.7))                      # ledge under the side panel
    led = add(field(under, LO, HI, .2, .25), field(vmax(rear, 12 - AX), LO, HI, .2, .25))
    boss = add(*[rod(p, UPW, 1.75, .36, l + .9) for p, l in LP]) ^ guide("GJ", .5)
    boss = boss + (mir(lambda k: rod(*STRUT(k), 1.3, -2.6, 1.2)) ^ guide("GJ", 1.0) ^ box((-30, 0, 406.75), (30, 60, 420)))      # wall behind the holes of the struts
    up = field(B.JAW, LO, HI); boss = boss ^ add(*[up.translate((0, 0, -q)) for q in (0, 2, 4, 6)])                                            # nothing of the inside stands above the upper edge of the jaw
    pads = add(*[rod(p, D30, 1.75, 0, 2.6) for p in JP]) ^ guide("GJ", 1.0) ^ box((-9, 20, 406.95), (9, 50, 420))
    pg = Pegs("h_jaw"); [pg.split(p, D30) for p in JP]; lip = Pegs("h_jaw_lip"); [lip.split(p, -UPW, 2., l) for p, l in LP]
    hole = add(*lip.hole, *[rod((0, *BOLT), (k, 0, 0), 1.1, 12, 22) for k in (-1, 1)], *[rod(*STRUT(k), .62, -7, 3.4) for k in (-1, 1)], add(*[rod(p, UPW, 1.4, -4, .3) for p, _ in LP]) ^ guide("GJ", 1.0))
    pry = mir(lambda k: box((-1, -1, -1), (1, 1, 1)).translate((k * 17.9, 7.6, 421.6)))
    g = add(s - (guide("GJ", 1.1) - keep), rim, led, boss, pads) - hole - pry - KEEP
    return biggest(g - room(L.load(HERE.parent / "h-face-visor/h_visor.stl"), D30)) + add(*pg.plug), pg, lip


def lip(jaw_):
    """Shell of 0.95 mm with a block behind the chin plate; its two round pins stand in the slots of the jaw."""
    s = skin("h_jaw_lip"); front = box((-7.6, 15, 400), (7.6, 40, 409))
    pins = mir(lambda k: rod((0, 27.6, 409.4), (k, 0, 0), 1.15, 8, 20)) ^ s
    stem = field(vmax(abs(Y - 27.6) - .7, Z - 409.4, 405.5 - Z, GJ + .95, -(GJ + 3.0)), LO, HI, .2, .1)
    block = add(box((-7.5, 28.3, 402.0), (7.5, 34.5, 406.3)) ^ field(.2 - B.JAW, LO, HI) ^ field(B.LIP, LO, HI) ^ guide("GJ", 1.0), (box((-4.6, 28.9, 401.0), (4.6, 34.5, 404.7)) - box((-9, -1, -9), (9, 1, 1)).rotate((45, 0, 0)).translate((0, 28.9, 402.4))) ^ guide("GJ", .1), box((-4.6, 28.3, 404.0), (4.6, 34.5, 406.6)) ^ guide("GJ", 1.0))
    posts = add(*[rod(p, UPW, 1.25, -2.2, 0) for p, _ in LP]) ^ guide("GJ", 1.15) ^ field(B.LIP, LO, HI)
    pg = Pegs("h_jaw_lip"); [pg.split(p, -UPW, 2., l) for p, l in LP]; chin = Pegs("h_chin_plate"); [chin.split(p, (0, 1, 0), 1.6, 3.2) for p in CP]
    c = skin("h_chin_plate"); free = add(*[c.translate((0, d, 0)) for d in (0, .12, .5, 1)], *[rod(p, UPW, 1.4, 0, 5) - rod(p, UPW, 1.0, -1, 6) for p, _ in LP])
    g = add(s - (guide("GJ", 1.65) - front), pins, stem, block, posts) - add(*chin.hole) - KEEP - free - chest_room()
    return biggest(g - room(jaw_, -UPW, .09)) + add(*pg.plug), chin


def chin(pg):
    """Solid cover, the pegs stand on its flat back: two pegs back into the lip."""
    s = skin("h_chin_plate")
    return add(s, *pg.plug) - box((2, 31, 399), (4, 32.9, 402.3))


def bolt(k):
    s = "l r".split()[k > 0]; n = "h_jaw_cap_" + s; g = Pegs(n); g.split((k * BX, *BOLT), (k, 0, 0)); s = skin("h_jaw_bolt_" + s)
    base = rod((0, *BOLT), (k, 0, 0), 1.6, BX, 21) ^ guide("G", .5); pry = box((-9, -1, -9), (9, 1, -.15)).rotate((-40, 0, 0)).translate((k * 18, BOLT[0] - 1.6, BOLT[1] - 2.0)) ^ guide("G", .35)
    return n, add(s - pry, base, add(*g.plug) ^ guide("G", .3)), g


def paint(name, *areas):
    """Numbers of the painted areas 1, 2, ... in the attribute bytes of the STL; an area is a field expression, negative = this colour."""
    f = HERE / f"{name}.stl"; b = np.fromfile(f, np.uint8); d = b[84:].view(np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); c = d["v"].mean(1).astype(float); a = np.zeros(len(c), int)
    for i, e in enumerate(areas, 1): a[(B.K.ev(e, c) < 0) & (a == 0)] = i
    d["a"] = a; b.tofile(f); print("   triangles per area", name, np.bincount(a).tolist())


if __name__ == "__main__":
    j, pj, pl = jaw(); l, pc = lip(j); c = chin(pc); new = {}
    for n, m in (("h_jaw", j), ("h_jaw_lip", l), ("h_chin_plate", c)): new[n] = save(HERE, n, m)
    for k in (-1, 1):
        n, m, g = bolt(k); new[n] = save(HERE, n, m); s = "left" if k < 0 else "right"; new["g" + n] = g
        p, d = STRUT(k); low = (new["h_jaw_lip"] + new["h_chin_plate"]) ^ rod(p, d, .6, -8, 0); s0 = max([-7.0] + [float((np.array(q.to_mesh().vert_properties)[:, :3] - p).dot(d).max()) + .1 for q in low.decompose()])      # stands on lip or chin plate
        r = rod(p, d, .6, s0, 9.62); print("   strut from", round(s0, 2)); new["h_visor_strut_" + s[0]] = save(HERE, "h_visor_strut_" + s[0], r)
    paint("h_jaw", vmax(B.WINDOW - .05, GJ + .3, -(GJ + 1.05), 35 - Y), vmax(GJ + 1.0, 405 - Z, 30 - Y, AX - 7.6)); paint("h_jaw_lip", vmax(AX - 4.7, 28 - Y))
    W = lambda n, c, w, r: dict(name=n, body="head", kind="shell", colour=c, what=w, ref=r); grp = ["h_jaw", "h_visor_strut_l", "h_visor_strut_r", "h_jaw_lip", "h_chin_plate"]
    parts = [W("h_jaw", "white", "resin; two split pegs into h_visor, the round covers hold its arms", "jaw") | dict(paint=dict(h_jaw=["white", "jaw"], h_jaw_window=["gunmetal", "jaw"], h_jaw_back=["black", ""])), W("h_jaw_lip", "gunmetal", "resin; four split pegs up into h_jaw", "jaw_lip") | dict(paint=dict(h_jaw_lip=["gunmetal", "jaw_lip"], h_jaw_lip_block=["black", ""])), W("h_chin_plate", "gold", "resin; two split pegs into h_jaw_lip; closes the holes of the struts", "chin_plate"),
             W("h_jaw_cap_l", "gold", "resin; split peg through h_jaw into h_visor", "jaw"), W("h_jaw_cap_r", "gold", "resin; split peg through h_jaw into h_visor", "jaw")] + [dict(W(f"h_visor_strut_{s}", "gunmetal", "steel, plain pin 1.2 mm; stands in h_jaw, held by h_chin_plate and the edge of the helmet", ""), kind="frame") for s in "lr"]
    lock = {"after": ["h_neck_disc", "h_neck_front"]}
    steps = [dict(step="steel strut from below into the jaw, on the bench: " + s, parts=["h_visor_strut_" + s[0]], way_out_world=(-STRUT(k)[1]).round(4).tolist(), against=["h_jaw"], **lock) for k, s in ((-1, "left"), (1, "right"))]
    steps += [dict(step="lip from below into the jaw, on the bench", parts=["h_jaw_lip"], way_out_world=[0, 0, -1], against=["h_jaw", "h_visor_strut_l", "h_visor_strut_r"], snap=pl.snap(HERE, ["h_jaw"]), **lock),
              dict(step="chin plate from the front into the lip, on the bench", parts=["h_chin_plate"], way_out_world=[0, 1, 0], against=["h_jaw", "h_jaw_lip", "h_visor_strut_l", "h_visor_strut_r"], snap=pc.snap(HERE, ["h_jaw_lip"]), **lock),
              dict(step="jaw group onto the visor, up and back", parts=grp, way_out_world=D30.round(4).tolist(), snap=pj.snap(HERE, ["h_visor"]), **lock)]
    steps += [dict(step=f"round cover {'left' if k < 0 else 'right'} through the jaw into the visor", parts=[n], way_out_world=[k, 0, 0], snap=new["g" + n].snap(HERE, ["h_visor"]), **lock) for k, n in ((-1, "h_jaw_cap_l"), (1, "h_jaw_cap_r"))]
    piece(HERE, "--finished" in sys.argv, parts, steps)
    M = {n: m for n, m in new.items() if not n.startswith("g")}; M["h_visor"] = L.load(HERE.parent / "h-face-visor/h_visor.stl"); N = list(M)
    print("   rest:", {(a, b): round(v, 3) for i, a in enumerate(N) for b in N[i + 1:] if (v := (M[a] ^ M[b]).volume()) > .005}, [(a, b, round(q.volume(), 2), bnd(q)) for i, a in enumerate(N) for b in N[i + 1:] for q in (M[a] ^ M[b]).decompose() if q.volume() > .005])
    if "--fast" in sys.argv: sys.exit()
    for n in ("h_jaw", "h_jaw_lip", "h_chin_plate", "h_jaw_cap_l"): outer_kept(M[n], skin(n.replace("cap", "bolt")), n); walls(M[n], n)

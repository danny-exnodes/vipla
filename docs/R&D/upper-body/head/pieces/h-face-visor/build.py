"""Visor: one smooth black glass from cheek to cheek, carrier of the jaw. Four split pegs up into the chin bar.   "$VIPLA_PY" build.py"""
from facekit import *
sys.path.append(str(HERE.parent / "h-helmet-cap")); from hh import trim
B = S(); G, GF, X, Y, Z, vmax, vmin = B.G, B.GF, B.X, B.Y, B.Z, B.vmax, B.vmin; AX = abs(X)
LO, HI = [-23, 9, 405], [23, 43, 434]


SHARP = [(12.1, 33.2, 424.7), (12.2, 24.6, 422.1), (12.2, 31.4, 424), (14.3, 30.2, 428.8)]


def ledge():
    """Under the edge of the helmet, joined to the back of the glass; under the front end of the side panels."""
    h, g = B.HELMET, B.GLASS; top = G + 1.05 + .2 * B.clip((36.5 - Y) / 1.5, 0, 1)                       # the helmet is thinner in front
    front = vmin(vmax(h + .1, -h - 2.3, top, -(G + 2.2)), vmax(h - 1.6, -h - 1.1, G + 1.5, -(G + 3.0)))
    strip = vmax(g - 1.5, -g - 1.5, G + 2.3, -(G + 3.2), 428.7 - Z)
    return vmax(vmin(vmax(front, 22.6 - Y), strip), .35 - B.JAW, Z - 431.9)                       # above: ledge of the helmet itself


def plane(x, t, pts):
    """Rib of thickness t at x, outline (y, z)."""
    return mf.Manifold.batch_hull([rod((0, *q), (1, 0, 0), .3, x - t / 2, x + t / 2, 16) for q in pts])


def visor():
    v = skin("h_visor") - field(vmax(B.JAW - 1.7, GF + 1.5, 5.5 - AX), LO, HI); top = box((-12.1, 28.8, 423.92), (12.1, 40, 440))              # 1.05 thick along the jaw, whose rim passes behind; top = room of the chin bar
    v = v + field(ledge(), LO, HI, .2, .25)
    plate = mf.Manifold.batch_hull([rod((k * x, y, 0), (0, 0, 1), r, 422.45, 423.92) for k in (-1, 1) for x, y, r in ((7.8, 32.2, 2.2), (1.9, 35, 2.1))])
    ribs = [plane(k * 3.2, 1.6, q) for k in (-1, 1) for q in (((33.5, 412.8), (33.5, 423.6), (45, 423.6), (45, 412.8)),)] + [plane(k * 7.8, 1.6, ((31.2, 416.5), (30.6, 419), (30.6, 423.6), (45, 423.6), (45, 416.5))) for k in (-1, 1)]
    inner = add(plate, box((-5.2, 33.2, 416.5), (5.2, 34.4, 423)), *ribs) ^ guide("G", 1.9) ^ guide("GF", 1.9)
    up = Pegs("h_visor")
    for k in (-1, 1): up.split((k * 7.8, 32.2, 423.92), (0, 0, -1)).split((k * 1.9, 35., 423.92), (0, 0, -1))
    # bosses for the front pegs of the jaw, tabs behind its cheeks for the pegs of the bolts
    boss = add(*[rod(p, -D30, 1.95, .15, 5.0) for p in JP], *[mf.Manifold.batch_hull([rod(p, -D30, 1.95, 1.2, 5.0), rod((p[0], 34.2, 413.8), (1, 0, 0), 1.0, -1.5, 1.5)]) for p in JP], *[mf.Manifold.batch_hull([rod((p[0], y, z), (1, 0, 0), .7, -.8, .8) for y, z in ((33.6, 412.6), (33.6, 415.5), (40, 415.5), (40, 412.6))]) for p in JP]) ^ box((-5.2, 20, 400), (5.2, 45, 430)) ^ guide("GF", 1.6)
    tab = lambda k: add(mf.Manifold.batch_hull([rod((0, *BOLT), (k, 0, 0), 2.5, 13.6, 18.5), rod((0, 20.2, 422.6), (k, 0, 0), 2.6, 13.6, 18.5)]), mf.Manifold.batch_hull([rod((0, 20.2, 422.6), (k, 0, 0), 2.6, 13.6, 17.4), rod((0, 24.6, 424.4), (k, 0, 0), 2.4, 12.2, 18)]))
    tabs = add(tab(-1), tab(1)) ^ guide("GJ", 1.95); tabs = add(tabs ^ field(B.JAW + .45, LO, HI), tabs ^ guide("G", 3.0) ^ field(.3 - B.JAW, LO, HI), tabs ^ guide("G", 3.35), tabs ^ guide("GF", 1.7) ^ field(vmax(1.9 - B.JAW, B.GLASS + .3), LO, HI))      # last: into the back of the glass
    v = add(v, inner, boss, tabs) - top + add(*up.plug)
    jaw = Pegs("jaw"); [jaw.split(p, D30) for p in JP]; bolt = Pegs("bolt"); [bolt.split((k * BX, *BOLT), (k, 0, 0)) for k in (-1, 1)]
    v = v - add(*jaw.hole, *bolt.hole, *[rod(p, D30, 2.15, -.15, 4) for p in JP]) - KEEP() - box((-1, 29, 423.1), (1, 30.9, 424)) - add(*[box((min(k * 9.4, k * 12.3), 28.6, 423.15), (max(k * 9.4, k * 12.3), 31.4, 424)) for k in (-1, 1)])      # last: notch to pry the visor off
    return trim(v, [(k * x, y, z) for k in (-1, 1) for x, y, z in SHARP]), up


if __name__ == "__main__":
    v, up = visor(); v = save(HERE, "h_visor", v); parts = [dict(name="h_visor", body="head", kind="shell", colour="black", what="resin, polished: black glass; four split pegs up into the chin bar of h_skull; carries the jaw", ref="visor")]
    steps = [dict(step="visor from below, four pegs into the chin bar", parts=["h_visor"], way_out_world=[0, 0, -1], snap=up.snap(HERE, ["h_skull"]))]
    piece(HERE, "--finished" in sys.argv, parts, steps)
    sk = frame("h_skull"); print("   rest overlap skull", round((v ^ sk).volume(), 3), "helmet", round((v ^ L.load(HERE.parent / "h-helmet-cap/h_helmet.stl")).volume(), 2), "gap", round(v.min_gap(L.load(HERE.parent / "h-helmet-cap/h_helmet.stl"), 2), 2))
    if "--fast" in sys.argv: sys.exit()
    outer_kept(v, skin("h_visor"), "visor"); walls(v, "visor")

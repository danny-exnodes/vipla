"""Visor with its two gold plates: carrier of the face, four split pegs up into the chin bar.   "$VIPLA_PY" build.py"""
from facekit import *
B = S(); G, GV, X, Y, Z, vmax, vmin = B.G, B.GV, B.X, B.Y, B.Z, B.vmax, B.vmin; AX = abs(X)
LO, HI = [-19, 9, 405], [19, 41, 431]


def ledge():
    """Under the edge of the helmet (depth 1.05 to 1.9) and under the lower half of the side panel strip (1.65 to 2.5), each with a web down to the visor."""
    h, p = B.HELMET, B.PANEL
    front = vmin(vmax(h + .1, -h - 2.3, G + 1.05, -(G + 1.9)), vmax(h + .1, -h - 1.1, G + 1.05, -(G + 3.7)))
    strip = vmin(vmax(p + .1, -p - 1.1, G + 1.65, -(G + 2.5)), vmax(p + .1, -p - .9, G + 1.65, -(G + 3.7)))
    return vmin(vmax(front, 32.2 - Y), vmax(strip, 23.6 - Y, Y - 31.4, .35 - B.JAW, .35 - h))


def visor():
    v = skin("h_visor"); top = box((-13, 28.8, 423.92), (13, 40, 440))              # top = room of the chin bar
    v = v - (guide("GV", 3.0) ^ box((-4.3, 0, 411.8), (4.3, 60, 421)))
    v = v + field(ledge(), LO, HI, .2, .25)
    plate = mf.Manifold.batch_hull([rod((k * x, y, 0), (0, 0, 1), r, 422.45, 423.92) for k in (-1, 1) for x, y, r in ((7.8, 32.2, 2.2), (1.9, 35, 2.1))])
    plate = add(plate, box((-5.2, 33.2, 416.5), (5.2, 34.4, 423)), *[mf.Manifold.batch_hull([rod((k * 7.8, 32.2, 0), (0, 0, 1), 2.2, 422.45, 423.92), rod((k * 8.3, 30.4, 0), (0, 0, 1), 1.2, 418.5, 421)]) for k in (-1, 1)]) ^ guide("G", 2.1)
    plate = add(plate ^ guide("G", 3.45), plate ^ field(vmax(vmin(B.HELMET, B.PANEL) + .4, 440 - Z - 40), LO, HI))      # in the opening nothing stands before the face
    up = Pegs("h_visor")
    for k in (-1, 1): up.split((k * 7.8, 32.2, 423.92), (0, 0, -1)).split((k * 1.9, 35., 423.92), (0, 0, -1))
    # bosses for the front pegs of the jaw, tabs behind its cheeks for the pegs of the bolts
    boss = add(*[rod(p, -D30, 1.95, .15, 5.0) for p in JP], *[mf.Manifold.batch_hull([rod(p, -D30, 1.95, 1.2, 5.0), rod((p[0], 33.6, 413.5), (1, 0, 0), .8, -1.5, 1.5)]) for p in JP]) ^ box((-4.9, 20, 400), (4.9, 45, 430))      # flat sides: the struts stand beside
    tab = lambda k: add(mf.Manifold.batch_hull([rod((0, *BOLT), (k, 0, 0), 2.5, 13.6, 18.5), rod((0, 20.2, 422.6), (k, 0, 0), 2.6, 13.6, 18.5)]), mf.Manifold.batch_hull([rod((0, 20.2, 422.6), (k, 0, 0), 2.6, 13.9, 16.6), rod((0, 23.6, 424.0), (k, 0, 0), 2.2, 11.8, 16.2)]))
    tabs = add(tab(-1), tab(1)) ^ guide("GJ", 1.95); tabs = add(tabs ^ field(B.JAW + .45, LO, HI), tabs ^ guide("G", 3.35))              # nothing of the tabs shows in the opening
    v = add(v, plate, boss, tabs) - top + add(*up.plug)
    jaw = Pegs("jaw"); [jaw.split(p, D30) for p in JP]; bolt = Pegs("bolt"); [bolt.split((k * BX, *BOLT), (k, 0, 0)) for k in (-1, 1)]
    gold = Pegs("gold"); [gold.split((k * GX, *GP), (k, 0, 0), 1.6, 3.2) for k in (-1, 1)]
    v = add(v, *[rod((k * GX, *GP), (-k, 0, 0), 1.75, .1, 4.15) for k in (-1, 1)]) - add(*[room(skin("h_visor_plate_" + s), (-k, 0, 0), .1) for k, s in ((-1, "l"), (1, "r"))])
    v = v - add(*jaw.hole, *bolt.hole, *gold.hole, *[rod(p, D30, 2.15, -.15, 4) for p in JP]) - L.load(UP / "head/build/keepout-neck.stl") - box((-1, 29, 423.1), (1, 30.9, 424)) - add(*[box((min(k * 9.4, k * 12.3), 28.6, 423.15), (max(k * 9.4, k * 12.3), 31.4, 424)) for k in (-1, 1)])      # last: notch to pry the visor off
    return v, up


GP, GX = (32.45, 415.75), 6.1                                                       # peg of the gold plates: (y, z), |x| of the root
def gold(k):
    """Plate of the visor; its pocket stops turning, one split peg holds it."""
    n = "h_visor_plate_" + "l r".split()[k > 0]; s = skin(n); g = Pegs(n); g.split((k * GX, *GP), (k, 0, 0), 1.6, 3.2)
    core = rod((0, *GP), (k, 0, 0), .8, GX - .1, GX + 1.) ^ box((-20, 30.9, 414), (20, 34, 417.6)) ^ guide("G", 2.5)
    return n, (s - rod((0, *GP), (k, 0, 0), 1.1, 2, GX)) + core + add(*g.plug), g


if __name__ == "__main__":
    v, up = visor(); v = save(HERE, "h_visor", v); parts = [dict(name="h_visor", body="head", kind="shell", colour="black", what="resin; four split pegs up into the chin bar of h_skull; carries the jaw and the gold plates", ref="visor")]
    steps = [dict(step="visor from below, four pegs into the chin bar", parts=["h_visor"], way_out_world=[0, 0, -1], snap=up.snap(HERE, ["h_skull"]))]; new = {}
    for k in (-1, 1):
        n, m, g = gold(k); new[n] = save(HERE, n, m); parts.append(dict(name=n, body="head", kind="shell", colour="gold", what="resin; split peg into h_visor, pocket stops turning", ref="visor"))
        steps.append(dict(step=f"gold plate {'left' if k < 0 else 'right'}", parts=[n], way_out_world=[k, 0, 0], snap=g.snap(HERE, ["h_visor"])))
    piece(HERE, "--finished" in sys.argv, parts, steps)
    if "--fast" in sys.argv: sys.exit()
    outer_kept(v, skin("h_visor"), "visor"); walls(v, "visor"); [walls(m, n) for n, m in new.items()]
    sk = frame("h_skull"); print("   rest overlap skull", round((v ^ sk).volume(), 3), "plates", [round((v ^ m).volume(), 3) for m in new.values()], "helmet skin", round((v ^ L.load(UP / "skins/head/alt/stl/h_helmet.stl") - guide("G", .95)).volume(), 2))

"""Dark cheek behind each shoulder with its gold disc. The drum of the frame and the cheek filled the same room: the drum keeps a smooth field D round the shoulder ring, with a flat rim behind the cheek as ledge, the cheek is the shell round it.
"$VIPLA_PY" build.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "t-back-plates"))
from common import *
HERE = pathlib.Path(__file__).resolve().parent
T, FACE = 1.15, -41.4                                                               # wall; plane of the feet on t_chest_core
AX, EARS, WIRE = (-8.3, 374.4), ((5., 383.), (-26., 385.), (8.5, 360.5), (-28.3, 362.6)), (-25., 356.)
circ = lambda c, r, n=96: mf.CrossSection.circle(r, n).translate(c)
rnd = lambda s, d: s.offset(d, mf.JoinType.Round, 2, 96)
ext = J.ext                                                                         # outline in (y, z), along x
PINS = [((-35.2, 361.6), (-31.3, 362.0)), ((14.3, 361.8), (11.2, 361.3)), ((-14.0, 391.9), (-12.4, 386.6))]      # pegs (y, z) and where their bosses grow from


def field():
    d = circ(AX, 15.6) + circ(WIRE, 4.1)
    for e in EARS: d += circ(e, 3.8)
    d = rnd(rnd(d, 26), -26); return rnd(rnd(d, -1.5), 1.5)


def disc_frame():
    p = S.on(S.SKIN + 1.0, ("K", -39.3, 378.7))[0]; e = .5; g = np.array([(ev(S.SKIN, [p + e * d]) - ev(S.SKIN, [p - e * d]))[0] for d in np.eye(3)]); return p, g / np.linalg.norm(g)


def drum(D, dish):
    ring = lambda a: ext(a, -46, -40); big = mf.CrossSection.square((120, 120), True).translate(AX)
    fill = ext(D - circ(AX, 15.4) - circ(WIRE, 2.7), -44., FACE)
    ribs = mf.CrossSection.batch_boolean([mf.CrossSection.square((60, 1.2)).translate((0, -.6)).rotate(a).translate(AX) for a in np.arange(0, 360, 20)], mf.OpType.Add)
    pock = rnd(D, -1.2) - circ(AX, 16.4) - circ(WIRE, 3.6) - ribs
    for e in EARS: pock -= circ(e, 2.6)
    pock = mf.CrossSection.batch_boolean([q for q in rnd(rnd(pock, -.45), .45).decompose() if q.area() > 3], mf.OpType.Add)
    cut = add(ext(big - D, -46, -42.35), ext(big - rnd(D, 2.5), -46, FACE + .01), solid(vmax(-(dish + T + .12), X + 41.0), [-46, -46, 334], [-40, 28, 404]) - ext(D, -50, -30), ext(pock, -46, -42.7), *[J.cyl(2.05, -46, FACE + .01, *p) for p, _ in PINS])
    return fill, cut


def main():
    D = field(); print("D", np.round(D.bounds(), 1)); white = vmin(S.Rlow, S.Rback, S.Rbreast, RCOLLAR)
    edge = abs(X) - 43.6 - clip((hypot(Y - AX[0], Z - AX[1]) - 33.8) * .7, 0, 5); dish = vmax(S.SKIN + 1.0, edge)
    core = solid(vmax(dish + T, -(dish + 5)), [-50, -50, 326], [-28, 32, 404]); s = skin("t_cheek"); g = s - core - ext(rnd(D, .35), -60, -30)
    p, n = disc_frame(); inside = solid(vmax(dish + .3, .35 - white), [-50, -52, 366], [-28, -28, 392], .25)
    cyl = lambda t0, t1, r, off=np.zeros(3): rod(p + n * t0 + off, p + n * t1 + off, r, n=96); q = Peg("t_cheek_disc", "t_cheek", p - n * 1.45, -n, (0, 0, 1), 2.0, 3.6); u = 2.5 * q.M[:3, 1]
    boss = (add(cyl(-2.6, .5, 4.9), cyl(-5.75, -2.5, 2.4)) ^ inside) - cyl(-1.5, 6, 3.9); hole = add(q.j.socket_cut, cyl(-6.5, -5.0, 1.05), cyl(-2.7, -1.4, .57, u))
    pegs = [Peg("t_cheek", "t_chest_core", (FACE, *a), (1, 0, 0), (0, 0, 1)) for a, _ in PINS]
    feet = add(*[J.cyl(1.7, -42.9, FACE, *a) for a, _ in PINS])
    g = biggest(add(g, boss, feet, *[k.j.plug for k in pegs]) - hole, 1.5)
    zb = min(v[1] for pol in rnd(D, .35).to_polygons() for v in pol if abs(v[0] - AX[0]) < 2); g -= J.box((-45, AX[0] - 1, zb - 1.0), (-40, AX[0] + 1, zb + .5))      # pry notch, 2 mm wide, at the drum; the arm hides it
    save(g, HERE / "t_cheek.stl"); d = add(skin("t_cheek_disc"), cyl(-1.45, -1.0, 1.4), q.j.plug, cyl(-2.4, -1.0, .5, u)); save(d, HERE / "t_cheek_disc.stl")
    fill, cut = drum(D, dish); save(fill, HERE / "drum_fill.stl"); save(cut, HERE / "drum_cut.stl")
    b = add(*[ext(mf.CrossSection.batch_hull([circ(a, 1.9), circ(c, 1.9)]), FACE, -36.5) for a, c in PINS]) - add(*[J.cyl(1.85, -50, -30, *e) for e in EARS]) - J.cyl(12.95, -50, -30, *AX)
    M = lambda k: k + k.mirror((1, 0, 0)); save(M(b), HERE / "bosses.stl"); save(M(add(*[k.j.socket_cut for k in pegs])), HERE / "holes.stl"); print("cheek", round(s.volume()), "->", round(g.volume()), "disc", round(d.volume()), "bosses", round(b.volume()))
    f = HERE / "piece.json"; o = {"finished": json.loads(f.read_text(encoding="utf-8")).get("finished", False) if f.exists() else False,
         "parts": [{"name": "t_cheek", "file": "t_cheek.stl", "body": "chest", "copies": 2, "kind": "shell", "colour": "carbon", "what": "resin; shell 1.15 round the ribbed disc, three split pegs into t_chest_core", "ref": "armhole_liner"},
                   {"name": "t_cheek_disc", "file": "t_cheek_disc.stl", "body": "chest", "copies": 2, "kind": "shell", "colour": "gold", "what": "resin; split peg and round key into t_cheek"}],
         "frame_edits": [{"part": "t_drum", "add": ["drum_fill.stl"], "subtract": ["drum_cut.stl"]}, {"part": "t_chest_core", "add": ["bosses.stl"], "subtract": ["holes.stl"]}],
         "steps": [{"step": "cheek from outside until it clicks, before the arm", "parts": ["t_cheek"], "way_out_world": [-1, 0, 0], "after": known("t_back", "t_lower", "t_breast", "t_collar"), "snap": [snap("t_cheek", pegs, "t_chest_core")]},
                   {"step": "gold disc into the cheek until it clicks", "parts": ["t_cheek_disc"], "way_out_world": n.round(6).tolist(), "snap": [snap("t_cheek_disc", [q], "t_cheek")]}]}
    f.write_text(json.dumps(o, indent=1), encoding="utf-8"); measure([*pegs, q], HERE)
    if "--thin" in sys.argv: check_thin(g, "t_cheek"); check_thin(d, "t_cheek_disc")


if __name__ == "__main__": main()

"""Side panel of the abdomen (left; the right one is its mirror image): shell of 1.1 mm, goes on from the side with three split pegs along x: one in the disc of the side plate between the rods, two in a rib that grows out of the base plate to the rear.
    "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "t-belly-plates"))
from bellylib import *
N = "t_abdomen_side"
PEGS = [((12.9, 304.8), -33., -29.5), ((-8., 297.6), -28.4, -23.), ((-17.6, 308.), -25., -20.2)]          # (y, z), plane between pad and boss, root of the boss
X = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0.]])                         # outline (y, z) along x


def prism_x(c, x0, x1): return c.extrude(x1 - x0).transform(X).translate((x0, 0, 0))
def chain(*p):
    o = mf.CrossSection()
    for a, b in zip(p, p[1:]): o += mf.CrossSection.batch_hull([mf.CrossSection.circle(r, 48).translate((y, z)) for y, z, r in (a, b)])
    return o
def pad_x(lump, y, z, x, r):
    """Pad of radius r from the plane x (inside) out to the shell."""
    t = tm(lump); o = [[60, y + a * r, z + c * r] for a, c in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]; h = t.ray.intersects_location(o, [[-1., 0, 0]] * 9, multiple_hits=False)[0][:, 0]
    return add(bar((x, y, z), (h.min() - .02, y, z), r) - (lump.translate((-40, 0, 0)) + lump.translate((-1.2, 0, 0))), bar((x, y, z), (-60, y, z), r) ^ lump)


if __name__ == "__main__":
    tick = lambda n: None
    m = load(SKIN / f"{N}.stl"); s, P = shell(m, (0, -2)); E, hole, boss = [], [], [prism_x(chain((9, 293.6, 1.5), (0, 293.6, 1.6), (-8, 297.2, 2.2), (-17.6, 308., 2.2)), -24.6, -22.2)]
    tick('shell'); rod, piston = load(FRAME / "t_side_rod.stl"), load(FRAME / "t_side_piston.stl")
    for (y, z), x, root in PEGS:
        g, cut, e = peg((x, y, z), (1, 0, 0), (0, 0, 1)); E.append({**e, "part": N}); hole.append(cut); s = add(s, pad_x(m, y, z, x, 2.2), g); boss.append(bar((root, y, z), (x + .05, y, z), 2.2))
    tick('pads'); s -= add(grown(rod, .15), *[grown(piston, .15).translate((-v, 0, 0)) for v in np.arange(0, 4.1, .8)])      # free of both rods; in front of the piston the edge gives way outwards
    tick('rods'); s = no_knife(s, (-40, 9, 308), (-28, 20, 320)); s = no_knife(s, (-40, 9, 290), (-28, 20, 308))
    tick('knife'); post = load(FRAME / "t_chest_core.stl") ^ box((-16, -34, 336), (-6, -24, 350)); post = mf.Manifold.batch_hull([post.hull().translate([float(v) for v in d]) for d in BALL * .45])      # rear rail of the chest, at crunch 15 it meets the upper rear tip
    s -= add(*[turn_crunch(post, a) for a in np.arange(6, 16.1, 1.)])
    s -= box((-34.4, -1, 290), (-28, 1, 295))                                       # pry notch, inner half of the lower rim
    tick('post'); s = save(HERE, N, s); kept(P, s, N); bad = thin(s, N); pegs_measured(HERE, E)
    tick('measured'); core = load(FRAME / "t_abdomen_core.stl"); b = add(*boss); b = add(b, b.mirror((1, 0, 0))); h = add(*hole); h = add(h, h.mirror((1, 0, 0))); save_tool(HERE, "boss", b); save_tool(HERE, "holes", h); new = add(core, b) - h; thin(new, "core")
    print("  core:", round(core.volume()), "->", round(new.volume()), "bodies", len(new.decompose()), "clash core, rod, piston", [round((s ^ q).volume(), 3) for q in (new, rod, piston)], "gap rod, piston", [round(s.min_gap(q, 2), 2) for q in (rod, piston)])
    write(HERE, dict(finished=True, parts=[dict(name=N, body="abdomen", kind="shell", colour="black", what="resin, painted black; three split pegs, two of them in a rib of the core", ref="belly_core", copies=2)],
                     frame_edits=[dict(part="t_abdomen_core", add=["boss.stl"], subtract=["holes.stl"])],
                     steps=[dict(step="side panel of the abdomen from the side, three split pegs", parts=[N], way_out_world=[-1, 0, 0], before=["t_lower"], snap=[snap(N, "t_abdomen_core", E)])]))

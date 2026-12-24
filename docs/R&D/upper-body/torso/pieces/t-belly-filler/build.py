"""Dark curved panel between belly plates and side plate (added piece, left and right): closes the view into the frame below the strut, with a fin behind belly plate 1 up into the arch of the chest and a skirt down to the belt. Three split pegs, all along W.
Dark wings on t_waist_ring behind the belt (they stay with the pelvis) close the gap below the skirt. Also the cut that keeps t_waist_ring 0.3 mm away from roll_cover.
    "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "t-belly-plates"))
from bellylib import *
N = "t_waist_filler"; W = np.array([-.5, .8660254, 0])                              # way out, to the front and outside
WALL = [(-12.2, 29.2), (-20.4, 25.7), (-26.5, 24.4), (-31., 24.7)]; Z = (292., 310.)         # middle line of the wall (x, y), 1.1 thick
FIN = [(-11.3, 32.8), (-16.8, 30.5), (-20.1, 29.)]; FIN_TOP = [*FIN, (-24.4, 27.3)]      # fin behind belly plate 1; above the hose it is wider
SKIRT = [(-12.2, 29.2), (-20.4, 25.7), (-25.4, 22.9), (-28.4, 18.)]                # inside the belt, radius under 31 round the waist axis
WING = [(-9.6, 31.7), (-14., 31.7), (-21., 29.2), (-29., 23.), (-33.2, 13.)]        # on the bracket of t-belly-low
PEGS = [((-15.2, 26.6, 308.5), 4.), ((-25.6, 22.9, 308.5), 5.), ((-27.2, 22.8, 294.6), 6.5)]             # place on the plane between pad and boss, length of the boss
FOOT = (-20.55, 28.0, 293.6); HOSE = (-21.4, 25.9, 311.9)                          # bosses of the hose, pass under and over the wall


def wall(line, z0, z1, r=.55):
    """Upright wall along a line of (x, y), 2 r thick."""
    c = mf.CrossSection()
    for a, b in zip(line, line[1:]): c += mf.CrossSection.batch_hull([mf.CrossSection.circle(r, 32).translate(p) for p in (a, b)])
    return c.extrude(z1 - z0).translate((0, 0, z0))


def way(m, r, to=9., step=.5):
    """Room that m needs while the panel moves out along W; m thickened by r."""
    g = grown(m, r); return add(*[g.translate([float(v) for v in -W * t]) for t in np.arange(0, to, step)])


def pelvis_room(r=.42, step=3):
    """What stands on the pelvis above z 279, swept over waist yaw -30..30."""
    p = [load(LOW / f"{n}.stl") for n in ("belt_white", "belt_liner")]; p += [q.mirror((1, 0, 0)) for q in p]; p += [load(PIECES / "t-belly-low" / f"{n}.stl") for n in ("bracket", "t_belly_3")] + [wing()]
    g = grown(add(*p) ^ box((-60, -60, 279), (60, 60, 300)), r); o = []
    for a in np.radians(np.arange(-30, 30.1, step)): c, s = np.cos(a), np.sin(a); o.append(g.transform(np.array([[c, -s, 0, 7.58 * s], [s, c, 0, 7.58 - 7.58 * c], [0, 0, 1, 0.]])))
    return add(*o)


def wing():
    """With the same arm as the bracket of t-belly-low, so that it reaches into the ring by itself."""
    q = add(wall(WING, 283., 288.2, .6), box((-10.8, 17.5, 284.2), (-8.4, 33, 288.2))); return add(q, q.mirror((1, 0, 0)))


def ring_cut():
    """Corner of the front tabs of t_waist_ring above roll_cover."""
    q = box((-12, 18.5, 280), (-9.62, 21.5, 282.86)); return add(q, q.mirror((1, 0, 0)))


def panel(core):
    ramp = lambda a, b: mf.Manifold.batch_hull([wall(a, 307., 308.2), wall(b, 311.4, 312.6, .5)])
    s = add(wall(WALL, *Z), ramp(WALL[:2], FIN[::2]), wall(FIN, 311.4, 343., .5), wall(FIN_TOP, 327., 343., .5)); low = wall(SKIRT, 288.75, 292.25)
    s = add(s - box((-40, 0, 280), (0, 60, 292)), low); u = lambda p, r: bar(np.array(p) - W * 8, np.array(p) + W * 12, r)
    return biggest(s - way(core, .15) - pelvis_room() - u(FOOT, 2.5) - u(HOSE, 2.5) - box((-20.5, 20, 291.1), (-16.6, 35, 294.2)))


if __name__ == "__main__":
    core = load(FRAME / "t_abdomen_core.stl"); others = add(*[load(PIECES / p / "boss.stl") for p in ("t-belly-plates", "t-belly-side")])
    s = panel(add(core, others) ^ box((-40, 5, 285), (0, 45, 350))); thin(s, "panel without pegs"); E, hole, boss = [], [], []
    ray = lambda p: next(t for t in np.arange(0, 9, .05) if (bar(p + W * t, p + W * (t + .05), .05) ^ s).volume() > 0)
    for p, L in PEGS:
        p = np.array(p, float); t = ray(p); g, cut, e = peg(p, -W, (0, 0, 1)); E.append({**e, "part": N}); hole.append(cut); s = add(s, bar(p, p + W * (t + .9), 1.65), g); boss.append(bar(p - W * L, p - W * .05, 2.2)); up = np.array([0, 0, 1.3 if p[2] > 300 else 0]); boss[-1] = add(boss[-1], bar(p - W * L + up, p - W * .4 + up, 1.6)); print("  pad", round(t, 2))
    s -= box((-32, 20, 299), (-30.6, 30, 301))                                        # pry notch in the outer end, behind the piston
    s = save(HERE, N, s); thin(s, N); pegs_measured(HERE, E)
    print("  bosses in the core, mm3:", [round((q ^ core).volume(), 1) for q in boss]); mir = lambda q: add(q, q.mirror((1, 0, 0))); b, h = mir(add(*boss)), mir(add(*hole)); save_tool(HERE, "boss", b); save_tool(HERE, "holes", h)
    ring = add(load(FRAME / "t_waist_ring.stl"), load(PIECES / "t-belly-low/bracket.stl")); save_tool(HERE, "wing", wing()); save_tool(HERE, "ring_cut", ring_cut()); r2 = add(ring, wing()) - ring_cut(); thin(r2, "ring"); print("  ring", round(ring.volume()), "->", round(r2.volume()), "bodies", len(r2.decompose()), "gap to roll_cover", round(r2.min_gap(load(LOW / "roll_cover.stl"), 2), 3), "to belt_white", round(r2.min_gap(load(LOW / "belt_white.stl"), 3), 2), "to belly 3", round(wing().min_gap(load(PIECES / "t-belly-low/t_belly_3.stl"), 3), 2))
    new = add(core, others, b) - h; thin(new, "core"); [print("    clash at", np.round(q.bounding_box(), 1), round(q.volume(), 2)) for q in (s ^ new).decompose()]; print("  core +", round(b.volume()), "clash", round((s ^ new).volume(), 3), "piston", round((s ^ load(FRAME / "t_side_piston.stl")).volume(), 3), "gap", round(s.min_gap(load(FRAME / "t_side_piston.stl"), 3), 2))
    for f in ("t-belly-plates/t_belly_1", "t-belly-plates/t_belly_2", "t-belly-side/t_abdomen_side"): print("  gap to", f, round(s.min_gap(load(PIECES / f"{f}.stl"), 5), 2))
    write(HERE, dict(finished=True, parts=[dict(name=N, body="abdomen", kind="shell", colour="black", what="resin, carbon-weave surface; added panel, three split pegs into the core", cover="hides the open frame between belly plates and side panel", copies=2)],
                     frame_edits=[dict(part="t_abdomen_core", add=["boss.stl"], subtract=["holes.stl"]), dict(part="t_waist_ring", add=["wing.stl"], subtract=["ring_cut.stl"])],
                     steps=[dict(step="dark panel beside the belly, three split pegs, before the armour of the chest", parts=[N], way_out_world=W.tolist(), before=["t_belly_1", "t_arch_lip"], snap=[snap(N, "t_abdomen_core", E)])]))

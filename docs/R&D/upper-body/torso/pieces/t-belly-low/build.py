"""Belly plate 3 (body pelvis): shell of 1.1 mm on three split pegs in a bracket that is added to t_waist_ring. It comes off to the front by itself; no part of the lower body is changed.
    "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "t-belly-plates"))
from bellylib import *
N, FACE = "t_belly_3", 37.5                                                          # plane between pads and bosses
PEGS = [(-9.6, 286.2), (9.6, 286.2), (0, 274.6)]


def bracket():
    """Two arms from the front tabs of the waist ring over the waist servo, a cross bar and a post in front of the pelvis frame (its front face is y 30)."""
    arms = add(*[box((min(s * 8.4, s * 10.8), 17.5, 284.2), (max(s * 8.4, s * 10.8), 33, 288.2)) for s in (1, -1)])
    return add(arms, box((-10.8, 30.3, 284.2), (10.8, 33, 287.4)), box((-2.4, 30.3, 272.4), (2.4, 33, 287.4)), *[bar((x, 30.4, z), (x, FACE - .05, z), 2.2) for x, z in PEGS])


if __name__ == "__main__":
    m = load(SKIN / f"{N}.stl"); s, P = shell(m, (0, 8)); E, hole = [], []
    for x, z in PEGS:
        g, cut, e = peg((x, FACE, z), (0, -1, 0), (1, 0, 0)); E.append({**e, "part": N}); hole.append(cut); s = add(s, pad_y(m, x, z, FACE, 2.2), g)
    b = (m ^ box((-40, 0, 278), (-10, 60, 280))).bounding_box()[1]; s -= box((-40, b - 5, 278), (-12, b + .8, 280))      # pry notch in the rear end of the left rim
    s = save(HERE, N, s); kept(P, s, N); thin(s, N); pegs_measured(HERE, E)
    ring = load(FRAME / "t_waist_ring.stl"); a = bracket(); save_tool(HERE, "bracket", a); save_tool(HERE, "holes", add(*hole)); new = add(ring, a) - add(*hole); thin(new, "t_waist_ring with bracket")
    print("  ring:", round(ring.volume()), "->", round(new.volume()), "bodies", len(new.decompose()))
    for f in sorted(LOW.glob("*.stl")):
        o = load(f)
        for q, w in ((s, N), (new, "ring")):
            for k, r in (("", o), (" mirrored", o.mirror((1, 0, 0)))):
                v = (q ^ r).volume(); g = q.min_gap(r, .6)
                if (v > 0 or g < .3) and not (w == "ring" and (ring ^ r).volume() + 1e-3 > v and ring.min_gap(r, .6) <= g + 1e-3): print(f"  {w} x {f.stem}{k}: {v:.3f} mm3, gap {g:.2f}")
    write(HERE, dict(finished=True, parts=[dict(name=N, body="pelvis", kind="shell", colour="carbon", what="resin, carbon-weave surface; three split pegs into the bracket of t_waist_ring", ref="belly_plate_3", copies=1)],
                     frame_edits=[dict(part="t_waist_ring", add=["bracket.stl"], subtract=["holes.stl"])],
                     steps=[dict(step="lower belly plate from the front onto the bracket of the waist ring, three split pegs", parts=[N], path=[[[1, 0, 0, 0], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]] for y, z in ((0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 1), (7, 2.2), (8, 3.5), (12, 8), (40, 30))], after=["t_waist_cover_disc"], snap=[snap(N, "t_waist_ring", E)])]))

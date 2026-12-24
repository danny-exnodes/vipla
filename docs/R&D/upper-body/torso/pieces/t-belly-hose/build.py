"""Orange hose with a grey sleeve beside the belly plates (added piece, left and right). The hose is a stiff printed rod on two split pegs along W; the sleeve is an open ring that clips on from the front, a key on the back of the hose sits in its slit.
    "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "t-belly-plates"))
from bellylib import *
H, S = "t_waist_hose", "t_hose_sleeve"; W = np.array([-.5, .8660254, 0]); R = 1.4
LINE = [(-26.2, 23.4, 324.), (-22.2, 27.2, 312.), (-22.1, 28.9, 308.8), (-21.4, 29.3, 295.6), (-21.3, 29.3, 291.5)]
PEGS = [np.array([-22.2, 27.2, 311.9]) - W * 1.5, np.array([-21.35, 29.3, 293.6]) - W * 1.5]; BOSS = [5.6, 6.]
A, B = np.array(LINE[2]), np.array(LINE[3]); U = unit(B - A); LONG = float(np.linalg.norm(B - A)); INNER, OPEN, RO = 1.15, 1.0, 2.4      # sleeve seat on the hose, half width of the slit, outer radius


if __name__ == "__main__":
    ball = lambda p, r: mf.Manifold.sphere(r, 48).translate(tuple(map(float, p))); P = [np.array(p, float) for p in LINE]
    hose = add(*[bar(p, q, R) for p, q in zip(P, P[1:])], *[ball(p, R) for p in P[:-1]])
    F = np.c_[unit(np.cross(U, np.cross(W, U))), np.cross(U, unit(np.cross(U, np.cross(W, U)))), U, A]               # sleeve frame: x = way out, z = down the hose
    z0, z1 = .9, LONG - .7; ring = lambda r, a, b: mf.Manifold.cylinder(b - a, r, r, 64).translate((0, 0, a)); put = lambda m: m.transform(F)
    hose = hose - put(ring(5, z0, z1) - ring(INNER, z0 - 1, z1 + 1)); hose = add(hose, put(box((-1.75, -.75, z0 - .3), (0, .75, z1 + .3))))
    grip = INNER + .05; slit = box((-5, -OPEN, z0 - 1), (0, OPEN, z1 + 1)); body = ring(RO, z0 + .1, z1 - .1)
    body = add(body ^ box((-9, -9, z0 + 1.6), (9, 9, z1 - 1.6)), ring(RO - .35, z0 + .1, z1 - .1), ring(RO, z0 + .1, z0 + .9), ring(RO, z1 - .9, z1 - .1))      # two turned rings at each end
    sleeve = put(body - ring(grip, z0 - 1, z1 + 1) - slit); half = np.degrees(np.arcsin(OPEN / grip)); bend = grip - OPEN; Rm = (grip + RO) / 2; strain = round(100 * 2 * (RO - grip) * bend / (3 * np.pi * Rm ** 2), 2); print(f"  sleeve: slit {2 * OPEN} on {2 * INNER}, bend {bend:.2f} per side, strain {strain} %")
    E, hole, boss = [], [], []
    for p, L in zip(PEGS, BOSS): g, cut, e = peg(p, -W, (0, 0, 1)); E.append({**e, "part": H}); hole.append(cut); hose = add(hose, bar(p, p + W * 1.5, 1.4), g); boss.append(bar(p - W * L, p - W * .05, 2.2))
    hose = save(HERE, H, hose); sleeve = save(HERE, S, sleeve); thin(hose, H); thin(sleeve, S); pegs_measured(HERE, E)
    core = load(FRAME / "t_abdomen_core.stl"); print("  bosses in the core, mm3:", [round((q ^ core).volume(), 1) for q in boss]); mir = lambda q: add(q, q.mirror((1, 0, 0)))
    save_tool(HERE, "boss", mir(add(*boss))); room = grown(load(HERE / f"{H}.stl") ^ box((-40, 20, 309), (-10, 40, 316)) ^ bar(PEGS[0] - W * .02, PEGS[0] + W * 9, 9.), .1); save_tool(HERE, "holes", mir(add(*hole, room)))
    new = add(core, mir(add(*boss))) - mir(add(*hole, room)); thin(new, "core"); print("  clash hose, sleeve with core", [round((q ^ new).volume(), 3) for q in (hose, sleeve)], "hose x sleeve", round((hose ^ sleeve).volume(), 3))
    for f in ("t-belly-filler/t_waist_filler", "t-belly-plates/t_belly_1", "t-belly-plates/t_belly_2"): o = load(PIECES / f"{f}.stl"); print("  gap to", f, [round(q.min_gap(o, 5), 2) for q in (hose, sleeve)])
    part = lambda n, c, w: dict(name=n, body="abdomen", kind="shell", colour=c, what=w, cover="added: hose and cylinder of the concept", copies=2)
    write(HERE, dict(finished=True, parts=[part(H, "gold", "resin, painted orange; stiff rod, two split pegs into the core"), part(S, "gunmetal", "resin; open ring, clips on the hose")],
                     frame_edits=[dict(part="t_abdomen_core", add=["boss.stl"], subtract=["holes.stl"])],
                     steps=[dict(step="hose beside the belly, two split pegs", parts=[H], way_out_world=W.tolist(), after=["t_waist_filler"], before=["t_belly_1", "t_arch_lip"], snap=[snap(H, "t_abdomen_core", E)]),
                            dict(step="sleeve onto the hose from the front, its slit opens", parts=[S], way_out_world=F[:, 0].tolist(), before=["t_belly_1", "t_arch_lip"], snap=[dict(part=S, hook="open ring", bend_mm=round(bend + .02, 2), strain_percent=strain, overlap_between=[[S, H]])])]))

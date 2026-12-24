"""Inner side of the left forearm below the elbow, in the window between the white shells: grey cylinder, two steel rods, copper and black hose. One printed part with paint areas, two steel rods 1.6 mm.
    "$VIPLA_PY" build.py        -> the STL files and piece.json beside it.  mm; frame of the wrist servo: x along the forearm to the hand, -y = out of the window, z = away from the body"""
import importlib.util, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("hand", HERE.parent / "a-hand-hand/build.py"); H = importlib.util.module_from_spec(_s); _s.loader.exec_module(H); H.HERE = HERE        # its helpers, writing here
import json, math, os, numpy as np, manifold3d as mf
J, MW, UB, add, load, grown = H.J, H.MW, H.UB, H.add, H.load, H.grown

AY, AZ, R = -10.2, 4.5, 3.3                                 # axis and radius of the grey cylinder
PEGS, FOOT = (-20.5, -8.), -11.35                           # x of the two split pegs; plane in which they start
RR, ROD = 7.45, .8                                          # distance of rods and hoses from the wrist axis, radius
Z = dict(black=4.9, rod_1=2.5, rod_2=.1, copper=-2.3)       # place of each across the window
X0, X1, END = 4.0, 27.9, 28.2                               # the four lines run from the nose to the clamp above the lower ring
turn = lambda *p: add(*[J.cone(a, b, x0, x1, AY, AZ) for (x0, a), (x1, b) in zip(p, p[1:]) if x1 > x0])                       # solid of revolution about the cylinder axis, (x, r)
at = lambda z: (-math.sqrt(RR ** 2 - z ** 2), z)
line = lambda z, x0, x1, r=ROD, n=32: J.cyl(r, x0, x1, *at(z), n)
def arc(r0, r1, z0, z1, x0, x1): return (J.cyl(r1, x0, x1) - J.cyl(r0, x0 - 1, x1 + 1)) ^ J.box((x0, -20, z0), (x1, -3.7, z1))


def shapes():
    """-> {area: solid} of the printed part before clearance, rods"""
    cyl = turn((-26.5, 2.5), (-26.1, 2.9), (-24.9, 2.9), (-24.9, R), (-15.2, R), (-14.9, 3.), (-14.5, 3.), (-14.2, R), (-6.2, R), (-5.9, 3.), (-5.5, 3.), (-5.2, R), (-3.2, R), (.8, 2.5), (3.2, 2.3)) + J.box((-24.9, AY, AZ - R), (-3.2, -7.2, AZ + R))      # straight flanks down to the cradle
    rings = add(*[J.cyl(R + .12, a, b, AY, AZ) for a, b in ((-24.4, -23.2), (-12.6, -11.4), (-4.4, -3.6))])
    nose = mf.Manifold.batch_hull([J.cyl(2.3, 1., 3.2, AY, AZ), arc(6.6, 8.95, -.6, 6.1, 4., 5.)]) + arc(5.95, 8.95, -3.3, 6.1, X0, 9.2)
    back = arc(5.95, 6.6, -3., 5.7, X0, END); clamp = arc(5.95, 8.95, -3.3, 6.1, END - 3.2, END) + add(*[arc(8.2, 9.2, a, b, END - 3.2, 31.2) + arc(6.6, 9.2, a, b, END - .8, END) for a, b in ((-3.7, -1.), (3.6, 6.1))])      # two lips over the lower ring, the rods pass between them
    ribs = add(*[line(Z["black"], x, x + .5, ROD + .2) for x in np.arange(10.5, 24.5, 1.5)])
    return dict(gunmetal=cyl + nose, light=rings, black=back + clamp + line(Z["black"], X0, END) + ribs, copper=line(Z["copper"], 9.2, END - 3.2))


def painted(m, ids, f):
    """STL whose attribute bytes hold the number of the paint area: ids = original ids of the solids 1, 2, ...; all other faces are area 0"""
    q = m.transform(MW[:3]).to_mesh(); V, T, run = np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), np.asarray(q.run_index) // 3; a = np.zeros(len(T), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); a["v"] = V[T]
    own = np.repeat(np.asarray(q.run_original_id), np.diff(run)); a["a"] = np.select([own == i for i in ids], range(1, len(ids) + 1), 0)
    t = f.with_suffix(".tmp"); t.write_bytes(bytes(80) + np.uint32(len(a)).tobytes() + a.tobytes()); os.replace(t, f); print("  triangles per area", np.bincount(a["a"]).tolist())


def main():
    H.low_priority(); A = {n: m.as_original() for n, m in shapes().items()}; frame = load(UB / "arm/frame/stl/a_forearm.stl"); post = load(UB / "arm/frame/stl/a_wrist_post.stl")
    S = J.split_pegs(PEGS[1] - PEGS[0], 2.0, 4.0); M = np.eye(4); M[:3, 0], M[:3, 2], M[:3, 3] = (0, 1, 0), (1, 0, 0), (PEGS[0], FOOT, AZ); M[:3, 1] = np.cross(M[:3, 2], M[:3, 0])
    U = np.eye(4); U[:3, 0], U[:3, 1], U[:3, 2] = (0, 1, 0), (0, 0, 1), (1, 0, 0)                                         # library frame -> pointing along y
    up = lambda r, y0, y1, x, z: J.move(J.cyl(r, y0, y1, z, x), U)
    boss = add(*[up(2., -11.25, -6.6, x, AZ) for x in PEGS]); seats = J.box((-28.4, -9.5, -2), (-7.2, -7.1, 11.8)) - boss                     # the two old seats of the cradle go, two bosses come
    room = add(J.box((-24, AY, AZ - 2.4), (-4.2, 0, AZ + 2.4)), J.cyl(2.4, -24, -4.2, AY, AZ)) - add(*[J.box((x - 2.7, -20, -5), (x + 2.7, FOOT, 15)) for x in PEGS])       # hollow and open to the cradle
    free = add(grown(frame - seats, .1), J.cyl(5.9, 3, 40), J.cyl(7.85, -5, 3.4), room, J.box((-40, -7.2, -20), (3, 20, 20)))
    free += add(*[grown(load(H.SK / f"{n}.stl"), .1) for n in ("forearm_shell_front", "forearm_strip", "forearm_shell_inner")])      # room for the shells of the forearm
    rods = {n: line(Z[n], 6., X1) for n in ("rod_1", "rod_2")}; hole = add(*[line(Z[n], 5.9, 40, ROD + .06) for n in rods])
    pin = up(.8, -8.6, -6.75, 29.8, -2.35); peghole = up(.9, -9.5, -6.65, 29.8, -2.35); pry = J.box((-15, -8., 0), (-13, -7, 3))
    whole = add(*A.values()) - free - hole - pry + J.move(S.parts["pegs"], M) + pin
    whole = max(whole.decompose(), key=lambda m: m.volume())
    name, area = "a_fore_piston", dict(gunmetal=["gunmetal", "forearm_frame"], light=["light", "forearm_frame"], black=["black", "forearm_frame"], copper=["gold", "arm_hose"])
    painted(whole, [A[n].original_id() for n in ("light", "black", "copper")], HERE / f"{name}.stl"); print(f"  {name} {whole.volume():.1f} mm3, {len(whole.decompose())} body")
    for n, m in rods.items(): H.save(m, f"a_fore_{n}")
    H.save(boss, "bosses"); H.save(seats, "old_seats"); H.save(add(J.move(S.cut["host"], M), *[up(1.05, -12, -11, x, AZ) for x in PEGS], peghole), "holes")
    pegs = H.peg_length.measured(J.peg_entries(S, MW @ M, name), HERE)
    for q in pegs: print("  peg planned", q["L"], q["strain_design"], "% measured", q["free_length_mm"], q["strain"], "%")
    snap = [dict(part=name, hook="split pegs (2)", bend_mm=S.bends[0]["bend_mm"], strain_percent=max(q["strain"] for q in pegs), overlap_between=[[name, "a_forearm"]])]
    row = lambda n, colour, what, **k: dict(name=n, body="forearm", kind="frame", colour=colour, what=what, **k); d = lambda *v: [round(float(x), 4) for x in MW[:3, :3] @ v]; both = [f"a_fore_{n}" for n in rods]
    out = dict(finished="--finished" in sys.argv, parts=[row(name, "gunmetal", "resin, painted; two split pegs into the wrist cradle, one plain peg into the lower ring; keeps the two rods", paint=area), *[row(n, "steel", f"steel, plain rod 1.6 mm, {X1 - 6:.1f} long; lies between the nose of a_fore_piston and the lower ring") for n in both]],
               frame_edits=[dict(part="a_forearm", add=["bosses.stl"], subtract=["old_seats.stl", "holes.stl"])],
               steps=[dict(step="two steel rods from below into the grey cylinder (bench)", parts=both, way_out_world=d(1, 0, 0), against=[name], before=["a-fore-shell"]), dict(step="grey cylinder with rods and hoses into the window of the forearm", parts=[name, *both], way_out_world=d(0, -1, 0), snap=snap, before=["a-fore-shell"])])
    (HERE / "piece.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__": main()

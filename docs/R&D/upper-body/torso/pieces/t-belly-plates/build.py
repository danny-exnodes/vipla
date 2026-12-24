"""Belly plates 1 and 2 (body abdomen): shells of 1.1 mm on three split pegs each. Plate 1 goes on first and carries the ledge behind the top edge of plate 2, so plate 2 comes off alone (it covers the waist lock).
    "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from bellylib import *
import scipy.ndimage as nd
from scipy.interpolate import griddata
C, T = (0, 8), 1.1
PEGS = {"t_belly_1": [((-9.45, 309.6), 38.3, 32.5), ((9.45, 309.6), 38.3, 32.5), ((0, 321.), 39., 27.)],      # (x, z), plane between pad and boss, root of the boss in the frame
        "t_belly_2": [((-9.45, 294.6), 36., 30.), ((9.45, 294.6), 36., 30.), ((0, 301.2), 37.8, 31.)]}
NOTCH = {"t_belly_1": 318., "t_belly_2": 298.}                                       # z of the pry notch, 2 mm wide and 0.8 deep in the rear end of the left rim


def back_face(lumps, x0, x1, z0, z1, h=.4):
    """y of the back of the plates over (x, z), the gap between them filled, smooth and never in front of the true back."""
    xs, zs = np.arange(x0, x1 + h, h), np.arange(z0, z1 + h, h); g = np.stack(np.meshgrid(xs, zs, indexing="ij"), -1).reshape(-1, 2); Y = np.full(len(g), np.nan)
    for m in lumps:
        hit, ray, _ = tm(m).ray.intersects_location(np.c_[g[:, 0], np.full(len(g), 10.), g[:, 1]], np.tile([0, 1., 0], (len(g), 1)), multiple_hits=False); Y[ray] = np.fmin(Y[ray], hit[:, 1])
    k = ~np.isnan(Y); Y[~k] = griddata(g[k], Y[k], g[~k], "nearest"); Y = Y.reshape(len(xs), len(zs)); return xs, zs, np.minimum(Y, nd.gaussian_filter(nd.minimum_filter(Y, 5), 1.))


def main():
    L = {n: load(SKIN / f"{n}.stl") for n in PEGS}; S, P, E, boss, hole = {}, {}, {}, [], []
    for n, m in L.items():
        s, P[n] = shell(m, C, T); E[n] = []
        for (x, z), y, root in PEGS[n]:
            g, cut, e = peg((x, y, z), (0, -1, 0), (1, 0, 0)); E[n].append({**e, "part": n}); s = add(s, pad_y(m, x, z, y, 2.2), g)
            boss.append(bar((x, root, z), (x, y - .05, z), 2.2)); hole.append(cut)
        z = NOTCH[n]; b = (m ^ box((-40, 0, z - 1), (-10, 60, z + 1))).bounding_box()[1]; S[n] = s - box((-40, b - 5, z - 1), (-15, b + .8, z + 1))
    # ledge of plate 1 behind the top edge of plate 2, 0.1 behind its back
    one, two = L["t_belly_1"], L["t_belly_2"]; xs, zs, Y = back_face([one, two], -16.6, 16.6, 299., 309.4); q = np.linspace(-16.2, 16.2, 55); low, top = edge(one, q, 0), edge(two, q, 1)
    band = lambda a, b, y0=0, y1=60: prism_y(np.r_[np.c_[q, a], np.c_[q, b][::-1]], y0, y1)
    Yb = Y - .1 - .85 * np.sqrt(1 + sum(v ** 2 for v in np.gradient(Y, .4)))                      # 0.85 square to the sheet
    sweep = add(*[one.translate((0, -v, 0)) for v in (0, .5, 1., 1.5)])
    led = add(sheet(xs, zs, Yb, Y - .1) ^ band(top - 2.3, low + 1.7), sheet(xs, zs, Yb, Y + 1.4) ^ band(low, low + 1.7) ^ sweep) - bar((0, 20, 301.2), (0, 60, 301.2), 2.6)
    S["t_belly_1"] = add(S["t_belly_1"], led)
    return S, P, E, boss, hole


if __name__ == "__main__":
    S, P, E, boss, hole = main()
    for n, m in S.items(): S[n] = save(HERE, n, m); kept(P[n], S[n], n); thin(S[n], n); pegs_measured(HERE, E[n])
    core = load(FRAME / "t_abdomen_core.stl"); b = add(*boss); save_tool(HERE, "boss", b); save_tool(HERE, "holes", add(*hole)); new = add(core, b) - add(*hole)
    print("  frame:", core.volume(), "->", round(new.volume()), "clash plates x frame", [round((S[n] ^ new).volume(), 3) for n in S], "plate x plate", round((S["t_belly_1"] ^ S["t_belly_2"]).volume(), 4), "gap", round(S["t_belly_1"].min_gap(S["t_belly_2"], 2), 3))
    part = lambda n, w: dict(name=n, body="abdomen", kind="shell", colour="carbon", what=w, ref=n.replace("belly_", "belly_plate_")[2:], copies=1)
    write(HERE, dict(finished=True, parts=[part("t_belly_1", "resin, carbon-weave surface; three split pegs into the keel, ledge behind plate 2"), part("t_belly_2", "resin, carbon-weave surface; three split pegs into the keel, comes off alone, covers the waist lock")],
                     frame_edits=[dict(part="t_abdomen_core", add=["boss.stl"], subtract=["holes.stl"])],
                     steps=[dict(step="upper belly plate from the front, three split pegs", parts=["t_belly_1"], way_out_world=[0, 1, 0], snap=[snap("t_belly_1", "t_abdomen_core", E["t_belly_1"])]),
                            dict(step="middle belly plate from the front over the waist lock, three split pegs", parts=["t_belly_2"], way_out_world=[0, 1, 0], after=["t_waist_cover_disc"], snap=[snap("t_belly_2", "t_abdomen_core", E["t_belly_2"])])]))

"""Collar of the chest in one piece: shell of 1.1 mm, four split pegs on posts of the deck, from above. Lies over the ledges of t_back and t_breast.   "$VIPLA_PY" build.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "t-back-plates"))
from common import *
HERE = pathlib.Path(__file__).resolve().parent
T, E0, RIM = 1.1, .95, 1.0
w = clip((Y + 2) / 10, 0, 1); t_ = clip((370 - Z) / 16, 0, 1); sk = S.TOP * (1 - w) + (S.BREAST - 2.6 * t_ * t_ * (3 - 2 * t_) + .5 * clip((Z - 366) / 6, 0, 1)) * w      # as in skins/torso/build.py
_y = np.linspace(-32, 30, 200); rim = kit.interp(Y, _y, np.interp(_y, [-28, -20, -12, -5, 0, 9, 16, 24], [417.2, 417.6, 415.8, 412.2, 408.8, 402.2, 397, 391]), 2)
neck = S.lookup2(X, Y, S.poly_table([np.r_[[(18.7 * np.sin(a), -18.7 * np.cos(a)) for a in np.linspace(-1.75, 1.75, 40)], [(18.2, 9), (15.8, 16.5), (11.6, 23), (6, 27), (0, 28.2), (-6, 27), (-11.6, 23), (-15.8, 16.5), (-18.2, 9)]]], h=.12, margin=40, smooth=.5))
RB, RF = S.half(S.Rback), S.half(S.Rbreast)
LO, HI = [-47, -46, 388], [47, 32, 420]
PEGS = [Peg("t_collar", "t_chest_core", (k * x, y, z), (0, 0, -1), s) for k in (-1, 1) for x, y, z, s in ((33.6, -6.5, 399.0, (0, 1, 0)), (17., -23.4, 406.6, (1, 0, 0)))]


def main():
    g = skin("t_collar"); t = E0 + (T - E0) * clip((-RCOLLAR - 3.6) / 1, 0, 1) + .25 * clip(1.8 - abs(Z - rim + 3.4), 0, 1) * clip(-10 - Y, 0, 1)      # thicker behind the line below its upper edge
    lat = vmin(RCOLLAR + RIM, RB - .6, RF - 3.4, 37.5 - abs(X))                      # turned edge all round, but not over the ledges of the plates nor at the arm
    core = solid(vmax(sk + t, -(sk + 4), Z - rim + RIM, RIM - neck, S.HEAD + RIM, lat), LO, HI)
    shell = g - core; print("shell", round(shell.volume()))
    feet = add(*[p.foot(9.) for p in PEGS]) ^ solid(vmax(sk + .5, S.HEAD + .5), LO, HI)
    g = biggest(add(shell, feet, *[p.j.plug for p in PEGS]), 1.0)
    g0 = g; g = biggest(g - J.box((-1, -22.9, 412), (1, -19, 414.6)), .1); print('notch', round(g0.volume() - g.volume(), 2))      # pry notch, 2 mm wide, in the lower edge of the neck opening behind the neck, seen only with the head off
    save(g, HERE / "t_collar.stl")
    save(add(*[rod(p.o + p.d * .02, p.o + p.d * 8, 2.0) + rod(p.o + p.d * 7.9, (p.o[0], p.o[1], 381.9), 2.0, 2.25 if abs(p.o[0]) > 30 else 2.6) for p in PEGS]), HERE / "posts.stl"); save(add(*[p.j.socket_cut for p in PEGS]), HERE / "holes.stl")
    save(solid(vmax(sk - .3, S.half(RCOLLAR) - .4, -(sk + 3.4), 38 + X), [-47, -46, 388], [-36, 20, 412]), HERE / "drum_cut.stl"); print("t_collar", round(g.volume()))
    f = HERE / "piece.json"; d = {"finished": json.loads(f.read_text(encoding="utf-8")).get("finished", False) if f.exists() else False, "parts": [{"name": "t_collar", "file": "t_collar.stl", "body": "chest", "kind": "shell", "colour": "white", "what": "resin; shell 1.1, four split pegs into posts of t_chest_core", "ref": "collar", "copies": 1}],
         "frame_edits": [{"part": "t_chest_core", "add": ["posts.stl"], "subtract": ["holes.stl"]}, {"part": "t_drum", "subtract": ["drum_cut.stl"]}],
         "steps": [{"step": "collar from above until it clicks", "parts": ["t_collar"], "way_out_world": [0, 0, 1], "after": known("t_back", "t_breast"), "snap": [snap("t_collar", PEGS, "t_chest_core")]}]}
    f.write_text(json.dumps(d, indent=1), encoding="utf-8"); measure(PEGS, HERE)
    if "--thin" in sys.argv: check_thin(g, "t_collar")


if __name__ == "__main__": main()

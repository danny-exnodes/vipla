"""Two back plates of the chest: shells of 1.1 mm with a turned edge, ledges under collar and cheek, three split pegs on posts of the frame.   "$VIPLA_PY" build.py"""
from common import *
HERE = pathlib.Path(__file__).resolve().parent
T, RIM = 1.1, 1.0
sk, RB, RC, RL = S.SKIN, S.Rback, RCOLLAR - S.GAP, S.Rline + .1                  # RC < 0 = under the collar, RL < 0 = above the flank line
collar_skin = S.TOP * (1 - clip((Y + 2) / 10, 0, 1)) + S.SKIN * clip((Y + 2) / 10, 0, 1)
LO, HI = [-46, -53, 326], [-9, 0, 409]
E0 = .95                                                                            # thickness over the ledges of the neighbours


def shell():
    g = skin("t_back"); t = E0 + (T - E0) * clip((-RL - 3.6) / 1.0, 0, 1)
    core = solid(vmax(sk + t, RB + .78, S.BORDER + RIM, RIM - RC, -(sk + 4)), LO, HI)
    core += solid(vmax(sk + 2.1, S.Rhole - 3, Z - 353.9, -(sk + 4)), LO, HI)              # up to here the ledge of t_lower runs under the cheek
    # ledge under the collar: 0.1 below its inner face, reaches 2.6 mm under it
    led1 = solid(vmax(collar_skin + E0 + .1, -(collar_skin + E0 + .95), RC - 1.2, -(RC + 3.0), RB + .1, S.BORDER + .5, S.HEAD + 1.2, 394.6 - Z), LO, HI, .2)
    # ledge under the cheek (inner face of the cheek at 2.15 below the skin)
    led2 = solid(vmax(sk + 2.25, -(sk + 3.1), RB - 2.7, S.Rhole - 1.3, .5 - RC, RL + .5, abs(X) - 42.2, Y + 18, 354 - Z), LO, HI, .2)
    p = S.on(sk + 1.0, ("K", -39.3, 378.7))[0]                                       # room for the seat of the gold disc of the cheek
    return g - core, led1, led2 - rod(p + [2.4, 4.3, -.6], p - [2.4, 4.3, -.6], 5.3, n=96)


# contact plane of the pegs; posts stand on the frame
A, B, C = (-19., -45.4, 346.3), (-27.5, -45.3, 374.), (-17.5, -46.4, 376.)
PEGS = [Peg("t_back", "t_chest_core", p, (0, 1, 0), s) for p, s in ((A, (0, 0, 1)), (B, (1, 0, 0)), (C, (0, 0, 1)))]


def main():
    g, l1, l2 = shell(); print("shell", round(g.volume()), "ledges", round(l1.volume()), round(l2.volume()))
    outer = solid(vmax(sk + .5, RB + .3), LO, HI)                                   # feet of the pegs end inside the wall
    feet = add(*[p.foot(6.) for p in PEGS]) ^ outer
    g = biggest(add(g, l1, l2, feet, *[p.j.plug for p in PEGS]), 1.0)
    g -= J.box((-29, -17.6, 402), (-27, -10, 407)) ^ solid(vmax(collar_skin + .6, -(RC + 4), RC + 1.6), LO, HI)      # pry notch, 2 mm wide, in the ledge under the collar
    save(g, HERE / "t_back.stl")
    a, b, c = PEGS; post = add(a.post(16.5), rod((-19, -28.95, 346.3), (-13.95, -28.95, 346.3), 2.0), mf.Manifold.sphere(2.0, 48).translate((-19, -28.95, 346.3)), *[rod(p.o + p.d * .02, p.o + p.d * 9, 2.0) + rod(p.o + p.d * 8.9, (p.o[0], -27.0, p.o[2]), 2.0, 2.5) for p in (b, c)])
    cut = add(*[p.j.socket_cut for p in PEGS]); M = lambda q: q + q.mirror((1, 0, 0))
    save(M(post), HERE / "posts.stl"); save(M(cut), HERE / "holes.stl")
    save(solid(vmax(vmin(vmax(sk - .3, RB - .4), vmax(sk + 1.9, RB - 3.1)), -(sk + 3.5), 38 + X), [-47, -53, 326], [-36, 2, 409]) + J.box((-45, -40, 393.1), (-41, 2, 400)) + J.box((-45, -40, 387), (-41, -29, 400)), HERE / "drum_cut.stl")      # the drum of the frame reached through the plate and into its way
    print("t_back", round(g.volume()), "mm3; posts", round(post.volume()))
    d = {"finished": False, "parts": [{"name": "t_back", "file": "t_back.stl", "body": "chest", "copies": 2, "kind": "shell", "colour": "white", "what": "resin; shell 1.1, three split pegs into posts of t_chest_core, ledges under collar and cheek", "ref": "back_plate"}],
         "frame_edits": [{"part": "t_chest_core", "add": ["posts.stl"], "subtract": ["holes.stl"]}, {"part": "t_drum", "subtract": ["drum_cut.stl"]}],
         "steps": [{"step": "back plate from behind onto three posts until it clicks", "parts": ["t_back"], "way_out_world": [0, -1, 0], "after": known("t_lower"), "snap": [snap("t_back", PEGS, "t_chest_core")]}]}
    f = HERE / "piece.json"; d["finished"] = json.loads(f.read_text(encoding="utf-8")).get("finished", False) if f.exists() else False; f.write_text(json.dumps(d, indent=1), encoding="utf-8")
    measure(PEGS, HERE); "--thin" in sys.argv and check_thin(g, "t_back")


if __name__ == "__main__": main()

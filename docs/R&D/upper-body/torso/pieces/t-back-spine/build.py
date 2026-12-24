"""Spine region: dark screen between the two rear rails (hides the open frame and the white insides of the front armour) and two pairs of copper hoses beside the column.   "$VIPLA_PY" build.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "t-back-plates"))
from common import *
from scipy.interpolate import CubicSpline
HERE = pathlib.Path(__file__).resolve().parent
box = J.box; both = lambda g: g + g.mirror((1, 0, 0))
SCREEN = [Peg("t_spine_screen", "t_chest_core", p, (0, 1, 0), s) for p, s in (((-6.6, -29.95, 353.25), (1, 0, 0)), ((6.6, -29.95, 353.25), (1, 0, 0)), ((0, -27.4, 381.6), (1, 0, 0)))]
HOSE = [Peg("t_spine_hose", "t_chest_core", p, (0, 1, 0), (0, 0, 1)) for p in ((-12.2, -34.0, 362.2), (-12.2, -34.0, 380.8))]
LINES = [[(-14.2, -26.5, 400.5), (-13.9, -30, 397.6), (-12.6, -35.2, 391.8), (-10.2, -40.8, 381), (-8.6, -44.4, 370), (-8.4, -46.0, 359), (-9.2, -45.2, 349), (-9.8, -43.0, 341.5), (-10.0, -39.6, 337.8), (-10.0, -35.5, 336.6)],
         [(-11.8, -26.5, 401.0), (-11.5, -30.2, 397.8), (-10.0, -35.4, 392.2), (-7.4, -42.5, 381.5), (-5.6, -45.9, 370), (-5.4, -47.0, 359), (-6.4, -46.0, 349), (-7.2, -43.8, 342), (-7.5, -41.0, 338.2), (-7.6, -36.0, 337.8)]]


def screen():
    """Sheet of 0.95 mm in three steps: in the opening above the cross bar, behind the bar, behind the feet of the rails. Slot for the spine wire at |x| < 2.8."""
    up = box((-9.9, -30.2, 355.35), (9.9, -29.25, 379.6)) - both(box((-11, -32, 373.4), (-9.35, -28, 378.7))) + box((-2.4, -30.2, 379), (2.4, -29.25, 383.6)) + both(box((-9.4, -31.1, 355.35), (-2.8, -29.25, 356.4)))
    mid = both(box((-9.4, -31.1, 345.6), (-2.8, -30.15, 356.4))); low = both(box((-9.4, -32.25, 345.6), (-2.8, -30.15, 346.6)) + box((-9.4, -32.25, 337.0), (-2.8, -31.3, 346.6)))
    tail = mf.Manifold.batch_hull([box((-10, -32.25, 330), (10, -31.3, 331)), box((-15, -32.25, 334.5), (15, -31.3, 338)), box((-7, -32.25, 328.2), (7, -31.3, 330))]) - box((-1.2, -40, 326), (1.2, -30, 329.6))
    side = skin("t_abdomen_side"); side = side.simplify(.05) ^ box((-40, -40, 318), (0, -20, 335)); side = both(add(*[side.translate(tuple(.5 * np.array(d))) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]))
    tail -= add(*[lib.put(side, lib.rot((0, 7.58, 323.5), (1, 0, 0), -a)) for a in np.arange(-26, 16.1, 1.)])      # the side panels of the abdomen pass here when the chest bends
    feet = [p.foot(b, r) for p, b, r in zip(SCREEN, (.6, .6, 2.6), (1.7, 1.7, 1.7))]; notch = box((-1, -31, 378.7), (1, -28, 380)) - SCREEN[2].foot(6, 2.4)
    return biggest(add(up, mid, low, tail, *feet, *[p.j.plug for p in SCREEN]) - notch, .1)


def tube(P, r=.95):
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; Q = CubicSpline(s, P)(np.linspace(0, s[-1], 60)); b = [mf.Manifold.sphere(r, 28).translate(tuple(q)) for q in Q]
    return add(*[mf.Manifold.batch_hull(b[i:i + 2]) for i in range(len(b) - 1)]), Q


def hose():
    (a, A), (b, B) = map(tube, LINES); g = [a, b]
    for p in HOSE:
        z = p.o[2]; u, v = (Q[np.argmin(abs(Q[:, 2] - z))] for Q in (A, B)); k = p.o - p.d * 1.2; g += [p.foot(1.2, 1.6), rod(p.o - p.d * .6, u, 1.35, 1.0), bar(u, v, .8), p.j.plug]
    return biggest(add(*g), .1)


def main():
    s, h = screen(), hose(); save(s, HERE / "t_spine_screen.stl"); save(h, HERE / "t_spine_hose.stl")
    boss = add(*[rod(p.o + p.d * .02, p.o + p.d * 4.9, 2.0) for p in SCREEN[:2]], rod(SCREEN[2].o + SCREEN[2].d * .02, SCREEN[2].o + SCREEN[2].d * 5, 1.75), box((-10.4, -28, 352), (10.4, -26.4, 355.2)), *[p.post(6.5, 1.9) for p in HOSE], *[p.post(6.5, 1.9).mirror((1, 0, 0)) for p in HOSE])
    slot = both(box((-9.75, -31, 351), (-2.5, -29.95, 355.21)))                      # the cross bar goes 0.8 forward beside the wire: room for the screen
    cut = add(slot, *[p.j.socket_cut for p in SCREEN], *[both(p.j.socket_cut) for p in HOSE]); save(boss, HERE / "bosses.stl"); save(cut, HERE / "holes.stl"); print("screen", round(s.volume()), "hose", round(h.volume()))
    f = HERE / "piece.json"; d = {"finished": json.loads(f.read_text(encoding="utf-8")).get("finished", False) if f.exists() else False,
         "parts": [{"name": "t_spine_screen", "file": "t_spine_screen.stl", "body": "chest", "copies": 1, "kind": "shell", "colour": "black", "what": "resin; dark sheet 0.95 behind the column, three split pegs into t_chest_core", "cover": "hides the open frame between the back plates"},
                   {"name": "t_spine_hose", "file": "t_spine_hose.stl", "body": "chest", "copies": 2, "kind": "shell", "colour": "gold", "what": "resin, copper paint; two hoses in one piece, two split pegs into the rear rail"}],
         "frame_edits": [{"part": "t_chest_core", "add": ["bosses.stl"], "subtract": ["holes.stl"]}],
         "steps": [{"step": "dark screen between the rear rails until it clicks, before the upper spine", "parts": ["t_spine_screen"], "way_out_world": [0, -1, 0], "before": ["t_spine_upper"], "snap": [snap("t_spine_screen", SCREEN, "t_chest_core")]},
                   {"step": "pair of hoses beside the column until it clicks", "parts": ["t_spine_hose"], "way_out_world": [0, -1, 0], "after": ["t_spine_upper"], "before": known("t_back", "t_collar"), "snap": [snap("t_spine_hose", HOSE, "t_chest_core")]}]}
    f.write_text(json.dumps(d, indent=1), encoding="utf-8"); measure([*SCREEN, *HOSE], HERE)
    if "--thin" in sys.argv: check_thin(s, "t_spine_screen"); check_thin(h, "t_spine_hose")


if __name__ == "__main__": main()

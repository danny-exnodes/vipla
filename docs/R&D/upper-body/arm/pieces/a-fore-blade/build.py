"""Cuff and blade. The cuff stands on the bar of the lower ring with a foot under the gold strip; the blade slides into its cup, a T head on the wrist cradle holds it 48 mm higher, a tongue in the cup clicks. "$VIPLA_PY" build.py"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "a-fore-shell"))
from fore import *
import fore
HERE = pathlib.Path(__file__).resolve().parent; FINISHED = "--finished" in sys.argv
BL = 1.05                                                                     # wall of the blade
o_, d_ = A.CUFF; w_ = A.lib.unit(np.cross([.55, -.84, 0], d_)); w_ = w_ if w_[0] < 0 else -w_; k_ = np.cross(d_, w_)
C = np.eye(4); C[:3, 0], C[:3, 1], C[:3, 2], C[:3, 3] = w_, k_, d_, o_        # cup: long half axis, short half axis, up (world)
def ell(a, b, z0, z1): return mf.CrossSection.circle(1, 96).scale((a, b)).extrude(z1 - z0).translate((0, 0, z0)).transform(C[:3])
def cbox(lo, hi): return put(W._box(lo, hi), C)
ROOT, CUP, BUMP, GROOVE = (5.05, 4.0), (5.1, 4.05), 4.23, 4.30               # half axes of root and cup; reach of the bump and of its groove on the short axis
SIDE = -1                                                                     # side of the tongue: towards the stud, where the cup is thickest


def cavity(blade):
    """hollow of the blade: open at the root only"""
    q = {p.name: p.shape for p in A.blade_cuff(b)}["blade"]; m = kit.build([kit.Part("hollow", "black", "arm", vmax(q + BL, Z - 380), [-126, -60, 226], [-88, 14, 421], link="forearm", ref="", min_mm3=.3)], .25)["hollow"]
    return mf.Manifold(mf.Mesh(m.v.astype(np.float32), m.t.astype(np.uint32)))


def build():
    fr = frame("a_forearm"); core = mesh(core=S + T, under=S + T + .12, half=S + .5)
    # cuff: skin + foot under the strip + pegs into the bar
    face = lambda v: np.array([9.84, v, 6.6]); pk = [peg("a_cuff", core["half"], face(.6), (-1, 0, 0), length=3.4, face=face(.6)), peg("a_cuff", core["half"], face(-2.6), (-1, 0, 0), length=2.5, plain=True, face=face(-2.6))]
    ft = foot() ^ core["under"]; root = add(*[cyl(k["face"], (-1, 0, 0), 1.5, -1.0, -.05) for k in pk])
    cuff = add(skin("cuff") - grown(fr, .06), ft - grown(fr, .06), root ^ core["under"], *[k["peg"] ^ box((5, -8, 0), (10.6, 4, 12)) for k in pk]); cuff -= put(mf.CrossSection([[(3.5, -2.35), (GROOVE, -1.5), (GROOVE, -.5), (3.5, .35)]]).extrude(4.6).translate((0, 0, -2.3)), C @ np.array([[0, 0, 1, 0], [SIDE, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])) ^ ell(CUP[0] + GROOVE - CUP[1], GROOVE, -4, 1)      # the groove follows the cup, so the wall behind it is even
    # blade
    bl = skin("blade"); hollow = cavity(bl); solid_ = bl; flat = bbox((-3.3, 2.9), (-2, FACE), (POST_T[0] - SLIDE - 1.2, POST_T[1] + 1.0)); seatwall = bbox((-4.2, 3.6), (FACE, FACE + WALL), (POST_T[0] - SLIDE - 1.6, POST_T[1] + 1.6))
    slot = bbox((NECK[0] - .15, NECK[1] + .15), (0, FACE + WALL + .5), (POST_T[0] - SLIDE, POST_T[1] + .3)); window = bbox((HEAD[0] - .25, HEAD[1] + .25), (0, FACE + WALL + .5), (POST_T[0] - SLIDE - .4, POST_T[1] - SLIDE + .4))
    room = bbox((HEAD[0] - .25, HEAD[1] + .25), (FACE + WALL, FACE + WALL + 1.85), (POST_T[0] - SLIDE - .4, POST_T[1] + .4))
    inner = add(ell(ROOT[0] - 1.02, ROOT[1] - 1.02, -6, 3.6), hollow); hand = put(W._cyl(12.9, -20, -2.3)); bl = add(bl, ell(*ROOT, -3.3, 4.2) - hand) - flat; bl = add(bl - inner, (seatwall ^ solid_) - flat) - slot - window - room
    # tongue in the cup: two slits from the bottom, bump at the lower end
    s = SIDE; y0, y1 = sorted((s * 1.8, s * 6)); bl -= add(cbox((-2.3, y0, -5), (-1.8, y1, 4.1)), cbox((1.8, y0, -5), (2.3, y1, 4.1)))
    prof = mf.CrossSection([[(3.4, -2.0), (4.0, -1.8), (BUMP, -1.3), (BUMP, -.7), (4.0, -.42), (3.4, -.2)]]).extrude(3.2).translate((0, 0, -1.6)); T_ = C @ np.array([[0, 0, 1, 0], [s, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); bl = add(bl, put(prof, T_) ^ ell(ROOT[0] + BUMP - ROOT[1], BUMP, -4, 1))
    return largest(cuff), largest(bl), pk      # no drain hole: it showed on the outside at half height; the hollow is open at the root, rinse it from there


def way():
    """up along the cup until the T head stands in the window, then outward; world 4x4 from the seat"""
    a, e = L[:3, :3] @ fore._a, L[:3, :3] @ fore._e; q = [a * t for t in np.r_[np.arange(0, 2, .1), np.arange(2, SLIDE, .25), SLIDE]]; q += [q[-1] + e * t for t in np.arange(.25, 8, .25)]; q += [q[-1] + (e + a) * t for t in np.arange(1, 40, 2.)]
    r = []
    for t in q: m = np.eye(4); m[:3, 3] = t; r.append(m.round(5).tolist())
    return r


if __name__ == "__main__":
    cuff, bl, pk = build(); r = float(ROOT[1]); bend = BUMP - CUP[1] + .02; Lf = 4.1 + 1.0; strain = round(150 * bend * 1.2 / Lf ** 2, 2)
    save(cuff, HERE / "a_cuff.stl"); save(bl, HERE / "a_blade.stl"); ps = post(); save(ps, HERE / "post.stl"); hole = add(*[k["hole"] ^ box((5.2, -9, 2), (9.9, 4, 11)) for k in pk], cyl(pk[0]["face"], (-1, 0, 0), 1.05, 0, 4.4)); save(hole, HERE / "cuff_holes.stl")
    print("cuff", round(cuff.volume()), len(cuff.decompose()), "blade", round(bl.volume()), len(bl.decompose()), "post", round(ps.volume()), "tongue strain", strain)
    parts = [dict(name="a_cuff", body="forearm", kind="shell", colour="gold", what="resin; cup of the blade with stud and foot; the foot lies under the strip, split peg and locating peg into the bar", ref="cuff"),
             dict(name="a_blade", body="forearm", kind="shell", colour="white", what="resin; hollow, open at the root; slides into the cup and over the T head, tongue in the cup clicks; comes off by hand", ref="blade")]
    steps = [dict(step="cuff onto the bar of the lower ring", parts=["a_cuff"], way_out_world=direction((1, 0, 0)), after=["a_fore_outer"], before=["a_fore_strip"], snap=[pk[0]["snap"]]),
             dict(step="blade over the T head and 8.2 mm down into the cup until it clicks", parts=["a_blade"], path=way(), after=["a_cuff", "a_fore_outer", "a_fore_strip", "a_fore_vent"], snap=[dict(part="a_blade", hook="tongue in the cup", bend_mm=round(bend, 2), strain_percent=strain)])]
    (HERE / "piece.json").write_text(json.dumps(dict(finished=FINISHED, parts=parts, frame_edits=[dict(part="a_forearm", add=["post.stl"], subtract=["cuff_holes.stl"])], steps=steps), indent=1), encoding="utf-8")
    (HERE / "pegs.json").write_text(json.dumps(PEGS, indent=1), encoding="utf-8")

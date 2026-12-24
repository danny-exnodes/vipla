"""Neck base: dark ribbed sleeve on the chest round the neck cradle, from the turning neck (z 404.4) down into the collar, with four thin steel struts. Goes on from above, before breast and collar.   "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; UP = HERE.parents[2]; sys.path.insert(0, str(UP / "head/pieces/h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
TOP, DECK, LOW = 404.4, 382.8, 380.0                                               # upper edge, top of the chest deck, lower edge in front of the deck
INNER, WALL, PITCH = 13.02, 1.1, 2.7                                               # rests round the front ring of the neck cradle (r 12.9); ribs as on h_neck_front
BOSS, FOOT = (14.77, -5.42), 387.5                                                   # (|x|, y) of the two bosses on the deck, height of their top
LINE = lambda th: (np.array([20.2 * np.sin(th), 20.2 * np.cos(th), 383.3]), np.array([15.4 * np.sin(th), 15.4 * np.cos(th), 402.2]))    # strut: lower and upper end
STRUTS = {1: np.radians(-85), 2: np.radians(-108)}


def smooth(z):
    """Outer radius without ribs: column of 14.15, then a flare; stays 0.35 mm off jaw, lip and mouth barrel in every allowed pose."""
    d = max(0., 394. - z); r = 14.15 + (.13 * d * d if d <= 4.5 else 2.63 + 1.17 * (d - 4.5)); return min(r, 21.2) - max(0., z - 403.6) * .6
def ribbed(z): return smooth(z) - .4 * np.clip(1.2 - 2.2 * abs(np.sin((z - 404.9) * np.pi / PITCH)), 0, 1)
def turned(f, z0, z1, n=240):
    z = np.arange(z0, z1 + .01, .1); return mf.CrossSection([np.array([[0, z0], *[[f(v), v] for v in z], [0, z1]])]).revolve(n)


def sleeve():
    out = turned(ribbed, LOW, TOP); hollow = turned(lambda z: max(INNER, smooth(z) - WALL - (.27 if z < 393 else 0)), LOW - 1, TOP + 1); pg = Pegs("t_neck_sleeve"); add_, cut = [], []
    for k in (-1, 1):
        p = np.array([k * BOSS[0], BOSS[1], FOOT + .03]); pg.split(p, (0, 0, 1)); add_.append(mf.Manifold.batch_hull([rod(p, (0, 0, 1), 2., 0, 2.5), rod(p + [k * 1.6, 0, 0], (0, 0, 1), 1.2, 0, 5)]) ^ turned(lambda z: smooth(z) - .6, LOW, TOP))
        for th in STRUTS.values():
            a, b = LINE(-k * th); d = L.unit(b - a); l = np.linalg.norm(b - a); inw = -np.array([a[0], a[1], 0]) / np.hypot(*a[:2])
            add_ += [rod(a, d, 1.3, -.2, 4.2) ^ box((-30, -30, DECK + .3), (30, 30, 410)), mf.Manifold.batch_hull([rod(b, d, 1.3, -3.6, .5), rod(b + inw * 1.6, d, .6, -4.6, .2)])]; cut.append(rod(a, d, .65, -3, l - .1))
    wedge = lambda a, b: mf.CrossSection([np.array([[0, 0], *[[60 * np.sin(np.radians(t)), 60 * np.cos(np.radians(t))] for t in (b, (a + b) / 2, a)]])]).extrude(60).translate((0, 0, LOW - 5))
    rib = lambda z: 21.1 - .3 * np.clip(1.2 - 2.2 * abs(np.sin((z - 404.9) * np.pi / PITCH)), 0, 1)
    add_.append((turned(rib, DECK + .3, TOP) - turned(lambda z: 20.1, LOW, TOP + 1)) ^ add(wedge(100, 142), wedge(-142, -100)))      # screen at the rear sides, hides the posts of the collar
    c = np.radians(40); rear = mf.CrossSection([np.array([[0, 0], [-60 * np.sin(c), -60 * np.cos(c)], [60 * np.sin(c), -60 * np.cos(c)]])]).extrude(40).translate((0, 0, LOW - 5)); core = room(L.load(UP / "torso/frame/stl/t_chest_core.stl") ^ box((-25, -25, DECK + .1), (25, 25, 410)), (0, 0, 1), .1)
    m = add(out - hollow, *add_) - turned(lambda z: INNER, LOW - 1, TOP + 1) - add(*cut)
    m = m - box((-30, -30, LOW - 1), (30, 9.5, DECK + .3)) - rear - add(*[box((-1, -30, TOP - .7), (1, 0, TOP + 1)).rotate((0, 0, k * 60)) for k in (-1, 1)]) - core      # open at the rear for cradle and wires; two hidden notches in the upper edge
    return biggest(m) + add(*pg.plug), pg


if __name__ == "__main__":
    s, pg = sleeve(); s = save(HERE, "t_neck_sleeve", s); L.save(add(*[rod((k * BOSS[0], BOSS[1], 0), (0, 0, 1), 2.0, DECK - 1.2, FOOT) for k in (-1, 1)]), HERE / "bosses.stl"); L.save(add(*pg.hole), HERE / "holes.stl"); new = {}
    for i, th in STRUTS.items():
        for k, c in ((1, "l"), (-1, "r")): a, b = LINE(k * th); new[f"t_neck_strut_{c}{i}"] = save(HERE, f"t_neck_strut_{c}{i}", rod(a, L.unit(b - a), .6, 0, np.linalg.norm(b - a) - .2))
    parts = [dict(name="t_neck_sleeve", body="chest", kind="shell", colour="black", what="resin; two split pegs into bosses on the deck of t_chest_core, upper part sits round the neck cradle", ref="neck", copies=1, cover="hides the neck cradle")]
    parts += [dict(name=n, body="chest", kind="frame", colour="gunmetal", what="steel, plain pin 1.2 mm; stands in t_neck_sleeve, held by the deck below it", ref="", copies=1) for n in new]
    steps = [dict(step="steel strut from below into the neck sleeve, on the bench: " + n[-2:], parts=[n], way_out_world=(-L.unit(np.subtract(*LINE((1 if n[-2] == "l" else -1) * STRUTS[int(n[-1])])[::-1]))).round(4).tolist(), against=["t_neck_sleeve"], before=["t_breast", "t_collar"]) for n in new]
    steps += [dict(step="neck sleeve with its struts from above until it clicks", parts=["t_neck_sleeve", *new], way_out_world=[0, 0, 1], after=["t_neck_key"], before=["t_breast", "t_collar"], snap=pg.snap(HERE, ["t_chest_core"]))]
    piece(HERE, "--finished" in sys.argv, parts, steps, [dict(part="t_chest_core", add=["bosses.stl"], subtract=["holes.stl"])])
    T = ROOT / "env/cache/upper-body/head2/torso/stl"; near = box((-30, -30, 370), (30, 40, 410)); core = L.load(T / "t_chest_core.stl"); hole = add(*pg.hole); B = L.load(HERE / "bosses.stl")
    print("   boss in free space:", round(((B ^ core) ^ box((-30, -30, DECK + .02), (30, 30, 400))).volume(), 3), "rest:", {f.stem: round(v, 3) for f in T.glob("*.stl") if "t_neck_s" not in f.stem and (v := (((q := L.load(f)) - (hole if f.stem == "t_chest_core" else mf.Manifold()) + mf.Manifold()) ^ s).volume()) > .003})
    walls(s, "t_neck_sleeve")

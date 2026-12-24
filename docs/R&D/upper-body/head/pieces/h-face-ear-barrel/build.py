"""Knuckles above the ears, short barrel and its cap on the left.   "$VIPLA_PY" build.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
AX = L.unit([0, -.981, .195]); O = np.array([-16.2, -7.5, 451.7]); at = lambda t, dx=0.: O + AX * t + [dx, 0, 0]                 # axis of the barrel as in the skins; t runs to the rear
PEG, STUB = (14.62, -5., 456.3), (15.05, -7.2, 451.1)                             # hole of the frame; new hole in the end of the cross tube: |x|, y, z
OFF = -1.45                                                                        # the peg of the barrel stands beside its axis, in the thick part of the knuckle


fill = lambda: add(*[rod((k * 14.95, -7, 450), (-k, 0, 0), 1.6, 0, 5.5) for k in (-1, 1)])
def near():
    """What stands beside the knuckles before they go on: skull and the hidden ledges of side panels, bands and rear panel."""
    b = box((-30, -14, 444), (30, 1, 462)); return [(frame("h_skull") + fill()) ^ b] + [m ^ b for f in HERE.parent.glob("h-helmet-*/h_*.stl") if f.stem[2:6] in ("side", "rear") and (m := L.load(f))]


def knuckle(k):
    n = "h_ear_barrel_joint_" + "l r".split()[k > 0]; m = skin(n); p, q = Pegs(n), Pegs(n); a, b = np.array(PEG) * [k, 1, 1], np.array(STUB) * [k, 1, 1]
    p.split(a, (k, 0, 0)); q.plain(b, (k, 0, 0), 1.8, 2.6); inner = rod((k * 15.9, -6., 453.8), (k, 0, 0), 4.6, 0, 1.5)
    m = add(m, inner ^ rod((0, -6., 453.8), (k, 0, 0), 4.6, 15.9, 17.2)); m = biggest(m - add(*[room(o ^ box((min(0, k * 30), -14, 444), (max(0, k * 30), 1, 462)), (k, 0, 0), .1) for o in near()])); m = add(m, *[rod(c, (k, 0, 0), 1.45, 0, 17.6 - abs(c[0])) for c in (a, b)]); t = Pegs("h_ear_barrel"); t.split(at(3.55, OFF), AX, 2., 4., hexagon=True)
    return n, (m - t.hole[0] if k < 0 else m) + add(*p.plug, *q.plug), p, q


def barrel():
    """Ring pocket from the rear end, closed by the cap."""
    t = Pegs("h_ear_barrel"); t.split(at(3.55, OFF), AX, 2., 4., hexagon=True); c = Pegs("h_ear_barrel_cap"); c.split(at(12.75), AX, 2.6, 5., hexagon=True)
    m = skin("h_ear_barrel") - (rod(O, AX, 3.5, 5., 13) - rod(O, AX, 2.4, 4, 14)) - c.hole[0]
    return m + rod(at(3.55, OFF), AX, 1.4, 0, .5) + t.plug[0], t


def cap():
    c = Pegs("h_ear_barrel_cap"); c.split(at(12.75), AX, 2.6, 5., hexagon=True); return skin("h_ear_barrel_cap") + rod(at(12.75), AX, 1.8, 0, .5) + c.plug[0], c


if __name__ == "__main__":
    K = {k: knuckle(k) for k in (-1, 1)}; b, pb = barrel(); c, pc = cap(); new = {v[0]: save(HERE, v[0], v[1]) for v in K.values()}; new["h_ear_barrel"], new["h_ear_barrel_cap"] = save(HERE, "h_ear_barrel", b), save(HERE, "h_ear_barrel_cap", c)
    hole = add(*[v[3].hole[0] ^ rod(np.array(STUB) * [k, 1, 1], (-k, 0, 0), 2, -.02, 9) for k, v in K.items()]); L.save(fill(), HERE / "fill_skull.stl"); L.save(hole, HERE / "cut_skull.stl")
    W = lambda n, c, w, r: dict(name=n, body="head", kind="shell", colour=c, what=w, ref=r)
    parts = [W(v[0], "gunmetal", "resin; split peg and stub into h_skull", "ear_barrel_joint") for v in K.values()] + [W("h_ear_barrel", "white", "resin; six-sided split peg beside the axis into the left knuckle", "ear_barrel"), W("h_ear_barrel_cap", "gunmetal", "resin; six-sided split peg into h_ear_barrel", "ear_barrel")]
    late = ["h-helmet-side", "h-helmet-rear"]
    steps = [dict(step=f"knuckle {'left' if k < 0 else 'right'}", parts=[v[0]], way_out_world=[k, 0, 0], after=late, snap=v[2].snap(HERE, ["h_skull"])) for k, v in K.items()]
    steps += [dict(step="short barrel into the left knuckle", parts=["h_ear_barrel"], way_out_world=AX.round(4).tolist(), snap=pb.snap(HERE, ["h_ear_barrel_joint_l"])), dict(step="cap into the short barrel", parts=["h_ear_barrel_cap"], way_out_world=AX.round(4).tolist(), snap=pc.snap(HERE, ["h_ear_barrel"]))]
    piece(HERE, "--finished" in sys.argv, parts, steps, [dict(part="h_skull", add=["fill_skull.stl"], subtract=["cut_skull.stl"])])
    M = {**new, "skull": (frame("h_skull") + fill()) - hole, **{f.stem: L.load(f) for f in HERE.parent.glob("h-helmet-*/h_*.stl")}}; N = list(M)
    print("   rest:", [(a, b, round(q.volume(), 2), bnd(q)) for i, a in enumerate(N[:5]) for b in N[i + 1:] for q in (M[a] ^ M[b]).decompose() if q.volume() > .003])
    for n, m in new.items(): outer_kept(m, skin(n), n); walls(m, n)

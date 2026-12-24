"""Behind the left elbow disc: steel cylinder in the gap between the gold plate and the rear shell of the upper arm, copper and dark hose out of it round the back of the disc. One printed part with paint areas, on arm_lower.
    "$VIPLA_PY" build.py        -> the STL files and piece.json beside it.  mm; elbow frame: origin on the elbow axis, x = axis (inwards), y = forward, z = up the arm"""
import importlib.util, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("rods", HERE.parent / "a-hand-rods/build.py"); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)        # its painted(), and the helpers of the hand
import json, numpy as np, manifold3d as mf
from scipy.interpolate import CubicSpline
H, J, MW, UB, add, grown = R.H, R.J, R.MW, R.UB, R.add, R.grown; H.HERE = HERE

_j = json.loads((UB / "contract/contract.json").read_text(encoding="utf-8"))["joints"]["elbow"]; _a = np.array(_j["axis"]) / np.linalg.norm(_j["axis"]); _z = np.array([0, 0, 1.]) - _a[2] * _a; _z /= np.linalg.norm(_z)
ME = np.eye(4); ME[:3, 0], ME[:3, 1], ME[:3, 2], ME[:3, 3] = _a, np.cross(_z, _a), _z, _j["point"]
EW = (np.linalg.inv(MW) @ ME)[:3]                           # elbow frame -> wrist frame, in which the helpers save

AX, AY, CR = -18.3, -4., 2.1                                # axis and radius of the cylinder
FACE, PEGS = -17.4, (19.2, 14.9)                            # outer face of the pillar on the frame; height of the two split pegs
PATH = [(-18.3, -4.6, 15.6), (-18.4, -7.2, 14.5), (-17.6, -8.6, 12.4), (-16.5, -9.1, 10.2), *[(-16., -r * np.cos(np.radians(t)), r * np.sin(np.radians(t))) for t, r in ((37, 12.6), (24, 12.64), (8, 12.64), (-8, 12.64), (-22, 12.6), (-33, 12.6))]]      # copper hose; 0.3 clear of the flange (radius 11.5) and of the outer forearm shell
SIDE = [(0, .3, -1.55), (.3, .9, -1.2), (1., .8, -.75), (1.4, .3, -.3), *[(1.25, 0, 0)] * 4, (1., 0, 0), (.85, 0, 0)]                         # the dark hose lies beside it: offset at every point
RC, RD = .7, .6                                           # radius of the copper and of the dark hose

cyl = lambda r, z0, z1, r1=None: mf.Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, 64).translate((AX, AY, z0))
def tube(points, r, a=0., b=1., n=70):
    """round hose through the points, from share a to share b of its length"""
    p = np.array(points, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = CubicSpline(s / s[-1], p)(np.linspace(a, b, max(3, int(n * (b - a)))))
    balls = [mf.Manifold.sphere(r, 24).translate(tuple(x)) for x in q]; return add(*[mf.Manifold.batch_hull([u, v]) for u, v in zip(balls, balls[1:])])


def shapes():
    """-> {area: solid} before clearance"""
    dark = np.add(PATH, SIDE); steel = add(cyl(1.3, 34, 36.5), cyl(1.7, 32.6, 34.2), cyl(CR, 24.6, 32.8), cyl(1.6, 22, 25), cyl(CR, 14.2, 22.8), cyl(1.5, 13.4, 14.3, CR))
    band = lambda a, b, r=.3: add(*[mf.Manifold.batch_hull([tube(PATH, RC + r, a, b), tube(dark, RD + r, a, b)])])
    return dict(gunmetal=steel, light=add(*[cyl(CR + .12, a, b) for a, b in ((31.2, 32.2), (25.2, 26.2), (21.2, 22.2))]), copper=tube(PATH, RC), carbon=tube(dark, RD), black=add(band(.3, .34), band(.98, 1., .1)))


def main():
    H.low_priority(); A = {n: m.as_original() for n, m in shapes().items()}
    S = J.split_pegs(PEGS[0] - PEGS[1], 2.0, 4.0); M = np.eye(4); M[:3, 0], M[:3, 2], M[:3, 3] = (1, 0, 0), (0, 0, -1), (FACE - .1, AY, PEGS[0]); M[:3, 1] = np.cross(M[:3, 2], M[:3, 0])
    pillar = add(J.box((FACE, -6., 13.), (-12., -2., 18.6)), J.box((FACE, -6., 18.), (-16.2, -2., 22.)))
    whole = add(*A.values()) - J.box((FACE - .1, -6.3, 5), (0, 5, 22.3)) - J.cyl(11.84, -17.7, -14, n=192) + J.move(S.parts["pegs"], M); whole = max(whole.decompose(), key=lambda m: m.volume())
    name, area = "a_elbow_hose", dict(gunmetal=["gunmetal", "arm_piston"], light=["light", "arm_piston"], copper=["gold", "arm_hose"], carbon=["carbon", "arm_hose"], black=["black", "arm_piston"])
    R.painted(whole.transform(EW), [A[n].original_id() for n in list(area)[1:]], HERE / f"{name}.stl"); print(f"  {name} {whole.volume():.1f} mm3, {len(whole.decompose())} body")
    H.save(pillar.transform(EW), "pillar"); H.save(J.move(S.cut["host"], M).transform(EW), "holes")
    pegs = H.peg_length.measured(J.peg_entries(S, ME @ M, name), HERE)
    for q in pegs: print("  peg planned", q["L"], q["strain_design"], "% measured", q["free_length_mm"], q["strain"], "%")
    snap = [dict(part=name, hook="split pegs (2)", bend_mm=S.bends[0]["bend_mm"], strain_percent=max(q["strain"] for q in pegs), overlap_between=[[name, "a_arm_lower"]])]
    out = dict(finished="--finished" in sys.argv, parts=[dict(name=name, body="arm_lower", kind="frame", colour="gunmetal", what="resin, painted; cylinder with two hoses, two split pegs into the pillar of a_arm_lower; the hoses end free beside the elbow", paint=area)],
               frame_edits=[dict(part="a_arm_lower", add=["pillar.stl"], subtract=["holes.stl"])], steps=[dict(step="cylinder and hoses behind the elbow disc", parts=[name], way_out_world=[round(float(x), 4) for x in -ME[:3, 0]], snap=snap, before=["a-upper-arm", "a_blade_low"])])
    (HERE / "piece.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__": main()

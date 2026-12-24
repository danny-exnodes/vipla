"""Repairs after the two independent checks: pieces t-check and a-check (frame edits only) and small repairs on the STL files of t-belly-side, h-face-jaw, a-fore-shell. Can be run again on its own result.
    "$VIPLA_PY" repairs.py            then tools/assemble.py torso, arm, head"""
import json, pathlib, sys
UB = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(UB / "arm/pieces/a-wall")); sys.path.insert(0, str(UB / "torso/pieces/t-belly-plates"))
import bellylib as B      # first: it sets the priority with plain ctypes
from wallkit import *
out = lambda m, n: load(UB / m / f"frame/stl/{n}.stl")
def rod(p, d, r, a, b):
    """cylinder of radius r along d from p + a d to p + b d"""
    z = np.asarray(d, float) / np.linalg.norm(d); x = np.cross(z, [0, 1, .3]); x /= np.linalg.norm(x); return Man.cylinder(b - a, r, r, 64).translate((0, 0, a)).transform(np.c_[x, np.cross(z, x), z, np.asarray(p, float)])
def piece(m, name, edits):
    f = UB / m / "pieces" / name; f.mkdir(exist_ok=True); E = []
    for part, kinds in edits.items():
        e = dict(part=part)
        for k, s in kinds.items(): save(s, f / f"{k}_{part}.stl"); e[k] = [f"{k}_{part}.stl"]
        E.append(e)
    (f / "piece.json").write_text(json.dumps(dict(finished=True, parts=[], frame_edits=E, steps=[]), indent=1), encoding="utf-8"); print(name, [(e["part"], [k for k in e if k != "part"]) for e in E])


def floors(pins, way, flange):
    """0.6 mm floor behind each steel pin, 0.3 mm from its end; the holes of the small flanges went right through and the pins could slide out of the module"""
    o = []; w = np.asarray(way, float) / np.linalg.norm(way); F = out(*flange)
    for m, n, r in pins:
        V = np.asarray(out(m, n).to_mesh().vert_properties)[:, :3]; end = (V @ w).max(); c = (V.min(0) + V.max(0)) / 2; c = c + w * (end - c @ w); o.append(rod(c, w, r + .3, .3, .9)); print("  floor behind", n, "inside the flange before:", round((o[-1] ^ F).volume() / o[-1].volume(), 2))
    return add(o)


KA = json.loads((UB / "arm/frame/kinematics.json").read_text(encoding="utf-8"))["joints"]
neck = floors([("head", "h_neck_pin_2", 1.), ("head", "h_neck_pin_3", 1.5)], (0, 0, -1), ("torso", "t_neck_flange"))
elbow = floors([("arm", "a_elbow_pin_2", 1.), ("arm", "a_elbow_pin_3", 1.5)], KA["elbow"]["axis"], ("arm", "a_elbow_flange"))
# closed hollow of the wrist post (650 mm3): one 2 mm opening into the slit of its end, one into the hole of the servo spline
w = np.array(KA["wrist"]["axis"]); c = np.array(KA["wrist"]["point"]) - 17 * w; drain = rod(c, w, 1., 6.5, 14.) + rod(c, w, 1., -20.5, -15.5)
bubble = lambda b, g=.1: box(np.array(b[0]) - g, np.array(b[1]) + g)
b = bubble([[-29.5, 20.54, 311.66], [-29.28, 20.69, 312.15]])
piece("torso", "t-check", dict(t_neck_flange=dict(add=neck), t_abdomen_core=dict(add=b + mirror(b))))
# two strips of 0.1 to 0.3 mm in the swinging part of the shoulder cap: 0.5 mm thicker towards the inside, room for it in the cheeks behind. a_pad_swing-before.stl: as build.py of a-pad3 wrote it
pad_file = UB / "arm/pieces/a-pad3/a_pad_swing.stl"; pad = old = load(UB / "arm/pieces/a-check/a_pad_swing-before.stl"); room = {}
for host, lo, hi, side in (("a_upper_rear", (-74.2, -36, 361.5), (-70.5, -30, 365.8), 1), ("a_upper_arm", (-68.9, 7, 357.2), (-64.6, 12, 359.6), -1)):
    P = old ^ box(lo, hi); F = add([P.translate((0, side * t, 0)) for t in np.arange(.05, .51, .05)]); print("  cap, thicker by", round((F - old).volume(), 2), "mm3 at", bounds(F - old).round(1).tolist()); pad = pad + F; g = grown(F, .12); room[host] = add([g.translate((-t, 0, 0)) for t in np.arange(0, 4.1, .4)])
save(largest(pad, "a_pad_swing"), pad_file)
# elbow cradle against the outer half of the forearm shell: 0.27 mm at 18 to 26 degrees -> 0.30
f = UB / "arm/pieces/a-check/subtract_a_arm_lower.stl"; A, S = load(UB / "arm/out/stl/a_arm_lower.stl"), load(UB / "arm/out/stl/a_fore_outer.stl"); near_ = [turn(KA["elbow"], float(d)) for d in range(10, 32, 2)]; c = clear(A, S, near_); c = c + load(f) if f.exists() else c; print("  elbow gap", round(gap(A, S, near_), 3), "->", round(gap(A - c, S, near_), 3))
piece("arm", "a-check", dict(a_arm_lower=dict(subtract=c), a_elbow_flange=dict(add=elbow), a_wrist_post=dict(subtract=drain), **{h: dict(subtract=r) for h, r in room.items()}))
# thin corner of the left side panel of the helmet
f = UB / "head/pieces/h-helmet-side/h_side_panel_l.stl"; s = load(f); n, _ = apply(s, "h_side_panel_l", ["fill", [-17.9, -1.0, 437.8], 1.], load(UB / "skins/head/stl/h_side_panel_l.stl"), UB / "head/out/stl", {}); print("  side panel", round((n - s).volume(), 2)); save(largest(s + n, "h_side_panel_l"), f)
# the helmet rubs on both sides of the visor over 1.6 mm of its way: 0.2 mm spread, named in the step
j = UB / "head/pieces/h-helmet-cap/piece.json"; d = json.loads(j.read_text(encoding="utf-8")); H = "sides of the helmet slide over the visor"
if H not in [k["hook"] for k in d["steps"][0]["snap"]]: d["steps"][0]["snap"].append(dict(part="h_helmet", hook=H, bend_mm=.2, strain_percent=.1, overlap_between=[["h_helmet", "h_visor"]])); j.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")

# split peg of the belly side that the smoothing had cut into slats
f = UB / "torso/pieces/t-belly-side/t_abdomen_side.stl"; s = load(f); p = (-33., 12.9, 304.8); g, cut, e = B.peg(p, (1, 0, 0), (0, 0, 1)); n = (s - rod(p, (1, 0, 0), 1.35, .02, 6)) + g
R, P = out("torso", "t_side_rod"), out("torso", "t_side_piston"); print("peg of the belly side:", {k: round(v, 3) if isinstance(v, float) else v for k, v in e.items()}, "gap to rod and piston", round(n.min_gap(R, 2), 2), round(n.min_gap(P, 2), 2), "volume", round(s.volume(), 2), "->", round(n.volume(), 2)); save(largest(n, "t_abdomen_side"), f)
# flat bubble in the lip of the jaw
f = UB / "head/pieces/h-face-jaw/h_jaw_lip.stl"; s = load(f); save(s + bubble([[-1.15, 30.21, 402.88], [1.15, 32.19, 403.0]], .02), f)
# teeth and films that the turned copies left on the lower corner of the elbow cradle: the same cut, 0.2 mm wider
f = UB / "arm/pieces/a-fore-shell/elbow_corner.stl"; k = load(f); wide = f.with_name("elbow_corner_wide.stl"); q = grown(k, .2); save(largest(q, "corner", 5), wide)
j = f.with_name("piece.json"); d = json.loads(j.read_text(encoding="utf-8"))
for e in d["frame_edits"]:
    if e["part"] == "a_arm_lower": e["subtract"] = ["elbow_corner.stl", "elbow_corner_wide.stl"]
j.write_text(json.dumps(d, indent=1), encoding="utf-8"); print("elbow corner", round(k.volume(), 1), "->", round(q.volume(), 1))
# burr of the jaw in front of the two front holes for the lip: the pegs of the lip rubbed on it
f = UB / "head/pieces/h-face-jaw/h_jaw.stl"; s = load(f); c = add([rod((k * 8.2, 30.2, 406.9), (0, 0, 1), 1.12, -1.5, .02) for k in (-1, 1)]); print("burr of the jaw", round((s ^ c).volume(), 4)); save(largest(s - c, "h_jaw"), f)

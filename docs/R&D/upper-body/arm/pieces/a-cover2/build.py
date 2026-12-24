"""Copy of a-upper-cover, 4.0 instead of 8.4 mm wide, so that a_pad_swing passes it at roll 60 to 83. Dark cover with gold buckle between shoulder pad and chest, LEFT arm, body shoulder: an arc round the pitch axis in front of the flange plate of the yoke. Run: "$VIPLA_PY" build.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad"))
from tk import *
AXIS = (-8.3, 374.4); R0, R1 = 15.55, 16.65                  # pitch axis (y, z); inner and outer radius of the arc
XA, XB, HALF = -49.0, -45.0, 38.0                            # width in x, half angle (deg) of the arc
OUT = np.array([0., 1., 0.]); PEG = [(-47.1, 5.4, 379.7), (-47.1, 5.4, 369.1)]
GL = [-94, -41, 344]


def build():
    W, F = field(np.load(TMP / "W.npy"), GL), field(np.load(TMP / "F.npy"), GL)                 # room of the rolling arm, fixed frame (fields of a-upper-pad)
    r, a = kit.hypot(Y - AXIS[0], Z - AXIS[1]), kit.atan2d(Z - AXIS[1], Y - AXIS[0]); s = a * (math.pi / 180 * R1)
    xm, xh, sh = (XA + XB) / 2, (XB - XA) / 2, HALF * math.pi / 180 * R1
    out = smax(smax(abs(X - xm) - xh, abs(s) - sh, 2.0), r - R1, .5); body_ = vmax(out, R0 - r)
    u = lambda w, h: smax(abs(X + 47.0) - w, abs(s + 5.6) - h, .6)                                       # buckle: a frame open towards the outside
    buckle = vmax(u(1.75, 4.2), -u(.85, 3.3), r - R1 - .55, R1 - .3 - r)
    e = vmin(body_, buckle)
    posts = None
    for x, y, z in PEG:
        q = vmax(kit.hypot(X - x, Z - z) - 1.1, y + .03 - Y, r - R1 + .5); posts = q if posts is None else vmin(posts, q)
    m = main_body(solid(vmin(vmax(e, .42 - W, .05 - F), posts), [-57, -2, 358], [-41, 13, 391], .15), 1)
    m -= rod((XB - .9, 0, AXIS[1] - R1 * math.sin(math.radians(HALF)) - .1), (XB - .9, 14, AXIS[1] - R1 * math.sin(math.radians(HALF)) - .1), 1.0) if 0 else rod((XA + 2.0, 0, 0), (XA + 2.0, 14, 0), 1.0).translate((0, 0, float(L.bounds(m)[0][2])))      # notch 2 mm wide at the lower end
    holes, E = [], []
    for i, p in enumerate(PEG):
        g, h, en = split_peg(np.array(p), -OUT, [1, 0, 0], 2.0, 4.0, part="a_shoulder_cover"); m += g; holes.append(h + rod(p, np.array(p) + 3 * OUT, 1.25)); E.append({**en, "hook": f"split peg {'upper' if i == 0 else 'lower'}"})
    assert len(m.decompose()) == 1; return m, add(holes), E


def paint(path):
    """Raised faces of the buckle = area 1 (gold), written in the attribute bytes of the STL."""
    b = np.fromfile(path, np.uint8); d = b[84:].view(np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); c = d["v"].mean(1)
    d["a"] = (np.hypot(c[:, 1] - AXIS[0], c[:, 2] - AXIS[1]) > R1 + .04) & (abs(c[:, 0] + 47.0) < 1.9); b.tofile(path); return int(d["a"].sum())


if __name__ == "__main__":
    m, h, E = build(); here = pathlib.Path(__file__).resolve().parent; S = {"a_shoulder_cover": m, "yoke_holes": h}
    doc = dict(finished=False, parts=[dict(name="a_shoulder_cover", body="shoulder", kind="shell", colour="black", what="resin; dark cover between pad and chest with a raised buckle, two split pegs into the yoke", paint=dict(cover=["black", None], buckle=["gold", None]))],
               frame_edits=[dict(part="a_yoke", subtract=["yoke_holes.stl"])]); write(here, S, doc); E = measured(E, here)
    for e in E: print(e["hook"], e["free_length_mm"], e["strain"], "%")
    doc["steps"] = [dict(step="dark cover onto the front edge of the yoke, two split pegs", parts=["a_shoulder_cover"], way_out_world=OUT.tolist(), before=["a_cap"],
                         snap=[dict(part=e["part"], hook=e["hook"], bend_mm=e["bend"], strain_percent=e["strain"], overlap_between=[[e["part"], "a_yoke"]]) for e in E])]
    write(here, S, doc); print("gold triangles", paint(here / "a_shoulder_cover.stl")); print("volume", round(m.volume(), 1), L.bounds(m).round(2).tolist())

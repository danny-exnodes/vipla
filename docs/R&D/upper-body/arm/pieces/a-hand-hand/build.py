"""Hand of the left arm: new body with the fingers of the concept for a_hand (the frame carries a mitten there), fifteen raised painted finger plates, back plate and knuckle plate on pegs.
    "$VIPLA_PY" build.py        -> the STL files and piece.json beside it.  mm; built in the frame of the wrist servo (x = shaft towards the fingers)"""
import json, math, os, pathlib, sys
for k in ("OMP_NUM_THREADS", "TBB_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[k] = "2"
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; UB = HERE.parents[2]; SK = UB / "skins/arm/stl"
sys.path[:0] = [str(UB / "tools"), str(UB / "common"), str(UB.parent / "shin-halves/final")]
import numpy as np, scipy.ndimage as nd, manifold3d as mf
from PIL import Image, ImageDraw
from skimage import measure
import joints as J, peg_length
from wb.model import load_solid
from wb.pairs import low_priority

MW = np.array(json.loads((UB / "contract/contract.json").read_text(encoding="utf8"))["servos"]["a_wrist_servo"]["matrix"]); IW = np.linalg.inv(MW)
FINGERS = [f"finger_{n}_{i}" for n in ("index", "middle", "ring", "pinky", "thumb") for i in (1, 2, 3)]
WALL, CLEAR, STEP = 1.1, .1, .2                             # shell, gap between shell and body, grid of the hollow
NECK, TOP = 6.9, 44.5                                       # neck of the frame hand stays: its radius and where the palm starts


def load(f): return load_solid(f)[1].transform(IW[:3])
def add(*m): return mf.Manifold.batch_boolean(list(m), mf.OpType.Add)
def shifts(r): return [r * v / np.linalg.norm(v) for v in np.stack(np.meshgrid(*[[-1., 0, 1]] * 3), -1).reshape(-1, 3) if abs(v).sum() in (1, 3)]
def grown(m, r): return add(m, *[m.translate(tuple(v)) for v in shifts(r)])
def save(m, name):
    q = m.transform(MW[:3]).to_mesh(); V, T = np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts); a = np.zeros(len(T), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); a["v"] = V[T]
    f = HERE / f"{name}.stl"; t = f.with_suffix(".tmp"); t.write_bytes(bytes(80) + np.uint32(len(a)).tobytes() + a.tobytes()); os.replace(t, f)
    _, s, p = load_solid(f); assert s is not None and not p, (name, p); print(f"  {name:16s} {s.volume():8.1f} mm3 {s.num_tri():7d} triangles, {len(s.decompose())} bodies")


def inside(m, lo, n, h):
    """Grid of truth values: is the middle of the cell in the solid"""
    G = np.zeros(n, bool); k = 4
    for i in range(n[2]):
        F = np.zeros((n[1] * k, n[0] * k), bool)
        for p in m.slice(float(lo[2] + i * h)).to_polygons():
            im = Image.new("1", (n[0] * k, n[1] * k)); ImageDraw.Draw(im).polygon([((x - lo[0]) / h * k + (k - 1) / 2, (y - lo[1]) / h * k + (k - 1) / 2) for x, y in p], fill=1); F ^= np.array(im)
        G[:, :, i] = (F.reshape(n[1], k, n[0], k).mean((1, 3)) >= .5).T
    return G


def hollow(plate, body, t):
    """Space under a plate that is deeper than t below everything that can be seen: the edges stay as a rim down to the body"""
    b = np.array(plate.bounding_box()); lo = b[:3] - 1; n = np.ceil((b[3:] - b[:3] + 2) / STEP).astype(int); d = nd.distance_transform_edt(inside(plate + body, lo, n, STEP)) * STEP - STEP / 2
    v, f, *_ = measure.marching_cubes(np.pad(nd.gaussian_filter(d, 1.) - t, 1, constant_values=-1.), 0.); m = mf.Manifold(mf.Mesh(((v - 1) * STEP + lo).astype(np.float32), f[:, ::-1].astype(np.uint32)))
    return m if m.volume() > 0 else mf.Manifold(mf.Mesh(((v - 1) * STEP + lo).astype(np.float32), f.astype(np.uint32)))


def basis(d):
    """Rows: along the hand, across it, way out. d in world"""
    d = IW[:3, :3] @ np.array(d, float); d /= np.linalg.norm(d); a = np.array([1., 0, 0]) - d[0] * d; a /= np.linalg.norm(a); return np.array([a, np.cross(d, a), d])


def top(m, B, u, v):
    """Height along the way out where a line at (u, v) meets the solid first"""
    s = m.transform(np.c_[B, np.zeros(3)]) ^ mf.Manifold.cylinder(80, .02, .02, 8).translate((u, v, -30)); return s.bounding_box()[5]


def plate(name, B, body, there, split, plain, notch):
    """there: plates that are on already; split: (u, v) of the split pegs; plain: (u, v) of a peg without catch; notch: (u, v) under an edge. -> plate, cuts for the body, entries for peg_length, text"""
    skin = load(SK / f"{name}.stl"); q = np.array(skin.bounding_box()); body = body ^ J.box(q[:3] - 3, q[3:] + 3)
    def at(u, v): z = min(top(skin, B, u + a, v + b) for a, b in ((0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3))) - .85; return J.at(B.T @ [u, v, z], -B[2], B[1])       # foot of a peg, x into the hand; the wall over it stays 0.85
    S, F, f = J.split_pegs(8., 2.0, 4.0), [at(*p) for p in split], at(*plain); one = mf.Manifold.cylinder(40, 3, 3).translate((0, 0, -20)).transform(J.X_FROM_Z[:3])         # the first of the pair
    ring, boss = add(*[J.move(J.cyl(1.35, 0, 9), M) for M in F]), add(*[J.move(J.cyl(r, -5, 9), M) for M, r in [*((M, 2.6) for M in F), (f, 2.2)]])                         # ring: frees the slits down to the foot
    way = add(*[there.translate(tuple(-B[2] * t)) for t in np.arange(0, 5, .2)]); print(f"  {name}: way past the plate before it takes {(skin ^ way).volume():.3f} mm3 off the edge")
    under = way + add(*[body.translate(tuple(-B[2] * t)) for t in np.arange(0, 6.1, .5)], *[body.translate(tuple(s)) for s in shifts(CLEAR)])      # the body, a little larger, and all it would touch on the way
    p = skin - (hollow(skin, body, WALL) - boss) - under - ring; p = max(p.decompose(), key=lambda m: m.volume())
    p = add(p, *[J.move(S.parts["pegs"] ^ one, M) for M in F], J.move(J.cyl(1., -.3, 3.3), f))
    y = top(body, B, *notch); cuts = [*[J.move((S.cut["host"] ^ one) + J.cyl(1.05, -1, .5), M) for M in F], J.move(J.cyl(1.1, -1, 3.7), f), J.move(J.box((y - .8, -1.5, -1.), (y + 5, 1.5, 1.)), J.at(B.T @ [*notch, 0], B[2], B[0]))]
    return p, cuts, [J.peg_entries(S, MW @ M, f"a_{name}")[0] for M in F], dict(part=f"a_{name}", hook="split pegs (2)", bend_mm=S.bends[0]["bend_mm"], strain_percent=S.bends[0]["strain_percent"], overlap_between=[[f"a_{name}", "a_hand"]])


def body():
    """-> (palm and fingers without the plates, the fifteen finger plates)"""
    core = load(SK / "hand_core.stl").simplify(.01); caps = add(*[load(SK / f"{n}.stl").simplify(.008) for n in FINGERS])
    return core.trim_by_plane((1., 0, 0), TOP), caps


def main():
    low_priority(); fast = "--plates" in sys.argv              # only the two plates, for trying
    done = mf.Manifold()
    G, caps = body(); whole = G + caps; print("body", round(G.volume()), "caps", round(caps.volume()), len(caps.decompose()), "whole", round(whole.volume()), len(whole.decompose()))
    rows, cuts, pegs, steps = [], [], [], []
    for name, out, a in (("hand_back", *BACK), ("knuckle_plate", *KNUCK)):
        B = basis(out); p, c, e, s = plate(name, B, whole + J.cyl(NECK - .7, 33.3, 46), done, *a); done += p; save(p, f"a_{name}"); cuts += c; pegs += e
        d = [round(float(x), 4) for x in MW[:3, :3] @ B[2]]; rows.append(dict(name=f"a_{name}", body="hand", kind="shell", colour="white", what="resin; two split pegs and one plain peg into a_hand", ref="hand_shell")); steps.append(dict(step=f"{name.replace('_', ' ')} onto the hand", parts=[f"a_{name}"], way_out_world=d, snap=[s]))
    if fast: return
    horn = grown(done ^ J.box((38, -12, 0), (46.5, 5, 12)), .15); neck = J.cyl(NECK + .05, 33, 46) ^ add(*[horn.translate(tuple(basis(BACK[0])[2] * t)) for t in np.arange(0, 5, .25)])                             # the back plate reaches over the neck and sinks 0.7 into it
    rings = add(*[J.cyl(9, x, x + .5) - J.cyl(NECK - .4, 30, 50) for x in (36.4, 37.9, 39.4)]); lines = add(*[J.box((x, -1.2, 4), (x + .5, 4.4, 9)) for x in (45.4, 46.6)]) - G.translate((0, 0, -.4))      # black bands of the wrist and of the notch, 0.4 deep
    cuts += [neck, rings, lines]
    old = J.box((TOP - .02, -40, -50), (100, 40, 50)) - J.cyl(NECK + .02, 40, 46); near = grown(caps.simplify(.01), .1)                               # everything of the old palm and fingers goes
    save(G, "hand_body"); save(caps, "finger_plates"); save(old - whole - grown(caps.simplify(.01), .05), "old_hand"); save(near - whole, "old_hand_at_plates"); save(add(*cuts), "holes")
    for q in peg_length.measured(pegs, HERE): print("  peg", q["part"], "planned", q["L"], q["strain_design"], "% measured", q["free_length_mm"], q["strain"], "%")
    for s in steps: s["snap"][0]["strain_percent"] = max(q["strain"] for q in pegs if q["part"] == s["parts"][0])
    white = ["white", "hand_shell"]
    d = dict(finished=True, parts=rows, frame_edits=[dict(part="a_hand", add=["hand_body.stl", "finger_plates.stl"], subtract=["old_hand.stl", "old_hand_at_plates.stl", "holes.stl"], paint={"finger_plates.stl": white, "old_hand_at_plates.stl": white})], steps=steps)
    (HERE / "piece.json").write_text(json.dumps(d, indent=1), encoding="utf-8")


# way out (world), split pegs, plain peg, notch: (u, v) along and across the hand, seen along the way
BACK = (-.977, .149, .151), (((50., 0.), (50., 8.)), (56.5, 4.), (52., 15.))
KNUCK = (-.988, .151, .033), (((61., 2.6), (58.6, 9.)), (60.2, -2.9), (58.5, 16.5))      # 7 degrees lower than the back plate, so that it clears the edge of that
if __name__ == "__main__": main()

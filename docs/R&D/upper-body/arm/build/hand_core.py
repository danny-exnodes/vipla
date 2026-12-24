"""Hand of ref/outer.stl as a core for the armour: palm set back by SET mm, fingers as they are. Writes env/cache/upper-body/arm/hand-core.stl, read by frame.py."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "contract"))
import numpy as np, scipy.ndimage as nd, manifold3d as mf, json, os
from PIL import Image, ImageDraw
import lib as L
UP = L.UP; C = json.loads((UP / "contract/contract.json").read_text(encoding="utf8")); MW = np.array(C["servos"]["a_wrist_servo"]["matrix"]); CACHE = L.ROOT / "env/cache/upper-body/arm"
H, SET, PALM, DEEP, SLOT = .25, 1.3, (44., 62.), .8, (-.8, 4.9, 10.6)                                         # grid, set back, palm from..to along the wrist shaft, depth of the finger joints, gaps between the fingers
def core():
    o = L.load(UP / "ref/outer.stl") ^ L.box((-135, -40, 170), (-60, 60, 240)); n = MW[:3, 0]; o = o.trim_by_plane(tuple(n), float(n @ MW[:3, 3] + 40)); o = max(o.decompose(), key=lambda m: m.volume())
    b = L.bounds(o); lo = b[0] - 2; k = np.ceil((b[1] - b[0] + 4) / H).astype(int); V = np.zeros(k, bool)
    for i in range(k[2]):
        im = Image.new("L", (int(k[0]) * 3, int(k[1]) * 3)); d = ImageDraw.Draw(im); fill = np.zeros((k[1] * 3, k[0] * 3), bool)
        for p in o.slice(float(lo[2] + i * H)).to_polygons():
            im = Image.new("1", (int(k[0]) * 3, int(k[1]) * 3)); ImageDraw.Draw(im).polygon([((x - lo[0]) / H * 3 + 1, (y - lo[1]) / H * 3 + 1) for x, y in p], fill=1); fill ^= np.array(im)
        V[:, :, i] = (fill.reshape(k[1], 3, k[0], 3).sum((1, 3)) >= 5).T
    S = nd.gaussian_filter((nd.distance_transform_edt(V) - nd.distance_transform_edt(~V)).astype(np.float32) * H, 1.8)
    g = np.stack(np.meshgrid(*[lo[a] + np.arange(k[a]) * H for a in range(3)], indexing="ij"), -1); x = (g - MW[:3, 3]) @ n
    S = S - SET * np.clip((PALM[1] - x) / 1.2, 0, 1) * (x < PALM[1])
    w = (g - MW[:3, 3]) @ MW[:3, 1:3]; e, m = w @ [.95, -.31], w @ [.31, .95]                       # across the fingers; out of the back of the hand
    fing = e > -7.2; row = np.clip(np.floor((e - SLOT[0]) / 5.7) + 1, 0, 3).astype(int); shift = np.array([-1.2, .4, .5, -.9])[row]
    along = lambda x0, m0, deg: (x - x0) * np.cos(np.radians(deg)) - (m - m0) * np.sin(np.radians(deg))
    groove = lambda S, u, where: np.where(where, np.minimum(S, np.maximum(S - DEEP, np.abs(u) - .65)), S)
    for x0, m0, deg in ((65.4, -5.5, 32), (71.3, -13., 45), (76., -18.5, 52)): S = groove(S, along(x0, m0, deg) - shift, fing & (x > PALM[1]))
    t = lambda x0: ((w - [-14., -16.]) @ [-.2, -.75] + (x - x0) * .63)
    for x0 in (52.5, 60.5): S = groove(S, t(x0), ~fing)
    for q in SLOT: S = np.minimum(S, np.maximum(np.abs(e - q) - .4, 1. - along(65.4, -5.5, 32)))
    from skimage import measure                                                  # below: the second term rounds off what is thinner than about 0.6
    v, t, *_ = measure.marching_cubes(nd.gaussian_filter(np.minimum(S, .45 - nd.distance_transform_edt(S < .32).astype(np.float32) * H), .8), 0.); v = v * H + lo
    m = mf.Manifold(mf.Mesh(np.asarray(v, np.float32), np.asarray(t[:, ::-1], np.uint32)))
    m = m if m.volume() > 0 else mf.Manifold(mf.Mesh(np.asarray(v, np.float32), np.asarray(t, np.uint32)))
    return max(m.decompose(), key=lambda q: q.volume()).simplify(.07)
if __name__ == "__main__":
    m = core(); L.save(m, CACHE / "hand-core.stl"); print(m.status(), m.num_tri(), round(m.volume() / 1000, 2), L.bounds(m).round(1).tolist()); w = L.put(m, np.linalg.inv(MW)); print("wrist frame", L.bounds(w).round(1).tolist())

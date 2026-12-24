"""Shape kit for everything above the waist: the leg kit (../../hip-pelvis/build/kit.py) with other zones, pictures and frames.

    from kit import *        # Part, build, save, load, check, X, Y, Z, box, loft, shell, cone, hull, image_line, lift, paint via score.py ...

Build in WORLD mm, middle parts whole, arm parts for the LEFT arm (x < 0). Zones: torso, arm, head. Ids, colours and lines: ../ref/parts-ref.json.
Views: full, side2, back; full_L, full_R, back_L, back_R = one arm each. full_R and back_R show the robot's RIGHT arm, their camera is mirrored, so
that cone('full_R', 'shoulder_pad') cuts the LEFT arm. stance 'view' = parts stand as each picture shows them (../ref/poses.json), 'mean' = fixed cameras."""
import importlib.util, json, math, os, pathlib, sys
import numpy as np
import scipy.ndimage as nd
from PIL import Image

TOOLS = pathlib.Path(__file__).resolve().parent
UB = TOOLS.parent
REFDIR = pathlib.Path(os.environ.get("UB_REF", UB / "ref"))          # pictures masks, poses, outer.stl
os.environ.setdefault("LSB_CACHE", str(UB.parents[2] / "env/cache/upper-body/lsb"))
os.environ.setdefault("NUMBA_CACHE_DIR", str(UB.parents[2] / "env/cache/upper-body/numba"))
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
_s = importlib.util.spec_from_file_location("kit_leg", UB.parent / "hip-pelvis/build/kit.py")
K = importlib.util.module_from_spec(_s); sys.modules["kit_leg"] = K; _s.loader.exec_module(K)

REF = json.loads((REFDIR / "parts-ref.json").read_text(encoding="utf-8"))
PARTS = {p["id"]: p for p in REF["parts"]}
POSES = json.loads((REFDIR / "poses.json").read_text(encoding="utf-8"))
ZONES = ["torso", "arm", "head"]
VIEWS = {v: (v.split("_")[0], v[-1] if "_" in v else "C") for v in ("full", "side2", "back", "full_L", "full_R", "back_L", "back_R")}
BLADE = ("blade", "cuff")
_mid = np.eye(4); _mid[:3, 3] = 0, 0, 370
MIRROR = np.diag([-1.0, 1, 1, 1])
RAD = math.pi / 180


def _turn(axis, deg, c):
    a = np.asarray(axis, float); k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); s, q = math.sin(deg * RAD), math.cos(deg * RAD)
    M = np.eye(4); M[:3, :3] = np.eye(3) + s * k + (1 - q) * k @ k; M[:3, 3] = c - M[:3, :3] @ c
    return M


def pose(cam, side="C", what="", stance="view"):
    """4x4: build position -> where the part stands in the picture. side L or R for arm parts, what='blade' for blade and cuff."""
    if stance != "view": return np.eye(4)
    p = POSES["picture"][cam]; M = _turn([0, 0, 1], p[3], np.array([0, 7.58, 0])); M[:3, 3] += p[:3]
    if cam == "back" and side != "C":
        a = [*POSES["blade_in_back" if what == "blade" else "arm_in_back"], 0][:5]; s = -1 if side == "L" else 1
        A = _turn([0, 1, 0], -s * a[3], np.array([s * 57.7, 0, 378.4])); A[:3, 3] += s * a[0] + a[4], a[1], a[2]; M = M @ A
    return M


def camera(view, stance="view", what=""):
    """(3x4 matrix, focal length in px) for points in the build position."""
    cam, sd = VIEWS[view]
    M = np.array(K.CAM["views"][cam]["P"]) @ pose(cam, sd, what, stance)
    return (M @ MIRROR if sd == "R" else M), K.CAM["views"][cam]["K"][0][0]


_OLD = {n: getattr(K, n) for n in ("near_half",)}


def ref_polys(view, *ids):
    """Pixel polygons of parts in a view; full_L ... back_R give one arm only."""
    cam, sd = VIEWS[view]; mid = {"full": 575, "back": 565}.get(cam); o = [np.array(p) for i in ids for p in PARTS[i]["views"].get(cam, [])]
    return o if sd == "C" or mid is None else [p for p in o if (p[:, 0].mean() < mid) == ((sd == "R") == (cam == "full"))]


def ref_line(view, part, name):
    return [np.array(q["pts"]) for q in PARTS[part]["lines"].get(VIEWS[view][0], []) if q["name"] == name]


def near_half(view, offset=0.0, F=_mid, c=(0.0, 0.0), stance="view"):
    """Half space on the camera's side of the axis c of frame F. For the arm give F = F_uarm or F_farm."""
    return _OLD["near_half"](view, offset, F, c, stance)


def hull(views=("full", "side2", "back"), parts=None, hidden_by=(), slack=0.0, stance="view"):
    """Largest body inside the outlines (all of it, or only the given parts; pixels of 'hidden_by' and of the lower body are unknown)."""
    H = None
    for v in views:
        L = np.array(Image.open(REFDIR / f"part-{VIEWS[v][0]}.png")); k = (v, tuple(parts or ()), tuple(hidden_by))
        if parts and not np.isin(L, [PARTS[i]["index"] for i in parts]).any(): continue
        if k not in K._SIL:
            m = L > 0 if parts is None else np.isin(L, [PARTS[i]["index"] for i in [*parts, *hidden_by]] + [255])
            D = nd.distance_transform_edt(~m) - nd.distance_transform_edt(m); K._SIL[k] = K.Tab((0.0, 0.0), (1.0, 1.0), nd.gaussian_filter(D - 0.5 * np.sign(D), 0.6).T)
        a, b, s = K._cam_uvd(v, stance); f = K.lookup2(a, b, K._SIL[k]) * s; H = f if H is None else K.vmax(H, f)
    return H - slack


def _limb(a, b):
    """Frame of a limb of the LEFT arm: origin a, z from b up to a, x = outward, y = front."""
    a, b = np.asarray(a, float), np.asarray(b, float); return K._frame(a, [-1.0, 0, 0], a - b)


F_uarm = _limb([-57.7, -20.3, 378.4], [-74.2, -20.1, 327.5])     # shoulder roll centre -> elbow
F_farm = _limb([-74.2, -20.1, 327.5], [-103.3, 4.9, 237.5])      # elbow -> wrist
FRAMES = {"world": np.eye(4), "uarm": F_uarm, "farm": F_farm}
BOX = {"torso": (np.eye(4), [-70, -60, 285], [70, 65, 420]), "arm": (np.eye(4), [-135, -65, 190], [-38, 45, 425]), "head": (np.eye(4), [-32, -45, 395], [32, 65, 472])}


def load(folder):
    """A folder of save(), or a module folder / its out folder (stl/ + manifest.json with 'module', 'colour', 'ref', 'cover')."""
    f = pathlib.Path(folder); f = f if (f / "manifest.json").exists() else f / "out"; o = {}
    for p in json.loads((f / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        s = next((q for q in (f / p["file"], f / "stl" / p["file"]) if q.exists()), None); z = p.get("zone") or p.get("module") or {"t": "torso", "a": "arm", "h": "head"}.get(p["name"][0])
        if s is None or z not in ZONES or p.get("stub"): continue
        c = p.get("colour") or "black"; short = p["name"].split("_", 1)[-1]; r = p.get("ref") or (short if short in PARTS else "")
        o[p["name"]] = K.Mesh(*K.read_stl(s), p.get("bodies", 1), name=p["name"], colour=c if c in K.COLOURS else "black", zone=z, link=p.get("link", ""), ref=r if r in PARTS else "", cover=p.get("cover", ""))
    return o


for _n, _v in dict(REF=REF, PARTS=PARTS, ZONES=ZONES, VIEWS=VIEWS, BOX=BOX, FRAMES=FRAMES, F_leg=_mid, F_knee=_mid, camera=camera, ref_polys=ref_polys, ref_line=ref_line, near_half=near_half, hull=hull, load=load).items():
    setattr(K, _n, _v)          # the functions of the leg kit now work with these
globals().update({n: v for n, v in vars(K).items() if not n.startswith("__") and n not in ("HERE", "LS")})
HERE = TOOLS

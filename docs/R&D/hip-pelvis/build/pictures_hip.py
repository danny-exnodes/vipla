"""Pictures of the lower body: hip module (frame, armour) with both legs. CPU render.   "$VIPLA_PY" pictures_hip.py [prep full fitted side2 back xray module poses] [--samples 64]
prep writes full meshes to <temp>/hipmerge/hi: frozen leg meshes of assemble.py, ../out/stl for everything else."""
import json, pathlib, sys, argparse, shutil
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "concept"))
import numpy as np, trimesh
from PIL import Image, ImageDraw
import pictures as PIC
from assemble import TEMP
from kit import CAM, ROOT
from locate import SHIFT
import frame_pelvis as FP, interface_check as IC, sim
R = pathlib.Path(__file__).resolve().parent.parent; OUT = R / "out"; TMP = TEMP.parent.parent / "hipmerge"; HI = TMP / "hi"; MIR = np.diag([-1., 1, 1, 1]); I4 = np.eye(4)
MAN = {p["name"]: p for p in json.load(open(OUT / "manifest.json"))["parts"]}; KIN = json.load(open(OUT / "kinematics.json")); BODY = {n: b for b, v in KIN["bodies"].items() for n in v["parts"]}
OFF = ("stand_tube", "stand_plug")
CROP = {"full": (350, 515, 870, 1450), "side2": (400, 515, 760, 1450), "back": (290, 515, 840, 1450)}
def prep():
    from scipy.spatial import cKDTree
    HI.mkdir(parents=True, exist_ok=True); doc = {p["name"]: p for p in json.load(open(TEMP / "hi/manifest.json", encoding="utf-8"))["parts"]}; doc.pop("ghost_hip_servo", None); keep = []
    for n, p in doc.items():
        if n.startswith("screw_hip") or n in MAN: continue
        shutil.copyfile(TEMP / f"hi/{n}.npz", HI / f"{n}.npz"); keep.append(p)
    rel = {"hip_drum": ["hip_drum", "hip_rod_front"], "front_cover": ["hip_hose", "hip_piston"], "belt_liner": ["belt_rail"]}
    REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    for n, p in MAN.items():
        m = trimesh.load(OUT / f"stl/{n}.stl"); lab = np.zeros(len(m.faces), np.int32); p = json.loads(json.dumps(p)); q = np.fromfile(OUT / f"stl/{n}.stl", REC, offset=84)
        if len(q) == len(lab): lab = q["a"].astype(np.int32)
        if n in rel:
            p["paint"] = {n: ["black", ""], n + "_relief": ["light" if n == "hip_drum" else "gunmetal", ""]}
            for a in rel[n]:
                s = trimesh.load(R / f"out-armour/stl/{a}.stl"); d, i = cKDTree(np.c_[s.triangles_center, 2 * s.face_normals]).query(np.c_[m.triangles_center, 2 * m.face_normals]); lab[d < .45] = 1
        np.savez(HI / f"{n}.npz", v=np.asarray(m.vertices, np.float32), t=np.asarray(m.faces, np.int32), lab=lab); keep.append(p)
    json.dump(dict(parts=keep), open(HI / "manifest.json", "w")); print("prep", len(keep))
def rigid(a, b):                                             # link: planar motion between two pin pairs is found by the caller
    return b @ np.linalg.inv(a)
def bodies(p, r, k):
    """{body: 4x4} of the left side"""
    M = FP.Mr(r); T = {b: M @ FP.Mp(p) @ q for b, q in sim.Mechanism(KIN_LEG).pose(hip=0., knee=float(k))[0].items() if b != "pelvis"}; T["pelvis"] = I4; T["yoke"], T["flange"] = M, M @ FP.Mp(p)
    w = lambda a, b: np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0]))
    (a0, b0), (a1, b1) = FP.p_pins(0), FP.p_pins(p); rx = lambda t: FP.rot(np.zeros(3), np.array([1., 0, 0]), t); sh = lambda f, u: np.array([[1, 0, 0, 0], [0, 1, 0, f], [0, 0, 1, u], [0, 0, 0, 1.]])
    T["pitch_link"] = M @ FP.L @ sh(*a1) @ rx(w(a1, b1) - w(a0, b0)) @ sh(-a0[0], -a0[1]) @ FP.Li; T["pitch_horn"] = M @ FP.L @ sh(*FP.SP) @ rx(w(FP.SP, a1) - w(FP.SP, a0)) @ sh(-FP.SP[0], -FP.SP[1]) @ FP.Li
    (a0, b0), (a1, b1) = FP.r_pins(0), FP.r_pins(r); S = (FP.PR[0] + FP.SR[0], FP.PR[2] + FP.SR[1]); Y = np.array([0, 1., 0]); sz = lambda q: np.array([[1, 0, 0, q[0]], [0, 1, 0, 0], [0, 0, 1, q[1]], [0, 0, 0, 1.]])
    ry = lambda t: FP.rot(np.zeros(3), Y, -t); T["roll_link"] = sz(a1) @ ry(w(a1, b1) - w(a0, b0)) @ sz((-a0[0], -a0[1])); T["roll_horn"] = sz(S) @ ry(w(S, a1) - w(S, a0)) @ sz((-S[0], -S[1])); return T
KIN_LEG = json.load(open(FP.STL.parent / "kinematics.json"))
FIX = {"pelvis", "roll_horn", "roll_link"}
def place(l, r, legs=(I4, I4), pel=I4, right=True):
    """{part: [4x4]} for poses (pitch, roll, knee); legs = extra transform of everything that is not on the pelvis (left, right)"""
    TL, TR = bodies(*l), bodies(*r); o = {}
    for n, b in BODY.items():
        mid = MAN.get(n, {}).get("side") == "middle"; A = [(pel if b in FIX else legs[0]) @ TL[b]]
        if not mid and right: A.append((pel if b in FIX else legs[1]) @ MIR @ TR[b])
        o[n] = [np.asarray(a).tolist() for a in A]
    return o
def shoot(job, name, samples):
    d = TMP / "render"; d.mkdir(parents=True, exist_ok=True); f, o = d / f"{name}.json", d / f"{name}.png"; f.write_text(json.dumps({**dict(lights=PIC.LIGHTS, samples=samples, legs=[I4.tolist()], hide=list(OFF), mode="beauty", cpu=7), **job, "hi": str(HI), "out": str(o)}), encoding="utf-8"); o.unlink(missing_ok=True)
    import subprocess; r = subprocess.run([PIC.BLENDER, "-b", "--factory-startup", "-P", str(R / "build/render_blender.py"), "--", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not o.exists(): raise SystemExit(r.stdout[-2500:] + r.stderr[-2500:])
    print("rendered", name, flush=True); return Image.open(o).convert("RGB")
Z3 = (0, 0, 0)
def compare(v, s, fitted=False):
    """fitted: only for "full": pelvis and each leg moved to their place in this one picture -> compare-full-fitted.png"""
    L_ = [np.array(q) for q in PIC.legs(v)]; T = np.eye(4)
    if fitted: T[:3, 3] = SHIFT
    else: L_ = [I4, MIR]                                     # one rigid robot, without the scorer's per-view stance correction (it moves legs and yoke covers against the pelvis)
    x0, y0, x1, y1 = CROP[v]; S = min(1.9, 990 / (x1 - x0)); c = CAM["views"][v]
    b = shoot(dict(width=1104, height=1472, K=c["K"], Rt=np.c_[c["R"], c["t"]].tolist(), crop=CROP[v], scale=S, hide=["stand_tube"], place=place(Z3, Z3, (L_[0], L_[1] @ MIR), T)), v, s)
    a = Image.open(ROOT / c["image"]).convert("RGB").crop(CROP[v]).resize(b.size, Image.LANCZOS); o = Image.new("RGB", (a.width + b.width + 8, a.height + 34)); o.paste(a, (0, 34)); o.paste(b, (a.width + 8, 34)); d = ImageDraw.Draw(o)
    d.text((10, 5), "Concept", font=PIC.font(20), fill=(235, 235, 235)); d.text((a.width + 18, 5), "Computer model, pelvis moved 11.6 mm sideways, legs fitted to this picture" if fitted else "Computer model, one rigid robot, same camera", font=PIC.font(20), fill=(235, 235, 235)); o.save(OUT / f"compare-{v}{'-fitted' if fitted else ''}.png", optimize=True)
def cam(az, el, tgt, f, size): return PIC.look(az, el, tgt, 1500, f, size)
TINT = {"pelvis_frame": (.05, .19, .55), "hip_yoke": (.85, .24, .03), "hip_flange": (.10, .42, .14), "waist_servo": (.62, .02, .03), "roll_servo": (.62, .02, .03), "pitch_servo": (.62, .02, .03), "roll_link": (.85, .65, .03), "pitch_link": (.85, .65, .03),
        "roll_cover": (.05, .45, .55), "pitch_cover": (.05, .45, .55), "roll_key": (.05, .45, .55), "waist_key": (.05, .45, .55), "spacer": (.75, .33, .08), "thigh_bone": (.16, .18, .22), "hip_lock": (.30, .05, .42)}
def xray(s):
    W, H = 760, 700; only = [n for n in MAN if n not in OFF] + ["knee_servo"]; J = [("From the front", 0), ("From the outer front", 50), ("From behind", 180)]; o = Image.new("RGB", (3 * W, H + 100), (9, 11, 14)); d = ImageDraw.Draw(o)
    hide = [n for n in BODY if n not in MAN or n in ("thigh_bone", "thigh_inner_black", "hip_well", "hip_disc")] + list(OFF)
    for i, (t, az) in enumerate(J):
        im = shoot({**cam(az, 6, (0, 2, 254), 9000, (W, H)), "mode": "xray", "tint": TINT, "floor": False, "ambient": .25, "hide": hide, "place": place(Z3, Z3)}, f"xray{i}", s); o.paste(im, (i * W, 50)); d.text((i * W + 20, 12), t, font=PIC.font(24), fill=(235, 235, 235))
    x = 20
    for n, t in (("waist_servo", "servos"), ("pelvis_frame", "pelvis frame"), ("hip_yoke", "yoke, turns outward"), ("hip_flange", "flange, turns forward, carries the leg"), ("roll_link", "links"), ("roll_cover", "sliding covers and keys"), ("hip_lock", "lock ring of the leg")):
        c = tuple(int(255 * (12.92 * v if v < .0031 else 1.055 * v ** (1 / 2.4) - .055)) for v in TINT[n]); d.rectangle([x, H + 66, x + 16, H + 82], fill=c); d.text((x + 23, H + 60), t, font=PIC.font(19), fill=(215, 220, 225)); x += 50 + int(d.textlength(t, font=PIC.font(19)))
    o.save(OUT / "xray.png", optimize=True)
def module(s):
    W, H = 1500, 1300; away = np.eye(4); away[:3, 3] = (-75, 0, -15); P = place(Z3, Z3); leg = [n for n in BODY if n not in MAN or MAN[n]["module"] == "leg"]
    for n in leg: P[n] = [away.tolist()]
    out = {"hip_disc": 34, "hip_lock": 20}
    for n, x in out.items(): q = away.copy(); q[:3, 3] += FP.U * x; P[n] = [q.tolist()]
    c = cam(28, 8, (-50, 0, 137), 4900, (W, H)); im = shoot({**c, "place": P, "floor": False, "backdrop": (.035, .040, .047), "ambient": .16}, "module", s); d = ImageDraw.Draw(im); d.text((20, 14), "Hip module and left leg, unplugged", font=PIC.font(26), fill=(235, 235, 235)); im.save(OUT / "module.png", optimize=True)
def poses(s):
    W, H = 760, 860; Q = [("Straight", Z3, Z3, -32), ("45 forward", (45, 0, 0), (45, 0, 0), 70), ("10 rearward", (-10, 0, 0), (-10, 0, 0), 70), ("20 outward", (0, 20, 0), (0, 20, 0), 0), ("Step: 35 forward, 10 rearward", (35, 0, 25), (-10, 0, 10), 60), ("High knee: 45 forward, knee 90", (45, 5, 90), Z3, 50)]
    f = lambda i: shoot({**cam(Q[i][3], 6, (0, (0, 85, 0, 0, 25, 30)[i], 150), 3050, (W, H)), "place": place(Q[i][1], Q[i][2]), "floor": False, "backdrop": (.035, .040, .047), "ambient": .16, "cpu": 5}, f"pose{i}", s)
    with ThreadPoolExecutor(2) as ex: I_ = list(ex.map(f, range(6)))
    o = Image.new("RGB", (3 * W, 2 * (H + 40)), (9, 11, 14)); d = ImageDraw.Draw(o)
    for i, im in enumerate(I_): x, y = i % 3 * W, i // 3 * (H + 40); o.paste(im, (x, y + 40)); d.text((x + 14, y + 8), Q[i][0], font=PIC.font(22), fill=(235, 235, 235))
    o.save(OUT / "poses.png", optimize=True)
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("what", nargs="*", default=["prep", "full", "fitted", "side2", "back", "xray", "module", "poses"]); a.add_argument("--samples", type=int, default=64); a = a.parse_args()
    for w in a.what:
        if w == "prep": prep()
        elif w in CROP: compare(w, a.samples)
        elif w == "fitted": compare("full", a.samples, True)
        else: globals()[w](a.samples)

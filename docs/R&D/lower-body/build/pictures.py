"""Pictures of the complete lower body from ../out.   "$VIPLA_PY" pictures.py --tmp <scratch folder> [--smooth <old folder lower/hi>] [prep full back side2 poses exploded assembly] [--samples 48]
prep: every part from ../out/stl. --smooth: a kept part takes its finer mesh of the same surface from there (the STL files are thinned out); a part whose surface or paint areas differ is taken from the STL, the cover parts always.
Camera, light and placing of the bodies: ../../hip-pelvis/build/pictures_hip.py. Writes ../out/compare-*.png, poses.png, exploded.png and ../../shin-halves/assembly.png."""
import argparse
import ctypes
import json
import os
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))      # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
sys.path.insert(0, str(RD / "hip-pelvis/build"))
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import assemble as A  # noqa: E402
import pictures_hip as PH  # noqa: E402

FP, PIC = PH.FP, PH.PIC
Z = (0, 0, 0)
ABDOMEN = PH.ROOT / "docs/vipla/frames/VPII/links/abdomen.stl"      # present VPII abdomen, only to show the waist turning
BG = dict(floor=False, backdrop=(.035, .040, .047), ambient=.16)


def areas(p):
    """Paint areas as the renderer knows them: collect.py adds _out / _inn to the areas of a half, the finish list has them without."""
    return {k[:-4] if k[:-4] in ("ankle_fork", "ankle_fork_in", "ankle_rear_plate") else k: v for k, v in p["paint"].items()}


def prep():
    from scipy.spatial import cKDTree
    PH.HI.mkdir(parents=True, exist_ok=True)
    old = {p["name"]: p for p in json.loads((SMOOTH / "manifest.json").read_text())["parts"]} if SMOOTH else {}
    doc, own = [], []
    pocket = {p["name"] for p in json.loads((RD / "thigh-hip-covers/final/parts.json").read_text(encoding="utf-8"))["parts"]}      # changed by less than the comparison below can see
    for p in json.loads((LB / "out/manifest.json").read_text(encoding="utf-8"))["parts"]:
        n, f = p["name"], LB / "out/stl" / p["file"]
        m = trimesh.load(f, process=False)
        lab = np.fromfile(f, np.dtype([("g", "V48"), ("a", "<u2")]), offset=84)["a"].astype(np.int32)
        v, t = np.unique(np.asarray(m.vertices, np.float32), axis=0, return_inverse=True)
        t = t.reshape(-1)[np.asarray(m.faces)].astype(np.int32)
        q = {**p, "paint": areas(p)}
        o = None if n in pocket else old.get(n)
        if o and list(o["paint"])[:len(p["paint"])] == list(p["paint"]):
            d = np.load(SMOOTH / f"{n}.npz")
            a, b = trimesh.Trimesh(v, t, process=False), trimesh.Trimesh(d["v"], d["t"], process=False)
            P, Q = (trimesh.sample.sample_surface_even(x, 60000, seed=1)[0] for x in (a, b))
            far = max(cKDTree(P).query(Q)[0].max(), cKDTree(Q).query(P)[0].max())
            if far < 2.5 * max(1, a.area / 60000) ** .5 and abs(np.r_[a.bounds - b.bounds]).max() < .1:
                (PH.HI / f"{n}.npz").write_bytes((SMOOTH / f"{n}.npz").read_bytes())
                doc.append({**q, "paint": o["paint"]})
                continue
        own.append(n)
        k = dict(uv=A.carbon_uv(v)) if any(c == "carbon" for c, _ in p["paint"].values()) else {}
        np.savez(PH.HI / f"{n}.npz", v=v, t=t, lab=lab, **k)
        doc.append(q)
    m = trimesh.load(ABDOMEN)
    np.savez(PH.HI / "abdomen.npz", v=np.asarray(m.vertices, np.float32), t=np.asarray(m.faces, np.int32), lab=np.zeros(len(m.faces), np.int32))
    doc.append(dict(name="abdomen", kind="shell", zone="thigh", link="abdomen", ref="", colour="gunmetal", paint={"abdomen": ["gunmetal", ""]}))
    (PH.HI / "manifest.json").write_text(json.dumps(dict(parts=doc)))
    print(len(doc) - 1, "parts,", len(own), "from the STL files:", *own)


def poses(s):
    W, H = 760, 860
    Q = [("Straight", Z, Z, -32, 0), ("Step: 35 forward, 10 rearward", (35, 0, 25), (-10, 0, 10), 60, 25), ("High knee: 45 forward, knee 90", (45, 5, 90), Z, 50, 30), ("Legs apart: 20 outward", (0, 20, 0), (0, 20, 0), 0, 0),
         ("Waist turned 30 (present abdomen)", Z, Z, -32, 0), ("Step from behind", (35, 0, 25), (-10, 0, 10), 205, 20)]

    def one(i):
        t, l, r, az, y = Q[i]
        P, hide = PH.place(l, r), list(PH.OFF)
        if "Waist" in t:
            T = FP.rot(np.array([0, 7.58, 289.5]), np.array([0, 0, 1.]), 30)
            P["abdomen"] = P["waist_horn"] = [T.tolist()]
        else:
            hide.append("abdomen")
        return PH.shoot({**PH.cam(az, 6, (0, y, 160), 2900, (W, H)), **BG, "place": P, "hide": hide, "cpu": 5}, f"pose{i}", s)
    with ThreadPoolExecutor(2) as ex:
        I = list(ex.map(one, range(6)))
    o = Image.new("RGB", (3 * W, 2 * (H + 40)), (9, 11, 14))
    d = ImageDraw.Draw(o)
    for i, im in enumerate(I):
        x, y = i % 3 * W, i // 3 * (H + 40)
        o.paste(im, (x, y + 40))
        d.text((x + 14, y + 8), Q[i][0], font=PIC.font(22), fill=(235, 235, 235))
    o.save(PH.OUT / "poses.png", optimize=True)


# shift on the picture: right, up, towards the camera (mm). Leg shells as in the exploded picture of the leg
SHIN = {"shin_half_out": (104, -14, 0), "collar_half_out": (44, 14, 0), "calf_strip": (156, 4, 0), "calf_spear": (212, -22, 0), "cup_liner_inn": (206, -44, 40), "ankle_ring_out": (158, 0, 0), "ankle_ring_inn": (186, 0, 0),
        "shin_half_inn": (-66, -30, 0), "collar_half_inn": (-190, -20, 0), "shin_front_plate": (-150, -14, 40), "shin_crest": (-185, -8, 40), "knee_skirt": (-140, -8, 60), "knee_cap": (-196, 0, 80), "instep_plate": (-104, 6, 40), "toe_cap": (-110, -20, 60), "foot_strap": (-104, -6, 50)}
SPREAD = {**PIC.SPREAD, **SHIN, "thigh_spear": (240, -26, 0), "hip_disc": (150, 14, 80), "hip_lock": (128, 10, 70), "hip_well": (106, 6, 60), "slide_stop": (-92, -36, 60), "thigh_inner_black": (-62, 6, 0), "hip_strut": (-112, 10, 20)}
HIPS = {"buttock_shell": (165, 62, 0), "buttock_rim": (128, 62, 0), "rear_plate": (92, 88, -20), "hip_drum": (-52, 62, 60), "belt_gold": (92, 136, 60), "belt_white": (66, 158, 60), "belt_liner": (48, 118, 60), "crotch_strut": (-92, 92, 60), "front_cover": (-128, 92, 60), "crotch_plate": (-172, 92, 60),
        "stand_tube": (206, 98, 0), "stand_plug": (222, 68, 0), "waist_servo": (0, 128, 0), "waist_horn": (0, 142, 0), "waist_key": (-46, 134, 0)}


def exploded(s):
    W, H = 2100, 1760
    c = PH.cam(38, 6, (-54, 4, 214), 4650, (W, H))
    R = np.array(c["Rt"])[:3, :3]
    P = PH.place(Z, Z, right=False)
    for n, b in PH.BODY.items():
        r, u, t = SPREAD.get(n) or HIPS.get(n) or {"yoke": (0, 48, 0), "flange": (0, 34, 0), "pitch_horn": (0, 48, 0), "pitch_link": (0, 48, 0), "pelvis": (0, 98, 0), "roll_horn": (0, 98, 0), "roll_link": (0, 98, 0)}.get(b, (0, 0, 0))
        M = np.eye(4)
        M[:3, 3] = r * R[0] - u * R[1] - t * R[2]
        P[n] = [M.tolist()]
    im = PH.shoot({**c, **BG, "mode": "exploded", "tint": {k: v for k, v in PH.TINT.items() if k != "thigh_bone"}, "place": P, "hide": ["abdomen"], "cpu": 9}, "exploded", s)
    ImageDraw.Draw(im).text((24, 18), "Lower body taken apart (left half and middle): shells in their finish, frame and servos in signal colours", font=PIC.font(26), fill=(235, 235, 235))
    im.save(PH.OUT / "exploded.png", optimize=True)


# ------------------------------------------------------------------ the split shin and ankle ring going on
W7, H7 = 800, 980
ANKLE = ["ankle_cross", "foot_riser", "ankle_pin_roll", "ankle_pin_pitch", "ball_stud_up", "ball_stud_lo", "ankle_hub_out", "ankle_hub_in"]
RINGS, DISCS = ["ankle_ring_out", "ankle_ring_inn"], ["ankle_disc_out", "ankle_disc_in"]
LATE = ["toe_cap", "heel_tab"]                               # foot armour that follows the shin
OUTW, FRONT = np.array([-.958, -.248, .143]), np.array([-.247, .969, .023])      # ways out: ../out/build-order.json
HUB = np.array([-.956, -.292, -.002])


def steps():
    """caption, parts, {part: way (mm)}, camera (az, el, target, f), toe angle"""
    sh = ["shin_half_out", "collar_half_out", "shin_half_inn", "collar_half_inn", "shin_front_plate", "calf_strip", "calf_spear", "shin_crest"]
    low = [n for n, b in PH.BODY.items() if (b in ("shin", "knee_block", "ankle_cross", "foot") or "ankle" in b) and n not in sh + LATE]
    m = lambda d, *n: {k: d for k in n}
    side = {**m(OUTW * 34, *sh[:2]), **m(-OUTW * 34, *sh[2:4])}
    apart = {**m(OUTW * 44, sh[0]), **m(OUTW * 4, sh[1]), **m(-OUTW * 44, sh[2]), **m(-OUTW * 4, sh[3])}
    leg = (0, 0, 84)
    return [("Ốp hai nửa vòng đen\nvào khung cổ chân, từ hai bên", ANKLE + RINGS, {RINGS[0]: HUB * 22, RINGS[1]: -HUB * 22}, (205, 20, None, 21000), 0),
            ("Bấm hai nắp tròn vào hai bên\nđể khoá vòng lại", ANKLE + RINGS + DISCS, {DISCS[0]: HUB * 17, DISCS[1]: -HUB * 17}, (205, 20, None, 21000), 0),
            ("Cài hai mảnh cổ đen\nvào hai nửa vỏ ống chân", sh[:4], apart, (12, 8, None, 9600), 0),
            ("Chúc mũi chân xuống,\nốp nửa ngoài rồi nửa trong", low + sh[:4], side, (12, 8, leg, 9000), -18),
            ("Bấm tấm trước vào,\nche đường ghép phía trước", low + sh[:5], m(FRONT * 46, sh[4]), (68, 10, leg, 9000), -18),
            ("Bấm dải carbon, rồi mũi kim loại,\nche đường ghép phía sau", low + sh[:7], {sh[5]: -FRONT * 34, sh[6]: -FRONT * 62}, (118, 10, leg, 9000), -18),
            ("Bấm mảnh chữ Y vào sau cùng,\nngay dưới gối", low + sh, m(FRONT * 46, sh[7]), (62, 10, leg, 9000), -18),
            ("Xong: mũi chân đặt lại bằng,\nlắp nốt mũi giày và nẹp gót", low + sh + LATE, {}, (38, 8, leg, 9000), 0)]


def assembly(s):
    mech, Q = PH.sim.Mechanism(PH.KIN_LEG), steps()

    def one(i):
        t, parts, mv, (az, el, tgt, f), toe = Q[i]
        T, P, V = mech.pose(ankle_pitch=float(toe))[0], {n: [] for n in [*PH.BODY, "abdomen"]}, {}
        for n in parts:
            M = np.eye(4)
            M[:3, 3] = mv.get(n, np.zeros(3))
            M = M @ T[PH.BODY[n]]
            P[n] = [M.tolist()]
            V[n] = np.load(PH.HI / f"{n}.npz")["v"] @ M[:3, :3].T + M[:3, 3]
        c = PH.PIC.look(az, el, (0, 0, 0), 2000, f, (W7, H7))                 # then moved so that the drawn parts stand in the middle
        R = np.array(c["Rt"])[:3, :3]
        q = np.concatenate(list(V.values())) @ R.T
        mid = R.T @ ((q.min(0) + q.max(0)) / 2)
        c = PH.PIC.look(az, el, mid, 2000, f, (W7, H7))
        px = np.concatenate([[PIC.to_px(c, p) for p in v[::97]] for v in V.values()])
        print(i + 1, "picture range of the parts", px.min(0).round(), px.max(0).round(), flush=True)
        im = PH.shoot({**c, "mode": "exploded", "floor": False, "backdrop": (.085, .095, .108), "ambient": .13 if i < 2 else .30, "tint": {"ankle_cup": (.85, .65, .03)}, "place": P, "hide": []}, f"step{i}", s)
        return im
    with ThreadPoolExecutor(2) as ex:
        I = list(ex.map(one, range(len(Q))))
    sheet(Q, I)


def arrow(d, a, b, w=9):
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    v, c = np.array([-u[1], u[0]]), b - u * 30
    for g, col in ((4, (20, 23, 28)), (0, (255, 196, 84))):
        d.line([tuple(a - u * g), tuple(c)], fill=col, width=w + 2 * g)
        d.polygon([tuple(b + u * g * 1.6), tuple(c + v * (20 + g * 1.4) - u * g), tuple(c - v * (20 + g * 1.4) - u * g)], fill=col)


def sheet(Q, I):
    G, T, C = 16, 120, 132
    BG = (30, 33, 38)
    o = Image.new("RGB", (4 * W7 + 5 * G, T + 2 * (H7 + C + G)), BG)
    d = ImageDraw.Draw(o)
    d.text((G + 14, 26), "Lắp vòng cổ chân và ống chân hai nửa: chỉ ốp và bấm, không keo, không ốc", font=PIC.font(56), fill=(238, 241, 244))
    d.text((o.width - G - 14, 48), "Ảnh không vẽ đùi. Phần nhiều màu là khung bên trong.", font=PIC.font(36), fill=(170, 178, 187), anchor="ra")
    for i, im in enumerate(I):
        x, y = G + i % 4 * (W7 + G), T + i // 4 * (H7 + C + G)
        q = ImageDraw.Draw(im)
        for a, b in ARROWS.get(i, []):
            arrow(q, a, b)
        o.paste(im, (x, y + C))
        d.rectangle([x, y, x + W7 - 1, y + C - 1], fill=(44, 49, 56))
        if i < 7:
            d.ellipse([x + 18, y + 24, x + 102, y + 108], fill=(255, 196, 84))
            d.text((x + 60, y + 66), str(i + 1), font=PIC.font(56), fill=(30, 33, 38), anchor="mm")
        d.multiline_text((x + (124 if i < 7 else 28), y + 18), Q[i][0], font=PIC.font(40), fill=(238, 241, 244), spacing=4)
    o.save(RD / "shin-halves/assembly.png", optimize=True)


# per picture: from, to (px), beside the parts
ARROWS = {0: [((121, 211), (281, 211)), ((664, 211), (505, 211))],
          1: [((108, 283), (268, 283)), ((672, 283), (513, 283))],
          2: [((344, 630), (249, 630)), ((528, 602), (636, 602))],
          3: [((211, 746), (334, 746)), ((659, 746), (544, 746))],
          4: [((230, 348), (346, 348))],
          5: [((510, 486), (415, 486)), ((658, 283), (470, 283))],
          6: [((288, 392), (375, 392))]}

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", nargs="*", default=["prep", "full", "back", "side2", "poses", "exploded", "assembly"])
    a.add_argument("--tmp", type=pathlib.Path, required=True)
    a.add_argument("--smooth", type=pathlib.Path)
    a.add_argument("--samples", type=int, default=48)
    a = a.parse_args()
    SMOOTH = a.smooth
    PH.OUT, PH.TMP, PH.HI, PH.OFF = LB / "out", a.tmp, a.tmp / "hi", ("stand_tube",)      # off the stand: the plug closes the socket
    PH.BODY = {n: b for b, v in json.loads((LB / "out/kinematics.json").read_text(encoding="utf-8"))["bodies"].items() for n in v["parts"]}
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)      # below normal, also for Blender
    _place, _shoot = PH.place, PH.shoot
    PH.shoot = lambda job, name, s: _shoot({**job, "cpu": 0}, name, s)       # graphics card
    PH.place = lambda *x, **k: {**_place(*x, **k), "abdomen": []}        # not placed = not shown
    for w in a.what:
        if w in PH.CROP:
            PH.compare(w, a.samples)
        else:
            globals()[w](a.samples) if w != "prep" else prep()

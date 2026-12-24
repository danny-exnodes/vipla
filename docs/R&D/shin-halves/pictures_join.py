"""Pictures of the joined proposal: own cameras + concept cameras.  pictures.py prep | shots <names> | sheets"""
import importlib.util as iu, json, pathlib, shutil, subprocess, sys
import zone_shin_join as H
import numpy as np
from PIL import Image, ImageDraw
import assemble as A, kit
_s = iu.spec_from_file_location("pictures_leg", kit.HERE / "pictures.py"); P = iu.module_from_spec(_s); _s.loader.exec_module(P)
HERE = pathlib.Path(__file__).resolve().parent; TMP = H.SCR; HI, HIOLD = TMP / "hi", A.TEMP / "hi"
C = np.array([-55.0, -8.0, 92.0])
NEW = list(H.REF) + ["collar_half_out", "collar_half_inn", "shin_bone"]
OLD = ("shin_shell", "calf_strip", "ankle_core", "shin_bone")
COL = {**{n: "white" for n in H.REF}, **H.COLOUR, "shin_bone": "black"}


def areas(v, t):
    """Painted areas of ankle_core carried over to a collar half: nearest face of the approved part (world mm)."""
    from scipy.spatial import cKDTree
    p = next(q for q in json.loads((HIOLD / "manifest.json").read_text(encoding="utf-8"))["parts"] if q["name"] == "ankle_core"); d = np.load(HIOLD / "ankle_core.npz")
    _, i = cKDTree(d["v"][d["t"]].mean(1)).query(np.asarray(v)[np.asarray(t)].mean(1))
    return p["paint"], d["lab"][i]


def prep():
    HI.mkdir(parents=True, exist_ok=True)
    doc = [p for p in json.loads((HIOLD / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["name"] not in OLD and p["kind"] != "ghost"]
    for p in doc: shutil.copyfile(HIOLD / f"{p['name']}.npz", HI / f"{p['name']}.npz")
    for n, m in kit.load(TMP / "fine/world").items():
        V, T = np.asarray(m.v, np.float32), np.asarray(m.t, np.int32); pa, lab = areas(V, T) if n.startswith("collar") else ({n: [COL[n], ""]}, np.zeros(len(T), np.uint16))
        np.savez(HI / f"{n}.npz", v=V, t=T, lab=lab, uv=A.carbon_uv(V)); doc.append(dict(name=n, kind="shell", zone="shin", link="shin", paint=pa))
    (HI / "manifest.json").write_text(json.dumps(dict(parts=doc)), encoding="utf-8")


def render(job, name, hi=HI):
    d = TMP / "render"; d.mkdir(exist_ok=True); f, o = d / f"{name}.json", d / f"{name}.png"
    f.write_text(json.dumps({**job, "hi": str(hi), "out": str(o)}), encoding="utf-8"); o.unlink(missing_ok=True)
    r = subprocess.run([P.BLENDER, "-b", "--factory-startup", "-P", str(HERE / "look/render_blender.py"), "--", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x4000)
    if not o.exists(): raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])


STUDIO = dict(legs=[np.eye(4).tolist()], mode="beauty", lights=P.LIGHTS, floor=False, backdrop=(.035, .040, .047), ambient=.2)
VIEWS = [("Nhìn từ phía trước", 0, 4), ("Nhìn từ phía sau", 180, 4), ("Mặt ngoài", 90, 3), ("Mặt trong", -90, 3)]
APART = dict(shin_half_out=(44, 0, 0), collar_half_out=(44, 0, -4), shin_half_inn=(-44, 0, 0), collar_half_inn=(-44, 0, -4), shin_front_plate=(0, 60, -6), shin_crest=(0, 92, 12), crest_blade=(0, 122, 14), calf_strip=(6, -72, -6), calf_spear=(6, -100, 12))
# every solid that belongs to the shin, knee or foot stays; the thigh is left out of the exploded view
R = kit.F_shin[:3, :3]; MOVE = {n: (R @ np.array(v, float)).tolist() for n, v in APART.items()}
EXV = [("ex0", 52, 12), ("ex1", 222, 12)]
SH, EXS = (820, 1960), (1480, 1300)


def shots():
    J = {}
    B = np.concatenate([[v.min(0), v.max(0)] for v in (np.load(f)["v"] for f in HI.glob("*.npz"))]); MID = (B.min(0) + B.max(0)) / 2
    for i, (_, az, el) in enumerate(VIEWS): J[f"v{i}"] = ({**P.look(az, el, MID, 1500, 10100, SH), **STUDIO, "samples": 96}, HI)
    for n, az, el in EXV: J[n] = ({**P.look(az, el, C + [0, 0, -22] + (np.array([18., 24., 0]) if n == "ex0" else 0), 2000, 12800, EXS), **STUDIO, "samples": 96, "move": MOVE, "hide": HIDE + (["calf_strip", "calf_spear"] if n == "ex0" else ["shin_front_plate", "shin_crest", "crest_blade"])}, HI)
    for v in ("full", "back"):
        x0, y0, x1, y1 = P.CROP[v]; S = min(1.9, 990 / (x1 - x0))
        J[f"new-{v}"], J[f"old-{v}"] = (P.job(v, S, 96), HI), (P.job(v, S, 96), HIOLD)
    return J


LEGP = {p["name"]: p for p in json.loads((kit.HERE.parents[1] / "leg-snap/build/out/stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
HIDE = [n for n, p in LEGP.items() if p["link"] in ("thigh", "front_slide", "slide_wire", "servo_knee", "rod_knee", "horn_knee") or p["zone"] == "thigh"]
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "prep": prep()
    if a[0] == "shots":
        for n in a[1:]: J = shots()[n]; render(J[0], n, J[1])


def sheets():
    BG, FG, DIM = (30, 33, 38), (238, 241, 244), (170, 178, 187)
    im = lambda n: Image.open(TMP / "render" / f"{n}.png").convert("RGB"); f = P.font
    # (a) four sides
    L = [im(f"v{i}") for i in range(4)]; w, h = L[0].size; o = Image.new("RGB", (4 * w, h + 210), BG); d = ImageDraw.Draw(o)
    d.text((40, 24), "Ống chân chia hai nửa: dáng đề xuất", font=f(58), fill=FG)
    for i, q in enumerate(L):
        o.paste(q, (i * w, 130)); t = VIEWS[i][0]; d.text((i * w + (w - d.textlength(t, font=f(42))) / 2, h + 142), t, font=f(42), fill=FG)
    o.save(HERE / "proposal.png", optimize=True)
    # (b) taken apart; labels: text, point on the picture, place of the text
    L = [im("ex0"), im("ex1")]; w, h = L[0].size; o = Image.new("RGB", (2 * w, h + 210), BG); d = ImageDraw.Draw(o)
    d.text((40, 24), "Các mảnh tách rời", font=f(58), fill=FG)
    for i, (q, t) in enumerate(zip(L, ("Nhìn từ phía trước", "Nhìn từ phía sau"))):
        o.paste(q, (i * w, 110)); d.text((i * w + (w - d.textlength(t, font=f(40))) / 2, h + 130), t, font=f(40), fill=DIM)
    for i, s, at, xy in LABELS:
        a, b = (at[0] + i * w, at[1] + 110), (xy[0] + i * w, xy[1] + 110); W = d.textlength(s, font=f(34)); near = (min(max(a[0], b[0]), b[0] + W), b[1] - 6 if a[1] < b[1] else b[1] + 48)
        d.line([near, a], fill=(255, 196, 84), width=3); d.ellipse([a[0] - 6, a[1] - 6, a[0] + 6, a[1] + 6], fill=(255, 196, 84)); d.text(b, s, font=f(34), fill=FG)
    o.save(HERE / "exploded.png", optimize=True)
    # (c) beside the concept
    for v, n, t in (("full", "compare-front", "Nhìn từ phía trước"), ("back", "compare-back", "Nhìn từ phía sau")):
        a, b = im(f"old-{v}"), im(f"new-{v}"); c = Image.open(kit.ROOT / kit.CAM["views"][v]["image"]).convert("RGB").crop(P.CROP[v]).resize(a.size, Image.LANCZOS)
        w, h = a.size; o = Image.new("RGB", (3 * w + 20, h + 90), BG); d = ImageDraw.Draw(o)
        for i, (q, s) in enumerate(((c, "Ảnh concept"), (a, "Mẫu đã duyệt"), (b, "Đề xuất mới"))):
            o.paste(q, (i * (w + 10), 90)); d.text((i * (w + 10) + (w - d.textlength(s, font=f(46))) / 2, 14), s, font=f(46), fill=FG)
        o.save(HERE / f"{n}.png", optimize=True)


LABELS = [(0, "Nẹp kim loại (mới)", (333, 516), (40, 640)), (0, "Mảnh chữ Y carbon (mới)", (483, 465), (40, 220)), (0, "Nửa trong", (609, 350), (440, 90)), (0, "Tấm trước", (678, 809), (330, 960)),
          (0, "Khung xương", (1000, 453), (1060, 60)), (0, "Nửa ngoài", (1218, 441), (1270, 200)), (0, "Cổ ống chân, chia hai", (1160, 820), (1080, 1000)),
          (1, "Mũi kim loại (mới)", (335, 418), (40, 220)), (1, "Dải carbon bắp chân", (399, 740), (40, 960)), (1, "Nửa ngoài", (473, 441), (430, 70)), (1, "Nửa trong", (1036, 579), (1180, 180)), (1, "Cổ ống chân, chia hai", (927, 867), (1000, 1040))]
if __name__ == "__main__" and sys.argv[1] == "sheets": sheets()

"""Pictures of the new shin armour.   "$VIPLA_PY" pictures_shin.py [prep] [around] [full side2 back] [apart] [--samples 64]
Other parts: painted meshes of the present leg (scratch folder snap-merge/asm/hi). Writes out/*.png."""
import json
import pathlib
import shutil
import subprocess
import sys

import zone_shin_halves as H
import numpy as np
from PIL import Image, ImageDraw

import assemble as A
import kit
import importlib.util as iu
_s = iu.spec_from_file_location("pictures_leg", kit.HERE / "pictures.py")
P = iu.module_from_spec(_s)
_s.loader.exec_module(P)

HERE = H.HERE
OUT, TMP = HERE / "out", H.SCR
HI, OLD = TMP / "hi", ("shin_shell", "calf_strip")
SRC = A.TEMP / "hi"
NEW = list(H.REF)
C = np.array([-55.0, -8.0, 92.0])


def prep():
    HI.mkdir(parents=True, exist_ok=True)
    doc = [p for p in json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["name"] not in OLD and p["kind"] != "ghost"]
    for p in doc:
        if not (HI / f"{p['name']}.npz").exists():
            shutil.copyfile(SRC / f"{p['name']}.npz", HI / f"{p['name']}.npz")
    M = H.build(0.25)
    for n, m in M.items():
        g = A.man(m).simplify(0.0005).to_mesh()
        V, T = np.asarray(g.vert_properties, np.float32)[:, :3], np.asarray(g.tri_verts, np.int32)
        np.savez(HI / f"{n}.npz", v=V, t=T, lab=np.zeros(len(T), np.uint16), uv=A.carbon_uv(V))
        doc.append(dict(name=n, kind="shell", zone="shin", link="shin", paint={n: [m.colour, ""]}))
    (HI / "manifest.json").write_text(json.dumps(dict(parts=doc)), encoding="utf-8")


def render(job, name):
    d = TMP / "render"
    d.mkdir(exist_ok=True)
    f, o = d / f"{name}.json", d / f"{name}.png"
    f.write_text(json.dumps({**job, "hi": str(HI), "out": str(o)}), encoding="utf-8")
    o.unlink(missing_ok=True)
    r = subprocess.run([P.BLENDER, "-b", "--factory-startup", "-P", str(HERE / "render_blender.py"), "--", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x4000)
    if not o.exists():
        raise SystemExit(r.stdout[-3000:] + r.stderr[-3000:])
    return Image.open(o).convert("RGB")


VIEWS = [("Front", -14, 5), ("Rear", 180, 5), ("Outer side", 90, 4), ("Inner side", -90, 4), ("Front, outer", 35, 8), ("Rear, inner", 215, 8)]
STUDIO = dict(legs=[np.eye(4).tolist()], mode="beauty", lights=P.LIGHTS, floor=False, backdrop=(.035, .040, .047), ambient=.16)


def around(s, name="around", views=VIEWS, f=9600, **k):
    W, Hh = 660, 1000
    o = Image.new("RGB", (W * 3, (Hh + 34) * (len(views) // 3)), (0, 0, 0))
    d = ImageDraw.Draw(o)
    for i, (t, az, el) in enumerate(views):
        im = render({**P.look(az, el, C, 1500, f, (W, Hh)), **STUDIO, "samples": s, **k}, f"{name}{i}")
        x, y = i % 3 * W, i // 3 * (Hh + 34)
        o.paste(im, (x, y + 34))
        d.text((x + 10, y + 5), t, font=P.font(20), fill=(235, 235, 235))
    o.save(OUT / f"{name}.png", optimize=True)


# taken apart: shift along the way each piece comes off, in F_shin
APART = dict(shin_half_out=(34, 0, 0), shin_half_inn=(-34, 0, 0), shin_front_plate=(0, 34, 0), shin_crest=(0, 52, 10), crest_blade=(0, 64, 12), calf_strip=(3, -34, 0), calf_spear=(3, -48, 8))


def apart(s):
    R = kit.F_shin[:3, :3]
    mv = {n: (R @ np.array(v, float)).tolist() for n, v in APART.items()}
    around(s, "apart", [("Taken apart, front and outer side", 48, 14), ("Taken apart, rear and outer side", 130, 14), ("Taken apart, front and inner side", -48, 14)], move=mv, f=7000)


def compare(v, s):
    x0, y0, x1, y1 = P.CROP[v]
    S = min(1.9, 990 / (x1 - x0))
    b = render(P.job(v, S, s), v)
    a = Image.open(kit.ROOT / kit.CAM["views"][v]["image"]).convert("RGB").crop(P.CROP[v]).resize(b.size, Image.LANCZOS)
    o = Image.new("RGB", (a.width + b.width + 8, a.height + 34), (0, 0, 0))
    o.paste(a, (0, 34))
    o.paste(b, (a.width + 8, 34))
    d = ImageDraw.Draw(o)
    d.text((10, 5), "Concept", font=P.font(20), fill=(235, 235, 235))
    d.text((a.width + 18, 5), "Shin in two halves with overlay armour, same camera", font=P.font(20), fill=(235, 235, 235))
    o.save(OUT / f"compare-{v}.png", optimize=True)


if __name__ == "__main__":
    q = sys.argv[1:]
    s = int(q.pop(q.index("--samples") + 1)) if "--samples" in q else 64
    OUT.mkdir(exist_ok=True)
    for w in q:
        if w == "prep":
            prep()
        elif w in P.CROP:
            compare(w, s)
        elif w != "--samples":
            {"around": around, "apart": apart}[w](s)

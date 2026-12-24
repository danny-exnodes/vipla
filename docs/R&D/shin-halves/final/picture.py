"""Approved proposal against the final files, same cameras.  -> compare-approved.png (needs the scratch folder shin-join/hi of ../pictures_join.py)"""
import os, sys, json, pathlib, shutil
sys.dont_write_bytecode = True
FINAL = pathlib.Path(__file__).resolve().parent; SCR = pathlib.Path("C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad")
sys.path.insert(0, str(FINAL.parent))
import pictures_join as J, kit, numpy as np, assemble as A
from PIL import Image, ImageDraw, ImageChops
APP, HI = SCR / "shin-join/hi", SCR / "shin-final/hi"; J.TMP = SCR / "shin-final"
R = json.loads((FINAL / "parts.json").read_text(encoding="utf-8")); mine = {p["name"]: p for p in R["parts"]}
shutil.rmtree(HI, ignore_errors=True); HI.mkdir(parents=True)
doc = [p for p in json.loads((APP / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["name"] not in mine and p["name"] != "crest_blade"]
for p in doc: shutil.copyfile(APP / f"{p['name']}.npz", HI / f"{p['name']}.npz")
for n, p in mine.items():
    f = FINAL / "stl" / p["file"]; V, T = kit.read_stl(f); lab = np.frombuffer(f.read_bytes(), kit._STL, len(T), 84)["a"].astype(np.uint16)
    np.savez(HI / f"{n}.npz", v=np.asarray(V, np.float32), t=np.asarray(T, np.int32), lab=lab, uv=A.carbon_uv(np.asarray(V, np.float32))); doc.append(dict(name=n, kind="shell", zone="shin", link="shin", paint=p["paint"]))
(HI / "manifest.json").write_text(json.dumps(dict(parts=doc)), encoding="utf-8")
C = J.C; ims = []
for i, (az, el) in enumerate(((20, 6), (200, 6))):
    for tag, hi in (("approved", APP), ("final", HI)):
        J.render({**J.P.look(az, el, C, 1500, 6200, (700, 1100)), **J.STUDIO, "samples": 48}, f"{tag}{i}", hi); ims.append(Image.open(J.TMP / f"render/{tag}{i}.png").convert("RGB"))
w, h = ims[0].size; o = Image.new("RGB", (4 * w, h + 40), (30, 33, 38)); d = ImageDraw.Draw(o)
for k, im in enumerate(ims): o.paste(im, (k * w, 40)); d.text((k * w + 10, 12), ("approved", "final")[k % 2] + (" front", " back")[k // 2], fill="white")
o.save(FINAL / "compare-approved.png")
for i in (0, 2): D = np.asarray(ImageChops.difference(ims[i], ims[i + 1])).max(2); print("pixels that differ by more than 40 of 255:", int((D > 40).sum()), "of", D.size)

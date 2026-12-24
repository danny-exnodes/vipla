"""One picture: before, after, taken apart.   picture.py -> ring.png       Painted meshes: scratch folder of ../pictures_join.py prep (copied, not changed)."""
import json, pathlib, shutil, subprocess, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parent), str(HERE)]
import numpy as np
from PIL import Image, ImageDraw
from ring import read_labels
import pictures_join as PJ, base, trimesh
P = PJ.P; OUT = base.SCR; HI = OUT / "hi"; OLDHI = PJ.TMP / "hi"
HI.mkdir(parents=True, exist_ok=True); (OUT / "render").mkdir(exist_ok=True)
doc = json.loads((OLDHI / "manifest.json").read_text(encoding="utf-8"))["parts"]
for p in doc: shutil.copyfile(OLDHI / f"{p['name']}.npz", HI / f"{p['name']}.npz")
c = next(p for p in doc if p["name"] == "ankle_column")
for n in ("ankle_ring_inn", "ankle_ring_out"):
    tri, lab = read_labels(HERE / f"stl/{n}.stl"); m = trimesh.Trimesh(tri.reshape(-1, 3), np.arange(3 * len(tri)).reshape(-1, 3), process=False)
    v, t = np.unique(np.round(m.vertices, 5), axis=0, return_inverse=True); v = v.astype(np.float32); np.savez(HI / f"{n}.npz", v=v, t=t.reshape(-1, 3).astype(np.int32), lab=lab.astype(np.uint16), uv=PJ.A.carbon_uv(v)); doc.append({**c, "name": n})
(HI / "manifest.json").write_text(json.dumps(dict(parts=doc)), encoding="utf-8")


def shot(name, cam, **k):
    f, o = OUT / f"render/{name}.json", OUT / f"render/{name}.png"; o.unlink(missing_ok=True)
    f.write_text(json.dumps({**cam, **PJ.STUDIO, "samples": 64, **k, "hi": str(HI), "out": str(o)}), encoding="utf-8")
    r = subprocess.run([P.BLENDER, "-b", "--factory-startup", "-P", str(HERE.parent / "look/render_blender.py"), "--", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x4000)
    if not o.exists(): raise SystemExit(r.stdout[-2500:] + r.stderr[-2500:])
    return Image.open(o).convert("RGB")


NEW = ["ankle_ring_inn", "ankle_ring_out"]; C = base.F[:3, 3]; X = base.F[:3, 0]; W = (900, 900)
SHOE = ["foot_core", "foot_base", "foot_disc_out", "foot_disc_in", "foot_strap", "toe_cap", "instep_plate", "heel_shell", "heel_tab", "sole_pin_1", "sole_pin_2", "sole_pin_3", "sole_welt", "sole_outsole"]
cam = lambda az, el, up=0, f=30000: P.look(az, el, C + [0, 0, up], 2000, f, W)
have = {p["name"] for p in doc}
if __name__ == "__main__":
    A, E = 205, 22
    mv = {"ankle_ring_out": 15, "ankle_disc_out": 25, "ankle_ring_inn": -15, "ankle_disc_in": -25}
    I = [("Trước: vòng liền", shot("before", cam(A, E, 4), hide=NEW)), ("Sau: hai nửa, đã ráp", shot("after", cam(A, E, 4), hide=["ankle_column"])),
         ("Tháo rời (đã bỏ vỏ giày và giáp ống chân)", shot("apart", cam(A, E, 0, 22000), hide=[n for n in ["ankle_column", *base.SHELLS, *SHOE] if n in have], move={k: (X * v).tolist() for k, v in mv.items()}))]
    o = Image.new("RGB", (3 * W[0] + 20, W[1] + 70), (30, 33, 38)); q = ImageDraw.Draw(o)
    for i, (t, im) in enumerate(I): o.paste(im, (i * (W[0] + 10), 70)); q.text((i * (W[0] + 10) + 20, 16), t, font=P.font(34), fill=(238, 241, 244))
    o.save(HERE / "ring.png", optimize=True)

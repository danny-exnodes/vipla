"""drawing.py: outline drawing with the main sizes (pictures/stand-drawing.png), measured from the STL files"""
import json, pathlib
import manifold3d as mf, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = pathlib.Path(__file__).resolve().parents[4]; ST = R / "docs/R&D/stand"; SN = R / "docs/R&D/upper-body/snapshots/5-cap-spine-blade"
def man(f): t = trimesh.load(f); return mf.Manifold(mf.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
S = {f.stem: man(f) for f in (ST / "out/stl").glob("*.stl")}; S["foot_riser_R"] = S["foot_riser"].mirror((1, 0, 0)); B = {f.stem: man(f) for f in (ST / "out/bought").glob("*.stl")}
VIEW = {"side": lambda s: s.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]), "top": lambda s: s.transform([[-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 1, 0]]), "back": lambda s: s.transform([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]])}
def outline(ax, s, v, **k):
    for q in VIEW[v](s).project().to_polygons(): q = np.vstack([q, q[:1]]); ax.plot(q[:, 0], q[:, 1], **{"color": "#222", "lw": .9, **k})
def dim(ax, a, b, off, text, vert=False):
    if vert: x = off; ax.annotate("", (x, a), (x, b), arrowprops=dict(arrowstyle="<->", lw=.8, color="#0a58a6")); ax.text(x + 3, (a + b) / 2, text, rotation=90, va="center", fontsize=9, color="#0a58a6")
    else: ax.annotate("", (a, off), (b, off), arrowprops=dict(arrowstyle="<->", lw=.8, color="#0a58a6")); ax.text((a + b) / 2, off + 2.5, text, ha="center", fontsize=9, color="#0a58a6")
fig, ax = plt.subplots(1, 3, figsize=(19, 9), gridspec_kw=dict(width_ratios=[300, 250, 240]))
robot = json.loads((SN / "manifest.json").read_text(encoding="utf-8"))["parts"]; big = [p for p in robot if p.get("volume_mm3", 0) > 2500 and p["name"] not in ("stand_tube", "stand_plug")]
for p in big: outline(ax[0], man(SN / "stl" / p["file"]), "side", color="#c4c8ce", lw=.4)
for n, s in S.items():
    if n == "logo_paint": outline(ax[1], s, "top", color="#888"); continue
    for i, v in enumerate(("side", "top", "back")):
        if not (i == 2 and n in ("foot_riser", "foot_riser_R", "base_deck")): outline(ax[i], s, v)
for n in ("battery", "converter", "esp32", "servo_adapter", "fuse", "switch"): [outline(ax[i], B[n], v, color="#c0392b", ls="--", lw=.9) for i, v in ((0, "side"), (1, "top"))] if n in ("battery", "converter") else outline(ax[1], B[n], "top", color="#c0392b", ls="--", lw=.9)
a = ax[0]; a.set_title("Nhìn ngang (mũi chân bên phải)"); dim(a, -210, 66, -64, "276"); dim(a, -210, -76, -80, "134"); dim(a, -76, 66, -80, "142"); dim(a, -188, 0, 284, "188 (trụ đến giữa robot)"); dim(a, -42, 4, -232, "46", True); dim(a, -42, 250, -248, "292", True); dim(a, -42, -27, 74, "15", True); dim(a, -27, 0, 88, "27 (bục kê)", True); dim(a, -196.6, -94, 268, "103"); dim(a, 156, 258.6, -212, "103", True)
a = ax[1]; a.set_title("Nhìn từ trên (mũi chân ở dưới), nét đỏ: đồ mua đặt trong hộp"); dim(a, -100, 100, -84, "200"); dim(a, -66, 210, 112, "276", True)
for n, t in (("battery", "pin\n70 x 56 x 37"), ("converter", "mạch\n6 V"), ("esp32", "ESP32"), ("servo_adapter", "mạch\nservo"), ("fuse", "cầu\nchì")): c = np.array(VIEW["top"](B[n]).bounding_box()); a.text((c[0] + c[3]) / 2, (c[1] + c[4]) / 2, t, ha="center", va="center", fontsize=8, color="#c0392b")
a = ax[2]; a.set_title("Nhìn từ sau"); dim(a, -100, 100, -58, "200"); dim(a, -8.6, 8.6, 266, "17,2")
for a, X, Y in ((ax[0], (-262, 105), (-95, 292)), (ax[1], (-112, 130), (-98, 222)), (ax[2], (-112, 112), (-95, 292))): a.set_aspect("equal"); a.axis("off"); a.set_xlim(*X); a.set_ylim(*Y)
fig.suptitle("VPII Tusker, đế trưng bày có chỗ pin, bản nháp 2, chạc ba (24/12/2026). Đơn vị mm", fontsize=13); fig.tight_layout(); fig.savefig(ST / "pictures/stand-drawing.png", dpi=95); print("ok")

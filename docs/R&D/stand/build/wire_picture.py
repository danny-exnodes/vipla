"""wire_picture.py: ../pictures/wire-opening.png: the opening for the wires in the end wall of the stand socket of pelvis_frame, before and after, and a cut through the middle of the robot"""
import json, pathlib
import manifold3d as mf, matplotlib, numpy as np, trimesh
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.path import Path; from matplotlib.patches import PathPatch
R = pathlib.Path(__file__).resolve().parents[2]; NEW, OLD = R / "upper-body/whole/out", R / "upper-body/snapshots/5-cap-spine-blade"
def front(ax, folder, title):
    m = trimesh.load(folder / "stl/pelvis_frame.stl"); m = m.subdivide_to_size(3.0); a = np.radians(35)      # seen from the front, from 35 degrees below; small triangles, so that sorting them by depth is enough
    see = np.array([0, -np.cos(a), np.sin(a)]); up = np.array([0, np.sin(a), np.cos(a)]); right = np.array([-1., 0, 0]); T = m.triangles; k = m.face_normals @ see < 0; T, N = T[k], m.face_normals[k]
    o = np.argsort(-(T.mean(1) @ see)); g = .3 + .6 * np.clip(N[o] @ -(see + .5 * right - .4 * up) / 1.2, 0, 1); q = np.stack([T[o] @ right, T[o] @ up], -1); c = np.c_[g * .85, g * .93, g]
    ax.add_collection(PolyCollection(q, facecolors=c, edgecolors=c, linewidths=.4)); ax.autoscale(); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=13)
    p = np.array([0, 0, 250.]); ax.annotate("", (p @ right + 5, p @ up - 1), (p @ right + 24, p @ up - 14), arrowprops=dict(arrowstyle="->", color="#d2452d", lw=2.5))
def cut(ax):
    turn = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)              # y, z in the plane, x upwards
    C = {"pelvis_frame": "#5b7ea6", "stand_tube": "#9aa0a6", "waist_servo": "#c9b48a"}
    for p in json.loads((NEW / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        if p["name"] == "stand_plug": continue
        t = trimesh.load(NEW / "stl" / p["file"]); m = mf.Manifold(mf.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32))).transform(turn); q = m.slice(0.02).to_polygons()
        if not q: continue
        v = np.vstack([np.vstack([a, a[:1]]) for a in q]); code = np.concatenate([[Path.MOVETO] + [Path.LINETO] * (len(a) - 1) + [Path.CLOSEPOLY] for a in q]); ax.add_patch(PathPatch(Path(v, code), fc=C.get(p["name"], "#d9dcdf"), ec="#33383d", lw=.6))
    ax.plot([-58, -1, 4, 9], [250, 250, 249.5, 251], color="#d2452d", lw=5, solid_capstyle="round", alpha=.85); ax.annotate("dây", (-50, 250), (-56, 232), color="#d2452d", fontsize=12, arrowprops=dict(arrowstyle="-", color="#d2452d"))
    ax.annotate("lỗ mới 8 x 8 mm", (0, 247), (-6, 236), fontsize=12, arrowprops=dict(arrowstyle="->")); ax.text(-57, 257, "ống đế", fontsize=11); ax.text(8, 266, "servo eo", fontsize=11, ha="left"); ax.text(-16, 261, "khung chậu", fontsize=11, color="white")
    ax.set_xlim(-62, 40); ax.set_ylim(222, 300); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("Cắt dọc giữa thân (bên phải là mặt trước)", fontsize=13)
f, ax = plt.subplots(1, 3, figsize=(17, 5.6), gridspec_kw=dict(width_ratios=[1, 1, 1.25])); front(ax[0], OLD, "Trước: ổ cắm bị bịt"); front(ax[1], NEW, "Nay: có lỗ luồn dây"); cut(ax[2])
f.tight_layout(); f.savefig(R / "stand/pictures/wire-opening.png", dpi=90, facecolor="white")

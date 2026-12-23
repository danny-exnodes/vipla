"""Picture of combined.json: "$VIPLA_PY" combined_draw.py TEMP_FOLDER (the folder with the step files of combined.py)."""
import json, pathlib, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap, LinearSegmentedColormap, BoundaryNorm
from matplotlib.patches import Rectangle, Patch
import combined as C

tmp, here = pathlib.Path(sys.argv[1]), pathlib.Path(__file__).resolve().parent
o = json.loads((here / "combined.json").read_text())
D = {n: json.loads((tmp / f"{n}.json").read_text()) for n in ("ankle", "covers", "coarse", "knee", "load")}
INK, SOFT, GRID, OR = "#191919", "#666666", "#e4e4e4", "#f47230"
GONE, BLOCK, FREE, CLEAR = "#ffffff", "#dcdcdc", "#a9cdf4", "#257de0"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 12, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": INK})
fig, ax = plt.subplots(2, 3, figsize=(25, 16.5), gridspec_kw=dict(hspace=0.27, wspace=0.17, left=0.04, right=0.985, top=0.9, bottom=0.06))
fr = lambda r, a, b: [p for p, x in zip(r[a], r[b]) if x]


def image(a, Z, xs, ys, cmap, **k):
    dx, dy = (xs[1] - xs[0]) / 2, (ys[1] - ys[0]) / 2
    return a.imshow(Z, origin="lower", extent=[xs[0] - dx, xs[-1] + dx, ys[0] - dy, ys[-1] + dy], aspect="auto", cmap=cmap, interpolation="nearest", **k)


def zero(a):
    a.plot(0, 0, "o", ms=8, mfc=INK, mec="white", mew=1.5, zorder=9)


# 1 fine ankle map
M = {(r["q"]["ankle_pitch"], r["q"]["ankle_roll"]): r for r in D["ankle"] if "none" not in r}
st = 0.5
sets = [C.region({k for k, r in M.items() if t(r)}, st) for t in (lambda r: not fr(r, "touch", "frame"), lambda r: not fr(r, "touch", "frame") and not fr(r, "close", "frame_close"))]
sets.append(C.region({(r["q"]["ankle_pitch"], r["q"]["ankle_roll"]) for r in D["covers"] if "none" not in r and not r["touch"]}, st))
xs, ys = np.arange(C.WIN[0], C.WIN[1] + 0.1, st), np.arange(C.WIN[2], C.WIN[3] + 0.1, st)
Z = np.array([[3 if (x, y) in sets[2] else 2 if (x, y) in sets[1] else 1 if (x, y) in sets[0] else 0 for x in xs] for y in ys])
a = ax[0, 0]
image(a, Z, xs, ys, ListedColormap([BLOCK, FREE, CLEAR, OR]), vmin=0, vmax=3)
b = C.BOX
a.add_patch(Rectangle((b[0], b[2]), b[1] - b[0], b[3] - b[2], fill=False, ec=INK, lw=2.5, ls="--")); a.text(b[0] + 0.5, b[3] - 1.2, "target box", color="white", fontsize=12)
zero(a)
a.set(title="1  Ankle, knee straight: what is free", xlabel="pitch, deg   (- toe down, + toe up)", ylabel="roll, deg   (- inward, + sole outward)")
a.legend(handles=[Patch(fc=FREE, label="frame: no contact"), Patch(fc=CLEAR, label="frame: 0.3 mm or designed gap kept"), Patch(fc=OR, label="complete leg: no contact"), Patch(fc=BLOCK, label="frame touches")], loc="upper left", framealpha=1, edgecolor=GRID, fontsize=11)

# 2 whole mechanism
K = {(r["q"]["ankle_pitch"], r["q"]["ankle_roll"]): r for r in D["coarse"] if "none" not in r}
now = C.region({k for k, r in K.items() if not r["touch"]}, 2.0)
last = o["ankle"]["after_removing_blockers_2deg_grid"][-1]
gone = {tuple(x.split(" x ")) for x in last["removed"]}
then = C.region({k for k, r in K.items() if not [p for p in r["touch"] if tuple(p) not in gone]}, 2.0)
xs, ys = np.arange(-50, 56.1, 2), np.arange(-60, 72.1, 2)
Z = np.array([[0 if (x, y) not in K else 3 if (x, y) in now else 2 if (x, y) in then else 1 for x in xs] for y in ys])
a = ax[0, 1]
image(a, Z, xs, ys, ListedColormap([GONE, BLOCK, FREE, CLEAR]), vmin=0, vmax=3); zero(a)
a.add_patch(Rectangle((C.BOX[0], C.BOX[2]), C.BOX[1] - C.BOX[0], C.BOX[3] - C.BOX[2], fill=False, ec="white", lw=2, ls="--"))
a.set(title="2  Ankle: free area inside the range of the linkage", xlabel="pitch, deg", ylabel="roll, deg")
a.legend(handles=[Patch(fc=CLEAR, label="frame free (no contact); dashed: target"), Patch(fc=FREE, label=f"also free if {len(gone)} contact pairs were removed"), Patch(fc=BLOCK, label="linkage closes, frame touches"), Patch(fc=GONE, ec="#999999", label="rods cannot reach")], loc="lower left", framealpha=1, edgecolor=GRID, fontsize=11.5)

# 3 knee x ankle pitch
N = {(r["q"]["knee"], r["q"]["ankle_pitch"]): r for r in D["knee"] if "none" not in r}
xs, ys = np.arange(-32, 124.1, 4), np.arange(-48, 52.1, 4)
Z = np.array([[0 if (x, y) not in N else 2 if N[x, y]["touch"] else 1 for x in xs] for y in ys])
a = ax[0, 2]
image(a, Z, xs, ys, ListedColormap([GONE, FREE, OR]), vmin=0, vmax=2); zero(a)
a.add_patch(Rectangle((-5, C.BOX[0]), 105, C.BOX[1] - C.BOX[0], fill=False, ec=INK, lw=2.5, ls="--")); a.text(3, 15.5, "targets", fontsize=12, color=INK)
for x, t, y in ((o["knee_frame_blockers"]["extend"][0], "%s x\n%s %.0f", 36), (o["knee_frame_blockers"]["flex"][0], "%s x\n%s %.0f", -34)):
    v = x["angle"]; a.axvline(v, color=INK, lw=1.8); a.text(v + (1.5 if v < 0 else -1.5), y, t % (x["a"], x["b"], v), fontsize=11.5, color=INK, ha="left" if v < 0 else "right", va="center", bbox=dict(fc=FREE, ec="none", pad=1.5))
a.set(title="3  Knee x ankle pitch: contacts that need both joints", xlabel="knee, deg   (- past straight, + bent)", ylabel="ankle pitch, deg")
a.legend(handles=[Patch(fc=FREE, label="frame: none"), Patch(fc=OR, label="covers: ankle drive x knee covers")], loc="lower left", framealpha=1, edgecolor=GRID, fontsize=11.5)

# 4 + 5 knee drive
k = o["load"]["knee_table"]; x = [r["knee"] for r in k]
a = ax[1, 0]
a.plot(x, [r["servo_worst_kgcm"] for r in k], color=CLEAR, lw=2.5); a.plot(x, [r["servo_upright_kgcm"] for r in k], color=OR, lw=2.5)
a.text(40, 1.21, "worst attitude of the robot", fontsize=12, color=INK, ha="center"); a.text(5, 0.42, "robot upright,\nhip straight", fontsize=12, color=INK, ha="right")
for y, t in ((1.5, "rated 6 V: 1.50"), (1.15, "rated 4.8 V: 1.15")):
    a.axhline(y, color=SOFT, lw=1.3, ls="--"); a.text(124, y + 0.015, t, ha="right", color=SOFT)
a.set(title="4  Knee servo load, weight only (stall 4.5 at 6 V)", xlabel="knee, deg", ylabel="kg cm at the servo", ylim=(0, 1.7), xlim=(-35, 127))
a = ax[1, 1]
for key, c, t, p in (("servo_per_knee", CLEAR, "servo turn per knee turn", (20, 0.70)), ("lever_crank", OR, "leverage of the link on the crank (1 = square, 0 = dead point)", (-10, 1.035)), ("lever_block", "#00b894", "leverage of the link on the block", (-40, 0.79))):
    a.plot(x, [r[key] for r in k], color=c, lw=2.5, label=t)
a.axvspan(100, 125, color=BLOCK, alpha=0.6, lw=0); a.axvspan(-35, -26, color=BLOCK, alpha=0.6, lw=0)
a.text(112, 0.3, "near dead\npoint 126.1", ha="center", va="center", color=INK, fontsize=11.5); a.text(-29.5, 0.1, "dead\npoint\n-33.8", ha="center", va="center", color=INK, fontsize=11.5)
a.set(title="5  Knee four-bar", xlabel="knee, deg", ylabel="ratio", ylim=(0, 2), xlim=(-35, 127)); a.legend(loc="lower center", framealpha=1, edgecolor=GRID, fontsize=11.5)
for a in ax[1, :2]:
    a.grid(color=GRID, lw=0.8); a.set_axisbelow(True); a.spines[["top", "right"]].set_visible(False)

# 6 accuracy of the ankle drive
A = {(r["p"], r["r"]): r["error_half_deg"][1] for r in D["load"]["ankle"]}
xs, ys = np.arange(-49, 55.1, 1), np.arange(-24, 40.1, 1)
Z = np.array([[A.get((float(x), float(y)), np.nan) for x in xs] for y in ys])
a = ax[1, 2]; lv = [0.5, 0.75, 1, 1.25, 1.5, 2, 3, 5, 10]
cm = LinearSegmentedColormap.from_list("b", ["#eaf3fd", "#a9cdf4", "#257de0", "#0b2f5c"], 256)
im = image(a, Z, xs, ys, cm, norm=BoundaryNorm(lv, 256, extend="max"))
a.add_patch(Rectangle((C.BOX[0], C.BOX[2]), C.BOX[1] - C.BOX[0], C.BOX[3] - C.BOX[2], fill=False, ec=OR, lw=2.5)); zero(a)
a.text(C.BOX[0], C.BOX[3] + 1, "target box", color=INK, fontsize=12)
a.set(title="6  Ankle: roll error from 0.5 deg of play in both servos", xlabel="pitch, deg", ylabel="roll, deg")
fig.colorbar(im, ax=a, pad=0.015, ticks=lv).set_label("deg of roll", color=SOFT)
fig.suptitle("Left leg, straight-pose build: combined motion", x=0.04, y=0.972, ha="left", fontsize=22, fontweight="bold", color=INK)
fig.text(0.04, 0.932, "Computer model only. Black dot = straight pose. Contact = first overlap of two parts. Loads: static weight, no friction, cables or acceleration.", fontsize=13, color=SOFT)
fig.savefig(here / "combined.png", dpi=80)
# independent check of the ankle load: moments of the two rod forces about both axes against the moment of the servo
m = C.leg().mech; q = {n: 0.0 for n in ("ankle_pitch", "ankle_roll")}
r = next(r for r in D["load"]["ankle"] if r["p"] == 0 and r["r"] == 0)
for n, row in zip(("upper", "lower"), r["J"]):
    c = m.crank["ankle_" + n]; u = (c.end - c.pin) / c.L; lever = np.cross(c.pin - c.off, u) @ c.d
    print(n, "J by rod moments", [round(float(np.cross(c.end - m.ax[j][0], u) @ m.ax[j][1] * s / lever), 4) for j, s in (("ankle_pitch", -1), ("ankle_roll", 1))], "simulator", row)

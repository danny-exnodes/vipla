"""look.py: pictures of the stand, alone and with the robot (pictures/*.png)"""
import json, os, pathlib, sys
os.environ.setdefault("NUMBA_NUM_THREADS", "4")
R = pathlib.Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "docs/R&D/upper-body/tools"))
import numpy as np, trimesh, view
from PIL import Image, ImageDraw
ST = R / "docs/R&D/stand"; ROBOT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R / "docs/R&D/upper-body/snapshots/5-cap-spine-blade"
SHOW = {"battery": (60, 110, 190), "converter": (190, 70, 50), "esp32": (40, 120, 70), "servo_adapter": (40, 90, 150), "switch": (200, 60, 50), "fuse": (220, 170, 40), "rubber_feet": (90, 90, 90)}
def solid(f, name, rgb, sides=("C",), d=(0, 0, 0)):
    t = trimesh.load(f, process=False); return dict(name=name, v=np.asarray(t.vertices, float) + d, t=np.asarray(t.faces), rgb=rgb, known=True, arm=False, sides=sides)
stand = [p for p in view.parts(ST / "out")]
def bought(only=None, d=(0, 0, 0)): return [solid(ST / f"out/bought/{n}.stl", n, c, d=d) for n, c in SHOW.items() if only is None or n in only]
robot = [p for p in view.parts(ROBOT) if p["name"] not in ("stand_tube", "stand_plug")] if ROBOT.exists() else []
def shot(P, a, name, h=900):
    view.HEIGHT = h; V, T, of = view.scene(P, None, "view"); C = view.free_camera(V, a); im = view.draw(C, V, T, of, [p["rgb"] for p in P], view.window(C, V)); return im
def sheet(ims, out):
    s = Image.new("RGB", (sum(i.width for i in ims) + 8 * (len(ims) - 1), max(i.height for i in ims)), (70, 74, 82)); x = 0
    for i in ims: s.paste(i, (x, 0)); x += i.width + 8
    s.save(ST / "pictures" / out); print(out, s.size)
def moved(P, D): return [{**p, "v": p["v"] + np.array(D.get(p["name"], (0, 0, 0)), float)} for p in P if D.get(p["name"], 0) is not None]
what = sys.argv[2:] or ["robot", "open", "explode"]
if "robot" in what:
    lifted = robot + stand + bought(("rubber_feet", "switch"))
    sheet([shot(lifted, a, "") for a in ((35, 12), (90, 3), (150, 18))], "robot-on-stand.png")
if "open" in what:
    hide = {"base_lid": None, "battery_hatch": None, "foot_riser": None, "logo_paint": (0, 0, 0)}
    sheet([shot(moved(stand, hide) + bought(), a, "", 700) for a in ((150, 50), (25, 55))], "stand-open.png")
    sheet([shot(stand + bought(("rubber_feet", "switch")), a, "", 700) for a in ((30, 30), (150, 30))], "stand-closed.png")
if "explode" in what:
    D = dict(base_lid=(0, 0, 75), battery_hatch=(0, 0, 130), base_deck=(0, 90, 0), logo_paint=(0, 90, 0), foot_riser=(0, 90, 50), post_tube=(0, 0, 170), post_fork=(0, 0, 230), stand_arm=(0, 90, 230), tray_power=(0, 0, 22), tray_control=(0, 0, 22))
    P = moved(stand, D) + bought(("battery",), (0, 0, 60)) + bought(("converter", "esp32", "servo_adapter"), (0, 0, 38)) + bought(("switch",), (45, 0, 0)) + bought(("fuse",)) + bought(("rubber_feet",), (0, 0, -20))
    sheet([shot(P, (35, 25), "", 1100)], "stand-exploded.png")

"""Lowest nod for every head turn at which the new chin group keeps 0.3 mm from everything on the chest."""
import json, sys, time
sys.path.insert(0, "arm/pieces/a-wall")
from wallkit import *
T0 = time.time(); F = pathlib.Path(sys.argv[1]); K = json.loads((F / "kinematics.json").read_text(encoding="utf8")); J = K["joints"]
head = add([load(F / f"stl/{n}.stl") for n in K["bodies"]["head"]["parts"] if (F / f"stl/{n}.stl").exists() and n.startswith(("h_jaw", "h_chin", "h_visor_strut"))]) ^ box((-25, 5, 395), (25, 45, 432))
z = box((-60, -60, 380), (60, 60, 440)); chest = {}
for n in K["bodies"]["chest"]["parts"]:
    f = F / f"stl/{n}.stl"
    if not f.exists(): print("no file", n); continue
    q = load(f) ^ z
    if q.volume() > .01: chest[n] = q.simplify(.01)
print(len(chest), "parts of the chest near the chin", round(time.time() - T0), "s")
def world(m, yaw, pitch): return m.transform(turn(J["neck_pitch"], pitch)).transform(turn(J["neck_yaw"], yaw))
def least(yaw):
    worst = {}
    for p in range(0, -21, -1):
        h = world(head, yaw, p); g = {n: h.min_gap(c, .6) for n, c in chest.items() if (bounds(h)[0] < bounds(c)[1] + .6).all() and (bounds(c)[0] < bounds(h)[1] + .6).all()}
        n = min(g, key=g.get) if g else None
        if g and g[n] < .3: return p + 1, n, round(g[n], 2)
    return -20, None, None
for y in range(-60, 61, 5): print(y, *least(y), flush=True)
print(round(time.time() - T0), "s")

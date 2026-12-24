"""planted clashes, distance test against brute force, and part (a): axes and carried parts"""
import time, numpy as np
from core import *
import core
low_priority(); t0 = time.time(); W = World(); print("meshes", round(time.time() - t0, 1), "s,", len(PARTS), "parts,", sum(len(d[0]) for d in W.D.values()), "triangles after 0.01 mm simplification")
# 1 distance of my tree against dense brute force on two boxes at a known gap, and crossing
import manifold3d as m3
def tree(m): m = m.to_mesh(); return build(np.asarray(m.vert_properties)[:, :3].astype(float)[np.asarray(m.tri_verts)])
A, B = tree(m3.Manifold.sphere(10, 64)), tree(m3.Manifold.cube((10, 10, 10), True))
for g in (0.3, 0.05, -0.05): print("ball to cube, gap set", g, "found", round(mindist(*A, *B, np.eye(3), np.array([15 + g, 0, 0.]), 1.0), 4))
# 2 rest
t0 = time.time(); c, gaps = W.test({}, closest=True); print("rest pose: contacts beyond rest", c, "pairs of moving bodies nearer than 0.5:", len(gaps), round(time.time() - t0, 1), "s")
# 3 planted: a 1 mm cube fixed to the left hand, placed inside the thigh; and a peg in the pelvis that only the turned abdomen meets
def plant(name, body, box, at):
    m = m3.Manifold.cube(box, True).translate(at); n = len(PARTS); PARTS.append((name, body, None, False)); NAME.append(name); IDX[name] = n
    W2 = object.__new__(World); W2.__dict__.update(W.__dict__); W2.D = {**W.D, name: tree(m)}; W2.sol = {**W.sol, n: m}; W2.full = {**W.full, n: m}; W2.rest = {}
    W2.body = W.body + [body]; W2.lo = np.vstack([W.lo, W2.D[name][1][0]]); W2.hi = np.vstack([W.hi, W2.D[name][2][0]])
    W2.I, W2.K = np.triu_indices(n + 1, 1); W2.bw = [W.btw[W2.body[i], W2.body[k]] for i, k in zip(W2.I, W2.K)]; W2.moving = np.array([len(x) > 0 for x in W2.bw]); return W2
def unplant(): PARTS.pop(); IDX.pop(NAME.pop())
b = W.D["t_abdomen_side"]; p = b[0].reshape(-1, 3); y = p[np.argmin(p[:, 0])]; Mx = pose({"waist_yaw": 12})["abdomen"]; spot = ap(Mx, y + [0.5, 0, 0])
X = plant("planted_peg", "pelvis", (1, 1, 1), spot)
for a in (0, 6, 12): print("planted cube of 1 mm3 on the pelvis where t_abdomen_side arrives at waist 12; waist", a, [x for x in X.test({"waist_yaw": a}) if "planted" in x[0] + x[1]])
unplant()
print("known clash without rules: elbow 70, twist -45, arm hanging", W.test({"L.elbow": 70, "L.arm_twist": -45})[:4], broken({"L.elbow": 70, "L.arm_twist": -45}))
# 4 axes
def r(v): return [round(float(x), 3) for x in v]
P = pose({"waist_yaw": 30}); print("waist 30: left shoulder (-66,0,369.5) ->", r(ap(P["shoulder"], [-66, 0, 369.5])), "right ->", r(ap(P["R_shoulder"], [66, 0, 369.5])), "by hand", [round(-66 * math.cos(math.pi/6) + 7.58 * .5, 3), round(7.58 - 66 * .5 - 7.58 * math.cos(math.pi/6), 3)], [round(66 * math.cos(math.pi/6) + 7.58 * .5, 3), round(7.58 + 33 - 7.58 * math.cos(math.pi/6), 3)])
P = pose({"crunch": -25}); print("crunch -25: chest point (0,0,400) ->", r(ap(P["chest"], [0, 0, 400])), "| abdomen moved:", not np.allclose(P["abdomen"], np.eye(4)), "| both hands same height:", r(ap(P["hand"], [-104, 0, 230])), r(ap(P["R_hand"], [104, 0, 230])))
P = pose({"neck_yaw": 60, "neck_pitch": 20}); nose = [0, 40, 436]; print("yaw 60 + nod 20: mouth point (0,40,436) ->", r(ap(P["head"], nose)), "by hand: up 40 sin20 =", round(436 + 40 * math.sin(math.radians(20)), 3), "forward 40 cos20 =", round(40 * math.cos(math.radians(20)), 3), "turned 60 to the left:", round(-40 * math.cos(math.radians(20)) * math.sin(math.radians(60)), 3), round(40 * math.cos(math.radians(20)) * .5, 3))
for j, v, s, pt in (("shoulder_pitch", 90, "hand", [-104.6, 8, 233]), ("shoulder_roll", 81, "hand", [-104.6, 8, 233]), ("elbow", 70, "hand", [-104.6, 8, 233]), ("arm_twist", 45, "forearm", [-88, 10, 280]), ("wrist", 90, "hand", [-110, 30, 215]), ("hip_pitch", 45, "foot", [-62, 0, 10]), ("knee", 90, "foot", [-62, 0, 10]), ("ankle_pitch", 18, "foot", [-62, 60, 10]), ("hip_roll", 20, "foot", [-62, 0, 10])):
    P = pose({"L." + j: v}); Q = pose({"R." + j: v}); m = [-pt[0], pt[1], pt[2]]
    mov = sorted(b for b in P if not np.allclose(P[b], np.eye(4))); print(j, v, s, pt, "->", r(ap(P[s], pt)), "right", r(ap(Q["R_" + s], m)), "| moved:", mov)
P = pose({"L.knee": 90}); K = KIN["rods"]["knee_link"]; print("knee rod length at 90:", round(float(np.linalg.norm(ap(P["horn_knee"], K["on_horn"]) - ap(P["knee_block"], K["on_block"]))), 4), "at rest", K["length"], "| both ends on the rod:", r(ap(P["rod_knee"], K["on_horn"]) - ap(P["horn_knee"], K["on_horn"])))

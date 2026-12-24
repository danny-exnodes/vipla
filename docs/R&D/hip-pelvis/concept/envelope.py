"""Largest pelvis body inside the silhouettes (envelope.stl), and the free space in it (room.json). Voxels 0.5 mm, robot left half, mirrored.
A voxel stays if in every picture it falls on a pelvis part, or lies behind the leg, or falls on something in front (forearm, abdomen).
Stance: 'view' = pelvis shifted in 'full' as found by fit_yaw.py; 'strict' = no shift (all three pictures taken literally)."""
import json, pathlib, sys, time
import numpy as np
import scipy.ndimage as nd
import trimesh
from skimage.measure import marching_cubes
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "build")]
import kit, score
from kit import ROOT, camera
from make_ref_pelvis import paint, P as PARTS
from locate import SHIFT, CAM
h = 0.5
lo, hi = np.array([-80, -48, 196.]), np.array([0, 56, 300.])
G = [np.arange(lo[k] + h / 2, hi[k], h) for k in range(3)]
VP = ROOT / "docs/vipla/frames/VPII"
FIXED = ["thigh_shell_outer", "thigh_shell_inner", "thigh_carbon_front", "thigh_carbon_rear", "thigh_gold", "thigh_slot"]
FREE = ["thigh_inner_black", "hip_disc", "hip_well", "hip_strut"]

def leg_depth(leg):
    """per picture: 1/depth of the nearest leg surface (both legs)"""
    sc, D = score.Scene(leg), {}
    for v, ks in {"full": ("full_R", "full_L"), "side2": ("side2",), "back": ("back_L", "back_R")}.items():
        D[v] = np.max([score._raster(sc.V, sc.T, camera(k)[0], 0, 0, 1104, 1472)[1] for k in ks], 0)
    return D

def carve(D, stance, why=None):
    X = np.stack(np.meshgrid(*G, indexing="ij"), -1).reshape(-1, 3)
    ok = np.ones(len(X), bool)
    for v in ("full", "side2", "back"):
        A, _, _ = paint(v, True)
        big = nd.binary_opening(A == 0, np.ones((7, 7)), border_value=1); big = nd.binary_dilation(big, np.ones((5, 5)), mask=A == 0, iterations=3)
        A[(A == 0) & ~big] = 255                         # hairline gaps between outlines are not background: they cut false slits
        Z = nd.maximum_filter(D[v], 5); Z[D[v] == 0] = np.where(Z[D[v] == 0] > 0, Z[D[v] == 0], 9.0)      # leg edge: 2 px tolerance; reference shows leg but no mesh there = unknown
        M = np.array(CAM["views"][v]["P"])
        for sx in (1, -1):
            i = np.nonzero(ok)[0]
            p = X[i] * [sx, 1, 1] + (SHIFT if v == "full" and stance == "view" else 0)
            q = p @ M[:, :3].T + M[:, 3]
            u, w = np.rint(q[:, 0] / q[:, 2]).astype(int).clip(0, 1103), np.rint(q[:, 1] / q[:, 2]).astype(int).clip(0, 1471)
            a = A[w, u]
            good = ((a > 0) & (a < 200)) | (a == 255) | ((a == 200) & (1 / q[:, 2] < Z[w, u] + 1e-9))
            ok[i[~good]] = False
    return ok.reshape([len(g) for g in G])

def voxels(m, inside=True):
    """solid voxels of a closed mesh on the grid (parity along z)"""
    V, T = np.asarray(m.v if hasattr(m, "v") else m.vertices, float), np.asarray(m.t if hasattr(m, "t") else m.faces)
    n = [len(g) for g in G]; O = np.zeros((n[0], n[1], n[2] + 1), np.int32)
    t = V[T]; a, b, c = ((t[:, k, :2] - lo[:2]) / h - 0.5 + 1e-5 * np.array([1.3, 0.7]) for k in range(3))
    z = (t[:, :, 2] - lo[2]) / h - 0.5
    ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    for k in np.nonzero(abs(ar) > 1e-9)[0]:
        x0, x1 = max(0, int(np.ceil(min(a[k, 0], b[k, 0], c[k, 0])))), min(n[0] - 1, int(np.floor(max(a[k, 0], b[k, 0], c[k, 0]))))
        y0, y1 = max(0, int(np.ceil(min(a[k, 1], b[k, 1], c[k, 1])))), min(n[1] - 1, int(np.floor(max(a[k, 1], b[k, 1], c[k, 1]))))
        if x0 > x1 or y0 > y1: continue
        i, j = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), indexing="ij")
        l0 = ((b[k, 0] - i) * (c[k, 1] - j) - (b[k, 1] - j) * (c[k, 0] - i)) / ar[k]; l1 = ((c[k, 0] - i) * (a[k, 1] - j) - (c[k, 1] - j) * (a[k, 0] - i)) / ar[k]; l2 = 1 - l0 - l1
        m_ = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        if m_.any():
            zz = np.ceil((l0 * z[k, 0] + l1 * z[k, 1] + l2 * z[k, 2])[m_]).clip(0, n[2]).astype(int)
            np.add.at(O, (i[m_], j[m_], zz), 1)
    return (np.cumsum(O, 2)[:, :, :-1] % 2) == 1

def mesh(B, path):
    full = np.concatenate([B, B[::-1]], 0); full = np.pad(full, 1)
    f = nd.gaussian_filter(full.astype(np.float32), 0.8)
    V, T, _, _ = marching_cubes(f, 0.5); V = (V - 1 + 0.5) * h + lo
    m = trimesh.Trimesh(V, T); m.fix_normals()
    c = max(m.split(only_watertight=False), key=lambda q: abs(q.volume)); c.export(path); return c

TOP = [(-90, 274), (-65.6, 281.5), (-30, 290), (-7, 293), (37, 286), (58, 276), (72, 265.5), (90, 262)]      # upper edge of belt / plates: angle round (0, 5), height
ROT = kit.F_hip[:3, :3]                                  # x = hip pitch axis (outwards), y front, z up
WAIST = ((-5.8, 17.4), (1.5, 13.7), (261.0, 292.5))      # waist_yaw servo as in joints.json (modules.py), horn included
SERVO = (23.5, 12.4, 32.3)                               # STS3032 case 23.2 x 12.1, 27.5 + spline 31.9, + fit; ears, horn and screws NOT included

def ball(r):
    n = int(np.ceil(r / h)); g = np.mgrid[-n:n + 1, -n:n + 1, -n:n + 1] * h
    return (g ** 2).sum(0) <= r * r + 1e-6
def grow(B, r): return nd.distance_transform_edt(~B) * h <= r
def shrink(B, r):                                       # half body: mirrored first, or the symmetry plane would count as a wall
    return nd.distance_transform_edt(np.pad(np.concatenate([B, B[::-1]], 0), 1))[1:len(B) + 1, 1:-1, 1:-1] * h > r
def double(B): return np.concatenate([B, B[::-1]], 0)

def fits(R, dims, frame):
    """all centres where a box fits. frame 'world' or 'hip' (axes of F_hip). R: room, both halves. returns list of placements, best clearance first"""
    X2 = np.r_[G[0], -G[0][::-1]]; out = []
    if frame == "world":
        M, B, g = np.eye(3), R, [X2, G[1], G[2]]
    else:                                                # resample the left half square to the hip frame
        M = ROT; c = np.array([-30, 3, 246.]); n = [np.arange(-32, 32 + h, h), np.arange(-52, 52 + h, h), np.arange(-52, 52 + h, h)]
        Q = np.stack(np.meshgrid(*n, indexing="ij"), -1) @ M.T + c
        ix = [np.rint((Q[..., k] - (lo[k])) / h - 0.5).astype(int) for k in range(3)]
        B = np.ones(ix[0].shape, bool)
        for k in range(3): B &= (ix[k] >= 0) & (ix[k] < R.shape[k])
        B = B & R[tuple(ix[k].clip(0, R.shape[k] - 1) for k in range(3))]; g = n
    import itertools
    for d in sorted(set(itertools.permutations(dims))):
        n_ = [int(np.ceil(q / h)) for q in d]
        F = nd.minimum_filter(B.astype(np.uint8), size=n_, mode="constant") > 0
        k = np.argwhere(F)
        if not len(k): out.append(dict(frame=frame, size=d, fits=False)); continue
        P = np.stack([g[a][k[:, a]] for a in range(3)], 1) + np.array([0.25 if q % 2 == 0 else 0 for q in n_]) * -1
        if frame == "hip": P = P @ M.T + c
        sel = P[:, 0] < (0 if frame == "world" else 1e9); P = P[sel]
        if not len(P): out.append(dict(frame=frame, size=d, fits=False)); continue
        # deepest placement = middle of the feasible set
        E = nd.distance_transform_edt(F); E = E[tuple(k[sel].T)]; b = P[E.argmax()]
        ax = "xyz"[int(np.argmax(d))]
        own = P[P[:, 0] <= -d[0] / 2] if frame == 'world' else P[P[:, 0] <= -0.5 * sum(abs(M[0, a]) * d[a] for a in range(3))]      # stays on its own side of the middle
        out.append(dict(own_side_range=[np.round(own.min(0), 1).tolist(), np.round(own.max(0), 1).tolist()] if len(own) else None, frame=frame, size=[round(float(q), 1) for q in d], shaft_along=ax, fits=True, feasible_cm3=round(float(len(P)) * h ** 3 / 1000, 3), slack_mm=round(float(E.max() * h), 1),
                        centre=np.round(b, 1).tolist(), centre_range=[np.round(P.min(0), 1).tolist(), np.round(P.max(0), 1).tolist()]))
    return out

if __name__ == "__main__":
    t0 = time.time(); leg = kit.load(HERE.parent / "build/out/stl"); D = leg_depth(leg)
    con = double(voxels(trimesh.load(VP / "concept.stl")))[:len(G[0])]
    XX, YY, ZZ = np.meshgrid(*G, indexing="ij")
    top = np.interp(np.degrees(np.arctan2(YY - 5, -XX)), *zip(*TOP)); r = np.hypot(XX, YY - 5)
    cap = (ZZ <= top) | ((r < 24) & (ZZ <= 289.5) & (YY < 28))
    # rear of the concept body: used only where the side picture is hidden by the forearm (y < 0, z > 243)
    rear = np.where(con.any(1), G[1][con.argmax(1)], 99.0)[:, None, :]
    M = np.array(CAM["views"]["side2"]["P"]); A = paint("side2")[0]
    q = np.stack([XX, YY, ZZ], -1) @ M[:, :3].T + M[:, 3]
    blind = A[np.rint(q[..., 1] / q[..., 2]).astype(int).clip(0, 1471), np.rint(q[..., 0] / q[..., 2]).astype(int).clip(0, 1103)] == 255
    H = {}
    for st in ("view", "strict"):
        E = carve(D, st); n0 = E.sum()
        E &= cap & ~(blind & (YY < 0) & (ZZ > 243) & (YY < rear - 1.0))
        E = nd.binary_closing(np.pad(double(E), 4), ball(1.0))[4:len(E) + 4, 4:-4, 4:-4]
        H[st] = E; print(st, "carved", n0 * 2 * h ** 3 / 1000, "after top and rear limits", E.sum() * 2 * h ** 3 / 1000)
    fix = np.any([voxels(leg[n]) for n in FIXED], 0); outer = np.maximum.accumulate(fix, 0)           # x below: a fixed shell lies further out
    thigh_in = outer & (XX <= -33)
    pel = H["view"] & ~grow(fix, 0.3) & ~(outer & (XX <= -36)) & (ZZ > 221)
    opened = lambda B: nd.binary_opening(np.pad(double(B), 3), ball(1.0))[3:len(B) + 3, 3:-3, 3:-3]
    pel = opened(pel); m = mesh(pel, HERE / "envelope.stl"); print("envelope", m.bounds.round(1).tolist(), "cm3", round(m.volume / 1000, 1), "watertight", m.is_watertight)
    ps = H["strict"] & H["view"] & ~grow(fix, 0.3) & ~(outer & (XX <= -36)) & (ZZ > 221)
    m2 = mesh(opened(ps), HERE / "envelope_both_stances.stl"); print("both", m2.bounds.round(1).tolist(), round(m2.volume / 1000, 1))
    keep = [n for n, q_ in leg.items() if q_.link in ("thigh",) or n.startswith("knee") or "servo" in n or q_.link in ("horn_knee", "rod_knee", "knee_block")]
    now = [n for n in leg if n not in ("hip_disc", "hip_strut")]
    best = [n for n in leg if n not in FREE and not n.startswith("screw_hip") and n != "thigh_bone"]
    def obst(names):
        O = np.zeros_like(fix)
        for n in names:
            v = leg[n].v
            if v[:, 2].max() > lo[2]: O |= voxels(leg[n])
        return grow(O, 0.3)
    skin = shrink(H["view"], 1.1) | (shrink(H["strict"], 1.1) & thigh_in)
    abd = (ZZ > 283.4) & (np.hypot(XX, YY - 7.58) < 34)
    X2 = np.r_[G[0], -G[0][::-1]][:, None, None]
    ws = {}
    c = [(a - 0.9 - (0.15 if 0 else 0), b + 0.9) for a, b in WAIST]
    Y2, Z2 = G[1][None, :, None], G[2][None, None, :]
    ws["as_in_joints_json"] = (X2 > c[0][0]) & (X2 < c[0][1]) & (Y2 > c[1][0]) & (Y2 < c[1][1]) & (Z2 > c[2][0])
    ws["case_turned_to_rear"] = (abs(X2) < 7.0) & (Y2 < 7.58 + 6.7) & (Y2 > 7.58 - 18.3) & (Z2 > c[2][0])
    res = dict(units="mm, world, straight pose; robot left half x < 0, right = mirror image", grid_mm=h, wall_plus_gap_mm=1.1, gap_to_leg_mm=0.3,
               servo_box="23.5 x 12.4 x 32.3 = STS3032 case with spline, no ears, horn, screws, wires or frame walls", waist_servo=dict(box=WAIST, reserve_mm=0.9), cases={})
    S = {}
    for on, ob in (("thigh_open", best), ("thigh_as_built", now), ("inside_concept_body", best)):
        O = obst(ob); half = skin & ~O & ~abd & (shrink(con, 1.1) if on == "inside_concept_body" else True)      # third case: also inside the solid concept.stl, i.e. behind the recessed dark faces
        for wn, w in ws.items():
            if on == "inside_concept_body" and wn != "as_in_joints_json": continue
            R = double(half) & ~w; lab, k = nd.label(R); R = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
            S[on, wn] = R; ed = nd.distance_transform_edt(R) * h; L = ed[:len(G[0])]; i = np.unravel_index(L.argmax(), L.shape)
            slabs = {}
            for z in range(205, 290, 5):
                s = R[:len(G[0]), :, int((z - lo[2]) / h)]
                j = np.argwhere(s)
                slabs[z] = None if not len(j) else dict(area_mm2=round(len(j) * h * h), x=[round(float(G[0][j[:, 0].min()]), 1), round(float(G[0][j[:, 0].max()]), 1)], y=[round(float(G[1][j[:, 1].min()]), 1), round(float(G[1][j[:, 1].max()]), 1)],
                    y_at_x={str(x): [round(float(q), 1) for q in G[1][np.nonzero(s[int((x - lo[0]) / h)])[0][[0, -1]]]] if s[int((x - lo[0]) / h)].any() else None for x in (-3, -10, -20, -30, -40)})
            res["cases"][f"{on}/{wn}"] = dict(volume_cm3_both_sides=round(float(R.sum()) * h ** 3 / 1000, 1), largest_ball=dict(d_mm=round(float(L.max() * 2), 1), centre=[round(float(G[a][i[a]]), 1) for a in range(3)]),
                servo_places=[*fits(R, SERVO, "world"), *fits(R, SERVO, "hip")], slabs_left_half=slabs)
            print(on, wn, res["cases"][f"{on}/{wn}"]["volume_cm3_both_sides"], res["cases"][f"{on}/{wn}"]["largest_ball"], round(time.time() - t0))
            pl = [p for p in res["cases"][f"{on}/{wn}"]["servo_places"] if p["fits"]]
            for p in pl: print("   ", p["frame"], p["size"], "shaft", p["shaft_along"], p["feasible_cm3"], p["slack_mm"], "own side", p["own_side_range"])
            pairs = []                                   # two servos per side, world frame, both on their own side: boxes apart along one axis
            wp = [p for p in pl if p["frame"] == "world" and p["own_side_range"]]
            for a in wp:
                for b in wp:
                    for k in range(3):
                        s_ = a["own_side_range"][1][k] - b["own_side_range"][0][k] - (a["size"][k] + b["size"][k]) / 2
                        if s_ >= 0: pairs.append(dict(a=a["size"], a_shaft=a["shaft_along"], b=b["size"], b_shaft=b["shaft_along"], a_is="xyz"[k] + "+ of b", spare_mm=round(s_, 1)))
            pairs.sort(key=lambda q: -q["spare_mm"]); res["cases"][f"{on}/{wn}"]["two_servos_per_side"] = pairs
            for q_ in pairs[:12]: print("      pair", q_)
    json.dump(res, open(HERE / "room.json", "w"), indent=1)
    np.savez_compressed(HERE / "room-voxels.npz", lo=lo, h=h, envelope=H["view"], room=S["thigh_open", "as_in_joints_json"], room_turned=S["thigh_open", "case_turned_to_rear"], room_as_built=S["thigh_as_built", "as_in_joints_json"], room_concept_body=S["inside_concept_body", "as_in_joints_json"])

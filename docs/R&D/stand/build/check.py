"""check.py motion|fit|load [seed]: does the moving robot touch the stand; does everything go together on straight paths; weight, tipping, bending. Writes out/check-<what>.json"""
import itertools, json, pathlib, sys, time
import manifold3d as mf, numpy as np, trimesh
R = pathlib.Path(__file__).resolve().parents[4]; ST = R / "docs/R&D/stand"; UB = R / "docs/R&D/upper-body"; sys.path.insert(0, str(UB / "tools"))
what, t0 = sys.argv[1], time.time(); out = {}; ROBOT = "snapshots/5-cap-spine-blade"
def man(f): t = trimesh.load(f); return mf.Manifold(mf.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
S = {f.stem: man(f) for f in (ST / "out/stl").glob("*.stl") if f.stem != "logo_paint"}; B = {f.stem: man(f) for f in (ST / "out/bought").glob("*.stl")}
S["foot_riser_R"] = S["foot_riser"].mirror((1, 0, 0))

if what == "motion":
    from wb.kin import Mechanism, NoSolution
    from wb.model import Model
    from wb.checks import forbidden
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1; rng = np.random.default_rng(seed); m = Model.load(UB / ROBOT); mech = Mechanism(m.kin); P = {}
    for n, s in m.solids.items():
        q = m.parts[n.removeprefix("R_") if n not in m.parts else n]
        if q.module == "stand" or q.name in ("stand_plug", "rear_plate", "pelvis_frame"): continue
        M = s.to_mesh(); V = np.asarray(M.vert_properties)[:, :3].astype(float); T = V[np.asarray(M.tri_verts)]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
        k = max(15, int(a.sum() / 8)); i = rng.choice(len(T), k, p=a / a.sum()); u = rng.random((k, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
        P.setdefault(m.body_of(n), []).append(T[i, 0] + u[:, :1] * (T[i, 1] - T[i, 0]) + u[:, 1:] * (T[i, 2] - T[i, 0]))
    P = {b: np.vstack(q) for b, q in P.items()}
    boxes = {"stand_arm": ((-5, -181, 245), (5, -32, 255)), "post_fork (arm)": ((-8.6, -196.6, 241.4), (8.6, -94, 258.6)), "post_fork (post)": ((-8.6, -196.6, 156), (8.6, -179.4, 241.4)), "post_fork (brace)": ((-6.2, -56.6, -6), (6.2, 56.6, 6)), "post_tube": ((-5, -193, 16), (5, -183, 156)), "socket": ((-9.6, -197.6, 4), (9.6, -178.4, 16)),
             "base_lid": ((-100, -210, -42), (100, -100, 4)), "base_lid (front)": ((-100, -104, -42), (100, -76, -7)), "base_deck": ((-100, -76, -42), (100, 66, -27))}
    lim = {k: v["range"] for k, v in m.kin["limits_deg"].items() if isinstance(v, dict)}; legs = ("hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll"); arms = ("shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")
    NEW = [dict(pose=dict(waist_yaw=w, arm_twist=[0, 45], elbow=[-90, -15]), why="stand: waist turned, upper arm turned out and elbow bent backward: forearm or hand meets the arm or the elbow of the stand") for w in ([15, 30], [-30, -15])]
    NEW.append(dict(pose=dict(shoulder_pitch=[10, 50], shoulder_roll=[0, 25], elbow=[-90, -55]), why="stand: elbow bent far backward beside the body: hand or forearm meets the arm of the stand"))
    m.kin["avoid"] = m.kin["avoid"] + NEW
    def banned(q): return any(all(lo <= q.get(f"{s}.{j}", q.get(j, 0)) <= hi for j, (lo, hi) in a["pose"].items()) for a in m.kin["avoid"] for s in "LR") or forbidden(m.kin, q)
    pick = lambda k: float(rng.choice(lim[k])) if rng.random() < .3 else float(rng.uniform(*lim[k]))
    gap, hits, tried, left_out = {k: (99.0, None) for k in boxes}, [], 0, 0
    goal = 330
    if len(sys.argv) > 3:                                    # one arm alone, many poses, also the legs still
        goal = 1500; P = {b: p for b, p in P.items() if not b.startswith("R_") and b in ("shoulder", "upper_arm", "arm_lower", "forearm", "hand", "cap")}
    while tried < goal:
        if len(sys.argv) > 3: q = {**{f"L.{k}": pick(k) for k in arms}, "waist_yaw": pick("waist_yaw"), "crunch": pick("crunch")}; q["L.shoulder_pitch"] = min(q["L.shoulder_pitch"], float(rng.uniform(-20, 60)))
        else: q = {f"{s}.{k}": pick(k) for s in "LR" for k in (legs if tried % 3 == 0 else arms)}; q.update({k: pick(k) for k in ("waist_yaw", "crunch")})
        if tried % 3 == 0 and len(sys.argv) < 4: q.update(waist_yaw=0.0, crunch=0.0)
        if banned(q): left_out += 1; continue
        try: T, _ = mech.solve(q)
        except NoSolution: continue
        tried += 1; V = np.vstack([P[b] @ T[b][:3, :3].T + T[b][:3, 3] for b in P if b in T]); V = V[(V[:, 1] < -30) | (V[:, 2] < 0)]; hit = []
        for k, (lo, hi) in boxes.items():
            U = V if "brace" not in k else np.c_[V[:, 0], ((V[:, 1] + 148) + (V[:, 2] - 210)) / 2 ** .5, ((V[:, 2] - 210) - (V[:, 1] + 148)) / 2 ** .5]      # the brace lies at 45 degrees round (y -148, z 210)
            d = np.linalg.norm(np.maximum(np.maximum(np.array(lo) - U, U - np.array(hi)), 0), axis=1).min() if len(V) else 99
            if d < gap[k][0]: gap[k] = (round(float(d), 1), {a: round(b, 1) for a, b in q.items()})
            if d < 1.5: hit.append(k)
        if hit: hits.append(dict(touch=hit, pose={a: round(b, 1) for a, b in q.items()}))
    out = dict(rules_added_for_the_stand=NEW, robot=ROBOT, poses=tried, not_tried_because_forbidden=left_out, smallest_gap_mm={k: v[0] for k, v in gap.items()}, touching=len(hits), touches=hits)
    print(json.dumps({k: v for k, v in out.items() if k != "touches"}, indent=1)); what = f"motion-{seed}" if len(sys.argv) < 4 else f"arm-{seed}"

if what == "fit":
    every = {**S, **{"(" + n + ")": s for n, s in B.items()}}
    # part, way in (from outside to its place), length of the way, what is already there
    steps = [("post_tube", (0, 0, -1), 45, ["base_tub"]), ("tray_power", (0, 0, -1), 40, ["base_tub", "post_tube"]), ("tray_control", (0, 0, -1), 40, ["base_tub", "post_tube", "tray_power"]), ("base_lid", (0, 0, -1), 70, ["base_tub", "tray_power", "tray_control", "(converter)", "(esp32)", "(servo_adapter)", "(switch)", "(fuse)"]),
             ("base_deck", (0, -1, 0), 45, ["base_tub", "base_lid"]), ("post_fork", (0, 0, -1), 92, ["post_tube"]), ("stand_arm", (0, -1, 0), 92, ["post_fork"]), ("(battery)", (0, 0, -1), 60, ["base_tub", "base_lid", "post_tube"]), ("foot_riser", (0, 0, -1), 20, ["base_deck"])]
    known = {n for n in ("base_tub/post_tube", "base_tub/base_lid", "base_tub/base_deck", "post_fork/post_tube", "post_fork/stand_arm", "base_tub/tray_power", "base_tub/tray_control")}; rows = []
    for n, d, way, there in steps:
        d = np.array(d, float); worst = {}
        for s in np.r_[np.arange(0, 6, .5), np.arange(6, way + 1, 2)]:
            for o in there:
                v = every[n].translate(tuple(-d * s)) ^ every[o]
                if v.volume() > worst.get(o, (0.05,))[0]: worst[o] = (round(v.volume(), 2), float(s), np.round(v.bounding_box(), 1).tolist())
        rows.append(dict(part=n, way=d.tolist(), mm=way, bends_or_hits=worst)); print(n, worst or "free")
    out = dict(steps=rows, printer=[211, 118, 220], fits={n: bool(np.all(np.sort(np.array(s.bounding_box())[3:] - np.array(s.bounding_box())[:3]) <= np.sort([118 - 8, 211 - 4, 220 - 10]))) for n, s in S.items() if n not in ("post_tube", "stand_arm")})
    print(out["fits"])

if what == "load":
    e = json.loads((ST / "out/envelope.json").read_text(encoding="utf-8")); g0 = e["robot_g"]; E, Gs, I, J, Z = 193000, 77000, (10**4 - 8**4) / 12, 4 * 81**2 * 1 / 36, (10**4 - 8**4) / 60
    def com(s): M = s.to_mesh(); t = np.asarray(M.vert_properties)[:, :3].astype(float)[np.asarray(M.tri_verts)]; v = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])); return (t.sum(1) * v[:, None]).sum(0) / (4 * v.sum())
    rho = lambda n: 7.85e-3 if n in ("post_tube", "stand_arm") else 1.15e-3
    G = [(s.volume() * rho(n), com(s)) for n, s in S.items()] + [(w, com(B[n])) for n, w in (("converter", 80), ("esp32", 10), ("servo_adapter", 12), ("switch", 15), ("fuse", 15))]; bat = (280, com(B["battery"]))
    ground = -45.0; feet = np.array([(-91, -190), (91, -190), (86, 30), (-86, 30)], float)
    def tip(items, robot):
        w = sum(a for a, _ in items) + g0; c = (sum(a * np.array(b) for a, b in items) + g0 * np.array(robot)) / w; r = {}
        for n, a, b in (("behind", feet[0], feet[1]), ("right side", feet[1], feet[2]), ("front", feet[2], feet[3]), ("left side", feet[3], feet[0])):
            t = (b - a) / np.linalg.norm(b - a); d = abs(np.cross(np.r_[t, 0], np.r_[c[:2] - a, 0])[2]); r[n] = dict(mm_to_edge=round(float(d), 1), tilt_deg=round(float(np.degrees(np.arctan2(d, c[2] - ground))), 1), push_at_chest_N=round(float(w * 9.81e-3 * d / (380 - ground)), 1))
        return dict(weight_g=round(float(w)), centre=np.round(c, 1).tolist(), **r)
    h, L = 156.0 - 16, 94.0; F = g0 * 9.81e-3; Mo = F * (188 + e["com_max"][1])
    out = dict(robot_g=g0, stand_g_without_battery=round(float(sum(a for a, _ in G))), battery_g=280, tubes_g=round(float(sum(a for (a, _), n in zip(G, S) if n in ("post_tube", "stand_arm")))),
        straight=tip(G + [bat], e["com_straight"]), leaning_forward=tip(G + [bat], [0, e["com_max"][1], e["com_max"][2]]), leaning_forward_no_battery=tip(G, [0, e["com_max"][1], e["com_max"][2]]), leaning_back_no_battery=tip(G, [0, e["com_min"][1], e["com_max"][2]]),
        tube=dict(moment_Nmm=round(Mo), stress_MPa=round(Mo / Z, 1), robot_sinks_mm=round(F * L**3 / (3 * E * I) + Mo * h / (E * I) * 188, 2), sideways_mm_per_N=round(L**3 / (3 * E * I) + h**3 / (3 * E * I) + 188**2 * h / (Gs * J), 3)))
    out["tube"]["sway_Hz"] = round(float(np.sqrt(1000 / out["tube"]["sideways_mm_per_N"] / (g0 / 1000)) / 2 / np.pi), 1)
    We = (17.2**4 - 10.2**4) / (6 * 17.2); N = Mo / (80 / 2 ** .5); out["post_fork"] = dict(brace_force_N=round(N, 1), brace_stress_MPa=round(N / (12.4 * 12), 2), press_on_sleeve_MPa=round(Mo / 80 / (10 * 14), 2), same_corner_without_brace_MPa=round(Mo / We, 2)); out["socket_in_tub"] = dict(press_MPa=round(Mo / (2 / 3 * 38) / (10 * 19), 2))
    react = (out["leaning_forward"]["weight_g"] * 9.81e-3) * (out["leaning_forward"]["centre"][1] + 190) / 220; Ib = (26 * 10.4**3 - 21.2 * 5.6**3) / 12; out["deck_beams"] = dict(front_feet_N=round(react, 1), moment_Nmm=round(react * 106), stress_MPa=round(react * 106 / 2 / (Ib / 5.2), 2))
    print(json.dumps(out, indent=1))
(ST / f"out/check-{what}.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); print(what, round(time.time() - t0, 1), "s")

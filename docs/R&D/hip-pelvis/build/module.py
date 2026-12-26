"""Collects the hip module: frame (../out-frame) + armour (../out-armour/print) + the leg parts of the hip zone, copied from the finished leg (../../leg-snap/build/out/stl) -> ../out: stl/, manifest.json (same format as the leg), kinematics.json.

    "$VIPLA_PY" module.py
Left half and middle parts; 'side' says which parts are printed or bought twice (mirror x -> -x). No shape is made here."""
import json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, trimesh, kit
R = pathlib.Path(__file__).resolve().parent.parent; FR, AR, OUT = R / "out-frame", R / "out-armour", R / "out"; STL = OUT / "stl"; LEG = R.parent / "leg-snap/build/out/stl"
NEW, CHANGED = ["hip_lock"], ["thigh_bone", "thigh_inner_black", "hip_well", "hip_disc"]
GONE = [f"screw_hip_{i}" for i in (1, 2, 3, 4)]
MID = {"pelvis_frame", "waist_servo", "waist_horn", "waist_key", "stand_tube", "front_cover", "rear_plate", "crotch_plate", "stand_plug"}
WHAT = dict(
    pelvis_frame="resin, one piece; trays for waist servo and both roll servos, fixed holes for the roll shafts, six blind 3.1 mm peg holes for the armour, socket for the stand, its end wall open 8 x 8 mm for the wires",
    waist_servo="Feetech STS3032, uncut; ears lie in slots of pelvis_frame, held down by waist_key", waist_horn="metal horn 18 x 2 of the servo, pushed on the spline; held by the abdomen above it",
    waist_key="resin; slides over the front ear of the waist servo from the front, two side tongues click into the rails of pelvis_frame; to take it out squeeze both tongues", stand_tube="square metal tube 10 x 10 x 1 of the display stand with a 3 mm hole; plugs in, spring tongue of pelvis_frame clicks into the hole",
    roll_servo="Feetech STS3032, uncut; ears lie in slots of pelvis_frame, held down by roll_cover", roll_cover="resin; slides in from the front over the roll servo", roll_shaft="steel pin 4 mm, 31 long, light press fit in pelvis_frame, stopped by roll_key",
    roll_key="resin; slides in from outside in front of the roll shaft, spring tongue clicks", roll_horn="metal horn 18 x 2 of the servo, pushed on the spline, held by a fixed lip of pelvis_frame; one hole 1.6 for the crank pin",
    roll_crank_pin="hardened steel pin 1.6 x 7.3, pressed into the horn, caught by the rear wall of pelvis_frame", roll_link="steel strip 2.4 thick, two holes 16.62 apart", roll_arm_pin="steel pin 2 x 5.6, pressed into the yoke arm, caught by the rear wall of pelvis_frame",
    hip_yoke="resin, one piece; turns on the roll shaft, holds pitch servo and both bearing pairs", pitch_cover="resin; slides on rails over the pitch servo, spring tongue clicks", pitch_servo="Feetech STS3032, uncut; ears lie in slots of hip_yoke, held by pitch_cover",
    pitch_horn="metal horn 18 x 2 of the servo, pushed on the spline, held by a fixed lip of hip_yoke; one hole 1.6 for the crank pin", pitch_crank_pin="hardened steel pin 1.6 x 6.9, pressed into the horn, caught by hip_flange", pitch_link="steel strip 2.4 thick, two holes 15.04 apart",
    bearing_pitch_out="ball bearing 684ZZ 4 x 9 x 4", bearing_pitch_in="ball bearing 684ZZ 4 x 9 x 4", bearing_roll_rear="ball bearing 684ZZ 4 x 9 x 4", bearing_roll_front="ball bearing 684ZZ 4 x 9 x 4", spacer_pitch="resin sleeve between the bearings", spacer_roll="resin sleeve between the bearings",
    hip_flange="resin, one piece; output of the hip module, holds pitch shaft and the two pins of the leg", pitch_shaft="steel pin 4 mm, 32 long, pressed into hip_flange", flange_pin_3="steel pin 3 x 10, pressed into hip_flange; plugs into thigh_bone", flange_pin_2="steel pin 2 x 6.2, pressed into hip_flange; plugs into thigh_bone",
    pitch_arm_pin="steel pin 2 x 5.5, pressed into hip_flange, caught by the plate of thigh_bone")
ARM = dict(hip_drum="hangs on hip_yoke with a fork, locked by a peg of buttock_rim; rod light, arc light, rest black", buttock_rim="two hooks over the rail of hip_yoke, spring tongue between them catches 0.65 mm under the rail", buttock_shell="three split studs with a catch snap into buttock_rim", front_cover="two 3 mm pegs with crush ribs in pelvis_frame; hose and piston are raised details to paint",
    belt_liner="slides on from the side, held by the pegs of crotch_strut and rear_plate; rail to paint", rear_plate="two 3 mm pegs with crush ribs in pelvis_frame, through both belt_liner wings", crotch_strut="one 3 mm peg with crush ribs in pelvis_frame, through belt_liner",
    crotch_plate="four split studs with a catch snap into front_cover", belt_white="three split studs with a catch snap into belt_liner", belt_gold="three split studs with a catch snap into belt_liner", stand_plug="closes the stand socket when the robot is off the stand, clicks")
SLIT, RP, AIR, CATCH = 0.6, 0.95, 0.07, 0.2                                # split studs: slit, radius of the shank, air per side in the 2.04 hole of the carrier, length of the catching slope
STUDS = []                                                     # as snap-*.json of the leg: hook, part, holes, p, d, side, root, L, end, reach, bend, strain; -> ../out/split-studs.json
sys.path.append(str(R.parent / "leg-snap/build"))
TONGUE = dict(hook="spring tongue of buttock_rim under the rail of the servo tray", root=-4.0, L=12.8, bend=0.75, over=0.65, t=1.3)      # local frame L: root height, free length to the catch, bending for mounting, overlap under the lip, thickness
TONGUE["strain"] = round(300 * TONGUE["bend"] * TONGUE["t"] / 2 / TONGUE["L"] ** 2, 2)
def tongue(bend=0.):
    """Catch of buttock_rim, local frame: tongue with its root at the bottom, square catch 0.65 mm under the rail lip of hip_yoke (the hooks have only 0.1 mm of play to the rear), grip at the tip to pull it back when the shell is off."""
    import frame_pelvis as fp
    q = fp.box((-37.6, -24.3, -4.5), (-34.6, -23.0, 11.6)) + fp.box((-37.6, -25.3, 10.4), (-34.6, -24.2, 11.6)) + fp.hull(fp.box((-37.6, -23.2, 8.1), (-34.6, -23.0, 9.27)), fp.box((-37.6, -22.4, 8.9), (-34.6, -22.9 + TONGUE["over"], 9.27)))
    def f(v):
        s = np.clip((v[:, 2] - TONGUE["root"]) / TONGUE["L"], 0, None); v = np.array(v); v[:, 1] -= bend * np.where(s < 1, s ** 2 * (3 - s) / 2, 1 + 1.5 * (s - 1)); return v
    return q.refine_to_length(.5).warp_batch(f) if bend else q
def rim_tongue(q, bend=0.):
    """Two hooks without catch, joined by a frame behind the servo cover; the tongue stands between them, 0.4 mm slits."""
    import frame_pelvis as fp
    q = q - fp.T(fp.box((-42.5, -22.98, 7.5), (-37.5, -22.0, 9.5)) + fp.box((-38, -26, -4), (-34.2, -22, 14)), fp.L)
    legs = fp.box((-41.5, -24.3, -6.5), (-38, -23.0, 3)) + fp.box((-34.2, -24.3, -6.5), (-30.6, -23.0, 3)) + fp.box((-41.5, -24.3, -6.5), (-30.6, -23.0, -4))
    return q + fp.T(legs + tongue(bend), fp.L)
def slotted(n, m):
    """Studs of an armour part made to split pegs that pass their hole by bending (pegs.py of the leg): shank 1.9, slit, catch = two short lobes in the bending direction; a moat in the shell frees the halves down to the root of the slit. buttock_rim gets its spring tongue here (rim_tongue)."""
    import manifold3d as mf, frame_pelvis as fp, pegs
    q = fp.man(m); cyl = lambda r, a, b: mf.Manifold.cylinder(b - a, r, r, 48).translate((0, 0, a))
    for s in json.load(open(AR / "tools/studs.json")):
        if s["outer"] != n: continue
        p, d, D = np.array(s["p"]), -np.array(s["d"]), s["depth"]; b = np.cross(d, [0, 0, 1.]); b /= np.linalg.norm(b); a = np.cross(b, d); M = np.c_[a, b, d, p]     # a = bending direction, b = direction of the slit, d = way from the shell to the tip
        ring = [p + 6 * -d + r * (np.cos(w) * a + np.sin(w) * b) for r in (.6, 1.3) for w in np.arange(0, 6.28, .4)]; h, k, _ = m.ray.intersects_location(ring, [d] * len(ring), multiple_hits=False)
        u = (h - p) @ d; s0, at, end = max(1.1, float(u[u < 2.5].max()) + .85), D + .65, D + 1.65            # the slit ends 0.85 mm under the visible skin (a ray that slips through a crack of the mesh does not count)
        for h_ in (.19, .16, .14):
            bend = pegs.deflection(RP, h_, air=AIR); e = pegs.strain(RP, SLIT, bend, at - s0)
            if e < 3.3 and 2 * bend * (1 + 1.5 * (end - at) / (at - s0)) < SLIT: break
        lob = mf.Manifold.cylinder(CATCH, RP, RP + h_, 48).translate((0, 0, at - CATCH)) + mf.Manifold.cylinder(.45, RP + h_, RP, 48).translate((0, 0, at))
        far = D + 3; free = cyl(1.42, s0, max(s0 + .01, 1.9)) - cyl(RP, s0 - 1, far)           # moat round the shank
        head = cyl(1.3, 1.9, far) - cyl(RP, 1, far + 1)                                       # old round head and smoothing off
        slot = fp.box((-SLIT / 2, -1.3, s0), (SLIT / 2, 1.3, far)); new = (cyl(RP, s0 - .2, end - .3) + mf.Manifold.cylinder(.3, RP, RP - .3, 48).translate((0, 0, end - .3)) + (lob ^ pegs.lobes((0, 0, 0), (0, 0, 1), (0, 1, 0)))) - slot
        for X in ((np.eye(3), np.diag([-1., 1, 1])) if n == "crotch_plate" else (np.eye(3),)):
            w = lambda g: g.transform(X @ M); q = q - w(free + head + cyl(1.3, end, far)) + w(new); q -= w(slot)
            STUDS.append(dict(hook=f"split stud {sum(x['part'] == n for x in STUDS) + 1} of {n}", part=n, holes=[s["carrier"]], p=(X @ p).tolist(), d=(X @ d).tolist(), side=(X @ b).tolist(), root=round(s0, 3), L=round(at - s0, 3), end=end + .1, reach=RP + h_ + .05, bend=round(bend, 4), catch=h_, strain=round(e, 2)))
    for s in json.load(open(AR / "tools/studs.json")):             # carrier: flat collar behind each hole, 0.05 in front of the catch
        if s["carrier"] != n: continue
        p, d, D = np.array(s["p"]), -np.array(s["d"]), s["depth"]; b = np.cross(d, [0, 0, 1.]); b /= np.linalg.norm(b); M = np.c_[np.cross(b, d), b, d, p]; z = D + .65 - CATCH - .05
        g = (cyl(1.75, D - 1.2, z) - cyl(RP + AIR, 0, z + 1)).transform(M); g -= fp.add(*[fp.man(m).translate(tuple(-d * k)) for k in np.arange(.4, 4, .3)]); o = fp.man(trimesh.load(AR / "print" / f"{s['outer']}.stl")) - cyl(1.35, -5, 9).transform(M); o = o ^ cyl(4, -4, 9).transform(M); g -= o + fp.grown(o, .25)
        g = max(g.decompose(), key=lambda x: x.volume())
        q = q + g + (g.mirror((1, 0, 0)) if n == "front_cover" else mf.Manifold())
    if n == "buttock_rim": q = rim_tongue(q)
    if n == "buttock_rim":                                     # turns with roll: 0.3 mm to the pelvis frame
        w = fp.man(trimesh.load(FR / "pelvis_frame.stl")) ^ fp.box((-60, -40, 220), (0, 10, 285)); q -= fp.add(*[fp.T(fp.grown(w, .3), fp.Mr(-r)) for r in np.arange(-5, 20.1, 1)])
    if n == "belt_white":                                      # room for the abdomen at 28 to 38 deg of waist yaw
        w = fp.man(trimesh.load(kit.ROOT / "docs/vipla/frames/VPII/links/abdomen.stl")) ^ fp.box((-60, -60, 280), (60, 60, 296)); q -= fp.add(*[fp.T(fp.grown(w, .3), fp.rot(np.array([0, 7.58, 289.5]), np.array([0, 0, 1.]), s * y)) for y in np.arange(27, 40.1, 1) for s in (1, -1)])
    v0 = fp.man(m).volume(); print(f"  {n}: {v0 - q.volume():.2f} mm3 taken off, bodies {[round(k.volume(), 2) for k in q.decompose()]}")
    return fp.tm(max(q.decompose(), key=lambda k: k.volume()))
def run():
    shutil.rmtree(STL, ignore_errors=True); STL.mkdir(parents=True); fm = {p["name"]: p for p in json.load(open(FR / "manifest.json"))["parts"]}; am = {p["name"]: p for p in json.load(open(AR / "armour.json"))["parts"]}
    old = {p["name"]: p for p in json.load(open(LEG / "manifest.json", encoding="utf-8"))["parts"]}; parts = []
    for n, p in {**fm, **am}.items():
        src = LEG / f"{n}.stl" if n in NEW + CHANGED else FR / f"{n}.stl" if n in fm else AR / "print" / f"{n}.stl"; m = trimesh.load(src)
        if n in ("belt_white", "belt_gold", "crotch_plate", "buttock_shell", "buttock_rim", "belt_liner", "front_cover"): slotted(n, m).export(STL / f"{n}.stl"); m = trimesh.load(STL / f"{n}.stl")
        else: shutil.copyfile(src, STL / f"{n}.stl")
        leg = n in NEW + CHANGED; o = old.get(n, {}); body = p.get("body") or p["sits_on"]; body = body if body in ("pelvis", "yoke", "roll_horn", "roll_link", "pitch_horn", "pitch_link", "flange", "thigh") else {"buttock_rim": "yoke"}.get(body, "pelvis")
        col = "light" if n in fm and re.search("shaft|link|pin|bearing", n) else "black" if n in fm and not leg else o.get("colour", p["colour"]); w = o["what"] if leg else WHAT.get(n) or "resin; " + ARM[n]
        paint = o["paint"] if leg else {n: [col, o.get("ref", "")]}
        parts.append(dict(file=f"{n}.stl", name=n, colour=col, zone="thigh", link=body, ref=o.get("ref", ""), bodies=int(m.body_count), kind=o.get("kind", "shell" if n in am else "frame"), what=w, volume_mm3=round(float(m.volume), 1), triangles=len(m.faces), paint=paint,
                          module="leg" if leg else "stand" if n == "stand_tube" else "hip", side="middle" if n in MID else "left, mirror x -> -x for the right", copies=1 if n in MID else 2, watertight=bool(m.is_watertight), change="new" if n in NEW else "changed" if n in CHANGED else ""))
    bad = [p["name"] for p in parts if re.search(r"screw|glue|tapp|thread|filler|\bnuts?\b|\bM\d(\.\d)?\b", p["name"] + " " + p["what"], re.I)]; assert not bad, bad
    man = dict(frame="world mm, left leg, mean concept stance; the right side is its mirror image", note="hip module and the leg parts it changes. Every other leg part: docs/R&D/leg-snap/build/out/stl; everything together: docs/R&D/lower-body/out", leg_parts_changed=CHANGED, leg_parts_new=NEW, leg_parts_removed=GONE, parts=parts)
    for f in (OUT / "manifest.json", STL / "manifest.json"): json.dump(man, open(f, "w"), indent=1)
    K = json.load(open(FR / "kinematics.json"))
    for p in parts:
        if p["name"] in am: K["bodies"][p["link"]]["parts"].append(p["name"])
    K["sides"] = dict(middle=sorted(MID), note="all other bodies exist twice; right side: mirror x -> -x with the same joint values"); json.dump(K, open(OUT / "kinematics.json", "w"), indent=1)
    print(len(parts), "parts; not watertight", [p["name"] for p in parts if not p["watertight"]], "; several bodies", [p["name"] for p in parts if p["bodies"] != 1])
    json.dump(STUDS, open(OUT / "split-studs.json", "w"), indent=1); [print(" ", x["hook"], "catch", x["catch"], "free length", x["L"], "bend", x["bend"], "mm, strain", x["strain"], "%") for x in STUDS]
    print({b: len(v["parts"]) for b, v in K["bodies"].items()})
if __name__ == "__main__": run()

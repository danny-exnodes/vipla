"""Gate G0: does the contract hold?   "$VIPLA_PY" "docs/R&D/upper-body/contract/gate.py" [--quick] [--outer other.stl] [--lock]
Prints pass or fail for every servo, border and joint, writes gate-result.json. Exit 0 = all pass or accepted at G0 (contract.json, accepted), 1 = something fails. --lock: a full run without other failures locks contract.json.
Exact distances between solids (manifold3d). Servos are dummies from the datasheet, flanges cylinders from common/sizes.json, modules their whole territory."""
import datetime
import hashlib
import itertools
import time
from concurrent.futures import ProcessPoolExecutor

from lib import *

QUICK, FAR, TOL = "--quick" in sys.argv, 3.0, 0.02
C = read(HERE / "contract.json")
J, SV, LIM = C["joints"], C["servos"], C["clearance_mm"]
LEAST = C["least_angle"]
OUTER = pathlib.Path(sys.argv[sys.argv.index("--outer") + 1]) if "--outer" in sys.argv else ROOT / C["outer"]
BOX = box((-250, -200, 0), (250, 200, 600))
W = {}                                                       # solids of this process


def world():
    if W:
        return W
    f = lambda n: load(HERE / f"territory-{n}.stl", 0.02)
    W.update(pieces(f("torso"), f("arm"), f("head"), J, C["roll_split_z"]))
    b = UP / "ref/blade.stl"
    if b.exists():
        W["blade"] = add([q for q in load(b, 0.02).decompose() if bounds(q)[0, 0] < 0 and bounds(q)[1, 0] < 5])
    return W


def legs():
    if "legs" not in W:
        out = RD / "lower-body/out"
        k, m = read(out / "kinematics.json")["bodies"], {p["name"]: p for p in read(out / "manifest.json")["parts"]}
        W["legs"] = []
        for body in ("pelvis", "yoke", "thigh"):
            for n in k[body]["parts"]:
                if n in m and n not in ("waist_horn", "stand_tube", "stand_plug"):
                    s = load(out / "stl" / m[n]["file"], 0.02)
                    W["legs"] += [(n, s)] + ([("R_" + n, mirror(s))] if m[n]["copies"] == 2 else [])
    return W["legs"]


ARM = {"shoulder": "shoulder", "arm_lower": "arm_lower", "forearm": "forearm", "hand": "hand", "blade": "forearm"}   # solid -> body


def spread():
    """Left yoke and thigh with their joints: legs that move."""
    if "spread" not in W:
        out = RD / "lower-body/out"
        k, m = read(out / "kinematics.json"), {p["name"]: p for p in read(out / "manifest.json")["parts"]}
        W["spread"] = k["joints"], [(b, n, load(out / "stl" / m[n]["file"], 0.02)) for b in ("yoke", "thigh") for n in k["bodies"][b]["parts"] if n in m]
    return W["spread"]


def border(job):
    """(border, pose) -> (border, pose, smallest gap, who)"""
    name, q = job
    w, T = world(), fk(J, q)
    arm = [(n, put(w[n], T[b])) for n, b in ARM.items() if n in w]
    if name == "torso-arm":
        A, B = arm, [("chest", put(w["chest"], T["chest"]))]
    elif name == "torso-head":
        A, B = [(n, put(w[n], T[n])) for n in ("neck", "head")], [("chest", put(w["chest"], T["chest"]))]
    elif name == "torso-pelvis":
        A, B = [(n, put(w[n], T[n])) for n in ("abdomen", "chest")], legs()
    elif name == "arm-lower body":
        A, B = arm, legs() + [("abdomen", put(w["abdomen"], T["abdomen"]))]
    elif name == "arm-spread leg":
        k, parts = spread()
        yoke = rot(k["hip_roll"]["point"], k["hip_roll"]["axis"], q["hip_roll"])
        M = {"yoke": yoke, "thigh": yoke @ rot(k["hip_pitch"]["point"], k["hip_pitch"]["axis"], -q["hip_pitch"])}      # forward = negative turn
        A, B = arm, [(n, put(s, M[b])) for b, n, s in parts]
    elif name == "arm-head":
        A, B = arm, [(n, put(w[n], T[n])) for n in ("neck", "head")]
    g = min((gap(a, b, FAR), f"{n} / {m}") for n, a in A for m, b in B)
    return name, q, round(g[0], 3), g[1]


def poses():
    s = 2 if QUICK else 1
    r = lambda a, b, d: list(range(a, b + 1, d * s))
    P = lambda name, **k: [(name, dict(zip(k, v))) for v in itertools.product(*k.values())]
    out = P("torso-arm", shoulder_pitch=r(-20, 90, 10) + [90] * QUICK, shoulder_roll=r(0, 90, 15))
    out += P("torso-arm", shoulder_pitch=(-20, 0, 45, 90), shoulder_roll=(0, 20, 90), elbow=(-90, -45, 35, 70))
    out += P("torso-arm", shoulder_pitch=(0, 45, 90), arm_twist=(-45, 45), elbow=(0, 70))
    out += P("torso-head", neck_yaw=r(-60, 60, 10), neck_pitch=r(-20, 20, 5))
    out += P("torso-pelvis", waist_yaw=r(-30, 30, 10), crunch=(-25, 0, 15))
    out += P("arm-lower body", waist_yaw=(-30, 0, 30), crunch=(-25, 0, 15), shoulder_pitch=(-20, 0, 20, 45), shoulder_roll=(0, 15), elbow=(-30, 0, 70))
    out += P("arm-head", shoulder_pitch=(-20, 0, 90), shoulder_roll=(0, 45, 90), elbow=(-90, 0, 70), neck_yaw=(-60, 0, 60))
    out += [(n, dict(q, shoulder_roll=max(least(t, q["hip_roll"]) for t in LEAST if t["against"] == "hip_roll"))) for n, q in P("arm-spread leg", hip_roll=(0, 10, 15, 20), hip_pitch=(-10, 20, 45), shoulder_pitch=(0, 20), elbow=(0, 40), wrist=(-90, 0, 90))]
    if not QUICK:                                            # poses between the grid
        g = np.random.default_rng(5)
        for name, names in (("torso-arm", ("shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist")), ("torso-head", ("neck_yaw", "neck_pitch"))):
            out += [(name, {n: round(float(g.uniform(*J[n]["range"])), 1) for n in names}) for _ in range(300)]
    ok = lambda q: all(q.get(t["joint"], 0) >= least(t, q.get(t["against"], 0)) - 1e-9 for t in LEAST)
    shun = lambda q: any(all(lo <= q.get(n, 0) <= hi for n, (lo, hi) in a["pose"].items()) for a in C["avoid"])
    return [j for j in out if ok(j[1]) and not shun(j[1])]


def main():
    t0, lines, res = time.time(), [], {"servos": {}, "flanges": {}, "cables": {}, "borders": {}, "joints": {}, "inside_modules": {}}

    def say(group, name, ok, text, **data):
        res[group][name] = dict(ok=ok, text=text, **data)
        lines.append(f"{'PASS' if ok else 'OVER' if name in C['accepted'] else 'FAIL'}  {group[:-1]:7s} {name:22s} {text}")
        print(lines[-1], flush=True)

    w = world()
    outer = load(OUTER, 0.01)
    air = BOX - outer
    own = {"abdomen": "torso", "chest": "torso", "head": "head", "shoulder": "arm", "arm_lower": "arm", "forearm": "arm"}
    border_air = {n: BOX - load(HERE / f"territory-{n}.stl", 0.01) for n in ("torso", "arm", "head")}

    # ---- flanges as cylinders, with the pins
    F = {}
    for n, f in C["flanges"].items():
        M = np.array(f["matrix"])
        F[n] = {s: (f[s]["owner"], put(cyl(f[s]["d"] / 2, *f[s]["x"]), M)) for s in ("body_side", "module_side")}
    # ---- servos
    dummy = {n: put(servo(s["type"], s["ears"] == "on"), s["matrix"]) for n, s in SV.items()}
    case = {n: put(box((SERVO[s["type"]]["x"][0], -SERVO[s["type"]]["half"], SERVO[s["type"]]["z"][0]), (SERVO[s["type"]]["x"][1], SERVO[s["type"]]["half"], SERVO[s["type"]]["z"][1])), s["matrix"]) for n, s in SV.items()}
    moves = [{}] + [{n: v} for n, j in J.items() for v in np.linspace(*j["range"], 5) if v]
    others = {}
    for a, b in itertools.combinations(SV, 2):               # both sides: the right copy counts as another servo
        for right in (False, True):
            if right and SV[b]["body"] in CENTRE and not b.startswith("t_shoulder"):
                continue
            g = (99.0, None)
            for q in moves:
                Tl, Tr = fk(J, q), fk(J, q, right)
                m = put(dummy[b], Tl[SV[b]["body"]]) if not right else mirror(dummy[b])
                if right:
                    m = put(m, Tr[SV[b]["body"]])
                d = gap(put(dummy[a], Tl[SV[a]["body"]]), m, 15)
                g = min(g, (d, q), key=lambda v: v[0])
            for me, you in ((a, b), (b, a)):
                others[me] = min(others.get(me, (99.0, None, None)), (g[0], ("R_" if right else "") + you, g[1]), key=lambda v: v[0])
    pitch2 = gap(dummy["t_shoulder_pitch_servo"], mirror(dummy["t_shoulder_pitch_servo"]), 40)
    for n, s in SV.items():
        if s["body"] == "pelvis":
            continue
        out, edge = gap(air, dummy[n], 30), gap(border_air[own[s["body"]]], case[n], 30)
        need, note = LIM[s["cover"]], ""
        fl = min((gap(m, dummy[n], 15), k + " " + side) for k, v in F.items() for side, (_, m) in v.items() if C["flanges"][k]["joint"] != s["joint"])
        d = others[n]
        ok = out >= need and edge >= LIM["border gap"] and d[0] >= LIM["servo to servo"] and fl[0] >= LIM["border gap"]
        say("servos", n, ok, f"to outer surface {out:.2f} (needs {need}, {s['cover']}); case to own border {edge:.2f}; next servo {d[0]:.2f} {d[1]}; next flange {fl[0]:.2f} {fl[1]}",
            outer=round(out, 2), need=need, border=round(edge, 2), next_servo=[round(d[0], 2), d[1], d[2]], next_flange=[round(fl[0], 2), fl[1]])
    # free length along each shaft inside the outer surface less 1.15 mm: in front of the spline (r 8) and behind the case (r 3.6)
    thin = BOX - outer.trim_by_plane((0, 0, 1), 200)
    for n, s in SV.items():
        if s["body"] == "pelvis":
            continue
        M, room = np.array(s["matrix"]), []
        for r, x, way in ((8, 0.0, 1), (3.6, SERVO[s["type"]]["x"][0], -1)):
            lo, hi = 0.0, 25.0
            while hi - lo > 0.1:
                m = (lo + hi) / 2
                a, b = sorted((x, x + way * (m + 1.15)))
                lo, hi = (m, hi) if (put(cyl(r, a, b, n=24), M) ^ thin).volume() < 0.01 else (lo, m)
            room.append(round(lo, 1))
        res["servos"][n]["room_front_mm"], res["servos"][n]["room_back_mm"] = room
        print(f"INFO  room    {n:22s} in front of the spline {room[0]} mm (r 8), behind the case {room[1]} mm (r 3.6), 1.15 mm left for the shell")
    # the whole common cradle as a box: does it fit under a 0.85 shell, does it meet another one?
    size = read(UP / "common/sizes.json")["sets"]
    crib = {}
    for n, s in SV.items():
        if s["body"] != "pelvis":
            q = size["cradle_scs" if s["type"] == "SCS0009" else "cradle_sts_horn"]["size"]
            crib[n] = put(box(*zip(q["outside_x"], q["outside_y"], q["outside_z"])), s["matrix"])
    for n, m in crib.items():
        o = gap(air, m, 30)
        d = min((gap(m, k if side < 0 else mirror(k), 15), b if side < 0 else "R_" + b) for b, k in crib.items() for side in (-1, 1) if b != n or side > 0 and n == "t_shoulder_pitch_servo")
        res["servos"][n].update(cradle_to_outer=round(o, 2), cradle_next=[round(d[0], 2), d[1]])
        print(f"INFO  cradle  {n:22s} full cradle box of common/sizes.json: {format(o, '.2f') + ' mm to the outer surface' if o >= 0 else format(-o, '.0f') + ' mm3 outside it, open the cradle there'}{'' if o < 0 or o >= 1.15 else ', too little for a 0.85 shell plus gap: open the cradle wall there'}; next cradle {format(d[0], '.2f') + ' mm' if d[0] >= 0 else 'OVERLAP ' + format(-d[0], '.0f') + ' mm3'} {d[1]}")
    print(f"      both shoulder pitch servos stand {pitch2:.1f} apart: slot for spine and wires")
    # ---- flanges
    for n, f in C["flanges"].items():
        text, ok = [], True
        for side, (owner, m) in F[n].items():
            o = gap(air, m, 30)
            ok &= o >= 0.6
            text.append(f"{side} d {f[side]['d']:.1f}: {o:.2f} to the outer surface")
        R = f["module_side"]["d"] / 2
        p = [np.array(q["local_yz"]) for q in f["pins"]]
        wall = min(R - np.linalg.norm(q) - k["hole"] / 2 for q, k in zip(p, f["pins"]))
        same = np.linalg.norm(p[0] + p[1]) < 1e-6 and f["pins"][0]["d"] == f["pins"][1]["d"]
        M, j = np.array(f["matrix"]), J[f["joint"]]          # the matrix places the parts: check it, and the listed points against it
        far = float(np.linalg.norm(np.cross(M[:3, 0], M[:3, 3] - j["point"])))
        tilt = float(np.linalg.norm(np.cross(M[:3, 0], unit(j["axis"]))))
        at = lambda y, z: (M @ [f["body_side"]["x"][1], y, z, 1])[:3]
        listed = max(float(np.linalg.norm(at(*q) - w)) for q, w in [((0, 0), f["contact"])] + [(k["local_yz"], k["centre_at_contact"]) for k in f["pins"]])
        ok &= wall >= 0.6 and not same and far < 0.01 and tilt < 0.001 and listed < 0.06
        say("flanges", n, ok, "; ".join(text) + f"; wall outside the pins {wall:.2f}; axis {far:.3f} off the joint, tilt {tilt:.4f}, listed points {listed:.3f} off the matrix; reversed: {'possible' if same else 'blocked by 3 and 2 mm pins'}", wall=round(wall, 2))
    # ---- cable channels
    r = C["cables"]["d"] / 2
    ball = mf.Manifold.sphere(r, 16)
    for n, c in C["cables"]["paths"].items():
        p = [ball.translate(tuple(q)) for q in c["points"]]
        tube = add([mf.Manifold.batch_hull([a, b]) for a, b in zip(p, p[1:])])
        sv = min((gap(tube, dummy[k] if side < 0 else mirror(dummy[k]), 15), k) for k, s in SV.items() if s["body"] == c["body"] for side in (-1, 1))if any(s["body"] == c["body"] for s in SV.values()) else (15.0, "none")
        fl = min((gap(tube, m, 15), k + " " + side) for k, v in F.items() for side, (_, m) in v.items())
        out = gap(air, tube, 30)
        say("cables", n, sv[0] >= 0.3 and fl[0] >= 0.3 and out >= 0.6, f"d {2 * r}: {sv[0]:.2f} to {sv[1]}, {fl[0]:.2f} to flange {fl[1]}, {out:.2f} to the outer surface")
    # ---- borders
    jobs = poses()
    if len(jobs) > 60:
        with ProcessPoolExecutor(3) as ex:
            done = list(ex.map(border, jobs, chunksize=8))
    else:
        done = [border(j) for j in jobs]
    reached = {}
    for name in dict.fromkeys(j[0] for j in jobs):
        r = [d for d in done if d[0] == name]
        bad = sorted((d for d in r if d[2] < LIM["border gap"] - TOL), key=lambda d: d[2])
        g = min(r, key=lambda d: d[2])
        tell = lambda d: f"{'overlap ' + format(-d[2], '.1f') + ' mm3' if d[2] < 0 else ('>= ' if d[2] >= FAR else '') + format(d[2], '.2f') + ' mm'} {d[3]} at " + (", ".join(f"{k} {v:g}" for k, v in d[1].items() if v) or "rest")
        rule = "" if name != "torso-arm" else "; avoided by rule: " + "; ".join(", ".join(f"{k} {lo} to {hi}" for k, (lo, hi) in a["pose"].items()) for a in C["avoid"])
        say("borders", name, not bad, f"{len(r)} poses, {len(bad)} under {LIM['border gap']}; worst {tell(g)}{rule}", bad=[dict(pose=d[1], gap=d[2], who=d[3]) for d in bad[:60]], poses=len(r))
        for n in ORDER:
            for d in r:
                if d not in bad:
                    reached.setdefault(n, set()).add(d[1].get(n, 0))
    table = {p: min((d[1]["shoulder_roll"] for d in done if d[0] == "torso-arm" and set(d[1]) == {"shoulder_pitch", "shoulder_roll"} and d[1]["shoulder_pitch"] == p and d[2] >= LIM["border gap"] - TOL), default=None)
             for p in sorted({d[1]["shoulder_pitch"] for d in done if set(d[1]) == {"shoulder_pitch", "shoulder_roll"}})}
    res["least_roll_table"] = table
    print("INFO  least outward roll per forward angle: " + ", ".join(f"{k}: {v}" for k, v in table.items()))
    # ---- names
    clash = [q["name"] for q in read(RD / "lower-body/out/manifest.json")["parts"] if q["name"].startswith(tuple(C["names"]["prefix"].values()))]
    say("joints", "names", not clash and len({s["joint"] for s in SV.values()}) == len(SV), f"{sum(1 if s['body'] in CENTRE and n != 't_shoulder_pitch_servo' else 2 for n, s in SV.items() if s['body'] != 'pelvis')} servos above the pelvis, both arms counted; no part of the lower body uses t_, a_, h_" if not clash else f"clash: {clash}")
    # ---- joints
    plan = {"waist_yaw": (-30, 30), "crunch": (-25, 15), "neck_yaw": (-60, 60), "neck_pitch": (-20, 20), "shoulder_pitch": (-20, 90), "shoulder_roll": (0, 90), "elbow": (-90, 70)}
    for n, j in J.items():
        ok, text = True, [f"range {j['range'][0]:g} to {j['range'][1]:g}"]
        if j["servo"]:
            s = next(v for k, v in SV.items() if v["joint"] == n)
            M = np.array(s["matrix"])
            off, par = float(np.linalg.norm(np.cross(M[:3, 0], M[:3, 3] - j["point"]))), abs(float(M[:3, 0] @ unit(j["axis"])))
            L = C["loads"][n]
            ok &= off < 0.02 and par > 0.99999 and L["share_of_rated"] <= 1
            text += ([] if L["share_of_rated"] <= 1 else ["OVER RATED LOAD, fallback: " + C["fallback"].get(n, "none")]) + [f"servo shaft {off:.3f} off the axis", f"load {L['static_kgcm']} of {L['rated_kgcm']} kg cm rated ({L['share_of_rated'] * 100:.0f} %, stall {L['stall_kgcm']})"]
        if n in plan:
            lo, hi = plan[n]
            a = sorted(reached.get(n, {0}))
            full = a[0] <= lo * 0.9 + 1e-9 and a[-1] >= hi * 0.9 - 1e-9 and j["range"][0] <= lo * 0.9 and j["range"][1] >= hi * 0.9
            ok &= full
            text.append(f"free of the neighbours from {a[0]:g} to {a[-1]:g} (plan {lo} to {hi})")
        say("joints", n, ok, "; ".join(text))
    # ---- what the builders must solve inside their module
    for n, a, b, angles in (("crunch", "abdomen", "chest", (-25, -15, 15)), ("shoulder_roll", "shoulder", "arm_lower", (30, 60, 90)), ("elbow", "arm_lower", "forearm", (-90, -45, 35, 70)), ("wrist", "forearm", "hand", (-90, 90))):
        v = {}
        for x in angles:
            T = fk(J, {n: x})
            v[x] = round((put(w[a], T[a]) ^ put(w[b], T[b])).volume() / 1000, 1)
        res["inside_modules"][n] = dict(overlap_cm3=v, between=[a, b])
        print(f"INFO  inside  {n:22s} full territory of {a} and {b} overlap (cm3 at degrees): " + ", ".join(f"{q} at {k}" for k, q in v.items()))
    bad = [x for x in lines if x.startswith("FAIL")]
    over = [x for x in lines if x.startswith("OVER")]
    inputs = {str(p.relative_to(UP)).replace("\\", "/"): hashlib.sha1(p.read_bytes()).hexdigest()[:12] for p in (OUTER, UP / "ref/blade.stl", UP / "common/sizes.json", *(HERE / f"territory-{n}.stl" for n in ("torso", "arm", "head")))}
    if C.get("locked") and C["inputs"] != inputs:
        print("NOTE: files changed since the contract was locked: " + ", ".join(k for k in inputs if C["inputs"].get(k) != inputs[k]))
    res.update(accepted=C["accepted"], inputs=inputs, outer=OUTER.name, blade="blade" in w, quick=QUICK, written=datetime.datetime.now().isoformat(timespec="minutes"), seconds=round(time.time() - t0), fails=len(bad), poses=len(jobs))
    (HERE / "gate-result.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf8")
    if "--lock" in sys.argv and not bad and not QUICK:
        C.update(locked=True, locked_at=datetime.datetime.now().isoformat(timespec="minutes"), status="LOCKED at gate G0", inputs=inputs)
        (HERE / "contract.json").write_text(json.dumps(C, indent=1, ensure_ascii=False), encoding="utf8")
        print("contract.json locked", C["locked_at"])
    print(f"\n{'GATE PASSED' + (f', {len(over)} accepted over the limit (OVER)' if over else '') if not bad else str(len(bad)) + ' FAILED'}: {len(lines)} checks, {len(jobs)} poses, {'with' if 'blade' in w else 'WITHOUT'} blade, {time.time() - t0:.0f} s")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())

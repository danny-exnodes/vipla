"""Repairs of walls under 0.6 mm and gaps under 0.3 mm in finished pieces of one module, and black paint of the inner elbow cheek. Repairs of armour go into the STL of the piece itself (repeat this after its build.py), those of frame parts into the wall piece as frame edits.
    "$VIPLA_PY" build.py arm|torso|head --done <folder>      list of repairs: <module>/pieces/?-wall/repairs.json {part: [[kind, point, radius]]}; --done: the module assembled from all finished pieces WITHOUT the wall piece (tools/assemble.py --pieces ... --to ...)"""
from wallkit import *
M = sys.argv[1]; HERE = UB / M / "pieces" / f"{M[0]}-wall"; DONE = pathlib.Path(sys.argv[sys.argv.index("--done") + 1])
OPS = json.loads((HERE / "repairs.json").read_text(encoding="utf-8")); KIN = json.loads((DONE / "kinematics.json").read_text(encoding="utf-8")); JOINT = KIN["joints"]; BODY = {p: b for b, d in KIN["bodies"].items() for p in d["parts"]}
PIECE = {}
for f in sorted((UB / M / "pieces").glob("*/piece.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("finished"): PIECE.update({p["name"]: f.parent / p.get("file", f"{p['name']}.stl") for p in d.get("parts", [])})
SKIN = json.loads((HERE / "skins.json").read_text(encoding="utf-8")) if (HERE / "skins.json").exists() else {}
at = lambda n: load(DONE / f"stl/{n}.stl")
sweep = lambda j, lo, hi, step, sign=1: [turn(JOINT[j], sign * a) for a in np.arange(lo, hi + .01, step)]


def gaps():
    """{armour part: [(neighbour, poses seen from the part)]}; both halves of the neighbour, because the middle parts are not quite alike left and right"""
    both = lambda n: at(n) + mirror(at(n))
    if M == "torso":
        back = sweep("crunch", -25, 15, 1.25, -1)
        return {"t_abdomen_side": [(both("t_chest_core"), sweep("crunch", 0, 15, 1.25))], "t_lower": [(both("t_abdomen_core"), back), (both("t_side_piston"), back)], "t_arch_lip": [(at("t_belly_1"), back)]}
    if M == "arm": z = bounds(load(UB / "arm/pieces/a-fore-shell/elbow_corner.stl")); z = box(z[0] - .6, z[1] + .6); return {"a_arm_lower": [(at("a_fore_outer"), sweep("elbow", -10, 20, 10), z)], "a_fore_outer": [(at("a_arm_lower"), sweep("elbow", 30, 70, 5, -1), None)]}      # first: films and teeth that elbow_corner.stl of a-fore-shell left on the cradle, they reached into the shell
    nod = sweep("neck_pitch", *KIN["limits_deg"]["neck_pitch"]["range"], 1.25, -1); cheek = at("h_neck_cheek"); return {"h_side_panel_r": [(cheek, nod)], "h_side_panel_l": [(mirror(cheek), nod)], "h_jaw": [(cheek, nod), (mirror(cheek), nod)]}      # the black plate on the left is the mirror image of the cheek


def main():
    adds, cuts, clears = {}, {}, gaps()
    for n in dict.fromkeys([*OPS, *clears]):
        old = m = load(PIECE[n]) if n in PIECE else at(n); skin = add([load(UB / f"skins/{M}/stl/{s}.stl") for s in SKIN[n]]) if SKIN.get(n) else None; plus, minus = [], []
        for op in OPS.get(n, []):
            p, c = apply(m, n, op, skin, DONE / "stl", BODY)
            if p is not None: m = m + p; plus.append(p)
            else: m = m - c; minus.append(c)
        for o, poses, *zone in clears.get(n, []):
            g = gap(m, o, poses); c = clear(m, o, poses, *zone); m = m - c; minus.append(c); print(f"    {n}: gap {g:.3f} -> {gap(m, o, poses):.3f}, cut {(old ^ c).volume():.3f} mm3")
        if n == "t_lower":                                                      # corner of the abdomen at crunch -25: edge against edge, clear() does not see it
            q = (at("t_abdomen_core") + mirror(at("t_abdomen_core"))).transform(turn(JOINT["crunch"], 25)); q = q ^ box((-33, 23, 318), (-29, 28, 323)); m = m - q.simplify(.01).minkowski_sum(Man.sphere(.325, 16)); print("    corner of the abdomen", round(m.min_gap(q, 1.), 3))
        m = largest(m, n); print(f"  {n:20s} {len(plus)} fills {(m - old).volume():+.2f}, cuts {-(old - m).volume():+.2f} mm3")
        if n in PIECE: save(m, PIECE[n])
        else: adds[n], cuts[n] = add(plus), add(minus)
    edits, lent = [], {}
    for n in adds:                                                              # what stands on the boss of another piece goes into the edits of that piece: assemble.py tries every piece alone
        F = load(UB / M / f"frame/stl/{n}.stl"); k = len(F.decompose()); stay = []
        for c in adds[n].decompose():
            if c.volume() < 1e-3: continue
            if len((F + c).decompose()) <= k: stay.append(c); continue
            for f in sorted((UB / M / "pieces").glob("*/piece.json")):
                T = [load(f.parent / t) for e in json.loads(f.read_text(encoding="utf-8")).get("frame_edits", []) if e["part"] == n for t in e.get("add", []) if not t.startswith("wall_")]
                if f.parent != HERE and T and (add(T) ^ c).volume() > 1e-3: lent.setdefault((f, n), []).append(c); break
            else: print("   left out, touches nothing:", n, bounds(c).round(1).tolist())
        adds[n] = add(stay)
    for f in sorted((UB / M / "pieces").glob("*/piece.json")):
        d = json.loads(f.read_text(encoding="utf-8")); was = json.dumps(d)
        for e in d.get("frame_edits", []):
            if "add" in e and f.parent != HERE: e["add"] = [t for t in e["add"] if not t.startswith("wall_")]
            if (f, e["part"]) in lent and "add" in e: save(add(lent.pop((f, e["part"]))), f.parent / f"wall_{e['part']}.stl"); e["add"].append(f"wall_{e['part']}.stl"); print("   lent to", f.parent.name, e["part"])
        if json.dumps(d) != was: f.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    for n in adds:
        e = dict(part=n)
        for key, what, s in (("add", "add", adds[n]), ("subtract", "cut", cuts[n])):
            s = add([q for q in s.decompose() if q.volume() > 1e-3])
            if s.volume() > 1e-3: save(s, HERE / f"{what}_{n}.stl"); e[key] = [f"{what}_{n}.stl"]
        if len(e) > 1: edits.append(e)
    if M == "arm": edits.append(black_cheek())
    (HERE / "piece.json").write_text(json.dumps(dict(finished=True, parts=[], frame_edits=edits, steps=[]), indent=1), encoding="utf-8")


def black_cheek(deep=.01):
    """The inner elbow cheek is light steel in the frame; its rim shows beside the ringed disc. 0.01 mm is taken off all of it beyond the bearing, by a tool painted black."""
    E = UB / "arm/pieces/a-elbow-disc"; c = load(UB / "arm/frame/stl/a_elbow_cheek.stl") + load(E / "inner_posts.stl") - load(E / "inner_holes.stl"); b = bounds(c); d = [np.array(v) / np.linalg.norm(v) * deep for v in np.ndindex(3, 3, 3) for v in [np.array(v) - 1] if v.any()]
    core = Man.batch_boolean([c.translate(tuple(v)) for v in d], mf.OpType.Intersect); j = JOINT["elbow"]; a = np.array(j["axis"], float); a /= np.linalg.norm(a); x = np.cross(a, [0, 1, .3]); x /= np.linalg.norm(x)
    bore = Man.cylinder(80, 8.3, 8.3, 96).translate((0, 0, -40)).transform(np.c_[x, np.cross(a, x), a, j["point"]]); save(box(b[0] - 1, b[1] + 1) - core - bore, HERE / "black_a_elbow_cheek.stl")
    return dict(part="a_elbow_cheek", subtract=["black_a_elbow_cheek.stl"], paint={"black_a_elbow_cheek.stl": ["black", ""]})


if __name__ == "__main__": main()

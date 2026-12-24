"""Does every split stud of the pelvis armour pass its real hole when bent as calculated, and hold when not? Same test as ../../leg-snap/build/snap_peg_check.py, on the saved files. "$VIPLA_PY" stud_check.py -> ../out/split-studs-check.json"""
import module as MO, json, numpy as np, trimesh, frame_pelvis as FP
import pegs
D = json.load(open(MO.OUT / "split-studs.json")); G = {n: FP.man(trimesh.load(MO.STL / f"{n}.stl")) for q in D for n in (q["part"], *q["holes"])}; out = []; LIMIT = .002
for q in D:
    way = -np.asarray(q["d"]); r = dict(hook=q["hook"], bend_mm=q["bend"], strain_percent=q["strain"], free_length_mm=q["L"])
    for name, k, far in (("bent", 1., q["end"] - q["root"] + .5), ("half_bent", .5, 1.5), ("as_printed", 0., .8)):
        _, g = pegs.bent(G[q["part"]], *(q[i] for i in ("p", "d", "side", "root", "L", "end", "reach")), q["bend"] * k)
        r[name + "_mm3"], r[name + "_at_mm"] = max((round(float((g.translate(tuple(way * s)) ^ G[q["holes"][0]]).volume()), 4), round(float(s), 2)) for s in np.arange(0, far, .05))
    r["ok"] = r["bent_mm3"] <= LIMIT and r["half_bent_mm3"] > LIMIT and r["as_printed_mm3"] > 10 * LIMIT; out.append(r); print("ok  " if r["ok"] else "BAD ", r, flush=True)
json.dump(dict(limit_mm3=LIMIT, studs=out), open(MO.OUT / "split-studs-check.json", "w"), indent=1); print(sum(r["ok"] for r in out), "of", len(out))

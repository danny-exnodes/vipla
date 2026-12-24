"""Concept score before / with the proposal (method of ../lower-body/build/check.py score).  score_new.py before|after"""
from lib import *
HIP = RD / "hip-pelvis"; sys.path[:0] = [str(HIP / "build"), str(HIP / "concept")]
import score, score_pelvis as sp, kit, assemble as A, zone_pelvis as zp
def run(which):
    O = S / "stl" if which == "before" else S / "set/stl"; PP = json.loads((O / "manifest.json").read_text(encoding="utf-8"))["parts"]; MAN = {p["name"]: p for p in PP}
    St, X, M = kit.load(str(O)), {}, A.load(O); areas = {q for p in PP if p["module"] == "leg" for q in p["paint"]}; seat = M.get("rear_plate_seat"); M = {n: m for n, m in M.items() if n in areas}; L, paint = zp.leg_meshes()
    for n, m in St.items():
        if MAN[n]["module"] == "leg" or n in ("stand_tube", "stand_plug"): continue
        m.link = "pelvis" if m.link in ("roll_horn", "roll_link") else m.link; X[n] = m
    relief = kit.load(str(HIP / "out-armour/stl"))
    for n in ("hip_hose", "hip_piston", "belt_rail", "hip_rod_front", "hip_drum", "hip_drum_core"): X[n] = relief[n]
    X = {**X, "stand_plug": St["stand_plug"], "paint_inner_black": paint}
    W = lambda m, ref: kit.Mesh(m.v, m.t, m.bodies, name=m.name, colour="white", zone=m.zone, link=m.link, ref=ref); r = {}
    r["leg"] = score.run(M, None, quiet=True); r["leg_rigid"] = score.run(M, None, stance="mean", quiet=True)
    if which == "after":
        N = {**M, "thigh_spear": W(M["thigh_spear"], "thigh_shell_inner")}; r["leg, spear counted as white shell"] = score.run(N, None, quiet=True)
    shin = {n: W(m, "shin_shell") if n in ("calf_spear", "shin_crest", "crest_blade") else W(m, "thigh_shell_inner") if n == "thigh_spear" else m for n, m in M.items()}; r["leg, all added pieces counted as white shell"] = score.run(shin, None, quiet=True)
    r["pelvis"] = sp.run(X, stance="mean", leg=L, quiet=True)
    if which == "after": r["pelvis, plug counted as white"] = sp.run({**X, "stand_plug": W(St["stand_plug"], "")}, stance="mean", leg=L, quiet=True)
    return {k: dict(mean={a: v["mean"][a] for a in ("sil", "colour")}, back={a: v["views"]["back"][a] for a in ("sil", "colour")} if "back" in v["views"] else {k2: [q["sil"], q["colour"]] for k2, q in v["views"].items()}, views={k2: [q["sil"], q["colour"]] for k2, q in v["views"].items()}) for k, v in r.items()}
if __name__ == "__main__":
    r = run(sys.argv[1]); (S / f"score-{sys.argv[1]}.json").write_text(json.dumps(r, indent=1, default=str)); print(sys.argv[1]); [print("  ", k, v["mean"], v["views"]) for k, v in r.items()]

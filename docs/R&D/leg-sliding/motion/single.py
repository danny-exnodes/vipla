"""Largest angle of every joint on its own, all others straight: runs sim.py in the 8 directions and writes single-joints.json. single_draw.py makes limits.png.

    "$VIPLA_PY" single.py TEMP_FOLDER [--jobs 6] [--only-write]        # about 5-10 minutes; TEMP_FOLDER keeps the raw lists peel_<joint>_<direction>.json"""
import argparse
import json
import pathlib
import time

import sim

HERE = pathlib.Path(__file__).resolve().parent
DIRS = [(j, d) for j in ("knee", "ankle_pitch", "ankle_roll", "hip") for d in sim.JOINTS[j]]
LAYERS = {"b_frame_and_servos": {"frame"}, "c_plus_inner_black_parts": {"frame", "inner"}, "d_complete_with_outer_armour": {"frame", "inner", "outer"}}


def first(rows, key):
    return min((r for r in rows if r[key] is not None), key=lambda r: abs(r[key]), default=None)


def write(tmp, L):
    out = {}
    for j, d in DIRS:
        p, g = json.loads((tmp / f"peel_{j}_{d}.json").read_text()), 1 if d == sim.JOINTS[j][0] else -1
        rows = [dict(a=x["a"], b=x["b"], groups=x["groups"], touch=x["angle"], clear=x["clear_angle"], keep=x["gap_to_keep_mm"], bearing=x["bearing"], place=(x["at_touch"] or {}).get("place"),
                     overlap_5_deg_later_mm3=(x.get("plus_5_deg") or {}).get("volume_mm3")) for x in p["list"]]
        near = [dict(a=q["a"], b=q["b"], groups=[L.group[q["a"]], L.group[q["b"]]], touch=None, clear=q["angle"], keep=L.want(q["a"], q["b"])) for q in p["only_nearer_than_margin"]]
        m, lim = p["mechanism"], {}
        end = dict(angle=180.0 * g, reason="no rods; only the servo travel of the STS3032. Collisions were searched to 130 deg") if j == "hip" else m
        lim["a_mechanism_alone"] = end
        for n, S in LAYERS.items():
            q = [r for r in rows + near if set(r["groups"]) <= S]
            t, c = first(q, "touch"), first(q, "clear")
            lim[n] = dict(touch=t and dict(angle=t["touch"], pair=[t["a"], t["b"]]), clearance_0_3=c and dict(angle=c["clear"], pair=[c["a"], c["b"]], gap_to_keep_mm=round(c["keep"], 3)))
            if t is None:
                lim[n]["note"] = "no contact up to the end of the mechanism" if j != "hip" else "no contact up to 130 deg (only partner: the assumed hip servo case)"
        out[f"{j} {d}"] = dict(joint=j, direction=d, provisional=j == "hip", limits=lim, peel=sorted(rows, key=lambda r: abs(r["touch"])), pairs_that_only_come_closer_than_0_3=[dict(pair=[q["a"], q["b"]], angle=q["clear"]) for q in near])
        print(f"{j} {d}: mechanism {end['angle']}", *(f"| {n[0]} touch {(q['touch'] or {}).get('angle')} {' x '.join((q['touch'] or {}).get('pair', []))}, gap {(q['clearance_0_3'] or {}).get('angle')} {' x '.join((q['clearance_0_3'] or {}).get('pair', []))}" for n, q in lim.items() if n[0] != "a"), sep="\n    ")
    P = sorted(L.body)
    fits = [dict(pair=[a, b], gap_mm=round(q[1], 3)) for i, a in enumerate(P) for b in P[i + 1:] if L.body[a] != L.body[b] and (q := L.base(a, b))[1] < L.margin + sim.FIT - 1e-9]
    doc = dict(what="Largest angle of every single joint, all other joints straight. Left leg, geometry build/out after the redesign of knee frame and ankle drive. Computer model only.",
               geometry_newest_file=time.strftime("%Y-%m-%d %H:%M", time.localtime(max(f.stat().st_mtime for f in (L.folder / "stl").iterdir()))),
               signs="degrees from the straight pose; knee + flex, ankle_pitch + toe up, ankle_roll + outward (sole faces outward), hip + forward",
               method=dict(tool="motion/sim.py", touch="overlap grew by more than 0.000001 mm3 over the straight pose", clearance_0_3="first angle at which a pair has less than 0.3 mm, or has lost more than 0.01 mm of a designed gap below that; gap_to_keep_mm gives the value used. Bearings (closer than 0.06 mm) are tested for contact only",
                           groups="frame = bones, servos, pins, screws, rods; inner = black, bead, gunmetal, light covers; outer = white, gold, carbon shells"),
               pairs_closer_than_0_32_at_0_deg=fits, directions=out, cut_tests="the trial cuts in before-2026-12-23/single-joints.json belong to the old frame and were not repeated",
               hip="PROVISIONAL: no pelvis; the only partner is a plain box for the assumed hip servo")
    (HERE / "single-joints.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("temp", type=pathlib.Path)
    a.add_argument("--jobs", type=int, default=6)
    a.add_argument("--only-write", action="store_true")
    a = a.parse_args()
    a.temp.mkdir(parents=True, exist_ok=True)
    L = sim.Leg()
    if not a.only_write:
        for j, d in DIRS:
            t = time.time()
            (a.temp / f"peel_{j}_{d}.json").write_text(json.dumps(L.peel(j, d, through_frame=True, jobs=a.jobs), indent=1))
            print(j, d, round(time.time() - t), "s", flush=True)
        for d in sim.JOINTS["knee"]:                         # input of combined.py
            (a.temp / f"peel_{'flex' if d == 'flex' else 'ext'}.json").write_text(json.dumps(L.peel("knee", d, parts="frame", through_frame=True, jobs=a.jobs), indent=1))
        L.close()
    write(a.temp, L)

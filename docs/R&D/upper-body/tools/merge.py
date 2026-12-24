"""Join module folders to one robot that wb.py can check.

    "$VIPLA_PY" "docs/R&D/upper-body/tools/merge.py" <out folder> <module folder> [<module folder> ...] [--no-legs]

docs/R&D/lower-body/out comes first unless --no-legs is given; the others follow in the order they are written, which is also the order in which they are plugged on.
A folder without manifest.json is left out and named. The format is in README.md. The out folder is made new; an existing one is replaced only if merge.py made it (merge.json lies in it)."""
import argparse
import hashlib
import json
import pathlib
import shutil
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wb.kin import Mechanism, carried, single  # noqa: E402

LEGS = HERE.parents[1] / "lower-body/out"
TAKES = {"waist_horn": "abdomen"}                            # the horn lies in the lower body, but turns with what is put on it
NEAR = 0.01                                                  # mm; two modules must agree so well about a joint they both name


def read(folder, name):
    f = folder / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def renamed(d, new):
    """The same JSON with every text (names of entries too) that is exactly an old name changed to the new one."""
    if isinstance(d, dict):
        return {new.get(k, k): renamed(v, new) for k, v in d.items()}
    return [renamed(v, new) for v in d] if isinstance(d, list) else new.get(d, d) if isinstance(d, str) else d


def without(kin, order, gone):
    """Take the stand-in parts out of the bodies and the steps."""
    keep = lambda names: [n for n in names if n.removeprefix("R_") not in gone]
    for b in kin.get("bodies", {}).values():
        b["parts"] = keep(b.get("parts", []))
    steps = []
    for s in order.get("order", []):
        s = {**s, "parts": keep(s["parts"]), **({"against": keep(s["against"])} if "against" in s else {})}
        steps += [s] if s["parts"] else []
    return {**order, "order": steps} if order else order


def motion(kin, b):
    """What moves body b in this file: a joint, a body that carries it, or None"""
    return next((n for n, j in kin.get("joints", {}).items() if j["child"] == b), None) or carried(kin).get(b)


def join_kinematics(kin, new, module, log):
    """Add the kinematics of one module to kin. The names of bodies and joints are common to all modules: the same name is the same thing."""
    for n, j in new.get("joints", {}).items():
        old = kin["joints"].get(n)
        if old:
            far = max(np.abs(np.subtract(old["point"], j["point"])).max(), 100 * np.abs(np.subtract(old["axis"], j["axis"])).max())
            if far > NEAR or (old["parent"], old["child"]) != (j["parent"], j["child"]):
                raise SystemExit(f"{module}: joint {n} is {j['parent']} -> {j['child']} at {j['point']} about {j['axis']}, but an earlier module has {old['parent']} -> {old['child']} at {old['point']} about {old['axis']}")
        kin["joints"][n] = {**j, **(old or {})}
    for n, v in new.get("limits_deg", {}).items():
        old = kin["limits_deg"].get(n)
        if isinstance(old, dict) and isinstance(v, dict) and old["range"] != v["range"]:
            r = [max(old["range"][0], v["range"][0]), min(old["range"][1], v["range"][1])]
            log.append(f"{module}: limits of {n} are {v['range']}, an earlier module has {old['range']}; the common part {r} is used")
            v = {**v, **old, "range": r}
        elif old:
            v = {**v, **old} if isinstance(v, dict) else old
        kin["limits_deg"][n] = v
    for b, v in new.get("bodies", {}).items():
        old = kin["bodies"].setdefault(b, {**v, "parts": []})
        old["parts"] = old["parts"] + [p for p in v["parts"] if p not in old["parts"]]
    for key in ("carried", "rods", "sliders", "frames"):
        for n, v in (new.get(key) or {}).items():
            if n != "note" and kin.setdefault(key, {}).setdefault(n, v) != v:
                raise SystemExit(f"{module}: {key} has {n} already, with other values")
    for key in ("least_angle", "avoid"):
        kin[key] = kin.get(key, []) + [t for t in new.get(key, []) if t not in kin.get(key, [])]
    for key in set(new) - set(kin):
        kin[key] = new[key]


def join_order(order, new, parts, module, plug, log):
    """Add the steps of one module. It is built on its own bench and put on as one piece: the step with "plug_in": true, or one that is added here. Until then the rest of the robot is not in its way."""
    steps, off = new.get("order", []), set(new.get("parts_not_placed", []))
    placed = {n for s in steps for n in s["parts"]}
    own = [n for n in parts if n not in off]
    at = next((s for s in steps if s.get("plug_in")), None)
    if at is None:
        at = {"step": f"{module} put on as one piece", "parts": own, **{k: v for k, v in (plug or {}).items() if k != "parts"}}
        steps = [*steps, at]
    else:
        at["parts"] = at["parts"] + [n for n in own if n not in placed]                  # its base part has no step of its own
    if not at.get("way_out_world") and not at.get("path"):
        log.append(f"{module}: no way is given for putting it on (plug_in), so that step cannot be tested")
    if not placed:
        log.append(f"{module}: no build order; its own steps are not tested")
    order["order"] += [{**s, "group": f"{module}: {s.get('group', '')}".rstrip(": ")} for s in steps]
    order["parts_not_placed"] = order.get("parts_not_placed", []) + sorted(off)


def merge(out, folders):
    """-> list of remarks. Raises SystemExit if two modules contradict each other."""
    log, parts, kin, order, static = [], {}, {"joints": {}, "limits_deg": {}, "bodies": {}}, {"limit_mm3": 0.05, "order": []}, {"press_fits": [], "overlaps": []}
    press, middle, sides, files, used, shas, takes = [], set(), False, {}, [], {}, dict(TAKES)
    for i, folder in enumerate(folders):
        man, k, o, c = (read(folder, n + ".json") for n in ("manifest", "kinematics", "build-order", "check"))
        module = folder.parent.name if folder.name == "out" else folder.name
        if not man.get("parts"):
            log.append(f"{folder}: no manifest.json with parts, left out")
            continue
        if not k:
            log.append(f"{module}: no kinematics.json; all its parts are taken as fixed to the pelvis")
            k = {"bodies": {"pelvis": {"parts": [p["name"] for p in man["parts"]]}}}
        gone = {p["name"] for p in man["parts"] if p.get("stub")}
        o = without(k, o, gone)
        rows = [p for p in man["parts"] if p["name"] not in gone]
        sha = {p["name"]: hashlib.sha256((folder / "stl" / p["file"]).read_bytes()).hexdigest() for p in rows if (folder / "stl" / p["file"]).exists()}
        if lost := [p["name"] for p in rows if p["name"] not in sha]:
            log.append(f"{module}: STL file missing, parts left out: {', '.join(lost)}")
            o, rows = without(k, o, set(lost)), [p for p in rows if p["name"] in sha]

        same = {n for n in sha if shas.get(n) == sha[n]}
        moved = {b for b in k.get("bodies", {}) if b in kin["bodies"] and motion(k, b) and motion(k, b) != motion(kin, b) and motion(kin, b)}
        new = {n: f"{module}_{n}" for n in [*(n for n in sha if n in parts and n not in same), *moved]}
        if new:
            log.append(f"{module}: these names were taken, renamed: " + ", ".join(f"{a} -> {b}" for a, b in new.items()))
            rows, k, o, c, man = (renamed(x, new) for x in (rows, k, o, c, man))
        J = k.get("joints", {})
        if right := [n for n, j in J.items() if j["point"][0] > 1e-6 and n not in single(k)[0] and n in k.get("limits_deg", {})]:
            raise SystemExit(f"{module}: joints {', '.join(right)} lie at x > 0. The files hold the LEFT side (x < 0), the right one is made as its mirror image")

        for p in rows:
            if p["name"] in parts:
                log.append(f"{module}: {p['name']} is the same part as in an earlier module, kept once")
                continue
            parts[p["name"]] = {**p, "file": p["name"] + ".stl"}
            files[p["name"] + ".stl"] = folder / "stl" / p["file"]
        shas.update({new.get(n, n): s for n, s in sha.items()})
        takes.update(k.pop("takes", {}))
        sides |= "sides" in k
        listed = (k.pop("sides", None) or {}).get("middle")
        middle |= set(listed) - gone if listed is not None else {p["name"] for p in rows if int(p.get("copies", 1)) == 1}
        press += [r for r in man.get("press_fits", []) if not {n.removeprefix("R_") for n in r[:2]} & gone]
        for key in static if isinstance(c.get("static"), dict) else ():
            static[key] += [r for r in c["static"].get(key, []) if not {n.removeprefix("R_") for n in r[:2]} & gone]
        if i == 0 and folder == LEGS:
            kin, order = {"least_angle": [], **k}, o
        else:
            join_kinematics(kin, k, module, log)
            join_order(order, o, [p["name"] for p in rows if p["name"] not in same], module, o.get("plug_in") or man.get("plug_in"), log)
        used.append(dict(module=module, folder=str(folder), parts=len(rows)))

    for part, body in takes.items():
        if part in parts and kin["bodies"].get(body, {}).get("parts"):
            for b in kin["bodies"].values():
                b["parts"] = [n for n in b["parts"] if n != part]
            kin["bodies"][body]["parts"].append(part)
            log.append(f"{part} now moves with {body}")
    if sides:
        kin["sides"] = {"middle": sorted(middle & set(parts)), "note": "all others exist twice; right side: mirror x -> -x"}
    Mechanism(kin)                                           # raises if the joints do not fit together
    if out.exists():
        if not (out / "merge.json").exists():
            raise SystemExit(f"{out} exists and was not made by merge.py")
        shutil.rmtree(out)
    (out / "stl").mkdir(parents=True)
    for n, f in files.items():
        shutil.copyfile(f, out / "stl" / n)
    manifest = {"frame": "world mm, left side; the right side is its mirror image", "parts": list(parts.values()), "press_fits": press}
    for name, d in (("manifest", manifest), ("kinematics", kin), ("build-order", order), ("check", {"static": static}), ("merge", {"modules": used, "remarks": log})):
        (out / f"{name}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    return log


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("folders", type=pathlib.Path, nargs="*")
    ap.add_argument("--no-legs", action="store_true")
    a = ap.parse_args()
    try:
        remarks = merge(a.out.resolve(), ([] if a.no_legs else [LEGS]) + [f.resolve() for f in a.folders])
    except ValueError as e:
        sys.exit(f"the modules do not fit together: {e}")
    print("\n".join(["  " + t for t in remarks] + [f"written: {a.out}"]))

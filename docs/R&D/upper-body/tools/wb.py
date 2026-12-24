"""Command line of the workbench, copy for the upper body (what is different: tools/README.md).

    source env/activate.sh
    "$VIPLA_PY" "docs/R&D/upper-body/tools/wb.py" check <module folder> [--full] [--json file] [--jobs 3]
    "$VIPLA_PY" "docs/R&D/upper-body/tools/wb.py" least <module folder> [--joint shoulder_roll] [--against shoulder_pitch] [--step 10] [--jobs 3]

Exit code 0: no problems. 1: problems. 2: the check could not be done, no verdict."""
import argparse
import json
import pathlib
import sys
import time


def show(r):
    print(f"{r['root']}: {r['parts']} parts, {r['solids']} solids, level {r['level']}")
    if "motion" in r:
        print(f"motion: {r['motion']['poses']} poses, {r['motion']['forbidden_poses']} forbidden ones left out")
    print(f"pairs: {r['pairs']['tested']} calculated, {r['pairs']['remembered']} remembered; seconds: " + ", ".join(f"{k} {v}" for k, v in r["times"].items()))
    for title, rows in (("overlaps at rest", [f"{c['a']} x {c['b']} {c['mm3']} mm3, {c['state']}" for c in r["static"]]),
                        ("touching at rest between bodies that move (motion counts only what is added)", r["touching_at_rest"]),
                        ("other gaps under 0.3 mm at rest between bodies that move (bearings belong here)", [f"{c['a']} x {c['b']} {c['gap_mm']} mm" for c in r["gaps"] if c["gap_mm"] > 0]),
                        ("hooks that bend in motion, declared in kinematics.json (any contact of that pair in that range counts as the hook)",
                         [f"{' x '.join(b['parts'])}: up to {b['most_mm3']} mm3 between 0 and {b['until_deg']} deg of {b['joint']}, strain {b['strain_percent']} % as declared" for b in r.get("motion", {}).get("hook_bends", [])]),
                        ("round seats: overlap thinner than 0.01 mm from circles drawn with corners, not a contact", [f"{c['a']} x {c['b']} {c['mm3']} mm3" for c in r.get("motion", {}).get("round_seats", [])]),
                        ("snags on the way in, on record in the build order", r["order"]["snags"]),
                        ("hooks that bend during assembly", [f"step {b['step'] + 1} '{b['name']}' {b['mm3']} mm3, strain {b['strain_percent']} % as declared" for b in r["order"]["hook_bends"]]),
                        ("servo load, largest of the poses tried", [f"{s}: {t['servo_kgcm']} kg cm of {t['rated']} at {t['q'] or 'rest'}" for s, t in r["load"]["servos"].items()]),
                        ("holds (stopped by shape)", r["escape"]["holds"]),
                        ("remarks on these", r["escape"]["remarks"]),
                        ("NO POSITIVE CATCH (does not hold by shape, only by friction)", r["escape"]["no_positive_catch"]),
                        ("NOT TESTED", r["not_tested"]), ("PROBLEMS", r["problems"])):
        print(f"{title}: {len(rows)}")
        for x in rows:
            print("  ", x)
    print(("OK" if r["ok"] else "NOT OK") + f" (computer estimate, {r['note']})")


def least(a):
    """Table 'least_angle' measured on the solids, see checks.least_table"""
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    with Engine(Model.load(a.folder), a.jobs) as engine:
        rows = checks.least_table(engine, a.joint, a.against, a.step)
    for v, low, high, hits in rows:
        print(f"{a.against} {v:g}: {a.joint} " + ("never free" if low is None else f"free from {low:g} to {high:g}") + "".join(f"; at {r:g}: {', '.join(h[:3])}" for r, h in hits.items()))
    print(json.dumps({"least_angle": [{"joint": a.joint, "against": a.against, "at": [r[0] for r in rows], "least": [r[1] for r in rows]}]}))
    return 1 if any(r[1] is None for r in rows) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wb.py")
    sub = ap.add_subparsers(dest="do", required=True)
    c = sub.add_parser("check", help="test a module folder")
    c.add_argument("folder", type=pathlib.Path)
    c.add_argument("--full", action="store_true")
    c.add_argument("--json", type=pathlib.Path)
    c.add_argument("--jobs", type=int, default=3)
    v = sub.add_parser("least", help="measure the table least_angle")
    v.add_argument("folder", type=pathlib.Path)
    v.add_argument("--joint", default="shoulder_roll")
    v.add_argument("--against", default="shoulder_pitch")
    v.add_argument("--step", type=float, default=10)
    v.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args(argv)
    if a.do == "least":
        return least(a)
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    if a.json and a.json.resolve().is_relative_to(a.folder.resolve()):
        ap.error("--json must not point into the module folder, it is only read")
    t = time.perf_counter()
    try:
        model = Model.load(a.folder)
    except (OSError, KeyError, ValueError) as e:
        print(f"cannot read {a.folder}: {e!r}", file=sys.stderr)
        return 2
    load = round(time.perf_counter() - t, 2)
    try:
        with Engine(model, a.jobs) as engine:
            r = checks.report(engine, "full" if a.full else "quick")
    except Exception as e:                                   # a stack trace would end with exit code 1, which means 'problems found'
        print(f"check not finished, no verdict on {a.folder}: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    r["times"] = {"load": load, **r["times"], "total": round(time.perf_counter() - t, 2)}
    show(r)
    if a.json:
        a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

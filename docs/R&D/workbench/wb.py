"""Command line of the workbench.

    source env/activate.sh
    "$VIPLA_PY" "docs/R&D/workbench/wb.py" check <module folder> [--full] [--json file] [--jobs 12]
    "$VIPLA_PY" "docs/R&D/workbench/wb.py" least <module folder> [--joint shoulder_roll] [--against shoulder_pitch] [--step 10]        measures the table least_angle
    "$VIPLA_PY" "docs/R&D/workbench/wb.py" serve <module folder> [--port 8777] [--jobs 6]
    "$VIPLA_PY" "docs/R&D/workbench/wb.py" notes [--open]        what was pinned to the parts on the page

Exit code 0: no problems. 1: problems. 2: the check could not be done, no verdict."""
import argparse
import json
import pathlib
import sys
import time


def reason(e):
    """An error in a sentence: of a missing key Python only gives the name"""
    return f"the key {e} is missing in a file of the module" if isinstance(e, KeyError) else f"{type(e).__name__}: {e}"


def show(r):
    print(f"{r['root']}: {r['parts']} parts, {r['solids']} solids, level {r['level']}")
    if "motion" in r:
        print(f"motion: {r['motion']['poses']} poses, {r['motion']['forbidden_poses']} forbidden by the module's own rules left out or moved to their border; roll rule of the hips: {r['roll_rule'] or 'none'}")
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
    print(("OK" if r["ok"] else "NOT OK") + (f", but {r['but']}" if r["but"] else "") + f" (computer estimate, {r['note']})")


def tidy(cache):
    """The page makes room in the cache before each build. Without this, somebody who only checks from the command line would let it grow without end."""
    from wb import api_params
    try:
        if not api_params.make_room(0, cache=cache):
            print(f"note: {cache} holds {api_params.size(cache) >> 20} MB, more than the {api_params.LIMIT >> 20} MB it should, and nothing in it can go by itself. Saved versions can be deleted on the page", file=sys.stderr)
    except OSError as e:
        print(f"note: no room could be made in {cache}: {e}", file=sys.stderr)


def serve(a):
    from wb import server
    try:
        s = server.make(a.folder, a.port, a.jobs)
    except OSError as e:
        print(f"cannot open {a.folder} on port {a.port}: {e}", file=sys.stderr)
        return 2
    except server.UNREADABLE as e:
        print(f"cannot read {a.folder}: {reason(e)}", file=sys.stderr)
        return 2
    print(f"http://127.0.0.1:{s.server_port}/  {a.folder}  (Ctrl+C to stop)", flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()
        s.app.engine.close()
    return 0


def least(a):
    """Table 'least_angle' measured on the solids, see checks.least_table"""
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    if not a.step >= 1:                                      # also nan
        print("--step must be at least 1 degree", file=sys.stderr)
        return 2
    try:
        with Engine(Model.load(a.folder), a.jobs) as engine:
            if not engine.mech:
                raise ValueError("there is no kinematics.json, so no joint can be measured")
            rows = checks.least_table(engine, a.joint, a.against, a.step)
    except Exception as e:                                   # as in main(): a stack trace would end with exit code 1
        print(f"cannot measure {a.folder}: {reason(e)}", file=sys.stderr)
        return 2
    for v, low, high, hits in rows:
        print(f"{a.against} {v:g}: {a.joint} " + ("never free" if low is None else f"free from {low:g} to {high:g}") + "".join(f"; at {r:g}: {', '.join(h[:3])}" for r, h in hits.items()))
    print(json.dumps({"least_angle": [{"joint": a.joint, "against": a.against, "at": [r[0] for r in rows], "least": [r[1] for r in rows]}]}))
    return 1 if any(r[1] is None for r in rows) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wb.py")
    sub = ap.add_subparsers(dest="do", required=True)
    v = sub.add_parser("serve", help="open the page for a module folder")
    v.add_argument("folder", type=pathlib.Path)
    v.add_argument("--port", type=int, default=8777)
    v.add_argument("--jobs", type=int, default=6)
    c = sub.add_parser("check", help="test a module folder")
    c.add_argument("folder", type=pathlib.Path)
    c.add_argument("--full", action="store_true")
    c.add_argument("--json", type=pathlib.Path)
    c.add_argument("--jobs", type=int, default=12)
    u = sub.add_parser("least", help="measure the table least_angle")
    u.add_argument("folder", type=pathlib.Path)
    u.add_argument("--joint", default="shoulder_roll")
    u.add_argument("--against", default="shoulder_pitch")
    u.add_argument("--step", type=float, default=10)
    u.add_argument("--jobs", type=int, default=5)
    n = sub.add_parser("notes", help="print the notes pinned on the page")
    n.add_argument("--open", action="store_true", help="only those not done yet")
    a = ap.parse_args(argv)
    if a.do == "serve":
        return serve(a)
    if a.do == "least":
        return least(a)
    if a.do == "notes":
        from wb import api_notes
        return api_notes.show(a.open)
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    if a.json and a.json.resolve().is_relative_to(a.folder.resolve()):
        ap.error("--json must not point into the module folder, it is only read")
    if a.json and (not a.json.resolve().parent.is_dir() or a.json.is_dir()):
        ap.error(f"--json {a.json}: there is no such folder, or it is a folder itself")
    t = time.perf_counter()
    try:
        model = Model.load(a.folder)
    except Exception as e:
        print(f"cannot read {a.folder}: {reason(e)}", file=sys.stderr)
        return 2
    opened = round(time.perf_counter() - t, 2)
    try:
        with Engine(model, a.jobs) as engine:
            r = checks.report(engine, "full" if a.full else "quick")
    except Exception as e:                                   # a stack trace would end with exit code 1, which means 'problems found'
        print(f"check not finished, no verdict on {a.folder}: {reason(e)}", file=sys.stderr)
        return 2
    r["times"] = {"open": opened, **r["times"], "total": round(time.perf_counter() - t, 2)}
    show(r)
    tidy(model.cache)
    if a.json:
        try:
            a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            print(f"the check is done, but the report could not be written: {e}", file=sys.stderr)
            return 2
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

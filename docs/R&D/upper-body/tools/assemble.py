"""Join the frozen frame of a module with its finished armour pieces. The piece format is in README.md, "Pieces".

    "$VIPLA_PY" assemble.py <module folder> --freeze-frame [--from <folder>]      once, when the frame is finished: <module>/out -> <module>/frame
    "$VIPLA_PY" assemble.py <module folder>                                      frame + every piece with "finished": true -> <module>/out
    "$VIPLA_PY" assemble.py <module folder> --pieces a,b --to <folder>           frame + these pieces, finished or not, into a folder of your own (to check your piece)

Paint (more than one colour on a part): "paint": {area: [colour, ref]} in the entry of a part, the number of the area of every triangle in the attribute bytes of its STL, 0 = the first area.
On a frame part: "paint": {"file.stl": [colour, ref]} in the entry of frame_edits, for files named there in add or subtract: the faces these files leave on the part get this colour. view.py and score.py show it.

Exit code 0: all wanted pieces are in. 1: a piece was refused, the others are in. 2: nothing written."""
import argparse
import contextlib
import hashlib
import json
import os
import pathlib
import shutil
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from wb.kin import single  # noqa: E402
from wb.model import load_solid  # noqa: E402
from wb.order import sound  # noqa: E402
from wb.pairs import low_priority  # noqa: E402

FILES = ("manifest.json", "kinematics.json", "build-order.json")
CONTRACT = pathlib.Path(__file__).resolve().parents[1] / "contract/contract.json"
PREFIX = {"torso": "t_", "arm": "a_", "head": "h_"}
SLIVER = 0.05                                                # mm3; a loose crumb up to this size is dropped after cutting
_STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


class Refused(Exception):
    pass


def need(ok, text):
    if not ok:
        raise Refused(text)


def read(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def put(f, data):
    """Write beside it, then rename: a reader never sees half a file."""
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f"{f.name}.{os.getpid()}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, f)


def text(d):
    return json.dumps(d, indent=1, ensure_ascii=False).encode()


def shas(folder):
    """{file: SHA-256} of what this tool writes: the three lists and stl/"""
    return {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in [*(folder / n for n in FILES), *(folder / "stl").glob("*.stl")] if f.exists()}


@contextlib.contextmanager
def lock(folder):
    """One assembly of a module at a time"""
    f, end = folder / ".assemble.lock", time.time() + 120
    while True:
        try:
            os.close(os.open(f, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - f.stat().st_mtime > 600:    # left behind by a run that was stopped
                    f.unlink()
            if time.time() > end:
                raise SystemExit(f"{f} is held by another run; delete it if no assemble.py is running") from None
            time.sleep(0.5)
    try:
        yield
    finally:
        f.unlink(missing_ok=True)


def rules(kin):
    """Put the poses the contract forbids into kin, as far as its joints are in this module: rows of 'least_angle' the builder did not write himself, and the boxes 'avoid' instead of checker_stopgap. -> what changed"""
    C, own, pair = read(CONTRACT), set(kin.get("limits_deg", {})), lambda r: (r["joint"], r["against"])
    gap, had = C.get("checker_stopgap", {}).get("least_angle"), kin.get("least_angle", [])
    rows = [r for r in had if r != gap]
    more = [r for r in C.get("least_angle", []) if r["joint"] in own and pair(r) not in map(pair, rows)]
    boxes = [a for a in C.get("avoid", []) if set(a["pose"]) <= own and a not in kin.get("avoid", [])]
    kin.update(least_angle=rows + more, avoid=kin.get("avoid", []) + boxes)
    return ["checker_stopgap taken out"] * (len(rows) < len(had)) + [f"least {r['joint']} by {r['against']}" for r in more] + [f"{len(boxes)} boxes 'avoid'"] * bool(boxes)


def freeze(module, source):
    """<module>/out (or source) -> <module>/frame. An older frame is kept as frame-old-<n>."""
    source, to = source or module / "out", module / "frame"
    if (source / "assemble.json").exists():
        raise SystemExit(f"{source} was made by assemble.py, it is not a bare frame. Build the frame in another folder and give it with --from")
    man = read(source / "manifest.json")
    if lost := [n for n in FILES if not (source / n).exists()] + [f"stl/{p['file']}" for p in man.get("parts", []) if not (source / "stl" / p["file"]).exists()]:
        raise SystemExit(f"{source} is no finished frame, missing: {', '.join(lost)}")
    if to.exists():
        old = next(p for i in range(1, 1000) if not (p := module / f"frame-old-{i}").exists())
        to.rename(old)
        print(f"  the frame before this one is kept as {old.name}")
    tmp = module / f"frame.{os.getpid()}.tmp"
    shutil.copytree(source, tmp)                             # notes for the armour builders too, such as bosses.json
    put(tmp / "source.json", text(shas(source)))             # <module>/out as it was: assemble() may replace exactly this
    kin = read(tmp / "kinematics.json")
    if added := rules(kin):
        put(tmp / "kinematics.json", text(kin))
        print(f"  kinematics.json, taken from the contract: {'; '.join(added)}")
    tmp.rename(to)
    print(f"frozen: {to}, {len(man['parts'])} parts")


# ------------------------------------------------------------------ one piece
def solid(f):
    need(f.is_file(), f"file {f.name} is missing")
    _, m, problem = load_solid(f)
    need(m is not None and not problem, f"{f.name}: {problem}")
    return m


def check(p, folder, frame, others, taken):
    """Everything about one piece that can be wrong by name. others: {part: piece} of all other pieces; taken: names of the parts that are joined now. -> texts to print"""
    kin, rows, notes = frame["kinematics"], p.get("parts", []), []
    names = [r.get("name") for r in rows]
    need(all(names) and (names or p.get("frame_edits")), "no parts, or a part without a name")
    known = {*frame["rows"], *names}
    for r in rows:
        n = r["name"]
        need(n not in frame["rows"] and n not in taken and names.count(n) == 1, f"the name {n} is taken")
        need(r.get("body") in kin["bodies"], f"part {n}: body {r.get('body')} is not in the kinematics.json of the frame ({', '.join(kin['bodies'])})")
        need(r.get("what") and r.get("kind") and r.get("colour"), f"part {n}: what, kind and colour are needed")
        solid(folder / r.get("file", f"{n}.stl"))
        if "paint" in r:                                     # {area: [colour, ref]}; the number of the area is in the attribute bytes of the STL, 0 = the first
            top = int(np.frombuffer((folder / r.get("file", f"{n}.stl")).read_bytes(), _STL, offset=84)["a"].max())
            need(top < len(r["paint"]), f"part {n}: the STL has paint area {top}, 'paint' names only {len(r['paint'])}")
        if not n.startswith(frame["prefix"]):
            notes.append(f"part {n} does not start with {frame['prefix']}")
    for e in p.get("frame_edits", []):
        n = e.get("part")
        need(n in frame["rows"], f"frame_edits names {n}, which is no part of the frame")
        need(not frame["rows"][n].get("what", "").startswith(("Feetech", "steel", "aluminium")), f"frame_edits: {n} is a bought or metal part")
        need(e.get("add") or e.get("subtract"), f"frame_edits of {n}: neither add nor subtract")
        need(set(e.get("paint", {})) <= {*e.get("add", []), *e.get("subtract", [])}, f"frame_edits of {n}: paint names a file that is neither in add nor in subtract")
        need(not (e.get("paint") and frame["rows"][n].get("paint")), f"frame_edits: {n} is painted in the frame already")
    for r in p.get("press_fits", []):
        need(len(r) >= 2 and set(r[:2]) <= known, f"press_fits names a part that is not there: {r[:2]}")
    steps = p.get("steps", [])
    faults = sound({"order": steps})[1]
    need(not faults, "; ".join(faults))
    for s in steps:
        need(set(s["parts"]) <= set(names), f"step '{s['step']}' moves parts of others: {sorted(set(s['parts']) - set(names))}")
        need(s.get("way_out_world") or s.get("path"), f"step '{s['step']}' has no way_out_world or path")
        need(s.get("goes_with") is None or s["goes_with"] in frame["rows"], f"step '{s['step']}': goes_with names {s.get('goes_with')}, which is no part of the frame")
        for n in [*s.get("after", []), *s.get("before", []), *s.get("against", [])]:
            need(n in known or n in others or n in others.values(), f"step '{s['step']}' names {n}, which is no part and no piece")
    lost = set(names) - {n for s in steps for n in s["parts"]}
    need(not lost, f"no step puts these parts on: {', '.join(sorted(lost))}")
    return notes


def bodies(m):
    return sum(b.volume() > SLIVER for b in m.decompose())


def cut(name, original, edits):
    """The frame part with all additions, then all cuts. edits: [(piece, folder, entry)] -> (solid, [row], {id of a painted tool: (area, [colour, ref])})
    'paint' of an entry, {file: [colour, ref]}: the faces these files leave on the part are painted; files with equal colour and ref make one area, named after the first."""
    adds, cuts, rows, areas = [], [], [], {}
    for piece, folder, e in edits:
        for key, todo in (("add", adds), ("subtract", cuts)):
            for f in e.get(key, []):
                m = solid(folder / f)
                if f in e.get("paint", {}):
                    m = m.as_original()
                    areas[m.original_id()] = next(pathlib.Path(g).stem for g in e["paint"] if e["paint"][g] == e["paint"][f]), e["paint"][f]
                todo.append(m)
                rows.append(dict(part=name, piece=piece, file=f, how=key, mm3=round((m - original).volume() if key == "add" else (m ^ original).volume(), 3)))
    out = original
    for m in adds:
        out = out + m
    for r, m in zip([r for r in rows if r["how"] == "subtract"], cuts):
        r["mm3"] = round((out ^ m).volume(), 3)
        out = out - m
    return out, rows, areas


def edit(name, f, edits):
    """-> (solid, rows, painted areas). Raises Refused with the piece it blames."""
    try:
        original = solid(f)
    except Refused as e:
        raise SystemExit(f"frame part {name}: {e}") from None
    for x in edits:                                          # each piece alone first, to know whose fault it is
        try:
            out, rows, _ = cut(name, original, [x])
            for r in rows:
                need(r["mm3"] > 1e-3, f"{r['file']} {'adds nothing to' if r['how'] == 'add' else 'does not meet'} {name}")
            need(bodies(out) <= bodies(original), f"{name} falls into {bodies(out)} bodies (a boss that does not touch it, or a cut right through)")
        except Refused as e:
            raise Refused(x[0], str(e)) from None
    out, rows, areas = cut(name, original, edits)
    for b in out.decompose():
        if 0 < b.volume() <= SLIVER:
            out = out - b
    if bodies(out) > bodies(original):
        raise Refused(edits[-1][0], f"{name} falls apart with the cuts of all pieces together: {', '.join(x[0] for x in edits)}")
    return out, rows, areas


def stl(m, tmp, number=None):
    """Bytes of a binary STL that can be read back as a closed solid. number: {id of a painted tool: number of its area}, goes into the attribute bytes"""
    for tol in (0, 0.001, 0.004):
        q = (m.simplify(tol) if tol else m).to_mesh()
        V, T = np.asarray(q.vert_properties, np.float32)[:, :3], np.asarray(q.tri_verts)
        a = np.zeros(len(T), _STL)
        a["v"] = V[T]
        for i, k in enumerate(q.run_original_id):
            a["a"][q.run_index[i] // 3:q.run_index[i + 1] // 3] = (number or {}).get(int(k), 0)
        n = np.cross(a["v"][:, 1] - a["v"][:, 0], a["v"][:, 2] - a["v"][:, 0])
        a["n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        put(tmp, b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes())
        _, back, problem = load_solid(tmp)
        if back is not None and not problem and abs(back.volume() - m.volume()) < 0.01 + 1e-4 * m.volume():
            data = tmp.read_bytes()
            tmp.unlink()
            return data
    raise Refused(None, f"{tmp.stem}: the cut part cannot be saved as a closed STL ({problem})")


# ------------------------------------------------------------------ build order
def order(steps, pieces, log):
    """Steps of the frame, then those of the pieces, each list in its own order; 'after' and 'before' name parts (the step that mounts them) or whole pieces.
    What does not wait for a step after the plug-in is done on the bench, before the module is put on, and moves with it."""
    S = [dict(s, _piece="") for s in steps] + [dict(s, _piece=n) for n, p in pieces.items() for s in p.get("steps", [])]
    first, wait = {}, {i: set() for i in range(len(S))}
    for i, s in enumerate(S):
        for n in s["parts"]:
            first.setdefault(n, i)
        if i and S[i - 1]["_piece"] == s["_piece"]:
            wait[i].add(i - 1)
    base = {n for n in first if not S[first[n]]["_piece"]}
    find = lambda n: [i for i, s in enumerate(S) if s["_piece"] == n] if n in pieces else [first[n]] if n in first else []
    for i, s in enumerate(S):
        for key in ("after", "before") if s["_piece"] else ():
            for n in s.get(key, []):
                if not (at := find(n)) and n not in base:
                    log.append(f"{s['_piece']}: step '{s['step']}' is to come {key} {n}, which has no step here; not kept")
                for j in at:
                    wait[i if key == "after" else j].add(j if key == "after" else i)
    plug = next((i for i, s in enumerate(S) if s.get("plug_in") and not s["_piece"]), None)
    late, size = set() if plug is None else {plug}, 0
    while size < len(late):
        size = len(late)
        late |= {i for i in wait if wait[i] & late}
    done, open_ = [], []

    def place(i):
        if i in done:
            return
        if i in open_:
            raise SystemExit("after and before form a ring: " + " > ".join(f"'{S[k]['step']}'" for k in [*open_[open_.index(i):], i]))
        open_.append(i)
        for j in sorted(wait[i]):
            place(j)
        open_.pop()
        done.append(i)

    for i in sorted(wait, key=lambda i: (i in late, i)):
        place(i)
    out = []
    for i in done:
        s = dict(S[i])
        if not s["_piece"]:                                  # armour that sits on something that is moved later goes with it
            with_it = [n for k in done[:done.index(i)] if S[k]["_piece"] and (i == plug or S[k].get("goes_with") in s["parts"]) for n in S[k]["parts"]]
            s["parts"] = s["parts"] + [n for n in dict.fromkeys(with_it) if n not in s["parts"]]
        elif "group" not in s:
            s["group"] = f"armour {s['_piece']}"
        out.append({k: v for k, v in s.items() if k not in ("_piece", "after", "before", "goes_with")})
    return out


# ------------------------------------------------------------------ the whole module
def assemble(module, only=None, to=None, force=False):
    """-> (remarks, refused {piece: why})"""
    base, out, log, refused = module / "frame", to or module / "out", [], {}
    if not base.exists():
        raise SystemExit(f"{base} is not there yet. When the frame is finished: assemble.py {module.name} --freeze-frame")
    have, was = shas(out) if out.exists() else {}, read(out / "assemble.json").get("files")
    if have and not force and (strange := [n for n, s in have.items() if (was if was is not None else read(base / "source.json")).get(n) != s]):
        raise SystemExit(f"{out} holds files that assemble.py did not write: {', '.join(strange[:5])}{' ...' if len(strange) > 5 else ''}. If they are a new frame, freeze it first (--freeze-frame); if they are not wanted: --force")
    man, kin, build = (read(base / n) for n in FILES)
    frame = dict(rows={p["name"]: p for p in man["parts"]}, kinematics=kin, prefix=PREFIX.get(module.name, ""))
    found = {}
    for f in sorted((module / "pieces").glob("*/piece.json")):
        try:
            found[f.parent.name] = read(f)
        except ValueError as e:
            refused[f.parent.name] = f"piece.json cannot be read: {e}"
    if only and (lost := [n for n in only if n not in found and n not in refused]):
        raise SystemExit(f"no piece.json for {', '.join(lost)} in {module / 'pieces'}")
    if waiting := [n for n, p in found.items() if not (p.get("finished") or only)]:
        log.append(f"not finished, left out: {', '.join(waiting)}")
    if only:
        refused = {n: w for n, w in refused.items() if n in only}
    use = {n: p for n, p in found.items() if (n in only if only else p.get("finished"))}
    for n, p in use.items():
        others = {r.get("name"): m for m, q in found.items() if m != n for r in q.get("parts", [])} | {f"piece {m}": m for m in found if m != n}
        taken = {r.get("name") for m, q in use.items() if m != n for r in q.get("parts", [])}
        try:
            log += [f"{n}: {t}" for t in check(p, module / "pieces" / n, frame, others, taken)]
        except (Refused, KeyError, TypeError, AttributeError) as e:
            refused[n] = str(e) if isinstance(e, Refused) else f"piece.json is not in the format: {e!r}"

    files, paint, edits, tmp = {}, {}, [], module / f".cut.{os.getpid()}"
    while True:                                              # a piece that spoils a frame part goes, then all cuts are made again without it
        use = {n: p for n, p in use.items() if n not in refused}
        todo, edits = {}, []
        for n, p in use.items():
            for e in p.get("frame_edits", []):
                todo.setdefault(e["part"], []).append((n, module / "pieces" / n, e))
        try:
            for part, x in todo.items():
                m, rows, areas = edit(part, base / "stl" / frame["rows"][part]["file"], x)
                paint[part] = dict(areas.values())           # areas of the same name in two pieces become one
                files[part] = stl(m, tmp / f"{part}.stl", {k: 1 + list(paint[part]).index(n) for k, (n, _) in areas.items()})
                edits += rows
            break
        except Refused as e:
            piece, why = e.args
            refused.update({piece: why} if piece else {x[0]: why for x in todo[part]})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    files = {frame["rows"][n]["file"]: d for n, d in files.items() if n in todo}
    for p in man["parts"]:                                   # area 0 = all of the part that no piece painted
        if p["name"] in todo and paint[p["name"]]:
            p["paint"] = {p["name"]: [p.get("colour", "black"), p.get("ref", "")], **paint[p["name"]]}

    middle = single(kin)[1]
    for n, p in use.items():
        for r in p.get("parts", []):
            row = {k: v for k, v in r.items() if k != "body"} | dict(file=f"{r['name']}.stl", copies=r.get("copies", 1 if r["body"] in middle else 2), module=module.name, piece=n)
            files[row["file"]] = (module / "pieces" / n / r.get("file", row["file"])).read_bytes()
            man["parts"].append(row)
            kin["bodies"][r["body"]].setdefault("parts", []).append(r["name"])
            if row["copies"] == 1 and isinstance(kin.get("sides"), dict) and "middle" in kin["sides"]:
                kin["sides"]["middle"].append(r["name"])
        man["press_fits"] = man.get("press_fits", []) + p.get("press_fits", [])
    build["order"] = order(build.get("order", []), use, log)
    for p in frame["rows"].values():
        files.setdefault(p["file"], (base / "stl" / p["file"]).read_bytes())
    data = {**{f"stl/{n}": d for n, d in files.items()}, **{n: text(d) for n, d in zip(FILES, (man, kin, build))}}
    for n, d in data.items():
        if have.get(n) != hashlib.sha256(d).hexdigest():
            put(out / n, d)
    for n in set(have) - set(data):                          # parts of a piece that is gone; only files this tool wrote come here, or --force
        (out / n).unlink()
    put(out / "assemble.json", text(dict(frame=str(base), pieces=list(use), refused=refused, remarks=log, frame_edits=edits, files={n: hashlib.sha256(d).hexdigest() for n, d in data.items()})))
    return log, refused, edits, use


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("module", type=pathlib.Path)
    ap.add_argument("--freeze-frame", action="store_true")
    ap.add_argument("--from", dest="source", type=pathlib.Path)
    ap.add_argument("--pieces")
    ap.add_argument("--to", type=pathlib.Path)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    module = a.module if a.module.exists() else pathlib.Path(__file__).resolve().parents[1] / a.module      # "arm" is enough
    if not module.is_dir():
        ap.error(f"no folder {a.module}")
    module = module.resolve()
    if bool(a.pieces) != bool(a.to):
        ap.error("--pieces and --to belong together: <module>/out always holds all finished pieces")
    low_priority()
    try:
        with lock(module) if not a.to else contextlib.nullcontext():
            if a.freeze_frame:
                freeze(module, a.source and a.source.resolve())
                sys.exit(0)
            log, refused, edits, use = assemble(module, a.pieces and a.pieces.split(","), a.to and a.to.resolve(), a.force)
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code, file=sys.stderr)
            sys.exit(2)
        raise
    print(*(f"  {t}" for t in log), *(f"  {r['part']}: {r['how']} {r['file']} of {r['piece']}, {r['mm3']} mm3" for r in edits), *(f"  REFUSED {n}: {w}" for n, w in refused.items()), sep="\n", end="\n" if log or edits or refused else "")
    print(f"written: {a.to or module / 'out'}, frame + {len(use)} pieces: {', '.join(use) or 'none'}")
    sys.exit(1 if refused else 0)

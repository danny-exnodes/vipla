"""Notes pinned to a part: GET and POST /api/notes, PATCH /api/notes/<id>, GET /api/notes/<id>/picture.

Kept in notes/<module name>/notes.json with PNG pictures beside it (git-ignored). The versions built from a module share its notes. A note:
  {id, part, solid, point_in_body, text, view, picture, status: "open" | "done", created, version}
solid is part, or R_<part> for the right copy; point_in_body is in mm of the straight pose of its body; picture is a file name or null; version is the built version it was pinned on, null = the module itself.
view: {position, target: 3 numbers, q: {joint: degrees}, hidden: [solid]}, every one may be missing.
The text is kept as written: whoever shows it must show it as text."""
import base64
import binascii
import json
import os
import pathlib
import re
import threading
import time

from .api_params import origin
from .server import ApiError, Reply, finite

FOLDER = pathlib.Path(__file__).resolve().parent.parent / "notes"
GUARD = threading.Lock()                                     # reading, changing and writing the file is one act
TEXT, VIEW = 4000, 60000                                     # characters
STATES = ("open", "done")


def home(app):
    source = origin(app.folder)[0]
    name = source.parent.name if source.name == "out" else source.name
    return FOLDER / (re.sub(r"[^\w.-]", "_", name).strip(".") or "_")


def version(app):
    v = origin(app.folder)[1]
    return v and v.name


def no_number(word):
    raise ValueError(f"{word} is no JSON")


def read(folder):
    f = folder / "notes.json"
    if not f.exists():
        return []
    try:
        d = json.loads(f.read_text(encoding="utf-8"), parse_constant=no_number)
        if not isinstance(d, list) or not all(isinstance(n, dict) and "id" in n for n in d):
            raise ValueError
        return d
    except ValueError:
        raise ApiError(409, f"file ghi chú hỏng, chưa ghi đè gì: {f}") from None


def write(folder, notes):
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / "notes.tmp"
    tmp.write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, folder / "notes.json")


def text_of(v):
    if not isinstance(v, str) or not v.strip():
        raise ApiError(400, "ghi chú chưa có chữ")
    if len(v) > TEXT:
        raise ApiError(400, f"ghi chú dài quá {TEXT} ký tự")
    try:
        v.encode()
    except UnicodeEncodeError:                               # half a surrogate pair
        raise ApiError(400, "ghi chú có ký tự hỏng") from None
    return v.strip()


def point(v):
    return isinstance(v, list) and len(v) == 3 and all(map(finite, v))


def view_of(v):
    """Only what the page and the command can read back."""
    try:
        if len(json.dumps(v, ensure_ascii=False, allow_nan=False).encode()) > VIEW or not all(point(v[k]) for k in ("position", "target") if k in v):
            raise ValueError
        if not isinstance(v.get("q", {}), dict) or not all(map(finite, v.get("q", {}).values())) or not isinstance(v.get("hidden", []), list) or not all(isinstance(n, str) for n in v.get("hidden", [])):
            raise ValueError
    except (ValueError, TypeError, AttributeError):          # ValueError: also NaN and broken letters anywhere in it
        raise ApiError(400, "góc nhìn không hợp lệ") from None
    return v


def picture_of(v):
    """data URL -> PNG bytes, None without one"""
    if v is None:
        return None
    try:
        head, data = v.split(",", 1)
        png = base64.b64decode(data, validate=True)
        if head != "data:image/png;base64" or png[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError
    except (AttributeError, ValueError, binascii.Error):
        raise ApiError(400, "ảnh phải là PNG") from None
    return png


def get_notes(app, req):
    with GUARD:
        return dict(notes=read(home(app)), version=version(app))


def post_note(app, req):
    d, m = req.json(), app.model
    solid = d.get("solid")
    part = solid if solid in m.parts else solid.removeprefix("R_") if isinstance(solid, str) else None
    if part not in m.parts or solid != part and m.parts[part].copies != 2:
        raise ApiError(400, "không có mảnh này trong cụm")
    p = d.get("point_in_body")
    if not point(p):
        raise ApiError(400, "điểm ghim phải là ba số")
    view, text, png, folder = view_of(d.get("view", {})), text_of(d.get("text")), picture_of(d.get("picture")), home(app)
    with GUARD:
        notes = read(folder)
        i = str(max([int(n["id"]) for n in notes], default=0) + 1)
        if png:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{i}.png").write_bytes(png)
        note = dict(id=i, part=part, solid=solid, point_in_body=p, text=text, view=view, picture=f"{i}.png" if png else None, status="open", created=time.strftime("%Y-%m-%d %H:%M"), version=version(app))
        write(folder, [*notes, note])
    return note


def find(notes, i):
    for n in notes:
        if n["id"] == i:
            return n
    raise ApiError(404, "không có ghi chú này")


def patch_note(app, req):
    d, folder = req.json(), home(app)
    if not d or set(d) - {"status", "text"} or d.get("status", "open") not in STATES:
        raise ApiError(400, "chỉ đổi được chữ, hoặc trạng thái open và done")
    if "text" in d:
        d["text"] = text_of(d["text"])
    with GUARD:
        notes = read(folder)
        n = find(notes, req.args["id"])
        n.update(d)
        write(folder, notes)
    return n


def get_picture(app, req):
    folder = home(app)
    with GUARD:
        n = find(read(folder), req.args["id"])
    f = folder / f"{n['id']}.png"
    if not n.get("picture") or not f.is_file():
        raise ApiError(404, "ghi chú này không có ảnh")
    return Reply(f.read_bytes(), "image/png")


ROUTES = [("GET", "/api/notes", get_notes), ("POST", "/api/notes", post_note), ("PATCH", "/api/notes/<id>", patch_note), ("GET", "/api/notes/<id>/picture", get_picture)]


def show(only_open=False):
    """Print the notes of all modules, for a Claude Code session. -> exit code"""
    code, n = 0, 0
    for folder in sorted(f.parent for f in FOLDER.glob("*/notes.json")):
        try:
            rows = [r for r in read(folder) if not (only_open and r["status"] != "open")]
        except ApiError as e:
            print(e)
            code = 2
            continue
        if rows:
            print(f"{folder.name}: {len(rows)} notes")
        for r in rows:
            n += 1
            print(f"  [{r['id']}] {r['status']}  {r['solid']}  at ({', '.join(f'{x:.2f}' for x in r['point_in_body'])}) mm in its body, straight pose  {r['created']}")
            q = r["view"].get("q") if isinstance(r.get("view"), dict) else None
            if q := {k: v for k, v in q.items() if v} if isinstance(q, dict) else None:
                print(f"      seen with joints at {q}")
            if r.get("version"):
                print(f"      pinned on the built version {r['version']}")
            for line in r["text"].splitlines():
                print(f"      | {line}")
            if r["picture"]:
                print(f"      picture: {folder / r['picture']}")
    if not n and not code:
        print("no open notes" if only_open else "no notes")
    return code

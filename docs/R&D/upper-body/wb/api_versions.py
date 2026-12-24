"""Calls of the "Bản lưu" panel: saved versions, import, export.

GET    /api/versions                      {versions, broken, back, used_mb, limit_mb}
POST   /api/versions {label}              save the open folder
POST   /api/versions/<id>/restore         as a new folder in <cache>/builds, then opened
DELETE /api/versions/<id>
GET    /api/versions/<a>/diff/<b>         b may be "open"; shown = "a" or "b": which of the two the picture shows, null = neither
POST   /api/versions/back                 open what was open before this import, restored or built version
POST   /api/import?name=<file name>       body = the file; a new module in <cache>/imports, then opened
POST   /api/export {format, names}        names = solids, null = all; a folder in <cache>/exports
GET    /api/exports/<id>/<file>           the download; all.zip = every file of the folder
Everything but the saved versions is temporary: api_params.make_room deletes the oldest when room is needed. After a call that opens a folder the page must call app.load()."""
import contextlib
import io
import json
import pathlib
import re
import time
import zipfile
from urllib.parse import quote

import numpy as np

from . import api_params, exchange, versions
from .model import read_stl
from .server import UNREADABLE, ApiError, Reply
from .versions import module_name
from .vi import vi

LABEL = 100                                                  # characters


@contextlib.contextmanager
def alone():
    """One thing at a time that writes to the cache or opens another folder, builds included."""
    if not api_params._one.acquire(blocking=False):
        raise ApiError(409, "đang dựng, lưu hoặc mở một bản khác, chờ nó xong đã")
    try:
        yield
    finally:
        api_params._one.release()


@contextlib.contextmanager
def new_folder(kind, name, app, need, **mark):
    """A temporary folder that knows where it comes from; gone again if something fails."""
    versions.room(need, app.model.cache, [app.folder.parent])
    name = re.sub(r"(-\d{8}-\d{6})+$", "", name)              # what is made from a temporary folder does not need two times in its name
    name, home = re.sub(r"[^\w-]", "_", name)[:60], api_params.BUILDS.parent / kind if kind != "builds" else api_params.BUILDS
    while (folder := home / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}").exists():
        time.sleep(0.1)
    folder.mkdir(parents=True)
    try:
        api_params.write(folder / api_params.MARK, dict(tool=api_params.TOOL, parent=str(app.folder), **mark))
        yield folder
    except BaseException:
        api_params.remove(folder)
        raise


def opened(app, folder):
    try:
        app.open(folder)
    except UNREADABLE as e:
        raise ApiError(409, f"không mở được thư mục {folder}, giữ mô hình đang xem: {type(e).__name__}: {e}") from None


def before(app):
    """The folder that was open before this version, or None"""
    v = app.folder.parent
    parent = api_params.read(v / api_params.MARK).get("parent") if api_params.own(v) else None
    return parent and pathlib.Path(parent)


# ------------------------------------------------------------------ saved versions
def now_open(model):
    """The open model as compare() wants it, without a look at the big files. A file that is gone or changed simply differs."""
    files = {}
    for n, f in versions.sources(model).items():
        part = model.parts.get(f.stem) if f.suffix.lower() == ".stl" else None
        with contextlib.suppress(OSError):
            files[n] = [part.sha if part and part.file == f else versions.digest(f), f.stat().st_size]
    return {n: [p.sha, p.copies] for n, p in model.parts.items()}, files


def get_versions(app, req):
    m, (good, broken) = app.model, versions.records(app.model.cache)
    try:
        now = now_open(m) if good else None
    except (OSError, ValueError, KeyError, TypeError, ApiError):                                  # the folder is being rebuilt
        now = None
    users = {}
    for r in good:
        for sha in {s for s, _ in r["files"].values()}:
            users[sha] = users.get(sha, 0) + 1
    rows = [dict(id=r["id"], label=r["label"], module=r["module"], created=r["created"], parts=len(r["parts"]), solids=r["solids"], mb=round(versions.total(r) / (1 << 20), 1),
                 own_mb=round(sum({s: n for s, n in r["files"].values() if users[s] == 1}.values()) / (1 << 20), 1),
                 same=now is not None and not any(versions.compare((r["parts"], r["files"]), now).values())) for r in good]
    back = before(app)
    return dict(versions=rows, broken=broken, back=back and module_name(back), module=module_name(api_params.origin(app.folder)[0]), used_mb=round(api_params.size(m.cache) / (1 << 20)), limit_mb=api_params.LIMIT >> 20)


def post_version(app, req):
    label = req.json().get("label")
    try:
        if not isinstance(label, str) or len(label) > LABEL:
            raise ValueError
        label.encode()
    except ValueError:
        raise ApiError(400, f"tên bản lưu phải là chữ, dài tối đa {LABEL} ký tự") from None
    with alone():
        return dict(id=versions.snapshot(app.model, label.strip()))


def post_restore(app, req):
    with alone():
        r = versions.record(req.args["id"], app.model.cache)
        with new_folder("builds", r["module"], app, 2 * versions.total(r), source=r["source"], values=r["values"], restored=r["id"]) as folder:
            out = versions.restore(r["id"], folder / "out", app.model.cache)
            opened(app, out)
    return dict(folder=str(out), name=app.name)


def delete_version(app, req):
    with alone():
        versions.delete(req.args["id"], app.model.cache)
    return {}


def get_diff(app, req):
    def side(i):
        if i != "open":
            r = versions.record(i, app.model.cache)
            return r["parts"], r["files"]
        try:
            return now_open(app.model)
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise ApiError(409, f"thư mục đang mở không đọc được lúc này nên chưa so được: {type(e).__name__}: {e}") from None
    a, b = side(req.args["a"]), side(req.args["b"])
    shown = {n: [p.sha, p.copies] for n, p in app.model.parts.items()}
    return dict(**versions.compare(a, b), shown="b" if b[0] == shown else "a" if a[0] == shown else None)


def post_back(app, req):
    with alone():
        if not (folder := before(app)):
            raise ApiError(409, "không có cụm nào mở trước cụm này")
        opened(app, folder)
    return dict(name=app.name)


# ------------------------------------------------------------------ files in and out
def post_import(app, req):
    name = re.split(r"[\\/]", req.query.get("name", ""))[-1]
    with alone():
        parts, notes = exchange.read(name, req.raw)
        with new_folder("imports", name.rpartition(".")[0], app, 2 * sum(len(raw) for _, raw in parts), file=name) as folder:
            opened(app, exchange.write_module(parts, name, folder / "out"))
    size = lambda raw: [round(float(v), 2) for v in np.ptp(read_stl(raw)[0], axis=0)]
    rows = [dict(name=n, size_mm=size(raw), problem=vi(app.model.parts[n].problem), testable=app.model.parts[n].testable) for n, raw in parts]
    return dict(name=app.name, folder=str(app.folder), parts=rows, notes=notes, not_testable=[r["name"] for r in rows if not r["testable"]])


def post_export(app, req):
    d, m = req.json(), app.model
    fmt, names = d.get("format"), d.get("names")
    if fmt not in ("stl", "3mf"):
        raise ApiError(400, "chỉ xuất được STL và 3MF")
    rows = exchange.chosen(m, names)
    with alone(), new_folder("exports", module_name(m.root), app, 84 * len(rows) + 50 * exchange.triangles(m, names)) as folder:
        exchange.export(m, names, fmt, folder / "files")
    files = sorted(f.name for f in (folder / "files").iterdir())
    return dict(folder=str(folder / "files"), solids=len(rows), files=len(files), mb=round(api_params.size(folder / "files") / (1 << 20), 1), not_closed=exchange.not_closed(m, names),
                url=f"/api/exports/{quote(folder.name)}/{quote(files[0]) if len(files) == 1 else 'all.zip'}")


def get_download(app, req):
    folder = api_params.BUILDS.parent / "exports" / req.args["id"]
    if not re.fullmatch(r"[\w-]+", req.args["id"]) or not api_params.own(folder):
        raise ApiError(404, "không có bản xuất này, có thể nó đã bị xóa để lấy chỗ; hãy xuất lại")
    files, name = {f.name: f for f in (folder / "files").iterdir()}, req.args["file"]
    if name == "all.zip":
        name, b = f"{folder.name}.zip", io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for n, f in files.items():
                z.write(f, n)
        data = b.getvalue()
    elif name in files:
        data = files[name].read_bytes()
    else:
        raise ApiError(404, "không có file này trong bản xuất")
    return Reply(data, headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(name)}"})


ROUTES = [("GET", "/api/versions", get_versions), ("POST", "/api/versions", post_version), ("POST", "/api/versions/back", post_back), ("POST", "/api/versions/<id>/restore", post_restore),
          ("DELETE", "/api/versions/<id>", delete_version), ("GET", "/api/versions/<a>/diff/<b>", get_diff), ("POST", "/api/import", post_import), ("POST", "/api/export", post_export),
          ("GET", "/api/exports/<id>/<file>", get_download)]

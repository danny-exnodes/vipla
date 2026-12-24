"""Change a size: run the module's build.py into a new folder, check it, show it. The module folder itself is never written to.

A module that offers this has, beside its out/, a params.json {name: {value, min, max, unit, label}} and a build.py that answers to
    build.py --params FILE --out FOLDER          FILE = {name: value}
It runs from a copy of its folder, so what it writes beside itself does not reach the module (SPEC R8). Imports from the folders above still work; the original folder is in the variable WB_MODULE.
If the module folder is different after the run, the build is refused and the files are named.
A version is <cache>/builds/<module>-<time>/ with out/, build.json (where it comes from, its values) and report.json."""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time

from . import checks, shapes, vi
from .model import CACHE, Model
from .pairs import Engine, forget
from .server import UNREADABLE, ApiError, finite

BUILDS = CACHE / "builds"
MARK, TOOL = "build.json", "workbench params"                # only a folder with this mark may be deleted
LIMIT = 600 << 20                                            # bytes, cache and snapshots together
FORGET = 150 << 20                                           # bytes of remembered results; from here on they go when room is needed. Without them the next check of a large module takes minutes instead of seconds
SECONDS = 120                                                # longest run of a build.py
JOBS = 4                                                     # workers of the check after a build
_one = threading.Lock()                                      # one build at a time


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def origin(folder):
    """-> (source folder of the shapes, version folder or None) of the folder that is open"""
    v = folder.parent
    if folder.name == "out" and v.parent == BUILDS.resolve() and (v / MARK).is_file():
        return pathlib.Path(read(v / MARK)["source"]), v
    return folder, None


def sizes(source):
    """-> (params, "") or (None, why not)"""
    home = source.parent if source.name == "out" else source
    if not (home / "params.json").is_file():
        return None, "Cụm này không có params.json: nó được dựng bằng mã riêng, nên chỉ xem và kiểm tra được, chưa gõ đổi kích thước được."
    if not (home / "build.py").is_file():
        return None, "Cụm này có params.json nhưng thiếu build.py nên không dựng lại được."
    try:
        P = read(home / "params.json")
        for n, p in P.items():
            if not isinstance(p, dict) or not all(finite(p.get(k)) for k in ("value", "min", "max")) or not p["min"] <= p["value"] <= p["max"]:
                return None, f"params.json sai ở {n}: value, min, max phải là số và value nằm giữa min và max."
        return {n: dict(value=p["value"], min=p["min"], max=p["max"], unit=str(p.get("unit", "")), label=str(p.get("label", n))) for n, p in P.items()}, ""
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return None, f"Không đọc được params.json: {type(e).__name__}: {e}"


def state(app):
    """The sizes of the open version, with the ranges of its source."""
    source, version = origin(app.folder)
    P, why = sizes(source)
    if not P and own(source.parent) and (file := read(source.parent / MARK).get("file")):
        why = f"Cụm này được nhập từ file {file}. File lưới không mang theo kích thước nào để gõ đổi; muốn đổi hình thì dùng Sửa tay."
    if version and P and read(app.folder / "manifest.json").get("hand_edits"):          # made by edits.py; build.py knows nothing of these edits
        P, why = None, "Bản đang mở có chỗ sửa tay. Dựng lại theo thông số sẽ làm mất các chỗ đó, nên hãy về bản gốc hoặc hoàn tác hết chỗ sửa tay trước."
    d = dict(params=P, reason=why, version=version and version.name, source=str(source), source_values=P and {n: p["value"] for n, p in P.items()}, report=None)
    if version:
        if P:
            d["params"] = {n: {**p, "value": read(version / MARK)["values"].get(n, p["value"])} for n, p in P.items()}
        if (version / "report.json").is_file():
            d["report"] = vi.report(read(version / "report.json"))
    return d


def wanted(P, asked):
    """The values to build with: the open ones, changed by what was asked."""
    if not isinstance(asked, dict):
        raise ApiError(400, "params phải là {tên: số}")
    out = {n: p["value"] for n, p in P.items()}
    for n, v in asked.items():
        if n not in P:
            raise ApiError(400, f"không có thông số {n}")
        p = P[n]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ApiError(400, f"{p['label']} phải là một số")
        if not finite(v) or not p["min"] <= v <= p["max"]:
            raise ApiError(400, f"{p['label']}: {str(v)[:20].replace('.', ',')} nằm ngoài khoảng cho phép, từ {vi.comma(p['min'])} đến {vi.comma(p['max'])} {p['unit']}".rstrip())
        out[n] = v
    return out


# ------------------------------------------------------------------ disk
def size(folder):
    n = 0
    for f in pathlib.Path(folder).rglob("*"):
        try:
            n += f.stat().st_size if f.is_file() else 0
        except OSError:                                      # another process just removed it
            pass
    return n


def own(folder):
    try:
        return not folder.is_symlink() and not folder.is_junction() and folder.is_dir() and read(folder / MARK).get("tool") == TOOL
    except (OSError, ValueError, AttributeError):
        return False


def make_room(need, keep=(), cache=CACHE):
    """Make `need` more bytes fit under LIMIT: first shapes nobody uses go, then the remembered results if they have grown beyond FORGET, then builds, imports and exports of this tool, oldest first, until it fits. Never a saved version, nor what a running
    process has open, nor the source of a build that stays. If all of it would not be enough, nothing goes. -> does it fit?"""
    short = size(cache) + need - LIMIT
    if short <= 0:
        return True
    folders, used = shapes.claimed(cache)
    keep = {pathlib.Path(k).resolve() for k in keep} | {f.parent for f in folders}
    old = [d for kind in (BUILDS, BUILDS.parent / "imports", BUILDS.parent / "exports") if kind.is_dir() for d in kind.iterdir() if own(d)]
    source = {d: pathlib.Path(read(d / MARK).get("source") or d).resolve().parent for d in old}
    keep |= {source[d] for d in old if d.resolve() in keep}
    old = sorted((d for d in old if d.resolve() not in keep), key=lambda d: (d.resolve() in source.values(), d.name[-15:]))        # the name ends in its time; what others were built from goes last
    plan = shapes.expendable(old, used, cache, size)
    results = pathlib.Path(cache) / "pairs.sqlite"
    if results.is_file() and results.stat().st_size > FORGET:
        plan.insert(next((i for i, (_, f) in enumerate(plan) if f.is_dir()), len(plan)), (results.stat().st_size, results))
    if sum(n for n, _ in plan) < short:
        return False
    for n, f in plan:
        if short > 0 and f == results:
            short -= forget(cache)
        elif short > 0:
            shutil.rmtree(f, ignore_errors=True) if f.is_dir() else f.unlink(missing_ok=True)
            short -= n
    return size(cache) + need <= LIMIT


# ------------------------------------------------------------------ build
def prints(home):
    """{file: hash of its content} of the module folder"""
    out = {}
    for f in home.rglob("*"):
        if f.is_file() and "__pycache__" not in f.parts:
            with open(f, "rb") as h:
                out[f.relative_to(home).as_posix()] = hashlib.file_digest(h, "sha256").hexdigest()
    return out


def run(home, folder):
    """The build, with the promise that the module folder is the same afterwards."""
    before, fault = prints(home), None
    try:
        run_copy(home, folder)
    except ApiError as e:
        fault = e
    after = prints(home)
    if touched := sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n)):
        raise ApiError(422, f"thư mục gốc đã đổi trong lúc dựng: {', '.join(touched[:10])}{' …' if len(touched) > 10 else ''}. Hoặc build.py đã ghi vào đó, điều này bị cấm, hoặc nơi khác vừa sửa. "
                            "Bản mới bị bỏ, mô hình cũ vẫn mở. Hãy xem lại các file này." + (f"\n{fault}" if fault else ""))
    if fault:
        raise fault


def run_copy(home, folder):
    """build.py, copied, in a process of its own; its text goes to a file, so that a child it leaves behind cannot block us."""
    log, src = folder / "build.log", folder / "src" / home.name
    try:
        shutil.copytree(home, src, ignore=shutil.ignore_patterns("__pycache__"))
    except (OSError, shutil.Error) as e:
        raise ApiError(422, f"không chép được thư mục cụm để dựng, mô hình cũ vẫn mở. {type(e).__name__}: {str(e)[:300]}") from None
    low = dict(creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW) if sys.platform == "win32" else dict(start_new_session=True)
    with open(log, "wb") as h:
        p = subprocess.Popen([sys.executable, str(src / "build.py"), "--params", str(folder / "values.json"), "--out", str(folder / "out")], cwd=folder, stdin=subprocess.DEVNULL, stdout=h,
                             stderr=subprocess.STDOUT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "WB_MODULE": str(home), "PYTHONPATH": os.pathsep.join(filter(None, (str(home.parent), os.environ.get("PYTHONPATH"))))}, **low)
        try:
            code = p.wait(SECONDS)
        except subprocess.TimeoutExpired:
            code = None
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            else:
                os.killpg(p.pid, 9)
            p.kill()
            p.wait()
    text = "\n".join(map(vi.vi, log.read_text(encoding="utf-8", errors="replace").strip()[-4000:].splitlines()))         # what vi.py does not know, a stack trace for one, stays as it is
    if code is None:
        raise ApiError(422, f"build.py chạy quá {SECONDS} giây nên đã dừng. Mô hình cũ vẫn mở.\n{text}".strip())
    if code:
        raise ApiError(422, f"build.py báo lỗi, mô hình cũ vẫn mở.\n{text or f'mã lỗi {code}'}")
    if not (folder / "out/manifest.json").is_file():
        raise ApiError(422, f"build.py chạy xong nhưng không có out/manifest.json trong thư mục đưa qua --out, nên không có bản mới. Mô hình cũ vẫn mở.\n{text}".strip())
    remove(folder / "src")


def remove(folder):
    for _ in range(10):                                      # Windows lets go of the files of an ended process a moment later
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(0.2)
    print(f"could not delete {folder}", file=sys.stderr)


def post_build(app, req):
    asked = req.json().get("params")
    if not _one.acquire(blocking=False):
        raise ApiError(409, "đang dựng một bản khác, chờ nó xong đã")
    try:
        now = state(app)
        if not now["params"]:
            raise ApiError(409, now["reason"])
        values, source, before = wanted(now["params"], asked), pathlib.Path(now["source"]), app.folder
        home, current = source.parent if source.name == "out" else source, before.parent
        if not make_room(2 * size(before) + size(home), [current], app.model.cache):          # the new STL files, their shapes in the cache, and the copy it is built from
            raise ApiError(507, f"không đủ chỗ trong {LIMIT >> 20} MB, xóa hết bản dựng cũ cũng không đủ, nên chưa dựng được. Xóa bớt bản lưu ở công cụ Bản lưu, hoặc dọn {app.model.cache}")
        name = re.sub(r"[^\w-]", "_", home.name, flags=re.ASCII)
        while (folder := BUILDS / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}").exists():
            time.sleep(0.1)
        claim = shapes.filling(folder, app.model.cache)
        claim.__enter__()
        folder.mkdir(parents=True)
        try:
            write(folder / MARK, dict(tool=TOOL, source=str(source), parent=str(before), values=values))
            write(folder / "values.json", values)
            run(home, folder)
            try:
                with Engine(Model.load(folder / "out", app.model.cache), min(JOBS, app.engine.jobs)) as e:          # not the engine of the page: that one must go on answering
                    report = json.loads(json.dumps(checks.report(e, level="quick")))
            except Exception as e:
                raise ApiError(422, f"dựng xong nhưng không đọc hoặc không kiểm tra được bản mới, mô hình cũ vẫn mở. {vi.fault(e)}") from e
            write(folder / "report.json", report)
            app.open(folder / "out")
        except BaseException:
            remove(folder)
            raise
        finally:
            claim.__exit__(None, None, None)
        make_room(0, [folder, current], app.model.cache)
        return dict(version=folder.name, report=vi.report(report))
    finally:
        _one.release()


def post_source(app, req):
    """Show the module the open version was built from."""
    if not _one.acquire(blocking=False):
        raise ApiError(409, "đang dựng một bản khác, chờ nó xong đã")
    try:
        source, version = origin(app.folder)
        if not version:
            raise ApiError(409, "đang mở bản gốc rồi")
        try:
            app.open(source)
        except UNREADABLE as e:
            raise ApiError(409, f"không mở được bản gốc, giữ bản đang xem: {e!r}") from None
        return dict(name=app.name)
    finally:
        _one.release()


ROUTES = [("GET", "/api/params", lambda app, req: state(app)), ("POST", "/api/build", post_build), ("POST", "/api/build/source", post_source)]

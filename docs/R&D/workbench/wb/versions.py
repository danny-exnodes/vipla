"""Saved versions of module folders ("Bản lưu"). <cache>/snapshots/<id>.json names every file of the folder with its hash; the content lies once in snapshots/files/<hash>.

A saved version is never deleted to make room, only by delete(). Texts of the errors are Vietnamese: the page shows them."""
import functools
import hashlib
import json
import os
import pathlib
import re
import shutil
import threading
import time

from . import api_params
from .model import CACHE, module_around
from .server import ApiError

ID = re.compile(r"\d{8}-\d{6}(-\d+)?")


def home(cache=CACHE):
    return pathlib.Path(cache) / "snapshots"


def mb(n):
    return f"{n / (1 << 20):.1f} MB".replace(".", ",")


def digest(path):
    with open(path, "rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def module_name(folder):
    """lower-body/out is called lower-body."""
    return folder.parent.name if folder.name == "out" else folder.name


# ------------------------------------------------------------------ records
def _whole(r, i):
    """Raises unless everything is there that the list, a comparison and a restored folder need: a part without its file would come back without a shape."""
    if r["id"] != i or not all(isinstance(r[k], str) for k in ("label", "module", "created", "source")) or not isinstance(r["solids"], int) or not isinstance(r["values"], dict):
        raise ValueError
    if not all(isinstance(sha, str) and isinstance(n, int) for d in (r["parts"], r["files"]) for sha, n in d.values()):
        raise ValueError
    if "manifest.json" not in r["files"] or not {sha for sha, _ in r["parts"].values() if sha} <= {sha for sha, _ in r["files"].values()}:
        raise ValueError


def record(i, cache=CACHE):
    if not isinstance(i, str) or not ID.fullmatch(i):
        raise ApiError(404, "không có bản lưu này")
    try:
        r = json.loads((home(cache) / f"{i}.json").read_text(encoding="utf-8"))
        _whole(r, i)
        return r
    except FileNotFoundError:
        raise ApiError(404, "không có bản lưu này") from None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise ApiError(409, f"bản ghi của bản lưu {i} bị hỏng hoặc thiếu dữ liệu") from None


def records(cache=CACHE):
    """-> ([record], newest first; [file name of a damaged record])"""
    good, broken = [], []
    for f in sorted(home(cache).glob("*.json"), reverse=True):
        try:
            good.append(record(f.stem, cache))
        except ApiError:
            broken.append(f.name)
    return good, broken


@functools.lru_cache(maxsize=20_000)
def _seen(path, changed, size):
    return digest(path)


def damaged(r, cache=CACHE):
    """Files of this version whose stored content is gone or no longer what was saved. A content is read again only when its file has changed."""
    out = []
    for n, (sha, size) in r["files"].items():
        f = home(cache) / "files" / sha
        try:
            s = f.stat()
            fine = s.st_size == size and _seen(str(f), s.st_mtime_ns, size) == sha
        except OSError:
            fine = False
        if not fine:
            out.append(n)
    return sorted(out)


def total(r):
    return sum({sha: n for sha, n in r["files"].values()}.values())


# ------------------------------------------------------------------ what is in a folder
def sources(model):
    """{name in the folder: where it lies}: every file of the module folder; the shape of a part comes from where the open model has it."""
    root = model.root
    out = {f.relative_to(root).as_posix(): f for f in root.rglob("*") if f.is_file() and not f.is_symlink() and "__pycache__" not in f.parts}
    for row in json.loads((root / "manifest.json").read_text(encoding="utf-8"))["parts"]:
        f = (root / "stl" / row["file"]).resolve()
        if not f.is_relative_to(root):
            raise ApiError(409, f"manifest.json trỏ ra ngoài thư mục cụm: {row['file']}. Bản này không lưu được.")
        if row["name"] in model.parts and model.parts[row["name"]].sha:
            out[f.relative_to(root).as_posix()] = model.parts[row["name"]].file
    return out


def as_opened(model, files):
    """Refuse a folder that is no longer what is open: another session may be building it right now. files: {name: (hash, bytes)}"""
    read = lambda n: json.loads((model.root / n).read_text(encoding="utf-8")) if n in files else None
    wrong = [n for n, d in (("kinematics.json", model.kin), ("build-order.json", model.order)) if read(n) != d]
    rows = read("manifest.json")["parts"]
    if sorted(r["name"] for r in rows) != sorted(model.parts):
        wrong.append("manifest.json")
    for r in rows:
        p = model.parts.get(r["name"])
        if p and (int(r.get("copies", 1)), r.get("colour", ""), r.get("kind", ""), r.get("module", ""), r.get("what", "")) != (p.copies, p.colour, p.kind, p.module, p.what):
            wrong.append("manifest.json")
        if p and files.get((model.root / "stl" / r["file"]).resolve().relative_to(model.root).as_posix(), ("",))[0] != p.sha:
            wrong.append(r["file"])
    if wrong:
        wrong = list(dict.fromkeys(wrong))
        raise ApiError(409, f"thư mục đã đổi sau khi mở ({', '.join(wrong[:5])}{' …' if len(wrong) > 5 else ''}). Bấm Nạp lại, xem lại rồi lưu.")


def contents(model):
    """The open folder -> (files {name: [hash, bytes]}, parts {name: [hash, copies]}), sure to be what is open"""
    try:
        where = sources(model)
        files = {n: [digest(f), f.stat().st_size] for n, f in where.items()}
        as_opened(model, files)
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ApiError(409, f"thư mục cụm không đọc được lúc này, bấm Nạp lại rồi thử lại. {type(e).__name__}: {e}") from None
    return where, files, {n: [p.sha, p.copies] for n, p in model.parts.items()}


# ------------------------------------------------------------------ save, restore, compare, delete
def put(where, files, store):
    """Copy the contents that are not in the store yet, or lie there damaged; that repairs the older versions that share them."""
    (store / "files").mkdir(parents=True, exist_ok=True)
    for n, (sha, _) in files.items():
        f = store / "files" / sha
        try:
            if digest(f) == sha:
                continue
        except OSError:
            pass
        tmp = f.with_name(f"{sha}.{os.getpid()}-{threading.get_ident()}.tmp")
        try:
            shutil.copyfile(where[n], tmp)
            if digest(tmp) != sha:
                raise ApiError(409, f"{n} đổi trong lúc lưu. Bấm Nạp lại rồi lưu lại.")
            os.replace(tmp, f)
        except OSError as e:
            raise ApiError(409, f"không chép được {n}: {e}") from None
        finally:
            tmp.unlink(missing_ok=True)


def largest(cache):
    rows = sorted(records(cache)[0], key=total, reverse=True)[:3]
    if not rows:
        return "Chưa có bản lưu nào để xóa; hãy dọn thư mục này."
    return "Bản lưu lớn nhất: " + ", ".join(f"“{r['label'] or r['id']}” ({r['module']}, {r['created']}) {mb(total(r))}" for r in rows) + ". Xóa bớt bản lưu rồi thử lại."


def room(need, cache, keep=()):
    """Room by the one rule of the cache, or an error that names the largest versions."""
    if not api_params.make_room(need, keep, cache):
        raise ApiError(507, f"không đủ chỗ: cần thêm {mb(need)}, mà {cache} chỉ được dùng {mb(api_params.LIMIT)} cho tất cả. {largest(cache)}")


def snapshot(model, label=""):
    """Save the folder of the open model -> id"""
    store, (where, files, parts) = home(model.cache), contents(model)
    room(sum({sha: n for sha, n in files.values() if not (store / "files" / sha).exists()}.values()) + 200 * len(files), model.cache, [model.root.parent])
    source, version = api_params.origin(model.root)
    values = api_params.read(version / api_params.MARK).get("values") or {} if version else {}
    put(where, files, store)
    i, n = time.strftime("%Y%m%d-%H%M%S"), 1
    while True:
        try:
            with open(store / f"{i}.json", "x", encoding="utf-8") as h:
                json.dump(dict(id=i, label=label, module=module_name(source), created=time.strftime("%Y-%m-%d %H:%M"), folder=str(model.root), source=str(source), values=values,
                               solids=sum(p.copies for p in model.parts.values()), parts=parts, files=files), h, ensure_ascii=False)
            break
        except FileExistsError:
            n += 1
            i = f"{i[:15]}-{n}"
    put(where, files, store)                                 # again: a version deleted meanwhile may have taken a shared file with it
    return i


def empty(target):
    """The target of a new folder, sure to hold nothing"""
    target = pathlib.Path(target).resolve()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise ApiError(409, f"thư mục đích không trống, chưa ghi gì: {target}")
    if d := module_around(target):
        raise ApiError(409, f"thư mục đích nằm trong thư mục cụm {d}, nơi không bao giờ được ghi vào. Chưa ghi gì.")
    return target


def restore(i, target, cache=CACHE):
    """Write the version into a new or empty folder -> that folder. All or nothing."""
    r, target = record(i, cache), empty(target)
    try:
        for n, (sha, _) in r["files"].items():
            f = (target / n).resolve()
            try:
                data = (home(cache) / "files" / sha).read_bytes()
            except OSError:
                data = None
            if data is None or hashlib.sha256(data).hexdigest() != sha or not f.is_relative_to(target):
                raise ApiError(409, f"bản lưu {i} hỏng ở {n} nên không khôi phục được")
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return target


def compare(a, b):
    """a, b: (parts, files) -> what is in b and not in a, the other way round, and parts with another shape or number of copies. `files`: other files that differ, motion and build order among them."""
    (p, f), (q, g) = a, b
    sides = [(files, {sha for sha, _ in parts.values()}) for parts, files in (a, b)]
    shape = lambda n: all(n not in files or files[n][0] in used for files, used in sides)          # the parts tell these already
    return dict(added=sorted(q.keys() - p.keys()), removed=sorted(p.keys() - q.keys()), changed=sorted(n for n in p.keys() & q.keys() if list(p[n]) != list(q[n])),
                files=sorted(n for n in f.keys() | g.keys() if f.get(n) != g.get(n) and not shape(n)))


def diff(a, b, cache=CACHE):
    return compare(*((r["parts"], r["files"]) for r in (record(a, cache), record(b, cache))))


def delete(i, cache=CACHE):
    """Remove the version and what no other one uses. With a damaged record around, contents stay: nobody can tell what it needs."""
    r = record(i, cache)
    (home(cache) / f"{i}.json").unlink()
    good, broken = records(cache)
    if not broken:
        for sha in {s for s, _ in r["files"].values()} - {s for o in good for s, _ in o["files"].values()}:
            (home(cache) / "files" / sha).unlink(missing_ok=True)

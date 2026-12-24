"""Who needs which shape (<hash>.npz) of the cache, and what may be deleted to make room. The rule itself is api_params.make_room."""
import contextlib
import hashlib
import os
import pathlib
import sys
import tempfile
import time

FRESH = 600                                                  # seconds: a shape used so recently may belong to a module that is just being opened


class Claim:
    """Tells every process which folder this one has open and which shapes it uses, until close(). The file is kept open: Windows does not delete an open file, and closes it when the process dies."""
    def __init__(self, model):
        self.write(model.cache, [str(model.root), *{p.sha for p in model.parts.values()}])

    def write(self, cache, lines):
        folder = pathlib.Path(cache) / "open"
        folder.mkdir(parents=True, exist_ok=True)
        handle, self.path = tempfile.mkstemp(".txt", f"{os.getpid()}-", folder)
        self.file = os.fdopen(handle, "w", encoding="utf-8")
        self.file.write("\n".join(lines))
        self.file.flush()

    def close(self):
        self.file.close()
        with contextlib.suppress(OSError):
            os.unlink(self.path)


@contextlib.contextmanager
def filling(folder, cache):
    """While a new version folder is being filled nobody has opened it yet, so without this the clean-up of another process would take it. Begin before the folder is there."""
    c = object.__new__(Claim)
    c.write(cache, [str(pathlib.Path(folder) / "out")])
    try:
        yield
    finally:
        c.close()


def claimed(cache):
    """-> (folders, shapes) that running processes have open"""
    folders, used = set(), set()
    for f in (pathlib.Path(cache) / "open").glob("*.txt"):
        if sys.platform == "win32":
            with contextlib.suppress(OSError):
                f.unlink()                                   # works only if its process has ended
                continue
        with contextlib.suppress(OSError, ValueError):
            root, *shas = f.read_text(encoding="utf-8").split("\n")
            folders.add(pathlib.Path(root))
            used.update(shas)
    return folders, used


def hashes(folder):
    """The shapes that belong to the STL files anywhere in a folder, or to this one file"""
    out, folder = set(), pathlib.Path(folder)
    for f in folder.rglob("*") if folder.is_dir() else [folder]:
        if f.suffix.lower() == ".stl":
            with contextlib.suppress(OSError), open(f, "rb") as h:
                out.add(hashlib.file_digest(h, "sha256").hexdigest())
    return out


def expendable(old, used, cache, size):
    """What may go, in the order it should go: [(bytes, path)]. First the shapes that no open module, STL file of the cache (reference, builds, imports) or saved version uses, oldest first;
    then each folder of `old`, followed by the shapes only it used. `used`: shapes that running processes have open."""
    cache, now, free = pathlib.Path(cache), time.time(), {}
    for f in cache.glob("*.npz"):
        with contextlib.suppress(OSError):
            s = f.stat()
            if s.st_mtime < now - FRESH:
                free[f.stem] = s.st_mtime, s.st_size, f
    of, inside = {d: hashes(d) for d in old}, [d.resolve() for d in old]
    kept = used | {f.name for f in (cache / "snapshots/files").glob("*")}
    for d in (x for top in cache.iterdir() if top.is_dir() and top.name != "snapshots" for x in top.iterdir()):
        if d.resolve() not in inside:
            kept |= hashes(d)
    last = {sha: d for d in old for sha in of[d]}
    row = {sha: (n, f) for sha, (_, n, f) in sorted(free.items(), key=lambda x: x[1]) if sha not in kept}
    out = [r for sha, r in row.items() if sha not in last]
    for d in old:
        out += [(size(d), d), *(row[sha] for sha in of[d] if sha in row and last[sha] is d)]
    return out

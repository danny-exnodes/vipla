"""Print bed for the page: size of the printer, plates, which way up, thin places.

printer.json beside wb.py is tracked and ships without sizes; what is typed on the page goes to ENTERED in the cache and is used first."""
import functools
import json
import os
import pathlib
import threading

import numpy as np

from . import bed
from .model import CACHE, read_mesh, solid_of
from .server import ApiError, finite
from .vi import vi

SHIPPED = pathlib.Path(__file__).resolve().parent.parent / "printer.json"
ENTERED = CACHE / "printer.json"
KEYS = {"width_mm": "chiều rộng", "depth_mm": "chiều sâu", "height_mm": "chiều cao"}
LEAST, MOST = 20, 1000                                       # mm
GAP = 3.0
MIRROR = np.diag([-1.0, 1, 1])
QUARTER = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
_one = threading.Lock()                                      # one measurement at a time


# ------------------------------------------------------------------ size of the printer
def good(v):
    return finite(v) and LEAST <= v <= MOST


def printer():
    """-> (sizes or None, what is wrong)"""
    for f in (ENTERED, SHIPPED):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            d = {k: d[k] for k in KEYS}
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError):
            return None, f"Không đọc được khổ in đã lưu, hãy nhập lại: {f}"
        if any(v is not None for v in d.values()):
            return (d, "") if all(map(good, d.values())) else (None, f"Khổ in đã lưu không dùng được, hãy nhập lại: {f}")
    return None, ""


def put_bed(app, req):
    d = req.json()
    for k, name in KEYS.items():
        if not good(d.get(k)):
            raise ApiError(400, f"{name} phải là số từ {LEAST} đến {MOST} mm")
    ENTERED.parent.mkdir(parents=True, exist_ok=True)
    tmp = ENTERED.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps({k: d[k] for k in KEYS}), encoding="utf-8")
    os.replace(tmp, ENTERED)
    return get_bed(app, req)


def get_bed(app, req):
    """Size, and what is printed at all."""
    size, problem = printer()
    P = app.model.parts.values()
    kind = {p.name: bed.material(p.what) for p in P}
    made = [p for p in P if kind[p.name] != "bought"]
    return dict(bed=size, problem=problem, limit=bed.LIMIT, printed=[dict(part=p.name, copies=2 if p.copies == 2 else 1) for p in made if p.testable], bought=[n for n, k in kind.items() if k == "bought"],
                unknown=[n for n, k in kind.items() if k == "unknown"], not_testable=[dict(part=p.name, why=vi(p.problem)) for p in made if not p.testable],
                remarks=[f"{p.name}: manifest ghi {p.copies} bản, ở đây chỉ xếp 1 bản" for p in made if p.copies not in (1, 2)])


# ------------------------------------------------------------------ one part
def part_of(app, name):
    p = app.model.parts.get(name)
    if p is None:
        raise ApiError(404, "không có mảnh này trong cụm")
    if bed.material(p.what) == "bought":
        raise ApiError(400, f"{name} là đồ mua sẵn, không in")
    if not p.testable:
        raise ApiError(409, f"{name}: {vi(p.problem)}, nên không đo và không xếp được")
    return p


def _own(sha, cache):
    """A solid for this file only: the pair tests go on with theirs meanwhile."""
    V, T, _ = read_mesh(sha, cache)
    return solid_of(V, T)[0]


@functools.lru_cache(maxsize=1000)
def _turns(sha, cache):
    return bed.turns(_own(sha, cache))


@functools.lru_cache(maxsize=1000)
def _thin(sha, cache):
    return bed.thickness(_own(sha, cache))


def turns_of(app, p):
    with _one:
        return _turns(p.sha, app.model.cache)


def get_turns(app, req):
    """{turns: [{size, overhang}]}, best first; with ?i=2 also faces = numbers of the triangles of /api/mesh that look down in turn 2."""
    p = part_of(app, req.args["part"])
    t = turns_of(app, p)
    out = dict(part=p.name, sha=p.sha, turns=[dict(size=x["size"], overhang=x["overhang"]) for x in t])
    if (i := req.query.get("i")) is not None:
        if not (i.isascii() and i.isdecimal() and len(i) < 4 and int(i) < len(t)):
            raise ApiError(400, "không có hướng đặt này")
        V, T, _ = read_mesh(p.sha, app.model.cache)
        out["faces"] = np.flatnonzero(bed.hanging(V.astype(float), T, t[int(i)]["R"])).tolist()
    return out


def get_thin(app, req):
    """Points are in the saved coordinates of the left copy. sha: the shape that was measured, the page may still show an older one."""
    p = part_of(app, req.args["part"])
    with _one:
        return dict(part=p.name, sha=p.sha, limit=bed.LIMIT, **_thin(p.sha, app.model.cache))


# ------------------------------------------------------------------ plates
def matrix(item, R, P, mirrored):
    """4x4 from the saved coordinates of the solid to the plate. P: corners of the left copy; the right one lies there as its mirror image."""
    if mirrored:
        R, P = MIRROR @ R @ MIRROR, P @ MIRROR
    if item["quarter"]:
        R = QUARTER @ R
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, np.array([item["x"], item["y"], 0]) - (P @ R.T).min(0)
    return M


def post_pack(app, req):
    """{turns: {part: number of the turn}} -> plates of [{solid, part, turn, matrix}]. A part without a number gets the first turn that fits."""
    chosen = req.json().get("turns", {})
    size, problem = printer()
    if size is None:
        raise ApiError(409, problem or "chưa có khổ in của máy, hãy nhập chiều rộng, chiều sâu và chiều cao")
    size, m = tuple(size[k] for k in KEYS), app.model
    if not isinstance(chosen, dict):
        raise ApiError(400, "turns phải là {tên mảnh: số thứ tự hướng đặt}")
    for n, i in chosen.items():
        if n not in m.parts or not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(turns_of(app, part_of(app, n))):
            raise ApiError(400, "không có mảnh này, hoặc không có hướng đặt này")
    laid, sizes, large = {}, {}, []
    for p in m.parts.values():
        if bed.material(p.what) == "bought" or not p.testable:
            continue
        t = turns_of(app, p)
        got = bed.place(t, size, chosen.get(p.name))
        if got is None:
            large.append(dict(part=p.name, why="hướng đã chọn không lọt khổ in" if p.name in chosen else f"không lọt khổ in ở cả {len(t)} hướng đã thử; chưa thử mọi góc nghiêng"))
            continue
        for s in (p.name, "R_" + p.name) if p.copies == 2 else (p.name,):
            laid[s], sizes[s] = dict(part=p.name, turn=got["turn"], R=got["R"], P=t[0]["corners"]), got["size"]
    plates = []
    for plate in bed.pack(sizes, size, GAP):
        plates.append([])
        for i in plate:
            l = laid[i["name"]]
            plates[-1].append(dict(solid=i["name"], part=l["part"], turn=l["turn"], matrix=matrix(i, l["R"], l["P"], i["name"] != l["part"]).tolist()))
    return dict(bed=dict(zip(KEYS, size)), gap=GAP, too_large=large, plates=plates)


ROUTES = [("GET", "/api/bed", get_bed), ("PUT", "/api/bed", put_bed), ("POST", "/api/bed/pack", post_pack), ("GET", "/api/bed/turns/<part>", get_turns), ("GET", "/api/bed/thin/<part>", get_thin)]

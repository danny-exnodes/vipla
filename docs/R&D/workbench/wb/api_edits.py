"""Edit by hand on the page: a click on a face, a shape and its size -> preview, new version with a quick check, undo.
A version lies where the builds of api_params.py lie, with the same mark (build.json) and the edits in it, so its clean-up covers both."""
import json
import pathlib
import re
import time

import numpy as np

from . import api_params, checks, edits, joints, shapes, vi
from .api_params import JOBS, MARK, TOOL, _one, make_room, origin, read, remove, size, write
from .kin import S
from .model import Model
from .pairs import Engine
from .server import UNREADABLE, ApiError, finite


def _numbers(v, n, name):
    if not isinstance(v, list) or len(v) != n or not all(map(finite, v)):
        raise ApiError(400, f"{name} phải là {n} số")
    return np.array(v, float)


def _bare(model, solid):
    """R_leg -> (leg, True)"""
    if isinstance(solid, str) and solid in model.parts:
        return solid, False
    n = solid[2:] if isinstance(solid, str) and solid[:2] == "R_" else None
    if n not in model.parts or model.parts[n].copies != 2:
        raise ApiError(400, f"không có khối {str(solid)[:60]}")
    return n, True


def _asked(app, req):
    """The click -> (model, edit in saved coordinates of the left copy or None, other solid as shown or None, solids that could be the other one, why there is no edit).
    Everything the page says is measured in the posed model; the pose is taken back first, then the mirror."""
    d = req.json()
    q = req.pose()
    with app.lock:
        m, mech = app.model, app.mech
    clamped, _ = app.clamp(q)
    if any(abs(clamped[n] - v) > 1e-6 for n, v in q.items()):
        raise ApiError(400, "tư thế gửi lên nằm ngoài giới hạn khớp")
    solid, op, shape = d.get("solid"), d.get("op"), d.get("shape")
    part, right = _bare(m, solid)
    if d.get("sha") != m.parts[part].sha:
        raise ApiError(409, f"{part} đã đổi hình từ lúc bấm; hãy bấm lại vào mặt cần sửa")
    if part not in m.solids:
        raise ApiError(400, f"{part}: lưới không kín nên không sửa được")
    point, normal, shift = _numbers(d.get("point"), 3, "point"), _numbers(d.get("normal"), 3, "normal"), _numbers(d.get("shift", [0, 0]), 2, "shift")
    if not normal.any() or not finite(d.get("angle", 0)):
        raise ApiError(400, "normal phải khác 0 và angle phải là số độ")
    if op not in ("add", "cut"):
        raise ApiError(400, "op phải là add hoặc cut")
    try:
        s = edits.sizes(shape, d.get("size", {}))
    except edits.Refused as e:
        raise ApiError(400, vi.vi(str(e))) from None
    M = np.linalg.inv((mech.pose(clamped) if mech else {}).get(m.body_of(solid), np.eye(4)))
    p, n = (M @ [*point, 1])[:3], M[:3, :3] @ (normal / np.abs(normal).max())
    n /= np.linalg.norm(n)
    if not m.solids[solid].ray_cast(tuple(p + 0.1 * n), tuple(p - 0.1 * n)):
        raise ApiError(400, f"điểm bấm không nằm trên mặt của {solid}; hãy bấm lại")

    other, others, two = None, [], edits.SHAPES[shape]["two"]
    if two:
        near = [x for x in m.solids if m.body_of(x) == m.body_of(solid) and (y := _bare(m, x))[0] != part and (y[1] == right or 1 in (m.parts[part].copies, m.parts[y[0]].copies))]
        F = edits.frame_at(p, n, d.get("angle", 0), shift)
        cut = getattr(joints, shape)(F if op == "add" else F @ np.diag([1.0, -1, -1, 1]), **s)
        cut = cut.socket_cut if op == "add" else cut.plug
        ahead = joints._move(cut, np.linalg.inv(F)).trim_by_plane((0, 0, 1), 0.02)          # in front of the face
        ahead = joints._move(ahead, F)
        others = [x for v, x in sorted(((-(ahead ^ m.solids[x]).volume(), x) for x in near)) if v < -1e-3]
        other = d.get("other") or (others[0] if others else None)
        if other is None:
            return m, None, None, [], "không có mảnh nào chuyển động cùng nó nằm trước mặt này để nối vào"
        o, o_right = _bare(m, other)
        if m.body_of(other) != m.body_of(solid):
            raise ApiError(400, f"{solid} và {other} chuyển động khác nhau; mối nối sẽ khóa cứng khớp")
        if o == part or o_right != right and m.parts[part].copies == m.parts[o].copies == 2:
            raise ApiError(400, f"{solid} và {other}: bản trái và bản phải luôn đối xứng nên không nối với nhau được")
        right = right or o_right
    if right:                                                # the file holds the left copy
        p, n = S[:3, :3] @ p, S[:3, :3] @ n
    e = dict(op=op, part=part, shape=shape, size=s, frame=edits.frame_at(p, n, d.get("angle", 0), shift).tolist())
    if two:
        e["other_part"] = _bare(m, other)[0]
    return m, e, other, others, ""


def _facts(m, P):
    after = {n: g.volume() - m.solids[n].volume() for n, g in P.solids.items()}
    return dict(notes=P.notes, warnings=P.warnings, strain_percent=None if P.strain is None else round(P.strain, 2), changes={n: round(v, 2) for n, v in after.items()})


def post_preview(app, req):
    """The shapes and the verdict, nothing is written. ok False: `refused` says why, the shapes are shown all the same."""
    m, e, other, others, why = _asked(app, req)
    out = dict(ok=False, refused=why, other=other, others=others, notes=[], warnings=[], strain_percent=None, changes={}, tools=[], frame=e and e["frame"])
    if e:
        try:
            P = edits.plan(m, [e])
            out.update(ok=True, **_facts(m, P))
            tools = P.tools
        except edits.Refused as x:
            out["refused"], tools = str(x), x.tools
        for part, kind, g in tools:
            q = g.to_mesh()
            out["tools"].append(dict(part=part, kind=kind, vertices=np.round(np.asarray(q.vert_properties, float)[:, :3], 4).ravel().tolist(), triangles=np.asarray(q.tri_verts).ravel().tolist()))
    return out


def _edited(app):
    """-> (version folder, its mark) if the open folder is a version with edits, else (version or None, {})"""
    _, v = origin(app.folder)
    mark = read(v / MARK) if v else {}
    return v, mark if mark.get("edits") else {}


def get_state(app, req):
    v, mark = _edited(app)
    f = v / "report.json" if mark else None
    said = mark.get("warnings", [])                          # what the preview of each edit warned of; versions made before this was kept have none
    return dict(shapes=edits.SHAPES, version=v.name if mark else None, edits=[{**{k: e.get(k) for k in ("op", "part", "shape", "size", "other_part")}, "warnings": said[i] if i < len(said) else None} for i, e in enumerate(mark.get("edits", []))],
                report=vi.report(read(f)) if f and f.is_file() else None)


def _busy():
    if not _one.acquire(blocking=False):
        raise ApiError(409, "đang dựng hoặc sửa một bản khác, chờ nó xong đã")


def post_apply(app, req):
    _busy()
    try:
        m, e, _, _, why = _asked(app, req)
        if e is None:
            raise ApiError(422, why)
        before, (source, version) = m.root, origin(m.root)
        old = read(version / MARK) if version else {}
        try:
            P = edits.plan(m, [e])
        except edits.Refused as x:
            raise ApiError(422, str(x)) from None
        if not make_room(size(before) + 3 * sum(map(len, P.files.values())), [before.parent], m.cache):           # a copy of the module, and the new shapes in the cache
            raise ApiError(507, f"không đủ chỗ trong {api_params.LIMIT >> 20} MB, xóa hết bản dựng cũ cũng không đủ, nên chưa sửa được. Xóa bớt bản lưu ở công cụ Bản lưu, hoặc dọn {m.cache}")
        home = source.parent if source.name == "out" else source
        name = re.sub(r"[^\w-]", "_", home.name, flags=re.ASCII)
        while (folder := api_params.BUILDS / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}").exists():
            time.sleep(0.1)
        claim = shapes.filling(folder, m.cache)
        claim.__enter__()
        folder.mkdir(parents=True)
        try:
            said = [*old.get("warnings", []), *[None] * len(old.get("edits", []))][:len(old.get("edits", []))]
            write(folder / MARK, dict(tool=TOOL, source=str(source), parent=str(before), values=old.get("values", {}), edits=[*old.get("edits", []), e], warnings=[*said, P.warnings]))
            try:
                edits.apply(m, [e], folder / "out")
                with Engine(Model.load(folder / "out", m.cache), min(JOBS, app.engine.jobs)) as x:                  # not the engine of the page: that one must go on answering
                    report = json.loads(json.dumps(checks.report(x, level="quick")))
            except edits.Refused as x:
                raise ApiError(422, str(x)) from None
            except Exception as x:
                raise ApiError(422, f"không sửa hoặc không kiểm tra được bản mới, mô hình cũ vẫn mở. {type(x).__name__}: {x}") from x
            write(folder / "report.json", report)
            app.open(folder / "out")
        except BaseException:
            remove(folder)
            raise
        finally:
            claim.__exit__(None, None, None)
        make_room(0, [folder, before.parent], m.cache)
        return dict(version=folder.name, report=vi.report(report), **_facts(m, P))
    finally:
        _one.release()


def post_undo(app, req):
    """Show the folder the open version was made from. The version itself stays until the clean-up."""
    _busy()
    try:
        _, mark = _edited(app)
        if not mark:
            raise ApiError(409, "bản đang mở không có chỗ sửa tay nào để hoàn tác")
        before = pathlib.Path(mark["parent"])
        if not (before / "manifest.json").is_file():
            raise ApiError(409, f"bản trước không còn trong bộ nhớ đệm: {before}. Vẫn giữ bản đang mở; có thể về bản gốc ở mục Thông số.")
        try:
            app.open(before)
        except UNREADABLE as e:
            raise ApiError(409, f"không mở được bản trước, giữ bản đang xem: {e!r}") from None
        return dict(name=app.name, left=len(mark["edits"]) - 1)
    finally:
        _one.release()


ROUTES = [("GET", "/api/edits", get_state), ("POST", "/api/edits/preview", post_preview), ("POST", "/api/edits/apply", post_apply), ("POST", "/api/edits/undo", post_undo)]

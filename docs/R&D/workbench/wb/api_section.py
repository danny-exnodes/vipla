"""Section, gap and exploded view: exact faces of a cut, distance of two solids, and the way each part leaves by."""
import manifold3d as mf
import numpy as np

from . import order
from .kin import NoSolution
from .pairs import _measure
from .server import ApiError, finite, order_fault

REACH = 20.0                                                 # mm, no gap is looked for beyond it
LOOKS = (0.5, 1, 2, 4, 8, 12, REACH)                         # mm: near parts found with a long reach cost 15 s instead of 0.02 s, and a gap below the reach is exact


def _frame(normal, offset):
    """4x4 from the plane (x, y in it, z along the normal) to the world. The turn is a proper one, so an outline that runs anticlockwise is seen so from the side of the normal."""
    n = np.array(normal, float)
    n = n / np.abs(n).max()                                  # first, or the square of a tiny or huge number is lost
    n /= np.linalg.norm(n)
    x = np.cross(np.eye(3)[np.argmin(np.abs(n))], n)
    x /= np.linalg.norm(x)
    F = np.eye(4)
    F[:3, :3], F[:3, 3] = np.c_[x, np.cross(n, x), n], n * offset
    return F


def section(app, req):
    """{q, normal, offset, solids?} -> per solid the closed outlines (mm in the plane; holes run clockwise) and the triangles that fill them: numbers of the outline points, counted through.
    offset: mm from the origin along the unit normal. The solids are those of the pair tests, so R_ copies are already mirror images."""
    d = req.json()
    normal, offset, names = d.get("normal"), d.get("offset"), d.get("solids")
    if not (isinstance(normal, list) and len(normal) == 3 and all(map(finite, normal)) and any(normal)):
        raise ApiError(400, "normal phải là ba số, không cùng bằng 0")
    if not finite(offset):
        raise ApiError(400, "offset phải là số mm")
    q, why = app.clamp(req.pose())
    F = _frame(normal, offset)
    back = np.linalg.inv(F)
    with app.lock:
        m = app.model
        known = set(m.solids) | set(m.parts) | {"R_" + n for n, p in m.parts.items() if p.copies == 2}
        if names is None:
            names = sorted(known)
        elif not isinstance(names, list) or not all(isinstance(n, str) and n in known for n in names):
            raise ApiError(400, "solids phải là danh sách tên khối có trong cụm")
        T, rows = app.engine.transforms(q), []
        for n in dict.fromkeys(names):
            if n not in m.solids:
                continue
            g = m.solids[n].transform((back @ T[m.body_of(n)])[:3])
            b = g.bounding_box()
            if not b[2] <= 0 <= b[5]:
                continue
            c = g.slice(0)
            P = [p for p in c.to_polygons() if len(p) > 2]
            if P:
                rows.append(dict(name=n, area=round(c.area(), 4), outlines=[np.round(p, 5).tolist() for p in P], triangles=np.asarray(mf.triangulate(P)).tolist()))
    return dict(q=q, reasons=why, frame=F.tolist(), solids=rows, not_testable=[n for n in names if n not in m.solids])


def _narrow(a, b, mm):
    """The place on solid a that is mm away from b, within 0.004 mm: a is halved again and again, and the half that is as near as the whole is kept."""
    for _ in range(60):
        x = np.array(a.bounding_box())
        k = int(np.argmax(x[3:] - x[:3]))
        if x[3 + k] - x[k] < 0.004:
            break
        n, cut = np.eye(3)[k], (x[k] + x[3 + k]) / 2
        near = [(g.min_gap(b, mm + 0.01), i, g) for i, g in enumerate((a.trim_by_plane(tuple(n), cut), a.trim_by_plane(tuple(-n), -cut))) if not g.is_empty()]
        if not near:
            break
        a = min(near)[2]
        b = _part(b, a, mm + 0.02)
    x = np.array(a.bounding_box())
    return a, (x[:3] + x[3:]) / 2


def _part(b, a, reach):
    """What of b lies within reach of the box of a."""
    x = np.array(a.bounding_box())
    c = b ^ mf.Manifold.cube(tuple(x[3:] - x[:3] + 2 * reach)).translate(tuple(x[:3] - reach))
    return b if c.is_empty() else c


def _place(a, b, mm3, mm):
    """Two points: where a and b are nearest to each other, or twice the middle of the largest overlap."""
    if mm3 > 0:
        x = np.array(max((a ^ b).decompose(), key=lambda g: g.volume()).bounding_box())
        return [(x[:3] + x[3:]) / 2] * 2
    a, p = _narrow(_part(a, b, mm + 0.02), b, mm)
    return [p, _narrow(_part(b, a, mm + 0.02), a, mm)[1]]


def gap(app, req):
    """{q, a, b} -> gap_mm up to REACH (beyond: at least that far apart), or the overlap mm3 with gap_mm 0. points: where that is, one on a and one on b, mm in the world; None if beyond."""
    d = req.json()
    a, b = d.get("a"), d.get("b")
    q, why = app.clamp(req.pose())
    with app.lock:
        m = app.model
        for n in (a, b):
            if not isinstance(n, str) or n not in m.solids:
                known = isinstance(n, str) and n.removeprefix("R_") in m.parts
                raise ApiError(400, f"{n}: khối này không kín nên không đo được khe" if known else "a và b phải là tên khối có trong cụm")
        if a == b:
            raise ApiError(400, "chọn hai khối khác nhau")
        T = app.engine.transforms(q)
        M = np.linalg.inv(T[m.body_of(a)]) @ T[m.body_of(b)]
        for reach in LOOKS:
            mm3, mm = _measure(m.solids[a], m.solids[b], M, reach)
            if mm < reach * (1 - 1e-9):
                break
        P = None if mm >= REACH else [(T[m.body_of(a)] @ [*p, 1])[:3].tolist() for p in _place(m.solids[a], m.solids[b].transform(M[:3]), mm3, mm)]
    return dict(q=q, reasons=why, a=a, b=b, gap_mm=round(mm, 4), mm3=round(mm3, 4), beyond=mm >= REACH, points=P)


def explode(app, req):
    """{part: {way, step}}: the last move of a part when the module is taken apart, that is its first step in build-order.json. way: unit vector in the saved coordinates of its body,
    None if the file has no path for the step. Parts without a step are left out."""
    m, ways = app.model, {}
    if fault := order_fault(m.order):
        raise ApiError(409, fault)
    for i, s in enumerate((m.order or {}).get("order", [])):
        new = [n for n in s["parts"] if n in m.parts and n not in ways]
        try:
            T = order._posed(m, s) if new else None
        except (ValueError, NoSolution):                     # the pose of the step cannot be set, so its direction is unknown
            ways.update((n, dict(way=None, step=i)) for n in new)
            continue
        for n in new:
            ways[n] = dict(way=_way(m, s, n, T), step=i)
    return dict(ways=ways)


def _way(m, s, n, T):
    if s.get("path"):                                        # may turn: the shift of the middle of the part from its place to the end
        if n not in m.solids:
            return None
        b, M = np.array(m.solids[n].bounding_box()), T[m.body_of(n)] if T else np.eye(4)
        c = M @ [*(b[:3] + b[3:]) / 2, 1]
        d = (np.array(s["path"][-1], float) @ c - c)[:3]
    elif s.get("way_out_world"):
        d = order.direction(m, s["way_out_world"])
    else:
        return None
    if T:
        d = T[m.body_of(n)][:3, :3].T @ d
    l = np.linalg.norm(d)
    return (d / l).tolist() if l > 1e-9 else None


ROUTES = [("POST", "/api/section", section), ("POST", "/api/gap", gap), ("GET", "/api/explode", explode)]

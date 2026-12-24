"""Edit by hand: add or cut a box or a cylinder, or set a connector of joints.py between two parts. The source folder is only read; apply() writes a new module folder.

An edit: {op: "add"|"cut", part, shape: "box"|"cylinder"|<name in joints.py>, frame, size: {name: value}, other_part?}
part, other_part: names of manifest.json, that is the left or middle copy; a right copy follows as the mirror image.
frame: 4x4 in the saved coordinates of the part, turned and shifted only. z = 0 is the face, Z points out of the part. Millimetres.
    box, cylinder: add stands on the face, cut goes down from it, h or z deep.
    connector: add = the plug stands on `part`, the hole is cut in other_part. cut = the other way round.
Where a part of the middle meets one that exists left and right, it gets the connector on both sides.
A connector is placed only if joints.prove() passes at that size, in blocks and once more in the real parts. Shifts and beam formulas only, nothing is printed yet."""
import dataclasses
import functools
import hashlib
import json
import math
import pathlib
import re
import shutil

import manifold3d as mf
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from . import bed, joints, load
from .kin import S
from .model import _STL, load_solid, module_around, read_stl, solid_of

SHARP = 0.05                                                 # mm, thinner is no wall but the edge of a wedge; the same on the page of the print bed
ROOT = 0.3                                                   # mm a box or cylinder reaches beyond the face, so that a slightly round face leaves no gap
CRUMB = 0.01                                                 # mm3, loose bits smaller than this are dropped
WALL = joints.WALL_LIMIT
FILES = ("kinematics.json", "build-order.json", "check.json")          # check.json holds the overlaps on record; the other results in the folder belong to the old shapes


class Refused(ValueError):
    """Why the edit is not made, in Vietnamese. tools: the shapes, as far as they were known."""
    tools = ()


@dataclasses.dataclass
class Plan:
    solids: dict = dataclasses.field(default_factory=dict)   # changed part -> new solid
    files: dict = dataclasses.field(default_factory=dict)    # changed or new part -> bytes of its STL
    tools: list = dataclasses.field(default_factory=list)    # (part, "add"|"cut", solid)
    notes: list = dataclasses.field(default_factory=list)
    warnings: list = dataclasses.field(default_factory=list)
    press: list = dataclasses.field(default_factory=list)    # (a, b, mm3) crushed by the ribs of this edit
    pins: list = dataclasses.field(default_factory=list)     # rows of new parts for the manifest
    strain: float | None = None                              # %, largest of the connectors


# ------------------------------------------------------------------ shapes and their sizes
def _mm(value, lo, hi, label):
    return dict(value=value, min=lo, max=hi, unit="mm", label=label)


SHAPES = {  # name -> label, sizes, does it need another part
    "box": dict(label="Hộp", two=False, sizes=dict(x=_mm(5.0, 0.2, 200, "Rộng"), y=_mm(5.0, 0.2, 200, "Dài"), z=_mm(3.0, 0.1, 200, "Cao hoặc sâu"))),
    "cylinder": dict(label="Trụ tròn", two=False, sizes=dict(d=_mm(3.0, 0.2, 200, "Đường kính"), h=_mm(5.0, 0.1, 200, "Cao hoặc sâu"))),
    "split_peg": dict(label="Chốt xẻ có ngàm", two=True, sizes=dict(d=_mm(3.0, 2.0, 8, "Đường kính"), length=_mm(6.0, 3, 20, "Dài"), catch=_mm(0.12, 0.05, 0.5, "Độ ngoạm"), hexagon=dict(value=False, choices=[False, True], label="Lục giác (cản xoay)"))),
    "press_peg": dict(label="Chốt ép có gân", two=True, sizes=dict(d=_mm(3.0, 1.0, 8, "Đường kính"), length=_mm(5.0, 2, 20, "Dài"), rib=_mm(0.05, 0.02, 0.15, "Gân ép"))),
    "steel_pins": dict(label="Cặp chốt thép 3 và 2", two=True, sizes=dict(spacing=_mm(17.4, 3.5, 80, "Khoảng cách tâm"))),
    "quarter_turn": dict(label="Khóa xoay 1/4 vòng", two=True, sizes=dict(r=_mm(7.4, 6, 15, "Bán kính vùng lỗ"), catch=_mm(0.3, 0.1, 0.5, "Độ ngoạm"))),
    "snap_finger": dict(label="Ngón bật", two=True, sizes=dict(length=_mm(10.0, 4, 25, "Dài"), thick=_mm(1.2, 0.6, 3, "Dày"), width=_mm(4.0, 1, 20, "Rộng"), catch=_mm(0.5, 0.1, 1.5, "Độ ngoạm"))),
    "servo_tray": dict(label="Khay ôm servo", two=False, sizes=dict(model=dict(value="STS3032", choices=list(joints.SERVOS), label="Loại servo"))),
}


def sizes(shape, given):
    """All sizes of a shape: the usual ones, changed by what was given."""
    if shape not in SHAPES:
        raise Refused(f"không có hình {str(shape)[:40]}")
    if not isinstance(given, dict):
        raise Refused("size phải là {tên: số}")
    known = SHAPES[shape]["sizes"]
    out = {n: s["value"] for n, s in known.items()}
    for n, v in given.items():
        if n not in known:
            raise Refused(f"{SHAPES[shape]['label']} không có kích thước {str(n)[:40]}")
        s = known[n]
        if "choices" in s:
            if not any(v is c or isinstance(v, str) and v == c for c in s["choices"]):
                raise Refused(f"{s['label']}: chọn một trong {', '.join(map(str, s['choices']))}")
        elif isinstance(v, bool) or not isinstance(v, (int, float)) or not s["min"] <= v <= s["max"]:
            raise Refused(f"{s['label']}: cần một số từ {s['min']:g} đến {s['max']:g} mm")
        out[n] = v if "choices" in s else float(v)
    return out


def frame_at(point, normal, angle=0.0, shift=(0.0, 0.0)):
    """Frame on a face: Z = normal, X the world axis that lies flattest in the face. Moved along X and Y, then turned by angle on the spot."""
    n = np.array(normal, float)
    n = n / np.abs(n).max()
    n /= np.linalg.norm(n)
    x = np.eye(3)[np.argmin(np.round(np.abs(n), 6))]
    x = x - n * (x @ n)
    x /= np.linalg.norm(x)
    y, a = np.cross(n, x), math.radians(angle)
    F = np.eye(4)
    F[:3, 3] = np.array(point, float) + shift[0] * x + shift[1] * y
    F[:3, :3] = np.c_[math.cos(a) * x + math.sin(a) * y, math.cos(a) * y - math.sin(a) * x, n]
    return F


def _frame(v):
    try:
        F = np.array(v, float)
    except (ValueError, TypeError):
        F = np.zeros(0)
    if F.shape != (4, 4) or not np.isfinite(F).all() or np.abs(F[:3, :3] @ F[:3, :3].T - np.eye(3)).max() > 1e-6 or np.linalg.det(F[:3, :3]) < 0 or np.abs(F[3] - (0, 0, 0, 1)).max() > 0:
        raise Refused("frame phải là ma trận 4x4 chỉ xoay và dời")
    return F


def _tool(shape, op, s):
    lo, hi = (-ROOT, s.get("z", s.get("h"))) if op == "add" else (-s.get("z", s.get("h")), ROOT)
    return joints._box((-s["x"] / 2, -s["y"] / 2, lo), (s["x"] / 2, s["y"] / 2, hi)) if shape == "box" else joints._cyl(s["d"] / 2, lo, hi)


# ------------------------------------------------------------------ words of joints.py in Vietnamese
N = r"-?[\d.]+(?:e-?\d+)?"
NAMES = {"half of the peg": "nửa chốt", "peg": "chốt", "between the holes": "vách giữa hai lỗ", "finger": "ngón bật", "lug": "tai khóa", "ring outside the lugs": "vành ngoài tai khóa", "core": "lõi", "finger at its tip": "đầu ngón bật", "width of the finger": "bề rộng ngón bật", "post": "trụ khay"}
SAID = [(re.compile(p), warn, t) for p, warn, t in [         # whole text, must it be read before use, Vietnamese. A text that is not listed is shown as it is, as a warning
    (rf"two lobes catch ({N}) mm behind the hole wall", False, "hai ngàm bắt {0} mm sau thành lỗ"), (r"does not stop turning about its axis", True, "chốt tròn không cản xoay quanh trục của nó"),
    (r"walls are calculated from the parameters, not measured on the mesh", False, "bề dày thành của chốt tính từ thông số, chưa đo trên lưới"),
    (r"friction only: crush ribs, no catch", True, "chỉ giữ bằng ma sát: gân ép, không có ngàm"), (r"another part must stop it along its axis\. Crush of the ribs is not calculated", True, "phải có mảnh khác chặn dọc trục chốt; lực ép của gân chưa được tính"),
    (r"stops every shift and turn across the pins", False, "cản mọi hướng dời và xoay ngang chốt"), (r"free along the pins: another part must stop that way", True, "không có gì chặn dọc theo chốt: phải có mảnh khác chặn"),
    (r"two lugs carry the pull", False, "hai tai khóa chịu lực kéo"), (r"two fingers click into the entry slots and stop the turn back", False, "hai ngón bật vào rãnh, cản xoay ngược"), (r"about 2 degrees of play", False, "còn rơ khoảng 2 độ"),
    (rf"hook catches ({N}) mm behind the slot", False, "móc bắt {0} mm sau khe"), (r"press the hook back through the pocket to open", False, "muốn tháo thì ấn móc lùi lại qua hốc"),
    (rf"(\w+): two fingers hook ({N}) mm over the case, posts beside the ears take the turning force", False, "{0}: hai ngón móc {1} mm qua thân servo, trụ cạnh tai servo chịu lực xoay"),
    (r"servo sizes from the drawings, not measured", True, "số đo servo lấy từ bản vẽ, chưa đo thật"),
    (rf"does not go in: ({N}) mm3 overlap at step \d+ of \d+", True, "không lắp vào được, vướng {0} mm³"), (rf"does not sit: ({N}) mm3 overlap when seated", True, "không nằm vừa chỗ, chồng {0} mm³"),
    (r"nothing stops the way back(?: \(friction only\))?", True, "không có gì chặn đường lùi ra"), (r"the search found a way out", True, "tìm được đường tuột ra"), (r"search for a way out not complete", True, "chưa tìm hết đường tuột"),
    (rf"strain ({N}) % is over ({N}) %", True, "độ giãn {0} % quá mức cho phép {1} %"), (rf"halves meet: they need ({N}) mm, the slit has ({N})", True, "hai nửa chốt chạm nhau khi bóp: cần {0} mm, khe xẻ chỉ có {1} mm"),
    (r"finger touches the core before it is through", True, "ngón bật chạm lõi trước khi qua được lỗ"), (rf"ribs of ({N}) mm are more than ({N}) mm, that is not a press fit any more", True, "gân ép {0} mm, quá mức {1} mm"), (rf"({'|'.join(NAMES)}): ({N}) mm is under ({N}) mm", True, "{0} chỉ dày {1} mm, dưới {2} mm"),
]]


def comma(v, digits=2):
    return f"{v:.{digits}f}".replace(".", ",")


def said(text):
    """-> (Vietnamese, warn)"""
    for p, warn, t in SAID:
        if m := p.fullmatch(text):
            return t.format(*(NAMES.get(g, g.replace(".", ",")) for g in m.groups())), warn
    return text, True


def _faults(r):
    pulls = [p for p in r["problems"] if p.startswith("pull ")]
    return "; ".join([said(p)[0] for p in r["problems"] if p not in pulls] + ([f"{len(pulls)} trong 26 hướng kéo không bị chặn"] if pulls else []))


def _passes(joint, r):
    """A press peg never holds along its axis; that is accepted here and shown as 'friction only'. Sideways it must hold."""
    return r["goes_in"] and r["strain_ok"] and r["wall_ok"] and (r["holds"] or joint.crush and all(w == [0, 0, -1] for w in r["free_ways"]))


@functools.lru_cache(maxsize=200)
def _proof(shape, size):
    j = getattr(joints, shape)(np.eye(4), **dict(size))
    r = joints.prove(j)
    return _passes(j, r), _faults(r)


# ------------------------------------------------------------------ tests on the real parts
def _bodies(m):
    return [g for g in m.decompose() if abs(g.volume()) > CRUMB]


def _whole(name, old, new, op):
    """new without crumbs; refused if it has not as many bodies as old."""
    was, now = _bodies(old), _bodies(new)
    if not now:
        raise Refused(f"{name}: khoét hết cả mảnh")
    if len(now) > len(was):
        size = ", ".join(comma(v, 1) for v in sorted((g.volume() for g in now), reverse=True)[:5])
        raise Refused(f"{name}: phần thêm không dính vào mảnh" if op == "add" else f"{name}: chỗ khoét cắt mảnh thành {len(now)} khối rời nhau ({size} mm³)")
    if len(now) < len(was):
        raise Refused(f"{name}: mảnh có {len(was)} khối rời, sửa thế này chỉ còn {len(now)}")
    return new if len(new.decompose()) == len(now) else mf.Manifold.batch_boolean(now, mf.OpType.Add)


def _thin(solid, tool, F, side):
    """Thinnest wall that `tool` left in `solid`, mm; None if none is under the limit. Rays from the new faces into the material, beyond WALL from the face that was clicked: at the
    rim on a round face every hole ends in an edge. side: +1 if the material lies on the +Z side of the frame, -1 below it."""
    q = tool.refine_to_length(0.8).to_mesh()
    P = np.asarray(q.vert_properties, float)[:, :3][np.asarray(q.tri_verts)]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    l = np.linalg.norm(n, axis=1)
    c, n = P.mean(1)[l > 1e-9], n[l > 1e-9] / l[l > 1e-9][:, None]
    deep = ((c - F[:3, 3]) @ F[:3, 2]) * side > WALL
    c, n = c[deep] + 0.004 * n[deep], n[deep]
    if not len(c):
        return None
    c, n = (v[np.array(solid.winding_number(c)) > 0] for v in (c, n))
    d = [math.dist(h[0].position, p) + 0.004 for p, v in zip(c, n) if (h := solid.ray_cast(tuple(p), tuple(p + v * WALL)))]
    return min(d, default=None)


def _walls(solid, tool, op):
    """-> (thinnest wall behind a face that `tool` made in `solid`, is there a sharp edge that runs out to nothing), mm; None if no wall is under the limit. Counted as in bed.py, and also a low wall if its
    two faces look away from each other; the edge that every hole has where it comes out of a round or slanted face is neither."""
    q = tool.refine_to_length(max(0.35, (tool.surface_area() / 2000) ** 0.5)).to_mesh()
    P = np.asarray(q.vert_properties, float)[:, :3][np.asarray(q.tri_verts)]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * (1 if op == "add" else -1)              # out of the material
    l = np.linalg.norm(n, axis=1)
    c, n = P.mean(1)[l > 1e-9], n[l > 1e-9] / l[l > 1e-9][:, None]
    new = (np.array(solid.winding_number(c - 0.004 * n)) > 0) & (np.array(solid.winding_number(c + 0.004 * n)) == 0) if len(c) else np.zeros(0, bool)
    thin = []
    for x, m in zip(c[new], n[new]):
        if (hit := bed._way_through(solid, x, m, WALL)) and hit[0] < WALL - 1e-3 and (-hit[1] @ m > bed.OPPOSITE or bed._is_wall(solid, x, m, *hit)):
            thin.append((hit[0], *(x - m * hit[0] / 2)))
    if not thin:
        return None, False
    A = np.array(thin)                                       # one place each: next to a sharp edge the wall is thin too, but that is the same place
    _, group = connected_components(coo_matrix((np.ones(len(near := cKDTree(A[:, 1:]).query_pairs(bed.TOGETHER, output_type="ndarray"))), near.T), shape=(len(A),) * 2), directed=False)
    best = [A[group == g, 0].min() for g in range(group.max() + 1)]
    return min((float(v) for v in best if v >= SHARP), default=None), min(best) < SHARP


def _local(solid, F, lo, hi):
    """What of solid lies in the box lo..hi of the frame F, in that frame."""
    return joints._move(solid, np.linalg.inv(F)) ^ joints._box(lo, hi)


def _blocked(joint, a, b):
    """mm3 by which a, moved along the way of the plug, runs into b, beyond what overlaps at rest. Both without the connector."""
    F, I = joint.frame, np.linalg.inv(joint.frame)
    rest = (a ^ b).volume()
    return max(((joints._move(a, F @ M @ I) ^ b).volume() for M in joint.way[::4]), default=0.0) - rest


def _share(tool, solid):
    """How much of the tool lies in the solid, 0 to 1; of several pieces (two pins, the posts of a tray) the worst one."""
    return min((g ^ solid).volume() / g.volume() for g in _bodies(tool))


def _set(joint, a, b, A, B, P):
    """The connector in the real solids: a carries the plug, b gets the hole (None: the tray, a alone). -> (new a, new b)"""
    F, plug, cut = joint.frame, joint.plug, joint.socket_cut
    base = A - cut if b is None else A
    root, free = (joints._move(joints._move(plug, np.linalg.inv(F)).trim_by_plane((0, 0, z), 0.02 if z > 0 else 0), F) for z in (-1, 1))
    grip = _share(root, base)
    if grip < (0.9 if joint.bought else 0.6):
        raise Refused(f"chân mối nối chỉ nằm {grip:.0%} trong {a}; dời vào chỗ mặt rộng và dày hơn")
    if grip < 0.98:
        P.warnings.append(f"chân mối nối nằm {grip:.0%} trong {a}, phần còn lại hở ra ngoài")
    if (free ^ base).volume() > 0.02 * free.volume():
        raise Refused(f"phần chốt nhô ra đâm vào chính mảnh {a}")
    box = np.array([(g := joints._move(m, np.linalg.inv(F))).bounding_box() for m in (plug, cut)])
    lo, hi = box[:, :3].min(0), box[:, 3:].max(0)
    skin = _local(base, F, (*(lo[:2] - 0.3), -3), (*(hi[:2] + 0.3), 0))
    if b is None:
        new, other = (base + plug, None), joints._move(joint.mate, np.linalg.inv(F))
    else:
        if (cut ^ B).volume() < 1e-3 * cut.volume():
            raise Refused(f"{b} không nằm trước mặt này nên không có chỗ khoét lỗ")
        share = _share(cut, B)
        if joint.bought and share < 0.5:                     # the parts could turn about the other pin
            raise Refused(f"có lỗ chốt chỉ nằm {share:.0%} trong {b}; cả hai chốt phải cắm vào mảnh này")
        if share < 0.95:
            P.warnings.append(f"chỉ {share:.0%} chỗ khoét nằm trong {b}, phần còn lại ra ngoài mảnh")
        new = A - plug if joint.bought else A + plug, B - cut
        far = (*(lo[:2] - 2), -np.abs([M[2, 3] for M in joint.way]).max() - 1), hi + 2
        other = _local(new[1], F, *far) - _local(A, F, *far)                                     # what already overlapped before is not the business of the connector
    r = joints.prove(joint, (skin - joints._move(plug, np.linalg.inv(F)) if joint.bought else skin, other))
    if not _passes(joint, r):
        raise Refused(f"mối nối tốt trong khối thử nhưng không đạt trong mảnh thật ({a}{f', {b}' if b else ''}): {_faults(r)}")
    if b:
        for name, solid, tool, side in ((b, new[1], cut, 1), *(((a, new[0], plug, -1),) if joint.bought else ())):
            if (t := _thin(solid, tool, F, side)) is not None and t < WALL - 1e-3:
                raise Refused(f"{name}: thành còn lại quanh lỗ chỉ {comma(t)} mm, dưới {comma(WALL, 1)} mm")
        if (v := _blocked(joint, A, B)) > 0.05:
            P.warnings.append(f"chưa chắc lắp được: khi đẩy {a} vào {b} theo hướng chốt, hai mảnh vướng nhau tới {comma(v)} mm³ (ngàm có sẵn cũng tính là vướng)")
    return new


def _connect(model, G, e, F, size, P, ribs):
    shape, parts = e["shape"], model.parts
    a, b = e["part"], e.get("other_part")
    if not SHAPES[shape]["two"]:
        if e["op"] == "cut":
            raise Refused(f"{SHAPES[shape]['label']} chỉ thêm vào được, không khoét")
        b = None
    else:
        _known(model, b)
        if a == b:
            raise Refused("mối nối cần hai mảnh khác nhau; bản trái và bản phải là cùng một mảnh")
        if parts[a].body != parts[b].body:
            raise Refused(f"{a} và {b} chuyển động khác nhau ({parts[a].body}, {parts[b].body}); mối nối sẽ khóa cứng khớp")
        if e["op"] == "cut":
            a, b, F = b, a, F @ np.diag([1.0, -1, -1, 1])
    j = getattr(joints, shape)(F, **size)
    both = b is not None and parts[a].copies != parts[b].copies
    flip = lambda g: g.mirror((1, 0, 0))
    twice = lambda g, n: g + flip(g) if both and parts[n].copies == 1 else g
    P.tools += [(a, "cut" if j.bought else "add", twice(j.plug, a))] + ([(b, "cut", twice(j.socket_cut, b))] if b else [(a, "cut", j.socket_cut)] if (G[a] ^ j.socket_cut).volume() > CRUMB else [])
    if both and parts[a].body not in model._middle:
        raise Refused(f"{a} và {b} không có cùng số bản trái, phải")
    ok, why = _proof(shape, tuple(sorted(size.items())))
    if not ok:
        raise Refused(f"mối nối không đạt ở cỡ này: {why}")
    P.strain = max(P.strain or 0.0, j.strain)
    for t, warn in map(said, j.notes.split("; ")):
        (P.warnings if warn else P.notes).append(t)
    old = {n: G[n] for n in (a, b) if n}
    A, B = _set(j, a, b, old[a], old.get(b), P)
    if both:
        if (j.plug + j.socket_cut ^ flip(j.plug + j.socket_cut)).volume() > 1e-6:
            raise Refused("mối nối nằm sát giữa thân nên bản trái và bản phải chồng lên nhau")
        one = a if parts[a].copies == 1 else b
        P.notes.append(f"{one} chỉ có một bản nên được sửa ở cả hai bên")
        turned = {n: flip(g) if parts[n].copies == 1 else g for n, g in old.items()}               # the right side, seen in the mirror
        A2, B2 = _set(j, a, b, turned[a], turned[b], Plan())
        A, B = (A2 if one == a else A), (B2 if one == b else B)
        A, B = (flip(A) + twice(j.plug, a) if one == a and not j.bought else flip(A) - twice(j.plug, a) if one == a else A), (flip(B) - twice(j.socket_cut, b) if one == b else B)
    G[a] = _whole(a, old[a], A, "cut" if j.bought else "add")
    if b:
        G[b] = _whole(b, old[b], B, "cut")
    if j.crush:
        ribs.append((a, b, j.plug))
    if j.bought:
        n, i = "steel_pins", 1
        while n in parts or n in P.files:
            n, i = f"steel_pins_{i + 1}", i + 1
        P.files[n] = _stl(j.plug)
        P.pins.append(dict(file=f"{n}.stl", name=n, colour="light", link=parts[a].body, ref=n, bodies=2, kind="frame", what=f"two plain steel pins 3.0 and 2.0, bought; between {a} and {b}, set by hand edit", volume_mm3=round(j.plug.volume(), 1),
                           triangles=j.plug.num_tri(), paint={n: ["light", ""]}, module=parts[a].module, copies=max(parts[a].copies, parts[b].copies), watertight=True))
        P.notes.append(f"hai chốt thép thành một mảnh riêng: {n}")


# ------------------------------------------------------------------ all edits in memory
def _known(model, n):
    if not isinstance(n, str) or n not in model.parts:
        raise Refused(f"không có mảnh {str(n)[:60]}" if n else "chưa chọn mảnh kia của mối nối")
    if n not in model.solids:
        raise Refused(f"{n}: lưới không kín nên không sửa được")


def _painted(model, name):
    """(solid whose triangles know their paint area, id of the mesh), or None if the part has one colour. The area is in the attribute bytes of the STL."""
    try:
        data = model.parts[name].file.read_bytes()
    except OSError:
        data = b""
    if hashlib.sha256(data).hexdigest() != model.parts[name].sha:
        raise Refused(f"{name}: file STL đã đổi từ lúc mở; hãy bấm Nạp lại")
    a = np.frombuffer(data, _STL, offset=84)
    if not a["a"].any():
        return None
    V, T = read_stl(data)
    v = a["v"]
    area = a["a"][~((v[:, 0] == v[:, 1]).all(1) | (v[:, 1] == v[:, 2]).all(1) | (v[:, 2] == v[:, 0]).all(1))]
    if model.solids[name].volume() * solid_of(V, T)[0].volume() < 0:
        T = T[:, ::-1].copy()
    k = mf.Manifold.reserve_ids(1)
    return mf.Manifold(mf.Mesh(V, T, run_index=np.array([0, 3 * len(T)], np.uint32), run_original_id=np.array([k], np.uint32), face_id=area.astype(np.uint32))), k


def _stl(solid, paint=None):
    """Bytes of a binary STL. paint: id of the mesh whose face numbers are paint areas; all other faces get area 0."""
    q = solid.to_mesh()
    T = np.asarray(q.tri_verts)
    a = np.zeros(len(T), _STL)
    a["v"] = np.asarray(q.vert_properties)[:, :3][T]
    n = np.cross(a["v"][:, 1] - a["v"][:, 0], a["v"][:, 2] - a["v"][:, 0])
    a["n"] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    if paint is not None:
        for i, k in enumerate(q.run_original_id):
            if k == paint:
                s = slice(q.run_index[i] // 3, q.run_index[i + 1] // 3)
                a["a"][s] = np.asarray(q.face_id)[s]
    return bytes(80) + np.uint32(len(a)).tobytes() + a.tobytes()


def _written(name, solid, paint):
    """The STL of a changed part, read back: rounding to 32 bits must not open it."""
    data = _stl(solid, paint)
    m, problem = solid_of(*read_stl(data))
    if m is None or len(_bodies(m)) != len(_bodies(solid)) or abs(m.volume() - solid.volume()) > 1e-3 + 1e-5 * solid.volume():
        raise Refused(f"{name}: hình mới không ghi được thành STL kín ({problem or 'thể tích hoặc số khối bị lệch'}); dời hoặc đổi cỡ một chút rồi thử lại")
    return data


def _hits(model, part, tool, new):
    """[(solid, mm3)] in the straight pose: what the added shape runs into, as the module is after the edits. Ribs of a press peg stay below the limit."""
    more, box, out = tool - model.solids[part], np.array(tool.bounding_box()), []
    for n, g in model.solids.items():
        b = np.array(g.bounding_box())
        if n == part or max((box[:3] - b[3:]).max(), (b[:3] - box[3:]).max()) >= 0:
            continue
        k = n if n in model.parts else n[2:]
        g = g if k not in new else new[k] if n == k else new[k].mirror((1, 0, 0))
        if (v := (more ^ g).volume()) > 0.3:
            out.append((n, v))
    return out


def plan(model, edits):
    """Everything apply() would do, without writing. Raises Refused."""
    P, G, paint, ribs = Plan(), dict(model.solids), {}, []
    try:
        for e in edits:
            if not isinstance(e, dict) or e.get("op") not in ("add", "cut"):
                raise Refused("op phải là add hoặc cut")
            shape, part, op = e.get("shape"), e.get("part"), e["op"]
            size, F = sizes(shape, e.get("size", {})), _frame(e.get("frame"))
            _known(model, part)
            for n in (part, e.get("other_part") if SHAPES[shape]["two"] else None):
                if n in model.solids and n in model.parts and n not in paint:
                    m = _painted(model, n)
                    paint[n] = m and m[1]
                    G[n] = m[0] if m else G[n]
            before = dict(G)
            if shape in ("box", "cylinder"):
                tool = joints._move(_tool(shape, op, size), F)
                P.tools.append((part, op, tool))
                G[part] = G[part] + tool if op == "add" else G[part] - tool
                if abs(G[part].volume() - before[part].volume()) < 1e-3:
                    raise Refused(f"{part}: không {'thêm' if op == 'add' else 'khoét'} được gì ở chỗ này")
                G[part] = _whole(part, before[part], G[part], op)
                t, sharp = _walls(G[part], tool, op)
                if t is not None:
                    P.warnings.append(f"{part}: {'thành còn lại' if op == 'cut' else 'chỗ vừa thêm'} chỉ {comma(t)} mm, dưới {comma(WALL, 1)} mm")
                if sharp or op == "cut" and (_thin(G[part], tool, F, -1) or 1) < min(t or WALL, WALL) - 0.05:
                    P.warnings.append(f"{part}: có mép nhọn, chỗ vát mỏng dần tới gần 0 mm nên dễ mẻ. Bàn in có thể không nêu chỗ này, vì nó bỏ qua mép nhọn khi đo bề dày thành")
            else:
                _connect(model, G, e, F, size, P, ribs)
            for n in before:
                if G[n] is not before[n]:
                    P.solids[n] = G[n]
                    if load.material(model.parts[n].what) == "bought":
                        P.warnings.append(f"{n}: mô tả ghi là món mua sẵn hoặc bằng kim loại; sửa hình trên máy không đổi được món thật")
        P.files.update({n: _written(n, g, paint.get(n)) for n, g in P.solids.items()})
        for part, kind, tool in P.tools:
            if kind == "add":
                P.warnings += [f"phần thêm trên {part} chồng lên {n}: {comma(v)} mm³" for n, v in _hits(model, part, tool, P.solids)]
        P.press = [(a, b, round(float((g ^ G[b]).volume()), 4)) for a, b, g in ribs]
    except Refused as x:
        x.tools = P.tools
        raise
    P.notes, P.warnings = list(dict.fromkeys(P.notes)), list(dict.fromkeys(P.warnings))
    return P


# ------------------------------------------------------------------ the new folder
def apply(model, edits, out):
    """Write the module with the edits into the new folder `out` and return it. On any fault nothing is left there."""
    out, root = pathlib.Path(out).resolve(), model.root
    if root.is_relative_to(out) or module_around(out):
        raise ValueError(f"{out} lies in the module folder {module_around(out) or root}, which is only read")
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"{out} is not empty")
    P = plan(model, edits)
    try:
        _write(model, edits, P, out)
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        raise
    return out


def _write(model, edits, P, out):
    read = lambda n: json.loads((model.root / n).read_text(encoding="utf-8"))
    (out / "stl").mkdir(parents=True, exist_ok=True)
    try:
        man, side = read("manifest.json"), {n: read(n) for n in FILES if (model.root / n).exists()}
    except (OSError, ValueError) as e:
        raise Refused(f"không đọc được thư mục nguồn: {e}") from None
    rows = man["parts"]
    if [r["name"] for r in rows] != list(model.parts) or side.get("kinematics.json") != model.kin or side.get("build-order.json") != model.order:
        raise Refused("thư mục nguồn đã đổi từ lúc mở; hãy bấm Nạp lại")
    files = [r["file"] for r in rows]
    for r in rows:
        n, p = r["name"], model.parts[r["name"]]
        if n in P.files:
            continue
        if not p.sha:                                        # was missing when the module was opened
            continue
        to = (out / "stl" / r["file"]).resolve()
        if not to.is_relative_to(out / "stl"):
            raise Refused(f"{n}: file nằm ngoài thư mục stl")
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p.file, to)
        if hashlib.sha256(to.read_bytes()).hexdigest() != p.sha:
            raise Refused(f"{n}: file STL đã đổi từ lúc mở; hãy bấm Nạp lại")
    for r in rows + P.pins:
        n = r["name"]
        if n not in P.files:
            continue
        if n in P.solids:
            if files.count(r["file"]) > 1:                   # two parts share one STL: only this one changes
                r["file"] = f"{n}-edited.stl"
            new = dict(volume_mm3=round(P.solids[n].volume(), 1), triangles=len(P.files[n]) // 50 - 1, bodies=len(_bodies(P.solids[n])), watertight=True)
            r.update({k: v for k, v in new.items() if k in r})
        f = out / "stl" / r["file"]
        f.write_bytes(P.files[n])
        if load_solid(f, model.cache)[2]:
            raise Refused(f"{n}: file STL ghi ra không đọc lại được")
    rows += P.pins
    man["press_fits"] = _press(man.get("press_fits", []), P.press)
    man["hand_edits"] = man.get("hand_edits", []) + [{**e, "frame": np.asarray(e["frame"], float).tolist()} for e in edits]
    changed = sorted({*P.solids, *(p["name"] for p in P.pins)})
    if kin := side.get("kinematics.json"):
        for p in P.pins:                                     # a body the file does not list is told by 'link' in the manifest, for the pin as for the part
            if body := (kin.get("bodies") or {}).get(p["link"]):
                body.setdefault("parts", []).append(p["name"])
    if order := side.get("build-order.json"):
        order["not_updated_for"] = sorted({*order.get("not_updated_for", []), *changed})
    for n, d in (("manifest.json", man), *side.items()):
        (out / n).write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")


def _press(old, new):
    """Overlaps on record, more by the ribs of this edit and by nothing else."""
    rows = [list(r) for r in old]
    for a, b, v in new:
        for r in rows:
            if {r[0], r[1]} == {a, b}:
                if len(r) > 2 and isinstance(r[2], (int, float)):
                    r[2] = round(r[2] + v, 4)
                break
        else:
            rows.append([a, b, v])
    return rows

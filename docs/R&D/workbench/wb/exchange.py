"""Meshes in and out: STL, OBJ, 3MF. Units inside are mm. trimesh reads and writes 3MF only with lxml, which is not installed, so the zip and the XML are done here with the standard library.

import_mesh(path, folder): a new module folder, one part per object of the file. export(model, names, "stl" | "3mf", folder): the solids in the straight pose, right copies as shapes of their own."""
import io
import json
import pathlib
import re
import zipfile
from array import array
from xml.parsers import expat
from xml.sax.saxutils import quoteattr

import manifold3d as mf
import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components

from .model import _STL, read_mesh, read_stl, solid_of
from .server import ApiError
from .versions import empty

FORMATS = ("stl", "obj", "3mf")
UNITS = dict(micron=0.001, millimeter=1.0, centimeter=10.0, inch=25.4, foot=304.8, meter=1000.0)
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
START = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
KNOWN = ("/production/", "/material/", "/trianglesets/")     # extensions that change nothing about the shape
UNPACKED = 1 << 30                                           # bytes, all model files of one 3MF together


def bad(text):
    return ApiError(400, text)


# ------------------------------------------------------------------ in: bytes -> [(name, vertices, triangles)]
def _ascii_stl(data):
    corner = re.findall(rb"^\s*vertex\s+(\S+)\s+(\S+)\s+(\S+)\s*$", data, re.M | re.I)
    facets = len(re.findall(rb"^\s*facet\b", data, re.M | re.I))
    if not facets or len(corner) != 3 * facets or not re.search(rb"^\s*endsolid", data, re.M | re.I):
        raise bad("file STL dạng chữ không đủ dữ liệu, có thể bị cắt cụt")
    V = np.array(corner).astype(float)
    return V, np.arange(len(V)).reshape(-1, 3)


def _stl(data, name):
    whole = len(data) >= 84 and len(data) == 84 + 50 * int.from_bytes(data[80:84], "little")
    if not whole and data[:200].lstrip()[:5].lower() == b"solid":
        return [(name, *_ascii_stl(data))]
    try:
        return [(name, *read_stl(data))]
    except ValueError:
        raise bad("file STL trống, bị cắt cụt hoặc có tọa độ không phải là số") from None


def _fan(V, faces):
    """Polygons with the same number of corners -> triangles; a hollow one is cut up properly, a fan would reach across its notch."""
    F = np.array(faces)
    n = F.shape[1]
    fan = np.stack([np.repeat(F[:, :1], n - 2, 1), F[:, 1:-1], F[:, 2:]], -1)
    if n == 3:
        return fan.reshape(-1, 3)
    P = V[F] - V[F[:, :1]]
    normal = np.cross(P, np.roll(P, -1, 1)).sum(1)
    turn = np.einsum("kij,kj->ki", np.cross(P - np.roll(P, 1, 1), np.roll(P, -1, 1) - P), normal)
    hollow = (turn < -1e-9 * np.abs(turn).max(1, keepdims=True, initial=0)).any(1)
    out = [fan[~hollow].reshape(-1, 3)]
    for f, p, a in zip(F[hollow], P[hollow], normal[hollow]):
        k = np.argmax(np.abs(a))                             # flattened along the axis it faces most, the right way round
        flat = np.delete(p, k, 1) * ((1, 1) if (a[k] > 0) == (k != 1) else (-1, 1))
        t = np.asarray(mf.triangulate([flat]))
        if len(t) != n - 2:                                  # crosses itself: no better answer than the fan
            t = np.array([[0, i, i + 1] for i in range(1, n - 1)])
        out.append(f[t])
    return np.concatenate(out)


def _obj(data, name):
    V, objects, free, group, groups = [], [(name, [])], False, "", {}
    for i, line in enumerate(data.decode("utf-8", "replace").replace("\\\n", " ").replace("\\\r\n", " ").splitlines(), 1):
        w = line.split("#")[0].split()
        if not w:
            continue
        try:
            if w[0] == "v":
                x, y, z = w[1:4]
                V.append((float(x), float(y), float(z)))
            elif w[0] == "f":
                f = [int(c.split("/")[0]) for c in w[1:]]
                f = [c - 1 if c > 0 else len(V) + c for c in f]
                if len(f) < 3 or min(f) < 0 or max(f) >= len(V) or 0 in [int(c.split("/")[0]) for c in w[1:]]:
                    raise ValueError
                objects[-1][1].append(f)
                groups.setdefault(len(objects), {})[group] = 1
            elif w[0] == "o":
                objects.append((" ".join(w[1:]), []))
            elif w[0] == "g":
                group = " ".join(w[1:])
            elif w[0] in ("surf", "curv"):
                free = True
        except ValueError:
            raise bad(f"file OBJ sai ở dòng {i}: {line.strip()[:60]}") from None
    if free:
        raise bad("file OBJ có mặt cong tự do (surf), công cụ này chỉ đọc được lưới. Hãy xuất lại dạng lưới.")
    V, out = np.array(V, float).reshape(-1, 3), []
    for n, faces in objects:
        size = {}
        for f in faces:
            size.setdefault(len(f), []).append(f)
        if faces:
            used, T = np.unique(np.concatenate([_fan(V, fs) for fs in size.values()]), return_inverse=True)
            out.append((n, V[used], T.reshape(-1, 3)))
    many = [f"{objects[k - 1][0] or name} ({len(g)} nhóm: {', '.join(x or 'không tên' for x in list(g)[:6])}{' …' if len(g) > 6 else ''})" for k, g in groups.items() if len(g) > 1]
    return out, [f"File OBJ có nhiều nhóm (g) trong một khối, mỗi khối được mở thành một mảnh: {'; '.join(many[:5])}{' …' if len(many) > 5 else ''}. Muốn tách riêng, hãy xuất lại file với mỗi vật là một khối (o)."] if many else []


def _bodies(V, T):
    """(volume of the closed bodies in this mesh one by one, volume of what they fill together), or None where that says nothing"""
    V, to = np.unique(np.asarray(V, "<f4") + np.float32(0), axis=0, return_inverse=True)
    T = to[np.asarray(T)].reshape(-1, 3)
    n, name = connected_components(coo_array((np.ones(2 * len(T)), (T[:, [0, 1]].ravel(), T[:, [1, 2]].ravel())), (len(V),) * 2), directed=False)
    of = name[T[:, 0]]
    if not 2 <= len(np.unique(of)) <= 200:
        return None
    solids = [solid_of(V, T[of == b])[0] for b in np.unique(of)]
    if not all(solids) or min(s.volume() for s in solids) <= 0:                                   # open, or a hollow space inside: its volume counts as negative
        return None
    return sum(s.volume() for s in solids), mf.Manifold.batch_boolean(solids, mf.OpType.Add).volume(), len(solids)


def _matrix(text):
    """The twelve numbers of 3MF -> 4x3, for (x, y, z, 1) times it"""
    M = np.array((text or "1 0 0 0 1 0 0 0 1 0 0 0").split(), float)
    if M.shape != (12,) or not np.isfinite(M).all():
        raise ValueError(f"transform {text!r}")
    return M.reshape(4, 3)


def _model_file(data):
    """One .model of a 3MF -> (mm per unit, {id: {name, V, T, parts}}, [(id, file or "", 4x3)])"""
    objects, items, spaces, unit, now = {}, [], {}, [1.0], [None]

    def start(tag, a):
        tag = tag.rpartition(" ")[2]
        if tag == "vertex":
            now[0]["V"].extend((float(a["x"]), float(a["y"]), float(a["z"])))
        elif tag == "triangle":
            now[0]["T"].extend((int(a["v1"]), int(a["v2"]), int(a["v3"])))
        elif tag == "object":
            now[0] = objects[a["id"]] = dict(name=a.get("name", ""), V=array("d"), T=array("q"), parts=[])
        elif tag in ("component", "item"):
            path = next((v for k, v in a.items() if k.endswith("/production/2015/06 path")), "")
            (now[0]["parts"] if tag == "component" else items).append((a["objectid"], path, _matrix(a.get("transform"))))
        elif tag == "model":
            unit[0] = UNITS[a.get("unit", "millimeter")]
            for need in a.get("requiredextensions", "").split():
                if not any(k in spaces.get(need, "") for k in KNOWN):
                    raise bad(f"file 3MF cần phần mở rộng mà công cụ này chưa đọc được: {spaces.get(need, need)}")

    def no_doctype(*_):
        raise bad("file 3MF hỏng: có DOCTYPE, chuẩn 3MF cấm")
    p = expat.ParserCreate(namespace_separator=" ")
    p.StartElementHandler, p.StartDoctypeDeclHandler = start, no_doctype
    p.StartNamespaceDeclHandler = lambda prefix, uri: spaces.__setitem__(prefix, uri)
    p.Parse(data, True)
    return unit[0], objects, items


def _3mf(data, name):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            files = {"/" + i.filename.lstrip("/"): i for i in z.infolist()}
            if sum(i.file_size for n, i in files.items() if n.endswith(".model")) > UNPACKED:
                raise bad(f"file 3MF bung ra quá {UNPACKED >> 20} MB")
            rels = re.findall(rb"<[^<>]*\bRelationship\b[^<>]*>", z.read(files["/_rels/.rels"]))
            first = next(re.search(rb'Target\s*=\s*"([^"]+)"', r)[1].decode() for r in rels if START.encode() in r)
            read = {}

            def model(path):
                path = "/" + path.lstrip("/")
                if path not in read:
                    read[path] = _model_file(z.read(files[path]))
                    if read[path][0] != model(first)[0]:
                        raise ValueError("các file bên trong dùng đơn vị khác nhau")
                return read[path]
            scale, objects, items = model(first)
            out = []

            def walk(i, path, M, label, above):
                key = i, path
                if key in above:
                    raise ValueError(f"khối {i} chứa chính nó")
                o = model(path)[1][i]
                label = o["name"] or label
                if o["T"]:
                    V, T = np.array(o["V"]).reshape(-1, 3), np.array(o["T"]).reshape(-1, 3)
                    if not len(V) or T.min() < 0 or T.max() >= len(V):
                        raise ValueError(f"khối {i} có tam giác trỏ tới đỉnh không có")
                    out.append((label, (V @ M[:3] + M[3]) * scale, T[:, ::-1] if np.linalg.det(M[:3]) < 0 else T))
                for j, where, A in o["parts"]:
                    walk(j, where or path, np.vstack([A[:3] @ M[:3], A[3] @ M[:3] + M[3]]), label, above | {key})
            for i, path, M in items or [(i, "", _matrix("")) for i in objects]:
                walk(i, path or first, M, "", frozenset())
            notes = []
            if any(re.search(rb"negative_part|modifier_part|NegativeVolume|ParameterModifier", z.read(i)) for n, i in files.items() if n.startswith("/Metadata/") and n.endswith(".config") and i.file_size < UNPACKED):
                notes.append("File có khối trừ hoặc khối điều chỉnh của phần mềm cắt lớp: ở đây chúng mở ra như khối thường.")
            return out, notes
    except ApiError:
        raise
    except (zipfile.BadZipFile, expat.ExpatError, KeyError, StopIteration, ValueError, OverflowError, TypeError, RecursionError, NotImplementedError, RuntimeError) as e:
        raise bad(f"file 3MF hỏng hoặc chưa đọc được: {type(e).__name__}: {str(e)[:200]}") from None


def read(filename, data):
    """-> ([(part name, STL bytes)], notes). Raises an ApiError that says what is wrong with the file."""
    stem, _, kind = re.split(r"[\\/]", str(filename))[-1].rpartition(".")
    kind, notes = kind.lower(), []
    if kind not in FORMATS or not stem:
        raise bad("chỉ mở được file STL, OBJ và 3MF. File CAD như STEP phải xuất ra lưới trước.")
    if kind == "3mf":
        objects, notes = _3mf(data, stem)
    else:
        objects, notes = _obj(data, stem) if kind == "obj" else (_stl(data, stem), [])
        notes.append(f"File {kind.upper()} không ghi đơn vị: số trong file được hiểu là mm.")
    out, taken = [], set()
    for label, V, T in objects:
        raw = data if kind == "stl" and len(data) == 84 + 50 * len(T) else stl_bytes(V, T)          # a good binary STL stays as it is, colours too
        try:
            read_stl(raw)
        except ValueError:
            raise bad(f"khối {label or stem} có tọa độ không phải là số hoặc quá lớn") from None
        out.append((_name(label or stem, taken), raw))
        b = _bodies(V, T)
        if b and b[0] - b[1] > max(0.01, 1e-4 * b[1]):
            notes.append(f"Mảnh {out[-1][0]} gồm {b[2]} khối chồng lên nhau: chỗ chồng bị tính hai lần, thể tích đọc ra {b[0]:.0f} mm³ còn thật là {b[1]:.0f} mm³. Hãy hợp các khối lại trong phần mềm vẽ trước khi kiểm tra.")
    if not out:
        raise bad("file không có tam giác nào")
    return out, notes


def _name(text, taken):
    """A part name that is also a good file name; Windows does not tell Lid from lid."""
    n = re.sub(r"[^\w-]+", "_", text).strip("_")[:60] or "khoi"
    if re.fullmatch(r"con|prn|aux|nul|com\d|lpt\d", n, re.I):
        n += "_"
    base, i = n, 1
    while n.lower() in taken:
        i += 1
        n = f"{base}_{i}"
    taken.add(n.lower())
    return n


def write_module(parts, filename, out):
    """parts: [(name, STL bytes)] -> a module folder with manifest.json and stl/. Without kinematics and build order: nothing in the file tells them."""
    out = empty(out)
    (out / "stl").mkdir(parents=True, exist_ok=True)
    for n, raw in parts:
        (out / "stl" / f"{n}.stl").write_bytes(raw)
    rows = [dict(file=f"{n}.stl", name=n, colour="light", link="Mảnh nhập", kind="imported", module="imported", what=f"nhập từ file {filename}", copies=1, triangles=(len(raw) - 84) // 50) for n, raw in parts]
    (out / "manifest.json").write_text(json.dumps(dict(note="Imported mesh, positions as in the file, mm", parts=rows), indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def import_mesh(path, out):
    """Open an STL, OBJ or 3MF file as a new module in the new or empty folder `out` -> that folder. A mesh that is not watertight comes in; Model.load names it as not testable."""
    path = pathlib.Path(path)
    return write_module(read(path.name, path.read_bytes())[0], path.name, empty(out))


# ------------------------------------------------------------------ out
def stl_bytes(V, T):
    a = np.zeros(len(T), _STL)
    with np.errstate(over="ignore", invalid="ignore"):       # what does not fit is found by read_stl
        a["v"] = np.asarray(V, "<f4")[T]
        n = np.cross(a["v"][:, 1] - a["v"][:, 0], a["v"][:, 2] - a["v"][:, 0]).astype(float)
        a["n"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    return bytes(80) + len(a).to_bytes(4, "little") + a.tobytes()


def chosen(model, names):
    """[(solid, part, mirrored)] of the solids asked for, None = all. Raises if one does not exist or has no shape."""
    every = {s: (s, p, m) for p in model.parts.values() for s, m in ((p.name, False), ("R_" + p.name, True))[:p.copies]}
    if names is not None and (not isinstance(names, (list, tuple)) or not all(isinstance(n, str) for n in names)):
        raise bad("names phải là danh sách tên khối")
    rows = list(every.values()) if names is None else [every.get(n) for n in dict.fromkeys(names)]
    if None in rows:
        raise bad(f"không có khối này trong cụm: {', '.join(n for n in names if n not in every)[:200]}")
    if not rows:
        raise bad("chưa chọn khối nào để xuất")
    if lost := [s for s, p, _ in rows if not _has_shape(model, p)]:
        raise bad(f"không có hình để xuất, chưa xuất gì: {', '.join(lost[:10])}")
    return rows


def _has_shape(model, p):
    try:
        return len(read_mesh(p.sha, model.cache)[1]) > 0
    except Exception:                                        # no STL file, or one that could not be read
        return False


def not_closed(model, names):
    """Solids among these whose mesh is not watertight; a slicer may fill them wrongly."""
    return [s for s, p, _ in chosen(model, names) if "not watertight" in p.problem or "no volume" in p.problem]


def triangles(model, names):
    return sum(len(read_mesh(p.sha, model.cache)[1]) for _, p, _ in chosen(model, names))


def shape(model, part, mirrored):
    V, T, _ = read_mesh(part.sha, model.cache)
    return (V * np.float32((-1, 1, 1)), T[:, ::-1]) if mirrored else (V, T)


def _xml(V, T, i, name):
    """One object. Nine digits bring a float32 back exactly."""
    yield f'<object id="{i}" type="model" name={quoteattr(name)}><mesh><vertices>\n'
    yield "".join(map('<vertex x="%.9g" y="%.9g" z="%.9g"/>\n'.__mod__, zip(*(V + np.float32(0)).T.tolist())))
    yield "</vertices><triangles>\n"
    yield "".join(map('<triangle v1="%d" v2="%d" v3="%d"/>\n'.__mod__, zip(*T.T.tolist())))
    yield "</triangles></mesh></object>\n"


def export(model, names, fmt, out):
    """Write the solids `names` (None = all, right copies "R_..." too) into the new or empty folder `out`: "stl" -> out, one <solid>.stl each; "3mf" -> out/<module>.3mf, one object each."""
    if fmt not in ("stl", "3mf"):
        raise bad("chỉ xuất được STL và 3MF")
    rows, out = chosen(model, names), empty(out)
    out.mkdir(parents=True, exist_ok=True)
    if fmt == "stl":
        taken = set()
        for s, p, m in rows:
            n, i = s, 1
            while n.lower() in taken:                        # Windows would write Lid.stl over lid.stl
                i += 1
                n = f"{s}_{i}"
            taken.add(n.lower())
            (out / f"{n}.stl").write_bytes(stl_bytes(*shape(model, p, m)))
        return out
    root = model.root
    file = out / f"{_name(root.parent.name if root.name == 'out' else root.name, set())}.3mf"
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                                          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", f'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="{START}"/></Relationships>')
        with z.open("3D/3dmodel.model", "w", force_zip64=True) as h:
            h.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{CORE}"><resources>\n'.encode())
            for i, (s, p, m) in enumerate(rows, 1):
                for text in _xml(*shape(model, p, m), i, s):
                    h.write(text.encode())
            h.write(("</resources><build>" + "".join(f'<item objectid="{i}"/>' for i in range(1, len(rows) + 1)) + "</build></model>").encode())
    return file

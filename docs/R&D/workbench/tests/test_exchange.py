"""STL, OBJ and 3MF, in and out."""
import io
import json
import pathlib
import xml.etree.ElementTree as ET
import zipfile

import manifold3d as mf
import numpy as np
import pytest
from conftest import cube_triangles, make_folder, write_stl
from test_versions import cache, fingerprint, module, page, three  # noqa: F401

from wb import api_params, exchange
from wb.model import Model
from wb.server import ApiError

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
CUBE = np.array([[x, y, z] for x in (0, 10) for y in (0, 10) for z in (0, 10)])
QUADS = [(1, 2, 4, 3), (5, 7, 8, 6), (1, 5, 6, 2), (3, 4, 8, 7), (1, 3, 7, 5), (2, 6, 8, 4)]


def obj(quads=QUADS, points=CUBE, head=""):
    return head + "".join(f"v {x} {y} {z}\n" for x, y, z in points) + "".join("f " + " ".join(map(str, q)) + "\n" for q in quads)


def mesh_xml(points=CUBE, triangles=None):
    t = triangles if triangles is not None else [t for q in QUADS for t in ((q[0] - 1, q[1] - 1, q[2] - 1), (q[0] - 1, q[2] - 1, q[3] - 1))]
    return "<mesh><vertices>" + "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in points) + "</vertices><triangles>" + "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in t) + "</triangles></mesh>"


def threemf(path, resources, build, unit='unit="millimeter"', more="", files=()):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/a.model" Id="r" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/a.model", f'<?xml version="1.0"?><model {unit} xmlns="{CORE}" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" {more}><resources>{resources}</resources><build>{build}</build></model>')
        for n, t in files:
            z.writestr(n, t)
    return path


def volumes(folder, cache):
    return {n: round(s.volume(), 3) for n, s in Model.load(folder, cache).solids.items()}


# ------------------------------------------------------------------ in
@pytest.mark.parametrize("kind", ["binary stl", "ascii stl", "obj quads", "obj negative", "3mf", "3mf cm", "3mf default unit"])
def test_a_cube_comes_in_with_1000_mm3(tmp_path, cache, kind):
    f = tmp_path / ("khối 10.3mf" if "3mf" in kind else "khối 10.obj" if "obj" in kind else "khối 10.STL")
    if kind == "binary stl":
        write_stl(f, cube_triangles())
    elif kind == "ascii stl":
        f.write_text("solid x\n" + "".join("facet normal 0 0 0\nouter loop\n" + "".join(f"vertex {x} {y:e} {z}\n" for x, y, z in t) + "endloop\nendfacet\n" for t in cube_triangles()) + "endsolid x\n")
    elif kind == "obj quads":
        f.write_text(obj(head="# x\nmtllib a.mtl\n"))
    elif kind == "obj negative":
        f.write_text(obj([[i - 9 for i in q] for q in QUADS]).replace("f ", "usemtl b\ns 1\nf "))
    else:
        s = 0.1 if "cm" in kind else 1
        threemf(f, f'<object id="1" type="model">{mesh_xml(CUBE * s)}</object>', '<item objectid="1"/>', unit={"3mf": 'unit="millimeter"', "3mf cm": 'unit="centimeter"'}.get(kind, ""))
    m = Model.load(exchange.import_mesh(f, tmp_path / "new"), cache)
    (name, part), = m.parts.items()
    assert part.testable and part.problem == "" and m.solids[name].volume() == pytest.approx(1000, abs=0.1)
    assert name == "khối_10" and part.copies == 1 and m.missing == ["kinematics.json", "build-order.json"]


def test_objects_of_a_3mf_become_parts_in_their_places(tmp_path, cache):
    """Nested parts, a mirror image, another model file: what slicers write."""
    child = f'<?xml version="1.0"?><model unit="millimeter" xmlns="{CORE}"><resources><object id="7">{mesh_xml()}</object></resources><build/></model>'
    f = threemf(tmp_path / "x.3mf", f'<object id="1" name="Lid">{mesh_xml()}</object><object id="2" name="lid"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 5"/><component objectid="7" p:path="/3D/b.model"/></components></object>',
                '<item objectid="1"/><item objectid="2" transform="2 0 0 0 1 0 0 0 1 100 0 0"/><item objectid="1" transform="-1 0 0 0 1 0 0 0 1 -50 0 0"/>', more='requiredextensions="p"', files=[("3D/b.model", child)])
    m = Model.load(exchange.import_mesh(f, tmp_path / "new"), cache)
    boxes = sorted((tuple(np.round(s.bounding_box(), 4)), round(s.volume(), 2), m.parts[n].problem) for n, s in m.solids.items())
    assert boxes == [((-60, 0, 0, -50, 10, 10), 1000, ""), ((0, 0, 0, 10, 10, 10), 1000, ""), ((100, 0, 0, 120, 10, 10), 2000, ""), ((100, 0, 5, 120, 10, 15), 2000, "")]
    assert len({p.file.name.lower() for p in m.parts.values()}) == 4                              # Lid and lid are one file on Windows


def test_a_hollow_polygon_is_filled_only_inside(tmp_path, cache):
    """An L with one six-cornered face at each end: a fan of triangles would reach across the notch."""
    L = [(0, 0), (30, 0), (30, 10), (10, 10), (10, 30), (0, 30)]
    L = L[3:] + L[:3]                                                                           # the first corner is not the lucky one
    pts = [(x, y, z) for z in (0, 5) for x, y in L]
    faces = [[6, 5, 4, 3, 2, 1], [7, 8, 9, 10, 11, 12]] + [[i + 1, (i + 1) % 6 + 1, (i + 1) % 6 + 7, i + 7] for i in range(6)]
    f = tmp_path / "l.obj"
    f.write_text(obj(faces, pts))
    m = Model.load(exchange.import_mesh(f, tmp_path / "new"), cache)
    s, = m.solids.values()
    V, T = (np.asarray(x) for x in (s.to_mesh().vert_properties[:, :3], s.to_mesh().tri_verts))
    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum() / 2
    assert s.volume() == pytest.approx(2500, abs=0.1) and area == pytest.approx(2 * 500 + 120 * 5, abs=0.1)


def test_objects_of_an_obj_become_parts(tmp_path, cache):
    f = tmp_path / "x.obj"
    f.write_text(obj(head="o one\n") + "o two/..\\x\n" + obj([[i + 8 for i in q] for q in QUADS], CUBE + 20))
    assert volumes(exchange.import_mesh(f, tmp_path / "new"), cache) == {"one": 1000, "two_x": 1000}


def test_groups_of_an_obj_stay_one_part_and_that_is_said(tmp_path):
    """Two cubes that overlap by 254 mm3 of 2000 come in as one part whose volume counts the overlap twice."""
    second = obj([[i + 8 for i in q] for q in QUADS], CUBE + (0, 0, 7.46))
    parts, notes = exchange.read("x.obj", ("g one\n" + obj() + "g two\n" + second).encode())
    assert len(parts) == 1 and any("one, two" in n for n in notes) and any("chồng" in n and "2000 mm³" in n and "1746 mm³" in n for n in notes)
    parts, notes = exchange.read("x.obj", ("o a\ng one\n" + obj() + "o b\ng two\n" + second).encode())
    assert len(parts) == 2 and not any("nhóm" in n or "chồng" in n for n in notes)               # one group each
    assert not any("chồng" in n for n in exchange.read("x.obj", (obj() + obj([[i + 8 for i in q] for q in QUADS], CUBE + 20)).encode())[1])      # apart


def test_an_open_mesh_comes_in_and_is_named_as_not_testable(tmp_path, cache):
    f = tmp_path / "open.stl"
    write_stl(f, cube_triangles()[1:])
    m = Model.load(exchange.import_mesh(f, tmp_path / "new"), cache)
    assert not m.parts["open"].testable and "not watertight" in m.parts["open"].problem and not m.solids


@pytest.mark.parametrize("name,data", [
    ("x.step", b"ISO-10303-21;"), ("x.stl", b""), ("x.stl", bytes(84)), ("x.stl", bytes(80) + b"\x05\0\0\0" + bytes(120)), ("x.stl", b"solid x\nfacet normal 0 0 0\nouter loop\nvertex 0 0 0\nvertex 1 0 0\n"),
    ("x.stl", b"solid x\nfacet normal 0 0 0\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 nan\nendloop\nendfacet\nendsolid"),
    ("x.obj", b"v 0 0 0\nv 1 0 0\nf 1 2 3\n"), ("x.obj", b"v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 0\n"), ("x.obj", b"v 0 0\nf 1 1 1\n"), ("x.obj", b"# nothing"), ("x.obj", b"v 0 0 0\nv 1 0 0\nv 0 1 1e99\nf 1 2 3\n"), ("x.3mf", b"PK no zip"),
])
def test_a_file_that_cannot_be_read_says_so(tmp_path, name, data):
    (tmp_path / name).write_bytes(data)
    with pytest.raises(ApiError) as e:
        exchange.import_mesh(tmp_path / name, tmp_path / "new")
    assert e.value.status == 400 and not (tmp_path / "new").exists()


@pytest.mark.parametrize("change", [
    dict(resources='<object id="1"><mesh><vertices/><triangles/></mesh></object>'), dict(resources=f'<object id="1">{mesh_xml(triangles=[(0, 1, 99)])}</object>'), dict(build='<item objectid="9"/>'),
    dict(resources='<object id="1"><components><component objectid="1"/></components></object>'), dict(unit='unit="parsec"'), dict(build='<item objectid="1" transform="1 0 0"/>'),
    dict(more='xmlns:b="http://schemas.microsoft.com/3dmanufacturing/beamlattice/2017/02" requiredextensions="b"'), dict(resources="<object"),
])
def test_a_3mf_that_cannot_be_read_says_so(tmp_path, change):
    f = threemf(tmp_path / "x.3mf", **{**dict(resources=f'<object id="1">{mesh_xml()}</object>', build='<item objectid="1"/>'), **change})
    with pytest.raises(ApiError) as e:
        exchange.import_mesh(f, tmp_path / "new")
    assert e.value.status == 400 and not (tmp_path / "new").exists()


def test_a_3mf_that_unpacks_to_far_too_much_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(exchange, "UNPACKED", 500)
    f = threemf(tmp_path / "x.3mf", f'<object id="1">{mesh_xml()}</object>', '<item objectid="1"/>')
    with pytest.raises(ApiError, match="MB"):
        exchange.import_mesh(f, tmp_path / "new")


def test_import_refuses_a_folder_that_is_not_empty(tmp_path):
    write_stl(tmp_path / "x.stl", cube_triangles())
    root = make_folder(tmp_path / "m")
    before = fingerprint(root)
    with pytest.raises(ApiError, match="không trống"):
        exchange.import_mesh(tmp_path / "x.stl", root)
    assert fingerprint(root) == before


# ------------------------------------------------------------------ out
@pytest.mark.parametrize("fmt", ["stl", "3mf"])
def test_out_and_in_again_keeps_the_volume_and_the_place(tmp_path, cache, fmt):
    ball = mf.Manifold.sphere(7.3, 90).translate((31.234, 5, -8)).to_mesh()
    root = module(tmp_path / "m", "a", "b", copies=2)
    write_stl(root / "stl/b.stl", np.asarray(ball.vert_properties)[:, :3][np.asarray(ball.tri_verts)])
    m = Model.load(root, cache)
    out = exchange.export(m, None, fmt, tmp_path / "out")
    got = {}
    for i, f in enumerate([out] if fmt == "3mf" else sorted(out.glob("*.stl"))):
        got.update(Model.load(exchange.import_mesh(f, tmp_path / f"in{i}"), cache).solids)
    assert set(got) == set(m.solids) == {"a", "b", "R_a", "R_b"}
    for n, s in m.solids.items():
        assert got[n].volume() == pytest.approx(s.volume(), rel=1e-3) and got[n].volume() > 0
        assert np.allclose(got[n].bounding_box(), s.bounding_box(), atol=1e-4)


def test_a_3mf_is_built_as_the_standard_says(tmp_path, cache):
    out = exchange.export(Model.load(module(tmp_path / "m", "a", "b", copies=2), cache), ["a", "R_b"], "3mf", tmp_path / "out")
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and {"[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"} == set(z.namelist())
        types, rels, model = (ET.fromstring(z.read(n)) for n in ("[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"))
    assert {e.get("Extension"): e.get("ContentType") for e in types}["model"] == "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"
    assert rels[0].get("Target") == "/3D/3dmodel.model" and rels[0].get("Type") == "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
    assert model.tag == f"{{{CORE}}}model" and model.get("unit") == "millimeter"
    objects, items = model.findall(f".//{{{CORE}}}object"), model.findall(f"{{{CORE}}}build/{{{CORE}}}item")
    assert [o.get("name") for o in objects] == ["a", "R_b"] and [i.get("objectid") for i in items] == [o.get("id") for o in objects]
    for o, side in zip(objects, (1, -1)):                                                        # the right copy lies at -x and is turned outward again
        V = np.array([[float(v.get(k)) for k in "xyz"] for v in o.iter(f"{{{CORE}}}vertex")])
        T = np.array([[int(t.get(k)) for k in ("v1", "v2", "v3")] for t in o.iter(f"{{{CORE}}}triangle")])
        assert (V[:, 0] * side).min() == 0 and np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6 == pytest.approx(1000 if side > 0 else 1331)


def test_the_lower_body_goes_out_with_its_right_copies(tmp_path, lower):
    out = exchange.export(lower, None, "stl", tmp_path / "out")
    files = sorted(out.glob("*.stl"))
    assert len(files) == 257 and len([f for f in files if f.name.startswith("R_")]) == 124
    data = (out / "R_thigh_bone.stl").read_bytes()
    from wb.model import read_stl, solid_of
    s, problem = solid_of(*read_stl(data))
    assert problem == "" and s.volume() == pytest.approx(lower.solids["thigh_bone"].volume(), rel=1e-3)
    assert np.allclose(s.bounding_box(), lower.solids["R_thigh_bone"].bounding_box(), atol=1e-4)


def test_names_that_differ_in_capitals_only_do_not_overwrite_each_other(tmp_path, cache):
    root = module(tmp_path / "m", "x", "y")
    d = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for r, n in zip(d["parts"], ("Lid", "lid")):
        r["name"] = n
    (root / "manifest.json").write_text(json.dumps(d), encoding="utf-8")
    out = exchange.export(Model.load(root, cache), None, "stl", tmp_path / "out")
    assert sorted(f.name for f in out.iterdir()) == ["Lid.stl", "lid_2.stl"] and len({f.stat().st_size and f.read_bytes() for f in out.iterdir()}) == 2


def test_an_open_part_goes_out_too_and_is_named(tmp_path, cache):
    m = Model.load(make_folder(tmp_path / "m", holes=True), cache)
    out = exchange.export(m, None, "stl", tmp_path / "out")
    assert [f.name for f in out.iterdir()] == ["cube.stl"] and exchange.not_closed(m, None) == ["cube"]


@pytest.mark.parametrize("names,fmt", [(["nope"], "stl"), (["R_a"], "stl"), ([], "stl"), (["a"], "step"), (None, None)])
def test_a_wrong_export_is_refused(tmp_path, cache, names, fmt):
    m = Model.load(module(tmp_path / "m", "a"), cache)
    with pytest.raises(ApiError):
        exchange.export(m, names, fmt, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_a_part_whose_shape_is_missing_is_not_left_out_silently(tmp_path, cache):
    root = module(tmp_path / "m", "a", "b")
    (root / "stl/b.stl").unlink()
    with pytest.raises(ApiError, match="b"):
        exchange.export(Model.load(root, cache), None, "stl", tmp_path / "out")


# ------------------------------------------------------------------ calls of the page
def test_import_opens_a_new_module_and_back(page, tmp_path):
    before = fingerprint(page.root)
    status, _, data = page.ask("POST", "/api/import?name=C%3A%5Cx%5Ckh%E1%BB%91i.obj", obj().encode())
    r = json.loads(data)
    assert status == 200 and r["parts"] == [{"name": "khối", "size_mm": [10, 10, 10], "problem": "", "testable": True}] and r["not_testable"] == [] and any("mm" in n for n in r["notes"])
    assert page.app.folder.is_relative_to((page.cache / "imports").resolve()) and page.get("/api/model")["name"].startswith("khối-")
    assert page.get("/api/versions")["back"] == "mod" and "khối.obj" in page.get("/api/params")["reason"] and "mã riêng" not in page.get("/api/params")["reason"]
    page.post("/api/versions/back")
    assert page.app.folder == page.root.resolve() and fingerprint(page.root) == before


def test_an_open_mesh_is_named_in_the_answer(page):
    write_stl(page.root.parent / "o.stl", cube_triangles()[1:])
    r = json.loads(page.ask("POST", "/api/import?name=o.stl", (page.root.parent / "o.stl").read_bytes())[2])
    assert r["not_testable"] == ["o"] and "không kín" in r["parts"][0]["problem"] and not r["parts"][0]["testable"]


def test_a_bad_import_keeps_the_old_model(page, monkeypatch):
    old = page.app.model
    assert "STL, OBJ" in page.json("POST", "/api/import?name=x.step", b"x", 400)["error"]
    page.json("POST", "/api/import?name=x.stl", b"x", 400)
    page.json("POST", "/api/import", b"x", 400)
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(page.cache) + 10)
    page.json("POST", "/api/import?name=x.obj", obj().encode(), 507)
    assert page.app.model is old and not list((page.cache / "imports").glob("*"))


@pytest.mark.parametrize("fmt,names,file,inside", [("stl", ["a", "R_b"], "zip", ["R_b.stl", "a.stl"]), ("stl", ["a"], "stl", None), ("3mf", None, "3mf", None)])
def test_export_writes_a_folder_and_offers_a_download(page, fmt, names, file, inside):
    r = page.post("/api/export", {"format": fmt, "names": names})
    assert r["solids"] == (len(names) if names else 6) and pathlib.Path(r["folder"]).is_relative_to((page.cache / "exports").resolve()) and r["not_closed"] == []
    status, head, data = page.ask("GET", r["url"])
    assert status == 200 and head["Content-Disposition"].startswith("attachment") and r["url"].endswith("." + file)
    if inside:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert sorted(z.namelist()) == inside
    elif file == "stl":
        assert len(data) == 84 + 50 * 12
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert z.read("3D/3dmodel.model").count(b"<object ") == 6


def test_what_is_bought_is_not_exported_for_printing(page):
    f = page.root / "manifest.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["parts"][1]["what"] = "ball bearing 684ZZ 4 x 9 x 4"
    f.write_text(json.dumps(d), encoding="utf-8")
    page.post("/api/reload")
    r = page.post("/api/export", {"format": "stl", "names": None})
    assert r["solids"] == 4 and r["left_out"] == ["b"] and r["bought"] == [] and not list(pathlib.Path(r["folder"]).glob("*b.stl"))
    r = page.post("/api/export", {"format": "stl", "names": ["a", "b"]})
    assert r["solids"] == 2 and r["left_out"] == [] and r["bought"] == ["b"]                     # asked for by name: it goes out and is named
    assert page.post("/api/export", {"format": "stl", "bought": True})["bought"] == ["b"]


def test_wrong_exports_and_downloads(page, monkeypatch):
    for body in ({"format": "step"}, {"format": "stl", "names": ["nope"]}, {"format": "stl", "names": "a"}, {"format": "stl", "names": [1]}, {"format": "stl", "names": []}):
        page.post("/api/export", body, 400)
    page.get("/api/exports/..%2f..%2fx/a.stl", 404)
    page.get("/api/exports/mod-20260101-000000/a.stl", 404)
    page.get("/api/exports/..%5cbuilds/a.stl", 404)
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(page.cache) + 10)
    page.post("/api/export", {"format": "stl"}, 507)
    assert not list((page.cache / "exports").glob("*"))

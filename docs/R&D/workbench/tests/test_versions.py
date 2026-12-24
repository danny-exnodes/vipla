"""Saved versions, the room they take, and the calls of the page's "Bản lưu" panel."""
import hashlib
import importlib.util
import json
import os
import pathlib
import time
from types import SimpleNamespace

import pytest
from conftest import HERE, cube_triangles, make_folder, write_stl

from wb import api_params, api_versions, exchange, shapes, versions
from wb.model import CACHE, Model, mesh_path
from wb.pairs import Engine, Store
from wb.server import ApiError


def fingerprint(folder):
    return {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(pathlib.Path(folder).rglob("*")) if f.is_file()}


def module(root, *names, copies=1):
    """A folder with one cube per name, each of another size, and a build order."""
    (root / "stl").mkdir(parents=True, exist_ok=True)
    rows = []
    for i, n in enumerate(names):
        write_stl(root / f"stl/{n}.stl", cube_triangles(10 + i))
        rows.append(dict(file=f"{n}.stl", name=n, colour="white", link="box", kind="frame", module="test", what="khối thử", copies=copies))
    (root / "manifest.json").write_text(json.dumps(dict(parts=rows)), encoding="utf-8")
    (root / "build-order.json").write_text(json.dumps(dict(order=[])), encoding="utf-8")
    (root / "sub").mkdir(exist_ok=True)
    (root / "sub/more.txt").write_text("thêm", encoding="utf-8")
    return root


@pytest.fixture
def cache(tmp_path, monkeypatch):
    """A cache of the test's own: builds, imports, exports, snapshots and shapes."""
    c = tmp_path / "cache"
    c.mkdir()
    monkeypatch.setattr(api_params, "BUILDS", c / "builds")
    return c


@pytest.fixture
def three(tmp_path, cache):
    root = module(tmp_path / "mod/out", "a", "b", "c", copies=2)
    return root, lambda: Model.load(root, cache)


# ------------------------------------------------------------------ the store
def test_a_restored_version_has_the_same_files(three, cache, tmp_path):
    root, load = three
    before = fingerprint(root)
    i = versions.snapshot(load(), "đầu tiên")
    write_stl(root / "stl/b.stl", cube_triangles(30))
    got = versions.restore(i, tmp_path / "again", cache)
    assert fingerprint(got) == before != fingerprint(root)
    assert {n: p.sha for n, p in Model.load(got, cache).parts.items()} == {n: before[f"stl/{n}.stl"] for n in "abc"}


def test_a_second_version_adds_only_the_changed_part(three, cache):
    root, load = three
    versions.snapshot(load(), "một")
    files = versions.home(cache) / "files"
    one = {f.name for f in files.iterdir()}
    versions.snapshot(load(), "một lần nữa")
    assert {f.name for f in files.iterdir()} == one                                              # nothing changed, nothing added
    write_stl(root / "stl/b.stl", cube_triangles(30))
    versions.snapshot(load(), "hai")
    new = {f.name for f in files.iterdir()} - one
    assert new == {fingerprint(root)["stl/b.stl"]}
    assert sum((files / n).stat().st_size for n in new) == (root / "stl/b.stl").stat().st_size


@pytest.mark.parametrize("make", [lambda t: (t.mkdir(), (t / "x").write_text("mine")), lambda t: t.write_text("mine")])
def test_restore_refuses_a_target_that_is_not_empty(three, cache, tmp_path, make):
    i = versions.snapshot(three[1](), "")
    make(tmp_path / "t")
    before = fingerprint(tmp_path / "t")
    with pytest.raises(ApiError, match="không trống"):
        versions.restore(i, tmp_path / "t", cache)
    assert fingerprint(tmp_path / "t") == before


def test_restore_names_a_damaged_file_and_leaves_nothing(three, cache, tmp_path):
    root, load = three
    i = versions.snapshot(load(), "")
    f = versions.home(cache) / "files" / fingerprint(root)["stl/b.stl"]
    f.write_bytes(f.read_bytes()[:-1] + b"x")
    with pytest.raises(ApiError, match="stl/b.stl"):
        versions.restore(i, tmp_path / "t", cache)
    assert not (tmp_path / "t").exists()
    f.unlink()
    with pytest.raises(ApiError, match="stl/b.stl"):
        versions.restore(i, tmp_path / "t", cache)


@pytest.mark.parametrize("harm", [lambda f: f.write_bytes(b""), lambda f: f.write_bytes(f.read_bytes()[:-1] + b"x"), lambda f: f.unlink()])
def test_saving_again_repairs_a_damaged_store(three, cache, tmp_path, harm):
    """The file was there, so it was not looked at: the version was "saved" and could never be restored."""
    root, load = three
    a = versions.snapshot(load(), "a")
    harm(versions.home(cache) / "files" / fingerprint(root)["stl/b.stl"])
    assert versions.damaged(versions.record(a, cache), cache) == ["stl/b.stl"]
    b = versions.snapshot(load(), "b")
    for i in (a, b):
        assert fingerprint(versions.restore(i, tmp_path / i, cache)) == fingerprint(root) and versions.damaged(versions.record(i, cache), cache) == []


@pytest.mark.parametrize("where", ["sub/new", "stl/new", "../new"])
def test_nothing_is_written_into_a_module(three, cache, where):
    """SPEC R8. "../new" lies beside out/, that is in the folder of the module too."""
    root, load = three
    i, before = versions.snapshot(load(), ""), fingerprint(root.parent)
    for f in (lambda: versions.restore(i, root / where, cache), lambda: exchange.export(load(), None, "stl", root / where), lambda: exchange.import_mesh(root / "stl/a.stl", root / where)):
        with pytest.raises(ApiError, match="thư mục cụm"):
            f()
    assert fingerprint(root.parent) == before


def test_a_full_store_refuses_and_names_the_largest_versions(three, cache, monkeypatch):
    root, load = three
    versions.snapshot(load(), "bản to")
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) + 1000)
    write_stl(root / "stl/b.stl", cube_triangles(30))
    versions_before = fingerprint(versions.home(cache))
    m = load()
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) + 100)
    with pytest.raises(ApiError, match="bản to") as e:
        versions.snapshot(m, "nữa")
    assert e.value.status == 507 and "MB" in str(e.value)
    assert fingerprint(versions.home(cache)) == versions_before


def test_diff_names_parts_and_other_files(three, cache):
    root, load = three
    a = versions.snapshot(load(), "a")
    module(root, "a", "b", "d", copies=2)                                                        # c is gone, d is new with c's size
    write_stl(root / "stl/b.stl", cube_triangles(30))
    (root / "build-order.json").write_text('{"order": [], "note": 1}')
    b = versions.snapshot(load(), "b")
    d = versions.diff(a, b, cache)
    assert (d["added"], d["removed"], d["changed"]) == (["d"], ["c"], ["b"])
    assert d["files"] == ["build-order.json", "manifest.json"]                                   # same shapes with another motion or order would otherwise look alike
    back = versions.diff(b, a, cache)
    assert (back["added"], back["removed"], back["changed"]) == (["c"], ["d"], ["b"])


def test_a_part_that_is_now_mirrored_counts_as_changed(tmp_path, cache):
    a = versions.snapshot(Model.load(module(tmp_path / "m", "a", "b"), cache), "")
    b = versions.snapshot(Model.load(module(tmp_path / "m", "a", "b", copies=2), cache), "")
    assert versions.diff(a, b, cache)["changed"] == ["a", "b"]


@pytest.mark.parametrize("name", ["stl/b.stl", "build-order.json", "manifest.json"])
def test_a_folder_that_changed_since_it_was_opened_is_not_saved(three, cache, name):
    """Another session rebuilds the module: what would be saved is not what the page shows."""
    root, load = three
    m = load()
    f = root / name
    if name == "manifest.json":
        d = json.loads(f.read_text(encoding="utf-8"))
        d["parts"].pop()
        f.write_text(json.dumps(d), encoding="utf-8")
    elif name == "build-order.json":
        f.write_text('{"order": [], "x": 1}')
    else:
        write_stl(f, cube_triangles(30))
    with pytest.raises(ApiError, match="Nạp lại"):
        versions.snapshot(m, "")
    assert not list(versions.home(cache).glob("*.json"))


def test_the_shape_of_a_replaced_part_is_saved_not_the_file_in_the_folder(three, cache, tmp_path):
    root, load = three
    write_stl(tmp_path / "other.stl", cube_triangles(30))
    m = load().replace("b", tmp_path / "other.stl")
    got = Model.load(versions.restore(versions.snapshot(m, ""), tmp_path / "t", cache), cache)
    assert got.parts["b"].sha == m.parts["b"].sha and got.parts["b"].sha != fingerprint(root)["stl/b.stl"]


def test_a_manifest_that_points_outside_the_folder_is_not_saved(tmp_path, cache):
    root = make_folder(tmp_path / "m")
    write_stl(tmp_path / "far.stl", cube_triangles())
    d = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    d["parts"][0]["file"] = "../../far.stl"
    (root / "manifest.json").write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(ApiError, match="ngoài thư mục"):
        versions.snapshot(Model.load(root, cache), "")


def test_delete_frees_only_what_no_other_version_uses(three, cache, tmp_path):
    root, load = three
    a = versions.snapshot(load(), "a")
    old = fingerprint(root)["stl/b.stl"]
    write_stl(root / "stl/b.stl", cube_triangles(30))
    b = versions.snapshot(load(), "b")
    versions.delete(a, cache)
    left = {f.name for f in (versions.home(cache) / "files").iterdir()}
    assert old not in left and left == set(fingerprint(root).values())
    versions.restore(b, tmp_path / "t", cache)
    with pytest.raises(ApiError):
        versions.record(a, cache)


@pytest.mark.parametrize("i", ["../x", "..", "", "20260101-000000", "files", None])
def test_an_unknown_version_is_refused(cache, tmp_path, i):
    for f in (lambda: versions.restore(i, tmp_path / "t", cache), lambda: versions.delete(i, cache), lambda: versions.diff(i, i, cache)):
        with pytest.raises(ApiError):
            f()


def test_a_damaged_record_is_named_and_costs_no_other_version_its_files(three, cache, tmp_path):
    a = versions.snapshot(three[1](), "a")
    b = versions.snapshot(three[1](), "b")
    (versions.home(cache) / f"{b}.json").write_text("{")
    good, broken = versions.records(cache)
    assert [r["id"] for r in good] == [a] and broken == [f"{b}.json"]
    versions.delete(a, cache)
    assert list((versions.home(cache) / "files").iterdir())                                      # b may still need them, nobody can tell


@pytest.mark.parametrize("harm", [lambda r: r.pop("module"), lambda r: r.pop("solids"), lambda r: r.update(files=[]), lambda r: r["files"].pop("stl/b.stl"), lambda r: r["files"].pop("manifest.json"), lambda r: r.update(values=None),
                                  lambda r: r.update(parts={"a": 1}), lambda r: r.update(id="x")])
def test_an_incomplete_record_counts_as_damaged(three, cache, tmp_path, harm):
    """Without "module" the whole list failed; without the file of a part that part came back without a shape."""
    a, b = versions.snapshot(three[1](), "a"), versions.snapshot(three[1](), "b")
    f = versions.home(cache) / f"{b}.json"
    r = json.loads(f.read_text(encoding="utf-8"))
    harm(r)
    f.write_text(json.dumps(r), encoding="utf-8")
    good, broken = versions.records(cache)
    assert [x["id"] for x in good] == [a] and broken == [f.name]
    with pytest.raises(ApiError, match="hỏng"):
        versions.restore(b, tmp_path / "t", cache)
    assert not (tmp_path / "t").exists()


# ------------------------------------------------------------------ room: one rule for everything in the cache
def old_shape(cache, sha, size, age):
    f = mesh_path(sha, cache)
    f.write_bytes(bytes(size))
    t = time.time() - age
    os.utime(f, (t, t))
    return f


def temporary(cache, kind, name, size):
    d = cache / kind / name
    (d / "out/stl").mkdir(parents=True)
    (d / api_params.MARK).write_text(json.dumps(dict(tool=api_params.TOOL)), encoding="utf-8")
    write_stl(d / "out/stl/x.stl", cube_triangles(size))
    return d, hashlib.sha256((d / "out/stl/x.stl").read_bytes()).hexdigest()


def test_orphaned_shapes_go_oldest_first_and_only_as_many_as_needed(cache, monkeypatch):
    old, mid, new = (old_shape(cache, c * 64, 1000, age) for c, age in (("1", 9000), ("2", 5000), ("3", 60)))
    monkeypatch.setattr(api_params, "LIMIT", 3000)
    assert api_params.make_room(0, cache=cache) and old.exists() and mid.exists()                # fits: nothing goes
    assert api_params.make_room(900, cache=cache)
    assert not old.exists() and mid.exists() and new.exists()
    assert not api_params.make_room(2500, cache=cache)
    assert mid.exists() and new.exists()                                                         # it would not have helped, and the last one was used a minute ago


def test_shapes_in_use_stay(cache, monkeypatch, tmp_path, three):
    root, load = three
    _, sha_build = temporary(cache, "builds", "demo-20260101-000000", 50)
    (cache / "reference/r/out/stl").mkdir(parents=True)
    write_stl(cache / "reference/r/out/stl/x.stl", cube_triangles(60))
    sha_reference = hashlib.sha256((cache / "reference/r/out/stl/x.stl").read_bytes()).hexdigest()
    saved = versions.snapshot(load(), "bản lưu")
    write_stl(root / "stl/b.stl", cube_triangles(30))
    m = load()
    with Engine(m, 1, store=cache) as engine:                                                    # what a server or a check has open, in this or another process
        for f in cache.glob("*.npz"):
            os.utime(f, (1, 1))
        mine = {f.stem for f in cache.glob("*.npz")}
        assert m.parts["b"].sha in mine and versions.record(saved, cache)["parts"]["b"][0] in mine
        for sha in (sha_build, sha_reference):
            old_shape(cache, sha, 1000, 9000)
        orphan = old_shape(cache, "f" * 64, 1000, 8000)
        store = fingerprint(versions.home(cache))
        monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 10)
        keep = [cache / "builds/demo-20260101-000000"]
        assert api_params.make_room(0, keep, cache)
        assert not orphan.exists() and {f.stem for f in cache.glob("*.npz")} == mine | {sha_build, sha_reference}
        monkeypatch.setattr(api_params, "LIMIT", 1)
        assert not api_params.make_room(0, keep, cache)
        assert fingerprint(versions.home(cache)) == store and {f.stem for f in cache.glob("*.npz")} == mine | {sha_build, sha_reference}
        assert shapes.claimed(cache)[0] == {root.resolve()}
    assert shapes.claimed(cache) == (set(), set())


def test_builds_imports_and_exports_go_oldest_first_with_their_shapes_never_a_version(cache, monkeypatch, three):
    versions.snapshot(three[1](), "giữ")
    store = fingerprint(versions.home(cache))
    d1, s1 = temporary(cache, "imports", "cube-20260101-000000", 50)
    d2, s2 = temporary(cache, "exports", "cube-20260102-000000", 60)
    d3, s3 = temporary(cache, "builds", "cube-20260103-000000", 70)
    f1, f3 = old_shape(cache, s1, 1000, 9000), old_shape(cache, s3, 1000, 9000)
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - api_params.size(d1) - 500)
    assert api_params.make_room(0, cache=cache)
    assert not d1.exists() and not f1.exists() and d2.exists() and d3.exists() and f3.exists()
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - api_params.size(d2) - api_params.size(d3) - 1000)
    assert api_params.make_room(0, cache=cache) and not d2.exists() and not d3.exists() and not f3.exists()
    assert fingerprint(versions.home(cache)) == store


def test_a_build_another_process_has_open_and_the_source_of_a_build_stay(cache, monkeypatch):
    d1, _ = temporary(cache, "builds", "x-20260101-000000", 50)
    d2, _ = temporary(cache, "imports", "y-20260102-000000", 60)
    d3, _ = temporary(cache, "builds", "z-20260103-000000", 70)
    (d3 / api_params.MARK).write_text(json.dumps(dict(tool=api_params.TOOL, source=str(d2 / "out"))), encoding="utf-8")
    make_folder(d1 / "out")
    with Engine(Model.load(d1 / "out", cache), 1, store=cache):
        monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 10)
        assert api_params.make_room(0, cache=cache)
        assert d1.exists() and d2.exists() and not d3.exists()


@pytest.mark.parametrize("kind", ["builds", "imports", "exports"])
def test_a_folder_that_is_being_filled_stays(cache, monkeypatch, three, kind):
    """No process has it open yet, so the clean-up of another one took it and the build ended with "không có out/manifest.json"."""
    root, load = three
    app = SimpleNamespace(model=load(), folder=root)
    old, _ = temporary(cache, "builds", "x-20260101-000000", 50)
    with api_versions.new_folder(kind, "mod", app, 0) as folder:
        monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 10)
        assert api_params.make_room(0, cache=cache) and folder.is_dir() and not old.exists()
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 10)
    api_params.make_room(0, cache=cache)
    assert not folder.exists()                               # finished and not open: it may go


# ------------------------------------------------------------------ calls of the page
@pytest.fixture
def page(serve, three, cache):
    """A server whose cache is the test's own."""
    root, load = three
    s = serve(root, fresh=True)
    with s.app.lock:
        s.app.engine._use(load())
    s.root, s.cache = root, cache
    return s


def test_save_change_compare_restore_and_back(page):
    before = fingerprint(page.root)
    v = page.post("/api/versions", {"label": "  trước khi sửa "})
    write_stl(page.root / "stl/b.stl", cube_triangles(30))
    after = fingerprint(page.root)
    page.post("/api/reload")
    row, = page.get("/api/versions")["versions"]
    assert row["id"] == v["id"] and row["label"] == "trước khi sửa" and row["module"] == "mod" and row["parts"] == 3 and row["same"] is False
    d = page.get(f"/api/versions/{v['id']}/diff/open")
    assert d["changed"] == ["b"] and d["added"] == d["removed"] == [] and d["shown"] == "b"      # the second of the two is what the picture shows
    r = page.post(f"/api/versions/{v['id']}/restore")
    assert page.app.folder == pathlib.Path(r["folder"]).resolve() and page.app.folder.is_relative_to((page.cache / "builds").resolve())
    assert fingerprint(page.app.folder) == before and fingerprint(page.root) == after            # a new folder; the module itself is never written to
    now = page.get("/api/versions")
    assert now["versions"][0]["same"] is True and now["back"] == "mod"
    assert page.get(f"/api/versions/{v['id']}/diff/open")["changed"] == []
    page.post("/api/versions/back")
    assert page.app.folder == page.root.resolve() and page.get("/api/versions")["back"] is None
    page.post("/api/versions/back", status=409)


def test_two_saved_versions_that_are_both_not_open(page):
    ids = []
    for size in (30, 40, 50):
        write_stl(page.root / "stl/b.stl", cube_triangles(size))
        page.post("/api/reload")
        ids.append(page.post("/api/versions", {"label": str(size)})["id"])
    assert page.get(f"/api/versions/{ids[0]}/diff/{ids[1]}")["shown"] is None                    # the page must not paint a third shape
    assert page.get(f"/api/versions/{ids[2]}/diff/{ids[0]}")["shown"] == "a"


def test_delete_and_wrong_calls(page):
    i = page.post("/api/versions", {"label": "x"})["id"]
    page.json("DELETE", f"/api/versions/{i}")
    assert page.get("/api/versions")["versions"] == []
    page.json("DELETE", f"/api/versions/{i}", status=404)
    page.post(f"/api/versions/{i}/restore", status=404)
    page.get(f"/api/versions/{i}/diff/open", 404)
    for label in (3, None, "x" * 101, "\ud800"):
        page.post("/api/versions", {"label": label}, 400)
    assert page.get("/api/versions")["versions"] == []


def test_a_changed_folder_must_be_loaded_again_first(page):
    write_stl(page.root / "stl/b.stl", cube_triangles(30))
    assert "Nạp lại" in page.post("/api/versions", {"label": ""}, 409)["error"]


def test_no_room_for_a_restored_version(page, monkeypatch):
    i = page.post("/api/versions", {"label": "x"})["id"]
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(page.cache) + 10)
    old = page.app.folder
    assert "MB" in page.post(f"/api/versions/{i}/restore", status=507)["error"]
    assert page.app.folder == old and not list((page.cache / "builds").glob("*"))


def test_a_restored_build_keeps_its_sizes_and_its_source(page):
    """Saved from a version built with other sizes: "Thông số" of the restored one shows those sizes and leads to the module."""
    b = page.cache / "builds/mod-20260101-000000"
    module(b / "out", "a", "b", "c", copies=2)
    (b / api_params.MARK).write_text(json.dumps(dict(tool=api_params.TOOL, source=str(page.root), parent=str(page.root), values={"height": 22})), encoding="utf-8")
    page.app.open(b / "out")
    i = page.post("/api/versions", {"label": "x"})["id"]
    row, = page.get("/api/versions")["versions"]
    assert row["module"] == "mod" and row["same"]
    page.post(f"/api/versions/{i}/restore")
    source, version = api_params.origin(page.app.folder)
    assert source == page.root and api_params.read(version / api_params.MARK)["values"] == {"height": 22}


def test_the_real_store_is_in_the_cache():
    assert versions.home(CACHE) == CACHE / "snapshots"


def test_comparing_while_the_folder_is_being_rebuilt_says_so(page):
    i = page.post("/api/versions", {"label": ""})["id"]
    (page.root / "manifest.json").write_text("{")
    assert "không đọc được" in page.get(f"/api/versions/{i}/diff/open", 409)["error"]
    assert page.get("/api/versions")["versions"][0]["same"] is False


def test_a_version_with_damaged_content_is_named_in_the_list(page):
    v = page.post("/api/versions", {"label": "a"})["id"]
    f = versions.home(page.cache) / "files" / fingerprint(page.root)["stl/b.stl"]
    data = f.read_bytes()
    f.write_bytes(data[:-1] + b"x")
    assert page.get("/api/versions")["versions"][0]["damaged"] == ["stl/b.stl"]
    page.post(f"/api/versions/{v}/restore", status=409)
    f.write_bytes(data)
    assert page.get("/api/versions")["versions"][0]["damaged"] == []


def test_the_list_says_how_many_temporary_versions_it_leaves_out(page, monkeypatch):
    """Older ones vanished from the list while their folders still filled the cache."""
    monkeypatch.setattr(api_versions, "RECENT", 1)
    v = page.post("/api/versions", {"label": "a"})["id"]
    assert page.get("/api/versions")["older"] == 0
    for older in (0, 1, 2):
        page.post(f"/api/versions/{v}/restore")
        s = page.get("/api/versions")
        assert (len(s["recent"]), s["older"]) == (1, older) and s["recent"][0]["open"]


def test_a_version_that_was_left_can_be_opened_again(page):
    """After "Về cụm trước" nothing led back to it."""
    page.post("/api/versions", {"label": "trước khi sửa"})
    folder = pathlib.Path(page.post(f"/api/versions/{page.get('/api/versions')['versions'][0]['id']}/restore")["folder"]).resolve()
    now = page.get("/api/versions")
    assert [(r["name"], r["open"]) for r in now["recent"]] == [("mod, bản lưu “trước khi sửa”", True)]
    page.post("/api/versions/back")
    r, = page.get("/api/versions")["recent"]
    assert not r["open"] and page.app.folder == page.root.resolve()
    page.post("/api/versions/open", {"id": r["id"]})
    assert page.app.folder == folder
    write_stl(page.root.parent / "o.stl", cube_triangles())
    page.ask("POST", "/api/import?name=o.stl", (page.root.parent / "o.stl").read_bytes())
    s = page.get("/api/versions")
    assert s["recent"][0]["name"] == "nhập từ o.stl" and s["back"] == "mod, bản lưu “trước khi sửa”"
    for i in ("builds/../../mod", "snapshots/x", "", None, "builds/nope-20260101-000000"):
        assert page.json("POST", "/api/versions/open", json.dumps({"id": i}).encode(), 404 if i and "nope" in i else 400)["error"]


def fill_results(cache, rows=3000):
    """Remembered results, about 200 bytes a row, as another program that stays open holds them"""
    s = Store(cache)
    with s.db:
        s.db.executemany("INSERT INTO memo VALUES (?, ?)", ((os.urandom(16), "x" * 200) for _ in range(rows)))
    s.db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()
    return s


def test_overgrown_results_go_before_a_build_somebody_made(cache, monkeypatch):
    """They can be calculated again, a build with edits by hand cannot"""
    build, _ = temporary(cache, "builds", "demo-20260101-000000", 50)
    s = fill_results(cache)
    monkeypatch.setattr(api_params, "FORGET", 100_000)
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 1000)
    assert api_params.make_room(0, cache=cache)
    assert build.exists() and (cache / "pairs.sqlite").stat().st_size < 50_000
    s.remember(b"k" * 16, {"new": 1})                                                            # the other program goes on
    assert s.recall([b"k" * 16]) == {b"k" * 16: {"new": 1}}
    s.close()


def test_small_results_stay(cache, monkeypatch):
    """Throwing them away at every check would make each one start from nothing"""
    s = fill_results(cache)
    monkeypatch.setattr(api_params, "LIMIT", 1000)
    assert not api_params.make_room(0, cache=cache)
    assert s.db.execute("SELECT count(*) FROM memo").fetchone() == (3000,)
    s.close()


def test_results_another_program_is_writing_are_left_alone(cache, monkeypatch):
    s = fill_results(cache)
    monkeypatch.setattr(api_params, "FORGET", 100_000)
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 1000)
    s.db.execute("BEGIN IMMEDIATE")
    s.db.execute("INSERT INTO memo VALUES (?, ?)", (b"mine", "x"))
    assert not api_params.make_room(0, cache=cache)                                              # says that it did not work
    s.db.commit()
    assert s.db.execute("SELECT count(*) FROM memo").fetchone() == (3001,)
    s.close()


def test_a_check_from_the_command_line_makes_room_too(cache, monkeypatch, three, capsys):
    spec = importlib.util.spec_from_file_location("wb_command", HERE.parent / "wb.py")
    command = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(command)
    old = old_shape(cache, "1" * 64, 50_000, 9000)
    load = Model.load
    monkeypatch.setattr(Model, "load", lambda folder: load(folder, cache))
    monkeypatch.setattr("wb.pairs.Engine", lambda model, jobs: Engine(model, 1, store=cache))
    monkeypatch.setattr(api_params, "LIMIT", 100_000_000)
    code = command.main(["check", str(three[0])])
    assert old.exists() and "note:" not in capsys.readouterr().err                               # fits: nothing goes
    monkeypatch.setattr(api_params, "LIMIT", api_params.size(cache) - 1000)
    assert command.main(["check", str(three[0])]) == code and not old.exists()
    monkeypatch.setattr(api_params, "LIMIT", 1)
    assert command.main(["check", str(three[0])]) == code                                        # a full cache does not change the verdict
    assert "more than the" in capsys.readouterr().err

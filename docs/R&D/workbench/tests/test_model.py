import time

import numpy as np
import pytest
from conftest import FIXTURES, cube_triangles, make_folder, write_stl
from wb.model import Model


def test_counts(lower):
    assert len(lower.parts) == 133 and len(lower.solids) == 257
    assert all(p.testable and not p.problem for p in lower.parts.values()) and lower.missing == []


def test_second_load_is_fast(lower_root):
    Model.load(lower_root)
    t = time.perf_counter()
    Model.load(lower_root)
    assert time.perf_counter() - t < 2.0


def test_missing_files_are_reported(tmp_path):
    m = Model.load(make_folder(tmp_path), tmp_path / "cache")
    assert m.missing == ["kinematics.json", "build-order.json"] and m.kin is None and m.order is None
    assert m.body_of("cube") == "box" and m.solids["cube"].volume() == pytest.approx(1000)


def test_open_mesh_is_not_testable(tmp_path):
    m = Model.load(make_folder(tmp_path, holes=True), tmp_path / "cache")
    p = m.parts["cube"]
    assert not p.testable and "watertight" in p.problem and "cube" not in m.solids
    again = Model.load(tmp_path, tmp_path / "cache").parts["cube"]                       # the cache must not hide it
    assert not again.testable and again.problem == p.problem


def test_inside_out_mesh_is_flipped_and_named(tmp_path):
    write_stl(make_folder(tmp_path) / "stl/cube.stl", cube_triangles()[:, ::-1])
    for _ in range(2):                                                                   # fresh, then from the cache
        m = Model.load(tmp_path, tmp_path / "cache")
        assert m.solids["cube"].volume() == pytest.approx(1000)
        assert m.parts["cube"].testable and "inside-out" in m.parts["cube"].problem


@pytest.mark.parametrize("data", [None, b"", b"solid cube", bytes(80) + b"\x09\0\0\0"])
def test_unreadable_file_does_not_stop_the_load(tmp_path, data):
    f = make_folder(tmp_path) / "stl/cube.stl"
    f.unlink() if data is None else f.write_bytes(data)
    p = Model.load(tmp_path, tmp_path / "cache").parts["cube"]
    assert not p.testable and p.problem


def test_changed_file_is_not_read_from_the_cache(tmp_path):
    root = make_folder(tmp_path)
    a = Model.load(root, tmp_path / "cache")
    write_stl(root / "stl/cube.stl", cube_triangles(20.0))
    b = Model.load(root, tmp_path / "cache")
    assert a.parts["cube"].sha != b.parts["cube"].sha and b.solids["cube"].volume() == pytest.approx(8000)


def test_right_side_names_and_shape(lower):
    assert "R_thigh_bone" in lower.solids and "R_pelvis_frame" not in lower.solids
    assert [lower.body_of(n) for n in ("thigh_bone", "R_thigh_bone", "roll_servo", "R_roll_servo", "pelvis_frame")] == ["thigh", "R_thigh", "pelvis", "pelvis", "pelvis"]
    a, b = (np.array(lower.solids[n].bounding_box()) for n in ("thigh_bone", "R_thigh_bone"))
    assert np.allclose(b, [-a[3], a[1], a[2], -a[0], a[4], a[5]], atol=1e-4)


def test_replace_changes_one_part_only(lower):
    old = lower.parts["buttock_rim"].sha
    new = lower.replace("buttock_rim", FIXTURES / "buttock_rim-loose-hook.stl")
    assert new.parts["buttock_rim"].sha != old == lower.parts["buttock_rim"].sha
    changed = {n for n in lower.solids if new.solids[n] is not lower.solids[n]}
    assert changed == {"buttock_rim", "R_buttock_rim"} and set(new.solids) == set(lower.solids)

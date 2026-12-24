"""Light shapes: python -m pytest "docs/R&D/workbench/tests/test_light.py" """
import gzip
import json
import struct

import numpy as np
import pytest
from manifold3d import Manifold

from wb import api_light as L


def unpacked(b, h):
    """What js/light.js does with the bytes of one shape -> corners in mm, normals, triangles"""
    v, t, a = h["v"], h["t"], np.frombuffer(b, np.uint8).astype(np.int64)
    row = lambda at, n: a[at:at + n] + (a[at + n:at + 2 * n] << 8)
    p = np.stack([np.cumsum(row(2 * i * v, v)) & 0xFFFF for i in range(3)], 1)
    o = np.stack([row((6 + 2 * i) * v, v) for i in range(2)], 1) / 2047.5 - 1
    z = 1 - np.abs(o).sum(1)
    xy = np.where(z[:, None] < 0, (1 - np.abs(o[:, ::-1])) * np.where(o < 0, -1, 1), o)
    n = np.c_[xy, z]
    c, at = a[10 * v:], 3 * t
    back, new, T = c[:at] + (c[at:2 * at] << 8) + (c[2 * at:3 * at] << 16), 0, []
    for k in back:
        T.append(new - k)
        new += k == 0
    assert new == v, "every corner is used, in the order of its number"
    return np.array(h["origin"]) + h["step"] * p, n / np.linalg.norm(n, axis=1, keepdims=True), np.array(T).reshape(-1, 3)


def mesh(m):
    q = m.to_mesh()
    return np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts)


SHAPES = dict(
    ball=Manifold.sphere(10, 128), box=Manifold.cube([8, 5, 3]), pin=Manifold.cylinder(20, 1.5, 1.5, 96),
    plate=Manifold.cube([60, 40, 2]) - Manifold.cylinder(9, 3, 3, 90).translate([20, 15, -2]) - Manifold.cylinder(9, 0.4, 0.4, 60).translate([40, 20, -2]),
)


@pytest.mark.parametrize("name", SHAPES)
@pytest.mark.parametrize("mm", L.LEVELS.values())
def test_the_page_gets_the_shape_that_was_packed(name, mm):
    V, T = mesh(SHAPES[name])
    s = L.light(V, T, mm)
    h = dict(v=len(s["p"]), t=len(s["t"]), origin=s["origin"].tolist(), step=s["step"])
    b = L.block(s)
    assert len(b) == 10 * h["v"] + 9 * h["t"]
    p, n, t = unpacked(b, h)
    assert (t == s["t"]).all() and (t >= 0).all() and (t < len(p)).all()
    assert np.abs(p.min(0) - V.min(0)).max() < mm + 0.02 and np.abs(p.max(0) - V.max(0)).max() < mm + 0.02
    g, w = L.corners(p, t)
    big = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1) > 0.05
    assert ((n[t] * g[:, None]).sum(2)[big] > 0).all(), "no normal points into the solid"


def test_triangles_that_fall_flat_leave_no_corner_behind():
    """0.01 mm is the grid: two of these corners become one, the triangle between them goes, and what is left must still be numbered without a gap"""
    V = np.array([[0, 0, 0], [0.001, 0, 0], [5, 0, 0], [0, 5, 0], [0, 0, 5]], float)
    T = np.array([[0, 1, 4], [0, 3, 2], [0, 4, 3], [2, 3, 4]])
    s = L.light(V, T, 0.2)
    unpacked(L.block(s), dict(v=len(s["p"]), t=len(s["t"]), origin=[0, 0, 0], step=s["step"]))
    assert len(s["t"]) == 3 and set(s["t"].ravel()) == set(range(len(s["p"])))


def test_a_ball_is_smooth_and_an_edge_is_sharp():
    V, T = mesh(SHAPES["ball"])
    s = L.light(V, T, 0.2)
    p, n, _ = unpacked(L.block(s), dict(v=len(s["p"]), t=len(s["t"]), origin=s["origin"].tolist(), step=s["step"]))
    assert len(s["t"]) < len(T) / 4
    assert ((p / np.linalg.norm(p, axis=1, keepdims=True) * n).sum(1) > np.cos(np.radians(4))).all()            # as if every point still lay on the exact ball
    V, T = mesh(SHAPES["box"])
    s = L.light(V, T, 0.2)
    _, n, _ = unpacked(L.block(s), dict(v=len(s["p"]), t=len(s["t"]), origin=[0, 0, 0], step=s["step"]))
    assert len(n) == 24 and (np.sort(np.abs(n), 1)[:, 2] > 0.999).all()                                        # three normals at every corner, none in between


def test_the_pack_is_one_stream_that_says_what_is_in_it():
    rows = []
    for sha, name in (("a" * 64, "box"), ("b" * 64, "plate")):
        s = L.light(*mesh(SHAPES[name]), 0.2)
        rows.append((sha, dict(v=len(s["p"]), t=len(s["t"]), origin=s["origin"].tolist(), step=s["step"]), L.block(s)))
    raw = gzip.decompress(L.pack(rows))
    n = struct.unpack("<I", raw[:4])[0]
    head = json.loads(raw[4:4 + n])
    assert n % 4 == 0 and [h["sha"][0] for h in head["shapes"]] == ["a", "b"]
    assert len(raw) == 4 + n + sum(10 * h["v"] + 9 * h["t"] for h in head["shapes"])

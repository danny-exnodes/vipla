"""Section, gap and the ways out for the exploded view, against shapes with known sizes and against a second way of calculating."""
import json
import time

import manifold3d as mf
import numpy as np
import pytest
from conftest import write_stl

from wb.kin import S as MIRROR

X, Y, Z = np.eye(3).tolist()


def tri(solid):
    m = solid.to_mesh()
    return np.asarray(m.vert_properties)[:, :3][np.asarray(m.tri_verts)]


def folder(root, solids, order=None):
    (root / "stl").mkdir(parents=True)
    rows = []
    for name, (solid, copies) in solids.items():
        write_stl(root / f"stl/{name}.stl", tri(solid) if isinstance(solid, mf.Manifold) else solid)
        rows.append(dict(file=f"{name}.stl", name=name, colour="white", link="box", copies=copies))
    (root / "manifest.json").write_text(json.dumps(dict(parts=rows)), encoding="utf-8")
    if order:
        (root / "build-order.json").write_text(json.dumps(dict(order=order)), encoding="utf-8")
    return root


def cube(x=0.0, size=10.0):
    return mf.Manifold.cube([size] * 3).translate((x, 0, 0))


@pytest.fixture(scope="module")
def blocks(serve, tmp_path_factory):
    tube = mf.Manifold.cube([20, 20, 10]) - mf.Manifold.cube([8, 8, 30]).translate((3, 4, -5))
    pin = mf.Manifold.cube([4, 4, 10]).translate((5, 6, 0))                      # stands in the hole
    away = lambda s: s.translate((0, 100, 0))
    return serve(folder(tmp_path_factory.mktemp("blocks") / "m", dict(
        a=(cube(), 1), b=(cube(10.3), 1), c=(cube(9), 1), far=(cube(60), 1), tube=(away(tube), 1), pin=(away(pin), 1), side=(cube(30).translate((0, 200, 0)), 2), open=(tri(cube(200))[1:], 1)),
        [dict(step="1", parts=["a"], way_out_world=[0, 0, 2]), dict(step="2", parts=["a", "b"], way_out_world=[1, 0, 0]), dict(step="3", parts=["side"], way_out_world=[1, 0, 0]),
         dict(step="4", parts=["c"])]))


def cut(site, normal, offset, q=None, **more):
    r = site.post("/api/section", dict(q=q or {}, normal=normal, offset=offset, **more))
    return r, {s["name"]: s for s in r["solids"]}


def faces(s):
    """Corners of the filled triangles in the plane: n x 3 x 2."""
    return np.array([p for o in s["outlines"] for p in o])[np.array(s["triangles"])]


def filled(s):
    T = faces(s)
    a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    return (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2


def covers(s, p):
    T = faces(s)
    e = np.roll(T, -1, 1) - T
    d = np.asarray(p) - T
    return bool(((e[..., 0] * d[..., 1] - e[..., 1] * d[..., 0]) > 0).all(1).any())


# ------------------------------------------------------------------ section
@pytest.mark.parametrize("z", [0, 5])
def test_cube_has_its_area(blocks, z):
    assert cut(blocks, Z, z)[1]["a"]["area"] == pytest.approx(100, abs=0.01)


def test_hole_stays_open_and_a_part_in_it_is_filled(blocks):
    r, s = cut(blocks, Z, 5)
    F = np.array(r["frame"])
    at = lambda x, y: (np.linalg.inv(F) @ [x, 100 + y, 5, 1])[:2]
    assert len(s["tube"]["outlines"]) == 2 and s["tube"]["area"] == pytest.approx(400 - 64, abs=0.01)
    assert (filled(s["tube"]) >= -1e-9).all() and filled(s["tube"]).sum() == pytest.approx(336, abs=0.01)
    assert covers(s["tube"], at(1.3, 1.2)) and not covers(s["tube"], at(7.1, 8.2))
    assert covers(s["pin"], at(7.1, 8.2))


def test_frame_is_a_right_handed_one_on_the_plane(blocks):
    n = np.array([1, 2, -3]) / np.sqrt(14)
    r, _ = cut(blocks, [2, 4, -6], 1.5)                                           # any length; the offset is in mm along the unit normal
    F = np.array(r["frame"])
    assert np.allclose(F[:3, 2], n) and np.linalg.det(F[:3, :3]) == pytest.approx(1) and F[:3, 3] @ n == pytest.approx(1.5)


def test_only_what_is_asked_for_is_cut_and_an_open_mesh_is_named(blocks):
    r, s = cut(blocks, Z, 5, solids=["b", "open"])
    assert list(s) == ["b"] and r["not_testable"] == ["open"]
    assert cut(blocks, Z, 5)[0]["not_testable"] == ["open"]


@pytest.mark.parametrize("body", [dict(normal=[0, 0, 0], offset=0), dict(normal=[0, 1], offset=0), dict(normal=Z), dict(normal=Z, offset="1"), dict(normal=[0, 0, float("nan")], offset=0),
                                  dict(normal=Z, offset=float("inf")), dict(normal=[0, 0, 10 ** 400], offset=0), dict(normal=Z, offset=0, solids=["nobody"]), dict(normal=Z, offset=0, solids=[["a"]])])
def test_wrong_plane_is_refused(blocks, body):
    assert blocks.post("/api/section", body, 400)["error"]


def test_thigh_bone_agrees_with_split_and_project(site):
    g = site.app.model.solids["thigh_bone"]
    b = np.array(g.bounding_box())
    for n in (X, Y, Z, [1, 2, 3]):
        n = np.array(n) / np.linalg.norm(n)
        at = float(n @ (b[:3] + b[3:]) / 2) + 0.137
        _, s = cut(site, n.tolist(), at, solids=["thigh_bone"])
        thin = g.split_by_plane(n.tolist(), at)[0].split_by_plane((-n).tolist(), -(at + 0.002))[0]      # a slice 0.002 mm thick
        assert s["thigh_bone"]["area"] == pytest.approx(thin.volume() / 0.002, rel=0.01)
        assert filled(s["thigh_bone"]).sum() == pytest.approx(s["thigh_bone"]["area"], rel=1e-3)


def test_thigh_bone_agrees_with_the_shadow_of_its_cut_face(site):
    """The way named in the plan: split, then project the cut face."""
    g = site.app.model.solids["thigh_bone"]
    z = float(np.mean([g.bounding_box()[2], g.bounding_box()[5]])) + 0.137
    slab = g.split_by_plane(Z, z)[0].split_by_plane([0, 0, -1], -(z + 0.002))[0]
    assert cut(site, Z, z, solids=["thigh_bone"])[1]["thigh_bone"]["area"] == pytest.approx(slab.project().area(), rel=0.01)


def test_right_copy_in_a_bent_pose_is_cut_where_it_stands(site, mech):
    """R_ solids are mirror images moved by the matrix of the right body: compared with the mesh corners moved by hand."""
    q = {"R.knee": 60, "R.hip_pitch": 25}
    T, m = mech.pose(q), site.app.model
    for part in ("thigh_bone", "shin_bone" if "shin_bone" in m.parts else next(n for n, p in m.parts.items() if p.copies == 2 and p.body == "shin")):
        k = m.solids[part].to_mesh()
        M = T[m.body_of("R_" + part)] @ MIRROR
        V = np.asarray(k.vert_properties, float)[:, :3] @ M[:3, :3].T + M[:3, 3]
        by_hand = mf.Manifold(mf.Mesh64(V, np.asarray(k.tri_verts)[:, ::-1].astype(np.uint64)))
        at = float((V[:, 1].min() + V[:, 1].max()) / 2) + 0.137
        r, s = cut(site, Y, at, q, solids=["R_" + part])
        s = s["R_" + part]
        slab = by_hand.split_by_plane(Y, at)[0].split_by_plane([0, -1, 0], -(at + 0.002))[0]
        assert s["area"] == pytest.approx(slab.volume() / 0.002, rel=0.01) and s["area"] > 1
        F = np.array(r["frame"])
        P = np.array([p for o in s["outlines"] for p in o]) @ F[:3, :2].T + F[:3, 3]
        b = np.array(slab.bounding_box())
        assert np.allclose(P.min(0), b[:3], atol=0.01) and np.allclose(P.max(0), b[3:], atol=0.01)


# ------------------------------------------------------------------ gap
def gap(site, a, b, status=200, q=None):
    return site.post("/api/gap", dict(q=q or {}, a=a, b=b), status)


def test_gap_and_overlap_of_cubes(blocks):
    r = gap(blocks, "a", "b")
    assert len(r.pop("points")) == 2                         # where they lie: test_gap_shows_its_narrowest_place
    assert r == dict(q={}, reasons={}, a="a", b="b", gap_mm=pytest.approx(0.3, abs=0.001), mm3=0, beyond=False)
    r = gap(blocks, "a", "c")
    assert r["mm3"] == pytest.approx(100, abs=0.01) and r["gap_mm"] == 0


def test_a_gap_over_20_mm_is_told_as_such(blocks):
    r = gap(blocks, "a", "far")
    assert r["beyond"] is True and r["gap_mm"] == 20


@pytest.mark.parametrize("a, b", [("a", "a"), ("a", "nobody"), ("a", "open"), ("a", None), ("a", ["b"])])
def test_gap_of_what_cannot_be_measured_is_refused(blocks, a, b):
    assert gap(blocks, a, b, 400)["error"]


def test_gap_follows_the_pose_and_is_the_same_on_both_sides(site):
    n = next(n for n, p in site.app.model.parts.items() if p.copies == 2 and p.body == "shin")
    left, right = gap(site, "thigh_bone", n, q={"L.knee": 70}), gap(site, "R_thigh_bone", "R_" + n, q={"R.knee": 70})
    assert left["gap_mm"] == pytest.approx(right["gap_mm"], abs=1e-3) and left["mm3"] == pytest.approx(right["mm3"], abs=1e-3)


def test_large_parts_close_together_answer_quickly(site):
    """A search of 20 mm at once takes 15 s here and holds up every other call. Measured: 0.05 s."""
    t = time.perf_counter()
    r = gap(site, "thigh_bone", "knee_link")
    assert r["gap_mm"] == pytest.approx(0.6424, abs=0.001) and time.perf_counter() - t < 5


# ------------------------------------------------------------------ ways out
def test_way_is_the_last_one_when_taking_apart(blocks):
    """a goes on b first, then both go in together. Taken apart, a leaves last, and upwards."""
    w = blocks.get("/api/explode")["ways"]
    assert w["a"] == dict(way=[0, 0, 1], step=0) and w["b"] == dict(way=[1, 0, 0], step=1) and w["side"]["way"] == [1, 0, 0]
    assert w["c"] == dict(way=None, step=3) and "tube" not in w


def test_ways_of_the_lower_body(site):
    w = site.get("/api/explode")["ways"]
    assert len(w) == 131 and all(v["way"] is None or np.linalg.norm(v["way"]) == pytest.approx(1) for v in w.values())
    assert sum(v["way"] is not None for v in w.values()) > 90


# ------------------------------------------------------------------ where the gap is
def test_gap_shows_its_narrowest_place(blocks):
    r = blocks.post("/api/gap", dict(q={}, a="a", b="b"))
    p, q = np.array(r["points"])
    assert r["gap_mm"] == pytest.approx(0.3, abs=1e-3)
    assert p[0] == pytest.approx(10, abs=0.02) and q[0] == pytest.approx(10.3, abs=0.02) and np.allclose(p[1:], q[1:], atol=0.05)


def test_overlap_shows_its_place(blocks):
    p, q = np.array(blocks.post("/api/gap", dict(q={}, a="a", b="c"))["points"])
    assert np.array_equal(p, q) and np.allclose(p, (9.5, 5, 5), atol=0.02)


def test_no_place_beyond_the_reach(blocks):
    assert blocks.post("/api/gap", dict(q={}, a="a", b="far"))["points"] is None


def test_narrowest_place_of_real_parts_in_a_bent_pose(site, mech, lower):
    """The two points lie on the two parts, as far apart as the gap, seen in the world."""
    q = {"R.knee": 40}
    for a, b in (("R_thigh_bone", "R_knee_link"), ("thigh_bone", "thigh_gold")):
        r = site.post("/api/gap", dict(q=q, a=a, b=b))
        T = mech.pose(q)
        P = np.array(r["points"])
        assert np.linalg.norm(P[0] - P[1]) == pytest.approx(r["gap_mm"], abs=0.05)
        for n, p in zip((a, b), P):
            dot = mf.Manifold.sphere(0.001, 8).translate(tuple(np.linalg.inv(T[lower.body_of(n)])[:3] @ [*p, 1]))
            assert lower.solids[n].min_gap(dot, 1) < 0.04 or (lower.solids[n] ^ dot).volume() > 0


# ------------------------------------------------------------------ hole and pin
ROUND = 64


def turned(solid):
    """Not along an axis of the world, as most holes of the legs."""
    return solid.rotate((20, 35, 10)).translate((5, -7, 9))


def rim_plate():
    """10 mm plate with a 3.1 hole whose rims are rounded to 3.7, a 2.0 hole, a slot 4 wide, a hexagonal hole and a 5 mm boss with a 4.4 hole."""
    c = lambda d, z0, z1, x=0.0, top=None: mf.Manifold.cylinder(z1 - z0, d / 2, (top or d) / 2, ROUND).translate((x, 0, z0))
    g = mf.Manifold.cube((60, 16, 10)).translate((-20, -8, 0)) + c(5, 9, 14, 22)
    g = g - c(3.1, -1, 11) - c(3.1, 9.7, 10.01, 0, 3.72) - c(3.72, -0.01, 0.3, 0, 3.1) - c(2, -1, 11, 8) - c(4.4, 5, 15, 22)
    g = g - mf.Manifold.batch_hull([c(4, -1, 11, -14), c(4, -1, 11, -10)])
    return g - mf.Manifold.cylinder(12, 2, 2, 6).translate((32, 0, -1))


@pytest.fixture(scope="module")
def plate(serve, tmp_path_factory):
    return serve(folder(tmp_path_factory.mktemp("plate") / "m", dict(plate=(turned(rim_plate()), 2))))


def on(points, right=False):
    """Points of the plate as drawn -> as saved."""
    m = mf.Manifold.sphere(0.01, 4)
    out = []
    for p in points:
        b = np.array(turned(m.translate(tuple(map(float, p)))).bounding_box())
        out.append(((b[:3] + b[3:]) / 2 * ((-1, 1, 1) if right else 1)).tolist())
    return out


def ring(d, z, x=0.0, at=(10, 130, 250)):
    return [(x + d / 2 * np.cos(np.radians(t)), d / 2 * np.sin(np.radians(t)), z) for t in at]


def bore(site, points, reach=0.5, right=False, solid="plate"):
    return site.post("/api/bore", dict(solid="R_" * right + solid, points=on(points, right), reach=reach))


@pytest.mark.parametrize("right", [False, True])
@pytest.mark.parametrize("points", [ring(3.72, 10), ring(3.9, 10), ring(3.3, 9.8), ring(3.1, 5), [*ring(3.72, 10)[:2], ring(3.72, 0)[2]], ring(4.6, 10), [ring(3.1, z)[i] for i, z in enumerate((2, 8, 5))]],
                         ids=["rim", "beside", "on the round edge", "wall", "both ends", "well beside", "three depths"])
def test_hole_is_measured_at_its_wall_not_at_its_rim(plate, points, right):
    """The clicks land on the rounded edge or beside it. A moving gap is 0.3 mm, so a reading that is 0.1 mm wrong is useless."""
    r = bore(plate, points, right=right)
    assert r["found"] and r["hole"] and r["diameter"] == pytest.approx(3.1, abs=0.005)
    assert np.allclose(np.cross(r["axis"], np.subtract(*on([(0, 0, 1), (0, 0, 0)], right))), 0, atol=1e-3)
    d = np.subtract(r["centre"], on([(0, 0, 0)], right)[0])
    assert np.linalg.norm(np.cross(d, r["axis"])) < 0.01                                          # the drawn circle lies in the hole


def test_boss_and_hole_side_by_side(plate):
    """A thin tube wall: what was clicked counts, the other wall near it is named."""
    r = bore(plate, ring(5, 12, 22))
    assert r["found"] and not r["hole"] and r["diameter"] == pytest.approx(5, abs=0.005) and r["others"] == [4.4]
    r = bore(plate, ring(4.4, 12, 22))
    assert r["hole"] and r["diameter"] == pytest.approx(4.4, abs=0.005) and r["others"] == [5.0]


def test_round_end_of_a_slot(plate):
    r = bore(plate, ring(4, 5, -14, at=(100, 180, 260)))
    assert r["found"] and r["diameter"] == pytest.approx(4, abs=0.005)


@pytest.mark.parametrize("points", [[(-14, 5, 10), (3, 6, 10), (30, -6, 10)], ring(4, 5, 32, at=(0, 120, 240)), [(0, 1.55, 5), (8, 1, 5), (-12, 2, 5)], ring(9, 10)], ids=["flat face", "hexagon", "three holes", "far beside"])
def test_no_round_wall_is_said(plate, points):
    r = bore(plate, points)
    assert not r["found"] and "thành tròn" in r["reason"]


def test_hole_of_the_knee_link(site, lower):
    """The finding: 3.24 to 3.44, once 46.5, was shown for this remeshed hole with a rounded rim. A section of the shape gives 3.11 to 3.12, the maker's text 3.1."""
    axis = np.array(lower.kin["joints"]["knee_servo_shaft"]["axis"], float)
    axis /= np.linalg.norm(axis)
    x = np.cross(axis, [0, 0, 1.0])
    x /= np.linalg.norm(x)
    F, g = np.stack([x, np.cross(axis, x), axis]), lower.solids["knee_link"]
    h = np.asarray(g.to_mesh().vert_properties, float)[:, :3] @ axis
    cut = lambda at: [np.asarray(p) for p in g.transform(np.c_[F, [0, 0, -at]]).slice(0).to_polygons()]
    holes = [(p.min(0) + p.max(0)) / 2 for p in cut((h.min() + h.max()) / 2) if 3 < np.ptp(p, 0).max() < 3.3]
    assert len(holes) == 2
    for middle in holes:
        for off in (1.56, 1.85, 2.0, 2.3):                   # on the wall, on the edge, beside the hole, and half way to the round outside of 6 mm
            for at in ((h.min() + h.max()) / 2,) if off == 1.56 else (h.min(), h.max()):
                P = [(F.T @ [middle[0] + off * np.cos(t), middle[1] + off * np.sin(t), at]).tolist() for t in np.radians((10, 140, 260))]
                r = site.post("/api/bore", dict(solid="knee_link", points=P, reach=0.8))
                if off == 2.3 and not r["hole"]:             # nobody can know which one is meant: then the hole must be named beside the other
                    assert r["diameter"] == pytest.approx(6, abs=0.02) and r["others"] == [pytest.approx(3.12, abs=0.02)]
                else:
                    assert r["hole"] and r["diameter"] == pytest.approx(3.12, abs=0.02), (off, r)


@pytest.mark.parametrize("change", [dict(solid="no"), dict(solid=None), dict(points=[[0, 0, 0]]), dict(points=[[0, 0, 0]] * 2 + [[0, 0, "1"]]), dict(points=[[0, 0, 10**400]] * 3), dict(reach="1"), dict(reach=-1), dict(points=5)])
def test_wrong_bore_question_is_400(plate, change):
    plate.post("/api/bore", {**dict(solid="plate", points=on(ring(3.1, 5)), reach=0.5), **change}, 400)


def test_the_same_point_three_times_is_still_that_wall(plate):
    """No circle goes through it, but the wall it lies on has one."""
    assert bore(plate, [ring(3.1, 5)[0]] * 3)["diameter"] == pytest.approx(3.1, abs=0.005)

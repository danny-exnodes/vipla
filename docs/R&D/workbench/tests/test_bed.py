"""Print bed: thin walls, faces that look down, which way up, packing, printer size, and the calls of the page."""
import itertools
import json
import math

import manifold3d as mf
import numpy as np
import pytest
from conftest import HERE, make_folder

from wb import api_bed, bed

KEPT = api_bed.ENTERED                                       # before any test changes it
box, cylinder = mf.Manifold.cube, mf.Manifold.cylinder
I = np.eye(3)


def plate(t, size=20.0):
    """A block with a wall of thickness t standing on it, 10 mm high."""
    return box((size, size, 5)) + box((size, t, 12)).translate((0, 8, 3))


def prism(points, length):
    return mf.CrossSection([points]).extrude(length)


# ------------------------------------------------------------------ thin places
def test_a_wall_of_0_4_is_found_and_one_of_0_8_is_not():
    spots = bed.thin_spots(plate(0.4))
    assert spots and abs(spots[0]["mm"] - 0.4) < 0.01
    x, y, z = spots[0]["point"]
    assert 0 <= x <= 20 and 5 <= z <= 15 and min(abs(y - 8), abs(y - 8.4)) < 1e-3, "the point lies on the wall itself"
    assert bed.thin_spots(plate(0.8)) == []
    assert bed.thin_spots(plate(0.8), limit=1.0), "the limit is the caller's"


def test_a_wall_of_exactly_the_limit_is_allowed():
    assert bed.thin_spots(plate(0.6)) == []
    assert bed.thin_spots(plate(0.55))


def test_both_sides_of_one_wall_are_one_spot():
    assert len(bed.thin_spots(plate(0.4))) == 1


def round_rim():
    """0.8 mm plate whose rim is a half circle."""
    a = np.linspace(-math.pi / 2, math.pi / 2, 24)
    return prism([(0, -0.4), *[(10 + 0.4 * math.cos(t), 0.4 * math.sin(t)) for t in a], (0, 0.4)], 20)


SOUND = {
    "cube": box((10, 10, 10)), "ball": mf.Manifold.sphere(3, 64), "needle tip": cylinder(10, 4, 0, 64), "wedge of 40 degrees": prism([(0, 0), (12, 0), (12, 12 * math.tan(math.radians(40)))], 15),
    "corner of three slopes": mf.Manifold.tetrahedron().scale((5, 5, 5)), "plate with a round rim": round_rim(),
    "crush rib": cylinder(10, 3, 3, 64) + box((0.3, 0.3, 10)).translate((2.9, -0.15, 0)), "chamfer": box((10, 10, 10)).trim_by_plane((-1, -1, 0), -19.7),
}


@pytest.mark.parametrize("name", SOUND)
def test_edges_corners_and_round_rims_are_no_thin_walls(name):
    r = bed.thickness(SOUND[name])
    assert r["spots"] == [], r["spots"][:3]
    if name in ("wedge of 40 degrees", "needle tip", "corner of three slopes", "crush rib"):
        assert r["edges"] > 0, "the plain rays are not fooled here, so this case shows nothing"


THIN = {
    "rod 0.5": (box((10, 10, 3)) + cylinder(8, 0.25, 0.25, 32).translate((5, 5, 2)), 0.5), "tongue 0.4 x 1": (box((10, 10, 3)) + box((0.4, 1, 6)).translate((5, 5, 2)), 0.4),
    "low lip, 0.4 x 1": (box((10, 10, 3)) + box((10, 0.4, 1)).translate((0, 5, 3)), 0.4),
    "floor of a blind hole": (box((10, 10, 5)) - cylinder(10, 2, 2, 48).translate((5, 5, 0.35)), 0.35), "wall between two bores": (box((20, 10, 8)) - cylinder(20, 2, 2, 64).translate((7, 5, -5)) - cylinder(20, 2, 2, 64).translate((11.4, 5, -5)), 0.4),
    "corner of a pocket near a slope": (prism([(0, 0), (20, 0), (20, 4), (14, 10), (0, 10)], 15) - box((17, 1.505, 30)).translate((-1, 6, -5)), 0.35),
}


@pytest.mark.parametrize("name", THIN)
def test_real_thin_places_of_other_shapes_are_found(name):
    solid, mm = THIN[name]
    spots = bed.thin_spots(solid)
    assert spots, "nothing found"
    assert abs(spots[0]["mm"] - mm) < 0.04


def test_the_answer_says_how_many_samples_there_were():
    r = bed.thickness(plate(0.8))
    assert r["samples"] >= 4000 and 0 < r["spacing"] < 1
    assert bed.thickness(box((60, 60, 60)))["samples"] > r["samples"], "a larger surface gets more"


# ------------------------------------------------------------------ faces that look down
def table():
    """A foot of 4 x 4 x 10 under a top of 20 x 20 x 2."""
    return box((4, 4, 10)).translate((8, 8, 0)) + box((20, 20, 2)).translate((0, 0, 10))


def test_overhang_is_what_looks_down_and_does_not_lie_on_the_bed():
    assert bed.overhang(box((10, 10, 10)), I) == 0
    assert bed.overhang(table(), I) == pytest.approx(20 * 20 - 4 * 4)
    assert bed.overhang(table(), np.diag([1.0, -1, -1])) == pytest.approx(0)


def test_overhang_follows_the_angle():
    lean = lambda deg: np.array([[1, 0, 0], [0, math.cos(math.radians(deg)), -math.sin(math.radians(deg))], [0, math.sin(math.radians(deg)), math.cos(math.radians(deg))]])
    b = box((10, 10, 10))
    assert bed.overhang(b, lean(40)) == pytest.approx(100), "one face leans 40 degrees from flat, the other 50"
    assert bed.overhang(b, lean(40), angle=55) == pytest.approx(200)
    assert bed.overhang(b, lean(40), angle=30) == 0


def test_suggest_gives_true_turns_best_first():
    s = table()
    R = bed.suggest(s)
    assert len(R) >= 6
    for r in R:
        assert np.allclose(r @ r.T, I, atol=1e-9) and np.linalg.det(r) == pytest.approx(1), "a mirror image would be another part"
    o = [bed.overhang(s, r) for r in R]
    assert o[0] == pytest.approx(0, abs=0.01) and all(a <= b + 1 for a, b in itertools.pairwise(o))


# ------------------------------------------------------------------ packing
def boxes(n=60, seed=3):
    r = np.random.default_rng(seed)
    return {f"p{i:02d}": tuple(np.round(r.uniform((3, 3, 2), (50, 35, 60)), 2).tolist()) for i in range(n)}


@pytest.mark.parametrize("gap", [3.0, 0.5])
def test_packed_parts_keep_the_gap_and_stay_on_the_bed(gap):
    parts, size = boxes(), (120.0, 68.0, 150.0)
    plates = bed.pack(parts, size, gap)
    assert sorted(i["name"] for p in plates for i in p) == sorted(parts), "every part once"
    assert len(plates) > 1
    for p in plates:
        for i in p:
            assert min(i["x"], i["y"]) >= 0 and i["x"] + i["w"] <= size[0] + 1e-9 and i["y"] + i["d"] <= size[1] + 1e-9
            assert sorted((i["w"], i["d"])) == sorted(parts[i["name"]][:2])
        for a, b in itertools.combinations(p, 2):
            apart = max(a["x"] - b["x"] - b["w"], b["x"] - a["x"] - a["w"], a["y"] - b["y"] - b["d"], b["y"] - a["y"] - a["d"])
            assert apart >= gap - 1e-9, (a, b)


def test_a_part_larger_than_the_bed_is_named():
    for size in ((130, 10, 5), (10, 10, 151), (100, 70, 5)):
        with pytest.raises(ValueError, match="big one"):
            bed.pack({"small": (5, 5, 5), "big one": size}, (120, 68, 150))
    assert bed.pack({"turned": (60, 110, 5)}, (120, 68, 150))[0][0]["w"] == 110, "a quarter turn is allowed"


def test_place_keeps_to_the_height():
    stick, size = box((10, 10, 100)), (120.0, 120.0, 50.0)
    turns = bed.turns(stick)
    got = bed.place(turns, size)
    assert got is not None and got["size"][2] <= 50 and max(got["size"][:2]) == pytest.approx(100)
    up = next(i for i, t in enumerate(turns) if t["size"][2] == pytest.approx(100))
    assert bed.place(turns, size, only=up) is None, "the turn that was asked for is too high: not silently another one"
    assert bed.place(turns, (120.0, 120.0, 100.0), only=up)["size"][2] == pytest.approx(100)
    assert bed.place(turns, (60.0, 60.0, 50.0)) is None


def test_place_may_lie_across_the_corner_of_the_bed():
    got = bed.place(bed.turns(box((120, 4, 4))), (100.0, 100.0, 20.0))
    assert got and max(got["size"][:2]) <= 100


# ------------------------------------------------------------------ what is printed
def test_bought_parts_are_told_from_printed_ones(lower):
    kinds = {n: bed.material(p.what) for n, p in lower.parts.items()}
    assert sum(k == "bought" for k in kinds.values()) == 44 and not [n for n, k in kinds.items() if k == "unknown"]
    assert all(kinds[n] == "bought" for n in ("knee_servo", "roll_servo", "bearing_roll_rear", "knee_pin_upper", "stand_tube", "knee_link", "slide_wire"))
    assert all(kinds[n] == "printed" for n in ("horn_cap", "roll_cover", "spacer_pitch", "ankle_hub_out", "foot_riser", "ankle_cup_upper_horn"))
    assert bed.material("bought: rubber foot") == "bought" and bed.material("Feetech XYZ1234, new") == "bought" and bed.material("test cube") == "unknown" and bed.material("") == "unknown"


# ------------------------------------------------------------------ calls of the page
@pytest.fixture
def entered(tmp_path, monkeypatch):
    f = tmp_path / "printer.json"
    monkeypatch.setattr(api_bed, "ENTERED", f)
    return f


SIZE = dict(width_mm=143.0, depth_mm=89.0, height_mm=175.0)


def put(s, d, status=200):
    return s.json("PUT", "/api/bed", d, status)


def test_without_a_size_the_page_asks_and_nothing_is_packed(site, entered):
    shipped = json.loads((HERE.parent / "printer.json").read_text(encoding="utf-8"))
    assert [shipped[k] for k in SIZE] == [None] * 3
    assert site.get("/api/bed")["bed"] is None
    assert "khổ" in site.post("/api/bed/pack", {}, 409)["error"]


def test_entered_sizes_are_kept_outside_the_tracked_file(site, entered):
    before = (HERE.parent / "printer.json").read_bytes()
    assert put(site, SIZE)["bed"] == SIZE
    assert site.get("/api/bed")["bed"] == SIZE and json.loads(entered.read_text(encoding="utf-8")) == SIZE
    assert (HERE.parent / "printer.json").read_bytes() == before
    assert KEPT.is_relative_to(HERE.parents[3] / "env/cache/workbench")


@pytest.mark.parametrize("wrong", [{}, dict(SIZE, width_mm=None), dict(SIZE, depth_mm=0), dict(SIZE, height_mm=-5), dict(SIZE, width_mm="143"), dict(SIZE, width_mm=True), dict(SIZE, width_mm=1e9)])
def test_a_wrong_size_is_refused_and_not_kept(site, entered, wrong):
    assert put(site, wrong, 400)["error"]
    assert not entered.exists() and site.get("/api/bed")["bed"] is None


def test_a_broken_file_of_sizes_is_said_aloud(site, entered):
    entered.write_text('{"width_mm": 14', encoding="utf-8")
    r = site.get("/api/bed")
    assert r["bed"] is None and "printer.json" in r["problem"]
    put(site, SIZE)
    assert site.get("/api/bed")["problem"] == ""


def corners(site, name):
    m = np.asarray(site.app.model.solids[name].to_mesh().vert_properties, float)[:, :3]
    return np.c_[m, np.ones(len(m))]


def test_all_printed_copies_are_packed_with_their_real_shape(site, entered, lower):
    put(site, SIZE)
    r = site.post("/api/bed/pack")
    printed = [n for n, p in lower.parts.items() if bed.material(p.what) == "printed"]
    want = set(printed) | {"R_" + n for n in printed if lower.parts[n].copies == 2}
    items = [(i, k) for k, p in enumerate(r["plates"]) for i in p]
    assert {i["solid"] for i, _ in items} == want and len(items) == len(want) == 172 and r["too_large"] == []
    boxes = {}
    for i, k in items:
        M = np.array(i["matrix"])
        assert np.linalg.det(M[:3, :3]) == pytest.approx(1)
        P = (corners(site, i["solid"]) @ M.T)[:, :3]
        lo, hi = P.min(0), P.max(0)
        assert abs(lo[2]) < 1e-3 and lo.min() > -1e-3 and (hi <= np.array(list(SIZE.values())) + 1e-3).all(), i["solid"]
        boxes.setdefault(k, []).append((i["solid"], lo, hi))
    for rows in boxes.values():
        for (a, l1, h1), (b, l2, h2) in itertools.combinations(rows, 2):
            assert max(l1[0] - h2[0], l2[0] - h1[0], l1[1] - h2[1], l2[1] - h1[1]) >= 3 - 1e-3, (a, b)


def test_a_chosen_turn_is_used_for_both_copies_or_the_part_is_named(site, entered):
    put(site, SIZE)
    T = site.get("/api/bed/turns/thigh_bone")["turns"]
    tall = max(range(len(T)), key=lambda i: T[i]["size"][2])
    r = site.post("/api/bed/pack", dict(turns={"thigh_bone": tall}))
    got = {i["solid"]: i for p in r["plates"] for i in p}
    for n in ("thigh_bone", "R_thigh_bone"):
        z = (corners(site, n) @ np.array(got[n]["matrix"]).T)[:, 2]
        assert got[n]["turn"] == tall and np.ptp(z) == pytest.approx(T[tall]["size"][2], abs=0.01)
    put(site, dict(SIZE, height_mm=T[tall]["size"][2] - 1))
    r = site.post("/api/bed/pack", dict(turns={"thigh_bone": tall}))
    assert [x["part"] for x in r["too_large"]] == ["thigh_bone"] and "đã chọn" in r["too_large"][0]["why"]
    assert not [i for p in r["plates"] for i in p if i["part"] == "thigh_bone"]
    for wrong in ({"thigh_bone": 99}, {"no_such": 0}, {"thigh_bone": "1"}, [1]):
        assert site.post("/api/bed/pack", dict(turns=wrong), 400)["error"]


def test_parts_too_large_are_named_and_the_others_packed(site, entered):
    put(site, dict(width_mm=60.0, depth_mm=40.0, height_mm=50.0))
    r = site.post("/api/bed/pack")
    large, packed = {x["part"] for x in r["too_large"]}, {i["part"] for p in r["plates"] for i in p}
    assert "thigh_bone" in large and packed and not large & packed and len(large | packed) == 89
    assert all(x["why"] for x in r["too_large"])


def test_faces_that_look_down_are_given_as_triangles_of_the_shown_shape(site):
    n = "pelvis_frame"
    r = site.get(f"/api/bed/turns/{n}?i=0")
    head = site.ask("GET", f"/api/mesh/{site.app.model.parts[n].sha}")[2]
    v, t = np.frombuffer(head, "<u4", 2)
    V, T = np.frombuffer(head, "<f4", 3 * v, 8).reshape(-1, 3).astype(float), np.frombuffer(head, "<u4", 3 * t, 8 + 12 * v).reshape(-1, 3)
    P = V[T[r["faces"]]]
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum() / 2
    assert r["faces"] and area == pytest.approx(r["turns"][0]["overhang"], rel=1e-3)
    site.get(f"/api/bed/turns/{n}?i=999", 400)
    site.get("/api/bed/turns/no_such", 404)


def test_thin_places_of_a_part(site):
    r = site.get("/api/bed/thin/hip_yoke")
    assert r["sha"] == site.app.model.parts["hip_yoke"].sha == site.get("/api/bed/turns/hip_yoke")["sha"]
    assert r["samples"] > 4000 and r["limit"] == 0.6 and any(abs(s["mm"] - 0.3) < 0.01 for s in r["spots"])
    assert "mua" in site.get("/api/bed/thin/knee_servo", 400)["error"]
    site.get("/api/bed/thin/no_such", 404)


def test_an_open_mesh_is_named_and_never_called_fine(serve, tmp_path, entered):
    s = serve(make_folder(tmp_path / "open", holes=True))
    put(s, SIZE)
    b = s.get("/api/bed")
    assert [x["part"] for x in b["not_testable"]] == ["cube"] and "không kín" in b["not_testable"][0]["why"]
    assert s.post("/api/bed/pack")["plates"] == []
    assert "không kín" in s.get("/api/bed/thin/cube", 409)["error"]


def test_a_part_without_a_material_is_packed_but_said_so(serve, tmp_path, entered):
    s = serve(make_folder(tmp_path / "plain"))
    put(s, SIZE)
    assert s.get("/api/bed")["unknown"] == ["cube"]
    assert [i["solid"] for p in s.post("/api/bed/pack")["plates"] for i in p] == ["cube"]


def test_more_copies_than_the_model_knows_are_said_aloud(serve, tmp_path, entered):
    root = make_folder(tmp_path / "four")
    d = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    d["parts"][0]["copies"] = 4
    (root / "manifest.json").write_text(json.dumps(d), encoding="utf-8")
    assert "cube" in " ".join(serve(root).get("/api/bed")["remarks"])

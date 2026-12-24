"""Strength of one part. The beam is 20 x 4 x 1.2 mm, E 1900: small enough to know the answer by hand."""
import re
import shutil
import time
import tracemalloc

import manifold3d as mf
import numpy as np
import psutil
import pytest
from conftest import RD, make_folder

from wb import stress
from wb.stress import StressError, solve, verdict

L, W, T, E = 20.0, 4.0, 1.2, 1900.0
I = W * T ** 3 / 12
FAR = 200.0                                                  # radius of balls so large that they cut the beam nearly flat


def box(lo, hi):
    return mf.Manifold.cube(tuple(np.subtract(hi, lo).astype(float))).translate(tuple(map(float, lo)))


def beam(notch=0.0, back=2.4):
    """Free from x = 0 to 20, `back` more inside the clamp. notch: depth of a groove 0.6 wide across the upper face, 2 mm from the clamp."""
    b = box((-back, 0, 0), (L, W, T))
    return b - box((1.8, -1, T - notch), (2.4, W + 1, T + 1)) if notch else b


CLAMP = dict(point=(-FAR + 0.02, W / 2, T / 2), radius=FAR)
TIP = dict(point=(L + FAR - 0.32, W / 2, T / 2), radius=FAR)


def solve_beam(F=None, move=None, notch=0.0, h=0.3, **more):
    """solve(), with max_strain_pct read from 1 mm beyond the clamp on, scaled to the root: at the clamp itself the strain has no limit."""
    r = solve(beam(notch), E, 0.4, fixed=CLAMP, h=h, load=F and dict(TIP, force=(0, 0, -F)), move=move and dict(TIP, shift=(0, 0, -move)), **more)
    x, s = r["field"]["points"][:, 0], r["field"]["strain_pct"]
    use = (x > 1 - 1e-6) & (x < L - 2)
    if notch:
        return {**r, "max_strain_pct": float(s[use].max())}
    k = np.flatnonzero(use)[np.argmax(s[use])]
    return {**r, "max_strain_pct": float(s[k] * L / (L - x[k])), "raw": r["max_strain_pct"]}


def tip(r):
    P, u = r["field"]["points"], r["field"]["shift_mm"]
    return float(-u[P[:, 0] > L - 1e-3, 2].mean())


# ------------------------------------------------------------------ the known beam
def test_deflection():
    assert tip(solve_beam(F=1)) == pytest.approx(L ** 3 / (3 * E * I), rel=0.10)


def test_strain():
    assert solve_beam(move=1.0)["max_strain_pct"] == pytest.approx(100 * 1.5 * T * 1.0 / L ** 2, rel=0.20)


def test_the_number_shown_is_that_strain_too():
    assert solve_beam(move=1.0)["raw"] == pytest.approx(100 * 1.5 * T * 1.0 / L ** 2, rel=0.20)


def test_notch_is_worse():
    h = 0.15                                                 # 0.9 mm are left under the notch: they need four cells of their own
    assert solve_beam(move=1.0, notch=0.3, h=h)["max_strain_pct"] > 1.2 * solve_beam(move=1.0, h=h)["max_strain_pct"]


def test_force_and_bend_are_the_same_question():
    a = solve_beam(move=1.0)
    b = solve_beam(F=a["force_n"])
    assert a["force_n"] == pytest.approx(3 * E * I / L ** 3, rel=0.10)
    assert b["shift_mm"] == pytest.approx(1.0, rel=1e-3) and b["max_mises_mpa"] == pytest.approx(a["max_mises_mpa"], rel=1e-3)


def test_stress_belongs_to_the_strain_and_the_worst_point_is_at_the_root():
    r = solve_beam(F=1)
    assert r["max_mises_mpa"] == pytest.approx(1 * L * (T / 2) / I, rel=0.20)
    assert 0 < r["where"][0] < 2 and min(abs(r["where"][2]), abs(r["where"][2] - T)) < 1e-3


def test_a_stiffer_resin_changes_the_force_only():
    a, b = (solve(beam(), e, 0.4, fixed=CLAMP, move=dict(TIP, shift=(0, 0, -1)), h=0.3) for e in (1900, 3800))
    assert b["force_n"] == pytest.approx(2 * a["force_n"], rel=1e-3) and b["max_strain_pct"] == pytest.approx(a["max_strain_pct"], rel=1e-3)


def test_a_beam_askew_to_the_grid_gives_nearly_the_same():
    turn = lambda p: np.array(mf.Manifold.cube((1e-3,) * 3).translate(tuple(map(float, p))).rotate((0, 30, 0)).bounding_box()).reshape(2, 3).mean(0)
    d = turn((0, 0, -1)) - turn((0, 0, 0))
    r = solve(beam().rotate((0, 30, 0)), E, 0.4, fixed=dict(CLAMP, point=turn(CLAMP["point"])), move=dict(TIP, point=turn(TIP["point"]), shift=d), h=0.15)
    assert r["force_n"] == pytest.approx(3 * E * I / L ** 3, rel=0.25) and r["max_strain_pct"] == pytest.approx(0.45, rel=0.35)


# ------------------------------------------------------------------ the size of the cells
def test_too_large_is_refused():
    tracemalloc.start()
    t = time.perf_counter()
    with pytest.raises(StressError) as e:
        solve(box((0, 0, 0), (100, 100, 100)), fixed=dict(point=(0, 50, 50), radius=5), load=dict(point=(100, 50, 50), radius=5, force=(0, 0, 1)), h=0.5)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert e.value.code == "too_many_cells" and peak < 5e6 and time.perf_counter() - t < 1
    h = float(re.search(r"nhỏ nhất dùng được là (\d+,\d+) mm", str(e.value))[1].replace(",", "."))
    assert 100 ** 3 / h ** 3 <= 1.5e6 < 100 ** 3 / (h - 0.01) ** 3


def test_without_h_the_loaded_wall_gets_four_cells():
    r = solve(beam(), fixed=CLAMP, move=dict(TIP, shift=(0, 0, -1)))
    assert r["wall_mm"] == pytest.approx(T, abs=0.02) and r["wall_mm"] / r["h"] > 3.95 and r["max_strain_pct"] == pytest.approx(0.45, rel=0.2)


def test_cells_too_coarse_for_the_loaded_wall_are_an_error_that_names_the_size():
    with pytest.raises(StressError) as e:
        solve_beam(move=1.0, h=0.4)
    assert e.value.code == "wall_too_coarse" and "0,30 mm" in str(e.value)


def test_a_block_pressed_between_two_faces():
    """The largest strain lies inside: the wall is still found, and the number is force / area of the spread load, not nothing."""
    for h in (0.5, None):
        r = solve(box((0, 0, 0), (10, 10, 10)), fixed=dict(point=(5, 5, 0), radius=3), load=dict(point=(5, 5, 10), radius=3, force=(0, 0, -20)), h=h)
        assert r["wall_mm"] == pytest.approx(10, abs=0.01) and 100 * 20 / 100 / E < r["max_strain_pct"] < 100 * 20 / 28 / E * 1.5


# ------------------------------------------------------------------ the cubes fill the real section
def bar(high, F, block=0.0):
    """1.2 wide, `high` high, free from x = 0 to 20, bent about its strong side. block: it grows from a block that stands out that far above and below. -> (result, strain in % at the root by hand)"""
    s = box((-3, -0.6, -high / 2), (L, 0.6, high / 2))
    if block:
        s += box((-6, -4, -high / 2 - block), (0, 4, high / 2 + block))
    r = solve(s, E, 0.4, fixed=dict(point=(-6 if block else -3, 0, 0), radius=4 if block else 3), load=dict(point=(L, 0, 0), radius=1.25, force=(0, 0, F)))
    return r, 100 * 6 * F * L / (1.2 * high ** 2) / E


@pytest.mark.parametrize("high, F", [(2.13, 4.051), (2.13, 3.79), (3.31, 9.159), (2.40, 4.815)])
def test_a_bar_over_the_limit_is_never_under(high, F):
    """2.13 mm on cubes of 0.3 mm was a bar of 2.40 mm on both grids, so they agreed: 3.5 % and "under" where it is 4.7 %."""
    r, hand = bar(high, F)
    assert hand > 4 and verdict(r) != "under"
    assert r["max_strain_pct"] == pytest.approx(hand, rel=0.12) and r["shift_mm"] == pytest.approx(F * L ** 3 / (3 * E * 1.2 * high ** 3 / 12), rel=0.12)


@pytest.mark.parametrize("high, block", [(2.13, 0.77), (2.0, 1.31), (3.31, 0.5)])
def test_a_finger_on_a_block_is_filled_too(high, block):
    """Here the size of the finger is not that of the whole part."""
    r, hand = bar(high, 4.4 / 100 * E * 1.2 * high ** 2 / 6 / L, block)
    assert hand == pytest.approx(4.4) and verdict(r) != "under" and r["section_pct"] < 2
    assert r["shift_mm"] == pytest.approx(100 * hand / 100 / 100 * 2 * L ** 2 / (3 * high), rel=0.15)


def test_a_bar_that_is_pulled_shows_force_by_area():
    s = box((0, 0, 0), (20, 4, 3))
    r = solve(s, E, 0.4, fixed=dict(point=(0, 2, 1.5), radius=4), load=dict(point=(20, 2, 1.5), radius=4, force=(20, 0, 0)), h=0.7)
    P, m = r["field"]["points"], r["field"]["mises_mpa"]
    assert np.median(m[abs(P[:, 0] - 10) < 2]) == pytest.approx(20 / 12, rel=0.03)


def test_what_is_still_wrong_with_the_section_goes_into_the_guess(monkeypatch):
    """Cubes that do not fit the finger, and no second chance: the guess must reach what the real section would show."""
    good, hand = bar(2.13, 3.0, 0.77)
    monkeypatch.setattr(stress, "SECTION", 1.0)
    real = stress._choose
    monkeypatch.setattr(stress, "_choose", lambda *a: (real(*a)[0], None))
    bad, _ = bar(2.13, 3.0, 0.77)
    assert bad["section_pct"] > 5 and bad["finer_strain_pct"] > good["max_strain_pct"]


# ------------------------------------------------------------------ what the balls take hold of
def test_a_wall_behind_a_gap_is_not_pushed():
    """12 x 4 x 1.2 with a thick wall 0.6 behind it: 1 N on the tip, bent 0.526 mm by hand. The larger ball reached both walls and spread the force over them."""
    f = box((-6, -2, -6), (0, 2, 1.2)) + box((-1, -2, 0), (12, 2, 1.2)) + box((-6, -2, -6), (14, 2, -0.6))
    ask = lambda r: solve(f, E, 0.4, fixed=dict(point=(-6, 0, -3), radius=2.5), load=dict(point=(12, 0, 1.2), radius=r, force=(0, 0, -1)))
    small, large = ask(1.1), ask(2.0)
    assert small["other_walls"] == [] and large["other_walls"] == ["pushed"]
    assert small["shift_mm"] == pytest.approx(0.526, rel=0.1) and large["shift_mm"] == pytest.approx(0.526, rel=0.1)
    assert (large["field"]["points"][np.linalg.norm(large["field"]["points"] - (12, 0, 1.2), axis=1) < 2][:, 2] < -0.5).any()          # it does reach the other wall


def test_a_wall_behind_a_gap_is_not_bent_along():
    f = box((-4, -1.5, -4), (0, 1.5, 0.6)) + box((-1, -1.5, 0), (6, 1.5, 0.6)) + box((-4, -1.5, -4), (7, 1.5, -0.3))
    r = [solve(f, E, 0.4, fixed=dict(point=(-4, 0, -2), radius=1.5), move=dict(point=(6, 0, 0.6), radius=q, shift=(0, 0, -0.5))) for q in (0.7, 1.2)]
    assert r[0]["force_n"] == pytest.approx(0.712, rel=0.12) and r[1]["other_walls"] == ["pushed"] and r[1]["force_n"] < 0.712 * 1.25


HOOK = RD / "leg-snap/build/out/test-pieces/hook-carrier--carrier_out.stl"


@pytest.mark.parametrize("radius", [3, 4])
def test_a_ball_that_holds_the_root_of_the_hook_gives_no_verdict(radius):
    """The formula gives 2.13 %. With 4 mm the hook was held half way down and called "over"."""
    from wb.model import load_solid
    _, s, _ = load_solid(HOOK)
    ask = lambda r: solve(s, fixed=dict(point=(0, -0.5, 6.1), radius=r), move=dict(point=(0, 0.3, -2.5), radius=1, shift=(0, 0.45, 0)))
    r = ask(radius)
    assert verdict(r) == "unclear" and verdict({**r, "max_strain_pct": 5.0}) == "unclear" and 2 < r["held_wall_mm"] < 3
    good = ask(r["held_wall_mm"])                            # the radius that is named gives an answer
    assert good["held_wall_mm"] is None and good["max_strain_pct"] == pytest.approx(2.13, rel=0.2) and verdict(good) == "under"


def test_a_bar_held_at_its_end_is_meant_that_way():
    assert solve_beam(move=1.0)["held_wall_mm"] is None and bar(2.13, 1.0)[0]["held_wall_mm"] is None


def test_the_snap_finger_needs_two_grids_only():
    """docs/R&D/workbench/demo/test-pieces: it took five solutions, the largest of 160,000 cubes, and ended at the time limit on a busy machine."""
    from wb.model import load_solid
    _, s, _ = load_solid(RD / "workbench/demo/test-pieces/snap_finger--plug.stl")
    seen = []
    r = solve(s, fixed=dict(point=(0, 0, -5), radius=3), move=dict(point=(1.1, 0, 10.2), radius=1, shift=(-0.45, 0, 0)), progress=lambda phase, i, n, h: seen.append((phase, n)))
    assert verdict(r) == "under" and 0.5 < r["max_strain_pct"] < 1.2 and max(n for _, n in seen) < 100_000 and len({x for x in seen if x[0] != "first"}) == 2


# ------------------------------------------------------------------ no answer is an error with a name, never a number
def test_the_equations_not_solved():
    with pytest.raises(StressError) as e:
        solve_beam(move=1.0, iterations=5)
    assert e.value.code == "not_converged"


def test_a_grid_whose_number_still_changes(monkeypatch):
    monkeypatch.setattr(stress, "CHANGE", 1e-6)
    with pytest.raises(StressError) as e:
        solve_beam(move=1.0)
    assert e.value.code == "grid_not_converged"


@pytest.mark.parametrize("which, code", [("fixed", "held_area_empty"), ("move", "loaded_area_empty")])
def test_an_area_that_touches_nothing(which, code):
    args = dict(fixed=CLAMP, move=dict(TIP, shift=(0, 0, -1)))
    args[which] = dict(args[which], point=(10, 2, 9), radius=1.0)
    for h in (0.3, None):
        with pytest.raises(StressError) as e:
            solve(beam(), h=h, **args)
        assert e.value.code == code


def test_an_area_smaller_than_the_cells():
    with pytest.raises(StressError) as e:
        solve(beam(), fixed=CLAMP, move=dict(point=(15.0, 2.0, T), radius=0.05, shift=(0, 0, -1)), h=0.3)
    assert e.value.code == "loaded_area_empty"


def test_areas_that_meet():
    with pytest.raises(StressError) as e:
        solve(beam(), fixed=CLAMP, move=dict(point=(0, 2, T), radius=1.0, shift=(0, 0, -1)), h=0.3)
    assert e.value.code == "areas_meet"


def test_a_part_in_two_pieces():
    two = beam() - box((10, -1, -1), (11, 5, 3))
    with pytest.raises(StressError) as e:
        solve(two, fixed=CLAMP, move=dict(TIP, shift=(0, 0, -1)), h=0.3)
    assert e.value.code == "separate_pieces"


def test_a_thin_neck_that_the_grid_loses():
    neck = beam() - box((10, -1, 0.1), (11, 5, 3))           # 0.1 mm stays: one solid, but two pieces on this grid
    assert len(neck.decompose()) == 1
    with pytest.raises(StressError) as e:
        solve(neck, fixed=CLAMP, move=dict(TIP, shift=(0, 0, -1)), h=0.3)
    assert e.value.code == "separate_pieces"


@pytest.mark.parametrize("axis", [0, 1, 2])
def test_a_narrow_gap_that_the_grid_fills(axis):
    """A hook 0.1 mm beside its body would be glued to it by the grid: far too stiff, and the strain would look fine."""
    s = box((-2.4, 0, 0), (20, 4, 1.2)) + box((-2.4, 0, 1.3), (20, 4, 4)) + box((-2.4, 0, 0), (0, 4, 4))
    P = np.roll(np.eye(3), axis, axis=0)
    s = s.transform(np.c_[P, np.zeros(3)])
    with pytest.raises(StressError) as e:
        solve(s, fixed=dict(CLAMP, point=P @ CLAMP["point"]), move=dict(point=P @ (19.5, 2, 0), radius=0.8, shift=P @ (0, 0, -1.0)), h=0.3)
    assert e.value.code == "gap_filled" and "0,10 mm" in str(e.value)


@pytest.mark.parametrize("more", [dict(E=0), dict(E=float("nan")), dict(nu=0.5), dict(nu=-0.1), dict(h=0), dict(h=float("inf")), dict(move=dict(TIP, shift=(0, 0, 0))), dict(move=dict(TIP, shift=(0, float("nan"), 1))),
                                  dict(move=None), dict(load=dict(TIP, force=(0, 0, 1))), dict(fixed=dict(point=(0, 0, 0), radius=0)), dict(fixed=dict(point=(0, 0), radius=1)), dict(fixed={}), dict(fixed=None)])
def test_wrong_input(more):
    with pytest.raises(StressError) as e:
        solve(beam(), **{**dict(E=E, nu=0.4, fixed=CLAMP, move=dict(TIP, shift=(0, 0, -1)), h=0.3), **more})
    assert e.value.code == "bad_input"


# ------------------------------------------------------------------ what is said about the number
def test_the_guess_for_ever_smaller_cells():
    """Three cells and four cells through a wall: an error that shrinks like the cell is three times the difference of the two."""
    r = solve_beam(move=1.0)
    assert r["finer_strain_pct"] == pytest.approx(r["raw"] * (1 + 3 * r["change_pct"] / 100), rel=1e-6)


def test_the_hook_of_the_knee_carrier():
    """hook-carrier--carrier_out.stl, bent 0.45 mm. The formula of leg-snap gives 2.13 % and a force of 3 E I d / L^3 = 3.9 N with L = 5.9 mm; it knows no corner at the root."""
    from wb.model import load_solid
    _, s, _ = load_solid(RD / "leg-snap/build/out/test-pieces/hook-carrier--carrier_out.stl")
    r = solve(s, fixed=dict(point=(0, -0.5, 6.1), radius=2.4), move=dict(point=(0, 0.3, -2.5), radius=0.6, shift=(0, 0.45, 0)))
    assert r["wall_mm"] == pytest.approx(1.1, abs=0.02) and r["force_n"] == pytest.approx(3.9, rel=0.2)
    assert r["max_strain_pct"] == pytest.approx(2.13, rel=0.2) and r["finer_strain_pct"] < 4 and verdict(r) == "under"


def test_the_warning_is_always_there():
    w = solve_beam(F=1)["warning"]
    assert all(t in w for t in ("ước tính", "bậc thang", "rão", "lớp in", "góc nhọn"))


def test_verdict():
    r = dict(max_strain_pct=2.0, finer_strain_pct=2.8, edge_strain_pct=2.5, held_wall_mm=None)
    assert verdict(r) == "under"
    assert verdict({**r, "max_strain_pct": 4.1}) == "over"
    assert verdict({**r, "max_strain_pct": 3.5, "finer_strain_pct": 4.1}) == "unclear"    # smaller cells would probably show more than 4 %
    assert verdict({**r, "edge_strain_pct": 4.5}) == "unclear"                            # the rim of the held area is over: that is not "fine"


# ------------------------------------------------------------------ server
CUBE = dict(part="cube", fixed=dict(point=[5, 5, 0], radius=3), load=dict(point=[5, 5, 10], radius=3, force=[0, 0, -20]), h=0.5)


@pytest.fixture
def cube(serve, tmp_path):
    s = serve(make_folder(tmp_path), fresh=True)
    yield s
    if job := getattr(s.app, "stress", None):
        job.stop("cancelled", {})
        job.process.wait()
        shutil.rmtree(job.folder, ignore_errors=True)


def wait(site, job, seconds=100):
    end = time.monotonic() + seconds
    while (r := site.get(f"/api/stress/{job}"))["state"] == "running":
        assert time.monotonic() < end
        time.sleep(0.1)
    return r


def test_a_job_from_start_to_colours(cube):
    r = wait(cube, cube.post("/api/stress", CUBE)["id"])
    assert r["state"] == "done", r
    d = r["result"]
    assert d["force_n"] == pytest.approx(20) and 0 < d["max_strain_pct"] < 4 and d["verdict"] in ("under", "unclear") and d["part"] == "cube"
    assert "field" not in d and d["warning"] and d["material"]["assumed"]
    status, _, data = cube.ask("GET", f"/api/stress/{r['id']}/field")
    nv, nt = np.frombuffer(data, "<u4", 2)
    assert status == 200 and len(data) == 8 + nv * 16 + nt * 12
    s = np.frombuffer(data, "<f4", nv, 8 + nv * 12 + nt * 12)
    assert np.isfinite(s).all() and 0 < s.max() <= max(d["max_strain_pct"], d["edge_strain_pct"]) * 1.001


def test_a_steel_part_gets_no_verdict(serve, tmp_path):
    root = make_folder(tmp_path)
    f = root / "manifest.json"
    f.write_text(f.read_text(encoding="utf-8").replace("test cube", "steel pin 3 x 25, plain"), encoding="utf-8")
    s = serve(root, fresh=True)
    r = wait(s, s.post("/api/stress", CUBE)["id"])["result"]
    shutil.rmtree(s.app.stress.folder, ignore_errors=True)
    assert r["verdict"] == "unclear" and r["other_material"].startswith("steel pin")


def test_every_bought_part_is_known_to_all_tools_alike(lower):
    """The strength tool judged four ball bearings and three servos by the limit of the resin."""
    from wb import api_stress, load
    bought = {n for n, p in lower.parts.items() if load.material(p.what) == "bought"}
    assert len(bought) == 44 and {"waist_servo", "roll_servo", "pitch_servo", "bearing_pitch_out", "bearing_pitch_in", "bearing_roll_rear", "bearing_roll_front"} <= bought


@pytest.mark.parametrize("what", ["ball bearing 684ZZ 4 x 9 x 4", "Feetech STS3032, uncut; ears lie in slots of pelvis_frame", "bought: rubber foot"])
def test_a_bearing_or_a_servo_gets_no_verdict(serve, tmp_path, what):
    root = make_folder(tmp_path)
    f = root / "manifest.json"
    f.write_text(f.read_text(encoding="utf-8").replace("test cube", what), encoding="utf-8")
    s = serve(root, fresh=True)
    r = wait(s, s.post("/api/stress", CUBE)["id"])["result"]
    shutil.rmtree(s.app.stress.folder, ignore_errors=True)
    assert r["verdict"] == "unclear" and r["other_material"] == what


def test_a_fault_of_the_job_is_told_by_name(cube):
    r = wait(cube, cube.post("/api/stress", {**CUBE, "load": dict(CUBE["load"], point=[5, 5, 30])})["id"])
    assert r["state"] == "failed" and r["code"] == "loaded_area_empty" and "result" not in r
    cube.get(f"/api/stress/{r['id']}/field", status=409)


def busy(site):
    """Waits until the job is really calculating."""
    end = time.monotonic() + 90
    while not site.app.stress.progress:
        assert time.monotonic() < end
        time.sleep(0.05)


def gone(site, seconds=30, ids=None):
    """Has every process of the job ended? python.exe of a venv on Windows only starts the real one, so asking the first is not enough."""
    end, names = time.monotonic() + seconds, ids or [site.app.stress.id]
    while any(n in " ".join(p.info["cmdline"] or []) for p in psutil.process_iter(["cmdline"]) for n in names):
        if time.monotonic() > end:
            return False
        time.sleep(0.2)
    return True


def test_cancel_ends_the_process_and_frees_the_place(cube):
    slow = {**CUBE, "h": 0.1}
    a = cube.post("/api/stress", slow)["id"]
    cube.post("/api/stress", CUBE, status=409)                                            # one at a time
    busy(cube)
    cube.json("DELETE", f"/api/stress/{a}")
    assert gone(cube) and cube.get(f"/api/stress/{a}")["state"] == "cancelled"
    assert wait(cube, cube.post("/api/stress", CUBE)["id"])["state"] == "done"


def test_cancel_while_the_process_is_starting(cube):
    """Seen once: stopped 40 ms after the start, a process stayed behind for minutes."""
    ids = []
    for i in range(16):
        ids.append(cube.post("/api/stress", {**CUBE, "h": 0.1})["id"])
        time.sleep(0.01 * i)
        cube.json("DELETE", f"/api/stress/{ids[-1]}")
    assert gone(cube, ids=ids)


def test_the_calculation_ends_with_its_server(cube):
    cube.post("/api/stress", {**CUBE, "h": 0.1})
    busy(cube)
    cube.app.stress.process.stdin.close()                                                 # what happens when the server is killed
    assert gone(cube)


def test_too_long_is_stopped_and_named(cube, monkeypatch):
    from wb import api_stress
    monkeypatch.setattr(api_stress, "SECONDS", 1.0)
    r = wait(cube, cube.post("/api/stress", {**CUBE, "h": 0.1})["id"], 20)
    assert gone(cube)
    assert r["state"] == "failed" and r["code"] == "too_long" and "result" not in r
    assert re.search(r"ví dụ \d,\d+ mm", r["error"]) or "chưa kịp bắt đầu" in r["error"]


def test_the_smallest_size_that_is_named_can_be_used():
    """Sides that go into the part a whole number of times are smaller than asked for: "0,169 needs more than 1,5 million cubes, the smallest is 0,169"."""
    parts = [mf.Manifold.cube(s) for s in ((10, 10, 10), (44, 36, 20), (50, 7.3, 3.1), (100, 100, 100), (3, 3, 90))]
    parts += [mf.Manifold.cube((44, 36, 20)) - mf.Manifold.cube((40, 32, 20)).translate((2, 2, 2)), mf.Manifold.cube((100, 100, 100)) - mf.Manifold.cube((99, 99, 100)).translate((0.5, 0.5, 0.5))]
    for s in parts:
        h = stress.smallest_h(s)
        for sections in (None, np.array([[2.05, 1.3, np.nan], [0.1, 0.2, np.nan]])):
            c = stress.Cells(s, h, sections)
            cubes, box = stress.need(s, c.h)
            assert cubes <= stress.CELLS and box <= stress.BOX and c.h.max() <= h + 1e-9
        with pytest.raises(stress.StressError) as e:
            stress.grid(s, stress.Cells(s, 0.8 * h))
        assert e.value.code == "too_many_cells" and "." not in e.value.args[0].split("Ô nhỏ nhất")[0].rstrip(". ")


def test_too_long_names_a_size_that_can_be_typed():
    from wb.api_stress import Job
    j = object.__new__(Job)
    for typed, progress, want in ((False, dict(phase="fine", h=0.1213), "Gõ 0,121 vào Cỡ ô"), (True, dict(phase="fine", h=0.1), "ví dụ 0,125 mm"), (False, dict(phase="first", h=0.3), "bước tìm thành mỏng nhất"), (False, {}, "chưa kịp bắt đầu")):
        j.typed, j.progress = typed, progress
        assert want in j.too_long()


def test_nobody_is_told_to_leave_a_field_empty_that_is_empty():
    """wb/stress.py gives one text for both cases. Whoever left the size to the machine needs a number to type, below the one that was too large."""
    from wb.api_stress import Job
    j = object.__new__(Job)
    j.id, j.state, j.began, j.ended, j.about = "x", "failed", 0, 1, {}
    j.progress, j.answer = dict(phase="fine", h=0.19), dict(code="wall_too_coarse", error="thành mỏng nhất đang chịu lực dày 0,74 mm, chỉ được 3,9 ô 0,19 mm. Cần ít nhất 4 ô: đặt cỡ ô không quá 0,19 mm, hoặc để trống.")
    j.typed = False
    assert "để trống" not in j.told()["error"] and "gõ 0,180 vào Cỡ ô" in j.told()["error"] and "0,74 mm" in j.told()["error"] and "quá 120 giây" in j.told()["error"]
    j.answer["error"] = j.answer["error"].replace("3,9 ô", "2,0 ô")
    assert "gõ 0,092 vào Cỡ ô" in j.told()["error"], "half as many cubes as wanted: about half the size"
    j.typed = True
    assert j.told()["error"] == j.answer["error"]


@pytest.mark.parametrize("more, status", [(dict(part="nothing"), 404), (dict(part=["cube"]), 400), (dict(fixed=None), 400), (dict(load=None), 400), (dict(move=dict(point=[5, 5, 10], radius=3, shift=[0, 0, 1])), 400),
                                          (dict(E="x"), 400), (dict(E=True), 400), (dict(nu=0.6), 400), (dict(h=-1), 400), (dict(load=dict(point=[5, 5, 10], radius=3, force=[0, 0, 0])), 400)])
def test_wrong_questions(cube, more, status):
    assert cube.post("/api/stress", {**CUBE, **more}, status=status)["error"]


def test_an_open_mesh_is_refused(serve, tmp_path):
    s = serve(make_folder(tmp_path, holes=True), fresh=True)
    assert "không kín" in s.post("/api/stress", CUBE, status=409)["error"]


def test_unknown_job(cube):
    cube.get("/api/stress/zzz", status=404)

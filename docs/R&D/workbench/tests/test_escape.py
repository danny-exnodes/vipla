import json
import pickle
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import manifold3d as mf
import numpy as np
import psutil
import pytest
from conftest import FIXTURES, HERE, write_stl

from wb import escape as E
from wb.escape import escape
from wb.model import Model

PAIR = ["buttock_rim", "buttock_shell"]


def test_finds_the_loose_part(lower):
    bad = lower.replace("buttock_rim", FIXTURES / "buttock_rim-loose-hook.stl")
    r = escape(bad, PAIR)
    assert r["out"] and len(r["path"]) > 10
    assert not r["friction_only"]                            # not even friction holds it


def test_repaired_part_holds(lower):
    r = escape(lower, PAIR)
    assert not r["out"] and r["complete"] and r["largest_shift"] < 0.3
    assert "hip_yoke" in r["stopped_by"] and not r["friction_only"]


def test_repaired_part_holds_when_the_yoke_is_turned(lower):          # old result at roll 15: 0.22 mm
    r = escape(lower, PAIR, q={"L.hip_roll": 15})
    assert not r["out"] and r["complete"] and r["largest_shift"] < 0.3


def test_friction_is_not_a_catch(lower):
    assert escape(lower, ["rear_plate"])["friction_only"]


def test_cap_on_oblique_press_pegs(lower):
    """The two pegs do not lie on the grid of the search; crush ribs are all that holds the cap."""
    r = escape(lower, ["knee_cap"])
    assert r["out"] and r["friction_only"] and "knee_block" in r["press"]


def test_one_short_crush_rib_is_friction_too(lower):
    assert escape(lower, ["knee_link_bar"])["friction_only"]


# ---------------------------------------------------------------- small known shapes
def box(lo, hi):
    return mf.Manifold.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))


def folder(tmp_path, **solids):
    (tmp_path / "stl").mkdir()
    for n, m in solids.items():
        q = m.to_mesh()
        write_stl(tmp_path / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
    (tmp_path / "manifest.json").write_text(json.dumps(dict(parts=[dict(file=f"{n}.stl", name=n, copies=1, what="resin") for n in solids])), encoding="utf-8")
    return Model.load(tmp_path, cache=tmp_path / "cache")


def cup():
    """Block with a blind square hole 4.2 wide, open to the top."""
    return box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 6))


def test_loose_part_is_not_called_friction(tmp_path):
    r = escape(folder(tmp_path, block=cup(), peg=box((-2, -2, -2.9), (2, 2, 7))), ["peg"], step=0.1)
    assert r["out"] and not r["friction_only"]
    P = np.array(r["path"])
    assert np.allclose(P[0], np.eye(4)) and np.linalg.norm(P[-1][:3, 3]) >= 3 and P[-1][2, 3] > 2.9
    assert np.linalg.norm(np.diff(P[:, :3, 3], axis=0), axis=1).max() < 0.1 * 3 ** .5 + 1e-9          # no jumps


def test_press_fit_does_not_hide_a_hook(tmp_path):
    """The overlap of crush ribs must not buy a free pass through a hook: with ribs of 1.6 mm3 the lid over the head still holds."""
    head = box((-2.1, -2.1, -2.9), (2.1, 2.1, 0)) + box((-2.15, -.5, -2), (2.15, .5, 0))
    lid = cup() + (box((-5, -5, 0.05), (5, 5, 1)) - box((-2.05, -2.05, 0), (2.05, 2.05, 2)))
    r = escape(folder(tmp_path, block=lid, peg=head), ["peg"], step=0.1)
    assert not r["out"] and r["complete"] and not r["friction_only"] and r["stopped_by"] == ["block"]


def test_oblique_press_fit_is_friction_only(tmp_path):
    """Tight pegs at an angle to the axes of the grid: found from the touching walls."""
    tilt = lambda g: g.rotate((20, 33, 47))
    hole, peg = box((-1.5, -1.5, -4), (1.5, 1.5, 9)), box((-1.52, -1.52, -4), (1.52, 1.52, 6)) + box((-4, -4, 5), (4, 4, 7))
    m = folder(tmp_path, block=tilt(box((-5, -5, -8), (5, 5, 5)) - hole), panel=tilt(peg))
    r = escape(m, ["panel"])
    assert r["out"] and r["friction_only"] and list(r["press"]) == ["block"]


def test_turning_finds_a_bayonet(tmp_path):
    """A bar under a slotted lid leaves only after a turn. Shifts alone say it holds."""
    bar = box((-3, -.4, -.4), (3, .4, .4)) + mf.Manifold.cylinder(4, .4, .4, 32)
    slot = box((-3.4, -.45, 0), (3.4, .45, 9)).rotate((0, 0, 3)) + mf.Manifold.cylinder(9, .45, .45, 32)
    lid = box((-6, -6, .45), (6, 6, 1.5)) - slot
    floor = box((-6, -6, -2), (6, 6, .45)) - mf.Manifold.cylinder(9, 3.1, 3.1, 64).translate((0, 0, -.45))
    m = folder(tmp_path, lid=lid, bar=bar, floor=floor)
    assert not escape(m, ["bar"], step=0.1, far=2.0)["out"]
    r = escape(m, ["bar"], step=0.1, far=2.0, turn=True)
    assert r["out"] and any(not np.allclose(M[:3, :3], np.eye(3)) for M in r["path"])


def test_untestable_neighbour_is_named(tmp_path):
    m = folder(tmp_path, block=cup(), peg=box((-2, -2, -2.9), (2, 2, 7)))
    f = tmp_path / "stl/block.stl"
    f.write_bytes(f.read_bytes()[:-10])
    m = Model.load(tmp_path, cache=tmp_path / "cache")
    assert escape(m, ["peg"], step=0.1)["not_tested"] == ["block"]
    with pytest.raises(ValueError, match="block"):
        escape(m, ["block"])


def test_cap_is_reported_as_incomplete(lower):
    r = escape(lower, PAIR, cap=30)
    assert not r["out"] and not r["complete"]


def test_jobs_run_in_workers(lower):
    """A job carries paths only; a replaced shape reaches the worker."""
    bad = lower.replace("buttock_rim", FIXTURES / "buttock_rim-loose-hook.stl")
    jobs = [E.job(lower, ["rear_plate"]), E.job(bad, PAIR)]
    pickle.dumps(jobs)
    with ProcessPoolExecutor(2, initializer=E.low_priority) as ex:
        a, b = ex.map(E.run, jobs)
    assert a["friction_only"] and b["out"]


def test_remembered_search_is_dropped_when_something_new_comes_near(tmp_path):
    """Alone the peg is loose; the block appears round it: the old result must not come back. Far away the block changes nothing."""
    from wb.pairs import Engine
    peg, ring = box((-2, -2, -2.9), (2, 2, 2.9)), box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 3))
    m = folder(tmp_path, block=ring.translate((50, 0, 0)), peg=peg)
    ask = lambda e: E.units(e, [(("peg",), {"block"}, 3.0)])
    with Engine(m, 2, store=tmp_path) as e:
        r, new = ask(e)
        assert r[("peg",), 3.0]["out"] and new == 1 and ask(e)[1] == 0
        for shift, out, count in ((60, True, 0), (0, False, 1), (0.02, False, 1), (50, True, 0)):
            q = ring.translate((shift, 0, 0)).to_mesh()
            write_stl(tmp_path / "stl/block.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
            e.reload()
            r, new = ask(e)
            assert (r[("peg",), 3.0]["out"], new) == (out, count), shift


def test_workers_end_when_their_program_is_killed():
    """On Windows a worker does not notice it: each one stayed until the next restart, with 380 MB of the lower body in it"""
    p = subprocess.Popen([sys.executable, "-B", "-c", PARENT], cwd=HERE.parent, stdout=subprocess.PIPE, text=True)
    worker = psutil.Process(int(p.stdout.readline()))
    main = worker.parent()                                   # the program of a virtual environment is only a starter
    main.kill()
    p.wait(20)
    psutil.wait_procs([worker], timeout=20)
    left = worker.is_running()
    if left:
        worker.kill()
    assert not left


PARENT = """
import os, sys, time
from concurrent.futures import ProcessPoolExecutor
from wb.pairs import low_priority
if __name__ == "__main__":
    ex = ProcessPoolExecutor(1, initializer=low_priority)
    print(ex.submit(os.getpid).result(), flush=True)
    time.sleep(100)
"""

import json

import manifold3d as mf
import numpy as np
import pytest
from conftest import write_stl

from wb import order
from wb.model import Model


@pytest.fixture(scope="module")
def steps(lower):
    return order.replay(lower)


def test_replay(steps):
    s = steps
    assert len(s) == 131 and sum(x["path"] is None for x in s) == 24
    assert all(x["worst_mm3"] <= 0.27 for x in s if x["path"])


def test_steps_without_a_path_are_not_called_clear(steps):
    for x in steps:
        if x["path"] is None:
            assert x["ok"] is None and x["worst_mm3"] is None and x["note"] == "path not in the file"


def test_agrees_with_the_file(steps):
    """Steps without a hook were tested with the same shapes in the old build: same verdict."""
    seen = 0
    for x in steps:
        if x["path"] and not x["snap"]:
            assert x["ok"] == x["recorded_ok"], x["step"]
            if not x["ok"]:
                seen += 1
                assert x["worst_mm3"] == pytest.approx(x["recorded_mm3"], abs=0.01), x["step"]
    assert seen == 4                                         # gold panel, centre post, outer white shell, inner hub


def test_snags_with_a_bent_hook_are_not_lost(steps):
    """Three steps of the file snag although the hook is bent. The bent shape is not in the module folder, so the replay must at least say it."""
    assert sum("records a snag" in x["note"] for x in steps) == 3


def test_hooks_are_named_and_do_not_fail_a_step(steps):
    x = next(x for x in steps if x["step"].startswith("key over the front ear"))
    assert x["note"] == "hook bends" and x["ok"] and x["hook_between"] == ["waist_key", "pelvis_frame"]
    assert x["hook_mm3"] == pytest.approx(0.163, abs=0.01)


def box(lo, hi):
    return mf.Manifold.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))


def module(tmp_path, steps, **solids):
    (tmp_path / "stl").mkdir()
    for n, m in solids.items():
        q = m.to_mesh()
        write_stl(tmp_path / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
    (tmp_path / "manifest.json").write_text(json.dumps(dict(parts=[dict(file=f"{n}.stl", name=n, copies=1, what="resin") for n in solids])), encoding="utf-8")
    (tmp_path / "build-order.json").write_text(json.dumps(dict(order=steps)), encoding="utf-8")
    return Model.load(tmp_path, cache=tmp_path / "cache")


BLOCK = box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 6)) - box((0, -2.1, -3), (9, 2.1, 0))      # hole from above with a side door at the bottom
PEG = box((-2, -2, -2.9), (2, 2, -.1))


def moves(*v):
    M = np.tile(np.eye(4), (len(v), 1, 1))
    M[:, :3, 3] = v
    return M.tolist()


def test_new_module_with_a_path_of_matrices(tmp_path):
    good = moves(*[(x, 0, 0) for x in np.arange(0, 12, .4)])
    m = module(tmp_path, [dict(step="peg", parts=["peg"], path=good)], block=BLOCK, peg=PEG)
    x = order.replay(m)[0]
    assert x["ok"] and x["worst_mm3"] == 0 and len(x["path"]) == 30 and x["against"] == 1


def test_collision_on_the_way_fails(tmp_path):
    m = module(tmp_path, [dict(step="peg", parts=["peg"], way_out_world=[0, 1, 0])], block=BLOCK, peg=PEG)
    x = order.replay(m)[0]
    assert x["ok"] is False and x["worst_mm3"] > 1 and x["between"] == ["peg", "block"]


def test_part_that_comes_later_is_no_obstacle(tmp_path):
    up = [0, 0, 1]
    lid = box((-5, -5, 5.1), (5, 5, 6))
    first, last = dict(step="peg", parts=["peg"], way_out_world=up), dict(step="lid", parts=["lid"], way_out_world=up)
    assert [x["ok"] for x in order.replay(module(tmp_path, [first, last], block=BLOCK, peg=PEG, lid=lid))] == [True, True]


def test_wrong_order_is_found(tmp_path):
    up = [0, 0, 1]
    lid = box((-5, -5, 5.1), (5, 5, 6))
    first, last = dict(step="lid", parts=["lid"], way_out_world=up), dict(step="peg", parts=["peg"], way_out_world=up)
    r = order.replay(module(tmp_path, [first, last], block=BLOCK, peg=PEG, lid=lid))
    assert [x["ok"] for x in r] == [True, False] and r[1]["between"] == ["peg", "lid"]


def test_hook_does_not_excuse_a_collision_elsewhere(tmp_path):
    """The peg leaves sideways through an open slot; its nib stands 0.25 mm over the wall of the slot and may bend 0.3 mm. The wall further on has no hook."""
    wall = box((-20, 20, -5), (20, 22, 20))
    block = box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 6, 6)) - box((2, -1, -2), (2.4, 1, -1))
    s = dict(step="peg", parts=["peg"], way_out_world=[0, 1, 0], snap=[dict(part="peg", hook="catch", bend_mm=.3, strain_percent=2)])
    x = order.replay(module(tmp_path, [s], block=block, peg=PEG + box((2, -.9, -1.9), (2.35, .9, -1.1)), wall=wall))[0]
    assert x["hook_between"] == ["peg", "block"] and x["ok"] is False and x["between"] == ["peg", "wall"]


def test_missing_order(tmp_path):
    m = module(tmp_path, [], block=BLOCK)
    m.order = None
    assert order.replay(m) == []


@pytest.mark.parametrize("deg,ok", [(0, False), (90, True), (180, False)])
def test_step_with_bent_joint(tmp_path, deg, ok):
    """A door over the hole: the peg goes in only while the door is open. The way is meant in that pose, and what stands in the way in the bent pose counts."""
    door = box((-5, -5, 5.1), (5, 5, 6))
    m = module(tmp_path, [dict(step="door", parts=["door"], way_out_world=[0, 1, 0]), dict(step="peg", parts=["peg"], way_out_world=[0, 0, 1], pose_deg={"hinge": deg})], block=BLOCK, peg=PEG, door=door)
    lift = deg != 180                                        # 180 deg about the vertical: still over the hole
    m.kin = dict(joints={"hinge": dict(parent="base", child="door", point=[-5, 0, 5.05] if lift else [0, 0, 5.05], axis=[0, -1, 0] if lift else [0, 0, 1])},
                 bodies={"base": {"parts": ["block", "peg"]}, "door": {"parts": ["door"]}}, limits_deg={"hinge": {"range": [0, 180]}})
    from dataclasses import replace
    m.parts = {n: replace(p, body="door" if n == "door" else "base") for n, p in m.parts.items()}
    x = order.replay_step(m, 1)
    assert x["ok"] is ok and x["between"] == (None if ok else ["peg", "door"]), x


def test_turned_crank_is_not_called_clear(tmp_path):
    m = module(tmp_path, [dict(step="peg", parts=["peg"], way_out_world=[0, 0, 1], cranks_deg={"x": 5})], block=BLOCK, peg=PEG)
    x = order.replay(m)[0]
    assert x["ok"] is None and "not supported" in x["note"]


# ------------------------------------------------------------------ what the author of a step forgot
def left_out(tmp_path, lid_at, **step):
    """The lid is mounted before the peg, but the peg's own list names the block only."""
    up = [0, 0, 1]
    steps = [dict(step="lid", parts=["lid"], way_out_world=[0, 1, 0]), dict(step="peg", parts=["peg"], way_out_world=up, against=["block"]) | step]
    return module(tmp_path, steps, block=BLOCK, peg=PEG, lid=box((-5, -5, lid_at), (5, 5, lid_at + 1)))


@pytest.mark.parametrize("lid_at", [5.1, 60])
def test_forgotten_part_in_the_way_is_named_with_its_volume(tmp_path, lid_at):
    """4 x 4 mm peg through a lid of 1 mm: 16 mm3 at the most. At 60 mm the peg is long clear of the block, the way has to go on."""
    m = left_out(tmp_path, lid_at)
    x = order.replay_step(m, 1)
    assert x["ok"] is True and x["against"] == 1 and x["left_out"] == {"lid": pytest.approx(16, abs=.01)}
    assert order.replay(m)[1]["left_out"] == x["left_out"]


def test_forgotten_part_beside_the_way_is_listed_and_free(tmp_path):
    m = left_out(tmp_path, 5.1, way_out_world=[1, 0, 0])     # out through the side door, under the lid
    assert order.replay_step(m, 1)["left_out"] == {"lid": 0.0}


def test_a_complete_list_leaves_nothing_out(tmp_path):
    x = order.replay_step(left_out(tmp_path, 5.1, against=["block", "lid"]), 1)
    assert x["ok"] is False and x["left_out"] == {}


def test_steps_of_the_old_lower_body_are_not_blamed(steps):
    assert not any(x["left_out"] for x in steps)


# ------------------------------------------------------------------ parts that exist left and right
def step(name, parts, *way):
    return dict(step=name, parts=parts, path=moves((0, 0, 0), *way))


def pair(tmp_path, steps, wall=(-26, -24), **more):
    """A slab over the middle that takes a peg on each side along, and a wall that only the right peg can meet"""
    m = module(tmp_path, steps, slab=box((-30, -3, 10), (30, 3, 12)), peg=box((18, -2, 2), (22, 2, 9.9)), wall=box((wall[0], -2, -20), (wall[1], 2, -5)))
    d = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    d["parts"][1]["copies"] = 2
    (tmp_path / "manifest.json").write_text(json.dumps(d), encoding="utf-8")
    (tmp_path / "build-order.json").write_text(json.dumps(dict(order=steps, **more)), encoding="utf-8")
    return Model.load(tmp_path, cache=tmp_path / "cache")


def test_the_right_part_goes_along(tmp_path):
    """It stood still and was run into by the part that carries it."""
    m = pair(tmp_path, [step("pegs", ["peg"], (0, 0, 40)), step("slab with its pegs", ["slab", "peg"], (0, 0, -8), (0, 0, -60))], wall=(-60, -58))
    r = order.replay_step(m, 1)
    assert r["ok"] and r["worst_mm3"] == 0 and order._plan(m, 1)[1] == ["slab", "peg", "R_peg"]


def test_the_right_part_that_goes_along_is_tested(tmp_path):
    """Leaving it out of the way would be the other mistake: here only the right peg meets the wall."""
    m = pair(tmp_path, [step("slab with its pegs", ["slab", "peg"], (0, 0, -8), (0, 0, -60))], wall=(-21, -19))
    r = order.replay_step(m, 0)
    assert r["worst_mm3"] > 10 and r["between"][0] == "R_peg"


def test_the_right_part_stands_if_the_step_says_so(tmp_path):
    m = pair(tmp_path, [step("slab over the right peg", ["slab", "peg"], (0, 0, -8), (0, 0, -60)) | dict(against=["R_peg", "wall"])])
    r = order.replay_step(m, 0)
    assert r["ok"] is False and set(r["between"]) == {"slab", "R_peg"}


def test_a_right_part_may_be_named(tmp_path):
    m = pair(tmp_path, [step("right peg", ["R_peg"], (0, 0, -60))], wall=(-21, -19))
    assert order.replay_step(m, 0)["worst_mm3"] > 10


@pytest.mark.parametrize("most", [0.05, 500, None, "much"])
def test_a_file_cannot_allow_more_overlap(tmp_path, most):
    """With limit_mm3 500 no way was ever blocked."""
    m = pair(tmp_path, [step("slab with its pegs", ["slab", "peg"], (0, 0, -8), (0, 0, -60))], wall=(-21, -19), limit_mm3=most)
    good, faults = order.sound(m.order)
    m.order = good
    assert order.replay_step(m, 0)["ok"] is False and bool(faults) == (not isinstance(most, (int, float)))


def test_a_mounted_part_is_not_left_off(tmp_path):
    m = pair(tmp_path, [step("slab with its pegs", ["slab", "peg"], (0, 0, -8), (0, 0, -60))], parts_not_placed=["peg", "wall"])
    good, faults = order.sound(m.order)
    assert good["parts_not_placed"] == ["wall"] and faults == ["parts_not_placed names peg, but step 1 mounts it; it is tested as mounted"]

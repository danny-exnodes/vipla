"""After a change units() does not measure again what it knows. The answer has to be the one of the search from rest, whatever was remembered."""
import json
import random
from types import SimpleNamespace

import manifold3d as mf
import numpy as np
import pytest
from conftest import write_stl

from wb import checks
from wb import escape as E
from wb.model import Model
from wb.pairs import Engine


def box(lo, hi):
    return mf.Manifold.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))


class Here(Engine):
    """The worker jobs run in this process, so a rule that a test breaks on purpose is broken in them too. rounds: number of jobs of each call."""
    rounds = ()

    def run(self, f, jobs, remember=True):
        self.rounds = [*self.rounds, len(jobs)]
        return {k: json.loads(json.dumps(f(self.model.cache, j))) for k, j in jobs.items()}, len(jobs)


class Bench:
    """One module whose parts change, with one memory. frame: names of the parts that are frame, the others are armour."""
    def __init__(self, folder, frame=()):
        self.folder, self.frame, self.engine = folder, frame, None
        (folder / "stl").mkdir(parents=True)

    def put(self, **solids):
        for f in (self.folder / "stl").glob("*.stl"):
            f.unlink()
        for n, g in solids.items():
            q = g.to_mesh()
            write_stl(self.folder / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
        parts = [dict(file=f"{n}.stl", name=n, copies=1, what="resin", kind="frame" if n in self.frame else "shell") for n in solids]
        (self.folder / "manifest.json").write_text(json.dumps(dict(parts=parts)), encoding="utf-8")
        if self.engine:
            self.engine.reload()
        else:
            self.engine = Here(Model.load(self.folder, self.folder / "cache"), 1, store=self.folder)
        self.engine.rounds = ()
        return self

    def ask(self, *unit, far=3.0, against=None, grip=True):
        there = set(self.engine.model.solids) - set(unit) if against is None else set(against)
        r, n = E.units(self.engine, [(unit, there, far, grip)])
        return r[unit, far], n

    def fresh(self, *unit, far=3.0):
        """The search from rest, without any memory; shapes simplified as in the workers"""
        m = self.engine.model
        near = SimpleNamespace(solids={n: g.simplify(E.FINE) for n, g in m.solids.items()}, parts=m.parts, kin=None, order=None)
        return E.escape(near, unit, far=far, simplify=False)


@pytest.fixture
def bench(tmp_path):
    made = []

    def make(frame=(), name="m"):
        made.append(Bench(tmp_path / name, frame))
        return made[-1]
    yield make
    for b in made:
        if b.engine:
            b.engine.close()


CUP = box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 6))
PEG = box((-2, -2, -2.9), (2, 2, 7))
HEAD = box((-2, -2, -2.9), (2, 2, 0))
LID = box((-5, -5, .1), (5, 5, 1)) - box((-1, -1, 0), (1, 1, 2))


def puzzle(rnd):
    """A peg in a block, with a hook, a crush rib, a lid or a ring by chance, sometimes all of it tilted"""
    w, d, h, c = rnd.uniform(1, 2), rnd.uniform(1, 2), rnd.uniform(2, 3), rnd.choice([.05, .1, .2, .3])
    peg, hollow = box((-w, -d, 0), (w, d, h)), box((-w - c, -d - c, -c), (w + c, d + c, 9))
    if rnd.random() < .6:
        x, z = rnd.uniform(.1, .5), rnd.uniform(.3, 1)
        peg += box((w, -.5, z), (w + x, .5, z + .8))
        hollow += box((w, -.5 - c, z - c), (w + x + c, .5 + c, z + .8 + c * rnd.choice([1, 6])))
        if rnd.random() < .4:
            hollow += box((-w - x - 2 * c, -d - c, -c), (w, d + c, 9))
    if rnd.random() < .4:
        peg += box((-w - 1.1 * c, -.2, .5), (0, .2, 1.2))
    S = dict(block=box((-5, -5, -2), (5, 5, h * .9)) - hollow, peg=peg)
    if rnd.random() < .6:
        S["lid"] = box((-5, -5, h + .1), (5, 5, h + .7)) - box((-w - .1, -d + rnd.uniform(-.2, .3), 0), (w + .1, d + .1, 20))
    if rnd.random() < .5:
        S["ring"] = box((-w - .8, -d - .8, h * .7), (w + .8, d + .8, h * .95)) - box((-w - c, -d - c, 0), (w + c, d + c, 20)) - S["block"]
    return {n: g.rotate((20, 33, 47)) for n, g in S.items()} if rnd.random() < .3 else S


def changed(S, rnd):
    S, kind, n = dict(S), rnd.choice(["move", "cut", "add", "shift", "gone"]), rnd.choice(list(S))
    lo, hi = np.array(S["peg"].bounding_box()).reshape(2, 3)
    p, s = np.array([rnd.uniform(*x) for x in zip(lo, hi)]), np.array([rnd.uniform(.1, .7) for _ in range(3)])
    if kind in ("move", "shift"):
        S[n] = S[n].translate(tuple(rnd.choice([0, .0025, .01] if kind == "move" else [0, .1, -.1]) for _ in range(3)))
    elif kind == "cut":
        S[n] -= box(p - s, p + s)
    elif kind == "gone" and n != "peg":
        del S[n]
    elif kind == "add":
        S[n] += box(p - s, p + s) - mf.Manifold.batch_boolean([g for k, g in S.items() if k != n] or [box((90, 90, 90), (91, 91, 91))], mf.OpType.Add)
    return S


# ------------------------------------------------------------------ the verdict
@pytest.mark.parametrize("seed", range(12))
def test_an_old_answer_never_changes_the_verdict(bench, seed):
    rnd = random.Random(seed)
    b, S = bench(), puzzle(rnd)
    for step in range(5):
        b.put(**S)
        for far in (1.0, 3.0):
            r, x = b.ask("peg", far=far)[0], b.fresh("peg", far=far)
            for k in ("out", "complete", "friction_only", "press"):
                assert r[k] == x[k], (step, far, k)
            assert r["out"] or r["largest_shift"] == x["largest_shift"]        # the pushes along the walls are measured against it
        S = changed(S, rnd)


def test_a_hook_that_is_cut_off_and_one_that_is_new(bench):
    b = bench()
    assert not b.put(block=CUP + LID, peg=HEAD).ask("peg")[0]["out"]
    assert b.put(block=CUP, peg=HEAD).ask("peg")[0]["out"]
    r, n = b.put(block=CUP, peg=HEAD, wall=LID).ask("peg")
    assert not r["out"] and r["complete"] and n == 1 and "wall" in r["stoppers"]          # the old way out is closed by something new


def test_the_parts_themselves_changed(bench):
    b = bench()
    assert b.put(block=CUP + LID, peg=HEAD.scale((.4, .4, 1))).ask("peg")[0]["out"]
    assert not b.put(block=CUP + LID, peg=HEAD).ask("peg")[0]["out"]
    assert b.put(block=CUP + LID, peg=HEAD.scale((.41, .41, 1))).ask("peg")[0]["out"]


def test_new_walls_give_new_ways(bench):
    """Pressed into an oblique hole the panel can leave only along it. The answer from the time when a lid held it has no grid of that direction, so the old border alone would say that it is held."""
    tilt = lambda g: g.rotate((20, 33, 47))
    hole, peg = box((-1.5, -1.5, -4), (1.5, 1.5, 9)), box((-1.52, -1.52, -4), (1.52, 1.52, 6)) + box((-4, -4, 5.1), (4, 4, 7))
    block, lid = tilt(box((-5, -5, -8), (5, 5, 5)) - hole), tilt(box((-5, -5, 7.02), (5, 5, 8)))
    b = bench()
    assert not b.put(block=block, panel=tilt(peg), lid=lid).ask("panel")[0]["out"]
    r, _ = b.put(block=block, panel=tilt(peg)).ask("panel")
    assert r["out"] and r["friction_only"] and list(r["press"]) == ["block"]


def test_the_walls_of_a_new_neighbour_give_ways_too(bench):
    """The ways along the walls come from every neighbour that touches, not only from those of the old answer."""
    b = bench()
    ways = lambda r: E._Walls(lambda: [E._unpack(r["proof"]["faces"][n], "<f4", 3) for n in r["proof"]["first"]]).ways
    r, _ = b.put(block=CUP + LID, peg=HEAD).ask("peg")
    assert not r["out"] and set(r["proof"]["faces"]) == {"block"}
    solids = dict(block=CUP + LID, peg=HEAD, pin=box((-.9, -.9, 0), (.9, .9, 2)).rotate((0, 0, 30)))
    again, _ = b.put(**solids).ask("peg")
    new, _ = bench(name="new").put(**solids).ask("peg")
    assert again["again"] and not new["again"] and set(again["proof"]["faces"]) == {"block", "pin"}
    assert len(ways(again)) == len(ways(new)) > len(ways(r)) and np.allclose(ways(again), ways(new))


def test_the_grip_of_a_press_fit_is_asked_again(bench):
    """Pressed on two sides, on one side only (nothing grips), on two sides again: the parts can leave each time."""
    rib, b = box((-2.11, -.2, -2.6), (2.11, .2, -.4)), bench()
    one_side = CUP - box((-3, -1, -2.8), (0, 1, 0))
    for block, grips in ((CUP, True), (one_side, False), (CUP.translate((0, 0, -.0025)), True), (one_side.translate((0, 0, -.0025)), False)):
        r, n = b.put(block=block, peg=PEG + rib).ask("peg")
        assert n == 1 and r["out"] and list(r["press"]) == ["block"] and r["friction_only"] is grips


# ------------------------------------------------------------------ the work that is saved
def test_only_what_is_new_is_measured(bench):
    """A changed neighbour is measured at every place again, the others are not."""
    b = bench()
    first, _ = b.put(block=CUP + LID, peg=HEAD, wall=box((5.2, -5, -5), (6, 5, 5))).ask("peg")
    r, n = b.put(block=CUP + LID, peg=HEAD, wall=box((5.21, -5, -5), (6, 5, 5))).ask("peg")
    assert n == 0                                            # out of reach
    r, n = b.put(block=(CUP + LID).translate((.0025, 0, 0)), peg=HEAD).ask("peg")
    assert n == 1 and r["again"] and not r["out"] and r["tests"] <= first["tests"] and r["largest_shift"] == b.fresh("peg")["largest_shift"]
    r, n = b.put(block=(CUP + LID).translate((.0025, 0, 0)), peg=HEAD, pin=box((-.9, -.9, .2), (.9, .9, 2))).ask("peg")
    assert n == 1 and not r["out"] and r["tests"] < first["tests"] / 3         # only the pin was measured, the block still blocks where it did


def test_how_far_was_tried_is_not_forgotten(bench):
    """A room with 0.6 mm of play. The new part inside it may never be asked at a shift that far, but the answer still speaks of positions so far away."""
    room, peg = box((-5, -5, -5), (5, 5, 5)) - box((-1.6, -1.6, -1.6), (1.6, 1.6, 1.6)), box((-1, -1, -1), (1, 1, 1))
    b = bench()
    first, _ = b.put(room=room, peg=peg).ask("peg")
    assert not first["out"] and first["complete"] and first["largest_shift"] > .6 and first["tried_shift"] > .6
    again, n = b.put(room=room, peg=peg, crumb=box((1.5, 1.5, 1.5), (1.52, 1.52, 1.52))).ask("peg")
    assert n == 1 and again["complete"] and again["tests"] < first["tests"] * .9       # only the crumb was measured, at the places that are free of the room
    assert again["tried_shift"] >= first["tried_shift"] and set(again["touched"]) == {"room", "crumb"}


def test_a_way_that_many_leave_free_is_free_for_fewer(bench):
    b = bench().put(block=CUP, peg=PEG, wall=box((5.2, -5, -5), (6, 5, 5)), post=box((-6, -5, -5), (-5.2, 5, 5)))
    assert b.ask("peg", grip=False)[1] == 1
    r, n = b.ask("peg", against={"block", "post"}, grip=False)
    assert r["out"] and n == 0
    assert b.ask("peg", against={"block", "wall"}, grip=False)[1] == 0
    b.put(block=CUP + LID, peg=PEG, wall=box((5.2, -5, -5), (6, 5, 5)))
    assert not b.ask("peg", against={"block"}, grip=False)[0]["out"]           # not the block of then


def test_the_same_way_known_from_two_answers():
    near = lambda *n: {k: [k, 0] for k in n}
    a = lambda path, *n: dict(out=True, mine={"u": ["u", 0]}, near=near(*n), touched={}, proof=dict(path=path))
    job = lambda *n, **k: dict(mine={"u": ["u", 0]}, near=near(*n), grip=False) | k
    assert E._out_anyway(job("a", "b"), [a([1], "a"), a([1], "b")])
    assert not E._out_anyway(job("a", "b"), [a([1], "a"), a([2], "b")])        # two ways, each closed by the other neighbour perhaps
    assert not E._out_anyway(job("a", "c"), [a([1], "a"), a([1], "b")])
    assert not E._out_anyway(job("a", near={"a": ["other", 0]}), [a([1], "a")]) and not E._out_anyway(job("a", mine={"u": ["other", 0]}), [a([1], "a")])
    assert not E._out_anyway(job("a", grip=True), [a([1], "a")])               # the press fits are another question


def test_one_job_for_all_questions_about_a_unit(bench):
    """In a room with 1.5 mm of play the peg gets 1 mm away, but not 3: a way for the short distance says nothing about the long one. Held within the short distance it is held within the long one."""
    far = lambda b: E.units(b.engine, [(("peg",), {"room"}, 1.0, False), (("peg",), {"room"}, 3.0)])
    room, peg = box((-5, -5, -5), (5, 5, 5)) - box((-2.5, -2.5, -2.5), (2.5, 2.5, 2.5)), box((-1, -1, -1), (1, 1, 1))
    b = bench()
    r, n = far(b.put(room=room, peg=peg))
    assert n == 2 and b.engine.rounds == [1] and r[("peg",), 1.0]["out"] and not r[("peg",), 3.0]["out"] and r[("peg",), 3.0]["largest_shift"] > 1.5
    r, n = far(b.put(room=room, peg=peg.scale((2.4, 2.4, 2.4))))
    assert not r[("peg",), 1.0]["out"] and not r[("peg",), 3.0]["out"] and r[("peg",), 3.0]["tests"] < r[("peg",), 1.0]["tests"] / 3


def test_answers_of_another_version_are_not_used(bench, monkeypatch):
    b = bench().put(block=CUP + LID, peg=HEAD)
    assert [b.ask("peg")[1], b.ask("peg")[1]] == [1, 0]
    monkeypatch.setattr(E, "_version", lambda: ["other manifold3d"])
    assert b.ask("peg")[1] == 1 and not b.ask("peg")[0]["again"]


# ------------------------------------------------------------------ the rules one by one
class Room:
    """Stands for _Room: the positions in 'shut' are blocked, by the neighbour named there"""
    def __init__(self, shut, far=3.0, step=1.0):
        self.shut, self.far, self.step, self.tests, self.turn, self.box, self.hit = shut, far, step, 0, False, dict.fromkeys(shut.values()), (1.0, 1.0)

    def place(self, k, axes):
        return E._shift(axes @ np.array(k[:3], float))

    def blocked(self, M, only=None, first=None, R=None):
        self.tests += 1
        n = self.shut.get(tuple(int(round(x)) for x in M[:3, 3]), "")
        return n if only is None or n in only else ""


    def pieces(self, n, R):
        return True

    def reach(self, v):
        return 1.0

    def stop(self, v, n, want):
        """Two steps thick: what stops at a position still does half a step beside it"""
        self.tests += 1
        k = tuple(int(round(x)) for x in v)
        return max(0.0, 0.5 - float(np.linalg.norm(v - k))) if self.shut.get(k) == n else 0.0


SHELL = {k[:3]: "a" if k[0] > 0 else "b" for k in E.MOVES}
search = lambda room, *a, fixed="ab", axes=np.eye(3): E._search(room, axes, 1000, E._Company(room.box, fixed), *a)


def test_a_fact_about_a_place_is_not_measured_again():
    old = search(Room(SHELL))
    assert old.complete and not old.out and old.inside == {E.ZERO} and len(old.border) == 26
    same = lambda a, b: (a.inside, a.border, a.way, a.out, a.complete) == (b.inside, b.border, b.way, b.out, b.complete)
    assert same(search(r := Room(SHELL), old, {"a", "b"}), old) and r.tests == 0
    assert same(search(r := Room(SHELL), old, {"b"}), old) and r.tests == 9
    gap = {k: n for k, n in SHELL.items() if k != (1, 0, 0)}
    assert search(Room(gap), old, {"b"}).out                                   # and the way goes on
    row = {tuple(np.add(k, m[:3]).tolist()): "a" for k in ((0, 0, 0), (1, 0, 0), (2, 0, 0)) for m in E.MOVES}
    row = {k: n for k, n in row.items() if k not in ((0, 0, 0), (1, 0, 0), (2, 0, 0))}
    long = search(Room(row))
    assert not long.out and search(Room(row, far=2.0), long, {"a"}).out        # two steps are out there


def test_a_position_that_is_shut_now_is_not_reached_any_more():
    """Inside the old border two steps to the right were free. Now something new stands on the first: neither may count as reached, and the new neighbour has to be named."""
    row = {(1, 0, 0), (2, 0, 0)}
    shut = {tuple(np.add(k, m[:3]).tolist()): "a" for k in [(0, 0, 0), *row] for m in E.MOVES}
    shut = {k: n for k, n in shut.items() if k not in row and k != (0, 0, 0)}
    old = search(Room(shut, far=9.0))
    assert E._steps(old.way[-1]) == 2
    new = Room({**shut, (1, 0, 0): "new"}, far=9.0)
    again = search(new, old, {"a"})
    assert again.inside == {E.ZERO} == search(Room(new.shut, far=9.0)).inside and again.border[1, 0, 0, 0, 0, 0] == ("new", "")


def test_how_much_a_shift_can_free():
    """The rule of _push: a shift by x takes at most x times half its surface from the overlap of two bodies."""
    rnd = random.Random(1)
    for _ in range(40):
        a, b = (mf.Manifold.sphere(rnd.uniform(1, 3), 32).scale([rnd.uniform(.2, 1) for _ in range(3)]).translate([rnd.uniform(-1, 1) for _ in range(3)]) for _ in "ab")
        v = np.array([rnd.uniform(-.2, .2) for _ in range(3)])
        w = a ^ b
        assert (a.translate(tuple(v.tolist())) ^ b).volume() >= w.volume() - np.linalg.norm(v) * w.surface_area() / 2 - 1e-6


# ------------------------------------------------------------------ units of a whole check
HOOK = box((-2, -2, 3), (2, 2, 12)) + box((-4, -4, 3), (4, 4, 5))
COVER = box((-6, -6, .5), (6, 6, 8)) - box((-2.2, -2.2, 2.8), (2.2, 2.2, 12.2)) - box((-4.2, -4.2, 2.8), (4.2, 4.2, 5.2))
WEIGHT = box((-1, 6.1, .5), (1, 9, 8))
PLATE = box((-20, -20, -3), (20, 20, 0))
CAGE = PLATE + (box((-9, -9, -1), (9, 12, 9)) - box((-6.2, -6.2, -2), (6.2, 9.2, 10))) + box((-7, -3, 8.1), (-5, 3, 9)) + box((5, -3, 8.1), (7, 3, 9))


@pytest.mark.parametrize("backwards", [False, True])
def test_a_company_is_found_whichever_stopper_is_named(bench, monkeypatch, backwards):
    """Hook and cover are held by a cage of the frame. Without it they leave together, each alone is stopped by the other one. A loose weight stands beside them: which of several neighbours is named at a
    position must not matter."""
    if backwards:
        enter = E._Room.enter
        monkeypatch.setattr(E._Room, "enter", lambda self, box, far: (enter(self, box, far), self.order.reverse())[0])
    b = bench(frame={"plate"})
    assert checks.escapes(b.put(plate=CAGE, hook=HOOK, cover=COVER, weight=WEIGHT).engine)["loose"] == ["weight"]
    r = checks.escapes(b.put(plate=PLATE, hook=HOOK, cover=COVER, weight=WEIGHT).engine)
    assert "hook + cover" in r["loose"] or "cover + hook" in r["loose"], r


def test_the_questions_of_the_last_run_are_asked_in_one_round(bench):
    b = bench(frame={"plate"})
    S = dict(hook=HOOK, cover=COVER, weight=WEIGHT)
    checks.escapes(b.put(plate=CAGE, **S).engine)
    assert sum(n > 0 for n in b.engine.rounds) > 1
    r = checks.escapes(b.put(plate=CAGE.translate((.005, 0, 0)), **S).engine)
    assert sum(n > 0 for n in b.engine.rounds) == 1 and r["searched"] > 0 and r["loose"] == ["weight"]

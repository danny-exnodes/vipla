"""What a check says may depend on the shapes only: not on what is remembered, not on the names, not on the number of walls. And a damaged memory is no reason to stop."""
import json
import os
import random
import sqlite3

import manifold3d as mf
import numpy as np
import pytest
from test_escape_again import CUP, HEAD, LID, bench, box  # noqa: F401

from wb import checks
from wb import escape as E
from wb.pairs import Store

ROLL, PITCH, YAW = 20, 33, 47


def tilt(g, a=(ROLL, PITCH, YAW)):
    return g.rotate(a)


def verdict(r):
    group = lambda t: " + ".join(sorted(t.split(":")[0].split(" + ")))
    return {k: sorted(map(group, r[k])) for k in ("loose", "no_positive_catch", "not_proven", "holds")}


# ------------------------------------------------------------------ two parts that hold each other and leave together along slanting pegs
C = 6.5                                                      # height of the ball


def pair(ball, lid):
    """A ball on a square peg, a cover with the socket for a ball of 5 mm and a peg of its own, both pegs in the frame. lid: a wall of the frame above them"""
    frame = box((-9, -9, -6), (9, 9, 0)) - box((-1, -1, -4), (1, 1, 1)) - box((-7.5, -7.5, -2), (-5.5, -5.5, 1))
    if lid:
        frame += box((-9.5, -9.5, -1), (9.5, 9.5, C + 8.5)) - box((-8.5, -8.5, -2), (8.5, 8.5, C + 7.5)) + box((-.9, -.9, C + 4.6), (.9, .9, C + 8))
    cover = box((-8, -8, C - 2), (8, 8, C + 6)) - mf.Manifold.sphere(5, 8).translate((0, 0, C)) + box((-7.5, -7.5, -2), (-5.5, -5.5, C - 1)) - box((-1.2, -1.2, C), (1.2, 1.2, C + 9))
    return dict(frame=tilt(frame), ball=tilt(box((-1, -1, -4), (1, 1, 3)) + mf.Manifold.sphere(ball, 8).translate((0, 0, C))), cover=tilt(cover))


def named(S, frame):
    return {frame if n == "frame" else n: g for n, g in S.items()}


@pytest.mark.parametrize("frame", ["aframe", "zframe"])
@pytest.mark.parametrize("before", [[(3, True)], [(3, True), (3, False)], []])
def test_a_pair_that_falls_out_is_loose_whatever_was_remembered_or_is_first_in_the_alphabet(bench, frame, before):
    """The lid held both parts, a small ball had play in its socket. Now the lid is gone and the ball fits. On the frame both parts are tight and slanting: only a push along the pegs shows that they
    stop each other there, and not the frame."""
    b = bench(frame={frame})
    for ball, lid in before:
        r = checks.escapes(b.put(**named(pair(ball, lid), frame)).engine)
        assert not lid or r["loose"] == []
    r = checks.escapes(b.put(**named(pair(5, False), frame)).engine)
    assert verdict(r)["loose"] == ["ball + cover"] and len(r["problems"]) == 1


def test_all_who_stop_a_part_at_one_place_have_to_come_along(bench):
    """The slide is stopped upwards by two clips at once and everywhere else by the frame. The question names both together, not the one that was asked first; if a clip belongs to the frame, nobody can help."""
    S = dict(frame=box((-5, -5, -5), (5, 5, 0)) - box((-1, -1, -3), (1, 1, 1)), slide=box((-1, -1, -3), (1, 1, 2)), left=box((-3, -1, 2.02), (-.2, 1, 3)), right=box((.2, -1, 2.02), (3, 1, 3)))
    b = bench(frame={"frame"}).put(**S)
    there = {"frame", "left", "right"}
    r, _ = E.units(b.engine, [(("slide",), there, 3.0, True, {"frame"})])
    assert r[("slide",), 3.0]["company"] == [["left", "right"]]
    r, n = E.units(b.engine, [(("slide",), there, 3.0, True, {"frame", "left"})])
    assert n == 1 and r[("slide",), 3.0]["company"] == []    # the obstacles are the same, the remembered answer is not
    assert verdict(checks.escapes(b.engine))["loose"] == ["left", "left + right + slide", "right"]


def test_sets_that_contain_another_one_are_left_out():
    c = E._Company("abcf", "f")
    c.add("ab"), c.add("abc")
    assert c.sets == [{"a", "b"}] and c.enough == {"f"}
    c.add("b"), c.add("bc")
    assert c.sets == [{"b"}] and c.enough == {"f", "b"}


# ------------------------------------------------------------------ the same whatever is remembered and however the parts are called
def crowd(rnd):
    """A slanting frame with two tight pegs, their heads catch each other or not; sizes by chance"""
    g, h, z = rnd.choice([0, .005, .05]), rnd.choice([0, .02, .1]), rnd.choice([.05, .4])
    peg = lambda x, e: box((x - 1 - e, -1 - e, -4 - e), (x + 1 + e, 1 + e, 1))
    frame = box((-6, -4, -6), (6, 4, 0)) - peg(-3, g) - peg(3, h)
    if rnd.random() < .4:
        frame += box((-6, 3, -1), (6, 4, 5)) + box((-6, rnd.choice([-1, 1, 2.5]), 4), (6, 4, 5))
    left = peg(-3, 0) + box((-5, -2, .02), (rnd.choice([-1, 1, 2]), 2, 1))
    right = peg(3, 0) + box((rnd.choice([1.2, -.5, 0]), -2, 1 + z), (5, 2, 2 + z)) + box((2, -1, 0), (4, 1, 2)) - left
    S = dict(frame=frame, left=left, right=right)
    if rnd.random() < .5:
        S["pin"] = mf.Manifold.cylinder(6, .5, .5, 20).translate((-4, 0, -2))
        S.update(frame=frame - mf.Manifold.cylinder(9, .5, .5, 20).translate((-4, 0, -2)), left=left - mf.Manifold.cylinder(9, .5, .5, 20).translate((-4, 0, -2)), right=right - S["pin"])
    a = rnd.choice([(20, 33, 47), (0, 27, 0), (0, 0, 0)])
    return {n: g.rotate(a) for n, g in S.items() if g.volume() > .01}


@pytest.mark.parametrize("seed", range(8))
def test_names_and_memory_change_nothing(bench, seed):
    """One memory over all states against an empty one, and against an empty one where every part has another name and stands at another place in the list."""
    rnd = random.Random(seed)
    b = bench(frame={"frame"})
    for i in range(3):
        S = crowd(rnd)
        want = checks.escapes(bench(frame={"frame"}, name=f"new{i}").put(**S).engine)
        got = checks.escapes(b.put(**S).engine)
        assert verdict(got) == verdict(want)
        other = dict(zip(S, rnd.sample(["a", "k", "p", "x", "z"], len(S))))
        back = {v: k for k, v in other.items()}
        r = verdict(checks.escapes(bench(frame={other["frame"]}, name=f"named{i}").put(**{other[n]: S[n] for n in rnd.sample(list(S), len(S))}).engine))
        assert {k: sorted(" + ".join(sorted(back[x] for x in t.split(" + "))) for t in v) for k, v in r.items()} == verdict(want)


def test_a_remembered_answer_is_the_one_of_an_empty_memory(bench):
    """Not only the verdict: the same places, the same blockers, the same shift, the same company"""
    b, S = bench(), dict(block=CUP, peg=HEAD, lid=LID, post=box((5.1, -5, -5), (6, 5, 5)))
    b.put(**S).ask("peg")
    S["lid"] = LID.translate((0, 0, .1)) + box((-1.5, -1.5, .1), (0, 0, 1))
    x, _ = bench(name="new").put(**S).ask("peg")
    r, n = b.put(**S).ask("peg")
    assert n == 1 and r["again"] and not x["again"]
    for k in ("out", "complete", "largest_shift", "company", "positions", "press"):
        assert r[k] == x[k], k
    a, c = (E._Grid.unpack(y["proof"]["grids"][0]) for y in (r, x))
    assert a.inside == c.inside and set(a.border) == set(c.border) and a.way == c.way


# ------------------------------------------------------------------ slanting ways
def pin(gap, n=48, cap=0):
    """A round pin with a countersunk head in its hole: 48 walls round it, 48 under the head, and only one way out"""
    f = lambda e: mf.Manifold.cylinder(2.5, 1.5 + e, 4 + e, n) + mf.Manifold.cylinder(4, 1.5 + e, 1.5 + e, n).translate((0, 0, -4))
    S = dict(base=box((-6, -6, -6), (6, 6, 2.5)) - f(gap), pin=f(0) + mf.Manifold.cylinder(1, 4, 4, n).translate((0, 0, 2.5)))
    if cap:
        S["base"] += box((-6, -6, 2.4), (6, 6, 6)) - box((-4.5, -4.5, 0), (4.5, 4.5, 3.5 + cap))
    return S


@pytest.mark.parametrize("angle", [(20, 33, 47), (0, 5, 0), (0, 15, 0), (0, .2, 0)])
@pytest.mark.parametrize("gap", [0, .01, .02, .05])
def test_a_tight_slanting_pin_is_loose(bench, angle, gap):
    b = bench(frame={"base"}).put(**{n: g.rotate(angle) for n, g in pin(gap).items()})
    assert checks.escapes(b.engine)["loose"] == ["pin"]


@pytest.mark.parametrize("cap", [.02, .5, 2])
def test_a_tight_slanting_pin_under_a_cap_is_held(bench, cap):
    r = checks.escapes(bench(frame={"base"}).put(**{n: tilt(g) for n, g in pin(0, cap=cap).items()}).engine)
    assert r["loose"] == [] and r["holds"] == ["pin"] and r["not_proven"] == []


def test_a_tight_slanting_plate_leaves_its_slot(bench):
    """Between two parallel walls no two walls give a way, every way in their plane is one."""
    plate, slot = mf.Manifold.cylinder(1, 3, 3, 40), box((-4, -4, -2), (4, 4, 3)) - box((-3.3, -3.3, 0), (9, 3.3, 1))
    r = checks.escapes(bench(frame={"slot"}).put(slot=tilt(slot), plate=tilt(plate)).engine)
    assert r["loose"] == ["plate"]


def test_no_direction_is_forgotten():
    """The cells cover the sphere: every direction lies in a cell of each size, as near to its middle as the cell says."""
    rnd = np.random.default_rng(1)
    D = rnd.normal(size=(300, 3))
    D /= np.linalg.norm(D, axis=1)[:, None]
    for k in (1, 2, 3):
        cells = [E._cell(f, i, j, k) for f in range(6) for i in range(2 ** k) for j in range(2 ** k)]
        c, r = np.array([c for c, _ in cells]), np.array([r for _, r in cells])
        assert (np.linalg.norm(D[:, None] - c, axis=2) <= r).any(1).all()


def test_a_direction_that_is_not_settled_is_no_proof(bench, monkeypatch):
    """Without the exact ways along the walls the way of the tight pin is not found. Then the check may not say that the pin is held."""
    monkeypatch.setattr(E._Walls, "near", lambda *a: [])
    monkeypatch.setattr(E._Walls, "rough", lambda *a: [])
    monkeypatch.setattr(E, "LEAST", .05)
    r = checks.escapes(bench(frame={"base"}).put(**{n: tilt(g) for n, g in pin(0).items()}).engine)
    assert r["holds"] == [] and r["not_proven"] == ["pin"]


def test_an_obstacle_that_is_passed_further_on_is_a_proof(bench):
    """The ball is a little smaller than the socket of the cover. Pushed along its peg the cover meets the ball after 1.4 mm and is past it at 2.5 mm: each part alone is held by the other, only both
    together are loose. That the cover would be free again further on is no reason for 'not proven'."""
    S = pair(4, False)
    S["frame"] -= tilt(box((-7.505, -7.505, -2.1), (-5.495, -5.495, 1)))
    r = checks.escapes(bench(frame={"frame"}).put(**S).engine)
    assert verdict(r)["loose"] == ["ball + cover"] and r["not_proven"] == [] and verdict(r)["holds"] == ["ball", "cover"]


def test_what_stops_at_one_place_stops_round_it(bench):
    """The promise a settled cell rests on. Tested with shifts of the largest size it allows"""
    b = bench().put(block=CUP + LID, peg=HEAD)
    m = b.engine.model
    room = E._Room(m.solids["peg"], m.solids, simplify=False)
    room.enter({"block": E._bb(m.solids["block"])}, 3.0)
    rnd = np.random.default_rng(2)
    seen = 0
    for _ in range(60):
        v = rnd.uniform(-.34, .34, 3)
        r = room.stop(v, "block", 1e9)
        assert (r > 0) == bool(room.blocked(E._shift(v)))
        for _ in range(4 if r else 0):
            d = rnd.normal(size=3)
            w = v + d / np.linalg.norm(d) * r * .999
            seen += 1
            assert (m.solids["peg"].translate(tuple(w.tolist())) ^ m.solids["block"]).volume() > E.TOL
    assert seen > 100


# ------------------------------------------------------------------ a damaged memory
def full(folder):
    s = Store(folder)
    for i in range(300):
        s.remember(b"k%d" % i, dict(n=i, text="x" * 300))
        s.put([(b"p%d" % i, float(i), None)])
    s.close()
    return folder / "pairs.sqlite"


def use(folder):
    s = Store(folder)
    try:
        r, p = s.recall([b"k%d" % i for i in range(300)]), s.get([b"p%d" % i for i in range(300)])
        s.remember(b"new", [1])
        s.put([(b"new", 1.0, 2.0)])
        assert s.recall([b"new"]) == {b"new": [1]} and s.get([b"new"]) == {b"new": (1.0, 2.0)}
        return r, p
    finally:
        s.close()


@pytest.mark.parametrize("where", ["head", "table", "middle", "tail", "half", "text"])
def test_a_damaged_memory_is_set_aside(tmp_path, capsys, where):
    f = full(tmp_path)
    whole = f.read_bytes()
    n, noise = len(whole), os.urandom(6000)
    bad = dict(head=noise + whole[6000:], table=whole[:100] + noise[:3900] + whole[4000:], middle=whole[:n // 2] + noise + whole[n // 2 + 6000:], tail=whole[:-6000] + noise, half=whole[:n // 2], text=b"no database" * 900)[where]
    f.write_bytes(bad)
    r, p = use(tmp_path)
    assert all(r[k]["n"] == int(k[1:]) for k in r) and all(v == (float(k[1:]), None) for k, v in p.items())
    if where != "tail":                                      # there the damage may lie in a page nobody reads
        assert (tmp_path / "pairs-damaged.sqlite").exists() and "was damaged" in capsys.readouterr().err
    aside = tmp_path / "pairs-damaged.sqlite"
    assert not aside.exists() or aside.read_bytes()[:50] == bad[:50]
    if where == "tail":
        return
    use(tmp_path)                                            # and the next program starts without any trouble
    assert "was damaged" not in capsys.readouterr().err


def test_one_changed_character_is_noticed(tmp_path, capsys):
    """Still JSON, and still a number"""
    f = full(tmp_path)
    db = sqlite3.connect(f)
    with db:
        assert db.execute("UPDATE memo SET result = replace(result, '\"n\": 7,', '\"n\": 8,')").rowcount
    db.close()
    s = Store(tmp_path)
    assert s.recall([b"k7"]) == {} and "was damaged" in capsys.readouterr().err
    s.close()


def test_results_without_a_check_sum_are_not_read(tmp_path, capsys):
    """Rows of the workbench before check sums; a program that still runs may read and write them"""
    s = Store(tmp_path)
    with s.db:
        s.db.execute("INSERT INTO memo VALUES (?, ?)", (b"k", json.dumps(dict(n=1))))
    assert s.recall([b"k"]) == {} and capsys.readouterr().err == ""
    s.close()


def test_other_faults_are_not_hidden(tmp_path, monkeypatch):
    """Locked, full, not readable: the file may be sound, so it stays where it is and the fault is told."""
    s = Store(tmp_path)
    s.remember(b"k", [1])
    s.db.execute("PRAGMA busy_timeout = 100")
    other = sqlite3.connect(s.file)
    other.execute("BEGIN IMMEDIATE")
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        s.remember(b"k", [2])
    other.rollback()
    other.close()
    s.db.execute(f"PRAGMA max_page_count = {s.db.execute('PRAGMA page_count').fetchone()[0]}")
    with pytest.raises(sqlite3.OperationalError, match="full"):
        s.remember(b"k2", ["x" * 100000])
    assert s.recall([b"k"]) == {b"k": [1]} and not (tmp_path / "pairs-damaged.sqlite").exists()
    s.close()
    (tmp_path / "folder/pairs.sqlite").mkdir(parents=True)
    with pytest.raises(sqlite3.OperationalError, match="open"):
        Store(tmp_path / "folder")


def test_a_damaged_memory_in_use_elsewhere_is_named(tmp_path):
    f = full(tmp_path)
    f.write_bytes(b"no database" * 900)
    with open(f, "rb"):
        if os.name != "nt":
            pytest.skip("only Windows refuses to rename an open file")
        with pytest.raises(OSError, match="in use by another program"):
            Store(tmp_path)


def test_a_check_goes_on_with_a_damaged_memory(bench):
    b = bench(frame={"block"})
    assert checks.escapes(b.put(block=CUP + LID, peg=HEAD).engine)["holds"] == ["peg"]
    with b.engine.store.db as db:
        db.execute("UPDATE memo SET result = substr(result, 1, 40)")
    assert checks.escapes(b.put(block=CUP, peg=HEAD).engine)["loose"] == ["peg"]
    assert (b.folder / "pairs-damaged.sqlite").exists()

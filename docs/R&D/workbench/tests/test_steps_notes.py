"""Assembly steps, notes and concept pictures: /api/steps, /api/notes, /api/concept and the command wb.py notes."""
import base64
import io
import json
import re
import time

import manifold3d as mf
import numpy as np
import pytest
from conftest import make_folder, write_stl
from PIL import Image

from wb import order

from wb import api_notes, api_params, api_steps  # noqa: E402
from wb.pairs import Engine  # noqa: E402


def png(colour=(200, 30, 30)):
    b = io.BytesIO()
    Image.new("RGB", (8, 6), colour).save(b, "PNG")
    return b.getvalue()


def data_url(data):
    return "data:image/png;base64," + base64.b64encode(data).decode()


def finished(s, limit=280):
    """Ask until the replay ends; every answer on the way must be usable."""
    end, seen = time.monotonic() + limit, []
    while time.monotonic() < end:
        r = s.get("/api/steps")
        seen.append(r["done"])
        assert r["state"] in ("running", "done"), r
        if r["state"] == "done":
            assert seen == sorted(seen)
            return r
        time.sleep(0.2)
    pytest.fail(f"replay not finished after {limit} s: {seen[-1]}")


# ------------------------------------------------------------------ steps
def test_steps_are_those_of_the_replay(site, lower):
    """The page shows what order.replay says, for every one of the 131 steps, and names the 24 without a path."""
    r, want = finished(site), order.replay(lower)
    assert r["total"] == r["done"] == len(r["steps"]) == 131
    assert sum(s["path"] is None for s in r["steps"]) == 24
    for a, b in zip(r["steps"], want):
        for k in ("step", "parts", "ok", "worst_mm3", "between", "note", "hook_mm3", "against"):
            assert a[k] == b[k], (b["step"], k)


def test_page_and_check_agree_on_the_snags(site, lower):
    """The check accepts seven snags that the build order itself records. The page must call the same steps known, and the others not."""
    from wb import checks
    r = finished(site)
    steps = {k: [i + 1 for i, s in enumerate(r["steps"]) if s["state"] == k] for k in ("clear", "known", "snag", "untested")}
    with Engine(lower, 2) as e:
        want = checks.assembly(e)
    number = lambda rows: sorted({int(re.search(r"step (\d+) ", t)[1]) for t in rows})
    assert steps["known"] == number(want["snags"]) and len(steps["known"]) == 7
    assert steps["snag"] == number(want["problems"]) == []
    assert steps["untested"] == [i + 1 for i in want["no_path"]]
    assert all(not s["note"] or s["why"] != s["note"] for s in r["steps"])


@pytest.mark.parametrize("record, state", [(None, "snag"), (0.2, "known"), (0.1, "snag"), (5, "snag")])
def test_which_snag_is_known(record, state):
    """Known is only what the file records at about this size, and small: 0.2 mm3 found."""
    row = dict(ok=False, worst_mm3=0.2 if record != 5 else 4.9, recorded_mm3=record, recorded_ok=None if record is None else False, note="")
    assert api_steps.state_of(row) == state


def test_a_large_snag_of_the_file_that_is_not_found_here_is_no_clear_step():
    assert api_steps.state_of(dict(ok=True, worst_mm3=0.0, recorded_mm3=0.9, recorded_ok=False, note="")) == "snag"
    assert api_steps.state_of(dict(ok=True, worst_mm3=0.0, recorded_mm3=0.2, recorded_ok=False, note="")) == "known"
    assert api_steps.state_of(dict(ok=None, worst_mm3=None, recorded_mm3=0.9, recorded_ok=False, note="x")) == "untested"


def test_short_path_is_the_same_way(lower):
    """A straight way is sent as its two ends; put back at the places of the replay it is the same way."""
    straight = [np.array(p) for p in (order.replay_step(lower, i)["path"] for i in (0, 2, 3)) if p]
    for P in straight:
        S = np.array(api_steps.shorten(P))
        assert len(S) == 2
        t = np.linspace(0, 1, len(P))[:, None, None]
        assert np.abs(S[0] * (1 - t) + S[1] * t - P).max() < 1e-9


def test_bent_path_is_kept_whole():
    P = np.tile(np.eye(4), (4, 1, 1))
    P[:, :3, 3] = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (2, 1, 0)]
    assert np.array_equal(api_steps.shorten(P), P)


def box_module(tmp_path, way=(0, 0, 1)):
    root = tmp_path / "boxes"
    (root / "stl").mkdir(parents=True)
    for n, z in (("base", 0), ("mid", 10.1), ("lid", 20.2)):
        q = mf.Manifold.cube((10, 10, 10)).translate((0, 0, z)).to_mesh()
        write_stl(root / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
    (root / "manifest.json").write_text(json.dumps(dict(parts=[dict(file=f"{n}.stl", name=n, copies=1, what="resin") for n in ("base", "mid", "lid")])), encoding="utf-8")
    (root / "build-order.json").write_text(json.dumps(dict(order=[dict(step="mid", parts=["mid"], way_out_world=list(way)), dict(step="lid", parts=["lid"], way_out_world=[0, 0, 1])])), encoding="utf-8")
    return root


def test_step_says_what_stands_there(serve, tmp_path):
    """The page shows only what is mounted at that moment: a part of a later step must not hang in the air."""
    r = finished(serve(box_module(tmp_path)))
    assert [s["present"] for s in r["steps"]] == [["base"], ["base", "mid"]]
    assert [s["ok"] for s in r["steps"]] == [True, True]


def test_a_part_the_file_forgot_is_named(serve, tmp_path):
    """mid goes down through base, which stands there from the start, but the step's own list does not name it. The page must not say no more than 'free'."""
    root = box_module(tmp_path)
    d = json.loads((root / "build-order.json").read_text(encoding="utf-8"))
    d["order"].insert(0, dict(step="base", parts=["base"], way_out_world=[0, 0, -1]))
    d["order"][1:] = [dict(step="lid", parts=["lid"], way_out_world=[0, 0, 1]), dict(step="mid", parts=["mid"], way_out_world=[0, 0, -1], against=["lid"])]
    (root / "build-order.json").write_text(json.dumps(d), encoding="utf-8")
    alone, _, mid = finished(serve(root))["steps"]
    assert mid["ok"] is True and list(mid["forgotten"]) == ["base"] and mid["forgotten"]["base"] > 100 and mid["present"] == ["lid"]
    assert alone["against"] == 0 and alone["forgotten"] == {}


def test_changed_order_is_replayed_after_a_reload(serve, tmp_path):
    """The remembered result belongs to the old folder: mid pushed through the lid that is not there yet is fine, mid through the base is not."""
    root = box_module(tmp_path)
    s = serve(root)
    assert finished(s)["steps"][0]["ok"] is True
    d = json.loads((root / "build-order.json").read_text(encoding="utf-8"))
    d["order"][0]["way_out_world"] = [0, 0, -1]
    (root / "build-order.json").write_text(json.dumps(d), encoding="utf-8")
    s.post("/api/reload")
    x = finished(s)["steps"][0]
    assert x["ok"] is False and x["between"] == ["mid", "base"]


def test_folder_changed_behind_the_server_is_told(serve, tmp_path):
    """The workers read the folder again. If it is no longer the one on the page, their result must not be shown as its result."""
    root = box_module(tmp_path)
    f = root / "build-order.json"
    f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), "made": time.time_ns()}), encoding="utf-8")      # never seen before: a remembered result would rightly be shown
    s = serve(root)
    d = json.loads((root / "build-order.json").read_text(encoding="utf-8"))
    d["order"][0]["way_out_world"] = [0, 0, -1]
    (root / "build-order.json").write_text(json.dumps(d), encoding="utf-8")
    end = time.monotonic() + 120
    while (r := s.get("/api/steps"))["state"] == "running" and time.monotonic() < end:
        time.sleep(0.1)
    assert r["state"] == "failed" and "Nạp lại" in r["error"]


def test_failed_replay_is_told_once_and_then_tried_again(serve, tmp_path, monkeypatch):
    """A machine short of memory for a moment must not leave the tool dead until the module is loaded again, and the page must say what to do."""
    def full(self):
        raise MemoryError("bad allocation")
    s = serve(box_module(tmp_path))
    with monkeypatch.context() as mp:
        mp.setattr(api_steps.Replay, "remembered", full)
        end = time.monotonic() + 60
        while (r := s.get("/api/steps"))["state"] == "running" and time.monotonic() < end:
            time.sleep(0.05)
        assert r["state"] == "failed" and "hết bộ nhớ" in r["error"] and "MemoryError" not in r["error"]
    r = finished(s)
    assert r["state"] == "done" and [x["ok"] for x in r["steps"]] == [True, True]


def test_replay_keeps_to_the_number_of_workers_asked_for(serve, tmp_path, monkeypatch):
    """`serve --jobs 1` on a busy machine still started three."""
    asked, real = [], api_steps.ProcessPoolExecutor
    monkeypatch.setattr(api_steps, "ProcessPoolExecutor", lambda n, **k: asked.append(n) or real(n, **k))
    monkeypatch.setattr(api_steps.Replay, "remembered", lambda self: False)                      # by an earlier run of this test
    m = box_module(tmp_path)
    order = json.loads((m / "build-order.json").read_text(encoding="utf-8"))
    order["order"] = order["order"][:1] + [order["order"][-1]] * 3
    (m / "build-order.json").write_text(json.dumps(order), encoding="utf-8")
    s = serve(m)
    s.app.engine.jobs = 1
    assert finished(s)["state"] == "done" and asked == [1]


def test_steps_without_build_order(serve, tmp_path):
    r = serve(make_folder(tmp_path / "one")).get("/api/steps")
    assert r["state"] == "none" and r["steps"] == [] and "build-order.json" in r["error"]


# ------------------------------------------------------------------ notes
@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr(api_notes, "FOLDER", tmp_path / "notes")
    return make_folder(tmp_path / "gadget")


NOTE = dict(solid="cube", point_in_body=[1, 2, 10], text="mỏng quá <img src=x onerror=alert(1)>", view=dict(position=[0, 90, 0], target=[5, 5, 5], q={}))


def test_note_survives_a_restart(serve, folder):
    a = serve(folder, fresh=True).post("/api/notes", {**NOTE, "picture": data_url(png())})
    assert a["status"] == "open" and a["part"] == "cube"
    s = serve(folder, fresh=True)
    got = s.get("/api/notes")["notes"]
    assert got == [a] and got[0]["text"] == NOTE["text"]     # kept as written: making it harmless is the job of the page, which shows it as text
    status, head, data = s.ask("GET", f"/api/notes/{a['id']}/picture")
    assert status == 200 and head["Content-Type"] == "image/png" and data == png()


def test_note_done_and_open_again(serve, folder):
    s = serve(folder, fresh=True)
    a, b = s.post("/api/notes", NOTE), s.post("/api/notes", NOTE)
    assert a["id"] != b["id"] and a["picture"] is None
    assert s.json("PATCH", f"/api/notes/{a['id']}", {"status": "done"})["status"] == "done"
    assert [n["status"] for n in s.get("/api/notes")["notes"]] == ["done", "open"]
    assert s.json("PATCH", f"/api/notes/{a['id']}", {"status": "open", "text": "khác"})["text"] == "khác"


@pytest.mark.parametrize("change", [dict(solid="nothing"), dict(text="  "), dict(text=5), dict(point_in_body=[1, 2]), dict(point_in_body=[1, 2, "3"]), dict(point_in_body=[1, 2, 1e999]), dict(view=[]),
                                    dict(picture="data:text/html;base64,PGI+"), dict(picture=data_url(b"<script>")), dict(picture="data:image/png;base64,***"), dict(text="x" * 5000)])
def test_wrong_note_is_refused_and_nothing_is_kept(serve, folder, change):
    s = serve(folder, fresh=True)
    body = json.dumps({**NOTE, **change}).encode()
    assert s.ask("POST", "/api/notes", body)[0] == 400
    assert s.get("/api/notes")["notes"] == [] and not list(api_notes.FOLDER.rglob("*.png"))


def test_wrong_change_of_a_note(serve, folder):
    s = serve(folder, fresh=True)
    a = s.post("/api/notes", NOTE)
    s.json("PATCH", f"/api/notes/{a['id']}", {"status": "gone"}, 400)
    s.json("PATCH", f"/api/notes/{a['id']}", {"picture": "../x"}, 400)
    s.json("PATCH", "/api/notes/99", {"status": "done"}, 404)
    s.get("/api/notes/..%2f..%2fnotes/picture", 404)
    assert s.get("/api/notes")["notes"] == [a]


def test_damaged_notes_file_is_not_overwritten(serve, folder):
    s = serve(folder, fresh=True)
    s.post("/api/notes", NOTE)
    f = next(api_notes.FOLDER.rglob("notes.json"))
    f.write_text("[{", encoding="utf-8")
    s.json("POST", "/api/notes", NOTE, 409)
    assert f.read_text(encoding="utf-8") == "[{"


def test_notes_follow_the_module_through_its_versions(serve, folder, tmp_path, monkeypatch):
    """A note pinned on the module or on any built version is seen on all of them, and says where it was pinned."""
    monkeypatch.setattr(api_params, "BUILDS", tmp_path / "builds")
    s = serve(folder, fresh=True)
    a = s.post("/api/notes", {**NOTE, "picture": data_url(png())})
    versions = []
    for time_ in ("20261223-100000", "20261223-100500"):
        v = tmp_path / f"builds/gadget-{time_}"
        make_folder(v / "out")
        (v / "build.json").write_text(json.dumps(dict(tool=api_params.TOOL, source=str(folder), values={})), encoding="utf-8")
        versions.append(v)
    s.app.open(versions[0] / "out")
    b = s.post("/api/notes", {**NOTE, "text": "on the version"})
    assert a["id"] != b["id"] and a["version"] is None and b["version"] == versions[0].name
    for place in (versions[0] / "out", versions[1] / "out", folder):
        s.app.open(place)
        assert s.get("/api/notes")["notes"] == [a, b]
        assert s.ask("GET", f"/api/notes/{a['id']}/picture")[0] == 200
        assert s.json("PATCH", f"/api/notes/{b['id']}", {"status": "open"}) == b
    assert [f.name for f in api_notes.FOLDER.iterdir()] == ["gadget"]


BAD_VIEWS = ['{"q":{"lid":NaN}}', '{"q":{"lid":1e999}}', '{"q":[1]}', '{"q":{"lid":"1"}}', '{"q":{"lid":1' + "0" * 400 + "}}", '{"position":[1,2]}', '{"position":[1,2,Infinity]}', '{"target":5}', '{"hidden":5}', '{"hidden":[1]}', '{"x":NaN}',
             '{"x":"\\ud800"}']


@pytest.mark.parametrize("view", BAD_VIEWS)
def test_a_view_the_page_cannot_read_is_refused(serve, folder, view):
    """One NaN in the file makes the whole list unreadable for a browser."""
    s = serve(folder, fresh=True)
    body = json.dumps({k: v for k, v in NOTE.items() if k != "view"})[:-1] + ', "view": ' + view + "}"
    status, _, data = s.ask("POST", "/api/notes", body.encode())
    assert status == 400, data
    assert s.get("/api/notes")["notes"] == []


@pytest.mark.parametrize("change", [dict(point_in_body=[10**400, 0, 0]), dict(text="\ud800 hi")])
def test_numbers_and_letters_nobody_can_write_are_400(serve, folder, change):
    s = serve(folder, fresh=True)
    assert s.ask("POST", "/api/notes", json.dumps({**NOTE, **change}).encode())[0] == 400
    s.post("/api/notes", NOTE)
    assert s.json("PATCH", "/api/notes/1", {"text": "\ud800"}, 400)


def test_no_answer_holds_a_bare_nan(serve, folder):
    s = serve(folder, fresh=True)
    s.post("/api/notes", NOTE)
    f = next(api_notes.FOLDER.rglob("notes.json"))
    f.write_text(f.read_text(encoding="utf-8").replace("90", "NaN"), encoding="utf-8")
    status, _, data = s.ask("GET", "/api/notes")
    assert status == 409 and "notes.json" in json.loads(data)["error"]


def test_command_survives_a_malformed_view(folder, capsys):
    f = api_notes.FOLDER / "gadget"
    f.mkdir(parents=True)
    row = dict(id="1", part="cube", solid="cube", point_in_body=[1, 2, 3], text="first", view=dict(q=[1]), picture=None, status="open", created="now")
    (f / "notes.json").write_text(json.dumps([row, {**row, "id": "2", "text": "second", "view": 5}, {**row, "id": "3", "text": "third", "view": dict(q=dict(lid=30))}]), encoding="utf-8")
    assert api_notes.show() == 0
    out = capsys.readouterr().out
    assert "first" in out and "second" in out and "third" in out and "lid" in out


def test_command_prints_the_notes(serve, folder, capsys):
    import importlib.util
    from conftest import HERE
    spec = importlib.util.spec_from_file_location("wb_command", HERE.parent / "wb.py")
    command = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(command)
    s = serve(folder, fresh=True)
    a = s.post("/api/notes", {**NOTE, "text": "first", "picture": data_url(png())})
    s.post("/api/notes", {**NOTE, "text": "second"})
    s.json("PATCH", f"/api/notes/{a['id']}", {"status": "done"})
    assert command.main(["notes"]) == 0
    all_ = capsys.readouterr().out
    assert "first" in all_ and "second" in all_ and "gadget" in all_ and "cube" in all_ and str(api_notes.FOLDER) in all_
    assert command.main(["notes", "--open"]) == 0
    some = capsys.readouterr().out
    assert "first" not in some and "second" in some


def test_notes_are_not_published():
    from conftest import HERE
    assert "/notes/" in (HERE.parent / ".gitignore").read_text(encoding="utf-8").split()


# ------------------------------------------------------------------ concept
def test_concept_views_of_the_lower_body(site):
    from conftest import RD
    cam = json.loads((RD / "leg-straight/cameras.json").read_text(encoding="utf-8"))["views"]
    r = site.get("/api/concept")
    V = {v["name"]: v for v in r["views"]}
    assert r["reason"] == "" and {"full", "side2", "back"} <= set(V)
    for n in ("full", "side2", "back"):
        assert V[n]["P"] == cam[n]["P"]
        status, head, data = site.ask("GET", V[n]["image"])
        assert status == 200 and head["Content-Type"] == "image/png"
        assert data == (RD.parent.parent / cam[n]["image"]).read_bytes()
        assert list(Image.open(io.BytesIO(data)).size) == V[n]["size"]


def test_concept_of_another_module_is_off_with_a_reason(serve, tmp_path):
    s = serve(make_folder(tmp_path / "other"))
    r = s.get("/api/concept")
    assert r["views"] == [] and r["reason"]
    s.get("/api/concept/full/image", 404)


def test_camera_file_cannot_name_a_file_outside_the_repository(serve, tmp_path):
    root = make_folder(tmp_path / "own")
    Image.new("RGB", (4, 4)).save(tmp_path / "secret.png")
    (root / "kinematics.json").write_text(json.dumps(dict(frame="world mm, mean concept stance", joints={}, bodies={"box": {"parts": ["cube"]}})), encoding="utf-8")
    (root / "cameras.json").write_text(json.dumps(dict(views={"full": dict(image=str(tmp_path / "secret.png"), P=np.eye(3, 4).tolist())})), encoding="utf-8")
    s = serve(root)
    assert s.get("/api/concept")["views"] == [] and s.get("/api/concept")["reason"]
    s.get("/api/concept/full/image", 404)

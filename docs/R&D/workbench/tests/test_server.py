"""The HTTP server: every call of the page, and what it must refuse."""
import json
import os
import shutil
import socket
import struct
import threading
import urllib.request

import numpy as np
import pytest
from conftest import cube_triangles, make_folder, write_stl
from test_upper import robot

from wb import pairs, server
from wb.model import read_mesh


# ------------------------------------------------------------------ answers
def test_model_lists_every_part_and_joint(site):
    m = site.get("/api/model")
    assert len(m["parts"]) == 133 and len(m["solids"]) == 257
    assert sum(len(v) for v in m["bodies"].values()) == 257
    assert m["joints"]["L.knee"]["range"] == [-3, 90] and len(m["joints"]) == 11
    assert m["missing"] == [] and m["hashes"]["thigh_bone"] == site.app.model.parts["thigh_bone"].sha
    right = next(s for s in m["solids"] if s["name"] == "R_thigh_bone")
    assert right == dict(name="R_thigh_bone", part="thigh_bone", body="R_thigh", mirrored=True)
    assert "chưa in thử" in m["note"]


def test_mesh_is_the_shape_of_the_file(site):
    sha = site.app.model.parts["thigh_gold"].sha
    status, head, data = site.ask("GET", f"/api/mesh/{sha}")
    v, t = struct.unpack("<II", data[:8])
    V, T, _ = read_mesh(sha)
    assert status == 200 and head["Content-Type"] == "application/octet-stream"
    assert len(data) == 8 + 12 * v + 12 * t and (v, t) == (len(V), len(T))
    assert np.array_equal(np.frombuffer(data, "<f4", 3 * v, 8).reshape(-1, 3), V)
    assert np.array_equal(np.frombuffer(data, "<u4", 3 * t, 8 + 12 * v).reshape(-1, 3), T)


@pytest.mark.parametrize("sha", ["0" * 64, "abc", "..%2f..%2fpairs"])
def test_unknown_mesh_is_404(site, sha):
    assert site.ask("GET", f"/api/mesh/{sha}")[0] == 404


def test_pose_is_the_one_of_the_mechanism(site, mech):
    q = {"L.knee": 40, "R.hip_pitch": 20}
    r = site.post("/api/pose", {"q": q})
    want = mech.pose(q)
    assert r["q"] == q and r["reasons"] == {}
    assert set(r["matrices"]) >= {s["body"] for s in site.get("/api/model")["solids"]}
    for b, M in r["matrices"].items():
        assert np.allclose(M, want[b], atol=1e-9)


def test_knee_stops_at_its_limit_with_a_reason(site):
    r = site.post("/api/pose", {"q": {"L.knee": 200}})
    assert r["q"] == {"L.knee": 90} and "90" in r["reasons"]["L.knee"]


def test_every_corner_of_the_limits_gives_finite_matrices(site):
    """A linkage without a solution must stop the slider, never crash or hand a NaN to the page."""
    J = site.get("/api/model")["joints"]
    for end in (0, 1):
        r = site.post("/api/pose", {"q": {n: j["range"][end] for n, j in J.items()}})
        assert all(np.isfinite(M).all() for M in r["matrices"].values())


def test_no_solution_goes_back_to_the_last_angle_with_a_reason(serve, lower_root, tmp_path):
    root = tmp_path / "short"
    root.mkdir()
    (root / "stl").mkdir()
    for f in ("manifest.json", "kinematics.json"):
        shutil.copy(lower_root / f, root / f)
    m = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    m["parts"] = [p for p in m["parts"] if p["name"] == "thigh_gold"]
    shutil.copy(lower_root / "stl/thigh_gold.stl", root / "stl")
    (root / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    k = json.loads((root / "kinematics.json").read_text(encoding="utf-8"))
    k["limits_deg"]["ankle_pitch"]["range"] = [-170, 170]     # far beyond what the rods can close
    (root / "kinematics.json").write_text(json.dumps(k), encoding="utf-8")
    r = serve(root).post("/api/pose", {"q": {"L.ankle_pitch": 170}})
    assert 18 < r["q"]["L.ankle_pitch"] < 170 and "không khép được" in r["reasons"]["L.ankle_pitch"]
    assert all(np.isfinite(M).all() for M in r["matrices"].values())


def test_contacts_and_torques(site):
    r = site.post("/api/contacts", {"q": {}})
    assert r["contacts"] == [] and r["torques"]["L.knee"]["rated"] == 1.5
    q = {"L.knee": 90, "R.knee": 90}                         # both knees at 90 without spreading the hips: the module forbids it because the legs meet
    r = site.post("/api/contacts", {"q": q})
    assert r["q"] == q and r["forbidden"]
    assert r["contacts"] and all(c["mm3"] > 0.05 for c in r["contacts"])
    names = {s["name"] for s in site.get("/api/model")["solids"]}
    assert all({c["a"], c["b"]} <= names for c in r["contacts"])


def test_the_buttons_stand_free(site):
    """Named poses must be allowed ones: inside the limits and without a contact beyond the straight pose."""
    P = {p["label"]: p["q"] for p in site.get("/api/model")["presets"]}
    assert list(P) == ["Thẳng", "Bước", "Gập gối", "Dang chân"] and P["Thẳng"] == {}
    for q in P.values():
        r = site.post("/api/contacts", {"q": q})
        assert r["q"] == q and not r["forbidden"] and r["contacts"] == []


# ------------------------------------------------------------------ upper body, and the rules of the module as warnings
AVOID = dict(pose=dict(shoulder_pitch=[-20, 50], shoulder_roll=[75, 90], elbow=[-40, -3]), why="the blade touches the back plate")
LEAST = dict(joint="shoulder_roll", against="shoulder_pitch", at=[-20, 0, 90], least=[7.5, 0, 0], why="the hand meets the skirt")


@pytest.fixture(scope="module")
def upper(serve, tmp_path_factory):
    root = tmp_path_factory.mktemp("upper") / "m"
    robot(root, avoid=[AVOID], least_angle=[LEAST])
    return serve(root)


def test_a_joint_that_exists_once_is_one_joint_of_the_page(upper):
    """Two sliders for one waist would fight each other. The arms do exist twice."""
    J = upper.get("/api/model")["joints"]
    assert {n for n in J if "." not in n} == {"waist_yaw", "crunch", "neck_yaw", "neck_pitch"}
    assert {n for n in J if "." in n} == {f"{s}.{j}" for s in "LR" for j in ("shoulder_pitch", "shoulder_roll", "elbow")}
    assert all(j["moves"] for j in J.values())
    r = upper.post("/api/pose", {"q": {"crunch": 99}})
    assert r["q"] == {"crunch": 15} and r["reasons"]["crunch"] == "giới hạn phần mềm -25° đến 15°"
    assert {"crunch", "neck_pitch", "L.shoulder_pitch", "R.shoulder_pitch"} <= set(upper.post("/api/contacts", {"q": {}})["torques"])


@pytest.mark.parametrize("q, words", [
    ({}, []),
    ({"L.shoulder_pitch": 45, "L.shoulder_roll": 80, "L.elbow": -20}, ["vai gập trái từ -20° đến 50°", "vai dang trái từ 75° đến 90°", "khuỷu tay trái từ -40° đến -3°", "the blade touches"]),
    ({"R.shoulder_pitch": 45, "R.shoulder_roll": 80, "R.elbow": -20}, ["vai dang phải", "phải tránh"]),
    ({"L.shoulder_pitch": 45, "L.shoulder_roll": 80, "R.elbow": -20}, []),                       # half of the box in each arm is no pose of the box
    ({"L.shoulder_pitch": 45, "L.shoulder_roll": 80, "L.elbow": -2}, []),
    ({"R.shoulder_pitch": -20, "R.shoulder_roll": 2.5}, ["Vai dang phải cần ít nhất 7,5°", "vai gập", "đang 2,5°", "the hand meets"]),
    ({"R.shoulder_pitch": -20, "R.shoulder_roll": 7.5}, []),
])
def test_a_pose_against_the_rules_of_the_module_is_told(upper, q, words):
    """The checks never try such a pose. The page must say so, with the angles and the reason of the file, or "no contact" reads like a promise."""
    told = upper.post("/api/contacts", {"q": q})["rules"]
    assert len(told) == bool(words) and all(w in told[0] for w in words)


def test_hips_not_rolled_out_enough_are_told_for_the_leg_that_needs_it(site):
    """The table asks per leg: 6.5 degrees at a knee of 90."""
    assert site.post("/api/contacts", {"q": {}})["rules"] == []
    told = site.post("/api/contacts", {"q": {"L.knee": 90, "L.hip_roll": 2, "R.knee": 90, "R.hip_roll": 20}})["rules"]
    assert len(told) == 1 and told[0].startswith("Hông dang trái cần ít nhất ") and "đang 2°" in told[0]


def test_the_named_poses_keep_the_rules_of_the_arms(serve, tmp_path):
    """A button of the page must not open with a warning."""
    knee = dict(parent="pelvis", child="shin", point=[-30, 0, 100], axis=[1, 0, 0])
    robot(tmp_path / "m", least_angle=[dict(joint="shoulder_roll", against="hip_roll", at=[0, 20], least=[0, 5])])
    f = tmp_path / "m/kinematics.json"
    k = json.loads(f.read_text(encoding="utf-8"))
    k["joints"] |= dict(hip_roll=knee)
    k["limits_deg"] |= dict(hip_roll=dict(range=[0, 30]))
    f.write_text(json.dumps(k), encoding="utf-8")
    s = serve(tmp_path / "m")
    P = {p["label"]: p["q"] for p in s.get("/api/model")["presets"]}
    assert P["Dang chân"]["L.shoulder_roll"] == P["Dang chân"]["R.shoulder_roll"] == 5
    assert all(s.post("/api/contacts", {"q": q})["rules"] == [] for q in P.values())


def test_a_lost_worker_is_told_and_replaced(serve, tmp_path, monkeypatch):
    """Windows ends a worker when memory runs out, and its pool refuses everything afterwards: without a new one the page would show the same error until the server is started again."""
    monkeypatch.setattr(pairs, "INLINE", -1)                 # every pair in the workers
    robot(tmp_path / "m", more=dict(own=("chest", 1, (-5, -5, 350), (5, 5, 350 + float(np.random.default_rng().uniform(5, 6))), "resin")))      # a shape nobody has measured: nothing is remembered
    s = serve(tmp_path / "m")
    with s.app.lock:
        lost = s.app.engine._open()
        with pytest.raises(Exception, match="abruptly"):
            lost.submit(os._exit, 1).result()
    said = s.post("/api/contacts", {"q": {"crunch": 10}}, status=500)["error"]
    assert "hết bộ nhớ" in said and "BrokenProcessPool" not in said
    assert s.post("/api/contacts", {"q": {"crunch": 10}})["q"] == {"crunch": 10}


def test_an_overlap_that_stands_there_already_is_told(serve, tmp_path):
    """The pose does not add it, so the panel said that nothing touches, 18.9 mm3 after an edit."""
    root = make_folder(tmp_path)
    write_stl(root / "stl/more.stl", cube_triangles() + np.float32((9, 0, 0)))
    f = root / "manifest.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["parts"].append({**d["parts"][0], "name": "more", "file": "more.stl"})
    f.write_text(json.dumps(d), encoding="utf-8")
    r = serve(root, fresh=True).post("/api/contacts", {"q": {}})
    assert r["contacts"] == [] and [(x["a"], x["b"], round(x["mm3"])) for x in r["standing"]] == [("cube", "more", 100)]


def test_a_pose_is_answered_while_contacts_are_calculated(site):
    """The slider must not wait for the pair tests."""
    with site.app.lock:
        c = urllib.request.Request(site.url + "/api/pose", b'{"q": {"L.knee": 11}}')
        assert urllib.request.urlopen(c, timeout=5).status == 200


# ------------------------------------------------------------------ folders in progress
def test_folder_without_kinematics(serve, tmp_path):
    s = serve(make_folder(tmp_path / "a"))
    m = s.get("/api/model")
    assert m["joints"] == {} and "kinematics.json" in m["missing"] and "build-order.json" in m["missing"]
    assert np.allclose(s.post("/api/pose", {"q": {}})["matrices"]["box"], np.eye(4))
    r = s.post("/api/contacts", {"q": {}})
    assert r["contacts"] == [] and r["torques"] == {}
    assert "kinematics.json" in s.post("/api/pose", {"q": {"L.knee": 1}}, 400)["error"]


def test_open_mesh_is_shown_but_named_as_not_testable(serve, tmp_path):
    s = serve(make_folder(tmp_path / "b", holes=True))
    m = s.get("/api/model")
    p = m["parts"][0]
    assert not p["testable"] and "not watertight" in p["problem"] and len(m["solids"]) == 1
    assert s.ask("GET", "/api/mesh/" + p["sha"])[0] == 200
    assert s.post("/api/contacts", {"q": {}})["not_testable"] == ["cube"]


def test_reload_brings_the_new_shape(serve, tmp_path):
    root = make_folder(tmp_path / "c")
    s = serve(root)
    old = s.get("/api/model")["hashes"]["cube"]
    write_stl(root / "stl/cube.stl", cube_triangles(12))
    assert s.get("/api/model")["hashes"]["cube"] == old      # nothing moves under the page until it asks
    new = s.post("/api/reload")["hashes"]["cube"]
    assert new != old and s.get("/api/model")["hashes"]["cube"] == new
    assert np.frombuffer(s.ask("GET", "/api/mesh/" + new)[2], "<f4", 24, 8).max() == 12


def test_reload_of_a_half_written_folder_keeps_the_old_model(serve, tmp_path):
    root = make_folder(tmp_path / "d")
    s = serve(root)
    old = s.get("/api/model")
    (root / "manifest.json").write_text('{"parts": [', encoding="utf-8")
    assert "giữ mô hình cũ" in s.post("/api/reload", status=409)["error"]
    assert s.get("/api/model") == old


# ------------------------------------------------------------------ refusals
@pytest.mark.parametrize("path", ["/../SPEC.md", "/%2e%2e/SPEC.md", "/..%2fSPEC.md", "/js/../../SPEC.md", "/..%5cSPEC.md", "/%252e%252e/SPEC.md", "//../SPEC.md", "/index.html::$DATA", "/C:/Windows/win.ini", "/js", "/index.html%00"])
def test_only_files_of_the_page_are_served(site, path):
    assert site.ask("GET", path)[0] == 404


def test_page_and_scripts_are_served(site):
    for path, kind in (("/", "text/html"), ("/style.css", "text/css"), ("/js/main.js", "text/javascript"), ("/vendor/three.module.js", "text/javascript")):
        status, head, data = site.ask("GET", path)
        assert status == 200 and head["Content-Type"].startswith(kind) and data
    page = site.ask("GET", "/")[2].decode()
    assert "chưa in thử" in page and "https://" not in page and 'lang="vi"' in page


@pytest.mark.parametrize("host, status", [("evil.example", 403), ("127.0.0.1", 403), ("127.0.0.1:1", 403), ("", 403), ("localhost:{port}", 200), ("127.0.0.1:{port}", 200)])
def test_host(site, host, status):
    h = {"Host": host.format(port=site.port)}
    assert site.ask("GET", "/api/model", headers=h)[0] == status
    assert site.ask("GET", "/", headers=h)[0] == status


@pytest.mark.parametrize("origin, status", [("http://evil.example", 403), ("null", 403), ("https://127.0.0.1:{port}", 403), ("http://127.0.0.1:1", 403), ("http://127.0.0.1:{port}", 200)])
def test_post_from_another_page_is_refused(site, origin, status):
    assert site.ask("POST", "/api/pose", {"q": {}}, {"Origin": origin.format(port=site.port)})[0] == status


@pytest.mark.parametrize("body", [b"", b"{", b"[]", b'{"q": 1}', b'{"q": {"L.knee": "9"}}', b'{"q": {"L.knee": true}}', b'{"q": {"L.knee": null}}', b'{"q": {"L.elbow": 1}}'])
def test_bad_bodies_are_400(site, body):
    assert site.ask("POST", "/api/pose", body)[0] == 400


@pytest.mark.parametrize("path", ["/api/pose", "/api/contacts", "/api/section", "/api/notes", "/api/build"])
@pytest.mark.parametrize("body", [b"[" * 200000, b'{"q":' * 100000], ids=["lists", "objects"])
def test_deep_nesting_is_400(site, path, body):
    """Python gives up on it with a RecursionError, which is not a ValueError."""
    status, _, data = site.ask("POST", path, body)
    assert status == 400 and "JSON" in json.loads(data)["error"]


def test_a_broken_letter_in_a_name_still_gets_an_answer(site):
    """Half a surrogate pair cannot be written as UTF-8: the error that quotes it must not break the connection."""
    status, _, data = site.ask("POST", "/api/pose", b'{"q": {"\\ud800": 1}}')
    assert status == 400 and "\ud800" in json.loads(data)["error"]


@pytest.mark.parametrize("kin", ['{"joints": []}', "5", "[]x", '{"joints": {"a": 1}}', '{"bodies": [1], "joints": {}}'])
def test_reload_of_malformed_kinematics_keeps_the_old_model(serve, tmp_path, kin):
    root = make_folder(tmp_path / "k")
    s = serve(root)
    old = s.get("/api/model")
    (root / "kinematics.json").write_text(kin, encoding="utf-8")
    assert "giữ mô hình cũ" in s.post("/api/reload", status=409)["error"]
    assert s.get("/api/model") == old


ORDERS = ['{"order": [{}]}', '{"order": 5}', "[]", "5", '{"order": [5]}', '{"order": [{"step": "a", "parts": 5}]}', '{"order": [{"step": "a", "parts": ["cube"], "path": [1]}]}',
          '{"order": [{"step": "a", "parts": ["cube"], "way_out_world": [1, 2]}]}', '{"order": [{"step": "a", "parts": ["cube"], "pose_deg": 5}]}', '{"order": [], "parts_not_placed": 5}']


@pytest.mark.parametrize("order", ORDERS)
def test_malformed_build_order_is_told(serve, tmp_path, order):
    root = make_folder(tmp_path / "o")
    s = serve(root, fresh=True)
    old = s.get("/api/model")
    (root / "build-order.json").write_text(order, encoding="utf-8")
    e = s.post("/api/reload", status=409)["error"]
    assert "giữ mô hình cũ" in e and "build-order.json" in e and s.get("/api/model") == old
    s = serve(root, fresh=True)                              # a module may be opened in this state: everything but the build order works
    assert s.get("/api/model")["parts"]
    r = s.get("/api/steps")
    assert r["state"] == "none" and "build-order.json sai" in r["error"]
    assert "build-order.json sai" in s.get("/api/explode", status=409)["error"]


def test_a_joint_that_moves_nothing_is_marked(site):
    """The waist turns no part of the lower body: "no contact" there proves nothing, so the page must know."""
    J = site.get("/api/model")["joints"]
    assert [n for n, j in J.items() if not j["moves"]] == ["waist_yaw"]


def test_a_stopped_linkage_speaks_vietnamese(serve, lower_root, tmp_path):
    root = tmp_path / "wide"
    shutil.copytree(lower_root, root, ignore=lambda d, names: [n for n in names if n.endswith((".png", ".stl")) and n != "thigh_gold.stl"])
    m = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    m["parts"] = [p for p in m["parts"] if p["name"] == "thigh_gold"]
    (root / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    k = json.loads((root / "kinematics.json").read_text(encoding="utf-8"))
    k["limits_deg"]["knee"]["range"] = [-170, 170]
    (root / "kinematics.json").write_text(json.dumps(k), encoding="utf-8")
    why = serve(root).post("/api/pose", {"q": {"L.knee": 165}})["reasons"]["L.knee"]
    assert "thanh knee_link dài 40,25 mm không với tới" in why and "cannot" not in why and "rod" not in why


def test_nan_is_answered_with_a_reason(site):
    status, _, data = site.ask("POST", "/api/pose", b'{"q": {"L.knee": NaN}}')
    assert status == 200 and json.loads(data)["q"] == {"L.knee": 0} and json.loads(data)["reasons"]


def test_wrong_method_and_unknown_call(site):
    assert site.ask("GET", "/api/pose")[0] == 405 and site.ask("GET", "/api/nothing")[0] == 404


def test_listens_on_this_computer_only(site):
    assert site.server.server_address[0] == "127.0.0.1"
    with pytest.raises(OSError):                             # a second server must not share the port
        server.start(site.app.folder, port=site.port)
    assert server.PORT == 8777


# ------------------------------------------------------------------ extension points
def test_routes_of_api_modules(serve, tmp_path):
    """wb/api_*.py: routes are found by themselves; a broken file is named and stops nothing else."""
    ext = tmp_path / "ext"
    ext.mkdir()
    (ext / "api_good.py").write_text("def hello(app, req):\n    return dict(name=req.args['name'], parts=len(app.model.parts), x=req.query.get('x'))\n"
                                     "ROUTES = [('GET', '/api/hello/<name>', hello)]\n", encoding="utf-8")
    (ext / "api_bad.py").write_text("raise RuntimeError('half written')\n", encoding="utf-8")
    (ext / "api_clash.py").write_text("ROUTES = [('GET', '/api/model', None)]\n", encoding="utf-8")
    s = serve(make_folder(tmp_path / "m"), fresh=True, extensions=ext)
    assert s.get("/api/hello/b%C3%A0n?x=1") == dict(name="bàn", parts=1, x="1")
    broken = s.get("/api/tools")["broken_api"]
    assert "half written" in broken["api_bad"] and "/api/model" in broken["api_clash"]
    assert s.get("/api/model")["parts"]


def test_a_crash_in_a_handler_is_a_500_and_the_server_lives(serve, tmp_path):
    ext = tmp_path / "ext"
    ext.mkdir()
    (ext / "api_crash.py").write_text("def crash(app, req):\n    return 1 / 0\nROUTES = [('POST', '/api/crash', crash)]\n", encoding="utf-8")
    s = serve(make_folder(tmp_path / "m"), fresh=True, extensions=ext)
    assert "ZeroDivisionError" in s.post("/api/crash", status=500)["error"]
    assert s.get("/api/model")["parts"]


def test_opening_another_folder(serve, tmp_path):
    s = serve(make_folder(tmp_path / "one"), fresh=True)
    s.app.open(make_folder(tmp_path / "two"))
    assert s.get("/api/model")["name"] == "two"


def test_many_at_once(site):
    """Threads: one engine, one lock."""
    bad = []
    def go(k):
        try:
            assert site.post("/api/contacts", {"q": {"L.knee": k}})["q"] == {"L.knee": k}
        except BaseException as e:
            bad.append(e)
    T = [threading.Thread(target=go, args=(k,)) for k in range(1, 6)]
    [t.start() for t in T]
    [t.join() for t in T]
    assert not bad


def test_a_client_that_hangs_up_does_no_harm(site):
    with socket.create_connection(("127.0.0.1", site.port)) as c:
        c.sendall(b"POST /api/pose HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nContent-Length: 99\r\n\r\n{" % site.port)
    assert site.get("/api/model")["parts"]

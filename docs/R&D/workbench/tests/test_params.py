"""Change a size, build again, check again: what the page's "Thông số" panel asks for."""
import hashlib
import json
import pathlib
import re
import shutil
import threading

import pytest
from conftest import HERE

from wb import api_params
from wb.model import CACHE

DEMO = HERE.parent / "demo"


def fingerprint(folder):
    return {str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(pathlib.Path(folder).rglob("*")) if f.is_file()}


@pytest.fixture
def demo(serve, tmp_path, monkeypatch):
    """A server on a copy of the demo whose pin is 3.0, and builds in a folder of the test."""
    monkeypatch.setattr(api_params, "BUILDS", tmp_path / "builds")
    root = tmp_path / "wb/demo"
    shutil.copytree(DEMO, root, ignore=shutil.ignore_patterns("__pycache__", "test-pieces"))
    shutil.copytree(HERE.parent / "wb", tmp_path / "wb/wb", ignore=shutil.ignore_patterns("__pycache__"))       # build.py imports the library beside it
    set_param(root, "cap_peg_d", value=3.0)
    s = serve(root / "out", fresh=True)
    s.root = root
    return s


def set_param(root, name, **change):
    f = root / "params.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d[name].update(change)
    f.write_text(json.dumps(d), encoding="utf-8")


def fake_build(site, code):
    (site.root / "build.py").write_text(code, encoding="utf-8")


def left(site):
    return sorted(api_params.BUILDS.glob("*")) if api_params.BUILDS.exists() else []


def test_builds_go_to_the_cache():
    assert api_params.BUILDS == CACHE / "builds" and CACHE.parts[-3:] == ("env", "cache", "workbench")


def test_a_new_size_makes_a_new_version_and_leaves_the_source_alone(demo):
    before, old = fingerprint(demo.root), demo.get("/api/model")["hashes"]
    r = demo.post("/api/build", {"params": {"cap_peg_d": 3.5}})
    folder = api_params.BUILDS / r["version"]
    assert folder.is_dir() and demo.app.folder == (folder / "out").resolve()
    assert r["report"]["ok"] and r["report"]["problems"] == [] and r["report"]["level"] == "quick"
    assert fingerprint(demo.root) == before
    new = demo.get("/api/model")["hashes"]
    assert new["hinge_cap"] != old["hinge_cap"] and new["hinge_pin"] == old["hinge_pin"]       # the cap has the new peg, the steel pin does not change
    p = demo.get("/api/params")
    assert p["version"] == r["version"] and p["report"] == r["report"]
    assert p["params"]["cap_peg_d"]["value"] == 3.5 and p["source_values"]["cap_peg_d"] == 3.0


def test_the_next_build_goes_on_from_the_open_version_and_back_leads_to_the_source(demo):
    demo.post("/api/build", {"params": {"cap_peg_d": 3.5}})
    demo.post("/api/build", {"params": {"height": 22}})
    P = demo.get("/api/params")["params"]
    assert (P["cap_peg_d"]["value"], P["height"]["value"]) == (3.5, 22)
    demo.post("/api/build/source")
    assert demo.app.folder == (demo.root / "out").resolve()
    p = demo.get("/api/params")
    assert p["version"] is None and p["report"] is None and p["params"]["cap_peg_d"]["value"] == 3.0
    demo.post("/api/build/source", status=409)


@pytest.mark.parametrize("value", [9, 1.99, float("nan"), float("inf")])
def test_a_value_outside_the_range_is_refused_with_the_range(demo, value):
    r = demo.post("/api/build", {"params": {"cap_peg_d": value}}, 400)
    assert "2" in r["error"] and "4 mm" in r["error"] and "Cỡ chốt xẻ" in r["error"]
    assert not left(demo) and demo.app.folder == (demo.root / "out").resolve()


@pytest.mark.parametrize("params", [{"nope": 1}, {"cap_peg_d": "3"}, {"cap_peg_d": True}, {"cap_peg_d": None}, [1], None])
def test_wrong_input_is_refused(demo, params):
    demo.post("/api/build", {"params": params}, 400)
    assert not left(demo)


def test_a_failing_build_gives_its_text_and_keeps_the_old_model(demo):
    fake_build(demo, "raise ValueError('thành quá mỏng: 0.4')")
    old = demo.app.model
    r = demo.post("/api/build", {"params": {"cap_peg_d": 3.5}}, 422)
    assert "ValueError: thành quá mỏng: 0.4" in r["error"]
    assert demo.app.model is old and not left(demo)


@pytest.mark.parametrize("code", ["print('nothing written')", "import sys,pathlib\no=pathlib.Path(sys.argv[4]); o.mkdir(exist_ok=True); (o/'manifest.json').write_text('{')"])
def test_a_build_without_a_readable_module_keeps_the_old_model(demo, code):
    fake_build(demo, code)
    old = demo.app.model
    demo.post("/api/build", {"params": {}}, 422)
    assert demo.app.model is old and not left(demo)


def test_a_build_that_hangs_is_ended_with_its_children(demo, monkeypatch):
    monkeypatch.setattr(api_params, "SECONDS", 2)
    fake_build(demo, "import subprocess,sys\nsubprocess.run([sys.executable,'-c','import time; time.sleep(60)'])")
    old = demo.app.model
    r = demo.post("/api/build", {"params": {}}, 422)
    assert "2 giây" in r["error"] and demo.app.model is old and not left(demo)


def test_one_build_at_a_time_and_the_model_answers_meanwhile(demo, monkeypatch):
    started, go = threading.Event(), threading.Event()

    def slow(*_):
        started.set()
        assert go.wait(30)
        raise api_params.ApiError(422, "stop")
    monkeypatch.setattr(api_params, "run", slow)
    t = threading.Thread(target=lambda: demo.post("/api/build", {"params": {}}, 422))
    t.start()
    try:
        assert started.wait(30)
        assert "đang dựng" in demo.post("/api/build", {"params": {}}, 409)["error"]
        demo.post("/api/build/source", status=409)
        demo.post("/api/contacts", {"q": {"lid": 30}})
    finally:
        go.set()
        t.join()


def make_build(name, size, mark=True):
    d = api_params.BUILDS / name
    d.mkdir(parents=True)
    (d / "data").write_bytes(bytes(size))
    if mark:
        (d / api_params.MARK).write_text(json.dumps(dict(tool=api_params.TOOL)), encoding="utf-8")
    return d


def test_only_the_oldest_own_builds_are_deleted_and_only_as_many_as_needed(tmp_path, monkeypatch):
    monkeypatch.setattr(api_params, "BUILDS", tmp_path / "builds")
    monkeypatch.setattr(api_params, "LIMIT", 4000)
    (tmp_path / "shape.npz").write_bytes(bytes(500))                                             # the cache itself counts too
    stranger = make_build("demo-20200101-000000", 1000, mark=False)
    a, b, c = (make_build(f"demo-2026010{i}-000000", 1000) for i in (1, 2, 3))
    assert api_params.make_room(0, keep={a}, cache=tmp_path)
    assert stranger.exists() and a.exists() and not b.exists() and c.exists()
    assert not api_params.make_room(3000, keep={a}, cache=tmp_path)                              # cannot be reached: says so
    assert stranger.exists() and a.exists()


def test_no_room_refuses_the_build(demo, monkeypatch):
    monkeypatch.setattr(api_params, "LIMIT", 1)
    assert "MB" in demo.post("/api/build", {"params": {}}, 507)["error"]
    assert not left(demo)


def test_a_module_without_sizes_says_why(site):
    p = site.get("/api/params")
    assert p["params"] is None and "params.json" in p["reason"]
    assert "params.json" in site.post("/api/build", {"params": {}}, 409)["error"]


def test_a_damaged_params_file_says_why(demo):
    set_param(demo.root, "wall", min="x")
    p = demo.get("/api/params")
    assert p["params"] is None and "wall" in p["reason"]


def test_a_build_cannot_write_into_its_source(demo):
    """SPEC R8. The script writes beside itself, as one from before --params and --out would: it runs from a copy, so the module keeps its files."""
    code = (demo.root / "build.py").read_text(encoding="utf-8")
    fake_build(demo, code + "    f = HERE / 'out/stl/lid.stl'\n    f.write_bytes(f.read_bytes()[:-50])\n    (HERE / 'params.json').write_text('{}')\n")
    before = fingerprint(demo.root)
    r = demo.post("/api/build", {"params": {"height": 21}})
    assert r["report"]["ok"] and fingerprint(demo.root) == before
    assert not (api_params.BUILDS / r["version"] / "src").exists()                               # the copy is not kept


def test_a_build_that_ignores_out_is_refused_and_leaves_the_source_alone(demo):
    fake_build(demo, "import pathlib\nh = pathlib.Path(__file__).resolve().parent\n(h / 'out').mkdir(exist_ok=True)\n(h / 'out/manifest.json').write_text('{}')")
    before = fingerprint(demo.root)
    r = demo.post("/api/build", {"params": {"height": 21}}, 422)
    assert "--out" in r["error"] and fingerprint(demo.root) == before and not left(demo)


@pytest.mark.parametrize("end", ["", "raise ValueError('later')"])
def test_a_build_that_writes_to_the_source_by_its_full_path_is_named(demo, end):
    """A copy cannot stop this, so it must at least be told loudly, with the names, also when the script fails afterwards."""
    code = (demo.root / "build.py").read_text(encoding="utf-8")
    fake_build(demo, code + f"    p = pathlib.Path({str(demo.root)!r})\n    (p / 'out/stl/lid.stl').write_bytes(b'x')\n    (p / 'new.txt').write_text('x')\n    {end}\n")
    old = demo.app.model
    r = demo.post("/api/build", {"params": {"height": 21}}, 422)
    assert "thư mục gốc" in r["error"] and "lid.stl" in r["error"] and "new.txt" in r["error"] and "box.stl" not in r["error"]
    assert demo.app.model is old and not left(demo)


def test_a_number_beyond_every_float(demo):
    r = demo.ask("POST", "/api/build", b'{"params":{"height":1' + b"0" * 400 + b"}}")
    assert r[0] == 400 and "Chiều cao hộp" in json.loads(r[2])["error"]
    set_param(demo.root, "height", max=10**400)
    p = demo.get("/api/params")
    assert p["params"] is None and "height" in p["reason"]


ENGLISH = re.compile(r"\b(the|only|not|no|is|of|with|step|missing|parts?|between|holds?|moves|limit|escape|order|load|motion|joint)\b")


def test_the_report_of_the_page_is_vietnamese(demo):
    r = demo.post("/api/build", {"params": {"height": 21}})["report"]
    assert r["not_tested"] and not [t for t in r["not_tested"] if ENGLISH.search(re.sub(r"\S+\.json", "", t))], r["not_tested"]
    assert json.loads((api_params.BUILDS / demo.get("/api/params")["version"] / "report.json").read_text(encoding="utf-8"))["not_tested"][0] != r["not_tested"][0]      # the file keeps the words of the command


def test_a_refused_size_is_told_in_vietnamese(demo):
    """The words are those of demo/build.py; every wall it can refuse must be known to vi.py."""
    from demo.build import checked
    from wb import vi
    r = demo.post("/api/build", {"params": {"height": 16, "finger_length": 14}}, 422)["error"]
    assert "chỉ còn 0,50 mm, cần ít nhất 0,6 mm" in r and "mm is left" not in r
    for sizes in (dict(height=16, finger_length=14, wall=1.0, finger_catch=1.2), dict(cap_peg_length=5.4), dict(cap_peg_d=4.0)):
        with pytest.raises(ValueError) as e:
            checked(sizes)
        got = vi.vi(str(e.value))
        assert not re.search(r"\b(wall|ear|the|hook|hole|left|wanted)\b|\d\.\d", got) and got.count("chỉ còn") == str(e.value).count("is left"), got


def test_every_message_of_the_checks_has_a_translation():
    """The texts of checks.py, model.py, kin.py and order.py as they stand in the code: a new or changed one must be added to vi.py, or the page shows English."""
    from wb import vi
    source = "\n".join((HERE.parent / f"wb/{n}.py").read_text(encoding="utf-8") for n in ("checks", "keys", "model", "kin", "order", "load"))
    for english, piece in MESSAGES.items():
        assert piece in source, f"no longer in the code: {piece}"
        got = vi.vi(english)
        assert got != english and not ENGLISH.search(re.sub(r"'[^']*'|\([^)]*\)|\S+\.json", "", got)), got
    assert vi.vi("something nobody knows") == "something nobody knows"
    assert "neck_pitch ở -20°, neck.tilt ở 5,5°" in vi.vi("motion: bent together with no other joint in the poses of level quick: neck_pitch at -20, neck.tilt at 5.5")
    assert vi.vi("motion: never bent at the same time in the poses of level quick: a and b, c; b and c").endswith(": a với b, c; b với c") and "xoay knee_upper theo tỉ lệ 0,5, knee_lower theo tỉ lệ 0,5 chỉ" in vi.vi(
        "motion: knee turns knee_upper by 0.5, knee_lower by 0.5 because of its name, as in every leg with rods; 'drives' in limits_deg says it otherwise")
    assert vi.vi("contact in motion: lid x box +0.2 mm3 at {'lid': 4.75} (3 poses)").endswith("ở lid 4,75° (3 tư thế)") and "gối trái 90°, eo xoay -10°" in vi.vi("load: servo L.knee must hold 1.7 kg cm at {'L.knee': 90, 'waist_yaw': -10}, rated 1.5")


MESSAGES = {                                                 # as shown -> a piece of the code that makes it
    "contact in motion: lever x post +18.1 mm3 at {'L.knee': 98, 'waist_yaw': -2.5} (pose of step 2 'clip (on the lever)')": "(pose of {step(c)})",
    "gaps: how near moving parts come to each other was measured only in the straight pose": "gaps: how near moving parts come to each other was measured only in the straight pose",
    "motion: angles between those tried in level quick are not tested; largest step in degrees, one joint alone: hip_pitch 28, neck.tilt 12, others 5 at most; two together, both sides alike: hip_roll + knee 90, neck.tilt + b_2 60, others 46 at most": "motion: angles between those tried in level ",
    "motion: angles between those tried in level full are not tested; largest step in degrees, one joint alone: all 5 at most; two together, both sides alike: all 15 at most": "; two together, both sides alike: ",
    "motion: angles between those tried in level quick are not tested; largest step in degrees, one joint alone: lid 45": "largest step in degrees, one joint alone: ",
    "motion: the straight pose lies outside the range of a 20 to 80, knee -90 to -5; overlaps at rest, gaps, build steps and the escape search were tested in it all the same, the angles on the way there were not": "motion: the straight pose lies outside the range of ",
    "motion: right copies turned the same way as the left ones, not as their mirror image (joint: parts): hatch: R_door, R_knob; lid: R_flap": "motion: right copies turned the same way as the left ones, not as their mirror image",
    "escape: held only by parts that move against them, so perhaps not in every pose (part: what holds it): cover: lever; a + b: arm": "escape: held only by parts that move against them, so perhaps not in every pose",
    "escape: right copies were not searched, but what stops the left one is not alike to both sides (part: what stops it): shell: frame, base; a + b: frame": "but what stops the left one is not alike to both sides",
    "order: step 3 'clip': its list 'against' leaves out lever or R_post, which meet in the pose of the step by 18.2 mm3": ", which meet in the pose of the step by ",
    "order: step 1 'both': brings block and cage at once, but block lies in a closed hollow of cage: nobody can put them together": " lies in a closed hollow of ",
    "order: step 1 'both': brings a, b, R_c at once: no straight way was found that takes them apart, so it is not proven that they can be put together": "no straight way was found that takes them apart",
    "manifest.json: nobody reads the key 'copy' (part arm, part leg and 3 more); near it: 'copies'": ": nobody reads the key '",
    "kinematics.json: nobody reads the key 'Colour of it'": ": nobody reads the key '",
    "manifest.json: kind 'Shell' (cap) is not known, only 'shell' counts as armour; near it: 'shell'": "is not known, only 'shell' counts as armour",
    "manifest.json: kind 'armour' (cap, lid) is not known, only 'shell' counts as armour": "is not known, only 'shell' counts as armour",
    "9 ways run into parts left out by 'against', see NOT TESTED": " into parts left out by 'against', see NOT TESTED",
    "motion: finger, wrist: bent together with one other joint at a time, not in the combined poses": ": bent together with one other joint at a time",
    "manifest.json lists no parts, nothing was tested": "manifest.json lists no parts, nothing was tested",
    "motion: hip_pitch, ankle_pitch counted against the right-hand turn about the axis, as in every leg with rods; 'sign' in limits_deg says it otherwise": " counted against the right-hand turn about the axis, as in every leg with rods; ",
    "motion: finger, wrist: bent together with one other joint at a time and only at the ends of the ranges, not in the combined poses": " and only at the ends of the ranges",
    "motion: neck_yaw, neck_pitch at -20: bent together with one other joint at a time and only at the ends of the ranges, not in the combined poses": "bent together with one other joint at a time",
    "motion: bent together with no other joint in the poses of level quick: neck_pitch at -20, neck.tilt at 5.5": "bent together with no other joint in the poses of level ",
    "motion: never bent at the same time in the poses of level quick: ankle_pitch and ankle_roll, hip_pitch; hip_pitch and knee": "never bent at the same time in the poses of level ",
    "motion: nothing moves the bodies base, flange: one is the root of the module, for the others a joint or a line of 'carried' may be missing": "motion: nothing moves the bodies ",
    "motion: flange with thigh, servo_knee with thigh: these bodies go along because of their names, as in every leg with rods; 'carried' says it otherwise": ": these bodies go along because of their names, as in every leg with rods; ",
    "motion: knee turns knee_upper by 0.5, knee_lower by 0.5 because of its name, as in every leg with rods; 'drives' in limits_deg says it otherwise": " because of its name, as in every leg with rods; ",
    "overlap at rest: stand_tube x stand_plug 392.2179 mm3 does not count, parts_not_placed leaves one of them off": " mm3 does not count, parts_not_placed leaves one of them off",
    "order: step 3 'lid on': R_shoulder is mounted by a step of its own, so it does not go along with shoulder": " is mounted by a step of its own, so it does not go along with ",
    "order: step 39, 40: only the word (bench) in the text says that the group is put together apart from the module; 'against' says it otherwise": "only the word (bench) in the text says that the group is put together apart from the module",
    "load: stand_tube, rack: 'module' says stand, so they were not weighed": "'module' says stand, so they were not weighed", "load: lid: no usable solid, so they were not weighed": ": no usable solid, so they were not weighed",
    "load: pitch_servo, waist_servo: taken as the servos of the legs and the waist because of their names, as in every leg with rods; 'servo' in the joint says it otherwise": ": taken as the servos of the legs and the waist because of their names",
    "load: limits_deg has no hip_roll, so the load of roll_servo is not calculated": "limits_deg has no ", "load: joint a.b names the servo s0, but no angle of limits_deg turns it, so its load is not calculated": ", but no angle of limits_deg turns it",
    "load: servo s0 is there twice, but joint a once: one of the two is taken to hold all of it": " once: one of the two is taken to hold all of it",
    "load: servo s0 is named by lift (L+R), which one servo cannot turn as limits_deg and ratio have it; the loads of all of them were added up as if they pulled the same way": ", which one servo cannot turn as limits_deg and ratio have it; ",
    "load: servo s0 is named by rod knee_link, joint elbow, joint a.b: one servo cannot turn both, its load cannot be told": ": one servo cannot turn both, its load cannot be told",
    "load: rod knee_link (by the names of the old legs) names the servo knee_servo, which is not in manifest.json, so its load is not calculated": " (by the names of the old legs)",
    "load: rod knee_link names the servo gone, which is not in manifest.json, so its load is not calculated": ", which is not in manifest.json, so its load is not calculated",
    "load: no servo is named for arm_twist, neck_yaw; what holds them is not calculated": "no servo is named for ", "load: no servo load was calculated": "load: no servo load was calculated",
    "load: servo a + b (L+R) must hold 1.7 kg cm at {'a': 90}, rated 1.5": " must hold ",
    "motion: table least_angle: elbow is no joint of this module, so the table was not used": " is no joint of this module, so the table was not used",
    "motion: shoulder_roll is raised to the table least_angle wherever shoulder_pitch asks for it; less than that was not tried; shoulder_pitch is no joint of this module and counts as straight": " is no joint of this module and counts as straight",
    "motion: the table least_angle asks for shoulder_roll 95, but its range ends at 90": "motion: the table least_angle asks for ",
    "motion: the table own_side_smallest_roll asks for hip_roll 25, but its range ends at 20: poses that need more were not tried": ": poses that need more were not tried",
    "order: parts_not_placed leaves off plug, stand: not in the build steps, the escape search and the servo load, and their overlaps at rest are no problem": "order: parts_not_placed leaves off ",
    "order: parts_not_placed names plug, which is not in manifest.json": "order: parts_not_placed names ",
    "order: parts_not_placed names plug, but step 3 mounts it; it is tested as mounted": " mounts it; it is tested as mounted",
    "order: limit_mm3 cannot be read": "limit_mm3 cannot be read",
    "order: parts_not_placed cannot be read": "parts_not_placed cannot be read",
    "order: limit_mm3 of the file is 500; more than 0.05 mm3 is not accepted, 0.05 was used": "order: limit_mm3 of the file is ",
    "order: step 3 'lid on': 'against' names plug, which is not in manifest.json": ": 'against' names ", "order: step 3 'lid on': 'against' names lid, which this step moves itself": "this step moves itself",
    "load: joint elbow names the servo elbow_servo, which is not in manifest.json, so its load is not calculated": " names the servo ",
    "load: servo a on joint b: the same angle also turns a joint without a servo, and the file does not tell which servo holds that one, so its load is not calculated": ": the same angle also turns a joint without a servo, and the file does not tell which servo holds that one, so its load is not calculated",
    "load: L.hip_pitch was not searched together with waist_yaw, which can change its load too": " was not searched together with ",
    "order: step 3 'lid on': parts is missing or cannot be read": " is missing or cannot be read", "order: the file has no list of steps under 'order'": "the file has no list of steps under 'order'",
    "order: what stands there in step 27, 33 is not in the file, it was taken from the list of the old lower body (order_against.json)": " is not in the file, it was taken from the list of the old lower body",
    "order: step 3 'lid on': the path is not a list of 4x4 matrices that only turn and shift": "the path is not a list of 4x4 matrices that only turn and shift",
    "order: step 3 'lid on': the path does not start at the mounted place": "the path does not start at the mounted place", "order: step 3 'lid on': the path is too long to be tested": "the path is too long to be tested",
    "order: step 3 'lid on': hook bends; the path ends before the parts are clear of the others; the file records a snag of 0.4 mm3 with the hook bent": "the path ends before the parts are clear of the others",
    "order: step 3 'lid on': hook bends; lid x box: overlap of 0.300 mm3 on the way, and bend_mm of the hook is not given": " mm3 on the way, and bend_mm of the hook is not given",
    "load: joints were moved one at a time; bent together they can load a servo more": "load: joints were moved one at a time; bent together they can load a servo more",
    "load: the text of knee_servo names no servo that is known, so its load is not calculated": " names no servo that is known, so its load is not calculated",
    "load: the text names no material, counted as resin: a, b": "load: the text names no material, counted as resin: ",
    "part lid: not watertight: 3 open edges (NotManifold)": "not watertight: ", "part lid: in kinematics.json, but not in manifest.json": ": in kinematics.json, but not in manifest.json",
    "part lid: STL file missing": "STL file missing", "part lid: no volume": '"no volume"', "part lid: inside-out mesh, turned outward for the tests": "inside-out mesh, turned outward for the tests",
    "part lid: not testable, not listed under bodies of kinematics.json": "not testable, ", "part lid: not testable, not a complete binary STL": "not a complete binary STL",
    "part lid: not testable, empty STL or a corner that is not a number": "empty STL or a corner that is not a number",
    "overlap at rest, not on record: a x b 0.3 mm3": "overlap at rest, ", "overlap at rest, grown: a x b 0.3 mm3": '"grown"',
    "contact in motion: a x b +0.2 mm3 at {'L.knee': 5} (3 poses)": "contact in motion: ", "no solution at {'L.knee': 5}: knee_link: rod of 40.25 mm cannot reach (ratio 1.0000)": "no solution at ",
    "no solution at {'L.knee': 5}: the wire of front_slide cannot reach": "the wire of ",
    "catch of joint lid, lid x box: declared up to 3.0 deg, but the parts do not meet there, so nothing catches": "but the parts do not meet there, so nothing catches",
    "catch of joint lid, lid x box: hook bends, but no strain_percent is given": "hook bends, but no strain_percent is given",
    "catch of joint lid, lid x box: hook bends with 5 % strain, limit 4.0 %": ": hook bends with ", "forbidden word in lid: glue (found by the word alone, read the text)": " (found by the word alone, read the text)",
    "escape: no armour part and no build order, nothing searched": "escape: no armour part and no build order, nothing searched",
    "escape: only shifts, in the straight pose; no turning, no bending": "escape: only shifts, in the straight pose; no turning, no bending",
    "escape of a + b: search not finished after 900 positions": "search not finished after ", "hinge_cap: only the press fit in box, lid holds it": ": only the press fit in ",
    "order: no build-order.json with steps": "order: no build-order.json with steps", "order: step 3 'lid on' moves nut_x, which is not in manifest.json": ", which is not in manifest.json",
    "order: step 3 'lid on': path not in the file": "path not in the file", "order: step 3 'lid on': pose of the step cannot be set: no kinematics.json": "pose of the step cannot be set: ",
    "order: step 3 'lid on': no usable solid": "no usable solid", "order: step 3 'lid on': hook bends; parts without a usable solid": "parts without a usable solid",
    "order: step 3 'lid on': snag of 0.4 mm3 between a and b": ": snag of ", "step 3 'lid on': the file records a snag of 0.4 mm3, not found here": " mm3, not found here",
    "step 3 'lid on': hook bends; the file records a snag of 0.4 mm3 with the hook bent": " mm3 with the hook bent",
    "order: step 3 'lid on': strain of the hook on lid is not given": ": strain of the hook on ", "order: step 3 'lid on': hook on lid bends with 5 % strain, limit 4.0 %": ": hook on ",
    "order: no step moves box, foot; taken as standing there from the start": "order: no step moves ", "order: every part has a step, nothing stands there from the start": "order: every part has a step, nothing stands there from the start",
    "load: no joints": "load: no joints", "load: servo L.knee must hold 1.7 kg cm at {'L.knee': 90}, rated 1.5": " must hold ", "load: servo a is not known to the torque calculation": " is not known to the torque calculation",
    "load: weight of this module only, pelvis fixed, legs hanging; standing and moving are not calculated": "load: weight of this module only, pelvis fixed, legs hanging; standing and moving are not calculated",
    "load: no servo of a known kind": "load: no servo of a known kind", "build-order.json is missing": " is missing", "motion: no kinematics.json": "motion: no kinematics.json",
    "motion: kinematics.json gives no joint limits (limits_deg)": "motion: kinematics.json gives no joint limits (limits_deg)", "joint lid: no limits given, not moved": ": no limits given, not moved",
    "body lid: not in kinematics.json, treated as fixed": ": not in kinematics.json, treated as fixed", "joint waist_yaw: moves no part of this module": ": moves no part of this module",
    "motion: knee: left and right were bent together only to the same angle and to opposite ends of the range": ": left and right were bent together only to the same angle",
    "order: step 3 'lid on': pose_deg bends knee to 170, but its range is 0 to 90": ": pose_deg bends ",
    "part lid: copies is 4, only one of them is tested, the one at the place of the file": ", only one of them is tested, the one at the place of the file",
    "part lid: copies is 2, but 'sides' of kinematics.json has it in the middle, once": "has it in the middle, once", "part lid: copies is 1, so the right one is missing; 'sides' of kinematics.json has it on both sides": "so the right one is missing",
    "part lid: 1 of 3 surfaces of the mesh inside-out, turned outward for the tests": " surfaces of the mesh inside-out, turned outward for the tests", "walls: how thick they are is not measured (0.6 mm is wanted)": "walls: how thick they are is not measured",
    "press fit on record has gone: a x b 0.0 mm3, on record 0.4": "press fit on record has ", "press fit on record has shrunk: a x b 0.1 mm3, on record 0.4": '"shrunk"', "press fit on record has gone: a x b 0.0 mm3, on record None": "press fit on record has ",
    "overlap on record: a x b 0.4 mm3, not tested, a part has no usable solid": "not tested, a part has no usable solid", "overlap on record: a x b 0.4 mm3, now 0.0; if it was a press fit, it holds no more": "if it was a press fit, it holds no more",
    "loose: a + b can move 12 mm without bending anything": " mm without bending anything", "escape: 40 groups of armour parts were not searched, the limit is 400": " groups of armour parts were not searched, the limit is ",
    "escape: only shifts, in the straight pose; no turning, no bending; right parts are taken as mirror images of the left ones": "; right parts are taken as mirror images of the left ones",
    "escape: only shifts, in the straight pose; no turning, no bending; right parts are taken as mirror images of the left ones; 90 frame parts were not searched": " frame parts were not searched",
    "motion: each leg keeps to its own table own_side_smallest_roll: where its knee and hip pitch ask for more outward hip roll, the hip is rolled outward to it and the pose is tried like that; less than that was not tried": "each leg keeps to its own table own_side_smallest_roll",
    "motion: shoulder_roll is raised to the table least_angle wherever shoulder_pitch asks for it; less than that was not tried": " is raised to the table least_angle wherever ",
    "motion: not tried because 'avoid' forbids it: shoulder_pitch -20 to 50.5, elbow -40 to -3; only the poses 1 degree beside that box were tried; wrist is no joint of this module and counts as straight; elbow is no joint of this module and counts as straight": "motion: not tried because 'avoid' forbids it: ",
    "avoid, box 2: it holds the straight pose": "it holds the straight pose", "avoid, box 2: low is above high": "low is above high",
    "order: nothing stands there yet in step 1 'frame', step 8 'front plate', so the way out proves nothing": "order: nothing stands there yet in ",
    "order: the list 'against' of step 11, 16 leaves out parts mounted before it by the order of the steps; tried as well, none is in the way by more than 0.27 mm3": "tried as well, none is in the way by more than ",
    "order: step 3 'lid on': its list 'against' leaves out post, mounted before it by the order of the steps, and the way runs 3.5 mm3 into it": ": its list 'against' leaves out ",
    "motion: poses with both knees bent and less outward hip roll than the table both_knees_alike asks for are left out, the legs may meet there; for legs that bend unequally the table says nothing, the larger value of the two is taken": "than the table both_knees_alike asks for",
}

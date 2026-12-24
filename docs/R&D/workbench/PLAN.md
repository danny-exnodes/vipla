# Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One local toolset (command line and 3D page) that rechecks a changed robot part in about a minute and replaces the per-module copies of check code.

**Architecture:** A Python core loads a module folder (STL, manifest, kinematics, build order), keeps solids in memory, and remembers every pair test by shape hash and relative position. A local HTTP server exposes the core. A plain three.js page shows it. Only Python computes motion and contacts.

**Tech Stack:** Python 3.14 from `env/venv` (manifold3d 4.0.0, numpy, scipy, trimesh, sqlite3), `http.server`, three.js 0.188 as local ES modules, pytest, `node --test` (Node 24).

**Spec:** [`SPEC.md`](SPEC.md)

**State, 2026-12-24:** all twelve tasks are built. All tests ran on the final core at 16:17 (1161 passed) and the times were measured from 16:17 to 16:44. Open is the page: it is being redesigned, so its pictures, its part of `README.md` and its tests come once more. Measured times and limits are in [`RESULT.md`](RESULT.md).

| Work | Minutes |
|---|---|
| Task 1, 2, 3, 4 | 5, 20, 29, 7 |
| Task 6; section tools of Task 7 | 13; 18 |
| Task 9, 10, 12 | 31, 43, 77 |
| Fix rounds of batch 1, 2, 3 | 126, 71, 62 |
| Last round, 24 December: three builders side by side | about 33, 50, 132 |
| Independent tests and their fixes | 10:30 to 16:10 on 24 December, with three fix rounds of the core |

Not on record: the minutes of Tasks 5, 8, 11 and of the other tools of Task 7.

## Global Constraints
- Write only inside `docs/R&D/workbench/` and `env/`. Every other folder is read-only, above all `lower-body/`, `leg-snap/`, `hip-pelvis/`, `leg-straight/`, `docs/vipla/`.
- No screws, threads, nuts or glue in any connector, example or text that describes a design.
- Strain limit 4 %; thinnest wall 0.6 mm; moving gap 0.3 mm. Units: mm, degrees, N, kg cm.
- Bind the server to `127.0.0.1` only, port 8777.
- Install only into `env/`: `source env/activate.sh`, then `uv pip install --python "$VIPLA_PY" ...`, and add the package to `env/requirements.txt` and `env/requirements.lock.txt`.
- Cache in `env/cache/workbench/` (git-ignored). Cache plus snapshots stay under 600 MB; drive D has about 4 GB free.
- At most 12 worker processes, below-normal priority. The GPU belongs to other sessions; the browser may use it.
- Page text in Vietnamese; code and comments in English.
- No commits: the user has not asked for any. Where a normal plan says "commit", update the task box here.
- Results are computer estimates: page footer and reports say "chưa in thử".

## Review Focus
1. **A part file changes while the server runs:** the page shows the new shape after "Nạp lại" and no old pair result is used. Test in Task 2.
2. **A folder lacks `build-order.json` or `kinematics.json`** (a module in progress, an imported STL): it opens, the missing tool is disabled with a reason. Tests in Tasks 1 and 6.
3. **A linkage has no solution at a requested pose:** the slider stops at the last valid angle and says why; no crash, no NaN matrix. Tests in Tasks 1 and 6.
4. **A non-watertight or inside-out STL:** named in the report as "not testable", never silently counted as clear. Test in Task 1.
5. **A part is held only by friction or gravity** (`rear_plate` now): reported as "no positive catch", not as "holds". Test in Task 3.

## Existing code to reuse (read, then port into `wb/`; do not import at run time)

| Need | Source |
|---|---|
| Leg linkages, sliding cover, limits | `leg-snap/motion/sim.py`: `rot`, `shift`, `ap`, `wrap`, `Crank`, `Mechanism` |
| Hip pose and both-leg test | `hip-pelvis/build/interface_check.py`: `hip`, `leg`, `pair`, `cross` |
| Static and holding tests | `lower-body/build/check.py` |
| Escape search | `lower-body/build/escape.py`: `search` |
| Split pegs: lobes, deflection, strain, bent shape | `leg-snap/build/pegs.py`, `leg-snap/build/snap_peg_check.py` |
| Hip torque, masses, densities | `hip-pelvis/build/hip_load.py`; result `hip-pelvis/out-frame/load.json` |
| Servo bodies | `hip-pelvis/build/frame_pelvis.py` `servo` (STS3032); `leg-snap/build/frame_lower.py` (SCS0009) |
| Concept cameras | `leg-straight/cameras.json`: `views.full`, `views.side2`, `views.back` (`K`, `R`, `t`, `P`, `image`) |

## File Structure

```
workbench/
  SPEC.md  PLAN.md  README.md (how to use, Vietnamese)  RESULT.md (measured times, limits)
  wb.py                 command line
  wb/model.py           load a module folder, solids, hashes
  wb/kin.py             joint angles -> 4x4 per body
  wb/pairs.py           pair tests, result memory, worker pool
  wb/checks.py          static, sweep, gaps, words, report
  wb/escape.py          can a part leave?
  wb/order.py           assembly replay
  wb/load.py            servo torque
  wb/joints.py          connector library
  wb/server.py          HTTP API
  wb/api_*.py           one file per tool of the page: its routes
  wb/vi.py              the Vietnamese words of the page and of the remarks
  wb/shapes.py          which remembered shapes are still used
  wb/versions.py  wb/edits.py  wb/bed.py  wb/stress.py  wb/exchange.py     (batch 3)
  web/index.html  web/style.css  web/js/*.js  web/vendor/ (three.module.js, three.core.js, OrbitControls.js, LICENSE)
  demo/build.py  demo/params.json      small two-part hinge made with the library
  tests/                 pytest and node tests; fixtures/buttock_rim-loose-hook.stl already there
  shots/                 pictures of the page for README.md
  notes/                 notes made in the page, not in git
```

Batch 1 = Tasks 1–5, batch 2 = Tasks 6–8, batch 3 = Tasks 9–12. After Task 1, Tasks 2, 4 and 5 can run at the same time; Task 3 needs 2; Task 6 needs 2; Tasks 9–12 need 6 and are independent of each other.

All tests run from the repo root: `source env/activate.sh && "$VIPLA_PY" -m pytest "docs/R&D/workbench/tests" -q`. Fixture `lower` = `Model.load("docs/R&D/lower-body/out")`, session scope.

---

### Task 1: Model and motion (done 2026-12-23, 5 min)

**Files:** Create `wb/model.py`, `wb/kin.py`, `tests/conftest.py`, `tests/test_model.py`, `tests/test_kin.py`. Install pytest.

**Interfaces — Produces:**
- `Part(name, body, copies, sha, colour, kind, module, what, file, testable: bool, problem: str)`
- `Model.load(root, cache=CACHE) -> Model`; fields `root`, `parts: dict[str, Part]`, `solids: dict[str, Manifold]`, `kin: dict | None`, `order: dict | None`, `missing: list[str]`
- `Model.replace(name, stl_path) -> Model` (new object, other solids shared)
- `body_of(solid_name) -> str`. The right-hand copy of part `x` is `R_x`; of body `b`, `R_b`; middle parts and the body `pelvis` have no `R_`.
- `Mechanism(kin)`: `.joints -> dict[str, (lo, hi)]`, `.pose(q) -> dict[body, 4x4]`, `.clamp(q) -> (q, reasons)`; raises `NoSolution`
- Joint names: `L.hip_pitch`, `L.hip_roll`, `L.knee`, `L.ankle_pitch`, `L.ankle_roll`, the same with `R.`, and `waist_yaw`. Signs as in `limits_deg` of `kinematics.json`.

- [x] **Step 1: Write the failing tests**

```python
def test_counts(lower):
    assert len(lower.parts) == 133 and len(lower.solids) == 257

def test_second_load_is_fast(lower_root):
    Model.load(lower_root); t = time.perf_counter(); Model.load(lower_root)
    assert time.perf_counter() - t < 2.0

def test_missing_files_are_reported(tmp_path):      # one STL and a manifest only
    m = Model.load(make_folder(tmp_path)); assert m.missing == ["kinematics.json", "build-order.json"]

def test_open_mesh_is_not_testable(tmp_path):       # a cube with one triangle removed
    p = Model.load(make_folder(tmp_path, holes=True)).parts["cube"]
    assert not p.testable and "watertight" in p.problem

def test_zero_pose_is_identity(mech):
    assert all(np.allclose(T, np.eye(4), atol=1e-9) for T in mech.pose({}).values())

@pytest.mark.parametrize("knee,pitch,roll", [(45, 0, 0), (90, 10, 5), (-3, -18, 0)])
def test_leg_matches_old_simulator(mech, old_sim, knee, pitch, roll):   # old_sim: sim.py, imported in tests only
    new = mech.pose({"L.knee": knee, "L.ankle_pitch": pitch, "L.ankle_roll": roll})
    for body, T in old_sim.pose(knee=knee, ankle_pitch=pitch, ankle_roll=roll)[0].items():
        assert np.abs(new[body] - T).max() < 1e-3

def test_right_leg_is_mirror(mech):
    S = np.diag([-1, 1, 1, 1]); T = mech.pose({"L.knee": 60, "R.knee": 60})
    assert np.allclose(T["R_shin"], S @ T["shin"] @ S, atol=1e-9)

def test_impossible_pose(mech):
    with pytest.raises(NoSolution): mech.pose({"L.ankle_pitch": 89})
    q, why = mech.clamp({"L.knee": 200}); assert q["L.knee"] == 90 and "L.knee" in why
```

- [x] **Step 2:** Run; expect import errors.
- [x] **Step 3: Implement.** Merge equal vertices, build a `Manifold`, flip it if its volume is negative. Cache vertices and triangles as `.npz` named by the SHA-256 of the STL. Hip links are planar four-bars: use `Crank` with `rods.pitch_link` (`on_horn`, `on_flange`) and `rods.roll_link` (`on_horn`, `on_yoke`), moving the existing link solids instead of rebuilding them as `p_link` does. If 89° is still solvable, use the first unsolvable angle in the test and note it.
- [x] **Step 4:** Add a hip test: at hip pitch 45 and roll 20 every vertex of `pitch_link`, `roll_link` and `pitch_horn` lies within 0.01 mm of the solids returned by `interface_check.hip(45, 20)`.
- [x] **Step 5:** All tests pass.

### Task 2: Fast pair tests (done 2026-12-23, 20 min; measured again 2026-12-24)

**Files:** Create `wb/pairs.py`, `wb/checks.py`, `wb.py`, `tests/test_checks.py`.

**Interfaces**
- Consumes: Task 1.
- Produces: `Contact(a, b, mm3, gap_mm, q)`; `Engine(model, jobs=12)` with `.pose_contacts(q, gap=None) -> list[Contact]`, `.sweep(poses, gap=None) -> list[Contact]`, `.stats -> {"tested", "remembered"}`, `.reload()`, `.close()`
- `checks.static(engine)`, `checks.motion(engine, level)`, `checks.words(model)`, `checks.report(engine, level="quick"|"full") -> dict` with `ok`, `problems`, `not_tested`, `times`
- `wb.py check <folder> [--full] [--json file]`; exit code 0 only if `ok`

- [x] **Step 1: Write the failing tests**

```python
def test_static_matches_known_result(engine):       # check.json: static.overlaps + static.press_fits (left side only)
    new = {frozenset((c.a, c.b)): c.mm3 for c in engine.pose_contacts({}) if c.mm3 > 1e-3 and "stand_plug" not in (c.a, c.b)}
    for a, b, v in known_overlaps(): assert new[frozenset((a, b))] == pytest.approx(v, rel=0.02, abs=2e-3)
    assert len(new) == len(known_overlaps(both_sides=True))

@pytest.mark.parametrize("joint,free,hit", [("L.knee", 90, 94), ("L.hip_pitch", 45, 51), ("L.hip_pitch", -10, -14),
                                            ("L.hip_roll", 20, 26), ("L.hip_roll", -5, -12)])
def test_limits(engine, joint, free, hit):
    assert not new_contacts(engine, {joint: free}) and new_contacts(engine, {joint: hit})   # beyond the straight pose, > 0.05 mm3

def test_both_knees_need_outward_roll(engine):
    both = lambda r: {f"{s}.{j}": v for s in "LR" for j, v in (("knee", 90), ("hip_roll", r))}
    assert new_contacts(engine, both(0)) and not new_contacts(engine, both(7))

def test_only_changed_part_is_retested(lower, changed_stl):
    e = Engine(lower); e.sweep(GRID); e2 = Engine(lower.replace("thigh_gold", changed_stl)); e2.sweep(GRID)
    assert e2.stats["remembered"] > 0.9 * (e2.stats["tested"] + e2.stats["remembered"])

def test_new_shape_never_uses_old_result(tmp_model):  # same name, moved 5 mm into its neighbour, then engine.reload()
    ...  # contact absent before, present after

def test_forbidden_words(tmp_model): assert checks.words(tmp_model(what="M2 screw")) == ["thigh_gold: screw, M2"]
```

- [x] **Step 2:** Run; expect failure.
- [x] **Step 3: Implement.** Key of a remembered result: both hashes, the relative transform `inv(Ta) @ Tb` rounded to 1e-6 (sorted by hash; use the inverse when swapped), `gap`, manifold3d version. Store in SQLite under the cache folder; only the main process writes. Solids on the same body never move against each other, so they are tested once. Skip pairs whose transformed bounding boxes are farther apart than `gap or 0`. Workers load solids from the `.npz` cache once and stay alive.
- [x] **Step 4: Motion levels.** `quick`: each joint alone at both limits and halfway, both legs alike at knee 90 with the allowed roll, one leg forward 45 with the other back 10. `full`: adds knee every 1°, the hip grid of 72 poses (pitch −10..45 step 5, roll −5..20 step 5) alike and one leg alone at knee 0 and 90, ankle corners at knee 0 and 90, waist −30..30 step 5. A contact counts if it exceeds the straight pose by more than 0.05 mm³. Combinations forbidden by `both_knees_alike` are skipped and counted in the report.
- [x] **Step 5:** Tests pass. Measure the five rows of SPEC R4 and write them to `RESULT.md`. If a row misses its target, profile once and fix the largest cost; if it still misses, record the true number. *Too slow on 24 December 01:09 to 02:16; the search for loose parts was rewritten after that. Last measurement 16:17 to 16:44: one row misses, quick after `thigh_bone` takes 23 s instead of 15 s. Never measured on a quiet machine.*

### Task 3: Does it hold, can it be built, is the servo strong enough? (done 2026-12-23, 29 min)

**Files:** Create `wb/escape.py`, `wb/order.py`, `wb/load.py`, `tests/test_escape.py`, `tests/test_order.py`, `tests/test_load.py`. Modify `wb/checks.py`.

**Interfaces**
- Consumes: Tasks 1, 2.
- Produces: `escape(model, names, q={}, turn=False, step=0.05, far=3.0, cap=30000) -> {"out": bool, "complete": bool, "path": list[4x4], "largest_shift": float, "stopped_by": list[str], "friction_only": bool}`
- `order.replay(model) -> list[{"step", "parts", "ok", "worst_mm3", "path": list[4x4] | None}]`
- `load.torques(model, mech, q) -> dict[servo, {"kgcm", "rated", "factor"}]`

- [x] **Step 1: Write the failing tests**

```python
PAIR = ["buttock_rim", "buttock_shell"]
def test_finds_the_loose_part(lower):
    bad = lower.replace("buttock_rim", FIXTURES / "buttock_rim-loose-hook.stl")
    r = escape(bad, PAIR); assert r["out"] and len(r["path"]) > 10
def test_repaired_part_holds(lower):
    r = escape(lower, PAIR); assert not r["out"] and r["complete"] and r["largest_shift"] < 0.3
def test_friction_is_not_a_catch(lower):
    assert escape(lower, ["rear_plate"])["friction_only"]
def test_replay(lower):
    s = order.replay(lower); assert len(s) == 131 and sum(x["path"] is None for x in s) == 24
    assert all(x["worst_mm3"] <= 0.27 for x in s if x["path"])
def test_hip_torque(lower, mech):                    # hip-pelvis/out-frame/load.json
    assert load.torques(lower, mech, {"L.hip_pitch": 45})["L.hip_pitch"]["kgcm"] == pytest.approx(1.72, abs=0.05)
    assert abs(load.torques(lower, mech, {"L.hip_roll": 20})["L.hip_roll"]["kgcm"]) == pytest.approx(1.44, abs=0.05)
```

- [x] **Step 2:** Run; expect failure.
- [x] **Step 3: Implement.** Port the best-first search of `escape.py`; allow 0.03 mm³ beyond rest. `friction_only`: the part leaves once overlaps already present at rest (crush ribs) are ignored. Replay takes the straight steps from `way_out_world`; for new modules a step may instead hold `path`, a list of 4x4 matrices. Steps marked with a bent hook (`snap`) are reported as "hook bends" and not failed. Masses: resin 1.15, steel 7.85 g/cm³, STS3032 20.6 g, SCS0009 13.2 g; STS3032 rated 1.5 kg cm at 6 V. SCS0009 rated 0.75 kg cm at 6 V (`figures/servo-drive/DRIVE-NOTES.md`, table 1).
- [x] **Step 4:** Add to `checks.report`. `quick` runs `escape` only for changed parts and their neighbours; `full` runs it for every armour part, spread over the workers. *Now quick and full ask the same questions; what is remembered decides what is calculated.*
- [x] **Step 5:** Tests pass; update the times in `RESULT.md`.

### Task 4: Connector library (done 2026-12-23, 7 min)

**Files:** Create `wb/joints.py`, `demo/build.py`, `demo/params.json`, `tests/test_joints.py`.

**Interfaces — Produces:**
- `Joint(plug, socket_cut, bent, strain, notes)`: `plug` is added to one part, `socket_cut` removed from the other, `bent` is the plug with its springs pressed in
- Each takes a `frame` (4x4; Z = direction of insertion): `split_peg(frame, d=3.0, length=6.0, catch=0.12, hexagon=False)`, `press_peg(frame, d=3.0, length=5.0, rib=0.05)`, `steel_pins(frame, spacing=17.4)` (3 mm and 2 mm, holes 3.04 and 2.04), `quarter_turn(frame, r=7.4)`, `snap_finger(frame, length=10, thick=1.2, width=4, catch=0.5)`, `servo_tray(frame, model="STS3032"|"SCS0009")`
- `prove(joint) -> {"goes_in", "holds", "strain_ok", "wall_ok", "problems"}`
- `demo/build.py`: `build(params: dict, out: Path)`, writing the same folder format as `lower-body/out`

- [x] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("make", ALL_JOINTS)
def test_every_joint_proves_itself(make):
    r = prove(make(np.eye(4))); assert r["goes_in"] and r["holds"] and r["strain_ok"] and r["wall_ok"], r["problems"]
@pytest.mark.parametrize("d", [2.0, 2.5, 3.0, 4.0])
def test_split_peg_sizes(d): assert not prove(split_peg(np.eye(4), d=d))["problems"]
def test_full_ring_is_rejected():                    # the fault found today: a full ring cannot pass its hole
    assert not prove(ring_peg_for_test(d=3.0))["goes_in"]
def test_too_stiff_is_rejected(): assert not prove(split_peg(np.eye(4), length=2.0, catch=0.4))["strain_ok"]
def test_demo_passes(tmp_path): build(DEFAULTS, tmp_path); assert checks.report(Engine(Model.load(tmp_path)))["ok"]
```

- [x] **Step 2:** Run; expect failure.
- [x] **Step 3: Implement.** `prove` puts plug and socket in two blocks. *Goes in:* the bent plug passes the socket in 0.05 mm steps with at most 0.002 mm³ overlap. *Holds:* as printed, a pull in any of 26 directions and the escape search are stopped, except along the insertion axis for `steel_pins`. `press_peg` returns "friction only" in `notes` and never claims a catch. *Strain:* beam formula of `pegs.strain`, limit 4 %. *Wall:* at least 0.6 mm. The demo is a box with a snap lid on a steel-pin hinge of 0–90°.
- [x] **Step 4:** Tests pass. Export one print test piece per joint to `demo/test-pieces/`.

### Task 5: Check of batch 1 (done 2026-12-24, report open)

- [x] **Step 1:** A fresh agent that wrote none of the code tries to make the tool give a wrong "ok": a part shifted 0.2 mm into its neighbour, a part removed, a mirrored axis, an open mesh, a stale cache, the loose buttock part. It writes findings with commands and outputs.
- [x] **Step 2:** Fix every wrong "ok" and add a test for each. *In `tests/test_wrong_ok.py`. Later rounds: `test_escape_facts.py`, `test_file_decides.py`.*
- [ ] **Step 3:** Write `README.md` (Vietnamese): commands, folder format, how a new module starts from `demo/`. Report batch 1 to the user with measured times. *`README.md` is written. The report to the user comes with the final one.*

### Task 6: Server and basic page (done 2026-12-23, 13 min)

**Files:** Create `wb/server.py`, `web/index.html`, `web/style.css`, `web/js/{main,scene,api,parts,joints}.js`, `web/vendor/`, `tests/test_server.py`.

**Interfaces — Produces** (`wb.py serve <folder>` prints the address; JSON unless noted):

| Call | Answer |
|---|---|
| `GET /api/model` | parts, bodies, joints with limits, `missing`, hashes |
| `GET /api/mesh/<sha>` | binary: uint32 vertex count, uint32 triangle count, float32 vertices, uint32 indices |
| `POST /api/pose {q}` | `matrices` per body, `q` as clamped, `reasons` |
| `POST /api/contacts {q}` | contacts beyond the straight pose, `torques` |
| `POST /api/reload` | new hashes |

JS: `scene.setPose(matrices)`, `scene.highlight(names, colour)`, `scene.pick(event) -> {part, point, normal}`, `scene.meshes: Map<solid, Mesh>`.

- [x] **Step 1: Write the failing tests:** every call against `lower-body/out`; `/api/mesh` byte length = 8 + 12·v + 12·t; `{"L.knee": 200}` returns 90 with a reason; a folder without kinematics returns `joints: {}` and names the missing file; `GET /../SPEC.md` and an encoded variant return 404; a request whose `Host` is not `127.0.0.1:8777` or `localhost:8777` returns 403.
- [ ] **Step 2:** Run; expect failure. *Not done: the tests were written first, but ran for the first time with the server in place. Only the page test was seen failing.*
- [x] **Step 3: Implement.** `ThreadingHTTPServer`, one lock round the engine. Import map to the local vendor files. Left and right share one geometry; the right side uses a mirrored matrix. Colours from the manifest. Left panel: parts by body with search, hide, show alone, see-through. Right panel: a slider per joint and "Thẳng", "Bước", "Gập gối", "Dang chân" buttons. While dragging ask for the pose at most 20 times a second; ask for contacts 150 ms after the last change; ignore answers older than the latest request. Touching parts turn red and are listed with mm³.
- [x] **Step 4:** Open the page in the browser tool: straight, knee 90, step pose. No console errors; frame time under 33 ms with all 257 solids. Save the screenshots and look at them beside `lower-body/out/poses.png`.
- [x] **Step 5:** Tests pass.

### Task 7: Section, measure, explode, steps, notes, concept (done 2026-12-24)

**Files:** Create `web/js/{section,measure,explode,steps,notes,concept}.js`, `web/js/geometry.js`, `tests/test_tools.py`, `tests/geometry.test.mjs`. Modify `wb/server.py`, `web/index.html`.

**Interfaces — Produces:**

| Call | Answer |
|---|---|
| `POST /api/section {q, normal, offset}` | closed outlines per solid, from `Manifold.slice` after turning the plane to z = 0 |
| `POST /api/gap {q, a, b}` | smallest gap in mm, searched up to 20 mm, or overlap in mm³ |
| `GET /api/steps` | result of `order.replay` |
| `GET/POST/PATCH /api/notes` | `{id, part, point_in_body, text, view, picture, status: "open" or "done"}` |
| `GET /api/concept` | per view: image path, `P`, image size |

Notes live in `notes/<model name>/notes.json` with PNG pictures; `wb.py notes [--open]` prints them for a Claude Code session.

- [x] **Step 1: Write the failing tests** *In `test_section_gap.py`, `test_steps_notes.py`, `geometry.test.mjs`, `section.test.mjs`, `steps.test.mjs`.*
  - `/api/section` of a 10 mm cube at z = 0 has area 100 ± 0.01; a cut through `thigh_bone` has the same area as `split_by_plane` followed by `project`, within 1 %.
  - `/api/gap` for two cubes 0.3 mm apart returns 0.300 ± 0.001; overlapping cubes return the overlap.
  - Notes survive a server restart; text `<img onerror=...>` is shown as text.
  - `geometry.test.mjs`: circle through three points; explode offsets are 0 at slider 0 and follow the removal direction at 1; projection of a known point with `P` matches Python within 0.1 px.
- [x] **Step 2:** Run both suites; expect failure. *Section, measure and explode: each test seen failing. Steps and notes: only the missing modules.*
- [x] **Step 3: Implement.** Section: clipping plane while dragging, exact filled faces on release. Measure: two points, hole diameter from three points, gap between two parts. Explode: direction from the last removal move of the part, otherwise away from the centre of its body. Steps: play, back, forward, speed; a step without a path fades in with "đường đi không có trong file". Concept: draw the image behind the model with the camera from `P`, slider for opacity; orbiting switches it off.
- [x] **Step 4:** Check all six tools in the browser tool, one screenshot each. The concept overlay must match `lower-body/out/compare-full.png` by eye. *The overlay was measured instead: six points in four views, less than 1 pixel off.*
- [x] **Step 5:** Tests pass.

### Task 8: Change a size, rebuild, recheck; check of batch 2 (done 2026-12-24)

**Files:** Create `web/js/params.js`, `tests/test_params.py`. Modify `wb/server.py`, `web/index.html`.

**Interfaces — Produces:** `GET /api/params`; `POST /api/build {params}` → `{"version", "report"}`. `params.json`: `{name: {value, min, max, unit, label}}`.

- [x] **Step 1: Write the failing tests:** changing the demo pin from 3.0 to 3.5 creates a new folder under `env/cache/workbench/builds/`, leaves the source hash unchanged and returns a passing report; a value outside min–max returns 400 with the allowed range; a failing `build.py` returns its error text and keeps the old model open; `lower-body/out` returns `params: null` and the panel says why. *Written first, but not seen failing.*
- [x] **Step 2:** Implement: run `build.py` in a separate process with a 120 s limit, then `checks.report(level="quick")`. Only one build at a time.
- [x] **Step 3:** Tests pass.
- [x] **Step 4:** A fresh agent uses the page as the owner would: finds a part, cuts it, measures a gap, bends both knees to 90 and sees red, plays ten steps, pins a note, reads it on the command line. Fix what fails. Report batch 2 to the user with pictures and the address. *17 findings, 16 fixed. Left: names of parts and steps stay English, as in the module files.*

### Task 9: Versions, import, export (done 2026-12-23, 31 min)

**Files:** Create `wb/versions.py`, `wb/exchange.py`, `web/js/versions.js`, `tests/test_versions.py`, `tests/test_exchange.py`.

**Interfaces — Produces:** `snapshot(model, label) -> id`, `restore(id, target) -> Path`, `diff(id_a, id_b) -> {"added", "removed", "changed"}`, `import_mesh(path, out) -> Path`, `export(model, names, fmt: "stl"|"3mf", out) -> Path`.

- [x] **Step 1: Write the failing tests:** snapshot then restore gives identical hashes; a second snapshot with one changed part grows the store by only that part; restore refuses a folder that is not empty; the store refuses to pass its size limit and names the largest versions; STL, OBJ and 3MF of a cube import with volume 1000 ± 0.1; export then import keeps volume within 0.1 %; the export writes the mirrored right copies (257 solids for the lower body).
- [x] **Step 2:** Implement; files stored once by hash. Page: list, compare (changed parts orange), restore as a new folder.
- [x] **Step 3:** Tests pass; one browser check.

### Task 10: Edit by hand (done 2026-12-23, 43 min)

**Files:** Create `wb/edits.py`, `web/js/edits.js`, `tests/test_edits.py`.

**Interfaces — Produces:** `apply(model, edits, out) -> Path`; an edit is `{op: "add"|"cut", part, shape: "box"|"cylinder"|<name in joints.py>, frame, size, other_part?}`.

- [x] **Step 1: Write the failing tests:** cutting a 3 mm hole 5 mm deep removes 35.3 ± 0.5 mm³; a split peg placed between two parts adds the plug to one, cuts the socket in the other, and both stay one watertight body; an edit that splits a part into two bodies is refused with that reason; undo gives the original hashes; the source folder is unchanged.
- [x] **Step 2:** Implement. Page: click a face, choose shape and size, see a preview, "Áp dụng" makes a new version and runs the quick check.
- [x] **Step 3:** Tests pass; one browser check with a peg on the demo.

### Task 11: Print bed (done 2026-12-23)

**Files:** Create `wb/bed.py`, `web/js/bed.js`, `printer.json`, `tests/test_bed.py`.

**Interfaces — Produces:** `thin_spots(solid, limit=0.6) -> list[{"point", "mm"}]`, `overhang(solid, R, angle=45) -> float` (mm²), `suggest(solid) -> list[R]`, `pack(parts, bed, gap=3.0) -> list[plate]`.

- [x] **Step 1: Write the failing tests:** a 0.4 mm wall is found and a 0.8 mm wall is not; no two packed parts are closer than the gap and none leaves the bed; a part larger than the bed is named; with `printer.json` holding `null` sizes the page asks for them and packs nothing. *Only the import error was seen failing; the code was then broken in seven ways on purpose and the tests noticed.*
- [x] **Step 2:** Implement: inward rays from surface samples for thickness; pack outline rectangles by rows. Skip bought parts (servos, pins, bearings).
- [x] **Step 3:** Tests pass; one browser check. State on the page that supports and drain holes are decided in the slicer.

### Task 12: Strength of one part; final check (code done 2026-12-24, 77 min; final check done for the core, page open)

**Files:** Create `wb/stress.py`, `web/js/stress.js`, `tests/test_stress.py`.

**Interfaces — Produces:** `solve(solid, E=1900, nu=0.4, fixed, load=None, move=None, h=None) -> {"max_strain_pct", "max_mises_mpa", "force_n", "where", "field", "h", "warning"}`; `fixed` and the loaded area are balls `{"point", "radius"}`.

- [x] **Step 1: Write the failing tests** (cantilever 20 × 4 × 1.2 mm, E 1900, tip load 1 N)

```python
I = 4 * 1.2**3 / 12
def test_deflection(): assert tip(solve_beam(F=1)) == pytest.approx(20**3 / (3 * 1900 * I), rel=0.10)
def test_strain(): assert solve_beam(move=1.0)["max_strain_pct"] == pytest.approx(100 * 1.5 * 1.2 * 1.0 / 20**2, rel=0.20)   # read 1 mm away from the clamp, scaled to the root
def test_notch_is_worse(): assert solve_beam(move=1.0, notch=0.3)["max_strain_pct"] > 1.2 * solve_beam(move=1.0)["max_strain_pct"]
def test_too_large_is_refused(): ...  # more than 1.5 million cells: error names the smallest allowed h
```

- [x] **Step 2:** Implement linear elasticity on 8-node cubes, conjugate gradients from scipy, at least four cells through the thinnest loaded wall. `warning` always says: estimate, stair-step surface, no creep, no layers, sharp corners grow with finer cells. Page: click the held area and the loaded area, enter force or bend, show colours and the worst point.
- [x] **Step 3:** Run it on `leg-snap/build/out/test-pieces/hook-carrier--carrier_out.stl` with the hook bent 0.45 mm; compare with the 2.1 % beam estimate and write both numbers to `RESULT.md`.
- [ ] **Step 4:** Final check by a fresh agent: all tests, SPEC sections 3 and 5 line by line, no file changed outside `docs/R&D/workbench/` and `env/`. Finish `README.md` and `RESULT.md`. *SPEC line by line: table in `RESULT.md`. Tests, times and the four modules are done for the core. Open: the page after its redesign.*

## When it is finished
Report to the user in Vietnamese: address and command, measured times against SPEC R4, time per task, what is not done. The first real use is the arm module; it is a separate job.

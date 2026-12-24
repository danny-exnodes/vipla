# Complete lower body: legs, hips and pelvis

Result and open points: `RESULT.md`.

24 Dec 2026. Computer model only: nothing printed. No screws, threads, nuts or glue. This folder only collects; shapes are made in `../leg-snap/build` (leg with the hip zone of the thigh), `../hip-pelvis/build` (hip, pelvis, armour) and `../shin-halves` (`final/`: shin armour in halves, `ankle-ring/`: split ankle ring; both replace leg parts) and `../thigh-hip-covers/final` (spear behind the thigh, trapezoid plug of the stand socket, with both white thigh shells and the rear plate they sit in).

| File in `out/` | Content |
|---|---|
| `stl/` | 140 different parts, left and middle; 271 parts in the robot |
| `manifest.json` | per part: material and connection (`what`), `side` ("middle" or mirrored x -> -x), `copies`, paint |
| `kinematics.json` | bodies, joints, `limits_deg`, **`own_side_smallest_roll`** (smallest outward hip roll of each leg from its own knee and hip pitch), `both_knees_alike` (same values, only for older checkers) |
| `repairs.json` | parts repaired by `repairs.py`: reason, volume taken off and added, `membrane_only` |
| `printable.json` | parts changed by `printable.py` so that they print well: reason, volume added and taken off, slit area before and after, `paint_only` |
| `roll-rule.json` | proof of the roll rule: pose pairs, contacts, gaps |
| `build-order.json` | tested steps with real paths, hooks with bending and strain (split pegs of the shin: `free_length_mm` of both halves, measured in the STL), press fits; `pose_deg` = joints that must be bent in that step; `stand_plug_when_off_the_stand` = the plug in the empty socket |
| `check.json`, `score.json` | overlaps in the straight pose, holding test, match with the concept |
| `motion.json` | shin, ankle and thigh cover parts over the joint ranges, both legs with hip; rear plate, plug and `roll_cover` against legs, hip and present abdomen; servo load |
| `escape.json` | fine search: can the buttock, shin, ankle ring and cover parts and `roll_cover` leave without bending a hook |
| `changes.json` | new, removed, changed and unchanged parts against the set given to `changes.py` (now: the 140-part set before `printable.py`), `why` per part with `membrane_only` |
| `test-pieces/` | small pieces to print first |

## Build again
Run with `"$VIPLA_PY"`, in this order:
1. `../leg-snap/build`: `assemble.py`, `kinematics.py`, `snap_peg_check.py`
2. `../hip-pelvis/build`: `write_hip.py`, `module.py`, `stud_check.py`, `interface_check.py legs gaps waist`, `limits_check.py`
3. `../shin-halves`: `final/build.py`, `ankle-ring/ring.py` (`build.py` calls `peg_length.py`, which measures the split pegs in the saved files; they read the old leg from `../leg-snap/build/out`; the four overlays come from the fine 0.2 mm grid in `../shin-halves/solids/fine`)
4. `../thigh-hip-covers/final`: `build.py`, `check.py` (reads the thigh shells from step 1 and the hip parts from step 2, never this folder; `check.py` takes the other parts from `../lower-body/out`)
5. `build`: `collect.py`, **`repairs.py`**, **`printable.py`**, **`roll_rule.py`**, `build_order.py`, `check.py`, `motion.py`, `escape.py`, `test_pieces.py`, `changes.py <older lower-body folder>`, `pictures.py --tmp <scratch folder> --smooth <temp>/hi` (folder that `assemble.py` leaves)

`pictures.py` takes a part from the `--smooth` folder only if its surface is the same as in `out/stl`; the new shin parts come from `out/stl`.

If this folder is a copy somewhere else, set `VIPLA_RD` to the `docs/R&D` folder with the sources. `VIPLA_JOBS` = number of processes of `motion.py` and `escape.py` (5).

`repairs.py` changes 9 parts on the collected STL files; their sources stay as they are. `printable.py` then changes 25 parts (23 in shape, 2 only in paint; `slits.py` finds the slits). Both always need a fresh `collect.py`, and `collect.py` writes the old roll table again: run the four together.

`collect.py` stops if the thigh parts copied into `../hip-pelvis/out` are older than the leg.

# Checker, assembly, merge and pictures for the upper body

- `wb.py`: a repaired copy of the workbench checker (`../wb.py`, frozen, legs only)
- `assemble.py`: joins the frozen frame of one module with its armour pieces, see [Pieces](#pieces)
- `merge.py`: joins module folders to one robot. `lower-body/out` works as it is
- `view.py`: pictures beside the concept, about 10 s
- `inside.py`: paints the inner faces of the white, gold and metal shells black (`<part>_inside`) in all finished pieces; about 2 minutes. A `build.py` that writes its STL again loses this paint: run `inside.py <module> --piece <piece>` once more, then `assemble.py`. The shape and the remembered results of the checker stay (paint is no longer part of the hash of a shape)

## Commands

```bash
cd /d/Projects/Danny/en-gunpla && source env/activate.sh
export LSB_CACHE="$PWD/env/cache/upper-body/lsb"
T="docs/R&D/upper-body/tools"
"$VIPLA_PY" "$T/wb.py" check <module folder> [--full] [--jobs 3] [--json <file outside the module folder>]
"$VIPLA_PY" "$T/wb.py" least <module folder> [--step 10]          # measures the table least_angle, prints it ready to paste
"$VIPLA_PY" "$T/merge.py" <out folder> <module folder>... [--no-legs]   # lower-body/out first, then the others in this order
"$VIPLA_PY" "$T/assemble.py" <module> --freeze-frame [--from <folder>]          # once, when the frame is finished
"$VIPLA_PY" "$T/assemble.py" <module>                                          # frame + all finished pieces -> <module>/out
"$VIPLA_PY" "$T/assemble.py" <module> --pieces a,b --to <own folder>           # to check your own piece
"$VIPLA_PY" "$T/view.py" <folder>... [--out p.png] [--angle 35,15] [--stance view|mean] [--no-concept]
"$VIPLA_PY" "$T/selftest.py" [--frozen]
```

`<module>` is `torso`, `arm`, `head` or a path. A new STL is read again only if its content has changed.

`check` ends with 0 = no problems, 1 = problems, 2 = no verdict. Always read the list NOT TESTED as well: "OK" says nothing about it.
While building use the quick check; run `--full` before handing over and after every merge.
Results are remembered in `env/cache/upper-body/workbench` by shape, so only what has changed is calculated again.

## Module folder

```
<module>/out/stl/*.stl         binary, closed, mm, world position in the straight pose
<module>/out/manifest.json     needed
<module>/out/kinematics.json   needed for motion and load
<module>/out/build-order.json  may be missing: then the assembly is reported as not tested
```

Save the **left** side (**x < 0**) and the middle. The right side is made as the mirror image: part `R_x`, body `R_b`, joint `R.j`.

### manifest.json

```json
{"parts": [
  {"name": "elbow_servo", "file": "elbow_servo.stl", "copies": 2, "kind": "frame", "module": "arm", "colour": "black", "what": "Feetech SCS0009, uncut; held by elbow_key"},
  {"name": "chest_flange", "file": "chest_flange.stl", "copies": 2, "kind": "frame", "module": "arm", "what": "resin", "stub": true}],
 "press_fits": [["elbow_pin", "elbow_housing", 0.12]],
 "plug_in": {"step": "arm onto the chest", "way_out_world": [-1, 0, 0]}}
```

| Field | Meaning |
|---|---|
| `copies` | 2 = left and right, 1 = middle, or left only (then the check complains) |
| `kind` | `shell` = armour, searched for a way to fall off; `frame` = everything else |
| `what` | the material comes first, before the first `;`: resin, steel, aluminium. A servo starts with `Feetech STS3032` or `Feetech SCS0009`. The words screw, thread, nut, glue are reported wherever they stand, also in "no glue" |
| `stub` | true = stand-in for a part of the neighbour, only for the check of this module. merge.py leaves it out |
| `press_fits` | pairs that may overlap at rest, with mm3. Any other overlap above 0.05 mm3 is a problem |
| `plug_in` | how the whole module comes off its neighbour; only needed here if there is no build order |

### kinematics.json

```json
{"joints": {
   "crunch":         {"parent": "abdomen", "child": "chest", "point": [0, 7.58, 323.5], "axis": [1, 0, 0], "servo": "crunch_servo"},
   "shoulder_pitch": {"parent": "chest", "child": "shoulder", "point": [-43.7, -8.3, 374.4], "axis": [1, 0, 0], "servo": "shoulder_pitch_servo"}},
 "bodies": {"chest": {"parts": ["chest_core", "shoulder_pitch_servo"]}, "shoulder": {"parts": ["shoulder_yoke"]}},
 "limits_deg": {"crunch": {"range": [-25, 15]}, "shoulder_pitch": {"range": [-20, 90]}},
 "sides": {"middle": ["chest_core"]},
 "carried": {"horn_plate": "forearm"},
 "least_angle": [{"joint": "shoulder_roll", "against": "shoulder_pitch", "at": [-20, 0, 45, 90], "least": [0, 0, 10, 10]}]}
```

- Every part stands in exactly one body. A part that is in no body is not tested.
- **Names of joints and bodies are common to all modules** and as in `../contract/contract.json`; parts carry the prefix it gives (`t_`, `a_`, `h_`). Use these, because the combined poses look for them:
  joints `waist_yaw, crunch, neck_yaw, neck_pitch, shoulder_pitch, shoulder_roll, arm_twist, elbow, wrist`;
  bodies `pelvis, abdomen, chest, neck, head, shoulder, upper_arm, arm_lower, forearm, hand` (`arm_lower` = between twist and elbow, if the twist exists).
- A joint may stand in two modules (`shoulder_pitch` in torso and arm). Point and axis must then agree within 0.01 mm, or merge.py stops. For limits it takes the common part and says so.
- Angles turn by the right-hand rule about `axis` on the left side. For `[1, 0, 0]` plus is: arm forward, chest or head **backward**. For shoulder roll `[0, 1, 0]` plus is: arm outward. `"sign": -1` beside `range` turns the count round.
- **Which joints exist once** follows from the file: the point is at x = 0 and the parent body exists once. To say it openly: `"once": true` or `false` in the joint. The root body (no joint moves it) and all that hangs on such joints in the middle exist once.
- `sides` must be there as soon as there is a right side. `middle` lists the parts with one copy.
- `carried`: a body fixed to another one. `"drives": {"a": 0.5, "b": 0.5}` beside `range`: one angle that turns two joints.
- `servo`: the part that drives this joint, for the load. `"ratio"`: servo degrees per joint degree, 1 if missing.
- `least_angle`: poses with less than this are not tried; the joint is raised to the table (between two entries the larger one) and the pose is tried like that. `wb.py least` measures it in steps of 5 degrees and also prints how far up the arm stays free. Any two joints will do, `hip_roll` as `against` too: legs spread by 20 degrees come near a hanging forearm.
- `avoid`: boxes of angles the software keeps out of, copied as they are from `contract.json`: `[{"pose": {"shoulder_pitch": [-20, 50], "shoulder_roll": [75, 90], "elbow": [-40, -3]}, "why": "..."}]`. A pose is in the box if **all** its joints are, on the left or on the right arm; a joint the module does not have counts as straight. Such a pose is not tried; instead the joint named **last** goes 1 degree past either end of the box, and these poses are tried. The borders of each box are tried in any case, so a box that is too small shows up as a contact. A box round the straight pose is a problem. `checker_stopgap` of the contract is no longer needed: do not copy it. `--freeze-frame` takes it out and puts in the boxes and the rows of `least_angle` of the contract that are missing, as far as the module has their joints, and says so. `least` and the servo load do not know the boxes. On 24 Dec 05:22 the integrator measured the boxes of `arm/frame/kinematics.json` again on the real armour and set shoulder_roll to 0 to 81; contract.json still holds the older ones.
- `"catch"` in a joint: a click that bends in motion, `{"parts": [a, b], "until_deg": 6, "bend_mm": 0.3, "strain_percent": 2.1}`.
- `"takes": {"part": "body"}`: a part of an earlier module that turns with a body of this one. `waist_horn` goes to `abdomen` by itself.

### build-order.json

```json
{"plug_in": {"step": "head onto the neck flange", "way_out_world": [0, 0, 1]},
 "parts_not_placed": [],
 "order": [
  {"group": "frame", "step": "servo into its cradle", "parts": ["neck_servo"], "way_out_world": [0, 0, 1]},
  {"group": "armour", "step": "left half of the helmet", "parts": ["helmet_left"], "way_out_world": [-1, 0, 0],
   "snap": [{"part": "helmet_left", "hook": "peg (3)", "bend_mm": 0.3, "strain_percent": 2.4}]}]}
```

- Steps in the order of building; the way is the way **out**. It may also be a `path` (list of 4x4 matrices from the mounted place). `press_fit`: pairs that rub on the way. `pose_deg`: joints bent during the step. `against`: only these parts stand there.
- A part without a step is the base on the bench.
- A module is built on its own bench and put on as one piece. merge.py adds that step at the end from `plug_in`. If parts follow after plugging in (lock ring, cover disc), write the step yourself with all parts mounted so far and `"plug_in": true`, and the later steps after it.

## Pieces

Several armour agents can work on one module at the same time: each writes only in its own folder. Nobody edits `<module>/out` by hand any more once the frame is frozen.

```
<module>/frame/                    the frozen frame, made by --freeze-frame from <module>/out; do not edit
<module>/pieces/<piece>/piece.json
<module>/pieces/<piece>/*.stl      parts and cutters; world position, left side, binary, closed
<module>/out/                      made by assemble.py
```

```json
{"finished": true,
 "parts": [
  {"name": "a_pad_front", "file": "a_pad_front.stl", "body": "shoulder", "kind": "shell", "colour": "white", "what": "resin; two split pegs into a_yoke", "ref": "shoulder_pad"},
  {"name": "a_pad_strip", "file": "a_pad_strip.stl", "body": "shoulder", "kind": "shell", "colour": "gold", "what": "resin", "cover": "hides the seam of the pad"}],
 "frame_edits": [{"part": "a_yoke", "add": ["boss.stl"], "subtract": ["peg_holes.stl"]}],
 "press_fits": [["a_pad_strip", "a_pad_front", 0.12]],
 "steps": [
  {"step": "front half of the pad", "parts": ["a_pad_front"], "way_out_world": [0, 1, 0],
   "snap": [{"part": "a_pad_front", "hook": "split pegs (2)", "bend_mm": 0.12, "strain_percent": 0.9}]},
  {"step": "strip over the seam", "parts": ["a_pad_strip"], "way_out_world": [0, 0, 1], "after": ["a_pad_rear"]}]}
```

| Field | Meaning |
|---|---|
| `finished` | only pieces with `true` go into `<module>/out`; set it last |
| `parts` | as in manifest.json, plus `body`. Needed: `name`, `body`, `kind`, `colour`, `what`. `file` is `<name>.stl` if missing; `copies` is 1 on a middle body and 2 on the arm if missing. `ref` and `cover` are read by score.py |
| `frame_edits` | solids to add to a part of the frame and to take away from it. All additions of all pieces come first, then all cuts, so a boss never fills the hole of another piece. A boss must reach into its part. Bought and metal parts cannot be edited, nor parts of other pieces |
| `press_fits` | as in manifest.json |
| `steps` | as in build-order.json (`snap` = hook bends, `press_fit`, `path`, `pose_deg`, `against`). Every part needs a step. Steps of one piece keep their order |
| `after`, `before` | of a step: names of parts (the first step that mounts them) or of whole pieces, of any piece or of the frame |
| `goes_with` | of a step: a frame part. If a later step of the frame moves that part, this armour moves with it. Needed only for armour put on a group before the group is mounted |

**Where the steps land:** steps of the frame, then the pieces by name, all on the bench. If the frame has a step with `"plug_in": true`, the armour comes before it and is added to its parts; a step that must come later (cover over the lock) says so with `"after": ["<lock ring>"]`.

**Refused** and left out by name, with exit code 1; all others still go in:
- `frame_edits`, `after`, `before`, `against`, `press_fits` or `goes_with` with a name that does not exist, or an unknown body
- a part name that is taken; a part without a step; a missing or open STL
- a boss that does not touch its part, a cut that does not meet it, or cuts after which it falls into two bodies. Loose crumbs up to 0.05 mm3 are dropped

If a name exists but its piece is not finished yet, the order rule is dropped with a remark.

`out/assemble.json` lists the pieces, what was refused, the remarks and the volume of every edit. The tool stops (exit code 2) if `out` holds STL files or lists that it did not write; other files there (RESULT.md, pictures) stay. To change the frame after freezing, build it in another folder and use `--freeze-frame --from <folder>`; the old one is kept as `frame-old-<n>`.

**Way of working for a piece:** write the folder, `assemble.py arm --pieces mine --to env/cache/upper-body/<step>/try`, `wb.py check` on that folder, repair, set `finished`, `assemble.py arm`. Name the pieces yours stands on in `--pieces` too.

## Pictures

`view.py` draws every part in the colour of its manifest from the cameras full, side2 and back, beside the same cut-out of the concept picture, and from one free angle (`--angle` degrees to the robot's left, degrees from above). Without `--out` the picture goes to `env/cache/upper-body/view/`. Unknown colours are magenta and named. It shows, it does not measure: numbers come from `score.py` (since 24 Dec 05:24 it also draws the right half of torso parts with copies 2, which it left out before; older torso and whole-body scores are too low; steel and aluminium count as light).

## What merge.py does

Copies the STL files, joins the four lists and writes `merge.json` with every remark. Read the remarks; they name what was left out, renamed or cut.

- A folder that is not there yet, a missing build order or a missing STL file does not stop it; each is named.
- The same name with another shape in two modules: the later one becomes `<module>_<name>`, in all files. The same name and shape: kept once.
- It stops if two modules disagree about a joint, if joints lie at x > 0, or if the out folder exists and is not its own.
- `least_angle` and `avoid` of all modules are put together, equal entries once.
- Rest overlaps of `lower-body` come along from its `check.json`. In new modules use `press_fits`; do not store the output of `--json` in the module folder.

## What is different from the frozen checker

- Crunch, waist and neck exist once, and the right side turns the same way under them as the left one.
- Combined poses for waist, crunch, neck and arms (`upper_poses` in `wb/checks.py`), also with the legs raised.
- Load of every servo named by a joint. `--full` searches over whole chains.
- Own cache folder; the page (`serve`, `notes`) is not part of this copy.

## Limits

- Rigid shapes, no play, no cables, no bending; load is weight only, pelvis fixed. Nothing was printed.
- Wall thickness and strain on the STL are not measured here.
- Combined poses are samples, not a proof for everything between them. Legs: raised forward with every arm pose, spread only with the arms hanging. `least` moves only the two joints it is asked for, both sides alike.
- Linkages with rods work only for the five of the legs; a new module needs direct drive, gears or `drives`.
- Load above the waist counts only what is in the folder: check it on the merged robot.

## Memory limit
`guard.py <GB> <command>` runs a command below normal priority and stops it when it uses more (exit code 99). Whole robot: `source env/activate.sh`, then `"$VIPLA_PY" guard.py 12 "$VIPLA_PY" wb.py check docs/R&D/upper-body/whole/out --full --jobs 2` (full paths), peak 10.1 GB, about 5 minutes with the cache filled. `--jobs 4` goes over 12 GB.

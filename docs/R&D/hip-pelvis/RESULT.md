# Hip and pelvis module: result

**Newest state of the complete lower body: `../lower-body/RESULT.md`.**

23 Dec 2026. Computer model only: nothing printed, moved or loaded.

## Answer
The hip module works in the model with **four STS3032 servos**. It reaches every target angle and holds the leg with at least 1.68 times the needed torque. It contains no screws, threads or glue. One thing is open:

1. **Danny decides: stance or back picture.** The legs stand about 5 mm per side further out than in the concept back picture, but the gaps beside the rear plate are now narrow: the buttock shells reach 3 to 5 mm further in, close to the edge line of the concept, and the gap went from 6 to 10 mm down to 3 to 5.5 mm (`out/compare-back.png`, back colour 78.8 -> 86.9 %). What still differs from behind is the outer edge of the shells and the legs. Moving both legs 5 mm in would bring the back to about 94 % (measured before the shells were extended), but lowers the main front picture from 39 to 36 %. The thighs would then be 0.8 mm apart standing straight, inward swing would be lost, and the yoke and pitch servo would run into the stand socket (47 mm3), so the pelvis would need a redesign. With 5 deg inward swing kept, less than 1 mm is possible. I left the stance as it is.
The leg of `../leg-snap` and this module are merged: one `thigh_bone`, no screws in either. The complete set is in `../lower-body`.

## Angles
Finished parts with armour, both legs alike, knee straight, 1 deg steps.

| Direction | Target | Reached | Gap falls below 0.3 mm | First contact | Blocked by |
|---|---|---|---|---|---|
| Forward | 45 | 45 | 47 | 49 | `hip_strut` on `front_cover`; `thigh_carbon_front` on `hip_drum` |
| Rearward | 10 | 10 | 11 | 12 | `thigh_bone` on `hip_yoke` and pitch servo |
| Outward | 20 | 20 | 23 | 24 | `thigh_carbon_front` on `belt_gold` |
| Inward | 5 | 5 | 8 | 9 | the two thighs; pitch servo close to the stand socket |

All four also work combined, in 5 deg steps, with the knee at 0 and 90, in a 45 / -10 step, and with one bent leg beside a straight one. **Exception: both knees bent alike.** The feet meet unless both hips roll outward (see software limits).

## Drive
Roll in the pelvis, then pitch in a yoke. Each axis has one servo beside it, driving through a short steel link, and turns on a 4 mm steel shaft in two 684ZZ bearings. The link gives the missing torque (ratio 1.4 to 2.2) without gears.

Rejected:
- Both servos direct: too weak (factor 0.86 pitch, 1.01 roll).
- Gear pair: resin teeth reach about 57 MPa at servo stall, and more play.
- Pitch servo in the pelvis with a rod: 20 deg of roll would shift pitch by about 34 deg.
- Direct plus spring: loads the servo while standing; the leg swings forward without power.
- Larger SC-0018 servo: 1.16 at 6 V, touches the thigh, second servo type.
- Hip yaw, also passive: needs another bearing in the yoke, where there is no height.

| Torque, 6 V, static, upright | Load | Rated factor (1.2 wanted) |
|---|---|---|
| Pitch, 45 forward | 1.72 kg cm | **1.76**; lowest 1.68 at 40 |
| Roll, 20 outward | 1.44 kg cm | **2.28**; lowest 2.16 at 17.5 forward, 17.5 outward |

Leg 222 g. Not included: friction, acceleration, and about 5 g of armour per yoke.

## Plugging together
- **Leg to hip:** two steel pins (3 and 2 mm, so it fits only one way) and the lock ring `hip_lock`, a quarter turn with a click. `hip_disc` seats only on a closed lock and keeps it closed. The leg goes on and off with all armour mounted. Numbers: `interface.json`, short version in `../13-module-interfaces.md`.
- **Order** (`../lower-body/out/build-order.json`): waist servo and `waist_key`; roll servos and covers; yoke with bearings, flange, pitch servo and cover; yoke from below, roll shaft, `roll_key`; armour; stand; leg, lock ring, disc.
- **Repaired in the final check:** `waist_key` could slide out and release the waist servo. It now has two side tongues that click into the pelvis frame (0.2 mm bend, about 1.9 % strain). Squeeze both to remove it.
- **Split studs of the armour, repaired:** 13 studs of `buttock_shell`, `crotch_plate`, `belt_white` and `belt_gold` could not pass their holes when bent. They now have two short lobes like the leg pegs; all 13 pass when bent and hold when not (`out/split-studs-check.json`). Strain 2.6 to 3.2 %: open them rarely.
- **`buttock_rim`, repaired:** its old catch overlapped by only 0.12 mm and let go once the play to the rear was used up. A spring tongue now catches 0.65 mm under the rail of the servo tray (bend 0.75 mm, 0.9 %). Take the shell off, pull the tip of the tongue to the rear, lift the part.
- `rear_plate` has no catch: only the crush ribs of its two pegs hold it against a straight pull to the rear.
- `roll_cover` has no catch; it can slide up to about 7 mm forward and 4 mm rearward under the belts and still holds the servo. The belts hold it. Fit it before the belts, and take the belts off to change a roll servo.
- **New since the buttock shells were extended:** fit `buttock_rim` with the yoke held 15 deg outward, or it catches the belt carrier and rear plate. `belt_gold` comes off 4 mm straight out, then out and slightly up; pulled straight out all the way it hits `buttock_rim`.
- `drive.md` is the early layout study. Where it differs, `out/` is right.

## Stand and waist
- **Stand:** square metal tube 10 x 10 x 1 mm from the rear, centre x = 0, z = 250; socket from y = -29 to -2. A spring tongue clicks into a 3 mm hole. `stand_plug` closes the socket when the stand is off.
- **Waist:** pivot (0, 7.58, 289.5), vertical axis and STS3032 unchanged; only the servo case is turned 90 deg. The present abdomen fits and is clear to 30 deg each way. From 35 deg it touches the servo case. The horn has no lip of its own; the abdomen holds it.

## Match with the concept
Pelvis zone, outline / colour in %:

| View | One rigid robot | Parts moved to fit each picture |
|---|---|---|
| Three-quarter front (main reference) | 91.7 / **38.6** | 98.4 / 81.4 |
| Side | 97.8 / 82.9 | 97.8 / 82.8 |
| Back | 98.3 / 86.9 | 99.0 / 88.2 |
| Mean (colour goal 88) | 95.9 / 69.4 | 98.4 / 84.1 |

The real robot is the first column. The buttock shells are shaped for it, so the back value in the second column fell from 94.0 to 88.2. In the front picture the concept pelvis stands 11.6 mm to one side of the legs, which a symmetric robot cannot copy. `out/compare-full.png` shows the rigid robot, `out/compare-full-fitted.png` the moved version. The leg score is unchanged (96.7 / 90.9). Covers cut back for motion: `OPEN-FOR-SLIDING.md`.

## Thigh parts
- **Changed:** `thigh_bone`, `thigh_inner_black`, `hip_well`, `hip_disc`. **New:** `hip_lock`. **Gone:** `screw_hip_1` to `_4`.
- All thigh parts are made in `../leg-snap/build`; `build/module.py` copies them. `hip_disc`, `hip_strut` and `thigh_inner_black` now have split pegs.
- Print from `../lower-body/out/stl` (133 parts). `build/out/stl` is the old leg, kept only as input for older scripts.

## Software limits
- Pitch -10 to 45, roll -5 to 20, waist 30 each way. There are no hard stops.
- Both knees bent alike: smallest outward roll in deg, by hip pitch (interpolate toward the larger value):

| Knee | -10 | 0 | 10 | 20 | 30 | 45 |
|---|---|---|---|---|---|---|
| up to 30 | -5 | -5 | -5 | -5 | -5 | -5 |
| 45 | -2 | -4 | -5 | -5 | -5 | -5 |
| 60 | 2 | -1 | -3 | -5 | -5 | -5 |
| 90 | 13 | 7 | 3 | 0 | -2 | -5 |

## Not tested
- The extended `buttock_shell` and `buttock_rim`: checked against all neighbours in the computer model only (`out-armour/tools/butt_check.py`).
- Print, snap forces, press fits, wear. Strains are simple beam estimates.
- Strength of the hip parts. The 1.6 mm crank pins need hardened steel (about 440 MPa at servo stall, hand estimate).
- Stand load and tipping; inserting `stand_plug`.
- The end wall of the stand socket in `pelvis_frame` has an opening of 8 x 8 mm for the wires since 24 Dec, as wide as the bore of the tube; a rim of 1 mm still stops the tube. `build/wire_check.py` tests it on the whole robot: a bundle goes straight through, and from there balls of at least 5 mm reach the belly wire channel and all four hip servos. The strength of the socket with the opening was not calculated.
- Cables and the leg plug are not modelled. Room for fingers and tools was not checked.
- Chest and arms; ankle angles together with the new armour; motion between the 5 deg steps, except the independent check of 484 poses.
- The right side is a mirror image, not built separately.
- Assembly steps: see `../lower-body/out/build-order.json`. The older order with the old, screwed leg is in `out/old/`; do not use it.

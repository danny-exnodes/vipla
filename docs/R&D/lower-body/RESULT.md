# Complete lower body: result

24 Dec 2026. **Computer model only: nothing has been printed, snapped together or loaded.**

## Answer
Legs, hips and pelvis are one set of parts that plugs together **without screws, threads, nuts or glue**. In the model it reaches every target angle, all servos have enough torque at 6 V, and every step of the assembly is possible. The next step is to print the test pieces, not the whole robot.

**Changed last, for resin printing** (24 Dec 2026, `build/printable.py`: 23 parts changed in shape, 2 only in paint; list with reasons in `out/changes.json`, numbers in `out/printable.json`). Part names, pegs, holes and joints stay the same:
- **Slits under 0.15 mm inside one part are filled**, flush with their mouth, in `thigh_slot`, `hip_drum`, `collar_half_inn`, `collar_half_out`, `ankle_ring_inn`, `arch_side_in`, `arch_side_out`, `knee_skirt`, `front_plate`: together from 387 to 1.5 mm2. The rest is scattered pits; most of it (0.9 mm2) is in `knee_skirt`. More than 0.7 mm away from a filled slit no surface moved more than 0.02 mm; between 0.5 and 0.7 mm away up to 0.09 mm (`knee_skirt`) and 0.04 mm (`ankle_ring_inn`).
- **Thin places:** the horn of `knee_drum_out` is thicker on its hidden upper side (area under 0.4 mm from 2.5 to 0.7 mm2, not gone). The hole behind the ball of all four ankle cups is 2.77 mm instead of 2.0, so its lip is about 0.6 mm thick instead of 0.12. The ball now has 0.12 mm of play to the rear instead of 0.07.
- **Fits:** the four bearing seats of `hip_yoke` are drawn 9.03 instead of 9.00; `roll_link` and `pitch_link` have holes of 1.65 and 2.05 for pins of 1.6 and 2.0.
- **Bought lengths:** knee pins 25.0 (before 25.4), sole pins 6.0 (before 5.9). The sole pins have only 0.08 mm of room at each end. `slide_rod`, `link_dowel` and the 2.4 mm links stay: the standard size does not fit without changing other parts.
- **Two snags of the assembly are gone:** a hidden tip of `thigh_carbon_front` is cut back 0.3 mm for the peg of `thigh_gold`; the inner knee hub goes in at a slightly different angle.
- **Paint:** straight border on `knee_barrel_gap`; the stud of `buttock_shell` behind the small hole of `buttock_rim` is gunmetal, so no white spot shows. The hole itself (0.56 mm2) stays: there is no room for a wall of 0.6 mm.

**Repaired before, after a third independent check** (24 Dec 2026, 13 parts differ from the 139-part set, 9 of them from this repair):
- **Roll rule for two legs.** The old table held only for two knees bent alike with straight ankles. The new one holds for each leg by itself, see Angles.
- **Hip inward:** first contact is at 5.9 deg, not 9: `buttock_shell` meets the new `rear_plate`. The limit stays at 5; there the gap is 0.46 mm.
- **Assembly order:** the upper ankle rod goes through `servo_clamp_mid` before its foot cup and its crank; the old order could not be done. The last 2 mm of every step are now tested every 0.1 mm.
- **`knee_barrel_gap`, `knee_barrel`:** two skins of about 0.1 mm at the slots are gone, the plate no longer hangs together by 0.35 mm, and the barrel goes in without a snag. The shapes seen from behind stay the same; only the joint line round the barrel is a little wider (5.5 mm2 in all in the straight back view).
- **`roll_cover`:** a spring arm (0.5 % strain) clicks behind the rail, two ledges stop it in front. Before, it could slide about 7 mm forward and 5 mm back. The ledges and the arm lie in the gap below the abdomen, black on black: 1.8 mm2 in the front view, at most 7 mm2 from above.
- **`link_dowel`:** 7.6 mm long in the STL as in the manifest (before 7.45); 0.15 mm of room is left in its length.
- **Thin skins inside** cut away in `belt_liner`, `buttock_rim`, `front_cover`, `shin_bone`, `knee_block`. The area under 0.3 mm there is 55 to 90 % smaller, not zero: what is left is mostly sharp edges.
- **Resin:** every hip and pelvis print is now "tough resin" in the manifest. Five steel pins are drawn without interference; the manifest names a reamer 0.02 mm under the pin (estimate).

**Changed before that (approved shape): covers behind the thigh and on the rear of the hip.** `thigh_spear` (gunmetal, one per leg) covers the joint of the two white thigh shells; three split pegs snap into both shells (highest strain 1.95 %, measured on the files), so it also locks them together and must come off before them. `stand_plug` is now a gunmetal trapezoid in a seat of `rear_plate`; the square stand tube still fits. Different from the approved proposal, nothing on the outer shape:
- **Pry notch** 2 mm deep behind the tip of the spear, in the pocket floor of both shells, for a blade from below out of the knee recess. Hidden by the spear from eye level and above (at most 3 % of it can be seen through the gap round the spear), partly visible from below.
- **`rear_plate` now has a real catch:** a spring arm at its neckline hooks 0.55 mm over the front edge of the block between the roll servos (0.47 % strain). Before, only the crush ribs of its pegs held it. `pelvis_frame` is unchanged. The arm lies in the open gap under the abdomen and can be seen from above behind; it is painted black like the block.
- **`stand_plug` was hollow inside** in the proposal, a closed space that would have trapped wet resin. It is solid there now.

**Changed before (approved shape):** the shin armour is now two halves put on from the sides after the frame is finished, with front plate, calf strip, spear and Y crest over the joints. `ankle_column` is split into `ankle_ring_inn` and `ankle_ring_out`. `shin_shell`, `ankle_core` and `ankle_column` are gone.

**Repaired after an independent check:** (1) `shin_bone` had only 0.07 to 0.43 mm of wall beside the two holes for the upper split pegs of the shin halves. The pegs are now 2.7 mm thick (before 3.0), sit 0.05 mm higher, and the groove for the catch is cut only where the catch stands: at least 0.61 mm is left above and below. The two lower holes now end behind their pegs; right through the bone they left a paper-thin skin. (2) Spear, calf strip, crest and inlay had ragged edges from a coarse grid; they now come from the fine grid of the approved pictures. (3) The dark slits beside the spear tip are back to the approved look: the window behind the tip is narrower. Six files changed: `shin_bone`, `shin_half_out`, `shin_half_inn`, `calf_spear`, `calf_strip`, `shin_crest`.

**Touch-up after the second check** (hidden faults only; no visible surface moved by more than 0.002 mm, so the pictures were not made again):
- **Split pegs too stiff.** On the sloping skin the body of `calf_spear` filled the start of the slits: measured in the old files, one half of the outer upper peg was free over only 1.9 mm instead of 2.6 (6.1 % strain, not 3.4), and pegs of `shin_front_plate` reached 3.6 %. Slit and a 0.3 mm ring round the peg now go down to the root, about 0.66 mm of wall stays under the skin, and the two upper spear pegs are 0.25 mm longer. The free length of all 14 split pegs of the shin is now measured in the STL files (`free_length_mm`) and every strain is calculated from the shorter half: highest value 3.42 %.
- **`shin_bone`:** the two lower peg holes sit 0.92 mm further to the rear and the round pegs are 2.8 mm thick (before 3.0). In front of the holes there are now at least 0.66 mm of wall instead of a paper-thin skin (less only at the rounded edge of the mouth of the inner hole). The pegs still stop the halves from turning.
- **`shin_half_out`, `shin_half_inn`:** 0.05 mm of air beside the crest pegs, no contact any more.
- **`collar_half_inn`:** the fins of 0.01 mm along the front and rear joint are gone.
- **Knee:** software limit past straight is now 1 deg instead of 3; at 3 deg `knee_skirt` came within 0.2 mm of `shin_half_inn`.

Six files changed: `calf_spear`, `shin_front_plate`, `shin_half_out`, `shin_half_inn`, `collar_half_inn`, `shin_bone`.

**Different from the approved proposal:** the slot in `collar_half_inn` (156 mm3, dark, on the inner side of the ankle) was filled, because two skins beside it were too thin.

**Repaired before:** `buttock_rim` with `buttock_shell` could come off without bending its hook. It now has a spring tongue that catches 0.65 mm under the rail of the servo tray (before 0.12 mm, about as much as the play). A search in 0.05 mm steps finds the way out of the old part, but none for the new one. With turning added, it tried 30,000 positions (its limit) without a way out and never got further than 0.7 mm; the old part was out after about 1,400.

**Hold of the new parts:** the same search with turning ended by itself for all 14 shin, cup and ring parts or groups listed in `out/escape.json`: no way out, largest play 0.52 mm.

**Hold of the covers:** the same search ended by itself for spear, both thigh shells, rear plate and plug: no way out, largest play 0.32 mm (rear plate, turning).

**Weakest connections:** seven small knee parts or groups (cap, two discs, two sleeves, link bar, barrel group) are held only by a press fit; `stand_plug` holds by a cone-shaped catch and is meant to be pulled out by hand.

## Modules
| Module | Contains | Plugs into |
|---|---|---|
| Hip and pelvis | 4 hip servos, 1 waist servo, armour | Stand: square tube 10 x 10 mm from the rear, spring tongue in a 3 mm hole |
| Leg (left, right) | 1 knee and 2 ankle servos, frame, shells | Hip flange: two steel pins (3 and 2 mm, fits only one way), lock ring `hip_lock` with a quarter turn; `hip_disc` seats only on a closed lock and keeps it closed |
| Abdomen (present one, not in this set) | - | Horn of the waist servo; no standard connector yet |

A leg goes on and off with all armour mounted. Numbers of the connector: `../hip-pelvis/interface.json`.

## Angles
| Joint | Software limit | First contact, joint alone |
|---|---|---|
| Hip forward / rearward | 45 / 10 deg | 49 / 12 |
| Hip outward / inward | 20 / 5 | 24 / **5.9** (`buttock_shell` on `rear_plate`) |
| Knee bent / past straight | 90 / 1 | **90.7** (spear on `thigh_shell_inner`) / **5.2** (`knee_skirt` on `shin_half_inn`) |
| Toe up / down | 18 / 18 | 19.4 / 19.3 |
| Ankle roll, each way | 9 | 11.1 |
| Waist, each way | 30 | 35 (present abdomen) |

**Software limits:** there are no hard stops, so the software must keep these limits. With bent knees the feet meet unless the hips roll outward. **Rule for each leg by itself:** smallest outward roll in deg from its own knee and own hip pitch, whatever the other leg does, for every ankle angle. Between entries interpolate linearly (`own_side_smallest_roll` in `out/kinematics.json`):

| Knee | Hip -10 | 0 | 10 | 20 | 30 | 45 |
|---|---|---|---|---|---|---|
| up to 15 | -5 | -5 | -5 | -5 | -5 | -5 |
| 30 | -3.5 | -5 | -5 | -5 | -5 | -5 |
| 45 | -1 | -3 | -4.5 | -5 | -5 | -5 |
| 60 | 3 | 0 | -2 | -4 | -5 | -5 |
| 75 | 7.5 | 3.5 | 0.5 | -1.5 | -3 | -5 |
| 90 | 15 | 8 | 4 | 1.5 | -1 | -3 |

Only while both angles of that ankle are 0 (at most 2 deg less strict):

| Knee | Hip -10 | 0 | 10 | 20 | 30 | 45 |
|---|---|---|---|---|---|---|
| up to 15 | -5 | -5 | -5 | -5 | -5 | -5 |
| 30 | -5 | -5 | -5 | -5 | -5 | -5 |
| 45 | -2 | -4 | -5 | -5 | -5 | -5 |
| 60 | 1.5 | -1.5 | -3.5 | -5 | -5 | -5 |
| 75 | 6 | 2 | -1 | -3 | -4.5 | -5 |
| 90 | 13 | 6.5 | 2.5 | -0.5 | -2.5 | -4.5 |

The rule keeps each leg at least 0.25 mm on its own side of the middle plane. Test with solids: 903 pose pairs, 0 contacts, smallest gap 0.504 mm; 2 deg under the rule, 52 of 52 pairs touch. It takes away 8.3 % of the roll range on average (6.0 % with the ankle at 0), most at knee 90 and hip -10. Print tolerances and play are not included.

## Servos
Factor = rated torque / static load at 6 V, worst pose, upright. Friction, acceleration and cables are not included.

| Servo | Type | Factor |
|---|---|---|
| Hip pitch / roll | STS3032, steel link | 1.67 / 2.15 (leg 223 g) |
| Knee | STS3032, link | 1.36; only 1.04 at 4.8 V, so run it at 6 V |
| Ankle (two) | SCS0009 | 9.3 |
| Waist | STS3032 | not calculated |

**Open point at the knee:** the plate `servo_lock` takes the servo torque first; the walls of `thigh_bone` touch only after 3.5 deg. Hand estimate: about 7 to 13 N on its edges when holding, 28 to 55 N if the servo stalls. The strength of its lips is not calculated.

## Parts and look
**140 different parts, 271 in the robot** (left parts are also printed as mirror image, x -> -x). Match with the concept, outline / colour in %, rigid robot:

| | Front (main) | Side | Back | Mean |
|---|---|---|---|---|
| Pelvis zone | 91.7 / 38.6 | 97.8 / 82.9 | 98.3 / 81.8 | 95.9 / 67.7 |

The leg alone scores 96.6 / 88.8 (before the covers 96.6 / 89.4). The loss is the added spears and crest, which the concept does not show: counted as white shell the leg has 96.6 / 90.8. The pelvis lost 1.7 points of colour to the gunmetal plug; as a white plug it has the old 69.4. The front colour value is low because the concept pelvis stands 11.6 mm to one side of the legs, which a symmetric robot cannot copy. The legs stand about 5 mm per side further out than in the back picture; that choice is Danny's (`../hip-pelvis/RESULT.md`). Pictures: `out/compare-*.png`, `poses.png`, `exploded.png`.

## Assembly and opening
138 steps, left side, in `out/build-order.json`; `pelvis_frame` is the fixed base. **Frame first, armour last:**
1. Leg frame: thigh with knee servo and front plate; shin with ankle servos and knee cups; knee block; ankle with the split ring (toe level or up) and its discs; foot frame with instep and heel already on, then the sole; join the leg.
2. Thigh armour (front carbon with the knee bent 60 deg; inner shell, outer shell, then the spear from behind), then hubs, discs and cap of the knee: the outer hub cannot pass the thigh shell, so it follows it.
3. Shin armour, toe 18 deg down: outer half, inner half, front plate, calf strip, spear, Y crest. Then toe cap and heel tab.
4. Hip: waist servo, roll servos, yokes with pitch servos.
5. Pelvis armour: drum, belt carrier, `buttock_rim` (yoke 15 deg outward, tongue held back), `buttock_shell`, rear plate (its arm clicks), front, belts.
6. Stand, then leg, lock ring, disc.

135 steps are clear. The other 3 are light contacts, at most 0.22 mm3: sand or flex there.

Opening is the reverse. **Leg off:** pry off `hip_disc`, turn `hip_lock`, move 4.9 mm out, 18 mm straight down, 1.5 mm further out during the next 6 mm, then down. **Buttock:** shell off first, then pull the tip of the tongue 0.75 mm to the rear and lift. **Shin:** toe 18 deg down; crest, spear, strip, front plate, then both halves; the pry places are in `../shin-halves/final/order.json`. The ankle ring comes off only after shin armour, foot and ankle discs. **Thigh shells:** spear first, blade 2.4 x 0.5 mm from below behind its tip, straight pose; then outer, then inner shell. **Rear plate:** abdomen off, lift the tooth of the arm 0.6 mm from above, pull to the rear. **Off the stand:** the plug goes into the empty socket, out again with a finger nail in the groove at its lower edge. **Rarely:** the split studs of the armour (up to 3.4 % strain, shin measured on the files) and the foot discs (up to 3.9 %; limit 4 %).

## Print first (`out/test-pieces`)
| Order | Piece | Question |
|---|---|---|
| 1 | `spline-test-bar` | Do the assumed teeth fit an SCS0009 shaft? Measure one first |
| 2 | `hip-lock--*` with steel pins (since 24 Dec 06:50 with the full pin holes in `hip_flange`: 8.1 mm for pin 3, 4.2 mm for pin 2) | Does the lock turn, click and hold? |
| 3 | `stud-*`, `peg-*` (also `peg-shin-bone`, `peg-front-plate`, `peg-spear`, new: `peg-thigh-spear` = the peg into the outer thigh shell, `peg-thigh-spear-in` = both pegs into the inner shell) | Do pegs with 0.09 to 0.2 mm catch snap in and survive? |
| 4 | `buttock-tongue--*`, `waist-key--*`, `stand-tongue--*` (now the whole plug with its nail groove), `rear-plate-arm--*`, new: `roll-cover-arm--*` (the whole cover with both front stops), `hook-carrier--*`, `ring-tongue--*` | Do the spring tongues and hooks work? |
| 5 | `ball-cup--*`, `press-peg-*`, `slide-rod-lug--*`, `rear-plate-peg--*` | Thin walls; does friction still hold after some days? |

## Not tested
- Anything real: fit, snap force, strength, creep, wear. Strains are simple beam estimates without the notch effect.
- Cables, plugs, room for fingers and tools.
- Chest and arms; stand load and tipping.
- Covers: snap and pull-off force, whether the 0.8 mm arm of the rear plate survives handling, how to reach it with the abdomen on. Knee past 90 deg: `calf_spear` still touches `thigh_shell_inner` first.
- Crank pins 1.6 mm need hardened steel (hand estimate). No supplier looked for: ball pins with plain shank.
- A complete rebuild of the leg from zero.
- Shin and ring: snap and pull-off force, tool access at the pry notches, print tolerance. The ankle ring keeps a 0.06 mm joint line that is visible from behind and above, dark on dark; the halves can shift up to 0.27 mm.
- `shin_bone` still has 6 small places below 0.6 mm (0.47 mm3 together), all older than the shin halves; none is at the peg holes.
- Thin places left as they are: `ankle_ring_inn` (feather edges at (-56.4, 1.5, 40.1) and (-63.8, -13.9, 35.1), 0.26 to 0.32 mm at (-56.5, -11.5, 43.9)), `knee_drum_out` (an edge of the horn at (-56.6, -3.6, 139.1) still has 0.7 mm2 under 0.4 mm, before 2.5), `front_cover` (0.25 to 0.32), `belt_liner` (0.39), `shin_bone` (0.42 at (-45.7, -2.2, 130)), hook noses of `slide_stop` (0.12 to 0.17).
- No catch yet: `knee_cap`, `knee_disc_out`, `knee_disc_in`, `knee_link_bar` hold only by their press pegs; `knee_barrel` too: the skin that caught it before was the snag in its assembly step.
- Pictures and the match with the concept were not made again after the last two repairs.
- `cup_liner_out` keeps 7 thin edges (0.1 mm3 together); both cups have play (up to 0.5 mm and 4.8 deg).

## For the builder
Take **only `out/`**: `stl/`, `manifest.json`, `kinematics.json` (joints and limits), `build-order.json`. Do not mix with `leg-sliding`, `leg-snap`, `hip-pelvis`, `shin-halves` or `thigh-hip-covers`. **Against the last import (140 parts): `out/changes.json`** (25 changed, 2 of them only in paint, marked `paint_only`; 115 unchanged; none new, none gone). Against `leg-sliding`:
- **Gone:** all 34 screws, 4 fillers, `link_sleeve`, `wire_stop`. The full list of new and removed leg parts is in `../leg-snap/RESULT.md`.
- **New in the leg:** 16 parts, among them `servo_lock`, `horn_cap`, `hip_lock`, `slide_stop`, `sole_pin_1` to `_3`.
- **New:** the whole hip and pelvis module, 41 parts.
- Nearly all other leg parts changed shape, also `thigh_bone`: replace all of them.
- `capture_paths.py`: the step that moved `front_plate` and the slide rods down 12 mm is gone. The front carbon now goes on with the knee bent 60 deg. Steps with `pose_deg` need the joints at that angle.
- Both halves of the ankle ring move with body `ankle_cross`, all shin armour with body `shin`. Crest and its gunmetal inlay are one part with two paint areas.

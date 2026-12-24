# Independent check: shape, hold, assembly (checker "shape")

24 December 2026, 05:43 to 06:05. Object: `snapshots/2-armour` (301 parts, 161 of them torso, arm and head). All STL files and the three JSON files are byte for byte the same as in `whole/out`. Own scripts in `checks/shape/`, nothing taken from the repository checker. Computer model only, nothing printed, nothing repaired.

**Result: the upper body holds together and can be built in the given order, but seven things should be corrected before printing. The two serious ones: steel pins that can slide out, and one peg that is shredded.**

## Do my scripts see faults? Planted tests

| Planted | Seen |
|---|---|
| Two cubes overlapping by 10 mm3 | 10.00 mm3 |
| Closed hollow of 64 mm3 in a cube | shell of -64.0 mm3 |
| Cube with one triangle missing | not closed |
| Sheet 0.45 thick, 99 mm2 | 0.45, 99.7 mm2 |
| Peg without barb / with barb | falls out (0.00) / held |
| Split peg, free length 4.0, bend 0.10 (by hand 1.2 %) | 4.0, 0.10, 1.21 % |

## Findings

| No. | Weight | Part | What | Number |
|---|---|---|---|---|
| 1 | serious | `h_neck_pin_2`, `a_elbow_pin_2`, `a_elbow_pin_3` (both arms) | The pin holes in the small flanges (SCS0009 type) go right through and nothing stops the pins on the servo side. The pins have play in the model, so only print friction holds them. The neck pin points straight down over empty space in front of the servo and is 4.5 long with 2.5 in the neck post | neck pin slides **8.0 mm** at yaw 0 and is then out of the post; at yaw 30 to 45 still 5 mm. Elbow: 2 mm pin 5.2 and 6.6 mm at -60 and -90 degrees; 3 mm pin 5.0 and 6.6 mm at +35 and +70. The pitch pins and the neck 3 mm pin stop after 1.2 mm in every position tried. Pins of the large flanges: 0.0 mm |
| 2 | serious | `t_abdomen_side` (both sides) | One of its three split pegs, at (-29.8, 12.9, 304.8), is cut into loose slats, not two solid halves. It will not print; the panel then hangs on two pegs | 10 pieces, 0.48 mm2 instead of about 1.74 mm2; slats 0.02 to 0.15 mm thick. The other 162 pegs are solid |
| 3 | medium | `a_wrist_post` (both arms) | Closed hollow inside, no opening: liquid resin stays in it | **650 mm3**, wall round it 2.1 mm |
| 4 | medium | `h_rear_band_r` | Left-right mistake: the lower part of the right gold band is missing. The two source skins are equal (155.8 and 156.1 mm3) | left 99.0 mm3 down to z 435.0, right 39.6 mm3 down to z 440.8 |
| 5 | medium | `t_abdomen_core`, `a_forearm`, `h_visor` | Real thin skins at the bottom of peg holes, not hole rims | 0.10 mm over 4.8 and 4.2 mm2; 0.10 mm over 3.7 and 2.6 mm2; 0.20 mm over 3.8 and 2.8 mm2 |
| 6 | medium | `build-order.json` | Five joins have no step: roll horn with wires into its flange and onto the servo (inside step 196), elbow flange onto the spline (202), wrist post onto the spline (204), pitch flange onto the spline (241), four pins into the neck post (243). The torso has such steps (139, 142, 143, 147, 148). No step says that the servo must stand at its zero angle before the horn goes on | 5 joins |
| 7 | medium | `printer.json` | All three sizes are empty, so "fits the printer" **cannot be checked** | largest part `a_blade` 26.2 x 59.2 x 185.6 mm; next `t_chest_core` 88.1 x 88.4 x 94.1 |
| 8 | small | `h_skull` | Two more closed hollows | 12.3 mm3 each, wall 0.31 to 0.33 mm |
| 9 | small | `h_helmet` on `h_visor` | Rubs on both sides on the way in (step 254), not named in the step | 2 x 0.10 mm3 at 2 mm; free if the helmet spreads 0.15 to 0.2 mm per side |
| 10 | small | `h_jaw` | Knife-edge fins, and a small burr at the mouth of two peg holes | fins 0.07 and 0.09 mm, 1.6 mm2 each, at (16.9, 7.6, 421.4) and (-16.9, 8.1, 421.2); burr 0.003 mm3 at (±8.8, 31, 406.2) |
| 11 | small | `a_hand`, `a_arm_lower` | Edges shared by more than two triangles, and four empty flaps on the hand; slicers normally repair this | 8 and 3 edges |
| 12 | small | `h_jaw_lip`, `t_abdomen_core`, `t_abdomen_side` | Tiny closed bubbles | 0.21, 0.005 and 0.0005 mm3 |

## (a) Every STL
161 files: all volumes above zero, no open edge, 159 strictly closed (the other two: finding 11). One solid each, except the four files that hold four steel wires (`t_waist_wires`, `t_crunch_wires`, `t_shoulder_wires`, `a_roll_wires`), as intended.

## (b) Walls under 0.6 mm
Rays from the surface inward (about 6 per mm2), 124 resin parts. A place counts as a sheet when its half width is at least 0.75 mm and its area at least 1 mm2. Of 133 thin places 17 are sheets, 52 narrow strips, 64 rims. The ten worst that are not rims:

| Part | Thickness (middle value) | Area mm2 | Place |
|---|---|---|---|
| `t_abdomen_side` | 0.06 | 25.7 (the slats of finding 2) | -31.8, 12.6, 303.8 |
| `h_jaw` | 0.07 | 1.6 | 16.9, 7.6, 421.4 |
| `h_jaw` | 0.09 | 1.6 | -16.9, 8.1, 421.2 |
| `t_abdomen_core` | 0.10 | 4.8 and 4.2 | ±28.6, 13.0, 305.0 |
| `a_forearm` | 0.10 | 3.7 | -100.3, -16.5, 311.7 |
| `a_forearm` | 0.10 | 2.6 | -98.4, -33.9, 311.7 |
| `a_pad_swing` | 0.13 | 0.9 | -67.5, 9.0, 357.8 |
| `t_abdomen_side` | 0.15 | 1.3 | -14.1, -34.1, 328.5 |
| `h_visor` | 0.20 | 3.8 and 2.8 | ±2.4, 32.5, 415.7 |
| `t_waist_filler` | 0.21 | 2.6 | -15.6, 28.3, 292.6 |

Many more places lie at 0.54 to 0.58, just under the limit (`t_neck_sleeve`, `h_side_panel_l/r`, `h_jaw`, `a_uarm_gold`); harmless.

## (c) Pegs and springs
163 split pegs found and measured on the STL. Formula: strain = 3 x bend x (centre to outer fibre) / free length squared, separately for each half.

- Worst **2.1 %** (`t_side_badge`, `h_neck_rod_l/r`); most 0.9 %. **None over 4 %.** The project states 0.7 to 3.0 %, so its numbers are on the safe side. No slot closes completely.
- Legs of `t_waist_ring`: 1.0 thick, 6.5 to 6.9 free, catch 0.5: 1.6 to 2.0 %. Halves of the wrist post about 1.6 %, fork `a_twist_clip` about 1.6 %.
- Not measured by me: arc fingers of rings and discs, tongues of the slide keys, blade tongue, legs of the vent, hose sleeve, open lower ring of the forearm.

## (d) What holds
- 154 parts pulled in 26 directions and along their own way out, up to 4 mm; the way out and the two weakest directions also with turns of 1.5 and 3 degrees. **All 73 armour parts have a real catch.** Only `h_neck_pin_2` has none (finding 1).
- Along their own way out most armour parts are held only by the click of their pegs, as meant. Weakest: `h_neck_hose_l/r` 0.03 mm3, `a_uarm_cylinder` 0.04, `h_neck_rod_l/r` 0.05.
- Upside down: arm, head and whole torso as groups are blocked in all 26 directions within 0.4 mm. They cannot fall out.
- Seven quarter-turn locks (waist, crunch, shoulder, roll, elbow, neck, pitch) behave alike. The ring has about 1 degree of play; from 2 degrees on two things stop it: its own fingers (up to 0.98 mm3 in the way) and the cover disc (up to 5 mm3). The disc itself stays in only by its click: 0.15 mm3, over after 0.9 mm.
- Overlaps at rest, upper body and seam to the pelvis: only the four already on record (wires in the waist horn 16.07, servo in horn 4.06, `pelvis_frame` with `rear_plate` 0.28 and `front_cover` 0.28).

## (e) Assembly
- All 143 steps that touch the upper body replayed, straight ways up to 170 mm, path steps in steps of 0.4 mm: no step is blocked. Contacts occur only at the declared clicks, plus finding 9 and 0.03 mm3 between `t_back` and `t_lower`.
- Every upper part stands in a step. The right side has no steps of its own; the file says "same steps, mirror image".
- Horns: possible, because each flange goes on while its servo is still on the bench. The step is missing in arm and head (finding 6).
- Access, **a doubt, not a proof**: while the shoulder ring (239) is turned, no straight 3 mm tool reaches the centre of its face; tweezers with a 1.2 mm tip reach 30 of 220 points of the ring. Waist (191) 47 of 220, neck (270) 51 of 220. Try these three on the first print.

## (f) Words and servos
- No screw, thread, nut, glue, bolt, solder or weld in manifest, kinematics, build order, merge or check file.
- Servos: **22** = 12 STS3032 + 10 SCS0009. Upper body 11: 2 shoulder pitch + 2 shoulder roll + 1 crunch STS3032, and 6 SCS0009 (neck yaw, neck pitch, 2 elbow, 2 wrist). Agrees with the brief.

## (g) Left and right
- All 55 arm parts have 2 copies. The right side exists only as "copies 2", there are **no mirrored STL files**: whoever prints must mirror them.
- Bought servos on the right are possible: the modelled case is the same on both broad sides (difference 0.01 mm3). The cable outlet is not modelled.
- No part carries text, so nothing reads backwards. The ear barrel and its cap exist once, on the left; the mouth barrel exists once.
- `h_rear_band_r`: finding 4. `h_side_panel_l/r` and `h_ear_disc_l/r` differ by 172 and 73 mm3; from outside they look alike.

## Compared afterwards with whole/check.log
It reports one problem, the crunch load. It has no test for walls, hollows, peg shape or missing bench steps, and it does not report the sliding pins. Its list "no positive catch" names eight entries, all knee parts, outside my task.

## Not checked
Printer size (no data); strength, resin shrinkage, real print play; cables; springs named under (c); turns about two axes at once; pulling farther than 4 mm; leg and hip parts; colours.

## A fault of mine
From about 05:46 to 05:47 my first pull test used about 23 GB of memory, over the limit of 12 GB. I stopped it and rewrote it; after that each worker took about 0.3 to 1.7 GB.

## Repeat
`source env/activate.sh`, then in `docs/R&D/upper-body` with `"$VIPLA_PY"`: `checks/shape/prep.py`, `prep2.py`, then `a_solid.py`, `b_walls.py`, `b_finish.py`, `c_pegs.py`, `c_shank.py`, `c_springs.py`, `d_pull.py`, `d_locks.py`, `d_pin.py`, `d_pin_turned.py`, `e_order.py`, `e_order.py paths`, `e_reach.py`, `e_rim.py`, `fg_text.py`, `g_rest.py`. `d_pull.py` continues from `d_pull.json`; delete that file for a fresh run.

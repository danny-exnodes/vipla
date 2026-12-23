# Can the frame and its servos fit inside the concept leg, straight pose? (2026-12-22)

Tags: **[M]** measured or computed by `packing.py` · **[S]** seen in a concept image · **[D]** datasheet drawing in `figures/servo-drive` · **[W]** web source · **[I]** inference.
Coordinates as in `leg2.py`, knee-disc centre at (y -8, z 0). Nothing was built or printed. Figure: `packing.png`. Numbers: `packing.json`.

## 1. Answer

**Yes, at the larger scale (B), if the shin servos are re-stacked and three joints are adjusted. At the smaller scale (A), no layout with today's SCS0009 fits.**

1. **Lower the ankle axis about 10 mm.** The knee stays where it is (+2 mm). Total height does not change.
2. **Stack the two ankle servos in a narrow column**, shafts forward, one above the other. The pushrods run in front of the ankle axis, not behind it.
3. **Knee:** one axis, or two axes 10-13 mm apart, hides completely behind the concept disc. Today's 26 mm does not.
4. **Move the knee servo forward at least 11 mm.** The present thigh frame sticks out 7.6 mm behind the concept thigh.
5. **A one-piece white shin shell is possible**, with the frame inserted from the top. From the bottom it is not.

## 2. Scale

| | A: 3.34 px/mm | B: 3.02 side, 2.957 back | Frame now |
|---|---|---|---|
| Shin, disc to disc [M] | 103.7 side, 99.3 back | **114.7 side, 112.2 back** | 102.7 |
| Ankle above floor [M] | 29.0 | **32.1** | 42.5 |
| Robot height implied by 1391 px [M] | 416 | 461-470 | 468 |

**Use B.** A would make the robot about 50 mm too short. Perspective is not solved: allow about 2 % on every length [I].

Section shape: cutting the project's 3D concept mesh gives exponent 2.0-2.2, so the shin is practically an ellipse [M]. That mesh is also deeper than the images: 56 against 45 mm at the calf [M]. The present frame was fitted to the mesh, which is part of why it sticks out of the image outline [I].

## 3. (a) Joint positions, scale B

| Joint | Now, height above floor | Concept | Change |
|---|---|---|---|
| Knee | 144.5 | 146.3 | +2 |
| Ankle | 42.5 | 32.1 | **-10.4** |
| Hip pitch axis / hip disc | 220.5 | 246 (24-30 above the axis; disc partly hidden by the arm) | see below |

- **The hip axis need not move for the straight pose [I].** The disc can sit on the thigh shell as a cap. It lands at the height of the hip *roll* axis (246.5), so moving the pitch axis there means a new hip joint. Consequence for later: the disc will not turn about its own centre.
- **Toe-out:** the outer discs are visible from behind [S]. My estimate is 12-24 degrees, from disc ellipses and mesh sections. The frame's knee axis has almost none, so the axes below the hip should be turned out too. Another part of the team should settle the angle.

## 4. (b) Knee

Seen from behind [S], in mm: barrel about 9.5 wide and 7-12 high, collars about 16 high, centre post about 11.5 wide. The gap between thigh arch and calf notch is about 47 high; the arch is about 31 wide.

| Option | Farthest point from disc centre (disc radius 12) | Height seen from behind (collars: 16) | Tooth force at 1.0 kg·cm | Tooth stress, hanging load / servo stall |
|---|---|---|---|---|
| One axis, pin 4-5 | 5 | any | none | none |
| p = 10, m 0.5, 20 teeth | 8.4 | 17 | 19.6 N | 24 / 83 MPa |
| **p = 12, m 0.75, 16 teeth** | 9.4 | 19 | 16.3 N | 15 / 50 MPa |
| p = 13, m 1, 13 teeth | 9.9 | 20 | 15.1 N | 12 / 39 MPa |
| p = 16, m 1, 16 teeth | 11.4 | 23 | 12.2 N | 8 / 28 MPa |
| p = 26, m 1 (now) | **16.4, visible** | 33 | 7.5 N | 4 / 15 MPa |

Stress: Lewis formula, two sectors 2.5 wide sharing the load [M]. Stall assumes 6:9 drive [I]. Pins are Ø3 steel, bosses Ø6.8.

- **Closest look with two axes: p = 12-13.** p = 16 hides from the side, but its bosses stand taller than the concept collars from behind.
- **Module:** one guide gives 0.4 as the minimum for resin and 0.6-1.5 for torque [W: docs.mint.gg/guides/3d-printed-gears-threads-and-mechanisms-guide]. That rules against m 0.5. It is a general guide, so print a test pair.
- **Drive:** servo crank 6, arm 9 on the block, both pointing **forward**. The rod then leaves the thigh behind the front lobe and enters the disc outline after about 3 mm [I]. Today's rear arm would show in the arch.
- **Side stack, half width:** centre block to 6.3, shin plates 6.5-8.5, block sides 9-11.5, rod 12-14.4 (outer side only), disc 14.5 to about 17.5.
- **Motion, one line each:** one axis needs 1.5 servo degrees per knee degree and has no gears; two axes need about 1.15-1.33 times the knee torque (`06` §4.2). Range not evaluated.

## 5. (c) Shin: two servos

Worst clearance from servo case, horn hub or rod to the **outer** surface, ellipse sections. **1.8 is needed** (1.5 skin + 0.3 gap) [M].

| Layout | A, SCS0009 | A, SC-2304 | B, SCS0009 | B, SC-2304 |
|---|---|---|---|---|
| As now: shafts sideways, stacked, rear rods | -1.2 | -0.3 | 0.9 | 1.8 |
| Same, front rods | -1.3 | -0.3 | 0.9 | 1.8 |
| Shafts forward, side by side | -1.6 | 0.5 | 0.4 | 2.3 |
| **Column: shafts forward, one above the other** | 0.5 | 1.6 | **2.6** | **3.5** |
| One in the calf, one in the foot | 0.2 | 1.0 | 2.1 | 3.0 |

- **Column data (B, SCS0009):** case centres at (y -16.0, z -37.3) and (-16.1, -62.6), tilted 14 degrees; crank and foot lever 7.6 each; rods at w +-7.5, about 88 and 63 long, ending 7.6 in front of the ankle axis. The black cuff in the concept covers them there [S].
- **Why front rods:** at the waist there are 20.7 mm of leg in front of the ankle axis and 11.4 behind it [M].
- **Break-even [I, linear between A and B]:** the column with SCS0009 works down to about 3.14 px/mm, i.e. a leg 4 % smaller than B. Today's layout would need a leg about 4 % larger than B.
- **Mounting ears do not fit the column.** They make the SCS0009 32.5 long [D] and the servo pitch is 25.3. At least the two facing ears must be cut and the cases clamped by the plates. The upper servo's top ear ends at z -20, about level with the shell rim, so it may need trimming too [I].
- **Foot servo:** a case fits in front of the ankle with 3.3 mm (B) or 1.7 mm (A). The foot width used there is my estimate, so treat this as a fallback only.

## 6. (d) Ankle and foot

- **Half width at the ankle discs:** 13.5 as seen in the rear view [M]; about 11-12.5 after removing toe-out [I]. Plan for 11.
- **Stack that fits 11:** cross block to 6.3, shank plates 6.5-8.5, disc 8.7-11. Ø3 steel pins.
- **Foot frame:** fork shortened by the 10 mm the ankle drops. The present foot plate reaches y -44.1; the concept heel ends at -36, so **cut about 10 mm at the back**. Toe side is free.
- Concept foot length 77.8 as seen [M], about 80 after toe-out [I]. Ankle disc Ø20, knee disc Ø24.

## 7. (e) Room left inside a single 1.5 mm skin, column layout [M]

| z | B, SCS0009: case / rod / plate | B, SC-2304 | A, SC-2304 |
|---|---|---|---|
| -30 | 1.1 / 6.9 / 7.9 | 4.1 / 6.3 / 7.9 | 3.2 / 3.4 / 5.8 |
| -46 | 5.2 / 3.7 / 5.8 | 3.8 / 3.2 / 5.8 | 1.1 / 0.9 / 3.3 |
| -62 | 1.4 / 1.3 / 3.9 | 2.7 / 2.0 / 3.9 | 0.0 / 0.1 / 1.9 |
| -70 | 1.1 / 1.2 / 3.6 | 2.0 / 2.0 / 3.6 | 0.1 / 0.2 / 1.1 |
| -78 | 1.4 / 1.3 / 3.1 | 2.0 / 2.2 / 3.1 | - / 0.7 / 0.4 |
| -86 (waist) | - / 1.6 / 1.9 | - / 2.6 / 1.9 | - / 0.4 / -0.8 |

**About 1.1 mm at the tightest points, so a second 1.3 mm liner does not fit there.** The black layer must be paint, or separate dark parts in the openings.

Present parts against the concept surface at B (minus = outside) [M]: thigh frame -7.6, knee servo -5.4, rear ankle rods -2.6 and -3.0, lower ankle servo -0.9, shin frame -0.9, hip link -0.2.
The knee servo case fits with its centre between y -2.5 and +10.5 (now -13.8). That space is used by today's thigh slide, which is postponed.

## 8. (f) Assembly

Search over height, fore-aft shift and tilt, shell wall 1.5, gap 0.3 [M].

| Shell | From the top | From the bottom |
|---|---|---|
| Shin, column, SCS0009 or SC-2304, scale B | **passes** | stuck after 4-14 mm |
| Shin, layout as now, scale B | fails with both servos | fails |
| Shin, column, scale A | only SC-2304, and only with exponent 2.2 | fails |
| Thigh, frame incl. knee servo, scale B | passes, 3.1 to spare | passes, 0.9 to spare |

- **Shin order:** plates + two servos + rods go in from the top; then ankle pin, foot and ankle discs; then the knee block and knee discs. Discs cannot be on the frame while it passes the waist.
- The black V-shaped front piece must be separate; it closes the opening the frame uses.
- **Thigh:** the white shell is not a closed tube. The front-inner strip and the rear-inner panel are dark parts [S], so there is also a side opening. The hip end was not checked.

## 9. (g) Cable

- **Shin:** 3-4 mm free outside each plate from z -62 to -78, more above. No cable has to pass the waist, because the foot has no servo.
- **Knee:** down through a hollow black centre post (about 11.5 wide, about 5 deep [S]).
- **Thigh:** plenty of room beside the servo.
- Cable and connector sizes are not on file; bending slack belongs to the motion phase.

## 10. What could prevent a 100 % match

1. **Scale.** If the true leg is more than about 4 % smaller than B, SCS0009 no longer fits, even in a column.
2. **The views disagree.** The ankle disc is 20 mm in the side view and about 25 mm high in the rear view. No single solid can match both.
3. **Two knee axes** show slightly taller bosses from behind (19-20 against 16). Only one axis is exact.
4. **Skin 1.5 mm with about 1.1 mm left** allows no liner at the servo column.
5. **Hip disc and hip axis** are 24-30 mm apart.
6. **Dark rods and pins** near the ankle cuff and the thigh arch sit where the concept shows plain black: paint them black.

## 11. Not determined

- Exact camera, exact toe-out, foot plan width, the inner side of the thigh.
- SCS0009 horn size (no drawing), SC-2304 price and stock, strength and wear of resin teeth.
- Room for the hip servo and hip link inside the concept hip; the rear of the hip link touches the outline (-0.2).
- Range of motion, by instruction.

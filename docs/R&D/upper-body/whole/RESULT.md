# Upper body on the legs: result

**Finished:** torso, both arms and head as a computer model, frame and armour, joined with the finished lower body: 305 parts, 519 solids, about 1206 g with servos (computer estimate). This folder's `out` is the same state as `snapshots/5-cap-spine-blade`: one-piece shoulder cap that is lifted by the arm (`cap_lift` = 0.68 x `shoulder_roll`), spine with a dark cover and copper wires, blade in two parts, and 70 parts repaired for printing.
**Missing:** the weapon on the shoulder (white barrel with gold tip in the concept, left out by the owner for now); the lower part of the right gold band of the helmet; carbon and hoses between neck cover and helmet; sliding armour for the places that open in motion (`OPEN-FOR-SLIDING.md`); seven of the eight differences to the concept that the checker named; a motion planner. The stand is a separate first draft in `docs/R&D/stand`; it needs three more forbidden boxes for the arms.
**Not checked:** **nothing was printed.** Fit, click forces, wear, the reach of fingers to three lock rings, warping of thin shells, wires bending in motion. `printer.json` is empty, so nobody checked the parts against a printer; the longest is `thigh_carbon_front`, 126 mm.

## The last check
`tools/wb.py check whole/out --full` ran after the last change of any part or pose rule (`check.log`, `check.json`). It ends with **NOT OK, for one reason**: the crunch servo is overloaded, up to 2.24 kg cm against a rating of 1.5, at crunch 15 with both arms 20 back and both elbows 90 back. The lead accepted this. No forbidden contact in 3284 poses; 1259 more were left out by the pose rules, no open way of assembly, no strain over 4 % among the declared snaps.
What the independent checkers found and what became of it: `checks/answers.md`.

## How to put it together (big steps; all 280-odd steps in `out/build-order.json`)
1. **Legs and hips** as in the lower body, up to the waist servo.
2. **Bench work:** every servo to its zero angle, then its flange, horn or post. Chest with abdomen, left arm, right arm and head are four separate units (`torso/RESULT.md`, `arm/RESULT.md`, `head/RESULT.md`). Their armour goes on at the bench, except the pieces named below.
3. **Torso down onto the waist flange**, lock ring a quarter turn until it clicks, cover disc. Then the lowest and the middle belly plate.
4. **Arms from outside onto the shoulder flanges**, lock ring and cover disc from below.
5. **Head straight down onto the neck flange**, nod it up 20 degrees, lock ring and cover disc through the front window, front cover of the neck.
6. **Jaw group and round covers** last.

To take it apart, go backwards. No screw, thread, nut or glue anywhere.

## Pose rules in words (24 boxes, `avoid` in `out/kinematics.json`)
Angles in degrees. The software must obey them; nothing in the hardware stops a wrong move.
1. **A hanging arm is not turned in.** With the arm between 20 back and 30 forward and the elbow anywhere from 26 back to 70 bent, arm_twist stays above -2. With a raised leg this holds until the arm is 72 forward.
2. **No bowing with a raised or spread leg while the arms hang.** Crunch below -5 with a leg raised needs the arms more than 62 forward; crunch below -3 with a leg spread by more than 8 needs them more than 45 forward.
3. **No bowing with the arms turned in** while they hang (up to 45 forward).
4. **Waist turned by more than 11, or bowed by more than 11, with a leg raised:** arms more than 50 forward.
5. **Elbow bent backward by more than 18 only with straight, closed legs, none of them backward**, or with the arm more than 60 forward. Behind the back, bent by more than 30: waist within 10, arm not turned out by more than 8 (the hand would meet the stand or the other hand).
6. **Arm forward with the elbow bent by 5 or more:** not turned out by more than 15, unless the arm is raised sideways by more than 66. For a hanging arm with the waist turned by more than 12 the limit is 23.
7. **Arm raised sideways:** from 48 on, no small backward bend of the elbow (-68 to -3) while the arm is less than 50 forward; between 50 and 90 forward, from 58 on, elbow not between -60 and 12, and between 40 and 65 not turned out by more than 15 with the elbow between -30 and 15. This keeps the blade away from back plate and helmet (it was measured with the mouth barrel, which is out now, so it is a little stricter than needed).
8. **Leg spread by 1 or more: the arm of that side spread by more than 12**, or more than 50 forward.
9. **Leg raised by 10 or more and the waist turned by 4 or more:** the same. With the waist straight and the leg not spread the arm may hang.

There are also tables of limits (`least_angle`): the nod depends on the turn of the head (-18 to -14), arm_twist on the elbow (both hands meet in front), the elbow on arm and twist.

**Rules 5, 6, 8, 9 were changed on 24 Dec in the afternoon.** The builder's check had found the hand in the thigh and knee (102 mm3) and the tip of the blade in the thigh (4.7 mm3) in poses the 20 old rules allowed. The two boxes the builder proposed were not enough: a downhill search (`checks/motion/hunt.py`) still found contacts with the leg raised by 4 to 10, and one with the leg and the elbow backward. With the 24 rules 710 searches ended without contact; with the old rules 49 of 126 ended in one. A search is no proof that nothing is left.

**Two warnings.**
- **A straight move between two allowed poses can cross a forbidden one.** The software needs a planner or a distance test on the way. It does not exist yet. Until then: arms forward first, then legs and waist, then arms to the end pose.
- The rules are on the safe side: they also forbid harmless poses. Of all random combinations of angles only about 2 % are allowed (before: 6 %), because one wrong arm is enough to forbid the pose. Two of the 38 everyday poses in `checks/motion/named.json` became forbidden by the change of 24 Dec afternoon: walking with the waist turned by 10 and legs spread by 20 with the arms out by only 5. Both are free again with the arms out by 13.

## Hold and move
Long holding of crunch: -25 to 9 with the arms back by 20; -25 to 15 with the arms from -10 to 60; -19 to 15 at 75; -13 to 15 at 90. Others only while moving. All bodies with masses: `loads.json`.

## Files
`out` merged robot; `check.log`, `check.json` last full check; `loads.json`; `score.json`; `plug-ways.log` ways of the big units; `random-poses.log` random poses; `frame-seen.json` frame that shows in motion; `missing.json`; `build/` tools of the integrator. After building one of the repaired pieces again: `a-wall/build.py`, `tools/inside.py`, `whole/build/repairs.py`, `tools/assemble.py`, `tools/merge.py`.

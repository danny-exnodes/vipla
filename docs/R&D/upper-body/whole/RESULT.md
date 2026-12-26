# Upper body on the legs: result

**Finished:** torso, both arms and head as a computer model, frame and armour, joined with the finished lower body: 296 parts, 510 solids, about 1207 g with servos (computer estimate). Since 24 Dec 23:30 the head has the shape of option A (`../head/RESULT.md`): 10 parts gone, `h_neck_plate` new. This folder's `out` is `snapshots/5-cap-spine-blade` with newer pose rules and, since 24 Dec 19:12, an opening for the wires in the stand socket of `pelvis_frame` (8 x 8 mm, `../../hip-pelvis/build/wire_check.py`): one-piece shoulder cap that is lifted by the arm (`cap_lift` = 0.68 x `shoulder_roll`), spine with a dark cover and copper wires, blade in two parts, and 70 parts repaired for printing.
**Missing:** the weapon on the shoulder (white barrel with gold tip in the concept, left out by the owner for now); carbon and hoses between neck cover and helmet; sliding armour for the places that open in motion (`OPEN-FOR-SLIDING.md`); seven of the eight differences to the concept that the checker named; a motion planner. The stand is a separate first draft in `docs/R&D/stand`; it needs three more forbidden boxes for the arms.
**Not checked:** **nothing was printed.** Fit, click forces, wear, the reach of fingers to three lock rings, warping of thin shells, wires bending in motion. `printer.json` is empty, so nobody checked the parts against a printer; the longest is `thigh_carbon_front`, 126 mm.

## The last check
`tools/wb.py check whole/out --full` ran after the last change of any part or pose rule, the new head included (`check.log`, `check.json`). It ends with **NOT OK, for one reason**: the crunch servo is overloaded, up to 2.24 kg cm against a rating of 1.5, at crunch 15 with both arms 20 back and both elbows 90 back. The load check does not look at the pose rules, and rule 9 now forbids that pose; with the arms spread by 8.1 it is allowed and still needs 2.23 (3888 poses tried). The lead accepted this. No forbidden contact in 3317 poses; 1373 more were left out by the pose rules, no open way of assembly, no strain over 4 % among the declared snaps.
What the independent checkers found and what became of it: `checks/answers.md`.

## How to put it together (big steps; all 280-odd steps in `out/build-order.json`)
1. **Legs and hips** as in the lower body, up to the waist servo.
2. **Bench work:** every servo to its zero angle, then its flange, horn or post. Chest with abdomen, left arm, right arm and head are four separate units (`torso/RESULT.md`, `arm/RESULT.md`, `head/RESULT.md`). Their armour goes on at the bench, except the pieces named below.
3. **Torso down onto the waist flange**, lock ring a quarter turn until it clicks, cover disc. Then the lowest and the middle belly plate.
4. **Arms from outside onto the shoulder flanges**, lock ring and cover disc from below.
5. **Head straight down onto the neck flange**, nod it up 20 degrees, lock ring and cover disc through the front window, front cover of the neck.
6. **Jaw group and round covers** last.

To take it apart, go backwards. No screw, thread, nut or glue anywhere.

## Pose rules in words (26 boxes, `avoid` in `out/kinematics.json`)
Angles in degrees. The software must obey them; nothing in the hardware stops a wrong move.
1. **A hanging arm is not turned in.** With the arm between 20 back and 30 forward and the elbow anywhere from 26 back to 70 bent, arm_twist stays above -2. With a raised leg this holds until the arm is 72 forward.
2. **No bowing with a raised or spread leg while the arms hang.** Crunch below -5 with a leg raised needs the arms more than 65 forward; crunch below -3 with a leg spread by more than 8 needs them more than 45 forward.
3. **No bowing with the arms turned in** while they hang (up to 45 forward).
4. **Waist turned by more than 11, or bowed by more than 11, with a leg raised:** arms more than 50 forward.
5. **Elbow bent backward by more than 18 only with straight, closed legs, none of them backward**, or with the arm more than 60 forward. Behind the back, bent by more than 30: waist within 10, arm not turned out by more than 8 (the hand would meet the stand or the other hand).
6. **Arm forward with the elbow bent by 5 or more:** not turned out by more than 15, unless the arm is raised sideways by more than 74. For a hanging arm with the waist turned by more than 12 the limit is 23.
7. **Arm raised sideways:** from 48 on, no small backward bend of the elbow (-68 to -3) while the arm is less than 50 forward; between 50 and 90 forward, from 58 on, elbow not between -60 and 12, and between 40 and 65 not turned out by more than 15 with the elbow between -30 and 15. This keeps the blade away from back plate and helmet (it was measured with the mouth barrel, which is out now, so it is a little stricter than needed).
8. **Arm back by 12 or more with the elbow bent forward by 35 or more:** the arm spread by more than 5.
9. **Chest leaning back by 5 or more with the elbow bent backward by more than 30**, arm between 20 back and 20 forward: the arm spread by more than 8.
10. **Leg spread by 1 or more: the arm of that side spread by more than 12**, or more than 50 forward.
11. **Leg raised by 10 or more and the waist turned by 4 or more:** the same as rule 10. With the waist straight and the leg not spread the arm may hang.

There are also tables of limits (`least_angle`): the nod depends on the turn of the head (-18 to -14), arm_twist on the elbow (both hands meet in front), the elbow on arm and twist.

**Rules 5, 6, 10, 11 were changed on 24 Dec in the afternoon.** The builder's check had found the hand in the thigh and knee (102 mm3) and the tip of the blade in the thigh (4.7 mm3) in poses the 20 old rules allowed. The two boxes the builder proposed were not enough: a downhill search (`checks/motion/hunt.py`) still found contacts with the leg raised by 4 to 10, and one with the leg and the elbow backward. With the 24 rules 710 searches ended without contact; with the old rules 49 of 126 ended in one. A search is no proof that nothing is left.

**Rules 8 and 9 are new and rule 6 is wider since 24 Dec in the evening.** The builder's own search had found the hand in the thigh in two more corners that the 24 rules allowed: chest bowed, arm back, elbow forward (42 mm3); chest leaning back, elbow backward (39 mm3). `hunt.py` had missed them because it did not start in the whole range of crunch, twist, elbow and shoulder_roll. It does now, for both sides, against both legs, hips, pelvis and abdomen, and with that it found a third one: the tip of the blade in the belt, 0.26 mm3, just over the old border of rule 6. With the 24 rules 132 of 138 searches round the first two corners and 2 of 382 free ones ended in a contact; with the 26 rules none of 870 and none of 2252. `checks/motion/gaps.py` tests in a few seconds that the rules still forbid all of them; run it after every change of the rules. None of the 38 everyday poses changed.

**Rules 2 and 6 were widened on 24 Dec at 21:05**, after the builder had run its own check on the 26 rules:
- Rule 2, arm more than 65 forward instead of 62: the hand still met the knee cap (5.7 mm3, both sides) with leg and chest at their ends and the elbow at -30. That spot is only about half a degree wide; 2252 free searches here had missed it, the builder's found it once in 800. Round it 43 of 194 searches came nearer than 2.5 mm with the old border, none of 308 with the new one.
- Rule 6, 74 instead of 72: at 72 the tip of the blade passed the belt at less than 0.1 mm, too little for a printed part.
- Rule 8 is stricter than needed: it also forbids harmless running poses. **Limiting it to a bowed chest was tried and taken back** (21:05 to 21:16): the builder found the hand in the thigh, 9.6 mm3, with the chest nearly upright and the leg raised by 45. The 579 searches made here in the part set free had all started with the leg nearly straight. Whoever narrows this rule must search with the leg raised too.
- With the final rules of 21:16: 594 searches, no contact; 360 more round the pose of 9.6 mm3, none either.

**Two warnings.**
- **A straight move between two allowed poses can cross a forbidden one.** The software needs a planner or a distance test on the way. It does not exist yet. Until then: arms forward first, then legs and waist, then arms to the end pose.
- The rules are on the safe side: they also forbid harmless poses. Of all random combinations of angles only about 2 % are allowed (before: 6 %), because one wrong arm is enough to forbid the pose. Two of the 38 everyday poses in `checks/motion/named.json` became forbidden by the change of 24 Dec afternoon: walking with the waist turned by 10 and legs spread by 20 with the arms out by only 5. Both are free again with the arms out by 13.

## Hold and move
Long holding of crunch: -25 to 8 with the arms back by 20; -25 to 15 with the arms from -10 to 60; -19 to 15 at 75; -13 to 15 at 90. Others only while moving. All bodies with masses: `loads.json`.

## Files
`out` merged robot; `check.log`, `check.json` last full check; `loads.json`; `score.json`; `plug-ways.log` ways of the big units; `random-poses.log` random poses; `frame-seen.json` frame that shows in motion; `missing.json`; `build/` tools of the integrator. After building one of the repaired pieces again: `a-wall/build.py`, `tools/inside.py`, `whole/build/repairs.py`, `tools/assemble.py`, `tools/merge.py`.

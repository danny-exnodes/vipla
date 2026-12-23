# Concept study ankle-1 (23 Dec 2026, not independently checked)

Direction 1 (reassign and nest) works in the computer model. The complete ankle, with covers, frame and servos, moves through the whole box of pitch +-20 and roll +-10 deg without contact. Before, it blocked at 0.4-2.9 deg. The straight pose stays within 0.1 points per view, but only with the repainting described below.

HOW IT WORKS
- ankle_column and ankle_rear_plate move from the cross to the shin. The column's front wall is removed. It has round holes for the hubs and a sleeve on the shin bone. The bone itself is unchanged.
- The collar (ankle_core, on the shin) gets a new inner apron, 1.2 mm thick, that follows the inner envelope of the moving instep. It covers most of the rods.
- Discs and cross stay as they are. foot_core gets hidden pockets.
- Pure nesting is not enough. The shin hem hits the sloping white instep at about 10-12 deg toe up. So the instep plate floats on two sprung 2 mm pins in the posts of foot_base, and the hem pushes it in.
- Motion law of the instep: 0 up to 9.7 deg toe up, then 0.235 mm per degree, 2.42 mm at 20 deg. Roll hardly matters.
- shin_shell, axes, rods and servos are unchanged. foot_base, a frame part, changes slightly: two posts are shortened, thickened and drilled.

WEAKNESSES
1. The hem slides over visible white paint from 10 to 20 deg toe up, so rub marks are likely. Low-friction pads are needed; they are not modelled.
2. The apron has a ragged open corner at the outer front. Rod and ball stud show there, most clearly at toe down. It does not yet look like designed mechanics.
3. The score needs a dark bead finish on riser, foot_base, cross, rods and studs, plus a dark inside of the instep. With the instep dark but the frame parts left as they are, colour drops 0.18 (front, right leg) and 0.24 (side), over the limit.
4. Almost no reserve beyond the box (figures under numbers).
5. At 20 deg toe up a dark notch opens in the lower rear of the column.
6. The collar has places under 0.8 mm (largest 6 mm3), with small spots under 0.6 mm.
7. The pins sit only 0.9 mm deep in the thin instep and need bosses. The roll pin loses the column that held it. A new post overlaps the foot riser by 0.6 mm3 and must be trimmed.
8. Cut faces are rough (0.25 mm grid) and must be redrawn.

NOTES
- My first box test left out the floating instep by mistake. I corrected it, rebuilt the parts and reran it; all results here are from the corrected test on geo8.
- The pictures were made one step earlier (geo7). geo8 differs only by two small hidden trims.
- DECISIONS.md changed during my work, not by me. New entry 11 says the builder reports that Danny confirmed the targets 100/20/10 deg.

## Numbers
BOX TEST, pitch +-20 with roll +-10, all ankle parts: knee 0: 171 poses, 252 pairs, no contact. Knee -5, 60 and 100: 45 poses each, no contact.
GAPS: one moving pair falls below the wanted 0.3 mm: apron x instep, 0.279 mm in 3 poses. Shin hem x instep stays at 0.31-0.87 mm from 8 to 20 deg toe up.

SINGLE AXIS, gap lost / first contact in deg (before: first contact of the complete leg):
- Toe up 20.3 / 21.8 (0.4)
- Toe down 20.8 / 22.3 (0.7)
- Roll outward 10.4 / 12.2 (2.0)
- Roll inward 10.4 / 12.1 (2.9)

NEXT BLOCKERS IN ORDER
- Toe up: foot_core x instep 21.8, foot_base x instep 22.0, collar x riser 22.1, outer foot disc x instep 22.2, inner foot disc x instep 22.3
- Toe down: collar x instep 22.3, column x foot_core 22.3, column x cross 22.9, column x riser 23.5
- Outward: outer disc x foot_core 12.2, outer disc x instep 12.7, column x foot_core 13.5, collar x instep 13.5
- Inward: inner disc x foot_core 12.1, column x foot_core 13.4, collar x riser 13.7, collar x upper ball stud 14.1

STRAIGHT POSE, change against the start in points (outline / colour): front right leg 0.00 / -0.04; front left leg -0.01 / +0.07; side -0.01 / -0.02; back left 0.00 / -0.05; back right 0.00 / -0.07. Mean outline 96.78 (unchanged), mean colour 91.45 (was 91.47).
Without the dark finish on the visible frame parts, colour: front right -0.18, side -0.24.

MASS: resin -1.9 cm3 = -2.2 g at 1.15 g/cm3 (density assumed); pins +0.41 g; springs and screws about +0.15 g (estimated); net about -1.6 g.
PARTS: 0 new printed parts, 5 printed parts changed, 2 more only moved or refloated (rear plate to the shin; the instep is one of the 5). 7 small metal parts added: 2 pins, 2 springs, 2 stop screws, 1 set screw for the column.
GUIDES: pin 2.0 in hole 2.2, travel 2.42 mm. Engagement in the straight pose 4.5 mm, of which 2.0-2.4 mm is fully enclosed; about 6.9 mm at full travel.

## Not done
- Spring force, friction, wear, jamming of the short pins and the extra load on the ankle servos: not calculated or tested. The knee servo factor was not recalculated; the leg only gets lighter.
- Not modelled: springs, stop screws in the pins, set screw of the column, rub pads on the hem, bosses in the instep, new retention of the roll pin.
- Assembly order with the shin-fixed column: not tested.
- The outer front corner of the apron is not closed cleanly, and all cut faces are rough grid cuts.
- The 0.6 mm3 overlap of foot_base and foot_riser is not trimmed. The apron x instep gap of 0.279 mm is not corrected to 0.30.
- In the runs with a bent knee only pairs with a moving ankle part were judged. The knee covers still block the complete leg and are not part of this study.
- Cables, print tolerance, bending, servo and gear play, and the right leg: not tested.
- The score was compared with a copy of leg-sliding/build/out scored by me, not by scoring the leg-v3 folder itself. Its figures match RESULT.md.
- The kit principle documents 01, 04, 06 and 07 were not opened; the concept comes only from the geometry and the simulator.
- No independent second program has checked the result.
- Intermediate folders and temporary pictures (total 1.4 GB in the scratchpad folder) are still there: a safety check blocked my cleanup command. Only geo8, solids, concept.json, the named pictures and the scripts matter; geo and geo1f are needed for a rebuild.

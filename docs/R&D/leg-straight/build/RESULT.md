# Straight leg with the freed knee and the new ankle drive: result

23 Dec 2026. Computer model of the left leg only: nothing has been printed or loaded. How far it moves: `../motion/RESULT.md`.

## Answer

**The frame and its servos now move through all target angles, and the approved outside is unchanged.** Before, the bare frame blocked at 15° of knee bend and 2–11° at the ankle. Now it is free from 5° past straight to 100° of bend, with 20° toe up and down and 10° of roll each way.

**The complete leg still cannot use this.** The covers touch at 19.4° of knee bend and 0.4–2.9° at the ankle. That is the job of the sliding armour.

The target angles are our assumption, not Danny's figures.

## What changed in the frame

**Knee**
- The link runs steeper and is slimmer: 40.25 mm between its holes (was 38.40), 4.0 mm wide (was 4.4). Lever on the knee block 10 mm (was 9). Servo place unchanged.
- The thigh bone, shin head and knee block were cut back where they met each other or the link.
- The gear teeth reach further round, so they still guide at 100°.
- `knee_skirt` lost 45 mm³ inside its hidden edge.

**Ankle: concept A was chosen.** Two SCS0009 stay in the calf and push two straight rods in front of the ankle. The rod balls on the foot now sit about as high as the pitch axis.

| | Now | Before |
|---|---|---|
| Rods, ball to ball | 85.75 and 62.99 mm | 99.93 and 64.61 mm |
| Crank on both servos | 9.4 mm | 8.65 mm |
| Top clamp | two standard M2 × 6 in solid material | one M2 × 5 and a sunk set screw |

- **Why A:** it reaches the whole target box, changes the look least, enters the one-piece shin shell with the most room and keeps the part list.
- **B rejected:** it had almost no reserve beyond the targets, and one ankle disc was hollowed to 0.3 mm with a visible notch.
- **C rejected (fallback):** more accurate, but it needs a new bone, about 5 g more resin and two different special horns, and it is very tight in the shell.

Knee and ankle axes, 12:12 gears, servo types and the straight pose are unchanged.

## The outside

| View | Outline % | Colour % |
|---|---|---|
| Front, right leg | 98.3 | 94.1 |
| Front, left leg | 94.1 | 89.9 |
| Side | 97.6 | 92.7 |
| Back, left / right | 96.9 / 96.9 | 90.2 / 90.6 |
| **Mean** | **96.8** | **91.5** |

- The means equal those before this work. The largest change in one view is 0.015 points of colour (side).
- An independent comparison from 36 directions found no visible change of outline. Up to 10 mm² per direction shows a different inner part through the slits.
- The largest such spot is 6.6 mm², seen from behind and below: gold shows above the knee where black was. It is outside the concept views.
- Only three covers changed, on hidden faces: `knee_skirt`, `ankle_core`, `ankle_column`.
- Each view gets a small pose correction of its own, and areas behind hand and pelvis are not counted.

## Parts

- 112 watertight solids: 81 cm³ of shell resin, 51 cm³ of frame resin. No overlap in 6216 pairs, except the intended press fit of the roll pin.
- **Bones:** the weakest place of the thigh bone, the knee lugs, is as strong as before or stronger by its cross-section. The weak joint near the top of the shin bone grew from 25 to 72.5 mm². Elsewhere the shin bone is mostly 0–9 % smaller, 13 % at worst.
- **Walls:** by the script's rule 12 of 55 resin parts have places below 0.8 mm, none below 0.6 mm. The rule ignores very small spots, see below.
- **Nearest gaps:** ankle rods to the ankle covers 0.28 mm, lower ankle servo to the calf strip 0.40 mm. All other servo faces are more than 0.5 mm from the covers.
- **Cable:** a 3.2 mm bundle fits past the lower servo in the straight pose. Room: 0.36 mm to the knee skirt, 0.67 mm to the shin shell, at least 3.5 mm to the moving drive.

### Weak spots that remain
1. **`ankle_core` beside the lower rod** is paper-thin: 11.6 mm² under 0.4 mm (2.5 before). Up to 3.7 mm² can be seen from the inner side of the ankle, dark on dark. It carries no drive load. Expect small holes in the print. Thickening it would touch the rod or change the visible face.
2. **Shin head at the inner cup screw:** 8.6 mm² under 0.8 mm, thinnest 0.23 mm (13.4 mm² before).
3. **Ball studs of the foot lever** sit 2.25 mm deep in resin. Not proven for a stalled servo, so limit the current.
4. **Ankle horn:** no source is confirmed for a metal 20-tooth horn with a 3 mm ball at 9.4 mm, nor for the 3 mm POM ball cups. The old design had the same problem.

## Assembly

`out/build-order.json` tests one order for the whole leg on the saved files: **84 of 97 steps are free.** Four of the other 13 are the intended snaps of the rod cups. Nine touch and need sanding or slight flexing: eight by 0.08–0.21 mm³, the ankle collar by 1.0 mm³.

1. **Thigh:** servo, link, black parts, carbon, inner white, gold, outer white shell.
2. **Shin frame on the bench:** both ankle servos. Lower horn with its rod. Pass the upper rod through the yoke **before its foot cup is screwed on**. Fit yoke, upper horn and upper rod as one group, then the top clamp.
3. **Empty shin shell:** first the calf strip from above, then the ankle collar from below, tilting. **The collar is tight** (about 0.25 mm deep). Sand the upper outer rim of the collar until it passes; do not force it. The old leg had the same snag, but the old order did not test it.
4. **Frame into the shell** from the top, on the path in `out/insert-path.json`; smallest gap 0.44 mm. Then set screws, cups and centre post.
5. **Knee block** into the shin fork, slanting: 0.2 mm to the rear per mm. Lower pin, skirt.
6. **Ankle unit** from below. Hold it 4 mm low with the rods 2.25 mm aside, push each cup onto its ball, then lift the unit. Discs, finished shoe, three sole screws.
7. **Lower leg into the thigh**, slanting in the same way; straight in, it clashes. Upper pin, hubs, carriers, discs, kneecap, hip parts, filler dots.

- **Try step 6 on a print first.** The collar blocks a straight push on the cups: a 0.8 mm tool gets in only at 41° (upper) and 64° (lower) from the push direction.
- **Servo exchange:** the knee servo comes out of the finished leg in nine steps. For an ankle servo, the frame must first come out of the shin shell.

## Differences from the concept that remain

Not touched by this work; figures from 22 Dec.

| Place | Size |
|---|---|
| Front view, left leg: thigh shell, hip plate and carbon rim stick out | up to 10.8 mm, 549 mm² (accepted) |
| Side: carbon rim at the hip plate corner too far back / just above it too far forward | up to 2.0 / 2.2 mm |
| Back: outer rear rim of the shin too low | 4–6 mm |
| Side: toe end of the sole too low | up to 2.4 mm |
| Side: lower front of the kneecap | 20 mm² |
| Side: black heel tab shows as a thin strip | about 1 mm |

A full match is impossible, because the concept pictures contradict each other by up to 13 mm at the hip. The hip follows the right leg of the front picture, as Danny decided. Carbon weave, silver mark and metal rings need decals and paint.

## Not tested

- Printed parts, tolerance, sanding, friction, snap force, room for fingers.
- Stress, fatigue, servo stall. Strength was compared by cross-sections only.
- Real cable exits of the servos, and cables while the leg moves.
- The right leg; it is the mirror image.
- The hip: servo place, pelvis, roll and yaw axes are not designed.

## Files changed against 22 Dec

33 of 112 STL files changed, none added, none removed; `manifest.json` changed too.

- **Knee (14):** thigh_bone, knee_block, knee_link, knee_horn, knee_servo, knee_skirt, link_dowel, link_sleeve, screw_link, screw_horn, screw_ear_1 to 4.
- **Both (1):** shin_bone.
- **Ankle (18):** ankle_servo_upper / _lower, ankle_horn_upper / _lower, ankle_rod_upper / _lower, screw_horn_upper / _lower, screw_ear, servo_clamp_top / _mid, screw_clamp_1 / _2, foot_riser, ball_stud_up / _lo, ankle_core, ankle_column.

`out/kinematics.json` holds axes, bodies, rod ends and lengths. Rebuild: `README.md`.

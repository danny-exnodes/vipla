# Hip drive layout

> Early layout study. The built parts are in `out/` and `RESULT.md`; where they differ, those are right. No screws anywhere in the hip: fixings below are updated to pins and keys.

23 Dec 2026. Computer model with simplified yoke and pelvis solids. Nothing printed, moved or loaded. All numbers for building are in `drive.json` (world coordinates, left leg; right leg = mirror x -> -x).

## Choice
**Roll in the pelvis, then pitch in a yoke. Each axis has its own STS3032 beside the axis, driving through one short metal link.** Four hip servos in total. The pitch axis stays at the hip disc; the thigh does not move in the straight pose. Hip yaw is left out: a passive one would need a further bearing in the yoke, where there is no spare height.

| | Pitch | Roll |
|---|---|---|
| Axis | (-57.54, 6.67, 245.80), direction (-0.975, -0.136, 0.174), as assumed | x = -32, z = 262, along y |
| Servo | in the yoke, 14 mm behind and 8 mm below the axis, long end up | in the pelvis, shaft at x = -17, z = 274.5, horn to the rear, long end outward |
| Crank / arm / link | 6 / 8.5 / 15.04 mm | 6 / 9 / 16.62 mm |
| Range | 45 forward, 10 rearward | 20 outward, 5 inward |
| Servo turn | -14.5 to 68.2 deg | -7.3 to 34.4 deg |
| Reduction | 1.42 straight, 2.02 at 45 deg | 1.48 straight, 2.19 at 20 deg |
| Load | 1.74 kg cm at 45 deg | 1.46 kg cm at 20 deg (worst 1.51, at 15 forward) |
| **Rated factor, 6 V** (1.2 wanted) | **1.73** at 45 deg, lowest 1.66 at 40 deg | **2.25** at 20 deg, lowest 2.17 |
| Rated factor, 4.8 V | 1.27 | 1.66 |
| Bearings | two 684ZZ (4x9x4), 18.4 mm apart, in the yoke | two 684ZZ, 18 mm apart, in the yoke |
| Shaft | 4 mm steel, held in the hip plate and in a new inner cheek of `thigh_bone` | 4 mm steel, held in a front and a rear cheek of the pelvis |

Loads are static weight only, without friction or acceleration. Leg 221 g; yoke and its servo are included in the roll load (about 35 g, estimated).

## Comparison

| Option | Fits? | Factor at 6 V | Verdict |
|---|---|---|---|
| 1. Both direct, STS3032 | Pitch fits with the long end to the rear. Roll fits only up to x = -29 | pitch 0.86, roll 1.01 | Too weak |
| **2a. Link beside the axis** | **Yes** | **1.66 / 2.17** | **Chosen** |
| 2b. Gear pair 16:24, module 0.8, same places | By size (centre distance 16.0 of 16.1); not modelled | 1.29 / about 1.5 | Resin teeth: about 15 MPa at the load but 57 MPa at servo stall. More play than the link |
| 3. Pitch servo fixed in the pelvis, rod to the thigh | Only upright near x = -13, z = 250, where the pelvis frame has to run | not calculated | The rod passes 14 mm beside the roll axis, so 20 deg of roll shifts pitch by about 34 deg |
| 4. Direct plus spring | Same places as 1 | reaches 1.2 with 0.49 kg cm of spring at 45 deg (pitch), 0.24 (roll) | Works on paper. The spring loads the servo in the straight pose, and the leg swings forward without power |
| 5. SC-0018 direct (29x13x29.2) | Touches `thigh_inner_black` (up to 7 mm3) | pitch 1.16 at 6 V (2.03 kg cm, scaled from 7.4 V), 1.43 at 7.4 V | Just too weak at 6 V; two servo types |

## Angles
All targets are reached with the frame solids, also combined (pitch -10 to 45 in 5 deg steps with roll -5 to 20). Tested: 14 finished thigh parts and the knee servo (without screws and without the sliding front plate), the new thigh parts, yoke, links, both pelvis halves, waist servo, stand socket.

| Direction | Target | Frame solids: gap first lost at | What limits it |
|---|---|---|---|
| Forward | 45 | 69 (57 with 20 outward), 3 deg steps | `thigh_carbon_front` against front cheek, or roll servo |
| Rearward | 10 | **11** | `thigh_bone` deck and inner cheek against the pitch servo. No reserve |
| Outward | 20 | 40 (30 with 45 forward) | `thigh_carbon_front` against roll servo |
| Inward | 5 | 8 | Pitch servo against the stand socket. The two thighs keep about 3.9 mm |

Smallest working gap is 0.3 mm (links and cheeks, by design).

**Knee limit when both legs bend.** The knee axis is tilted, so a strongly bent shin swings toward the middle. For both legs in the same pose, roll must be at least:

| Hip pitch | Knee 45 | 60 | 75 | 90 |
|---|---|---|---|---|
| 10 rearward | -2 | 1.5 | 6 | 13 |
| 0 | -4 | -1.5 | 2 | 6.5 outward |
| 30 forward | -5 | -5 | -4.5 | -2.5 |
| 45 forward | -5 | -5 | -5 | -4.5 |

One leg bent to 90 deg beside a straight one is free (3 mm or more, hip at 0, roll 0 and -5).

## Pelvis covers the thigh will hit
Estimate against the outer skin of `concept.stl`, one side, 0.6 mm deep. The armour agent must cut these and enter them in `OPEN-FOR-SLIDING.md`; I have not written that file.

| Motion | Belt, z > 262 | Front plate beside the crotch | Upper rear |
|---|---|---|---|
| 15 forward | 0 | 0 | 0 |
| 30 forward | 8 mm2 | 25 | 0 |
| 45 forward | 160 | 55 | 3 |
| 10 rearward | 0 | 0 | 22 |
| 20 outward | 104 | 0 | 68 |
| Everything combined | 354 | 100 | 169 |

The belt is hit by the top of `thigh_carbon_front`, the front plate by `hip_strut`, the rear by `thigh_inner_black`. Below z = 262 the front of `concept.stl` is mostly thigh surface, so that area gives no usable number. Moving the pitch axis 7 mm forward would save about 100 mm2 at 45 deg; not done, because the hip disc would no longer turn about its own centre.

## Play at the sole

| | Pins with 0.05 mm play | Pins reamed to 0.02 mm |
|---|---|---|
| Pitch, total | 1.1 deg = 4.6 mm | 0.6 deg = 2.7 mm |
| Roll, total | 1.0 deg = 4.5 mm | 0.6 deg = 2.7 mm |

This includes 0.5 deg of servo play. Weight takes it up in roll. In pitch the leg balances at about 2.5 deg forward, so the straight leg can be nudged through its play. **Ream the pin holes.**

## For the frame agent
1. **`thigh_bone`:** the hip plate stays (local X -9.7 to -6.7). Add a 4 mm shaft hole, a 2 mm pin hole 8.5 mm below the axis, and the inner cheek (local X -39.5 to -36.5, from the deck up). The four old horn holes are no longer needed. Take about 0.5 mm off the deck edge near (-37.5, -4.5, 220.5) for the servo saddle at 10 deg rearward.
2. **Yoke:** tube 12 mm along the pitch axis, lug 12 mm along the roll axis, web between them, roll arm at y -15.5 to -12.5. Keep the web behind y = 6.4 above z = 250.5. A saddle plate behind the pitch servo ears (local X -23.6 to -21.0) fits, apart from the deck edge above.
3. **Pelvis:** cheeks at y 6.8 to 9.8 and -21.8 to -18.8, bars inward at z 256.5 to 268. The front bar needs a window for the waist servo. The ear plate of the roll servo (y -7.0 to -4.5) must be notched above the yoke lug and leaves only 1.0 mm to the concept skin at its outer end.
4. **Waist:** pivot, axis and servo type unchanged; the servo case is turned 90 deg about its axis (long end to the front). I took the pivot as the outer face of the horn. The abdomen link does not touch the new pelvis solids.
5. **Stand:** 10x10x1 mm square aluminium tube from the rear at x = 0, z = 250, socket 13x13, from y = -29 to 0.
6. **Links:** 2.4 mm metal, 4.4 mm wide. Plain pins, no screws: 1.6 mm hardened steel at the crank, 2 mm steel at the arm, each caught by a neighbouring wall.
7. **Set the angle limits in software and add hard stops.** The model has none.

## Assembly and servo exchange
Checked as straight paths in 3 mm steps, without saddle, bracket and pelvis covers:
- **Yoke into the thigh:** from above, leaning slightly outward (direction 0.2, 0, 1 for removal). No contact. Then shaft and arm pin from outside, under the hip disc.
- **Leg off the pelvis:** disconnect the roll link, pull the roll shaft, take the leg down. No contact.
- **Pitch servo:** leg off, disc off, shaft out, yoke out of the thigh.
- **Roll servo:** comes out upward, so abdomen link and belt must come off first. Front and rear are blocked by the pelvis bars.

## Not done or not tested
- Real yoke and pelvis shapes, their strength.
- Cable paths. Only 3 mm for the plug behind each servo case is reserved (assumed).
- Friction, acceleration, tipping of the stand, heat of a held servo.
- Gear and spring options as solids; the SC-0018 shaft position is assumed.
- Contact between shin or foot and the pelvis.
- Right leg: only as a mirror image.

Reference solids of this layout: `hip-drive/solids`; picture `hip-drive/layout.png`; model code `hip-drive/model.py`, `hip-drive/final.py`.

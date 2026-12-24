# Places that open when a joint moves (for sliding armour later)

24 December 2026, state `snapshots/3-checked`. Nothing here is a fault of fit; the frame simply shows. Measured with `whole/build/shows.py`: visible frame in a pose minus visible frame when the robot stands straight, largest of four views (front left above, front, left side, back). Raw numbers: `whole/frame-seen.json`. **Limits of the measurement:** one joint at a time, only the end angles and a few in between, only these four views, left arm only. The hand is left out, it is meant to be seen. Places are world mm (x right, y front, z up) in the straight pose. Areas are as seen in the picture. The areas were measured before the last cut on the elbow cradle (a few hundredths of a mm), which does not change them noticeably.

| Joint | Angle | Seen from | What shows | Size, mm2 | Place |
|---|---|---|---|---|---|
| crunch | -25 | behind | chest core between the back plates and the spine | 310 | (-2, -2, 350) |
| crunch | -25 | behind | shoulder yokes, left and right | about 200 each | (+-54, -19, 368) |
| crunch | -25 | behind | abdomen core under the edge of the chest | 170 | (-1, 4, 309) |
| crunch | 15 | front left above | abdomen core above the belly plates | 210 | (-6, 19, 317) |
| crunch | 15 | front left above | upper arms under the cap | 52 and 72 | (-71, 1, 349), (62, 4, 355) |
| neck_yaw | 60 | front | right neck cheek | 208 | (18, -2, 427) |
| neck_yaw | 60 | front | neck post | 140 | (10, 3, 409) |
| neck_pitch | -15 | behind | skull under the rear panel | 123 | (2, -1, 431) |
| neck_pitch | 20 | front left above | neck post | 110 | (-10, 5, 410) |
| shoulder_pitch | -20 | behind | yoke | 178 | (-53, -19, 369) |
| shoulder_pitch | -20 | behind | elbow cradle (`a_arm_lower`) | 125 | (-87, -28, 306) |
| shoulder_pitch | 90 | front left above | yoke | 202 | (-53, -4, 365) |
| shoulder_roll | 45 | left side | yoke | 58 | (-72, -11, 364) |
| shoulder_roll | 80 | front left above | `a_arm_lower`, yoke, upper arm | 64, 48, 39 | (-87, -15, 316), (-53, 3, 375), (-69, 4, 350) |
| arm_twist | 45 | left side | `a_arm_lower`, forearm, elbow cheek | 115, 71, 42 | (-89, -15, 316), (-102, -11, 295), (-73, -13, 298) |
| arm_twist | -45 | front | upper arm, `a_arm_lower` | 35, 27 | (-65, 5, 352), (-87, -15, 316) |
| elbow | -90, 35, 70 | | next to nothing except the hand (4 mm2 wrist post at -90) | - | - |
| wrist | -90, 90 | | nothing except the hand | - | - |
| waist_yaw | 30 | left side | right forearm and hip yoke come into view; no gap in the armour | 127, 85 | (98, 1, 267), (-36, -7, 264) |

**Already open when it stands straight** (not in the table): the dark space between neck cover and helmet seen from behind (servo and skull visible), and the frame under the shoulder pad that the design leaves visible.

**Seen by eye:** at shoulder_roll 45 the joint of the two cap halves opens at the rear, about (-66, -30, 360), and its front edge looks ragged. Size not measured.

**Order I would work in** (judgement, not measured): 1. shoulder yoke, it shows in crunch, shoulder_pitch and shoulder_roll; a second skirt under the cap or a cover on the yoke. 2. Chest and abdomen core behind, a sliding plate along the spine. 3. Neck: a collar ring that turns with the head. 4. Abdomen core in front, the top belly plate one step longer. 5. Elbow cradle at arm_twist.

Room for sliding plates was not measured. Moving parts need 0.3 mm between them, and the narrowest places now are at that limit (elbow cradle to outer forearm shell 0.30, swinging cap to yoke 0.32).

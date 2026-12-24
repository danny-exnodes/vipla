# Independent check: motion (24 December 2026, 05:43 to 06:11)

Object: `snapshots/2-armour`. Own code in `checks/motion/` (pose, distance tree, manifold3d volume); logs in `env/cache/upper-body/motion/`. Computer model only.
Test of the test: a 1 mm cube planted on the pelvis is found at waist 6 and 12 and not at 0; a pose outside the rules (elbow 70, twist -45) gives 36 mm3.

**Result: the rules let the hand go through the thigh. The bodies and axes are right.**

## Findings (all poses inside limits and rules, volumes from the full meshes)
| | Pose | Parts | mm3 |
|---|---|---|---|
| 1 serious | standing, legs straight, crunch -25, L shoulder_pitch 20, twist -45, elbow 5.4, wrist -56.2 | a_hand in knee_servo; sum with other thigh parts 2353 | 1013 |
| 1b | same family after downhill search, hip_roll 20, waist 10 | a_hand x knee_servo | 2610 |
| 2 serious | waist 30, crunch 15, hip_pitch -10, knee 90, hip_roll 15, shoulder_pitch 10, twist 28, elbow -81, wrist -90 | a_hand x ankle_servo_lower | 257 |
| 3 medium | waist 13.6, crunch -25, R hip_pitch 45, hip_roll 20, knee 68, shoulder_pitch 51.6, twist -44, elbow -21 | R_a_hand x R_knee_skirt | 149 |
| 4 medium | waist -11, crunch -11, L hip_pitch 45, hip_roll 18, knee 36, shoulder_pitch 36, twist -0.9, elbow -30 | a_hand x carrier_out | 146 |
| 5 medium | neck_yaw 60, neck_pitch 20, L shoulder_pitch -20, shoulder_roll 61.8, elbow -35.6 | a_blade x h_mouth_barrel | 13.4 |
| 6 medium | waist -15.5, R hip_pitch 21, shoulder_pitch -6, twist 18, elbow -90, wrist 54 | R_a_hand x stand tube carried on to y -230 (assumed length) | 185 |

The repository tool gives the same for 1 (1012.89), 2 (257.04) and a relative of 3 (101.51). Finding 1 disappears at crunch -10, or shoulder_pitch 30, or twist -20: box 3 of `avoid` ends at shoulder_pitch 19 and does not know the crunch.

## What was run
- (a) Axes and carried parts right for all joints; waist 30 carries both shoulders, crunch exists once, yaw 60 then nod 20 lands as calculated by hand to 0.001 mm.
- (b) One joint alone, 1 degree steps: only 7 of 14 joints finished, see the end of this page.
- (c) 2400 random poses, half pushed to limits: 7 with contact, all 7 pushed. 65 of 78 downhill searches finished. 8858 more poses of the left arm and leg: 18 with contact. Pairs inside one leg were left out here.
- (d) 6.4 % of the box of all 24 joints is left; one arm 51 %, both arms 26 %, neck 75 %, one leg 52 %, both legs 27 %.
- (e) 40 ways between allowed poses: 38 leave the rules (451 of 840 steps), none touches. Straight lines of angles are not usable without a planner.
- (f) Stand: 180 leg poses (hip -10/0, knee 0/60/90, waist to 30 either way): no contact, nearest 2.29 mm (pitch_servo). 1500 random poses: only finding 6.

## Everyday poses
Allowed and free: arms forward 90; sideways 80; one arm forward 90 and the other sideways 80; elbow -90 hanging and at sideways 80; elbow 70 at forward 0, 45, 90; knee up 45/60 and 45/90 with arms hanging; look left and right 60; look up 20; nod 16; waist 30 both ways; bow 25; sitting; salute.
Forbidden but free of contact: **one arm forward 90 and sideways 80 with a straight elbow** (blade 0.97 mm from t_lower; allowed from elbow 13); elbow -90 with the arm forward; hanging arm twisted in by 10; walking with the leg 25 forward and the waist at -12.
Rightly forbidden: nod 20; look left 60 and down 15; legs spread 20 with hanging arms.
Hand to the mouth: not reachable. Finger tips stay 56.5 mm from the lip with body and head straight (random search, not a proof).
Boxes 0, 5, 6, 7, 8 of `avoid`: 150 poses in each that no other rule forbids, neck, knee and hip_roll at 0, right side at rest: no contact. Box 5 alone forbids 44 % of the whole pose box. They may be larger than needed, but this does not prove it: finding 5 lies just beside box 0 and needs the turned head.

## Proposal for the rules (tried, not sufficient)
Seven extra boxes (`motion/proposal.py`) bring 1309 mostly pushed poses to 3 contacts, but leave only 3.4 % of the box. Better: let the software test the distance hand to leg and blade to head for each pose.

## Pictures against the concept, by eye, most visible first
1. Shoulder pad: steps, a slot and a hollow instead of one smooth dome. One thin smooth outer shell over the swinging part.
2. Sides of the abdomen: open black blocks. Carbon side skins with the two rods in front.
3. Spine and lower back: thin grey ladder that ends above the belt. Wider vertebrae in steel and gold down to the belt.
4. Elbow: bulky black drum and box. Smaller drum, stepped discs, visible rods.
5. Armhole: broad flat navy band. Darker carbon, narrower, one orange wire.
6. Belly plates: soft navy cushions. Crisp edges, carbon pattern, near black.
7. Neck: plain ribbed tube with air behind it. Rods, cables and a carbon nape.
8. Mouth barrel and sternum: barrel too large in the front view, dark gap beside the sternum. Shorter barrel, wider sternum plate.

## Not checked
**One joint alone in 1 degree steps for elbow, shoulder_pitch, arm_twist, wrist, knee, ankle_pitch, ankle_roll** (my code was too slow at touching seats, stopped by the clock), so parts joined by exactly one of these joints were never tested against each other, also not in the random poses; pairs inside one leg in combined poses; right side alone (mirror); wires, play, bending; the real length of the stand; hand to mouth with crunch or head turned.

## One joint alone
Waist 61, neck_yaw 121 poses: no contact. Crunch 41: only servo spline in its horn, 0.026 mm3. neck_pitch 41: contact only at -18 to -20, which the rules forbid. hip_roll 26: hand and thigh from 14, forbidden by the rules. shoulder_roll 82: only servo spline in its horn, 0.025 mm3. hip_pitch 56: only shaft in bearing, 0.054 mm3. Spline and bearing values are taken as rounding of facets.

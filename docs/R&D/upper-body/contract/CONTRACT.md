# Contract for torso, arm and head (gate G0, locked 24 December 2026, 01:03)

**Locked. No axis, servo place, flange or border moves any more.** Bosses, walls and armour are yours. All matrices are in `contract.json`; this page gives what you need to read. A change goes through the contract agent only: `make.py --unlock`, then `gate.py --lock`.

Gate result: 33 checks, 1245 poses with blade: **32 pass, 1 over its limit and accepted (crunch load, below)**. Computer model only, nothing printed.

```python
import json; C = json.load(open("docs/R&D/upper-body/contract/contract.json", encoding="utf8"))
M = C["servos"]["a_elbow_servo"]["matrix"]      # for joints.move(part, M) of common/joints.py; flanges the same: C["flanges"]["shoulder"]["matrix"]
```

World: mm, x to the robot's right, y front, z up. **Build the left side, x < 0**; the right side is the mirror image. Servo frame: origin = tip of the spline, x along the shaft outward, z to the long side of the case, y = open side of the cradle (`at(..., flip=True)` opens the other side).

## Joints

| Joint | Parent > child | Point | Axis | Range | Plus moves | Load, kg cm (rated) |
|---|---|---|---|---|---|---|
| waist_yaw | pelvis > abdomen | 0, 7.58, 289.5 | 0, 0, 1 | -30..30 | left shoulder back | 0 (1.5) |
| crunch | abdomen > chest | 0, 7.58, 323.5 | 1, 0, 0 | -25..15 | chest back | **2.56 (1.5)** |
| neck_yaw | chest > neck | 0, 0, 404.5 | 0, 0, 1 | -60..60 | face to the left | 0 (0.75) |
| neck_pitch | neck > head | 0, 0, 436 | 1, 0, 0 | -20..20 | face up | 0.06 (0.75) |
| shoulder_pitch | chest > shoulder | -43.7, -8.3, 374.4 | 1, 0, 0 | -20..90 | arm forward | 0.95 (1.5) |
| shoulder_roll | shoulder > upper_arm | -66, 0, 369.5 | 0, 1, 0 | 0..90 | arm outward | 0.89 (1.5) |
| arm_twist (passive, clicks) | upper_arm > arm_lower | -69.3, -17.1, 345 | 0.31906, 0.15228, 0.93542 | -45..45 | elbow front outward | none |
| elbow | arm_lower > forearm | -82.5, -23.4, 306.3 | 0.94849, 0.1044, -0.2991 | -90..70 | hand forward and up | 0.32 (0.75) |
| wrist | forearm > hand | -104.6, 8, 233 | -0.31028, 0.43547, -0.84504 | -90..90 | about the shaft to the hand | 0.01 (0.75) |

If armour must cost angle at the elbow, keep the plus side. Up to 10 % less than the range is allowed; write it down.

## Servos

"Skin" = distance to the outer surface now / needed. "Front" and "behind" = free length along the shaft in front of the spline (radius 8) and behind the case (radius 3.6), with 1.15 mm left for the shell.

| Part | Type, body | Tip of the spline | Lies | Skin | Front / behind | Cradle |
|---|---|---|---|---|---|---|
| t_crunch_servo | STS3032, abdomen | 14.5, 7.58, 323.5 | shaft to +x, long side down | 15.33 / 1.95 | 24.7 / 23.2 | fits |
| t_shoulder_pitch_servo (2) | STS3032, chest | -41.7, -8.3, 374.4 | shaft to -x, long side back | 8.74 / 1.95 | free | fits; 1.65 to the neck cradle |
| t_neck_yaw_servo | SCS0009, chest | 0, 0, 404.5 | shaft up, long side back | 4.75 / 1.15 | free | fits; 1.65 to the shoulder cradles |
| h_neck_pitch_servo | SCS0009, **head** | -12.7, 0, 436 | shaft to -x, long side front and up | 3.73 / 2.2 | 5.4 / 5.5 | 2.27 to the skin |
| a_shoulder_roll_servo | STS3032, shoulder | -66, 2.1, 369.5 | shaft forward, long side up, leaning 30.9 deg to the body | 2.75 / 2.2 | 7.9 / 5.0 | touches the skin: open the wall there |
| a_elbow_servo | SCS0009, arm_lower | -99.19, -25.24, 311.56 | shaft **outward**, long side up | 1.69 / 1.15 | **0.0 / 1.2** | 42 mm3 outside the skin: open the wall there |
| a_wrist_servo | SCS0009, **ears cut off flush**, forearm | -93.12, -8.11, 264.27 | shaft to the hand | 3.93 / 1.15 | 15.3 / 24.9 | 0.00 to the skin: open the wall there |

Between the two shoulder pitch servos 19.6 mm stay free for spine and wires. Servos above the pelvis: 11, with the waist servo 12, whole robot 22. The brief says 13 above the waist; its own list adds up to 12.

## Module joints (common/joints.py)

| | waist | shoulder | neck |
|---|---|---|---|
| Set | `flange("STS3032","horn")` | `flange("STS3032","horn")` | `flange("SCS0009","spline")` |
| Servo side / module side | torso (on the pelvis horn) / torso | torso / arm | torso / head |
| Contact point | 0, 7.58, 290.9 | -44.3, -8.3, 374.4 | 0, 0, 404.5 |
| End of the cover disc | z 295.3 | x -48.7 | z 408.9 |
| Diameter: front ring / flange / in the module | 26.74 / 24.04 / 22.14 | same | 25.74 / 23.04 / 21.14 |
| 3 mm pin at the contact | 0, 16.48, 290.9 | -44.3, -17.2, 374.4 | 0, -8.4, 404.5 |
| 2 mm pin at the contact | 0, -0.82, 290.9 | -44.3, 0.1, 374.4 | 0, 7.9, 404.5 |
| Pins deep in flange / module | 1.35 / 2.5 | 1.35 / 2.5 | 2.0 / 2.5 |
| Plug in, last 3.25 mm straight | torso down | arm along +x | head down |
| Free over the cover disc, radius 6.6 (ring and disc need 2.15) | 6.4 | 3.5 to the roll servo, 2.2 to its cradle | 17 |

Pin holes 3.04 and 2.04; the pins sit in the module. **Faces:** inside the flange radius the module touches the flange at the contact point; outside it stand back:
- arm: x -44.40 for r > 12.0 (the front ring of the chest ends at x -44.05)
- neck: z 404.80 for r > 11.5
- abdomen: z 290.95 for r > 12.0, with a pocket of r 13.7 below for the waist ring

## Borders, 0.3 mm

- **Chest / arm:** surface of revolution about the pitch axis. Chest ends at |x| 44.0 inside r 34 and at |x| 49.0 outside; arm starts at 44.3 and 49.3. The arm below z 352 gives up 3.85 cm3 on its inner side so that it can twist.
- **Chest / head:** neck column r 13 or less, above z 404.5; collar inner radius 18.3, top z 419.5. Jaw and helmet turn and nod: the chest is already cut for that in `territory-torso.stl`, the helmet is hollow around the neck.
- **Torso / pelvis:** torso from z 289.8 up.
- Stay inside `territory-torso.stl`, `territory-arm.stl`, `territory-head.stl` (two bodies: neck, helmet) wherever you face a neighbour. Away from neighbours the pictures decide.
- Inside your own module the bodies still overlap when they move; cut them yourself (hidden places, `OPEN-FOR-SLIDING.md`): crunch up to 15.8 cm3, elbow 7.6, roll 3.0, wrist 0.1.
- Clearances: moving shell over a servo 1.95, fixed shell 1.15, shell with overlay 2.2, with cradle wall 2.8, walls 0.6 at least.

## Poses that are not allowed (copy `least_angle` from contract.json into kinematics.json)

| Rule | Numbers |
|---|---|
| Arm outward for forward angle | **0 at every angle from -20 to 90** |
| Arm outward when the leg is spread | hip_roll above 10: shoulder_roll at least 5 (hand meets thigh; 344 mm3 at 20 without it) |
| Nod limited by yaw | lowest neck_pitch -20 up to yaw 30, -15 to yaw 45, -10 to yaw 60; upward 20 everywhere |
| Blade tip against back plate (`avoid`), pitch / roll / elbow | -20..50 / 75..90 / -40..-3; 50..90 / 65..90 / -45..8; 50..90 / 40..65 / -30..-3 with twist 15..45 |

The checker does not know `avoid` yet. Until it does, use the row in `checker_stopgap`: roll 40 and more needs elbow at least 9. It avoids all three boxes, but also forbids the straight arm raised sideways.

**Crunch, accepted over its rated load.** Worst 2.56 kg cm = 171 % of rated, 57 % of stall. Angles that may be held (elbows 0 to 70):

| Arms forward | -20 | -10 | 0 | 10 | 20 | 30 | 45 | 60 | 75 | 90 |
|---|---|---|---|---|---|---|---|---|---|---|
| Crunch from | -25 | -25 | -25 | -25 | -25 | -25 | -25 | -19 | -11 | -6 |
| Crunch to | -1 | 12 | 10 | 9 | 8 | 7 | 6 | 6 | 6 | 7 |

Elsewhere only pass through. The checker will report this servo; that is known. Every gram saved in head and arms helps.

## Per builder

**Torso** (`torso/out`, prefix `t_`, bodies abdomen, chest)
- Nothing holds the horn in the pelvis. Make **`t_waist_ring`** (body pelvis): front ring r 13.37, z 283.95 to 290.65, with a lip over the flange. Two legs at |x| 7.4 to 8.4, y 4 to 14, hooks out to |x| 9.2 at z 276.9 to 277.85, under the ledge of pelvis_frame at z 278.0. Bend 0.5 mm, about 2.1 % strain. Tried with a simple solid: it goes in and catches. Sections: `waist-sections.png`.
- The pelvis part `waist_horn` is the horn; do not add the horn of the set. Its four wires cross it by 16.1 mm3: put that pair in `press_fits`.
- The waist lock must be reached between z 295.3 and 301.7, below the crunch servo.
- Wire channels d 4.5: belly (0,-14,293) (0,-14,312) (0,-18,320); spine (0,-20,327) (0,-33,350) (0,-33,385) (0,-27,397); to each arm (0,-33,358) (-22,-34,356) (-41,-25,356).
- Visible frame: drum behind the shoulder border, open spine, side rods and dark core of the abdomen, collar inside.

**Arm** (`arm/out`, prefix `a_`, bodies shoulder, upper_arm, arm_lower, forearm, hand)
- Pad and yoke above z 352, everything below turns with roll.
- Horn plate and rear bearing of the elbow stand 2 to 3 mm out of the soft solid. They are the round discs of the pictures and stay visible.
- `ref/outer.stl` is not quite symmetric: its right pad reaches 0.9 mm and its right upper arm 1.2 mm further out than the left. The near arm in the picture "full" is the right one, so check the left arm against the pictures, not against outer.stl alone.
- Wire channels d 4.5: yoke (-46.8,-23,357) (-56,-26,354.5) (-68,-20,351); upper arm (-69,-17,348) (-72,-30,338) (-78,-36,325); forearm (-91,-31,291) (-94,-27,282).
- Visible frame: yoke rim, cylinders and wires below the pad, elbow discs, wrist, finger joints.

**Head** (`head/out`, prefix `h_`, bodies neck, head)
- The pitch servo sits in the head and turns with it; the neck carries its horn at |x| 12.7.
- Wire channel d 4.5: (0,-9.5,412) (0,-9.5,424), 0.85 mm beside the neck flange.
- Visible frame: neck column, visor recess, ear discs over the pitch axis.

All: 40 mm wire loop at each joint; 3-pin plug, 1.25 mm pitch, type not chosen. Part names carry the prefix, joints and bodies do not. No screws, threads, nuts or glue.

## The three open points, decided

1. **Elbow: direct drive.** 1.69 mm to the skin (needs 1.15), 42 % of rated load. The gear pair (servo 16.7 mm higher in the upper arm) stays the fallback if horn plate or bearing cannot be built.
2. **Wrist: tilted axis**, 5.9 deg off the forearm line, 3.93 mm to the skin (needs 1.15). Price: the plastic ears of this servo are cut off; with ears 0.9 mm are left, too little. Fallback: shaft parallel to the forearm, 4 to 5 mm beside it.
3. **Armpit: |x| 49, not 48 or deeper.** Outward roll is already 0 everywhere, so a deeper cut gains nothing and shows more. Chest and inner upper arm seen more than 1 mm deeper or gone, mm2:

| Chest ends at | full (of 27102) | side2 (of 16712) | back (of 28563) |
|---|---|---|---|
| **49** | **237** | **53** | **220** |
| 48 | 289 | 57 | 251 |
| 46 | 425 | 130 | 332 |
| 44 | 543 | 258 | 423 |

## Not checked

Wires while joints move; strength of any part; blade against its own forearm and cuff; hand against spread legs with the waist turned. Masses are estimates (chest 151 g, head 54, abdomen 82, neck 9, one arm 159), so loads must be recalculated on real parts. The teeth of both splines are assumed. The disc position of the elbow is uncertain in one picture (up to about 40 px).

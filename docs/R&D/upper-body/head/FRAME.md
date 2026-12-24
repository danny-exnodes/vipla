# Head frame: what the armour builder needs

State 24 December 2026, 01:30. Checker: **0 problems** (`--full`, 52 poses, 2 forbidden ones left out). Computer model only, nothing printed. Build: `"$VIPLA_PY" head/build/frame.py --measure`. Picture: `frame.png`.

**Parts.** Body `neck`: `h_neck_post` (base, left cheek, right stub), `h_neck_cheek` (right cheek), flange, ring, disc and two pins of the pitch joint, ring, disc and two pins of the neck joint. Body `head`: `h_skull`, `h_neck_pitch_servo`, `h_pitch_key`. Mass: neck 9.5 g, head 24.4 g with servo. `h_stub_*` are stand-ins for the torso; merge.py drops them.

## Where the armour hangs: `out/bosses.json` (29 points, holes are already in the frame)

`point` = centre of the hole on the face, `out` = away from the frame. Peg = `joints.split_pegs`: d 2.6 x 5 (helmet) or d 2.0 x 4 (all others), straight on a flat face.

| Armour part | Points | Position (left side; x mirrored on the right) | Room to the outer skin |
|---|---|---|---|
| Helmet halves | `helmet_*_rear, _front, _chin` | (-15, -7, 450), (-15, 26, 450), (-11.5, 31.8, 430.7), out along x | 6.3, 5.1, 4.0 |
| Gold crown strip | `crown_rear, crown_front` | (0, 2, 463.3), (0, 21, 462.8), out upwards | 3.2 |
| Rear carbon panel | `rear_panel_left, _right, _low` | (-7, -12.6, 450), (0, -15.1, 440.6), out to the rear | 2.8 to 3.3 |
| Visor | `visor_*` | (-4.2, 38.4, 430.3), out to the front | 3.8 |
| Jaw | `jaw_*` | (-7.8, 32.2, 424), out downwards | long distance piece needed |
| Mouth barrel | `mouth_barrel_*` | (-1.9, 35, 424), out downwards, through the jaw | long distance piece needed |
| Ear disc left | `ear_left_low, _high` | on `h_neck_post`, 8.4 from the pitch axis, x -17.1 | 6.4, 3.5 |
| Ear disc right | `ear_right_centre, _index` | on `h_neck_cheek`, x 20.45; index hole only 2.6 deep, plain stub 2.0 x 2.3 without catch | 3.6, 1.8 |
| Ear barrel | `ear_barrel_left_front, _rear` | (-14.6, 3, 455), (-14.6, -5, 456.3); the same on the right is spare | 6.0, 6.9 |
| Neck sleeve or rods | `neck_*_front, _rear` | on `h_neck_post`, (-8.6, +-7.5, 413.2), out along y | free |

- The ear discs sit on the **neck** and stand still while the helmet nods. They are round about the pitch axis, so nobody sees it. If they shall hang on the helmet instead, leave 0.3 mm to x -17.1 and 20.45.
- The left ear disc must leave the lock free or be taken off first (lock ring and cover disc, radius 6.2).
- More pegs may go into: the arch (5 wide, 4.2 deep, x +-2.5), the chin bar (z 424 to 433.6, y 29 to 38), the thick ends of the cross tubes. **Not** into: cradle walls (0.6 to 1.8), side bars (d 3.6), the fin (2.6), the neck base (pins and lock inside).

## Room
- Everything of the skull lies inside `ref/outer.stl`. Free for ribs: beside the arch above z 455, between arch and side bars, in front of the servo (|x| up to 8, y 24 to 33.5, z 434.5 to 444).
- Subtract **`build/keepout-neck.stl`** from every armour part of the head: neck fork over the whole nod, 0.3 mm larger. It breaks through the soft outside at the rear edge of the helmet (z 416 to 432, y -16 to -2) and behind the right ear disc (up to about 1.5 mm). So the helmet needs a round opening of radius 10.9 behind each ear disc, at least on the right, and stays open at the rear below z 424.
- Wire channel, rear, (0, -9.5, 410 to 424), d 4.5: free. The servo wire leaves at the right end of the case; between case and right cheek there are 2 mm.

## What must stay reachable
1. **Neck lock:** ring and cover disc go in through the front window of the neck (13 wide), with the head nodded up 20 degrees, 3.6 mm above their seat. Checked against the solid helmet of the contract: free, but only 0.8 mm under the chin. Jaw and mouth barrel must stay above that, or go on last. Neck sleeve: front part last. Tools: a thin bent hook for the quarter turn, a needle for the disc.
2. **Pitch lock:** from the left, along x, radius 6.2. **Right cheek:** comes off to the right.
3. **Pitch servo:** goes in from below and in front, along (0, 0.44, -0.90); the key from the right. Only possible while the neck is off.

## Order
Skull on the bench; servo with flange; key; neck post from the left; ring; disc; right cheek; armour; head down onto the neck flange; ring; disc.

## Hidden cuts and choices
- The cradle opens **downwards to the front** (`flip=True`), so the skull above is one piece. Servo place and axis are as in the contract.
- **Differs from the contract:** the neck is wider than radius 13 above z 419.5 (up to x -17.1 and 20.45): the fork has to pass the servo. Below that it keeps radius 13.
- The bearing on the right is a resin trunnion d 8 x 1.8 in a ring of the skull (0.1 mm play), not `rear_pivot`: that one is 10 mm long, only 5.5 are free.
- No armour is cut yet, no `OPEN-FOR-SLIDING.md` needed.

## Numbers
Nod -20 to 20 in 5 degree steps: skull to neck post at least 0.30, servo 1.27, key 1.5, skull to collar 13.3 mm; the bearing 0.1. Walls (12,000 sample points per part): skull and post at least 0.60, thin places are the library cradle, key and lock; the halves of the split pegs of the right cheek 0.36 at their edge. Largest strain 1.25 %. Pitch servo 0.022 of 0.75 kg cm without armour.

**Not checked:** strength, wires while moving, turning the lock with a real tool, armour. The right cheek is held along x by the catch of two split pegs only (0.07 mm); the ear disc does not add to it.

# Complete left leg, moving: result

23 Dec 2026. Computer model only: nothing has been printed, moved or loaded.

## Answer
**The complete leg with all covers reaches the allowed minimum in every direction, also together:** knee bend 90°, toe up and down 18°, roll 9° each way. No contact and no lost gap in our simulation or in a separate program with its own kinematics.

**One approved limit is missed:** the side view of the straight pose loses 0.33 points of outline (0.3 allowed). The far side view, which is not in the mean, loses 0.22 (0.1 allowed). Both front views are at their limit of 0.1. The back views lose 1.2–1.3 points of colour, which is allowed.

## Angles of the complete leg

| Direction | Before (`leg-v3`), first contact | Now, usable | Now, first contact | Target | Allowed minimum |
|---|---|---|---|---|---|
| Knee bend | 19.4° | **90°** | 91.3° | 100° | 90° |
| Knee past straight | 0.7° | **3°** | 6.9° | 3–5° | none |
| Toe up | 0.4° | **18°** | 19.4° | 20° | 18° |
| Toe down | 0.7° | **18°** | 19.3° | 20° | 18° |
| Roll outward | 2.0° | **9°** | 11.2° | 10° | 9° |
| Roll inward | 2.9° | **9°** | 11.1° | 10° | 9° |

## How it moves
- **Rear of the knee:** no sliding part. The white rims are cut back in a smooth curve; the black arch is cut open and split into two halves, each glued into its white shell.
- **Front of the knee:** the only sliding part is `front_plate`. It runs on two steel rods (1.5 mm); a bent steel wire (1.0 mm) from the knee block pulls it 11.9 mm down at 90° and pushes it back. No spring, no extra servo.
- **Ankle:** no sliding part. The front hem of the shin is thinner inside, the upper instep is sunk by up to 1.45 mm, and collar, column and foot core are cut free.

## What blocks next
- **Knee bend:** calf shell against both white thigh shells (91.3°, 91.5°), then the two arch halves (93°), then the upper ankle servo against the inner thigh shell (97°).
- **Past straight:** `knee_skirt` × `shin_shell`.
- **Toe up:** collar × instep and column × collar (19.4°), then instep × hem and column × shin bone (19.9°).
- **Toe down:** column × lower rod and collar (19.3°).
- **Roll:** ankle discs × foot core (11.2° and 11.1°).

## Where the frame shows
All 17 places are in [OPEN-FOR-SLIDING.md](OPEN-FOR-SLIDING.md), ordered by how much a viewer notices them. The main ones:
1. **Rear of the knee:** 375–390 mm² of the arch area is open in the straight back view.
2. **Above the kneecap when bent:** nothing at 0°, about 70 mm² of the knee block at 30°, 205 mm² at 90°.
3. **Rear rim of the thigh:** 80 mm² of white is missing in the back view.
4. **Front of the ankle:** column, rods and foot frame show, dark on dark, most at toe down.

The approved look needs a **dark bead finish** (paint) on the ankle frame parts named in `build/RESULT.md`.

## Servo
Leg 221 g. **Knee factor 1.30 at 6 V** (1.2 wanted), but 0.99 at 4.8 V: run it at 6 V. Ankle 9.1 at 6 V. Static weight only, without friction.

## Assembly
101 steps, 90 clear; the other 11 are small snags already in `leg-v3`, largest 0.21 mm³. New order at the knee:
1. Front plate and its rods first; slide the plate 12 mm down while the front carbon goes on.
2. Lower leg, then the wire. Bend the knee to 90°, bring the collar in from the inner side and glue it on the wire.
3. Only then the outer white shell.

## Software limits
| Joint | Limit |
|---|---|
| Knee | −3° to +90° |
| Ankle pitch | −18° to +18° |
| Ankle roll | −9° to +9° |

**There are no hard stops and almost no reserve:** the first gap is lost at 90.2° (knee), 18.3° (toe) and 9.1° (roll). Set the limits in the software before the first powered move. Hip limits are unknown: there is no pelvis.

## Not tested
- Anything printed: tolerance, friction, strength, bending, rubbing of the hem on the instep (0.3 mm apart).
- Binding of the front plate: possible if its rods run dry or rough. Test this first.
- Cables, gear and servo play, removing the servos for service, the right leg.
- Past straight (−3°) with the ankle turned was tested only on the edge of the ankle box (17 poses, clean).
- Thin spots under 0.6 mm remain, most in `knee_drum_out` (see `build/RESULT.md`).

## STL files against `leg-v3`
- **Added (7):** `arch_side_in`, `arch_side_out`, `front_plate`, `slide_rod_1`, `slide_rod_2`, `slide_wire`, `wire_stop`.
- **Removed (3):** `knee_arch` (now the two arch halves), `knee_cap_slot` (now `front_plate`), `ankle_rear_plate` (now part of `ankle_column`).
- **Changed shape (17):** `ankle_column`, `ankle_core`, `cup_liner_inn`, `cup_liner_out`, `foot_core`, `instep_plate`, `knee_barrel`, `knee_barrel_gap`, `knee_block`, `knee_drum_out`, `knee_post_frame`, `knee_skirt`, `shin_bone`, `shin_shell`, `thigh_bone`, `thigh_shell_inner`, `thigh_shell_outer`.
- The other 92 are the same part: 54 files are identical; 38 differ only by re-meshing or trims under 0.5 mm³. Print from one folder only: `build/out/stl`.

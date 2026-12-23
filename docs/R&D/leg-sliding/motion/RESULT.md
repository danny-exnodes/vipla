# How far the complete leg moves

23 Dec 2026. Left leg with all covers, geometry `../build/out`. Computer model only: nothing has been printed, moved or loaded.

**The complete leg reaches 90° of knee bend, toe up and down 18° and roll 9° each way, together.** No contact, all gaps kept (0.3 mm, or the designed gap where that is smaller).

![Poses](poses.png)

| Joint alone | Software limit | Gap kept to | Pair that loses its gap first | First contact | Pair that touches first |
|---|---|---|---|---|---|
| Knee, bend | 90° | 90.2° | `knee_disc_in` × `thigh_shell_inner` | 91.3° | `shin_shell` × `thigh_shell_inner` |
| Knee, past straight | 3° | 4.3° | `knee_skirt` × `shin_shell` | 6.9° | `knee_skirt` × `shin_shell` |
| Toe up | 18° | 18.3° | `ankle_column` × `shin_bone` | 19.4° | `ankle_core` × `instep_plate` |
| Toe down | 18° | 18.3° | `ankle_column` × `ankle_core` | 19.3° | `ankle_column` × `ankle_rod_lower` |
| Roll outward | 9° | 9.1° | `ankle_disc_out` × `instep_plate` | 11.2° | `ankle_disc_out` × `foot_core` |
| Roll inward | 9° | 9.2° | `ankle_column` × `ankle_rod_upper` | 11.1° | `ankle_disc_in` × `foot_core` |

**There is almost no reserve behind these limits, and there are no hard stops.** The software must keep them.

## Tests
- Knee alone, −3° to 90° in 1° steps, 4306 pairs: clean (`knee-sweep.json`).
- Ankle box 18° × 9° at knee 0, 45 and 90°, 193 poses each, corners included; 15 coarse poses each at knee 15, 30, 60 and 75°: clean (`complete.json`).
- `sim.py selftest`: 12 of 12.
- **Separate program, own kinematics, same solids:** knee −2° to 90° in 2° steps, and the corners and edges of the ankle box at knee −3, 0, 30, 45, 60 and 90°, all moving pairs: clean. Finer ankle grids (261 poses) with ankle pairs only: clean. First contacts agree with the table within 0.25°.
- Hip: provisional. There is no pelvis, only a box for the assumed servo.

## Servo load
Leg 221 g. Static weight only: no friction, cables or acceleration.

| Servo | Largest load | Factor at 6 V | Factor at 4.8 V |
|---|---|---|---|
| Knee, worst attitude (54°) | 1.16 kg cm | **1.30** | **0.99** |
| Knee, robot upright (78°) | 1.07 kg cm | 1.40 | 1.07 |
| Ankle, worst attitude in the box | 0.083 kg cm | 9.1 | 7.9 |

Run the knee at 6 V.

## Not tested
Past straight with the ankle turned (only 17 poses on the edge of the ankle box at −3°, clean), print tolerance, bending, gear and servo play, friction of the front plate, cables, strength, the right leg.

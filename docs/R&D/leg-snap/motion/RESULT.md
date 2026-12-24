# How far the plug-and-snap leg moves

23 Dec 2026. Left leg with all covers, geometry `../build/out`. Computer model only.

**Same angles as `leg-sliding`: knee −3° to 90°, toe up and down 18°, roll 9° each way, together. No contact, all gaps kept** (0.3 mm, or the designed gap where that is smaller).

![Poses](poses.png)

| Joint alone | Software limit | First contact |
|---|---|---|
| Knee, bend | 90° | 91.3° |
| Knee, past straight | 3° | 6.9° |
| Toe up / down | 18° | 19.4° / 19.3° |
| Roll outward / inward | 9° | 11.2° / 11.1° |

There are no hard stops and almost no reserve: the software must keep the limits.

## Tests
- Knee alone, −3° to 90° in 1° steps, 2845 moving pairs: clean (`knee-sweep.json`).
- Ankle box 18° × 9° at knee 0, 15, 30, 45, 60, 75 and 90°, 639 poses, all pairs: clean (`complete.json`).
- `sim.py selftest`: 12 of 12. One test runs only to ±15° roll: at 20° the upper foot cup touches the shank of its ball pin, far outside the allowed 9°.
- An independent check with its own kinematics (before the last repair of the pegs) agrees: clean inside the limits, first contacts within the steps it used.
- Knee sweep and first contacts were run on the final solids. The 639 ankle poses ran just before the last change, which only widened the slits of the six arch pegs (material removed). `poses.png` is older, from before the repair of the pegs.

## Servo load
Leg 213.7 g. Static weight only: no friction, cables or acceleration.

| Servo | Factor at 6 V | Factor at 4.8 V |
|---|---|---|
| Knee, worst attitude | **1.37** | 1.05 |
| Ankle, worst attitude in the box | 9.3 | 8.0 |

Run the knee at 6 V.

## Not tested
Print tolerance, bending, wear, gear, horn and servo play, friction of the front plate, cables, the right leg.

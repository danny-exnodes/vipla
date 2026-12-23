# Knee of the complete leg: 90° reached

23 Dec 2026. Computer model only, nothing printed. Numbers are for the leg merged with the moving ankle; knee and ankle together: `motion/RESULT.md`.

| Check | Result |
|---|---|
| Knee −3° to 90°, 1° steps, 4306 pairs | no contact, no gap below the wanted one (0.3 mm, or the designed gap where that is smaller) |
| First contact beyond 90° | 91.3° calf shell × inner thigh shell. **Set the servo limit to 90°** |
| Past straight | first contact about −6.9° |
| Knee servo at 6 V, worst attitude | factor **1.30** (1.16 of 1.5 kg cm). Friction of the front plate is not included |
| Solids | 116, all watertight; no static overlap above 0.04 mm³ except the known press fit of the roll pin |
| `sim.py selftest` | 12 of 12 |
| `build_order.py` | 101 steps, 90 below the limit of 0.05 mm³, 11 snags (`leg-v3`: 97 steps, 84, 13) |

Score of the merged leg against `leg-v3`, points (outline / colour):

| View | Change | Allowed |
|---|---|---|
| Front three-quarter, right | −0.04 / −0.10 | 0.1 |
| Front three-quarter, left | −0.10 / 0.00 | 0.1 |
| Side | **−0.33 / −0.31** | 0.3, missed by 0.03 |
| Back, left / right | −0.02 / −1.32 and −0.02 / −1.24 | free, stated here |

## What changed
- **Rear:** the sprung shutter and its rods are gone. Both white shells are cut back in one smooth curve. The rest of the black arch is split at the white seam; each half is glued into its shell and comes off with it.
- **Front:** `front_plate` stays. It slides on two steel rods 1.5 mm, pressed into its lugs, and a bent steel wire 1.0 mm from the knee block pulls it about 12 mm down at 90°. `wire_stop`, a glued collar, keeps the wire in its eyes.
- **Dropped:** ribbed drum on the shin and lip on the skirt. They only hid the inside.
- All cuts are listed in [OPEN-FOR-SLIDING.md](OPEN-FOR-SLIDING.md).

## Changed build order
1. Front plate and its rods go on the thigh first. Slide the plate 12 mm down while the front carbon goes on.
2. The outer white shell goes on **after** the lower leg and the wire.
3. Bend the knee to 90° and bring the collar in from the inner side through the open hub, 0.5 mm high until the last 13 mm. Glue it on the wire. No snag.

## Weak points
- `front_plate`: apron now 0.95 mm; its thin wings are cut off. 0.4 % of the surface is still under 0.6 mm, at the rim of the tray.
- The front plate and its rods can be seen from the back through the cut rear opening.
- Not tested: cables, friction, print tolerances, strength of wire and glue.

## Run
`build/assemble.py` → `build/kinematics.py` → `motion/knee_sweep.py motion/knee-sweep.json`. Knee code: `build/knee_slide.py`; angle of the rear cut = `WHITE`. Picture: `motion/knee-0-90.png`.

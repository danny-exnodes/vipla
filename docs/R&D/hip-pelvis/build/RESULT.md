# Complete moving leg: result of the build

23 Dec 2026. Left leg, computer model only. Movement: `../motion/RESULT.md`. Cuts: `../OPEN-FOR-SLIDING.md`. Details: `../knee.md`, `../ankle.md`.

116 solids, all watertight, one body each (also counted with trimesh split). No overlap above 0.04 mm³ in 6670 pairs, except the press fit of the roll pin.

## Straight pose against `leg-v3`, points

| View | Outline | Colour | Allowed |
|---|---|---|---|
| Front, right leg | −0.04 | −0.10 | 0.1 |
| Front, left leg | −0.10 | 0.00 | 0.1 |
| **Side** | **−0.33** | −0.30 to −0.31 | 0.3, **missed by 0.03 (outline)** |
| Far side (not in the mean) | **−0.22** | +0.05 | 0.1, **missed** |
| Back, left / right | −0.02 / −0.01 | −1.33 / −1.24 | free |

Two separate runs of the scorer; they differ by at most 0.01. Both front views have no reserve left (−0.100 and −0.101 before rounding).

The scores need a **dark bead finish** (paint) on `foot_riser`, `ankle_cross`, `foot_base`, both ankle rods and both ball studs.

## Changed in the merge
- **`instep_plate`:** the ankle study cut its upper end on a grid, which left a ragged rim and a crease in the front view. Now the original surface is moved inward smoothly, at most 1.45 mm. This is clean, but costs the 0.03 points in the side view.
- **`front_plate`:** apron 0.95 mm thick everywhere; its paper-thin wings and ribs are gone; rods 0.4 mm further back. Surface with walls under 0.5 mm: 0.2 % (was 7.6 %, same measurement).
- **Mesh slivers:** `assemble.py` now removes closed surfaces without volume. They were in `arch_side_in`, `arch_side_out`, `knee_skirt` and `ankle_core`.
- **Rear cut of the thigh** cleared to 90.5° instead of 91°.

## Assembly
90 of 101 steps are clear. The other 11 snags are also in `leg-v3`, largest 0.21 mm³. The wire collar now goes on from the inner side, through the open hub, with the knee at 90°.
`insert_frame.py` was not run again; its stored path was replayed on the new solids and is clear.

## Weak points
- Hem and collar at the ankle are 0.6–0.95 mm; small spots are thinner (`out/report.json`, `walls`).
- `knee_drum_out` is the thinnest part: the independent check measured 6.9 % of its surface under 0.5 mm (`leg-v3`: 0.0 %). That method also counts tapering edges, so it reads high.
- `arch_side_out`: 2.2 % of the surface under 0.5 mm (independent check: 3.4 %), at cut edges; it is glued to the shell.
- The front plate has a short guide (7.5 mm bores) and is pulled 5 mm off centre. It binds only above a friction coefficient of about 0.27 (worst estimate). Use smooth, greased steel rods and try this first on a print.

## Independent check
A separate program tested these exact solids (checksums compared): all watertight, one body each, largest overlap 0.032 mm³ apart from the press fit of the roll pin (0.285). 21 new or changed assembly steps have no new snag; the wire collar goes in cleanly. Not checked by it: steps where rods are swung or snapped on, the shin frame path into the shell, unchanged steps, servo removal.

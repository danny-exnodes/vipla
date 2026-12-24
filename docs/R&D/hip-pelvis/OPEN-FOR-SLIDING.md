# Pelvis covers cut back for motion (open for a later sliding step)

23 Dec 2026. Range: 45 forward, 10 rearward, 20 outward, 5 inward, also combined. Areas are visible outer skin of ONE side in mm2, including the working gap (about 0.35 mm). Swept room from frame snapshot 15:35, poses every 1.25 deg. Source: `out-armour/tools/cuts.py`. Computer model only.

| Part | Moves with | Motion that needs the cut | First from | Area cut | What shows in the straight pose | Possible later cover |
|---|---|---|---|---|---|---|
| `belt_liner` (black lip under the gold band, side, z 264 to 273) | pelvis | outward together with forward or rearward swing: top of `thigh_carbon_front` and `thigh_shell_outer` | 20 outward alone: 5 mm2 | 64 (all motions) | black pelvis frame and roll-servo tray in a slot between belt and thigh; the grey rail stops there | black lip on a leaf spring, pushed up by the thigh |
| `front_cover` (black, beside the crotch plate, lower outer corner) | pelvis | forward: `thigh_carbon_front` and `hip_strut` | about 30 forward | 17 at 45 forward, 33 with roll | black hip flange and yoke; a 3 mm slit through which the other thigh is seen | black flap hinged at the crotch plate |
| `buttock_shell` (white, lower edge) | yoke | rearward: `thigh_inner_black` | 6 rearward | 13 | black `thigh_inner_black`, 1 to 2 mm deep | none needed; or a white lower strip on the thigh |
| `buttock_rim` (grey carrier, hidden except its upper edge) | yoke | rearward: `thigh_inner_black` | 2 rearward | 32 | nothing, it lies under the shell | none needed |
| `belt_gold` (rear side, lower edge) | pelvis | all motions combined | only combined | 2.5 | not noticeable | none needed |

Not cut by motion: `belt_white`, `crotch_plate`, `rear_plate`, `crotch_strut`.

## Gaps that open while moving
- **Outward 20:** dark gap between belt and buttock shell on the inside, and between rear plate and buttock shell (the shell turns with the yoke).
- **Forward 45:** the thigh leaves the buttock shell; yoke and servo tray show from behind.
- **Rearward 10:** the buttock shell stays, the thigh slides under it.

## Left out of the concept because the thigh sweeps through the place
- The two grey bars from the pelvis to `hip_strut` on the robot's left hip (front picture): below z 246 the thigh passes there. About 100 mm2 of wrong colour in the front picture. They would have to be telescopic or belong to the leg.
- The light rod in front of the drum does not reach the thigh as in the concept: it ends free at z 237, stands on the drum part and turns with the yoke.
- The polished drum is only the front arc above the axis; below that the hip flange sweeps.

## Added when frame, armour and legs were put together (23 Dec 2026, `build/module.py`, `build/interface_check.py`)

| Part | Moves with | Why cut | Taken off | What shows |
|---|---|---|---|---|
| `thigh_inner_black` (hidden upper edge) | thigh | rearward and roll: yoke and pitch servo pass | 28.8 mm3 | nothing in the straight pose |
| `hip_well` (floor behind `hip_disc`) | thigh | new hip plate of `thigh_bone`; way of the outer white shell when it is put on | floor open, last 2.9 mm3 for the way | nothing, behind the disc |
| `buttock_rim` (upper rear edge near x -36, z 263) | yoke | rubbed on the pelvis frame while rolling; now 0.3 mm | 1 mm3 | nothing |
| `belt_white` (inner top edge) | pelvis | waist yaw about 35 deg: present abdomen touched it | under 1 mm3 | not noticeable |

## Buttock shells extended inward (23 Dec 2026, `out-armour/tools/butt.py`)
`buttock_shell` and `buttock_rim` reach 3 to 5 mm further in, close to the edge line of the back picture. The outer edge has not moved. The areas in the first table are from before this change.

| Edge | Motion that limits it | Given up against the concept line | What shows in the straight pose |
|---|---|---|---|
| inner edge beside the lower half of the rear plate, z 230 to 245 | 5 inward: `rear_plate` | up to about 1.6 mm, as one smooth line | dark line 3.2 to 3.6 mm wide beside the plate (4 to 5.5 mm further up, partly filled by the grey rim) |
| new lower inner corner, x -20 to -6 | 10 rearward: `thigh_inner_black` | about 1 mm | black thigh |

## Limits left as they are (no cover can solve them)
- **Both knees bent alike:** the feet meet behind or below the robot because the leg axes lean inward. Smallest outward roll of both hips (deg), 1 deg steps, gap at least 0.3 mm; other angles are free down to -5:

| Knee | pitch -10 | 0 | 10 | 20 | 30 | 45 |
|---|---|---|---|---|---|---|
| 45 | -2 | -4 | -5 | -5 | -5 | -5 |
| 60 | 2 | -1 | -3 | -5 | -5 | -5 |
| 90 | 13 | 7 | 3 | 0 | -2 | -5 |

- One bent leg beside a straight one is free over the whole range.
- **Waist yaw:** the present abdomen is clear of the hip module to 30 deg each way (its poses use 12). From about 35 deg its inside touches the case of the waist servo; that belongs to the abdomen.
- **Legs and buttock shells against the back picture:** in the back picture the leg tops sit about 4 to 5 mm further inward per side than in the built robot. The extended shells narrow the gap this left beside the rear plate from 6 to 10 mm down to 3 to 5.5 mm; the outer edge of the shells and the legs still stand further out. Not a cut for motion. Moving the legs 5 mm in is not possible with this pelvis: see `RESULT.md`, point 1.

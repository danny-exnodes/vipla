# Torso frame: page for the people who add armour

Script `build/frame.py`, result `out/`. Computer model only, nothing printed. World mm, x right, y front, z up; the left side (x < 0) is given, the right side is its mirror image. Pegs, holes, slide keys, snaps, plain steel pins only.

**Check of the frame:** full run, 148 poses, 0 problems; crunch -25..15 clear between abdomen and chest. Joined with the lower body: 0 problems (quick run). Picture: `frame.png`. Frame alone: chest 51 g + servos 53 g, abdomen 20 g + servo 20 g.

## Bodies
| Body | Parts |
|---|---|
| pelvis | `t_waist_ring` (two legs snap under the pelvis ledge, bend 0.55 mm, 2.15 %) |
| abdomen | `t_abdomen_core`, crunch servo and key, waist flange set, `t_spine_lower`, `t_side_rod`, `t_side_piston` |
| chest | `t_chest_core`, two shoulder servos, neck servo, their keys, crunch flange set, crunch pin and key, `t_drum`, `t_spine_upper` |
| shoulder / neck | flange, horn and wires of the shoulder; flange of the neck. The arm and head modules plug on here |

## Places for bosses
All 29 places with foot, direction and free length are in `out/bosses.json`. Each was tested: a boss of radius 2.2 from the foot to 1.2 mm under the contract surface touches no part, no wire channel and, over the crunch range, not the other body. `twin_at_plus_x` = the same place exists on the right. Only one boss at a time was tested, not two against each other.

| Armour part | Places (left foot) | Way |
|---|---|---|
| Chest front | sternum plate (-7.9, 37, 363.6) and (-7.9, 37, 348.4); bar (-31, 13.6, 342); upright (-21.4, 8.3, 361) | +y |
| Back plates | shoulder cradle (-18 and -27.5, -27.5, 374); rail (-12.1, -31, 341.2) and (-12.1, -31, 362) | -y |
| Collar | deck (-12.5, -23.5, 382.8), (-33.6, -14, 382.8); shoulder ring (-38.6, -8.3, 387.8) | +z |
| Side badge | bar end (-39.6, 8.9, 342) to -x; bar (-36.8, 13.9, 342) to +y | |
| Centre insert | sternum (-8, 37, 356), (0, 37, 364), (0, 37, 348) | +y |
| Flank | rail side (-14.2, -29, 343); bar end, shared with the badge | -x |
| Belly plates 1, 2, 3 | keel (0, 29.5, 321) (-9.5, 32.3, 316.5); (0, 33.4, 309.8) (-9.5, 33.5, 306); (0, 33.2, 300.7) (-9.5, 32.2, 294.6) | +y |
| Abdomen side | side disc (-31.8, 13.7, 304.8) to -x; rear edge (-30.1, 2.5, 298.8), (-30.1, 5, 311.5) to -y | |
| Spine insert | rear bar (-7.4, -30.7, 352.9), deck edge (-7.4, -27.4, 381.6), 5 mm long at most | -y |

- A small split peg needs a hole 4.3 deep. `depth_of_frame_mm` 4.3 or more: drill the frame directly. Else the boss carries the hole.
- **Do not drill** the shoulder cradles (floor 1.0, side walls 1.8, servo behind), the front ring of the neck, or within 3 mm of a key groove. Bosses may stand on them.
- Add bosses in `frame.py`: in `chest()` or `abdomen()` just before `return`; holes after them. Cuts of the cradles come early in the function, so later additions are not cut: keep them out of the servo ways below.

## Free space
- Front of the chest: y 14 to 34 beside the sternum (|x| 11 to 36, z 347 to 375). Over the deck: z 383 to the skin, |x| 14 to 36.
- Rear: y -28 to -48 beside the spine (|x| 15 to 36), except the arm wires at z 353.5 to 360.5 and the servo ears (|x| 30 to 32, z 368 to 381, to y -30.1).
- Abdomen: between keel and side plates, |x| 14.5 to 26, y 19 to 26, z 298 to 310.
- Rods and pistons stand up to z 322.7 inside the chest rim, |x| 33 to 35.3. The rim must stay hollow there over the whole crunch range.
- Smallest distances over the crunch range: upper to lower spine 4.0 mm (at +15), rod to chest frame 3.8 mm (at -25).

## Must stay reachable
1. Waist lock: window in front, |x| < 7.2, z 295.3 to 299, below the keel bar. Belly plate 3 covers it, so that plate must come off by itself. Ring and disc come out to the front.
2. Crunch: key goes out to the left at y 0.3 to 1.5, z 305 to 330; pin out to the left at z 323.5 (4 mm); pin key out to the rear; lock ring and disc out to the right, over |x| 21.5. The abdomen comes off to the front.
3. Neck: key 17 mm down, then out to the rear at z 359 to 375 with the upper spine off; the servo comes out to the front. No armour post in |x| < 12, y 8 to 40, z 376 to 408 that cannot be removed.
4. Shoulder servo: 25.8 mm down, then sideways through the shoulder opening, with the drum off. Key: 19.2 mm to the middle, 11 down, then sideways, also with the other key in place.
5. Wire channels 4.5 mm of the contract are free of the frame parts.

## Hidden cuts that were made
- Neck cradle is open to the front, not to the side as in `common/joints.py`: the shoulder cradles close both sides. Its key is 13.7 wide.
- Lips of the shoulder key grooves cut back 0.6 mm at their inner end, because the 19.7 mm key must come out between two servos that stand 19.6 mm apart.
- The waist ring is open to the rear: horn and flange slide in sideways, then all go down together. It cannot go on after the horn (the contract says so), because its legs stand under the horn. Four small tabs before and behind the pelvis walls stop it from sliding.
- The lower rear bar is open in the middle for the spine wire; the drum has a 5.4 mm hole for the arm wire.

## Visible frame
Drum with ribs (|x| 44, outline of the chest at the shoulder), both spines, side plates with disc, rod and piston, crunch discs, keel between the belly plates.

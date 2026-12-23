# Moving ankle, built by cutting only

> **State of the separate ankle study.** In the merged leg the upper end of the instep is no longer cut: the smooth surface is sunk by up to 1.45 mm (`sink()` in `build/ankle_slide.py`), because the
> cut left a ragged rim and a crease in the front view. The merge steps below are done. Valid scores, limits and assembly numbers: `build/RESULT.md` and `motion/RESULT.md`. `ankle.png` was not copied.

**Result:** the ankle turns through the complete box toe up/down 18° × roll 9° each way at knee 0. 261 poses (2° grid, edges at 1°), 207 pairs: no contact, all gaps kept (0.3 mm, or the smaller designed gap). No new part, spring or servo.

**How:** the hem is thinned inside and the upper instep lowered by about 0.8 mm, so the hem rides over the instep. Collar, column and foot core give way to what moves. `ankle_column` stays on the cross, held by its two hubs, and is now one piece with `ankle_rear_plate`. The cover around the roll pin did not move, so its retention is as before. Cuts: `OPEN-FOR-SLIDING.md`. Pictures: `ankle.png`.

| Straight pose, points | outline v3 → new | colour v3 → new |
|---|---|---|
| front three-quarter `full_R` | 98.34 → 98.31 | 94.06 → 93.97 |
| `full_L` | 94.10 → 94.06 | 89.86 → 89.90 |
| side `side2` | 97.61 → 97.59 | 92.71 → 92.71 |
| far side `side2_far` (not in the mean) | 87.90 → 87.69 | 73.73 → 73.86 |
| back `back_L` / `back_R` | 96.95 / 96.91, unchanged | 90.15 → 89.84 / 90.57 → 90.21 |

**This needs a dark bead finish** (paint only) on `foot_riser`, `ankle_cross`, `foot_base`, both ankle rods and both ball studs. In a first version without it the front lost 0.20 and the side 0.26 points of colour.

**First contact beyond the box** (single axes): toe up 19.3° (instep × hem), toe down 19.3° (column × lower rod), outward 11.2° and inward 11.1° (discs × foot core). The reserve is small.

**Checks:** 111 solids, all watertight, one body each, no static overlap. Assembly: 85 of 97 steps clear (v3: 84). The collar step is now clear (v3: 1.01 mm³). The other 12 snags are all in v3 too, largest 0.21 mm³. Material at the seats of the covers is unchanged.

**Weak points**
- Hem and lowered instep are 0.6–0.95 mm thick; a few spots are below 0.6: instep 0.4 mm³, column top 0.9 mm³, collar rear rim 0.8 mm³. The thin tips beside the lower rod are gone.
- The upper rim of the instep shows small irregular marks when seen straight from the front; the three-quarter reference view is clean.
- `side2_far` loses 0.21 points of outline, more than the 0.1 allowed for a non-back view. All other non-back views are within 0.1.
- Hem and instep run 0.3 mm apart over visible white from about 11° toe up: rub marks are possible with print tolerances.
- Not tested: ankle box with the knee bent, cables, print tolerance, strength, right leg. `insert_frame.py` was not run again; its stored path was replayed and is clear.

**Merge:** copy `build/ankle_slide.py`, then
1. `assemble.py`: `import ankle_slide`; after `knee_slide.apply(S)` call `ankle_slide.apply(S)` and write `out/ankle-slide.json`. (The base/slide steps are the same as in `leg-sliding`.)
2. `kinematics.py`: main part under `if __name__ == "__main__"`, as `leg-sliding` already has it. Nothing else.
3. `build_order.py`: `from ankle_slide import collar`, delete `COLLAR` and `collar()`; remove `ankle_rear_plate` from the column step and from `u`.
4. `pictures.py`, `SPREAD`: remove `ankle_rear_plate` (not edited or run here).

Then run the full ankle box and the knee sweep again: the merged leg has not been tested. Test scripts: `tools/` (`full.sh` runs everything).

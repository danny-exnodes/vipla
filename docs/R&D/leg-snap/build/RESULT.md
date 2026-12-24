# Plug-and-snap leg: result of the build

23 Dec 2026. Left leg, computer model only. Overview: `../RESULT.md`. Every joint: `../CONNECTIONS.md`. Movement: `../motion/RESULT.md`.

**Newer than this page:** the hip zone (`snap_hip.py`) and the clip `slide_stop` were merged in afterwards: 92 solids, 30 of 30 split pegs pass. Numbers below are from before the merge; present ones: `out/*.json` and `../../lower-body`.

94 solids (was 116), all watertight, one body each, 4371 pairs tested. Overlaps apart from the wanted press fits: `knee_hub_out` on `knee_drum_out` 0.032 mm³ (as in `leg-sliding`) and the two arch halves on their shells, 0.0015 mm³ each.

## Repaired after the independent check
- **Split pegs could not pass their holes.** The check was right: the catch ran round the whole peg, but the halves only bend square to the slit. Now each catch is two lobes within 30° of the bending direction (`pegs.py`), and the slits of the short pegs are wider. `snap_peg_check.py` pulls each of the 26 pegs through its real hole: bent as calculated 26 of 26 pass without contact; bent half as far 26 of 26 touch, so the test reacts; as printed 26 of 26 hold.
- **White dots in the black knee arch.** The six pegs now catch on a step inside the arch, end 0.05 mm below its face and have black ends (paint area `*_pegs` in the manifest). In pictures from the directions named by the check the dots are gone.
- **Strain figures** now use the true section of a peg half. Highest: `foot_disc_out` 3.9 %, outsole peg 1 3.7 %, `foot_disc_in` 3.6 %, arch pegs 3.4 %. All are under 4 %, without reserve.
- **Ankle collar:** it is closed at the top, not open. Strain about 2 %, not 0.2 %.
- **Press fit** `ankle_pin_roll` in `foot_riser` is now in the press-fit list.

## Outside
Every view within 0.01 points of `leg-sliding`, scored on the final solids; mean outline 96.68, colour 90.87. Pictures from below and behind the knee show no new mark either.

## Assembly
96 steps, 89 clear, every part placed. The other 7 are light contacts of pairs that also touch in `leg-sliding`, largest 0.21 mm³. All 27 hook tests stop the part. `out/build-order.json` marks each step in which a hook bends.

## Data for the builder
- Parts that still exist kept their names, except that split pegs and connections changed their shape. Format of `out/stl/manifest.json` is unchanged; `what` gives material and connection.
- `build-order.json`: `snap` = hooks that bend (mm, %), `press_fit` = pairs that overlap on purpose.
- `frame_upper.py`, `frame_lower.py` and `knee_slide.py` still create the old fasteners; `snap_upper.py` and `snap_lower.py` remove them.

## Weak points
See `../CONNECTIONS.md`. Thin places by the ball test in `out/report.json` (`walls`).

## Not done
- `frame_upper_check.py` and `frame_lower_check.py` test the old fasteners and do not fit this version.
- The path of the shin frame into the shell was replayed on the new solids, not searched again.
- `compare-full.png`, `exploded.png` and `xray.png` were made before the last repair of the pegs.

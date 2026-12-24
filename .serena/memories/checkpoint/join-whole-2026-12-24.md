# Checkpoint: join-whole (subagent of the researcher) — 2026-12-24

## What was done
- Joined cap `a-pad5`, blade `a-blade2`, spine `t-spine2`, print repairs `a-print`, `t-print`, `h-print` and the repaired lower body into `docs/R&D/upper-body/whole/out`. Off: `a-pad3`, `a-fore-blade`, `t-back-spine` (folders stay, their files are imported).
- New joint `cap_lift` (0.68 x shoulder_roll) in `arm/frame/kinematics.json`; `a_roll_disc` black; flanks of the lower back black.
- Slit in `t_spine_upper` closed in `t-spine2/build.py`; ragged paint line of `a_uarm_front`, `a_uarm_rear` smoothed with the new `whole/build/smooth_paint.py`.

## Files changed
- `docs/R&D/upper-body/{torso,arm,head,whole}/out`, `whole/*.log`, `whole/*.json`, `snapshots/5-cap-spine-blade`, piece.json and build.py of the pieces named above, `a-cover2`, `a-elbow-disc`, `a-hand-hose`, `t-belly-side`.

## Current state
- 305 kinds, 519 pieces, 292 steps. Full check: one known problem, crunch servo 2.235 of 1.5 kg cm.
- Copies from before the join: `env/cache/upper-body/join/whole/before`.
- Order for print repairs: `build.py --install`, then `assemble.py`. The repaired STL already carry the black inside; do not run `tools/inside.py` after it, `--install` would then refuse those parts.

## Next steps
- Independent checks, then documents (`18-upper-body.md`, `whole/RESULT.md`, `missing.json` still describe 4-chin).

## Blockers / Risks
- Hidden slit of 1.6 mm2 in `a_cap` near (-71.3, 11.1, 367.3). Nothing was printed.

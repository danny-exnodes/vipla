# Motion simulator of the left leg

`sim.py` turns joint angles into the position of all 16 bodies and finds the first angle at which two real solids touch. Computer model only. It reads
`kinematics.json` and `stl/` of one folder (`--geometry`, default `../build/out`).

## Run

```bash
cd D:/Projects/Danny/en-gunpla && source env/activate.sh
S="docs/R&D/leg-sliding/motion/sim.py"
"$VIPLA_PY" "$S" selftest                                    # 12 tests with known answers; run this first on every new geometry
"$VIPLA_PY" "$S" range --joint knee --direction flex --parts frame       # first contact, frame only
"$VIPLA_PY" "$S" peel  --joint knee --direction flex --out x.json        # ordered list of blocking pairs
"$VIPLA_PY" "$S" peel  --joint knee --direction flex --through-frame     # do not stop at the first frame pair
"$VIPLA_PY" "$S" range --joint ankle_pitch --direction toe_up --others '{"knee": 60}'
"$VIPLA_PY" "$S" trace --joint ankle_roll --direction inward # servo angles, leverage of the rods, tilt of the ball cups
"$VIPLA_PY" "$S" gears                                       # do the knee teeth clash, play to EACH side (total = both), until when do they mesh
"$VIPLA_PY" "$S" info                                        # groups, servo travel, excluded pairs, close pairs, bearings
```

All results of this folder, after a new build (`T` = any temporary folder):

```bash
"$VIPLA_PY" single.py T && "$VIPLA_PY" single_draw.py          # single-joints.json, limits.png
"$VIPLA_PY" knee_sweep.py knee-sweep.json                      # knee -3 to 90 in 1 deg steps, all pairs
"$VIPLA_PY" complete.py                                        # complete.json: ankle box at seven knee angles, servo load
"$VIPLA_PY" poses.py HI                                        # poses.png; HI = folder 'hi' in the temp folder of ../build/assemble.py
"$VIPLA_PY" pose_pictures.py HI knee-0-90.png --knee 0 30 60 90
```

`combined.py` maps the frame alone; `complete.py` uses its collision check and its load calculation. Its old results (`leg-v3`) are in `../../leg-straight/motion`.

From Python: `Leg(folder).free_range("knee", "flex", parts="frame", others={"hip": 20})`, `.peel(...)`, `.mech.pose(knee=30)`. Protect the script with
`if __name__ == "__main__":` (worker processes) and call `.close()` at the end.

## Signs (degrees, 0 = saved straight pose)

| Joint | Plus | Minus |
|---|---|---|
| `knee` | `flex`: foot to the rear | `extend`: past straight |
| `ankle_pitch` | `toe_up` | `toe_down` |
| `ankle_roll` | `outward`: outer edge of the foot rises, the sole faces outward | `inward` |
| `hip` | `forward`: thigh swings to the front | `rearward` |

The knee angle is the sum of both knee axes (gears 1:1). `kinematics.json` counts bending as negative in its table; this tool does not.

## What the results mean

- `touch`: first overlap. The shared volume has grown by more than 0.000001 mm3 over the straight pose. In all pin, horn, cup and sleeve fits, turned through their
  range, the solids gave 0, so this small threshold gives no false contacts. (Until 22 Dec 2026 it was 0.02 mm3. That reported light contacts up to 5 deg late and
  hid the contact of knee block and shin bone at -11 deg.)
- `clear`: the gap falls below 0.3 mm. **Use this one for printed parts.**
- A pair designed closer than 0.3 mm (`info` lists them) is `clear` until it has lost more than 0.01 mm of its designed gap. `gap_to_keep_mm` gives the value used.
- **Bearing**: a pair nearer than 0.06 mm in the straight pose (pin, horn or cup in its seat). It is tested for contact only; `clear` stays empty.
- `mechanism`: where the linkage alone ends, with the reason (servo travel, loop has no solution, dead point, branch jump).
- `peel` stops at the first pair of two frame parts. Each pair is followed on its own, so taking one out cannot change the others.
- `depth_mm` = smallest extent of the largest overlap piece, at the touch, 5 deg later and at the end of the list. `along_motion_mm` = its length along the motion.
- `blocked_by_other_joints`: pairs that touch only because of the angles given in `others`.

Search: steps of at most 1 deg, shortened so that nothing near a contact moves more than 0.4 mm per step (thinnest wall 0.6), then halved to below 0.1 deg.
Steps are skipped only when the measured distance is larger than the movement.

## Groups

- `frame`: bones, servos, pins, screws, rods (manifest kind `frame`)
- `outer`: white, gold and carbon shells, and the white dots over the set screws
- `inner`: all other covers (black, bead, gunmetal, light)

## Pairs not tested in the normal way

| Pairs | Reason |
|---|---|
| inside one body | rigid, nothing moves. This includes the one press fit (roll pin in the riser) |
| thigh x knee servo, shin x ankle servos | servo fixed to that bone |
| thigh bone x shin bone, only where the tip circles of the two gears cross | meshing teeth. `gears` checks the saved teeth themselves; outside that zone the pair is tested |

Pins, bearings, ball cups and horns are **not** excluded: their overlap does not grow, so they do not report anything.

## Assumptions and limits

- Servo travel from the straight pose, horn centred there: STS3032 +-180, SCS0009 +-150 (`--servo` changes it). R&D 06 and 07 give no travel; the figures are the
  sensor ranges (360 and 300 deg) in `../../figures/servo-drive/DRIVE-NOTES.md`.
- The hip has only one partner, the ASSUMED case of the hip servo (a plain box). There is no pelvis, so hip angles are not real limits.
- The ankle rods can spin about their own axis. The tool turns them so that both cups face their studs equally well.
- Not modelled: cables, gear play, bending, print tolerance, forces, the right leg.

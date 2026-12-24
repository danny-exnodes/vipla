# Common joints of the upper body

One library for torso, arm and head: `joints.py`. Principle and pin sizes come from the hip (`hip_flange`, `hip_lock`, `hip_disc`, servo trays with keys); split and crush pegs come unchanged from `../wb/joints.py`. No screws, no glue. **Computer model only, nothing printed.**

State: all 15 sets pass `proof.py` (goes in, holds, strain, walls). A small shoulder module made with these functions passes `../tools/wb.py check` with 0 problems (`demo.py`, quick level). Sections: `sections.png`.

## Local frame
Axis = +x outward, **x = 0 is the tip of the servo spline**, long side of the servo = +z, cradle open to +y. Angles run from +y to +z. This is the frame of the matrices in `../contract/contract.json`.

## Functions

| Function | Parameters | Gives | Size, mm | Strain |
|---|---|---|---|---|
| `flange(model, drive, over)` | `"STS3032"` or `"SCS0009"`; `"horn"` or `"spline"`; resin over the horn 1.4 | flange, lock ring, cover disc, pins 3 and 2; with `horn` also the horn and four 1.6 mm wires | see next table | ring 0.4 to 0.5 %, disc 1.0 to 1.25 % |
| `cradle(model, drive, floor, side, house, over, ears)` | floor 1.0, side 1.8, front ring yes or no, ears on or cut off | cradle and its slide key | STS 15.2 x 26.8 (y, z), SCS 15.3 x 27.1; front ring diameter 26.7 / 25.7 | key 0.13 / 0.22 % |
| `slide_key(w, l, t, lip)` | 8, 12, 1.2, 0.8 | flat key with two click tongues | body needs w + 2.6 wide, 2.05 high | 0.44 %; 0.97 % at length 9 |
| `pin_bearing(lug, cheek, bore, ball_bearing)` | 5, 3, 4.1, no | 4 mm steel pin through fork and lug, held by a key; or with a 684ZZ in the lug | length 13.35, diameter 7.2, pin 4 x 10.4 | key 0.97 % |
| `rear_pivot(lug, deep)` | 3, 4 | the end of an axis without servo: pin turns in a blind hole of the body, key in the lug | x -4.8 to 5.2, pin 4 x 7.05 | key 0.97 % |
| `split_pegs(spacing, d, length, catch)` | 8, 2.6, 5, 0.12 | pair of split pegs for armour | hole 5.3 deep, **free length 3.9** | 0.89 % |
| same, small | 6, 2.0, 4 | | hole 4.3 deep, **free length 2.9** | 1.25 % |
| `crush_peg(d, length, rib)` | 2.6, 4, 0.05 | press peg, friction only | hole 4.3 deep | not calculated |

All walls are 0.6 mm or more, both by design and measured on the solids (6,000 sample points each).

## Length along the axis, from the spline tip

| Set | Module starts at | End of cover disc | Flange diameter | Front ring of the body |
|---|---|---|---|---|
| STS3032, metal horn | **2.6** | **7.0** | 24.0 | 26.7 |
| STS3032, teeth in the resin | **0** | **4.4** | 24.0 | 26.7 |
| SCS0009, teeth in the resin | **0** | **4.4** | 23.0 | 25.7 |

- The lock lies inside the module (needs 4.4 mm there, diameter 13.3), so only the first number is lost between chest and arm.
- Shoulder: use the metal horn. With the tip at x 41.7 the arm starts at 44.3, 0.3 beyond the border at 44. Move the servo 0.3 inward, or use `drive="spline"`, 2.6 mm shorter. The tooth form is **assumed**, not measured; print a test piece first.
- Pins: 3 mm at radius 8.9 (STS) or 8.4 (SCS) on +z, 2 mm at 8.4 or 7.9 on -z. **They sit in the module** (2.5 deep) and reach 1.35 or 2.0 into the flange. On the hip they sit in the flange.
- The module goes on 3.25 mm straight along the axis, then the ring a quarter turn, then the disc. The disc does not go in on an open lock.

## How to use it

```python
import joints as J
M = J.at((-41.7, -8.3, 374.4), x=(-1, 0, 0), z=(0, -1, 0), flip=True)   # left shoulder; without flip the cradle opens downwards
f, c = J.flange("STS3032", "horn"), J.cradle("STS3032", "horn")
chest = chest + J.move(c.add["body"], M) - J.move(c.cut["body"], M)
arm   = arm   + J.move(f.add["module"], M) - J.move(f.cut["module"], M)
step  = J.step(f, "lock_ring", M, "lock ring, a quarter turn until it clicks", {"lock_ring": "a_ring", "module": "a_yoke"})
```

- `parts`: finished solids. `add`: smallest body the host needs. `cut`: holes and pockets; **cut last**, after everything else is added. `f.cut["body"]`: room for the turning flange when you do not use the cradle.
- `step(...)` writes the build-order entry with the way out and the bend of the hook. `names` turns set names into part names.
- `bends` and `size` are also in `sizes.json`. The lock ring is not a joint of the robot, so `catch` belongs in `kinematics.json` only if you make it one.
- An armour piece can take the place of the cover disc: add `f.add["cover"]` (the two keys) to it and hold it with split pegs.
- `split_pegs`: the halves bend along y. On a slanted face the free length changes: give `peg_entries(...)` to `../../shin-halves/final/peg_length.py`, which measures it on the saved STL.
- `cradle(ears=False)`: the front ring stops the servo forwards, a heel on the key backwards; 1.3 mm longer behind. Only with the front ring.
- `house=False` leaves out the front ring. Then **nothing keeps the flange or horn on the spline**; the builder must add a lip.

## Checked in the model
Way in with bent springs; no way out in 26 directions plus a search in 0.05 mm shifts; module cannot sit at 5 to 355 degrees (5 degree steps); servo cannot go in reversed; flange turns free through 360 degrees. As a control, module, servo and pin do come off when ring or key is left out. Results per set: `proof/`.

Estimated pressure at servo stall: module pins 7 to 11 MPa (horn set), 1.6 mm wires 8.5 MPa, resin teeth 9 to 10 MPa.

## Not checked, open
- Print, feel of the clicks, wear, tilting on the way out, bending load of the arm on ring and lugs.
- The spline teeth (SCS0009 and STS3032) are assumed; the servo sizes come from drawings. The hub is only 0.89 mm thick around the shaft.
- The four wires are held by friction until the module is on; then the module in front and the servo case behind keep them in.
- **Waist:** the horn in the finished pelvis has no lip and the cradle ring cannot be added there. The torso builder needs another way to hold it.
- Cables: the rear of the cradle is open, no cable is drawn.
- Gap 0.1 to 0.15 mm between flange and front ring is a bearing fit, not a free gap.

## Files
`joints.py` functions · `proof.py [--proof [names]]` writes `sizes.json`, `proof/`, `stl/` · `demo.py <new folder>` example module · `section.py` pictures

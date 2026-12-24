# Build kit of the left leg, plug-and-snap version

`frame_lower_check.py` and `frame_upper_check.py` test the older version with its fasteners; they do not fit this one.

Build a part, see it through the concept cameras, get a score in about a second.

| File | Use |
|---|---|
| `kit.py` | frames, shapes, cutting along concept outlines, build, save, check |
| `score.py` | render through the cameras, score, error pictures, `paint()` and `rim()` |
| `ref/parts-ref.json` | the one part list: 51 parts, class, zone, order, outlines per view, grooves, notes |
| `ref/class-<view>.png`, `ref/part-<view>.png` | painted concept: 0 background, 255 ignore |
| `example_zone.py`, `example_shell.py` | two discs; a whole shin shell cut from the outlines |
| `baseline.json`, `baseline.png` | score of the builder's present leg |
| `selftest.py` | checks with known answers (all pass) |
| `frame_lower.py`, `frame_upper.py` | inner frame. `frame_lower.drive_way()` = room of the moving ankle rods and horns, `cover_pockets()` = hidden room in the ankle covers; `assemble.py` cuts both |
| `knee_slide.py`, `ankle_slide.py` | the moving knee and ankle: called by `assemble.py` on top of the straight leg (step `slide`) |
| `snap_upper.py`, `snap_lower.py` | all connections as plug and snap: called by `assemble.py` after the two above (step `slide`). They replace the old fasteners that `frame_upper.py`, `frame_lower.py` and `knee_slide.py` still create. Joint table: `../CONNECTIONS.md` |
| `pegs.py` | split pegs: two lobes in the bending direction, bending way, strain with the true half section, bent shape |
| `snap_peg_check.py` | pulls every split peg bent, half bent and as printed through its real hole (`out/snap-pegs.json`) |
| `test_pieces.py` | small cuts of the real joints to print first (`out/test-pieces`) |
| `connections.py` | text of every part in `out/stl/manifest.json`: material and kind of connection |
| `snap_upper_hold.py`, `snap_lower_hold.py` | push every part and report what stops it (`out/snap-upper-hold.json`, `out/snap-lower-hold.json`) |
| `spline_test.py` | test piece for the teeth in the ankle cranks (`out/test-pieces`) |
| `assemble.py` → `kinematics.py` → `insert_frame.py` → `build_order.py` | run in this order after every change: solids, joint data, path of the shin frame into the one-piece shell, assembly test. Then `pictures.py` and `../motion`. In `out/build-order.json`, `snap` marks every step in which a hook bends (bending in mm, strain in %): a test with rigid parts reports an overlap there |

## Start

```bash
cd D:/Projects/Danny/en-gunpla && source env/activate.sh
"$VIPLA_PY" "docs/R&D/leg-straight/build/example_zone.py" C:/.../scratchpad/lsb/<your-name>/ex
"$VIPLA_PY" "docs/R&D/leg-straight/build/score.py" <folder> --zone knee --views side2 full_R --out x.png --big
```

`--big` writes one large picture per view as well: look at those with the Read tool.

```python
import sys; sys.path.insert(0, "D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/build")
from kit import *; import score
disc = stepped_disc(18.6, 15, [(13.15, -2.2), (11.7, -1.2), (9.2, 0), (6.6, -1)])      # local: X = disc axis, outer +
M = build([Part("knee_disc_out", "gunmetal", "knee", disc, [14, -15, -15], [20, 15, 15], link="core", F=F_knee)], pitch=0.4)
r = score.run(M, "knee", out="C:/.../knee.png")      # r["mean"], r["views"], r["spots"] = largest wrong areas
print(check(M)); save(M, "C:/.../knee")              # open meshes, loose bodies, overlaps in mm3; STL + manifest.json
```

## Frames

World = left leg, mean stance, mm (x negative, y front, floor z = 0). Local axes are always X = outer (w), Y = front, Z = up.

| Frame | Origin and axis |
|---|---|
| `F_leg` = `F_thigh` = `F_shin` | leg frame of the brief and of `critic-sections.json` |
| `F_knee` | knee-disc centre, X along the disc axis, faces at x = +-18.6 |
| `F_ankle` | ankle centre, X along the ankle axis, Z vertical, faces at x = +-12.6 |
| `F_foot` | floor under the ankle, Y to the toe |
| `F_hip` | OUTER face of the hip disc, X along its axis |

`pt(F, p)` local to world, `loc(F, p)` back, `put(e, F)` local expression to world, `BOX[zone]` a safe box.

## Cutting along the concept (all return WORLD expressions, negative inside)

```python
cone("side2", "knee_cap")                      # everything seen inside that outline; a part id, ids, or pixel polygons
near_half("side2")                             # camera side of the leg axis: combine it, or cone() also cuts the far wall
image_line("side2", ref_line("side2", "shin_shell", "shin_groove"))      # distance to a line, for groove()
P, miss = lift("full_R", ref_polys("full_R", "knee_cap")[0], body)       # outline -> 3D points on a surface
wrap(F_shin, P, c=(1.5, -20))                  # the same outline cut square to the skin, around a vertical axis; line=True for grooves
wrap_edge(F_shin, P, c)                        # an edge all round the limb, negative below it
prism(P, direction)                            # cut along a chosen world direction
shell(body, area, t=1.5, lip=2.0, lip_r=0.8)   # skin with rounded, thicker lips
triangulate([("full_L", (u, v)), ("side2", (u, v))])                     # 3D point and the miss of each ray in mm
hull(), hull(parts=["knee_cap"], hidden_by=[...])                        # largest body inside the silhouettes
```

`hull(parts=["knee_cap"])` alone matches the cap outline at IoU 0.95 in full_R, full_L and side2. In `hidden_by` name only parts that really cover the part in a view; anything else makes the hull grow into them.

**Fastest route for shells** (`example_shell.py`): guide body, then `score.paint(mesh)` colours it with the concept, then `score.rim(patch)` gives the part outlines as ordered 3D curves. The trial shin built this way scores 94.7 % colour without one typed coordinate. Then replace the ragged outlines by clean curves.

## Reading the score

- **colour**: share of the visible zone area with the right class. The number to raise. **dark**: the same, with carbon, mesh and black merged, and gunmetal and light merged.
- **sil**: outline IoU. **outline / border / seam**: mean / 95 % distance in mm (background edge / colour change / split inside one colour), both directions, capped at 10 mm.
- Zone score: the other zones are taken as perfect. Your part drawn over their pixels counts as an error only if it is higher in the painter's order and on the near half of the leg.
- `side2_far` is listed but not in MEAN: it contradicts the other five views by 1-3.5 mm.
- MEAN weighs the views equally. Class and part IoU are pooled by area.

What a surface can reach. The "hull" rows come from the angular visual hull painted by majority vote, so they show how far the pictures agree with each other. They are not a strict upper limit: a rounder body can do better.

| Zone | hull sil % | hull colour % | builder's leg today, sil % | colour % |
|---|---|---|---|---|
| thigh | 99.7 | 96.4 | 84.2 | 48.0 |
| knee | 99.8 | 94.5 | 84.4 | 35.2 |
| shin | 99.4 | 97.5 | 86.9 | 65.6 |
| foot | 98.7 | 93.5 | 75.9 | 45.9 |
| leg | - | - | 82.0 | 53.1 |

The builder's leg got the most favourable class for each of its dark parts. Its mean outline error is 3.2 mm.

## Pitfalls

1. **Frames have determinant -1** (left leg, outer = +). Expressions come out right by themselves. A mesh you move with a frame matrix is turned inside out: `Part` with a trimesh corrects that, your own exports do not.
2. `lo, hi` are in the coordinates of the shape: local with `F=`, otherwise world (`wbox(F, lo, hi)`). Heed "cut off by its box".
3. `Part(F=...)` expects a LOCAL expression. `cone`, `wrap`, `hull`, `near_half`, `image_line` are WORLD. Do not mix: `put()` the local one first and leave `F` out.
4. Fields should behave like distances. Blocks far from the surface are skipped, so an expression that grows more than 1.6 mm per mm can lose pieces. Values are cut at +-3 mm.
5. The mesher smooths by 0.75 voxel: a 3 mm rod at pitch 0.3 loses 4 % volume, details under 2 voxels vanish. Use `Part(pitch=0.5)` for small parts and grooves. Bodies under 1 mm3 are dropped (`min_mm3`).
6. `ref` ties a part to the list. It defaults to the name if that is an id. Hidden parts: `ref=""`. Several meshes may share one id.
7. Use `critic(zone)` as it is ("view" fits): the scorer moves the leg by the small per-view correction. `--stance mean` shows the result without it; there the pictures disagree more.
8. `_out` / `_in` = outer / inner side of the leg, in every view.
9. `close_R/L` have the same camera as `full` and count for the thigh only.
10. Known conflicts between the images: shin top rim, rear shin hem, heel top (3.4-4.5 mm). Do not chase them; `full` wins, then `side2`, then `back`.
11. The scorer sees colours and outlines, not depth. A part 5 mm too deep can look perfect: compare the views, and run `check()`.
12. Run the whole leg (no `--zone`) at the end: only that shows zones hiding each other.
13. The mesh cache is shared (`LSB_CACHE`, 1.5 GB, oldest removed first). Drafts go to your own temp folder, not here.

## Decisions in the reference

- Fine bead texture (knee skirt, ankle and foot core, strap, slot insert) = mesh; coarse twill (thigh panels, calf strip) = carbon.
- `knee_skirt` merges v_liner, cap_carrier and knee_skirt; the step between them is the line `v_liner_step_edge`.
- In `side2` the far leg counts as background. Hand, forearm, blade, pelvis, buttock shells and the shadow under the arch are ignore.
- Pelvis-side rods and the right leg's different hip mechanism are not scored. The left leg's `hip_strut` is.
- The gold panel is gold on both legs, although the right leg shows it grey. The strap's glint and the heel tab's reflection are not separate parts.
- Rebuild with `"$VIPLA_PY" ref/make_ref.py`; every merge is listed there and in `merged_from`.

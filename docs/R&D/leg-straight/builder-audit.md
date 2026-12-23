# Audit of the builder's generation-3 left leg (2026-12-22)

Input: `vpii-modular/leg2_L/*.stl` (12:05), `leg2.py`, `renders3/`. Straight pose unless stated. Nothing of the builder's was changed.
Tags: **[M]** measured on the STL by me · **[R]** reproduced by re-running `leg2.py --pitch 0.28 --no-export` · **[S]** seen in an image · **[D]** datasheet drawing in `figures/servo-drive` · **[I]** inference.
Envelope of the frame every 5 mm: `builder-frame-envelope.json`.

## 1. Claims

| Builder claim | Result |
|---|---|
| 47 solids, 29 armour | Holds [M]. The rest: 14 frame parts, 3 servo bodies, 1 old hip link |
| Watertight | Holds, 47/47 [M]. `f_rails` is two rods by design |
| Armour ~102 cm3, printed frame ~49 cm3 | Holds: 102.1 and 48.9 [M]. The frame figure leaves out the hip link (13.0) |
| 0 pairs deeper than 0.12 mm over 154 poses | Holds, but only for pairs not in `JOINED` [R] |
| Only `f_thigh`-`f_kservo` overlaps (0.6 mm3) | Holds for non-JOINED pairs [M]. **Seven JOINED pairs overlap by 108.5 mm3 in total**, see 2 |
| Exposure 3.2 % standing, 1.6 % behind the knee | Holds: 3.19 [R]; 3.04 with my own renderer [M]. It is an average: **straight from behind it is 10 %, from the front 0.1 %** |
| Calf 49.1 deep, 32.5 at the narrowest, 38.2 wide | Holds without `shin_crest` (48.9 / 32.5 / 38.2). **With the crest it is 52.7** [M] |
| Front thigh plate 72 high, thigh 62 deep | Holds: 72.2 and 63.1 maximum [M] |
| Gears mesh through the range | No gear overlap in 154 poses [R]. Backlash and strength untested |

`frame`, `explode`, `detail` and `bend` renders predate the knee-cap change; `front_straight` and `concept_vs_leg3_matched_views` show the cap outside.

## 2. Overlaps inside the JOINED list [M]

| Pair | mm3 | Meaning |
|---|---|---|
| rails x thigh frame | 32.5 | no holes for the rods |
| ankle horn x its servo (two) | 19.0 each | horn sits 0.2 mm inside the case; it could not turn |
| ankle horn x pushrod (two) | 10.7 each | solid, no ball socket |
| carriage x front thigh plate | 10.1 | 0.8 mm push-in, no fastener |
| knee horn x knee servo | 6.5 | spline stub |

`f_block` x `knee_guard` is listed as joined, but they are **4.55 mm apart**: the cap is attached to nothing.

## 3. Servo space against the drawings [M + D]

- **Knee STS3032.** The real stack from case bottom to outer horn face is ~33.1 mm; the model has 31.35. The Ø18 horn lands 1.75 mm further out, hitting the pushrod (26 mm3) and front liner (3 mm3). There is room to move the servo inward.
- **Mounting ears are missing on all three.** Ears are 32 mm (STS3032) and 32.5 mm (SCS0009) across. Added to the model they cut ~26 mm3 into each cage; one touches `knee_core`, one the front shin liner, one the rear thigh liner.
- **Ankle SCS0009.** Spline ends at |w| = 14.43; the modelled horn stops at 13.0. No SCS0009 horn drawing is on file.
- Case sizes themselves are right within 0.2 mm, except that the knee case height (28.5) includes the 1 mm boss.

## 4. Not finished for a real build

Builder's own list: upper pushrod sockets, rail and pull for the ankle slide plate, servo ears, armour pegs, part splitting, wiring, shaft support, thin liner walls. All confirmed. Added by this audit:

1. **28 of 29 armour parts touch no carrier.** No pegs, screws or clips exist; gaps are 0.01-0.3 mm [M].
2. **The frame cannot be assembled as drawn.** In a straight-line removal test (26 directions, no flexing or turning) only the ankle horns and rods come off. Servos sit in closed cages; block, cross and links have fixed pins between one-piece side plates [M].
3. **12 armour parts stay locked** on the assembled frame, including all four thigh and shin liners, `shin_front`, `foot_heel` and `ankle_ball` [M].
4. **The hip servo has no horn interface** on the thigh: only a Ø3.2 hole each side.
5. No bearings or bushes; Ø3 printed pins run in 2.2 mm plates.
6. Thin walls: 1st percentile 0.2-0.5 mm on the four thigh and shin liners (2-4 % of area under 0.8 mm); gold knee rings 0.8 mm; `shin_front` ears under 0.8 mm at z = -15 [M].

## 5. Hard and free

**Hard:** servo case, spline and horn sizes; one shaft and a rod path per servo; pivot pins and future bearings; wall minimum for resin.
**Free [I]:** where and how the servos sit; pivot spacing (26 mm comes from module-1 gears); block and side-plate outline; ankle rod plane (w +-13, y -28…-30); foot plate; ankle height (no servo in the foot). Ankle height, hip axis and pelvis must be changed together with their neighbours.

- **Thigh slide mechanism** (`f_carriage`, rails, link) sets the frame front at y = 26.3 for z 38-49. Without it the frame ends at 10.6-12.8. It serves only the sliding plate, now postponed; keep a note that sliding will want the space back.
- **Ankle rods** set the frame back at y = -29…-30 from z -100 to -30; without them it is the shin frame at about -25.5.

## 6. Scale, checked in `side2` (near leg) [S + M]

Pixels: hip disc (580, 670) +-8, partly hidden; knee disc (609, 977) +-2; ankle disc (642, 1317) +-2; sole 1418 +-4; robot 1390 px tall.

| Ratio, shin = 1 | Concept | Frame |
|---|---|---|
| hip to knee | 0.90 | 0.74 |
| ankle to ground | 0.30 | 0.43 |

**These ratios do not depend on scale, so the present joint positions cannot match the concept.** At 2.98 px/mm (467 mm over the full height): knee height 148 against 145.5 (fits), ankle 34 against 43.5, hip disc 251 against 221.5. So keeping the knee and **lowering the ankle axis ~10 mm** fixes both shin length and ankle height [I]. Perspective is unknown; the near leg may be a few per cent larger.

## 7. Earlier choices that conflict with "straight pose 100 % like the concept"

| Earlier choice | Concept [S] | Conflict |
|---|---|---|
| Knee cap outside the front thigh plate, covering 20 mm | Cap ~105 px (35 mm) high, top ~10 mm above the disc centre; it covers no white armour, and black shows between them | **Yes.** Now 49.5 high, top at +22.5 |
| White sliding front thigh plate | Front and inner thigh are **black carbon**; white is the outer shell | **Yes, the largest colour error** |
| Long exposed knee block | One round disc per side, black around it | Partly: two axes can stay if hidden behind a disc |
| Gold rings, gold foot strip | One gold strip on the leg, inner lower thigh | **Yes** |
| Exposure <= 2 % | Metal is visible at knee, ankle and hip | Yes; already dropped |
| Raised shin plate, black V, separate ankle plate | One smooth white shin, thin panel line, black U collar under the cap | **Yes** (builder's choice) |
| "Concept is only a reference" | - | Replaced by the new direction |
| Slim calf; thigh not short; clean edges; pegs only | - | No |

## 8. Method limits

- Overlap and gaps: manifold3d on the exported STL, pitch about 0.28 mm.
- Removal test: 0.4 mm voxels, overlaps under ~0.5 mm ignored; bending or tilting a part in could free some.
- Wall thickness: 2,500 rays per part, so a single thinner point can be missed.
- Not checked: strength, backlash, cable size, resin behaviour, SCS0009 horn, hip servo stack.

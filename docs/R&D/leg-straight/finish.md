# Colours, materials and layer splits of the leg (straight pose)

22 Dec 2026, research team. Nothing here has been printed or painted yet.

Tags: **MEASURED** (pixels in the concept, or our meshes), **SEEN** (which image), **SOURCE** (page opened), **SEARCH** (only the search summary read, page blocked), **INFERENCE**.

Figures: `finish_map.jpg` (which material goes where), `finish_details.jpg` (ten enlarged details), `finish_weave.png` (carbon pitch comparison, drawn by `finish_weave.py`).

## 1. Answer

Every colour split and every small feature on the concept leg is large enough for MSLA resin. The smallest are the 0.3–0.5 mm grooves and shadow lines. **Resolution is not the limit. Surface finish and paint thickness are.**

Coloured resin alone does not reach the concept. Three things force an added finish:

1. **Carbon weave** needs a decal, or a printed relief that is then painted.
2. **Gunmetal discs with bright rings** need metallic paint or real metal. Plain grey resin has no metallic reflection.
3. **Gloss white** needs a clear coat, or sanding and polishing to a very fine grit. For a white that does not yellow, it needs white paint.

The gold panel also needs metallic paint if it is to match the hip and forearm gold. Satin black can stay bare resin.

**Recommended set**

| Zone | Finish |
|---|---|
| White shells | White resin, primer, white lacquer, two-part gloss clear |
| Carbon panels | Black resin, gloss black, **custom-printed** water-slide decal (yarn width 0.6 mm), satin-gloss clear |
| Discs | Stepped disc printed in dark resin, gloss black, gunmetal lacquer, ring edges polished brighter. Turned aluminium as an upgrade |
| Gold panel | Separate part, satin gold lacquer |
| Sole, joint collars, knee arch | Black resin, matt or satin clear only |

**Main consequence for the CAD:** paint adds about 0.10–0.16 mm to each painted face. The project's 0.1 mm seam and 0.05 mm peg clearance both assume no paint. Seams between painted parts must be drawn wider, and pegs and holes must be masked.

## 2. What the concept shows

### 2.1 Scale used

The cut-outs are 1391 px (`side2`), 1398 px (`full`) and 1384 px (`back`) tall for a 468 mm robot, so 2.96–2.99 px/mm (MEASURED). I use **3.0 px/mm**. The close-up is 1/0.626 times larger at the legs (MEASURED, 287 matched points), so **4.79 px/mm**.

If document 08's 3.34 px/mm is right instead, multiply every mm value below by 0.90. No conclusion changes.

The images are soft: a sharp edge takes 1.6–1.7 px, which is a blur of about 1.5 px. "Corrected" widths have this blur removed.

### 2.2 Material zones (SEEN, `finish_map.jpg`)

| Material | Where on one leg |
|---|---|
| Gloss white | Thigh main plate; outer oval panel around hip disc and slot; rear thigh band; inner lower thigh panel; kneecap; calf shell; shin front panel; instep; toe; heel |
| Carbon weave | Thigh front-inner strip; inner thigh panel; rear thigh panel; leaf-shaped panel at the back of the calf |
| Fine dark mesh | Slot in the outer thigh; brackets beside kneecap and ankle. The weave type cannot be read |
| Satin black | Arch above the back of the knee; collars at knee and ankle; sole; heel tab |
| Gunmetal | Hip disc; knee and ankle discs on **both** sides; small foot disc; barrel and rods behind the knee |
| Pale metal strip | Tongue behind the knee (light grey); plate behind the ankle (dark grey) |
| Satin gold | One panel on the inner lower thigh, about 8.5 × 29 mm as seen at an angle, so really larger |
| Strap | Across the foot, about 4 mm wide, black with a crumpled bright glint |

### 2.3 Four findings that change the design

- **The bright rings are reflections, not a second colour.** On the knee disc the 8.7 mm ring has brightness 130 at the top, 123 at the right, 68 at the bottom and 64 at the left. The 6.2 mm ring does the opposite: 131 at the bottom, 60 at the top (MEASURED, `side2`). So the outer three rings step **down towards the rim**, and the inner ring is the edge of a **recessed centre** (INFERENCE). Rounded edges in one good metallic finish give these lines by themselves.
- **Grooves are soft grey, not black.** They are only 8–33 % darker than the white around them, usually with a bright line alongside (MEASURED). Black panel-line ink would look wrong.
- **The carbon weave is coarser than ready-made decals.** Stripe spacing is 1.45–1.83 mm, so one yarn is 0.51–0.65 mm wide in a 2/2 twill. The bead spacing along the stripe (3.6–4.2 px) agrees with that (MEASURED). Stripes are mirrored between left and right legs.
- **White shells have a dark outline** about 0.3–0.4 mm wide where they meet carbon (MEASURED, `near`), then a bright rounded lip 1.5–1.8 mm wide at the rear thigh and shin arch, and 0.6–0.7 mm at the calf slot (MEASURED, `back`, `side2`).

### 2.4 Colour readings (MEASURED, median sRGB, affected by the studio light)

| Zone | Value | Reading |
|---|---|---|
| White thigh, lit | 165, 172, 174 | Slightly cool white. Avoid cream |
| Gold panel | 76, 53, 20 | Hue 35°, same hue as the hip belt (109, 83, 45). The forearm ring is yellower (hue 42°) |
| Carbon, lit thigh | 14–15 dark, 54–59 light | Dark grey on black, not silver on black |
| Ring highlights | 110, 111, 108 | Neutral grey metal, no bronze |
| Sole | 9, 10, 9 | Nearly black |

## 3. Smallest features against what resin can hold

Published limits:

| Source | Raised | Engraved | Supported wall | Clearance |
|---|---|---|---|---|
| Formlabs Form 4, grey resin, 0.05 mm layers | 0.1 mm | 0.15 mm | 0.2 mm | 0.4 mm |
| Hubs, general SLA | 0.1 mm | 0.4 wide × 0.4 deep | 0.4 mm | 0.5 moving, 0.2 assembly, 0.1 push fit |

The assumed project printer has pixels of 14 × 19 µm (from `msla-16k-211x118.ini`). The real printer is not chosen.

| Feature | px | mm on model | Bare resin | After paint | Draw it as (INFERENCE) |
|---|---|---|---|---|---|
| Shin and foot groove | 1.8–2.1 | 0.6–0.7 raw, **0.3–0.5** corrected | Yes | Closes up if drawn at size | 0.65 wide × 0.4 deep, top edge R 0.2 |
| Oval groove, outer thigh | 2.1 (close-up) | 0.44 raw, **0.3** corrected | Yes | Would fill | 0.55–0.65 × 0.4 |
| Black outline, white to carbon | 1.5–2 (close-up) | **0.3–0.4** | Yes | Loses 0.1–0.16 per painted face | See section 5 |
| Vertical hairline, rear thigh | under 1 | under 0.3, not measurable | Borderline | Lost if engraved | A real 0.1 mm butt seam, or leave out |
| Dimples on the shin (2) | about 5 | **about 1.5** across | Yes | Shrinks | Ø 1.7, 0.5 deep, spherical |
| Ring spacing, knee and ankle | 3.9–5.1 | **1.3–1.7** | Yes | Yes | Step edges R 0.3–0.4 |
| Bright ring line | 1.6–3.5 | 0.2–1.0 corrected | Yes | Yes | Comes from the edge radius |
| Weave, one yarn | 2.5–3.1 (close-up) | **0.51–0.65** | Yes, as relief | Relief under 0.1 mm fills | Decal, or 0.08–0.1 mm relief |
| Small foot disc | 23 across | about 7.8, inner ring 3.7 | Yes | Yes | |
| Sole, heel / toe | 22+ / about 11 | about 7 / 3–4 | Yes | Unpainted | |
| Bright line above the sole | about 1 | about 0.3 | Yes | Fills | Edge of the sole part, not a groove |

Knee ring radii are 6.2, 8.7, 10.2 and 11.5 mm; ankle 5.7, 8.2, 9.9 and 11.6 mm (MEASURED). Step **depth** cannot be read from the images.

## 4. Options for each material

Thickness is per face. Lacquer dries to 15–20 µm per coat (SOURCE: Sunward, one retailer). Two coats of two-part gloss clear dry to 45–60 µm (SOURCE: AkzoNobel). Cost is relative unless a price was found.

### 4.1 White shells

| Option | Closeness | Added | Fit | Effort | At moving joints |
|---|---|---|---|---|---|
| A. White resin, sanded and polished | Medium: a dark frame may show through, colour may drift | 0 | None | High: Formlabs reaches gloss at 3,000 grit and reflection near 12,000 | Best: nothing to chip |
| B. White resin + two-part clear | Good gloss, resin still ages underneath | 45–60 µm | Small | Medium | Good |
| **C. White resin + primer + white lacquer + two-part clear** | **Best**: colour chosen freely, opaque, deep gloss | **0.10–0.16 mm** | Must be drawn in | High | Chips on rubbing faces, but white resin underneath hides chips |

**Recommend C.** Reasons:
- **Yellowing.** Prusa says white resin changes most in post-curing, and after 60 minutes stays yellowish. The concept white is cool, so this would show. With paint, the paint sets the colour.
- **Show-through.** A Formlabs forum user says Rigid 4000 needs 4–5 mm to be opaque, while Black, Grey and Model resins look opaque at 0.5 mm. No white resin is rated there. Our walls are 1.4 mm over a dark frame, so test the chosen resin.
- **Decal safety.** Zero Paints two-part clear is listed as safe over Tamiya, Studio 27, Cartograf and Scale Motorsport decals, but untested on home inkjet decals. US$43.97 per set, 3–4 coats on a 1:24 car.

### 4.2 Carbon weave

| Option | Closeness | Added | Fit | Effort | At moving joints |
|---|---|---|---|---|---|
| **A. Custom water-slide decal over gloss black, then clear** | **Best**: right pitch, angle and mirroring | Film 8–14 µm; full stack 0.10–0.16 mm | Like paint | Medium to high | Good under clear. Not on rubbing faces |
| B. Tamiya 12681 decal | Pattern about half the concept size | Same | Same | Medium | Same |
| C. Weave printed as 0.08–0.1 mm relief, gunmetal rubbed on the high spots, thin satin clear | Good. Yarns catch light. Untested | About 0.03–0.05 mm | Smallest | Low per part once tuned | Good. No film edge |
| D. Carbon vinyl film | Pattern scale not found | About 0.11 mm (SEARCH) | Moderate | Medium | Edges lift; self-adhesive |

**Recommend A, with C as the low-cost test alongside it.** Ready-made sheets do not fit:

- Tamiya 12681, their coarser twill, has 0.89 mm stripe spacing, so 0.31 mm yarn. 12682 has 0.63 mm, so 0.22 mm yarn. MEASURED from Tamiya's own sheet pictures (sheet 130 × 190 mm); the ×10 inset gives the same numbers.
- Real 3K cloth has a yarn about 3.2 mm wide (SOURCE: Elevated Materials), five times too coarse.
- Scale Motorsport's 1/12 twill (black on pewter, US$16.41) might be closer. Its weave size is not published and the picture is too small to measure.

A 0.6 mm yarn is about 14 dots at 600 dpi, so a normal decal printer can draw it. Kadee offers 600 dpi laser and white-plus-CMYK decals, minimum order 1. Laser has no white ink, so the art must carry both greys and be printed dense, or use the white-plus-CMYK process.

**Curved panels.** Decals are flat, so a double-curved panel stretches or wrinkles them. With assumed radii, the stretch is about 1 % on the calf leaf (easy) and about 5 % on the rear thigh panel (needs softener and cuts) (INFERENCE). Diecast Society advises paper templates with the fibre direction marked, softener and gentle heat, and says some wrinkles cannot be avoided. Because the white lips overlap the carbon, **trim edges and relief cuts can hide under the lips**.

### 4.3 Gunmetal discs with bright rings

| Option | Closeness | Added | Fit | Effort | At moving joints |
|---|---|---|---|---|---|
| **A. Printed stepped disc, gloss black, gunmetal lacquer, edges polished with metal powder** | Good | 0.06–0.12 mm | Mask the peg | Medium | Fine: the disc does not rub if its rim is clear of the shells |
| B. Disc turned in aluminium, dyed black, edges cut bright | **Best** | Replaces the part | ±0.13 mm typical | High; quote needed | Best |
| C. Printed disc with bought aluminium rings | Mixed: real metal, but stock sizes rarely match | Replaces steps | Rings must be trapped, not glued | Medium | Good |
| D. Vacuum plating or chrome paint | Too bright for this concept | 0.05–0.10 mm (SEARCH, industrial) | Moderate | High for small batches | Chrome paint is delicate (SEARCH) |

**Recommend A now, B as an upgrade for hip, knee and ankle.** Protolabs' turning limits are 0.5 mm wall, 0.5 mm groove and ±0.13 mm in aluminium or brass, with black anodising available, so the 1.3–1.7 mm ring spacing is feasible. They turn outer grooves only, so ask about face steps. Cutting bright edges after dyeing is a known two-step idea, but I found no page describing it.

Uschi iron powder is applied over a black base when touch-dry. That product is listed as discontinued, so use an equivalent.

### 4.4 Gold panel

| Option | Closeness | Added | Effort |
|---|---|---|---|
| **A. Separate part, satin gold lacquer** | Best; matches hip and forearm | 0.06–0.12 mm | Low |
| B. Gold or ochre resin, satin clear | Good from the front: the leg panel looks almost flat. No metallic shift | 0–0.02 mm | Lowest |
| C. Metal foil sticker | Too shiny; edges show | not found | Low; self-adhesive |

**Recommend A.** All options sit on a static part, so durability is not a concern.

### 4.5 Satin black, strap, pale strip

- **Black parts:** bare black resin, or one coat of satin clear (15–20 µm). Black resin hides wear, so use it for everything that will later rub.
- **Strap:** black part with a shallow weave relief, gloss clear, and a little silver on the top. The crumpled glint differs between `side2` and `full`, so it cannot be copied exactly. One version has to be chosen.
- **Pale strip behind the knee:** separate part, silver-grey lacquer.
- **Dark mesh in the slot:** relief of 0.08–0.1 mm in black resin.

## 5. Paint thickness and gaps

Build per face: primer 2 coats (30–40 µm), white 2–3 coats (30–60), clear (45–60). **Total 0.105–0.16 mm; use 0.13 mm for design** (INFERENCE from the sources above, before sanding). A test piece must replace this number.

| Place | Rule now | With paint |
|---|---|---|
| Seam between two painted edges, no gap wanted | 0.1 mm | **0.35 mm drawn**, about 0.1 left |
| Dark outline, white edge beside a painted carbon face | none | **0.6 mm drawn**, about 0.35 visible |
| White lip above bare black | 0.3 mm | Mask the inside of the lip; keep 0.3 |
| Peg Ø 3.0 in hex hole 3.1 | 0.05 per side | **Never paint.** Mask pegs, holes and seats |
| Colour insert in a window | not set | 0.2 bare (Hubs, assembly clearance), plus 0.13 for each painted face |

- **Lips.** Thicken the shell from 1.4 mm to 2–2.5 mm at the edge and round it R 1.0–1.2 at the thigh and shin arch, R 0.5–0.7 at the calf slot. This gives the bright band (INFERENCE from section 2.3). Keep every painted outer edge at R 0.3 or more, since clear is thinnest there. One industrial guide asks for 2 mm or more, which is not possible at this scale.
- **Groove depth.** 0.4 mm leaves 1.0 mm of a 1.4 mm wall, which just meets the project's 1.0 mm rule.
- **No glue.** Hold small colour parts by a step behind the neighbouring shell, or by pegs. Water-slide decals and vinyl do carry adhesive, so "no glue" has to be read as "no glue between parts".

## 6. Print direction and sanding

**The current rule in `resin-production.md` section 3 (outer face up, tilted 30°) does not suit gloss shells.** It keeps support marks inside, but puts part of the visible surface almost parallel to the layers, which gives wide terraces. I computed the layer steps on the builder's current shell meshes (`leg2_L`, 0.05 mm layers); nothing was printed:

| Shell | Mean step, outer face up at 30° | Mean step, leg axis upright | Nearly flat area, 30° rule / upright |
|---|---|---|---|
| shin_calf | 36 µm | **7 µm** | 24 % / 0 % |
| shin_front | 34 | **9** | 9 % / 0 % |
| thigh_outer | 40 | **6** | 13 % / 0 % |
| knee_guard | 33 | **12** | 7 % / 0 % |
| foot_toe | 34 | 28 | 6 % / 1 % |

Upright also needs almost no supports on the visible side (0–1 % of the area). Leaning back 15° gives 8–15 µm on the first four shells.

- **Recommend** upright, leaning back 10–15°, with 0.03 mm layers, and supports on the lower hem and inner face. Protolabs says to build cosmetic faces vertically; Carbon says to avoid shallow curves, and to tilt slightly off vertical to hide pixel lines.
- The toe cap gains little. Plan more sanding there.
- **Sanding order:** 320, 400, 600; primer; 600 on the primer; white; clear; 2000 and polish only if dust shows. Formlabs gives 220–320, then 400–600, two primer coats and over 600 between them. Use a flexible pad on convex faces, and stay off lips and grooves.

## 7. What cannot be matched exactly

1. **The concept disagrees with itself.** Weave spacing runs from 1.45 to 1.83 mm, stripe angle is about 45° at the front and 24–30° at the back, and the strap glint changes between views. "100 %" needs one chosen reference per zone.
2. **Highlights belong to the studio light.** Bright rings, the white lip line and the sheen on the weave match only under similar lighting.
3. **A decal is flat ink.** It will not flash like real carbon when the model turns.
4. **Double-curved carbon** at the rear thigh will show some distortion or a cut line.
5. **Seams never vanish.** Without glue, about 0.1 mm stays visible wherever the concept shows one smooth surface split between two parts.
6. **Ring depth, mesh type and hairline width** are below what the images can show.

## 8. Notes for the later motion stage

- Painted faces must not slide on each other. Leave 0.3 mm after paint, or let bare black resin do the rubbing.
- Decals should stop before any face that slides under another shell.
- Discs stay clean if they are fixed to the knee block and clear the shells.

## 9. Tests before committing

| Test | Decides |
|---|---|
| Paint 5 flat coupons; measure with a micrometer before and after | The 0.13 mm figure |
| Grooves 0.4 to 0.8 mm wide, 0.3 and 0.4 deep, painted | Groove size |
| Same curved panel with custom decal, Scale Motorsport 1/12, and 0.1 mm relief | Carbon method |
| One shin shell printed both ways, primed and glossed | Print direction |
| White wall 1.4 mm over black, bare and painted | Whether bare white resin is usable |
| One knee disc in paint, one quoted in aluminium | Disc upgrade |

## 10. Questions for the owner

1. **Is paint accepted?** The project assumed coloured resin only. Without paint, white is close but the discs and gold will look like plastic.
2. **Are decals allowed** under the "no glue" rule? If not, the carbon must be printed relief.
3. **Metal discs?** They look best but need an outside supplier and a quote.

## 11. Not determined

- Real film thickness of hobby primer, white and gunmetal on resin.
- Price of custom decals, turned discs or plating.
- Weave size of Scale Motorsport, Studio 27 and Hobby Design sheets, and of vinyl film.
- Any published example of a weave printed as relief in MSLA resin at this scale.
- Independent data on how fast white resins yellow, with or without a UV clear.

## 12. Sources

**Opened**
- https://formlabs.com/support/Design-specifications-for-3D-models-Form-4-generation/
- https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/
- https://formlabs.com/blog/painting-3d-printed-parts/
- https://formlabs.com/global/blog/post-processing-and-finishing-sla-prints/
- https://help.prusa3d.com/article/resin-yellowing-and-how-to-reduce-it_673713?product=sl1
- https://forum.formlabs.com/t/fully-opaque-resin-for-film-photography/33213
- https://tamiya.com/english/products/12682/index.html (and its sheet pictures for 12681 and 12682)
- https://diecastsociety.com/apply-carbon-decals/
- https://www.bnamodelworld.com/model-cars-motorcycles-decals-scale-motorsport-sms-1012
- https://www.bnamodelworld.com/hobby-tools-supplies-green-stuff-world-gsw-10067-waterslide-decals-inkjet-white-(5-sheets,-a4,-decal-thickness:-13-14microns) (film 13–14 µm)
- https://kadee.com/lasercustom (film about 0.0003 in, or 8 µm) and https://www.kadee.com/custom
- https://www.bnamodelworld.com/hobby-model-paints-zero-paints-zp-3043-diamond-finish-2-pack-gloss-clearcoat-system-(2k-urethane)-3x30ml
- https://msp.images.akzonobel.com/prd/dh/nusbav/documents/80/a8/81/a7/tds_sikkens_autoclear_20_english.pdf (2 coats, 45–60 µm)
- https://www.sunwardhobbies.ca/content/mastering-scale-model-lacquers-hair-level-coats-thinning-ratios-mac-valves-thinner-essentials
- https://www.protolabs.com/services/cnc-machining/cnc-turning/design-guidelines/
- https://protolabs.com/resources/blog/considerations-for-3d-printed-part-orientation
- https://learn.carbon3d.com/process/orientation-and-supports
- https://www.hobbyco.com.au/blogs/blog/gunpla-top-coat-guide-matte-vs-gloss-vs-semi-gloss (mask pegs and sliding faces)
- https://elevatedmaterials.com/carbon-fiber-weaves-what-they-are-and-why-to-use-them
- https://www.bnamodelworld.com/hobby-tools-supplies-sanding-polishing-uschi-uc-4010
- https://adelhelm.de/files/Adelhelm/pdf/construction.pdf (edge radius, industrial)

**Search summary only, page blocked**
- https://www.rvinyl.com/3M-Wrap-Film-Series-2080-Carbon-Fiber-Black-Vinyl (vinyl about 4.5 mil with adhesive)
- https://www.automotiveforums.com/t638256-chrome_spray_test_alclad_ii_vs_spaz_stix_vs_alsa_quot_killer_chrome_quot_.html

Project files read: `docs/vipla/standards/resin-production.md`, `snap-fit.md`, `armor-design-methods.md`, `docs/R&D/08-leg-concept-match.md`, `docs/R&D/figures/runners/RUNNER-NOTES.md`.

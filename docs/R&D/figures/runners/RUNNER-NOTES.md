# Runners and part splitting for robot model kits: research notes (2026-12-21)

Read-only web research. 30 reference images are in this folder; `SOURCES.md` lists each one. Every claim is tagged **[saw]** (I looked at the image), **[source]** (a page says so), or **[inference]** (mine, untested).

**Headline:** real gate, wall, draft and peg dimensions for Bandai or Chinese kits are not published anywhere I could reach. What is well documented is how runners are organised, which gate types are used where, and how colour and layers are split. Published numbers exist for FDM kit cards and resin supports, but none for a resin part printed on a runner frame.

## 1. Numbers table

| Parameter | Value | Context | Source | Confidence |
|---|---|---|---|---|
| Runner thickness | 3–5 mm | Bandai, stated by moulding-team staff | https://www.walkerplus.com/special/fandomplus/article/1153960/ | High |
| Runners per kit | 5–6 (HG); 7 (HG GQuuuuuuX); 13 sheets (RG Nu); 79 (PGU Nu) | Bandai | walkerplus as above; https://hjweb.jp/article/2156959/2/ ; image 02; https://hjweb.jp/article/2582677/ | High |
| Runners with slide moulds | 5 of 7, some sliding from 3 directions | HG GQuuuuuuX | https://hjweb.jp/article/2156959/2/ | High |
| Sheets with under-gates | 8 of 13 (all white, blue, yellow armour sheets and one grey sheet; not the multi-colour A, ABS/PP B, or two grey frame sheets) | RG Nu parts list | image 02 **[saw]** | High |
| Melt / clamp | PS at 220–230 °C; clamp 50–150 t | Bandai Hobby Center | https://monoist.itmedia.co.jp/mn/articles/2601/14/news005_2.html | High |
| Cycle | about 20 s per single-colour runner | Bandai | https://www.inside-games.jp/article/2026/06/27/183661.html | Medium (secondary) |
| Fit control | fit dimensions managed at 0.01 mm level; mould machining unit about 0.001 mm; every fit point tuned by hand on the mould; 4–5 test shots, no soft tool | Bandai, 2009 | https://monoist.itmedia.co.jp/mn/articles/0907/28/news097_2.html | High (dated) |
| Colours per sheet | up to 4 colours or 4 materials in one mould | Bandai multi-colour machine | https://monoist.itmedia.co.jp/mn/articles/2601/14/news005_2.html | High |
| Advanced MS Joint order | PP (about 170 °C) first, then ABS over it (page says 110 °C) | RG | https://ja.wikipedia.org/wiki/ガンプラ | Low (the ABS figure looks wrong) |
| Mould cost | tens of millions of yen per kit; over 100 million for large kits | Bandai | same Wikipedia page | Low–medium |
| Box size (limits runner size) | HG about 29.7 × 18.8 × 6.6 cm; RG 31 × 19 × 8; MG 39 × 31 × 10.5; PG 59 × 39.8 × 17.3; PGU Nu 37 × 59.5 × 38 | hobbyist measurements | https://gundamsblog.net/ガンプラの箱のサイズ ; https://www.dalong.net/reviews/pg/p20/p20_i_e.htm | Medium |
| Joint standard | 3 mm peg and hole | Bandai 30MM, retailer listings | https://www.hlj.com/30mm-customize-material-pipe-parts-multi-joint-bans65017 | Medium |
| Chinese kit scale | Fenrir: 34 runners (the shop's own photo says 32), about 960 parts, 22 bags; Kishin Colada: 40+ runners, 950+ parts | IN ERA+, Earnestcore | https://lascalemodel.com/blogs/gunpla-mecha-news/whats-actually-inside-the-in-era-fenrir-an-unboxing-review | Medium (retailer) |
| Multi-colour without a special machine | one mould holds all runners; stop pins route one colour per run; 10,000 kits in 4 colours = 40,000 shots | Aoshima | https://hjweb.jp/article/1037673/ | High |
| Generic injection rules | draft ≥ 1° cavity side, ≥ 0.5° ribs/bosses; wall 1.5–3.5 mm; rib root ≤ ½ wall | general plastics, **not kit-specific** | https://monoist.itmedia.co.jp/mn/articles/0709/20/news124.html | Low (search summary only) |
| FDM kit-card gate | neck 1.0 × 0.8 mm at the part; arms 0.6 mm (3 layers) on a 1.8 mm card (9 layers) | FDM, 0.4 nozzle | https://github.com/drkostas/3d-card ; https://superhivemarket.com/products/rego-kit-card/docs | High as quoted |
| FDM kit fit | push fit 0.30 mm; pose-holding pivot 0.20 mm; slot +0.1 mm per side | FDM PLA | 3d-card as above; https://3dwithus.com/?p=25774 | Medium |
| Resin support contact | 0.3–0.6 mm on kits sold on supports; tips 0.25 / 0.35 / 0.45 mm light / medium / heavy | MSLA | https://www.model-monkey.com/blank-page ; https://titancraft.com/3d-printing/support-settings-for-miniatures/ | Medium |
| Resin hole shrink | 7 mm hole prints 6.89 mm, 7.03 mm with compensation | Phrozen dental MSLA | https://support-dental.phrozen3d.com/hc/en-us/articles/55840280546201-DS-Slicer-Scaling-Guide | High |
| Resin thin plate | about 3 mm plate: near-vertical, supports on both faces, cured on supports came out flat; 45° curled | Formlabs forum, one user | https://forum.formlabs.com/t/printing-a-rectangle-thin-cuboid-curling-issue/26342 | Medium |
| Resin minimum features | wall 0.4 mm supported, 0.6 unsupported; emboss 0.1 mm; engrave 0.4 mm | generic SLA | https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/ | Medium |

Resin and FDM rows come from a sub-research pass; I did not re-open those pages myself.

## 2. Findings per question

### Q1. Injection runner design

- **Sheet anatomy [saw, images 01, 06, 08].** Rectangular outer frame, a round sprue ring near the centre, cross-bars dividing the sheet into cells, parts hung in the cells by 2–4 gates. A raised plate on the frame carries the sheet letter and kit name. A square tag with the part number sits beside each part.
- **Lettering [saw, image 02].** RG Nu: A multi-colour, B ABS/PP frame, then C1, D, E … L1 by colour, plus SB-13, a sabre runner shared across kits with its unused part crossed out. Each sheet lists colour and material. Suffix digits (C1, I1, L1) exist; reading them as variant markers is **[inference]**.
- **Grouping.** By colour and material first **[saw]**. Within that, layout follows assembly order and space, not resin flow: Bandai says the mould designer arranges parts "with ease of assembly as the basis" **[source, MONOist 2009]**. Frame and armour are on different sheets **[saw]**. Mirrored left/right parts sit side by side **[saw, image 06]**. A Chinese kit is reported as packed "for material efficiency", not by body section, so builders reach for the same sheet across many steps **[source, retailer]**.
- **Gate types.** Bandai's own manual distinguishes the ordinary side gate from the **under-gate**, which enters on the inner or back face and leaves a stub to trim **[saw, image 03]**. PGU Nu uses "basically under-gates"; the designers say this raises mould cost and build time and is only affordable on expensive kits **[source, hjweb]**. RG is described as using cavity, under and wedge gates **[source, Wikipedia]**. **Touch gate** (Entry Grade): parts come off by finger pressure **[saw, image 16]**; no geometry is published.
- **Gate shape [saw, image 08].** A round pad on the runner side (ejector-pin landing, per Aoshima **[source]**), then a taper to a thin tab at the part's edge.
- **Multi-colour runners.** Colours occupy contiguous zones of one sheet **[saw, images 06, 13, 15, 17]**. Patent EP0723847A1 shows how: a spring-loaded dividing pin sits in the runner channel, stops colour A, and is pushed back by colour B, which welds to A around a round boss **[saw, image 21; source, patent text]**. That boss matches the round colour joints visible on real runners **[saw, image 19]**. The same patent shows two colours inside a single part (Fig 12), and PGU armour is moulded two-tone **[saw, image 08]**.
- **System/insert injection.** Pre-assembled frame sections are moulded in place on a plain runner **[saw, image 10]**. On RG Nu this is used only for the fin-funnel hinges **[source, Dalong]**.
- **Slide moulds.** Used for one-piece hollow barrels and cylinders; the runner dips in a U around the part to clear the slide **[saw, images 05, 09]**. Slides were added to reduce part count where a split was hard to assemble **[source, hjweb]**.
- **Switchable gates.** Variant parts are cut into the mould and their runner branch is shut off for kits that do not need them **[source, Wikipedia; saw reviewer's marks, image 04]**. Aoshima uses stop pins the same way to run one colour at a time **[saw, image 24]**.
- **Runner sizes.** No published runner dimensions found. Sheets must fit the box, so roughly under 30 × 19 cm for HG/RG and 39 × 31 cm for MG **[inference from box sizes]**.

### Q2. Part-design rules

- Bandai tunes every peg and hole on the steel after test shots; it does not rely on a nominal clearance **[source]**. Layered parts open gaps from shrinkage and are corrected over repeated test shots **[source, PGU Nu interview]**.
- Mis-assembly is prevented by keying: parts that will not seat upside down (Entry Grade), and notches added to the mould after test shots showed likely errors (HG GQuuuuuuX) **[source]**.
- Entry Grade builds in stacked blocks with very few trapped ("sandwiched") parts, and merges small colour parts into neighbours (the red antenna base is one piece with the camera part) **[source, HOBBY Watch]**.
- Ejector pins and all mould-release features go on the hidden core side; the visible face is the cavity side **[source, Aoshima; saw image 23]**. PGU Nu had so much detail that the mould team struggled to find room for ejector pins **[source]**.
- Draft is checked in CAD with a colour map before tooling **[source, Aoshima]**.
- No source gave kit-specific wall thickness, draft angle, peg diameter or interference.

### Q3. Armour layers and modules

- Build order on PGU is frame → mechanical detail → truss → armour → lights; the Nu follows the same phases **[source]**.
- A single RG leg is dozens of parts: grey frame halves, white outer shells, dark-blue shells, and four small yellow inlays **[saw, image 07]**. An MGEX leg adds three tones of gold frame and small blue inlays **[saw, image 12]**. A PGU torso has frame blocks in the centre and many small blue, red, yellow and white plates around them **[saw, image 11]**.
- PGU Nu uses 3 tones of white and 2 of black on large surfaces to avoid a flat look at big scale **[source]**.
- Chinese kits lean on pre-painted runners (gold, silver) and clear parts over a silver foil layer instead of extra moulded colours **[source, retailer; saw image 25]**.
- How small inlays are retained (peg count, friction or trapped) is not stated by any source. From the breakdown photos the yellow inlays have no visible long pegs, so trapping between shells is likely **[inference]**.

### Q4. 3D-printed runners

- **FDM kit cards** are a mature pattern: flat frame that doubles as a brim, gates in the first layers and thinner than the part, 1–6 gates per part, part numbers on the frame, sheets labelled by body section **[source; saw image 30]**.
- **Resin on a runner** is documented only qualitatively by one Japanese author: a round-section runner loop carries the part on under-gates, slicer supports touch the runner and gates only, never the part **[saw, images 26–28]**. Reasons given: tiny parts lose to film peel force unless joined into one larger piece, and the runner stiffens thin parts **[source]**.
- **Warping:** the same author's thin plate curled; the thicker reprint on dense supports did not **[saw, image 29]**. Formlabs users report near-vertical orientation, supports on both faces and curing on supports as the fix **[source]**.
- **Colour:** printed kits separate colour by sheet (one colour per plate, no multi-material unit needed) **[source]**.
- Bandai itself prints complete prototype runners by stereolithography before cutting steel, and Entry Grade went through 5 printed revisions **[source; saw image 20]**.

## 3. Resin-printed runners vs injection runners

| | Injection | Resin (MSLA) |
|---|---|---|
| Why the runner exists | Resin flow path; cross-section set by flow | Handling, labelling, stiffening, support landing **[inference]** |
| Gate | Sized to fill the cavity; under-gates cost tooling money | Only a mechanical tether; an under-gate is free, so it can be the default **[inference]** |
| Undercuts | Need slides; drive part splits | Free; split for colour, supports and assembly only |
| Draft, sink, ejector marks | Govern every part | Not applicable; replaced by support marks, suction and cure warp |
| Fit | Tuned on the steel | Tuned by offsets and exposure; needs coupons per resin and printer |
| Flat thin plates | Stable | Curl; need orientation, symmetric tethers, cure on the frame |
| Colour | Per sheet, or zones in one sheet | Per sheet (one resin per run) or paint |

## 4. Project `runner-plan.md` compared with findings (my assessment)

I read only `runner-plan.md` and the frame/armour research doc. The plan says it has been superseded by `shell/REPORT.md`, which I did not read, so some gaps may already be closed.

**Confirmed by practice**
- Grouping by colour first, then body region, with right and left adjacent, matches Bandai sheets. Region grouping avoids the complaint made about the Chinese kit.
- One colour per part with colour details as separate parts is how Bandai gets colour separation.
- A separate runner for the long tusks matches how awkward parts get their own sheet.
- Printing whole runners as prototypes is what Bandai does before tooling.
- Ø3 pegs in Ø3.1 holes equals 0.05 mm radial clearance, inside the resin range the sources give (0.05–0.1 mm per side). It still needs a coupon on the project's resin.

**Gaps**
1. **No gate specification.** Nothing on gate type, size, count or which face. Visible gloss-white shells should take under-gates on the inner face.
2. **No runner cross-section.** Bandai's is 3–5 mm thick; the plan gives only a 220 mm width.
3. **No part-numbering convention.** Real sheets carry a letter plate, per-part number tags, colour and material, and the manual opens with a sheet chart.
4. **Rule 5 is an FDM rule.** "One face on the bed, no supports on visible faces" and "tusks lie flat" conflict with resin evidence that flat plates parallel to the platform warp most. The 200 mm tusk is the highest-risk part.
5. **Single-layer shell.** The plan has shell plus pegged colour parts. Reference kits use frame, inner detail, outer shell and trapped inlays, and report gap stack-up as the main fitting problem. The plan has no stack-up allowance or test step.
6. **Every part needs two Ø3 pegs.** That is heavy for small inlays (helmet stripe, forearm bands, discs), which reference kits appear to trap or merge into neighbours.
7. **No mis-assembly keying.** Mirrored left/right parts with identical pegs can be swapped; Bandai keys them.
8. **No shared hardware runner.** Bandai reuses a standard sheet across kits; loose pegs and hinge pins could live on one common runner.
9. **No assembly-phase mapping** from runners to build steps (frame → armour → details).

## 5. Not found / unverified

- Gate width and thickness, runner frame dimensions, wall thickness, draft angles, peg diameters and interference for any Bandai or Chinese kit.
- Touch-gate geometry; any touch-gate or under-gate patent.
- Layered injection (レイヤードインジェクション): only a search summary (a translucent skin layer over a coloured layer); not opened.
- 段落ちモールド, 後ハメ / C-clip designs, peg styles (hex, half-moon, split): nothing usable found.
- Chinese-language sources on 板件 / 水口 / 暗水口 and any Chinese designer interview: Bilibili returned nothing; searches returned only general press.
- JP7462493B2 figures: Google Patents blocked automated access all session.
- Printables / MakerWorld kit-card contest rules: sites block automated reads.
- Minimum gate diameter for resin parts on a runner, and whether such gates survive washing and curing: no source. A starting guess of 0.4–0.6 mm at the part is **[inference]** from support-tip sizes and must be tested.
- The Wikipedia figures (ABS at 110 °C, mould costs) and the generic draft and wall numbers were not checked against a primary source.

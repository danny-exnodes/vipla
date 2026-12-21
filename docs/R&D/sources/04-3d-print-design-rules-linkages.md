> Báo cáo gốc của luồng tra cứu (tiếng Anh, nguyên văn, trích bằng mã từ bản ghi phiên 2026-12-21). Chỉ đọc chữ, không xem ảnh. Xem README.md để biết cách đọc.

# Gunpla-style frames, joints and linked armor for a servo humanoid: sourced numbers and mechanism recipes

The fit and snap-fit numbers are well sourced. The servo-robot shell clearances and Gunpla linked-armor geometry are not: I found no source that publishes them, so those sections are mostly my own derivations, labelled as such.

Source tags used below:
- **[O]** = I opened the page or PDF and read the content.
- **[S]** = search-result snippet only, page not opened; treat as a lead.

No files were created or edited. The Serena boot and checkpoint steps from CLAUDE.md were skipped because the task was web-only and read-only.

## 1. Numbers table

| Parameter | Value / range | Process / material | Source | Confidence |
|---|---|---|---|---|
| Hole/shaft clearance fit | ≥ 0.05 mm allowance | SLA, Formlabs Tough | [O] https://wiki.bitraf.no/w/images/1/1b/Formlabs-white-paper_Engineering-Fit.pdf | High for Formlabs; paper does not say diametral or per side |
| Hole/shaft transition (hand push) | 0.0–0.0375 mm | SLA, Tough | same [O] | High (same caveat) |
| Hole/shaft interference | < 0.0 mm; went in with arbor press at −0.0375 mm, could not be removed | SLA, Tough | same [O] | High |
| Hole/shaft, ductile resin | free clearance at 0.0625 mm; interference at ≤ 0.0125 mm; still joinable at −0.0375 mm | SLA, Durable | same [O] | High |
| Rod/bushing running fit, no play | 0.025 mm on polished steel rod | SLA, Durable | same [O] | High |
| Ball/socket that holds a pose | 0.0–0.2 mm allowance; loose above 0.3 mm; not insertable below 0.0 | SLA, Durable | same [O] | High |
| Ball/socket in stiff resin | could not be inserted by hand | SLA, Tough | same [O] | High |
| Friction, static / kinetic | Durable–Durable 0.32 / 0.14; Tough–Tough 0.77 / 0.2 (stick-slip); Durable–Tough 0.57 / 0.16 | SLA, 100 µm, unlubricated | same [O] | High |
| Layer-grain effect on friction | perpendicular grain: static −43 %, kinetic −11 % vs parallel | SLA, Durable | same [O] | High |
| Hobby MSLA fit, radial gap | 0.05 mm stays put; 0.06 mm moves; 0.07 mm loose with wobble | Elegoo Mars 4 Ultra, RESIONE TH-Tought74 V2 | [O] https://note.com/tibimeka_ws777/n/nb791e6e386e7 | Medium (one hobbyist; consistent with Formlabs) |
| Hinge shaft/socket with metal pin | shaft Ø2.3 mm min around a 0.8 mm brass pin; socket ID 2.42 mm, OD 4 mm min | same | same [O] | Medium |
| Hole for 0.8 mm brass pin | 0.9 mm snug; needing 0.92–0.94 means levelling or washing is off | same | same [O] | Medium |
| Stepped hinge with retaining lip | shaft 4.0 / 2.7 mm; socket 4.12 / 2.82 mm; lip breaks on removal | same | same [O] | Medium |
| Resin ball joint | cracked on assembly and loosened over time; ball Ø4.0–4.5 mm minimum with 0.8 mm pin; author recommends bought POM-type joints (HOBBY BASE PPC-T131) or resin ball in bought socket | same | same [O] | Medium |
| Round shaft in hex hole | 2.0 mm shaft needed +0.01 mm; 3.0 mm shaft needed +0.02 mm | MSLA | [O] https://note.com/tibimeka_ws777/n/n079c7b05caf3 | Low–medium |
| SLA generic clearances | moving parts 0.5 mm; assembly connections 0.2 mm; snug/push fit 0.1 mm | SLA | [O] https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/ | Medium (conservative) |
| SLA minimum walls | supported 0.4 mm; unsupported 0.6 mm; hollow shells 2 mm | SLA | same [O] | Medium |
| SLA minimum hole | 0.5 mm (table) vs 0.8 mm (body text): the page contradicts itself | SLA | same [O] | Low |
| SLA details / drain holes | emboss ≥ 0.1 mm; engrave ≥ 0.4 mm wide and deep; drain hole ≥ 3.5 mm | SLA | same [O] | Medium |
| Snap-fit nominal clearance | FDM 0.5 mm; SLA/SLS/MJF 0.3 mm | per process | [O] https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/ | Medium |
| Cantilever root fillet | ≥ 0.5 × root thickness | any | same [O]; also Fictiv [O] | High |
| Cantilever minimums | root ≥ 1 mm thick; overhang ≥ 1 mm; clip width ≥ 5 mm | stated for MJF | same [O] | Medium (5 mm is impractical at 1/100; scale by the strain formula) |
| Snap build direction | avoid cantilevers built along Z; if unavoidable, halve allowable strain | FDM and SLA | Hubs [O]; [O] https://www.fictiv.com/articles/how-to-design-snap-fit-components | High |
| Allowable strain (Fictiv) | PLA 4–8 %; ABS 7 %; Nylon 4–15 %; "ABS-like" 20–40 %; VeroWhite 10–25 % | printed | Fictiv [O] | Low: the photopolymer figures look like elongation at break, not design allowables (my judgement) |
| Allowable strain (Bayer, moulded, 23 °C, single join) | PC 4 %; high-heat PC 4 %; PC/ABS (Bayblend) 2.5 %; PC blend (Makroblend) 3.5 %; glass-filled PC 2.0–2.2 % | injection moulded | [O] https://fab.cba.mit.edu/classes/S62.12/people/vernelle.noel/Plastic_Snap_fit_design.pdf | High for moulded; use as an upper bound for prints |
| Repeated-assembly derating | use 60 % of the single-join strain | moulded | same [O] | High |
| Cantilever strain | ε = 1.5·t·Y / (L²·Q), Q = 1 for a rigid wall | any | Fictiv [O] | High |
| Tapered beam gain | thickness tapering to h/2 at tip: y = 1.09·ε·l²/h, over 60 % more deflection than constant section | any | Bayer [O] | High |
| Mating force vs ramp | W = P·(μ + tan α)/(1 − μ·tan α); 90° return angle cannot be released | any | Fictiv [O] | High |
| Friction for snap maths | PC on PC µ = 0.50 × 1.2 = 0.6 | moulded | Bayer [O] | High |
| FDM clearance per side | free 0.20–0.30 mm; press 0.05–0.10 mm; snap interference 0.10–0.15 mm | FDM PLA, Bambu | [O] https://www.42prints.com/blog/friction-fit-tolerance-stack | Medium (vendor blog) |
| FDM stack-up | about ±0.05 mm per part in XY; about 1° rotational play per joint; PETG +0.05 mm; ironing removes about 0.05 mm | FDM | same [O] | Medium |
| FDM action-figure joints | friction 0.2–0.3 mm; sliding 0.3–0.5 mm; press 0.1–0.2 mm; print-in-place 0.2–0.4 mm | FDM PLA/PETG | [O] https://www.flashforge.com/blogs/news/how-to-3d-print-action-figures | Medium |
| Resin "injection-like" fit | 0.05–0.1 mm (page attributes it to Siraya Tech) | resin | same [O] | Low–medium (second-hand) |
| Parametric ball-socket defaults | tolerance 0.1 mm (range 0.05–0.2); socket wall 2 mm (range 1.5–3) | build123d library | [O] https://b3dkit.readthedocs.io/en/latest/ball_socket/ | Medium |
| Snap-pin sizes (length / Ø / snap / nub depth / thickness / preload) | tiny 4 / 2.5 / 0.25 / 0.9 / 0.8 / 0.10; small 6 / 3.2 / 0.40 / 1.2 / 1.0 / 0.16; medium 8 / 4.6 / 0.45 / 1.5 / 1.4 / 0.20; standard 10.8 / 7 / 0.50 / 1.8 / 1.8 / 0.20; default clearance 0.2 | FDM-oriented | [O] https://github.com/BelfrySCAD/BOSL2/wiki/joiners.scad | High as library defaults |
| Knuckle hinge defaults | knuckle Ø4; pin Ø1.75; gap 0.2; print-in-place cone 45° | FDM-oriented | [O] https://github.com/BelfrySCAD/BOSL2/wiki/hinges.scad | High as library defaults |
| Printed shaft as axle | 2.9 mm printed shaft in a 3 mm hole caught on layer steps; 2 mm and 3 mm brass pipe ran smoothly | FDM delta | [O] https://figrobokoubou.com/blog-entry-91.html | Medium |
| Thin printed structure under actuator load | two 2 × 3 mm columns bent | FDM | same [O] | Medium |
| Threaded insert hole, M3 | SLA 4.1–4.2 mm; MJF 4.2–4.3 mm; boss about 6 mm, wall ≥ 1.5 × insert Ø | SLA / MJF | [O] https://jlc3dp.com/blog/threaded-inserts-3d-printing | Medium; no M1.4–M2.5 data on the page |
| Insert method in resin | press-fit plus epoxy; heat-set risks cracking | SLA | same [O] | Medium |
| Screw and cable allowance on a servo frame | 0.2–0.8 mm, found in 0.2 mm steps; M2 × 6 screws | FDM PLA | [O] https://nyabot.hatenablog.com/entry/2020/06/03/160515 | Medium |
| Ratchet pitch precedent | 24 teeth = 15° steps (toy construction patent US 7,980,912) | moulded | [S] https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7980912 | Low (snippet) |
| Magnet pocket | Ø + 0.2 to 0.3 mm; depth = thickness (+0.3–0.4 if glued); example 6 × 3 magnet gives 6.30 × 3.30 pocket | FDM | [S] https://all3dp.com/2/how-to-embed-magnet-in-3d-print/ | Low (snippet, FDM only) |
| Tough-resin blend ratio | 10–30 % flexible-tough resin in ABS-like, 20 % typical | MSLA | [S] https://ageofminiatures.com/siraya-tenacious-review/ | Low (snippet) |

Where sources disagree:
- **Resin clearance.** Formlabs and the MSLA hobbyist put working fits at 0.02–0.07 mm. Hubs says 0.1–0.5 mm. The Hubs values are generic "will not fuse" numbers; the small ones are tuned fits on a calibrated printer.
- **Per side or diametral.** The hobbyist's numbers are radial: a 2.30 mm shaft goes in a 2.42 mm socket. Formlabs does not say which it means.
- **3 mm peg standard.** I found no published 3 mm peg and hole values for Gunpla-style printed kits.

## 2. Mechanism recipes

All geometry here is my derivation unless marked sourced. Convention: hinge axis at O, link A (e.g. thigh) fixed along +x, link B (e.g. shin) rotated by bend angle θ.

### 2.1 Pin-in-slot slider (armor plate slides on a rail as the joint bends)
- **Description.** The plate rides a straight rail on A. A pin on B at radius r and phase φ₀ engages a slot in the plate.
- **Straight slot perpendicular to the rail (scotch yoke).** s(θ) = r·cos(φ₀+θ), so stroke Δs = r·[cos(φ₀+θ) − cos φ₀]. This cosine form matches the slotted-link relation x = r − r·cos θ from the lab sheets in [S] https://uomustansiriyah.edu.iq/media/lectures/5/5_2021_12_20!09_57_02_AM.pdf.
- **Slot length.** At least r·(max sin − min sin over the range) + pin Ø + clearance.
- **Arbitrary travel law s(θ) (cam groove).** Groove centreline in plate coordinates: g(θ) = ( r·cos(φ₀+θ) − s(θ), r·sin(φ₀+θ) ).
- **Pressure angle.** tan α = |r·sin(φ₀+θ) + s′(θ)| / |r·cos(φ₀+θ)|. Keep α small; about 30° is the usual cam rule of thumb, which I did not source here.
- **Dwell.** For "nothing moves until 45°, then slide", make the groove an arc of radius r about O for the dwell segment.
- **Pros.** One moving part, any travel law, self-locating.
- **Cons.** Friction rises steeply with α. The groove weakens the plate.
- **Failure modes.** Jams where φ₀+θ nears ±90° (cos → 0). A resin pin shears; use a 0.8–1 mm metal pin, per the brass-pin practice in the tibimeka note. Layer steps in the groove catch the pin; orient the grain perpendicular to travel, per Formlabs' friction finding.

### 2.2 Pin-in-slot swing flap (inverted slider-crank)
- **Description.** The flap pivots on A at P = (d, 0) and has a radial slot. A pin on B at radius r drives it.
- **Geometry.** Flap angle ψ = atan2( r·sin θ, r·cos θ − d ). Pin position along the slot ρ = √(r² + d² − 2·r·d·cos θ).
- **Pros.** Amplifies the angle when the pin passes near P.
- **Cons.** Very nonlinear.
- **Failure modes.** As ρ → 0 the flap becomes undefined and whips. Keep ρ_min at least a few pin diameters.

### 2.3 Four-bar flap (cover swings as a function of the hinge angle)
- **Description.** Ground r₁ = O→P on A, input r₂ = O→R on B, coupler r₃ = R→Q, output r₄ = P→Q (the flap).
- **Sourced position solution** (Williams, Ohio University notes, [O] https://people.ohio.edu/williams/html/PDF/NotesBook3011.pdf):
  - E = 2·r₄·(r₁·cos θ₁ − r₂·cos θ₂)
  - F = 2·r₄·(r₁·sin θ₁ − r₂·sin θ₂)
  - G = r₁² + r₂² − r₃² + r₄² − 2·r₁·r₂·cos(θ₁ − θ₂)
  - t = (−F ± √(E² + F² − G²)) / (G − E), and θ₄ = 2·atan(t). The two signs are the open and crossed branches.
- **Sourced checks.** Transmission angle µ = |θ₄ − θ₃|, ideal 90°, zero transmission at 0° or 180°. Grashof: L + S < P + Q. The case L + S = P + Q can jump branches.
- **Pros.** Pin joints only, low friction, large flap angles from small hinge angles.
- **Cons.** Needs depth for the coupler. Four pin clearances add up to visible flap rattle.
- **Failure modes.** Toggle (E² + F² − G² → 0) inside the servo range stalls the servo or snaps a link. Sweep θ in code and assert the discriminant stays positive and µ stays within about 40–140°.

### 2.4 Parallelogram link (plate keeps its orientation while translating on an arc)
- **Description.** A four-bar with r₁ = r₃ and r₂ = r₄. The coupler stays parallel to ground. Mount the plate on the coupler.
- **Geometry.** Plate displacement = r₂·(cos θ − cos θ₀, sin θ − sin θ₀).
- **Use.** Skirt or shoulder plates that lift clear without tilting.
- **Failure mode.** This is the L + S = P + Q case, so it can flip to the anti-parallelogram when the links go collinear. Add a stop before then.

### 2.5 Half-angle kneecap on a single-axis joint (kite bisector)
- **Description.** Pin T on A and pin S on B, both at radius a from O. Two equal links of length b join them at a common pin C. C rides a radial slot in a kneecap that pivots on O.
- **Geometry.** By the symmetry of kite O-T-C-S, OC bisects ∠TOS, so the kneecap sits at exactly θ/2. With γ = ∠TOS: OC = a·cos(γ/2) + √(b² − a²·sin²(γ/2)).
- **Slot travel.** OC(γ_max) − OC(γ_min).
- **Pros.** Exact bisection, pin joints only.
- **Cons.** Five pins in a small space. Needs b > a·sin(γ_max/2) with margin.
- **Failure mode.** Binds near γ = 180° when b is close to a.

### 2.6 Geared double hinge (double-jointed knee, middle block at half angle)
- **Description.** The middle block carries two parallel axes a distance c apart. A gear sector fixed to A is centred on axis 1 and one fixed to B on axis 2. They mesh.
- **Geometry.** Relative to the block, R_A·α = R_B·β and θ = α + β. With equal radii (c = 2·R) α = β = θ/2. In general α = θ·R_B/(R_A + R_B).
- **Precedents.** Orthopaedic bicentric geared hinges exist. One double-joint hinge patent reportedly uses a 1:2 radius ratio, range 1:1.5–1:3: [S] https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7328484.
- **Servo consequence (inference).** A servo on one axis turns α while the joint turns 2α, so servo torque is twice the joint load torque. Without the gear coupling the second axis is an uncontrolled degree of freedom.
- **Not exact.** A crossed-link (anti-parallelogram) coupling does not give equal angles in general.
- **Failure modes.** Tooth skipping if module is too small. Backlash shows as knee wobble. Resin teeth chip; the Formlabs paper favours ductile, low-friction resin for gears.
- **Gunpla practice.** Reviews describe staged motion, not a true bisector: thigh armor slides as the knee nears the first 90°, knee armor and rear panels move near full bend. These are [S] https://www.toy-people.com/en/?p=117596 (page returned 403) and [S] http://babytheendgunpla.blogspot.com/2010/08/js-gunpla-rg-rx-78-2_25.html.

### 2.7 Shingled or telescoping plates
- **Bare frame to cover.** Arc exposed on the outside of a bend at shell radius R is R·θ (radians). Example: R = 12 mm, θ = 120° gives 25 mm. With n overlapping plates each must uncover R·θ/n plus an overlap margin.
- **Flexion-side collision.** Two square shell edges a gap g apart at radius R touch at θ = 2·atan(g / 2R). For 90° of bend, g = 2R. Hence chamfered edges, a retracting plate (2.1), or an edge cut on an arc about the hinge axis.
- **Rail clearance.** Use Hubs' 0.5 mm moving-part value for a first print, then tighten toward 0.06–0.1 mm radial (MSLA hobbyist data).
- **Failure modes.** Paint or uncured resin in rails. Plates wedge if guided length is under about 1.5–2 × width (general slider rule, unsourced).

### 2.8 Spring or elastic-return flap with one-way push
- **Description.** A lobe on B pushes a flap that pivots on A. A torsion spring, elastic thread or magnet returns it.
- **Geometry.** Same as 2.2 for the push phase.
- **Pros.** No bind if blocked. The flap moves out of the way and returns by spring, so it does not load the servo at end stops.
- **Cons.** Spring force is a constant servo load. Resin flexures creep, so use a metal spring or elastic.
- **Precedent.** An Iron Man Mk IV builder notes the articulating shoulder piece does not return on its own and is pushed back by the neighbouring armor: [S] https://www.therpf.com/forums/threads/iron-man-mark-iv-stand-in-design-for-asoe-project-torso-build-26-gauge-steel.200542/page-4.

### 2.9 Magnet-held floating armor
- **Description.** The plate sits on a magnet pair with a shallow locating cone or rail and is displaced by contact.
- **Pros.** Zero linkage volume, tolerant of collisions.
- **Cons.** Position is not a function of angle. Adds mass at the limb end.
- **Numbers.** Only the FDM pocket values in the table. I found no magnet force or size data for this use.

### 2.10 Ratchet or detent joints (hand-posed parts)
- **Holding torque (inference from Fictiv's sourced formula).** T ≈ r·P·(μ + tan α)/(1 − μ·tan α), where P is the flexure's radial spring force and α the tooth flank angle.
- **Flexure sizing.** Use ε = 1.5·t·Y/L² with Y = tooth height. Example: L = 6 mm, t = 0.8 mm, ε = 2 % gives Y = 0.60 mm.
- **Strain budget.** PLA at the low end of Fictiv's 4–8 %, halved for Z build, gives about 2 %. Apply Bayer's 60 % rule for repeated cycling.
- **Ready-made geometry.** BOSL2 has `hirth()` face splines and `snap_pin()`.
- **Failure modes.** Resin detent arms fatigue and crack. Tooth tips round off, so torque drops.

## 3. Servo-robot shell lessons

Sourced facts:
- **Bandai Zeonic Technics Zaku II.**
  - 17 servos, SmartBridge board with gyro and Bluetooth, NiMH pack: [O] https://www.gundamkitscollection.com/2019/10/p-bandai-zeonic-technics-robotics-and.html.
  - Three servos per arm and five per leg, no wrist servos, limited head and neck range, parts made by Kondo: [O] https://dev.to/hiromichinomata/learn-biped-robot-by-zaku-zeonic-technics-2k70.
  - The same build log says servo size dominates the look at small scale, and that frequently opened parts such as the backpack use many screws.
  - About 30 cm and 1.1 kg comes from a retail listing [S].
- **MG Gundam Mk-II motorised by a hobbyist** ([O] https://gumpla.jp/mg/25269312).
  - 15 joints with ultra-small RC aircraft servos; joints rebuilt from square plastic pipe to cut weight.
  - Wires exit the back and run to an Arduino in the base, painted grey.
  - Servo bodies still protrude from the legs.
  - The builder names low servo force and speed, and wiring complexity, as the main problems.
- **Hobby multi-leg robot** ([O] nyabot link above).
  - Servo-holding frame and exterior cover are separate parts.
  - Wiring runs in a gap between cover and servo (no figure given).
  - The output shaft is supported on the far side by a Chicago screw to stop wobble.
  - Hex-shaped screw holes print without support.
- **Yokohama RX-78F00.** 24 degrees of freedom excluding hands, about 18 m, externally supported: [O] https://monoist.itmedia.co.jp/mn/articles/2012/01/news018.html. FRP exterior of 200+ parts, 25 t, 900 cables comes from [S] https://www.cinematoday.jp/news/N0117789. Nothing on armor gaps in what I could open.
- **Robosen.** 27 servos is the official figure for flagship Optimus Prime: [S] https://www.robosen.com/us/flagship-fallen-leader-optimus-prime. Owners report servo leads on plug connectors and about 30 screws to reach them: [S] https://www.tfw2005.com/boards/threads/robosen-optimus-prime-codes.1222254/page-6. FCC internal photos exist but I did not view them: https://fccid.io/2ATNWOP40/Internal-Photos/Internal-Photo-5145878.

Inference for a 23 × 12 × 28 mm bus-servo frame:
- Keep the frame and the shell as separate parts, with the shell clipped to the frame and never to the servo case.
- Support the output axis on both sides with an idler pin opposite the horn.
- Leave a cable channel between servo and shell and route the bus cable across each joint close to the axis, with a service loop sized for the full range.
- Budget shell clearance from the stack-up, not a single gap. About ±0.05 mm per part and about 1° of play per joint (42prints, FDM) add up along a limb.
- Use the collision formula in 2.7 to decide where a fixed gap is acceptable and where a moving plate is needed.
- Any linkage-driven armor adds servo load. Check worst-case pressure and transmission angles in code across the full range.

## 4. Material and process notes

- **Resin choice (sourced).** Interference fits need a higher-elongation resin. Stiff tough resin gave stick-slip and a ball joint that could not be assembled. Low-friction ductile resin worked for balls, bushings and gears. For long-life motion Formlabs recommends off-the-shelf Delrin bushings embedded in the printed part. (Formlabs [O].)
- **Lubricant (sourced).** Mineral oil, or silicone-based grease, which lasts longer without going sticky. (Formlabs [O].)
- **Loosening.**
  - Resin ball joints cracked and loosened in the MSLA hobbyist's tests (tibimeka [O]).
  - Loosening is reported even on unhandled FDM models. Fixes proposed there are PETG, split spring sockets and an adjustment screw: [O] https://forum.bambulab.com/t/the-dolls-spherical-joints-will-loosen-over-time/83378.
  - A Printables listing warns PLA ball joints creep loose: [S] https://www.printables.com/model/350399-ball-socket-joint-tubing.
  - A Japanese modelling Q&A says resin bearings loosen quickly and should be sleeved with plastic pipe: [S] https://hjweb.jp/article/1072262/.
- **Metal axes (sourced).** 0.8 mm brass rod in MSLA hinges; 2–3 mm brass pipe as a smooth axle where a printed shaft caught.
- **Tightening (sourced, FDM article).** Thin superglue or clear nail polish on the peg; file or ream if tight; metal pins or screws at high-wear joints. (Flashforge [O].)
- **Inserts.** Press-fit plus epoxy in resin. The pages I opened had no M1.4–M2 data. A separate guide lists a 3.2 mm hole for M2 heat-set inserts, not resin-specific: [S] https://lyramaker.com/guides/heat-set-inserts/.
- **Peg orientation.** FDM: the peg axis should lie in the XY plane (Flashforge [O]). Snap arms should not be built along Z (Hubs, Fictiv [O]). For resin I found only the Formlabs grain-direction finding, no peg-specific rule.

## 5. Open-source parametric libraries

| Library | URL | License | Provides |
|---|---|---|---|
| BOSL2 (OpenSCAD) | https://github.com/BelfrySCAD/BOSL2 [O] | BSD-2-Clause | `hinges.scad`: `knuckle_hinge` (including print-in-place), `living_hinge_mask`, `snap_lock`, `snap_socket`. `joiners.scad`: `snap_pin`, `snap_pin_socket`, `rabbit_clip`, `dovetail`, `half_joiner`, `hirth`. Also `gears.scad`, `sliders.scad`, `screws.scad`, and a global `$slop` fit parameter. The `snap_pin` geometry derives from CC BY-SA Thingiverse pins, per the wiki. |
| b3dkit (build123d), formerly fb-library | https://b3dkit.readthedocs.io/en/latest/ball_socket/ [O]; repo https://github.com/x0pherl/fb-library [S] | MIT per PyPI [S] | `BallMount` and `BallSocket` with tolerance and wall-thickness parameters, plus split, snap and fasten utilities [S]. |
| build123d | https://github.com/gumyr/build123d [S] | Apache-2.0 [S] | CAD kernel with a joint/assembly API; no ready-made figure joints confirmed. |
| JointSCAD | https://github.com/HopefulLlama/JointSCAD [S] | not checked | Dowel and mortise-and-tenon joints; no ball joints. |
| drysdam/blueprints `ball-joint-linkage.scad` | https://github.com/drysdam/blueprints/blob/master/3D/openscad/ball-joint-linkage.scad [S] | not checked | Ball and socket modules, default clearance 0.25. |
| Printables parametric hinge | https://www.printables.com/model/307580-parametric-hinge [S] | not checked | Butt hinge; author notes 7+ knuckles may need ≥ 0.4 clearance. |

I found no Blender add-on, and no CadQuery library dedicated to figure joints.

## 6. Not found / unverified

- **Mecha-kit designers.** No tolerance guidance from Soozafone, Toymakr3D, 3DXM or similar; searches returned none. The MakerWorld Kit Crafters kits (snap-fit, PLA, no glue) came up but publish no numbers [S].
- **3 mm peg standard.** No hole and peg diameters for resin vs FDM. Extrapolating from the table is inference only.
- **Ball joints.** No ball-to-socket wrap ratio or slit dimensions. No C-clip interference figures.
- **Ratchets.** No tooth angle or flexure dimensions for printed ratchets. Cults3D pages returned 403.
- **Photopolymer strain limits.** No trustworthy allowable-strain values for ABS-like or tough resin, and none for PETG.
- **Bandai linked armor.** No slot or link geometry. Review descriptions are snippet-level only.
- **Servo-robot shells.** No clearance or shingling numbers for Zeonic Technics, Robosen, Kondo KHR, Hiwonder or UBTech. Servo model for the Zaku not confirmed. No Yokohama armor-gap talk found. The Sazabi (17 servos) and ZZ (23 servos) article returned 403; anaheim-labo.com and topiblo.com timed out.
- **Other mechanisms.** No prosthetic or exoskeleton knee-cover write-up and no animatronics reference with usable geometry. The Google Patents page for the bicentric hinge returned 503.
- **Hardware.** No M1.4–M2 screw, shoulder-bolt, silicone or PE bushing data. No magnet sizing for resin.
- **Process deviation.** The Formlabs SLA design-guide URL returned 404, so SLA minimums come from Hubs only.
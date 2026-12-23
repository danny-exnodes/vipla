# Servo drive for a stand-mounted display frame (research, 2026-12-22)

Tags: **[D]** manufacturer data opened · **[S]** search excerpt only, page refused or not opened · **[C]** my calculation · **[I]** inference. Image numbers refer to this folder; see `SOURCES.md`.

## 1. Numbers

### Servos (torque in kg·cm; 1 kg·cm = 0.098 N·m)

| Model | Case L×W×H, mm | g | Stall | Rated | Stall A | s/60° | Shaft / gears | Price |
|---|---|---|---|---|---|---|---|---|
| STS3032 [D1] | 23×12×27.5 (31.9 with spline; ears 32) | 20.6±1 | 3.5 @4.8 V; 4.5 @6 V | 1.15; **1.5** | 1.0; 1.2 | 0.11; 0.09 | 25T Ø4.95, copper+steel, bearings, 360° magnetic | $40–61, ¥4,862 [S] |
| SCS0009 [D2] | 23.2×12.1×25.25 (28.45 with spline) | 13.2±1 | 1.89 @4.8 V; 2.3 @6 V | 0.65; **0.75** | 0.8; 1.0 | 0.125; 0.10 | 20T Ø3.95, copper+steel, no bearing, 300° pot | $9.00 [D3]; SC09 $8.99 [D4] |
| **SC-2304** [D5] | 23.5×**8**×23.4 (26.8 with spline; ears 29.5) | 17±1 | 3.2 @6 V | **1.05** | 1.2 | 0.078 | 15T Ø3.9, metal, bearings, 270° | ? |
| SC-2332 [D6] | 23×12×27.5 | 26 or 20 | 4.5 @6 V | 1.5 | 1.2 | 0.09 | as STS3032, 300° | ? |
| ST-3036-C001/C002 [D7] | 32×12×27.5 (with ears) | 17.7 | 4.5 @6 V | ? | ? | 0.09 | steel, plastic case; C002 double shaft | ? |
| SC-0017 [D8] | 29.8×12×29.6 | 17.7±2 | 6.2 @7.4 V | 2.07 | listed 0.4 | 0.105 | 25T Ø5.9, metal | ? |
| SC-0018 [D9] | 29×13×29.2 | 19.5±2 | 7.5 @7.4 V | 2.5 | listed 0.4 | 0.142 | 25T Ø5.9, metal | ? |
| SC-0043 [S] | 20.3×8.5×19.39 | 6.6±0.5 | 2.2 @6 V | 0.7 | 0.9 | ? | 270° | ? |
| SC-0002 [S] | 16.05×8.2×17 | 4.8±0.5 | 0.7 @6 V | 0.23 | 0.4 | ? | 270° | ? |
| XL330-M288 [D10] | 20×34×26 | 18 | 0.52 N·m @5 V (≈5.3) | – | 1.47 | 103 rpm | plastic gears | ? |
| FS0403, analog PWM [D11] | 20×8.3×19.3 | 4.3 | 0.7 @6 V | – | 0.6 | 0.08 | plastic | ? |
| N20 298:1 HP [D12] | 10×12×26 + 10 shaft | 9.5 | 4.0 (extrapolated) | – | 1.6 | 100 rpm | metal, no position sensor | ? |
| PQ12 linear [D13] | 20 stroke; 47.5 closed [S] | 15 [S] | lifts 8 / 12 / 20 N | – | – | 28 / 15 / 10 mm/s | 0.25 mm backlash | ? |

**Disagreements**
- STS3032 height: the drawing gives 27.5 for the case; sellers quote 28.5, which equals 31.9 − 3.4 (top of the boss). The table in the same datasheet lists "32×12×27.5", which includes the ears.
- STS3032 shaft: the drawing shows one shaft. C036 is double-shaft, C001 single [D7]. Order by suffix.
- SCS0009 is called "dual-shaft" in the SC09 leaflet, but its drawing shows no rear output. Check a sample. Rated torque is 0.75 [D2] or 0.7 [D4].
- SC-2332: 26 g on its product page, 20 g in the Feetech listing.
- SC-2304: 17 g; the PWM version FT2304M in the same case is listed at 11 g [S].
- SC-0002: another seller says 2 g [S].
- SC-0017/0018 stall current (0.4 A) looks too low for the torque. Do not size wiring from it.
- "SCS2332" is real (SC-2332). I did not find an "STS3095".

**This replaces the frame's assumed servo values:** shaft offset from case centre is 5.79 mm (STS3032), 5.7 (SCS0009), 5.85 (SC-2304). The STS3032 metal horn is Ø18×2, 4.5 total, 8×M2 on a Ø12 circle, so **a 6 mm crank radius is available without a custom horn** (image 02). Backlash is ≤0.5° for both servos.

### Leg loads hanging from a stand [C]

T = Σ mᵢ·g·dᵢ·sin θ, with θ from vertical. Straight hanging leg = 0; limb horizontal = maximum.
Inputs: frame volumes × 1.15 g/cm³, all 54.5 g of leg armour placed below the knee (conservative), two SCS0009 below the knee, centre-of-mass distances estimated.

| Joint | Mass moved | Worst static torque |
|---|---|---|
| Knee, shin horizontal | ~113 g | **~1.0 kg·cm** |
| Hip pitch, straight leg horizontal | ~151 g | **~2.0 kg·cm** (~1.75 at 60°) |

The knee is inside STS3032 rated torque. The hip exceeds it at a held high kick, though it is under half of stall: limit the hold time or add a spring. Acceleration and friction are not included.

## 2. One servo, two knee pivots

Pivot A joins thigh and block, B joins block and shin, spaced D apart. α = block relative to thigh, β = shin relative to block, knee θ = α + β.

- Rolling contact: θ = (1 + r_shin/r_thigh)·β, where the radii are those of the two surfaces. Equal radii give α = β = θ/2 [1][2].
- **If the servo turns the block, it moves half the angle and needs twice the torque: T_block = 2·T_knee/η** [C, virtual work]. A linkage must win that back.

| Coupling | Behaviour | Verdict at 12 mm spacing |
|---|---|---|
| **Meshed sectors** | Exactly 1:1, D = 2r. Used in knee braces; the thesis warns that teeth wear faster than a plain hinge unless well housed [3]. Patent precedents [4][5]; images 09–11 | **Best.** m0.5, 24T, r = 6 gives D = 12. One mesh only |
| **Crossed rod (antiparallelogram)** | Rolls on ellipses, near-circular over a limited range; paper reports <0.05 mm error over ±45° at r = 40 [6]; images 15–16 | No teeth, but not 1:1: with 3 mm cranks and D = 12, a 45° block turn gives 38° or 56° of shin by direction [C] |
| Parallel rod, or open belt over equal pulleys | Keeps the shin **parallel** to the thigh | Wrong as a coupler (a belt would have to be crossed); useful for keeping a foot level |
| Crossed cables | DRACO 3 and the KIT exoskeleton hold rolling joints with cables [1][2]; KIT uses two 1.2 mm steel cables | Low backlash, but needs tensioners; poor for a kit |

Uncoupled, two pivots are two degrees of freedom: one servo cannot control both, so the shin sags unpredictably.

## 3. Remote drive over 40–60 mm

| Drive | Backlash | Space | Resin | Comment |
|---|---|---|---|---|
| **Pushrod / four-bar** | Pins only: 0.05 mm at r = 10 ≈ 0.3° per pin [C] | One rod, one plane | Good with metal pins | ToddlerBot uses it for knee and neck pitch, "usually <160°" [7] |
| Gear train (now) | Adds per mesh: 5 gears = 4 meshes ≈ 2°, 6 gears ≈ 2.5° at 0.05 mm each [C] | Ø12 discs all along the limb | Tooth wear | Keep single meshes only |
| 2GT / MXL belt | Low; 2GT is lower than MXL [8] | 12T minimum at ≤900 rpm [9] = Ø7.6 / Ø7.8 pitch [C]; 2GT stocked from 4 mm wide [S] | Pulleys printable | Second choice; full rotation possible; needs tensioning |
| Bowden | Friction grows as e^(μθ) with bend angle [S] | Smallest | Fair | Use for light parts only (hands, eye shutters) |
| Worm | Self-locking, slow | Extra shaft | Poor | Skip; a stand does not need locking |

Warning from Disney: a first leg with fully printed links **without bearings** suffered large friction, brittle links and unpredictable error; version 2 used carbon tubes and bearings [10]. Pollen's hand drives fingers from SCS0009 servos through short ball-jointed rods (image 20) [11], the closest precedent at our scale.

**Worked knee linkage [C]:** centres 40 mm, 6 mm servo crank, 9 mm block arm. Block ±27.5° (knee 0–110°) needs servo about ±45°, ratio 1.5–1.84. Servo torque = 2/1.5…2/1.84 = **1.1–1.33 × T_knee**, or about 1.1–1.35 kg·cm plus friction: just inside STS3032 rating. A 12 mm arm on a 6 mm crank reaches dead centre and fails.

**Rod size [C, handbook moduli]:** crank force is 25 N at rated and 74 N at stall. Buckling load at 60 mm: brass Ø1.5 = 68 N, **brass Ø2 = 215 N**, resin Ø3 = 22 N, resin Ø4 = 69 N (E = 2 GPa assumed). Use Ø2 metal and hide it in a resin "piston" sleeve.

**Layouts to study:** ToddlerBot (0.56 m, 3.4 kg; image 18) is the nearest in size. Disney's leg puts five of six servos at the hip (image 19). Berkeley Humanoid Lite (0.8 m, 16 kg) has direct cycloidal joints, which suits us less [12]. I did not inspect CAD for Poppy, Open Duck Mini, OP3 or Kondo.

## 4. Thigh slide driven by the knee

Rod pivot at radius e from the driving axis, rod length L, start angle φ₀:
- x(φ) = e·cos φ + √(L² − e²·sin² φ); stroke s = x(φ₀) − x(φ₀ + θ).
- Sensitivity ds/dφ ≈ e·sin φ: maximum at 90°, zero at dead centre.
- Largest stroke for a sweep θ centred on 90° ≈ **2e·sin(θ/2)**. For 110°: e = 6 → 9.8 mm; e = 8 → 13.1; e = 12 → 19.7.
- The block turns only half the knee angle, so **anchor to the shin side** for more travel.
- A pivot sweeping symmetrically across the axis line gives zero net stroke (slides out, then back).

**Conflict with the existing plan:** `slide_layer_calc.md` asks for up to 40.5 mm of thigh-armour travel. At 90° of knee that needs e ≈ 29 mm, which does not fit. Use 8–13 mm visible slide and solve the rest with armour shape or overlapping plates.

**No-jam rule:** binding limit is arm/guide length = 1/(2μ), so **L_guide ≥ 2·μ·a** (a = offset of the force from the guide). "2:1" is the case μ = 0.25; most modern bearing materials are 0.1–0.25 [13]. igus gives the same 2:1 rule and says a stronger motor cannot fix it [14]. I found no measured resin-on-resin μ. With a = 8 mm: 4 mm is the bare limit; use ≥12–16 mm [I]. Prefer two Ø2 metal rods.

**Clearance:** Formlabs Durable bushings ran smoothly on a polished steel rod at 0.025 mm; Tough shafts were free from 0.05 mm [15]. That is one maker's printer: print a gauge first.

## 5. Stand

- Action Base 1 ships several connectors, and the MG RX-78-2 has its own piece under the **waist** (image 25) [16].
- Zeonic Technics (17 servos) is shown in dock-style bays with a structure behind the robot (images 23–24) [17]. The photos do not show whether the dock carries weight.
- A supported animatronic patent moves driver, computers, electronics and batteries into the support, joined by a yoke [18].
- I found no drawing of a commercial figure stand with wiring through the post.

**Proposal [I]:** a keyed metal tube or square bar into the **pelvis from behind**, because hips, waist and legs then all move freely. The bus needs only 3 wires. Put supply, controller and fuse in the base, feed power to pelvis and chest separately, and use one connector at the pelvis. This frees the torso from battery and board. Size the supply from measured current: 20 servos at about 1 A stall is a 20 A worst case. The post must resist tipping with both legs raised.

## 6. Servo placement

- **At the joint:** simplest; hip, shoulder, waist.
- **Flat in the thigh:** the review notes the thigh usually has room for the knee actuator and transmission [19].
- **Coaxial with the limb:** yaw joints; ToddlerBot adds 1:1 spur gears so a separate bearing takes the load [7].
- **Two in the torso with bevel gears:** waist yaw + roll [7].

## 7. Recommendation per joint (all inference; prototype before freezing)

| Joint | Drive | Servo |
|---|---|---|
| Hip roll, pitch | Direct, bearing on the far side; pitch hold limit or spring | STS3032 |
| **Knee** | Servo flat in upper thigh → Ø2 rod, 6:9 → knee block; one m0.5 sector pair, D ≈ 12 | STS3032 (SC-2304 only if torque test passes: rated 1.05) |
| **Thigh slide** | No servo; rod from shin side, 8–13 mm, two metal guides | none |
| Ankle pitch | Phase 1 friction joint; or Ø2 rod from a servo high in the shin | SC-2304 (8 mm wide) or SCS0009 |
| Ankle roll | Passive friction ball: no ground contact | none |
| Waist yaw, crunch | Direct; keep the post below them | STS3032 |
| Neck yaw / pitch | Direct / short pushrod | SCS0009 / SC-2304 |
| Shoulder pitch, roll | Direct | STS3032 |
| Upper-arm yaw | Passive, as now | none |
| Elbow | Double joint like the knee, short rod | SC-2304 |
| Wrist | Passive at first | none, or SC-0043 if verified |

Passive ankle roll, ankle pitch and wrists remove 6 of the 22 servos. Formlabs suggests 0–0.2 mm ball-socket allowance in Durable resin for "articulated figurines" [15].

**Test first:** (1) one knee block with sectors + rod: backlash and current at 90°; (2) slide with 8, 12 and 16 mm guides; (3) an SC-2304 sample: real weight, heat at 1 kg·cm.

**Open:** SC-2304 price and stock; SC-0043/0002 datasheets; life of resin m0.5 teeth; resin μ.

## Sources

Opened: D1 https://pages.switch-science.com/comparison/files/feetech/serial-sts/STS3032_datasheet.pdf · D2 https://files.seeedstudio.com/products/Feetech/SCS0009-Specifications.pdf · D3 https://files.seeedstudio.com/Bazaar/product_pdf/100067882.pdf · D4 https://www.waveshare.com/sc09-servo.htm and https://download.mikroe.com/documents/datasheets/SC09_Servo_datasheet.pdf · D5 https://www.feetechrc.com/580399 · D6 https://www.feetechrc.com/product-name_55300 and https://www.feetechrc.com/scs_ttl_servo.html · D7 https://www.feetechrc.com/products/sts_ttl_series%20servo-page-2 · D8 https://www.feetechrc.com/533183 · D9 https://www.feetechrc.com/535111 · D10 https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/ · D11 https://pages.switch-science.com/comparison/files/feetech/submicro/FS0403_datasheet.pdf · D12 https://www.pololu.com/product/994/specs · D13 https://cdn.robotshop.com/media/f/fir/rb-fir-42/pdf/actuonix-pq12-datasheet.pdf

1 DRACO 3 https://arxiv.org/pdf/2210.00961 · 2 KIT https://h2t.iar.kit.edu/pdf/Beil2018a.pdf · 3 Séguin thesis https://ruor.uottawa.ca/bitstreams/2d2106d6-6c7f-4f80-a2c4-db04e3d3e469/download · 4 US4802467 https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4802467 · 5 US5662596 https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5662596 · 6 https://arxiv.org/pdf/2405.04821 · 7 ToddlerBot https://arxiv.org/pdf/2502.00893 · 8 https://es.misumi-ec.com/pdf/fa/2014/P1_1377-1378_F19_EN.pdf · 9 https://fr.misumi-ec.com/files/images/techblog/2-power-transmission/minimum-number-of-teeth.pdf · 10 https://la.disneyresearch.com/wp-content/uploads/Design-and-Fabrication-of-a-Bipedal-Robot-using-Serial-Parallel-Hybrid-Leg-Mechanism-Paper.pdf · 11 https://github.com/pollen-robotics/AmazingHand · 12 https://arxiv.org/pdf/2504.17249 · 13 PBC https://wiki.opensourceecology.org/images/e/e5/Linearguideproblemsolving.pdf · 14 igus https://www.igus.com/contentData/wpck/pdf/US_en/DryLin%20Linear%20Bearings%202-1%20Rule.pdf · 15 Formlabs https://files.solidworks.com/partners/pdfs/13965-5845-Formlabs-white-paper_Engineering-Fit.pdf · 16 https://foureyed-monster.blogspot.com/2020/02/bandai-action-base-1-black-unboxing.html · 17 https://game.watch.impress.co.jp/docs/kikaku/1221987.html · 18 US7238079 https://patents.google.com/patent/US7238079B2/en · 19 https://arxiv.org/pdf/2103.04675

[S] only: https://rcdrone.top/products/feetech-sc0002-servo-motor (403), https://rcdrone.top/products/feetech-ft2304m-servo-motor, https://aifitlab.com/products/feetech-sts3032-servo-motor (429), https://www.robotshop.com/products/feetech-6v-45-kg-serial-bus-servo, https://www.switch-science.com/products/8043 (429), RS listings (PQ12), https://pmc.ncbi.nlm.nih.gov/articles/PMC9352506/ (Bowden); 2GT widths come from a Misumi catalogue excerpt.

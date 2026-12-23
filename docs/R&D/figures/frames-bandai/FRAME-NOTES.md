# Bandai inner frames: how the joints work

Research date 2026-12-22. Principles only, for an original servo design. Third-party images: internal reference only (see `SOURCES.md`).

**Labels.** SAW = I looked at the image. SOURCE = printed in the manual or written by the reviewer (dalong.net). INFERENCE = my reading. **T** = thigh length, hip pitch axis to upper knee pivot. All T fractions are pixel estimates from perspective photos, about ±15% unless noted. Angles are ±10°.

## 1. Owner's leg = RG 1/144 Strike Freedom (RG #14, 2013). Near certain

SAW, matching the reference photos: white diagonal bar across the gold calf window, dark-blue three-tab side knee cap, blue/white foot, H-shaped part behind the knee, and the same two-pin gold knee plate (`rg-strike-freedom/02`, `03`, `04`). SOURCE: its pre-assembled runner is marked "ADVANCED MS JOINT 4" (`05`).

### 1.1 Knee: three pins on one floating block

The knee is a separate **knee block** between thigh and shin. SAW on the bare block (`06` step 02-1, `07` step 03-1, runner `05`):

| Pin | Place on block | Job |
|---|---|---|
| **P1** thigh pivot | upper rear | thigh core rotates here |
| **P2** shin pivot | lower rear, 0.26–0.30 T below P1 | shin core rotates here |
| **C** crank pin | upper front, about 0.20 T from P1 | pulls the thigh slider through a rod |

**The two pins visible in the owner's video are P1 (rear, larger) and C (front, smaller).** They are not the two knee hinges. P2 is hidden under the blue side cap. The heads seen are moulded on the cover plates E4/E5, in line with the real pins.

Check by measurement (INFERENCE from video stills): across the bend, hip-to-rear-pin distance stays about constant (527, 559, 547 px) while hip-to-front-pin grows (504, 571, 657 px). So the thigh turns about the rear pin.

### 1.2 Sliding mechanism inside the thigh: a slider-crank

SAW on the runner: a straight **rod** runs from C (length about 0.36 T, rough) to a **slider block** on the front of the thigh core. The core has a long groove and side ribs. In the video the rod becomes visible as the knee folds, and the striped front box moves toward the knee.

- Crank = knee block (P1 to C). Rod = short link. Slider = front thigh box. Rail = thigh core.
- Measured relative to the thigh, the crank turns from about 86° (pointing forward) to about 169° (pointing away from the hip).
- **Bending pulls the front slider DOWN toward the knee; straightening pushes it back toward the hip.**
- Travel: about 0.15 T from the armour offset in the owner's photo `1487f79b`; about 0.2 T from video. Use 0.15–0.22 T.
- Design formula, with φ = crank angle from the hip direction and e = rail offset in front of P1: `y(φ) = r·cosφ + √(l² − (e − r·sinφ)²)`. With r 0.21, l 0.36, e 0.21 (e is assumed), computed travel is about 0.26 T, above the measured range, so these link sizes are only approximate. With r 0.18, l 0.36, e 0.15 it is about 0.21 T.

**What rides on what.** SOURCE: the manual outlines front thigh, front knee and front shin armour as parts that "slide in conjunction with joint movement" and warns not to hold them while bending (`07`).
- Front thigh armour, *including its small top collar*: on the slider (SAW: gold is exposed at the hip end and the zig-zag side seam opens).
- Rear thigh armour and the bright side boxes: on the fixed core; they do not follow the slider.
- Blue side caps and calf shells: on the shin side.
- Front knee armour (blue top + white plate): on a curved arm in front of the knee block, with a Y-shaped lower link (runner). INFERENCE: a four-bar between block and shin; it lifts and tilts the kneecap forward. I could not resolve every pivot of this link.

### 1.3 Motion sequence (measured from the owner's video)

| Phase | Thigh turns | Knee block turns | Which pivot works |
|---|---|---|---|
| 3.5 → 10.8 s | ~74° | ~60° | mostly P2 (block and thigh move together); slider moves little (formula: ~0.05 T) |
| 10.8 → 18.3 s | ~84° | ~14° | mostly P1; slider does most of its travel |

Total fold is about 160–170°. INFERENCE: nothing gears P1 to P2. The order comes from friction and from where the finger pushes, so it could differ on another leg. **A servo version must drive both pivots or couple them (gears or a link); otherwise block position is undefined.**

## 2. Other knees and thighs

**RG RX-78-2 (2010), clearest linkage photos.** SAW `rg-rx78-2-v1/01–03`: same two rear pivots. The thigh plate hangs on a hinged link at the front; the reviewer says it is "less of a slide and more of a linked movement". The *shin* has a true slider: a block on a slotted rail climbs toward the knee, driven by an arm from the knee block.

**RG Nu.** SAW `rg-nu/06`: thigh shell (A7/A8) is pinned to a thigh core near the knee and has a curved **arc slot** higher up, so the thigh itself bends a few extra degrees. A **telescoping cylinder** (tube on the thigh core, rod on the front of the knee block) is a passive follower. A flat two-hole link on the rear of the block pushes the calf unit with its vernier down (`04`). Hip sphere about 0.46 T, knee disc 0.28 T, knee to ankle 1.6 T.

**RG Hi-Nu.** SAW `rg-hi-nu/02`: front thigh panel slides toward the knee, exposed gold cylinder at the knee front. Internal link not checked.

**RG Sazabi.** SAW `rg-sazabi/02`: large disc at the upper pivot, second ring pivot about 0.43 T lower. The kneecap carrier rises and tilts on bending; a cylinder beside it extends. No thigh slide seen.

**RG RX-78-2 Ver.2.0.** SOURCE: "4-stage bend and slide". SAW `rg-rx78-2-v2/05`: front thigh piece G37 hangs between two thigh shells. The kneecap carrier (I33 + links G31/G40) has a pin at its top that joins the G37 area, and follows the shin at its lower end. So kneecap and thigh slider form **one chain**. On bending the front thigh, knee and shin plates all follow the outside of the curve (`03`). Knee to ankle 1.65 T; knee disc 0.31 T, ankle disc the same size.

**MGEX Strike Freedom.** SAW `mgex-strike-freedom/03`: only the front dark thigh plate slides, clearly toward the knee, over a detailed gold sub-layer. `06`: thigh shell G35 has a lower pivot plus an arc slot, and link F13 from the front of the knee block runs into that slot. INFERENCE: one link both limits the extra thigh bend and drives the slide.

**PG Unleashed RX-78-2, best skeleton to study.** SAW `pg-unleashed-rx78-2/01`, `03`: phase 1 is bare bone with two large ring bearings at the knee, joined by plates D5/D8 with two big bosses. Front link D6/D7 is hinged low and carries the top of the front thigh shell D2/D3; another shell pin sits at the knee plate's arc slot. A real twin-rod piston runs up the shin.

**MG RX-78-2 3.0.** SAW `mg-rx78-2-v3/02`: two ring pivots at the rear, closed between plates J13/J14. A small hinged front piece (H9) in the thigh carries the front armour. Reviewer: "double-split linked mechanism".

**MG Mk-II 2.0.** SOURCE: sliding thigh and split knee "taken straight from the PG". SAW the leg frame only (`mg-mk2-v2/01`); link internals not resolved.

**MG Freedom 2.0, PG Strike Freedom.** SOURCE: both have sliding thigh armour. Link internals not resolved.

### Shared recipe (INFERENCE from the kits above)
1. Two rear pivots on a floating block give about 160° without the calf hitting the thigh.
2. One pin on the block, forward of the upper pivot, supplies motion for the thigh slide.
3. Front plates move **toward the knee** to cover the gap that opens on the outside of the bend.
4. Cylinders seen here follow the motion; they carry no drive.

## 3. Other joints

**Hip**
- RG Strike Freedom: SAW on runner, a pin on an L-shaped bracket swinging on the block at the top of the thigh; the pin plugs into the pelvis (`06`, `07`). INFERENCE: pin = pitch, bracket = side swing, collar below the block = thigh yaw.
- Movable hip axle, four forms:
  - *Eccentric plate* (RG Nu `02`, Sazabi `01`): the socket sits off-centre on a plate that swings about a pin above it, in an arc slot. A separate **latch** underneath must be opened first. This is a positive lock, not friction.
  - *Straight slot* (MG Mk-II `02`): the ball pin slides fore-aft.
  - *Swinging arm* (RG 2.0 `02`, MGEX `02`): the whole hip arm swings forward, or down and out.
  - *Telescoping pin* (MG Freedom 2.0 `01`): extends in two steps and also tilts down. SOURCE: the pins can snap.
- PG Strike Freedom: each hip lowers independently (`01`).

**Waist**
- RG Strike Freedom: body frame and waist bar are separate; a peg joins them (yaw), with a hinged barrel above it (`08`, `05`).
- RG Nu: two parallel links between two lateral pivots, plus a yaw peg (`rg-nu/07`). SOURCE: it bends back "an insane amount".
- RG 2.0: bend is split between waist and an extra chest hinge (`rg-rx78-2-v2/04`).

**Shoulder**
- RG Nu, chest outward (SAW `07`): ring on a **vertical** post (swing forward, gives the pull-out), then a **fore-aft** hinge (raise), then the arm pin (rotation). About 90° forward after pull-out (SOURCE).
- RG Strike Freedom: same first stage, a swinging arm at the chest (`05`, `08`). RG Hi-Nu: extends in two stages (`01`).

**Elbow**
- SAW on RG RX-78-2 `05` and the RG Strike Freedom runner: a central plate with **two** pivots, one per arm half; hooked arms on the plate move the armour. SOURCE: the RG Strike Freedom manual shows armour sliding with the elbow and warns that parts not seated in the groove will stop the slide (`09`).
- RG 2.0 "turning joint": SOURCE, the rotation axis is deliberately at the centre of the visible cylinder (`04`).

**Ankle**
- RG Nu, shin downward (manual p4, viewed, not saved): vertical peg (yaw), ring inside a split sphere (pitch), fore-aft side peg into the foot (roll).
- MGEX: rolling the ankle makes the two side plates slide in opposite directions (`05`).

**Neck**
- RG Strike Freedom: ball on a hinged stalk (`05`). RG 2.0: two pivots, base and head (`04`).

**Holding method.** INFERENCE: mostly plain friction (pin in tight bore, ball in cup). Exceptions are the hip latches above and, per SOURCE, a waist on PG Strike Freedom that "locks in at set intervals". MG 3.0 also uses soft polycap parts at some joints (manual lists PC parts).

## 4. Why they look good (SAW)

- **Proportion.** Knee to ankle is 1.6–1.65 T, so the lower leg looks long. Widest at the upper calf, narrow just above the ankle, then a wide foot (RG 2.0 foot about 1.3 T).
- **Circles mark the axes.** Same-size discs at knee and ankle (RG 2.0, PG Unleashed); a sphere at the hip about 0.45 T wide (RG Nu).
- **Three layers.** Dark core, mid-tone mechanical shell, outer armour. MGEX uses several gold and copper tones; MG 3.0 uses grey, light grey and copper accents.
- **Hard/soft contrast.** Thigh is a slim, near-rectangular box; calf is a swelling oval; the ankle returns to exposed cylinders.
- **Broken seams.** Front/rear thigh joint is a zig-zag, not a straight line, so an opening gap looks intended.
- **Surface detail.** Shallow steps, chamfers, short rectangular slots, slotted screw heads, a few triangular windows, rows of 3–5 ribs.
- **Detail under the slide.** The surface revealed when a plate moves is itself detailed (MGEX `03`).

## 5. Transfer to a servo frame (INFERENCE)

- Keep P1, P2 and C. Put the thigh servo along the rear/core, leaving the front third for rail, slider and rod.
- The slider needs no motor: the crank pin drives it. Start with r about 0.18 T, l 0.36 T, travel about 0.2 T, P1–P2 0.26–0.30 T.
- Couple P1 and P2 for one servo, or use two servos.
- Show discs on the true axes; servo horns can sit behind them.
- Watch rod angle: with a large rail offset the rod pushes sideways on the slider near full bend. Keep e small and the slider long.

## 6. Not resolved

- Exact pivots of the RG Strike Freedom kneecap link, and the rail cross-section and stops of its thigh slider.
- Rod length and rail offset are rough (small runner photo).
- Link internals: Hi-Nu, Mk-II 2.0, Freedom 2.0, PG Strike Freedom. MG Strike Freedom (2007) was read about, not examined.
- No real dimensions in mm, joint torque or friction values were found.
- Nearly everything comes from one site (dalong.net), including its manual scans. Bandai's own manual site and other blogs were not used.
- Hip axis order on RG Strike Freedom is read from still images, not tested.

# Patent figures — what the drawings actually show

Written 2026-12-21 after viewing the drawings saved in this folder (file list and image URLs in `INDEX.md`).
Companion to the text-only report `docs/R&D/sources/01-patents-bandai-joints-linked-armor.md`.

**How to read this**

- Every ratio, angle and travel below is an **estimate measured off the patent drawing in pixels**. Patent drawings are not to scale and are often schematic. Use the numbers as starting proportions for a CAD sketch, not as dimensions.
- Lengths are given relative to something in the same drawing (pivot spacing, pin diameter, part length), never in millimetres. No drawing carries a dimension.
- "Front/rear" is stated only where the drawing has a direction arrow or the patent text says so; otherwise it is marked as my reading.
- Paragraphs headed **Single-axis rebuild (inference)** are my own engineering inference for a 3D-printed resin part on a one-axis hobby-servo knee. Nothing in the patents supports them directly.
- Not viewed in detail: JP7642914B1, JP2021062214A (stand-in for JP6810781B1), JP3136840U. They are saved but not analysed.

---

## 1. JP5025033B1 — cover pushed by the double-joint block

Files: `JP5025033B1/fig01…fig09.png` (fig 8A and 8B are one image, `fig08AB.png`).

### Correction to the text-only report (important)

The covers are on the **back of the knee**, not the front. The patent says Figs. 1–2 are views "from the rear side" and that the third cover 44 is on the "upper rear face" of the shin shell; Fig. 9 shows the shin folding onto the side where covers 42/43/44 sit. The crescent 41 is the part that ends up on the outside (front) of the bent knee, like a kneecap disc. So this is a hollow-of-the-knee gap filler that gets out of the way, not a sliding front knee armor. The earlier report's "knee cover" wording hid this.

Second correction: the third cover 44 is not a small tile riding in a groove near the knee. Fig. 6 shows it as a long strip running down inside the shin shell to a pin 44a at its lower end; the pin sits in a short inclined slot 31a deep in the shin, next to torsion spring 52. The cover tilts outward and slides down (arrow (1)).

### What each figure shows

- **Fig. 1** — whole figure from behind; thigh shell 20, shin shell 30, leg 14. The stepped line across each knee is the cover stack.
- **Fig. 3** — exploded leg. Thigh: outer shell 21, hip socket block 22 (ball 15), part 23, frame halves 24 and 25 with shaft boss 27 (on 24) and 28 (on 25), rib 26, guide groove 29 on the rear lower edge of 24, screws 51. Knee: intermediate member 41 (plate 41a, upper cylinder 41b, lower cylinder 41c, stopper 41d), first cover 42 (lugs 42a, slots 42b, slide tabs 42c), second cover 43 (ears 43a with holes 43b). Shin: frame halves 32 and 33 with shaft 34 and boss 35, shell 31 carrying third cover 44.
- **Fig. 4** — side section, leg straight, everything labelled. Best single drawing for rebuilding.
- **Fig. 5** — cover 42 seen from inside, and member 41. Cover 42 is an arc-shaped wall with two parallel inner lugs 42a; each lug has an oblong slot 42b; a small bar 42d bridges the lugs (the seat); two tabs 42c stick out sideways at the top. Member 41 is a crescent plate with boss 41b (hole for shaft 27), a beak 41d growing out of that boss, and a lower boss 41c with key notches (for shaft 34).
- **Fig. 6** — outside rear/side view with the shin cut away to show 44, 44a, 31a, 52.
- **Fig. 7** — section, leg straight. Arrows (2) shin swing, (3) rotation of 41.
- **Fig. 8(A)** — 41 turned a little; arrow (4) stopper 41d lifting off seat 42d.
- **Fig. 8(B)** — 41 turned further; arrow (5) cover 42 rising; 41c/43a touching the lower edge of 42.
- **Fig. 9** — full bend. Arrow (6) shin closing on thigh, (7) cover 44 pushed along the shin.

### Geometry (estimates from Figs. 4, 5, 7–9)

- Two parallel shafts, 27 (thigh) above 34 (shin), vertically in line when straight. Spacing P ≈ 0.45–0.5 of the leg's front-to-back depth at the knee.
- Both shafts sit near the **rear** face, about 0.25–0.3 of the depth in from it. The crescent 41 fills the rest of the depth toward the front.
- Crescent 41: outer arc radius ≈ 1.1–1.2 P, arc span roughly 150°, convex toward the front. It carries both bosses, so 41 is the rigid link of the double joint.
- Slot 42b: long axis parallel to the thigh axis. Length ≈ 1.8–2 × the shaft-boss diameter, so free travel ≈ 1 boss diameter ≈ 0.3–0.35 P. When straight, shaft 27 is at the **top** end of the slot; at full bend it is at the **bottom** end (cover has moved up the thigh).
- Tabs 42c run in grooves 29 on the thigh frame, so the cover has two guides: the slot on the shaft and the tabs in the groove. It can only translate.
- Stopper 41d: beak about 0.3 P long, pointing rearward and slightly down from boss 41b, resting on top of seat 42d. Because it is on the rotating block, it swings **up** and clear within roughly the first 10–15° of rotation of 41.
- Push contact: the lower cylinder 41c (with ear 43a of the second cover around it) orbits shaft 27 at radius P and meets the lower edge of cover 42 from below/behind. Contact starts at roughly 30–40° of rotation of 41 and the lift finishes near 90°.
- Second cover 43 hangs on shin shaft 34 by its ears. In Figs. 8A/8B it has tilted about as much as 41; in Fig. 9 it lies along the shin. I could not tell from the drawings alone what sets its angle at each stage (the text says it turns with the intermediate member).
- Slot 31a for cover 44: inclined roughly 40° to the shin axis, length ≈ 2.5 pin diameters.

### Motion sequence (knee angle = total bend; estimates)

| Stage | Drawing | What moves | What holds cover 42 |
|---|---|---|---|
| Straight, 0° | Figs. 4, 7 | nothing | Stopper 41d presses down on seat 42d; shaft 27 at top of slot; tabs 42c in grooves 29. Cover cannot rise or rattle. |
| ~10–15° | Fig. 8(A) | 41 turns about thigh shaft 27 | Stopper has lifted off (arrow 4). Cover is free but not yet driven; only friction and the guides hold it. |
| ~40–45° | Fig. 8(B) | 41 at ≈40° to the thigh | Lower cylinder 41c / ear 43a is under the cover's lower edge and has started pushing it up (arrow 5). Shaft 27 near mid-slot. |
| ~90° | between 8(B) and 9 | 41 reaches its limit against the thigh, ≈90° | Cover at top of travel, shaft 27 at bottom of slot, cover trapped between 41c and the thigh. |
| Full bend, ≈160–170° as drawn | Fig. 9 | shin turns a further ≈70–80° about shin shaft 34 | Cover 42 stays where it is, squeezed between the two bosses. The shin's cover 44 is pushed along the shin (arrow 7) against spring 52. |

Return: as the leg straightens, 41 swings back and the stopper beak comes down onto seat 42d again. From the drawing this looks like it also **pushes the cover back down**, so the cover is driven in both directions by the same block (my reading of Figs. 7–8; the text only calls 41d a stopper).

The order "upper axis first, then lower axis" is what the patent describes. In a hand-posed toy the real order depends on joint friction.

### Single-axis rebuild (inference)

With one knee axis there is no intermediate block, so the shin's own knee hub has to do the block's two jobs. Put the single axis where shaft 27 is, keep the slotted cover on the thigh exactly as drawn (slot on the axis boss, side tabs in thigh grooves), and add two features to the shin hub that rotate with it: a beak that sits on the cover's seat at 0° and a lobe or pin at radius r that comes round under the cover's lower edge. The lift then finishes at whatever angle you place the lobe, and cover travel is set by the lobe radius and slot length instead of by pivot spacing; start from travel ≈ 0.3 r and a lobe that makes contact at about 30°. What is lost is the second 70–80° of bend: a single axis with a rear cover stops when shin and thigh rear faces meet, so the cover has to retract far enough for the servo's whole range, or the range has to be limited in software before the hard stop. For printed resin, do not copy the toy's thin lugs and plastic-on-plastic slot: use a metal pin or shoulder screw as the axis and slot rider, make lug walls at least 1.2–1.5 mm, leave 0.15–0.2 mm running clearance per side, and round the beak and seat so the lock releases by sliding, not by snapping. The servo sees the cam as extra load near the start of the bend, so keep the contact angle shallow and check that a stalled cover cannot stall the servo; a breakaway (the cover simply stops being pushed) is safer than a rigid drive. The servo body and horn occupy one side of the knee, so the cover's two lugs may have to become one lug plus one groove.

---

## 2. JP7203005B2 / CN112675554A — knee-frame extensions carry thigh panels

Files: `JP7203005B2/fig01…fig06.png` (use these; higher resolution), `CN112675554A/fig01…fig06.png` (same drawings).

### What each figure shows

- **Fig. 2** — exploded leg, shaded 3D renders. Knee: 141A (thigh-holding part: forked top, ring eye at the bottom), 141B (shin frame with ring at top), 141C and 141D (knee side caps). Thigh: inner frame halves 142A/142B, outer shells 142C/142D, rear lower panel 142E, front upper panel 142F, front lower strip 142G, upper rear shell 142H, hip parts 142I/142J/142K, inner-thigh filler 142L (blade with a ball tip). Shin: 143A–143H.
- **Fig. 3 (A)(B)(C)** — side sections at three knee angles. The page is rotated 90°; turn it clockwise to read. Front of the leg is on the left (my reading: the text calls 142G the front panel). Hatched: 141A with its extensions 141A1 (rear hook), 141A2 (top front tip) and elongated hole 141A3 around pin 91; panel 142G along the front; panel 142E behind. Dotted: thigh outline 142 and knee cap 141C. Outline: shin 143.
- **Fig. 4 (A)(B)** — thigh in perspective, closed and with the leg spread: filler 142L swings out (arrow A12) from under hip block 142J when the thigh rotates (arrow A11).
- **Fig. 6** — forearm panels rotating with the hand (not analysed further).

### Geometry (estimates from Fig. 3)

- 141A is a long blade lying along the front of the lower thigh. Call its length L (top tip 141A2 to the lower eye, which is the knee axis to the shin).
- It is held to the thigh by pin 91 passing through an **elongated hole 141A3**, about 0.4 L above the knee eye. The hole is roughly 1.5–2 pin diameters long. In (A) the pin is at one end of the hole, in (B) and (C) at the other. This is not in the text-only report.
- Between (A) and (B) the blade rocks forward by about 8° relative to the thigh outline; its top tip moves forward ≈ 0.13 L, the knee eye hardly moves. So 141A is effectively a short-throw upper link of a double knee: it tilts a few degrees early in the bend and then stays.
- 142G is a thin strip the full length of the blade, hooked over tip 141A2 by an L-shaped lip at its top. It is carried, not pushed. When the blade rocks, the top of 142G stands proud of the thigh outline by about one panel thickness; when straight it is flush.
- 141A1 is a rounded hook on the rear of the blade, level with pin 91. 142E is a small lever-like panel behind it with a tail hanging down toward the knee cap.

### Correction / addition to the text-only report

The text reading ("141A1 pushes 142E flush when straight; withdraws on bending; the calf then pushes 142E inward") matches the drawing. What the text did not reveal is **how** 141A1 withdraws: the whole part 141A rocks about 8° on a slotted pin. Without that slot there is no withdrawal and no panel lift.

### Motion sequence

| Stage | Drawing | State |
|---|---|---|
| Straight | Fig. 3(A) | Pin 91 at the first end of hole 141A3. Hook 141A1 is in contact with the inside of 142E and holds it out, flush with the rear thigh surface. 142G flush with the front. Both panels are held by 141A. |
| ~45° | Fig. 3(B) | 141A has rocked ≈8°; pin 91 now at the other end of the hole. 141A1 has moved away from 142E, leaving a gap about as wide as 142E is thick. 142E is free on its own pivots (nothing holds it; presumably friction). Top of 142G lifted off the thigh. |
| ~90° | not drawn | Presumably as (B): 142E still free, calf not yet touching. |
| Full bend, ≈150° as drawn | Fig. 3(C) | The calf presses 142E forward into the thigh, into the space 141A1 vacated. 142G still lifted. 142E is held between calf and hook. |

### Single-axis rebuild (inference)

The whole effect comes from an 8° rock of an intermediate part, which a one-axis knee does not have. Two ways to get it. (a) Keep a printed rocker like 141A on the thigh: pivot it on a slotted pin and let a small cam on the shin hub tip it during the first 20–30° of servo travel; the rocker then lifts the front strip and releases the rear flap just as drawn. (b) Drop the rocker and drive each panel directly from the shin hub: a rear flap hinged on the thigh, held out by a hub lobe at 0° and released as the lobe rotates away, then pushed in by the calf. Option (b) has fewer parts and is what I would try first; the front-strip lift is cosmetic and can be skipped. The rear flap needs a light return (a printed leaf is risky in resin; a small steel spring or elastic is better) because in the toy it is left loose in the middle of the range. Movements here are small (a panel thickness), so printer tolerance matters more than in patent 1: design the flush position against a hard stop and let the release position be sloppy.

---

## 3. JP4641326B2 (Konami) — crank-slider cover

Files: `JP4641326B2/fig01…fig11.png`. These images are small (about 600 px); numerals are legible, fine detail is not.

### What each figure shows

- **Fig. 3** — side view of the leg with direction arrows D1 (up), D2, D3. The toe points toward D2, so D2 is forward. Cover 93 and opening 111 are on the **D3 (rear)** side at the top of the shin 63/65. Intermediate member 58 between thigh 13 and shin.
- **Fig. 7 (A)(B)(C)** — exploded: shin halves 65 and 67 (inner faces 65W/67W, groove 106 in 67), movable exterior part 93 = base 95 + cover shell 97 (pegs 101 into holes 99), crank 85 (plate 87, pins 91), slider pin 104, clip sockets 103.
- **Fig. 8(A)** — the linkage drawn inside the shin half: axes R1 (centre 43, thigh side) and R2 on member 58, crank from R3 to R4, cover 97, guide groove 105/106 with walls 107, slider at 108.
- **Fig. 8(B)** — the same as a clean kinematic diagram: C1, C2 on 58; C3 crank pivot on 58; crank L1 to C4 on part 93; slider S (pin 104) in slot 105; construction lines L0, L2, L3, LM.
- **Fig. 9 (A)–(D)** — four shin angles with the cover 93, its outer face 93S, the opening 111 and its edge 111E, slot LM, shin halves 63/67.
- **Fig. 11** — variant parts: crank 85' with pins 89' and 91' and a small projection 90'; base 95' with groove 96', sockets 103', holes 99', slider pin 104'; shell 97'.

### Correction to the text-only report

The report did not say where the cover is. Fig. 3 puts it on the **rear upper shin**: it closes a cut-out that the thigh/knee block needs when the knee folds. Again a back-of-knee solution.

### Geometry (estimates from Fig. 8(B); unit = C1–C2 distance D)

- C1 (thigh axis) and C2 (shin axis) are the two axes of a double joint on member 58.
- Crank pivot C3 on member 58: about 0.47 D below C1 and 0.29 D toward the cover side.
- Crank length C3–C4 ≈ 0.68 D.
- C4 to slider pin S on the cover base ≈ 0.19 D (both are on the same rigid part 93).
- Slot 105 is straight, length ≈ 0.68 D, in the shin shell. Its top end is ≈ 0.48 D from C2 on the cover side; it runs down and back toward the shin axis, inclined ≈ 20° to the shin's long axis.
- So this is a four-bar with one sliding joint: ground = shin (pivot C2 and slot), input = member 58 rotating about C2 relative to the shin, coupler = cover 93 (points C4 and S), crank = C3–C4.
- Fig. 11: projection 90' on the crank runs in groove 96' of the base, limiting rotation at R4 so the cover cannot flop about the single pin S.

### Motion sequence (Fig. 9; angles are my estimates of shin rotation about C2)

| Stage | Drawing | Slider position | Cover |
|---|---|---|---|
| Straight, 0° | (A) | top of slot | Fills opening 111, outer face 93S flush with the shin shell. |
| ≈25–30° | (B) | about a quarter down | Slid down and slightly in; still roughly parallel to the opening. |
| ≈45–50° | (C) | about half way | Mostly below the opening edge 111E. |
| ≈75–80° (largest drawn) | (D) | bottom of slot | Fully inside the shin, lying under the edge of the opening. |

A full 90° and a full bend are not drawn; the thigh-side axis C1 would supply the rest. At every stage the cover is positively located by crank + slider (one degree of freedom, no loose phase), which is the main difference from patents 1 and 2.

### Single-axis rebuild (inference)

This one transfers most directly, because the linkage only uses the relative rotation at **one** axis (C2). On a single-axis knee, treat the thigh as member 58: put the crank pivot C3 on the thigh's knee lug, offset from the servo axis by about 0.3 × (the length you choose as D) toward the rear, and print the slot into the shin shell. One servo axis then drives the cover through the full range with no dead zone. Because it is a rigid linkage, any error in pivot positions becomes binding, and resin does not forgive that: print the slot 0.2–0.3 mm wider than the pin, use metal pins at C3, C4 and S, and check the mechanism in CAD at 5° steps for the whole servo range before printing. A jam loads the servo directly, so either add a deliberately weak link (a crank that pops off its pin) or stop the servo short of the slot end. Keep the Fig. 11 idea of a second guide so the cover cannot rotate on its single slider pin; two slider pins in the same slot do the same job with less fuss. Note the legal status in the source report (listed active to 2029) before copying this layout closely.

---

## 4. JP7479556B1 — two-stage slider + link behind the knee

Files: `JP7479556B1/fig01…fig06.png`. Figs. 5 and 6 carry front/rear/up/down arrows (front is left).

### What each figure shows

- **Fig. 4** — exploded joint unit 301: thigh part 407 (with the knee shaft at its lower end), knee housings 403a/403b (large ring), lower-leg movable part 406 (ring at top coaxial with the knee, guide feature at the bottom), fixed lower-leg part 405 (with a long vertical slot), link 401 (short dog-bone with two holes, centre distance ≈ 2.5 hole diameters), arms 402a/402b, thruster 105. A dashed arrow shows the bottom of 406 entering 405 from above.
- **Fig. 5 (a)–(d)** — side views through the sequence.
- **Fig. 6 (a)(b)** — the same start and end states with the kinematic chain drawn as heavy lines and dots: knee axis → node on 406 → link 401 → node on thruster → thruster blade.

### Geometry (estimates from Fig. 6; unit = bar on 406 from knee axis to link node, length B)

- (a) Start: bar on 406 points almost straight down from the knee axis (≈8° off vertical). Link 401 ≈ 0.7 B long, nearly horizontal, rising ≈18° toward the rear. Thruster attached at the link's rear end, blade ≈ 2 B long, pointing down and back at ≈20° from vertical.
- (b) End: bar on 406 has rotated ≈45–50° (now ≈55° off vertical); its lower node has risen ≈0.6 B and moved back ≈0.3 B relative to fixed part 405. Link 401 has swung to ≈20° off vertical (about 90° of rotation, as the text says). The thruster's upper node has dropped ≈0.2 B and moved forward ≈0.15 B; the blade is now ≈7° from vertical, i.e. it has closed ≈12° toward the leg.
- The knee ring itself moves rearward by roughly 0.85 B between (a) and (b).

### Correction to the text-only report

The report says "further force lifts 406 along the groove". The drawing shows 406 both **sliding up and rotating about 45°**, carrying the whole knee ring backward. It is a pin-in-slot pivot, not a pure slider. I could not measure the slide length separately from the rotation.

### Motion sequence (Fig. 5)

| Stage | Drawing | State |
|---|---|---|
| Straight | (a) | Thigh 407 vertical. Thruster 105 sticks out behind the knee. |
| ≈55° | (b) | Thigh rotates about knee ring 403. Nothing else moves. |
| 90° | (c) | Thigh horizontal, at the end of the ring's range, about to hit the thruster. Arrow shows 406 starting to lift. |
| Full bend, thigh ≈150° from start | (d) | 406 + knee ring have swung up and back; link 401 has gone vertical; thruster pulled down and in. Thigh lies along the back of the thruster. |

What holds things: in stage one, the second-stage parts are held only by their own joint friction; they move when the thigh reaches its stop and the user keeps pushing.

### Single-axis rebuild (inference)

The second stage is a second degree of freedom, so one servo cannot reproduce it as is. Three options: a second small servo for the lift; make stage two a manual "deep kneel" setting that the servo never enters; or couple both stages to one servo with a cam so that the decoration starts folding at, say, 70° instead of waiting for a hard stop. The third is the only one that keeps a single actuator, and it changes the character of the mechanism from "sequenced by end stop" to "continuously geared". For resin, the sequencing-by-friction that the toy relies on is unreliable (printed friction joints loosen quickly), so any sequencing should be done by geometry or by a spring-loaded detent with a metal spring.

---

## 5. CN111790164A (family of JP6774541B1) — knee gap filler, swing-down hip, slot-guided foot

Files: `CN111790164A/fig01…fig21.png` (1000 px max; axes X/Y/Z are drawn, Z points forward). The JP page had no images.

File-to-figure mapping was checked against the patent's figure list (see `INDEX.md`).

### Knee (Figs. 12, 15)

- **Fig. 12** — thigh section plus exploded knee and shin. Thigh 7 = core 71 + shells 72 (75/76); pin 74 in curved slots 752/762. Knee shaft 77 into boss 85. Knee inner part 11 with protrusion 12. Upper calf 81 (halves 83/84) with arc guide 86. Knee armor plate 10 pegged to the front of 81. Lower calf 82 with peg 87 into socket 88 across the inclined split faces 811/821.
- **Fig. 15** — knee bent ≈110–120°: part 11 visible at the front of the knee between the thigh's lower edge and armor 10; dashed guide 86 in the calf; twist axis through peg 87 drawn as a dash-dot line.

Geometry (estimates): the knee axis 77 is ≈0.7–0.75 of the thigh depth back from the front face. Part 11 is a half-disc centred on the axis, radius ≈0.55 of the thigh depth; protrusion 12 is a small tooth on its lower rear rim. Guide 86 is an arc recess concentric with the axis, spanning ≈60–70°. So part 11 turns freely on the shaft until tooth 12 reaches an end of the arc; it then follows the shin with a lag of up to the arc span, which places it about half way between thigh and shin at deep bend. The inclined split between upper and lower calf is ≈35–40° from horizontal.

Sequence: straight — disc hidden behind armor 10 and inside the thigh; bending — a gap opens at the front and the disc's rim shows in it; once the lost motion in guide 86 is used up, the shin drags the disc round. Only Fig. 15 shows a bent state, so intermediate angles are my reading of the geometry, not of a drawing.

### Thigh shell (Figs. 12–14)

Pin 74 on the core rides in a curved slot 752/762 of the shell. Fig. 14 shows the shell 72 tilted relative to core 71 (arrow) when the leg is raised, with pin 74 at the other end of the slot. The slot is ≈0.5 of the thigh depth long and bowed.

### Hip (Figs. 3–9)

- **Fig. 3** — exploded: waist base 101 (hole 102, shafts 103, shaft 105, arc slots 106 and 107, wall 104), first swing links 110 (hole 111, kidney slot 112, pins 113a/113b/113c or sockets 114a–c, hole 115), second links 120 (pivot 121, bearing 123), hip units 130 (ball 131/132, peg 133, shaft 134).
- **Fig. 5** — standing: bearing 123 high in slot 112, beside shaft 105; leg 6 straight down.
- **Fig. 7** — link 110 swung down about shaft 105 (pin 113b has travelled down slot 107), bearing 123 at the bottom of slot 112; leg raised ≈55°.
- **Fig. 9** — comparison/intermediate state with the leg at ≈30° and the links not dropped.

Geometry (estimates): link 110 is a roughly triangular plate about 0.6 of the waist block's width. It pivots on 105 at the front. Slot 107 (rear, long) spans ≈35–40° of arc about 105; slot 106 (short) is close to 105. Slot 112 in the link is a kidney about 0.3 of the block height long. Total drop of the hip ball centre between Figs. 5 and 7 ≈ 0.35 of the waist block height, which brings it below the skirt shells 43f/43r.

### Foot (Figs. 16–20)

- **Fig. 17** — exploded: heel 91 (911/912) with ankle ring 913 and hook-shaped slot 914; mid-foot 92 (921/922) with notch 923, bore 924 and a ball 925 on a stalk; curved link 93 with ends 931 and 932; toe 94 with hinge 941; guard 95 = shell 952 with socket 951 + hinged flap 953; ankle joint 180 with shaft 181 under lower calf 82.
- **Fig. 18** — foot flat: end 931 at the upper rear end of slot 914; mid-foot tucked against the heel.
- **Fig. 20** — heel raised ≈40°: 931 has run to the other end of the slot; mid-foot drawn out and tilted ≈30°; toe flat on the ground.

The slot is J-shaped, total path ≈ 3–4 pin diameters. Link 93 is banana-shaped, ≈0.4 of the heel length between centres.

### Single-axis rebuild (inference)

The knee filler is the cheapest idea in this whole set to copy onto a one-axis servo knee, because it already assumes a single knee axis: a free half-disc on the servo axis with one tooth in an arc pocket of the shin. It needs no drive, puts no load on the servo beyond friction, and tolerates sloppy printing. The arc span sets how the disc is shared between thigh and shin: for a servo range of θ, an arc of about θ/2 centres the disc at full bend. Moving the axis rearward, as drawn, deepens the bend before the rear faces collide but lengthens the front gap the disc must cover, so the disc radius grows with the offset. The servo body is the obstacle: the disc has to sit beside or around the servo case, which usually means two thin discs, one each side, joined across the front. Hip and foot mechanisms are extra passive degrees of freedom and are outside the one-axis knee question; on a servo robot they would need their own actuators or be locked.

---

## 6. JP6059786B1 — pull-out shoulder with dragged cover

Files: `JP6059786B1/fig01…fig06.png`. Several pages are printed sideways.

- **Fig. 2** — exploded: torso frame 11 with two sockets 30 and upper/lower balls; torso shells 12 (front) and 13 (rear); per side: first joint member 6 (ball 31, hinge part 33), second member 7 (shaft 32, socket 34), third member 8 (ball 35, ring 36), shoulder member 14 (ball-ended peg, 37); cover 9.
- **Fig. 4** — one shoulder assembled, torso shells in phantom: chain 30/31 (first joint 20), 32/33 (second joint 21), then socket 34 / ball 35, then ring 36 / shaft 37 (fourth joint 23). Cover 9 wraps the opening around member 8.
- **Fig. 5** — front view of both shoulders: phantom = stowed, solid = raised/pulled out; arrows show cover 9 and member 7 moving outward and up.
- **Fig. 6** — top view with the arms swung forward; cover 9 follows; 15 marks the shoulder opening of the torso.

Geometry (estimates): socket 30 is low and near the centre line, about one ball diameter off-centre and ≈1.5–2 ball diameters below the shoulder opening. Members 6 and 7 are each ≈1.5 ball diameters long. Cover 9 is ≈2.5 ball diameters across.

**Correction:** the report calls 9 a "ring-shaped soft cover". In the drawings it is a **cup or hood** (a half shell with a hole), trapped between member 7 and the ball 35 of member 8, so it is carried by the joint chain, not sprung. Whether it is soft material cannot be seen in a drawing.

**Single-axis rebuild (inference):** not a knee mechanism. The transferable idea is the captive hood: a loose shell with a hole, threaded onto the joint stalk between two shoulders of the stalk, hides the gap with no drive at all. On a servo shoulder the hood can sit on the servo horn boss the same way. In resin, give the hole 0.3 mm clearance and chamfer both sides so it cannot wedge.

---

## 7. WO2014054340A1 — floating armor on a ball + two-ball tie link

Files: `WO2014054340A1/fig01…fig05.png`.

- **Fig. 1** — whole figure; side armors 70 beside the thighs; region α circled.
- **Fig. 2** — detail of α: armor 70 beside thigh 52; ball joint 90 at the armor's top (ball 90A in the armor, stem 90B up into waist part 20); tie link 95 (ball 95A in the thigh, shaft 95C, ball 95B in the armor).
- **Fig. 3** — exploded: thigh socket block 52X, link 95 (95A/95C/95B), armor inner frame 70A with sockets 90X (top) and 95X (lower middle), armor shell 70B, pin 90 (90A/90B) with arrows a/b showing it swivels.
- **Fig. 5** — third embodiment: the same idea as upper-arm armor 70' hung from the shoulder 31.

Geometry (estimates, armor length = A): top ball 90A at the very top of the armor. Tie-link socket 95X ≈0.5–0.55 A down. Link length between ball centres ≈0.25–0.3 A, roughly horizontal, ending in the thigh at about mid-thigh on the outer side. Pin 90 is short: stem ≈3 ball diameters.

The drawing agrees with the text. Added detail: the armor is a two-part sandwich (frame 70A + shell 70B) and both sockets are in the frame, so the shell is purely cosmetic.

**Single-axis rebuild (inference):** this is the most servo-friendly armor drive in the set, because it is driven by the limb itself and has built-in slack. For a knee, the equivalent is a kneepad or shin plate hung from the thigh on a ball and tied to the shin by a short two-ball link: it follows the bend at a reduced angle set by where the tie attaches, and a jam just pops a ball. Printed resin ball sockets crack when snapped together; print the socket split and screw or glue it closed, or use bought metal/nylon ball links (RC car type).

---

## 8. JP7069288B1 — front skirt on two double-socket arms

Files: `JP7069288B1/fig01…fig06.png`. Direction arrows on every figure.

- **Fig. 3** — exploded waist 102: frame 201a, parts 201b–201g, front armor 202, side armors 203 and 204.
- **Fig. 4** — the mechanism exploded: armor 202 with two balls 402a and 402b on the inside of its upper part; arms 403 and 404, each with a lower socket (403a, 404a) and an upper socket (403b, 404b); waist frame 201a with two balls 405a and 405b on its front, hip shafts 406a/406b, plate 407.
- **Fig. 5 (a)–(d)** — side views. (a)(b): armor swinging back and forward about the **lower** joint (socket 403a on ball 405a). (c)(d): the same about the **upper** joint (ball 402a in socket 403b). Solid = one position, dashed = the other.
- **Fig. 6 (a)–(c)** — top views: neutral; both arms swung sideways about balls 405a/405b; armor yawed with one end forward.

Geometry (estimates): arm length between socket centres ≈2 ball diameters. The two waist balls are ≈3 ball diameters apart, either side of the centre line. The arms stand roughly upright: the armor's balls are above the waist balls. Each joint gives roughly ±20–25° in the side views; armor yaw in Fig. 6(c) ≈15–20°. The armor's mounting block is in the top 15–20% of its height, so the plate hangs like a pendulum.

**Correction:** the report says each arm has "a ball socket at the body end and at the armor end". More exactly: both **balls are on the fixed parts** (waist and armor) and each arm is a dog-bone with **two sockets**. That matters for printing (sockets are the weak feature).

**Single-axis rebuild (inference):** not a knee part, but the principle (two short parallel double-jointed arms let a plate be shoved aside in any direction by the limb) can be used for a front knee or thigh plate that the shin pushes out of the way. It is passive: the limb does the pushing, so the servo only feels contact friction. It also has no defined rest position without friction, which printed resin sockets will not hold for long; add a light return spring or a magnet for the home position.

---

## 9. JP7614285B1 — double elbow with sliding housings

Files: `JP7614285B1/fig01…fig07.png`. Direction arrows on the figures.

- **Fig. 3 (a)(b)(c)** — frame parts: upper arm frame 201 with first axis 301; intermediate member 202 (ring 302 on axis 301, S-shaped body, tongue 303 at the lower end); lower elbow part 203 (half-drum with slot 304 for the tongue and shaft 305).
- **Fig. 4 (a)(b)(c)** — bending: (a) straight; (b) rotation at axis 301 by ≈45°; (c) further ≈40° at axis 305. Housings 211, 212, 213 in dotted outline; in (c) a wedge-shaped gap of ≈40° opens between 211 and 212/213 at the back of the elbow.
- **Fig. 5 (a)(b)(c)** — (a) frame from the front with sideways pins 505/506 (upper) and 501/502 (lower); (b) inside of housing 212 with two U-shaped notches 503 and 504, double arrows along their length; (c) assembled, pins 501/502 sitting in the notches.
- **Fig. 6 (a)(b)** — long section of the arm (parts 103a, 201–203, 205–208, housings 210–213): (b) shows housings 211 and 212 shifted down the frame (block arrows), opening a gap below 210.

Geometry (estimates): axes 301 and 305 are ≈1.6–1.8 ring diameters apart. Notches 503/504 are ≈2–2.5 pin diameters deep. The slide seen in Fig. 6 is small, ≈0.1 of housing 211's length (about one pin diameter).

The drawings agree with the text. Added: the slide is a simple pin-in-open-notch fit, no springs or links, and the housings are moved by hand or by contact.

**Single-axis rebuild (inference):** for a one-axis joint the useful part is only the floating housing: hang the knee-side shell on two pins in open-ended notches so it can slide a pin diameter along the limb when the other shell touches it. That buys a few extra degrees of bend for no parts. It needs something to push it back (gravity works on a shin, not on a thigh), and resin notches should be closed into slots so the shell cannot fall off.

---

## 10. JP7462493B2 — pre-assembled ABS/PP click joint on the runner

Files: `JP7462493B2/fig01…fig16.png`. Figure numbers assumed equal to file order (16 files, 16 figures); figs 1, 2, 4, 11, 12, 15 viewed.

### What the figures show

- **Fig. 1** — toy 2 in outline with connecting parts 6 placed in both elbows, both knees, and at the roots of wing panels 4.
- **Fig. 2 — the runner 8.** A rectangular frame with rounded corners, one horizontal cross-runner at mid height and two vertical dividers, giving a 3 × 2 grid of bays. One connecting part 6 stands upright in each bay (six identical parts per runner). Each part is gated at **both ends** (a short stub from the frame above and from the cross-runner below) and by a comb of **six short horizontal runners per side** that reach in to the hinge areas — these feed the second-shot bearing parts and the claws. Two tabs stick out of the frame on the left (joined by a bar) and one on the right; I take these to be handling or sprue features, the figure does not label them.
- **Fig. 4** — top view of one part 6, X = long axis. Left to right: shaft part 10a (plate with hole 17, arms 15, shaft 11, claw 13), bearing part 20a (two sleeves 21a and 21b side by side, joined by bridge 26), intermediate part 30 (shafts 31a/31b, claws 33a/33b, arms 35, central socket 37), bearing part 20b, shaft part 10b. Dotted hatching marks the bearing parts (the second material).
- **Fig. 11** — side view of the whole strip (≈ flat, slightly bowed) and an enlarged section of one hinge: shaft 11 (round) inside sleeve 21a; the sleeve's outside has three V-grooves 22a, 22b, 22c; claw 13 is a pointed wedge on the end of the plate between two arms 15, sitting in groove 22c; 23 marks a stop face on the sleeve.
- **Fig. 12** — part 6 inside a long wing panel 4 (41, 42 outer panels, 43 centre cover), showing how thin the joint is relative to the panel.
- **Fig. 15** — strip folded at 20b, with two enlargements: claw 33a now in groove 22a on sleeve 21b, claw 13 in groove 22a on sleeve 21a.

### Geometry (estimates)

- Each hinge is a **pair of parallel axes** one sleeve diameter apart (one sleeve on the outer part's shaft, one on the intermediate part's shaft), so the strip has four axes in all, as the text says.
- Sleeve outer diameter ≈1.8–1.9 × shaft diameter (wall ≈0.4–0.45 shaft diameters).
- Grooves: three V-notches about 40–45° apart on the sleeve, each ≈0.1 sleeve diameter deep. Three positions per axis; two axes per hinge.
- Claw: a wedge with ≈90° included angle on a short neck; the two arms 15 either side of it carry the shaft, so the claw is a separate cantilever between them.
- Part proportions (Fig. 4): overall length ≈5 × width; intermediate part ≈45% of the length.

The drawing agrees with the text. Added: the runner layout above, and the fact that the click claw is a cantilever **between** the two shaft-carrying arms, which is why it can flex without loosening the shaft.

### Single-axis rebuild (inference)

The moulding trick (second material shot around the first so the joint comes off the runner assembled) has no direct resin-printing equivalent: a print-in-place hinge in one resin needs ≥0.3 mm gaps and ends up loose, and resin claws fatigue and snap. What transfers is the layout: a detent sleeve with V-grooves and a wedge claw on its own cantilever. For a servo-driven joint a click detent fights the servo and is not wanted on the driven axis at all; it is useful only on passive armor hinges (flaps, skirts) that should hold two or three set positions. Build those from two materials by assembly instead of by moulding: a printed resin sleeve with grooves, and a claw cut from spring steel or printed in a tough filament (PETG/nylon), not resin. The runner figure is still a useful model for laying out a resin print plate: identical parts in bays, supported at both ends and along the functional edges, with the support contacts on non-mating faces.

---

## Not analysed

- `JP7642914B1/fig01…fig06.png` — saved, not viewed.
- `JP2021062214A/seq01…seq10.png` — A-publication of JP6810781B1 (the B1 page has no images); saved, not viewed; figure numbers not confirmed.
- `JP3136840U/seq01…seq23.png` — saved, not viewed; figure numbers not confirmed.
- JP6285394B2 — no images on its Google Patents page and no family member with images found. JP6774541B1 — no images on its page; covered by CN111790164A.

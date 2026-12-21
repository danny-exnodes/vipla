> Báo cáo gốc của luồng tra cứu (tiếng Anh, nguyên văn, trích bằng mã từ bản ghi phiên 2026-12-21). Chỉ đọc chữ, không xem ảnh. Xem README.md để biết cách đọc.

# Japanese robot-kit frames, joints and linked armor — research report

**Method caveat.** Every page was read through a fetch tool that summarizes text, so I did not view photos myself, and "source says" means the page text as summarized. Three pages came through with garbled Japanese (MONOist, the kakakumag pages); I flag those. Dalong.net is a Korean reviewer's site (English pages), not Japanese, but it was the most detailed teardown source that would load. schizophonic9.com (timeout), toy-people.com and p-bandai.jp (403) and several bandai-hobby.net special pages (404) could not be opened.

**Biggest gap.** No source showed the internal link geometry of any linked armor (pin positions, slot shapes, lever ratios); sources say what moves, not how. The "to copy" columns are my inference throughout.

Short source keys are expanded in §5.

## 1. Mechanism patterns by body region

### Knee

| Pattern | Kit(s) | What the source says | To copy on a printed servo robot (inference) | Source |
|---|---|---|---|---|
| Split-and-fold knee with sliding thigh armor | MG Gundam Mk-II 2.0 | Split-and-fold knee taken from the PG; adds a sliding thigh armor the PG lacks; "a central protrusion moves in sync"; bends further than the PG. | Two parallel knee axes with a middle block; thigh shell on a short rail, pushed by a pin on the middle block. Only one axis needs a servo if a link constrains the second. | D-m86 |
| Thigh armor slide with linked follower | MG RX-78-2 Ver.3.0 | "Double-split linked" knee links thigh and knee; when the thigh armor slides, a gray piece at the front-centre bottom moves down with it. Reviewer: joints less sturdy than 2.0, blamed on part count and gimmicks. | One driven slider carrying a second small plate through a slot. Expect added play; keep the load path in the frame. | D-m172, GW-2013 |
| Sliding knee insert only | MG Sazabi Ver.Ka | Bending the knee slides only the black knee section upward via a linked gimmick; leg armor itself does not slide; internal cylinders move slightly. | Cheapest visible linkage: one small slider on a cam or pin from the shin. Good first prototype. | D-m175 |
| Two-stage knee with retracting calf verniers | RG Nu | Knee splits up to the kneecap and moves in two stages; moving cylinder inside the knee; calf verniers "link up and retract in sync", extending range; thighs have slide armor. | Rear calf part must retract or hinge away as the knee closes — a link from thigh to rear calf plate. | D-rg32 |
| Four-stage bend and slide, rear calf opens | RG RX-78-2 Ver.2.0 | "Four-stage bend and slide"; rear calf armor opens; no Advanced MS Joint. | Rear calf flap on its own hinge, spring-returned or link-driven. | D-rg40, KM-21236 |
| Rear knee armor drops | MG Barbatos | Rear knee armor lowers to increase knee range; kneeling is easy. | Passive hinged plate pushed by the thigh; no link needed. | D-m212 |
| Extending knee slide with lock pin | MG Zeta 2.0 | Knee connector is a slide with a locking pin; lower leg extends before folding; the structure behind the knee slides up automatically as it folds. | Telescoping knee is hard to servo; copy only the auto-sliding rear cover. | D-m87 |
| Linked pop-out knee frame | MG Unicorn Ver.Ka, PG Unicorn | MG: pulling rear verniers down pops the knee frame out, then it is pulled by hand to a click; the only linked gimmick in the kit; knee bends only about 80°. PG: multi-layer linked knee frame, folds fully, firm click tabs. | Click tabs (detents) hold deployed armor; the MG shows that transformation gimmicks cost range. | D-mg102, D-p14 |
| Cylinders that follow | MG Gundam 2.0, MG Nu Ver.Ka, RG Sazabi, RG Hi-Nu, MG Barbatos | Linked cylinders above and below knee (2.0); Nu Ver.Ka cylinder pops out if the knee is over-bent; Barbatos chrome cylinders across the body "don't pop out". | Dummy piston: rod pinned at one end, sleeve pivoting at the other. Give the rod more stroke than the servo range. | D-m111, D-m162, D-m212 |
| Linked calf thrusters | MGEX Strike Freedom | Thigh and knee have slide and linked-slide gimmicks; three calf thrusters are linked and rise together. | One bar ganging several flaps. | D-mgex02 |
| Leg-bend linkage on die-cast frame | Metal Build Aile Strike | Bending the leg moves shin and knee parts together; frame is die-cast. | Same principle with a metal load path. | GW-MB |

### Shoulder

| Pattern | Kit(s) | What the source says | To copy (inference) | Source |
|---|---|---|---|---|
| Pull-out then swing-forward | MG Sazabi Ver.Ka, RG Nu, RG Hi-Nu, RG RX-78-2 2.0, RG Zeong, PGU RX-78-2 | Shoulder is pulled outward, then swung forward (RG Nu about 90° forward). RG 2.0 armor lifts slightly for range; PGU armor opens upward to raise the shoulder further. | The pull-out is a manual prismatic step; on a servo robot replace it with a fixed outboard offset or a passive detented slide. Hinge the armor so the arm pushes it up. | D-m175, D-rg32, D-rg36, D-rg40, D-rg34, D-p19 |
| Outer armor and inner cover move together | MG RX-78-2 Ver.3.0 | Outer shoulder armor and inner cover move together for vertical travel; armor "feels loose". | Hang armor from the frame on its own hinge, not rigidly on the arm; add a detent. | D-m172 |
| Rotating plate held by a lock pin | RG Sazabi | Rotating plate connects shoulder to torso; a pin inside the back armor presses on it so it cannot pop out. | Captive retention for a heavy armored shoulder. | D-rg29 |
| Joint mounted on the back of the torso | MG Nu Ver.Ka | Shoulder joint attaches at the torso rear, so shoulders splay outward; armor slides outward smoothly. | Moving the pivot rearward buys forward reach without a pull-out. | D-m162 |
| Cylinders define the range | MG Gundam 2.0, MG Barbatos | 2.0: six parts per shoulder connection, rear cylinders flex and define range; about 90° on bare frame, less with armor. Barbatos: double-cylinder shoulder. | Check range with armor fitted, not on the frame. | D-m111, D-m212 |
| Extra forward-swing joint | MG Zeta 2.0 | Extra joint swings the shoulder forward about 30°. | A candidate for a passive detented axis. | D-m87 |
| Failures | PG Unicorn, PG 00 Raiser | Unicorn shoulder too weak to hold a raised weapon (space taken by the transformation gimmick). 00 uses button-release "clutch joints" (eight in total) that lock firmly. | Friction joints fail under moment at 1/60 scale; locking or driven joints are needed. | D-p14, D-p12 |

### Elbow and forearm

| Pattern | Kit(s) | What the source says | To copy (inference) | Source |
|---|---|---|---|---|
| Arm armor slides inward on bend | MG Mk-II 2.0 | Bending the elbow slides part of the arm armor inward, as on the PG. | Slider driven by the forearm. | D-m86 |
| Elbow and forearm slide | MG RX-78-2 Ver.3.0 | Armor slides on the elbow; forearm slide is stiff with little travel. | Printed sliders need generous clearance. | D-m172 |
| Hidden cylinder and tandem armor | MG Nu Ver.Ka | Forearm cylinder extends when the elbow bends; pulling the lower inner forearm armor moves the opposite armor in tandem. | Two panels coupled by a rocker. | D-m162 |
| Joint extends from inside the arm | RG Zeong | Elbow joint extends out of the arm, so it bends further than the design suggests. | Recessed pivot on a short extending carrier. | D-rg34 |
| Wrist-linked pop-up | RG Hi-Nu | Bending the right wrist down pops the forearm vulcan out. | Small cam on the wrist axis. | D-rg36 |

### Torso and waist

| Pattern | Kit(s) | What the source says | To copy (inference) | Source |
|---|---|---|---|---|
| Wide-range waist with pull-out step | RG Nu, RG Hi-Nu | Reviewer says the waist moves "almost 120 degrees forward and back"; a lower rear section pulls out one step for more forward lean; bent areas look hollow. Hi-Nu waist armor also rotates. | Two stacked pitch axes; accept visible gaps or add sliding infill plates. | D-rg32, D-rg36 |
| Two-stage waist | RG Zeong, RG RX-78-2 2.0 | Zeong: two-stage joint, extends and bends, no side bend; chest verniers are pushed open by torso lean ("not a true linked mechanism"). RG 2.0: lock pin on the back joins upper and lower body; movable section on top of the Core Block; bends forward in two stages. | "Pushed open by contact" is the cheapest linkage; use it before real links. | D-rg34, D-rg40 |
| Crossing torso sides | MGEX Strike Freedom | Bending sideways makes the two torso sides cross and move in opposite directions. | Left and right side plates on a common rocker for waist roll. | D-mgex02 |
| Extension with lock cover | MG Nu Ver.Ka, MG Unicorn Ver.Ka | Nu: lifting a rear cover extends the waist, pushing it down locks; lock part D1-12 has two fragile pins. Unicorn: waist extends about 3 mm, rear stopper with two holes. | Two-position pin-in-hole locks suit printed parts; make pins thick. | D-m162, D-mg102 |
| Detented waist | PG Strike Freedom | Waist locks at set intervals; rear locking pin works poorly and forces a forward lean. | Detents fight servo holding; pick one. | D-p13 |
| Failure | PGU RX-78-2 | Waist extension is stiffer than the pin joining upper and lower body, so lifting by the chest pulls the waist out. | Retention must be stronger than any sliding friction above it. | D-p19 |

### Hip and skirt

| Pattern | Kit(s) | What the source says | To copy (inference) | Source |
|---|---|---|---|---|
| Sliding hip axle with lock | RG Nu, RG Hi-Nu, RG Sazabi, RG Zeong, PGU Nu, MG Barbatos, PG Unicorn, PG 00 | Each hip mount slides independently and locks: pin underneath (RG Nu), larger stopper and cover (Hi-Nu), pull-down vernier section (Sazabi), twist plate (PGU Nu), pin pulled down (Barbatos). PG Unicorn rotates the hip 90° forward and lowers it, held by a pin. | Manual two-position hip block; on a servo robot fix the axle in the "down" position if the skirt allows. | D-rg32, D-rg36, D-rg29, D-rg34, D-p20, D-m212, D-p14, D-p12 |
| Pelvis lift | RG RX-78-2 2.0, PGU RX-78-2 | RG: deploying the rear hip joint raises the pelvis, so the thigh lifts higher; fiddly. PGU: a "lift gimmick" spreads the lower body front and back to raise the waist plate; hip still limited. | Complex; skip unless the skirt design forces it. | D-rg40, D-p19 |
| Skirt carrier spreads sideways | RG Sazabi, RG Hi-Nu | The plate holding front and side skirts spreads sideways; Hi-Nu knees nearly reach the chest. | Mount skirts on a hinged carrier the thigh pushes outward. | D-rg29, D-rg36 |
| Linked skirts | MG Sazabi Ver.Ka, MG Gundam 2.0, PGU RX-78-2 | Sazabi: pulling the rear skirt bottom opens four linked panels. 2.0: rear and side skirt on an L-shaped piece move in sync; reviewer says it adds no range. PGU: skirt lock links front and back skirts via system-insert parts; "does not help much". | Gang-open panels are good for display; reviewers rate two of three skirt links ineffective. | D-m175, D-m111, D-p19 |
| Offset or rotating hip peg | MG Nu Ver.Ka, MG Gundam 2.0, MG Mk-II 2.0 | Nu: rotating disc with offset pin; pin is too tight in the polycap, so the disc spins instead. 2.0: peg offset forward. Mk-II: leg pin slides fore-aft, locks internally. | Order frictions deliberately so the intended axis moves first. | D-m162, D-m111, D-m86 |
| Retention and extra axis | RG Sazabi, MGEX Strike Freedom, Metal Build Aile Strike | Sazabi: T-shaped pin stops thighs pulling out. MGEX: extra side-bending joint between hip and thigh. Metal Build: front skirt has its own joint so it moves in deep bends. | T-pin or bayonet retention for clip-on legs. | D-rg29, D-mgex02, GW-MB |
| Failure | MG Sazabi Ver.Ka, MG Nu Ver.Ka, MG 3.0 | Front skirts block or pop off when the leg lifts; ball-joint hips loosen with use. | Hinge skirts with captive pins, not friction pegs. | D-m175, D-m162, D-m172 |

### Ankle and foot

| Pattern | Kit(s) | What the source says | To copy (inference) | Source |
|---|---|---|---|---|
| Ankle armor on the guard, not the sole | MG Gundam 2.0 | Double-joint ankle; cylinders front and back; rear ankle armor attaches to the ankle guard, increasing flexibility; covers click on small pegs but still fall off. | Mount ankle guards to the shin-side frame on their own hinge. | D-m111 |
| Cylinders linked to ankle pitch | MG Mk-II 2.0 | Plated cylinders in front of the ankle linked to fore-aft movement; toes bend fully. | Dummy pistons as above. | D-m86 |
| Rear foot armor on a ball joint | MG RX-78-2 Ver.3.0 | White rear foot armor on a wide ball joint increases backward bend; sole in three sections is awkward for standing; ankle assembly can pop out. | A walking robot needs a rigid one-piece sole; don't copy segmented feet. | D-m172 |
| Ankle height flip | RG RX-78-2 2.0 | Flipping part G32 raises the ankle about 1 mm and roughly doubles side tilt, exposing the joint; knee can nearly touch the ground with the foot flat. | Roll range is bought with ankle-to-guard clearance. | D-rg40 |
| Crossing ankle frames | MGEX Strike Freedom | Bending the ankle makes left and right ankle frame pieces cross and move up and down alternately; calf armor also crosses on side tilt. | Rocker-coupled side plates for ankle roll. | D-mgex02 |
| Foot-linked rear cover | MG Zeta 2.0 | Folding the foot up automatically slides open a rear leg cover. | Cam from ankle pitch to a calf cover. | D-m87 |
| Cap stacking for load | PG Unicorn | Four polycaps plus two POM caps per ankle; stable fore-aft, slightly loose sideways. | Not relevant when servo-held. | D-p14 |

### Neck and head

| Pattern | Kit(s) | What the source says | To copy (inference) | Source |
|---|---|---|---|---|
| Double-joint neck with cylinder | MG Gundam 2.0, PGU RX-78-2 | 2.0: double joint, front cylinder; neck stiffer than other joints. PGU: articulated cylinders "link naturally". | Two pitch axes; one servo plus a passive follower. | D-m111, D-p19 |
| Rising neck | MG Nu Ver.Ka | Neck section rises so the head tilts back far. | Passive slide. | D-m162 |
| Neck-linked mono-eye | RG Zeong | Turning the neck rotates the mono-eye the same way automatically; vertical is manual. | Gear or lever from neck yaw to eye. | D-rg34 |
| Fixed head, driven eye | ZEONIC TECHNICS Zaku | Head does not move; one servo drives the mono-eye. | Spend the head servo on the most visible motion. | FM-2019 |

## 2. By maker and line

**Bandai materials history** (MONOist, garbled; Wikipedia)
- PS from the first kit in July 1980; PS joints loosen.
- PE polycaps adopted around December 1980 for low friction (MONOist). Wikipedia says many kits used them from 1983.
- ABS introduced with MG in July 1995 for rigidity.
- KPS (reinforced PS): development from 2007; first kit October 2010 (HG GPB-06F). It is labelled "PS" on packaging, flows better and cools faster than ABS.
- PS is melted at about 220–230°C.
- A search-result summary of a fan encyclopedia (not opened) says KPS holds poses well but struggles with weight on kits over about 20 cm.

**HG**
- Wikipedia: ABS in stressed areas of some HG; recent HGUC pairs KPS with PC-002 polycaps.
- I found no source describing a specific fully polycap-less HG joint design.

**MG**
- 1995 RX-78-2: inner mechanics only in parts of the arms and legs.
- Ver.1.5 (2000): one-piece moving leg frame from PG technology.
- G Gundam kits (2001): full-body frame.
- F91 (2006): full frame, polycap-less joints.
- Ver.2.0 (2007–08): armor attached over a full frame nearly everywhere.
- Wikipedia: ABS for loaded or wearing parts; metal screws in frames; metal parts in joints.
- Mk-II 2.0 copies the PG layout closely.
- Sazabi Ver.Ka reuses the polycap runner from the 13-year-older MG Sazabi.
- Barbatos has no polycaps: strong but slight wobble.
- MGEX Strike Freedom: single (non-phased) frame with three plating types, two gold moldings and metal stickers.
- MGSD and MGEX Unicorn mechanics: nothing found.

**RG**
- Advanced MS Joint: PP molded first, high-impact ABS over it, giving a pre-assembled skeleton on the runner. Wikipedia quotes melt points of about 170°C (PP) and 110°C (ABS).
- From Tallgeese EW the main frame is KPS, with the pre-assembled joint kept only for awkward spots.
- RG Sazabi: only shoulder, arm and skirt gimmick parts.
- RG Nu: only fin-funnel hinges; the body is polycap-less and holds by part fit.
- RG RX-78-2 2.0: none; frame built from separate parts like an MG.
- RG Zeong fingers: single-piece system insert.

**PG**
- 1998 RX-78: full frame, dozens of hatches (weak retention), a "4-piston multi-joint" hip instead of a ball joint, close to 1 kg, ankles and elbows creep under load.
- PG 00: button clutch joints; polycap hips and ankles "strongest of any PG".
- PG Strike Freedom: polycap plus soft plastic plus gear joints; thigh slide; wing connector breaks under load.
- PG Unicorn: POM caps plus polycaps.

**PG Unleashed RX-78-2**
- Five phases: insert frame, mechanical parts, truss frame (plated and metallic), armor, lighting and hatches.
- Leg insert frame is 180 mm; over 90 movable axes; each leg joint has a slide mechanism.
- Aluminium vulcans and metal verniers; neodymium magnets for the shield; cockpit armor press acts as the LED switch.
- 662 parts, about 300 mm tall.
- Dalong counts 61 hatches; a search summary of a Bandai PDF I could not open says 53.

**ZEONIC TECHNICS Zaku** (Bandai with Kondo Kagaku)
- About 30 cm (roughly 1/60), about 1.1 kg, 17 servos: five per leg, three per arm, one mono-eye.
- Per Famitsu (as summarized): no elbow servos, upper-arm yaw is turned by hand, head fixed.
- "SmartBridge" board based on Kondo RCB-4mini; gyro and chest distance sensor.
- Structural parts and "exterior system parts" are separate groups in the box; everything is screwed.
- A builder says frequently opened parts such as the backpack need a better fastener than many screws, and that servo size dictates the body shape (fine for a fat Zaku, too big for a slim Gundam).
- Walking drifts and needs per-servo trim.
- Build time: 6 h for two people (Game Watch) versus about 28 h (dev.to).
- Price 98,890 yen with tax.
- Servo model not stated anywhere.
- No source described how the armor is shaped around or fixed over the servos.

**Kondo KRS-3302** (the KXR-family servo; that the Zaku uses it is my assumption, not confirmed)
- 32.5 × 26 × 26 mm, 26.4 g, 6.7 kg·cm at 7.4 V, 0.16 s/60°, 270° range.
- Resin gears; bottom case takes a free horn; daisy-chain serial.

**Kotobukiya**
- Frame Arms is a common "Frame Architect" skeleton (1/100) with armor; frame and armor both carry 3 mm joints.
- Versions: pre-assembled ABS (2009), then PS (2013, 2016, 2021).
- The Renewal version changed the polycap diameter from 3.2 mm to 3 mm; the first version shed parts easily.
- Hexa Gear (1/24): 3 mm joints shared with Frame Arms and Megami Device. A shop description (search snippet only) mentions hex-hole frames, 2 mm-pitch scribing and 3 mm hardpoints.

**Kaiyodo Revoltech**
- Revolver Joint with built-in ratchet, designed to stop joints sagging with wear.
- Balls 5, 6, 8 and 10 mm (doubles 6 and 8 mm); the 4 mm version has no click.

**Bandai 30MM**
- Search snippets only: 3 mm holes all over the body; parts removable after assembly.
- "C-joint" was not verified.

**Metal Build**
- Die-cast frame visible through armor gaps; leg-bend linkage (see knee table).

**Moderoid, Riobot, Robot Spirits, Volks, figma/PLAMAX**
- Nothing mechanical found.

## 3. Numbers

| Item | Value | Source |
|---|---|---|
| RX-78 model heights | 1/144 ≈ 12.5 cm; 1/100 ≈ 18 cm; 1/60 ≈ 30 cm | W-Gunpla |
| PGU RX-78-2 | 662 parts, about 300 mm, 90+ axes, 180 mm leg insert frame | FM-2020 |
| PGU Nu | 1,277 parts, 79 runners, box 8 kg | D-p20 |
| PG RX-78 (1998) | close to 1 kg | D-p01 |
| RG Nu waist / shoulder | about 120° fore-aft (reviewer) / about 90° forward | D-rg32 |
| MG Gundam 2.0 waist / shoulder | about ±10° / about 90° on frame | D-m111 |
| MG Zeta 2.0 shoulder swing | about 30° | D-m87 |
| MG Unicorn knee / waist extension | about 80° / about 3 mm | D-mg102 |
| RG 2.0 ankle lift | about 1 mm, doubles side tilt | D-rg40 |
| Kotobukiya peg standard | 3 mm (polycap 3.2 → 3 mm) | W-FA |
| Revoltech balls | 4, 5, 6, 8, 10 mm | W-Revo |
| Zeonic Technics Zaku | 30 cm, 1.1 kg, 17 servos | GW-ZT1, GW-ZT3 |
| KRS-3302 | 32.5 × 26 × 26 mm, 26.4 g, 6.7 kg·cm | Kondo |
| PS melt / clamp force | 220–230°C / 50–150 t | MONOist (garbled) |

## 4. Not found or unverified

- Bandai 3 mm / 2 mm peg and ball diameters, and wall thickness: no source.
- A knee range above 150° as a stated figure: none; reviews say only "folds fully".
- Kneecap following at half angle: not stated anywhere; inference only.
- "ムーバブルアーマー" for MG 3.0 and "マルチリンク・ギミック" for RG Nu: search snippets only.
- MGEX Unicorn, MGSD, MG Ex-S 1.5 (a snippet says many polycaps and many small screws), MG Sazabi Ver.Ka Japanese review, PG Unleashed official pages, Hobby Japan/Dengeki designer interviews, bandaispirits.co.jp/story: not opened or nothing mechanical.
- The walkerplus interview headline mentions 0.1 mm design, but the body gives no tolerance figures.
- The project's end-of-session Serena checkpoint was not written, because this task was read-only.

## 5. Sources opened, and where the visuals are

Dalong review pages have dedicated photo sets for frame-only views, armor removed, and individual gimmicks (knee, hip pin, shoulder). The RG Nu, MG 3.0, PGU and Sazabi Ver.Ka pages are the best for this.

Dalong.net:
- D-m175: https://www.dalong.net/reviews/mg/m175/m175_p_e.htm
- D-m162: https://www.dalong.net/reviews/mg/m162/m162_p_e.htm
- D-m172: https://www.dalong.net/reviews/mg/m172/m172_p_e.htm
- D-m111: https://www.dalong.net/reviews/mg/m111/m111_p_e.htm
- D-m86: https://www.dalong.net/reviews/mg/m86/m86_p_e.htm
- D-m87: https://www.dalong.net/reviews/mg/m87/m87_p_e.htm
- D-m212: https://www.dalong.net/reviews/mg/m212/m212_p_e.htm
- D-mg102: https://www.dalong.net/reviews/mg/mg102/mg102_p_e.htm
- D-mgex02: https://www.dalong.net/reviews/mg/mgex02/mgex02_p_e.htm
- D-rg29: https://www.dalong.net/reviews/rg/rg29/rg29_p_e.htm
- D-rg32: https://www.dalong.net/reviews/rg/rg32/rg32_p_e.htm
- D-rg34: https://www.dalong.net/reviews/rg/rg34/rg34_p_e.htm
- D-rg36: https://www.dalong.net/reviews/rg/rg36/rg36_p_e.htm
- D-rg40: https://www.dalong.net/reviews/rg/rg40/rg40_p_e.htm
- D-p01: https://www.dalong.net/reviews/pg/p01/p01_p_e.htm
- D-p12: https://www.dalong.net/reviews/pg/p12/p12_p_e.htm
- D-p13: https://www.dalong.net/reviews/pg/p13/p13_p_e.htm
- D-p14: https://www.dalong.net/reviews/pg/p14/p14_p_e.htm
- D-p19: https://www.dalong.net/reviews/pg/p19/p19_p_e.htm
- D-p20: https://www.dalong.net/reviews/pg/p20/p20_p_e.htm

Press and official:
- FM-2020 (PGU): https://www.famitsu.com/news/202010/08207333.html
- FM-2019 (Zeonic Technics): https://www.famitsu.com/news/201911/30187589.html
- GW-2013 (MG 3.0): https://game.watch.impress.co.jp/docs/news/20130517_599869.html
- GW-MB (Metal Build): https://game.watch.impress.co.jp/docs/series/tamashii/1137102.html
- GW-ZT1: https://game.watch.impress.co.jp/docs/news/1190575.html
- GW-ZT2: https://game.watch.impress.co.jp/docs/kikaku/1221987.html
- GW-ZT3: https://game.watch.impress.co.jp/docs/kikaku/1224256.html
- Hexa Gear: https://game.watch.impress.co.jp/docs/news/1233140.html
- ITmedia (Zeonic concept): https://www.itmedia.co.jp/news/spv/1810/16/news063.html
- dev.to build report: https://dev.to/hiromichinomata/learn-biped-robot-by-zaku-zeonic-technics-2k70
- Kondo: https://kondo-robot.com/product/03146
- MONOist: https://monoist.itmedia.co.jp/mn/articles/2601/14/news005.html (also `_2`, `_3`)
- KM-21236: https://kakakumag.com/hobby/?id=21236
- KM-14284: https://kakakumag.com/hobby/?id=14284
- Walkerplus interview: https://www.walkerplus.com/special/fandomplus/article/1146545/
- Dengeki (MG Full Armor Thunderbolt; nothing on linkage): https://hobby.dengeki.com/reviews/233828/
- Bandai web manuals (index opened only; search by brand, name or JAN; detail pages like `/menus/detail/5946`): https://manual.bandai-hobby.net/

Wikipedia (ja):
- W-MG: https://ja.wikipedia.org/wiki/マスターグレード
- W-RG: https://ja.wikipedia.org/wiki/リアルグレード
- W-PG: https://ja.wikipedia.org/wiki/パーフェクトグレード
- W-Gunpla: https://ja.wikipedia.org/wiki/ガンプラ
- W-FA: https://ja.wikipedia.org/wiki/フレームアームズ
- W-Revo: https://ja.wikipedia.org/wiki/リボルテック
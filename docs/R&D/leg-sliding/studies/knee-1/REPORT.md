# Concept study knee-1 (23 Dec 2026, not independently checked)

Knee concept with the fewest parts: it works in the computer model, but it does not reach 100 deg. The complete leg bends to 82 deg with the look kept (start state: contact at 19.4 deg), or to 90 deg if the white rear edges of the thigh are trimmed visibly. Past straight, both settings reach 5 deg with gaps kept (start: contact at 0.7).

TWO SETTINGS, same mechanism
- "strict": 82 deg. First gap lost at 82.6, first contact at 83.5. Every view stays within 0.1 points of leg-v3 (worst: back_L colour -0.077).
- "deep": 90 deg. First gap lost at 90.55, first contact at 91.1. Costs 0.42 / 0.39 points of colour in the back views, over the 0.1 limit.

HOW IT WORKS
- Front slide: the black slot piece above the kneecap becomes front_plate, with a hidden apron behind the front carbon. A 1.0 mm steel wire from an eye on the knee block pulls it down (crank 16 mm, wire 13.97 mm). It runs on two 1.5 mm steel rods in a guide block on the thigh bone, always 7.5 mm engaged. No spring, no servo. Travel is 10.7 mm at 82 deg, 11.9 mm at 90 deg and 0.5 mm upward at -5 deg.
- Knee arch: split. The low rear band rides on the knee block (half the angle). The rest stays on the thigh and gets a dark back wall that follows the path of the calf at a constant distance.
- Shin: a dark wall behind its front mouth closes the opening that appears when the skirt lifts away.
- Other covers: only cut where the swept volumes require it, plus three small paint areas on hidden parts.
- Frame: the thigh bone loses the two rear arms that only carried the arch (545 mm3) and gains the guide block. The knee block gains 32 mm3 for the wire eye.

WHAT BLOCKS NEXT
- Strict: shin_shell x thigh_shell_outer 83.5; shin_shell x thigh_shell_inner 87.3; knee_disc_in x thigh_shell_inner 88.7; knee_arch x post and shin shell about 91.7.
- Deep: shin_shell x both white thigh shells 91.1; knee_arch x post and shin shell about 91.7.
- Past straight, both: knee_skirt x shin_front_wall -6.3; knee_skirt x shin_shell -7.0.
- Beyond 82-90 deg the calf passes through the white thigh shells. An early trial cut to 100 deg cost 2.9 points of colour in the back views, so 100 needs moving white rear panels or another shape there.

WEAKNESSES
1. Seen from behind in the straight pose, the smooth arch is now a dark recess with a low band, and a small black nub shows at the inner disc. The score sees colour, not depth, so Danny should judge this in closeup-strict.png.
2. From about 40 deg, dark openings remain at the front between plate and kneecap and at their sides. They are not yet finished "designed mechanics".
3. The swept cuts leave stepped edges on arch, post, barrel and walls. These are rough solids and need clean redrawing. Thin spots under 0.6 mm: 1.7 % of front_plate, 1.2 % of the shin wall, 0.6 % of the arch.
4. The rear band hangs on one arm at the inner side. The arch lost its two mounting studs and is only glued. The seat of the shin wall is not designed.
5. R&D 01 lists JP4641326B2 (Konami, crank-slider knee cover) as valid until 2029. The principle is related, so a legal check is open.

## Numbers
Score change against leg-v3 in points (outline / colour). Strict: full_R 0.000/-0.032, full_L +0.047/+0.006, side2 -0.014/+0.002, back_L -0.023/-0.077, back_R -0.014/-0.047, mean 0.00/-0.03. Deep: full_R -0.005/-0.050, full_L +0.047/+0.009, side2 -0.043/-0.020, back_L -0.024/-0.421, back_R -0.015/-0.390, mean -0.01/-0.18.

Collision check with exact solids in 1 deg steps: 0 overlaps in 42,679 pose-pairs (strict, -5..82) and 47,064 (deep, -5..90).

Smallest gaps over the travel: front_plate x thigh_carbon_front 0.266 mm (sliding pair); knee_skirt x shin_shell 0.259 mm at 12 deg (same as in the start state); rods in their bores 0.10; wire in its eyes 0.047. No other checked cover pair measured below 0.295 mm. The new shin wall stays at least 1.5 mm from the ankle drive over the ankle box with the knee straight.

Parts: 112 -> 117. knee_cap_slot becomes front_plate; new are 2 rods, 1 wire, knee_arch_rear and shin_front_wall.

Mass, strict: +1.6 g in total (thigh -1.10, slide with rods +1.43, wire +0.12, knee block +0.62, shin +0.53). Deep: +1.5 g.

Knee servo, own estimate: the added parts raise the knee moment by about 22 g mm (0.002 kg cm), against 1.18 kg cm today. The factor stays near 1.28 without friction. About 74 g of drag on the slide would bring it down to 1.2.

Slide travel downward: 2.25 mm at 20 deg, 5.5 at 45, 7.6 at 60, 10.5 at 80, 11.9 at 90, 13.35 at 100.

## Not done
- 100 deg of knee bend is not reached: 82 deg with the look kept, 90 deg with visible trimming of the white rear edges
- The opening between front plate and kneecap in the bent pose is not closed to a finished surface
- Ankle covers were not touched; the complete leg still blocks at 0.4-2.9 deg at the ankle
- Knee and ankle moved together were not tested with the new covers; only the shin wall was checked against the ankle drive, with the knee straight
- Assembly order and insertion paths of the new parts were not tested (wire, rods, shin wall, rear band)
- Fastening of knee_arch, now without its two studs, and of shin_front_wall is not designed
- Friction, jamming, print tolerance, strength of the guide block, the wire eyes and the single arm were not tested; nothing was printed
- Strength of the thigh bone after removing the two rear arms was not calculated; they carried only the arch
- The 100 deg trial cut comes from an early build of this study and was not repeated on the final geometry
- Cables, the right leg and the hip were not checked
- The patent question on the crank-slider principle was only flagged, not checked

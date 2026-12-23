# Concept study ankle-2 (23 Dec 2026, not independently checked)

In the computer model, the ankle covers now allow the whole target box: toe up and down 20 deg together with roll 10 deg each way. In 231 poses with exact solids no parts overlap, but the 0.3 mm rule is not met everywhere. Nothing has been printed, loaded or moved.

**How it works**
- **Floating ring:** a dark U-shaped band, 0.9 mm thick, sits between shin and foot. It turns on the pitch axis by exactly half the ankle pitch. One 1 mm steel pin drives it, running in a slot of the ring and in mirrored spiral slots in the shin neck and in the hidden back of the outer ankle disc. There are no springs and no extra servo.
- **Sinking instep plate:** the white plate is hinged low in the shoe (y 28, z -20 in F_ankle). A cam slot on the ring lowers its upper edge about 3 mm at toe up 20, so it slips under the shin hem. At toe down it stays still.
- **Dark covers re-split:**
  - ankle_core becomes a shorter collar on the shin.
  - ankle_column becomes a neck on the shin bone instead of the ankle cross.
  - A new dark screen sits on the foot riser.

**Why the front cover must float:** at toe up 20 the plate and the foot riser leave no room for a shin-fixed cover at the front below z 7. A band at half angle fits.

**Which material gives way:** the only heavy conflict among white, metal and frame parts is the instep plate against the shin shell. Contact starts between 10 and 12.5 deg toe up and reaches 38 mm3 at the worst corner. The rest is in the dark covers; volumes and visible areas per angle are in concept.json.

**Straight pose:** every view is within 0.1 points of leg-v3. This needs blackened ankle rods and ball studs, and the front of the foot riser painted dark. The scorer does not see depth: the hollow under the front hem is deeper than before, and the two small foot discs are sunk 0.9 mm.

**Weaknesses**
- **Little room for play:** the ring 1 deg off its law leaves 0.03 mm, and 2 deg off it collides with the instep plate. The plate 1 deg off touches the outer foot disc.
- **Slot depth:** the drive slots engage the pin only 0.8-1.0 mm, below the 2 mm rule for guides.
- **Gaps under 0.3 mm that are not deliberate slides:** ring to instep plate 0.21, cam pin to foot riser 0.23, plate to foot core 0.26, plate to upper rod 0.27.
- **Toe down:** a window about 4 mm wide opens above the instep plate and shows the fin, the pin lug and a rod eye. It needs styling, or a soft skirt (idea only, not modelled).
- **Thin ring:** 22 % of its surface has walls below 0.8 mm and 4 % below 0.6 mm. Its shape comes from swept volumes and needs clean redrawing.
- **No reserve:** beyond 20 deg of pitch the first gaps are lost at once.

**Frame change:** only two small hinge ears added to foot_base (57 mm3); nothing was cut from the frame.

## Numbers
REACHED, complete ankle with covers: pitch +-20 with roll +-10, 231 poses, 0 overlaps. Contact before: toe up 0.4, toe down 0.7, roll outward 2.0, inward 2.9 deg.
ORDERED BLOCKERS beyond the box (one joint at a time, 0.5 deg steps; the motion laws are only valid to about 21-21.5 deg, where the slots end):
- Toe up, contact: drive_pin x ankle_disc_out, drive_pin x ankle_neck and cam_pin x foot_riser 22.0; drive_pin x ankle_ring 22.5; foot_disc_out x instep_plate 23.0; ankle_neck x ankle_ring 23.5. First gap lost at 20.0 (cam_pin x foot_riser).
- Toe down, contact: drive_pin x ankle_disc_out, cam_pin x ankle_ring and drive_pin x ankle_ring 22.5; ankle_neck x foot_screen 23.0; ankle_cross x ankle_neck 24.0. First gap lost at 21.0 (ankle_neck x foot_screen).
- Roll outward, contact: ankle_disc_out x foot_core and ankle_ring x instep_plate 12.5; ankle_disc_out x instep_plate 13.0. First cover gap lost at 10.0 (ankle_ring x instep_plate).
- Roll inward, contact: ankle_disc_in x foot_core 12.5; foot_screen x ankle_cross, ankle_disc_in and ankle_neck 14.0. First cover gap lost at 11.0 (ankle_disc_in x foot_core).
- The cam pin uses up its slot clearance from 8 deg of roll; no overlap inside the box.
MOTION LAWS: ring = pitch/2. Instep plate = 0.37 x (pitch - 1) deg for toe up (3.3 at 10, 7.0 at 20), 0 for toe down. Drive pin radius = 8.1 + 0.06 x pitch mm.
SMALLEST GAPS in the box, mm: ring to discs 0.19 / 0.23, ring to neck 0.20 and hinge lugs to ears 0.20 (all three deliberate, 0.2 nominal); ring x plate 0.213; cam pin x riser 0.229; foot core x plate 0.258; upper rod x plate 0.267.
SCORE change against leg-v3, colour points: full_R -0.029, full_L -0.058, side2 -0.027, back_L -0.069, back_R -0.036, mean -0.05. Outline at most 0.004 in these views. side2_far (listed only, not in the mean): colour +0.133.
MASS: 24.52 g for the new and changed parts against 26.15 g for those they replace, so 1.6 g less (resin 1.18 g/cm3, steel pins 7.85).
PART COUNT: 120 solids, was 112. Added: ring, 2 bushes, screen, 4 steel pins of 1 mm.
SWEPT VOLUME of the present dark covers inside the full box (0.3 mm limit): ankle_core 312 mm3 (162 mm2 of it visible in the straight pose), ankle_column 391 mm3 (8.5 mm2 visible), ankle_rear_plate 71 mm3 (25 mm2 visible), foot_core 10 mm3 (31 mm2 visible).
ASSEMBLY: the neck slides 33 mm straight up from below past shell, collar and calf strip without contact; the two ankle rods touch it by 2.1 and 4.2 mm3 and must be swung aside.

## Not done
- Nothing printed: tolerance, friction and force of the slots, rattle and paint wear are untested
- Ankle servo load with the added drive was not calculated (factor was 9.0 at 6 V before)
- Knee moved together with these covers was not tested; the pictures show the knee straight
- Gaps below 0.3 mm remain in four pairs that are not deliberate slides
- Ring shape not redrawn cleanly; walls below 0.8 mm remain in places on the ring, neck, foot core and the grooved outer disc
- Assembly tested only for the neck; order for ring, bushes, pins, discs and instep plate is a proposal
- Soft silicone or TPU sleeve or skirt was not modelled, only noted as an idea
- No second program checked the results independently
- Strength of ring, pins and hinge, cables, and the right leg were not checked

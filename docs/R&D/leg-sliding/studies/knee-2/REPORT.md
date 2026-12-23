# Concept study knee-2 (23 Dec 2026, not independently checked)

With layered telescoping covers, the complete left leg bends 100.3 deg at the knee before anything touches (it was 19.4), and 6.1 deg past straight (it was 0.7). This is a computer model of rough solids on prescribed motion laws; nothing was printed or loaded.

**This needs one new visible seam** in the white outer thigh shell: a curved line of about 30 mm at the rear outer side, from the existing rear seam to the rim beside the knee disc. It breaks the rule "only along existing lines", so Danny must decide. Without it the calf meets that shell at 81.5 deg; that figure comes from the start geometry, the variant was not built.

**How it moves (no extra servo)**
1. **Rear shutter** replaces the rear of the black arch. The calf rim pushes it straight up inside the thigh from 44 deg, 20.6 mm in total, on two 1.5 mm steel rods.
2. **Rear cuff** is the whole inner white shell plus the cut-off rear corner of the outer shell. It slides up and forward 8 mm on two 1.2 mm rods, led by a pin in a slot of the shutter, so the calf can enter the thigh.
3. **Front visor** is a ribbed plate carrying the slot tray. It turns about the upper knee axis on an arc rail; the knee block drags it down 31 deg by a pin with 19 deg of lost motion and pushes it back. This is a drag, not the slider-crank Danny described: a crank link on a guide around the same axis would turn 1:1 with the block and uncover the gap.
4. **Shin drum** is a fixed ribbed part hidden behind the skirt. It fills the front opening of the shin when bent.
5. **Rear centre post stays fixed.** A hidden recess in its back and moving barrel and outer drum 1.0-1.1 mm inward are enough.

**Straight pose:** every view is within 0.1 points of the start except back left, at -0.106 colour. The black rear panel sits about 2 mm deeper than now.

**First contacts when bending**
- 100.31: visor pin at the end of its slot (on the way back)
- 100.34: cuff lip x cuff rods
- 100.60: shutter x its rod
- 100.66: shutter x thigh bone
- 100.76: cuff x shutter
- 101.3-101.5: cuff and cuff lip x fixed thigh parts
- 102-104: calf x cuff and outer shell

**Weaknesses**
- There is almost no reserve above 100 deg, and gear play of about 1.5 deg each way is not covered. A software limit of 97-98 deg would be safer.
- The contact drive was not simulated. In the model the shutter stands 0.8-1.8 mm off the calf, so with a real pusher strip its travel can differ by about 1 mm and the gaps change.
- The pusher strip will leave a wear line on the painted calf.
- The knee servo factor stays at 1.21 only with very light springs (0.03 and 0.05 N, hand estimate). With 0.1 N springs it is 1.16, below the 1.2 limit. Whether such light springs return the covers is open.
- When bent, part of the knee block shows beside the visor, small see-through spots remain at the side, and the slot tray stands out in front like a small beak.

## Numbers
First contact, complete leg: bend 19.4 -> 100.34 deg (100.31 with the visor on its return side); past straight 0.7 -> 6.09 deg. The simulator copy passes its 11 self tests.
Gaps, knee -5 to 100 deg in 3 deg steps: no overlap. New sliding pairs: rods in bores 0.07-0.10 mm, visor pin in its slot 0.05, cuff pin in its slot 0.18, visor on its rail 0.20, cuff to outer shell 0.21. Other pairs with changed parts keep about 0.24 mm or more, so several are below the wanted 0.3 (42 pairs in total, listed in concept.json).
Knee with ankle box: 105 poses, changed knee parts keep at least 0.31 mm from ankle servo, horns, rods and foot.
Score change in points, outline / colour: full_R -0.018 / -0.045; full_L -0.014 / -0.012; side2 +0.013 / +0.039; back_L -0.018 / -0.106; back_R -0.008 / -0.087. Mean 96.77 / 91.43 (was 96.78 / 91.47).
Travel at 50 / 100 deg: shutter 1.8 / 20.6 mm; cuff 0.7 / 8.0 mm; visor 6 / 31 deg.
Mass: +1.2 g net without springs and missing mounts. Moving covers: shutter 1.2 g, cuff 3.4 g, visor 1.0 g.
Parts: 124 solids (was 112), or 122 pieces if the lip is printed with the cuff and the slot plate with the block. New metal: 4 rods and 2 pins, plus 2 springs that are not modelled or counted.
Knee servo factor at 6 V, worst attitude: 1.28 -> 1.21 (light springs), 1.16 (0.1 N springs); estimate.
Walls: cuff at least 0.8 mm. Under 0.6 mm in places: cuff lip (largest spot 41 mm3), visor (17 mm3), small spots on the shutter, slot wings, arch sides, drum and gold panel.

## Not done
- Contact between calf and shutter was not simulated; all sliders follow prescribed laws. Springs and pusher strip are not modelled.
- The version without the new seam (limit about 81 deg) was not built or run.
- Mounts are missing for the shin drum, both arch side pieces and the slot wings; the slot plate for the visor pin still has to be joined to the knee block (0.42 mm gap now).
- Strength of the changed thigh bone was not calculated (shell mounts removed, three brackets added, neck and lugs not cut).
- The frame-only range was not rerun separately; it is covered only by the complete-leg run.
- With the visor on its return side only contacts were checked, not the smallest gaps.
- Assembly order, fitting of rods and pins, and servo exchange were not checked.
- Knee together with hip, cables, gear play, print tolerance and friction were not tested.
- The ankle covers are not part of this study and still block as before.
- Solids are rough, not print-ready: walls under 0.8 mm remain in several new parts.

# Torso: result

**Finished:** the whole module as a computer model, frame and armour: 62 different parts (38 frame parts with servos and metal, 24 armour parts), all pieces of the plan built. Moves waist_yaw -30 to 30 and crunch -25 to 15, and carries the servos for both shoulder_pitch joints and neck_yaw.
**Missing:** no planned part. Seven differences to the concept named by the motion checker for the whole upper body are not repaired (list in `checks/independent-motion.md`).
**Not checked:** nothing was printed. Fit, force of the clicks, wear and the feel of the lock rings are unknown. The printer data (`printer.json`) is empty, so nobody has checked that the parts fit the printer.

## Weak point: the crunch servo
It must hold up to **2.24 kg cm** (computer estimate); its rating is 1.5. The worst pose is crunch 15, both arms 20 back, both elbows 90 back. The lead accepted this. Poses that may be held for long: crunch -25 to 9 with the arms back by 20; -25 to 15 with the arms from -10 to 60; -19 to 15 at 75; -13 to 15 at 90 (whole table: `whole/loads.json`). Move through the others, do not stay in them.

## How to put it together (big steps; every step in `out/build-order.json`)
1. **Chest on the bench.** Turn every servo to its zero angle first. Neck servo with flange and key; both shoulder servos with horn, wires, flange and key; ribbed discs.
2. **Crunch joint.** Flange with horn and wires onto the servo, servo into the chest arm, lock ring a quarter turn until it clicks, cover disc.
3. **Abdomen** from the front over the crunch servo; steel pin and its key from behind; servo key from the left. Dark screen, then the spine.
4. **Waist ring** down onto the waist servo of the hips until its two legs snap under the ledge.
5. **Armour, inside to outside.** Neck sleeve with its four steel struts, hoses, side panels, dark lip, lower chest halves, back plates, breast plates, collar, cheeks (before the arms go on), upper belly plate, breastbone plate with the gold pin.
6. **Torso down onto the waist flange**, lock ring, cover disc. Then the lowest belly plate, and last the middle one, which hides the waist lock.

No screw, thread, nut or glue anywhere: split pegs, keys, lock rings, spring legs, steel pins.

## Changed on 24 Dec
- **Spine** `t-spine2` (instead of `t-back-spine`): dark cover, steel vertebrae and copper wires that bend with the crunch joint.
- `t_drum` painted black, slits and thin spots repaired for printing (`t-print`).

## Changed in the round before
- `t_neck_flange`: the two pin holes are closed by a floor of 0.6 mm; the pins can slide 0.3 mm instead of falling into the chest.
- `t_abdomen_side`: one split peg had been cut to shreds by a smoothing step; built again (1.25 % strain).
- `t_abdomen_core`: tiny closed bubbles filled, thin skins under peg holes thickened. A rim of 0.8 mm2 at one hole mouth is still thin (0.12 mm).
- Every step with a servo spline now says "zero angle first".

Pose rules that concern the torso are in `whole/RESULT.md`. Places where the frame shows in motion: `OPEN-FOR-SLIDING.md`.

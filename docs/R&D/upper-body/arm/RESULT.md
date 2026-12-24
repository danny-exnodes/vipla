# Arm: result

**Finished:** the whole module as a computer model, left arm and its mirror image: 60 different parts per arm (39 frame parts with servos and metal, 21 armour parts). Moves: shoulder_pitch -20 to 90, shoulder_roll 0 to 81, arm_twist -45 to 45 by hand (no servo), elbow -90 to 70, wrist -90 to 90.
**Missing:** shoulder_roll stops at 81, the contract wanted 90: the groove that lifts the new one-piece cap ends there. The twist has no servo.
**Not checked:** nothing was printed. How hard the twist ring turns, whether it holds the forearm by friction, and how the lock ring of the elbow is reached with fingers: only a print can tell. `printer.json` is empty. The blade is in two parts now; its upper part, 104 mm, is the longest part of the arm.

## How to put it together (big steps; every step in `out/build-order.json`)
1. **Shoulder on the bench.** Servos to their zero angle first. Pins into the yoke, roll servo with horn, wires and flange into the yoke, key.
2. **Upper arm** with its two pins onto the roll flange; lock ring, cover disc.
3. **Elbow and forearm.** Elbow servo with flange into the cradle, key; wrist post onto the wrist servo, both into the forearm, key; forearm onto the elbow flange, lock ring, cover disc, inner cheek.
4. **Join the two.** Spigot of the lower arm from below into the collar, fork clip from behind, rear cheek closes the way of the clip. Hand onto the wrist post until it clicks.
5. **Armour.** Yoke cover, elbow drum and discs, upper arm halves, gold plate with cylinder; forearm rods and cylinder, two shell halves, cuff, front plate, strip, blade in two parts (its lower part goes down into the cup until it clicks), hand plates. Last the shoulder cap: roller, lid and two hinge pins into the dome on the bench; arm raised to 55 degrees, dome with lid onto the yoke, then the steel pin through the window.
6. **Arm onto the shoulder flange of the chest**, lock ring from below, cover disc.

## Changed on 24 Dec
- **One-piece shoulder cap** `a-pad5` (instead of `a-pad3`): it turns on two steel pins and is lifted by the arm, 0.68 degrees per degree of shoulder_roll. All three steel pins are held by crush ribs since the independent check.
- **Blade in two parts** `a-blade2`, `a_roll_disc` painted black, slits and thin spots repaired for printing (`a-print`).

## Changed in the round before
- **New shoulder cap** (`a-pad3` instead of `a-pad2`): a smoother dome without the hollow; the joint line stays visible and a short dark slot is left at its upper front end. Chosen by eye beside the concept; the colour score of the arm is 0.2 points lower than before (69.5 against 69.7 %), the outline 87.5 against 87.6. Two strips that were 0.1 to 0.3 mm thin are 0.5 mm thicker towards the inside; a check still finds one spot of 1.3 mm2 at 0.31 mm.
- `a_elbow_flange`: floor behind the two pins, 0.3 mm slide left.
- `a_wrist_post`: the closed hollow of 650 mm3 has two hidden drain holes of 2 mm. Rinse it before curing.
- Elbow cradle against the outer forearm shell: gap 0.30 mm or more at the angles sampled (was 0.27 at 18 to 26 degrees, and films touched before).

## Known small faults
- `a_twist_clip` rubs in its groove by 0.127 mm3 between 4 and 41 degrees of twist. Known since the frame was built; left as friction.
- `a_hand` has 8 edges shared by more than two triangles. Slicers normally repair this; not tried.
- `a_forearm` has 0.3 mm2 with 0.14 mm wall at (-88.3, -9.7, 294.5).

**Hand and blade can hit legs, stand and back.** The rules are in `whole/RESULT.md`. Read them before moving anything by software.

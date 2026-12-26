# Answers to the two independent checks (integrator, 24 December 2026, 06:18 to 07:00)

State before: `snapshots/2-armour`. State after: `snapshots/3-checked` = `whole/out`. Repairs of this round: `whole/build/repairs.py` (pieces `t-check`, `a-check` and small repairs in four other pieces), `whole/build/bench_steps.py`, pose rules in `arm/frame/kinematics.json`. Computer model only.

## Shape (`independent-shape.md`)

| No. | Finding | Answer |
|---|---|---|
| 1 | Steel pins of neck and elbow can slide out | **Repaired.** The through holes of `t_neck_flange` and `a_elbow_flange` have a floor of 0.6 mm, 0.3 mm behind the pin. The checker's `d_pin.py` now gives 0.3 mm of slide for all four pins (was 8.0, 5.2, 5.0). His `d_pin_turned.py` still prints the old numbers, because it leaves the flange out: the flange turns with the pins, so the stop works at every angle. The pitch pins stop after 1.2 mm at the skull, as before |
| 2 | One split peg of `t_abdomen_side` cut into slats | **Repaired.** The smoothing of the edge had gone through the peg; it is a full library peg again, 1.25 % strain by the formula. `c_shank.py`: 163 pegs, 0 bad |
| 3 | Closed hollow of 650 mm3 in `a_wrist_post` | **Repaired.** Two openings of 2 mm on the axis: one into the slit of the post end, one into the hole of the servo spline. Both are hidden. Rinse it through |
| 4 | Lower part of the right gold band missing | **Not repaired, wanted by the maker.** On the right the bearing cheek of the neck (`h_neck_cheek`, x to 20.45) stands where this part would be; 44.8 of its 59.6 mm3 would lie inside the cheek. It needs another bearing on the right side |
| 5 | Skins of 0.1 to 0.2 mm under peg holes | **Repaired** by the wall agent in `t_abdomen_core`, `a_forearm`, `h_visor`. What is left there is a rim of 0.8 mm2 at the mouth of a hole in `t_abdomen_core` and 0.3 mm2 in `a_forearm` |
| 6 | Five joins without a step; no word about the zero angle | **Repaired.** Seven bench steps added in arm and head, and "servo at its zero angle first" in every step that puts a flange, ring or post on a spline |
| 7 | `printer.json` is empty | **Open, needs the owner.** Largest part `a_blade`, 26.2 x 59.2 x 185.6 mm |
| 8 | Two hollows in `h_skull` | **Repaired** by the wall agent; none left |
| 9 | Helmet rubs on the visor | **Named in the step**: the sides of the helmet spread by 0.2 mm over 1.6 mm of the way. The strain of 0.1 % is an estimate, not measured |
| 10 | Fins and burr in `h_jaw` | **Repaired.** Fins gone (wall agent). The burr was larger than reported, 0.19 mm3 in front of the two front holes of the lip; it is cut away. `c_pegs.py` had given 8.5 % strain for those two pegs because of it, now all 163 pegs stay under 4 % |
| 11 | Edges with more than two triangles on `a_hand` (8) | **Not repaired** on `a_hand`: slicers repair this. `a_arm_lower` is clean now |
| 12 | Tiny bubbles | **Repaired** in `h_jaw_lip` and `t_abdomen_core`; 0.0008 mm3 left in `t_abdomen_side`, no meaning in print |
| - | Three lock rings hard to reach | **Open.** Only a print can tell. A small fork key would help; not designed |

Further thin places found on the way and repaired: two strips of 0.1 to 0.3 mm in the new `a_pad_swing` (0.5 mm thicker towards the inside, room cut in the cheeks behind), the corner of `h_side_panel_l`.
Films on the elbow cradle that touched the outer forearm shell (report of the wall agent): cut away; gap at least 0.30 mm at the angles sampled from -90 to 70.

## Motion (`independent-motion.md`)

The hand can never be cut free of the leg: it is the hand itself that goes through the thigh. So these are rules, 20 boxes instead of 9 (`avoid` in `arm/frame/kinematics.json`, in words in `whole/RESULT.md`).

| No. | Finding | Answer |
|---|---|---|
| 1 | Hand through the thigh, chest bowed, arm turned in | **Rule** 9 new, rule 3 wider (shoulder_pitch to 30, elbow from -26, twist from -2), rule 19 for spread legs |
| 2 | Hand behind the body meets the bent lower leg | **Rules** 11, 12, 13: elbow bent backward by more than 18 only with legs straight and together, or arm forward by more than 60 |
| 3 | Raised leg, arm turned in, shoulder_pitch 51.6 | **Rules** 5 (to 72) and 10 |
| 4 | Hand meets the hip plates | **Rule** 12 |
| 5 | Blade meets the mouth barrel with the head turned | **Rule** 0 begins at shoulder_roll 48 instead of 62 |
| 6 | Hand behind the back meets the stand | **Rules** 14 to 18, for a stand tube that goes on straight to y -230. The real stand is not drawn |
| - | More hand and leg contacts, found by the integrator with 23,594 pushed random poses on the final state | **One left, open:** hand against the outer knee disc, 2.3 mm3, at hip_pitch 45, hip_roll 20, knee 0, crunch 15, waist 11, shoulder_pitch 0, arm_twist -0.9, elbow -17.9. It lies 0.1 degree outside box 12. Found too late to change a rule and run the full check again. Proposal, not tested: begin box 12 at elbow -14 instead of -18 |
| 7 | Straight moves between allowed poses leave the rules | **True, now more so.** The software needs a planner or a test of distances. Not built |
| 8 | Harmless poses forbidden | **Not changed**, on the safe side. No everyday pose of the checker's list became forbidden by the new rules |
| 9 | Eight differences to the concept | No. 1 (shoulder cap) is better, not solved: a smoother dome without the hollow, but the joint line and a short dark slot at its upper front end stay visible. The other seven are **not repaired** |
| - | Seven joints not run alone in 1 degree steps | **Done** with the repository checker (`whole/build/single.py`): elbow 161, shoulder_pitch 111, wrist 181, knee 92, ankle_pitch 37, ankle_roll 19 poses without contact; arm_twist 47 poses with 0.127 mm3 between `a_twist_clip` and `a_arm_lower`, the clip rubbing in its groove, known before |


## Checks run again on the final state

Logs in `checks/last-round/`. The checkers' scripts are copies with only the folder and the number of workers changed.

- Repository checker, `--full`, on `whole/out` after the last change: 1 problem, the crunch servo (2.21 against 1.5 kg cm), accepted by the lead.
- Shape: `a_solid`, `b_walls`, `b_finish`, `c_pegs`, `c_shank`, `d_pin`, `e_order`, `g_rest` on the final state. `d_pull` (154 parts) and `d_locks` ran one step earlier, before the last cut on the elbow cradle and the burr of the jaw; both cuts only take material away. Same result as in the first check except the repaired points. `e_order` still prints two head steps without a snap: they are steps on the bench, and the script tries them with the head already on the torso, as in the first check.
- Not run again: `e_reach`, `e_paths`, `c_springs`.
- Motion: `runs.py random 300` on the final state, 0 poses with contact, 36 downhill searches without contact. 23,594 pushed poses: 1 contact, see above. `ways`, `named` and `region` were not run on the final state; the everyday poses were compared with the rules only.
- One joint alone in 1 degree steps: run before the last three small cuts, which only take material away or lie at a step of assembly.

## Checks of the cap, the spine, the blade and the print repairs (24 Dec, 13:18 to 13:42)

Two agents who had not built the parts checked `snapshots/5-cap-spine-blade` as it was at 13:07, one the shape and the assembly, one the motion. Scripts and logs: `env/cache/upper-body/verify5` (not in the repository).

| Finding | Answer |
|---|---|
| `a_cap_groove_pin` was held by a press of 0.003 mm per side; at shoulder_roll 54 to 57 it could slide out through the window | **Repaired.** Three crush ribs (0.045 mm) in the hole of the front cheek, higher ribs behind them as a stop, a recess round the outer 1.1 mm for the tweezers. The pin is now 1.0 x 4.3. Pushed in by 1 mm it sets the dome free |
| `a_cap_pin_front`, `a_cap_pin_rear` were held by a press of 0.008 mm and could slide inwards out of their ears | **Repaired.** The barrel of the lid is solid between the pins, so inwards is closed; three crush ribs (0.04 mm) in each ear; 0.95 mm stands out for the pliers. Both pins are now 1.2 x 4.85 |
| Fins of 0.1 mm on the rim of the window of `a_cap` | **Repaired**, the window begins 0.05 below the floor of the groove |
| The tip of the blade meets the dome if the dome stands at the open end of its play (pitch 90, roll 62, elbow -27) | **Rule 1** of `avoid` now begins at shoulder_roll 58 instead of 62; the checker tested 16,319 poses with it, nothing under 0.3 mm |
| Open wedge between skin and block of `a_cap`, 1.1 mm2 narrower than 0.15 mm | Not changed. It is open to the outside, resin runs out |
| Two rooms of about 15 mm3 in `h_skull` near (10.6, 25.9, 449.9) with an opening of 0.3 to 0.4 mm; slits of 1.3 and 0.8 mm2 in `sole_outsole` | Not changed, hidden. Resin stays in: rinse well, or let the slicer fill them |
| `thigh_gold` is held only by three ribs of 0.05 to 0.08 mm | Not changed. Print a test piece first; if it is loose, give it a split peg |
| Play of the dome is -1.1 to +1.84 degrees instead of the calculated -0.9 to +1.7; smallest gap to the arm then 0.235 mm | Accepted |
| Mesh edges shared by more than two triangles in `a_cap_lid`, `t_spine_upper`, `t_arch_lip`, `a_hand` | Not changed, the slicer repairs them |
| `t_drum` showed as a light disc in front of the shoulder (found by the integrator) | **Repainted** black |

| **Builder's check of the copy, 24 Dec afternoon:** hand in thigh and knee, 102 mm3; tip of the blade in the thigh, 4.7 mm3 | **Rules**, 24 boxes instead of 20: box 4 wider (twist from 15, roll to 66), box 11 from hip_roll 1, four new ones. In words and with the test in `whole/RESULT.md` |
| **Builder's second check, 24 Dec 17:05:** hand in the thigh, 42 mm3 with the chest bowed and the arm back, 39 mm3 with the chest leaning back and the elbow backward | **Rules**, 26 boxes instead of 24: two new ones (the arm spread by more than 5 or 8), box 4 up to roll 72 for a third contact found on the way (blade tip and belt, 0.26 mm3). `motion/hunt.py` now starts in the whole range of every joint; `motion/gaps.py` keeps the three poses as a test |
| **Builder's third check, 24 Dec 21:00:** hand in the knee cap, 5.7 mm3, leg and chest at their ends and the arm 62 forward; box 24 forbids harmless running poses; at the border of box 4 only 0.1 mm to the belt | **Rules**, still 26 boxes: box 10 up to shoulder_pitch 65, box 4 up to roll 74. Box 24 stays as it was: a narrower one was tried and let a contact of 9.6 mm3 through. Both poses are in `motion/gaps.json`, F and G |

Confirmed by them: 305 kinds, 519 pieces, 292 steps; 192 split pegs measured, worst strain 3.37 % (`arch_side_out`); no closed hollow; no way of assembly blocked; 4,926 poses of the blade and 437 random poses without contact.
Not checked by anybody: friction and torque of the groove, printing tolerance, bending, cables.

# Plan for the upper body, night of 23–24 December 2026

Three proposals were compared, a judge chose **contracts** (32 points; frame-first 27, skin-first 24). All proposals with their measurements: `panel.json`. Goal and rules: `BRIEF.md`.

## Verdict of the judge

Not a tie: contracts wins, 32 against 27 and 24. It is the only proposal that swept the joints. Its servo positions also held when I measured them again with my own script (sample points on concept.stl, real servo sizes, spline and, where stated, ears; horns, cradles and cables not included).

CONFIRMED FOR CONTRACTS
- Shoulder pitch at (43.7, -8.3, 374.4), tip x 41.7: 16.5 mm to the skin.
- Neck yaw, tip z 404.5: 1.5 mm to the skin at y 12.07, 5.9 at y 6. The generated position is bad and the move is right.
- Both shoulder servos and the neck servo fit together, ears on: 3.77 mm between cases, neck 5.7 and shoulder 8.7 mm to the skin. This needs the long side of all three pointing back. Contracts had left this open.
- Shoulder roll: 6.3 mm without ears. Neck pitch in the head at z 436: 7.1 mm once the head is 6 mm back, 4.6 mm if it is not.

WHERE THE PROPOSALS DISAGREE
- Wrist: a shaft exactly on the forearm axis leaves 0.4 mm, so skin-first's 'straight shaft to the wrist' does not work. Beside the axis it leaves 3.1 mm at 4 mm offset and 3.9 mm at 6 mm. Move or tilt the wrist axis to the servo; frame-first's gear pair is not needed.
- Elbow: direct drive leaves 3.0 mm for the bare servo (shaft inward) and 2.5 mm (shaft outward). Contracts reports at most 1.05 mm with horn plate and rear bearing. That works only if the round discs stay visible frame, as in the pictures. Frame-first's servo in the upper arm (3.6 mm, one gear pair) is the fallback.
- Shoulder axis: frame-first's move (4.6 mm back, 7.4 mm up) is not needed.

FORWARD ARM SWING, open in all three (1 mm grid)
- With the chest as drawn, the arm must also go outward: about 25 deg at 20 forward and 40 deg at 45 forward. At 90 forward, 45 deg outward still leaves 0.09 cm3.
- With the chest cut at x 48, 10 deg outward is enough for every forward angle, with 1 mm of air. Cut at x 46, 5 deg is enough.
- That region (7.7 cm3 beyond x 48) is partly visible front flank, so the picture score must decide how deep the cut goes.

MISSED BY ALL THREE: the frozen checker cannot yet judge an upper body. I ran a small torso and shoulder chain through its kinematics.
- Crunch appears twice, as separate left and right joints, and the chest gets a second mirrored copy.
- At 30 deg waist yaw the right shoulder turns the wrong way and ends about 46 mm from the chest it belongs to.
- From reading the code: extra pose combinations and servo load exist for the legs only.
Without a repair, every motion result above the waist would be worthless, so this is step 1. Also, kit.py and score.py know only leg zones, and kit.py writes its cache to drive C unless LSB_CACHE is set.

WHY NOT THE OTHERS
- skin-first freezes three skins before any joint is swept; its own text says no sweep was made. All frames then wait on that freeze.
- frame-first is sound and close, but shows nothing like the concept until about 03:15 and adds three gear pairs, two of which look avoidable.

NOT CHECKED BY ME: colour scores, blade motion, horns, cradles and cables in the servo fit, strength, and the head offset (two proposals measured it separately: 6 and 6.6 to 7 mm too far forward).

## Taken from the other proposals

- skin-first: correct the solid against the pictures before modelling: helmet about 6 mm back, shoulder about 4 mm out, chest front about 2 mm out. Where pictures disagree, full wins, then side2, then back. The back view shows the arms 8 to 11 mm closer to the body: report it, do not average it.
- skin-first: run the servo-fit script on every new version of an outer surface, not only once. Limits to the servo: 1.15 mm under a single shell, 2.2 mm under a cover, 2.8 mm with a cradle wall.
- skin-first: fixed order of sacrifice. Finger detail, cable channels and extra covers on hidden seams go first. The no-screw rule, servo fit, overlap and escape checks are never sacrificed.
- frame-first: build the common parts once (flange with 3 and 2 mm steel pins, quarter-turn ring, cover disc, servo cradle with key) and use them in every module.
- frame-first: join the bare moving skeleton with the legs before any shell is made. After that, bosses may be added but no axis may move.
- frame-first: draw outer skins, colour zones and seam lines in parallel with the frame, because they depend only on the pictures. Pegs and inner faces wait for the frame.
- frame-first: finish armour piece by piece in order of visible area, each with its pegs and checks before the next one starts. This replaces the stages C and D of contracts, which would leave every piece half finished if time runs out.
- frame-first: elbow servo in the upper arm with one 16.7 mm gear pair, as the ready fallback if direct drive fails the gate.

## Steps

### 1. Repair the checker (integrator agent), 00:15-00:55. Work in a copy, docs/R&D/upper-body/tools/; leave the frozen wb untouched. Make crunch, neck yaw and neck pitch joints that exist once. Turn the right side the correct way under waist and neck yaw. Add arm poses (forward x outward, elbow, wrist, crunch, waist yaw), a table of least outward roll per forward angle, and load for the upper servos. Write merge.py, which joins lower-body/out with any module folders that exist. Set LSB_CACHE to env/cache/upper-body.

- Runs with: 2, 3, 4
- Output: tools/wb copy, tools/merge.py, tools/selftest.py
- Done when: At waist yaw 30 and neck yaw 30 both shoulder points stay within 0.001 mm of the chest. Crunch is listed once. lower-body/out gives the same verdict and pose count as the frozen checker. Two planted clashes are reported: arm into chest at 45 deg forward, and right arm only at yaw 20.
- Minutes: 40

### 2. Contract with numbers (contract agent), 00:15-01:00. Start values: waist (0, 7.58, 289.5) fixed; shoulder pitch (43.7, -8.3, 374.4), tip x 41.7; neck yaw (0, 6, 404.5); long side of these three servos pointing back; neck pitch axis z 436; shoulder border x 44; elbow direct, shaft inward; wrist axis moved or tilted to the servo shaft 4-6 mm beside the forearm axis. Planned limits: shoulder pitch -20 to 90, roll 0 to 90, elbow -90 to 70 as the target, neck yaw 60 each way, neck pitch -20 to 20, crunch -25 to 15. Territory solids use the corrected solid from step 3, due at 00:35.

- Runs with: 1, 3, 4
- Output: contract/contract.json, contract/territory-torso.stl, territory-arm.stl, territory-head.stl, contract/gate.py, least-roll table
- Done when: contract.json holds every axis, flange, pin position, limit and load. gate.py runs from one command and prints pass or fail for each servo, border and joint.
- Minutes: 45

### 3. Picture reference and corrected outside (skin agent), 00:15-01:00. First 20 minutes: corrected solid (helmet 6 mm back, shoulder and chest front out, blade stub cut off the forearm). Then colour and part masks above the waist for full, side2 and back, a blade solid traced from back and side2, and upper-body zones in copies of kit.py and score.py.

- Runs with: 1, 2, 4
- Output: ref/outer.stl, ref/blade.stl, ref/class-*.png, ref/part-*.png, ref/parts-ref.json, tools/kit.py, tools/score.py
- Done when: The masks scored against themselves give 100 %. The old solid gives outline 0.89, 0.84 and 0.85 (within 0.01). The corrected solid with blades is higher in all three pictures. The blade outline lies within 2 mm on average in back and side2.
- Minutes: 45

### 4. Common joints (fourth agent), 00:15-00:50. One flange with 3 and 2 mm steel pins, quarter-turn ring with click and cover disc, in a size for STS3032 outputs and one for SCS0009. Cradle with slide-in key for both servos. Base: wb/joints.py and the hip parts. Keep the shoulder set as short as possible along x.

- Runs with: 1, 2, 3
- Output: common/joints.py, common/stl, common/sizes.json
- Done when: The library proof passes for every joint: goes in, holds, cannot go in reversed, strain under 4 %, walls at least 0.6 mm. Axial length and outer diameter of each set are sent to the contract agent by 00:45.
- Minutes: 35

### 5. Gate G0 (contract agent and integrator), 01:00-01:10. Run gate.py with dummy servos, common flanges and territory solids. Decide three points from its numbers: elbow direct or gear pair; wrist shift or tilt; depth of the armpit cut (start at x 48) against the least-roll table. Repair once if needed, then lock the contract. Later changes go through the contract agent only, and only if the gate still passes.

- Runs with: nothing, all builders wait for it
- Output: contract/gate-result.json, locked contract.json
- Done when: No servo or flange overlaps another. Servo to outer surface is at least 1.95 mm where a moving shell covers it and 1.15 mm under a fixed single shell; visible frame is listed by name. Borders keep 0.3 mm over the whole range with the least-roll table. A failed point has its fallback written in.
- Minutes: 10

### 6. Three frames, 01:10-02:15, one builder each with 3 worker processes. Torso: abdomen on the waist horn (it must also hold the horn, which has no lip), crunch, two shoulder pitch cradles, neck yaw. Arm: yoke with roll servo, twist ring with clicks, elbow, forearm bone with wrist servo, hand flange. Head: neck post, skull frame with pitch servo. The head frame should be ready first; its builder then starts the helmet halves.

- Runs with: 7
- Output: torso/out, arm/out, head/out, each with stl, manifest.json, kinematics.json and build-order.json for the frame
- Done when: The repaired checker reports no problems for each module: no overlap at rest, motion clear to the contract limits or within 10 % of them, a build order in which every step has a free path, and servo load below the rated value. No screw, thread, nut or glue words.
- Minutes: 65

### 7. Outer skins, colour zones and seam lines (skin agent), 01:10-02:15, in this order: chest, shoulder pad, helmet, forearm with cuff and blade, upper arm, abdomen, hand. Seams on concept lines or under a named cover piece. No pegs and no inner faces yet. Servo-fit script on every version.

- Runs with: 6
- Output: skins/<part>.stl on a 0.2 mm grid, skins/seams.json, score sheets for the three pictures
- Done when: Outline is at least 90 % for chest, shoulder pad and helmet, or the best value after two rounds is written down. Every servo passes its limit. Each seam has a line of the concept or a cover piece named for it.
- Minutes: 65

### 8. Gate G1 and first usable result (integrator), 02:15-02:30. Join the three frames with lower-body/out, right arm mirrored. Quick check, border pairs, combined poses. Freeze the frame: bosses may still be added, no axis may move. Save as snapshot 1.

- Runs with: nothing; skin agent finishes open skins
- Output: snapshots/1-frame/ (whole robot, bare skeleton above the waist), list of problems per module
- Done when: The joined robot has no overlap at rest. Neck, crunch, waist and both arms move correctly in the checker. Any remaining clash has an owner and a deadline of 03:15.
- Minutes: 15

### 9a. Armour, first group, 02:30-03:30, one agent per line: chest front and back halves with collar and side badge (torso builder); helmet halves with crown strip, rear panel, visor and jaw (head builder); shoulder pad halves with top strip (arm builder); forearm halves with gold strip, cuff and blade (skin agent). Each piece is finished completely: halves, pegs, cover, prying place, build step. Then it is copied to the module.

- Runs with: the four agents run together; 10a
- Output: finished armour pieces in the three module folders
- Done when: For each piece: straight path onto the real frame is free, no overlap over the joint range, the checker finds a positive catch, strain on the saved STL is under 4 %, walls around peg holes at least 0.6 mm. A piece that fails stays out of the module folder.
- Minutes: 60

### 9b. Armour, second group, 03:30-04:35: carbon belly plates and back plates with spine insert (torso builder); upper arm white and gold halves (arm builder); hand in a fixed pose with palm halves (skin agent); ear discs, both short barrels and neck sleeve (head builder, who then helps the arm). Cut rule: if the arm frame is not clean by 03:00, the hand becomes one posed block and the shoulder pad keeps a plain seam on a concept line.

- Runs with: the four agents run together; 10b
- Output: remaining armour pieces; OPEN-FOR-SLIDING.md per module with every hidden cut
- Done when: Same test per piece as 9a. Pieces not started by 04:35 are named in missing.json with the reason.
- Minutes: 65

### 10. Trial joins by the integrator at 03:30 (10a) and 04:10 (10b), 15 minutes each. Join whatever finished pieces exist, check only changed parts and border pairs, make the three concept pictures. Save snapshots 2 and 3. A snapshot replaces the earlier one as the usable result only if it has no new problem.

- Runs with: 9a, 9b
- Output: snapshots/2/, snapshots/3/, picture and score sheets, problem list per builder
- Done when: Each snapshot has a checker file and a score file. Builders have their problems in writing within 15 minutes of the join.
- Minutes: 30

### 11. Freeze and joined whole-robot check (integrator), 04:35-05:10. Mirror the arm, join with lower-body/out, run the check with --full. Add border pairs: arm with chest, pelvis and thigh; blade with shoulder pad and thigh; head with collar. Combined poses: forward with outward roll, crunch with arms forward, waist yaw with arms down. Test the plug-in path of arm, head and torso with armour on.

- Runs with: builders repair reported problems only, no new pieces
- Output: whole/out, whole/check.json, whole/score.json, pictures full, side2, back and exploded
- Done when: The full check ran to the end on the whole robot with a verdict. Every problem is repaired, or its piece is removed, or its angle limit is reduced and written down. Angle losses over 10 % are named.
- Minutes: 35

### 12. Independent check by two agents that built nothing, 05:10-05:45. One: escape paths including small turns, thin walls, spring length on the saved STL, build order, forbidden words, servo count and types. Other: motion between modules with its own script, blade sweep, outline and colour scores from the pictures, comparison of mirrored parts.

- Runs with: the two checkers run together; builders write their RESULT.md drafts
- Output: checks/independent-shape.md, checks/independent-motion.md, with scripts
- Done when: Each finding has a part name, a number and a way to repeat it. Everything not tested is listed as not checked.
- Minutes: 35

### 13. Repairs and second check, 05:45-06:30. Most serious first: overlaps and parts that fall off, then assembly paths, then strain and walls, then looks. At 06:15 stop repairing: a piece that still fails is removed or marked, and the last snapshot without that problem is used for its module.

- Runs with: one repair agent per module; the integrator re-joins; checkers repeat only what changed
- Output: final torso/out, arm/out, head/out, whole/out
- Done when: The last full check of whole/out was run after the last change to any file. The checkers confirm each repair or keep the finding open in writing.
- Minutes: 45

### 14. Results, 06:30-06:50; ten minutes reserve until 07:00. RESULT.md per module and for the whole robot, OPEN-FOR-SLIDING.md, pictures against the concept, two colour scores (real, and with added covers counted as shell), step times, and a short summary for Danny.

- Runs with: nothing
- Output: torso, arm, head and whole RESULT.md, picture sheet, missing.json, open points
- Done when: Every number in the summary comes from a file made after the last change. The first lines say what is finished, what is missing and what was not checked. It states that nothing was printed.
- Minutes: 20

## Success criteria

- whole/out exists at 07:00: lower-body/out plus torso, two arms and head. A full run of the repaired checker, made after the last file change, reports no problems, or each remaining problem is named in the first lines of the result.
- The checker proves itself first: both shoulders stay on the chest within 0.001 mm at 30 deg waist yaw, crunch exists once, lower-body/out keeps its old verdict, and both planted clashes are found.
- At any time after 02:30 the newest snapshot without new problems is a joined robot that can be shown: first the bare moving skeleton, then with chest, helmet, shoulder pads and forearms with blades.
- All 12 servos above the waist outside the pelvis are placed (4 STS3032 for the shoulders, 1 for the crunch; 6 SCS0009 for neck, elbows and wrists make 11, plus the neck pitch SCS0009 in the head only if it is not already counted among the two neck servos). The final list must agree with the BRIEF: 13 above the waist including the waist servo in the pelvis, 22 in total, no other type.
- No screw, thread, nut or glue in any part, name or step.
- Every shell around a frame part is in halves that go on in a straight line after the frame is finished. Each seam lies on a concept line or under a cover piece that locks it.
- Joint limits reach the contract values within 10 %, or the loss is named: shoulder pitch -20 to 90 with the least-roll table, roll 0 to 90, elbow -90 to 70, wrist as set at gate G0, neck yaw 60 each way, neck pitch -20 to 20, crunch -25 to 15, waist 30 each way.
- Snap strain under 4 % measured on the saved STL, walls at least 0.6 mm, 0.3 mm to moving parts, and a positive catch for every armour piece or its name on the friction-only list.
- Outline and colour scores above the waist for full, side2 and back, target 90 % each. The real score is reported even when it is lower, and the score with added covers counted as shell stands beside it.
- Arm, head and torso each plug into their neighbour with the armour on, and cannot go on reversed.
- Two agents that built nothing repeated the shape and motion checks. Their open findings and everything not checked are listed in RESULT.md.

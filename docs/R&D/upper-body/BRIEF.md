# Upper body of VPII Tusker: brief for the night of 23–24 December 2026

Owner Danny approved everything shown so far and gave the researcher session full authority until the morning. Deadline for a checked result: **07:00, 24 December**. Computer models only; nothing is printed.

## Goal
The rest of the robot above the waist: **torso** (abdomen + chest), **arm** (left; right is the mirror image), **head with neck**. Each is an independent module with its own frame, servos and armour, joined to its neighbour by pins and holes and a lock, like the leg on the hip. Together with `lower-body/out` they give the whole robot.

Per module the result is a folder that the workbench can open and check: `out/stl/`, `manifest.json`, `kinematics.json`, `build-order.json` in the same format as `lower-body/out`, plus `RESULT.md` with real numbers and open points, and pictures against the concept.

## Rules that may not be broken
1. **No screws, threads, nuts or glue. Anywhere.** Only pegs and holes, snaps, keys, press balls, clamped halves, plain steel pins, like Gundam kits.
2. **Shells that wrap the frame are split in two halves** put on from both sides after the frame is finished. Seams lie on a line of the concept or under a separate outermost armour piece, which locks the halves together. Extra outermost pieces that the concept lacks are allowed for hiding seams (method and lessons: `../17-split-armour-and-cover-pieces.md`).
3. **The straight pose must look like the concept.** Reference picture: `docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001_full.png` (three-quarter front); `..._side2.png` and `..._back.png` give depth and back. Target 90 % outline and 90 % colour; report added cover pieces separately. Paint and decals are allowed.
4. **Independent modules**: cut right after the servo; the body side keeps servo and bearing (`../13-module-interfaces.md`).
5. No servo more and no other servo type than the list below without saying so loudly.
6. Joint angles may miss a target by 10 %. Visible frame while moving is accepted. Where armour blocks a joint, cut it deeper in hidden places and record it in `OPEN-FOR-SLIDING.md`. No sliding armour now.
7. Do not copy the shape of any Bandai part, only principles.
8. Snap strain under 4 %, measured on the saved STL where the peg stands on a slanted face; walls at least 0.6 mm; gap 0.3 mm to moving parts; visible overlay pieces on a 0.2 mm grid.

## Known facts
- World: mm, x to the robot's right (+), y front (+), z up, floor z = 0, robot 468 mm. Left side is the mirror image, x -> -x.
- Servos above the waist (13 of 22): waist yaw STS3032 **(sits in the pelvis, done)**; crunch STS3032; neck yaw and neck pitch SCS0009; per arm shoulder pitch and shoulder roll STS3032 (shoulder pitch belongs to the chest), elbow SCS0009, wrist SCS0009. Upper-arm twist is a passive ring.
- Joint centres and axes of the generated frame: `docs/vipla/frames/VPII/joints.json` (starting point, may move when shape or packing asks for it, but the waist interface is fixed): waist (0, 7.58, 289.5) vertical; crunch (0, 7.58, 323.5); neck yaw (0, 12.07, 404.5); neck pitch z 429.5; shoulder pitch (±43.7, -8.3, 374.4); shoulder roll (±57.7, -20.3, 378.4); twist (±72.2, -21.4, 352.8); elbow (±74.2, -20.1, 327.5); wrist (±103.3, 4.9, 237.5).
- Angles used so far: `docs/vipla/frames/VPII/poses.json`. Static servo load and earlier packing: `../06-inner-frame-mechanics-and-servo-layout.md` §5, `../07-rg-frame-hip-and-other-joints.md` §4.
- Concept solid without the blades (closed, 468 mm): `docs/vipla/frames/VPII/concept.stl`; soft detail, the pictures decide. Concept cut per link: `docs/vipla/frames/VPII/segments/`.
- Identity of this robot: two long blades (tusks) at the wrists running up along the outside of the forearm, held by a gold cuff. The head carries no barrel (option A, the owner, 24 Dec evening; before: a short barrel on one side of the helmet). The white barrel with a gold tip that shows below the chin in the concept is a weapon on the shoulder, not a part of the head (the owner, 24 Dec); it is left out for now. In prompts and names use mechanical words only.
- Waist side of the pelvis: `../hip-pelvis/interface.json`, `../hip-pelvis/RESULT.md`, `../13-module-interfaces.md` §3.2. The belly of the old model fits and turns 30 degrees each way.

## Tools to reuse, do not rewrite
- `source env/activate.sh` then `"$VIPLA_PY"` (trimesh, manifold3d, numpy). `$FILM_BLENDER` for renders. Everything stays inside the project (`env/`), nothing installed elsewhere.
- Shape, pegs, snaps: `../hip-pelvis/build/kit.py`, `../leg-snap/build/kit.py`, `pegs.py`, `../shin-halves/final/peg_length.py`.
- Cameras fitted to the concept pictures and projection: `../hip-pelvis/cameras.json`, `project.py`; scoring and colour masks: `../hip-pelvis/build/score.py`, `mask-*.png` (the masks cover the lower body).
- **Workbench checker**, a copy frozen at 23:50 because another session still edits the original (tried on `lower-body/out`: no problems, 95 s with 5 workers): `"$VIPLA_PY" "docs/R&D/upper-body/wb.py" check <module folder> [--full] --jobs 5 [--json file]` for overlaps, motion, escape, assembly order and servo load; format and limits in `../workbench/SPEC.md`, `../workbench/RESULT.md`.
- Models for how a finished module looks: `../lower-body/`, `../hip-pelvis/`, `../shin-halves/final/`.

## Working conditions
- 24 threads shared with three other sessions: at most 5 worker processes per agent, below-normal priority, set thread limits for `manifold3d` as the workbench does. Prefer commands of about a minute.
- Write only inside your own folder under `docs/R&D/upper-body/` and temporary files in `env/cache/upper-body/<your step>/` (drive C is nearly full: about 12 GB, put nothing large there). Never touch `docs/vipla`, other R&D folders, or git. Never write in the root of a drive. Never delete what you did not make. Drive D has about 40 GB free.
- No web requests with names of the project, its owner or its files.
- Report honestly: a check that was not run is "not checked".

## Notes of the lead after gate G1 (24 Dec, 02:30)
For the integrator of steps 10 and 11; armour agents need only the last line.
1. `roll_cover` of the lower body now touches `t_waist_ring` (0.03 mm3 at x -10.7 to -10.0, y 19.3 to 19.8, z 282.4 to 282.5, mirrored). Cut `t_waist_ring` back until 0.3 mm is free there; change nothing in lower-body.
2. The pose rules of G1 are accepted: elbow minus is backward bending, which nobody needs; the hand beside the thigh limits the inward twist by nature. But the rule "leg raised: waist at most 10" may only hold for hanging arms: add a shoulder_pitch range to these boxes and test that the waist is free with the arms forward.
3. Repeat the pose scan with the real armour, also shoulder pads, helmet and an arm raised sideways. The scan at G1 used unfinished skins.
4. lower-body/out is final from 02:14 on. If it changes, compare sha256 with snapshots/1-frame first.
5. Lesson from the legs: independent checkers found contacts in combined poses that single-joint runs missed (both sides moving differently, ankle and knee together). Try random combinations inside all limits and rules, left and right different.
6. Frames are frozen in torso/frame, arm/frame, head/frame; the wide view of the bare robot is snapshots/1-frame.png.

## First check of the whole robot with all armour (04:15, quick level, before the finishing round)
338 parts, 17 problems, all small. Beside those already given to the four agents:
- shoulder lock ring and cover disc from below touch `t_lower` (0.36 and 0.24 mm3, steps 230, 231): cut the inner side of `t_lower` (TORSO, else the integrator).
- (void since 24 Dec, the barrel is out) mouth barrel "from below, last" meets `front_cover` because the way out is tested straight down through the whole robot: it leaves forward and down; give a way that is really free.
Log: env/cache/upper-body/lead/check-whole.log

# How far the straight leg moves with the new frame: result

23 Dec 2026. Computer model of the left leg, geometry `../build/out`. Nothing has been printed, moved or loaded.

## Answer

**The frame with its servos reaches every target angle, one joint at a time and together.** The needed gaps are kept: 0.3 mm, or the smaller gap a pair was designed with.

**The complete leg still blocks early**, now because of the covers alone: 19.4° of knee bend, 0.4–2.9° at the ankle. The sliding armour is the next step.

The targets are our assumption, not Danny's figures: knee bend 100°, past straight 3–5°, toe up and down 20°, roll 10° each way.

![Limits of each joint](limits.png)

## Angles before and after

Degrees from the straight pose, one joint at a time. Contact = first overlap. Gap kept = up to here the needed gaps hold.

| Direction | Target | Frame, contact: before → now | Frame, gap kept: before → now | Complete leg, contact: before → now |
|---|---|---|---|---|
| Knee, bend | 100 | 15.4 → **112.6** | 4.1 → **111.4** | 4.5 → 19.4 |
| Knee, past straight | 3–5 | 11.1 → **12.2** | 3.4 → **8.4** | 0.5 → 0.7 |
| Ankle, toe up | 20 | 3.0 → **27.2** | 1.2 → **25.9** | 0.4 → 0.4 |
| Ankle, toe down | 20 | 10.9 → **26.9** | 5.0 → **24.0** | 0.7 → 0.7 |
| Ankle, roll outward | 10 | 11.3 → **24.7** | 5.0 → **21.0** | 2.0 → 2.0 |
| Ankle, roll inward | 10 | 2.1 → **21.9** | 0.6 → **18.1** | 2.1 → 2.9 |

- **Rods and cranks alone** would end at 126.1° of bend, 33.8° past straight, 55.5° toe up, 49.7° toe down, 72.5° outward and 59.5° inward.
- **Complete leg, gaps:** the knee keeps them up to 13.4° of bend. In all other directions some cover gap is lost within 0.4°.
- Hip: no real limit exists. See "Hip" below.

## Joints moved together (frame and servos)

- **Whole ankle box**, pitch ±20° with roll ±10°: no contact and no lost gap in 924 poses.
- **With the knee from −5° to 110°** and the ankle box: the same in 360 poses.
- **Little reserve beyond the box corners.** A box 5 % larger loses a gap in 2 of 48 edge poses, 10 % larger in 4. None of these touch. The tight pair is lower horn × upper rod with the toe down and the sole inward.
- Knee and ankle do not disturb each other in the frame.

![Combined motion](combined.png)

## Limits for the software

| Joint | Limit | Why |
|---|---|---|
| Knee | −5° to +100° | targets; the gaps hold from −8° to +111° |
| Ankle pitch | −20° to +20° | targets, valid together with the roll limit |
| Ankle roll | −10° to +10° | targets, valid together with the pitch limit |

Signs: knee + bend, pitch + toe up, roll + sole outward.

- **These limits hold for the frame without covers only.** With the present covers on, do not drive the ankle at all. The knee may bend to 13°, not past straight.
- **There are no hard stops** at these angles. Software must limit them.
- Limit the ankle servo current: the lever studs are not proven at stall.

## Which parts block, in order

Angle of first contact.

**Frame and servos**

| Direction | Order |
|---|---|
| Knee, bend | upper ankle servo × thigh_bone 112.6; shin_bone × thigh_bone 114.5; knee_link × thigh_bone 115.3 |
| Knee, past straight | knee_link × screw_horn 12.2; knee_block × thigh_bone 17.5 |
| Toe up | ankle_horn_lower × upper servo 27.2; ankle_rod_lower × upper servo 27.8; ankle_rod_upper × shin_bone 28.1 |
| Toe down | ankle_horn_lower × ankle_rod_upper 26.9; ankle_rod_upper × servo_clamp_mid 29.4; ankle_rod_upper × lower servo 30.8 |
| Roll outward | ankle_rod_lower × foot_riser 24.7; ankle_rod_upper × ball_stud_up 25.7; ankle_rod_lower × ball_stud_lo 25.9 |
| Roll inward | ankle_rod_upper × ball_stud_up 21.9; ankle_rod_upper × foot_riser 23.6 (loses its gap first, at 18.1) |

**Covers, inside the target angles**

| Direction | Order |
|---|---|
| Knee, bend | knee_drum_out × knee_post_frame 19.4; knee_barrel × knee_post_frame 26.5; knee_arch × hubs and discs 29.4–36.7; knee_drum_out × shin_bone 35.5 and × thigh_bone 40.3; cup_liner_out × knee_hub_out 43.4; knee_arch × shin_shell 44.5; knee_disc_in × thigh_shell_inner 56.2; knee_barrel × shin_bone 67.7; shin_shell × thigh_bone 80.4 and × thigh_shell_outer 81.5; knee_post_frame × thigh_bone 93.4; upper ankle servo × thigh_shell_inner 95.1 |
| Knee, past straight | knee_cap × knee_cap_slot 0.7; knee_skirt × shin_shell 0.8; cup_liner_out × knee_hub_out 0.9; knee_cap_slot × knee_skirt 1.6; knee_block × thigh_carbon_front 3.4 |
| Toe up | ankle_column × ankle_core 0.4 and × shin_bone 1.4; ankle_core × foot_core 1.7 and × instep_plate 2.1; ankle_core × ankle_rod_lower 3.9; instep_plate × shin_shell 11.6 |
| Toe down | ankle_column × ankle_core 0.7 and × shin_bone 1.0; ankle_column × both rods 1.4 and 3.3; ankle_core × instep_plate 4.0; ankle_rear_plate × shin_bone 5.4; ankle_column × shin_shell 19.5 |
| Roll outward | ankle_disc_out × foot_core 2.0; ankle_column × foot_core 2.8; ankle_core × foot_core 3.4; ankle_column × ankle_rod_upper 3.7; ankle_column × foot_riser 8.3 |
| Roll inward | ankle_column × foot_core 2.9; ankle_column × ankle_rod_upper 3.3; ankle_core × instep_plate 6.7; ankle_column × foot_riser 7.7; ankle_disc_in × foot_core 8.9 |

These are the main pairs; `single-joints.json` has all of them.

## The ankle drive that was chosen

**Concept A:** two SCS0009 in the calf, two straight rods in front, rod balls on the foot at about the height of the pitch axis.

- It reaches the full box, changes the look least and enters the shin shell most easily.
- **B rejected:** it was the most precise in roll, but had almost no reserve beyond the box and needed a hollowed, notched ankle disc.
- **C rejected (fallback):** a little more precise, but it needs a new bone and two different special horns, and is very tight in the shell.

## Servo reserve and precision

Static weight only (leg 223 g): no friction, cables or acceleration. Factor = rated torque divided by load; above 1 is within the rating.

| Servo | Largest load | Factor at 6 V | Factor at 4.8 V |
|---|---|---|---|
| Knee, worst attitude of the robot | 1.18 kg cm at 54° (was 1.26) | 1.28 (was 1.19) | **0.98** (was 0.91) |
| Knee, robot upright | 1.09 kg cm at 78° (was 1.12) | 1.37 (was 1.33) | 1.05 (was 1.02) |
| Ankle, worst attitude in the box | 0.083 kg cm (was 0.14) | 9.0 (was 5.45) | 7.8 (was 4.72) |
| Hip, STS3032 direct, straight leg horizontal | 2.67 kg cm | **0.56** | **0.43** |

- **Knee:** run it at 6 V. The reserve is small, so the sliding armour must stay light.
- **Ankle precision:** 0.5° of play in both servos turns the foot by up to 0.44° in pitch and 1.05° in roll.
- **Knee precision:** the gears let the shin move about 1.5° **to each side**, so about 3° in total, at every knee angle from 0 to 90°. It is 1.6° each side at 100°. At the ankle joint that is 2–3 mm each way. The independent check measured slightly less, 1.2–1.3° each side.

## What the sliding armour must solve

Needs only, no design.

1. **Inside of the knee, first to block:** knee_drum_out, knee_barrel and knee_post_frame must clear each other, and later both bones.
2. **Knee arch:** must clear hubs and discs from 29° and the shin shell from 44.5°.
3. **Deep bend:** shin shell and thigh shells meet from 81.5°.
4. **Upper ankle servo:** it meets thigh_shell_inner at 95°, then thigh_shell_outer and knee_arch at 98°. This must be solved to reach 100°.
5. **Front of the knee:** kneecap, slot, skirt and shin shell must open for 3–5° past straight. knee_block also meets the front thigh carbon at 3.4°.
6. **Ankle cover:** ankle_column and ankle_core must follow pitch and roll without touching each other, the rods, the shin bone or the foot riser.
7. **Foot:** ankle_core and the discs need room against foot_core and instep_plate. Instep plate and shin shell meet at 11.6° toe up.
8. **Everywhere:** 0.3 mm through the whole movement, the approved straight pose unchanged, little extra weight.

## Hip (provisional)

No pelvis, hip roll or hip yaw exists. Against a plain box for the assumed servo, the thigh touches at 9.3° forward and 41.4° rearward, as before. **Do not build anything from these angles.** One directly driven STS3032 passes its rated torque at about 34° from hanging.

## How it was checked

- `sim.py` passes its 11 self tests on this geometry.
- **A separate program with its own kinematics and collision test** was rerun from scratch on these final solids. It finds the same first blocking pair in all six directions.
  - Frame contacts are within 0.3° of the table, the angles where the gap is lost within 0.1°.
  - 531 poses in the ankle box, 24 with the knee at -5 to 100° at the box corners, and 72 with the rods turned about themselves: no contact, no lost gap.
  - Exact solid overlap of the 39 closest frame pairs in 37 poses: zero.
  - Complete leg: first contact within 0.25° of the table in every direction.
- Smallest gaps in the ankle box: ankle_cross × foot_riser 0.23 mm and ankle_cross × shin_bone 0.29 mm, both designed that close. All other pairs keep more than 0.3 mm; pins, horns and cups in their seats were tested for contact only.

## Not tested

- Printed parts, print tolerance, bending, friction, and gear or servo play during the motion.
- Complete leg with several joints moved together, except ankle pitch with roll (knee straight) and knee with ankle pitch.
- Cables while the leg moves.
- Strength of rods, horns, studs and cups, and servo stall.
- Trial cuts in the covers for the new frame. The old ones in `before-2026-12-23/` belong to the old frame.
- Very thin contacts between the grid points of the maps (0.5–4° steps).
- The right leg; it is the mirror image.

## Files

`single-joints.json` and `combined.json` hold all numbers, `README.md` explains the tools. `before-2026-12-23/` keeps the results of the old frame. The scripts in `cut-tests/` also belong to the old frame.

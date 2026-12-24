# Left leg without screws and glue: result

**Newest state, with hip and pelvis: `../lower-body/RESULT.md`. Print from `../lower-body/out/stl`.**

23 Dec 2026. **Computer model only: nothing has been printed, snapped together or loaded.**

## Answer
**The leg has no screw, thread, nut, filler or glue left.** Every part is held by walls, pegs, hooks, plain steel pins or its neighbour, and comes off again by hand or with a thin blade. Angles and outside look are those of `leg-sliding`.

**Hip connection: merged.** `thigh_bone` now has the hip plate of `../hip-pelvis`; the four hip screws are gone and `hip_lock` holds the leg on. `hip_disc`, `hip_strut` and `thigh_inner_black` have split pegs, `hip_well` is stopped by its neighbours. The complete lower body is in `../lower-body`.

An independent check found two serious faults. Both are repaired:
- Split pegs could not pass their holes. Their catch is now two short lobes; all 30 (with those of the hip zone) pass when bent and hold when not.
- White peg ends showed in the black knee arch. They now end below its face and are black.

## How the parts are held
| Part | Held by |
|---|---|
| **Knee servo** | Case in the window of `thigh_bone`. `servo_lock` slides under four lips in front of the ears; a finger snaps in. `servo_lock` takes the torque first (contact after 1 deg of turn), the walls of `thigh_bone` only after about 3.5 deg; its strength is not calculated |
| **Ankle servos** | Pockets of `shin_bone` take the torque. Lower one: peg in its ear and two hooks. Upper one: clip `servo_clamp_top`. The yoke `servo_clamp_mid` closes both |
| **Knee horn** | On its spline, 3.2 mm deep; `horn_cap` stands 0.15 mm in front of it |
| **Ankle cranks** | Printed, 20 teeth in the bore, 2.9 mm on the spline; clip or yoke 0.15 mm in front |
| **Knee pivots** | Plain steel pins 3 mm, shut in by the two disc carriers, which hook into the knee block |
| **Ankle pivots** | Plain steel pins 3 mm: one shut in by both ankle discs, one by the column |
| **Ankle rods** | Bent steel wire 1.2 mm; snap cups on ball pins with plain shanks |
| **Front plate** | Two plain steel rods, pressed in and shut in from below by the clip `slide_stop`; bent spring wire without collar |
| **Shells** | Thigh and knee: press pegs. White shin: snaps on the two knee cups. Arch: split pegs |
| **Shoe** | Three steel pins through the posts of the riser carry it, the welt locks them, the outsole snaps over it |

**Do the horns hold without a centre screw?** Along the shaft yes, in the model: each stops after 0.1–0.35 mm and would need about 3 mm to come off. Two things can go wrong:
- **Knee:** a loose bought horn can tilt by up to about 2° and knock (our estimate, not checked independently).
- **Ankle:** the tooth shape in the cranks is **assumed**. If it is wrong, the crank slips or does not go on.

## Numbers
| | `leg-sliding` | Now |
|---|---|---|
| Solids | 116 | **92** (40 gone, 16 new) |
| Screws | 34 | **0** |
| Knee / ankle angles | −3 to 90° / 18° × 9° | same, no contact, gaps kept |
| Knee servo factor, 6 V | 1.30 | **1.37** (1.05 at 4.8 V: run it at 6 V) |
| Leg weight | 221 g | 222 g with the new hip zone |
| Look | – | every view within 0.01 points; no new visible mark found |

The four small dimples on the shin stay, closed.

## Assembly and opening
96 steps in `build/out/build-order.json`: 89 clear, 7 light contacts (largest 0.21 mm³) of pairs that also touch in `leg-sliding`.
1. **Thigh:** servo, `servo_lock`, horn, link, `horn_cap`, front plate, inner covers.
2. **Shin frame:** servos, cranks, rods, yoke and clip; then from the top into the white shell; knee cups and plugs snap in.
3. **Knee block** into the shin fork, lower pin.
4. **Ankle and foot:** ankle unit from below, rods snap on, discs; shoe over the posts, three pins, welt, outsole.
5. **Joining:** lower leg into the thigh, wire, upper pin, outer shell, hubs, carriers, discs, cap.

Opening is the same order backwards. Shortest ways:
- **Knee servo:** outer white shell off, then `servo_lock`; to free the horn first take off the inner covers and `horn_cap`.
- **Ankle servo:** lower leg off, ankle unit off, cups off, frame out upwards, yoke off.

## Try first on a print
All pieces are in `build/out/test-pieces`.

| Order | Print | Why |
|---|---|---|
| 1 | `spline-test-bar` (four bores) | Tooth shape is assumed, details of 0.14 mm. Measure an SCS0009 shaft first |
| 2 | `stud-toe--*`, `peg-outsole--*`, `peg-ankle-disc--*`, `peg-arch--*` | Up to 3.9 % strain of 4 % allowed; catches of only 0.09–0.15 mm |
| 3 | `ball-cup--*`, with a 3 mm ball and 1.2 mm wire | Walls partly under 0.6 mm |
| 4 | `press-peg-knee-cap--*`, `slide-rod-lug--*` with a 1.5 mm rod | Only friction holds the pegs, and resin creeps. The slide rods are now also stopped by `slide_stop` |
| 5 | `hook-carrier--*` | Hook that is opened often |

Assumed resin: tough, ABS-like, stiffness 1800–2000 MPa, elongation at break 20 % or more. A brittle standard resin would break the hooks.

## Not tested
- Anything real: fit, snap force, strength, creep, wear, horn play.
- Room for fingers and tools; cables. The lower servo cable passes close to an inner eye of the white shell.
- Bending of the short pegs is a beam estimate; they are only 2–3 times as long as thick.
- No supplier for the one-piece ball pins (ball 3, plain shank 1.6) has been looked for.
- The right leg.

## STL files against `leg-sliding`
- **Added (16):** `hip_lock`, `slide_stop`, `servo_lock`, `horn_cap`, `link_pin`, `ankle_ball_pin_upper`, `_lower`, `ankle_cup_upper_horn`, `_upper_foot`, `_lower_horn`, `_lower_foot`, `cup_plug_out`, `_in`, `sole_pin_1`, `_2`, `_3`.
- **Removed (40):** 34 screws (`screw_hip_1` to `_4`, `screw_carrier_*` 4, `screw_clamp_*` 6, `screw_cup_*` 2, `screw_ear` and `screw_ear_*` 5, `screw_horn`, `screw_horn_upper`, `_lower`, `screw_hub_*` 2, `screw_link`, `screw_sole_*` 3, `set_screw_*` 4), 4 fillers `set_plug_*`, `link_sleeve`, `wire_stop`.
- **Unchanged:** `ankle_pin_roll`, `calf_strip`, `knee_horn`, `knee_link`, `knee_servo`; and, apart from differences up to 0.5 mm³, `knee_barrel_gap`, `knee_drum_in`, `knee_drum_out`, `knee_hub_in`, `knee_link_bar`.
- **Changed:** all others. Print from one folder only: `../lower-body/out/stl`.

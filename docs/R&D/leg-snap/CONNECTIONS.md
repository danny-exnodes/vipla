# Connections of the left leg: plug and snap only

23 Dec 2026. **Computer model only; nothing is printed or load-tested.**
Every part is held by walls, pegs, hooks, plain steel pins or a neighbour, and comes off again by hand or with a small blade. Complete lower body: `../lower-body/RESULT.md`.

**Rule used:** loads go through walls, shoulders and steel pins. Hooks and press fits only keep parts closed.

**Assumed resin** (tough, ABS-like; no data sheet yet): stiffness 1800-2000 MPa, elongation at break 20 % or more. Allowed bending strain: 2.5 % for hooks opened often, 4 % for hooks opened rarely. Flat hooks: strain = 1.5 t d / L² (t thickness, d bending, L free length). Split pegs: the same beam with the true section of one half, 3 c d / L² (`build/pegs.py`). Both without the notch effect at the root; the short pegs are only 2-3 times as long as thick, so their figures are rough. Figures with * come from simple ring formulas.

**Split peg** = peg with a slit; its catch is two short lobes, each within 30° of the bending direction (a full ring cannot pass, because the halves only bend square to the slit). When the halves bend by the stated way, all 26 split pegs pass their real holes without contact; as printed all 26 hold (`build/out/snap-pegs.json`).

**Press peg** = peg of a cover in a socket of the frame, three crush ribs, 0.05 mm interference per side. Only friction holds it in its pull direction.

The leg has 92 parts. `build/out/stl/manifest.json` names material and connection of each one, `build/out/build-order.json` the way of each one and the hooks that bend.

## Thigh and knee drive

| Part | Held by | Opens how | Strain or fit |
|---|---|---|---|
| `knee_servo` | Case in the window of `thigh_bone`, ears on the bone, `servo_lock` in front of them; `servo_lock` takes the torque first, the bone after about 3.5 deg | Lock off, pull to the outer side | 0.2 round the case, 0.05 at the ears |
| `servo_lock` | Slides 2.4 mm up under four lips of the bone; the lips carry the load. A finger in a notch stops it downwards | Outer white shell off; press the finger to the rear, slide down, lift off | 2.0 %, bends 0.62 mm |
| `knee_horn` | Spline of the servo; `horn_cap` 0.15 mm in front of it, with a pin in the centre hole | Cap, link pin and link off, pull | 0.15 end play |
| `horn_cap` | Two feet with pegs on the rails of the bone, two hooks behind the rails | Inner covers off; spread both hooks, pull to the inner side | 1.4 %, bends 0.77 mm |
| `link_pin` | Stepped steel pin in one hole of the horn, `horn_cap` in front | Free once the cap is off | 0.02 per side in the horn, 0.06 in the link |
| `knee_link` | On `link_pin` and `link_dowel`, `horn_cap` in front | After the cap | 0.06 per side |
| `link_dowel` | Blind hole of `knee_block`, closed by `knee_hub_in` | Hub off, pull with pliers | 0.02 per side |
| `knee_pin_upper`, `_lower` | Plain steel 3 x 25.4 in the bones; ends in blind seats of both carriers | One carrier off, push out | turning 0.06, ribs 0.04 |
| `carrier_out`, `_in` | On both knee pins; one hook each in the front wall of `knee_block` | Disc off, pry off | 2.1 % and 2.2 %, bends 0.45 mm |
| `front_plate`, `slide_rod_1`, `_2` | Plain steel rods 1.5 pressed into both lugs of the plate, sliding in the bone | `slide_stop` clips under both rods over the lower lug; spread its two arms and pull it down, then push the rods out from above through a 0.8 hole | 0.03 per side |
| `slide_wire` | Lower end bent like a Z through the eye of `knee_block`, upper end in the eye of the plate | Spring the upper end 1.7 mm aside | spring steel, about 0.6 % after the play of the lower eye (1.3 % without it) |

## Covers of thigh and knee

| Part | Held by | Opens how |
|---|---|---|
| `thigh_shell_outer` | 3 press pegs (hexagon 3.0) in `thigh_bone` | Pull along the pegs |
| `thigh_shell_inner`, `thigh_carbon_front`, `thigh_carbon_rear` | 2 press pegs each | Pull along the pegs |
| `thigh_gold`, `thigh_gap` | 1 round press peg 2.0 each; neighbours stop turning | Pull inwards |
| `arch_side_out`, `arch_side_in` | 3 split pegs each on the inside of the white shell, up to 3.4 %; they catch on a step inside the arch, ends black and 0.05 below its face | Shell in the hand, push the arch off |
| `thigh_slot` | In the opening of the outer shell from inside, crush ribs; four feet stand before the servo case | Shell in the hand, push inwards |
| `knee_cap`, `knee_skirt` | 2 press pegs of the cap through the skirt into `knee_block`; the skirt is trapped | Pull to the front |
| `knee_disc_out`, `_in` | 1 hexagonal press peg each in the carrier | Pry off |
| `knee_hub_out`, `_in` | 1 press peg, trapped by the carrier | After disc and carrier |
| `knee_drum_out`, `knee_drum_in`, `knee_link_bar`, `knee_barrel` | 1 press peg each | Pull to the rear |
| `knee_barrel_gap` | Trapped by the barrel | After the barrel |
| `knee_post_insert`, `knee_post_frame` | Slit stud of the insert snaps into `shin_bone` through the frame part, 2.7 % | Pull the insert |

## Shin

| Part | Held by | Opens how | Strain or fit |
|---|---|---|---|
| `ankle_servo_lower` | Pocket of `shin_bone` (torque), peg in its ear hole, two hooks over the ear, pad of the yoke | Yoke off, spread the hooks 0.5 mm, pull forward | 0.8 % |
| `ankle_servo_upper` | Pocket of `shin_bone` (torque), top clamp, yoke | Both off, pull forward | 0.2 play per side |
| `servo_clamp_top` | Two tongues snap into the bone plates | Squeeze the tongues with tweezers, pull forward | 2.0 %, bends 0.45 mm |
| `servo_clamp_mid` (yoke) | Two legs snap over the bone plates | Pry under each leg, pull forward | 2.6 %, bends 0.5 mm, rarely |
| `ankle_horn_upper`, `_lower` (cranks) | 20 teeth in the bore on the spline of the servo; bridle of the top clamp or finger of the yoke 0.15 mm in front of the hub | Clamp or yoke off, pull | see below |
| `ankle_ball_pin_*`, `ball_stud_*` | Plain shank 1.6 pressed into a hole 1.55. Out: **press fit only** | Pull with pliers | 0.025 per side |
| `ankle_cup_*` (4) | Mouth 2.90 on the ball 3.0; C-shaped neck round the bent wire end | Lever off with a thin blade | 3.4 %* mouth, 2 %* neck, rarely |
| `ankle_rod_upper`, `_lower` | Steel wire 1.2, bent ends in cross holes of the cups | Press the wire sideways out of the neck | - |
| `shin_shell` | Prongs of the two knee cups through two eyes inside the shell; stops on bone and yoke | Cups off, frame out upwards | see cups |
| `cup_liner_out`, `_inn` | Rail on the bone; prong with a catch in the shell; push plug | Plug off, pull up and forward | 1.7 % |
| `cup_plug_out`, `_in` | Split plug, two lobes in a groove of the bone | Pry under the head | 1.8 % |
| `calf_strip` | Trapped behind the window of the shell | After the frame | - |
| `ankle_core` (collar) | Two bumps behind the lower two dimples | Press both sides together (each bump 0.55 mm), pull down; stiff, because the collar is closed at the top | about 2 %* |

The four small dimples of the concept stay, closed.

## Ankle and foot

| Part | Held by | Opens how | Strain or fit |
|---|---|---|---|
| `foot_riser` on `ankle_cross` | Plain roll pin 3 x 12.1, shut in by `ankle_column` | Column off, push the pin out | light press |
| `ankle_column` | Both hubs pass through it | Hubs out | - |
| `ankle_hub_out`, `_in` | Flange on the inner side of the cross; hexagon | Shin bone out, push inwards | 0.05 per side |
| `ankle_pin_pitch` | Plain steel 3 x 13.4; the pegs of both discs shut it in | One disc off, push out | 0.03-0.05 per side |
| `ankle_disc_out`, `_in` | Hexagon of the hub; split peg | Thin blade between disc and column | 3.5 % and 2.2 % |
| Shoe on the riser | 3 posts through `foot_base`, a plain steel pin `sole_pin_1..3` through each | Outsole and welt off, slide the pins aside | 0.05 per side |
| `sole_welt` | Trapped by the outsole; its ribs lock the three pins | Outsole off | - |
| `sole_outsole` | 5 split pegs through the welt into `foot_base` | Blade between welt and outsole | 2.6-3.7 %, rarely |
| `toe_cap`, `heel_shell`, `instep_plate`, `foot_strap`, `heel_tab`, `foot_disc_*` | Slit studs with a catch in `foot_base` | Pry at the edge | 3.2-3.9 %, rarely |
| `foot_core` | Trapped by those studs and the welt | Shells off | - |

## Do the servo horns hold with nothing in their centre?

**Along the shaft: yes, in the model.** Each horn can move only 0.15 mm before it meets its bridge, but must move about 3 mm to leave the spline.

**Knee.** The bridge does not clamp the horn, so play between spline and horn stays. The horn can tilt up to about 2°; expect some knocking if the bought horn sits loosely. Measure its centre hole (drawn 2.4) and its small hole (drawn 1.6) before printing `horn_cap` and `link_pin`.

**Ankle.** The cranks are printed and now have 20 real teeth in the bore, so they carry torque in the model. Known: 20 teeth, 3.95 mm outside. **Assumed until a servo is measured** (named values in `build/snap_lower.py`):

| Value | Now |
|---|---|
| `SPLINE_DEPTH`, tooth height | 0.25 mm |
| `SPLINE_TIP` / `SPLINE_ROOT`, tooth width at tip / foot | 0.14 / 0.42 mm |
| `SPLINE_CLEAR`, air per flank | 0.03 mm = 1.0° of turning play each way |

**Print `build/out/test-pieces/spline-test-bar.stl` first:** four bores with 0, 0.03, 0.06 and 0.09 mm air, marked with 1 to 4 dots. Take the tightest one that goes on by hand and enter its value. At stall torque (2.3 kg cm) the teeth see about 9 MPa if all 20 carry, about 34 MPa if only five do; the second is near the limit of a tough resin. If the teeth wear, a cut-down hub of the supplied horn pressed into the crank is the way out; it is not drawn.
The servo is drawn with the core of its shaft only, because its teeth turn with the crank.

## Weak points, most serious first

1. **Spline of the ankle cranks:** tooth shape assumed, details of 0.14 mm are at the limit of a resin printer.
2. **Press fits creep.** The four ball pins, the slide rods and all covers with press pegs have only friction in their pull direction. Weakest: `knee_link_bar`, peg only 1.4 mm. Print one peg and socket first and tune `RIB` in `build/snap_upper.py`.
3. **Split pegs have no reserve in strain and small catches** (0.09-0.15 mm at outsole, foot shells, ankle discs, arch). Printed 0.05 mm too high, the short ones reach about 5-6 %, above the 4 % limit; 0.05 mm too low, they hardly hold. Highest: `foot_disc_out` 3.9 %, outsole peg 1 3.7 %, `foot_disc_in` 3.6 %. Print the pieces `stud-toe` and `peg-outsole` first.
4. **Thin walls:** the four ball cups are partly under 0.6 mm; `foot_disc_*`, `heel_tab`, `ankle_column`, `foot_base`, `servo_clamp_top` and the cranks have places between 0.6 and 0.8 mm (`walls` in `build/out/report.json`).
5. **Ball pins** (ball 3, plain shank 1.6, one piece) are turned parts; no supplier has been looked for.
6. **The ankle rods have no length adjustment.** Trim the zero position in the servo.
7. **The lower servo cable** passes close to the inner eye of the white shell and must be laid beside it.
8. A brittle standard resin would break the hooks.

## Checked on the saved solids

| Check | Result |
|---|---|
| Solids | 94 (was 116), all watertight, one body each; 4371 pairs tested |
| Split pegs through their holes | 26 of 26 pass when bent as calculated, 26 of 26 touch when bent half as far (so the test reacts), 26 of 26 hold as printed |
| Overlaps at rest | Only the wanted press fits. Others: `knee_hub_out` on `knee_drum_out` 0.032 mm³ (as before), arch halves on their shells below 0.003 mm³ |
| Holding, hooks as printed | Shin, ankle, foot: 49 parts and 12 groups pushed in 26 directions, none can leave. Thigh, knee: every part pushed in 6 directions; open are only the pull directions of the press fits named above |
| Assembly, part by part against everything mounted | 96 steps, 89 clear. The other 7 are light contacts of the same pairs as in `leg-sliding`, largest 0.21 mm³. Hooks bent where `build-order.json` says so |
| Shin frame into the white shell | Clear on the old path, smallest gap 0.45 mm |
| Knee -3 to 90° in 1° steps, all pairs | No contact, no lost gap |
| Ankle ±18° x ±9° at knee 0, 15, 30, 45, 60, 75, 90°, all pairs (639 poses) | No contact, no lost gap |
| First contact, one joint at a time | As in `leg-sliding`: knee 91.3°, past straight 6.9°, ankle +19.4° / -19.3°, roll 11.2° / 11.1° |
| Outside against `leg-sliding` | Every view within 0.01 points |
| Servo load, static weight only, 6 V | Knee factor 1.37, ankle 9.3; leg 214 g |

Not checked: force of the snaps, creep, wear, bending under load, room for fingers and tools, cables.

## Hip connection

| Part | Connection |
|---|---|
| Leg to the hip | Two steel pins of `hip_flange` and the lock ring `hip_lock`, a quarter turn with a click |
| `hip_disc` | Two split pegs in the hip plate, bend 0.19 mm, 2.0 %; seats only on a closed lock |
| `thigh_inner_black`, `hip_strut` | Slit stud in `thigh_bone`, bend 0.16 / 0.19 mm, 1.0 / 1.3 % |
| `hip_well` | Shut in between `thigh_bone`, `thigh_shell_outer` and `hip_disc`, play up to 0.2 mm |

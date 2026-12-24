# Arm frame: page for the people who add armour

Left arm (x < 0), step 6. Built by `build/hand_core.py` (hand from `ref/outer.stl`) and then `build/frame.py`; result in `out/`. **Computer model only, nothing printed.** Checker result: last section.

Local frames used below: **R** roll servo, **E** elbow servo, **W** wrist servo (matrices in `contract.json`; x = shaft outward), **T** twist ring (x up along the axis, y to the body, z to the front; `MT` in `frame.py`).

## What hangs on what

| Body | Parts of the frame | Armour that belongs here |
|---|---|---|
| shoulder | `a_yoke`, roll servo, `a_roll_key` (key with rear bearing stub) | shoulder pad, two halves |
| upper_arm | `a_upper_arm` (front cheek, collar), `a_upper_rear` (rear cheek), `a_twist_clip` | none: visible frame below the pad |
| arm_lower | `a_arm_lower` (spigot, column, four rods, elbow cradle), elbow servo, `a_elbow_key` (key with inner stub) | upper arm shell, white and gold |
| forearm | `a_forearm` (outer cheek, wrist cradle, two rods, lower ring), `a_elbow_cheek` (inner cheek), wrist servo | forearm shell, cuff, blade |
| hand | `a_wrist_post`, `a_hand` (palm core and fingers, one piece) | palm, back of the hand |

**The upper arm shell turns with the twist ring.** It goes on `arm_lower`, never on `upper_arm`.

## Where pegs can go

`out/bosses.json` has 32 named places: point, direction, body, material behind, distance to the skin, and `free_post_mm`, the tallest 4.6 mm post that meets no other body of the arm in single joint moves. Add the boss to the frame part named there, cut the peg hole into it.

| Armour | Best places | Remark |
|---|---|---|
| Pad, front half | `yoke_front_top` (7.5 mm free), `yoke_ridge_front` (8) | solid behind the first is 26 mm: hole straight into the yoke |
| Pad, rear half | `yoke_ridge_rear` (8), `yoke_rear_low` (3.5) | `yoke_rear_top` only 1.5 mm free, but 25 mm solid: hole without a boss |
| Upper arm, white | `cradle_front_inner`, `collar_front`, `collar_inner`, `deck_rear_inner` (7 to 8) | `collar_rear` only 2.5 |
| Upper arm, gold | `cradle_front_outer`, `deck_rear_outer` (7 to 8), `collar_outer_front` (4.5) | `collar_outer_rear` only 2 |
| Forearm, white | `wrist_cradle_front_high` / `_low`, `rail_head_rear`, `wall_inner_rear`, `bar_end_rear` | small pegs (2.0 x 4); the two walls are 1.8 thick, a boss is needed |
| Forearm, gold | `rail_head_front`, `bar_end_front`, `link_outer_high` / `_low` | `link_outer_high` lies 0.6 under the skin: hole into the 7.7 mm solid, no boss |
| Cuff | `bar_middle`, `bar_corner` | the bar across the lower ring, 12 mm long |
| Blade | `rail_head_corner` (4.5), `through_the_cuff` | the second one through the cuff into the bar |
| Palm, back of the hand | `palm_high`, `palm_low`, `back_high`, `back_low` | palm core is set back 1.3 mm between 44 and 62 mm along W; holes straight into it, 12 mm solid |

No pegs into: keys, cover discs, `a_upper_rear`, `a_elbow_cheek` (2 mm thick), cradle floors without a boss (1.0 mm), the four rods and the two rails (they are thin).

## Free space

- Pad: yoke is empty outside R z > 21 and in front of the front cheek. The servo goes in from the outer upper side (R +y).
- Upper arm: 8 to 10 mm in front of the elbow cradle, 8 to 12 mm behind its deck, all round the column between collar and deck.
- Forearm: 4 to 5 mm in front of the wrist cradle, 3 to 4 mm on its inner side, and the whole space beside the wrist post on the outer side between the two rails.
- Wrist post: turns, radius 5.6 (7.5 at the servo). Keep 0.3 mm. The neck of the hand has radius 6.9, 0.38 mm from `ref/cuff.stl` at every wrist angle.

## Frame that stands out of the soft outer solid (visible on purpose)

| Place | mm outside |
|---|---|
| Outer elbow disc (`a_forearm`, cover disc) | up to 5.4 at the top front of the disc, 3.8 at its cover |
| Inner elbow cheek and stub | up to 2.0 |
| Front cheek of the roll joint below the pad, z 350 to 355 | up to 3.1 |
| Rear cheek below the pad, z 357 | up to 1.9: the pad needs a cut or a bulge here |
| Front ring of the elbow cradle | up to 1.4 |

## What must stay reachable

1. Shoulder lock ring and disc: they go in **from below** through the gap between flange plate and roll cradle (2.2 mm wide, 14.6 mm across, open downwards at y -8.3). Keep armour out of it, or make that piece removable.
2. Roll disc in front (R +x), elbow disc outside (E +x): 13 mm round. For a hidden one the armour goes on later.
3. Rear cheeks: `a_upper_rear` comes off backwards, `a_elbow_cheek` to the body; 6 mm of free way each.
4. Keys: roll and elbow key slide out behind the case once the cheek is off; the wrist key slides towards the elbow, before the forearm is on the elbow.
5. Hand: pulls off along the wrist post, 11 mm.

Order: yoke with servo and key; upper arm, ring, disc; lower half with elbow servo and key; forearm with wrist servo, post and key; forearm on the elbow, ring, disc, inner cheek; lower half from below into the collar, fork from behind, rear cheek (it closes the way of the fork); hand; arm on the chest; ring and disc from below.

## Hidden cuts

None in armour (there is none yet). In the frame: the front block of the wrist cradle and the bridge are cut to radius 13.2 (15.05 at the front ring) round the elbow axis; the collar is cut by the roll cradle (radius 11.6, and 15.4 at its front ring).

## Differences from the common joints

- **Bearing stubs on the keys.** Roll and elbow key carry a stub of 8 mm diameter behind the case, on the servo axis. It takes the place of `rear_pivot`, which needs 10 mm of length; this needs 3.8.
- **Wrist without lock ring.** The post is its own flange (diameter 17.2 instead of 23) behind the lip of the smaller front ring (20.2 instead of 25.7). The lower ring is open to the rear and the post snaps in.
- **Twist ring.** Notches every 15 degrees from -45 to 45, stops at both ends. Outward clicks bend the fork 0.25 mm. **Inward they are only 0.07 mm deep**: the checker accepts a declared click in one direction only, and 0.07 mm stays under its limit of 0.05 mm3 per pair. To make both sides equal, set `RIDGE` to 4.6 for both; the checker will then report the fork.

## Wires

Yoke channel and forearm channel of the contract are free (4.5 mm). **The upper arm channel differs:** 4.9 mm bore through the twist axis, out behind the column below the collar at about (-73, -31, 335), then as in the contract. Servo plugs and wires while moving: not checked.

## Limits of the twist ring that are smaller than the contract (-45 to 45)

**Decided by the integrator at gate G1:** these contacts are accepted as named losses and kept out by rules in `build/pose-rules.json` (`frame.py` copies them into `kinematics.json`). The checker therefore no longer tries these poses. The ring has no servo, so its two rules are for the person who turns it; nothing in the arm stops them.

| Rule | Why |
|---|---|
| Arm hanging (pitch below 20) and elbow above -20: twist not below -5 | hand and forearm meet thigh and pelvis |
| Elbow above 30: twist not below -41 (40), -36 (50), -32 (60), -29 (70) | hands meet when both arms are turned in |
| Arm more than 10 forward: elbow not below -30 | the hand meets the thigh, also of a straight leg |
| Arm turned out more than 30: elbow not below -30 | the hands meet behind the back, or a hand meets the thigh |
| A leg raised more than 20: waist not turned more than 10 | the hand of that side meets thigh or knee |

**Both arms turned in alike: the hands meet.** Smallest twist that keeps 0.3 mm between them, worst wrist angle, the same at shoulder pitch 0, 45 and 90:

| Elbow | up to 30 | 40 | 50 | 60 | 70 |
|---|---|---|---|---|---|
| Twist | -45 | -41 | -36 | -32 | -29 |

One arm at -45 with the other at 0 is clear (elbow 70).

**One arm against the body** (`territory-torso.stl` and the pelvis and legs of `ref/outer.stl`, roll 0, steps of 5 degrees). Clear from:

| Elbow | -90 to -45 | 0 | 20 | 35 | 50 | 70 |
|---|---|---|---|---|---|---|
| Pitch -20 | -45 | -45 | -45 | -5 | -10 | -20 |
| Pitch 0 | -45 | -15 | -15 | -25 | -35 | -40 |
| Pitch 20, 45, 90 | -45 | -45 | -45 | -45 | -45 | -45 |

This is the outer solid, not finished armour. The module check has no body in it, so it does not report this.

## Checker result (`tools/wb.py check`, 24 Dec, final files, both arms)

| Level | Poses | Result |
|---|---|---|
| standard | 463 | 0 problems, exit 0 |
| `--full` | 807 | **1 problem, exit 1:** hand against hand, 4582 mm3 at both twists -45 and both elbows 70; 7 poses (see the limits above) |

Both levels: 0 overlaps at rest, no part without a catch, all 23 steps have a free path apart from declared hooks. Largest servo load (weight of this module only): shoulder pitch 0.68 and roll 0.66 of 1.5 kg cm, elbow 0.24 and wrist 0.014 of 0.75. Highest declared strain 1.9 % (wrist post fork); strains are calculated by formula, not measured.

Walls: the checker does not measure them. Own test on ten frame parts (ball of 0.6 mm on a 0.1 mm grid): only sharp edges and the halves of the 2.0 mm split pegs fall away, at most 0.75 mm3 in one place. Rings, discs, wrist key and hand: not checked this way; single points of the hand measure 0.24 mm at the edges of the finger grooves.

Not checked: armour (none yet), standing and moving loads, strength of the click hooks after repeated use, printing.

# Head: result

**Finished:** the whole module as a computer model: 35 different parts (14 frame parts with servo and metal, 21 armour parts). Nods -20 to 20; turns -60 to 60 on the neck servo in the chest. Shape since 24 Dec, 23:30: **option A**, see below.
**Missing:** nothing that option A shows. Carbon and hoses between neck cover and helmet are not built: from behind there is a dark gap with servo and skull in view.
**Not checked:** nothing was printed. Not known: how the neck lock is reached through the front window with a bent hook, and how the thin jaw parts print. `printer.json` is empty.

## Limits
The chin stays 0.3 mm away from the neck sleeve of the chest: nod down to -18 while the head is turned by up to 40, -16 at 45, -14 to -15 at 60 (measured by `pieces/h-face-jaw/nod.py`). The contract asked for -20 up to 30, so 2 degrees are missing there. Table `least_angle` in `out/kinematics.json`; measured again on option A, the same numbers. The ear discs sit on the side panels and nod with the helmet. The two black cheeks behind them belong to the neck and stand still.

## How to put it together (big steps; every step in `out/build-order.json`)
1. **Skull on the bench.** Servo to its zero angle first. Nod servo with flange from below and in front, key from the right.
2. **Neck.** Four steel pins into the neck post, post from the left onto the nod flange, lock ring, cover disc, right cheek. Hoses into the rear cover of the neck, then the cover from behind.
3. **Armour.** Visor from below; helmet in one piece from the front and above (it no longer rubs over the visor); left side panel; **then the black plate onto the left cheek, over the pitch lock**; vent, right side panel, rear panel, gold bands, ear discs, crown strip.
4. **Head straight down onto the neck flange.** Nod it up 20 degrees; lock ring and cover disc through the front window; front cover of the neck last, with the head still up.
5. **Jaw last:** lip and chin plate on the bench, the group up and back onto the visor, two round covers.

## Changed on 25 Dec, 00:45: two small faults found by the builder's check
- `h_rear_panel`: the vent `h_rear_vent` did not click any more. `h-print` takes away everything thinner than 0.4 mm and had shaved off the two beads (0.35 mm) of the click post; on the older head it had already taken one of them. They are 0.55 mm thick now and still there after the print repair: 0.1 mm catch on both sides, 0.2 mm play.
- `h_jaw`: on each side a ledge stood 2 mm out behind the rear edge. It closes the seam under the carbon cheek, but option A made the cheek shorter, so below z 424.5 it covered nothing and was seen from the side. Cut off there, the part under the cheek stays. The notch for a finger nail in that ledge is gone too: take the jaw off at its rear edge.
- **After every `h-print` run look at `whole/check.log`:** a snap with `0.0 mm3` catches nothing. That line had been there and nobody read it.

## Changed on 24 Dec, 23:30: option A
The owner chose option A of the pictures the builder's session had made (choice passed on by that session). Standard picture: `env/cache/whole-robot/head-A/visor/dau-robot-A-chot.png`.
- **Gone, 10 parts:** `h_ear_barrel`, `h_ear_barrel_cap`, `h_ear_barrel_joint_l/r`, `h_visor_strut_l/r`, `h_visor_plate_l/r`, `h_neck_rod_l/r`. The holes for them in skull, visor, jaw and helmet are gone too. The barrel stays in `pieces/h-face-ear-barrel`, switched off (`finished: false`), like the mouth barrel.
- **New, 1 part:** `h_neck_plate`, black mirror image of the right cheek, two split pegs into `h_neck_post`. It covers the pitch lock: pull it off before opening the lock.
- **New shape:** visor (one smooth glass between helmet and jaw), helmet edge, both side panels (alike), rear panel (straight lower edge), gold bands (small triangles, alike on both sides), neck covers and hoses.
- **Different from the picture, on purpose:** the band is a clean triangle along the cheek (the cheek needs the room when the head nods); the foot of the neck shows a smooth ring below the ribs at z 405 to 409.
- `tools/inside.py` paints inner faces black. It took the left ear barrel of the concept for the outside and made a black spot on the white helmet; for the head both sides are now looked at, and the rings of the ear discs stay free.
- Order when building again: `skins/head/build.py` (plain and `--cap --out alt`), `head/build/frame.py`, pieces neck, visor, cap + jaw, side + strip, rear + ear discs with `--finished`, `tools/inside.py head`, `h-face-jaw/finish.py`, `a-wall/build.py head`, the two jaw lines of `whole/build/repairs.py`, `h-print/build.py`, `h-print/build.py --install`, `tools/assemble.py head`. **Never run `h-face-mouth` or `h-face-ear-barrel` with `--finished`**, that switches them on again.

## Changed on 24 Dec, 07:00: the chin
The owner pointed out that the white barrel below the chin in the concept is a weapon on the shoulder. The two parts of it are out (kept in `pieces/h-face-mouth`), their holes in lip and chin plate are gone, and jaw, lip and chin plate are built again after the concept: the white jaw goes further down, the gold plate is flatter with a slanted rear edge, the window in the jaw is gunmetal. After `pieces/h-face-jaw/build.py --finished` run `finish.py` there (walls, gap to the neck), then `tools/inside.py head --piece h-face-jaw`, then `tools/assemble.py head`.

## Changed in the round before
- `h_jaw_lip`: flat closed bubble filled. `h_jaw`: a burr of 0.19 mm3 in front of the two front lip holes removed; before, those two pegs came out over the 4 % limit in the checker's formula. His peg script on the final state: 163 pegs, none over 4 %.
- `h_skull` still has 0.6 mm2 at 0.035 mm at (-0.1, -14.7, 441.6).
- Bench steps added for flange and pins.

Weight: 42.5 g that nod, neck 14.8 g (contract for the neck 8.7, over).

# Head: result

**Finished:** the whole module as a computer model: 44 different parts (16 frame parts with servo and metal, 28 armour parts). Nods -20 to 20; turns -60 to 60 on the neck servo in the chest.
**Missing:** the lower part of the gold band on the right. The bearing cheek of the neck stands exactly there (44.8 of its 59.6 mm3 would lie inside the cheek), so the right band is shorter than the left. Carbon and hoses between neck cover and helmet are not built: from behind there is a dark gap with servo and skull in view.
**Not checked:** nothing was printed. Not known: how the neck lock is reached through the front window with a bent hook, and how the thin jaw parts print. `printer.json` is empty.

## Limits
The chin stays 0.3 mm away from the neck sleeve of the chest: nod down to -18 while the head is turned by up to 40, -16 at 45, -14 to -15 at 60 (measured by `pieces/h-face-jaw/nod.py`). The contract asked for -20 up to 30, so 2 degrees are missing there. Table `least_angle` in `out/kinematics.json`. The ear discs sit on the neck and stand still while the head nods; that is on purpose.

## How to put it together (big steps; every step in `out/build-order.json`)
1. **Skull on the bench.** Servo to its zero angle first. Nod servo with flange from below and in front, key from the right.
2. **Neck.** Four steel pins into the neck post, post from the left onto the nod flange, lock ring, cover disc, right cheek.
3. **Armour.** Neck cover, hoses and rods; visor from below; helmet in one piece from the front and above: its sides spread by 0.2 mm and rub over the visor for about 1.6 mm, that is normal. Then side panels, rear panel, gold bands, knuckles, barrel, ear discs, gold plates, crown strip.
4. **Head straight down onto the neck flange.** Nod it up 20 degrees; lock ring and cover disc through the front window; front cover of the neck.
5. **Jaw last:** steel struts, lip and chin plate on the bench, the group up and back onto the visor, two round covers.

## Changed on 24 Dec, 07:00: the chin
The owner pointed out that the white barrel below the chin in the concept is a weapon on the shoulder. The two parts of it are out (kept in `pieces/h-face-mouth`), their holes in lip and chin plate are gone, and jaw, lip and chin plate are built again after the concept: the white jaw goes further down, the gold plate is flatter with a slanted rear edge, the window in the jaw is gunmetal. After `pieces/h-face-jaw/build.py --finished` run `finish.py` there (walls, gap to the neck), then `tools/inside.py head --piece h-face-jaw`, then `tools/assemble.py head`.

## Changed in the round before
- `h_jaw_lip`: flat closed bubble filled. `h_jaw`: a burr of 0.19 mm3 in front of the two front lip holes removed; before, those two pegs came out over the 4 % limit in the checker's formula. His peg script on the final state: 163 pegs, none over 4 %.
- `h_side_panel_l`: thin corner made a little thicker (0.32 mm at the thinnest, 1.3 mm2). `h_skull` still has 0.6 mm2 at 0.035 mm at (-0.1, -14.7, 441.6).
- Bench steps added for flange and pins.

Weight 45.8 g (contract 54.3); the neck is 11.7 g (contract 8.7, over).

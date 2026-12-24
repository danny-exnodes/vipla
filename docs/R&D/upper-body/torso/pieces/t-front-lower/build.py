"""t-front-lower: lower chest halves (shells), dark lip under the arch (one piece), side badge.   "$VIPLA_PY" build.py"""
from shell import *
f, RS, RB, down, stern = (E[k] for k in ("fronty", "Rstern", "Rbadge", "down", "stern")); SK, Rback, R, RL = S.SKIN, S.Rback, S.Rlow, S.Rline
T, LO, HI = 1.1, [-51, -50, 305], [2, 52, 364]                                 # wall; box of the left half
ROOM = belly_room()
PEG = dict(bar=((-39.75, 11., 340.9), (0, 0, 1)), front=((-7.6, 40.2, 344.2), (0, 0, 1)), rear=((-33.1, -37.6, 340.), (0, 0, 1)))      # feet of the pegs of t_lower, all along +x
LIP = [(s * 4.6, 42.05, 347.5) for s in (-1, 1)]                               # feet of the lip pegs, along -y
BADGE = [(-1, 0, 0), [(-8.5, 324.), (6.5, 325.)]]


def ledge(depth, reg, under, root=2.6, lo=LO, hi=HI, *lim, top=None):
    """Ledge 1.05 to 1.9 below 'depth': from reg = root on the own side to reg = -under below the neighbour; its root goes up into the wall."""
    own, far = lim if lim else ([], []); a = vmax(depth + 1.05, -(depth + 1.9), reg - root, -under - reg, *far); b = vmax((depth if top is None else top) + .5, -(depth + 1.9), reg - root, .5 - reg, *own); return solid(vmin(a, b), lo, hi, .25)


def lower():
    s = skin("t_lower")
    rim = vmin(R + 1.0, vmax(R - 2, 20 - Y)); cav = solid(vmax(f + T, rim, -(RB - 1.3), -(f + 9)), LO, HI, .25)
    s = s - box((-9.4, 40, 346.3), (-4, 52, 353))      # the thin tooth between breast plate and breastbone
    m = s - cav; print("shell", m.volume())
    inside = [R + .5, S.BORDER + .4]
    L = [ledge(f, RL, 2.5, 2.6, LO, HI, [*inside, Y + 5], [*inside, Y + 5, Rback + .9]),        # under the back plate
         ledge(vmax(f, E["breast"]), down, 2.6, 2.6, LO, HI, [*inside, .35 - RS], [*inside, .35 - RS], top=f),        # under the breast plate
         ledge(vmax(f, stern), RS, 2.0, 2.4, [-14, 30, 333], [1, 52, 352], [X + .2, R + .5, .3 - down], [X + .2, R + .5, .3 - down])]        # under the breastbone
    skinny = solid(f + .5, [-50, -48, 310], [2, 50, 352], .3); Q = PEG
    B = [cyl(Q["bar"][0], (1, 0, 0), 2.1, -9, 0) ^ skinny,
         box((-10.6, 38.9, 342.7), (Q["front"][0][0], 46, 345.7)) ^ skinny,
         (cyl(Q["rear"][0], (1, 0, 0), 2.1, -9, 0)) ^ skinny]
    c = solid(vmin(vmax(SK + 2.25, -(SK + 3.1), R + 1.0, -2.5 + R), vmax(SK + 2.25, -(SK + 3.1), R - 2.5)), [-50, -40, 328], [-34, 22, 356], .25) ^ cheek_side(); L.append(c)        # under the cheek
    new = add([*L, *B]) - ROOM; m = m + new
    pegs = []
    for k, (p, side) in Q.items(): a, h, e = split_peg(p, (1, 0, 0), side); m = m + a; pegs.append(dict(e, part="t_lower", hook=k))
    # badge: two bosses behind the pocket floor, holes for its pegs; pry notch inside the armhole edge next to the bar peg, only in the inner part of the wall
    floor = solid(SK + 1.62, [-50, -22, 312], [-34, 16, 336], .2)
    for q in badge_pegs(): m = (m + (cyl(q[0], (1, 0, 0), 1.9, 0.0, 3.3) ^ floor)) - q[2] - cyl(q[0], (1, 0, 0), 1.03, -1.5, .01)
    n = solid(vmax(f + 1.0, -(f + 3), R - .4, -(R + 1.6)), LO, HI, .25) ^ box((-50, 6, 336), (-40, 8, 345))
    m = m - n; near = box((-40, 12, 312), (-26, 28, 324)); q = ROOM ^ near; w = solid(f + .65, [-42, 10, 310], [-24, 30, 326], .2)
    print('cut for the piston', round((m ^ q).volume(), 2), 'mm3, of it in the outer 0.65 mm', round(((m ^ q) - w).volume(), 2)); m = m - q
    c = add([frame("t_abdomen_core"), *[lib.load(TOR / f"pieces/{n}/boss.stl") for n in ("t-belly-side", "t-belly-filler", "t-belly-hose", "t-belly-plates")]]); c = add([c, lib.mirror(c)]) ^ box((-34, 14, 304), (-24, 30, 322)); c = grown(c.simplify(.02), .36)      # belly_room does not know the bosses of the belly pieces, nor that the core is not alike left and right
    q = add([lib.put(c, lib.rot((0, 7.58, 323.5), (1, 0, 0), -d)) for d in np.arange(-25.5, -9, .75)]); print('cut for the corner of the abdomen', round((m ^ q).volume(), 2), 'mm3', np.round((m ^ q).bounding_box(), 2), 'in the outer 0.65 mm', round(((m ^ q) - w).volume(), 2)); m = m - q
    q = shoulder_way(); print('outer surface cut for the way of the shoulder lock', round((m ^ q).volume(), 2), 'mm3', np.round((m ^ q).bounding_box(), 2)); m = m - q
    return main_body(m, "t_lower"), pegs


def shoulder_way(gap=.12):
    """Way of lock ring and cover disc of the shoulder (frame of the arm, frozen) past the outer surface of t_lower."""
    F = UB / "arm/frame"; o = []
    for s in json.loads((F / "build-order.json").read_text(encoding="utf-8"))["order"]:
        for n in {"a_shoulder_ring", "a_shoulder_disc"} & set(s["parts"]):
            m = grown(lib.load(F / f"stl/{n}.stl").simplify(.02), gap); o += [m.transform(np.array(M, float)[:3]) ^ box((-52, -14, 326), (-48, 6, 340)) for M in s["path"]]
    return add([q for q in o if q.volume() > 0])


def cheek_side():
    """Room next to the armhole where the ledge under the cheek may stand: outside the ribbed disc of the frame, inside the border to the arm."""
    return solid(vmax(S.Rhole - 1.3, S.BORDER + 1.2, Y + 25), [-50, -40, 328], [-34, 22, 356], .3)


def badge_pegs():
    o = []
    for y, z in BADGE[1]:
        q = np.c_[np.arange(-52, -36, .01), np.full(1600, y), np.full(1600, z)]; x = q[np.argmax(kit.ev(SK + 1.35, q) <= 0), 0]        # floor of the badge plate + 0.1
        a, h, e = split_peg((x, y, z), (1, 0, 0), (0, 1, 0), 2.0, 3.2); o.append((np.array([x, y, z]), a, h, e))
    return o


def badge():
    m = skin("t_side_badge"); pegs = []
    for p, a, h, e in badge_pegs(): foot = cyl(p, (1, 0, 0), 1.0, -.6, .0); m = m + foot + a; pegs.append(dict(e, part="t_side_badge", hook="badge"))
    m = m - (solid(vmax(SK + .85, -(SK + 2), -(RB + 1.0)), [-50, -22, 312], [-34, 16, 336], .2) ^ box((-50, -21, 320), (-34, -15, 322)))      # pry notch, 2 mm wide, in the inner half of the rear edge
    return main_body(m, "t_side_badge"), pegs


def lip(low):
    lo, hi = [-31, 18, 312], [31, 50, 350]; half = lambda e: S.half(e); g = half(f); st = stern
    vis = solid(E["P"]["arch_lip"][2], *E["P"]["arch_lip"][3:5], .2) - grown(skin("t_sternum"), .3)
    vis = vis + (solid(half(vmax(SK + 1.2, -(f + 2.85), .4 - R, R - 1.9, abs(X) - 10)), lo, hi, .2) - grown(skin("t_sternum"), .3))      # thicker inside, joins lip and band
    mid = half(clip((8 + X) / 1.5, 0, 1)); d = vmax(g, st - 0.0 + 30 * (1 - mid)); deep = 1.2 + .85 * mid                 # behind the breastbone the band lies one ledge deeper
    b1 = solid(vmax(g + 1.2, -(g + 2.05), R - 1.2, -(R + 4.6), abs(X) - 29, 20 - Y, 6.5 - abs(X), Z - 342.4), lo, hi, .25)
    dd = vmax(g, st); b2 = solid(vmax(dd + 2.0, -(dd + 2.85), R - 1.2, -(R + 4.8), abs(X) - 9.5, Z - 342.4), lo, hi, .25)
    j = solid(vmax(dd + 2.0, 42.05 - Y, 339.6 - Z, Z - 349.4, abs(X) - 7.2, -vmax(43.1 - Y, 342 - Z)), lo, hi, .25)      # tongue in front of the block of the frame
    no = solid(vmax(.25 - R, abs(abs(X) - 16.4) - 3.1), lo, hi, .25)           # no room there for the visible lip, only the band behind t_lower
    m = opened(add([vis, b1, b2, j]) - ROOM - no, .28); m = m - cyl((0, 40, 347.5), (0, 1, 0), 2.45, 0, 8); pegs = []
    g = grown(low ^ box((-14, 38, 336), (0, 47, 351)), .12); g = add([g.translate((-t, 0, 0)) for t in (0, .5, 1, 1.5, 2)]); m = m - g - lib.mirror(g)      # t_lower comes from the side, past the tongue
    for p in LIP: a, h, e = split_peg(p, (0, -1, 0), (0, 0, 1)); m = m + a; pegs.append(dict(e, part="t_arch_lip", hook="lip"))
    return main_body(m, "t_arch_lip"), pegs


def frame_edits():
    """Block in front of the lower bar of the breastbone plate, one arm to each flank at the rear, holes."""
    block = box((-7.5, 36, 342.6), (7.5, 42, 350)) + box((-7.5, 38.7, 342.25), (7.5, 41.9, 343)); r = PEG["rear"][0]
    arm = Man.hull(box((-15, -31, 338.9), (-13, -27.2, 342.1)) + box((-28.6, r[1] - 1.85, 338.2), (-27.6, r[1] + 2.0, 342.1))) + box((r[0] + .1, r[1] - 1.85, 338.2), (-27.6, r[1] + 2.0, 342.1))
    side = Man.extrude(mf.CrossSection([np.array([(14, 343), (14, 336), (20.5, 333.2), (36.6, 333.2), (36.6, 336.5), (34, 341.2), (32.5, 343)])]), .9).transform(np.array([[0, 0, 1, -9.9], [1, 0, 0, 0], [0, 1, 0, 0.]]))      # dark screen under the arm beside the breastbone: hides the inside of the far shell above belly plate 1
    a = add([block, arm, lib.mirror(arm)]) - ROOM; a = add([a, side, lib.mirror(side)]); H = [split_peg(p, (1, 0, 0), s)[1] for p, s in PEG.values()]; H += [lib.mirror(h) for h in H]; H += [split_peg(p, (0, -1, 0), (0, 0, 1))[1] for p in LIP]
    return a, add(H)


if __name__ == "__main__":
    l, p1 = lower(); b, p2 = badge(); a, p3 = lip(l); fa, fh = frame_edits(); save(HERE, t_lower=l, t_side_badge=b, t_arch_lip=a, frame_add=fa, frame_cut=fh)
    q = measure(p1 + p2 + p3, HERE); print({k: round(v.volume()) for k, v in dict(lower=l, badge=b, lip=a, fadd=fa).items()}); sn = lambda n, h: [snap(q, n, h)]
    P = lambda n, c, w, r, **k: {"name": n, "body": "chest", "kind": "shell", "colour": c, "what": w, "ref": r, "copies": 1 if n in ("t_arch_lip", "t_sternum") else 2, **k}; way = [-1, 0, 0]
    write_piece(HERE, {"parts": [P("t_arch_lip", "black", "resin; dark lip under the arch with a band behind t_lower, two split pegs into t_chest_core", "chest_rim"),
                                 P("t_lower", "white", "resin; shell 1.1 mm, three split pegs into t_chest_core, ledges under t_back, t_breast, t_sternum and t_cheek", "chest_lower"),
                                 P("t_side_badge", "gunmetal", "resin, metallic paint; two split pegs into t_lower", "side_badge")],
                       "frame_edits": [{"part": "t_chest_core", "add": ["frame_add.stl"], "subtract": ["frame_cut.stl"]}],
                       "steps": [{"step": "dark lip from the front, two split pegs", "parts": ["t_arch_lip"], "way_out_world": [0, 1, 0], "snap": sn("t_arch_lip", "t_chest_core")},
                                 {"step": "lower chest halves from both sides, three split pegs each", "parts": ["t_lower"], "way_out_world": way, "snap": sn("t_lower", "t_chest_core")},
                                 {"step": "badge into the pocket of the lower chest, two split pegs", "parts": ["t_side_badge"], "way_out_world": way, "snap": sn("t_side_badge", "t_lower")}]})

"""Hip zone of the thigh, plug and snap: called by snap_lower.apply(). Shapes of the hip plate come from ../../hip-pelvis/build/frame_pelvis.py (one source), everything below stays as the leg made it.

    thigh_bone         old hip plate off; new plate that plugs on the two pins of hip_flange, room for hub, lock ring, yoke and pitch servo
    hip_disc           two split pegs snap into grooves of the ears of the plate; two keys behind it keep hip_lock closed
    hip_lock           bayonet ring; stopped by the lugs of hip_flange, the plate and hip_disc
    hip_well           collar in the hip hole of thigh_shell_outer; outwards the shell stops it, inwards the hip plate, 0.1 behind it
    thigh_inner_black  hidden edge cut for the yoke; its slit stud and the one of hip_strut are made in snap_lower.py (section 9)
Writes out/snap-hip.json."""
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.append(str(HERE.parent.parent / "hip-pelvis/build"))
import frame_pelvis as FP  # noqa: E402

R, SLIT, H, AT, TIP = 1.0, 0.7, 0.2, 7.3, 8.0                # split pegs of hip_disc: radius, slit, catch; depths below the outer face of the disc
PEG_F = 10.9                                                 # their distance from the axis, to the front and to the rear


def apply(S, add, new, peg_hook, log=print):
    import frame_upper as FU
    import snap_lower as SL
    w = lambda g: FP.T(g, FP.L)
    vol = {n: S[n].g.volume() for n in ("thigh_bone", "thigh_inner_black", "hip_well", "hip_disc")}
    # hip plate
    bone = S["thigh_bone"]
    bone.cut(w(FP.box((-10.0, -20, -20.9), (0, 20, 20))))
    add("thigh_bone", w(FP.hip_plate()))
    d = np.array([-1.0, 0, 0])
    for s in (1, -1):
        bone.cut(w(SL.socket((0, s * PEG_F, 0), d, 4.0, 8.3, R, AT, H)))
    way = FP.yoke_way(-10.5, 45.5, g=.38)
    bone.cut(w(way))
    S["thigh_inner_black"].cut(w(FP.suit_room(way)))
    # well: room for the plate, and its way past the plate together with the outer white shell
    well = S["hip_well"]
    well.cut(w(FP.well_room()))
    v = FU.Fk[:3, :3] @ np.asarray(FU.D_OUT, float)
    v /= np.linalg.norm(v)
    near = bone.g ^ FP.box((-75, -30, 225), (-40, 40, 265))
    well.cut(FP.add(*[near.translate(tuple(-v * s)) for s in np.arange(.25, 16, .25)]))
    # disc
    disc = S["hip_disc"]
    disc.cut(w(FP.add(FP.lcyl(0, 0, 7.9, -5, -2.65), *[FP.lcyl(s * PEG_F, 0, 1.3, -12, -4.2) for s in (1, -1)])))
    local = disc.g.transform(FP.Li[:3])
    for s in (1, -1):
        p = (0, s * PEG_F, 0)
        back = -(local ^ (FP.lcyl(s * PEG_F, 0, 1.7, -4.2, 0) - FP.lcyl(s * PEG_F, 0, 1.2, -5, 0))).bounding_box()[0]
        disc.cut(w(FP.lcyl(s * PEG_F, 0, 1.3, -12, -back)))
        add("hip_disc", w(SL.split_peg(p, d, back - 0.5, TIP, R, SLIT, AT, H, back, (0, 1, 0))))
        peg_hook(f"stud of hip_disc ({'front' if s > 0 else 'rear'})", FP.L, "hip_disc", ["thigh_bone"], p, d, (0, 1, 0), R, SLIT, H, back, AT, TIP)
    add("hip_disc", w(FP.disc_keys()))
    new("hip_lock", FP.lock_ring(), "gunmetal", "thigh", "thigh", "bayonet ring")
    o = {}
    for n, v0 in vol.items():
        q = sorted(S[n].g.decompose(), key=lambda g: -g.volume())
        o[n] = dict(before_mm3=round(v0, 1), after_mm3=round(q[0].volume(), 1), loose_mm3=[round(g.volume(), 2) for g in q[1:]])
        log("snap: hip zone", n, o[n])
    (HERE / "out/snap-hip.json").write_text(json.dumps(o, indent=1), encoding="utf-8")

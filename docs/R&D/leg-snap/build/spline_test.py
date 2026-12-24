"""Test pieces for the toothed bore of the ankle cranks: out/test-pieces/spline-test-bar.stl, one bar with four bores of rising clearance.

    "$VIPLA_PY" spline_test.py
Print it with the resin and the settings of the cranks, bore axis upright. Push each bore on the shaft of the servo (SCS0009, power off) and turn by hand:
the right bore goes on by hand and shows no play. Put its value into SPLINE_CLEAR of snap_lower.py. If none fits, measure the shaft and correct SPLINE_DEPTH, SPLINE_TIP and SPLINE_ROOT."""
import json

import manifold3d as mf
import numpy as np

import assemble as A
import snap_lower as SL

CLEAR = [0.0, 0.03, 0.06, 0.09]                              # mm per flank; dots beside the bore: 1, 2, 3, 4
PITCH, WIDTH, HIGH = 9.0, 8.0, 3.0                           # height = length of the bore of the crank


def play(c):
    """Turning play of a crank on the shaft, degrees each way, measured on the sections."""
    bore, shaft = SL.spline(c), SL.spline()
    f = lambda a: (shaft.rotate(a) - bore).area() > 1e-5
    lo, hi = 0.0, 9.0
    if f(0.01):
        return 0.0
    for _ in range(20):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if f(m) else (m, hi)
    return round(lo, 2)


if __name__ == "__main__":
    n = len(CLEAR)
    g = mf.Manifold.cube([PITCH * n, WIDTH + 3.0, HIGH]).translate([-PITCH / 2, -WIDTH / 2, 0])
    for i, c in enumerate(CLEAR):
        g -= SL.spline(c, 90).extrude(9).translate([PITCH * i, 0, -1])
        for k in range(i + 1):                               # dots, 0.6 deep
            g -= mf.Manifold.cylinder(2, 0.5, 0.5, 24).translate([PITCH * i + 1.5 * (k - i / 2), WIDTH / 2 + 1.2, HIGH - 0.6])
    m = g.to_mesh()
    V, T = np.asarray(m.vert_properties)[:, :3].astype(np.float32), np.asarray(m.tri_verts)
    d = A.OUT / "test-pieces"
    d.mkdir(exist_ok=True)
    A.write_stl(d / "spline-test-bar.stl", V, T, np.zeros(len(T), np.uint16))
    # does it carry torque? turn the crank by its play and a little more: the teeth must meet; a plain bore never does
    turn = {c: play(c) for c in CLEAR}
    meet = (SL.spline().rotate(turn[SL.SPLINE_CLEAR] + 1.0) - SL.spline(SL.SPLINE_CLEAR)).area()
    long, r = 2.85, SL.SPLINE_D / 2 - SL.SPLINE_DEPTH / 2    # engaged length of the crank; middle radius of the teeth
    F = 0.226 / (r / 1000)                                   # N at stall torque 2.3 kg cm
    o = dict(piece="spline-test-bar.stl", clearance_per_flank_mm={f"{i + 1} dots": c for i, c in enumerate(CLEAR)}, turning_play_deg_each_way=turn, used_in_the_cranks_mm=SL.SPLINE_CLEAR,
             known=dict(teeth=SL.SPLINE_TEETH, outside_diameter_mm=SL.SPLINE_D), ASSUMED=dict(depth_mm=SL.SPLINE_DEPTH, tip_width_mm=SL.SPLINE_TIP, root_width_mm=SL.SPLINE_ROOT),
             teeth_meet=dict(turn_beyond_play_deg=1.0, overlap_mm2=round(meet, 3), plain_bore_mm2=round((SL.spline().rotate(9.0) - mf.CrossSection.circle(2.0, 96)).area(), 3)),
             stall=dict(torque_kgcm=2.3, force_at_teeth_N=round(F), pressure_all_teeth_MPa=round(F / (SL.SPLINE_TEETH * SL.SPLINE_DEPTH * long), 1), pressure_if_5_teeth_carry_MPa=round(F / (5 * SL.SPLINE_DEPTH * long), 1),
                        shear_at_the_foot_of_the_resin_teeth_MPa=round(F / (SL.SPLINE_TEETH * (2 * np.pi * SL.SPLINE_D / 2 / SL.SPLINE_TEETH - SL.SPLINE_TIP) * long), 1)))
    (d / "spline-test.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print(json.dumps(o, indent=1), "bodies", len(g.decompose()), "volume", round(g.volume(), 1))

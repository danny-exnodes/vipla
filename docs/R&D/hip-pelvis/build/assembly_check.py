"""Straight-line assembly steps of the hip, each against every part already there. "$VIPLA_PY" assembly_check.py"""
from motion_check import *
import motion_check as mc
mc.setup(); P, TH = mc.P, mc.TH
G = {n: v[1] for n, v in P.items()}; X = np.array(U); up = L[:3, 2]; fr = L[:3, 1]; y = np.array([0, 1., 0]); z = np.array([0, 0, 1.])
def way(*seg, step=.5):
    """Offsets from the seat outwards along the given vectors, one after the other."""
    out = [np.zeros(3)]
    for v in seg:
        v = np.asarray(v, float); n = max(1, int(np.linalg.norm(v) / step)); s = out[-1]; out += [s + v * (i + 1) / n for i in range(n)]
    return out
RES = []
def reach(F, path):
    o = np.array(path); return box(F[:3] + o.min(0) - 1, F[3:] + o.max(0) + 1)
def step(name, mv, there, path, frame_=np.eye(4), turn=None, tol=.05, snap=0):
    """mv: dict of solids in seat; there: dict of neighbours; contact beyond what exists in the seat."""
    bad = {}; tol = max(tol, snap)
    F = tm(add(*mv.values())).bounds; F = np.r_[F[0], F[1]]; 
    there = {b: (q ^ reach(F, path)) for b, q in there.items()}; there = {b: q for b, q in there.items() if not q.is_empty()}
    for a, m in mv.items():
        for b, q in there.items():
            seat = (m ^ q).volume()
            for o in path:
                w = m.translate(tuple(o))
                if bbgap(w, q) > 0: continue
                v = (w ^ q).volume() - (seat if np.linalg.norm(o) < 1 else 0)
                if v > bad.get((a, b), (tol, 0))[0]: bad[(a, b)] = (round(v, 2), round(float(np.linalg.norm(o)), 1))
    RES.append(dict(step=name, moving=list(mv), neighbours=len(there), clear=not bad, snap_bump_mm3_allowed=snap, contact={f"{a} x {b}": v for (a, b), v in bad.items()})); print("OK  " if not bad else "HIT ", name, "| neighbours", len(there), bad)
pick = lambda *n: {k: G[k] for k in n}
if __name__ == "__main__":
    # A. pelvis
    H = pick("pelvis_frame"); H["R"] = None; H.pop("R")
    right = lambda *n: {"R_" + k: T(G[k], MIR) for k in n}
    step("waist servo with horn, down", pick("waist_servo", "waist_horn"), H, way(45 * z)); H.update(pick("waist_servo", "waist_horn"))
    step("waist key, from the front", pick("waist_key"), H, way(20 * y), snap=.6); H.update(pick("waist_key"))
    R4 = pick("roll_servo", "roll_horn", "roll_crank_pin", "roll_link"); step("roll servo with horn, pin and link, down", R4, H, way(45 * z)); H.update(R4)
    step("roll cover, from the front", pick("roll_cover"), H, way(30 * y)); H.update(pick("roll_cover"))
    H.update(right("roll_servo", "roll_horn", "roll_crank_pin", "roll_link", "roll_cover"))
    # B. yoke on the bench
    Y = pick("hip_yoke")
    for n in ("bearing_pitch_out", "spacer_pitch", "bearing_pitch_in"): step(n + ", from the inner end", pick(n), Y, way(-40 * X)); Y.update(pick(n))
    for n in ("bearing_roll_rear", "spacer_roll", "bearing_roll_front"): step(n + ", from the front", pick(n), Y, way(40 * y)); Y.update(pick(n))
    step("flange, from below", pick("hip_flange"), Y, way(-35 * up)); Y.update(pick("hip_flange"))
    for n in ("flange_pin_3", "flange_pin_2", "pitch_shaft"): step(n + ", from outside", pick(n), Y, way(45 * X)); Y.update(pick(n))
    S4 = pick("pitch_servo", "pitch_horn", "pitch_crank_pin", "pitch_link"); step("pitch servo with horn, pin and link, from the rear", S4, Y, way(-40 * fr)); Y.update(S4)
    step("pitch_arm_pin, from outside", pick("pitch_arm_pin"), Y, way(45 * X)); Y.update(pick("pitch_arm_pin"))
    step("pitch cover, from the inner end", pick("pitch_cover"), Y, way(-40 * X), snap=.6); Y.update(pick("pitch_cover"))
    # C. yoke into the pelvis
    step("yoke set, from below", Y, H, way(-60 * z)); W_ = {**H, **Y}
    step("roll shaft, from the front", pick("roll_shaft"), W_, way(45 * y)); W_.update(pick("roll_shaft"))
    step("roll key, from outside", pick("roll_key"), W_, way(np.array([-25., 0, 0])), snap=.6); W_.update(pick("roll_key"))
    a28 = ycyl(*r_pins(ACCESS)[1], 1.0, -18.4, -12.8); W28 = {**H, **{n: T(m, Mr(ACCESS)) for n, m in Y.items()}, "roll_shaft": G["roll_shaft"], "roll_link": r_link(ACCESS), "roll_crank_pin": r_crankpin(ACCESS)}; W28.pop("R_x", None)
    step("roll arm pin at 26 deg outward, from the rear", {"roll_arm_pin": a28}, W28, way(-20 * y)); W_.update(pick("roll_arm_pin"))
    # D. leg module on
    leg = {n: m for n, m in TH.items() if n not in ("hip_disc", "hip_lock")}
    step("leg: up, then 4.9 mm inward onto the pins", leg, W_, way(4.9 * X, -18 * up, 1.5 * X - 6 * up, -46 * up, step=1.0))
    V = {**W_, **leg}
    t90 = {"hip_lock": lock_ring(90) ^ T(lcyl(0, 0, 30, -5.4, 5), L)}; step("lock ring, from outside, turned 90 deg", t90, V, way(25 * X))
    bad = [(a, round((lock_ring(a) ^ T(lcyl(0, 0, 30, -5.4, 5), L) ^ m).volume(), 2), n) for a in range(0, 91, 10) for n, m in V.items() if (lock_ring(a) ^ T(lcyl(0, 0, 30, -5.4, 5), L) ^ m).volume() > .05]
    print("lock ring turning 0..90 (catch left out):", bad or "free"); RES.append(dict(step="lock ring quarter turn", clear=not bad, contact=bad)); V.update(pick("hip_lock"))
    q = [(a, round((lock_ring(a) ^ G["hip_disc"]).volume(), 2)) for a in (0, 15, 45, 90)]; print("hip disc seats only when locked, overlap mm3 at turn:", q); RES.append(dict(step="hip disc blocks an open lock", overlap_mm3=q))
    step("hip disc, from outside", pick("hip_disc"), V, way(25 * X), tol=.12); V.update(pick("hip_disc"))
    # E. service
    ho = lambda *n: {k: v for k, v in W_.items() if k not in n}
    step("SERVICE pitch servo: leg off, arm pin out", pick("pitch_arm_pin"), ho("pitch_arm_pin"), way(20 * X))
    c = pick("pitch_cover")
    for r in (15,):
        M = Mr(r); rest = {**H, **{n: T(m, M) for n, m in Y.items() if n not in ("pitch_cover", "pitch_arm_pin", *S4)}, "roll_link": r_link(r), "roll_crank_pin": r_crankpin(r)}
        step(f"SERVICE pitch cover out with the yoke at {r} deg", {n: T(m, M) for n, m in c.items()}, {**rest, **{n: T(m, M) for n, m in S4.items()}}, way(-40 * M[:3, :3] @ X), snap=.6)
        step(f"SERVICE pitch servo out to the rear with the yoke at {r} deg", {n: T(m, M) for n, m in S4.items()}, {**rest, "roll_shaft": G["roll_shaft"], "roll_arm_pin": T(G["roll_arm_pin"], M)}, way(-45 * M[:3, :3] @ fr))
    rest = {**{k: v for k, v in H.items() if k not in R4 and k != "roll_cover"}, **{n: T(m, Mr(ACCESS)) for n, m in Y.items()}, "roll_shaft": G["roll_shaft"]}
    step("SERVICE roll servo out upward, yoke in place, arm pin out", {"roll_servo": G["roll_servo"], "roll_horn": G["roll_horn"], "roll_link": G["roll_link"], "roll_crank_pin": G["roll_crank_pin"]}, rest, way(45 * z))
    json.dump(RES, open(OUT / "assembly.json", "w"), indent=1)

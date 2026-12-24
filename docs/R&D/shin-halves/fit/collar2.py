"""3b. Split collar sideways, foot turned toe down / rolled away, joint plane of the look study (x 1.5 at y 0, 6.0 at y -40).  -> collar2.json"""
from depth import *
JW = {1: mf.CrossSection([[(1.5 - 10 * 4.5 / 40, 10), (1.5 + 60 * 4.5 / 40, -60), (60, -60), (60, 10)]]).extrude(140).translate([0, 0, -130]), -1: mf.CrossSection([[(1.5 - 10 * 4.5 / 40, 10), (-60, 10), (-60, -60), (1.5 + 60 * 4.5 / 40, -60)]]).extrude(140).translate([0, 0, -130])}
MOVE = [n for n in LEG if body(n) in ("ankle_cross", "foot", "rod_ankle_upper", "rod_ankle_lower", "horn_ankle_upper", "horn_ankle_lower")]
def posed(q):
    T_ = sim.Mechanism(KIN).pose(**q)[0]; F = np.asarray(F_shin); o = {}
    for n in LEG:
        if n in ("shin_shell", "calf_strip", "ankle_core"): continue
        g = load(n)
        if n in MOVE: g = g.transform((I @ np.linalg.inv(T_["shin"]) @ T_[body(n)] @ F)[:3])
        b = g.bounding_box()
        if b[2] < -70: o[n] = g
    return o
def run(a):
    k, pit, rol = a; G = posed(dict(ankle_pitch=pit, ankle_roll=rol)); h = load("ankle_core") ^ JW[k]; R = []
    for az in (-15, 0, 15):
        for el in (0, 20, 40, 60):
            d = np.array([k * np.cos(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el))]); by = {}
            for s in np.r_[np.arange(.2, 10, .3), np.arange(10, 30, 1.)]:
                for n, g in G.items():
                    v = ov(h.translate((d * s).tolist()), g)
                    if v > .02: by[n] = max(by.get(n, 0), round(v, 2))
            R.append(dict(half="outer" if k > 0 else "inner", pitch=pit, roll=rol, az=az, el=el, blocked=by, sum=round(sum(by.values()), 2)))
    return R
if __name__ == "__main__":
    J = [(k, p, r) for k in (1, -1) for p in (-18., 0.) for r in (-9., 0., 9.)]
    with ProcessPoolExecutor(5) as ex: R = sum(ex.map(run, J), [])
    (HERE / "collar2.json").write_text(json.dumps(R, indent=0))
    for k in ("outer", "inner"):
        for r in sorted([r for r in R if r["half"] == k], key=lambda r: r["sum"])[:8]: print(r)

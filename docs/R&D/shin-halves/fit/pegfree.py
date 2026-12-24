"""Free depth along y for a boss (r) or a peg (r) at (x, z), from the skin to the nearest frame part, all poses."""
from scheme import *
from depth import LEG, body
FIX = [n for n in LEG if n not in ARMOUR and body(n) in ("shin", "servo_ankle_upper", "servo_ankle_lower", "knee_block")]
def run(a):
    name, d, zs, xs, rs = a
    m = np.load(SCR / "swept.npz"); W = mf.Manifold(mf.Mesh(m["v"].astype(np.float32), m["t"].astype(np.uint32)))
    room = box((min(xs) - 3, *((-48, min(zs) - 3) if d > 0 else (-14, min(zs) - 3))), (max(xs) + 3, *((-28, max(zs) + 3) if d > 0 else (8, max(zs) + 3))))
    O = [g for g in [load(n) ^ room for n in FIX] + [W ^ room] if g.volume() > 0]
    o = [name + "  (x: boss, peg)"]
    for z in zs:
        r = []
        for x in xs:
            p = skin_at(x, -45 if d > 0 else 5, z, 1); v = []
            for q in rs:
                for s in np.arange(1.2, 9, .2):
                    c = cyl(p, (0, d, 0), s, s + .2, q, n=20)
                    if any(ov(c, g) > 1e-4 for g in O): break
                v.append(round(float(s), 1))
            r.append((x, *v))
        o.append(f"{z} {r}")
    return "\n".join(o)
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    J = [("rear", 1, [-22, -24, -26, -28, -30, -32, -34], [1.5, 2.0, 2.6, 3.2, 8.4, 9, 9.6, 10.2], (2.0, 1.1)), ("crest", -1, [-43, -44, -45, -46, -47, -48], [-3, -2.4, -1.8, 4.8, 5.4, 6], (2.1, 1.2)),
         ("plate up", -1, [-56, -59, -62], [-3, -2.4, -1.6, 4.4, 4.8, 5.4], (2.1, 1.2)), ("plate low", -1, [-88, -90, -92], [-3, -2.4, -1.6, 4.0, 4.4, 4.8, 5.4], (2.1, 1.2))]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(run, J): print(r, flush=True)

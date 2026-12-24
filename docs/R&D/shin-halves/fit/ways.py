"""1. Way of each half onto the finished leg.  -> ways.json
Stand-in halves = present shin_shell.stl (with and without its two inner eyes) cut at theta FRONT / REAR. Way out in 0.2 mm steps to 12 mm, 1 mm steps to 45 mm."""
from common import *
from concurrent.futures import ProcessPoolExecutor
LEG = [n for n, p in MAN.items() if p["module"] == "leg"]
SH = ["shin_shell"]
SETS = {"frame+knee+foot, no cups, no collar": [n for n in LEG if n not in ARMOUR],
        "same + cups": [n for n in LEG if n not in ("shin_shell", "calf_strip", "ankle_core")],
        "same + collar": [n for n in LEG if n not in ("shin_shell", "calf_strip", "cup_liner_out", "cup_liner_inn", "cup_plug_out", "cup_plug_in")],
        "same + cups + collar": [n for n in LEG if n not in ("shin_shell", "calf_strip")]}
EYES = {"out": (19.2, -18.0, -31.2), "in": (-14.35, -20.9, -30.0)}
G = H = None


def init():
    global G, H
    G = {n: load(n) for n in LEG}
    s = G["shin_shell"]
    out, inn = wedge(REAR, FRONT), wedge(FRONT, 360 + REAR)
    from zone_shin import radius
    # skin 1.75 deep removed from the inside -> no eyes
    th = np.radians(np.arange(0, 360, 5)); Z_ = np.arange(-40, -21.9, 2.0)
    r = np.array([[radius(np.degrees(t), z) - 1.8 for t in th] for z in Z_])
    V = np.r_[np.c_[(AX[0] + r * np.cos(th)).ravel(), (AX[1] + r * np.sin(th)).ravel(), np.repeat(Z_, len(th))], [[*AX, Z_[0]], [*AX, Z_[-1]]]]
    n, m = len(th), len(Z_); F = []
    for i in range(m - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            F += [[a, b, b + n], [a, b + n, a + n]]
    for j in range(n):
        F += [[m * n, (j + 1) % n, j], [m * n + 1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n]]
    core = mf.Manifold(mf.Mesh(V.astype(np.float32), np.array(F, np.uint32)))
    e = {k: core ^ box(np.array(p) - [4.5, 6, 6], np.array(p) + [4.5, 6, 6]) for k, p in EYES.items()}
    s0 = s - e["out"] - e["in"]
    H = {("outer", 1): s ^ out, ("inner", 1): s ^ inn, ("outer", 0): s0 ^ out, ("inner", 0): s0 ^ inn}


def run(a):
    side, eyes, setn, az, el, tilt = a
    k = 1 if side == "outer" else -1
    d = np.array([k * np.cos(np.radians(el)) * np.cos(np.radians(az)), np.cos(np.radians(el)) * np.sin(np.radians(az)), np.sin(np.radians(el))])
    g = H[side, eyes]
    names = SETS[setn]
    rest = {n: ov(g, G[n]) for n in names}
    by, tot = {}, 0
    for s in np.r_[np.arange(0.2, 12, 0.2), np.arange(12, 45, 1.0)]:
        M = T(d * s)
        if tilt:
            M = M @ rot((AX[0] + k * 14, AX[1], -20), (0, 1, 0), k * tilt * min(s / 8, 1))
        q = g.transform(M[:3])
        for n in names:
            v = ov(q, G[n]) - rest[n]
            if v > 0.02:
                o = by.setdefault(n, [0, round(float(s), 1), 0]); o[0] = max(o[0], round(v, 2)); o[2] = round(float(s), 1)
    return dict(side=side, eyes=bool(eyes), against=setn, azimuth=az, elevation=el, tilt=tilt, blocked_by={n: dict(mm3=v[0], first_mm=v[1], last_mm=v[2]) for n, v in sorted(by.items(), key=lambda q: -q[1][0])})


if __name__ == "__main__":
    J = [(s, e, q, 0, 0, 0) for s in ("outer", "inner") for e in (1, 0) for q in SETS]
    J += [(s, 0, q, az, el, t) for s in ("outer", "inner") for q in list(SETS)[:1] + list(SETS)[3:] for az in (-30, -15, 0, 15, 30) for el in (-15, 0, 15) for t in (0,) if az or el]
    J += [(s, 0, list(SETS)[3], 0, 0, t) for s in ("outer", "inner") for t in (-6, 6)]
    with ProcessPoolExecutor(5, initializer=init) as ex:
        R = list(ex.map(run, J))
    (HERE / "ways.json").write_text(json.dumps(R, indent=1))
    for r in R:
        if r["azimuth"] == 0 == r["elevation"] or not r["blocked_by"]:
            print(r["side"], "eyes" if r["eyes"] else "no eyes", r["against"], r["azimuth"], r["elevation"], r["tilt"], {n: tuple(v.values()) for n, v in list(r["blocked_by"].items())[:7]})

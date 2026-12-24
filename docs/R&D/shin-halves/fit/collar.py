"""3. Split collar: does each half go on sideways after the whole leg is assembled (also the ankle turned)?  -> collar.json"""
from common import *
LEG = [n for n, p in MAN.items() if p["module"] == "leg"]
G = {n: load(n) for n in LEG if n not in ("shin_shell", "calf_strip", "ankle_core")}
c = load("ankle_core"); R = []
for side, k, w in (("outer", 1, wedge(REAR, FRONT)), ("inner", -1, wedge(FRONT, 360 + REAR))):
    h = c ^ w; print(side, "bodies", [round(q.volume(), 1) for q in h.decompose()][:5])
    for az in (-20, -10, 0, 10, 20):
        for el in (-15, 0, 15):
            d = np.array([k * np.cos(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(el))]); by = {}
            for s in np.r_[np.arange(.2, 10, .2), np.arange(10, 30, 1.)]:
                q = h.translate((d * s).tolist())
                for n, g in G.items():
                    v = ov(q, g)
                    if v > .02: o = by.setdefault(n, [0, round(float(s), 1), 0]); o[0] = max(o[0], round(v, 2)); o[2] = round(float(s), 1)
            R.append(dict(side=side, az=az, el=el, blocked=by)); print(side, az, el, by)
(HERE / "collar.json").write_text(json.dumps(R))

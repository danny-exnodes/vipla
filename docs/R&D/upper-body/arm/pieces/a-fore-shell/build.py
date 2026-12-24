"""Forearm armour: two white halves, front plate, gold strip, carbon insert. "$VIPLA_PY" build.py -> STL files and piece.json. The cuff of a-fore-blade goes on before the strip (rule in that piece)."""
from fore import *

FINISHED = "--finished" in sys.argv
bc = {q.name: q.shape for q in A.blade_cuff(b)}; FREE = vmin(bc["cuff"] - GAP, bc["blade"] - .5)                       # > 0: room not needed by cuff and blade
_p, _n = A.bolt_place(b); BOLT = IL[:3] @ [*_p, 1]                          # foot of the bolt of the cuff, in L


ELBOW = A.C["joints"]["elbow"]
def elbow_corner(M, gap=.34):
    """taken from the lower corner of the elbow cradle, so that the outer half keeps its outline (0.7 mm thick there)"""
    s = grown((skin("forearm_shell_outer") - M["skin_thin"]) ^ box((8, -20, 68), (26, -8, 80)), gap); c = frame("a_arm_lower"); o = np.array(ELBOW["point"])
    return add(*[s.transform(kit._turn(ELBOW["axis"], float(a), o)[:3]) ^ c for a in range(-90, 71)]) ^ box((10, -20, 60), (26, -11, 90))


def swing(corner, gap=.42, step=1):
    """room the elbow side needs while the elbow turns -90..70, seen from the forearm"""
    j = ELBOW; o = np.array(j["point"]); m = add(frame("a_arm_lower") - corner, *[frame(n) for n in ("a_elbow_servo", "a_elbow_key")]); m = grown(m, gap); near = box((-16, -20, 55), (32, 20, 90)); r = []
    for a in np.arange(-70, 90.1, step): r.append(m.transform(kit._turn(j["axis"], float(a), o)[:3]) ^ near)
    return add(*r)


def hand_room(gap=.35):
    """the turning neck of the hand and the wrist post"""
    return add(put(W._cyl(6.9 + gap, -12, 3.75 + gap)), put(W._cyl(8.6 + gap, 36.5, 40.3)))


def surfaces():
    e = lambda d: EDGE + clip((d - 3) / 1.0, 0, 1) * (T - EDGE)              # shell thickness at distance d from an edge that lies on a ledge
    far = -FREE; join = LEDGE[0] - .4
    host = lambda d: vmin(slab(*LEDGE), vmax(slab(join, LEDGE[1]), d))      # ledge grows out of its own part where d < 0
    return mesh(
        core=S + T, core_outer=vmax(S + e(-(FOLD + GAP / 2)), 1.0 - FREE), core_strip=vmax(S + e(-STRIP), 1.5 - bc["blade"]), core_front=S + .85, half=S + .5, pry=S + .6,
        ledge_fold=vmax(host(GAP / 2 + .1 - FOLD), -(FOLD + GAP / 2 + 2.5), FOLD - GAP / 2 - 1.5, WHITE + .8, H + 26.5 + 1.2, -77 - H),
        ledge_rear=vmax(host(GAP + .1 - STRIP), -(STRIP + 2.5), STRIP - GAP - 1.5, ANG - 14, -40 - ANG, H + 19.5, -69.5 - H, far, 3.5 - WINDOW),
        ledge_front=vmax(host(GAP + .1 - STRIP), -(STRIP + 2.5), STRIP - GAP - 1.5, 20 - ANG, ANG - 78, H + 19.5, -53 - H, 1.5 - WINDOW),
        rim=vmax(slab(.6, 2.85), GAP - WINDOW, WINDOW - 1.35, STRIP + .1, far), ledge_window=vmax(slab(2.0, 2.85), WINDOW - 1.35, -(WINDOW + 2.4), far, STRIP + .1),
        vent_floor=S + 1.9, vent_root=S + 1.25, skin_thin=S + .7, window_floor=S + 2.0, trim=vmax(-(S + T + .08), vmin(STRIP, FRONT, WHITE) - .35, H + 5))


def notch(M, ang, h, wide=2., deep=1.1):
    """2 mm wide pocket on the inner side of an edge: room for a blade to pry; 0.6 mm of skin stays"""
    r = float(np.interp(h, ZF, rho)); q = CF + np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))]) * r; p = IL[:3] @ [*(FE @ [*q, h, 1])[:3], 1]
    return M["pry"] ^ put(W._cyl(wide / 2, -6, 6, None, 32), L @ axes(p, IL[:3, :3] @ FE[:3, :3] @ [math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0]))


def build():
    M = surfaces(); core, h = M["core"], M["half"]; fr = frame("a_forearm"); rest = [frame(n) for n in ("a_elbow_flange", "a_elbow_cheek", "a_elbow_disc", "a_wrist_servo", "a_wrist_key")]
    cheek = box((19.3, -12, 52), (40, 12, 66)); out = lambda m, d: add(*[(m ^ cheek).translate(tuple(L[:3, :3] @ d * t)) for t in np.arange(0, 6.1, .4)])
    trim = add(M["trim"], grown(add(out(M["ledge_rear"], np.array([0, -1., 0])), out(M["ledge_front"], np.array([0, 1., 0]))), .15) ^ cheek)      # recess for the ledges and their way out
    keep = grown(add(fr - trim, *rest), .12); corner = elbow_corner(M); sw = add(swing(corner, .32), hand_room())
    def P(p, k, to, **kw):                                                   # boss ends at coordinate 'to' inside the frame
        i = int(np.argmax(np.abs(k))); f = np.array(p, float)
        if "face" in kw: f[i] = kw.pop("face")
        else: f = seat(p, k, kw.get("t", T), kw.get("r", 2.3) + .1)
        return dict(p=p, k=k, face=f, reach=abs(to - f[i]), **kw)
    # name -> (shell with ledges, pegs, way out); the order is the order of building
    plan = {
        "a_fore_inner": (add(skin("forearm_shell_inner") - core, M["ledge_fold"]) - notch(M, 147, -40),
                         [P((-9, 1.2, 61), (1, 0, 0), -7.2, length=3.5, x=(0, 1, 0)), P((-9, -2.4, 49.5), (1, 0, 0), -7.2, length=3.5, x=(0, 1, 0)), P((-9, -.5, 6.6), (1, 0, 0), -7., length=1.8, plain=True, r=2.05)], (-1, 0, 0)),
        "a_fore_outer": (add(skin("forearm_shell_outer") - M["core_outer"], M["ledge_rear"] - box((19, -5.4, 56.8), (30, 2, 63)) - box((14, -14, 42.3), (30, 2, 51.5))) - notch(M, 285, -79.5) - post_room(),
                         [P((11.5, -12, 41), (0, 1, 0), -7.2, r=2.1), P((20.3, -11, 60.5), (0, 1, 0), -6.5, t=EDGE, r=1.7), P((7.5, -8, 6.6), (0, 1, 0), -5, length=1.8, plain=True, r=2.05, face=-6.1)], (0, -1, 0)),
        "a_fore_front": (add(skin("forearm_shell_front") - M["core_front"], M["ledge_front"]) - notch(M, 92, -36),
                         [P((16.8, 12.5, 55), (0, -1, 0), 6.6), P((10.8, 12, 40.8), (0, -1, 0), 7.5), P((18.2, 10, 47), (0, -1, 0), 6.5, length=2.5, plain=True, r=1.9)], (0, 1, 0)),
        "a_fore_strip": (add(skin("forearm_strip") - M["core_strip"], M["rim"], M["ledge_window"]) - notch(M, 87, -66) - box((5, -8, 2), (10.4, -4.4, 6.2)),
                         [P((23, -2, 59.5), (-1, 0, 0), 21., t=EDGE), P((21, -1.5, 51.3), (-1, 0, 0), 18.6, t=EDGE), P((12, 4.1, 6.6), (-1, 0, 0), 7., length=3.5, t=EDGE, r=2.05)], (1, 0, 0))}
    pegs = {n: [peg(n, h, **k) for k in q] for n, (_, q, _) in plan.items()}; boss = add(*[k["boss"] for q in pegs.values() for k in q]); hole = add(*[k["hole"] for q in pegs.values() for k in q])
    block = grown(add(boss, post() ^ core, foot() ^ core), .12); o, snaps, names = {}, {}, list(plan)
    for i, n in enumerate(names):
        later = [k["peg"] for m in names[i + 1:] for k in pegs[m]]; m = plan[n][0] - keep - sw - block
        q = add(*[k["peg"] for k in pegs[n]])
        if later: m -= add(grown(add(*later), .15), *[grown(plan[k][0], .1) for k in names[i + 1:]]); q -= grown(add(*[plan[k][0] for k in names[i + 1:]]), .12)
        o[n] = (largest(add(m, q)), plan[n][2]); snaps[n] = [k["snap"] for k in pegs[n] if "snap" in k]
    # insert in the window of the strip: its two pegs click into the strip
    q = [peg("a_fore_vent", M["vent_root"], p, (-1, 0, 0), length=3.5, face=seat(p, (-1, 0, 0), 1.9, 1.6)) for p in ((17.5, -2.0, 36.5), (14.5, -1.5, 19.0))]
    tube = add(*[cyl(k["face"], (-1, 0, 0), 2.2, -3, 3.8) ^ M["window_floor"] for k in q])
    s, way = o["a_fore_strip"]; o["a_fore_strip"] = (largest(add(s, tube) - add(*[k["hole"] for k in q])), way)
    o["a_fore_vent"] = (largest(add(skin("forearm_vent") - M["vent_floor"] - notch(M, 4, -53), *[k["peg"] for k in q])), way); snaps["a_fore_vent"] = [k["snap"] for k in q]
    through = add(*[cyl(k["face"], (1, 0, 0), 1.05, 0, 4.5) for k in pegs["a_fore_inner"][:2]])      # no skin of 0.3 mm left in front of the servo
    end, side = pegs["a_fore_strip"][2]["face"], pegs["a_fore_outer"][1]["face"]
    boss = add(boss, cyl(end, (-1, 0, 0), 1.88, 1.5, 4.3)); lip = box((side[0], side[1] - .5, side[2] - 1.1), (side[0] + 1.8, side[1] + 1.5, side[2] + 1.1))      # 0.7 mm round the hole in the end of the bar; no lip of 0.1 mm between hole and shell
    return o, boss, add(trim, hole, through, lip), corner, snaps


INFO = {"a_fore_inner": ("white", "forearm_shell", "inner half of the forearm shell; two split pegs and a locating peg"), "a_fore_outer": ("white", "forearm_shell", "outer half of the forearm shell; two split pegs and a locating peg"),
        "a_fore_front": ("white", "forearm_shell", "front plate; two split pegs and a locating peg"), "a_fore_strip": ("gold", "forearm_strip", "strip over the front joints; three split pegs"), "a_fore_vent": ("carbon", "forearm_vent", "insert in the window of the strip; two split pegs into the strip")}
if __name__ == "__main__":
    o, a, c, corner, snaps = build(); parts, steps = [], []
    for n, (m, way) in o.items():
        save(m, HERE / f"{n}.stl"); col, ref, what = INFO[n]; parts.append(dict(name=n, body="forearm", kind="shell", colour=col, what=f"resin; {what}", ref=ref))
        s = dict(step=what.split(";")[0], parts=[n], way_out_world=direction(way), snap=snaps[n]); steps.append(s)
        print(n, "volume", round(m.volume()), "bodies", len(m.decompose()))
    save(a, HERE / "frame_add.stl"); save(c, HERE / "frame_cut.stl"); save(corner, HERE / "elbow_corner.stl"); print("frame add", round((a - frame("a_forearm")).volume()), "cut", round((c ^ frame("a_forearm")).volume()), "elbow corner", round(corner.volume(), 1))
    (HERE / "piece.json").write_text(json.dumps(dict(finished=FINISHED, parts=parts, frame_edits=[dict(part="a_forearm", add=["frame_add.stl"], subtract=["frame_cut.stl"]), dict(part="a_arm_lower", subtract=["elbow_corner.stl"])], steps=steps), indent=1), encoding="utf-8")
    (HERE / "pegs.json").write_text(json.dumps(PEGS, indent=1), encoding="utf-8")

"""Mouth barrel with gold tip: pulled off by hand, 5 mm down, then forward. With it on, the head nods less deep: pose-rule.json.   "$VIPLA_PY" build.py [--rule <torso folder>]"""
import importlib.util, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "h-face-visor"))
from facekit import *
HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("jaw_build", HERE.parent / "h-face-jaw/build.py"); JB = importlib.util.module_from_spec(_s); _s.loader.exec_module(JB)
AX, O = L.unit([0, .974, -.228]), np.array([-6.8, 39.5, 400.3])                    # axis of the barrel, as in the skins
END = O + AX * 10.65                                                               # seam between barrel and tip


def barrel():
    """Solid turned part with its arm; split peg into the lip, stub into the chin plate; six-sided hole for the tip."""
    s = skin("h_mouth_barrel"); p = Pegs("h_mouth_barrel"); q = Pegs("h_mouth_barrel"); (a, la), (b, lb) = JB.MP; p.split(a, (0, 0, -1), 2., la); q.plain(b, (0, 0, -1), 2., lb)
    root = add(*[rod(x, (0, 0, 1), 1.0, -1.5, 0) for x in (a, b)]); t = Pegs("h_mouth_barrel_tip"); t.split(END - AX * .1, AX, 2.6, 4.4, hexagon=True)
    near = add(*[L.load(HERE.parent / f"h-face-jaw/{n}.stl") for n in ("h_jaw_lip", "h_chin_plate")])
    return biggest(add(s, root) - rod(a, (0, 0, 1), 1.4, 0, 4) - t.hole[0] - room(near, (0, 0, -1), .1)) + add(*p.plug, *q.plug), p


def tip():
    s = skin("h_mouth_barrel_tip"); t = Pegs("h_mouth_barrel_tip"); t.split(END - AX * .1, AX, 2.6, 4.4, hexagon=True)
    return s + rod(END, AX, 1.5, -.05, .8) + t.plug[0], t


def rule(parts):
    """Lowest nod per yaw at which barrel and tip stay 0.3 mm off the real chest (torso folder made by assemble.py: --rule <folder>) and off the neck; steps of 1 degree."""
    m = add(*parts).simplify(.02).minkowski_sum(mf.Manifold.sphere(.34, 8)); near = box((-60, -20, 370), (60, 60, 425)); T = {}; torso = pathlib.Path(sys.argv[sys.argv.index("--rule") + 1])
    for f in [*(torso / "stl").glob("*.stl"), HERE.parent / "h-face-neck/h_neck_front.stl", FRAME / "h_neck_post.stl"]:
        o = L.load(f); o = (add(o, L.mirror(o)) if f.stem.startswith("t_") else o) ^ near
        if o.volume() > 1: T[f.stem] = o
    at, low, by = list(range(-60, 61, 15)), [], {}
    for y in range(-60, 61, 5):
        a = 0
        while a > least(y) and not (hit := [n for n, o in T.items() if ((nod(m, a - 1) if n.startswith("h_neck") else yaw(nod(m, a - 1), y)) ^ o).volume() > .0005]): a -= 1
        while (hit0 := [n for n, o in T.items() if ((nod(m, a) if n.startswith("h_neck") else yaw(nod(m, a), y)) ^ o).volume() > .0005]) and a < 20: a += 1
        by[y] = a; print("   yaw", y, "lowest nod", a, "stopped by", hit0 or hit if a > least(y) else "contract")
    for y in at: low.append(max(by[v] for v in (y - 5, y, y + 5) if v in by))
    return dict(joint="neck_pitch", against="neck_yaw", at=at, least=low)


if __name__ == "__main__":
    b, p = barrel(); t, q = tip(); b, t = save(HERE, "h_mouth_barrel", b), save(HERE, "h_mouth_barrel_tip", t)
    parts = [dict(name="h_mouth_barrel", body="head", kind="shell", colour="white", what="resin; split peg into h_jaw_lip, stub into h_chin_plate; pulls off by hand", ref="mouth_barrel"), dict(name="h_mouth_barrel_tip", body="head", kind="shell", colour="gold", what="resin; six-sided split peg into h_mouth_barrel", ref="mouth_barrel_tip")]
    T = lambda y, z: [[1, 0, 0, 0], [0, 1, 0, round(float(y), 3)], [0, 0, 1, round(float(z), 3)], [0, 0, 0, 1]]
    path = [T(0, -z) for z in (*np.arange(0, 2, .1), *np.arange(2, 5.1, .5))] + [T(y, -5) for y in range(1, 71)]      # pegs out downwards, then forward over the chest
    after = ["h_neck_disc", "h_jaw", "h_jaw_cap_r"]
    steps = [dict(step="gold tip into the barrel, on the bench", parts=["h_mouth_barrel_tip"], way_out_world=AX.round(4).tolist(), against=["h_mouth_barrel"], after=after, snap=q.snap(HERE, ["h_mouth_barrel"])), dict(step="mouth barrel under the chin, by hand, last", parts=["h_mouth_barrel", "h_mouth_barrel_tip"], path=path, after=after, snap=p.snap(HERE, ["h_jaw_lip"]))]
    piece(HERE, "--finished" in sys.argv, parts, steps)
    near = {n: L.load(HERE.parent / f"h-face-jaw/{n}.stl") for n in ("h_jaw_lip", "h_chin_plate")}; print("   rest:", {n: round((b ^ m).volume(), 3) for n, m in near.items()}, "tip", round((b ^ t).volume(), 3))
    for n, m in (("h_mouth_barrel", b), ("h_mouth_barrel_tip", t)): outer_kept(m, skin(n), n); walls(m, n)
    if "--rule" in sys.argv: r = rule([b, t]); (HERE / "pose-rule.json").write_text(json.dumps(dict(least_angle=[r]), indent=1), encoding="utf-8"); print(json.dumps(r))

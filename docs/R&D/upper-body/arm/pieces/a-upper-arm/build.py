"""Shell of the upper arm, LEFT arm, body arm_lower (turns with the twist ring): two white halves, gold plate, cylinder. Run: "$VIPLA_PY" build.py [new]"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad"))
from tk import *
LO, HI = [-108, -50, 295], [-44, 16, 362]; GL, GH = LO, HI       # box of the skin builder: same grid, same outer surface
FU, CU, ZU, GAP = SK.FU, SK.CU, SK.ZU, SK.GAP; D2 = math.pi / 180


def world(a, r, h, c=(0., 0.)): return SK.pt(FU, [[c[0] + r * math.cos(a * D2), c[1] + r * math.sin(a * D2), h]])[0]
def way(a): return FU[:3, 0] * math.cos(a * D2) + FU[:3, 1] * math.sin(a * D2)
def P(w, y, h): return SK.pt(FU, [[w, y, h]])[0]


def trim():
    """Corner of the elbow cradle that stood out through the gold plate: cut back to 1.6 mm under the surface."""
    q = skins(); h = kit.local(FU)[2]; return solid(vmax(-(q["S"] + 1.6), q["G"] - 1.2, -28 - h, h + 17), LO, HI)


def swept(new):
    """Room of what moves against the shell: the upper arm in the twist ring (-45 to 45) and the forearm frame at the elbow (-90 to 70)."""
    if new or not (TMP / "V.npy").exists():
        F = frame(body("upper_arm") + body("forearm")); cut = L.load(pathlib.Path(__file__).resolve().parents[1] / "a-upper-pad/cheek_chamfer.stl")
        up = (add([F[n] for n in body("upper_arm")]) - cut).trim_by_plane((0, 0, -1), -368).simplify(.03); fo = add([F[n] for n in body("forearm")]).trim_by_plane((0, 0, 1), 278).simplify(.03)
        sk = add([L.load(p, .02) for p in sorted((UB / "skins/arm/stl").glob("*.stl")) if p.stem.startswith("forearm") or p.stem in ("blade", "cuff")])      # skins of the forearm near both ends of the way
        np.save(TMP / "V.npy", sdf(turned(up, "arm_twist", np.arange(-45, 45.1, 1.5)) + turned(fo, "elbow", np.arange(-90, 70.1, 2)) + turned(sk, "elbow", (-90, -88, -86, 64, 66, 68, 70)), GL, GH))
        np.save(TMP / "K.npy", sdf(add(list(frame(body("arm_lower")).values())) - trim(), GL, GH))
    return np.load(TMP / "V.npy"), np.load(TMP / "K.npy")


def skins():
    """Outer surfaces and borders, the same expressions as upper_arm() of skins/arm/build.py"""
    b = SK.bases(); S = SK.limb(b["RU"], FU, CU, ZU); rho = np.full(len(ZU), 19.5); f, g = SK.limb_poly(SK.UF, rho, ZU, 187, 1.2), SK.limb_poly(SK.UR, rho, ZU, 20, 1.2)
    W, G = SK.on_limb(f, FU, CU, rho, ZU, 187), SK.on_limb(g, FU, CU, rho, ZU, 20); cut = SK.fold(SK.FOLDU, FU, CU, rho, ZU, 185)
    p, q, e = SK.on_surface(FU, CU, b["RU"], ZU, 38, -5.6, 0.0), SK.on_surface(FU, CU, b["RU"], ZU, 31, -20, 0.1), SK.on_surface(FU, CU, b["RU"], ZU, 23.5, -31, 0.7)
    c, h, r = SK.bar(p, q, 3.55, 0.6); l = float(np.linalg.norm(q - p)); rib = abs((h - 0.6) % 1.4 - 0.7) - 0.22; c = smax(c, -vmax(rib, 3.25 - r, h - 10.2, 1.2 - h), 0.08)
    col, _, _ = SK.bar(q - (q - p) / l * 3.0, q + (q - p) / l * 0.2, 3.85, 0.4); rod_, _, rr = SK.bar(q, e, 1.4, 0.3)
    return dict(S=S, W=W, G=G, cut=cut, cyl=vmin(c, col, rod_), bar=(p, q, e), rcyl=r)


def shells(new=False):
    v, k = swept(new); V, Vs, K = field(v, GL), field(nd.gaussian_filter(v, 2.0), GL), field(k, GL); q = skins(); S, W, G, cut = q["S"], q["W"], q["G"], q["cut"]
    slot = vmax(.42 - Vs, .36 - V); s = 1 / (1 - .6 / 18); slot = vmax(slot, kit.put(slot, FU @ np.diag([s, s, 1, 1]) @ np.linalg.inv(FU)))      # second copy: blunt edges instead of knife edges
    free = lambda e: smax(e, slot, .3); fr = .32 - K
    white = smax(smax(S - .3, W, .82), GAP - G, .3); near = lambda e: kit.clip((e + 3.2) * 2, 0, 1) * -.15 + 1.1      # 0.95 mm at a border that lies on a ledge
    front = smax(white, GAP / 2 - cut, .35); rear = smax(white, cut + GAP / 2, .35); gold = smax(S + .1, G, .82)
    wf = vmax(front, -(S - .3 + 1.1)); wr = vmax(rear, -(S - .3 + near(cut))); wg = vmax(gold, -(S + .1 + near(G)))
    l1 = vmax(S + .77, -(S + 1.62), W + .6, cut * -1 - 2.5, cut - 1.4, 3.2 - G)          # ledge of the front half under the rear half
    _, y_, h_ = kit.local(FU); l2 = vmax(vmin(S + 1.17, vmax(S - .1, .45 + GAP - G)), -(S + 2.02), G * -1 - 2.5, G - 1.9, h_ + 4.2, -25 - h_, 5 - y_)   # ledge of the front half under the gold plate
    e = dict(front=free(vmin(wf, l1, l2)), rear=free(wr), gold=free(wg)); inner = dict(front=S - .3, rear=S - .3, gold=S + .1); lim = dict(front=W + .3, rear=W + .3, gold=G + .3); posts = {}
    for n, (a, p, ln, rp) in PEGS.items():                                      # posts from the contact face to the shell
        k = n.split("_")[0]
        if k == "cyl": continue
        u, c = way(a), P(*p); V_ = [X - float(c[0]), Y - float(c[1]), Z - float(c[2])]; t = sum(V_[i] * float(u[i]) for i in range(3)); rr = kit.sqrt(sum((V_[i] - t * float(u[i])) ** 2 for i in range(3)))
        posts.setdefault(k, []).append(vmax(vmin(vmax(rr - rp, .05 - K), vmax(rr - 1.2, t - 2.5)), .03 - t, t - 14, inner[k] + .5, lim[k], slot))      # thin neck where the frame reaches above the contact face
    g_boss = None; u = way(CYL)
    for n, (a, p, ln, rp) in PEGS.items():                                      # bosses under the gold plate for the cylinder
        if n[:3] == "cyl":
            c = P(*p); V_ = [X - float(c[0]), Y - float(c[1]), Z - float(c[2])]; t = sum(V_[i] * float(u[i]) for i in range(3)); rr = kit.sqrt(sum((V_[i] - t * float(u[i])) ** 2 for i in range(3)))
            q_ = vmax(rr - rp, -(t + ln + .1), S + .6); g_boss = q_ if g_boss is None else vmin(g_boss, q_)
    for n in ("gold_top", "gold_low"):                                          # these bosses stay out of the room of the pegs of the plate itself
        a, p, _, _ = PEGS[n]; u, c = way(a), P(*p); V_ = [X - float(c[0]), Y - float(c[1]), Z - float(c[2])]; t = sum(V_[i] * float(u[i]) for i in range(3)); g_boss = vmax(g_boss, -vmax(kit.sqrt(sum((V_[i] - t * float(u[i])) ** 2 for i in range(3))) - 2.25, t - .3))
    e["gold"] = vmin(e["gold"], g_boss)
    e["cyl"] = vmax(q["cyl"], -(S + .1)); return {n: vmin(vmax(x, fr if n != "cyl" else slot), *posts.get(n, [])) for n, x in e.items()}, q


# name -> angle of the way out, contact point (w outward, y front, h along the twist axis), peg length, post or boss radius. Pegs d 2.0
CYL = 34
PEGS = {"front_top": (150, None, 4.0, 1.7), "front_low": (150, None, 4.0, 1.7), "front_in": (150, None, 4.0, 1.7),
        "rear_low": (275, None, 4.0, 1.7), "rear_top": (275, None, 4.0, 1.7), "gold_low": (20, None, 4.0, 1.7), "gold_top": (20, None, 4.0, 1.7),
        "cyl_top": (CYL, None, 3.3, 1.85), "cyl_low": (CYL, None, 3.3, 1.85)}
START = {"front_top": ((-7.3, 4.2, -9.0), 4.4), "front_low": ((-2.5, 9.0, -26.0), 4.4), "front_in": ((-7.6, -6.0, -17.0), 4.4),
         "rear_low": ((12.0, -6.0, -22.3), 8.2), "rear_top": ((8.0, -3.2, -10.0), 11.0), "gold_low": ((9.9, -2.4, -22.3), 4.4), "gold_top": ((8.3, 1.2, -8.0), 4.4)}      # deep end of the hole, distance to the contact face
for _n, (_p, _t) in START.items(): _a = PEGS[_n][0] * D2; PEGS[_n] = (PEGS[_n][0], (_p[0] + _t * math.cos(_a), _p[1] + _t * math.sin(_a), _p[2]), *PEGS[_n][2:])


def cylinder_places(q):
    """The two pegs of the cylinder stand under its axis, contact at the outer surface of the gold plate."""
    p0, p1, _ = q["bar"]; u = way(CYL)
    for n, s in (("cyl_top", .22), ("cyl_low", .6)):
        o = p0 + s * (p1 - p0); t = np.arange(-6, 4, .02); d = kit.ev(q["S"] + .1, o + t[:, None] * u); c = o + t[np.where(d > 0)[0][0]] * u; v = np.linalg.inv(FU) @ [*c, 1]; PEGS[n] = (CYL, tuple(v[:3]), *PEGS[n][2:])


def notch(m, a, top):
    """Half-round notch 2 mm wide for a blade: in the rim of the part at the angle a (top or lowest end), a None = middle of its rear edge."""
    v = np.asarray(m.to_mesh().vert_properties)[:, :3]; q = np.c_[v, np.ones(len(v))] @ np.linalg.inv(FU).T; an = np.degrees(np.arctan2(q[:, 1], q[:, 0]))
    if a is None: k = np.abs(q[:, 2] + 13) < .4; i = np.where(k)[0][an[k].argmin()]; r = way(an[i])
    else: k = (np.abs((an - a + 180) % 360 - 180) < 2.5) & (np.hypot(q[:, 0], q[:, 1]) > 12); i = np.where(k)[0][(q[k, 2] * (1 if top else -1)).argmax()]; r = way(a)
    return rod(v[i] - 3 * r, v[i] + 3 * r, 1.0)


EDGE_LOW = [(94, -29.6), (102, -30.2), (110, -31.0), (120, -31.8), (130, -32.2), (142, -32.5), (152, -33.4)]      # (angle, height): lower edge of the front half on the inner side
def tooth():
    """What hangs below EDGE_LOW: the room of the elbow had left a tab 1.5 mm wide there."""
    at = lambda a, r, h: (r * math.cos(a * D2), r * math.sin(a * D2), h)
    return L.put(add([mf.Manifold.hull_points(np.array([at(a, r, z) for a, h in (p, q) for r in (7, 28) for z in (h, -48)], np.float32)) for p, q in zip(EDGE_LOW, EDGE_LOW[1:])]), FU)


def build(new=False):
    cylinder_places(skins()); E, q = shells(new); name = dict(front="a_uarm_front", rear="a_uarm_rear", gold="a_uarm_gold", cyl="a_uarm_cylinder"); R = {}
    for n, e in E.items():
        c = sorted(solid(e, LO, HI).decompose(), key=lambda c: -c.volume()); print(n, [(round(m.volume(), 1), L.bounds(m).mean(0).round(0).tolist()) for m in c[:5]]); R[name[n]] = c[0]
    bump, holes, entries = [], [], []
    for n, (a, p, ln, rp) in PEGS.items():
        k = name[n.split("_")[0]]; u, c = way(a), P(*p); d = 2.0; g, h, e = split_peg(c, -u, FU[:3, 2], d, ln, part=k); entries.append({**e, "hook": f"split peg {n}"}); R[k] = R[k] + g
        if k == "a_uarm_cylinder": R["a_uarm_gold"] -= h + rod(c, c + .8 * u, 1.05) + rod(c, c - 6 * u, 1.05); entries[-1]["host"] = "a_uarm_gold"      # open below: no resin trap
        else: holes.append(h + rod(c, c + 3 * u, 1.35)); bump.append(rod(c, c - max(ln + .9, START[n][1] + .5) * u, 1.9)); entries[-1]["host"] = "a_arm_lower"
    for k, a, top in (("a_uarm_front", 205, True), ("a_uarm_rear", 262, False), ("a_uarm_gold", None, False), ("a_uarm_cylinder", CYL, False)): R[k] -= notch(R[k], a, top)
    R["a_uarm_front"] -= tooth()
    for k, m in R.items(): print(k, "bodies", [round(c.volume(), 2) for c in m.decompose()]); assert len(m.decompose()) == 1, k
    srv = add([m for m in frame(["a_elbow_servo", "a_elbow_key"], .01).values()]); bump = add(bump) - L.put(L.servo("SCS0009", True), SK.C["servos"]["a_elbow_servo"]["matrix"]) - srv
    return R, bump, add(holes) + trim(), entries


if __name__ == "__main__":
    R, bump, holes, E = build("new" in sys.argv); here = pathlib.Path(__file__).resolve().parent
    N = list(R); print("overlaps", {(a, b): round((R[a] ^ R[b]).volume(), 3) for i, a in enumerate(N) for b in N[i + 1:] if (R[a] ^ R[b]).volume() > 1e-3})
    what = dict(a_uarm_front=("white", "resin; front and inner half, three split pegs into a_arm_lower", "upper_arm_front"), a_uarm_rear=("white", "resin; rear half, two split pegs into a_arm_lower, lies on the ledge of the front half", "upper_arm_front"),
                a_uarm_gold=("gold", "resin; gold plate, two split pegs into a_arm_lower", "upper_arm_rear"), a_uarm_cylinder=("gunmetal", "resin; cylinder detail, two split pegs into a_uarm_gold", "upper_arm_cylinder"))
    doc = dict(finished=True, parts=[dict(name=n, body="arm_lower", kind="shell", colour=c, what=w, ref=r) for n, (c, w, r) in what.items()], frame_edits=[dict(part="a_arm_lower", add=["lower_bosses.stl"], subtract=["lower_cuts.stl"])])
    S = {**R, "lower_bosses": bump, "lower_cuts": holes}; write(here, S, doc); E = measured(E, here)
    for e in E: print(e["hook"], e["free_length_mm"], e["strain"], "%")
    sn = lambda n: [dict(part=n, hook=e["hook"], bend_mm=e["bend"], strain_percent=e["strain"], overlap_between=[[n, e["host"]]]) for e in E if e["part"] == n]
    doc["steps"] = [dict(step=t, parts=[n], way_out_world=np.round(way(a), 6).tolist(), snap=sn(n)) for n, a, t in (("a_uarm_front", 150, "front half of the upper arm shell"), ("a_uarm_rear", 275, "rear half of the upper arm shell"), ("a_uarm_gold", 20, "gold plate of the upper arm"), ("a_uarm_cylinder", CYL, "cylinder onto the gold plate"))]
    write(here, S, doc)

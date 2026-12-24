"""Look of the left elbow: ringed gunmetal disc over the cover disc of the outer cheek, a smaller one over the bearing stub of the inner cheek, black rear cover with one ringed disc on the cradle of the elbow servo, black half drum with rings and a copper line on its front.
    "$VIPLA_PY" build.py [--finished]       -> the STL files and piece.json beside it.  mm; frame E: origin on the elbow axis, x = axis (inwards), y = forward, z = up; frame S: elbow servo, x = shaft outwards, y = backwards, z = up"""
import importlib.util, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("hose", HERE.parent / "a-hand-hose/build.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K)        # frame of the elbow, painted(), helpers
import numpy as np, manifold3d as mf
H, R, J, ME, add = K.H, K.R, K.J, K.ME, K.add; H.HERE = HERE; IW = H.IW
MS = np.array(json.loads((K.UB / "contract/contract.json").read_text(encoding="utf-8"))["servos"]["a_elbow_servo"]["matrix"])

OUT = dict(base=-22.0, rings=[(11.35, 1.0), (10.3, 1.65), (9.0, 2.25), (6.9, 2.8)], centre=4.3, hollow=(6.9, 1.1), pegs=8.7)                          # radius and height of every ring over the base
INN = dict(base=14.65, rings=[(8.4, 2.1), (7.4, 2.6), (6.1, 3.0)], centre=3.6, posts=15.85, pegs=5.9)
BACK = dict(x=(-28.4, -8.7), z=(-7.75, 21.1), y=8.15, t=1.15, disc=(-18.55, 1.6), rings=[(7.8, .55), (6.6, 1.05), (5.1, 1.5)], centre=3.3, top=(-25., -14., 20.), low=(-18.5, -8.45), free=12.85)
DRUM = dict(x=(-28.3, -7.2), y=-7.2, z=-8.6, r=12.05, t=1.1, ribs=((-24.6, -23.7), (-22.4, -21.5), (-10.4, -9.5), (-8.2, -7.2)), rib=12.75, cone=(-25., 8.6), pegs=(-23.1, -11.4), end=-10.75, line=-16.)      # r 13.2 belongs to the forearm
AIR = .05


def frame(o, x, z):
    """matrix with x along x, z as near to z as possible"""
    M = np.eye(4); M[:3, 0], M[:3, 2], M[:3, 3] = x, z, o; M[:3, 1] = np.cross(z, x); return M


def ringed(rings, centre):
    """turned solid on z = 0, face up: every ring has a crest 0.5 wide and a valley behind it, a sunk plate with a small ring in the middle (style of the knee disc)"""
    p = [(0, 0), (rings[0][0], 0)]
    for i, (r, h) in enumerate(rings):
        f = .45 if i else .35; p += [(r, h - .15), (r - .15, h), (r - .5, h), (r - .8, h - f), ((rings[i + 1][0] if i + 1 < len(rings) else centre), h - f)]
    h = rings[-1][1]; p += [(centre, h - .1), (centre - .5, h - .1), (centre - .8, h - .5), (0, h - .5)]
    return mf.CrossSection([p]).revolve(160)


def cyl(r, z0, z1, x=0., y=0., n=96): return mf.Manifold.cylinder(z1 - z0, r, r, n).translate((x, y, z0))


def split(spacing, length, M):
    S = J.split_pegs(spacing, 2.0, length); return S, J.move(S.parts["pegs"], M), J.move(S.cut["host"], M)


def outer():
    """-> disc, its pegs, holes with the room for the disc; frame E"""
    A = frame((OUT["base"] - AIR, 0, 0), (0, 0, 1), (-1, 0, 0)); d = ringed(OUT["rings"], OUT["centre"]) - cyl(OUT["hollow"][0], -1, OUT["hollow"][1]) - J.box((-1, -12, -1), (1, -10.7, .4))      # pry notch at the lower edge
    M = frame((OUT["base"] - AIR, -OUT["pegs"], 0), (1, 0, 0), (0, 1, 0)); S, pegs, holes = split(2 * OUT["pegs"], 4., M)
    return J.move(d, A @ frame((0, 0, 0), (0, 1, 0), (0, 0, 1))) + pegs, S, M, add(holes, J.move(cyl(13., 0, 3), frame((OUT["base"], 0, 0), (0, 0, 1), (-1, 0, 0))))


def inner():
    b, r = INN["base"] + .1, INN["pegs"]; t = INN["posts"] - INN["base"]; A = frame((b, 0, 0), (0, 0, 1), (1, 0, 0))
    M = frame((INN["posts"] + AIR, -r, 0), (-1, 0, 0), (0, 1, 0)); S, pegs, holes = split(2 * r, 3.2, M); holes += add(*[J.move(cyl(1.05, 0, 6, z, 0), frame((INN["posts"] + .1, 0, 0), (0, 1, 0), (-1, 0, 0))) for z in (-r, r)])       # right through the cheek
    d = ringed(INN["rings"], INN["centre"]) - cyl(7.78, -1, t - .05) - J.box((-1, -9, -1), (1, -7.6, .6)); post = add(*[J.move(cyl(1.78, 0, t + .6, 0, y), frame((INN["base"] - .6, 0, 0), (0, 0, 1), (1, 0, 0))) for y in (-r, r)]) - J.cyl(4.1, 0, 20)
    return J.move(d, A) + pegs, S, M, post, holes


def back():
    """black cover with the disc; frame S"""
    B = BACK; (x0, x1), (z0, z1) = B["x"], B["z"]; y = B["y"] + .1
    plate = lambda g, r: (mf.CrossSection.square((x1 - x0 - 2 * g - 2 * r, z1 - z0 - 2 * g - 2 * r), True).offset(r, mf.JoinType.Round, 2., 48)).translate(((x0 + x1) / 2, (z0 + z1) / 2))
    A = np.eye(4); A[:3, 0], A[:3, 1], A[:3, 2], A[:3, 3] = (1, 0, 0), (0, 0, 1), (0, 1, 0), (0, y, 0)      # (x, z, height); mirrored
    flip = lambda m: m.transform(A[:3]); slab = flip(mf.Manifold.batch_hull([plate(0, 3.5).extrude(.5), plate(.65, 3.).extrude(B["t"])]))
    disc = flip(ringed(B["rings"], B["centre"]).translate((*B["disc"], B["t"] - .01))); low = J.cyl(B["free"], -40, 10)
    T = frame((B["top"][0], y, B["top"][2]), (0, -1, 0), (1, 0, 0)); S, p1, h1 = split(B["top"][1] - B["top"][0], 4., T); L = frame((B["low"][0], y, B["low"][1]), (0, -1, 0), (1, 0, 0)); one = J.box((-9, -9, -5), (9, 9, 5)); S2 = J.split_pegs(20, 2.0, 4.)
    p2, h2 = J.move(S2.parts["pegs"] ^ one, L), J.move(S2.cut["host"] ^ one, L)
    foot = flip(mf.CrossSection.circle(1.75, 48).extrude(B["t"]).translate((B["low"][0], B["low"][1], 0))); foot = mf.Manifold.batch_hull([foot, flip(mf.CrossSection.square((8, 1), True).extrude(B["t"]).translate((B["low"][0], z0 + 1.2, 0)))])      # tongue of the plate down to the lower peg
    zfree = add(low, J.box((-40, -5, 0), (10, 20, 30)))
    body = add(slab, foot) ^ zfree; body -= flip(J.box((x0 - 1, 9, -1), (x0 + .8, 11, .5)))
    lug = add(*[J.box((x - 1.75, 3.1, 20.5), (x + 1.75, B["y"], 21.75)) for x in B["top"][:2]]); foot2 = flip(mf.CrossSection.circle(1.8, 48).extrude(5.05).translate((B["low"][0], B["low"][1], -5.15))); lug2 = add(foot2, J.box((B["low"][0] - 1.8, 3.1, B["low"][1]), (B["low"][0] + 1.8, B["y"], 0))) ^ low ^ J.box((-40, 0, -30), (0, 20, -7.2))
    return body, disc, add(p1, p2), (S, T, S2, L), add(lug, lug2), add(h1, h2)


def drum():
    """half drum round the elbow axis in front of the cradle; frame S"""
    D = DRUM; (x0, x1), t = D["x"], D["t"]; xc, rc = D["cone"]; whole = lambda g: add(J.cone(rc - g, D["r"] - g, x0 + g, xc), J.cyl(D["r"] - g, xc - .01, x1 + (g and 1), n=192))
    room = J.box((x0 - 1, -20, D["z"]), (x1 + 2, D["y"], 20)); line = J.cyl(12.8, D["line"] - .55, D["line"] + .55, n=192) - J.cyl(D["r"] - .3, -40, 0)
    ribs = add(*[J.cone(D["rib"] - .25, D["rib"], a, a + .25) + J.cyl(D["rib"], a + .24, b - .24, n=192) + J.cone(D["rib"], D["rib"] - .25, b - .25, b) for a, b in D["ribs"]]) - J.cyl(D["r"] - .3, -40, 0)
    M = frame((D["pegs"][0], D["end"] - AIR, 0), (0, 1, 0), (1, 0, 0)); S, pegs, holes = split(D["pegs"][1] - D["pegs"][0], 3.2, M); mid = (D["pegs"][0] + D["pegs"][1]) / 2
    seat = add(*[J.box((x - 1.7, -12.2, -1.7), (x + 1.7, D["end"] - AIR, 1.7)) for x in D["pegs"]]) ^ whole(.2); post = add(*[J.box((x - 1.8, D["end"], -1.8), (x + 1.8, -6.6, 1.8)) for x in D["pegs"]])
    shell = add((whole(0) - whole(t)) ^ room, seat) - J.box((mid - 1, D["y"] - .6, 0), (mid + 1, 0, 20))
    return shell, ribs ^ room, line ^ room, pegs, S, M, post, holes ^ J.box((-40, -20, -5), (0, -7.15 + .0, 5))


def one(m):
    """the solid itself; stops if a part falls into two bodies"""
    q = sorted(m.decompose(), key=lambda s: s.volume()); assert sum(s.volume() for s in q[:-1]) < .05, [round(s.volume(), 2) for s in q]
    return q[-1]


def main():
    H.low_priority(); E, SV = IW @ ME, IW @ MS; q = lambda m, F: m.transform(F[:3]); pegrows = {}
    d1, S1, M1, cut1 = outer(); d2, S2, M2, post, cut2 = inner(); body, disc, p3, (S3, T3, S4, L4), lug, cut3 = back()
    for n, m in dict(a_elbow_ring_out=d1, a_elbow_ring_in=d2).items(): H.save(q(one(m), E), n)
    dd = disc.as_original(); w = one(add(body, p3) + dd); R.painted(q(w, SV), [dd.original_id()], HERE / "a_elbow_back.stl"); print("  a_elbow_back", round(w.volume(), 1), "mm3", len(w.decompose()), "body")
    sh, ribs, line, p4, S5, M5, post5, cut5 = drum(); ribs, line = ribs.as_original(), line.as_original(); w = one(add(sh, p4) + ribs + line); R.painted(q(w, SV), [ribs.original_id(), line.original_id()], HERE / "a_elbow_drum.stl"); print("  a_elbow_drum", round(w.volume(), 1), "mm3")
    lug, cut3 = add(lug, post5), add(cut3, cut5)
    H.save(q(cut1, E), "outer_cut"); H.save(q(post, E), "inner_posts"); H.save(q(cut2, E), "inner_holes"); H.save(q(lug, SV), "back_lugs"); H.save(q(cut3, SV), "back_holes")
    for n, es in dict(a_elbow_ring_out=J.peg_entries(S1, ME @ M1, "a_elbow_ring_out"), a_elbow_ring_in=J.peg_entries(S2, ME @ M2, "a_elbow_ring_in"), a_elbow_back=J.peg_entries(S3, MS @ T3, "a_elbow_back") + J.peg_entries(S4, MS @ L4, "a_elbow_back")[:1], a_elbow_drum=J.peg_entries(S5, MS @ M5, "a_elbow_drum")).items():
        pegrows[n] = H.peg_length.measured(es, HERE)
        for p in pegrows[n]: print("  peg", n, "planned", p["L"], p["strain_design"], "% measured", p["free_length_mm"], p["strain"], "%")
    d = lambda F, *v: [round(float(x), 4) for x in F[:3, :3] @ v]; sn = lambda n, S, host: [dict(part=n, hook=f"split pegs ({len(pegrows[n])})", bend_mm=S.bends[0]["bend_mm"], strain_percent=max(p["strain"] for p in pegrows[n]), overlap_between=[[n, host]])]
    row = lambda n, b, c, what, **k: dict(name=n, body=b, kind="shell", colour=c, what=what, **k)
    out = dict(finished="--finished" in sys.argv, parts=[
        row("a_elbow_ring_out", "forearm", "gunmetal", "resin; ringed disc over the cover disc of the elbow lock, two split pegs into the outer cheek", cover="hides the lock of the elbow"),
        row("a_elbow_ring_in", "forearm", "gunmetal", "resin; ringed disc over the bearing stub, two split pegs into posts of the inner cheek", cover="hides the bearing stub"),
        row("a_elbow_back", "arm_lower", "black", "resin; rear cover of the elbow servo with a ringed disc, three split pegs into the cradle", cover="hides servo and key", paint=dict(a_elbow_back=["black", "a_elbow_back"], a_elbow_back_disc=["gunmetal", "a_elbow_back"])),
        row("a_elbow_drum", "arm_lower", "black", "resin; half drum in front of the elbow servo, two split pegs into posts of the cradle", cover="hides the cradle", paint=dict(a_elbow_drum=["black", "a_elbow_drum"], a_elbow_drum_rings=["gunmetal", "a_elbow_drum"], a_elbow_drum_line=["gold", "arm_hose"]))],
        frame_edits=[dict(part="a_forearm", subtract=["outer_cut.stl"]), dict(part="a_elbow_cheek", add=["inner_posts.stl"], subtract=["inner_holes.stl"]), dict(part="a_arm_lower", add=["back_lugs.stl"], subtract=["back_holes.stl"])],
        steps=[dict(step="half drum onto the front of the elbow cradle, elbow bent back", parts=["a_elbow_drum"], pose_deg=dict(elbow=-45), way_out_world=d(MS, 0, -1, 0), snap=sn("a_elbow_drum", S5, "a_arm_lower"), before=["a-fore-shell", "a-hand-rods", "a-upper-arm"]),
               dict(step="ringed disc onto the outer elbow cheek", parts=["a_elbow_ring_out"], way_out_world=d(ME, -1, 0, 0), snap=sn("a_elbow_ring_out", S1, "a_forearm"), before=["a_blade_low", "a_elbow_hose"]),
               dict(step="rear cover onto the cradle of the elbow servo", parts=["a_elbow_back"], way_out_world=d(MS, 0, 1, 0), snap=sn("a_elbow_back", S3, "a_arm_lower"), before=["a-upper-arm", "a_elbow_hose"]),
               dict(step="ringed disc onto the inner elbow cheek", parts=["a_elbow_ring_in"], way_out_world=d(ME, 1, 0, 0), snap=sn("a_elbow_ring_in", S2, "a_elbow_cheek"), after=["a-upper-arm"])])
    (HERE / "pegs.json").write_text(json.dumps([p for q in pegrows.values() for p in q], indent=1), encoding="utf-8")
    (HERE / "piece.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__": main()

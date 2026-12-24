"""Proof of the common joints; writes sizes.json (always) and, with --proof, proof.json and stl/.   "$VIPLA_PY" proof.py [--proof [names]]"""
import json, pathlib, sys, time
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import manifold3d as mf, numpy as np, trimesh
import joints as J
from wb import joints as W
sys.path.insert(0, str(HERE.parents[1] / "shin-halves/final")); import peg_length as PL

SETS = dict(flange_sts_horn=lambda: J.flange("STS3032", "horn"), flange_sts_spline=lambda: J.flange("STS3032", "spline"), flange_scs=lambda: J.flange("SCS0009", "spline"),
            cradle_sts_horn=lambda: J.cradle("STS3032", "horn"), cradle_sts_spline=lambda: J.cradle("STS3032", "spline"), cradle_scs=lambda: J.cradle("SCS0009", "spline"),
            cradle_scs_no_ears=lambda: J.cradle("SCS0009", "spline", ears=False), cradle_sts_no_ears=lambda: J.cradle("STS3032", "horn", ears=False),
            slide_key=lambda: J.slide_key(), pin_bearing=lambda: J.pin_bearing(), pin_bearing_684=lambda: J.pin_bearing(ball_bearing=True), rear_pivot=lambda: J.rear_pivot(), split_pegs=lambda: J.split_pegs(), small_split_pegs=lambda: J.split_pegs(6., 2.0, 4.0), crush_peg=lambda: J.crush_peg())
PAIR = dict(cradle_sts_horn="flange_sts_horn", cradle_sts_spline="flange_sts_spline", cradle_scs="flange_scs", cradle_scs_no_ears="flange_scs", cradle_sts_no_ears="flange_sts_horn")
NONE = mf.Manifold()
def T(d, deg=0.):
    M = np.eye(4); a = np.radians(deg); M[1:3, 1:3] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]; M[:3, 3] = d; return M
def line(d, far, step=.05, deg=0.): d = np.array(d, float); return [T(d * s, deg) for s in [*np.arange(far, 0, -step), 0.]]
def tm(m): q = m.to_mesh(); return trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=True)
def vol(a, b, M=np.eye(4)): return float((J.move(a, M) ^ b).volume())
def thin(m, limit=.58, n=6000):
    """Smallest wall: rays from sample points straight into the solid; only opposite faces that are nearly parallel count (an edge of a wedge is no wall)."""
    t = tm(m); p, f = trimesh.sample.sample_surface(t, n, seed=1); q = t.face_normals[f]; o = p - 1e-3 * q
    loc, ray, tri = t.ray.intersects_location(o, -q, multiple_hits=False); d = np.linalg.norm(loc - o[ray], axis=1); ok = ((t.face_normals[tri] * q[ray]).sum(1) < -.94) & (d > .02)
    if not ok.any(): return None, 0, None
    k = np.flatnonzero(ok)[d[ok].argmin()]; return round(float(d[k]), 2), int((d[ok] < limit).sum()), p[ray[k]].round(2).tolist()
def drive(plug, bent, other, way, strain=0., free=False):
    r = W.prove(W.Joint(plug, NONE, bent, strain, "", way=way, axis_free=free, wall={"-": 9.}), (NONE, other)); return {k: r[k] for k in ("goes_in", "holds", "play_mm", "worst_mm3", "strain_percent", "problems")}
def kept(a, b): return {k: v for k, v in drive(a, a, b, line((1, 0, 0), 2)).items() if k in ("play_mm",)} | (lambda out: dict(ok=not out[0] and out[1], search_complete=out[1]))(W._escape(lambda v, r=vol(a, b): vol(a, b, T(v)) - r > W.STOP_MM3, False))

def control(a, b): out, _, _ = W._escape(lambda v, r=vol(a, b): vol(a, b, T(v)) - r > W.STOP_MM3, False); return dict(ok=out, came_out=out)
def prove_flange(s):
    p, n = s.parts, s.size; body = s.add["module"] - s.cut["module"]; mod = J.add(body, p["pin_3"], p["pin_2"]); base = J.add(p["flange"], *[p[k] for k in ("horn", "horn_pins") if k in p]); far = n["plug_travel"] + 1.5; R = {}
    R["module goes on"] = dict(ok=(w := max(vol(mod, base, M) for M in line((1, 0, 0), far))) < W.PASS_MM3, worst_mm3=round(w, 4))
    turned = {a: vol(mod, base, T((0, 0, 0), a)) for a in range(5, 360, 5)}; a = min(turned, key=turned.get)
    R["module cannot sit turned (5 to 355 deg)"] = dict(ok=turned[a] > W.STOP_MM3, least_mm3=round(turned[a], 3), at_deg=a, at_180_mm3=round(turned[180], 3))
    way = line((1, 0, 0), far + 2, deg=90.) + [T((0, 0, 0), a) for a in np.arange(89.5, -.1, -.5)]; ring = p["lock_ring"]; stat = J.add(body, base)
    R["ring goes in and turns"] = dict(ok=(w := max(vol(s.bent["lock_ring"], stat, M) for M in way)) < W.PASS_MM3 and vol(ring, stat) < W.PASS_MM3, worst_mm3=round(w, 4), seated_mm3=round(vol(ring, stat), 4))
    back = max(vol(ring, stat, T((0, 0, 0), a)) for a in np.arange(1, 25)); R["ring clicks (stops a turn back)"] = dict(ok=back > W.STOP_MM3, mm3=round(back, 3), strain=s.catch[0]["strain_percent"], open_position_mm3=round(vol(ring, stat, T((0, 0, 0), 90)), 4))
    R["locked module holds"] = kept(J.add(mod, ring), base)
    R["control: comes off without the ring"] = control(mod, base); R["control: ring does not turn unbent"] = dict(ok=(v := max(vol(ring, stat, T((0, 0, 0), a)) for a in range(5, 86, 5))) > W.STOP_MM3, mm3=round(v, 3))
    R["cover disc"] = drive(p["cover_disc"], s.bent["cover_disc"], J.add(body, ring, base), line((1, 0, 0), 4), s.bends[1]["strain_percent"])
    op = J.turn(ring, 90); v = {a: round(vol(J.turn(p["cover_disc"], a), J.add(body, op, base)), 3) for a in range(0, 180, 10)}; k = min(v, key=v.get)
    R["disc cannot close an open lock"] = dict(ok=v[k] > W.STOP_MM3, least_at_deg=k, mm3=v[k])
    w = min(max(vol(ring, J.add(p["cover_disc"], stat), T((0, 0, 0), a)) for a in b) for b in ((2, 4, 6, 8), (-2, -4, -6, -8))); R["disc keeps the ring from turning"] = dict(ok=w > W.STOP_MM3, mm3=round(w, 3))
    v = min(max(vol(p["cover_disc"], body, T((0, 0, 0), a)) for a in b) for b in ((2, 4, 6), (-2, -4, -6))); R["disc cannot turn"] = dict(ok=v > W.STOP_MM3, mm3=round(v, 3))
    R["_solids"] = dict(flange=p["flange"], lock_ring=ring, cover_disc=p["cover_disc"], module_boss=body); return R
def prove_cradle(s, f, model, ears):
    p = f.parts; body = s.add["body"] - s.cut["body"]; sv = J.servo(model, ears); unit = J.add(p["flange"], *[p[k] for k in ("horn", "horn_pins") if k in p]); R = {}
    R["servo and its flange do not overlap"] = dict(ok=(v := vol(unit, sv)) < W.PASS_MM3, mm3=round(v, 4))
    R["servo with flange goes in"] = dict(ok=(w := max(vol(J.add(sv, unit), body, M) for M in line((0, 1, 0), 32, .1))) < W.PASS_MM3, worst_mm3=round(w, 4))
    R["flange turns free"] = dict(ok=(w := max(vol(unit, body, T((d, 0, 0), a)) for a in range(0, 360, 15) for d in (-.1, 0, .09))) < W.PASS_MM3, worst_mm3=round(w, 4))
    R["servo cannot go in reversed"] = dict(ok=(v := vol(sv, body, np.diag([1., -1, -1, 1]))) > W.STOP_MM3, mm3=round(v, 2))
    R["key"] = drive(s.parts["key"], s.bent["key"], J.add(body, sv), line((-1, 0, 0), 24, .1), s.bends[0]["strain_percent"])
    R["control: servo comes out without the key"] = control(sv, body); R["servo holds"] = kept(sv, J.add(body, s.parts["key"])); R["flange holds along x"] = dict(ok=all(max(vol(unit, J.add(body, sv), T((d * q, 0, 0))) for q in np.arange(.1, 1.2, .1)) > W.STOP_MM3 for d in (1, -1)))
    R["_solids"] = dict(cradle=body, key=s.parts["key"]); return R
def prove_key(s):
    body = J.add(s.add["body"] - s.cut["body"], J.box((-1, -5.3, -5), (-.03, 5.3, 13))); return dict(key=drive(s.parts["key"], s.bent["key"], body, line((0, 0, -1), 14), s.bends[0]["strain_percent"]), _solids=dict(key=s.parts["key"], host=body))
def prove_pin(s):
    fork = s.add["fork"] - s.cut["fork"]; lug = s.add["lug"] - s.cut["lug"]; p = s.parts; inside = J.add(lug, *([p["bearing"]] if "bearing" in p else [])); R = {}
    w = max(max(vol(lug, fork, M) for M in line((0, 1, 0), 12, .1)), max(vol(p["pin"], J.add(fork, inside), M) for M in line((1, 0, 0), 22, .1))); R["lug, then pin goes in"] = dict(ok=w < W.PASS_MM3, worst_mm3=round(w, 4))
    R["key"] = drive(p["key"], s.bent["key"], J.add(fork, p["pin"]), line((0, 0, -1), 11), s.bends[0]["strain_percent"]); R["control: pin comes out without the key"] = control(p["pin"], fork); R["pin holds"] = kept(p["pin"], J.add(fork, p["key"])); R["lug holds"] = kept(inside, J.add(fork, p["pin"]))
    w = max(vol(lug, J.add(fork, p["pin"], p["key"]), T((0, 0, 0), a)) for a in range(0, 360, 15)); R["lug turns free"] = dict(ok=w < W.PASS_MM3, worst_mm3=round(w, 4)); R["_solids"] = dict(pin=p["pin"], key=p["key"], fork=fork, lug=lug); return R
def prove_pivot(s):
    h = {n: s.add[n] - s.cut[n] for n in ("body", "lug")}; p = s.parts; both = J.add(*h.values()); R = {}
    w = max(vol(p["pin"], both, M) for M in line((1, 0, 0), 14)); R["pin goes in"] = dict(ok=w < W.PASS_MM3, worst_mm3=round(w, 4)); R["key"] = drive(p["key"], s.bent["key"], J.add(h["lug"], p["pin"]), line((0, 0, -1), 11), s.bends[0]["strain_percent"])
    R["control: pin comes out without the key"] = control(p["pin"], both); R["pin holds in lug and body"] = kept(p["pin"], J.add(both, p["key"])); w = max(vol(J.add(h["lug"], p["pin"], p["key"]), h["body"], T((0, 0, 0), a)) for a in range(0, 360, 15)); R["lug turns free"] = dict(ok=w < W.PASS_MM3, worst_mm3=round(w, 4))
    R["_solids"] = dict(pin=p["pin"], key=p["key"], **h); return R
def prove_peg(s, crush=False):
    n = next(iter(s.parts)); hi = s.size["length"] + 2; z = s.size.get("spacing", 0); host = J.box((0, -4, -4), (hi, 4, z + 4)) - s.cut["host"]; arm = J.box((-1.2, -4, -4), (0, 4, z + 4))
    if crush: q = W.prove(W.press_peg(np.eye(4), s.size["d"], s.size["length"], s.size["rib"])); r = dict(ok=q["goes_in"], goes_in=q["goes_in"], note="friction only by design: no catch; the way in is tested without the ribs")
    else: r = drive(J.add(arm, s.parts[n]), J.add(arm, s.bent[n]), host, line((-1, 0, 0), s.size["length"] + 1), s.size["strain_percent"][n])
    R = {} if crush else {"free length on the solid": (lambda a: dict(ok=min(min(a)) >= s.size["free_length"] - .06, planned=s.size["free_length"], measured=a))([PL.free(J.add(arm, s.parts[n]), e) for e in J.peg_entries(s, np.eye(4), n)])}
    return {"peg": r, **R, "_solids": {n: J.add(arm, s.parts[n]), "host": host}}
def good(r): return r["ok"] if "ok" in r else r["goes_in"] and r["holds"] and not r["problems"]

def sizes(S, status, proof):
    d = dict(units="mm, percent", frame="local: axis +x outward, x = 0 spline tip of the servo, long side of the servo +z, cradle open to +y; angles from +y to +z", status=status,
             servo={m: dict(case_x=[-s["tip"], round(s["case"] - s["tip"], 2)], ears_x=[round(v - s["tip"], 2) for v in s["ear"]], case_y=[-s["h"], s["h"]], case_z=s["z"], ears_z=s["ear_z"], rated_kgcm=s["rated"], stall_kgcm=s["stall"]) for m, s in J.SERVO.items()},
             sets={k: dict(size=v.size, snap=v.bends, catch=v.catch, proof_ok=proof[k]["ok"] if k in proof else None) for k, v in S.items()})
    (HERE / "sizes.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
if __name__ == "__main__":
    t = time.time(); S = {k: f() for k, f in SETS.items()}; do = "--proof" in sys.argv; want = [a for a in sys.argv[1:] if a in SETS] or list(SETS); proof = {}
    for k in want if do else ():
        s = S[k]; t1 = time.time()
        r = prove_flange(s) if k.startswith("flange") else prove_cradle(s, S[PAIR[k]], "SCS0009" if "scs" in k else "STS3032", "no_ears" not in k) if k in PAIR else prove_key(s) if k == "slide_key" else prove_pin(s) if k.startswith("pin") else prove_pivot(s) if k == "rear_pivot" else prove_peg(s, k == "crush_peg")
        solids = r.pop("_solids"); (HERE / "stl").mkdir(exist_ok=True); walls = {}
        for n, m in solids.items(): tm(m).export(HERE / "stl" / f"{k}-{n}.stl"); walls[n] = thin(m); r[f"one body: {n}"] = dict(ok=len(m.decompose()) == (2 if n == "fork" else 1), volumes=[round(q.volume(), 2) for q in m.decompose()])
        r["walls on the mesh"] = dict(ok=all(v[1] == 0 for v in walls.values()), least_mm_and_samples_under_058_and_place=walls)
        bad = [n for n, q in r.items() if not good(q)]; proof[k] = dict(ok=not bad, failed=bad, seconds=round(time.time() - t1, 1), tests=r); print(("OK    " if not bad else "FAILED"), k, proof[k]["seconds"], "s", flush=True)
        for n in bad: print("      ", n, json.dumps(r[n], default=str)[:500], flush=True)
        (HERE / "proof").mkdir(exist_ok=True); (HERE / "proof" / f"{k}.json").write_text(json.dumps(proof[k], indent=1, default=str), encoding="utf-8")
    for f in (HERE / "proof").glob("*.json"): proof.setdefault(f.stem, json.loads(f.read_text(encoding="utf-8")))
    st = "proved in the computer model" if len(proof) == len(SETS) and all(v["ok"] for v in proof.values()) else "sizes from the parameters; proof not finished"
    sizes(S, st, proof); print("built", round(time.time() - t, 1), "s;", st)

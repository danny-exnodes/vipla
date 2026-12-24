"""What stops every part of thigh and knee: the finished leg, one part (or group) pushed 6 ways in the knee frame. Writes out/snap-upper-hold.json.
Travel = mm until 0.02 mm3 is overlapped more than at rest; '-' = nothing solid within 6 mm, the press fit named in out/snap-upper.json holds that way."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import assemble as A, frame_upper as FU, numpy as np
KI = np.linalg.inv(FU.Fk)[:3]
M = A.load(whole=True)
G = {n: A.man(m).transform(KI) for n, m in M.items()}
D = json.loads((A.OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]
press = [q[:2] for q in json.loads((A.OUT / "snap-upper.json").read_text(encoding="utf-8"))["press"]]
mine = [p["name"] for p in D if p["zone"] in ("thigh", "knee") and p["name"] not in ("thigh_bone", "hip_disc", "hip_well", "hip_strut", "thigh_inner_black") and not p["name"].startswith("screw_")]
W = {"+x out": (1, 0, 0), "-x in": (-1, 0, 0), "+y front": (0, 1, 0), "-y rear": (0, -1, 0), "+z up": (0, 0, 1), "-z down": (0, 0, -1)}
T = [.05, .1, .15, .2, .25, .3, .4, .5, .7, 1, 1.4, 2, 3, 4, 6]
o = {}
for n in mine:
    g, r = G[n], {}
    near = [b for b in G if b != n and A.close(g, G[b], 6)]
    rest = {b: (g ^ G[b]).volume() for b in near}
    for w, d in W.items():
        for t in T:
            q = g.translate([v * t for v in d])
            hit = [b for b in near if A.close(q, G[b]) and (q ^ G[b]).volume() > rest[b] + 0.02]
            if hit:
                r[w] = [t, hit]
                break
        else:
            r[w] = ["-", []]
    o[n] = dict(stops=r, press=[b if a == n else a for a, b in press if n in (a, b)])
    print(f"{n:18s}", " | ".join(f"{w[:2]} {v[0]} {','.join(v[1][:2])}" for w, v in r.items()), "| press:", *o[n]["press"], flush=True)
(A.OUT / "snap-upper-hold.json").write_text(json.dumps(o, indent=1), encoding="utf-8")

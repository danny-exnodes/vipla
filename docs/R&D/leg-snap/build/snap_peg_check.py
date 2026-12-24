"""Does every split peg pass its real hole when its halves bend as calculated, and hold when they do not? Saved STL files; each peg alone is pulled out in steps of 0.05 mm.
Three runs per peg: bent (must not touch the socket or any part the peg passes), bent only half as far (must touch: shows that the test reacts), as printed (must touch within 0.6 mm: it holds). Writes out/snap-pegs.json.

    "$VIPLA_PY" snap_peg_check.py         # after assemble.py"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import assemble as A  # noqa: E402
import pegs  # noqa: E402

G = {n: A.man(m) for n, m in A.load(whole=True).items()}
D = {n: json.loads((A.OUT / f"snap-{n}.json").read_text(encoding="utf-8")) for n in ("upper", "lower")}
LIMIT, out = 0.002, []
for q in D["upper"]["split_pegs"] + D["lower"]["split_pegs"]:
    way = -np.asarray(q["d"]) / np.linalg.norm(q["d"])
    r = dict(hook=q["hook"], part=q["part"], holes=q["holes"], bend_mm=round(q["bend"], 3), free_length_mm=round(q["L"], 2))
    for name, k, far in (("bent", 1.0, q["end"] - q["root"] + 0.5), ("half_bent", 0.5, 1.5), ("as_printed", 0.0, 0.6)):
        _, g = pegs.bent(G[q["part"]], *(q[i] for i in ("p", "d", "side", "root", "L", "end", "reach")), q["bend"] * k)
        near = {h: G[h] for h in q["holes"]}
        r[name + "_mm3"], r[name + "_at_mm"] = max((round(float((g.translate((way * s).tolist()) ^ h).volume()), 4), round(float(s), 2)) for s in np.arange(0, far, 0.05) for n, h in near.items() if k == 1.0 or n == q["holes"][0])
    r["ok"] = r["bent_mm3"] <= LIMIT and r["half_bent_mm3"] > LIMIT and r["as_printed_mm3"] > 10 * LIMIT
    out.append(r)
    print("ok  " if r["ok"] else "BAD ", *(f"{k}={v}" for k, v in r.items() if k not in ("holes", "ok")), flush=True)
(A.OUT / "snap-pegs.json").write_text(json.dumps(dict(limit_mm3=LIMIT, pegs=out), indent=1), encoding="utf-8")
print(sum(r["ok"] for r in out), "of", len(out))

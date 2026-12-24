"""share of the box per group, hand to mouth, and which forbidden boxes really hold contacts (sampled)"""
from core import *; from sampler import *; import collections
low_priority(); g = np.random.default_rng(3); n = 20000
def share(js):
    ok = 0
    for _ in range(n): ok += not broken({j: g.uniform(*LIM[j.split(".")[-1]]) for j in js})
    return round(100 * ok / n, 1)
A = lambda s: [f"{s}.{j}" for j in SIDED[5:]]; Lg = lambda s: [f"{s}.{j}" for j in SIDED[:5]]
print("share % one arm, body straight", share(A("L")), "| both arms", share(A("L") + A("R")), "| both arms + waist + crunch", share(A("L") + A("R") + ["waist_yaw", "crunch"]), "| neck", share(["neck_yaw", "neck_pitch"]), "| one leg", share(Lg("L")), "| both legs", share(Lg("L") + Lg("R")), "| all", share(ALLJ), flush=True)
W = World(); m = W.moving & (W.nb > 1) & ~W.legonly
hand = W.D["a_hand"][0].reshape(-1, 3); tip = hand[np.argsort(hand[:, 2])[:300]].mean(0); lip = W.D["h_jaw_lip"][0].reshape(-1, 3); mouth = lip[np.argmax(lip[:, 1])]; print("finger tips", tip.round(1), "mouth", mouth.round(1))
best = (1e9, None)
for start in range(30):
    q = {"L." + j: float(g.uniform(*LIM[j])) for j in SIDED[5:]}; q = repair(q, g)
    if q is None: continue
    q = {k: v for k, v in q.items() if k[:2] == "L." or k in ONCE}; f = lambda q: float(np.linalg.norm(ap(pose(q)["hand"], tip) - ap(pose(q)["head"], mouth))); 
    if broken(q): continue
    b = f(q); s = 20.0
    for _ in range(300):
        p = {k: float(np.clip(v + g.normal() * s, *LIM[k.split(".")[-1]])) if k[:2] == "L." else v for k, v in q.items()}
        if broken(p): continue
        v = f(p)
        if v < b: b, q = v, p
        else: s = max(s * .98, .3)
    if b < best[0]: best = (b, q)
q = best[1]; r, gg = W.test(q, m, 1.0, closest=True); print("hand to mouth: finger tips come to", round(best[0], 1), "mm from the lip inside the rules (all other joints straight):", {k: round(v) for k, v in q.items()}, "contacts", r)
for d in (15, 25, 40):
    pass
# boxes of avoid: 150 random poses in each box, other joints of that arm free, other rules ignored
for i, a in enumerate(KIN["avoid"]):
    hit = 0; N = 150; K = collections.Counter(); free_at_zero = None
    for _ in range(N):
        q = {}
        for j in A("L") + ["waist_yaw", "crunch"] + (["L.hip_pitch"] if "hip_pitch" in a["pose"] else []):
            nme = j.split(".")[-1]; q[j] = float(g.uniform(*a["pose"].get(nme, LIM[nme] if nme in SIDED[5:] else (0, 0))))
        o = [x for x in broken(q) if x != f"L avoid {i}"]
        if o:
            for t in range(60):
                for j in A("L"): nme = j.split(".")[-1]; q[j] = float(g.uniform(*a["pose"].get(nme, LIM[nme])))
                if not [x for x in broken(q) if x != f"L avoid {i}"]: break
            else: N -= 1; continue
        r = W.test(q, m, .002); hit += bool(r); K.update((x[0], x[1]) for x in r)
    print("avoid", i, a["pose"], "| poses inside only this box", N, "| with contact", hit, K.most_common(2), flush=True)
for name, q in {"arm straight 90/80 elbow 0": {"L.shoulder_pitch": 90, "L.shoulder_roll": 80}, "elbow 5": {"L.shoulder_pitch": 90, "L.shoulder_roll": 80, "L.elbow": 5}, "elbow 13": {"L.shoulder_pitch": 90, "L.shoulder_roll": 80, "L.elbow": 13}}.items():
    r, gg = W.test(q, m, 8.0, closest=True); print(name, broken(q), r, [x for x in gg if "blade" in x[1] + x[2]][:2])

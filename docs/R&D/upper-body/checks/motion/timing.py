import time
from core import *; from sampler import *
low_priority(); W = World(); g = np.random.default_rng(1); import psutil
t = time.time(); n = 20000; U = [[g.uniform(*LIM[j.split(".")[-1]]) for j in ALLJ] for _ in range(n)]; import collections; C = collections.Counter(); ok = 0; arms = 0
for u in U:
    b = broken(dict(zip(ALLJ, u))); ok += not b; C.update(set(" ".join(x.split()[1:]) if x[0] in "LR" and x[1] == " " else x for x in b))
print("share of the box left, all 24 joints", ok / n, {k: round(v / n, 3) for k, v in C.most_common()}, round(time.time() - t, 1), "s", flush=True)
m = W.moving & (W.nb > 1) & ~W.legonly
for i in range(4):
    q = random_pose(g, i % 2); t = time.time(); T = pose(q); nr = W.near(T, 1.0, m); t1 = time.time(); ds = []; tv = 0; nv = 0
    for w in nr:
        a, b = int(W.I[w]), int(W.K[w]); s = time.time(); d = W.dist(a, b, T, 1.0); ds.append((time.time() - s, NAME[a], NAME[b], round(d, 3)))
        if d <= 0: s = time.time(); W.volume(a, b, T); tv += time.time() - s; nv += 1
    print(len(nr), "near", round(t1 - t, 2), "s; dist", round(sum(x[0] for x in ds), 2), "s; volumes", nv, round(tv, 2), "s; slowest", sorted(ds)[-3:], flush=True)
    t = time.time(); r = W.test(q, m, 1.0); print("  again", round(time.time() - t, 2), "s", r, flush=True)
print(round(psutil.Process().memory_info().rss / 1e9, 2), "GB")

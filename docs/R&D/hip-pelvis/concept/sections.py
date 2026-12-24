"""room-sections.png: envelope (green) and room (yellow) in eight cuts; look for false slits here before trusting room.json"""
import numpy as np, pathlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = pathlib.Path(__file__).resolve().parent; z = np.load(H / "room-voxels.npz"); R = z["room"]; lo = z["lo"]; h = float(z["h"]); E = np.concatenate([z["envelope"], z["envelope"][::-1]], 0)
f, a = plt.subplots(2, 4, figsize=(20, 11)); a = a.ravel()
for q, (n, p) in zip(a, [("z", 225), ("z", 240), ("z", 252), ("z", 265), ("y", -5), ("y", 10), ("x", -10), ("x", -24)]):
    k = "xyz".index(n); i = int((p - lo[k]) / h); S = np.take(E * 1 + R * 1, i, k).T; e = [(-80, 80), (lo[1], 56), (lo[2], 300)]; e.pop(k)
    q.imshow(S, origin="lower", extent=[*e[0], *e[1]]); q.set_title(f"{n} = {p}"); q.grid(alpha=.4)
plt.tight_layout(); plt.savefig(H / "room-sections.png", dpi=65)

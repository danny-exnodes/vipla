"""zoom.py <folder> <out.png> : upper body large, three concept views beside the picture, then free views"""
import sys, numpy as np
sys.path.insert(0, "docs/R&D/upper-body/tools")
import view as W, kit, score
from PIL import Image
W.HEIGHT = 950
P = W.parts(sys.argv[1]); rgb = [p["rgb"] for p in P]; ZLO = float(sys.argv[4]) if len(sys.argv) > 4 else 255
def crop(M, V, zlo, zhi=480):
    s = (V[:, 2] > zlo) & (V[:, 2] < zhi); return W.window(M, V[s], .02)
which = sys.argv[3].split(",")
ims = []
for w in which:
    if w in W.VIEWS:
        V, t, of = W.scene(P, w, "view"); M = np.array(kit.CAM["views"][w]["P"]); b = crop(M, V, ZLO)
        ims += [W.concept(w, b), W.draw(M, V, t, of, rgb, b)]
    else:
        a = tuple(map(float, w.split("/"))); V, t, of = W.scene(P, None, "mean"); s = V[:, 2] > ZLO
        M = W.free_camera(V[s], a); ims.append(W.draw(M, V, t, of, rgb, crop(M, V, ZLO)))
S = Image.new("RGB", (sum(i.width for i in ims) + 6 * len(ims), W.HEIGHT)); x = 0
for i in ims: S.paste(i, (x, 0)); x += i.width + 6
S.save(sys.argv[2])

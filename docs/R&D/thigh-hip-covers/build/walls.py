from lib import *
import importlib.util; sp = importlib.util.spec_from_file_location("thin_", RD / "shin-halves/final/thin.py"); th = importlib.util.module_from_spec(sp); sp.loader.exec_module(th)
from concurrent.futures import ProcessPoolExecutor as PP
def one(a):
    n, src = a; g = man(trimesh.load(S / src / f"{n}.stl", process=False))
    if "thigh" in n: g = g.transform(I[:3]) ^ box((-9, -42, 22), (14, -22, 60))
    else: g = g ^ box((-14, -36, 236), (14, -18, 262))
    r = th.thin(g); return a, len(r), r[:8]
if __name__ == "__main__":
    with PP(4) as ex:
        for r in ex.map(one, [("thigh_spear", "new"), ("thigh_shell_outer", "new"), ("thigh_shell_inner", "new"), ("rear_plate", "new"), ("stand_plug", "new"), ("thigh_shell_outer", "stl"), ("thigh_shell_inner", "stl"), ("rear_plate", "stl"), ("stand_plug", "stl")]): print(r)

"""Rebuilds only buttock_shell and buttock_rim (pitch 0.3, same steps as zone_pelvis.finish) into ../stl and ../print; then run build/module.py"""
import sys;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
from zone_pelvis import *
import zone_pelvis as zp,time
SC=OUT
def save_only(ms,d):
    """writes these parts only; the folder and its manifest.json stay"""
    import tempfile,shutil
    with tempfile.TemporaryDirectory() as t:
        save(ms,pathlib.Path(t)/"x")
        for n in ms:shutil.copyfile(pathlib.Path(t)/f"x/{n}.stl",d/f"{n}.stl")
if __name__=="__main__":
    t=time.time();pitch=.3;P=raw_parts();cut_parts(P);seats(P)
    for n in ("front_cover","rear_plate","belt_liner","crotch_strut"): P[n][2]=vmax(P[n][2],.3-sweep_dist("pel"))
    butt_clear(P)
    zp.PAIRS[:]=[x for x in PAIRS if x[0]=="buttock_shell"]
    L=[dict(x,p=np.array(x["p"]),d=np.array(x["d"])) for x in json.load(open(OUT/"tools/studs.json")) if x["outer"]=="buttock_shell"]
    zp.place=lambda *a:(L,0)
    zp.add_studs(P,pitch); print("expr",time.time()-t,flush=True)
    M=scoremesh({n:P[n] for n in("buttock_shell","buttock_rim")},pitch);print("mesh",time.time()-t,flush=True)
    save_only(M,SC/"stl");X=export(M,pitch);save_only(X,SC/"print");print(time.time()-t)
    for m in X.values():print(m.name,m.v.min(0),m.v.max(0))

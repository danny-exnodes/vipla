"""narrow slits inside one part: rays from the surface outwards that hit the same part, opposite face"""
import os; os.environ["NUMBA_NUM_THREADS"]="3"
import json,csv,numpy as np,trimesh,psutil; psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
R="D:/Projects/Danny/en-gunpla/"; S=R+"docs/R&D/upper-body/whole/out/stl/"
src=open(R+"docs/R&D/print-study/scripts/measure.py",encoding="utf8").read(); a=src.index("@njit(parallel=True"); b=src.index("@njit\ndef raster")
from numba import njit,prange; exec(src[a:b])
C=list(csv.DictReader(open(R+"docs/R&D/print-study/scripts/parts-classes.csv",encoding="utf-8-sig",newline="")))
rng=np.random.default_rng(5); out=[]
for c in C:
    if c["nhom"] not in("R1","R2","F"): continue
    m=trimesh.load(S+c["ten"]+".stl"); k=6000; f=rng.choice(len(m.faces),k,p=m.area_faces/m.area); tr=m.triangles[f]; r=np.sqrt(rng.random((k,1)));s=rng.random((k,1))
    pt=(1-r)*tr[:,0]+r*(1-s)*tr[:,1]+r*s*tr[:,2]; n=np.ascontiguousarray(m.face_normals[f].astype(float)); t=m.triangles.astype(float)
    g,co=cast(pt,n,np.ascontiguousarray(t[:,0]),t[:,1]-t[:,0],t[:,2]-t[:,0],np.asarray(m.face_normals,float),1e-3); h=(co<-.85)
    ar=m.area/k
    out.append((c["ten"],c["nhom"],*(ar*(h&(g<x)).sum()/2 for x in(.1,.15,.25,.35)), float(np.percentile(g[h&(g<.6)],5)) if (h&(g<.6)).sum()>8 else None))
out.sort(key=lambda o:-o[3])
print("name class  slit area mm2 (one side) with width <0.1 <0.15 <0.25 <0.35 | narrowest 5%")
for o in out[:45]: print(o[0],o[1],*[round(x,1) for x in o[2:6]],"|",None if o[6] is None else round(o[6],2))

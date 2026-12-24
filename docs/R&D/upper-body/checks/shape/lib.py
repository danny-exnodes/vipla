"""Own library of the independent checker 'shape'. Reads only the frozen snapshot."""
import json, os, sys, numpy as np, psutil, trimesh, time
import manifold3d as m3
from pathlib import Path
HERE=Path(__file__).resolve().parent
SNAP=HERE.parents[1]/'snapshots'/'2-armour'
CACHE=HERE.parents[4]/'env'/'cache'/'upper-body'/'shape'
MAN=json.load(open(SNAP/'manifest.json',encoding='utf8'))
KIN=json.load(open(SNAP/'kinematics.json',encoding='utf8'))
ORD=json.load(open(SNAP/'build-order.json',encoding='utf8'))['order']
PARTS={p['name']:p for p in MAN['parts']}
UPPER=[p['name'] for p in MAN['parts'] if p['module'] in('torso','arm','head')]
BODY={q:n for n,v in KIN['bodies'].items() for q in v['parts']}
def nice(i=None):
    p=psutil.Process(); p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    if i is not None: p.cpu_affinity([ (2*i+4)%psutil.cpu_count() ])
def init(q):
    nice(q.get())
def pool(n=5):
    import multiprocessing as mp
    q=mp.Queue(); [q.put(i) for i in range(n)]
    return mp.Pool(n,init,(q,))
def tm(name):
    f=CACHE/(name+'.npz')
    if f.exists():
        z=np.load(f); return trimesh.Trimesh(z['v'],z['f'],process=False)
    t=trimesh.load(SNAP/'stl'/PARTS[name]['file'],process=False); t.merge_vertices(digits_vertex=6)
    np.savez(f,v=t.vertices,f=t.faces); return t
def to_m(t):
    return m3.Manifold(m3.Mesh64(np.asarray(t.vertices,dtype=np.float64),np.asarray(t.faces,dtype=np.uint64)))
_C={}
def mf(name):
    """manifold in world; R_ = mirrored"""
    if name in _C: return _C[name]
    if name.startswith('R_') and name not in PARTS: m=mf(name[2:]).mirror((1,0,0))
    else: m=to_m(tm(name))
    _C[name]=m; return m
def bb(m):
    b=m.bounding_box(); return np.array(b[:3]),np.array(b[3:])
def hit(a,b,ea=None):
    return a[0][0]<b[1][0] and b[0][0]<a[1][0] and a[0][1]<b[1][1] and b[0][1]<a[1][1] and a[0][2]<b[1][2] and b[0][2]<a[1][2]
from collections import OrderedDict
COARSE=None; _S=OrderedDict(); BOX=json.load(open(CACHE/'boxes.json')) if (CACHE/'boxes.json').exists() else {}
def sm(n):
    """simplified (0.003 mm) solid; at most 1.2 GB per process"""
    if n in _S: _S.move_to_end(n); return _S[n]
    if psutil.Process().memory_info().rss>1.2e9:
        while len(_S)>8: _S.popitem(last=False)
    if n.startswith('R_') and n not in PARTS: m=sm(n[2:]).mirror((1,0,0))
    else:
        z=np.load(CACHE/((COARSE or 's_')+n+'.npz')); m=m3.Manifold(m3.Mesh64(z['v'].astype(np.float64),z['f'].astype(np.uint64)))
    m.num_tri(); _S[n]=m; return m
def near(names,cands,far=5.0):
    B=np.array([BOX[n] for n in names]); lo=B[:,0].min(0)-far; hi=B[:,1].max(0)+far; out=[]
    for c in cands:
        b=np.array(BOX[c])
        if hit((lo,hi),b):
            x=sm(c)
            if x.num_tri()>3000 and np.any((b[1]-b[0])>(hi-lo)*1.3):
                x=x^m3.Manifold.cube((hi-lo).tolist()).translate(lo.tolist())
                if x.is_empty(): continue
            x.num_tri(); out.append((c,x,bb(x)))
    return out
FIRST={}
for _i,_s in enumerate(ORD):
    for _p in _s['parts']: FIRST.setdefault(_p,_i)
def standing(i):
    """everything that stands when step i (0-based) starts: earlier steps, their mirror images, the pelvis and the bench bases of the same module (parts that first appear inside a later big sub-assembly)"""
    mv=set(ORD[i]['parts']); mod=PARTS[ORD[i]['parts'][0]]['module'] if ORD[i]['parts'][0] in PARTS else None
    done={p for p,k in FIRST.items() if k<i}
    base={p for p,k in FIRST.items() if k>i and len(ORD[k]['parts'])>=4 and p in PARTS and PARTS[p]['module']==mod and 'Feetech' not in PARTS[p]['what'] and not any(p in q['parts'] for q in ORD[:k])}
    base={p for p in base if mv<=set(ORD[FIRST[p]]['parts'])}; done|=base
    done|={'R_'+p for p in done if p in PARTS and PARTS[p]['copies']==2}
    if i>=138: done.add('pelvis_frame')
    return sorted(done-mv-{'R_'+p for p in mv}), sorted(base)

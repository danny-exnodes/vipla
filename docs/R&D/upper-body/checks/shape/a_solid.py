import re,collections
from lib import *
def one(n):
    t0=time.time(); r=dict(name=n)
    raw=trimesh.load(SNAP/'stl'/PARTS[n]['file'],process=False); r['tri']=len(raw.faces)
    t=tm(n)
    e=np.sort(t.edges,axis=1); _,c=np.unique(e,axis=0,return_counts=True)
    r['open_edges']=int((c==1).sum()); r['odd']=int((c>2).sum())
    r['watertight']=bool(t.is_watertight); r['winding']=bool(t.is_winding_consistent)
    try: m=to_m(t); r['status']='NoError'; r['vol']=float(m.volume()); r['solids']=len(m.decompose())
    except Exception as ex: r['status']=str(ex); r['vol']=float(t.volume); r['solids']=-1
    r['tvol']=float(t.volume)
    cc=trimesh.graph.connected_components(t.face_adjacency,nodes=np.arange(len(t.faces)),min_len=1)
    b=[]
    for c in cc:
        s=trimesh.Trimesh(t.vertices,t.faces[c],process=False); b.append(round(float(s.volume),4))
    r['shells']=sorted(b,key=lambda x:-abs(x))[:12]; r['nshell']=len(b)
    r['hollow']=[x for x in b if x<0]
    r['ext']=[round(float(x),1) for x in t.extents]
    r['deg']=int((t.area_faces<1e-9).sum()); r['s']=round(time.time()-t0,1)
    return r
if __name__=='__main__':
    nice()
    # planted faults
    bx=trimesh.creation.box((10,10,10)); inn=trimesh.creation.box((4,4,4)); inn.invert()
    h=trimesh.util.concatenate([bx,inn]); m=to_m(h)
    cc=[round(trimesh.Trimesh(h.vertices,h.faces[c],process=False).volume,2) for c in trimesh.graph.connected_components(h.face_adjacency,nodes=np.arange(len(h.faces)))]
    print('PLANTED hollow box: shells',cc,'manifold',m.status(),m.volume())
    op=trimesh.Trimesh(bx.vertices,bx.faces[1:],process=False); print('PLANTED open box watertight:',op.is_watertight)
    a=m3.Manifold.cube((10,10,10)); c=m3.Manifold.cube((10,10,10)).translate((9.9,0,0)); print('PLANTED clash 10 mm3:',(a^c).volume())
    with pool(5) as p: R=list(p.imap_unordered(one,UPPER,chunksize=2))
    json.dump(R,open(HERE/'a_solid.json','w'),indent=0)
    print(len(R),'files; tri',sum(r['tri'] for r in R),'max',max(r['tri'] for r in R))
    for r in sorted(R,key=lambda r:r['name']):
        if not r['watertight'] or not r['winding'] or r['status']!='NoError' or r['nshell']!=1 or r['vol']<=0 or r['hollow'] or r['solids']!=1: print(r)
    print('largest:',sorted([(max(r['ext']),r['name'],r['ext']) for r in R],reverse=True)[:6])
    print('smallest vol:',sorted([(round(r['vol'],2),r['name']) for r in R])[:8]); print('degenerate:',[(r['name'],r['deg']) for r in R if r['deg']])

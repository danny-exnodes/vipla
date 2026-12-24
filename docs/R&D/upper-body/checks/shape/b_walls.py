from lib import *
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
LIM=0.6
def thin(t,m,dens=6.0,cap=60000,seed=1):
    A=t.area; N=int(min(cap,max(3000,A*dens))); a=A/N
    rng=np.random.default_rng(seed); ar=t.area_faces; f=rng.choice(len(ar),N,p=ar/ar.sum())
    r1,r2=np.sqrt(rng.random(N)),rng.random(N); T=t.triangles[f]
    P=(1-r1)[:,None]*T[:,0]+(r1*(1-r2))[:,None]*T[:,1]+(r1*r2)[:,None]*T[:,2]; n=t.face_normals[f]
    d=np.full(N,9.); c=np.zeros(N)
    for i in range(N):
        o=P[i]-n[i]*2e-4; e=P[i]-n[i]*LIM
        h=m.ray_cast(o.tolist(),e.tolist())
        for q in h:
            nn=np.array(q.normal); k=float(nn@(-n[i]))
            if k>0: d[i]=np.linalg.norm(np.array(q.position)-P[i]); c[i]=k; break
    sheet=(d<LIM-0.005)&(d>0.005)&(c>0.94); wedge=(d<LIM-0.005)&~sheet
    out=[]
    if sheet.any():
        S=P[sheet]; R=cKDTree(P[~sheet]); far=R.query(S)[0]
        rad=2.2*np.sqrt(a/np.pi)*1.6; g=cKDTree(S).sparse_distance_matrix(cKDTree(S),rad); k,l=connected_components(g,directed=False)
        for j in range(k):
            w=l==j
            if w.sum()<4: continue
            out.append(dict(area=round(float(w.sum()*a/2),2),min=round(float(np.percentile(d[sheet][w],5)),3),med=round(float(np.median(d[sheet][w])),3),half_width=round(float(far[w].max()),2),at=S[w][np.argmax(far[w])].round(1).tolist(),ext=np.ptp(S[w],axis=0).round(1).tolist()))
    out.sort(key=lambda q:-q['area']*min(q['half_width'],1.0))
    return out,round(float(sheet.sum()*a/2),2),round(float(wedge.sum()*a),2)
def one(n):
    t=tm(n); m=mf(n); o,s,w=thin(t,m); return dict(name=n,sheets=o[:8],sheet_area=s,wedge_area=w)
if __name__=='__main__':
    nice()
    pl=trimesh.boolean.union([trimesh.creation.box((10,10,6)),trimesh.creation.box((10,10,0.45),transform=trimesh.transformations.translation_matrix((9.9,0,0)))],engine='manifold')
    print('PLANTED sheet 0.45 of 99 mm2:',thin(pl,to_m(pl)))
    names=[n for n in UPPER if 'Feetech' not in PARTS[n]['what'] and not PARTS[n]['what'].startswith(('steel','alumin'))]
    names.sort(key=lambda n:-tm(n).area)
    with pool(5) as p: R=list(p.imap_unordered(one,names,chunksize=1))
    json.dump(R,open(HERE/'b_walls.json','w'),indent=0)
    L=sorted([(q['area']*min(q['half_width'],1.0),r['name'],q) for r in R for q in r['sheets']],key=lambda x:-x[0])
    print(len(R),'resin parts')
    for x in L[:45]: print(x[1],x[2])
    print('by smallest median:'); 
    for x in sorted([x for x in L if x[2]['area']>0.5 and x[2]['half_width']>0.25],key=lambda x:x[2]['med'])[:15]: print(x[1],x[2])

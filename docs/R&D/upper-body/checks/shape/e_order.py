"""replays every step that touches the upper body with my own collision test (both sides present)"""
from lib import *
from d_pull import mat,ALL
from scipy.spatial.transform import Rotation as Ro
SS=[0.1,0.25,0.5,0.9,1.4,2,3,4.5,6.5,9,12,16,21,28,38,52,75,110,170]
J=KIN['joints']
def below(body):
    s={body}; ch=True
    while ch:
        ch=False
        for j in J.values():
            if j['parent'] in s and j['child'] not in s: s.add(j['child']); ch=True
    for a,b in KIN.get('carried',{}).items():
        if b in s: s.add(a)
    return s
def posed(n,pose):
    m=sm(n)
    if not pose: return m
    for j,a in pose.items():
        jj=J[j]; r=n[2:] if n.startswith('R_') else n
        if BODY.get(r) in below(jj['child']):
            p=np.array(jj['point'],float); x=np.array(jj['axis'],float); x/=np.linalg.norm(x); sg=1
            if n.startswith('R_') and PARTS.get(r,{}).get('copies')==2 and abs(p[0])>1e-6: p[0]*=-1; x[0]*=-1; sg=-1
            m=m.transform(mat(x*a*sg,p,np.zeros(3)))
    return m
def one(i):
    t0=time.time(); s=ORD[i]; mv=s['parts']; ag=s.get('against'); st=[p for p in (ag if ag else standing(i)[0]) if p not in mv]
    pose=s.get('pose_deg') or {}
    if 'way_out_world' in s: d=np.array(s['way_out_world'],float); d/=np.linalg.norm(d); W=[np.c_[np.eye(3),d*x] for x in SS]; lab=SS
    else:
        W=[np.array(x,float).reshape(4,4)[:3] for x in s['path']]
        V=[W[0]]
        for a,b in zip(W,W[1:]):
            dr=Ro.from_matrix(b[:,:3]@a[:,:3].T).as_rotvec(); k=int(np.clip(np.ceil(np.linalg.norm(b[:,3]-a[:,3])/0.4),1,40))
            k=k if np.linalg.norm(dr)<1e-6 else 1
            V+=[np.c_[a[:,:3],a[:,3]+(b[:,3]-a[:,3])*(j/k)] if j<k else b for j in range(1,k+1)]
        W=V; lab=list(range(len(W)))
        l=W[-1][:,3]-W[-2][:,3] if len(W)>1 else np.zeros(3)
        if np.linalg.norm(l)>1e-6:
            l/=np.linalg.norm(l); 
            for x in (5,15,40,90,160): q=W[len(lab)-1].copy(); q[:,3]+=l*x; W.append(q)
        lab=list(range(len(W)))
    # swept box to choose neighbours
    mm=[(p,posed(p,pose)) for p in mv]; base=0; rec={}; worst=0
    def tb(m,w):
        l,h=bb(m); C=np.array([[x,y,z] for x in (l[0],h[0]) for y in (l[1],h[1]) for z in (l[2],h[2])])@w[:,:3].T+w[:,3]; return C.min(0),C.max(0)
    TB=[tb(m,w) for w in W for _,m in mm]; sb=[]
    for p in st:
        if pose: x=posed(p,pose); bx=bb(x)
        else: x=None; bx=np.array(BOX[p]); bx=(bx[0],bx[1])
        if any(hit(t,bx) for t in TB):
            x=x or sm(p); x=x.simplify(0.008) if x.num_tri()>30000 else x; sb.append((p,x,bx))
    mm=[(p,m.simplify(0.008) if m.num_tri()>30000 else m) for p,m in mm]
    for w,l in zip(W,lab):
        for p,m in mm:
            q=m.transform(w); b=bb(q)
            for n,x,bx in sb:
                if hit(b,bx):
                    v=(q^x).volume()
                    if v>0.02:
                        k=(p,n); 
                        if k not in rec or v>rec[k][0]: rec[k]=(round(v,3),l)
    return dict(i=i+1,step=s['step'],parts=len(mv),standing=len(st),hits=sorted([(v[0],v[1],k[0],k[1]) for k,v in rec.items()],reverse=True)[:6],snap=[(q['part'],q['hook'],q['strain_percent']) for q in s.get('snap',[])],press=s.get('press_fit'),group=s.get('group'),s=round(time.time()-t0,1))
if __name__=='__main__':
    nice()
    J0=[i for i,s in enumerate(ORD) if any(p in UPPER for p in s['parts']) and (len(sys.argv)<2 or 'path' in s)]
    R=[]
    with pool(5) as p:
        for r in p.imap_unordered(one,sorted(J0,key=lambda i:-len(ORD[i]['parts'])),chunksize=1):
            R.append(r); print(r['i'],r['s'],file=sys.stderr,flush=True)
    R.sort(key=lambda r:r['i']); json.dump(R,open(HERE/('e_order.json' if len(sys.argv)<2 else 'e_paths.json'),'w'),indent=0,default=float)
    print(len(R),'steps')
    for r in R:
        f='' if not r['hits'] else ('snap' if r['snap'] else 'NO SNAP DECLARED')
        if f: print(r['i'],r['group'],'|',r['step'][:70],'|',f,r['press'] or '',r['hits'][:4])

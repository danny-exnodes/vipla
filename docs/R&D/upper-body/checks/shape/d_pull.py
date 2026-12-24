import itertools
from lib import *
from scipy.spatial.transform import Rotation as Ro
S=[0.05,0.1,0.2,0.3,0.45,0.6,0.8,1.1,1.5,2.0,2.8,4.0]
D26=np.array([v for v in itertools.product((-1,0,1),repeat=3) if any(v)],float); D26/=np.linalg.norm(D26,axis=1)[:,None]
RV=[np.zeros(3)]+[s*a*np.eye(3)[i] for a in (1.5,3) for i in range(3) for s in (1,-1)]
WAY={}
for s in ORD:
    for p in s['parts']:
        if len(s['parts'])<=5 or p not in WAY:
            if 'way_out_world' in s: WAY[p]=np.array(s['way_out_world'])/np.linalg.norm(s['way_out_world'])
            elif s.get('path'):
                M=np.array(s['path'][min(3,len(s['path'])-1)]).reshape(4,4); WAY.setdefault(p,None)
def mat(rv,c,t):
    R=Ro.from_rotvec(np.radians(rv)).as_matrix(); return np.c_[R,c-R@c+t]
def ov(m,T,mates,stop=9e9):
    q=m.transform(T); b=bb(q); v=0; who={}
    for n,x,bx in mates:
        if hit(b,bx):
            w=(q^x).volume()
            if w>1e-4: who[n]=w; v+=w
            if v>stop: break
    return v,who
def pull(m,mates,rest,d,turns,c,cap=0.5):
    """largest over the way of the smallest overlap over the turns"""
    worst=0; w=None; at=0
    for s in (S if len(turns)==1 else S[1::2]):
        best=9e9
        for rv in turns:
            v,who=ov(m,mat(rv,c,d*s),mates,stop=best+rest)
            v=max(0,v-rest)
            if v<best: best=v; bw=who
            if best<=worst: break
        if best>worst: worst=best; w=max(bw,key=bw.get) if bw else None; at=s
        if worst>cap: break
    return worst,w,at
ALL=[n for n in PARTS if n!='stand_plug']; ALL+=['R_'+n for n in ALL if PARTS[n]['copies']==2]
def one(n):
    import lib; lib.COARSE='c_'
    t0=time.time(); m=sm(n); mates=near([n],[x for x in ALL if x!=n]); b=bb(m); c=(b[0]+b[1])/2
    rest,_=ov(m,mat(np.zeros(3),c,np.zeros(3)),mates)
    dirs=[(str([float(q) for q in d.round(2)]),d) for d in D26]
    if WAY.get(n) is not None: dirs.append(('way',WAY[n]))
    r=[(k,)+pull(m,mates,rest,d,[np.zeros(3)],c)+(d,) for k,d in dirs]; r.sort(key=lambda x:x[1])
    tr=[]
    for x in [y for y in r if y[0]=='way']+[y for y in r if y[0]!='way'][:2]:
        v=pull(m,mates,rest,x[4],RV,c,cap=0.3); tr.append((x[0],round(v[0],3),v[1],v[2]))
    tr.sort(key=lambda x:x[1])
    return dict(name=n,rest=round(rest,3),straight=[(x[0],round(x[1],3),x[2],x[3]) for x in r[:4]],way=[(round(x[1],3),x[2],x[3]) for x in r if x[0]=='way'],turned=tr,s=round(time.time()-t0,1))
if __name__=='__main__':
    nice(); import sys
    # planted: peg in hole without barb falls out; with barb does not; clash seen
    pl=m3.Manifold.cube((10,10,4),True)-m3.Manifold.cylinder(20,1.55,1.55,48,True); pe=m3.Manifold.cylinder(6,1.5,1.5,48,True).translate((0,0,1))+m3.Manifold.cube((6,6,1),True).translate((0,0,2.6)); ba=pe+m3.Manifold.cylinder(0.4,1.7,1.7,48,True).translate((0,0,-2.25))
    z=np.zeros(3)
    for nm,q in (('no barb',pe),('barb',ba)): print('PLANTED',nm,pull(q,[('plate',pl,bb(pl))],0,np.array([0,0,1.]),RV,z))
    print('PLANTED clash 0.2 mm plate',ov(pe,mat(z,z,np.array([0,0,-.2])),[('plate',pl,bb(pl))])[0])
    names=[n for n in UPPER if 'Feetech' not in PARTS[n]['what']]
    names.sort(key=lambda n:-PARTS[n].get('triangles',len(tm(n).faces)))
    with pool(5) as p:
        R=[]
        for r in p.imap_unordered(one,names,chunksize=1):
            R.append(r); json.dump(R,open(HERE/'d_pull.json','w'),indent=0,default=float)
    for r in sorted(R,key=lambda r:r['turned'][0][1] if r['turned'] else 0): print(r['name'],PARTS[r['name']]['kind'],'rest',r['rest'],'straight',r['straight'][:2],'way',r['way'],'turned',r['turned'][:2],r['s'])

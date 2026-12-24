from lib import *
from d_pull import ALL
def frame(d):
    d=np.array(d,float); d/=np.linalg.norm(d); a=np.eye(3)[np.argmin(abs(d))]; u=np.cross(a,d); u/=np.linalg.norm(u); return np.array([u,np.cross(d,u),d])
def comps(sec,amin=0.03):
    return [c for c in sec.decompose() if c.area()>amin] if sec.area()>amin else []
def pts(c): return np.vstack(c.to_polygons())
def cen(c):
    s=0;w=0
    for p in c.to_polygons():
        q=np.roll(p,-1,0); x=p[:,0]*q[:,1]-q[:,0]*p[:,1]; w+=x.sum()/2; s=s+((p+q)*x[:,None]).sum(0)/6
    return s/w
def dist(c,p):
    return np.linalg.norm(cen(c)-p)
def cut(m,c,r,z0,z1): return m^m3.Manifold.cylinder(z1-z0,r,r,64).translate((c[0],c[1],z0))
def pegs(part,mates,d):
    R=frame(d); T=np.c_[R,np.zeros(3)]; q=part.transform(T); M=[(n,x.transform(T)) for n,x,b in mates]; M=[(n,x,bb(x)) for n,x in M]
    P=[]
    for s in np.arange(0.1,3.01,0.15):
        w=q.translate((0,0,s)); b=bb(w)
        for n,x,bx in M:
            if not hit(b,bx): continue
            o=w^x
            if o.volume()<0.004: continue
            for c in o.decompose():
                if c.volume()<0.002: continue
                l,h=bb(c); e=(l+h)/2; P.append([e[0],e[1],e[2]-s,c.volume(),l[2]-s,h[2]-s,n])
    G=[]
    for p in sorted(P,key=lambda p:-p[3]):
        for g in G:
            if np.hypot(p[0]-g[0][0],p[1]-g[0][1])<3.4: g.append(p); break
        else: G.append([p])
    out=[]
    for g in G:
        r=dict(mate=g[0][6],overlap=round(g[0][3],3)); xy=np.array([g[0][0],g[0][1]]); zb=g[0][2]
        try:
            f=cut(q,xy,3.4,zb-3,zb+9); sec=f.slice(zb); cs=sorted(comps(sec),key=lambda c:dist(c,xy))
            if len(cs)<2: r['note']='not split at barb'; r['at']=(R.T@np.r_[xy,zb]).round(1).tolist(); out.append(r); continue
            a,b=cs[0],min(cs[1:],key=lambda c:dist(c,cen(cs[0]))); ca,cb=cen(a),cen(b); c0=(ca+cb)/2; u=(ca-cb)/np.linalg.norm(ca-cb)
            allp=np.vstack([pts(a),pts(b)])-c0; rb=np.abs(allp@u).max(); gap=(pts(a)@u).min()-(pts(b)@u).max()
            r['at']=(R.T@np.r_[c0,zb]).round(1).tolist(); r['barb_d']=round(2*rb,2); r['slot']=round(float(gap),2)
            mm=[(x^m3.Manifold.cylinder(12,4.5,4.5,48).translate((c0[0],c0[1],zb-4))) for n,x,bx in M if hit((np.r_[c0-4,zb-4],np.r_[c0+4,zb+8]),bx)]; mm=[x for x in mm if not x.is_empty()]
            H=[]
            for k,(cc,c1) in enumerate(((a,ca),(b,cb))):
                sg=1 if k==0 else -1; w=c1.copy(); A=[]; F=[]; root=None
                rs=np.abs(allp@u).max()+0.12; g2=cut(f,c0,rs,zb-3,zb+9)
                for z in np.arange(zb,zb+8.5,0.05):
                    k2=comps(g2.slice(z)); 
                    if not k2: root=z; break
                    h=min(k2,key=lambda c:dist(c,w)); other=[c for c in k2 if dist(c,w-sg*u*np.linalg.norm(ca-cb))<0.6]
                    p=pts(h); 
                    if (p@u*sg).min()<c0@u*sg-0.05: root=z; break
                    A.append(h.area()); 
                    if len(A)>12 and h.area()>1.2*np.median(A[8:]): root=z; break
                    w=cen(h); q1=(p-w)@u; F.append((np.ptp(q1),np.abs(q1).max()))
                L=(root if root else zb+8.5)-zb; mid=F[min(len(F)-1,max(6,len(F)//2))]
                # bend needed: slab of the barb pushed to the slot
                hb=[c for c in comps(f.slice(zb))]; lo=c0+u*sg*50; pl=f.trim_by_plane((0,0,1),zb-0.5).trim_by_plane((0,0,-1),-(zb+0.35)).trim_by_plane((sg*u[0],sg*u[1],0),float(sg*u@c0)); pl=cut(pl,c0,rb+0.1,zb-1,zb+1)
                def free(y):
                    for s in np.arange(0.05,4.5,0.1):
                        w2=pl.translate((-sg*u[0]*y,-sg*u[1]*y,s))
                        if sum((w2^x).volume() for x in mm)>0.002: return False
                    return True
                hi_=next((y for y in np.arange(0,0.45,0.01) if free(y)),9.9)
                H.append(dict(L=round(float(L),2),t=round(float(mid[0]),2),c=round(float(mid[1]),3),bend=round(hi_,3),strain=round(100*3*mid[1]*hi_/L**2,2),strain_rect=round(100*1.5*mid[0]*hi_/L**2,2)))
            r['half']=H; r['strain']=max(h['strain'] for h in H); r['closes']=bool(H[0]['bend']+H[1]['bend']>gap+0.005)
        except Exception as ex: r['note']='ERR '+repr(ex)
        out.append(r)
    return out
def one(i):
    s=ORD[i]; t0=time.time()
    if 'way_out_world' in s: d=s['way_out_world']
    else:
        P=[np.array(x,float).reshape(4,4) for x in s['path']]; d=next((p[:3,3] for p in P if np.linalg.norm(p[:3,3])>0.3),None)
        if d is None: return i,[]
    out=[]
    for n in sorted({q['part'] for q in s.get('snap',[]) if 'peg' in q['hook']}):
        cand=s.get('against') or standing(i)[0]
        mates=near([n],[x for x in cand if x!=n and x not in s['parts']],far=4)
        out.append(dict(step=i+1,part=n,said=[(q['bend_mm'],q['strain_percent']) for q in s['snap'] if q['part']==n],hook=[q['hook'] for q in s['snap'] if q['part']==n],pegs=pegs(mf(n),mates,d),s=round(time.time()-t0,1)))
    return i,out
if __name__=='__main__':
    nice()
    # planted: peg 3.0, slot 0.8, barb 0.1, length 4 on a plate; hand value 3*c*y/L2
    pe=m3.Manifold.cylinder(8,1.5,1.5,64)+(m3.Manifold.cylinder(0.4,1.6,1.6,64)^m3.Manifold.cube((1.2,9,9),True)).translate((0,0,0.8)); pe-=m3.Manifold.cube((4,0.8,10),True); pe+=m3.Manifold.cube((8,8,2),True).translate((0,0,6))
    pl=m3.Manifold.cube((9,9,3.4),True).translate((0,0,3.0))-m3.Manifold.cylinder(9,1.5,1.5,64)
    print('PLANTED peg (slot from 0 to 5, plate from 5): ',pegs(pe,[('plate',pl,bb(pl))],(0,0,1)))
    J=[i for i,s in enumerate(ORD) if any('peg' in q['hook'] and q['part'] in UPPER for q in s.get('snap',[]))]
    with pool(5) as p: R=[o for i,x in p.imap_unordered(one,J,chunksize=1) for o in x]
    R.sort(key=lambda r:r['step']); json.dump(R,open(HERE/'c_pegs.json','w'),indent=0,default=float)
    n=0
    for r in R:
        ok=[p for p in r['pegs'] if 'strain' in p]; n+=len(ok)
        print(r['step'],r['part'],r['hook'],'said',r['said'],'found',len(ok),'worst',max([p['strain'] for p in ok],default=None),'L',[h['L'] for p in ok for h in p['half']],'bend',[h['bend'] for p in ok for h in p['half']],'other',[(p.get('note'),p.get('at'),p['overlap']) for p in r['pegs'] if 'strain' not in p][:4])
    print('pegs',n)
    for r in R:
        for p in r['pegs']:
            if p.get('strain',0)>4: print('OVER 4:',r['step'],r['part'],p)

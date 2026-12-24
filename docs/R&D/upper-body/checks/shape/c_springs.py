"""free length, thickness and strain of the other springs, from slices of the saved STL"""
from c_pegs import *
nice()
def beam(n,p,ax,u,z1,step=0.1,r=3.0,half=None):
    """slice part n perpendicular to ax starting at world point p (on the hook), going z1 mm along ax; follow the piece nearest p; thickness along u"""
    ax=np.array(ax,float); ax/=np.linalg.norm(ax); u=np.array(u,float); u-=ax*(u@ax); u/=np.linalg.norm(u); R=np.array([u,np.cross(ax,u),ax]); q=mf(n).transform(np.c_[R,np.zeros(3)]); c=R@np.array(p,float); w=c[:2].copy(); o=[]
    q=q^m3.Manifold.cube((2*r+6,2*r+6,z1+4)).translate((c[0]-r-3,c[1]-r-3,c[2]-2))
    for s in np.arange(0,z1,step):
        k=comps(q.slice(c[2]+s))
        if not k: o.append((round(float(s),1),None)); continue
        h=min(k,key=lambda a:dist(a,w)); w=cen(h); P=pts(h); o.append((round(float(s),1),len(k),round(float(np.ptp(P[:,0])),2),round(float(np.abs(P[:,0]-w[0]).max()),2),round(float(np.ptp(P[:,1])),2),round(float(h.area()),2)))
    return o
def places(i,part,mate,W=None):
    s=ORD[i]; d=np.array(s.get('way_out_world',[0,0,0]),float); M=mf(mate); best=None
    mv=[d*x for x in np.arange(0.1,9,0.2)] if d.any() else [np.array(x).reshape(4,4)[:3,3] for x in s['path']]
    for v in mv:
        x=mf(part).translate(np.asarray(v).tolist())^M; 
        if best is None or x.volume()>best[0]: best=(x.volume(),v,x)
    return round(best[0],3),np.round(best[1],2).tolist(),[(np.round(bb(c)[0]-best[1],2).tolist(),np.round(bb(c)[1]-best[1],2).tolist()) for c in best[2].decompose() if c.volume()>0.01]
if __name__=='__main__':
    for i,a,b in ((164,'t_waist_ring','pelvis_frame'),(203,'a_wrist_post','a_forearm'),(213,'a_hand','a_wrist_post'),(211,'a_twist_clip','a_arm_lower'),(174,'t_hose_sleeve','t_waist_hose'),(246,'h_rear_vent','h_rear_panel')):
        print(i+1,a,b,places(i,a,b))
    for sx in (1,-1): print('waist ring leg',sx,beam('t_waist_ring',(sx*7.9,9,277.4),(0,0,1),(1,0,0),9,0.5))

"""Tìm bảng SHIN gần concept nhất mà khung vẫn đủ chỗ. Hệ chân (w, y, z) như leg2.py. Chỉ đọc STL trong leg2_L.
Concept đọc từ side2 (y) và back (w), tỉ lệ 3,34 px/mm = khoảng cách đĩa gối - đĩa cổ chân ứng với 102,7 mm."""
import sys,json,numpy as np,trimesh
from scipy.optimize import minimize
import scipy.ndimage as nd
sys.path[:0]=["docs/vipla/tools/armor-modules","docs/vipla/tools/frame"]
import leg_modules as L1
J={j["name"]:L1.Joint(j) for j in json.load(open("docs/vipla/frames/VPII/joints.json",encoding="utf-8"))["joints"]}
K=J["knee_L"]; R=np.stack([K.a,K.f,K.u]); D="docs/vipla/armors/Tusker/vpii-modular/leg2_L/"
P=[]
for n in("f_shin","f_aservo0","f_aservo1","f_arod0","f_arod1","f_ahorn0","f_ahorn1"):
    m=trimesh.load(D+n+".stl"); P.append((np.vstack([m.vertices,trimesh.sample.sample_surface(m,25000,seed=1)[0]])-K.c)@R.T)
P=np.vstack(P)
Zc=np.array([-96,-90,-84,-74,-62,-50,-38,-27])
CF=np.array([2.0,3.0,0.9,-0.6,0.1,1.7,5.0,8.0]); CB=np.array([-29.8,-29.8,-29.0,-28.8,-30.6,-34.3,-35.9,-34.0]); CH=np.array([12.3,12.3,12.3,12.6,14.8,17.9,18.9,18.2])
NOW=[[-112,-104,-96,-90,-84,-74,-62,-50,-38,-27,-16,-4,8],[3.4,3.0,1.6,-1.4,-4.0,-3.4,3.2,7.2,9.8,13.0,17.2,20.4,22],[-38.4,-38.2,-37.6,-36.6,-36.2,-36.6,-37.5,-38.6,-39.4,-39.0,-36.5,-32.5,-28],[16.9,16.8,16.4,15.4,14.8,15.6,17.6,18.9,19.2,18.8,18.2,18.0,18.0],[2.5,2.5,2.5,2.5,2.5,2.6,3.0,3.2,3.2,3.0,3.1,3.2,3.2]]
def margin(q,f,b,h,n):
    c,hd=(f+b)/2,(f-b)/2; F=lambda w,y:(np.maximum(abs(w)/h,1e-3)**n+np.maximum(abs(y-c)/hd,1e-3)**n)**(1/n)-1
    e,v=1e-3,F(q[:,0],q[:,1]); return -(v/np.hypot((F(q[:,0]+e,q[:,1])-v)/e,(F(q[:,0],q[:,1]+e)-v)/e))
def table(T,z):
    g=np.linspace(-130,20,1501); return [np.interp(z,g,nd.gaussian_filter1d(np.interp(g,T[0],v),35,mode="nearest")) for v in T[1:]]
def report(T,name):
    print(name); 
    for z in range(-96,-18,6):
        q=P[abs(P[:,2]-z)<1.5]; f,b,h,n=[float(v) for v in table(T,z)]; m=margin(q,f,b,h,n).min(); print(f"  z {z:4d}: trước {f:5.1f} sau {b:6.1f} nửa ngang {h:5.1f} sâu {f-b:5.1f} | chỗ nhỏ nhất cho giáp {m:5.2f} mm")
if __name__=="__main__":
    report(NOW,"HIỆN TẠI")
    out={}
    for tag,need in(("hai lớp cả ống",lambda z:3.25),("hai lớp trên z=-58, một lớp dưới",lambda z:3.25 if z>-58 else 1.85)):
        rows=[]
        for z,cf,cb,ch in zip(Zc,CF,CB,CH):
            q=P[abs(P[:,2]-z)<6]; best=None
            for n in(2.3,2.5,2.8,3.2):
                r=minimize(lambda v:abs(v[0]-cf)+abs(v[1]-cb)+1.6*abs(v[2]-ch)+400*max(0,need(z)-margin(q,*v,n).min())+.8*(n-2.3),[cf+4,cb-4,ch+3],method="Nelder-Mead",options=dict(maxiter=900,xatol=.02,fatol=.01))
                if best is None or r.fun<best[0]: best=(r.fun,*r.x,n)
            rows.append(best[1:])
        rows=np.array(rows); print("\n"+tag); 
        for z,r,cf,cb,ch in zip(Zc,rows,CF,CB,CH): print(f"  z {z}: trước {r[0]:5.1f} ({cf}) sau {r[1]:6.1f} ({cb}) nửa ngang {r[2]:5.1f} ({ch}) mũ {r[3]} | sâu {r[0]-r[1]:.1f} ({cf-cb:.1f})")
        out[tag]=rows.round(2).tolist()
    json.dump(out,open("docs/R&D/figures/leg-concept-match/solve_shin.json","w",encoding="utf-8"),ensure_ascii=False)

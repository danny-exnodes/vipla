import sys;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import zone_pelvis as zp,kit,score,numpy as np
from PIL import Image
O="D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/"
def shade(items,az,el,c,scale,size,persp=900.):
    a,e=np.radians(az),np.radians(el);f=np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),-np.sin(e)]);f=-np.array([np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)])
    r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);u=np.cross(r,f);C=np.array(c,float)-f*persp
    K=np.array([[scale*persp,0,size[0]/2],[0,-scale*persp,size[1]/2],[0,0,1.]]);Rt=np.c_[np.stack([r,u,f]),-np.stack([r,u,f])@C];M=K@Rt
    V=np.concatenate([v for v,t,c in items]);o=np.cumsum([0]+[len(v) for v,t,c in items]);T=np.concatenate([t+k for (v,t,c),k in zip(items,o)]).astype(np.int32);col=np.concatenate([np.repeat([c],len(t),0) for v,t,c in items]).astype(float)
    ib,zb=score._raster(V,T,M,0,0,size[0],size[1]); q=V[T];n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
    L=np.array(-f*.55+u*.7-r*.35);L/=np.linalg.norm(L);s=np.abs(n@L)*.75+.3;im=np.full((*ib.shape,3),(70,76,86),float);g=ib>=0;im[g]=np.clip(col[ib[g]]*s[ib[g],None],0,255)
    return np.array(Image.fromarray(im.astype(np.uint8)).resize((size[0]//2,size[1]//2),Image.LANCZOS))
C={**kit.COLOURS,"black":(60,60,66)}
def it(m,mir=False,d=(0,0,0)):
    v=np.asarray(m.v,float).copy();t=np.asarray(m.t)
    if mir: v[:,0]*=-1;t=t[:,::-1];d=(-d[0],d[1],d[2])
    return (v+np.array(d),t,C[m.colour])
if __name__=="__main__":
    M=kit.load(O+"stl");L,pt=zp.leg_meshes();F=zp.frame_meshes(); al=[*M.values(),*F.values(),pt,*[m for n,m in L.items() if m.v[:,2].max()>200]]
    A=[it(m) for m in al]+[it(m,True) for m in al if m.v[:,0].max()<=1]
    S=(1500,1200); row=[shade(A,az,el,(0,3,252),10.5,S) for az,el in((-32,8),(-90,5),(180,5),(-140,25))]
    Image.fromarray(np.concatenate([np.concatenate(row[:2],1),np.concatenate(row[2:],1)],0)).save(O+"assembled.png")
    Q=kit.load(O+"print"); ex=dict(belt_white=(-30,0,28),belt_gold=(-38,0,0),belt_liner=(-12,0,8),crotch_plate=(0,46,-16),front_cover=(0,20,-8),rear_plate=(0,-34,0),stand_plug=(0,-56,0),buttock_shell=(-22,-34,-30),buttock_rim=(-12,-16,-22),hip_drum=(-30,14,-26),crotch_strut=(-8,40,14))
    B=[it(m,False,ex[n]) for n,m in Q.items()]+[it(m,True,ex[n]) for n,m in Q.items() if m.v[:,0].max()<=1]
    row=[shade(B,az,el,(0,3,250),6.2,S) for az,el in((-32,15),(148,15),(-90,5),(200,-20))]
    Image.fromarray(np.concatenate([np.concatenate(row[:2],1),np.concatenate(row[2:],1)],0)).save(O+"exploded.png")
    import frame_pelvis as fp
    def ps(m,p,r):
        M_=fp.Mr(r) if m.link=="yoke" else fp.Mr(r)@fp.Mp(p) if m.link in("flange","thigh") else np.eye(4)
        v,t,c=it(m); return (v@M_[:3,:3].T+M_[:3,3],t,c)
    al=[m for m in al if m.name not in("pitch_horn","pitch_link","pitch_crank_pin","roll_link","roll_horn","roll_crank_pin")]
    for m in al:
        if m.name in L or m.name=="paint_inner_black": m.link="thigh"
    mi=lambda q:(q[0]*[-1,1,1],q[1][:,::-1],q[2])
    row=[]
    for (pl,rl),(pr,rr),az,el in(((45,0),(-10,0),-32,8),((0,20),(0,20),-20,5),((45,20),(0,0),-60,10),((-10,0),(-10,20),165,8)):
        A=[ps(m,pl,rl) for m in al]+[mi(ps(m,pr,rr)) for m in al if m.v[:,0].max()<=1]; row.append(shade(A,az,el,(0,3,245),8.,S))
    Image.fromarray(np.concatenate([np.concatenate(row[:2],1),np.concatenate(row[2:],1)],0)).save(O+"poses.png")

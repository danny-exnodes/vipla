"""swept volume (0.5 mm voxels -> signed distance) of the moving bodies: in pelvis frame (pitch+roll) and yoke frame (pitch only)"""
import sys,glob,os; sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/tools")
import sys; sys.path[:0]=["D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build"]
from kit import *; import trimesh, numba as nb
B="D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build/out/stl/"; D="C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad/hip-drive/solids/"
P0=np.array([-57.541,6.668,245.8]);U=np.array([-.975,-.136,.174]);U/=np.linalg.norm(U);PR=np.array([-32.,0,262])
def rot(p,d,deg):
    a=math.radians(deg);k=np.array([[0,-d[2],d[1]],[d[2],0,-d[0]],[-d[1],d[0],0]]);M=np.eye(4);M[:3,:3]+=math.sin(a)*k+(1-math.cos(a))*k@k;M[:3,3]=p-M[:3,:3]@p;return M
Mp=lambda q:rot(P0,U,-q); Mr=lambda r:rot(PR,np.array([0,1.,0]),r)
THIGH=["thigh_shell_outer","thigh_shell_inner","thigh_carbon_front","thigh_carbon_rear","thigh_inner_black","thigh_gap","hip_well","hip_disc","thigh_slot","hip_strut","thigh_bone","knee_servo"]
def samp(files,d=.45):
    o=[]
    for f in files:
        m=trimesh.load(f); p,i=trimesh.sample.sample_surface(m,int(m.area/d**2*2.5),seed=1); n=m.face_normals[i]
        o+=[p,p-n*.4]                      # inside too
    p=np.concatenate(o); return p[p[:,2]>205]
LO=np.array([-72.,-46,205]);HH=.5;N=np.array([146,186,192])
@nb.njit(parallel=False,cache=False)
def mark(G,P,M,lo,h):
    for i in range(len(P)):
        a=[0,0,0]
        ok=True
        for k in range(3):
            v=M[k,0]*P[i,0]+M[k,1]*P[i,1]+M[k,2]*P[i,2]+M[k,3]; c=int(np.floor((v-lo[k])/h))
            if c<0 or c>=G.shape[k]: ok=False;break
            a[k]=c
        if ok: G[a[0],a[1],a[2]]=1
def sdf(G):
    G=nd.binary_closing(np.pad(G>0,3),np.ones((3,3,3)))[3:-3,3:-3,3:-3]
    return (nd.distance_transform_edt(~G)-nd.distance_transform_edt(G)).astype(np.float32)*HH-.25+.0
if __name__=="__main__":
    import pickle; F=pickle.load(open("frame.pkl","rb"))
    def S_(keys,d=.45):
        o=[]
        for n,(b,v,f) in F.items():
            if n=="stand_tube": continue
            if b in keys:
                m=trimesh.Trimesh(v,f,process=False); p,i=trimesh.sample.sample_surface(m,int(m.area/d**2*2.5),seed=1); nn=m.face_normals[i]; o+=[p,p-nn*.4,p-nn*.8]
        p=np.concatenate(o); return p[p[:,2]>205]
    old=[p for p in THIGH if p not in F]
    t=np.concatenate([samp([B+p+".stl" for p in old]),S_(("thigh","flange"))]); y=S_(("yoke","pitch_horn","yoke_way","pitch_link")); print(old,len(t),len(y))
    A=np.zeros(N,np.uint8);Y=A.copy()
    for q in np.arange(-10,45.1,1.25): mark(Y,t,Mp(q),LO,HH)
    for r in np.arange(-5,20.1,1.25):
        mark(A,y,Mr(r),LO,HH)
        for q in np.arange(-10,45.1,1.25): mark(A,t,Mr(r)@Mp(q),LO,HH)
    S=np.zeros(N,np.uint8); mark(S,S_(("pelvis","pel_way","roll_horn")),np.eye(4),LO,HH)
    ST=np.zeros(N,np.uint8); mark(ST,t,np.eye(4),LO,HH); YS=np.zeros(N,np.uint8); mark(YS,y,np.eye(4),LO,HH)
    np.savez("sweep.npz",lo=LO+HH/2,h=HH,pel=sdf(A),yoke=sdf(Y),pfix=sdf(S),thigh0=sdf(ST),yfix=sdf(YS)); print(A.sum()*HH**3,Y.sum()*HH**3)

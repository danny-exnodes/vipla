import json,trimesh,numpy as np,math,manifold3d as mf,functools,os
R="D:/Projects/Danny/en-gunpla/docs/"; B=R+"R&D/hip-pelvis/build/out/"; V=R+"vipla/frames/VPII/"
K=json.load(open(B+"kinematics.json"))
U=np.array(K["joints"]["hip_pitch"]["axis"],float); U/=np.linalg.norm(U)
P0=np.array(K["joints"]["hip_pitch"]["point"],float)
def rot(p,d,deg):
    d=np.asarray(d,float);d=d/np.linalg.norm(d);a=math.radians(deg)
    k=np.array([[0,-d[2],d[1]],[d[2],0,-d[0]],[-d[1],d[0],0]]);M=np.eye(4)
    M[:3,:3]+=math.sin(a)*k+(1-math.cos(a))*k@k; M[:3,3]=np.asarray(p,float)-M[:3,:3]@np.asarray(p,float); return M
def pitchM(p,deg): return rot(p,U,-deg)          # + forward
def rollM(p,deg): return rot(p,[0,1,0],deg)      # + outward checked below
def man(m): 
    r=mf.Manifold(mf.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces,np.uint32)))
    if r.volume()<0: r=mf.Manifold(mf.Mesh(np.asarray(m.vertices,np.float32),np.asarray(m.faces[:,::-1],np.uint32)))
    return r
@functools.lru_cache(None)
def stl(p): return trimesh.load(p)
def T(m,M): return m.transform(np.asarray(M)[:3])
def frame(o,x,z):  # columns local axes
    x=np.asarray(x,float);x=x/np.linalg.norm(x);z=np.asarray(z,float);z=z-x*(z@x);z/=np.linalg.norm(z);y=np.cross(z,x)
    M=np.eye(4);M[:3,0]=x;M[:3,1]=y;M[:3,2]=z;M[:3,3]=o;return M
def box(lo,hi): return mf.Manifold.cube(tuple(np.subtract(hi,lo))).translate(tuple(lo))
def cylx(r,x0,x1,seg=48): # cylinder along local X
    return mf.Manifold.cylinder(x1-x0,r,r,seg).rotate((0,90,0)).translate((x0,0,0))
def servo(o,shaft,long,grow=0.0,cable=True):
    """STS3032. o=horn outer face centre, shaft=direction the horn points, long=direction of long end. Local X=shaft, Z=long"""
    M=frame(o,shaft,long);g=grow
    c=box((-33.1-g,-6-g,-5.71-g),(-5.6+g,6+g,17.29+g))
    c+=box((-12.6-g,-6-g,-10.21-g),(-11.1+g,6+g,21.79+g))
    c+=cylx(4.5+g,-6,-4.5)                       # boss
    c+=cylx(3.6+g,-5,-1.9)+cylx(9+g,-2,0)        # horn
    if cable: c+=box((-33.1-3,-4,-3),(-33,4,6))    # connector side: 3 mm for the plug bend at the case bottom (assumed)
    return T(c,M),M

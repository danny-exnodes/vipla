# own transforms straight from kinematics.json, trimesh loading, distance by scipy nearest surface samples; no sim.py
import json, pathlib, numpy as np, trimesh, manifold3d as mf
from scipy.spatial.transform import Rotation as R
G=pathlib.Path(__file__).parent; K=json.load(open(G/"geo/kinematics.json"))["joints"]
def T(j,deg):
    p=np.array(K[j]["point"]);a=np.array(K[j]["axis"]);a/=np.linalg.norm(a)
    M=np.eye(4);M[:3,:3]=R.from_rotvec(a*np.radians(deg)).as_matrix();M[:3,3]=p-M[:3,:3]@p;return M
def load(n):
    m=trimesh.load(G/f"geo/stl/{n}.stl");return m
def man(m): return mf.Manifold(mf.Mesh(m.vertices.astype("f4"),m.faces.astype("u4")))
# (moving, fixed, pose(angle) of moving relative to fixed, angles, touch in sim)
C=[("knee_skirt","shin_shell",lambda f:np.linalg.inv(T("knee_lower",f/2)),4.66,"knee flex"),
   ("knee_skirt","shin_shell",lambda f:np.linalg.inv(T("knee_lower",f/2)),-0.75,"knee extend"),
   ("ankle_column","shin_bone",lambda f:T("ankle_pitch",-f),1.46,"toe up"),
   ("ankle_column","shin_bone",lambda f:T("ankle_pitch",-f),-1.08,"toe down"),
   ("foot_core","ankle_column",lambda f:T("ankle_roll",f),3.16,"roll out"),
   ("foot_core","ankle_column",lambda f:T("ankle_roll",f),-3.19,"roll in"),
   ("knee_drum_out","thigh_bone",lambda f:T("knee_upper",f/2),13.31,"knee flex"),
   ("instep_plate","shin_shell",lambda f:T("ankle_pitch",-f)@np.eye(4),11.83,"toe up")]
for a,b,P,t,w in C:
    A,B=man(load(a)),man(load(b)); v0=float((A^B).volume())
    lo=0.0
    f=0.0
    while True:
        f+=0.05*np.sign(t)
        if float((A.transform(P(f)[:3])^B).volume())-v0>0.02 or abs(f)>abs(t)+5: break
    print(f"{w}: {a} x {b}: independent {f:.2f}, simulator {t}")

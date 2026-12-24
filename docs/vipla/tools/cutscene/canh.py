"""Đồ dựng cảnh dùng chung cho phim ngắn: thành phố, trời, sương, lửa, khói, đèn, quái thú, robot, tia lửa. Chạy trong Blender."""
import bpy,sys,json,math,time,random
import numpy as np
from mathutils import Matrix,Vector,Euler,Quaternion
S=sys.argv[sys.argv.index("--")+1]                                                      # thư mục tạm chứa beast.npz, poses.json, lua/
SC=bpy.context.scene; rng=np.random.default_rng(7); t0=time.time(); D=bpy.data
def node(nt,k,**p):
    n=nt.nodes.new("ShaderNode"+k); [setattr(n,x,y) for x,y in p.items()]; return n
def mat(n,col=(.1,.1,.1),rough=.6,metal=0,emit=None,e=0):
    m=D.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=="BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value=(*col,1); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    if emit: b.inputs["Emission Color"].default_value=(*emit,1); b.inputs["Emission Strength"].default_value=e
    return m,m.node_tree,b
def obj(n,me,loc=(0,0,0)): o=D.objects.new(n,me); SC.collection.objects.link(o); o.location=loc; return o
# ---- thành phố
def city():
    V,F,UV,RN=[],[],[],[]
    def box(x0,x1,y0,y1,z0,z1,r,win=True):
        n=len(V); V.extend([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
        for q,w in (((0,1,5,4),x1-x0),((1,2,6,5),y1-y0),((2,3,7,6),x1-x0),((3,0,4,7),y1-y0)):
            F.append([n+i for i in q]); o=rng.uniform(0,50); UV.extend([(o,z0),(o+w,z0),(o+w,z1),(o,z1)]); RN.append(r if win else -1)
        F.append([n+i for i in (4,5,6,7)]); UV.extend([(0,0)]*4); RN.append(-1)
    AV,ST=3.1,1.5
    for sx in (-1,1):
        for col_ in range(5):
            x0=AV+col_*4.6
            for row in range(-4,16):
                y0=row*5.0
                if col_<2 and -2<=row<=1: continue                                       # quảng trường: chỗ đánh nhau và đặt máy quay
                for k in range(2):
                    for j in range(2):
                        w,d=rng.uniform(1.35,1.6,2); cx=x0+.95+k*1.75; cy=y0+.9+j*1.8; far=min(1,max(0,(row-3)/8)); H=rng.gamma(4,.55)*(1+.35*col_+1.3*far)+.8; H=min(H,3.4 if col_==0 and row<6 else 11); r=rng.random()
                        b=(cx-w/2,cx+w/2,cy-d/2,cy+d/2); b=b if sx>0 else (-b[1],-b[0],b[2],b[3]); z=0
                        L=1 if H<2 else rng.integers(1,4)
                        for l in range(L):
                            z1=H*(l+1)/L if l<L-1 else H; g=.13*l; box(b[0]+g,b[1]-g,b[2]+g,b[3]-g,z,z1,r); z=z1
                        for _ in range(rng.integers(1,5)):
                            u,v=rng.uniform(b[0]+.3+.1*L,b[1]-.3-.1*L),rng.uniform(b[2]+.3+.1*L,b[3]-.3-.1*L); s=rng.uniform(.05,.16); box(u-s,u+s,v-s,v+s,H,H+rng.uniform(.05,.22),r,False)
                        if H>5: box((b[0]+b[1])/2-.02,(b[0]+b[1])/2+.02,(b[2]+b[3])/2-.02,(b[2]+b[3])/2+.02,H,H+1.4,r,False)
    me=D.meshes.new("nha"); me.from_pydata(V,[],F); me.uv_layers.new(name="UVMap").data.foreach_set("uv",np.array(UV,np.float32).ravel()); me.attributes.new("rn","FLOAT","FACE").data.foreach_set("value",np.array(RN,np.float32))
    m,nt,b=mat("nha",(.045,.05,.06),.55); L=nt.links; uv=node(nt,"UVMap"); at=node(nt,"Attribute",attribute_name="rn"); sp=node(nt,"SeparateXYZ"); L.new(uv.outputs[0],sp.inputs[0])
    def M(op,x,y=None,c=None):
        q=node(nt,"Math",operation=op); 
        for i,v in enumerate((x,y,c)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    cu,cv=M("MULTIPLY",sp.outputs[0],19.),M("MULTIPLY",sp.outputs[1],12.); fu,fv=M("FRACT",cu),M("FRACT",cv); w=M("MULTIPLY",M("MULTIPLY",M("GREATER_THAN",fu,.22),M("LESS_THAN",fu,.80)),M("MULTIPLY",M("GREATER_THAN",fv,.28),M("LESS_THAN",fv,.78))); w=M("MULTIPLY",w,M("GREATER_THAN",at.outputs["Fac"],-.5))
    cb=node(nt,"CombineXYZ"); L.new(M("FLOOR",cu),cb.inputs[0]); L.new(M("FLOOR",cv),cb.inputs[1]); L.new(M("MULTIPLY",at.outputs["Fac"],977.),cb.inputs[2]); wn=node(nt,"TexWhiteNoise",noise_dimensions="3D"); L.new(cb.outputs[0],wn.inputs[0])
    lit=M("GREATER_THAN",wn.outputs[0],M("ADD",.74,M("MULTIPLY",at.outputs["Fac"],.24))); ramp=node(nt,"ValToRGB"); e=ramp.color_ramp.elements; e[0].color=(1,.52,.20,1); e[1].color=(.55,.78,1,1); e[0].position=.55; e[1].position=.95; sc=node(nt,"SeparateColor"); L.new(wn.outputs[1],sc.inputs[0]); L.new(sc.outputs[1],ramp.inputs[0])
    L.new(ramp.outputs[0],b.inputs["Emission Color"]); L.new(M("MULTIPLY",M("MULTIPLY",w,lit),M("ADD",.6,M("MULTIPLY",sc.outputs[2],2.6))),b.inputs["Emission Strength"]); L.new(M("SUBTRACT",.62,M("MULTIPLY",w,.5)),b.inputs["Roughness"])
    me.materials.append(m); obj("nha",me)
    g=D.meshes.new("dat"); g.from_pydata([(-90,-60,0),(90,-60,0),(90,140,0),(-90,140,0)],[],[(0,1,2,3)]); m,nt,b=mat("nhua",(.018,.019,.022),.35); tc=node(nt,"TexCoord"); no=node(nt,"TexNoise"); no.inputs["Scale"].default_value=1.1; no.inputs["Detail"].default_value=8; nt.links.new(tc.outputs["Object"],no.inputs[0]); mr=node(nt,"MapRange"); mr.inputs[1].default_value=.42; mr.inputs[2].default_value=.62; mr.inputs[3].default_value=.10; mr.inputs[4].default_value=.60; nt.links.new(no.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],b.inputs["Roughness"])
    bp=node(nt,"Bump"); n2=node(nt,"TexNoise"); n2.inputs["Scale"].default_value=26; n2.inputs["Detail"].default_value=6; nt.links.new(tc.outputs["Object"],n2.inputs[0]); nt.links.new(n2.outputs[0],bp.inputs["Height"]); bp.inputs["Strength"].default_value=.12; bp.inputs["Distance"].default_value=.012; nt.links.new(bp.outputs[0],b.inputs["Normal"]); g.materials.append(m); obj("dat",g)
    pm,_,_=mat("vach",(.7,.7,.66),.6); 
    for y in np.arange(-18,70,1.6):
        for x in (-1.05,1.05): 
            q=D.meshes.new("v"); q.from_pydata([(-.03,0,0),(.03,0,0),(.03,.8,0),(-.03,.8,0)],[],[(0,1,2,3)]); q.materials.append(pm); obj("v",q,(x,y,.004))
    lm,_,_=mat("den duong",emit=(1,.62,.28),e=30); bm=D.meshes.new("d"); bm.from_pydata([(-.05,-.02,0),(.05,-.02,0),(.05,.02,0),(-.05,.02,0)],[],[(0,1,2,3)]); bm.materials.append(lm)
    for y in np.arange(-16,60,2.5):
        for x in (-2.75,2.75):
            obj("d",bm,(x,y,.62)); 
            if -10<y<30: l=D.lights.new("dd","POINT"); l.energy=6; l.color=(1,.6,.28); l.shadow_soft_size=.05; l.use_shadow=False; obj("dd",l,(x*.97,y,.58))
def fire(x,y,z,r,e=1.):
    """Đám cháy: vài tấm lửa mô phỏng (fire_sim.py) luôn quay mặt về máy quay, mỗi tấm chạy lệch khung."""
    l=D.lights.new("lua","POINT"); l.energy=260*e*r*r; l.color=(1,.30,.06); l.shadow_soft_size=r*.6; l.use_shadow=False; o=obj("lua",l,(x,y,z+r*.8)); g=np.random.default_rng(int(abs(x*31+y*17))+1)
    for k in range(1,400,3): l.energy=260*e*r*r*g.uniform(.7,1.25); l.keyframe_insert("energy",frame=k)
    that=SANG_LUA<5                                                                          # kiểu thật: đám cháy bò rộng, nhiều ngọn thấp thay cho một ngọn đuốc
    for i in range(10 if that else 4):
        n=f"lua{'ab'[i%2]}{int(g.integers(0,5))}"; m=D.materials.get(n)
        if not m:
            m=D.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); ou=node(nt,"OutputMaterial"); em=node(nt,"Emission"); tr=node(nt,"BsdfTransparent"); mx=node(nt,"MixShader"); im=node(nt,"TexImage"); I=D.images.load(f"{S}/lua/{n[3]}_001.png"); I.source="SEQUENCE"; I.alpha_mode="STRAIGHT"; im.image=I; u=im.image_user; u.frame_duration=90; u.use_cyclic=True; u.use_auto_refresh=True; u.frame_start=1-int(n[4])*17; u.frame_offset=0; em.inputs[1].default_value=SANG_LUA
            nt.links.new(im.outputs[0],em.inputs[0]); nt.links.new(im.outputs[1],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(em.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0])
        k=r*(1.0 if i==0 else g.uniform(.45,.8))*((.72 if i==0 else .75) if that else 1); me=D.meshes.new("tam lua"); f=-1 if g.random()<.5 else 1; me.from_pydata([(-.6*k*f,0,0),(.6*k*f,0,0),(.6*k*f,0,2.1*k),(-.6*k*f,0,2.1*k)],[],[(0,1,2,3)]); me.uv_layers.new().data.foreach_set("uv",[0,0,1,0,1,1,0,1]); me.materials.append(m); q=obj("tam lua",me,(x+(0 if i==0 else g.uniform(-.7,.7)*r*(1.9 if that else 1)),y+g.uniform(-.2,.2)*r,z-.04*k)); q.visible_shadow=False; TAM.append(q)
TAM=[]; SANG_LUA=7.0
def quay_lua(cam):                                                                            # gọi sau khi có máy quay
    for q in TAM: c_=q.constraints.new("LOCKED_TRACK"); c_.target=cam; c_.track_axis="TRACK_NEGATIVE_Y"; c_.lock_axis="LOCK_Z"
# ---- trời, sương, đèn
def smoke(x,y,r,h):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=1,depth=1,location=(x,y,h/2)); q=bpy.context.object; q.scale=(r*2.2,r*2.2,h); m=D.materials.get("khoi")
    if not m:
        m=D.materials.new("khoi"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=node(nt,"OutputMaterial"); v=node(nt,"VolumePrincipled"); v.inputs["Color"].default_value=(.10,.085,.08,1); tc=node(nt,"TexCoord"); g=node(nt,"NewGeometry"); no=node(nt,"TexNoise"); no.inputs["Scale"].default_value=.42; no.inputs["Detail"].default_value=5; no.inputs["Distortion"].default_value=.8; nt.links.new(g.outputs["Position"],no.inputs["Vector"]); se=node(nt,"SeparateXYZ"); nt.links.new(tc.outputs["Object"],se.inputs[0])
        ln=node(nt,"VectorMath",operation="LENGTH"); cb=node(nt,"CombineXYZ"); nt.links.new(se.outputs[0],cb.inputs[0]); nt.links.new(se.outputs[1],cb.inputs[1]); nt.links.new(cb.outputs[0],ln.inputs[0]); rr=node(nt,"MapRange"); nt.links.new(ln.outputs["Value"],rr.inputs[0]); rr.inputs[1].default_value=1; rr.inputs[2].default_value=.15; mr=node(nt,"MapRange"); nt.links.new(no.outputs[0],mr.inputs[0]); mr.inputs[1].default_value=.44; mr.inputs[2].default_value=.62; mr.inputs[4].default_value=1.1; zz=node(nt,"MapRange"); nt.links.new(se.outputs[2],zz.inputs[0]); zz.inputs[1].default_value=.5; zz.inputs[2].default_value=.0; a1=node(nt,"Math",operation="MULTIPLY"); a2=node(nt,"Math",operation="MULTIPLY"); nt.links.new(rr.outputs[0],a1.inputs[0]); nt.links.new(mr.outputs[0],a1.inputs[1]); nt.links.new(a1.outputs[0],a2.inputs[0]); nt.links.new(zz.outputs[0],a2.inputs[1]); nt.links.new(a2.outputs[0],v.inputs["Density"]); nt.links.new(v.outputs[0],o.inputs["Volume"])
    q.data.materials.append(m)
def world(horizon=(.32,.11,.035)):
    w=SC.world or D.worlds.new("w"); SC.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); o=node(nt,"OutputWorld"); bg=node(nt,"Background"); tc=node(nt,"TexCoord"); se=node(nt,"SeparateXYZ"); nt.links.new(tc.outputs["Generated"],se.inputs[0]); cr=node(nt,"ValToRGB"); e=cr.color_ramp.elements; e[0].position=.0; e[0].color=(*horizon,1); e[1].position=.55; e[1].color=(.006,.012,.028,1); x=e.new(.16); x.color=(.05,.045,.065,1); nt.links.new(se.outputs[2],cr.inputs[0])
    no=node(nt,"TexNoise"); no.inputs["Scale"].default_value=3.2; no.inputs["Detail"].default_value=9; no.inputs["Distortion"].default_value=.6; mp=node(nt,"Mapping"); mp.inputs["Scale"].default_value=(1,1,3.2); nt.links.new(tc.outputs["Generated"],mp.inputs[0]); nt.links.new(mp.outputs[0],no.inputs["Vector"]); mr=node(nt,"MapRange"); mr.inputs[1].default_value=.35; mr.inputs[2].default_value=.72; mr.inputs[3].default_value=.35; mr.inputs[4].default_value=2.4; nt.links.new(no.outputs[0],mr.inputs[0]); mx=node(nt,"VectorMath",operation="SCALE"); nt.links.new(cr.outputs[0],mx.inputs[0]); nt.links.new(mr.outputs[0],mx.inputs["Scale"]); nt.links.new(mx.outputs[0],bg.inputs[0]); nt.links.new(bg.outputs[0],o.inputs[0]); bg.inputs[1].default_value=.55
def fog(d=.009):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,25,9)); c=bpy.context.object; c.scale=(120,130,18.2); m=D.materials.new("suong"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=node(nt,"OutputMaterial"); v=node(nt,"VolumePrincipled"); v.inputs["Color"].default_value=(.62,.70,.85,1); v.inputs["Anisotropy"].default_value=.45; g=node(nt,"NewGeometry"); se=node(nt,"SeparateXYZ"); nt.links.new(g.outputs["Position"],se.inputs[0]); mr=node(nt,"MapRange"); mr.inputs[1].default_value=0; mr.inputs[2].default_value=14; mr.inputs[3].default_value=d; mr.inputs[4].default_value=d*.12; nt.links.new(se.outputs[2],mr.inputs[0]); nt.links.new(mr.outputs[0],v.inputs["Density"]); nt.links.new(v.outputs[0],o.inputs["Volume"]); c.data.materials.append(m)
def area(loc,at,size,e,col,spec=.12):                                                        # đèn tròn, không chiếu vào sương: hết vệt vuông trên trời
    l=D.lights.new("a","AREA"); l.shape="DISK"; l.size=size; l.energy=e; l.color=col; l.specular_factor=spec; l.volume_factor=0; o=obj("a",l,loc); o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); return o
def sun(d,e,col,ang=2):
    l=D.lights.new("s","SUN"); l.energy=e; l.color=col; l.angle=math.radians(ang); o=obj("s",l); o.rotation_euler=Vector(d).to_track_quat("-Z","Y").to_euler()
# ---- quái thú
def beast_mesh():
    z=np.load(S+"/beast.npz"); me=D.meshes.new("quai"); me.from_pydata(z["v"].tolist(),[],z["f"].tolist()); hide,nt,b=mat("da",(.020,.017,.020),.50); tc=node(nt,"TexCoord"); vo=node(nt,"TexVoronoi",feature="DISTANCE_TO_EDGE"); vo.inputs["Scale"].default_value=6; no=node(nt,"TexNoise"); no.inputs["Scale"].default_value=5; ad=node(nt,"Mix",data_type="VECTOR") if False else None
    nt.links.new(tc.outputs["Object"],vo.inputs["Vector"]); nt.links.new(tc.outputs["Object"],no.inputs["Vector"]); bp=node(nt,"Bump"); bp.inputs["Distance"].default_value=.03; bp.inputs["Strength"].default_value=.55; mr=node(nt,"MapRange"); mr.interpolation_type="SMOOTHSTEP"; mr.inputs[2].default_value=.22; nt.links.new(vo.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],bp.inputs["Height"]); nt.links.new(bp.outputs[0],b.inputs["Normal"])
    m2=node(nt,"MapRange"); m2.inputs[1].default_value=.0; m2.inputs[2].default_value=.035; m2.inputs[3].default_value=1; m2.inputs[4].default_value=0; nt.links.new(vo.outputs[0],m2.inputs[0]); m3=node(nt,"MapRange"); m3.inputs[1].default_value=.63; m3.inputs[2].default_value=.74; nt.links.new(no.outputs[0],m3.inputs[0]); mu=node(nt,"Math",operation="MULTIPLY"); nt.links.new(m2.outputs[0],mu.inputs[0]); nt.links.new(m3.outputs[0],mu.inputs[1]); mv=node(nt,"Math",operation="MULTIPLY"); mv.inputs[1].default_value=22; nt.links.new(mu.outputs[0],mv.inputs[0]); b.inputs["Emission Color"].default_value=(1,.12,.02,1); nt.links.new(mv.outputs[0],b.inputs["Emission Strength"])
    for m in (hide,mat("mat",emit=(1,.22,.03),e=60)[0],mat("sung",(.20,.165,.12),.38)[0],mat("hong lua",emit=(1,.20,.02),e=9)[0]): me.materials.append(m)
    me.polygons.foreach_set("material_index",z["m"].astype(np.int32)); me.shade_smooth(); me.update(); arm=D.armatures.new("xuong"); ao=obj("xuong",arm); bpy.context.view_layer.objects.active=ao; bpy.ops.object.mode_set(mode="EDIT")
    T=[str(t) for t in z["ten"]]
    for i,t in enumerate(T): e=arm.edit_bones.new(t); e.head=z["dau"][i]; e.tail=z["cuoi"][i]
    for i,t in enumerate(T):
        if z["cha"][i]: arm.edit_bones[t].parent=arm.edit_bones[str(z["cha"][i])]
    bpy.ops.object.mode_set(mode="OBJECT"); o=obj("quai",me); 
    for t in T: o.vertex_groups.new(name=t)
    ix,w=z["ix"],z["w"]
    for g,t in enumerate(T):
        h=np.nonzero((ix==g)&(w>.02)); 
        for lv in range(1,11):
            s=h[0][np.rint(w[h]*10).astype(int)==lv]; 
            if len(s): o.vertex_groups[t].add(s.tolist(),lv/10,"REPLACE")
    o.parent=ao; o.modifiers.new("a","ARMATURE").object=ao; SC.collection.objects.unlink(o); SC.collection.objects.unlink(ao); return o,ao
def beast(x,y,rz,s,pose,z=0):
    global BM
    if "BM" not in globals(): BM=beast_mesh()
    ao=BM[1].copy(); o=BM[0].copy(); SC.collection.objects.link(ao); SC.collection.objects.link(o); o.parent=ao; o.modifiers[0].object=ao; ao.location=(x,y,z); ao.rotation_euler=(0,0,math.radians(rz)); ao.scale=(s,)*3
    bpy.context.view_layer.update()
    for n,(ax,ay,az) in pose.items():
        p=ao.pose.bones[n]; R=p.bone.matrix_local.to_3x3(); q=Euler([math.radians(v) for v in (ax,ay,az)]).to_matrix(); p.rotation_mode="QUATERNION"; p.rotation_quaternion=(R.inverted()@q@R).to_quaternion()
    return ao
def dang(seed,run=1.):                                                                       # dáng chạy ngẫu nhiên, góc theo trục thế giới (x: gập trước sau)
    r=np.random.default_rng(seed); f=r.uniform(0,2*math.pi); c=lambda p,A:A*run*math.sin(f+p)
    return {"vaiT":(c(0,32),0,0),"cangT":(c(1.2,-26)-8,0,0),"vaiP":(c(math.pi,32),0,0),"cangP":(c(math.pi+1.2,-26)-8,0,0),"duiT":(c(math.pi*.8,30),0,0),"ongT":(c(math.pi*.8+1,24),0,0),"duiP":(c(-.2*math.pi,30),0,0),"ongP":(c(-.2*math.pi+1,24),0,0),"nguc":(c(.5,6),0,r.uniform(-8,8)),"co":(r.uniform(-16,8),0,r.uniform(-18,18)),"dau":(r.uniform(-6,14),0,r.uniform(-14,14)),"ham":(-r.uniform(12,34),0,0),"duoi1":(r.uniform(-10,18),0,r.uniform(-22,22)),"duoi2":(0,0,r.uniform(-30,30)),"duoi3":(0,0,r.uniform(-30,30))}
# ---- robot
U=.01
def robot(pose,loc=(0,0,0),rz=0):
    P=json.load(open(S+"/poses.json"))[pose]; sc=lambda M:Matrix([[*r[:3],r[3]*U] for r in M[:3]]+[[0,0,0,1]]); R=D.objects["robot"]; R.matrix_world=Matrix.Translation(loc)@Matrix.Rotation(math.radians(rz),4,"Z")@sc(P["root"])
    for b,M in P["khau"].items():
        if "khau_"+b in D.objects: D.objects["khau_"+b].matrix_basis=sc(M)
def cam(loc,at,lens,fst=None,focus=None,roll=0):
    c=D.cameras.new("c"); o=obj("c",c,loc); q=(Vector(at)-Vector(loc)).to_track_quat("-Z","Y"); o.rotation_euler=(q@Quaternion((0,0,1),math.radians(roll))).to_euler(); c.lens=lens; c.sensor_width=36; SC.camera=o; c.clip_end=400; c.clip_start=.02
    if fst: c.dof.use_dof=True; c.dof.aperture_fstop=fst; c.dof.focus_distance=focus
def emis(n,col,e): return mat(n,(0,0,0),1,emit=col,e=e)[0]
def ring(r,th,loc,rot,m,seg=160):
    bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=th,major_segments=seg,minor_segments=8,location=loc,rotation=rot); o=bpy.context.object; o.data.materials.append(m); o.visible_shadow=False; return o
def sparks(c,n,r,m,sz=.012,up=0,seed=1,streak=None):
    g=np.random.default_rng(seed); V,F=[],[]
    for i in range(n):
        d=g.standard_normal(3); d/=np.linalg.norm(d); p=np.array(c)+d*r*g.random()**.5+[0,0,up*g.random()]; L=(d if streak is None else np.array(streak))*sz*g.uniform(1,9); w=np.cross(L,[.3,.5,.81]); w=w/np.linalg.norm(w)*sz*g.uniform(.25,.7); k=len(V); V+=[p-w,p+w,p+L]; F.append((k,k+1,k+2))
    me=D.meshes.new("tl"); me.from_pydata([list(map(float,v)) for v in V],[],F); me.materials.append(m); o=obj("tl",me); o.visible_shadow=False
def dung(out,eng="EEVEE",pct=100,mau=48):
    """Cài đặt xuất hình."""
    r=SC.render; r.resolution_x,r.resolution_y,r.resolution_percentage=1920,1080,pct; r.image_settings.file_format="PNG"; r.filepath=out; SC.view_settings.view_transform="AgX"; SC.view_settings.look="AgX - High Contrast"; SC.view_settings.exposure=.25; r.engine="BLENDER_EEVEE"; E=SC.eevee
    for k,v in dict(taa_render_samples=mau,use_raytracing=True,use_shadows=True,volumetric_tile_size="4",volumetric_samples=96,volumetric_end=90,shadow_pool_size="1024",use_volumetric_shadows=False).items():
        try: setattr(E,k,v)
        except Exception as x: print("EEVEE thieu",k,x)
    return r


def kinh_den():
    """Miếng giáp che miệng (h_visor) là kính đen bóng như concept. KHÔNG phát sáng: Danny sửa 24/12/2026."""
    o = D.objects.get("h_visor")
    if not o:
        return
    m = D.materials.new("kinh den")
    m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    for k, v in {"Base Color": (0.002, 0.002, 0.003, 1), "Roughness": 0.05, "Metallic": 0, "IOR": 1.52, "Coat Weight": 1, "Coat Roughness": 0.02, "Emission Strength": 0}.items():
        b.inputs[k].default_value = v
    # Khối 3D có gân dọc nhỏ ở mặt trước nên ánh phản chiếu vụn ra. Riêng vùng đó dùng hướng mặt của một tấm kính hơi cong; không đổi khối.
    nt = m.node_tree
    N = lambda kieu, **kw: (lambda n: ([setattr(n, k, v) for k, v in kw.items()], n)[1])(nt.nodes.new(kieu))
    L = nt.links.new
    tc, xyz, gm = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeNewGeometry")
    L(tc.outputs["Object"], xyz.inputs[0])

    def toan(op, x, y):
        n = N("ShaderNodeMath", operation=op)
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    vung = toan("MULTIPLY", toan("MULTIPLY", toan("LESS_THAN", toan("ABSOLUTE", xyz.outputs[0], 0), 0.058), toan("GREATER_THAN", xyz.outputs[1], 0.060)), toan("LESS_THAN", xyz.outputs[2], 0.045))
    ghep, doi, tron_ = N("ShaderNodeCombineXYZ"), N("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD"), N("ShaderNodeMix", data_type="VECTOR")
    chuan = N("ShaderNodeVectorMath", operation="NORMALIZE")
    ghep.inputs[1].default_value = 1
    L(toan("MULTIPLY", xyz.outputs[0], 6.0), ghep.inputs[0]), L(toan("MULTIPLY", xyz.outputs[2], 2.0), ghep.inputs[2]), L(ghep.outputs[0], doi.inputs["Vector"])      # Blender 5.3: cổng 0 của nút này là cổng ẩn LightIndex
    L(vung, tron_.inputs[0]), L(gm.outputs["Normal"], tron_.inputs[4]), L(doi.outputs[0], chuan.inputs[0]), L(chuan.outputs[0], tron_.inputs[5])
    for k in ("Normal", "Coat Normal"):
        L(tron_.outputs[1], b.inputs[k])
    o.data = o.data.copy()
    for i in range(len(o.data.materials)):
        o.data.materials[i] = m


kinh_den()

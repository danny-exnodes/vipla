"""Ba ảnh tĩnh thử. blender -b robot.blend -t 4 -P film.py -- <thư mục tạm> <doidau|trieuhoi|danh> <ra.png> [tỉ lệ %]"""
import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).parent))
from canh import *
a=sys.argv[sys.argv.index("--")+1:]; SHOT,OUT=a[1:3]; PCT=int(a[3]) if len(a)>3 else 100
city(); world(); fog()
if SHOT=="doidau":
    robot("thu",(0,0,0),0); g=np.random.default_rng(5)
    for i in range(26): y=5.5+i*1.05+g.uniform(-.5,.5); x=(-1,1)[i%2]*g.uniform(.9,2.6+i*.12); beast(x,y,180+g.uniform(-14,14),g.uniform(.55,.95)*(1.0 if i else .9),dang(i))
    beast(-1.2,40,180,3.4,dang(99,.5)); area((-1,52,14),(-1,36,6),10,9000,(1,.30,.10))
    for x,y,z,r in ((-2.9,11.5,0,.7),(2.9,14,.0,.9),(-2.8,21,0,1.1),(2.8,27,0,1.3),(-2.9,34,0,1.4)): fire(x,y,z,r)
    for x,y,r,h in ((-6,22,1.6,16),(7,30,2.2,20),(-13,34,2.6,22),(14,18,1.5,15)): smoke(x,y,r,h)
    area((-3,24,9),(0,14,1),6,2600,(1,.36,.12)); area((3,16,8),(0,9,1.5),4,1300,(.55,.72,1)); sun((.35,-.75,-.55),1.4,(.55,.70,1)); area((-4.5,-5.5,6.5),(0,0,2.6),3,520,(.62,.78,1)); area((3.0,5.5,1.2),(0,0,2.2),2.4,420,(1,.40,.13))
    sparks((0,8,2.5),700,8,emis("tan",(1,.35,.07),26),.013,2,3); cam((-3.0,-8.6,1.0),(.15,2.2,2.55),30,2.8,8.9)
elif SHOT=="trieuhoi":
    robot("dung",(0,0,.35),0); bl=emis("xanh",(.25,.62,1),14); g=np.random.default_rng(11); C=Vector((0,0,2.7))
    for o in D.collections["Robot"].objects:
        if o.type!="MESH": continue
        c=o.matrix_world.translation; inner=o.name.replace("R_","")[:1]; mat0=o.data.materials[0].name if o.data.materials else ""; giap=any(k in mat0 for k in ("white","gold","carbon")); d=Vector((c.x,c.y,(c.z-2.7)*.35)); d=d.normalized() if d.length>1e-3 else Vector((0,1,0)); k=g.uniform(.5,1.9) if giap else g.uniform(0,.10)
        W=o.matrix_world.copy(); cc=W.translation.copy(); Rr=Euler([g.uniform(-.7,.7)*k*.6 for _ in range(3)]).to_matrix().to_4x4(); o.matrix_world=Matrix.Translation(cc+d*k+Vector((0,0,g.uniform(-.25,.35)*k)))@Rr@Matrix.Translation(-cc)@W
    for r,z,t in ((2.6,.03,.02),(2.2,.03,.008),(1.5,.03,.012),(2.9,5.6,.018),(2.0,6.6,.012)): ring(r,t,(0,0,z),(0,0,0),bl)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=1.9,depth=26,location=(0,0,13)); q=bpy.context.object; m=D.materials.new("cot"); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); o=node(nt,"OutputMaterial"); v=node(nt,"VolumePrincipled"); v.inputs["Density"].default_value=.02; v.inputs["Color"].default_value=(.3,.6,1,1); v.inputs["Emission Color"].default_value=(.16,.48,1,1); v.inputs["Emission Strength"].default_value=.055; nt.links.new(v.outputs[0],o.inputs["Volume"]); q.data.materials.append(m)
    l=D.lights.new("cot","SPOT"); l.energy=9000; l.color=(.42,.72,1); l.spot_size=math.radians(22); l.spot_blend=.5; o=obj("cot",l,(0,0,17)); area((0,3.5,.3),(0,0,2.6),3,420,(.35,.65,1)); area((-4.5,5,5),(0,0,2.6),2.5,420,(.8,.9,1)); sun((-.3,-.7,-.6),.5,(.55,.70,1))
    for x,y,z,r in ((-2.9,-13,0,.9),(2.9,-16,.0,1.2)): fire(x,y,z,r)
    for x,y,r,h in ((-9,-16,2,17),(8,-20,2.4,20)): smoke(x,y,r,h)
    sparks((0,0,3),900,2.6,emis("hat",(.4,.75,1),30),.01,2.5,4,(0,0,1)); cam((2.6,9.6,1.1),(0,0,2.85),32,4,9.9)
elif SHOT=="danh":
    robot("chem",(0,0,0),0); beast(.55,3.25,196,1.12,{**dang(3,.4),"co":(26,0,20),"dau":(24,0,18),"ham":(-40,0,0),"nguc":(16,0,6),"vaiP":(-58,0,20),"vaiT":(-40,0,-14),"cangT":(-30,0,0),"hong":(22,0,0)},.15)
    g=np.random.default_rng(2)
    for i in range(12): beast((-1,1)[i%2]*g.uniform(.9,2.5),6.5+i*1.5,180+g.uniform(-20,20),g.uniform(.6,.95),dang(i+40))
    for x,y,z,r in ((2.9,8.8,0,.8),(8.2,3.,.0,.9),(9,-1.5,0,1.1),(2.9,14,0,1.1)): fire(x,y,z,r)
    for x,y,r,h in ((17,4,2.2,18),(15,-7,1.8,15),(12,12,2,18)): smoke(x,y,r,h)
    W=D.objects["R_a_blade_tip"].matrix_world.translation; sl=emis("chem",(.45,.80,1),34)
    V,F=[],[]; n=40; ce=Vector((-.15,.35,3.0))
    for i in range(n+1):
        t=i/n; an=math.radians(-55+150*t); r1=2.25; wd=.34*math.sin(math.pi*t)**.7*(.3+.7*t); d=Vector((math.sin(an),math.cos(an)*.95,.42*math.cos(an*1.1)-.15)); V+=[ce+d*r1,ce+d*(r1-wd)]
        if i: k=2*i; F.append((k-2,k,k+1,k-1))
    me=D.meshes.new("vet"); me.from_pydata([tuple(v) for v in V],[],F); me.materials.append(sl); o=obj("vet",me); o.visible_shadow=False
    hit=(.55,2.35,2.5); l=D.lights.new("no","POINT"); l.energy=700; l.color=(.55,.82,1); obj("no",l,hit); sparks(hit,420,1.5,emis("tl1",(1,.62,.25),60),.02,0,8); sparks(hit,160,.8,emis("tl2",(.6,.88,1),70),.02,0,9)
    sun((.5,-.6,-.6),1.3,(.55,.70,1)); area((-5,-2.5,6),(0,.5,2.6),3,520,(.65,.8,1)); area((4.2,4.2,1.0),(0,1,2.4),2.4,480,(1,.42,.14)); cam((-7.6,3.4,1.15),(.05,1.35,2.35),33,3.2,8.0,-3)
quay_lua(SC.camera); dung(OUT,pct=PCT); bpy.ops.render.render(write_still=True)

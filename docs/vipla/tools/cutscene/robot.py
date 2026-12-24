"""blender -b -t 4 -P robot.py -- <parts.json> <ra.blend>: nạp cả robot, mỗi khâu một empty 'khau_<tên>', lưới giảm bớt cho phim."""
import sys,json,pathlib,time
a=sys.argv[sys.argv.index("--")+1:]; sys.path.insert(0,"docs/vipla/tools/lower-body")
import bpy, bl_scene as B
from mathutils import Matrix
t0=time.time(); P=json.load(open(a[0])); SC=bpy.context.scene
col=bpy.data.collections.new("Robot"); SC.collection.children.link(col)
root=bpy.data.objects.new("robot",None); col.objects.link(root); E={}
def khau(b):
    if b not in E:
        e=bpy.data.objects.new("khau_"+b,None); e.empty_display_size=0.05; col.objects.link(e); e.parent=root; E[b]=e
    return E[b]
M={}; n0=n1=0
for p in P:
    n=p["mesh"]
    if n=="stand_plug": continue
    if n not in M:
        me,c=B.mesh(n,B.paint_mats(n)); k=len(me.polygons); n0+=k
        if k>12000:
            o=bpy.data.objects.new("tam",me); SC.collection.objects.link(o); d=o.modifiers.new("d","DECIMATE"); d.ratio=max(0.12,12000/k)
            me2=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); me=me2; me.name=n
        n1+=len(me.polygons); M[n]=(me,c)
    me,c=M[n]; o=bpy.data.objects.new(p["name"],me); col.objects.link(o); o.parent=khau(p["body"]); T=Matrix.Translation([x*B.U for x in c])
    o.matrix_basis=(Matrix.Diagonal((-1,1,1,1)) if p["mirror"] else Matrix())@T; o["tam"]=[float(x)*B.U*(-1 if p["mirror"] and i==0 else 1) for i,x in enumerate(c)]
print("TAM GIAC",n0,"->",n1,"thoi gian",round(time.time()-t0))
zs=[(o.matrix_world@v.co).z for o in col.objects if o.type=="MESH" for v in list(o.data.vertices)[::500]]
bpy.context.view_layer.update(); zs=[(o.matrix_world@__import__("mathutils").Vector(b)).z for o in col.objects if o.type=="MESH" for b in o.bound_box]; print("CAO",min(zs),max(zs))
bpy.ops.wm.save_as_mainfile(filepath=a[1],compress=True)

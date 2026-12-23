"""Picture limits.png from single-joints.json and the solids of build/out: "$VIPLA_PY" single_draw.py"""
import pathlib, sys
HERE=pathlib.Path(__file__).resolve().parent; sys.path[:0]=[str(HERE),str(HERE/"cut-tests")]
from vis import *; import sim
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, binary_erosion
from concurrent.futures import ThreadPoolExecutor
L=sim.Leg(); LIM={k:v["limits"] for k,v in json.load(open(HERE/"single-joints.json",encoding="utf-8"))["directions"].items()}; man={p["name"]:p for p in json.load(open(L.folder/"stl/manifest.json",encoding="utf-8"))["parts"]}
M_={n:(lambda m:(np.asarray(m.vert_properties)[:,:3].astype(float),np.asarray(m.tri_verts).astype(np.int32)))(L.g(n)[0].to_mesh()) for n in L.body}
W,H,S=520,640,1.9      # px, px per mm
TITLE={"knee flex":"Knee: bend","knee extend":"Knee: past straight","ankle_pitch toe_up":"Ankle: toe up","ankle_pitch toe_down":"Ankle: toe down","ankle_roll outward":"Ankle: roll outward","ankle_roll inward":"Ankle: roll inward","hip forward":"Hip: forward*","hip rearward":"Hip: rearward*"}
CA,CB,CD=(226,74,30),(28,104,214),(20,140,90)
COL=dict(white=(238,239,241),gold=(226,196,120),carbon=(150,154,162),black=(132,136,144),bead=(132,136,144),mesh=(132,136,144),gunmetal=(172,176,184),light=(205,208,214))
def render(T,names,P,color):
    zb=np.zeros((H,W)); im=np.full((H,W,3),255.,float); cam=np.linalg.inv(np.array(P[1]))
    for n in names:
        v,t=M_[n]; v=sim.ap(T[L.body[n]],v); ib,z=raster(v,t,P[0],0,0,W,H); k=z>zb
        if not k.any(): continue
        q=v[t[ib[k]]]; nn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-12
        d=np.array(P[2]); up=np.array([0,0,1.]); sh=0.45+0.4*np.abs(nn@d)+0.15*(nn@up)
        im[k]=np.clip(np.array(color(n))*sh[:,None]*1.05,0,255); zb[k]=z[k]
    return im,zb>0
def cam(az,c):
    a=np.radians(az); d=np.array([-np.sin(a),np.cos(a),0]); f=5000*S
    return look(az,0,c,5000,f,(W,H)),np.eye(4),d
def panel(jd,ang,A=None,B=None,drive=False,box=False):
    j,d=jd.split(); roll=j=="ankle_roll"; T=L.mech.pose(**{j:ang})[0]; T0=L.mech.pose()[0]
    names=[n for n in L.body if n!="assumed_hip_servo" or box]; c=np.array([-45,5,138.])
    P=cam(197 if roll else 104,c)
    # centre on the posed leg together with the straight outline
    q=np.vstack([np.c_[p,np.ones(len(p))]@P[0].T for TT in (T,T0) for n in names for p in [sim.ap(TT[L.body[n]],M_[n][0][::7])]]); q=q[:,:2]/q[:,2:]
    lo,hi=q.min(0),q.max(0); sh=np.array([W/2,H/2])-(lo+hi)/2; K=np.eye(3); K[:2,2]=sh
    over=max((hi-lo)/np.array([W-16,H-16])); 
    if over>1: Z=np.diag([1/over,1/over,1]); K=np.array([[1,0,W/2],[0,1,H/2],[0,0,1.]])@Z@np.array([[1,0,-(lo+hi)[0]/2],[0,1,-(lo+hi)[1]/2],[0,0,1.]])
    P=(K@P[0],P[1],P[2])
    base=lambda n:(110,114,122) if n=="assumed_hip_servo" else COL.get(man[n]["colour"],(160,160,160))
    im,mk=render(T,names,P,base); im=im*.62+255*.38 
    _,m0=render(T0,names,P,base); e=m0&~binary_erosion(m0,iterations=2); im[e&~mk]=(120,124,132)
    if drive:
        g=[n for n in names if L.body[n].startswith(("rod_knee","horn_knee") if j=="knee" else ("rod_ankle","horn_ankle"))]; h,m=render(T,g,P,lambda n:CD); im[m]=h[m]
    if A:
        for n,cl in ((A,CA),(B,CB)):                      # the smaller part last
            pass
        order=sorted(((A,CA),(B,CB)),key=lambda x:-np.prod(np.ptp(M_[x[0]][0],axis=0)))
        for i,(n,cl) in enumerate(order):
            h,m=render(T,[n],P,lambda _:cl); a=.62 if i==0 else .95; im[m]=im[m]*(1-a)+h[m]*a
        r=L.describe(A,B,{j:ang*1.0+ (0.15 if ang>0 else -0.15)}); w=np.r_[r["world_in_pose"],1]@P[0].T; x,y=w[:2]/w[2]
        I=Image.fromarray(im.astype(np.uint8)); D=ImageDraw.Draw(I); D.ellipse([x-24,y-24,x+24,y+24],outline=(255,255,255),width=7); D.ellipse([x-22,y-22,x+22,y+22],outline=(0,0,0),width=3); return I
    return Image.fromarray(im.astype(np.uint8))
F=lambda n,b=False:ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf"%("b" if b else ""),n)
rows=[("d_complete_with_outer_armour","Complete leg"),("c_plus_inner_black_parts","Frame, servos, black parts"),("b_frame_and_servos","Frame and servos only"),("a_mechanism_alone","Mechanism alone")]
LM,TM,TX=24,150,136; X=8; ims={}
def do(a):
    jd,r=a; q=LIM[jd][r]; hip=jd.startswith("hip"); s=1 if jd.split()[1] in ("flex","toe_up","outward","forward") else -1
    if r[0]=="a":
        if hip: return a,None,["Servo ±180° only","no rods, not a real limit"]
        return a,panel(jd,(abs(q["angle"])-.05)*s,drive=True),[f"{abs(q['angle']):.1f}°","end of the rods"]
    t=q["touch"]
    if t is None and not hip: c=q["clearance_0_3"]; return a,panel(jd,(abs(LIM[jd]["a_mechanism_alone"]["angle"])-.05)*s),["No contact",f"0.3 mm gap kept to {abs(c['angle']):.1f}°" if c else "to the end of the rods"]
    if t is None: return a,panel(jd,130*s,box=True),["No contact to 130°","only against the servo box"]
    A,B=t["pair"]; c=q["clearance_0_3"]; ca=f"{'0.3 mm gap' if c['gap_to_keep_mm']>=0.3 else 'designed gap'} kept to {abs(c['angle']):.1f}°"
    return a,panel(jd,t["angle"],A,B,box=hip),[f"{abs(t['angle']):.1f}°",ca,A,B]
if __name__=="__main__":
    with ThreadPoolExecutor(6) as e: res={a:(i,t) for a,i,t in e.map(do,[(jd,r) for jd in LIM for r,_ in rows])}
    lab=230; Wd=lab+X*(W+10)+20; Hd=TM+4*(H+TX+22)+20
    I=Image.new("RGB",(Wd,Hd),(255,255,255)); D=ImageDraw.Draw(I); ink=(28,30,36)
    D.text((LM,14),"Largest angle of each joint, all others straight",font=F(46,True),fill=ink)
    x=1230; 
    for cl,s in ((CA,"blocking pair, part 1"),(CB,"blocking pair, part 2"),(CD,"rods and horns"),((0,0,0),"ring: contact point"),((120,124,132),"thin line: straight pose")):
        D.rectangle([x,34,x+26,58],fill=cl); D.text((x+36,26),s,font=F(28),fill=ink); x+=70+int(D.textlength(s,font=F(28)))+20
    D.text((LM+0,TM-58),"",font=F(24),fill=ink)
    for c,jd in enumerate(LIM):
        x=lab+c*(W+10); D.text((x+W/2,TM-70),TITLE[jd],font=F(36,True),fill=ink,anchor="ma")
        D.text((x+W/2,TM-26),"from behind, outer side left" if "roll" in jd else "from the outer side, front left",font=F(22),fill=(90,94,102),anchor="ma")
    for r,(k,name) in enumerate(rows):
        y=TM+12+r*(H+TX+22); D.line([LM,y-2,Wd-20,y-2],fill=(200,203,208),width=2)
        for i,w in enumerate(name.split(" ")): D.text((LM,y+H/2-60+i*40),w,font=F(30,True),fill=ink)
        for c,jd in enumerate(LIM):
            im,t=res[jd,k]; x=lab+c*(W+10)
            if im: I.paste(im,(x,y+4))
            ty=y+H+6; D.text((x+W/2,ty),t[0],font=F(34,True),fill=ink,anchor="ma")
            D.text((x+W/2,ty+44),t[1],font=F(25),fill=(70,74,82),anchor="ma")
            if len(t)>2:
                f=F(23,True); a,b=t[2],t[3]; w1=D.textlength(a,font=f); w2=D.textlength(b,font=f); xs=x+W/2-(w1+w2+34)/2
                D.text((xs,ty+80),a,font=f,fill=CA); D.text((xs+w1+10,ty+80),"x",font=f,fill=ink); D.text((xs+w1+34,ty+80),b,font=f,fill=CB)
    D.text((LM,Hd-34),"* Provisional: no pelvis is designed; the only partner is a box for the assumed hip servo. Large figure = first contact. Designed gap = pair built closer than 0.3 mm. White armour is drawn in every row for orientation only; rows 2 and 3 ignore it. Computer model.",font=F(24),fill=(70,74,82))
    I=I.quantize(200) if False else I; I=I.resize((I.width*3//4,I.height*3//4),Image.LANCZOS); I.save(HERE/"limits.png",optimize=True); print(I.size)

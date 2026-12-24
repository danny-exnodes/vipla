"""the pins in through holes, with their joint turned: how far they slide towards the servo side"""
from e_order import *
nice()
E_=np.array(KIN['joints']['elbow']['axis']); 
for j,pins,d,ang,fix in (('neck_yaw',('h_neck_pin_2','h_neck_pin_3'),(0,0,-1),(-60,-45,-30,-15,0,15,30,45,60),['chest','abdomen']),('neck_pitch',('h_pitch_pin_2','h_pitch_pin_3'),(1,0,0),(-20,-10,0,10,20),['head']),('elbow',('a_elbow_pin_2','a_elbow_pin_3'),E_,(-90,-60,-30,0,35,70),['arm_lower'])):
    jj=KIN['joints'][j]; p=np.array(jj['point'],float); x=np.array(jj['axis'],float); d=np.array(d,float)
    F=[sm(n) for n in UPPER if BODY[n] in fix and hit((np.array(BOX[n][0]),np.array(BOX[n][1])),(p-25,p+25))]
    for n in pins:
        o=[]
        for a in ang:
            aa=-a if j=='neck_pitch' else a      # pins sit in the neck, the head turns: relative turn is the other way
            m=mf(n).transform(mat(x*aa,p,np.zeros(3))); r=None
            for s in np.arange(0.2,9,0.2):
                q=m.translate((d*s).tolist()); b=bb(q)
                if any((q^f).volume()>0.02 for f in F if hit(b,bb(f))): r=round(float(s)-0.2,1); break
            o.append((a,r))
        print(j,n,'slide in mm (None = more than 9):',o,flush=True)

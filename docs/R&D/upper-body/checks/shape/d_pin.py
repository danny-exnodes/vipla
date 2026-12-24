"""the 2 mm pin of the neck: section x = 0, and how far each loose steel pin can slide before something stops it, and how much of it is then still in its module hole"""
from lib import *
nice(); import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P=np.array([[0,1,0],[0,0,1],[1,0,0]],float); fig,a=plt.subplots(figsize=(9,8))
for n,c in (('t_neck_flange','b'),('h_neck_post','k'),('h_neck_pin_2','r'),('h_neck_pin_3','m'),('t_neck_yaw_servo','g'),('t_chest_core','c'),('t_neck_key','y'),('h_neck_ring','orange')):
    for q in mf(n).transform(np.c_[P,np.zeros(3)]).slice(0.0).to_polygons(): a.plot(*np.vstack([q,q[:1]]).T,c,lw=1.2,label=n)
a.set_xlim(-16,16); a.set_ylim(388,414); a.set_aspect('equal'); h,l=a.get_legend_handles_labels(); u=dict(zip(l,h)); a.legend(u.values(),u.keys(),fontsize=8); plt.savefig(CACHE/'pin.png',dpi=70)
near_=lambda n:[m for m in UPPER+['pelvis_frame','waist_servo','waist_horn'] if m!=n and hit((np.array(BOX[n][0])-12,np.array(BOX[n][1])+12),(np.array(BOX[m][0]),np.array(BOX[m][1])))]
E_=np.array(KIN['joints']['elbow']['axis'])
for n,mod,d in (('h_neck_pin_2','h_neck_post',(0,0,-1)),('h_neck_pin_3','h_neck_post',(0,0,-1)),('h_pitch_pin_2','h_neck_post',(1,0,0)),('h_pitch_pin_3','h_neck_post',(1,0,0)),('a_elbow_pin_2','a_forearm',E_),('a_elbow_pin_3','a_forearm',E_),('a_roll_pin_2','a_upper_arm',(0,-1,0)),('a_shoulder_pin_2','a_yoke',(1,0,0)),('t_waist_pin_2','t_abdomen_core',(0,0,-1)),('t_crunch_pin_2','t_chest_core',(-1,0,0))):
    d=np.array(d,float); m=mf(n); M=[(k,mf(k)) for k in near_(n)]; r=None
    for s in np.arange(0.1,15,0.1):
        q=m.translate((d*s).tolist()); w=[(k,round((q^x).volume(),3)) for k,x in M if (q^x).volume()>0.02]
        if w: r=(round(float(s)-0.1,1),w[0][0]); break
    H=mf(mod).hull(); f=lambda s:(m.translate((d*s).tolist())^H).volume()/m.volume()
    print(n,'slides',r,'share of the pin inside the hull of',mod,'before %.2f after %.2f'%(f(0),f(r[0] if r else 15)))

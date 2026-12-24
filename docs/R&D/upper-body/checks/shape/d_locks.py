from d_pull import *
nice()
EL=np.array(KIN['joints']['elbow']['axis']); 
K=dict(waist=('t_waist_lock_ring','t_waist_cover_disc','t_waist_flange','t_abdomen_core',(0,7.58,290.9),(0,0,1)),
 crunch=('t_crunch_lock_ring','t_crunch_cover_disc','t_crunch_flange','t_chest_core',(15.8,7.58,323.5),(1,0,0)),
 shoulder=('a_shoulder_ring','a_shoulder_disc','t_shoulder_flange','a_yoke',(-44.3,-8.3,374.4),(-1,0,0)),
 roll=('a_roll_ring','a_roll_disc','a_roll_flange','a_upper_arm',KIN['joints']['shoulder_roll']['point'],(0,1,0)),
 elbow=('a_elbow_ring','a_elbow_disc','a_elbow_flange','a_forearm',KIN['joints']['elbow']['point'],-EL),
 neck=('h_neck_ring','h_neck_disc','t_neck_flange','h_neck_post',(0,0,404.5),(0,0,1)),
 pitch=('h_pitch_ring','h_pitch_disc','h_pitch_flange','h_neck_post',(0,0,436),(-1,0,0)))
def V(a,b): return round((a^b).volume(),3)
if __name__=="__main__":
  for k,(r,d,f,m,p,ax) in K.items():
      R,D,F,M=[sm(x) for x in (r,d,f,m)]; p=np.array(p,float); ax=np.array(ax,float); ax/=np.linalg.norm(ax); z=np.zeros(3)
      pull_f=[(s,V(R.transform(mat(z,p,ax*s)),F)) for s in (0.05,0.1,0.2,0.4)]
      pull_m=[(s,V(R.transform(mat(z,p,-ax*s)),M)) for s in (0.05,0.1,0.2,0.4)]+[(s,'out',V(R.transform(mat(z,p,ax*s)),M)) for s in (0.1,0.4)]
      tr={}
      for sg in (1,-1):
          L=[]
          for a in (1,2,3,5,7,10,14,20,30,45,60,75,85,90):
              T=mat(ax*a*sg,p,z); q=R.transform(T); L.append((a,V(q,M),V(q,F),V(q,D)))
          tr[sg]=L
      dt={sg:[(a,V(D.transform(mat(ax*a*sg,p,z)),M),V(D.transform(mat(ax*a*sg,p,z)),R)) for a in (1,3,6,10,20,45,90)] for sg in (1,-1)}
      dp=[(s,V(D.transform(mat(z,p,ax*s)),M)) for s in (0.05,0.1,0.2,0.3,0.5,0.7,0.9,1.2,1.6,2.2)]
      print('==',k); print(' ring against flange when module pulls off:',pull_f); print(' ring in module:',pull_m)
      for sg in tr: print(' ring turned',sg,'(deg, module, flange, disc):',tr[sg])
      for sg in dt: print(' disc turned',sg,'(deg, module, ring):',dt[sg])
      print(' disc pulled out (mm, module):',dp)

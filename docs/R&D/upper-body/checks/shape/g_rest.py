"""exact overlap of all pairs at rest (upper body, seam to the pelvis, both sides), and the rim access of three lock rings"""
from lib import *
import lib
nice()
A=[n for n in UPPER]+['pelvis_frame','waist_servo','waist_horn','front_cover','rear_plate','roll_cover']; A+=['R_'+n for n in A if PARTS[n]['copies']==2]; R=[]
for i,a in enumerate(A):
    for b in A[i+1:]:
        if a.startswith('R_') and (b.startswith('R_') or b in PARTS and False): continue
        if hit(np.array(BOX[a]),np.array(BOX[b])) and (sm(a)^sm(b)).volume()>0.03:
            v=(mf(a)^mf(b)).volume(); R.append((round(v,3),a,b))
            if len(lib._C)>14: lib._C.clear()
R.sort(reverse=True); print(len(R),'pairs over 0.03;',[r for r in R if r[0]>0.05]); print('pins:',[r for r in R if 'pin' in r[1]+r[2]])

"""is the shank of every split peg two solid halves? pieces and area in a slice in the middle of the shank"""
from c_pegs import *
nice()
R=json.load(open(HERE/'c_pegs.json')); bad=0; n=0
for r in R:
    s=ORD[r['step']-1]; d=s.get('way_out_world')
    if d is None: d=next(np.array(p,float).reshape(4,4)[:3,3] for p in s['path'] if np.linalg.norm(np.array(p,float).reshape(4,4)[:3,3])>.3)
    F=frame(d); q=None
    for p in r['pegs']:
        if 'half' not in p: continue
        q=q or mf(r['part']).transform(np.c_[F,np.zeros(3)]); c=F@np.array(p['at'],float); L=min(h['L'] for h in p['half']); n+=1; o=[]
        for z in (0.35*L,0.55*L,0.75*L):
            k=[a.area() for a in (q.slice(c[2]+z)^m3.CrossSection.circle(p['barb_d']/2+0.05,48).translate(c[:2].tolist())).decompose() if a.area()>0.002]; o.append((len(k),round(sum(k),2)))
        full=np.pi*(p['barb_d']/2-0.12)**2-p['slot']*(p['barb_d']-0.24)
        if any(a!=2 or v<0.8*full for a,v in o): bad+=1; print('NOT TWO SOLID HALVES',r['step'],r['part'],p['at'],'(pieces, mm2)',o,'expected about',round(full,2))
    lib_c=None
print(n,'pegs,',bad,'bad')

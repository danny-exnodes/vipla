from common import *
leg=[n for n,p in MAN.items() if p['module']=='leg' and p['link'] not in('thigh',)]
G={n:load(n) for n in leg}
for n,g in G.items():
    b=np.round(g.bounding_box(),1); 
    if b[2]<-5: print(n,MAN[n]['link'],b[:3],b[3:],round(g.volume()), g.status() if g.is_empty() else '')
sh=G['shin_shell']
print('gaps to shell:')
for n,g in G.items():
    if n!='shin_shell':
        d=sh.min_gap(g,3); 
        if d<3: print('  ',n,round(d,2),round(ov(sh,g),3))

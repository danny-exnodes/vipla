import sys,pickle; sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import frame_pelvis as f, numpy as np
P=f.build(); o={n:(b,np.asarray(f.tm(m).vertices),np.asarray(f.tm(m).faces)) for n,(b,m,w) in P.items()}
for i,p in enumerate((-10,5,15,25,35,45)): t=f.tm(f.p_link(p)); o[f"plink{i}"]=("yoke_way",t.vertices,t.faces); t=f.tm(f.p_crankpin(p)); o[f"pcrank{i}"]=("yoke_way",t.vertices,t.faces)
for i,p in enumerate((-5,0,5,10,15,20)): t=f.tm(f.r_link(p)); o[f"rlink{i}"]=("pel_way",t.vertices,t.faces)
pickle.dump(o,open("frame.pkl","wb")); print({n:v[0] for n,v in o.items()})

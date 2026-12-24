from lib import *
def one(n):
    t=trimesh.load(SNAP/'stl'/PARTS[n]['file'],process=False); t.merge_vertices(digits_vertex=6)
    try: m=to_m(t).simplify(0.003)
    except Exception as ex: return n,None,str(ex)
    g=m.to_mesh64(); np.savez(CACHE/('s_'+n+'.npz'),v=np.asarray(g.vert_properties)[:,:3],f=np.asarray(g.tri_verts))
    a,b=bb(m); return n,[a.tolist(),b.tolist()],int(m.num_tri())
if __name__=='__main__':
    nice()
    with pool(5) as p: R=list(p.imap_unordered(one,list(PARTS),chunksize=3))
    B={}
    for n,b,k in R:
        if b is None: print('LOAD',n,k); continue
        B[n]=b
        if PARTS[n]['copies']==2: B['R_'+n]=[[-b[1][0]]+b[0][1:],[-b[0][0]]+b[1][1:]]
    json.dump(B,open(CACHE/'boxes.json','w')); print(len(B),'solids, triangles',sum(k for _,b,k in R if b))

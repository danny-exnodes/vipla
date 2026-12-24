from lib import *
def one(n):
    m=sm(n); k=m.num_tri(); q=m.simplify(0.02) if k>8000 else m; g=q.to_mesh64(); np.savez(CACHE/('c_'+n+'.npz'),v=np.asarray(g.vert_properties)[:,:3],f=np.asarray(g.tri_verts)); return n,k,q.num_tri(),q.volume()-m.volume()
if __name__=='__main__':
    nice()
    with pool(5) as p: R=list(p.imap_unordered(one,list(PARTS),chunksize=3))
    R.sort(key=lambda r:-r[2]); print(sum(r[1] for r in R),sum(r[2] for r in R),R[:8])

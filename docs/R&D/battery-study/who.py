import json, numpy as np, trimesh, manifold3d as mf
R='docs/R&D/upper-body/whole/out/'; m=json.load(open(R+'manifest.json',encoding='utf8'))['parts']
B={'A ngực sau, sau cổ, 66x37x19':((66,37,19),(-33,-36.5,380.5)),
 'B ngực sau 72x35x15':((72,35,15),(-36,-37,380.5)),
 'C ngực sau 1 cell 66x19x19':((66,19,19),(-34,-36,380.5)),
 'D bụng trước 51x15x29':((51,15,29),(-26,16.5,313.5)),
 'E bụng trước 56x12x31':((56,12,31),(-32,16.5,313)),
 'F ngực giữa 56x31x12':((56,31,12),(-30,4,331)),
 'G bụng dưới 37x19x66':((37,19,66),(-18,18,279))}
bx={k:mf.Manifold.cube(s).translate(c) for k,(s,c) in B.items()}; hit={k:[] for k in B}
for p in m:
    t=trimesh.load(R+'stl/'+p['file']); lo,hi=t.bounds
    for s in ([1,-1] if p.get('copies',1)==2 else [1]):
        l,h=(lo,hi) if s>0 else (np.array([-hi[0],lo[1],lo[2]]),np.array([-lo[0],hi[1],hi[2]]))
        for k,(S,c) in B.items():
            if (l>np.add(c,S)).any() or (h<np.array(c)).any(): continue
            M=mf.Manifold(mf.Mesh(t.vertices.astype(np.float32),t.faces.astype(np.uint32)))
            if s<0: M=M.mirror((1,0,0))
            v=(M^bx[k]).volume()
            if v>1: hit[k].append((round(v),p['name']+('' if s>0 else '_R'),p.get('link',p.get('body',''))))
for k in B:
    V=np.prod(B[k][0]); print('\n'+k,'box cm3 %.1f'%(V/1e3),'blocked %.1f %%'%(100*sum(h[0] for h in hit[k])/V)); print(sorted(hit[k],reverse=True)[:14])

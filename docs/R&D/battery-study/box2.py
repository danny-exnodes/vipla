import numpy as np, itertools
f=np.load('env/cache/upper-body/battery/f.npz'); occ=np.load('env/cache/upper-body/battery/occ.npz')['occ']; H=.5; lo=np.array([-75,-75,245.])
for tag,F in (('as is',f['hull']&~occ),('hollow core',f['hull']&~f['o2'])):
  I=np.pad((~F).astype(np.int32),((1,0),)*3).cumsum(0).cumsum(1).cumsum(2)
  for z in ((57,31,17),(66,37,19),(66,19,19)):
    r=[]
    for pz in set(itertools.permutations(z)):
      a,b,c=(int(q/H) for q in pz); 
      def X(i,j,k): return I[(slice(a,None) if i else slice(None,-a)),(slice(b,None) if j else slice(None,-b)),(slice(c,None) if k else slice(None,-c))]
      v=X(1,1,1)-X(0,1,1)-X(1,0,1)-X(1,1,0)+X(0,0,1)+X(0,1,0)+X(1,0,0)-X(0,0,0)
      for _ in range(3):
        i=np.unravel_index(v.argmin(),v.shape); r.append((round(100*v[i]/(a*b*c),1),pz,(lo+np.array(i)*H).tolist()))
        s=tuple(slice(max(0,q-24),q+24) for q in i); v[s]=10**9
    r.sort(); print(tag,z,*r[:5],sep='\n   ')

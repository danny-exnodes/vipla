import re,collections
from lib import *
nice()
# servos
c=collections.Counter(); c2=collections.Counter()
for p in MAN['parts']:
    w=p.get('what','')
    if re.search(r'STS3032|SCS0009',w) and 'Feetech' in w:
        t=re.search(r'STS3032|SCS0009',w).group(); c[(p['module'],t)]+=p['copies']; c2[t]+=p['copies']; print(p['name'],p['copies'],p['module'],w[:60])
print(dict(c),dict(c2),'total',sum(c2.values()))
rx=re.compile(r'screw|thread|\bnuts?\b|glue|adhesive|epoxy|cyanoacryl|\bbolts?\b|\bM[1-6]\b|solder|weld|cement|ốc|vít|keo',re.I)
def walk(o,path=''):
    if isinstance(o,dict):
        for k,v in o.items():
            if rx.search(str(k)): print('KEY',path,k)
            walk(v,path+'/'+str(k))
    elif isinstance(o,list):
        for i,v in enumerate(o): walk(v,path+'[%d]'%i)
    elif isinstance(o,str) and rx.search(o): print('TEXT',path,o[:220])
for f in ('manifest.json','kinematics.json','build-order.json','merge.json','check.json'):
    print('--',f); walk(json.load(open(SNAP/f,encoding='utf8')))
placed=set()
for s in ORD: placed|={x for x in s.get('parts',[])}
alln=set(PARTS)|{'R_'+n for n,p in PARTS.items() if p['copies']==2}
print('no step:',sorted(alln-placed)); print('step without part:',sorted(placed-alln))
print('no body:',sorted(n for n in PARTS if n not in BODY))
print('copies arm:',collections.Counter((p['module'],p['copies']) for p in MAN['parts'] if p['name'] in UPPER))
print('stl without manifest:',sorted({f.name for f in (SNAP/'stl').iterdir()}-{p['file'] for p in MAN['parts']}))
arm=[n for n in UPPER if PARTS[n]['module']=='arm' and PARTS[n]['copies']!=2]; print('arm single:',arm)
# x range: left parts must be x<0, middle parts symmetric
for n in UPPER:
    m=mf(n); lo,hi=bb(m)
    if PARTS[n]['copies']==2:
        if hi[0]>0: print('left part crosses x=0:',n,lo.round(2),hi.round(2))
    else:
        M=m.mirror((1,0,0)); d=(m-M).volume(); 
        if d>0.02*m.volume(): print('middle part not symmetric:',n,'%.1f of %.1f mm3'%(d,m.volume()),lo.round(1),hi.round(1))
# l/r pairs
for n in UPPER:
    if n.endswith('_l') and n[:-2]+'_r' in PARTS:
        a=mf(n).mirror((1,0,0)); b=mf(n[:-2]+'_r'); print('pair',n,'diff %.3f / %.3f of %.1f'%((a-b).volume(),(b-a).volume(),b.volume()))

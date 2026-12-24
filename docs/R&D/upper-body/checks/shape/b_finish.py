"""true thickness map of the worst places with a second method: largest ball inside the wall (distance to the nearest other surface), and all pegs whose shank is not solid"""
from lib import *
nice()
import json
B=json.load(open(HERE/'b_walls.json')); L=[]
for r in B:
    for q in r['sheets']:
        L.append((q['area'],r['name'],q['med'],q['min'],q['half_width'],q['at'],q['ext']))
def cls(x):
    a,n,med,mn,hw,at,ext=x
    return 'sheet' if hw>=0.75 and a>=1.0 else ('strip' if hw>=0.45 else 'rim')
import collections
print(collections.Counter(cls(x) for x in L))
S=[x for x in L if cls(x)!='rim' and x[2]<0.55]; S.sort(key=lambda x:x[2])
for x in S[:32]: print(cls(x),x)

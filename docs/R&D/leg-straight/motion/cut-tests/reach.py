import json,pathlib
G=pathlib.Path(__file__).parent; C=json.load(open(G/"cuts.json"))
RES=lambda n:n
def rank(o):
    x=o["changed_area_mm2"]; return (x["concept"]["largest"],x["ring"]["largest"])
for jd,L in C.items():
    p=json.load(open(G/f"peel_{jd.replace(' ','_')}.json")); t={(x["a"],x["b"]):abs(x["angle"]) for x in p["list"]}
    Ts=sorted({int(v) for q in L for v in q["at"]})
    print("=====",jd)
    for v in Ts:
        row=[];bad=[]
        for q in L:
            k=q["a"],q["b"]
            if t.get(k,999)>=v: continue
            o=q["at"].get(str(v),{})
            S=[(rank(x["raw"]),n,x["raw"]["volume_mm3"],x["raw"]["pieces_left"]>x["raw"]["pieces_before"]) for n,x in o.items() if x["raw"]]
            if not S: bad.append((t[k],*k,"no cuttable part" )); continue
            S.sort(key=lambda s:(max(s[0][0]/.5,s[0][1]/1.0)>1 or s[3],s[2])); b=S[0]
            (row if max(b[0][0]/.5,b[0][1]/1.0)<=1 and not b[3] else bad).append((t[k],*k,"cut",*b))
        print(v,"hidden ok:",[(r[0],r[5],r[6],r[4]) for r in sorted(row)]); 
        for b in sorted(bad): print("      NOT hidden",b)

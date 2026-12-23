s=open("cuts.py").read()
s=s.replace('G/"buf/','G.parent.parent/"singlejoints/buf/').replace('G/f"buf/','G.parent.parent/f"singlejoints/buf/')
i=s.index('if __name__=="__main__":')
s=s[:i]+'''if __name__=="__main__":
    t0=time.time(); tasks=[]; old=json.load(open(G/"cuts_old.json")); 
    for jd in TARGET:
        r=json.load(open(G/f"peel_{jd.replace(' ','_')}.json")); q=json.load(open(G.parent.parent/f"singlejoints/peel_{jd.replace(' ','_')}.json")); o={(x["a"],x["b"]):abs(x["angle"]) for x in q["list"]}
        for x in r["list"]:
            k=x["a"],x["b"]; a=abs(x["angle"])
            if jd.startswith("hip") and a<90 or any(a<t<=o.get(k,999) for t in TARGET[jd]): tasks.append((jd,*k,a,None if x["clear_angle"] is None else abs(x["clear_angle"]),x["running_fit"]))
    print(len(tasks),"pairs",flush=True)
    with ProcessPoolExecutor(7,initializer=init) as e:
        for f in as_completed([e.submit(job,t) for t in tasks]):
            jd,a,b,res=f.result(); old[jd]=[q for q in old[jd] if (q["a"],q["b"])!=(a,b)]+[dict(a=a,b=b,at={str(k):v for k,v in res.items()})]; print(jd,a,b,list(res),round(time.time()-t0),flush=True)
    json.dump(old,open(G/"cuts.json","w"))
'''
open("cuts.py","w").write(s)
v=open("verify.py").read()
a='''    r=L.free_range(j,d,jobs=1)
    f=lambda'''
assert a in v
v=v.replace(a,'''    # the cut is a union of 0.5 deg steps: tiny ridges stay, so the cut pairs themselves count from 0.02 mm3; all other pairs from the first overlap
    r=L.free_range(j,d,jobs=1,remove=list(P) if mode=="touch" else ())
    if mode=="touch":
        L.touch=0.02; e=min((x for x in (L.free_range(j,d,[a,b],jobs=1)["touch"] for a,b in P) if x),key=lambda x:abs(x["angle"]),default=None)
        if e and abs(e["angle"])<abs(r["touch"]["angle"]): r["touch"]=e
    f=lambda''')
open("verify.py","w").write(v)

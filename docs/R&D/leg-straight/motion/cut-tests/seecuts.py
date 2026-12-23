import json,pathlib
G=pathlib.Path(__file__).parent; C=json.load(open(G/"cuts.json"))
def h(o): 
    if o is None: return "-"
    x=o["changed_area_mm2"]; return f"{o['volume_mm3']}mm3 vis{x['concept']['largest']:.1f}/{x['ring']['largest']:.1f}{' SPLIT' if o['pieces_left']>o['pieces_before'] else ''}"
for jd,L in C.items():
    p=json.load(open(G/f"peel_{jd.replace(' ','_')}.json")); t={(x["a"],x["b"]):(abs(x["angle"]),x["clear_angle"]) for x in p["list"]}; n={(x["a"],x["b"]):x["angle"] for x in p["only_nearer_than_margin"]}
    print("=====",jd)
    for q in sorted(L,key=lambda q:t.get((q["a"],q["b"]),(999,0))[0]):
        k=q["a"],q["b"]; print(k,t.get(k),n.get(k,""))
        for v in list(q["at"])[:1]+list(q["at"])[-1:]:
            print("    @",v," | ".join(f"{m}: raw {h(o['raw'])}, margin {h(o['margin'])}" for m,o in q["at"][v].items()) or "neither part can be cut")

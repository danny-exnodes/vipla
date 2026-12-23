import sys, json, time, pathlib
G=pathlib.Path(__file__).parent
sys.path.insert(0, "D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/motion")
import sim
if __name__=="__main__":
    L=sim.Leg(G/"geo")
    for j in sim.JOINTS:
        for d in sim.JOINTS[j]:
            t=time.time(); r=L.peel(j,d,through_frame=True); (G/f"peel_{j}_{d}.json").write_text(json.dumps(r,indent=1))
            print(j,d,round(time.time()-t,1),"s",len(r["list"]),"pairs",flush=True)
            for x in r["list"][:9]+[x for x in r["list"][9:] if x["groups"]==["frame"]*2]: print("  ",x["angle"],x["clear_angle"],x["gap_to_keep_mm"],x["a"],x["b"],x["groups"])
            print("  near",r["only_nearer_than_margin"][:12],flush=True)
    L.close()

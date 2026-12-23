s=open("final.py",encoding="utf-8").read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r('''t=abs(x["angle"]); s=(x["at_touch"] or {}).get("speed_mm_per_deg"); c=x["clear_angle"]; est=c is None
        if est: c=max(0,t-0.3/s) if s else None
''','''t=abs(x["angle"]); c=x["clear_angle"]
''')
r('clear_is_estimate=est,gap_at_0_mm','keep=x["gap_to_keep_mm"],gap_at_0_mm')
r('''estimated=bool(h.get("clear_is_estimate"))),''','''gap_to_keep_mm=KEEP(h)),''')
r('if not r.get("clear_is_estimate")]','if KEEP(r)>=0.3]')
r('def brief(o):','''KEEP=lambda r:0.3 if r.get("keep") is None else r["keep"]
def brief(o):''')
r('clearance_is_estimate=r["clear_is_estimate"],','gap_to_keep_mm=r["keep"],')
r('motion/sim.py, unchanged; self tests 9 of 9','motion/sim.py, corrected 22 Dec 2026 (contact counts from the first overlap); self tests 11 of 11')
r('overlap grew by more than 0.02 mm3 over the straight pose','overlap grew by more than 0.000001 mm3 over the straight pose, that is the first overlap. Bearings gave 0 over their range')
i=s.index('   clearance_0_3="first angle'); j=s.index('   groups="frame = bones')
s=s[:i]+'''   clearance_0_3="first angle at which a pair has less than 0.3 mm. A pair designed closer than that (list pairs_closer_than_0_32_at_0_deg) counts from the angle where it has lost more than 0.01 mm of its designed gap; gap_to_keep_mm gives the value used. Bearings (closer than 0.06 mm: pins, horns, cups) are tested for contact only.",
'''+s[j:]
i=s.index('   independent_check='); j=s.index('   cuts="volume')
s=s[:i]+'''   independent_check="46 pairs in the 6 knee and ankle directions compared with a separate program (own kinematics, surface points): this tool reports contact 0.00 to 0.31 deg earlier, never later; no pair is missing on either side",
   rod_spin="free spin of the ankle rods set to either end instead of the middle: frame limits change by 0.03 deg at most",
'''+s[j:]
r('swept in 1 deg steps, no clearance added.','swept in 1 deg steps, no clearance added. Pairs whose contact angle did not cross a target in the correction of 22 Dec keep the earlier volumes, which can lack up to 0.02 mm3.')
r('''a temporary copy, simulator run again with all 112 parts. 'touch' = cut without clearance,''','''a temporary copy, simulator run again with all 112 parts. 'touch' = cut without clearance (the cut pairs themselves count from 0.02 mm3 there, because the stepwise cut leaves tiny ridges),''')
r('0.27 mm gap at 0 deg. It alone stops the hip at 14.4 forward and 48.1 rearward; thigh bone and all other thigh parts pass the box up to 130 forward. Rearward the hip strut follows at 77.1."','0.27 mm gap at 0 deg. It alone stops the hip at %.1f forward and %.1f rearward; thigh bone and all other thigh parts pass the box up to 130 forward. Rearward the hip strut follows at %.1f."%(out["hip forward"]["peel"][0]["touch"],-out["hip rearward"]["peel"][0]["touch"],-out["hip rearward"]["peel"][1]["touch"])')
r('n["note"]="no contact found' if False else 'lim[n]["note"]="no contact found up to 130 deg','lim[n]["note"]="no contact found up to 130 deg')
open("final.py","w",encoding="utf-8").write(s)
p=open("pic.py",encoding="utf-8").read()
a='''ca=f"0.3 mm gap: {'~' if c['estimated'] else ''}{abs(c['angle']):.1f}°"
    if c["estimated"] and c["angle"]==0: ca="0.3 mm gap: none at 0°"'''
assert a in p
p=p.replace(a,'''ca=f"{'0.3 mm gap' if c['gap_to_keep_mm']>=0.3 else 'designed gap'} kept to {abs(c['angle']):.1f}°"''')
a="assumed hip servo . White"
assert a in p
p=p.replace(a,"assumed hip servo. Large figure = first contact. Designed gap = pair built closer than 0.3 mm. White")
open("pic.py","w",encoding="utf-8").write(p)

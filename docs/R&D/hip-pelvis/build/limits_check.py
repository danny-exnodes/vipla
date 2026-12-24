"""After interface_check.py: smallest outward roll with both knees bent alike; positive controls of the test. -> ../out/limits.json"""
from interface_check import *
def legs_only(a):
    import interface_check as I
    if "S" not in vars(I): I.setup()
    l = a; out = []; A = leg(*l); cross(A, mirr(leg(*l)), "leg-leg", out, reach=.3); return a, out
if __name__ == "__main__":
    import interface_check as I
    with ProcessPoolExecutor(7) as ex:
        LIM = {}
        for k in (30, 45, 60, 90):
            for p in (-10, 0, 10, 20, 30, 45):
                LIM[f"knee {k} pitch {p}"] = "none up to 20"
            for a, out in ex.map(legs_only, [(p, r, k, 0, 0) for p in (-10, 0, 10, 20, 30, 45) for r in range(20, -6, -1)]):
                if not out and (LIM[f"knee {k} pitch {a[0]}"] == "none up to 20" or LIM[f"knee {k} pitch {a[0]}"] == a[1] + 1): LIM[f"knee {k} pitch {a[0]}"] = a[1]
        print(LIM)
        e = lambda p, r: (p, r, 0, 0, 0); C = {}
        for name, q in {"roll 10 inward (known stop at 8)": e(0, -10), "rearward 14 (known stop at 11)": e(-14, 0), "outward 28 at 45 forward": e(45, 28), "forward 52": e(52, 0)}.items():
            o = pair((q, q, .3)); C[name] = [x[:5] for x in o[2]][:6]; print(name, C[name][:4])
    json.dump(dict(smallest_roll_with_both_knees_alike=LIM, positive_controls=C), open(O / "limits.json", "w"), indent=1)

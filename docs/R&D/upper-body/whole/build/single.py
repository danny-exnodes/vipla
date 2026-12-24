"""single.py <merged folder> <jobs> <joint>...: one joint alone in steps of 1 degree over its whole range (left side), other joints only as far as the pose rules lift them; uses the repository checker"""
import sys, collections
sys.path.insert(0, "docs/R&D/upper-body/tools")
def main():
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    folder, jobs, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    with Engine(Model.load(folder), jobs) as E:
        m = E.mech; J = m.joints
        for n in names:
            j = n if n in J else "L." + n; lo, hi = J[j]; Q, out = [], 0
            for v in range(int(lo), int(hi) + 1):
                q = checks.lifted(m, {j: float(v)}) if v else {}
                if len(checks.beside(m, q)) != 1 or checks.beside(m, q)[0] != q or checks.forbidden(m.kin, q): out += 1; continue
                try: E.transforms(q); Q.append(q)
                except Exception: out += 1
            by = collections.defaultdict(list)
            for c, more in checks.excess(E, Q):
                if not checks.round_seat(E, c): by[c.a, c.b].append((round(more, 3), c.q.get(j, 0)))
            print(j, len(Q), "poses,", out, "left out by the rules:", {k: (max(r)[0], "mm3", min(x[1] for x in r), "to", max(x[1] for x in r)) for k, r in by.items()} or "no contact", flush=True)
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main()

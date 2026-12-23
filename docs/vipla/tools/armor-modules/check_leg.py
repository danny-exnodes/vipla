"""Kiểm giáp mô-đun chân trái: (1) va chạm qua tầm gập từng khớp + mọi tư thế (cả tư thế chân phải lấy gương),
(2) thành mỏng, (3) mép liền: độ lệch của đường mép so với chính nó làm trơn 2 mm.

    "$VIPLA_PY" check_leg.py --vp <VPII> --mods <leg_L>"""
import argparse, itertools, json, pathlib, sys
import numpy as np
import trimesh
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "frame"), str(HERE.parent / "armor-shell")]
from kin_common import joint_matrix  # noqa: E402
import make_shell as MS  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--vp", required=True); ap.add_argument("--mods", required=True); a = ap.parse_args()
F, D = pathlib.Path(a.vp), pathlib.Path(a.mods)
by = {j["child"]: j for j in json.loads((F / "joints.json").read_text(encoding="utf-8"))["joints"]}
MJ = json.loads((D / "modules.json").read_text(encoding="utf-8")); mods = MJ["modules"]; by |= {j["child"]: j for j in MJ["info"].get("slides", [])}
LK = ("hipyoke_L", "thigh_L", "shin_L", "ankle_L", "foot_L")


def world(ang):
    T = {}
    def t(l):
        if l not in by:
            return np.eye(4)
        if l not in T:
            T[l] = t(by[l]["parent"]) @ joint_matrix(by[l], ang)
        return T[l]
    return {l: t(l) for l in LK + ("kneecap_L", "thigh_front_L")}


items = []
for n, m in mods.items():
    tm = trimesh.load(D / f"{n}.stl"); items.append(("giáp:" + n, m["link"], MS.to_man(tm)))
for l in LK:                                                   # khung thật (khâu in), chân ống đã bỏ cột cũ
    p = D / "frame_changes" / f"{l}.stl"; items.append(("khung:" + l, l, MS.to_man(trimesh.load(p if p.exists() else F / "links" / f"{l}.stl"))))
P = json.loads((F / "poses.json").read_text(encoding="utf-8"))
tests = {"nghỉ": {}}
tests |= {f"gối {v}": {"knee_L": v} for v in range(5, 91, 5)}
tests |= {f"cổ chân {v}": {"ankle_pitch_L": v} for v in range(-45, 26, 5)}
tests |= {f"hông gập {v}": {"hip_pitch_L": v} for v in range(-60, 1, 10)}
tests |= {f"ngồi {v}": {"hip_pitch_L": -v * .66, "knee_L": v, "ankle_pitch_L": -v / 2} for v in range(10, 91, 10)}
B = ("hip_roll", "hip_pitch", "knee", "ankle_pitch", "ankle_roll")
for k, p in P.items():
    tests["tư thế " + k] = {b + "_L": p.get(b + "_L", 0) for b in B}; tests["gương " + k] = {b + "_L": -p.get(b + "_R", 0) for b in B}
n_all, seen, uniq = len(tests), set(), {}
for k, g in tests.items():                                     # gộp tư thế trùng nhau (làm tròn 2,5°)
    key = tuple(round(g.get(b + "_L", 0) / 2.5) for b in B)
    if key not in seen:
        seen.add(key); uniq[k] = g
tests = uniq; worst = {}
for k, ang in tests.items():
    T = world(ang); Q = [(n, l, MS.xf(m, T[l])) for n, l, m in items]; bb = [np.array(q[2].bounding_box()) for q in Q]
    for i, j in itertools.combinations(range(len(Q)), 2):
        n1, l1, m1 = Q[i]; n2, l2, m2 = Q[j]
        if n1.startswith("khung") and n2.startswith("khung") or (l1 == l2 and k != "nghỉ"):
            continue
        if (bb[i][:3] > bb[j][3:]).any() or (bb[j][:3] > bb[i][3:]).any():
            continue
        v = (m1 ^ m2).volume()
        if v > 0.3 and v > worst.get((n1, n2), (0,))[0]:
            worst[(n1, n2)] = (round(v, 1), k)
print(f"{n_all} tư thế, {len(tests)} tư thế khác nhau; cặp chạm > 0,3 mm³: {len(worst)}")
for (x, y), (v, k) in sorted(worst.items(), key=lambda t: -t[1][0]):
    print(f"   {x} × {y}: {v} mm³ ({k})")
for n in mods:
    w = MS.wall_rays(trimesh.load(D / f"{n}.stl")); mods[n]["wall_p1_p5_p50"] = w
    print(f"{n:20s} thành p1/p5/p50 {w}")
json.dump(dict(tests=len(tests), collisions=[[x, y, v, k] for (x, y), (v, k) in worst.items()], walls={n: m["wall_p1_p5_p50"] for n, m in mods.items()}),
          open(D / "check.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

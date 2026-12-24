"""Dữ liệu cho hai cảnh "kẹt" và "cách giải" của video tập 2: chân đủ giáp TRƯỚC khi khoét, phần nhựa đã khoét bỏ, chỗ chạm thật.

    "$VIPLA_PY" docs/vipla/tools/legs/prep_fix.py      → env/cache/legs4/fix/ (không vào git)

Trước: docs/R&D/leg-straight/build/out (khung mới, giáp chưa khoét). Sau: mẫu trong parts.LEG. Hai mẫu cùng hệ toạ độ và cùng khớp."""
import json
import os
import sys

import parts as P

P.low()
OLD = P.ROOT / "docs/R&D/leg-straight/build/out"
os.environ["LEG4_DIR"] = str(OLD)
import numpy as np  # noqa: E402

sys.path[:0] = [str(P.ROOT / "docs/vipla/tools/armor-modules"), str(P.ROOT / "docs/R&D/leg-sliding/build")]
sys.dont_write_bytecode = True
import check_leg4 as C  # noqa: E402
import check_leg4_motion as M  # noqa: E402
import trimesh  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

OUT = P.ROOT / "env/cache/legs4/fix"
REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
OM = {p["name"]: p for p in json.loads((OLD / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
CUT = {"goi": {"thigh_shell_outer": ["thigh_shell_outer"], "thigh_shell_inner": ["thigh_shell_inner"], "knee_arch": ["arch_side_in", "arch_side_out"]}, "ban_chan": {"instep_plate": ["instep_plate"]}}


def raw(f):
    b = f.read_bytes()
    r = np.frombuffer(b, REC, int(np.frombuffer(b, "<u4", 1, 80)[0]), 84)
    V, i = np.unique(r["v"].reshape(-1, 3), axis=0, return_inverse=True)
    t = i.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return V, t[ok].astype(np.int32), r["a"][ok].astype(np.int32)


def hits(q):
    """Mọi cặp khâu khác nhau chồng nhau ở tư thế q, đủ giáp."""
    _, _, h, _ = M.run((q, 1))
    return h


E = lambda x: float((1 - np.cos(np.pi * np.clip(x, 0, 1))) / 2)


def angles(f):
    """Cảnh kẹt, theo khung hình: gối cố gập ba lần, lần nào cũng dừng ở 19,4°; rồi mũi chân cố nhấc, dừng ở 0,4°. Không vượt góc chạm thật."""
    k = 19.4 * E((f - 125) / 22) - 3.0 * (E((f - 152) / 6) - E((f - 160) / 6)) - 3.0 * (E((f - 172) / 6) - E((f - 180) / 6))
    p = -0.4 * (E((f - 205) / 4) - E((f - 214) / 4) + E((f - 220) / 4) - E((f - 229) / 4) + E((f - 235) / 4))
    back = 1 - E((f - 500) / 40)
    return k * back, p * back, 0.0


def main():
    from assemble import carbon_uv
    OUT.mkdir(parents=True, exist_ok=True)
    link = {n: b for b, q in M.B.items() for n in q}
    same = lambda n: n in P.MAN and (OLD / f"stl/{n}.stl").read_bytes()[84:] == (P.LEG / f"stl/{n}.stl").read_bytes()[84:]
    old = [n for n in OM if not same(n)]
    parts = {}
    for n in old:
        V, t, a = raw(OLD / "stl" / OM[n]["file"])
        x = dict(v=V, t=t, lab=a)
        if any(c == "carbon" for c, _ in OM[n]["paint"].values()):
            x["uv"] = carbon_uv(V)
        np.savez(OUT / f"{n}.npz", **x)
        p = OM[n]
        parts[n] = dict(link=link[n], kind=p["kind"], colour=p["colour"], paint=p["paint"], group=P.group(n) if n in P.MAN else "H", code={"L": "", "R": ""}, vn="(trước) " + P.VN.get(n, n), what=p["what"], hold="mẫu cũ")
    cuts = {}
    for k, L in CUT.items():
        for n, new in L.items():                                       # bề mặt mẫu trước nằm xa mẫu sau hơn 0,4 mm = chỗ đã khoét
            V, t, _ = raw(OLD / f"stl/{n}.stl")
            S = [trimesh.Trimesh(*raw(P.LEG / f"stl/{m}.stl")[:2], process=False) for m in new]
            Q = np.vstack([x.vertices for x in S] + [trimesh.sample.sample_surface_even(x, int(x.area / 0.05), seed=1)[0] for x in S])
            far = cKDTree(Q).query(V, workers=2)[0] > 0.4
            m = trimesh.Trimesh(V, t[far[t].all(1)], process=False)
            f = np.asarray(m.faces)
            e = np.vstack([f[:, :2], f[:, 1:]])
            lab = connected_components(coo_matrix((np.ones(len(e)), e.T), shape=(len(V), len(V))), directed=False)[1][f[:, 0]]
            area = np.bincount(lab, m.area_faces)
            for i, j in enumerate([j for j in np.argsort(-area)[:8] if area[j] > 4]):
                u, g = np.unique(f[lab == j], return_inverse=True)
                np.savez(OUT / f"cut_{n}_{i}.npz", v=V[u] + 0.05 * m.vertex_normals[u], t=g.reshape(-1, 3).astype(np.int32), lab=np.zeros((lab == j).sum(), np.int32))
                cuts[f"cut_{n}_{i}"] = dict(link=link[n], nhom=k, mm2=round(float(area[j]), 1))
    H = {str(q): hits(q) for q in [(19.0, 0, 0), (20.0, 0, 0), (22.0, 0, 0), (0, -0.3, 0), (0, -1.0, 0), (0, 0.5, 0), (0, 1.2, 0)]}
    mat = lambda T: {b: np.round(X[:3], 5).tolist() for b, X in T.items()}
    move = {f: mat(M.pose(*angles(f))[0]) for f in [*range(1, 551, 2), 551]}
    (OUT / "fix.json").write_text(json.dumps(dict(parts=parts, cuts=cuts, hits=H, move=move, bodies=sorted(M.B)), ensure_ascii=False), encoding="utf-8")
    print("khối khác mẫu mới:", len(old), old)
    print("đã khoét (mm² bề mặt):", {k: v["mm2"] for k, v in cuts.items()})
    for q, h in H.items():
        print(q, h)


if __name__ == "__main__":
    main()

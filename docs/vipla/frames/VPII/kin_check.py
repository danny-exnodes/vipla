"""Kiểm tra giáp trên khung VPI qua mọi tư thế (đứng độc lập, không cần mã của bên cloud).

Cần: python 3.10+, numpy, trimesh, manifold3d.
  python kin_check.py --armor <thư mục STL giáp> --map <armor_map.json> [--poses poses.json] [--tol 0.3] [--sweep]

armor_map.json: {"ten_file.stl": "<khâu gắn vào>", ...}; tên khâu = tên file trong envelopes/ (vd "shyoke_R", "thigh_L", "chest").
STL giáp phải ở toạ độ lắp ráp tư thế nghỉ (mm, Z lên, robot nhìn +Y, +X = bên phải robot), giống envelopes/*.stl.

Báo cáo:
  1. giáp chạm khung ở tư thế nghỉ (thể tích giao > tol mm³), kể cả khâu nó gắn vào (giáp không được ăn vào khung);
  2. giáp chạm khung/giáp khác ở 134 tư thế trong poses.json (11 tư thế tải + chuỗi động tác video);
  3. --sweep: tầm quay còn lại của từng khớp khi có giáp, so với joints.json (bước 5°).
"""
import argparse, json, os, itertools
import numpy as np
import trimesh
import manifold3d as m3

HERE = os.path.dirname(os.path.abspath(__file__))


def load_man(path):
    tm = trimesh.load(path, force="mesh")
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def rmat(a, deg):
    a = np.asarray(a, float); a /= np.linalg.norm(a); t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


import sys as _sys
_sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'frame'))
_sys.path.append('D:/Projects/Danny/en-gunpla/docs/vipla/tools/frame')
from kin_common import joint_matrix  # noqa: E402


class Rig:
    def __init__(self):
        J = json.load(open(os.path.join(HERE, "joints.json")))["joints"]
        self.J = {j["name"]: j for j in J}
        self.by_child = {j["child"]: j for j in J}
        self.parent = {"pelvis": "base", **{j["child"]: j["parent"] for j in J}}
        self.order = ["base", "pelvis"]
        while len(self.order) < len(self.parent) + 1:
            for c, p in self.parent.items():
                if c not in self.order and p in self.order:
                    self.order.append(c)

    def world(self, ang):
        T = {"base": np.eye(4), "pelvis": np.eye(4)}
        for g in self.order[2:]:
            j = self.by_child[g]
            M = joint_matrix(j, ang)
            T[g] = T[self.parent[g]] @ M
        return T


def xf(m, M):
    return m.transform([list(map(float, M[i, :4])) for i in range(3)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--armor", required=True); ap.add_argument("--map", required=True)
    ap.add_argument("--poses", default=os.path.join(HERE, "poses.json")); ap.add_argument("--tol", type=float, default=0.3)
    ap.add_argument("--sweep", action="store_true")
    a = ap.parse_args()
    rig = Rig()
    env = {os.path.splitext(f)[0]: load_man(os.path.join(HERE, "envelopes", f)) for f in os.listdir(os.path.join(HERE, "envelopes"))}
    amap = json.load(open(a.map))
    arm = {f: (load_man(os.path.join(a.armor, f)), g) for f, g in amap.items()}
    items = [("bao:" + g, m, g) for g, m in env.items()] + [("giap:" + f, m, g) for f, (m, g) in arm.items()]

    def hits(ang, only_armor=True):
        T = rig.world(ang)
        Q = [(n, xf(m, T[g]), g) for n, m, g in items]
        bb = [np.array(q[1].bounding_box()) for q in Q]
        out = []
        for (i, (na, ma, ga)), (k, (nb, mb, gb)) in itertools.combinations(enumerate(Q), 2):
            if only_armor and not (na.startswith("giap:") or nb.startswith("giap:")):
                continue
            if na.startswith("bao:") and nb.startswith("bao:"):
                continue
            if ga == gb and na.startswith("giap:") and nb.startswith("giap:"):
                continue                       # giáp cùng khâu: được phép dán/ghép vào nhau
            A, B = bb[i], bb[k]
            if (A[:3] > B[3:]).any() or (B[:3] > A[3:]).any():
                continue
            v = (ma ^ mb).volume()
            if v > a.tol:
                out.append((na, nb, round(v, 2)))
        return out

    print("== 1. tư thế nghỉ ==")
    r0 = hits({})
    for h in r0: print("  ", h)
    print("  không chạm" if not r0 else f"  {len(r0)} cặp chạm")
    print("== 2. các tư thế trong", os.path.basename(a.poses), "==")
    poses = json.load(open(a.poses)); worst = {}
    for pn, ang in poses.items():
        for x, y, v in hits(ang):
            if v > worst.get((x, y), (0,))[0]:
                worst[(x, y)] = (v, pn)
    for (x, y), (v, pn) in sorted(worst.items(), key=lambda t: -t[1][0]):
        print(f"   {x} × {y}: {v} mm³ (nặng nhất ở {pn})")
    print("  không chạm" if not worst else f"  {len(worst)} cặp chạm")
    if a.sweep:
        print("== 3. tầm quay còn lại (bước 5°) ==")
        for name, j in rig.J.items():
            lo0, hi0 = j["range_deg"]; res = []
            for sgn, lim in ((1, hi0), (-1, lo0)):
                last = 0
                for d in range(5, int(abs(lim)) + 1, 5):
                    if hits({name: sgn * d}):
                        break
                    last = sgn * d
                res.append(last)
            print(f"   ID{j['id']:02d} {name:15s} khung {lo0:+4d}…{hi0:+4d}  có giáp {res[1]:+4d}…{res[0]:+4d}")


if __name__ == "__main__":
    main()

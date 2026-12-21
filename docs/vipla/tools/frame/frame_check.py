"""Kiểm va chạm khung–khung của một khung Vipla qua mọi tư thế trong poses.json (bao = envelopes/, có cả servo).

    "$VIPLA_PY" docs/vipla/tools/frame/frame_check.py --frame docs/vipla/frames/VPII [--tol 0.3] [--out frame_check.json]

Báo cáo các cặp khâu chạm nhau (thể tích giao > tol mm³), tư thế nặng nhất, và tầm quay còn lại của từng khớp khi
chỉ có khung (bước 5°, đến giới hạn range_deg)."""
import argparse
import importlib.util
import itertools
import json
import os

import numpy as np
import trimesh
import manifold3d as m3


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def xf(m, M):
    return m.transform([list(map(float, M[i, :4])) for i in range(3)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--tol", type=float, default=0.3)
    ap.add_argument("--out", default=""); ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--dense", action="store_true", help="thêm tư thế xen giữa (chuyển động liên tục)")
    ap.add_argument("--clamp-out", default="", help="ghi poses đã thu nhỏ về phía tư thế nghỉ cho tới khi không chạm")
    ap.add_argument("--poses", default="", help="bộ tư thế để kiểm (mặc định <frame>/poses.json)")
    ap.add_argument("--caps", default="", help="thư mục mảnh nửa góc: kiểm cả chúng (như một khâu)")
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(a.frame, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    rig = kc.Rig()
    env = {os.path.splitext(f)[0]: to_man(trimesh.load(os.path.join(a.frame, "envelopes", f), force="mesh"))
           for f in sorted(os.listdir(os.path.join(a.frame, "envelopes")))}
    if a.caps and os.path.isdir(a.caps):
        for f in sorted(os.listdir(a.caps)):
            env[os.path.splitext(f)[0]] = to_man(trimesh.load(os.path.join(a.caps, f), force="mesh"))
    pose_file = a.poses or os.path.join(a.frame, "poses.json")
    poses = json.load(open(pose_file, encoding="utf-8"))
    if a.dense:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from build_frame import dense_poses
        poses = dense_poses(poses)
    if len(env) < 2:
        raise SystemExit(f"LỖI: envelopes/ chỉ có {len(env)} khâu — khung chưa dựng xong, không kiểm được")

    def hits(ang):
        T = rig.world(ang)
        Q = {g: xf(m, T.get(g, np.eye(4))) for g, m in env.items()}
        bb = {g: np.array(q.bounding_box()) for g, q in Q.items()}
        out = []
        for x, y in itertools.combinations(sorted(Q), 2):
            A, B = bb[x], bb[y]
            if (A[:3] > B[3:]).any() or (B[:3] > A[3:]).any():
                continue
            v = (Q[x] ^ Q[y]).volume()
            if v > a.tol:
                out.append((x, y, round(v, 2)))
        return out

    rest = hits({})
    worst = {}
    for pn, ang in poses.items():
        for x, y, v in hits(ang):
            if v > worst.get((x, y), (0,))[0]:
                worst[(x, y)] = (v, pn)
    print("tư thế nghỉ:", rest if rest else "không chạm")
    print(f"qua {len(poses)} tư thế: {len(worst)} cặp chạm")
    for (x, y), (v, pn) in sorted(worst.items(), key=lambda t: -t[1][0]):
        print(f"   {x} × {y}: {v} mm³ (nặng nhất ở {pn})")
    rep = dict(rest=rest, poses=len(poses), pairs=[dict(a=x, b=y, mm3=v, pose=pn) for (x, y), (v, pn) in
                                                  sorted(worst.items(), key=lambda t: -t[1][0])])
    if a.clamp_out:
        # Thu tầm theo nhánh: với tư thế còn chạm, chỉ thu nhỏ góc các khớp trên đường nối hai khâu chạm nhau
        # (về phía tư thế nghỉ), giữ nguyên phần còn lại của động tác.
        par = {j["child"]: j for j in rig.J.values()}
        def chain(l):
            out = []
            while l in par:
                out.append(par[l]["name"]); l = par[l]["parent"]
            return out
        base = json.load(open(pose_file, encoding="utf-8"))
        out, changed = {}, {}
        def bad(ang):
            hs = hits(ang)
            if not hs and a.dense:
                for sc in (0.25, 0.5, 0.75):
                    hs = hits({k: v * sc for k, v in ang.items()})
                    if hs:
                        break
            return hs
        for pn, ang in base.items():
            cur = dict(ang)
            note = {}
            for _ in range(6):
                hs = bad(cur)
                if not hs:
                    break
                x, y, _v = hs[0]
                cx, cy = chain(x), chain(y)
                js = [j for j in set(cx) ^ set(cy) if abs(cur.get(j, 0.0)) > 1e-6]
                if not js:
                    js = [j for j in cur if abs(cur[j]) > 1e-6]
                lo, hi = 0.0, 1.0
                for _ in range(7):
                    mid = (lo + hi) / 2
                    trial = dict(cur); trial.update({j: cur[j] * mid for j in js})
                    if any((p, q) == (x, y) for p, q, _ in bad(trial)):
                        hi = mid
                    else:
                        lo = mid
                cur.update({j: round(cur[j] * lo, 2) for j in js})
                for j in js:
                    note[j] = round(lo, 2)
            if bad(cur):
                cur = {k: 0.0 for k in cur}; note = {"*": 0.0}
            out[pn] = cur
            if note:
                changed[pn] = note
        json.dump(out, open(a.clamp_out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        rep["clamped"] = changed
        print(f"thu tầm {len(changed)}/{len(base)} tư thế")
    if a.sweep:
        rep["range"] = {}
        for name, j in rig.J.items():
            lo0, hi0 = j["range_deg"]; res = []
            for lim in (hi0, lo0):
                sgn = 1 if lim >= 0 else -1
                last = 0
                for d in range(5, int(abs(lim)) + 1, 5):
                    if hits({name: sgn * d}):
                        break
                    last = sgn * d
                res.append(last)
            rep["range"][name] = dict(design=[lo0, hi0], free=[res[1], res[0]])
            print(f"   {name:15s} thiết kế {lo0:+4d}…{hi0:+4d}  quay được {res[1]:+4d}…{res[0]:+4d}")
    if a.out:
        json.dump(rep, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

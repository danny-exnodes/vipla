"""Bắt chốt cho các mảnh giáp chưa có chốt (make_shell đánh dấu "CẦN KEO"): thiết kế theo từng mảnh, không dùng keo.

Với mỗi mảnh thiếu chốt (khâu l, hướng lắp d):
  1. Lấy mẫu điểm q trên mặt trong của mảnh (phía +d của q là vỏ). Bắn tia từ q theo −d: phải trúng khung của khâu l
     trong 6–45 mm, tại f.
  2. Đầu cột t = q − d·4,6 (chỗ cho trụ đỡ: khe 0,2 + lỗ lục giác sâu 3 + da 0,6 + dư). Cột Ø7 mọc từ f tới t (thêm vào
     khung), lỗ lục giác 3,1 sâu 5 ở đầu cột; trụ đỡ Ø7 trên mảnh từ t + 0,2 tới vỏ, có hốc lục giác cho chốt rời.
  3. Kiểm: cột và trụ đỡ không chạm khâu khác (khung) và giáp khâu khác ở mọi tư thế (poses.json + tư thế xen giữa);
     không có phần khung nào của khâu l chắn đường rút mảnh theo +d.
  4. Chọn tối đa 2 điểm cách nhau ≥ 12 mm, ưu tiên cột ngắn. Bên trái là gương bên phải.
Ghi lại: links/, envelopes/ (cột), hardpoints.json (lỗ mới, id ...pf...), assembly/<mảnh> (trụ đỡ), shell_report.json.

    "$VIPLA_PY" docs/vipla/tools/armor-shell/pin_fix.py --frame docs/vipla/frames/VPII --armor docs/vipla/armors/Tusker/vpii"""
import argparse
import importlib.util
import json
import math
import os
import sys

import numpy as np
import trimesh
import manifold3d as m3

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "frame"))
import make_shell as MS  # noqa: E402
from build_frame import dense_poses, rod, hex_hole  # noqa: E402

DIRV = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}
BOSS_L = 4.6
POST_R = 3.5
GAP = 0.2
MX = (1.0, 0.0, 0.0)


def xf(m, M):
    return m.transform([list(map(float, M[i, :4])) for i in range(3)])


def corners(bb):
    lo, hi = bb[:3], bb[3:]
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


def mirror_name(n):
    return n.replace("_R", "_TMP").replace("_L", "_R").replace("_TMP", "_L")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--max-pins", type=int, default=2)
    ap.add_argument("--reach", type=float, default=45.0, help="cột dài nhất (mm)")
    a = ap.parse_args()
    F, A = a.frame, a.armor
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(F, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    rig = kc.Rig()
    poses = dense_poses(json.load(open(os.path.join(F, "poses.json"), encoding="utf-8")))
    Ts = [rig.world({})] + [rig.world(p) for p in poses.values()]
    env = {os.path.splitext(f)[0]: MS.to_man(trimesh.load(os.path.join(F, "envelopes", f), force="mesh"))
           for f in os.listdir(os.path.join(F, "envelopes"))}
    rep = json.load(open(os.path.join(A, "shell_report.json"), encoding="utf-8"))
    amap = json.load(open(os.path.join(A, "armor_map.json"), encoding="utf-8"))
    H = json.load(open(os.path.join(F, "hardpoints.json"), encoding="utf-8"))
    pieces = {p["file"]: p for p in rep["parts"] if p["file"] in amap}
    arm = {f: MS.to_man(trimesh.load(os.path.join(A, "assembly", f), force="mesh")) for f in pieces}
    need = [f for f, p in pieces.items() if any("CẦN KEO" in w for w in p["warnings"])]
    OTH = {("env", k): (m, k) for k, m in env.items()}
    OTH.update({("arm", g): (m, pieces[g]["link"]) for g, m in arm.items()})
    BOX = []
    for T in Ts:                                  # hộp bao (toạ độ thật) của mọi khâu / mảnh ở mỗi tư thế
        d_ = {}
        for key, (m, lk) in OTH.items():
            Tk = T.get(lk, np.eye(4)); c = corners(np.array(m.bounding_box())) @ Tk[:3, :3].T + Tk[:3, 3]
            d_[key] = (c.min(0), c.max(0))
        BOX.append(d_)
    todo = [f for f in need if not pieces[f]["link"].endswith("_L") or mirror_name(f) not in need]
    print("mảnh cần chốt:", len(need), "· xử lý (phải + giữa):", len(todo), flush=True)
    new_posts = {}       # khâu → list khối cột
    added = 0
    for f in todo:
        p = pieces[f]; l = p["link"]; d = np.array(DIRV[p["dir"]], float)
        piece = arm[f]; ptm = MS.to_tm(piece)
        own = env[l]
        pts, fi = trimesh.sample.sample_surface_even(ptm, 1500, seed=3)
        inner = ptm.contains(pts + d * 0.7) if len(pts) else np.zeros(0, bool)
        pts = pts[inner]
        if not len(pts):
            print("  ", f, "không có mặt trong"); continue
        etm = MS.to_tm(own)
        loc, ri, _ = etm.ray.intersects_location(pts - d * 0.3, np.tile(-d, (len(pts), 1)), multiple_hits=False)
        dist = np.full(len(pts), np.inf)
        if len(ri):
            dist[ri] = np.einsum("ij,j->i", pts[ri] - np.asarray(loc), d)
        order = np.argsort(dist)
        chosen = []
        for i in order:
            D = dist[i]
            if not (BOSS_L + 2.0 < D < a.reach):
                continue
            q = pts[i]
            if any(np.linalg.norm(q - c[0]) < 12.0 for c in chosen):
                continue
            fpt = q - d * D; t = q - d * BOSS_L
            post = rod(fpt - d * 1.0, t, POST_R, 16, caps=False)
            boss = rod(t + d * GAP, q + d * 0.7, POST_R, 16, caps=False)
            # đường rút mảnh theo +d không vướng khung của chính khâu (trừ cột vừa thêm)
            pull = rod(t + d * 0.6, t + d * 45.0, POST_R + 0.6, 12, caps=False)
            if (pull ^ own).volume() > 0.5:
                continue
            # không chạm khâu khác (khung + giáp) ở mọi tư thế (lọc nhanh bằng hộp bao)
            bad = False
            both = post + boss
            bb0 = np.array(both.bounding_box())
            for ti, T in enumerate(Ts):
                Tl = T.get(l, np.eye(4))
                c = corners(bb0) @ Tl[:3, :3].T + Tl[:3, 3]
                wlo, whi = c.min(0), c.max(0)
                W = None
                for key, (m, lk) in OTH.items():
                    if lk == l:
                        continue
                    blo, bhi = BOX[ti][key]
                    if (wlo > bhi).any() or (blo > whi).any():
                        continue
                    if W is None:
                        W = xf(both, Tl)
                    if (xf(m, T.get(lk, np.eye(4))) ^ W).volume() > 0.05:
                        bad = True; break
                if bad:
                    break
            if bad:
                continue
            chosen.append((q, t, d, post, boss))
            if len(chosen) >= a.max_pins:
                break
        print(f"   {f}: {len(chosen)} chốt mới", flush=True)
        if not chosen:
            continue
        sides = [(f, l, chosen, False)]
        mf = mirror_name(f)
        if mf != f and mf in pieces:
            sides.append((mf, pieces[mf]["link"], chosen, True))
        for fn, ln, ch, mir in sides:
            pc = arm[fn]; pinfo = pieces[fn]
            for k, (q, t, d_, post, boss) in enumerate(ch):
                if mir:
                    q = q * [-1, 1, 1]; t = t * [-1, 1, 1]; d_ = d_ * [-1, 1, 1]
                    post = post.mirror(MX); boss = boss.mirror(MX)
                sock = MS.hex_prism(t + d_ * (GAP - 0.2), t + d_ * (GAP + 3.0), 3.1)
                pc = (pc + boss) - sock
                new_posts.setdefault(ln, []).append((post, t, d_))
                hid = f"{ln}.pf.{fn[:-4]}.{k}"
                H.append(dict(id=hid, link=ln, pos=np.round(t, 2).tolist(), normal=np.round(d_, 4).tolist(), hole="D3.1x5",
                              post_mm=round(float(np.linalg.norm(t - (q - d_ * 0))), 1), pin_fix=True))
                pinfo["pin_ids"].append(hid); pinfo["pins"] += 1
                added += 1
            arm[fn] = pc
            MS.to_tm(pc).export(os.path.join(A, "assembly", fn))
            pinfo["warnings"] = [w for w in pinfo["warnings"] if "CẦN KEO" not in w] + \
                [f"chốt bổ sung theo mảnh (pin_fix): {len(ch)} cột + lỗ lục giác trên khung"]
            pinfo["volume_cm3"] = round(pc.volume() / 1000, 2)
    # cột vào khung (khâu in và bao kiểm va chạm)
    for ln, items in new_posts.items():
        for sub in ("links", "envelopes"):
            path = os.path.join(F, sub, f"{ln}.stl")
            m = MS.to_man(trimesh.load(path, force="mesh"))
            m = m + m3.Manifold.batch_boolean([it[0] for it in items], m3.OpType.Add)
            if sub == "links":
                for post, t, d_ in items:
                    m = m - hex_hole(t + d_ * 1.0, t - d_ * 5.0, 3.1)
            MS.to_tm(m).export(path)
    json.dump(H, open(os.path.join(F, "hardpoints.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(rep, open(os.path.join(A, "shell_report.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    still = [f for f, p in pieces.items() if any("CẦN KEO" in w for w in p["warnings"])]
    print(f"đã thêm {added} chốt; còn cần keo: {still}")


if __name__ == "__main__":
    main()

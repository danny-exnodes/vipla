"""Dựng lại hai ngà Tusker khi khung thiếu lỗ ở mặt ngoài cẳng tay (lỗ bị loại vì vùng trụ đỡ bị quét).

Lấy 2 lỗ hướng ra ngoài (±X) trên khung cẳng tay theo cách của build_frame.hardpoints (cột tới gần mặt giáp), thêm cột
vào khung (links/, envelopes/), ghi lỗ vào hardpoints.json, rồi dựng ngà bằng make_shell.build_blade (khối đế 2 chốt rời
+ lưỡi cong), khoét theo vùng cấm đối xứng của khâu. Bên trái là gương bên phải.

    "$VIPLA_PY" docs/vipla/tools/armor-shell/blade_fix.py --frame docs/vipla/frames/VPII --armor docs/vipla/armors/Tusker/vpii"""
import argparse
import collections
import json
import os
import sys

import numpy as np
import trimesh
import manifold3d as m3

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "frame"))
import make_shell as MS  # noqa: E402
import build_frame as BF  # noqa: E402

MX = (1.0, 0.0, 0.0)
BEFORE = os.environ.get("VIPLA_BEFORE_BLADE", "")   # thư mục khung trước khi thêm cột ngà (để biết cột mới)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True)
    a = ap.parse_args()
    F, A = a.frame, a.armor
    style = json.load(open(os.path.join(A, "style.json"), encoding="utf-8"))
    st = style["links"]["blade"]
    H = json.load(open(os.path.join(F, "hardpoints.json"), encoding="utf-8"))
    link = "farm_R"
    env = MS.to_man(trimesh.load(os.path.join(F, "envelopes", f"{link}.stl")))
    seg = trimesh.load(os.path.join(F, "segments_ja", f"{link}.stl"))
    others = [MS.to_man(trimesh.load(os.path.join(F, "envelopes", f))) for f in os.listdir(os.path.join(F, "envelopes"))
              if not f.startswith(link)]
    hs, posts, exts = BF.hardpoints(link, env, seg, env, others)
    cand = [(h, p) for h, p in zip(hs, posts) if h["normal"][0] > 0.9]
    cand.sort(key=lambda t: t[0]["pos"][2])
    if len(cand) < 2:
        raise SystemExit(f"chỉ có {len(cand)} lỗ hướng ra ngoài trên cẳng tay")
    pick = [cand[0], cand[-1]] if np.linalg.norm(np.subtract(cand[0][0]["pos"], cand[-1][0]["pos"])) > 15 else cand[:2]
    newH = []
    for side, mir in (("R", False), ("L", True)):
        ln = f"farm_{side}"
        add = []
        for k, (h, post) in enumerate(pick):
            pos = np.array(h["pos"]) * ([-1, 1, 1] if mir else 1); n = np.array(h["normal"]) * ([-1, 1, 1] if mir else 1)
            hid = f"{ln}.blade.{k}"
            newH.append(dict(id=hid, link=ln, pos=np.round(pos, 2).tolist(), normal=n.tolist(), hole="D3.1x5", blade=True))
            if post is not None:
                add.append((post.mirror(MX) if mir else post, pos, n))
        for sub in ("links", "envelopes"):
            path = os.path.join(F, sub, f"{ln}.stl")
            m = MS.to_man(trimesh.load(path))
            m = m + m3.Manifold.batch_boolean([x[0] for x in add], m3.OpType.Add) if add else m
            if sub == "links":
                for _, pos, n in add:
                    m = m - BF.hex_hole(pos + n * 1.0, pos - n * 5.0, 3.1)
            MS.to_tm(m).export(path)
    H = [h for h in H if not h.get("blade")] + newH
    json.dump(H, open(os.path.join(F, "hardpoints.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # ngà
    env_m = {os.path.splitext(f)[0]: MS.to_man(trimesh.load(os.path.join(F, "envelopes", f)))
             for f in os.listdir(os.path.join(F, "envelopes"))}
    ko = {os.path.splitext(f)[0]: MS.to_man(trimesh.load(os.path.join(A, "keepout", f))) for f in os.listdir(os.path.join(A, "keepout"))}
    rep = json.load(open(os.path.join(A, "shell_report.json"), encoding="utf-8"))
    amap = json.load(open(os.path.join(A, "armor_map.json"), encoding="utf-8"))
    rep["parts"] = [p for p in rep["parts"] if p.get("name") != "Ngà"]
    for f in [f for f in amap if "Ng" in f]:
        amap.pop(f)
    usable = {h["id"] for h in newH}
    pins_out = collections.Counter()
    for side in ("R", "L"):
        ln = f"farm_{side}"; on = f"farm_{'L' if side == 'R' else 'R'}"
        keep = ko[ln] + MS.mirror_x(ko[on])
        # không đè lên giáp cẳng tay: khoét theo các mảnh giáp của khâu
        same = [MS.to_man(trimesh.load(os.path.join(A, "assembly", f))) for f, l in amap.items() if l == ln]
        if same:
            keep = keep + MS.grow(m3.Manifold.batch_boolean(same, m3.OpType.Add), 0.3)
        b = MS.build_blade(ln, st, H, env_m, keep, usable, pins_out)
        if b is None:
            print("không dựng được ngà", ln); continue
        fn = f"{ln}_{b['dir'].replace('+', 'p').replace('-', 'n').lower()}_Ngà.stl"
        tm = MS.to_tm(b["solid"]); tm.export(os.path.join(A, "assembly", fn))
        amap[fn] = ln
        rep["parts"].append(dict(file=fn, name="Ngà", link=ln, dir=b["dir"], color=b["color"], pins=len(b["pins"]),
                                 cross_removed_mm3=0.0, seam_pins=0, pin_ids=[p["id"] for p in b["pins"]], pins_lost=[],
                                 volume_cm3=round(tm.volume / 1000, 2), mass_g=round(tm.volume / 1000 * 1.15, 1),
                                 wall_mm_p1_p5_p50=MS.wall_rays(tm), thin_removed_mm3=b["thin_removed_mm3"],
                                 watertight=bool(b["solid"].status() == m3.Error.NoError), sha256="", failures=[],
                                 warnings=["dựng lại bằng blade_fix.py: 2 lỗ ngoài cẳng tay"]))
        print("ngà", ln, len(b["pins"]), "chốt", round(tm.volume / 1000, 2), "cm³")
    # khoét ngà theo vùng quét (mọi tư thế) của giáp các khâu khác (như bước khoét chéo của make_shell; ngà xếp cuối)
    import importlib.util
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(F, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    rig = kc.Rig()
    poses = BF.dense_poses(json.load(open(os.path.join(F, "poses.json"), encoding="utf-8")))
    Ts = [rig.world({})] + [rig.world(pq) for pq in poses.values()]
    allp = {f: (MS.to_man(trimesh.load(os.path.join(A, "assembly", f))), l) for f, l in amap.items()}
    for fn in [f for f in amap if "Ng" in f]:
        bl, ln = allp[fn]
        bb = np.array(bl.bounding_box()); lo, hi = bb[:3] - 2, bb[3:] + 2
        pieces = []
        for T in Ts:
            inv = np.linalg.inv(T[ln])
            for g, (m, lk) in allp.items():
                if lk == ln and g != fn and "Ng" not in g:
                    continue
                if g == fn:
                    continue
                mk = MS.xf(m, inv @ T[lk]); kb = np.array(mk.bounding_box())
                if (kb[:3] > hi).any() or (kb[3:] < lo).any():
                    continue
                pieces.append(mk)
        if pieces:
            sw = MS.swept_voxel(pieces, lo, hi)
            cut = bl - sw
            parts = sorted(cut.decompose(), key=lambda q: -q.volume())
            cut = parts[0] if parts else cut
            MS.to_tm(cut).export(os.path.join(A, "assembly", fn))
            allp[fn] = (cut, ln)
            for p in rep["parts"]:
                if p["file"] == fn:
                    p["cross_removed_mm3"] = round(bl.volume() - cut.volume(), 1)
                    p["volume_cm3"] = round(cut.volume() / 1000, 2)
            print("khoét ngà", fn, round(bl.volume() - cut.volume()), "mm³")
    # cột mới không đè giáp cẳng tay
    for side in ("R", "L"):
        ln = f"farm_{side}"
        new = MS.to_man(trimesh.load(os.path.join(F, "envelopes", f"{ln}.stl"))) - MS.to_man(
            trimesh.load(os.path.join(BEFORE, "envelopes", f"{ln}.stl")))
        if new.volume() < 1:
            continue
        g = MS.grow(new, 0.4)
        for f, l in amap.items():
            if l == ln and "Ng" not in f:
                m = MS.to_man(trimesh.load(os.path.join(A, "assembly", f)))
                MS.to_tm(m - g).export(os.path.join(A, "assembly", f))
    json.dump(rep, open(os.path.join(A, "shell_report.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(amap, open(os.path.join(A, "armor_map.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

"""Bước hoàn thiện sau pin_fix / blade_fix: gỡ va chạm còn lại và thành mỏng, ghi lại lý do từng lần cắt.

pin_fix và blade_fix thêm cột vào khung sau make_shell, nên có thể chạm giáp đã dựng (giáp cùng khâu ở tư thế đứng, giáp
khâu khác khi cử động). Bước này làm bằng mã điều trước đây làm tay (vòng 2026-12-21):
  1. Với từng cặp (bao khung K, mảnh giáp g) và (mảnh g, mảnh h khác khâu) chạm nhau ở tư thế nào đó của poses.json
     (+ tư thế xen giữa): mảnh bị cắt theo vùng quét (nới 0,3 mm) của vật kia, chỉ tại các tư thế có chạm.
     Giữa hai mảnh giáp: mảnh có thứ tự ưu tiên thấp hơn (style.json → priority) bị cắt.
  2. Mảnh có thành mỏng (p1 < 0,8 mm) được dựng lại bằng make_shell.remesh_open (bỏ mép mỏng) rồi cắt lại.
  3. Giữ lỗ chốt: vùng quanh trụ đỡ (Ø9, dọc trục chốt) không bị dựng lại.
Ghi: assembly/<mảnh>.stl, shell_report.json (finish_cut_mm3, finish_notes).

    "$VIPLA_PY" docs/vipla/tools/armor-shell/finish_pieces.py --frame docs/vipla/frames/VPII --armor docs/vipla/armors/Tusker/vpii"""
import argparse
import importlib.util
import itertools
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
from build_frame import dense_poses  # noqa: E402

TOL = 0.3           # như kin_check (mm³)
CLEAR = 0.3         # khe nới khi cắt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--style", default="")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--dense", action="store_true", help="thêm tư thế xen giữa (chậm gấp ~3 lần)")
    ap.add_argument("--drop-glue", action="store_true", help="bỏ hẳn mảnh còn 'CẦN KEO' sau pin_fix (Danny: không dùng keo)")
    a = ap.parse_args()
    F, A = a.frame, a.armor
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(F, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    rig = kc.Rig()
    poses = json.load(open(os.path.join(F, "poses.json"), encoding="utf-8"))
    allp = {"_nghi": {}, **poses, **(dense_poses(poses) if a.dense else {})}
    Ts = {pn: rig.world(ang) for pn, ang in allp.items()}
    style = json.load(open(a.style or os.path.join(A, "style.json"), encoding="utf-8"))
    prio = style.get("priority", list(style["links"]))
    def rank(l):
        b = l[:-2] if l.endswith(("_R", "_L")) else l
        return (prio.index(b) if b in prio else len(prio)) * 2 + (1 if l.endswith("_L") else 0)
    rep = json.load(open(os.path.join(A, "shell_report.json"), encoding="utf-8"))
    amap = json.load(open(os.path.join(A, "armor_map.json"), encoding="utf-8"))
    info = {p["file"]: p for p in rep["parts"]}
    env = {os.path.splitext(f)[0]: MS.to_man(trimesh.load(os.path.join(F, "envelopes", f), force="mesh"))
           for f in os.listdir(os.path.join(F, "envelopes"))}
    arm = {f: MS.to_man(trimesh.load(os.path.join(A, "assembly", f), force="mesh")) for f in amap}
    if a.drop_glue:                                                      # Danny 2026-12-20: không keo, toàn bộ dùng chốt
        for f in [f for f in amap if any("CẦN KEO" in w for w in info.get(f, {}).get("warnings", []))]:
            amap.pop(f); arm.pop(f, None)
            os.remove(os.path.join(A, "assembly", f))
            rep["summary"].setdefault("dropped", []).append(f)
            info[f]["warnings"].append("đã bỏ: không đặt được chốt (pin_fix), không dùng keo")
            print("bỏ mảnh không đặt được chốt:", f, flush=True)
        json.dump(amap, open(os.path.join(A, "armor_map.json"), "w", encoding="utf-8"), indent=1)
        sp = os.path.join(A, "runner_spec.json")
        if os.path.exists(sp):
            spec = json.load(open(sp, encoding="utf-8"))
            for r_ in spec.values():
                r_["parts"] = [q for q in r_["parts"] if os.path.basename(q[2]) in amap or not q[2].startswith("assembly/")]
            json.dump(spec, open(sp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    fixed_caps = {f for f in amap if info.get(f, {}).get("cap")}      # mảnh nửa góc: hình tròn xoay, không cắt
    zones, socks = {}, {}
    pgap = style.get("pins", {}).get("gap", 0.2); pdep = style.get("pins", {}).get("depth", 3.0)
    H = {h["id"]: h for h in json.load(open(os.path.join(F, "hardpoints.json"), encoding="utf-8"))}
    for f in amap:                                                       # vùng giữ quanh trụ đỡ chốt
        p = info.get(f, {})
        zs, ss = [], []
        for hid in p.get("pin_ids", []):
            if hid in H:
                q, n = np.array(H[hid]["pos"]), np.array(H[hid]["normal"])
                zs.append(MS.cyl(q - n * 0.5, q + n * 9.0, 4.5))
                ss.append(MS.hex_prism(q + n * (pgap - 0.2), q + n * (pgap + pdep), 3.1))
        zones[f] = m3.Manifold.batch_boolean(zs, m3.OpType.Add) if zs else m3.Manifold()
        socks[f] = m3.Manifold.batch_boolean(ss, m3.OpType.Add) if ss else m3.Manifold()
    def collisions(tag):
        """Một vòng gỡ va chạm; trả về số mảnh đã cắt."""
        cuts, notes = {}, {}
        for pn, T in Ts.items():
            Q = [("bao", k, m, k) for k, m in env.items()] + [("giap", f, m, amap[f]) for f, m in arm.items()]
            W = [(kind, n, MS.xf(m, T.get(l, np.eye(4))), l) for kind, n, m, l in Q]
            bb = [np.array(w[2].bounding_box()) for w in W]
            for i, k in itertools.combinations(range(len(W)), 2):
                ka, na, ma, la = W[i]; kb, nb, mb, lb = W[k]
                if ka == "bao" and kb == "bao":
                    continue
                if ka == "giap" and kb == "giap" and la == lb:
                    continue
                A_, B_ = bb[i], bb[k]
                if (A_[:3] > B_[3:]).any() or (B_[:3] > A_[3:]).any():
                    continue
                if (ma ^ mb).volume() <= TOL * 0.5:
                    continue
                if ka == "bao":
                    tgt, other, oname = nb, ma, na
                elif kb == "bao":
                    tgt, other, oname = na, mb, nb
                else:                                                 # hai mảnh khác khâu: mảnh ưu tiên thấp hơn bị cắt
                    tgt, other, oname = (na, mb, nb) if rank(la) > rank(lb) else (nb, ma, na)
                    if tgt in fixed_caps:
                        tgt, other, oname = (nb, ma, na) if tgt == na else (na, mb, nb)
                if tgt in fixed_caps:
                    continue
                Tl = T.get(amap[tgt], np.eye(4))
                cuts.setdefault(tgt, []).append(MS.xf(other, np.linalg.inv(Tl)))
                notes.setdefault(tgt, set()).add(oname)
        for f, ms in cuts.items():
            sw = MS.grow(m3.Manifold.batch_boolean(ms, m3.OpType.Add), CLEAR)
            before = arm[f].volume()
            arm[f] = arm[f] - sw
            info[f]["finish_cut_mm3"] = round(info[f].get("finish_cut_mm3", 0.0) + before - arm[f].volume(), 1)
            info[f]["finish_notes"] = sorted(set(info[f].get("finish_notes", [])) | notes[f])
            print(f"{tag}: {f:28s} cắt {before - arm[f].volume():8.1f} mm³ ({len(ms)} lần chạm)", flush=True)
        return len(cuts)

    def thin(tag, t):
        """Dựng lại mảnh có thành mỏng (p1 < 0,8 mm); trả về số mảnh đã dựng lại."""
        n = 0
        for f, m in list(arm.items()):
            if f in fixed_caps:
                continue
            w = MS.wall_rays(MS.to_tm(m))
            if not w or w[0] >= 0.8:
                continue
            clean, th = MS.remesh_open(m, t=t, pitch=0.1)
            z = zones[f]
            if not z.is_empty():
                kept = (clean - z) + (m ^ z)                               # giữ nguyên quanh trụ đỡ chốt
                wk = MS.wall_rays(MS.to_tm(kept))
                if wk and wk[0] >= 0.8:
                    clean = kept
                else:                                                      # chỗ mỏng nằm ngay ở trụ đỡ: dựng lại cả trụ,
                    clean = clean - socks[f]                               # rồi khoét lại hốc lục giác cho chốt
            w2 = MS.wall_rays(MS.to_tm(clean))
            print(f"{tag}: thành mỏng {f}: p1 {w[0]} → {w2[0] if w2 else None} (bỏ {th:.0f} mm³, t {t})", flush=True)
            if w2 and w2[0] > w[0]:
                arm[f] = clean; n += 1
                info[f]["thin_removed_mm3"] = round(info[f].get("thin_removed_mm3", 0.0) + th, 1)
        return n

    for rnd in range(a.rounds + 1):                                     # va chạm → thành mỏng → va chạm ... tới khi sạch
        nc = collisions(f"vòng {rnd + 1}")
        nt = thin(f"vòng {rnd + 1}", 1.0 + 0.3 * rnd)
        if nc == 0 and nt == 0:
            still = [f for f, m in arm.items() if f not in fixed_caps and (MS.wall_rays(MS.to_tm(m)) or [9])[0] < 0.8]
            print(f"vòng {rnd + 1}: hết va chạm" + (f"; còn thành mỏng: {still}" if still else "; sạch"), flush=True)
            break
    else:
        collisions("vòng cuối")
    for f, m in arm.items():
        if f in fixed_caps:
            continue
        comps = sorted(m.decompose(), key=lambda q: -q.volume())
        tm = MS.to_tm(m)
        MS.to_tm(m).export(os.path.join(A, "assembly", f))
        info[f]["volume_cm3"] = round(m.volume() / 1000, 2)
        info[f]["mass_g"] = round(m.volume() / 1000 * style.get("density", 1.15), 1)
        info[f]["wall_mm_p1_p5_p50"] = MS.wall_rays(tm)
        info[f]["watertight"] = bool(m.status() == m3.Error.NoError)
        if len(comps) > 1:
            info[f]["warnings"] = [w for w in info[f]["warnings"] if "khối rời" not in w] + [f"{len(comps)} khối rời"]
    json.dump(rep, open(os.path.join(A, "shell_report.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

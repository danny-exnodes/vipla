"""Kiểm từng điểm bắt giáp của khung: một đế giáp nhỏ đặt trên lỗ có bị khâu khác quét trúng ở tư thế nào không.

    python hardpoint_audit.py --frame <frames/VPI> [--pad 8] [--rise 3] [--out audit.json]

Đế thử: trụ Ø`pad` mm, từ mặt khung nhô ra `rise` mm (độ dày tối thiểu của một vỏ giáp bắt vào lỗ đó).
Lỗ "bị quét" là lỗ mà đế thử giao với bao của một khâu khác (không phải khâu mang lỗ) ở ít nhất một tư thế trong
poses.json. Giáp không nên dùng các lỗ này: vị trí lỗ là của khung, chỉ bên sinh khung sửa được."""
import argparse, json, os, sys
import numpy as np
import trimesh
import manifold3d as m3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def load_rig(frame):
    sys.path.insert(0, frame)
    import importlib.util
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(frame, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    return kc.Rig(), kc.xf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--pad", type=float, default=8.0)
    ap.add_argument("--rise", type=float, default=3.0); ap.add_argument("--out", default="")
    a = ap.parse_args()
    rig, xf = load_rig(os.path.abspath(a.frame))
    H = json.load(open(f"{a.frame}/hardpoints.json", encoding="utf-8"))
    poses = json.load(open(f"{a.frame}/poses.json", encoding="utf-8"))
    env = {os.path.splitext(f)[0]: to_man(trimesh.load(f"{a.frame}/envelopes/{f}", force="mesh"))
           for f in os.listdir(f"{a.frame}/envelopes")}
    pads = []
    for h in H:
        p, n = np.array(h["pos"], float), np.array(h["normal"], float)
        pads.append(to_man(trimesh.creation.cylinder(radius=a.pad / 2, segment=[p + n * 0.3, p + n * a.rise], sections=24)))
    worst = {}
    for pn, ang in poses.items():
        T = rig.world(ang)
        W = {g: xf(m, T[g]) for g, m in env.items()}
        Wb = {g: np.array(m.bounding_box()) for g, m in W.items()}
        for i, h in enumerate(H):
            pm = xf(pads[i], T[h["link"]]); pb = np.array(pm.bounding_box())
            for g, m in W.items():
                if g == h["link"]:
                    continue
                B = Wb[g]
                if (pb[:3] > B[3:]).any() or (B[:3] > pb[3:]).any():
                    continue
                v = (pm ^ m).volume()
                if v > 0.05 and v > worst.get(h["id"], (0,))[0]:
                    worst[h["id"]] = (round(v, 2), g, pn)
    res = [dict(id=h["id"], link=h["link"], hole=h["hole"], swept=h["id"] in worst,
                **({"by": worst[h["id"]][1], "mm3": worst[h["id"]][0], "pose": worst[h["id"]][2]} if h["id"] in worst else {}))
           for h in H]
    bad = [r for r in res if r["swept"]]
    print(f"{len(H)} lỗ, {len(bad)} lỗ bị khâu khác quét trúng (đế Ø{a.pad:g}, nhô {a.rise:g} mm):")
    for r in bad:
        print(f"   {r['id']:18s} {r['hole']:16s} bị {r['by']} quét {r['mm3']} mm³ ở {r['pose']}")
    if a.out:
        json.dump(dict(pad_mm=a.pad, rise_mm=a.rise, holes=res), open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

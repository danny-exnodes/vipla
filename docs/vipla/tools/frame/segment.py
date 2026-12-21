"""Bước 4a của khung VPII: chia khối concept thành các đoạn theo khâu (dùng chung cho khung và giáp).

Mỗi điểm trong không gian thuộc khâu có "xương" gần nhất, khoảng cách chia cho bán kính chi của khâu đó (chi to thì
vùng rộng hơn). Thân giữa là một xương đứng rồi cắt ngang theo các khớp eo, gập ngực, cổ: mặt cắt ngang đi qua khớp
xoay quanh trục đứng (eo, cổ yaw) thì quay trong chính nó, không va chạm. Mỗi khâu chỉ giữ khối liền lớn nhất;
mẩu rời được nhập vào khâu chạm nhiều nhất.

Kết quả (frames/VPII): segments/<khâu>.stl (phần concept của khâu, mặt ngoài đúng mặt concept), segments.json,
labels.npz (lưới nhãn 1 mm), segments_preview.stl (tô màu để xem).
Lệnh:  "$VIPLA_PY" docs/vipla/tools/frame/segment.py --vp docs/vipla/frames/VPII"""
import argparse
import json
import pathlib

import numpy as np
import trimesh
import manifold3d as m3
from scipy import ndimage
from skimage import measure

PITCH = 1.0
PAD = 6


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                               tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    me = man.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def bones(J, sk, concept_pts):
    """Xương của mỗi khâu: (khâu, a, b, bán kính chi). Bên trái là gương bên phải."""
    P = {j["name"]: np.array(j["pivot"], float) for j in J}
    S = {k: np.array(v, float) for k, v in sk["joints"].items()}
    out = []
    # bàn chân: gót → mũi, đo trên concept (phần dưới z 35, phía phải)
    low = concept_pts[(concept_pts[:, 2] < 35) & (concept_pts[:, 0] > 15)]
    toe = low[np.argmax(low[:, 1])]; heel = low[np.argmin(low[:, 1])]
    toe = np.array([low[:, 0].mean(), toe[1] - 8, 14.0]); heel = np.array([low[:, 0].mean(), heel[1] + 8, 14.0])
    R = [("thigh", P["hip_pitch_R"], P["knee_R"], 30),
         ("shin", P["knee_R"], P["ankle_pitch_R"], 26),
         ("foot", heel, toe, 20),
         ("shyoke", P["sh_pitch_R"], P["sh_roll_R"], 26),
         ("uarm", P["sh_roll_R"], P["ua_yaw_R"], 24),
         ("uarm2", P["ua_yaw_R"], P["elbow_R"], 24),
         ("farm", P["elbow_R"], P["wrist_R"], 21),
         ("hand", P["wrist_R"], S["hand_tip_R"], 17)]
    for n, a, b, r in R:
        out.append((n + "_R", a, b, r))
        out.append((n + "_L", a * [-1, 1, 1], b * [-1, 1, 1], r))
    y0 = S["waist"][1]
    out.append(("torso", np.array([0, y0, S["hip_R"][2] - 10]), np.array([0, S["neck"][1], S["head_top"][2]]), 48))
    return out, dict(toe=toe.tolist(), heel=heel.tolist())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vp", required=True)
    a = ap.parse_args()
    vp = pathlib.Path(a.vp)
    J = json.loads((vp / "joints.json").read_text(encoding="utf-8"))["joints"]
    sk = json.loads((vp / "skeleton.json").read_text(encoding="utf-8"))
    concept = trimesh.load(vp / "concept.stl")
    vg = concept.voxelized(PITCH).fill()
    inside = np.pad(vg.matrix, PAD)
    origin = vg.transform[:3, 3] - PAD * PITCH
    shape = inside.shape
    idx = np.indices(shape).reshape(3, -1).T
    P = origin + idx * PITCH
    bl, feet = bones(J, sk, P[inside.reshape(-1)])
    names = [b[0] for b in bl]
    best = np.full(len(P), np.inf, np.float32); lab = np.zeros(len(P), np.int16)
    for k, (n, a0, b0, r) in enumerate(bl):
        d = (seg_dist(P, a0, b0) / r).astype(np.float32)
        m = d < best
        best[m] = d[m]; lab[m] = k
    # thân giữa: cắt ngang theo khớp
    Pv = {j["name"]: np.array(j["pivot"], float) for j in J}
    z_waist = sk["joints"]["waist"][2]
    z_crunch = Pv["crunch"][2]
    z_neck = sk["landmarks"]["neck"]
    z_head = Pv["neck_pitch"][2]
    torso_k = names.index("torso")
    cuts = [("pelvis", -1e9, z_waist), ("abdomen", z_waist, z_crunch), ("chest", z_crunch, z_neck),
            ("neck", z_neck, z_head), ("head", z_head, 1e9)]
    final_names = [n for n in names if n != "torso"] + [c[0] for c in cuts]
    L = np.zeros(len(P), np.int16)
    for k, n in enumerate(names):
        if n != "torso":
            L[lab == k] = final_names.index(n)
    t = lab == torso_k
    for n, z0, z1 in cuts:
        L[t & (P[:, 2] >= z0) & (P[:, 2] < z1)] = final_names.index(n)
    L = L.reshape(shape)

    # dọn: mỗi khâu giữ khối liền lớn nhất trong concept; mẩu rời nhập vào khâu chạm nhiều nhất
    for it in range(3):
        moved = 0
        for k in range(len(final_names)):
            m = (L == k) & inside
            cc, n = ndimage.label(m)
            if n <= 1:
                continue
            sizes = ndimage.sum(m, cc, range(1, n + 1))
            keep = int(np.argmax(sizes)) + 1
            for c in range(1, n + 1):
                if c == keep:
                    continue
                piece = cc == c
                ring = ndimage.binary_dilation(piece) & ~piece & inside
                nb = L[ring]
                nb = nb[nb != k]
                if len(nb):
                    L[piece] = np.bincount(nb).argmax(); moved += 1
        if not moved:
            break

    seg_dir = vp / "segments"
    seg_dir.mkdir(exist_ok=True)
    cm = to_man(concept)
    used = m3.Manifold()
    info, prev = {}, []
    cols = {}
    order = ["head", "neck", "chest", "abdomen", "pelvis"] + [n for n in final_names if n[-2:] in ("_R", "_L")]
    for n in order:
        k = final_names.index(n)
        mask = np.pad(L == k, 1)
        if not (mask[1:-1, 1:-1, 1:-1] & inside).any():
            continue
        v, f, _, _ = measure.marching_cubes(mask.astype(np.float32), 0.5)
        v = (v - 1) * PITCH + origin
        cut = trimesh.Trimesh(v, f[:, ::-1], process=True)
        trimesh.smoothing.filter_taubin(cut, lamb=0.5, nu=-0.53, iterations=25)
        cut_m = to_man(cut)
        if cut_m.status() != m3.Error.NoError:
            cut_m = to_man(trimesh.Trimesh(v, f[:, ::-1], process=True))
        segm = (cm ^ cut_m) - used
        used = used + segm
        parts = sorted(segm.decompose(), key=lambda q: -q.volume())
        segm = parts[0] if parts else segm
        lost = sum(q.volume() for q in parts[1:])
        tm = to_tm(segm)
        tm.export(seg_dir / f"{n}.stl")
        info[n] = dict(volume_cm3=round(segm.volume() / 1000, 1), bodies_dropped_mm3=round(lost, 1),
                       bounds=np.round(tm.bounds, 1).tolist())
        rng = np.random.default_rng(k)
        c = (rng.uniform(60, 230, 3)).astype(np.uint8)
        tm.visual.face_colors = np.r_[c, 255]
        prev.append(tm)
        print(f"{n:10s} {info[n]['volume_cm3']:7.1f} cm³  bỏ {lost:.0f} mm³", flush=True)
    trimesh.util.concatenate(prev).export(vp / "segments_preview.ply")
    total = sum(v["volume_cm3"] for v in info.values())
    out = dict(pitch_mm=PITCH, cuts_z=dict(waist=z_waist, crunch=z_crunch, neck=z_neck, head=z_head), feet=feet,
               concept_volume_cm3=round(concept.volume / 1000, 1), segments_volume_cm3=round(total, 1), links=info)
    (vp / "segments.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    np.savez_compressed(vp / "labels.npz", labels=L, origin=origin, names=np.array(final_names), pitch=PITCH)
    print("concept", out["concept_volume_cm3"], "cm³; các đoạn", out["segments_volume_cm3"], "cm³")


if __name__ == "__main__":
    main()

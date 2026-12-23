"""H1 + H2 (docs/R&D/04 §3.4): số liệu cho lớp trượt tịnh tiến, chỉ tính toán, không sửa hình học.

    "$VIPLA_PY" docs/vipla/tools/frame/slide_layer_calc.py --vp docs/vipla/frames/VPII

H1  Độ sâu: với mỗi khâu, lấy mẫu đều mặt concept của đoạn khâu (segments/), đo khoảng cách có dấu tới bao khâu
    (envelopes/: khung + khe). Dương = mặt concept nằm ngoài bao (có chỗ cho các lớp giáp). Báo p5, p50 và tỉ lệ diện tích
    đủ sâu cho từng kiểu xếp lớp: 1 lớp vỏ 1,4 + khe 0,3 = 1,7; lớp trượt + module 2,45 (04 §3.4 mục 3);
    hai vỏ lồng 3,4; ba lớp có trụ chốt 3,9 (council seat-2). Theo cả khâu và theo vùng gần khớp (≤ 40 mm).
H2  Hành trình: lớp trượt nằm trên khâu M, gần khớp với khâu O. Ở mỗi tư thế kiểm, tìm độ dịch s nhỏ nhất dọc trục khâu
    M (ra xa khớp) để mặt concept của M trong vùng gần khớp không còn điểm nào lọt vào khối concept của O (đã co 1 mm để
    bỏ mặt tiếp giáp lúc đứng). Báo s lớn nhất, tư thế gây ra, và góc khớp bắt đầu cần dịch (va chạm mép).
Chỉ dùng điểm trên mặt ngoài concept (bỏ mặt cắt phẳng giữa hai đoạn khâu, vốn luôn chạm khâu bên cạnh).
Kết quả: frames/VPII/slide_layer_calc.json + slide_layer_calc.md."""
import argparse, importlib.util, json, pathlib
import numpy as np
import trimesh
import scipy.ndimage as nd

STACKS = [("vỏ 1 lớp 1,7", 1.7), ("trượt + module 2,45", 2.45), ("hai vỏ lồng 3,4", 3.4), ("ba lớp + trụ chốt 3,9", 3.9)]
# (tên, khâu mang lớp trượt M, khâu va O, khớp chính, khớp-đầu-kia của M (hướng lùi), vùng gần khớp mm)
PAIRS = [("Bắp đùi / sau gối: đùi lùi về hông", "thigh_R", "shin_R", "knee_R", "hip_pitch_R", 40),
         ("Gối: ống chân lùi xuống cổ chân", "shin_R", "thigh_R", "knee_R", "ankle_pitch_R", 40),
         ("Hông: đầu trên đùi lùi về gối", "thigh_R", "pelvis", "hip_pitch_R", "knee_R", 40),
         ("Bắp tay: bắp tay dưới lùi về vai", "uarm2_R", "farm_R", "elbow_R", "ua_yaw_R", 30),
         ("Bắp tay trên: lùi xuống khuỷu (tránh vai)", "uarm_R", "shyoke_R", "sh_roll_R", "ua_yaw_R", 30)]
REGIONS = {"knee": ["knee_R"], "hip": ["hip_pitch_R", "hip_roll_R"], "uarm": ["elbow_R", "ua_yaw_R", "sh_roll_R"],
           "thigh": ["hip_pitch_R", "knee_R"]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--vp", required=True); ap.add_argument("--n", type=int, default=6000)
    a = ap.parse_args(); vp = pathlib.Path(a.vp)
    spec = importlib.util.spec_from_file_location("kc", vp / "kin_check.py"); kc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kc); rig = kc.Rig()
    J = {j["name"]: j for j in json.loads((vp / "joints.json").read_text(encoding="utf-8"))["joints"]}
    poses = json.loads((vp / "poses.json").read_text(encoding="utf-8"))
    seg = {p.stem: trimesh.load(p) for p in (vp / "segments").glob("*.stl")}
    concept = trimesh.load(vp / "concept.stl")
    def outer(P):                                                        # bỏ mặt cắt giữa hai đoạn: chỉ giữ mặt ngoài concept
        return P[np.abs(trimesh.proximity.signed_distance(concept, P)) < 0.4]
    env = {p.stem: trimesh.load(p) for p in (vp / "envelopes").glob("*.stl")}
    out = dict(h1={}, h2=[])
    # ---------------- H1
    rng = np.random.default_rng(0)
    for L in sorted(seg):
        if L.endswith("_L") or L not in env:
            continue
        P, _ = trimesh.sample.sample_surface_even(seg[L], a.n, seed=0)
        P = outer(P)
        d = -trimesh.proximity.signed_distance(env[L], P)                # dương: ngoài bao
        piv = [np.array(J[j]["pivot"]) for j in J if (J[j]["parent"] == L or J[j]["child"] == L) and not J[j].get("follow")]
        near = np.min([np.linalg.norm(P - c, axis=1) for c in piv], axis=0) <= 40 if piv else np.zeros(len(P), bool)
        def stats(x):
            if len(x) == 0:
                return None
            return dict(n=int(len(x)), p5=round(float(np.percentile(x, 5)), 2), p50=round(float(np.percentile(x, 50)), 2),
                        **{f"≥{t}": round(float((x >= t).mean() * 100), 1) for _, t in STACKS})
        out["h1"][L] = dict(all=stats(d), near_joints=stats(d[near]))
        print("H1", L, out["h1"][L]["all"], flush=True)
    # ---------------- H2
    Ts = {pn: rig.world(ang) for pn, ang in poses.items()}
    for name, M, O, jn, far_j, rad in PAIRS:
        j = J[jn]; c = np.array(j["pivot"], float); u = np.array(J[far_j]["pivot"], float) - c; u /= np.linalg.norm(u)
        P, _ = trimesh.sample.sample_surface_even(seg[M], a.n * 2, seed=1)
        P = outer(P[np.linalg.norm(P - c, axis=1) <= rad])
        vo = seg[O].voxelized(1.0).fill(); G = nd.binary_erosion(vo.matrix)        # co 1 mm: bỏ mặt tiếp giáp
        inv = np.linalg.inv(vo.transform)
        def inside(Q):
            idx = np.round(Q @ inv[:3, :3].T + inv[:3, 3]).astype(int)
            ok = (idx >= 0).all(1) & (idx < G.shape).all(1)
            h = np.zeros(len(Q), bool); h[ok] = G[tuple(idx[ok].T)]
            return h
        rows = []
        for pn, T in Ts.items():
            A = np.linalg.inv(T[O]) @ T[M]                                   # điểm của M (hệ nghỉ) → hệ nghỉ của O
            def hit(s):
                Q = P + s * u
                return inside(Q @ A[:3, :3].T + A[:3, 3])
            s = 0.0
            while s <= 40 and hit(s).any():
                s += 0.5
            rows.append((pn, s, poses[pn].get(jn, 0.0), int(hit(0.0).sum())))
        rest = next(r for r in rows if r[0] == "dung_yen")
        need = [r for r in rows if r[1] > 0]
        worst = max(rows, key=lambda r: r[1])
        ang_need = sorted(abs(r[2]) for r in need if r[2] != 0)
        res = dict(name=name, moving=M, obstacle=O, joint=jn, edge_region_mm=rad, edge_points=int(len(P)),
                   rest_travel_mm=rest[1], max_travel_mm=worst[1], worst_pose=worst[0], worst_joint_deg=round(worst[2], 1),
                   poses_needing_travel=len(need), poses_total=len(rows),
                   first_contact_joint_deg=round(ang_need[0], 1) if ang_need else None,
                   over_40mm=[r[0] for r in rows if r[1] > 40],
                   travel_by_pose={r[0]: r[1] for r in rows if r[1] > 0})
        out["h2"].append(res)
        print("H2", name, "rest", rest[1], "max", worst[1], worst[0], worst[2], "n", len(need), flush=True)
    (vp / "slide_layer_calc.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    # ---------------- bảng tóm tắt
    md = ["# Lớp trượt: độ sâu (H1) và hành trình (H2) — VPII", "",
          "Sinh bởi `tools/frame/slide_layer_calc.py`. Chỉ tính toán trên concept và bao khung; chưa có lớp trượt nào được dựng.", "",
          "## H1. Độ sâu từ mặt concept tới bao khung (mm; % diện tích đủ sâu cho kiểu xếp lớp)", "",
          "| Khâu | p5 | p50 | " + " | ".join(n for n, _ in STACKS) + " | Gần khớp p50 | Gần khớp ≥2,45 |",
          "|---|---|---|" + "---|" * len(STACKS) + "---|---|"]
    for L, v in out["h1"].items():
        s, n = v["all"], v["near_joints"]
        md.append(f"| {L} | {s['p5']} | {s['p50']} | " + " | ".join(f"{s[f'≥{t}']} %" for _, t in STACKS)
                  + f" | {n['p50'] if n else '–'} | {str(n['≥2.45']) + ' %' if n else '–'} |")
    md += ["", "## H2. Hành trình lớp trượt cần (dịch dọc khâu, ra xa khớp)", "",
           "| Cặp | Hành trình lớn nhất | Tư thế | Góc khớp chính | Số tư thế cần dịch | Góc bắt đầu cần dịch | Tư thế > 40 mm |",
           "|---|---|---|---|---|---|---|"]
    for r in out["h2"]:
        md.append(f"| {r['name']} | {r['max_travel_mm']} mm | {r['worst_pose']} | {r['worst_joint_deg']}° | "
                  f"{r['poses_needing_travel']}/{r['poses_total']} | {r['first_contact_joint_deg']}° | {len(r['over_40mm'])} |")
    (vp / "slide_layer_calc.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

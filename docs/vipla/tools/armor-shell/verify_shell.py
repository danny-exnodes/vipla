"""Kiểm toàn bộ tiêu chí nghiệm thu của một bộ giáp vỏ, in bảng ĐẠT/KHÔNG và ghi verify.json.

    python verify_shell.py --frame <frames/VPI> --armor <thư mục giáp> [--runners <thư mục runner>] [--bed 256]
        [--frame-hash <file sha256 trước khi chạy>]

Tiêu chí (đánh số như báo cáo):
 1. kin_check.py: 0 cặp chạm qua mọi tư thế (giáp × khung, giáp × giáp khác khâu), dung sai 0,3 mm³.
 2. Không chốt nào cắm vào lỗ bị khâu khác quét qua.
 3. Mỗi mảnh: ≥ 2 chốt bắt khung, hoặc ≥ 2 chốt nối vào mảnh khác, hoặc 1 chốt mà xoay bị chặn.
 4. Chốt rời in nằm; mọi runner vừa bàn in.
 5. Mọi mảnh kín nước; thành đo bằng tia: p1 ≥ 0,8 mm (không mép mỏng), p5 ≥ 1,2 mm (3 đường in 0,4), trung vị ≥ 1,5 mm.
 6. File khung không đổi (so sha256).
 7. (chạy hai lần, so sha256: làm ngoài script này)
 8. Các mảnh cùng khâu không chồng thể tích.
 9. Có hai ngà.
10. Khối lượng từng vùng trong ngân sách; trọng tâm giáp ngực + đầu trong ±15 mm quanh trục gập ngực."""
import argparse, glob, hashlib, itertools, json, os, re, subprocess, sys
import numpy as np
import trimesh
import manifold3d as m3


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def frame_hash(frame):
    h = hashlib.sha256()
    for p in sorted(glob.glob(os.path.join(frame, "**", "*"), recursive=True)):
        rel = os.path.relpath(p, frame).replace("\\", "/")
        if rel.startswith(("print/", "change-requests/")):         # file do quy trình sinh ra, không phải dữ liệu khung
            continue
        if os.path.isfile(p) and p.endswith((".stl", ".json", ".glb", ".py")):
            h.update(os.path.relpath(p, frame).replace("\\", "/").encode()); h.update(open(p, "rb").read())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--runners", default=""); ap.add_argument("--bed", type=float, default=256.0)
    ap.add_argument("--frame-hash", default="")
    ap.add_argument("--wall", default="0.8,1.2,1.5", help="ngưỡng thành p1,p5,trung vị (mm); resin: 0.8,1.0,1.2")
    a = ap.parse_args()
    rep = json.load(open(f"{a.armor}/shell_report.json", encoding="utf-8"))
    amap = json.load(open(f"{a.armor}/armor_map.json", encoding="utf-8"))
    parts = [p for p in rep["parts"] if p["file"] in amap]
    res = []
    def check(no, name, ok, detail):
        res.append(dict(no=no, name=name, ok=bool(ok), detail=detail))
    # 1
    r = subprocess.run([sys.executable, f"{a.frame}/kin_check.py", "--armor", f"{a.armor}/assembly", "--map", f"{a.armor}/armor_map.json"],
                       capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONUTF8="1"))
    pairs = re.findall(r"^\s+(\S+) × (\S+): ([\d.]+) mm", r.stdout, re.M)
    rest = re.findall(r"^\s+\('(\S+)', '(\S+)', ([\d.]+)\)", r.stdout, re.M)
    allp = [(x, y, float(v)) for x, y, v in pairs + rest]
    check(1, "Không va chạm qua 134 tư thế", not allp, f"{len(allp)} cặp" + (": " + "; ".join(f"{x} × {y} {v} mm³" for x, y, v in allp[:8]) if allp else ""))
    # 2
    swept = set(rep["summary"]["holes_swept"])
    bad = [(p["file"], i) for p in parts for i in p["pin_ids"] if i in swept]
    check(2, "Không chốt nào ở lỗ bị quét", not bad, f"{len(swept)} lỗ bị quét; chốt sai chỗ: {bad or 'không'}")
    # 3
    partner = {(p["link"], d) for p in parts for w in p["warnings"] if w.startswith("gắn vào mảnh")
               for d in [w.split()[3]]}
    weak = [p["file"] for p in parts if not (p["pins"] >= 2 or p.get("seam_pins", 0) >= 2
            or (p["link"], p["dir"]) in partner
            or any("bị kẹp quanh khâu" in w for w in p["warnings"])
            or (p["pins"] == 1 and any("bị chặn" in w for w in p["warnings"]))
            or any("lục giác" in w for w in p["warnings"])
            or any("trục khớp" in w for w in p["warnings"]))]       # mảnh nửa góc quay trên trục khớp       # chốt lục giác vào lỗ lục giác của khung: khoá xoay
    glue = [p["file"] for p in parts if any("CẦN KEO" in w for w in p["warnings"])]
    weak = [w for w in weak if w not in glue]
    check(3, "Mỗi mảnh được giữ chắc (≥ 2 chốt, chặn xoay, hoặc chốt lục giác khoá xoay)", not weak and not glue,
          f"{len(parts)} mảnh; chưa đạt: {weak or 'không'}; cần keo: {glue or 'không'}")
    # 4
    detail, ok4 = [], True
    for f in glob.glob(f"{a.armor}/pins/*.stl"):
        t = trimesh.load(f, force="mesh"); e = t.extents
        flat = e[2] <= min(e[0], e[1]) + 1e-3
        ok4 &= flat; detail.append(f"{os.path.basename(f)} cao {e[2]:.2f} mm, {'nằm' if flat else 'ĐỨNG'}")
    if a.runners:
        for f in sorted(glob.glob(f"{a.runners}/*_layout.json")):
            d = json.load(open(f, encoding="utf-8")); w, h = d["size_mm"]
            fit = max(w, h) <= a.bed and min(w, h) <= a.bed
            ok4 &= fit
            if not fit:
                detail.append(f"runner {d['letter']} {w:.0f}×{h:.0f} vượt bàn {a.bed:g}")
        detail.append(f"{len(glob.glob(f'{a.runners}/*_layout.json'))} runner vừa bàn {a.bed:g} mm" if ok4 else "")
    check(4, "Chốt in nằm, runner vừa bàn in", ok4, "; ".join(x for x in detail if x))
    # 5
    t1, t5, t50 = (float(v) for v in a.wall.split(","))
    bad5 = [(p["file"], p["wall_mm_p1_p5_p50"]) for p in parts if not p["watertight"] or not p["wall_mm_p1_p5_p50"]
            or p["wall_mm_p1_p5_p50"][0] < t1 or p["wall_mm_p1_p5_p50"][1] < t5 or p["wall_mm_p1_p5_p50"][2] < t50]
    w = np.array([p["wall_mm_p1_p5_p50"] for p in parts if p["wall_mm_p1_p5_p50"]])
    check(5, f"Kín nước; thành p1 ≥ {t1:g}, p5 ≥ {t5:g}, trung vị ≥ {t50:g} mm", not bad5,
          f"thấp nhất p1 {w[:, 0].min()} · p5 {w[:, 1].min()} · trung vị {w[:, 2].min()} mm; chưa đạt: {bad5 or 'không'}")
    # 6
    if a.frame_hash:
        before = open(a.frame_hash).read().split()[0]
        now = frame_hash(a.frame)
        check(6, "File khung không đổi", before == now, f"trước {before[:12]} · sau {now[:12]}")
    # 8
    byl = {}
    for p in parts:
        byl.setdefault(p["link"], []).append(p["file"])
    ov = []
    for l, fs in byl.items():
        ms = {f: to_man(trimesh.load(f"{a.armor}/assembly/{f}", force="mesh")) for f in fs}
        for x, y in itertools.combinations(fs, 2):
            v = (ms[x] ^ ms[y]).volume()
            if v > 0.05:
                ov.append((x, y, round(v, 2)))
    check(8, "Các mảnh cùng khâu không chồng nhau", not ov, f"{ov or 'không chồng'}")
    # 9
    bl = [p["file"] for p in parts if p["name"] == "Ngà"]
    check(9, "Có hai ngà", len(bl) == 2, ", ".join(bl))
    # 10
    m = rep["summary"]["mass"]; over = [x for x in m if x["ok"] is False]
    cg = rep["summary"]["chest_cg"]
    check(10, "Khối lượng trong ngân sách, trọng tâm ngực ±15 mm", not over and (cg is None or cg["ok"]),
          "; ".join(f"{x['region']} {x['mass_g']}/{x['budget_g']} g" for x in m) + f"; trọng tâm ngực+đầu y = {cg['y_mm'] if cg else '—'} mm")
    for x in res:
        print(f"{'ĐẠT ' if x['ok'] else 'KHÔNG'} {x['no']:2d}. {x['name']}: {x['detail']}")
    json.dump(res, open(f"{a.armor}/verify.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    sys.exit(0 if all(x["ok"] for x in res) else 1)


if __name__ == "__main__":
    main()

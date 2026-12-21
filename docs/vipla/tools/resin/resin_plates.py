"""Xếp bàn in resin (MSLA) cho một bộ giáp và cắt lớp có giá đỡ tự động bằng PrusaSlicer (chế độ SLA, dòng lệnh).

    python resin_plates.py --armor <thư mục giáp> --printer <printer.ini> --out <thư mục bàn in>
        [--tilt 30] [--slicer <prusa-slicer-console.exe>] [--no-slice]

Cho mỗi mảnh trong armor_map.json (và chốt rời trong pins/):
  1. Hướng in: mặt ngoài (mặt nhìn thấy, bóng) quay lên, mặt trong (lõm, phía khung) quay xuống, rồi nghiêng `tilt` độ.
     Giá đỡ vì vậy mọc ở mặt trong, mặt ngoài không có vết chân đỡ; nghiêng giảm diện tích bóc lớp và tránh hút chân không.
  2. Xếp lên bàn theo hộp bao (cách nhau `gap` mm cho rừng giá đỡ), sang bàn mới khi đầy. Kiểm chiều cao in.
  3. Ghép mỗi bàn thành một STL, cắt lớp bằng PrusaSlicer với giá đỡ dạng cây và đế; đọc lượng resin.
  4. Ước thời gian in cho máy MSLA nâng hạ thường: số lớp × (phơi sáng + nâng hạ) + lớp đáy.
Ra: plate_NN.stl, plate_NN.sl1, plate_NN.png (sơ đồ bàn có số chi tiết) và plates.json."""
import argparse, configparser, io, json, math, os, subprocess, zipfile
import numpy as np
import trimesh

DIRS = {"+X": [1, 0, 0], "-X": [-1, 0, 0], "+Y": [0, 1, 0], "-Y": [0, -1, 0], "+Z": [0, 0, 1], "-Z": [0, 0, -1]}


def read_ini(path):
    d = {}
    for line in open(path, encoding="utf-8"):
        if "=" in line:
            k, v = line.split("=", 1); d[k.strip()] = v.strip()
    return d


def orient(tm, outward, tilt, axis=(1, 0, 0)):
    """Quay để `outward` (hướng mặt ngoài) chỉ lên +Z, rồi nghiêng quanh trục `axis`."""
    R = trimesh.geometry.align_vectors(np.asarray(outward, float), [0, 0, 1])
    t = tm.copy(); t.apply_transform(R)
    if tilt:
        t.apply_transform(trimesh.transformations.rotation_matrix(math.radians(tilt), axis))
    return t


EDGE = 2.0          # lề tới mép bàn in (giữa hai chi tiết vẫn dùng --gap cho rừng giá đỡ)


def fits(t, W, D, Hmax, gap, elev):
    e = t.extents
    flat = (e[0] + 2 * EDGE <= W and e[1] + 2 * EDGE <= D) or (e[1] + 2 * EDGE <= W and e[0] + 2 * EDGE <= D)
    return flat and e[2] + elev <= Hmax


def pack(items, W, D, gap):
    """Xếp kệ theo hộp bao: items = [(id, w, d)] -> [[(id, x, y), ...], ...] mỗi phần tử là một bàn."""
    plates, cur, x, y, rowh = [], [], EDGE, EDGE, 0.0
    norm = []
    for pid, w, d in items:                                         # xoay 90° nếu nằm ngang mới vừa bàn
        rot = d + 2 * EDGE > D and w + 2 * EDGE <= D
        norm.append((pid, d, w, True) if rot else (pid, w, d, False))
    for pid, w, d, rot in sorted(norm, key=lambda t: -t[2]):
        if w + 2 * EDGE > W or d + 2 * EDGE > D:
            raise ValueError(f"{pid} ({w:.0f}×{d:.0f} mm) không vừa bàn in {W:.0f}×{D:.0f}")
        if x + w + EDGE > W:
            x, y, rowh = EDGE, y + rowh + gap, 0.0
        if y + d + EDGE > D:
            plates.append(cur); cur, x, y, rowh = [], EDGE, EDGE, 0.0
        cur.append((pid, x, y, rot)); x += w + gap; rowh = max(rowh, d)
    if cur:
        plates.append(cur)
    return plates


def draw_plate(path, W, D, placed, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(W / 18, D / 18 + 0.6), dpi=110)
    ax.add_patch(plt.Rectangle((0, 0), W, D, fill=False, lw=1.5))
    for pid, tm in placed:
        pts = tm.vertices[:, :2]
        from scipy.spatial import ConvexHull
        h = ConvexHull(pts); poly = pts[h.vertices]
        ax.fill(poly[:, 0], poly[:, 1], color="#d9dde3", ec="#555", lw=0.6)
        c = pts.mean(0); ax.text(c[0], c[1], pid, ha="center", va="center", fontsize=7, weight="bold")
    ax.set_xlim(-2, W + 2); ax.set_ylim(-2, D + 2); ax.set_aspect("equal"); ax.set_title(title, fontsize=9)
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--armor", default=""); ap.add_argument("--parts-dir", default="", help="thay cho --armor: in mọi STL trong thư mục (vd. khâu của khung)")
    ap.add_argument("--label", default=""); ap.add_argument("--printer", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tilt", type=float, default=30.0); ap.add_argument("--gap", type=float, default=6.0)
    ap.add_argument("--lift-s", type=float, default=3.0, help="thời gian nâng hạ mỗi lớp (s), tuỳ máy")
    ap.add_argument("--bottom-layers", type=int, default=5)
    ap.add_argument("--slicer", default=""); ap.add_argument("--datadir", default="")
    ap.add_argument("--no-slice", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    P = read_ini(a.printer)
    W, D, Hmax = float(P["display_width"]), float(P["display_height"]), float(P["max_print_height"])
    elev = float(P.get("support_object_elevation", 5))
    if a.parts_dir:                                                 # chế độ chi tiết rời (khung): mặt phẳng lớn nhất xuống rồi nghiêng
        import sys as _s
        _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runner-kit"))
        from runner import best_orientation
        parts = []
        for f in sorted(os.listdir(a.parts_dir)):
            if not f.endswith(".stl"):
                continue
            tm = trimesh.load(os.path.join(a.parts_dir, f), force="mesh")
            R0 = best_orientation(tm); down = R0[:3, :3].T @ np.array([0, 0, -1.0])
            t = None
            for tilt in (a.tilt, 20, 10, 0):
                for ax in ((1, 0, 0), (0, 1, 0)):
                    c = orient(tm, -down, tilt, ax)
                    if fits(c, W, D, Hmax, a.gap, elev):
                        t = c; break
                if t is not None:
                    break
            t.apply_translation(-t.bounds[0])
            parts.append(dict(id=f[:-4], file=f, color=a.label or "frame", tm=t))
        rep, amap, spec = None, {}, {}
    else:
        rep = json.load(open(f"{a.armor}/shell_report.json", encoding="utf-8"))
        amap = json.load(open(f"{a.armor}/armor_map.json", encoding="utf-8"))
        spec = json.load(open(f"{a.armor}/runner_spec.json", encoding="utf-8"))
    f2id = {}
    if rep is None:
        spec = {}
    for L, sp in spec.items():
        for pid, nm, path, *_ in sp["parts"]:
            f2id.setdefault(os.path.basename(path), []).append(pid)
    if rep is not None:
        parts = []
    for p in (rep["parts"] if rep else []):
        if p["file"] not in amap:
            continue
        tm = trimesh.load(f"{a.armor}/assembly/{p['file']}", force="mesh")
        t = None                                                     # thử nghiêng ít dần, quanh X rồi Y, cho tới khi vừa máy
        for tilt in (a.tilt, 20, 10, 0):
            for ax in ((1, 0, 0), (0, 1, 0)):
                c = orient(tm, DIRS[p["dir"]], tilt, ax)
                if fits(c, W, D, Hmax, a.gap, elev):
                    t = c; break
            if t is not None:
                break
        if t is None:
            raise ValueError(f"{p['file']} không vừa máy in ở mọi hướng đã thử")
        t.apply_translation(-t.bounds[0])
        parts.append(dict(id=f2id.get(p["file"], [p["file"][:-4]])[0], file=p["file"], color=p["color"], tm=t))
    # chốt rời: in nằm, có giá đỡ ngắn
    for L, sp in spec.items():
        if not L.startswith("P"):
            continue
        for pid, nm, path, *_ in sp["parts"]:
            t = trimesh.load(f"{a.armor}/{path}", force="mesh"); t.apply_translation(-t.bounds[0])
            parts.append(dict(id=pid, file=os.path.basename(path), color="T", tm=t))
    plates_out = []
    by_color = {}
    for p in parts:
        by_color.setdefault(p["color"], []).append(p)
    k = 0
    for col, ps in by_color.items():                                  # một bàn một màu nhựa
        layout = pack([(p["id"], p["tm"].extents[0], p["tm"].extents[1]) for p in ps], W, D, a.gap)
        idx = {p["id"]: p for p in ps}
        for pl in layout:
            k += 1
            placed = []
            for pid, x, y, rot in pl:
                t = idx[pid]["tm"].copy()
                if rot:
                    t.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1])); t.apply_translation(-t.bounds[0])
                t.apply_translation([x, y, 0]); placed.append((pid, t))
            merged = trimesh.util.concatenate([t for _, t in placed])
            name = f"plate_{k:02d}"
            merged.export(f"{a.out}/{name}.stl")
            draw_plate(f"{a.out}/{name}.png", W, D, placed, f"{name} · màu {col} · {len(placed)} chi tiết")
            rec = dict(plate=name, color=col, parts=[pid for pid, _ in placed], height_mm=round(float(merged.extents[2]) + elev, 1))
            if not a.no_slice and a.slicer:
                cmd = [a.slicer] + (["--datadir", a.datadir] if a.datadir else []) + ["--load", a.printer, "--export-sla",
                       "--dont-arrange", "--output", f"{a.out}/{name}.sl1", f"{a.out}/{name}.stl"]
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode == 0 and os.path.exists(f"{a.out}/{name}.sl1"):
                    z = zipfile.ZipFile(f"{a.out}/{name}.sl1")
                    ini = {kk.strip(): vv.strip() for kk, vv in (l.split("=", 1) for l in z.read("config.ini").decode().splitlines() if "=" in l)}
                    layers = int(ini.get("numFast", 0)) + int(ini.get("numSlow", 0))
                    exp, exp0 = float(ini.get("expTime", 2.5)), float(ini.get("expTimeFirst", 30))
                    t_s = layers * (exp + a.lift_s) + a.bottom_layers * (exp0 - exp)
                    rec.update(layers=layers, resin_ml=round(float(ini.get("usedMaterial", 0)), 1), time_h=round(t_s / 3600, 2))
                else:
                    rec.update(error=(r.stderr or r.stdout)[-400:])
            plates_out.append(rec)
            print(name, col, len(placed), "chi tiết", rec.get("resin_ml", ""), "ml", rec.get("time_h", ""), "h", flush=True)
    tot = dict(plates=len(plates_out), resin_ml=round(sum(r.get("resin_ml", 0) for r in plates_out), 1),
               time_h=round(sum(r.get("time_h", 0) for r in plates_out), 1))
    json.dump(dict(printer=a.printer, tilt_deg=a.tilt, plates=plates_out, total=tot), open(f"{a.out}/plates.json", "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    print("tổng:", tot)


if __name__ == "__main__":
    main()

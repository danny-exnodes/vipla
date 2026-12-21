"""Sinh "giáp giao diện" cho một khung Vipla: mỗi cụm điểm bắt giáp trên một mặt của một khâu thành một tấm giáp
phẳng có chốt Ø3 in liền, khớp đúng lỗ D3.1x5 trong hardpoints.json. Không tạo hình dáng theo concept: đây là phần
kỹ thuật (vị trí chốt, khe hở với khung) mà vỏ giáp tạo dáng sau này phải giữ nguyên.

    python make_interface.py --frame <frames/VPI> --out <thư mục giáp> [--blades]

Kết quả trong <out>:
    assembly/<khâu>_<mặt>.stl   từng tấm ở toạ độ lắp ráp (px/nx/py/ny/pz/nz = mặt +X/-X/+Y/-Y/+Z/-Z)
    armor_map.json              tấm -> khâu (cho kin_check.py và armor_assembly.py)
    runner_spec.json            runner theo vùng cơ thể (cho runner.py)
    interface_report.json       từng tấm: số chốt, khe hở, thể tích, khối lượng đặc, cảnh báo

Quy ước: mm, Z lên, robot nhìn +Y, +X = bên phải robot. Chốt Ø3,0 dài 4,5 vào lỗ Ø3,1 sâu 5 (standards/snap-fit.md)."""
import argparse, collections, json, os
import numpy as np
import trimesh
import manifold3d as m3
from shapely.geometry import Polygon

PEG_R, PEG_LEN = 1.5, 4.5       # chốt Ø3,0, ăn vào lỗ 4,5 (lỗ sâu 5)
BOSS_R = 3.0                    # trụ đỡ quanh chốt khi tấm phải đứng cách mặt khung
GAP, THICK, MARGIN = 0.4, 1.6, 7.0
DENSITY = 1.24                  # g/cm3, PLA đặc: cận trên của khối lượng
AX = {"X": 0, "Y": 1, "Z": 2}
FACE = {"+X": "px", "-X": "nx", "+Y": "py", "-Y": "ny", "+Z": "pz", "-Z": "nz"}
REGION = [("G", "Giáp giao diện · đầu và thân", "#e9e9e6", ["head", "chest", "abdomen", "pelvis"]),
          ("H", "Giáp giao diện · hai tay", "#e9e9e6", ["uarm2", "farm", "hand"]),
          ("J", "Giáp giao diện · hai chân", "#e9e9e6", ["thigh", "shin", "foot"])]
VN = {"head": "Đầu", "chest": "Ngực", "abdomen": "Bụng", "pelvis": "Hông", "uarm2": "Bắp tay", "farm": "Cẳng tay",
      "hand": "Bàn tay", "thigh": "Đùi", "shin": "Ống chân", "foot": "Bàn chân"}


def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    me = man.to_mesh()
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)


def box(lo, hi):
    return to_man(trimesh.creation.box(bounds=[lo, hi]))


def rod(p0, p1, r):
    """Trụ tròn từ p0 tới p1 (dọc một trục toạ độ)."""
    return to_man(trimesh.creation.cylinder(radius=r, segment=[p0, p1], sections=32))


def face_name(link, face):
    """Tên mặt theo người lắp: trước/sau, ngoài/trong (hoặc phải/trái với khâu giữa thân), trên/dưới."""
    if face[1] == "Y":
        return "trước" if face[0] == "+" else "sau"
    if face[1] == "Z":
        return "trên" if face[0] == "+" else "dưới"
    if link.endswith("_R"):
        return "ngoài" if face[0] == "+" else "trong"
    if link.endswith("_L"):
        return "ngoài" if face[0] == "-" else "trong"
    return "phải" if face[0] == "+" else "trái"


def inflate(env, g=GAP):
    """Bao nới ra một khe g (hợp của bao với 6 bản dịch dọc trục): dùng để khoét khe hở khỏi tấm giáp."""
    out = env
    for ax in range(3):
        for sg in (-g, g):
            t = [0.0, 0.0, 0.0]; t[ax] = sg
            out = out + env.translate(t)
    return out


def levels(pts, a, s, tol=3.0):
    """Tách cụm điểm bắt theo độ cao mặt khung (mặt bậc thang cho ra nhiều tấm)."""
    pts = sorted(pts, key=lambda p: s * p[a]); out = [[pts[0]]]
    for p in pts[1:]:
        if s * p[a] - s * out[-1][0][a] <= tol: out[-1].append(p)
        else: out.append([p])
    return out


def plate(envi, pts, face, margin=MARGIN):
    """Tấm phẳng phủ cụm điểm bắt `pts` trên mặt `face`: nằm sát mặt khung một khe GAP, khoét theo bao đã nới `envi`,
    kèm chốt Ø3 vào từng lỗ. Trả về (khối, thông tin)."""
    a, s = AX[face[1]], (1.0 if face[0] == "+" else -1.0)
    u, v = [i for i in range(3) if i != a]
    pts = np.asarray(pts, float)
    d = (s * pts[:, a]).max() + GAP
    lo, hi = np.zeros(3), np.zeros(3)
    lo[[u, v]], hi[[u, v]] = pts[:, [u, v]].min(0) - margin, pts[:, [u, v]].max(0) + margin
    lo[a], hi[a] = sorted((s * d, s * (d + THICK)))
    lo[2] = max(lo[2], 0.3)                                      # không thò xuống dưới mặt đất
    slab = box(lo, hi) - envi
    comps = slab.decompose()
    keep, lost = [], 0
    out = None
    for p in pts:
        top = p.copy(); top[a] = s * (d + THICK / 2)
        tip = p.copy(); tip[a] = p[a] - s * PEG_LEN
        probe = rod(top, top + np.eye(3)[a] * s * (THICK / 2 - 0.1), PEG_R + 0.6)
        own = [i for i, c in enumerate(comps) if (c ^ probe).volume() > 0.5]
        if not own:
            lost += 1; continue                                  # quanh lỗ này không còn chỗ cho tấm
        keep.extend(own)
        peg = rod(top, tip, PEG_R)
        out = peg if out is None else out + peg
    for i in sorted(set(keep)):
        out = out + comps[i]
    if out is None:
        return None, dict(pegs_lost=lost, bodies=0)
    return out, dict(pegs_lost=lost, bodies=len(out.decompose()), margin_mm=margin)


def blade(envi, pts, face, margin=MARGIN):
    """Ngà Tusker: đế hai chốt trên mặt ngoài cẳng tay, lưỡi cong chạy dọc cánh tay lên quá vai (concept e8001)."""
    a, s = AX[face[1]], (1.0 if face[0] == "+" else -1.0)
    pts = np.asarray(pts, float)
    base, info = plate(envi, pts, face, margin)
    if base is None:
        return None, info
    x0 = s * ((pts[:, 0] * s).max() + GAP + THICK)                # mặt ngoài của đế
    zc, yc = pts[:, 2].mean(), pts[:, 1].mean()
    # lưỡi nằm trong mặt phẳng Y-Z, dày 3 theo X; đứng cách đế 9 mm để lách qua giáp bắp tay
    L, W = 165.0, 13.0
    t = np.linspace(0, 1, 40)
    zz = zc - 28 + L * t                                         # từ cổ tay lên quá vai
    back = yc - 4 - 22 * t ** 2                                  # sống lưỡi cong về phía sau (-Y)
    width = W * (1 - t) ** 0.8 + 0.8                             # thuôn về mũi
    poly = Polygon(np.r_[np.c_[back + width, zz], np.c_[back, zz][::-1]])
    tm = trimesh.creation.extrude_polygon(poly, 3.0)             # đùn theo +Z cục bộ
    M = np.eye(4); M[:3, :3] = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])       # (y, z, độ dày) -> (x, y, z)
    tm.apply_transform(M)
    xin = x0 + s * 9.0
    tm.apply_translation([min(xin, xin + s * 3.0), 0, 0])
    arm = box([min(x0 - s * 0.5, xin + s * 1.0), yc - 5, zc - 14], [max(x0 - s * 0.5, xin + s * 1.0), yc + 5, zc + 14])
    return base + (arm + to_man(tm) - envi), dict(info, blade_len_mm=L)


def build(a, margins):
    H = json.load(open(f"{a.frame}/hardpoints.json", encoding="utf-8"))
    groups, skipped = collections.OrderedDict(), collections.Counter()
    for h in H:
        if h["hole"] != "D3.1x5":
            skipped[h["link"]] += 1                              # lỗ mồi vít M2: chờ CR-001 R5
            continue
        groups.setdefault((h["link"], h["id"].split(".")[1]), []).append(h["pos"])
    envi = {l: inflate(to_man(trimesh.load(f"{a.frame}/envelopes/{l}.stl", force="mesh"))) for l in {k[0] for k in groups}}
    for f in os.listdir(f"{a.out}/assembly"):
        os.remove(f"{a.out}/assembly/{f}")
    made, amap, report = collections.defaultdict(list), {}, []
    for (link, face), allpts in groups.items():
        ax, sg = AX[face[1]], (1.0 if face[0] == "+" else -1.0)
        outer = (link.endswith("_R") and face == "+X") or (link.endswith("_L") and face == "-X")
        lv = levels(allpts, ax, sg)
        for li, pts in enumerate(lv):
            is_blade = a.blades and link.startswith("farm") and outer and li == len(lv) - 1
            fn = f"{link}_{FACE[face]}{'' if len(lv) == 1 else chr(97 + li)}{'_blade' if is_blade else ''}.stl"
            m = margins.get(fn, MARGIN)
            man, info = (blade if is_blade else plate)(envi[link], pts, face, m)
            if man is None:
                report.append(dict(file=None, link=link, face=face, pegs=0, blade=False, **info,
                                   warnings=[f"bỏ cụm {len(pts)} lỗ: không còn chỗ đặt tấm quanh lỗ"]))
                continue
            for prev in made[link]:                              # hai tấm cùng khâu không được chồng thể tích
                man = man - prev
            made[link].append(man)
            tm = to_tm(man); tm.export(f"{a.out}/assembly/{fn}")
            amap[fn] = link
            npeg = len(pts) - info["pegs_lost"]
            warn = []
            if npeg == 1: warn.append("1 chốt: chưa chống xoay, vỏ thật cần gờ tựa hoặc chốt thứ hai")
            if info["pegs_lost"]: warn.append(f"{info['pegs_lost']} lỗ không dùng được vì bao của khâu che")
            if info["bodies"] > 1: warn.append(f"tấm bị khoét thành {info['bodies']} mảnh rời")
            if m < MARGIN: warn.append(f"mép tấm thu còn {m:g} mm để tránh va chạm")
            if not tm.is_watertight: warn.append("lưới không kín")
            report.append(dict(file=fn, link=link, face=face, pegs=npeg, volume_cm3=round(man.volume() / 1000, 2),
                               mass_solid_g=round(man.volume() / 1000 * DENSITY, 1), blade=is_blade, **info, warnings=warn))
    json.dump(amap, open(f"{a.out}/armor_map.json", "w", encoding="utf-8"), indent=1)
    return report, skipped


def collisions(a):
    """Chạy kin_check.py của khung, trả về {(vật 1, vật 2): mm3} qua mọi tư thế."""
    import re, subprocess, sys
    r = subprocess.run([sys.executable, f"{a.frame}/kin_check.py", "--armor", f"{a.out}/assembly", "--map", f"{a.out}/armor_map.json"],
                       capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, PYTHONUTF8="1"))
    hit, sect = {}, 0
    for line in r.stdout.splitlines():
        if line.startswith("== 2"): sect = 2
        m = re.match(r"\s+(\S+) × (\S+): ([\d.]+) mm", line)
        if sect == 2 and m:
            hit[(m.group(1), m.group(2))] = float(m.group(3))
    return hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--blades", action="store_true", help="thay tấm mặt ngoài cẳng tay bằng ngà Tusker")
    ap.add_argument("--fit", type=int, default=0, help="số vòng tự thu mép tấm để hết va chạm (chạy kin_check mỗi vòng)")
    a = ap.parse_args()
    os.makedirs(f"{a.out}/assembly", exist_ok=True)
    margins, hit = {}, None
    report, skipped = build(a, margins)
    for rnd in range(a.fit):
        hit = collisions(a)
        bad = {n[5:] for pair in hit for n in pair if n.startswith("giap:")}
        bad = {f for f in bad if margins.get(f, MARGIN) > 2.0}
        print(f"vòng {rnd + 1}: {len(hit)} cặp chạm, thu mép {len(bad)} tấm")
        if not bad:
            break
        for f in bad:
            margins[f] = max(2.0, margins.get(f, MARGIN) - 1.5)
        report, skipped = build(a, margins)
    if a.fit:
        hit = collisions(a)
    report_all, report = report, [r for r in report if r["file"]]
    # runner: theo vùng, bên phải trước rồi bên trái; ngà nằm riêng runner M
    spec, used = collections.OrderedDict(), set()
    order = lambda r: (0 if r["link"].endswith("_R") else 1 if r["link"].endswith("_L") else -1)
    def add(letter, title, color, rows):
        if not rows: return
        parts = []
        for i, r in enumerate(rows, 1):
            base = r["link"].rsplit("_", 1)[0] if r["link"][-2:] in ("_R", "_L") else r["link"]
            side = " phải" if r["link"].endswith("_R") else " trái" if r["link"].endswith("_L") else ""
            name = ("Ngà" + side) if r["blade"] else f"{VN[base]}{side} · {face_name(r['link'], r['face'])}"
            parts.append([f"{letter}{i}", name, f"assembly/{r['file']}", f"chốt Ø3 ×{r['pegs']}"])
        spec[letter] = dict(title=title, color=color, parts=parts)
    for letter, title, color, bases in REGION:
        rows = [r for b in bases for r in sorted([x for x in report if x["link"].split("_")[0] == b and not x["blade"]], key=order)]
        add(letter, title, color, rows)
    add("M", "Ngà", "#f2f0e8", sorted([r for r in report if r["blade"]], key=order))
    json.dump(spec, open(f"{a.out}/runner_spec.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(dict(frame=a.frame, peg="D3.0 x 4.5", gap_mm=GAP, thick_mm=THICK, margin_mm=MARGIN, parts=report_all,
                   skipped_m2_pilot_holes=dict(skipped),
                   collisions_all_poses=None if hit is None else [dict(a=k[0], b=k[1], mm3=v) for k, v in sorted(hit.items(), key=lambda t: -t[1])]), open(f"{a.out}/interface_report.json", "w", encoding="utf-8"),
              indent=1, ensure_ascii=False)
    tot = sum(r["mass_solid_g"] for r in report)
    print(f"{len(report)} tấm, {sum(r['pegs'] for r in report)} chốt, {tot:.0f} g (đặc), "
          f"{sum(1 for r in report if r['warnings'])} tấm có cảnh báo; bỏ qua {sum(skipped.values())} lỗ mồi M2 trên {len(skipped)} khâu"
          + ("" if hit is None else f"; còn {len(hit)} cặp chạm qua mọi tư thế"))


if __name__ == "__main__":
    main()

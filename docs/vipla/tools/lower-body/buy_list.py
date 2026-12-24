"""Danh sách mua của robot: quy cách đọc từ manifest, kích thước ĐO trên STL; hai bên lệch nhau thì ghi rõ. Dùng từ make_print.py.
Chưa tìm nhà cung cấp cho món nào: cột nha_cung_cap là "?"."""
import csv
import re

import numpy as np
import trimesh

import parts as P

vn = lambda x: f"{x:g}".replace(".", ",")
CUT = [("both ears cut off flush", "cắt phẳng cả hai tai"), ("upper ear cut off flush", "cắt phẳng tai trên, giữ tai dưới"), ("ears cut off flush", "cắt phẳng cả hai tai"), ("uncut", "để nguyên, không cắt")]


class Solid:
    def __init__(s, n):
        s.m = trimesh.load(P.LB / f"stl/{n}.stl")
        s.m.merge_vertices()
        s.v = s.m.vertices - s.m.center_mass
        s.box = np.sort(s.m.bounding_box_oriented.primitive.extents)[::-1]
        ax = s.m.principal_inertia_vectors                           # tính theo thể tích: không lệch vì đỉnh lưới phân bố không đều
        s.long, s.thin = ax[0], ax[2]                                # trục dài và phương mỏng nhất của khối

    def length(s):
        return round(float(np.ptp(s.v @ s.long)), 2)

    def holes(s, at=0.0):
        """Lỗ tròn trên mặt cắt giữa tấm: [(đường kính, tâm)], lớn trước; phần tử đầu là đường bao ngoài."""
        c = s.m.center_mass + at * s.thin
        q = [np.asarray(d)[:-1] for d in s.m.section(plane_origin=c, plane_normal=s.thin).to_2D()[0].discrete]
        o = [trimesh.path.polygons.Polygon(d) for d in q]
        return sorted(((round(2 * np.sqrt(p.area / np.pi), 1), np.array(p.centroid.coords[0])) for p in o), key=lambda t: -t[0])


def ream(n):
    """Chốt vẽ khít bằng lỗ: (khối có lỗ phải doa, đường kính dao, dao nhỏ hơn chốt bao nhiêu), đọc từ manifest; không phải doa thì None."""
    w = P.MAN[n]["what"]
    if "reamer" not in w:
        return None
    a, b = re.search(r"\bin(?:to)? (\w+)", w), re.search(r"reamer ([\d.]+) under the pin \(([\d.]+)\), estimate", w)
    if not a or a[1] not in P.PRINT or not b:
        raise SystemExit(f"DỪNG: chưa đọc được lỗ cần doa của {n}: {w}")
    return a[1], float(b[2]), float(b[1])


CHOOSE = "KHÔNG MUA dòng này: Danny chọn thử SG90, mẫu chưa sửa theo; " if P.WHOLE else ""


def spec(n):
    """(loại, quy cách, vật liệu, gia công, ghi chú)"""
    w, s = P.MAN[n]["what"], Solid(n)
    num = lambda pat: re.search(pat, w)
    if P.group(n) == "S":
        k = num(r"Feetech (\w+)")[1]
        return "servo", f"Feetech {k}", "", next(t for e, t in CUT if e in w), CHOOSE + "servo gập bụng cần 2,24 kg·cm, mức giữ được lâu khoảng 1,5: sẽ yếu khi gập sâu, đã chấp nhận" if n == "t_crunch_servo" else CHOOSE + "gối phải chạy 6 V: ở 4,8 V hệ số chỉ còn 1,04" if k == "STS3032" else CHOOSE + "đo trục 20 răng trước khi in thử: hình răng trong mẫu là giả định"
    if s.m.body_count > 1:                                           # một tệp STL gồm nhiều chốt giống nhau
        d, q = float(num(r"four pins ([\d.]+) mm")[1]), [p.bounding_box_oriented.primitive.extents.max() for p in s.m.split()]
        if len(q) != 4 or np.ptp(q) > 0.02:
            raise SystemExit(f"DỪNG: {n} không phải bốn chốt giống nhau: {q}")
        return "chốt thép", f"bộ 4 đoạn Ø{vn(d)} × {vn(round(float(np.mean(q)), 2))} mm, trơn, không ren", "thép", "cắt đúng dài, mài hết ba via", "mỗi bộ xuyên tay quay và mặt bích; số lượng tính theo bộ"
    if n.endswith("_horn"):
        k = num(r"horn (\d+) x (\d+)")
        if not k:                                                    # manifest không ghi cỡ: phải giống hệt một tay quay có ghi
            k = next(re.search(r"horn (\d+) x (\d+)", P.MAN[b]["what"]) for b in P.BUY if b.endswith("_horn") and re.search(r"horn (\d+) x (\d+)", P.MAN[b]["what"]) and abs(P.mesh(b).volume - s.m.volume) < 0.5)
        h = max((s.holes(z) for z in (0.0, -0.8, 0.8)), key=len)     # tay quay gối có moay-ơ lồi một phía: lấy mặt cắt đi qua đĩa
        small = [np.linalg.norm(c - h[0][1]) for d, c in h[1:] if d == 1.6]
        g = "cần bốn lỗ Ø1,6 chia đều, cách tâm 6 mm (mẫu chưa vẽ lỗ, đã báo researcher)" if P.WHOLE and n == "waist_horn" else f"cần {'ít nhất một' if n == 'knee_horn' else 'bốn' if len(small) == 4 else 'một'} lỗ Ø1,6 cách tâm {vn(round(np.mean(small), 1))} mm" if small else "không cần lỗ thêm"
        return "tay quay servo", f"tròn Ø{k[1]} × {k[2]} mm, lỗ răng khớp trục STS3032", "kim loại", g, CHOOSE + "có đi kèm servo không: ?; không dùng vít giữa; đo lỗ giữa (mẫu vẽ 2,4) và lỗ nhỏ trước khi in"
    if "bearing" in w:
        k = num(r"bearing (\w+) (\d+) x (\d+) x (\d+)")
        return "ổ bi", f"{k[1]}: trong {k[2]}, ngoài {k[3]}, dày {k[4]} mm", "thép", "", ""
    if "ball 3.0" in w:
        return "chốt bi", f"bi Ø3 liền thân trơn Ø1,6, dài tổng {vn(s.length())} mm", "thép", "tiện liền một khối, thân không ren", "chưa tìm nguồn; đo trên STL"
    if "stepped" in w:
        a, b = (float(x) for x in num(r"pin ([\d.]+) / ([\d.]+)").groups())
        h, r = s.v @ s.long, np.linalg.norm(s.v - np.outer(s.v @ s.long, s.long), axis=1)
        t = np.ptp(h[r < (a + b) / 4])
        return "chốt thép", f"chốt bậc Ø{vn(a)} dài {vn(round(s.length() - t, 2))} + Ø{vn(b)} dài {vn(round(t, 2))} mm, tổng {vn(s.length())}", "thép", "tiện bậc", "đo trên STL"
    if "wire" in w:
        d = float(num(r"wire ([\d.]+)")[1])
        k = num(r"([\d.]+) between the balls")
        return "dây thép", f"dây Ø{vn(d)} mm, mỗi thanh khoảng {s.m.volume / (np.pi * d * d / 4 * 0.99):.0f} mm", "thép lò xo", "uốn vuông hai đầu; " + "nhuộm đen; " * ("blackened" in w) + "khoảng cách hai tâm bi khi lắp " + vn(float(k[1])) + " mm" if k else "đầu dưới uốn chữ Z, đầu trên uốn móc", "uốn theo STL; cắt dư rồi chỉnh"
    if "strip" in w:
        h = s.holes()
        said = num(r"holes (\d\.\d\d)\D+(\d\.\d\d)")                # hai số lẻ: lấy số ghi trong manifest, số đo chỉ để so
        d = sorted((float(x) for x in said.groups()), reverse=True) if said else [x for x, _ in h[1:]]
        if any(abs(a - b) > 0.08 for a, (b, _) in zip(d, h[1:])):
            raise SystemExit(f"DỪNG: lỗ của {n} ghi {d}, đo {h[1:]}")
        return "thanh thép dẹt", f"dày {num(r'strip ([\d.]+)')[1].replace('.', ',')} mm, bao {vn(round(s.box[0], 1))} × {vn(round(s.box[1], 1))} mm, lỗ Ø{' và Ø'.join(vn(x) for x in d)} mm cách nhau {num(r'([\d.]+) apart')[1].replace('.', ',')} mm", \
            "thép hoặc đồng thau" if "brass" in w else "thép", "cắt theo STL, khoan hai lỗ" + ("; nhuộm đen" if "blackened" in w else ""), ""
    if "tube" in w:
        return "ống giá đỡ", "ống vuông 10 × 10 × 1 mm", "kim loại", "một lỗ Ø3 trên mặt dưới, tâm cách đầu cắm 22,9 mm", f"thuộc giá đỡ, không theo robot; mẫu chỉ vẽ {vn(s.length())} mm, chiều dài thật ?; đế giá đỡ ?"
    k = num(r"steel[;,]? (?:plain |hinge )*(?:pin|rod) ([\d.]+)(?: mm)?(?:,? x ([\d.]+)|, ([\d.]+)(?: mm)? long)?")
    if not k:
        raise SystemExit(f"DỪNG: chưa có cách đọc quy cách của {n}: {w}")
    L = s.length()
    said, r = float(k[2] or k[3]) if k[2] or k[3] else None, ream(n)
    note = [f"LỆCH: manifest ghi dài {vn(said)}, STL đo {vn(L)}: hỏi researcher"] if said and abs(said - L) > 0.06 else []
    note += [f"DOA LỖ TRƯỚC KHI ÉP: lỗ trong {'/'.join(P.codes()[r[0]].values())} ({P.VN[r[0]]}) vẽ khít bằng chốt; doa bằng dao Ø{vn(r[1])}, nhỏ hơn chốt {vn(r[2])} mm (số ước, chưa thử)"] if r else []
    return "chốt thép", f"Ø{vn(float(k[1]))} × {vn(L)} mm, trơn, không ren", "thép tôi cứng" if "hardened" in w else "thép", "cắt đúng dài, mài hết ba via", "; ".join(note)


def write(path):
    C, buy = P.codes(), {}
    for n in P.BUY:
        a, q, v, g, note = spec(n)
        b = buy.setdefault((a, q, v), dict(names=[], work=[], notes=[], qty=0))
        b["names"].append(n)
        b["qty"] += P.MAN[n]["copies"]
        b["work"].append((g, "/".join(C[n].values())))
        b["notes"] += [note] if note and note not in b["notes"] else []
    rows = []
    for (a, q, v), b in sorted(buy.items(), key=lambda t: ("servo", "tay quay servo", "ổ bi", "chốt thép", "chốt bi", "dây thép", "thanh thép dẹt", "ống giá đỡ").index(t[0][0])):
        w = dict.fromkeys(g for g, _ in b["work"] if g)
        work = next(iter(w), "") if len(w) < 2 else "; ".join(f"{', '.join(c for g, c in b['work'] if g == x)}: {x}" for x in w)
        rows.append(dict(loai=a, ten="; ".join(dict.fromkeys(P.VN[n] for n in b["names"])), quy_cach=q, vat_lieu=v, so_luong_robot=b["qty"], nha_cung_cap="?", gia_cong=work, ghi_chu="; ".join(b["notes"]),
                         ma=" ".join(c for n in b["names"] for c in C[n].values()), khoi=" ".join(b["names"])))
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows

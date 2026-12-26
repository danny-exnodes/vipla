"""Bộ in resin cho VPII Tusker: STL từng mảnh, hướng in, bàn in, bàn in thử, danh sách in, danh sách mua. Chọn bộ bằng VIPLA_ROBOT (xem parts.py).

    "$VIPLA_PY" docs/vipla/tools/lower-body/make_print.py [--printer <ini>]     → docs/vipla/armors/Tusker/<bộ>/print/
    "$VIPLA_PY" docs/vipla/tools/lower-body/check_print.py                      → print/check.json (chạy ngay sau)

Hướng in lấy từ orient.py; xếp bàn dùng lại tools/resin/resin_plates.py. Mảnh có khoang servo (parts.HOLD) nằm riêng trên các bàn "cho-servo": CHƯA in các bàn đó. Bàn là STL đã xếp, chưa có giá đỡ: chạy tiếp supports.py và check_supports.py."""
import argparse
import csv
import json
import shutil
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import buy_list  # noqa: E402
import orient  # noqa: E402
import test_pieces  # noqa: E402

sys.path.insert(0, str(P.ROOT / "docs/vipla/tools/resin"))
from resin_plates import draw_plate, pack, read_ini  # noqa: E402

WAIT = "chờ in thử mảnh nhỏ"
GAP = 5.0
COLOUR = {"white": "trắng", "gold": "vàng", "carbon": "carbon", "black": "đen", "mesh": "đen hạt mịn", "gunmetal": "kim loại tối", "light": "kim loại sáng", "steel": "màu thép"}
TEST = [                                                             # (thứ tự thử, mẫu nối, câu hỏi, cần thêm, ghi lại)
    (1, "spline-test-bar", "Răng giả định có vừa trục SCS0009 không? Bốn lỗ hở 0 · 0,03 · 0,06 · 0,09 mm, đánh dấu 1 đến 4 chấm", "servo SCS0009 thật, thước cặp", "lỗ chặt nhất còn lắp được bằng tay"),
    (2, "hip-lock", "Vòng khoá hông có xoay một phần tư vòng, bấm và giữ được không? Chốt ép vào lỗ đã doa nhỏ hơn 0,02 mm có chặt không?", "chốt thép Ø3 × 10 và Ø2 × 6,2; dao doa Ø2,98 và Ø1,98", "xoay được không, giữ được không, chốt có chặt không"),
    (3, "stud-belt-gold", "Chốt chẻ của đai vàng có bấm vào và không gãy không?", "", "gãy hay không, giữ được không"),
    (3, "stud-buttock-shell", "Chốt chẻ của vỏ mông có bấm vào và không gãy không?", "", "gãy hay không, giữ được không"),
    (3, "stud-toe", "Chốt chẻ của mũi giày có bấm vào và không gãy không?", "", "gãy hay không, giữ được không"),
    (3, "peg-outsole", "Chốt đế có xuyên viền đế, bấm vào khung bàn chân và không gãy không?", "", "gãy hay không, giữ được không"),
    (3, "peg-ankle-disc", "Chốt đĩa cổ chân có bấm vào moay-ơ không?", "", "gãy hay không, giữ được không"),
    (3, "peg-arch", "Chốt vỏ đùi có bấm vào vòm sau gối không?", "", "gãy hay không, giữ được không"),
    (3, "peg-shin-bone", "Chốt nửa vỏ ống chân có bấm vào xương không, thành lỗ có nứt không?", "", "gãy hay không, thành lỗ có nứt không"),
    (3, "peg-front-plate", "Chốt tấm giáp trước có bấm vào vòng đen cổ chân không?", "", "gãy hay không, giữ được không"),
    (3, "peg-spear", "Chốt mũi giáo có bấm vào vỏ ống chân không?", "", "gãy hay không, giữ được không"),
    (3, "peg-thigh-spear", "Chốt chẻ của mũi giáo sau đùi có bấm vào vỏ đùi ngoài không? Đây là chốt thứ nhất trong ba chốt", "", "gãy hay không, giữ được không"),
    (3, "peg-thigh-spear-in", "Hai chốt chẻ còn lại của mũi giáo sau đùi có cùng bấm vào vỏ đùi trong không?", "", "gãy hay không, giữ được không"),
    (4, "buttock-tongue", "Lưỡi lò xo của viền mông có móc dưới ray của khay servo không?", "", "gãy hay không, tuột hay không"),
    (4, "waist-key", "Hai lưỡi bên của then khoá servo eo có bấm và nhả được không?", "", "gãy hay không, tháo được không"),
    (4, "stand-tongue", "Lưỡi lò xo có bấm vào lỗ của ống giá đỡ, và vào nút che không? Móng tay bấu vào rãnh có rút nút ra được không?", "ống vuông 10 × 10 × 1 có lỗ Ø3", "gãy hay không, giữ được không, rút được không"),
    (4, "rear-plate-arm", "Tay lò xo của tấm sau có móc được vào khung chậu và chịu được tháo lắp không?", "", "gãy hay không, tuột hay không"),
    (4, "roll-cover-arm", "Tay lò xo của nắp giữ servo nghiêng có bấm sau ray không, hai gờ trước có chặn lại không?", "", "gãy hay không, tuột hay không"),
    (4, "hook-carrier", "Ngàm vành giữ đĩa gối, chỗ hay tháo, có chịu được nhiều lần không?", "", "số lần tháo lắp trước khi hỏng"),
    (4, "ring-tongue", "Hai nửa vòng cổ chân có bấm vào nhau không?", "", "gãy hay không, khe ghép rộng bao nhiêu"),
    (5, "ball-cup", "Chén bi thành mỏng có in được và ôm bi không? Sau vài ngày còn giữ không?", "chốt bi Ø3, dây thép Ø1,2", "nứt hay không, lực giữ ngày 1 và sau vài ngày"),
    (5, "press-peg-knee-cap", "Chốt ép có gân, kiểu giữ yếu nhất (nhiều món nhỏ ở gối chỉ nhờ nó): ma sát còn giữ sau vài ngày không?", "", "lực rút ngày 1 và sau vài ngày"),
    (5, "slide-rod-lug", "Tai tấm trượt có giữ thanh thép không? Sau vài ngày còn giữ không?", "thanh thép Ø1,5", "lực rút ngày 1 và sau vài ngày"),
    (5, "rear-plate-peg", "Chốt có gân của tấm sau khung chậu có đủ chặt không? Sau vài ngày còn giữ không?", "", "lực rút ngày 1 và sau vài ngày")]


def read(path):
    m = trimesh.load(path)
    m.merge_vertices()
    return m


def move(a, b):
    """Phép quay (không lật gương) đưa điểm a trùng điểm b, và sai số trung bình bình phương."""
    M, _, c = trimesh.registration.procrustes(a, b, reflection=False, scale=False)
    return M, c


def lay(n, m):
    """Khối m (hoặc một phần của nó) quay sang hướng in của khối n, xoay phẳng cho hộp bao gọn, đặt vào góc 0."""
    t = m.copy()
    t.apply_transform(trimesh.geometry.align_vectors(UP[n]["up"], [0, 0, 1]))
    b = trimesh.bounds.oriented_bounds_2D(t.vertices[:, :2])[0]
    R = np.eye(4)
    R[:2, :2], R[:2, 3] = b[:2, :2], b[:2, 2]
    if np.linalg.det(R[:3, :3]) < 0:
        raise SystemExit(f"DỪNG: {n} bị lật gương")
    t.apply_transform(R)
    t.apply_translation(-t.bounds[0])
    return t


def find(piece, src):
    """Vị trí của mảnh thử trên khối gốc: tam giác nguyên vẹn của mảnh thử có bản giống hệt trên khối gốc."""
    e = lambda m: np.sort(np.linalg.norm(m.triangles - np.roll(m.triangles, 1, axis=1), axis=2), axis=1)
    a, tree, tv, best = e(piece), cKDTree(e(src)), cKDTree(src.vertices), (0, np.eye(4))
    for i in np.argsort(-piece.area_faces)[:300]:
        for j in tree.query_ball_point(a[i], 2e-3)[:6]:
            for k in range(3):
                M, c = move(piece.triangles[i], np.roll(src.triangles[j], k, axis=0))
                if c < 1e-5:
                    s = (tv.query(trimesh.transform_points(piece.vertices, M))[0] < 3e-3).mean()
                    best = max(best, (s, M), key=lambda t: t[0])
        if best[0] > 0.6:
            break
    return best[1]


def spill(piece, src, M):
    """Phần thể tích của mảnh thử nằm ngoài khối gốc: phải gần 0, lớn hơn là mảnh thử cắt từ mẫu cũ."""
    q = piece.copy()
    q.apply_transform(M)
    return max(0.0, 1 - trimesh.boolean.intersection([q, src], engine="manifold").volume / piece.volume)


class Printer:
    def __init__(s, ini):
        s.I = read_ini(ini)
        s.W, s.D, s.H = (float(s.I[k]) for k in ("display_width", "display_height", "max_print_height"))

    def plates(s, items, folder, stem, width=None):
        """Xếp [(mã, lưới)] thành các bàn; ghi STL và PNG; trả về thông tin từng bàn."""
        by, info = dict(items), []
        for i, pl in enumerate(pack([(c, t.extents[0], t.extents[1]) for c, t in items], width or s.W, s.D, GAP), 1):
            placed = []
            for c, x, y, rot in pl:
                t = by[c].copy()
                if rot:
                    t.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
                    t.apply_translation(-t.bounds[0])
                t.apply_translation([x + (s.W - (width or s.W)) / 2, y, 0])
                placed.append((c, t))
            name = stem if width else f"{stem}-{i:02d}"
            m = trimesh.util.concatenate([t for _, t in placed])
            m.export(folder / f"{name}.stl")
            z, vol = m.extents[2] + float(s.I["support_object_elevation"]), sum(t.volume for _, t in placed) / 1000
            draw_plate(folder / f"{name}.png", s.W, s.D, placed, f"{name}: {len(placed)} mảnh, cao {z:.0f} mm, {vol:.0f} cm³")
            hrs = z / float(s.I["layer_height"]) * (float(s.I["exposure_time"]) + 3.0) / 3600
            info.append(dict(ban=name, manh=[c for c, _ in placed], cao_mm=round(z, 1), resin_cm3=round(vol, 1), gio_uoc=round(hrs, 1)))
        return info


def table(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def test_plates(R, out):
    """Hai bàn in thử: bàn 1 nhỏ, in đầu tiên; bàn 2 các mối còn lại. Mỗi mảnh nằm đúng hướng mà khối thật sẽ in."""
    def up(n, q):
        t = lay(n, q)
        t.metadata["lap"] = move(t.vertices, q.vertices)[0].tolist()  # từ hướng in về vị trí lắp ráp: supports.py cần để biết mặt ghép nằm đâu
        return t
    pieces, where = test_pieces.build(up, find, spill, TEST), {}
    (out / "stl").mkdir(exist_ok=True)
    rows, info = [], []
    for k in (1, 2):
        items = []
        for plate, order, joint, file, n, m, ask, need, note, src in sorted((r for r in pieces if r[0] == k), key=lambda r: (r[1], r[2])):
            t = m.copy()
            t.apply_translation(-t.bounds[0])
            c = f"T{len(rows) + 1}"
            t.export(out / f"stl/{c}_{file}.stl")
            where[c] = m.metadata.get("lap")
            items.append((c, t))
            rows.append(dict(ma=c, ban=f"in-thu-{k}", thu_tu=order, mau_noi=joint, tep=file, khoi=n or "", ten=P.VN[n] if n else {"thuoc-lo": "Thước lỗ", "spline-test-bar": "Thanh thử răng"}[joint], cau_hoi=ask, can_them=need, ghi_lai=note, nguon=src))
        info += [{**i, "nhua": "loại sẽ in robot", "trang_thai": "IN ĐẦU TIÊN" if k == 1 else "in sau khi bàn 1 đạt"} for i in R.plates(items, out, f"in-thu-{k}", width=150.0 if k == 1 else 200.0)]
    if [i["ban"] for i in info] != ["in-thu-1", "in-thu-2"]:
        raise SystemExit("DỪNG: mảnh in thử không vừa hai bàn")
    table(out / "test-pieces.csv", rows)
    test_pieces.exposure(R.W, R.D).export(out / "in-thu-0-phoi-sang.stl")
    (P.CACHE / "test-poses.json").write_text(json.dumps(where), encoding="utf-8")
    return info, rows


UP = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--printer", default=str(P.ROOT / "docs/vipla/tools/resin/printers/msla-16k-211x118.ini"))
    a = ap.parse_args()
    if P.banned():
        raise SystemExit(f"DỪNG: còn vít, ren hoặc keo, trái quy tắc của Danny: {', '.join(P.banned())}")
    R, out, C = Printer(a.printer), P.OUT / "print", P.codes()
    UP.update(orient.load())
    for s in ("stl", "plates", "test-pieces"):
        shutil.rmtree(out / s, ignore_errors=True)
        (out / s).mkdir(parents=True)
    items, rows, bore = {g: [] for g in ("trang", "den", "cho-servo-trang", "cho-servo-den")}, [], {}
    for n in P.BUY:                                                  # người doa lỗ cầm khối in, không cầm danh sách mua: ghi ở cả hai nơi
        if buy_list.ream(n):
            h, d, _ = buy_list.ream(n)
            bore.setdefault(h, {}).setdefault(d, []).append(n)
    for n in P.PRINT:
        m = read(P.LB / f"stl/{n}.stl")
        t, u = lay(n, m), UP[n]
        p, resin = P.MAN[n], P.RESIN(n)
        for side, code in C[n].items():
            q, w = m.copy(), t.copy()
            if side == "R":
                q.apply_scale([-1, 1, 1])                            # trimesh tự lật chiều tam giác khi định thức âm
                w.apply_scale([-1, 1, 1])
                w.apply_translation(-w.bounds[0])
            q.export(out / f"stl/{code}_{n}_{side}.stl")
            items["cho-servo-" * (n in P.HOLD) + ("trang" if resin == "trắng" else "den")].append((code, w))
            note = [P.EDGE_CASES.get(n, ""), "DOA LỖ sau khi in, trước khi ép chốt: " + ", ".join(f"Ø{buy_list.vn(d)} cho {' và '.join(C[b].get(side) or '/'.join(C[b].values()) for b in L)}" for d, L in sorted(bore[n].items(), reverse=True)) + " (số ước, chưa thử)" if n in bore else "", "in với trục lỗ răng thẳng đứng" if n in orient.UPRIGHT else "", P.CARE.get(n, ""),
                    f"nằm sát {', '.join(P.VN[k] for k in u['cham_servo'])} (dưới 0,35 mm): đo servo thật rồi in thì chắc hơn" if u["cham_servo"] and n not in P.HOLD else ""]
            rows.append(dict(ma=code, ten=P.VN[n], khoi=n, ben=P.side(n, side), nhom=P.GROUP[P.group(n)], nhua=resin, loai_resin=P.resin_kind(n),
                             hoan_thien="Nhựa đen: đánh bóng như kính, không phủ mờ" if n in P.GLASS else P.PAINT[p["colour"]], vung_mau_khac=", ".join(COLOUR[c] for c in COLOUR if c != p["colour"] and c in {v[0] for v in p["paint"].values()}),
                             rong_mm=round(q.extents[0], 1), sau_mm=round(q.extents[1], 1), cao_mm=round(q.extents[2], 1), the_tich_cm3=round(q.volume / 1000, 2), chot_nghieng_do="" if u["chot_nghieng"] is None else int(u["chot_nghieng"]), mat_ngoai_can_do=f"{u['mat_ngoai_can_do'] * 100:.0f} %", mat_ghep_can_do_mm2=u["mat_ghep_can_do_mm2"], trang_thai="CHƯA IN: " + P.HOLD[n] if n in P.HOLD else WAIT, ghi_chu="; ".join(x for x in note if x)))
    info = []
    for g, L in items.items():
        info += [{**i, "nhua": "trắng" if "trang" in g else "đen", "trang_thai": "CHƯA IN: chờ thử servo SG90" if "servo" in g else WAIT} for i in R.plates(L, out / "plates", f"ban-{g}")] if L else []
    where = {c: i["ban"] for i in info for c in i["manh"]}
    table(out / "print-list.csv", [{"ma": r["ma"], "ban_in": where[r["ma"]], **{k: v for k, v in r.items() if k != "ma"}} for r in rows])
    test, trows = test_plates(R, out / "test-pieces")
    buy = buy_list.write(out / "buy-list.csv")
    (out / "plates.json").write_text(json.dumps(dict(may=[R.W, R.D, R.H], may_in=a.printer.replace("\\", "/").split("/")[-1], may_that="Elegoo Saturn 4 Ultra 16K (Danny chốt 25/12/2026)", resin="Jamghe ABS Art Engineer", ghi_chu="giờ in là ước lượng: số lớp × (phơi + 3 s); resin chưa tính giá đỡ (xem supports.csv)",
                                                     in_truoc=test, ban=info), ensure_ascii=False, indent=1), encoding="utf-8")
    for i in test + info:
        print(i["ban"], len(i["manh"]), "mảnh", i["cao_mm"], "mm", i["resin_cm3"], "cm³", i["gio_uoc"], "h ·", i["trang_thai"])
    print(len(rows), "mảnh in,", sum(b["so_luong_robot"] for b in buy), "món mua trong", len(buy), "dòng; resin", round(sum(i["resin_cm3"] for i in info)), "cm³")
    print("lệch kích thước:", [b["khoi"] for b in buy if "LỆCH" in b["ghi_chu"]], "· mảnh thử nửa dưới phải cắt lại:", sum("cắt lại" in r["nguon"] for r in trows))


if __name__ == "__main__":
    main()

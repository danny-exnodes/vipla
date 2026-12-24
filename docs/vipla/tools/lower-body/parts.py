"""Tên, mã số và nhóm của mọi khối VPII Tusker; dùng chung cho bản in, bản vẽ, Blender và video.

Hai bộ, chọn bằng biến môi trường VIPLA_ROBOT: whole-robot (mặc định, cả robot, 305 loại) và lower-body (bộ cũ: hai chân, hông, khung chậu, 140 loại).
Tên và lời của nửa trên nằm ở upper.py.

    "$VIPLA_PY" docs/vipla/tools/lower-body/parts.py      → bổ sung mã cho khối mới, in bảng nhóm và các trường hợp giáp ranh

Mã: chữ nhóm + số. A khung resin · G giáp trắng/vàng · H giáp đen và chi tiết sơn · S servo · CK chi tiết cơ khí mua hoặc gia công.
Bên phải số lẻ, bên trái số chẵn kế tiếp, khối giữa thân một số. Mã nằm trong part-codes.json: đã cấp thì không đổi, khối mới nối tiếp, khối bị bỏ thì số để trống.
Khối đổi nhóm: cấp mã mới bằng tay, mã cũ ghi vào "_retired" ({mã cũ: tên khối}) và không bao giờ cấp lại."""
import csv
import importlib.util
import json
import os
import pathlib
import re

import upper

ROOT = pathlib.Path(__file__).resolve().parents[4]
TUSKER = ROOT / "docs/vipla/armors/Tusker"
SET = os.environ.get("VIPLA_ROBOT", "whole-robot")
WHOLE = SET == "whole-robot"
LB = TUSKER / "vpii-modular" / SET                                  # mẫu của researcher: chỉ đọc
OUT = TUSKER / SET
CACHE = ROOT / "env/cache" / SET / "drawings"
CODES = OUT / "part-codes.json"


def load(name, path):
    """Nạp script cũ dưới tên khác: tools/legs cũng có parts.py và make_print.py."""
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


LEGS = load("legs_parts", ROOT / "docs/vipla/tools/legs/parts.py")
low, PAINT = LEGS.low, {**LEGS.PAINT, "steel": "Nhựa đen: sơn màu thép"}
MAN = {p["name"]: p for p in json.loads((LB / "manifest.json").read_text(encoding="utf-8"))["parts"]}
for _n, _p in MAN.items():
    _p.setdefault("paint", {_n: [_p["colour"], _n]})                 # khối một màu của nửa trên không ghi vùng sơn

VN = {**LEGS.VN, **dict(
    # chân: khối mới so với chân đời 4
    thigh_spear="Mũi giáo sau đùi",
    servo_lock="Then khoá servo gối", horn_cap="Nắp chặn tay quay gối", link_pin="Chốt bậc thanh kéo gối", slide_stop="Kẹp chặn ray trượt", hip_lock="Vòng khoá hông",
    cup_plug_out="Nút khoá lót miệng ống chân, ngoài", cup_plug_in="Nút khoá lót miệng ống chân, trong",
    shin_half_out="Vỏ ống chân, nửa ngoài", shin_half_inn="Vỏ ống chân, nửa trong", shin_front_plate="Tấm giáp trước ống chân", shin_crest="Gờ chữ Y ống chân", calf_spear="Mũi giáo bắp chân",
    collar_half_out="Vòng đen cổ chân, nửa ngoài", collar_half_inn="Vòng đen cổ chân, nửa trong", ankle_ring_out="Vòng che cổ chân, nửa ngoài", ankle_ring_inn="Vòng che cổ chân, nửa trong",
    ankle_ball_pin_upper="Chốt bi tay quay cổ chân trên", ankle_ball_pin_lower="Chốt bi tay quay cổ chân dưới", ball_stud_up="Chốt bi trụ bàn chân, trên", ball_stud_lo="Chốt bi trụ bàn chân, dưới",
    ankle_cup_upper_horn="Chén bi thanh đẩy trên, phía tay quay", ankle_cup_upper_foot="Chén bi thanh đẩy trên, phía bàn chân", ankle_cup_lower_horn="Chén bi thanh đẩy dưới, phía tay quay", ankle_cup_lower_foot="Chén bi thanh đẩy dưới, phía bàn chân",
    sole_pin_1="Chốt giữ đế 1", sole_pin_2="Chốt giữ đế 2", sole_pin_3="Chốt giữ đế 3",
    # hông và khung chậu
    pelvis_frame="Khung chậu", waist_servo="Servo eo STS3032", waist_horn="Tay quay servo eo", waist_key="Then khoá servo eo", stand_tube="Ống vuông giá đỡ", stand_plug="Nút che lỗ giá đỡ",
    roll_servo="Servo nghiêng hông STS3032", roll_cover="Nắp giữ servo nghiêng hông", roll_shaft="Trục nghiêng hông", roll_key="Then chặn trục nghiêng hông", roll_horn="Tay quay nghiêng hông", roll_crank_pin="Chốt tay quay nghiêng hông",
    roll_link="Thanh kéo nghiêng hông", roll_arm_pin="Chốt cần nghiêng hông", bearing_roll_front="Ổ bi trục nghiêng hông, trước", bearing_roll_rear="Ổ bi trục nghiêng hông, sau", spacer_roll="Ống cách ổ bi trục nghiêng hông",
    hip_yoke="Càng hông", pitch_servo="Servo gập hông STS3032", pitch_cover="Nắp giữ servo gập hông", pitch_shaft="Trục gập hông", pitch_horn="Tay quay gập hông", pitch_crank_pin="Chốt tay quay gập hông",
    pitch_link="Thanh kéo gập hông", pitch_arm_pin="Chốt cần gập hông", bearing_pitch_out="Ổ bi trục gập hông, ngoài", bearing_pitch_in="Ổ bi trục gập hông, trong", spacer_pitch="Ống cách ổ bi trục gập hông",
    hip_flange="Mặt bích hông", flange_pin_3="Chốt mặt bích hông 3 mm", flange_pin_2="Chốt mặt bích hông 2 mm",
    hip_drum="Trống hông", buttock_rim="Viền mông", buttock_shell="Vỏ mông", front_cover="Nắp trước khung chậu", rear_plate="Tấm sau khung chậu", belt_liner="Lớp lót đai", belt_white="Đai trắng", belt_gold="Đai vàng",
    crotch_strut="Thanh chống háng", crotch_plate="Tấm háng"), **upper.VN}

GROUP = {"A": "khung", "G": "giáp trắng/vàng", "H": "giáp đen/chi tiết", "S": "servo", "CK": "cơ khí"}
EDGE_CASES = {                                                       # in hay mua chưa hiển nhiên: cách xếp hiện tại và lý do
    "ankle_horn_upper": "in: manifest ghi resin; chân đời 4 mua tay quay kim loại. Răng trong lỗ là giả định, chờ thanh thử răng",
    "ankle_horn_lower": "in: manifest ghi resin; chân đời 4 mua tay quay kim loại. Răng trong lỗ là giả định, chờ thanh thử răng",
    "ankle_hub_out": "in; manifest cho phép thay bằng đồng thau", "ankle_hub_in": "in; manifest cho phép thay bằng đồng thau",
    **dict.fromkeys(("ankle_cup_upper_horn", "ankle_cup_upper_foot", "ankle_cup_lower_horn", "ankle_cup_lower_foot"), "in; manifest cho phép thay bằng POM; thành có chỗ dưới 0,6 mm"),
    "spacer_pitch": "in: ống resin, không phải ống kim loại mua sẵn", "spacer_roll": "in: ống resin, không phải ống kim loại mua sẵn",
    "stand_tube": "mua: thuộc giá đỡ, không theo robot; mẫu chỉ vẽ một đoạn, chiều dài thật ?",
    "stand_plug": "in: chỉ lắp khi robot rời giá đỡ",
    "knee_link": "mua phôi rồi gia công: thép hoặc đồng thau", "roll_link": "mua phôi rồi gia công: thép", "pitch_link": "mua phôi rồi gia công: thép",
    "slide_wire": "mua dây thép rồi uốn theo mẫu", "ankle_rod_upper": "mua dây thép rồi uốn theo mẫu", "ankle_rod_lower": "mua dây thép rồi uốn theo mẫu"}
if WHOLE:
    EDGE_CASES |= upper.EDGE_CASES
CARE = upper.CARE if WHOLE else {}                                   # {khối: điều phải nhớ khi in, rửa, cắt lớp}
HOLD = upper.HOLD if WHOLE else {}                                   # {khối: lý do chưa chốt bản in}


def group(n):
    p = MAN[n]
    if "_servo" in n:
        return "S"
    if p["kind"] == "shell":
        return "G" if p["colour"] in ("white", "gold") else "H"
    return "A" if "resin" in p["what"] else "CK"


def sides(n):
    return ("M",) if MAN[n]["copies"] == 1 else ("R", "L")


def codes():
    """{khối: {"R": mã, "L": mã} hoặc {"M": mã}}; khối chưa có mã thì cấp số kế tiếp của nhóm và ghi vào part-codes.json."""
    C = json.loads(CODES.read_text(encoding="utf-8")) if CODES.exists() else {}
    old = C.pop("_retired", {})                                       # mã đã bỏ: người gọi không thấy, nhưng số vẫn bị chiếm
    used = lambda: [c for q in C.values() for c in q.values()]
    new = [n for n in MAN if n not in C]
    for n in sorted(new, key=lambda n: MAN[n]["copies"] == 1):       # khối đôi trước, khối giữa sau: ít số trống hơn
        g = group(n)
        k = 1 + max((int(c[len(g):]) for c in [*used(), *old] if re.fullmatch(g + r"\d+", c)), default=0)
        k += len(sides(n)) == 2 and k % 2 == 0                       # bên phải phải là số lẻ
        C[n] = {s: f"{g}{k + i}" for i, s in enumerate(sides(n))}
    for n in MAN:
        if tuple(C[n]) != sides(n) or not all(re.fullmatch(group(n) + r"\d+", c) for c in C[n].values()):
            raise SystemExit(f"DỪNG: {n} đã có mã {C[n]} nhưng manifest nay xếp nhóm {group(n)}, bên {sides(n)}: quyết định bằng tay, không tự đổi mã")
    if set(old) & set(used()):
        raise SystemExit(f"DỪNG: mã đã bỏ còn đang dùng: {sorted(set(old) & set(used()))}")
    if new:
        CODES.parent.mkdir(parents=True, exist_ok=True)
        CODES.write_text("{\n" + ",\n".join(f" {json.dumps(n)}: {json.dumps(q)}" for n, q in [*C.items(), *([("_retired", old)] if old else [])]) + "\n}\n", encoding="utf-8")
    return C


PRINT = [n for n in MAN if group(n) in "AGH"]
BUY = [n for n in MAN if group(n) in ("S", "CK")]
RESIN = lambda n: "trắng" if MAN[n]["colour"] in ("white", "gold") else "đen"


def resin_kind(n):
    """Loại resin: theo manifest; manifest nửa trên chỉ ghi "resin" thì theo bảng phân loại vật liệu của bộ này."""
    if "tough resin" in MAN[n]["what"]:
        return "dai, kiểu ABS"
    with open(ROOT / "docs/R&D/print-study/phan-loai-manh.csv", encoding="utf-8-sig") as f:
        return {"R2": "dai, kiểu ABS", "R1": "kiểu ABS"}[next(r["nhom"] for r in csv.DictReader(f) if r["ten"] == n)]


_MESH = {}


def mesh(n):
    """Lưới của khối n ở vị trí lắp (bên trái), đỉnh trùng đã gộp."""
    if n not in _MESH:
        import trimesh
        _MESH[n] = trimesh.load(LB / f"stl/{n}.stl")
        _MESH[n].merge_vertices()
    return _MESH[n]


def side(n, s):
    """Tên bên của một mã: khối đôi theo R/L; khối đơn của đầu và cổ có tên riêng cho hai bên."""
    return {"R": "phải", "L": "trái"}.get(s) or {"l": "trái", "r": "phải"}.get((re.search(r"_([lr])\d?$", n) or " ")[1] if n[:2] in ("h_", "t_") and re.search(r"_([lr])\d?$", n) else "", "giữa")


def texts():
    """Lời của bản vẽ cho bộ đang chọn: texts.py, cộng nửa trên khi làm cả robot."""
    import texts as T
    if WHOLE and not hasattr(T, "WHOLE"):
        n = len(json.loads((LB / "build-order.json").read_text(encoding="utf-8"))["order"])
        plug = next(s for s in T.STEPS if s[1] == [142])
        fix = {"Servo eo": ("Servo eo", [103, 104], None, ["{waist_servo} đi từ trên xuống vào {pelvis_frame}. {waist_horn} chưa gắn: để dành cho công đoạn vòng eo.", "{waist_key} trượt từ phía trước vào, đè tai servo; hai lưỡi bên bấm."]),
               "Đặt lên giá đỡ": ("Đặt lên giá đỡ", [135], None, ["{stand_tube} cắm vào khung chậu từ phía sau đến khi lưỡi lò xo bấm vào lỗ Ø3.", "Mẫu giá đỡ đã duyệt 24/12/2026 nhưng bộ này chưa có bản vẽ giá, chỉ có đầu ống cắm vào khung chậu."])}
        T.STEPS = [fix.get(s[0], s) for s in T.STEPS if s is not plug] + upper.STEPS + [("RỜI GIÁ ĐỠ (chỉ khi cần)", None, None, None), (plug[0], [n + 4], *plug[2:])]
        T.WAY = {**T.WAY, **upper.WAY}
        T.HELD = {**T.HELD, **upper.HELD, "waist_horn": "lồng trên trục răng servo; mặt bích eo và vòng eo giữ"}
        T.MODULE = T.MODULE + upper.MODULE
        T.OPEN = [(a, [x.replace("Cụm bụng chưa có trong bộ này.", "Gỡ theo mục Thân khỏi hông.") for x in b]) for a, b in T.OPEN] + upper.OPEN
        T.WHOLE = True
    return T


def banned():
    """Khối hoặc bước lắp trái quy tắc "không keo, không ốc vít" (mem:decisions/no-glue-no-screws): phải rỗng."""
    pat = re.compile(r"screw|glue|tapp|thread|filler|\bnuts?\b|\bM\d(\.\d)?\b", re.I)
    order = json.loads((LB / "build-order.json").read_text(encoding="utf-8"))["order"]
    clean = lambda t: re.sub("t_waist_filler|t-belly-filler", "", t)   # tên khối và tên nhóm của một tấm nhựa đen, không phải bột trám
    return [n for n, p in MAN.items() if pat.search(clean(n + " " + p["what"]))] + [f"bước lắp: {s['step']}" for s in order if pat.search(clean(json.dumps(s)))]


if __name__ == "__main__":
    from collections import Counter
    C = codes()
    k = Counter(map(group, MAN))
    print(len(MAN), "loại khối,", sum(p["copies"] for p in MAN.values()), "khối cho cả robot;", {f"{g} {GROUP[g]}": v for g, v in k.items()})
    print("in", len(PRINT), "loại =", sum(MAN[n]["copies"] for n in PRINT), "mảnh; mua", len(BUY), "loại =", sum(MAN[n]["copies"] for n in BUY), "món")
    wrong = {"thiếu tên tiếng Việt": [n for n in MAN if n not in VN], "trái quy tắc keo/vít": banned(), "mã trùng": [c for c, v in Counter(c for q in C.values() for c in q.values()).items() if v > 1]}
    if any(wrong.values()):
        raise SystemExit(f"DỪNG: {({k: v for k, v in wrong.items() if v})}")
    print("đủ tên tiếng Việt, không keo không vít, không mã trùng")
    for n, t in EDGE_CASES.items():
        print(" giáp ranh:", "/".join(C[n].values()), n, "→", t)

"""Decide for every kind of part how it is made. Reads parts.json, manifest.json, build-order.json, check.json, measure.json (measure.py, then fit.py).
Writes parts-classes.csv (UTF-8 with BOM, decimal point, 4 decimals for cm3) and totals.json, then tests itself.
R1 resin ABS-like/standard, R2 tough resin, F filament, M1 metal bought ready, M2 metal cut to measure, S servo."""
import os, re, csv, json, math, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../../../.."))
WH = os.path.join(ROOT, "docs/R&D/upper-body/whole"); J = lambda *a: json.load(open(os.path.join(*a), encoding="utf8"))
P = J(HERE, "../parts.json"); G = J(HERE, "measure.json"); MAN = {p["name"]: p for p in J(WH, "out/manifest.json")["parts"]}
SERVO = J(WH, "check.json")["load"]["servos"]

# ---- declared catches: part -> [(hook text, strain)], and who is caught by whom
SNAP = collections.defaultdict(dict)
def walk(o):
    if isinstance(o, dict):
        for s in o.get("snap") or []: SNAP[s["part"]][s["hook"]] = max(s["strain_percent"], SNAP[s["part"]].get(s["hook"], 0))
        for v in o.values(): walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
walk(J(WH, "out/build-order.json"))

# ---- load of each joint, kg cm: at the joint, at the servo, rated (worst of both sides)
L = {}
for k, v in SERVO.items():
    j = k.split(".")[-1]; a = L.setdefault(j, [0, 0, v["rated"]]); a[0] = max(a[0], abs(v["kgcm"])); a[1] = max(a[1], abs(v["servo_kgcm"]))
STALL = {1.5: 4.5, .75: 2.3}                                    # common/sizes.json
N = lambda kgcm, mm: kgcm*98.07/mm                              # force in N at a radius

# ---- what a loaded plastic part does, and the joint whose load it sees
ROLE = {
 "thigh_bone": ("khung đùi: ổ servo gối, lỗ trục gối, nối mặt bích hông", "hip_pitch"), "knee_block": ("khối gối quay trên hai trục thép Ø3", "knee"),
 "carrier_out": ("ổ mù giữ đầu hai trục gối, có móc cài", "knee"), "carrier_in": ("ổ mù giữ đầu hai trục gối, có móc cài", "knee"),
 "shin_bone": ("khung ống chân: ổ của hai servo cổ chân, móc giữ tai servo", "ankle_lower"),
 "ankle_horn_upper": ("tay quay 9.4 mm, 20 răng then hoa in ngay trong lỗ", "ankle_upper"), "ankle_horn_lower": ("tay quay 9.4 mm, 20 răng then hoa in ngay trong lỗ", "ankle_lower"),
 "servo_clamp_top": ("kẹp giữ servo cổ chân trên", "ankle_upper"), "servo_clamp_mid": ("kẹp giữ hai servo cổ chân", "ankle_lower"),
 "ankle_cross": ("khớp chữ thập của cổ chân", "ankle_lower"), "ankle_hub_out": ("bạc lục giác 5.0 quanh trục thép Ø3 của cổ chân", "ankle_lower"), "ankle_hub_in": ("bạc lục giác 5.0 quanh trục thép Ø3 của cổ chân", "ankle_lower"),
 "foot_riser": ("đỡ trọng lượng robot xuống bàn chân, lỗ ép trục và chốt bi", "ankle_lower"), "foot_base": ("đế bàn chân, hốc cài của các mảnh giày", "ankle_lower"),
 "servo_lock": ("khoá servo gối, nhận mô men servo trước khung đùi", "knee"), "horn_cap": ("cầu chặn trước đĩa servo và thanh truyền gối", "knee"), "slide_stop": ("kẹp chặn hai trục trượt", None),
 **{f"ankle_cup_{a}_{b}": ("cốc ôm bi Ø3, miệng 2.90", f"ankle_{a}") for a in ("upper", "lower") for b in ("horn", "foot")},
 "cup_plug_out": ("nút xẻ khoá cốc gối", None), "cup_plug_in": ("nút xẻ khoá cốc gối", None), "hip_lock": ("vòng khoá giữ cả chân, xoay một phần tư", "hip_pitch"),
 "pelvis_frame": ("khung chậu: ổ servo eo và hai servo dang hông, hốc cắm giá đỡ mang cả robot", "hip_roll"), "waist_key": ("then giữ servo eo", "waist_yaw"),
 "roll_cover": ("nắp trượt giữ servo dang hông", "hip_roll"), "roll_key": ("then chặn trục dang hông", None), "hip_yoke": ("càng hông: ổ servo gập và hai cặp ổ bi 684ZZ", "hip_pitch"),
 "pitch_cover": ("nắp trượt giữ servo gập hông", "hip_pitch"), "spacer_pitch": ("ống cách giữa hai ổ bi trục gập hông", None), "spacer_roll": ("ống cách giữa hai ổ bi trục dang hông", None),
 "hip_flange": ("mặt bích đầu ra của hông: ép trục Ø4 và hai chốt mang chân", "hip_pitch"),
 "t_waist_ring": ("vòng giữ mặt bích eo, hai chân gài", "waist_yaw"), "t_abdomen_core": ("khung bụng: ổ servo gập bụng", "crunch"), "t_chest_core": ("khung ngực: ổ hai servo vai, ổ servo cổ, hai tay ôm trục gập bụng", "crunch"),
 "t_drum": ("đĩa gân trang trí quanh vai", None), "t_spine_upper": ("cột sống trang trí", None), "t_spine_lower": ("cột sống trang trí", None), "t_side_rod": ("thanh trang trí", None), "t_side_piston": ("pít tông trang trí", None),
 "a_cap_roller": ("con lăn nhỏ chạy trong rãnh nâng nắp vai", None),
 "a_yoke": ("càng vai: ổ servo dang tay, đỡ đệm vai", "shoulder_pitch"), "a_upper_arm": ("má trước và cổ vòng xoay bắp tay", "shoulder_roll"), "a_upper_rear": ("má sau quay trên ổ trượt nhựa", "shoulder_roll"),
 "a_twist_clip": ("càng gài giữ vòng xoay bắp tay, nấc bấm", None), "a_arm_lower": ("trụ và ổ servo khuỷu", "elbow"), "a_forearm": ("khung cẳng tay: má khuỷu ngoài, ổ servo cổ tay", "elbow"), "a_elbow_cheek": ("má khuỷu trong quay trên ổ trượt nhựa", "elbow"),
 "a_wrist_post": ("trụ cổ tay, then hoa của servo in ngay trong lỗ", "wrist"), "a_hand": ("lõi bàn tay và ngón, bấm lên trụ cổ tay", "wrist"), "a_elbow_hose": ("xi lanh và ống trang trí", None), "a_fore_piston": ("pít tông trang trí, giữ hai thanh thép", None),
 "h_skull": ("khung sọ: ổ servo gật đầu", "neck_pitch"), "h_neck_post": ("đế cổ, má trái", "neck_pitch"), "h_neck_cheek": ("má phải có ngõng trục", "neck_pitch"),
}
for pre, j in (("t_waist", "waist_yaw"), ("t_crunch", "crunch"), ("t_shoulder", "shoulder_pitch"), ("t_neck", "neck_yaw"), ("a_shoulder", "shoulder_pitch"), ("a_roll", "shoulder_roll"), ("a_elbow", "elbow"), ("a_wrist", "wrist"), ("h_pitch", "neck_pitch"), ("h_neck", "neck_yaw")):
    for a, t in (("_flange", "mặt bích đầu ra của servo"), ("_lock_ring", "vòng khoá xoay một phần tư"), ("_ring", "vòng khoá xoay một phần tư"), ("_cover_disc", "đĩa đậy giữ vòng khoá"), ("_disc", "đĩa đậy giữ vòng khoá"), ("_key", "then trượt giữ servo trong ổ"), ("_pin_key", "then giữ trục sau")):
        ROLE.setdefault(pre+a, (t, j))
SPLINE = {p["name"] for p in P if p["kind"] == "frame" and re.search(r"on the spline|teeth in its bore", p["what"]) and "horn 18" not in p["what"]} | {"t_neck_flange"}   # neck flange: set flange_scs, teeth in the resin (common/joints.py)
TURNS = {"a_cap"}                                               # shell that carries pressed hinge pins and a driven groove
COL = dict(white="trắng bóng", carbon="carbon tối", gold="vàng kim", steel="màu thép", gunmetal="xám kim loại", black="đen", light="kim loại sáng", mesh="xám đen nhám")
HOOKVI = [("post into", "chân gài"), ("peg", "chốt xẻ"), ("stud", "chốt xẻ"), ("plug", "nút xẻ"), ("slide over", "hai má bung nhẹ"), ("mouth", "miệng cốc bi"), ("neck", "cổ kẹp dây"), ("arc finger", "ngón cài"), ("tongue", "lưỡi lò xo"), ("finger", "ngón cài"),
          ("arm", "tay lò xo"), ("hook", "móc"), ("leg", "chân gài"), ("bump", "nấc bấm"), ("ring", "vòng hở"), ("halves", "đầu xẻ"), ("post", "chân gài")]

# ---- metal: nominal sizes and what one shop really lists (mecsu.vn dowel pages, saved by the 'metal' study on 24 Dec 2026)
DIA = (1.0, 1.2, 1.5, 1.6, 2.0, 2.5, 3.0, 4.0)
STOCK = {1.0: (3, 4, 5, 6, 8, 10, 12, 16, 20, 25), 1.5: (4, 5, 6, 8, 10, 12, 16, 20, 24, 25), 2.0: (4, 5, 6, 8, 10, 12, 14, 15, 16, 18, 20, 25, 26, 30, 35),
         3.0: (4, 5, 6, 8, 10, 12, 15, 16, 18, 20, 25, 30, 35, 40, 50), 4.0: (5, 6, 8, 10, 12, 14, 15, 16, 18, 20, 24, 25, 30, 35, 40, 45, 50, 60)}
cuts = collections.defaultdict(lambda: [0, [], ""]); special = []

def metal(p, g):
    n, w, c = p["name"], p["what"], p["copies"]
    if "Feetech" in w:
        t = "STS3032" if "STS3032" in w else "SCS0009"
        cut = "cắt cả hai tai sát vỏ" if ("both ears cut" in w or "ears cut off flush" in w and "both" not in w and "upper" not in w) else "cắt một tai trên sát vỏ, giữ tai dưới" if "upper ear cut" in w else ""
        return "S", f"servo Feetech {t}", "mua sẵn" + (f", {cut}" if cut else ", để nguyên"), None, "Không", "servo của khớp; ổ trong khung vẽ theo đúng vỏ này", \
            ("cắt tai là không hoàn tác; đo servo thật và in ổ thử trước khi cắt. " if cut else "") + ("đếm răng và đo then hoa trước khi in các chi tiết có răng" if t == "SCS0009" else "chạy 6 V; ở 4.8 V gối chỉ còn hệ số 1.04")
    if "684ZZ" in w: return "M1", "thép ổ bi", "mua sẵn: ổ bi 684ZZ 4 x 9 x 4", "Ø9.0 x 4.0, lỗ Ø4", "Không", "trục hông quay dưới tải; ổ nhựa sẽ rơ", "trục Ø4 phải là loại h6 hoặc g6, không dùng chốt m6 (quá chặt trong lỗ ổ bi)"
    if re.search(r"horn 18 x 2|aluminium horn", w):
        note = "chốt Ø1.6 ép vào một lỗ có sẵn trên vòng Ø12 của đĩa (giả định lỗ ren M2, lõi khoảng 1.6: đo)" if n in ("roll_horn", "pitch_horn", "knee_horn") else "bốn chốt Ø1.6 xuyên bốn lỗ có sẵn trên vòng Ø12 (giả định lỗ ren M2, lõi khoảng 1.6: đo)" + (", mô hình chưa khoét bốn lỗ này" if n == "waist_horn" else "")
        return "M1", "nhôm hoặc thép (theo servo)", "mua sẵn: đĩa kim loại Ø18 x 2 của STS3032", None, "Không", "truyền mô men servo ra khớp", note + "; mô hình vẽ đĩa hai kiểu (dày 2.0 và 4.5 kể cả moayơ), đo một cái thật trước"
    if "ball 3.0" in w:
        special.append(("chốt bi Ø3, chân trơn Ø1.6, một khối", g["pins"][0]["length"], c, n))
        return "M2", "thép", "tiện theo bản vẽ (hoặc bi xe RC đúng cỡ nếu tìm được)", f"bi Ø3.0, chân Ø1.6, dài {g['pins'][0]['length']:.1f}", "Chưa: nhựa Ø1.6 gãy", "khớp bi của thanh kéo cổ chân, ép vào lỗ 1.55", "chưa tìm nguồn; chỉ giữ bằng ép, có thể tuột dần; bi RC thường có ren hoặc cỡ khác, phải so với bản vẽ"
    if "stepped" in w:
        special.append(("chốt bậc Ø3.0 / Ø1.56", g["pins"][0]["length"], c, n))
        return "M2", "thép tôi", "tiện hoặc mài bậc từ chốt Ø3", f"Ø3.0 / Ø1.56 x {g['pins'][0]['length']:.2f}", "Chưa: nhựa Ø1.56 gãy", f"tay quay gối: thanh truyền kéo {N(L['knee'][1], 6):.0f} N khi giữ, {N(4.5, 6):.0f} N khi servo kẹt", "phần Ø1.56 dài 2 mm; đo lỗ đĩa servo thật rồi mới tiện"
    if "strip" in w:
        t = 1.5 if "1.5" in w else 2.4; o = g["obb"]; special.append((f"thanh truyền dày {t}, {re.search(r'([\d.]+) apart', w)[1]} giữa hai lỗ", o[0], c, n))
        hole = "hai lỗ 3.1" if t == 1.5 else "một lỗ 1.6 và một lỗ 2.0"
        j, r = ("knee", 6) if t == 1.5 else ("hip_roll", 6) if n.startswith("roll") else ("hip_pitch", 6)
        return "M2", "thép không gỉ" + (" hoặc đồng thau, nhuộm đen" if t == 1.5 else ""), f"cắt laser hoặc phay tấm {t} mm, khoan {hole}", f"{o[0]:.1f} x {o[1]:.1f} x {t}", "Không nên: nhựa giãn làm sai góc", f"thanh truyền chịu {N(L[j][1], r):.0f} N khi giữ, {N(4.5, r):.0f} N khi servo kẹt", \
            "lỗ khoan sau khi cắt laser, khoảng cách tâm ± 0.05" if t == 1.5 else "tấm 2.4 không phải cỡ thường gặp: mài từ 2.5 hoặc hỏi builder đổi sang 2.5; lỗ vẽ đúng bằng chốt, khe 0: khoan 1.65 và 2.05"
    if "spring steel" in w:
        d = 1.2 if "1.2" in w else 1.0; q = round(g["volume"]/(math.pi*d*d/4), 1); special.append((f"dây lò xo Ø{d}, uốn hai đầu", q, c, n))
        return "M2", "thép lò xo", f"cắt và uốn dây Ø{d}", f"Ø{d} x {q} (dài duỗi)", "Không", "thanh kéo mảnh, phải đàn hồi", ("hai đầu bẻ vuông chỉ thò khoảng 0.9 mm khỏi dây: uốn dài rồi mài ngắn, uốn tay dễ gãy; khoảng cách bi ± 0.1 vì không có chỗ chỉnh" if d == 1.2 else "đầu dưới uốn chữ Z; làm đồ gá uốn")
    if "square metal tube" in w:
        special.append(("ống vuông 10 x 10 x 1, một lỗ Ø3", g["obb"][0], c, n))
        return "M2", "thép không gỉ hoặc nhôm", "cắt ống vuông, khoan một lỗ Ø3", "10 x 10 x 1, trong mô hình dài 57.9", "Không: ống mang cả robot", "giữ cả robot 1.2 kg", "chiều dài thật chưa có vì giá đỡ chưa thiết kế; mới giả định đoạn cắm"
    q = g["pins"][0]; d = min(DIA, key=lambda x: abs(x-math.sqrt(4*q["volume"]/math.pi/q["length"]))); ln = round(q["length"]*20)/20 if abs(q["length"]*20-round(q["length"]*20)) < .3 else q["length"]
    m = re.search(rf"pin {d:g}(?:\.0)? x ([\d.]+)", w); ln = float(m[1]) if m and abs(float(m[1])-ln) < .08 else ln        # text of the manifest wins over a rounded mesh
    k = c*g["bodies"]; hard = "hardened" in w or d == 1.6 and "wires" in n; ready = d in STOCK and any(abs(ln-s) < .02 for s in STOCK[d])
    role = "trục quay trong ổ bi" if n in ("roll_shaft", "pitch_shaft") else "trục khớp" if re.search(r"knee_pin|ankle_pin|crunch_pin$|link_dowel", n) else "chốt tay quay, tải cắt" if "crank" in n or "arm_pin" in n else "trục trượt" if "slide_rod" in n else \
        "chốt truyền mô men từ đĩa servo sang mặt bích" if "wires" in n else "thanh thép thấy được, trang trí" if re.search(r"strut|fore_rod", n) else "chốt định vị và truyền mô men"
    h6 = n in ("roll_shaft", "pitch_shaft"); tol = "h6 (0 / -0.008)" if h6 else ("± 0.03" if "trang trí" in role else "0 / -0.02") if d in (1.6, 1.2) else "h8 (0 / -0.014 đến -0.018) hoặc m6"
    u = cuts[(d, ln)]; u[0] += k; u[1].append(n); u[2] = "tôi cứng" if hard else u[2]
    near = min((s for s in STOCK.get(d, ()) if s >= ln-.02), default=None)
    note = f"dung sai Ø {tol}, dài +0 / -0.1" + (f"; bộ {g['bodies']} chốt trong một file" if g["bodies"] > 1 else "") + ("; Ø1.6 và Ø1.2 không có trong dãy chốt định vị thường (1; 1.5; 2; 2.5; 3; 4): cắt từ dây" if d in (1.6, 1.2) else "; mua trục trơn mài h6 Ø4 rồi cắt; không dùng chốt m6, quá chặt trong ổ bi 684ZZ" if h6 else "; chốt mua về dài có thể lệch vài phần mười mm: đo và mài" if ready else "" if not near else f"; cách dễ: mua chốt Ø{d:g} x {near} rồi mài ngắn")
    return "M1" if ready else "M2", ("thép tôi hoặc dây đàn piano" if hard else "thép không gỉ hoặc thép chốt"), "mua sẵn: chốt trơn" if ready else "cắt từ thanh hoặc dây trơn, vê mép" if d in (1.6, 1.2) else "cắt từ thanh trơn, vê mép (không ren)", \
        f"Ø{d:g} x {ln:g}" + (f" ({g['bodies']} chốt)" if g["bodies"] > 1 else ""), "Không: nhựa Ø nhỏ gãy", role + (f", đến {N(4.5, 6):.0f} N khi servo kẹt" if "crank" in n else ""), note

UP = {  # plastic now, metal would be better: why, with the load
 "hip_flange": lambda: f"Nên làm nhôm CNC nếu mẫu nhựa rơ: giữ {L['hip_pitch'][0]:.2f} kg cm, khi servo kẹt 9.1 kg cm và 50 N trên chốt; hai chốt và trục chỉ ép trong nhựa",
 "t_crunch_flange": lambda: f"Nên làm nhôm CNC trước tiên: tải lớn nhất {L['crunch'][0]:.2f} kg cm, {N(L['crunch'][0], 17.3):.0f} N mỗi chốt, {N(4.5, 17.3):.0f} N khi servo kẹt; nhựa chịu lực lâu sẽ chùng",
 "ankle_hub_out": lambda: "Nên làm đồng thau (manifest đã cho phép): bạc quay quanh trục thép, thành chỉ 0.9 đến 1.1 mm", "ankle_hub_in": lambda: "Nên làm đồng thau (manifest đã cho phép): bạc quay quanh trục thép, thành chỉ 0.9 đến 1.1 mm",
 "spacer_pitch": lambda: "Được, tốt hơn: nhôm hoặc đồng tiện Ø8.8, lỗ 6.4, dài 9.9", "spacer_roll": lambda: "Được, tốt hơn: nhôm hoặc đồng tiện Ø8.8, lỗ 6.4, dài 13.1",
 **{n: (lambda n=n: f"Dự phòng: ép moayơ của đĩa kèm servo vào tay quay; răng chịu {N(2.3, 1.85):.0f} N khi servo kẹt (9 MPa nếu cả 20 răng ăn, 34 MPa nếu chỉ 5 răng)") for n in ("ankle_horn_upper", "ankle_horn_lower")},
 **{n: (lambda: "Nếu t_crunch_flange bằng nhôm tốt hơn thì làm luôn: bốn loại mặt bích này cùng kích thước, một bản vẽ") for n in ("t_waist_flange", "t_shoulder_flange", "a_roll_flange")},
 **{f"ankle_cup_{a}_{b}": (lambda: "Được: POM (manifest cho phép) hoặc đầu khớp bi Ø3 của xe RC nếu vừa bi và vừa dây 1.2; không FDM") for a in ("upper", "lower") for b in ("horn", "foot")},
 "t_sternum_pin": lambda: "Được: thanh đồng thau Ø2.5 đánh bóng, đẹp hơn sơn (mô hình Ø2.6)",
}
ELBOW = "Dự phòng: ép moayơ của đĩa kèm servo vào lỗ, vì răng in chưa thử"

def plastic(p, g):
    n, w, frame = p["name"], p["what"], p["kind"] == "frame"; hooks = SNAP.get(n, {}); st = max(hooks.values(), default=0)
    press = bool(re.search(r"press peg|crush rib", w)); slides = "slides on two steel rods" in w; moving = slides or n in TURNS; big = max(g["obb"]); w8, w6, g8 = g["wall_under_0.8"], g["wall_under_0.6"], g["gap_under_0.8"]
    kinds = []
    for h in hooks:
        v = next((b for a, b in HOOKVI if a in h), "ngàm"); kinds += [v] if v not in kinds else []
    # ---- class
    fdm = not hooks and not press and not frame and not moving and w8 <= 2 and g8 <= .5 and big >= 30 and g.get("fit_under_0.1", 99) <= 10 and "tongue" not in w
    cl = "F" if fdm else "R2" if hooks or frame or moving else "R1"
    # ---- reason
    why = []
    if hooks: why.append(f"có {' và '.join(kinds)} uốn đến {st:g} %")
    if slides: why.append("trượt trên hai trục thép, dây kéo cài vào")
    if n in TURNS: why.append("quay trên hai chốt thép ép vào tai, có rãnh để tay nâng")
    if n in ROLE: t, j = ROLE[n]; why.append(t + (f"; tải khớp {L[j][0]:.2f} kg cm, servo chịu {L[j][1]:.2f} trên định mức {L[j][2]:g}" if j and L[j][0] >= .05 else "; tải tĩnh rất nhỏ" if j else ""))
    if cl == "R1": why.append("chốt ép có gân, không uốn" if press else "bị mảnh khác nhốt, không có ngàm riêng, không chịu lực servo")
    if cl == "F": why.append(f"bị mảnh khác nhốt, không chốt, không ngàm, không chịu servo; chỉ {g['fit_under_0.1']:g} % mặt nằm sát mảnh khác dưới 0.1 mm")
    why.append(f"thành dưới 0.8 mm: {w8:g} %, dưới 1.2 mm: {g['wall_under_1.2']:g} % bề mặt" + (f"; khe hẹp nhất {g['gap_min']:g} mm" if g["gap_min"] and g["gap_min"] >= .1 and g8 >= .5 else ""))
    why.append(f"{'thấy rõ' if g['seen_mm2_best_view'] >= 250 else 'thấy một phần' if g['seen_mm2_best_view'] >= 40 else 'gần như khuất'} khi đứng thẳng ({g['seen_mm2_best_view']:.0f} mm2)")
    # ---- can it be changed
    if n in UP: ch = UP[n]()
    elif n in SPLINE: ch = ELBOW
    elif cl == "F": ch = "Có: in resin R1 cùng bàn với các mảnh khác; đẹp và khít hơn, không cần chỉnh lỗ"
    elif cl == "R1" and big >= 25 and w6 <= 1.5 and g["fit_under_0.1"] <= 10:
        nz = "0.4 hoặc 0.2 mm" if w8 <= 2 else "0.2 mm"
        ch = f"FDM được nhưng kém: đầu {nz}, PETG hoặc ABS, lớp 0.1. Xấu đi: thấy vân lớp, phải trét và chà" + ("; gân ép 0.05 mm không ra đúng, phải chỉnh tay từng chốt" if press else "; khe 0.3 mm tới mảnh chạy dễ bị cạ" if n == "knee_skirt" else "; mép mỏng bị sứt")
    elif cl == "R2" and frame and not (hooks and w8 > 3) and w8 <= 2.7 and big >= 40: ch = "FDM chỉ để thử hình và lắp khô: đầu 0.2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0.02 đến 0.1 mm"
    elif cl == "R1": ch = "Không nên FDM: " + ("mảnh quá nhỏ" if big < 25 else "nhiều thành dưới 0.6 mm hoặc mặt lắp sát dưới 0.1 mm")
    else: ch = "Không FDM: " + (f"{kinds[0]}, độ ngàm chỉ khoảng 0.1 đến 0.3 mm, và gãy theo lớp" if hooks else "lỗ và ổ cần 0.02 đến 0.1 mm")
    # ---- material, way, remarks
    mat = "nhựa sợi PETG hoặc ABS, đen" if cl == "F" else "resin dai, giãn đứt từ 20 % (tough hoặc ABS-like dai)" if cl == "R2" else "resin ABS-like, không dùng loại thường: chốt sẽ gãy" if press or re.search(r"snap|split peg|button|tongue|fork", w) else "resin ABS-like hoặc loại thường"
    dark = p["colour"] in ("black", "mesh"); paint = "in màu đen, không cần sơn" if dark else f"sơn {COL[p['colour']]}" if g["seen_mm2_best_view"] >= 10 else "khuất, không cần sơn"
    how = f"FDM đầu 0.4 mm, lớp 0.12 đến 0.16, 3 đường viền; {paint}" if cl == "F" else f"MSLA lớp {'0.03' if n in SPLINE else '0.05'} mm; {paint}"
    note = []
    if st >= 3: note.append(f"uốn {st:g} %, sát giới hạn 4 %: in mẫu thử trước, ít tháo")
    if hooks and any(k in ("chốt xẻ", "nút xẻ") for k in kinds): note.append("đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp")
    if press: note.append("gân ép chùng dần, thử một chốt trước")
    if cl == "F": note.append("bù kích thước ngang khoảng -0.1 mm khi cắt lớp, lắp thử trước" + ("; tấm dày khoảng 1 mm, in nằm và đặc; đo ba gờ khoá chốt thép" if n == "sole_welt" else "; ruột rỗng, cần giá đỡ bên trong" if n == "foot_core" else ""))
    if n in SPLINE: note.append("răng then hoa là giả định: in spline-test-bar trước")
    if n == "shin_bone": note.append("tính tay: 69 MPa khi servo hông kẹt và chân bị bẻ ngang, resin dai giả định gãy ở 35 đến 45: phải giới hạn mô men bằng phần mềm")
    if n == "servo_lock": note.append("mép chịu 7 đến 13 N khi giữ, 28 đến 55 N khi servo kẹt")
    if n in ("a_upper_rear", "a_elbow_cheek", "a_roll_key", "a_elbow_key", "h_neck_cheek"): note.append("nhựa cọ nhựa: bôi mỡ PTFE")
    if n.startswith("spacer"): note.append("mặt đầu chỉ nên tì lên vòng ngoài của ổ bi: đo ổ bi thật")
    if n in ("hip_flange", "pelvis_frame", "hip_yoke"): note.append({"hip_flange": "doa lỗ 3.98, 2.98 và 1.98 trước khi ép chốt", "pelvis_frame": "doa lỗ trục 3.98 trước khi ép", "hip_yoke": "doa lỗ chốt 1.98 trước khi ép"}[n])
    if g["wall_p2"] is not None and g["wall_p2"] < .3: note.append(f"có chỗ mỏng còn {g['wall_p2']:g} mm (ngưỡng 2 % mỏng nhất): báo builder xem lại")
    if g["bodies"] > 1: note.append("file có vài mẩu lưới rời gần như bằng 0: cho phần mềm cắt lớp sửa")
    return cl, mat, how, " x ".join(f"{x:.1f}" for x in g["obb"]), ch, "; ".join(why), "; ".join(note)

rows = []
for p in P:
    g = G[p["name"]]; cl, mat, how, size, ch, why, note = (plastic if "resin" in p["what"] else metal)(p, g)
    rows.append(dict(ten=p["name"], so_luong=p["copies"], cum=p["module"], nhom=cl, vat_lieu=mat, cach_lam=how, kich_thuoc_mm=size or " x ".join(f"{x:.1f}" for x in g["obb"]), the_tich_cm3=f"{p['volume_mm3']/1000:.4f}",
                     mau=f"{COL[p['colour']]} ({p['colour']})", thay_duoc_khong=ch, ly_do=why, luu_y=note))
OUTF = os.path.join(HERE, "parts-classes.csv")
with open(OUTF, "w", encoding="utf-8-sig", newline="") as f:
    c = csv.DictWriter(f, list(rows[0])); c.writeheader(); c.writerows(rows)

# ---- test on the written file
raw = open(OUTF, "rb").read(3); B = list(csv.DictReader(open(OUTF, encoding="utf-8-sig", newline="")))
assert raw == b"\xef\xbb\xbf" and list(B[0]) == "ten so_luong cum nhom vat_lieu cach_lam kich_thuoc_mm the_tich_cm3 mau thay_duoc_khong ly_do luu_y".split()
NK, NP = len(MAN), sum(p["copies"] for p in MAN.values()); assert len(B) == NK and sum(int(r["so_luong"]) for r in B) == NP
assert [r["ten"] for r in B] == [p["name"] for p in P] and len({r["ten"] for r in B}) == NK and {r["ten"] for r in B} == set(MAN)
assert all(int(r["so_luong"]) == MAN[r["ten"]]["copies"] for r in B)
assert all(r["nhom"] in ("R1", "R2", "F", "M1", "M2", "S") and r["vat_lieu"] and r["cach_lam"] and r["ly_do"] and r["thay_duoc_khong"] for r in B)
assert sum(r["nhom"] in ("R1", "R2", "F") for r in B) == sum("resin" in p["what"] for p in P)
assert all(abs(G[p["name"]]["volume"]-p["volume_mm3"]) <= max(.006*p["volume_mm3"], .2) for p in P), "STL changed since parts.json"
assert all(p["name"] in ROLE for p in P if p["kind"] == "frame" and "resin" in p["what"]), [p["name"] for p in P if p["kind"] == "frame" and "resin" in p["what"] and p["name"] not in ROLE]
assert all(r["nhom"] == "R2" for r in B if r["ten"] in SNAP and "resin" in MAN[r["ten"]]["what"])
print(f"test ok: {NK} kinds, {NP} pieces, names identical to parts.json and manifest.json")

# ---- totals
T = {}
for k in ("R1", "R2", "F", "M1", "M2", "S"):
    q = [r for r in B if r["nhom"] == k]; v = sum(int(r["so_luong"])*float(r["the_tich_cm3"]) for r in q); T[k] = dict(kinds=len(q), pieces=sum(int(r["so_luong"]) for r in q), cm3=round(v, 1))
    if k[0] == "R": T[k]["ml_30"], T[k]["ml_40"] = round(v*1.3), round(v*1.4)
T["bodies"] = sum(p["copies"]*G[p["name"]]["bodies"] for p in P if "wires" in p["name"]) + sum(p["copies"] for p in P if "wires" not in p["name"])
T["resin_by_colour_cm3"] = {k: round(sum(p["copies"]*p["volume_mm3"] for p, r in zip(P, B) if p["colour"] == k and r["nhom"][0] == "R")/1000, 1) for k in COL}
T["servo"] = {t: dict(total=sum(p["copies"] for p in P if t in p["what"]), cut={p["name"]: p["copies"] for p in P if t in p["what"] and "cut off" in p["what"]}) for t in ("STS3032", "SCS0009")}
T["cuts"] = [dict(d=k[0], length=k[1], count=v[0], hard=v[2], parts=v[1], next_stock=min((s for s in STOCK.get(k[0], ()) if s >= k[1]-.02), default=None)) for k, v in sorted(cuts.items())]
T["bar_mm"] = {str(d): round(1.1*sum(c["count"]*(c["length"]+1.5) for c in T["cuts"] if c["d"] == d)) for d in sorted({c["d"] for c in T["cuts"]})}   # 1.5 mm per cut, 10 % spare
T["special"] = [dict(what=a, length=b, count=c, part=n) for a, b, c, n in special]; T["spline"] = sorted(SPLINE)
T["thin_skin"] = [r["ten"] for r in B if "có chỗ mỏng còn" in r["luu_y"]]; T["strain_3_up"] = [r["ten"] for r in B if "sát giới hạn 4 %" in r["luu_y"]]; T["with_catch"] = [sum(r["ten"] in SNAP and r["nhom"][0] == "R" for r in B), sum(int(r["so_luong"]) for r in B if r["ten"] in SNAP and r["nhom"][0] == "R")]
T["R2_by_kind"] = {k: [sum(1 for p, r in zip(P, B) if r["nhom"] == "R2" and p["kind"] == k), sum(p["copies"] for p, r in zip(P, B) if r["nhom"] == "R2" and p["kind"] == k), round(sum(p["copies"]*p["volume_mm3"] for p, r in zip(P, B) if r["nhom"] == "R2" and p["kind"] == k)/1000, 1)] for k in ("shell", "frame")}
T["F"]["parts"] = [r["ten"] for r in B if r["nhom"] == "F"]; T["R1"]["parts"] = [r["ten"] for r in B if r["nhom"] == "R1"]
T["fdm_thinkable"] = [r["ten"] for r in B if r["thay_duoc_khong"].startswith("FDM được")]; T["fdm_mockup"] = [r["ten"] for r in B if r["thay_duoc_khong"].startswith("FDM chỉ")]
json.dump(T, open(os.path.join(HERE, "totals.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1); print(json.dumps(T, ensure_ascii=False, indent=None))

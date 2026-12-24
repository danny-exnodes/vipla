"""Bước 2: áp dụng các sửa đổi của lượt kiểm chéo (24/12/2026) lên parts-classes.csv, bằng mã, không sửa tay.
Đọc: parts-classes.csv, khe-hep.txt (đầu ra của slit.py), ../parts.json, manifest.json.
Ghi: ../phan-loai-manh.csv, ../phan-loai-manh.md, tong.json. Sau đó tự kiểm số loại và số mảnh theo manifest.
Mỗi phép thay chữ phải tìm thấy chữ cũ, nếu không thì dừng."""
import os, re, csv, json, collections
H = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(H); ROOT = os.path.abspath(os.path.join(H, "../../../.."))
WH = os.path.join(ROOT, "docs/R&D/upper-body/whole/out")
P = json.load(open(os.path.join(UP, "parts.json"), encoding="utf8")); MAN = {p["name"]: p for p in json.load(open(os.path.join(WH, "manifest.json"), encoding="utf8"))["parts"]}
rows = list(csv.DictReader(open(os.path.join(H, "parts-classes.csv"), encoding="utf-8-sig", newline=""))); R = {r["ten"]: r for r in rows}
OLD = {r["ten"]: r["nhom"] for r in rows}; log = []

DAI = "resin dai, giãn đứt từ 20 % (tough hoặc ABS-like dai)"
def swap(n, col, a, b):
    assert a in R[n][col], (n, col, a); R[n][col] = R[n][col].replace(a, b)
def note(n, t): R[n]["luu_y"] = "; ".join(x for x in (R[n]["luu_y"], t) if x)
def reclass(n, cl, mat, why, no_fdm, drop=()):
    r = R[n]; assert r["nhom"] != cl; old = r["nhom"]
    paint = r["cach_lam"].split("; ")[-1]; assert re.match(r"in màu|sơn|khuất", paint), paint
    keep = [s for s in r["ly_do"].split("; ") if s.startswith(("thành dưới", "thấy", "gần như"))]; assert len(keep) >= 2
    r.update(nhom=cl, vat_lieu=mat, cach_lam="MSLA lớp 0.05 mm; "+paint, thay_duoc_khong=no_fdm, ly_do="; ".join([why]+keep))
    r["luu_y"] = "; ".join(s for s in r["luu_y"].split("; ") if s and not s.startswith(tuple(drop)))
    log.append((n, old, cl)); note(n, f"đổi từ {old} sang {cl} sau lượt kiểm chéo")

# ---- đổi nhóm: bốn mảnh người kiểm kết luận là sai
F_NOTES = ("bù kích thước", "tấm dày", "ruột rỗng")
reclass("sole_welt", "R2", DAI, "tấm cong dày khoảng 1.05 mm; năm chốt xẻ của sole_outsole (uốn đến 3.67 %) phải xuyên qua để bấm vào foot_base; 77 % mặt chỉ cách mảnh bên 0.10 đến 0.12 mm",
        "Không FDM: bậc của lớp in sợi lớn hơn khe, năm chốt đế sẽ không bấm được", F_NOTES)
reclass("foot_core", "R2", DAI, "vỏ hở dày khoảng 1.35 mm, nhiều cầu hẹp, nằm cách bảy mảnh bên 0.10 đến 0.15 mm", "Không FDM: vỏ cong nhìn thấy, phải đỡ bên trong, để lại vết và vân lớp", F_NOTES)
reclass("hip_well", "R1", "resin ABS-like (dùng luôn resin dai cũng được)", "vòng mỏng 1.2 đến 1.5 mm, sáu then nhỏ bên trong, cách mảnh bên 0.10 đến 0.17 mm; không có ngàm riêng, không chịu lực servo",
        "Không nên FDM: phải mài thử từng cái, mà mỗi cái chỉ 0.96 cm3", F_NOTES)
note("hip_well", "thứ tự lắp cho thấy chạm nhẹ với thigh_bone (0.05 mm3): thử khi lắp")
reclass("belt_liner", "R2", DAI, "dải chữ C dày khoảng 1.2 mm, nhận sáu chốt xẻ của belt_white và belt_gold (uốn 2.67 đến 3.16 %)", "Không FDM: lỗ nhận chốt bấm sẽ nứt theo lớp")
# ---- đổi nhóm theo đánh giá của người kiểm: mảnh dài, đầu mỏng, hoặc nhận chốt bấm
for n, w in {"thigh_carbon_front": "móc dài 126 mm, thành 1.2 mm", "arch_side_in": "đầu mỏng, có lỗ chốt hở ra mép, nhận chốt uốn 3.43 %", "arch_side_out": "đầu mỏng, có lỗ chốt hở ra mép, nhận chốt uốn 3.43 %",
             "collar_half_out": "nửa vòng có cổ hẹp ở đầu", "collar_half_inn": "nửa vòng có cổ hẹp ở đầu", "hip_drum": "có một thanh mảnh để hở"}.items():
    reclass(n, "R2", DAI, w+"; không có ngàm riêng, nhưng dễ gãy nếu nhựa giòn", "Không FDM: phần mảnh gãy theo lớp")

# ---- sửa lời ghi, nhóm giữ nguyên
for n in ("thigh_gold", "knee_hub_in"):
    assert R[n]["thay_duoc_khong"].startswith("FDM được"); R[n]["thay_duoc_khong"] = "Không nên FDM: chỉ giữ bằng một chốt Ø2, chốt này gãy theo lớp"
R["t_sternum_pin"]["thay_duoc_khong"] = "Được: tiện đồng thau theo bản vẽ, thân Ø2.6, hai đầu Ø1.5 dài khoảng 1.5, tổng 16.7. Thanh trơn Ø2.5 không lắp được"
for n, a in (("ankle_rod_upper", 90), ("ankle_rod_lower", 94), ("slide_wire", 34)): note(n, f"1 cái bên trái và 1 cái bên phải, đối xứng gương; hai đầu uốn lệch hướng nhau khoảng {a} độ")
swap("hip_flange", "thay_duoc_khong", "Nên làm nhôm CNC nếu mẫu nhựa rơ:", "Nên làm nhôm phay CNC (thứ tự 2):"); note("hip_flange", "trái và phải đối xứng gương: đặt phay hai bản vẽ, mỗi bên một cái")
swap("t_crunch_flange", "thay_duoc_khong", "Nên làm nhôm CNC trước tiên:", "Có thể làm nhôm phay CNC (thứ tự 4), để chống chùng; không chữa được việc servo gập bụng quá tải:")
for n in ("ankle_hub_out", "ankle_hub_in"):
    swap(n, "thay_duoc_khong", "Nên làm đồng thau (manifest đã cho phép):", "Nên làm đồng thau (thứ tự 1, bản kê mảnh đã cho phép):"); note(n, "rãnh nhận chốt xẻ nằm trong lỗ 3.1, chỗ đó thành còn khoảng 0.7 mm: hỏi xưởng có tiện được không")
for n in ("spacer_pitch", "spacer_roll"): swap(n, "thay_duoc_khong", "Được, tốt hơn:", "Nên làm (thứ tự 3):")
note("thigh_bone", "tính tay: tấm hông chịu khoảng 43 MPa khi servo dang hông kẹt, 6 MPa khi giữ; resin dai giả định gãy ở 35 đến 45: phải giới hạn mô men bằng phần mềm")
swap("shin_bone", "luu_y", "tính tay: 69 MPa khi servo hông kẹt và chân bị bẻ ngang", "khi servo hông kẹt và chân bị bẻ ngang: báo cáo cũ tính 69 MPa, người kiểm tính tay 19 đến 39 MPa")
note("hip_yoke", "ổ bi vẽ 9.03 cho ổ bi 9.00: in thử, doa nhẹ nếu chặt, không ép mạnh")
note("a_blade_low", "ruột rỗng, hở hai đầu: rửa sạch resin bên trong"); note("a_blade_tip", "ruột rỗng, hở ở đầu nối: rửa sạch resin bên trong")
NK, NP = len(MAN), sum(p["copies"] for p in MAN.values())
HORN = [n for n, r in R.items() if "đĩa kim loại Ø18" in r["cach_lam"]]; assert sum(int(R[n]["so_luong"]) for n in HORN) == 12
for n in HORN:
    swap(n, "luu_y", "(giả định lỗ ren M2, lõi khoảng 1.6: đo)", "(lỗ ren M2, lõi khoảng 1.57 đến 1.68: thử chốt 1.6 trên đĩa thật)")
    swap(n, "luu_y", "mô hình vẽ đĩa hai kiểu (dày 2.0 và 4.5 kể cả moayơ), đo một cái thật trước", "bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4.5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4.95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không")
SPL = [n for n, r in R.items() if "đĩa kèm servo" in r["thay_duoc_khong"]]; assert set(SPL) == set(json.load(open(os.path.join(H, "totals.json"), encoding="utf8"))["spline"])
for n in SPL: swap(n, "thay_duoc_khong", "đĩa kèm servo", "một đĩa 20 răng mua riêng"); note(n, "tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa")
swap("pitch_arm_pin", "kich_thuoc_mm", "Ø2 x 5.5", "Ø2 x 5.45")
for n in ("roll_shaft", "pitch_shaft"):
    swap(n, "luu_y", "mua trục trơn mài h6 Ø4 rồi cắt", "tốt nhất là trục mài h6, chưa thấy nơi bán; cách dễ: mua chốt inox h8 Ø4 x 35 rồi cắt, có thể lỏng trong ổ bi tới khoảng 0.02")
note("t_crunch_servo", "tải lớn nhất 2.23 kg cm, vượt định mức lâu dài 1.5: cân nhắc HL-3606-C001 cùng kích thước, và giới hạn tư thế bằng phần mềm")
swap("ankle_servo_upper", "luu_y", "cắt tai là không hoàn tác", "cắt tai là không hoàn tác và mất bảo hành"); swap("ankle_servo_lower", "luu_y", "cắt tai là không hoàn tác", "cắt tai là không hoàn tác và mất bảo hành"); swap("a_wrist_servo", "luu_y", "cắt tai là không hoàn tác", "cắt tai là không hoàn tác và mất bảo hành")

# ---- khe rất hẹp bên trong một mảnh (dưới 0.15 mm), đo lại bằng slit.py
SLIT = {}
for ln in open(os.path.join(H, "khe-hep.txt"), encoding="utf8"):
    m = re.match(r"(\w+) (R1|R2|F) ([\d.]+) ([\d.]+) ", ln)
    if m and float(m[4]) >= 4.5: SLIT[m[1]] = float(m[4])
for n, a in SLIT.items(): note(n, f"KHE HẸP dưới 0.15 mm trong mảnh, khoảng {a:.0f} mm2: dễ dính kín hoặc giữ resin lỏng; builder bịt lại hoặc mở ít nhất 0.3 mm")

# ---- ghi và tự kiểm trên tệp đã ghi
OUT = os.path.join(UP, "phan-loai-manh.csv")
with open(OUT, "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
B = list(csv.DictReader(open(OUT, encoding="utf-8-sig", newline="")))
assert open(OUT, "rb").read(3) == b"\xef\xbb\xbf" and len(B) == NK and sum(int(r["so_luong"]) for r in B) == NP
assert [r["ten"] for r in B] == [p["name"] for p in P] and {r["ten"] for r in B} == set(MAN) and len(set(MAN)) == NK
assert all(int(r["so_luong"]) == p["copies"] == MAN[r["ten"]]["copies"] and abs(float(r["the_tich_cm3"])*1000-p["volume_mm3"]) < .11 for r, p in zip(B, P))
KL = ("R1", "R2", "F", "M1", "M2", "S"); assert all(r["nhom"] in KL and all(r[c] for c in ("vat_lieu", "cach_lam", "ly_do", "thay_duoc_khong", "kich_thuoc_mm")) for r in B)
assert {n for n in R if R[n]["nhom"] != OLD[n]} == {l[0] for l in log} and len(log) == 10
v = lambda r: int(r["so_luong"])*float(r["the_tich_cm3"])
T = {k: dict(loai=sum(r["nhom"] == k for r in B), manh=sum(int(r["so_luong"]) for r in B if r["nhom"] == k), cm3=round(sum(v(r) for r in B if r["nhom"] == k), 1)) for k in KL}
assert T["F"]["loai"] == 0, T
nhua = [r for r in B if r["nhom"][0] == "R"]; net = sum(map(v, nhua)); NN, NM = len(nhua), sum(int(r["so_luong"]) for r in nhua); assert NN == sum("resin" in p["what"] for p in P)
T["nhua"] = dict(loai=NN, manh=NM, cm3=round(net, 1), ml_them_30=round(net*1.3), ml_them_40=round(net*1.4))
mau = collections.Counter()
for r in nhua: mau[r["mau"]] += v(r)
T["mau_cm3"] = {k: round(x, 1) for k, x in mau.most_common()}
leg = [r for r in nhua if r["cum"] == "leg"]; assert all(int(r["so_luong"]) == 2 for r in B if r["cum"] == "leg")
T["mot_chan"] = dict(loai_nhua=len(leg), manh_nhua=len(leg), cm3=round(sum(map(v, leg))/2, 1), kim_loai=sum(r["cum"] == "leg" and r["nhom"][0] == "M" for r in B), servo=sum(r["cum"] == "leg" and r["nhom"] == "S" for r in B))
T["doi_nhom"] = log; T["khe_hep_mm2"] = SLIT; T["fdm_nhung_kem"] = [r["ten"] for r in B if r["thay_duoc_khong"].startswith("FDM được")]; T["chi_thu_hinh"] = [r["ten"] for r in B if r["thay_duoc_khong"].startswith("FDM chỉ")]
json.dump(T, open(os.path.join(H, "tong.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)

# ---- bảng đọc được: mỗi nhóm một bảng
CUM = dict(leg="chân", hip="hông", torso="thân", arm="tay", head="đầu", stand="giá đỡ"); assert {r["cum"] for r in B} <= set(CUM), {r["cum"] for r in B}
TEN = dict(R1="Resin ABS-like (R1)", R2="Resin dai (R2)", F="In sợi nhựa (F)", M1="Kim loại mua sẵn (M1)", M2="Kim loại phải gia công (M2)", S="Servo (S)")
GIAI = dict(R1="Mảnh không uốn, không chịu lực servo. Resin ABS-like là đủ. Nếu chỉ dùng một loại resin thì in các mảnh này bằng resin dai luôn.",
 R2="Mảnh có chốt xẻ, lưỡi lò xo, móc, vòng khoá, ổ servo, hoặc mảnh dài và mỏng. Cần resin dai: kéo giãn từ 20 % mới đứt.",
 F="Không có mảnh nào. Ba mảnh trước đây xếp vào nhóm này (foot_core, sole_welt, hip_well) đã chuyển sang resin sau khi đo lại khe hở.",
 M1="Mua về dùng ngay, hoặc chỉ mài lại đầu.", M2="Phải cắt, uốn, khoan hoặc tiện theo kích thước.", S="22 servo, trong đó 6 cái SCS0009 phải cắt tai (không phải 8).")
vn = lambda s: re.sub(r"(?<=\d)\.(?=\d)", ",", s).replace("|", "/")
L = [f"# Phân loại {NK} loại mảnh theo cách làm", "", "Bảng này do mã tạo ra từ [`phan-loai-manh.csv`](phan-loai-manh.csv) (`scripts/sua_phan_loai.py`), không sửa tay. Số liệu lấy từ mô hình máy tính ngày 24/12/2026. **Chưa in mảnh nào.** Giải thích từ và lời khuyên: [báo cáo 19](../19-in-vat-lieu-nha-cung-cap.md).", "",
     "MSLA là cách in resin bằng màn hình. FDM là cách in sợi nhựa. Kích thước là khối bao nhỏ nhất, đơn vị mm. Thể tích là của một mảnh, chưa tính giá đỡ.", "",
     "| Nhóm | Số loại | Số mảnh | Thể tích cả robot (cm3) |", "|---|---|---|---|"]
L += [f"| {TEN[k]} | {T[k]['loai']} | {T[k]['manh']} | {vn(str(T[k]['cm3']))} |" for k in KL] + [f"| **Cộng** | **{len(B)}** | **{sum(int(r['so_luong']) for r in B)}** | |", "",
     f"File trong thư mục `stl` chỉ có một bên. Mảnh có 2 bản ở chân, hông, tay thường là một trái, một phải: bên kia phải lật gương.", "",
     "Mười loại mảnh đổi nhóm sau lượt kiểm chéo: " + ", ".join(f"`{a}` ({b} sang {c})" for a, b, c in log) + ".", "",
     (f"{len(SLIT)} loại mảnh có khe rất hẹp bên trong, cần builder xem: " + ", ".join(f"`{n}` {a:.0f} mm2" for n, a in SLIT.items()) + "." if SLIT else "Không còn mảnh nào có khe hẹp dưới 0,15 mm bên trong rộng từ 4,5 mm2 trở lên."), ""]
for k in KL:
    q = [r for r in B if r["nhom"] == k]; L += [f"## {TEN[k]}: {len(q)} loại, {T[k]['manh']} mảnh", "", GIAI[k], ""]
    if not q: continue
    L += ["| Mảnh | Số | Cụm | Kích thước (mm) | cm3 | Cách làm | Đổi vật liệu được không | Lưu ý |" if k[0] == "R" else "| Mảnh | Số | Cụm | Kích thước (mm) | Vật liệu | Cách làm | Lưu ý |", "|---|---|---|---|---|---|---|" + ("---|" if k[0] == "R" else "")]
    for r in q:
        a = [f"`{r['ten']}`", r["so_luong"], CUM[r["cum"]], vn(r["kich_thuoc_mm"])]
        L.append("| " + " | ".join(a + ([vn(f"{float(r['the_tich_cm3']):.2f}"), vn(r["cach_lam"]), vn(r["thay_duoc_khong"]), vn(r["luu_y"])] if k[0] == "R" else [vn(r["vat_lieu"]), vn(r["cach_lam"]), vn(r["luu_y"])])) + " |")
    L.append("")
MD = os.path.join(UP, "phan-loai-manh.md"); open(MD, "w", encoding="utf8", newline="\n").write("\n".join(L))
t = open(MD, encoding="utf8").read(); assert len(re.findall(r"^\| `\w+` \| \d+ \|", t, re.M)) == NK and sum(int(x) for x in re.findall(r"^\| `\w+` \| (\d+) \|", t, re.M)) == NP
print(f"Đạt: {NK} loại, {NP} mảnh, tên trùng parts.json và manifest.json"); print(json.dumps({k: T[k] for k in T if k not in ("doi_nhom",)}, ensure_ascii=False))

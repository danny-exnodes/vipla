"""Bước 3: danh sách mua kim loại và servo, tạo từ ../phan-loai-manh.csv. Ghi ../mua-kim-loai-servo.csv và tien.json.
Giá trong file này là giá sáng 24/12/2026. Giá mới nằm ở bảng trên Drive: chạy file này xong phải chạy dong_bo_tu_drive.py.
Dòng "mua" là món phải mua; dòng "cắt" là chốt cắt ra từ một gói đã mua (không tính tiền lần nữa); dòng "nâng cấp" là mảnh nhựa nên đổi sang kim loại.
Tự kiểm: mỗi mảnh nhóm M1, M2, S có mặt đúng một lần; số lượng khớp; gói mua đủ cho mọi chốt; giá có trên bản lưu trang web."""
import os, re, csv, json, math
from cua_hang import kiem, NGAY
H = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(H)
B = {r["ten"]: r for r in csv.DictReader(open(os.path.join(UP, "phan-loai-manh.csv"), encoding="utf-8-sig", newline=""))}
CUT = json.load(open(os.path.join(H, "totals.json"), encoding="utf8"))["cuts"]; USD = 26250        # đồng một đô la, Vietcombank bán ra 24/12/2026
n = lambda *t: sum(int(B[x]["so_luong"]) for x in t); loc = lambda f: [x for x, r in B.items() if f(r)]
STS = loc(lambda r: "STS3032" in r["vat_lieu"]); SCS = loc(lambda r: "SCS0009" in r["vat_lieu"]); HORN = loc(lambda r: "đĩa kim loại Ø18" in r["cach_lam"]); BI = loc(lambda r: "684ZZ" in r["cach_lam"])
CB = "t_crunch_servo"; STS11 = [x for x in STS if x != CB]; assert n(*STS) == 12 and n(*SCS) == 10 and n(*HORN) == 12 and n(*BI) == 8
G3, G2, G4, G15 = "gói Ø3 x 25", "gói Ø2 x 10", "gói Ø4 x 35", "gói Ø1.5 x 25"
R = []
def dong(loai, mon, cd, can, du, nhom, manh, noi, gia, goi, dvi, link, ghi, dot, trang=None):
    """gia: đồng cho một 'goi'; None: chưa có giá. goi: số gói phải mua."""
    R.append(dict(loai=loai, mon=mon, quy_cach_mm=cd, so_can=can, du_phong=du, nhom=nhom, dung_cho_manh=" ".join(manh), mua_o_dau=noi, gia_da_thay="chưa có giá" if gia is None else f"{gia} đồng / {dvi}",
                  so_goi_mua=goi if loai == "mua" else "", thanh_tien_dong="" if gia is None or loai != "mua" else round(gia*goi), ngay_xem=NGAY if gia else "", link=link, dot_mua=dot, luu_y=ghi, _gia=gia, _trang=trang, _m=manh))
FE = "https://www.made-in-china.com/showroom/fitec88/product-detailVjZxBEdAnpWD/China-Feetech-Sts3032-Micro-Size-4-5-Kg-High-Precision-Coreless-All-Metal-Robot-Servo-Serial-Bus-Servo.html"
MEC = "https://mecsu.vn/chot-dinh-vi-ms-din6325/c/87"; PL = "https://luoithepphanluong.com/day-inox-304-201-hang-cung-dan-hoi-chuan-lo-xo-day-du-size-theo-yeu-cau"
# ---- servo
dong("mua", "servo Feetech SC09 hoặc SCS0009", "23.3 x 12.1 x 25.3, then 20 răng Ø3.95", n(*SCS), 3, "S", SCS, "ProE, TP. HCM", 590000, 13, "cái", "https://www.proe.vn/sc09-servo", "mua 2 cái trước để đo; 6 cái phải cắt tai: 2 cặp cắt cả hai tai, 1 cặp cắt một tai; hỏi còn hàng", "2 cái ở đợt 1, còn lại đợt 2", "s_proe_sc09")
dong("mua", "servo Feetech STS3032, mã ST-3032-C001", "23 x 12 x 27.5, then 25 răng Ø4.95", n(*STS11), 2, "S", STS11, "đặt từ hãng Feetech, hoặc nhờ ProE đặt hộ", 27*USD, 13, "cái (27 đô la Mỹ, ít nhất 3 cái)", FE, "chưa gồm phí gửi và thuế; nếu không dùng HL-3606 ở bụng thì cần 12 và 2 dự phòng; hỏi giấy chứng nhận xuất xứ Form E", "3 cái ở đợt 1, còn lại đợt 2", None)
dong("mua", "servo Feetech HL-3606-C001 cho khớp gập bụng", "cùng kích thước STS3032", n(CB), 1, "S", [CB], "hỏi hãng Feetech cùng đơn STS3032", None, 2, "cái", "https://www.feetechrc.com/720955", "thay STS3032 ở khớp bụng, không phải sửa mảnh in; định mức lâu dài vẫn 1.5 kg cm nên vẫn phải giới hạn tư thế. Giá tham khảo ở Ấn Độ 4325.88 rupee", "đợt 1", None)
dong("mua", "đĩa kim loại 25 răng của STS3032", "Ø18 x 2, cao 4.5, tám lỗ M2 trên vòng Ø12", n(*HORN), 2, "M1", HORN, "hỏi người bán STS3032", None, 14, "cái", FE, "tài liệu của hãng mâu thuẫn: có trang ghi kèm đĩa kim loại, có trang ghi đĩa nhựa. Phải có câu trả lời bằng văn bản. Không mua đĩa 25 răng cho MG995 hoặc MG996", "đợt 1", None)
# ---- ổ bi, chốt theo gói
dong("mua", "ổ bi 684ZZ", "4 x 9 x 4", n(*BI), 2, "M1", BI, "robotstore.vn, Thủ Đức", 7000, 10, "cái", "https://robotstore.vn/vong-bi-684z-4x9x4", "trang ghi 684Z: hỏi loại che hai mặt (ZZ)", "đợt 1", "m_robotstore")
PIN = {3.0: (G3, 25, 25, 163350, "https://mecsu.vn/chot-dinh-vi-inox-304-iso2338-d3x25/i/310912", "m_mecsu_d3x25"), 2.0: (G2, 10, 25, 108000, "https://mecsu.vn/chot-dinh-vi-inox-304-iso2338-d2x10/i/310885", "w_mec1"),
       4.0: (G4, 35, 10, 126360, MEC, "m_mecsu_d4x35"), 1.5: (G15, 25, 25, 118800, "https://mecsu.vn/chot-dinh-vi-inox-304-iso2338-d15x25/i/310880", "w_mec2")}
KERF = 1.5; xep = {}
for d, (g, dai, sl, gia, link, tr) in PIN.items():
    can = sorted((c["length"] for c in CUT if c["d"] == d for _ in range(c["count"])), reverse=True); cay = []
    for l in can:
        l = min(l, dai) if l <= dai+.5 else l; assert l <= dai, (d, l)
        for i, c in enumerate(cay):
            if c >= l+KERF or abs(c-l) < 1e-9: cay[i] -= l+KERF; break
        else: cay.append(dai-l-KERF)
    xep[d] = len(cay); assert len(cay) <= sl
    dong("mua", f"chốt inox 304 trơn, {g} ({sl} cái)", f"Ø{d:g} x {dai}, dung sai h8, không ren", len(can), f"{sl-len(cay)} cây", "M1", [], "Mecsu, Bình Tân", gia, 1, f"gói {sl} cái", link, f"cần {len(can)} chốt, cắt ra từ {len(cay)} cây"+("; giao sau khoảng 7 ngày" if d in (4.0, 1.5) else "")+("; bốn trục hông chạy trong ổ bi: đo và chọn cây sát 4.00" if d == 4.0 else ""), "đợt 1", tr)
dong("mua", "dây hoặc thanh thép cứng Ø1.6", "cắt thẳng, chốt ngắn cần thép tôi", sum(c["count"] for c in CUT if c["d"] == 1.6), "cắt dư 10 %", "M2", [], "Kim loại Hồng Kim hoặc Lưới Thép Phan Lương", None, 1, "mét", "https://nikeninox.com/san-pham/day-soi-thep-dan-hoi", "thử chốt 1.6 vào lỗ đĩa servo thật rồi mới mua; cần khoảng 0.4 mét. Cách thử rẻ: thân mũi khoan 1.6 ở Dụng Cụ Sáng Tạo, 50000 đồng 10 cái", "đợt 2", None)
dong("mua", "dây inox lò xo Ø1.2", "cho 4 thanh kéo cổ chân và 10 chốt nhỏ", sum(c["count"] for c in CUT if c["d"] == 1.2)+n("ankle_rod_upper", "ankle_rod_lower"), "mua 1 mét", "M2", [], "Lưới Thép Phan Lương, Quận 5", None, 1, "mét", PL, "trang ghi 185000 đồng một kg, giá cũ, chưa rõ cỡ; hỏi bán vài mét", "đợt 1", None)
dong("mua", "dây inox lò xo Ø1.0", "cho 2 dây kéo nhỏ và 2 chốt nắp vai", n("slide_wire")+sum(c["count"] for c in CUT if c["d"] == 1.0), "mua 1 mét", "M2", [], "Lưới Thép Phan Lương, Quận 5", None, 1, "mét", PL, "hỏi cùng lúc với dây 1.2", "đợt 1", None)
# ---- chốt cắt từ gói
TU = {**{d: v[0] for d, v in PIN.items()}, 1.6: "dây hoặc thanh Ø1.6", 1.2: "dây lò xo Ø1.2", 1.0: "dây lò xo Ø1.0"}
for c in CUT:
    d, l = c["d"], {5.5: 5.45}.get(c["length"], c["length"]); gan = {25.4: "đề nghị builder rút còn 25, nếu không phải mua gói Ø3 x 30", 24.8: "đề nghị builder nhận 25", 3.85: "đề nghị builder nhận 4", 5.9: "đề nghị builder nhận 6", 7.6: "đề nghị builder nhận 8"}.get(l, "")
    if l == 21.9: gan = "thanh trang trí: đề nghị builder đổi sang Ø1.5 để cắt từ gói Ø1.5 x 25"
    dong("cắt", f"chốt trơn Ø{d:g}"+(", thép tôi" if c["hard"] else ""), f"Ø{d:g} x {l:g}", c["count"], 2, "/".join(sorted({B[x]["nhom"] for x in c["parts"]})), c["parts"], "cắt từ "+TU[d], None, "", "", "", "; ".join(x for x in ("dài +0 / -0.1, vê tròn hai mép", gan) if x), "")
    R[-1]["gia_da_thay"] = "đã tính trong dòng mua"
# ---- dây uốn, thanh truyền, chốt bi, ống
for p, q in (("ankle_rod_upper", 90), ("ankle_rod_lower", 94), ("slide_wire", 34)):
    dong("cắt", "dây uốn hai đầu", B[p]["kich_thuoc_mm"], n(p), 2, "M2", [p], "cắt và uốn từ dây lò xo", None, "", "", "", f"1 trái, 1 phải, đối xứng gương; hai đầu lệch hướng khoảng {q} độ; làm đồ gá uốn", ""); R[-1]["gia_da_thay"] = "đã tính trong dòng mua"
LZ = "https://otp.com.vn/cat-cnc-laser-kim-loai/"; EDM = "https://anthanhphu.com/cat-day-edm/"
for p, w, lk, g in (("knee_link", "OTP hoặc Trương Gia Thiện (cắt laser)", LZ, "thép tấm 1.5; hai lỗ 3.1 cách nhau 40.25: khoan sau khi cắt"), ("roll_link", "An Thạnh Phú hoặc Nhân Lộc Phát (cắt dây tia lửa điện)", EDM, "dày 2.4, đề nghị builder đổi sang 2.5; lỗ 1.65 và 2.05 cách nhau 16.62"), ("pitch_link", "An Thạnh Phú hoặc Nhân Lộc Phát (cắt dây tia lửa điện)", EDM, "dày 2.4, đề nghị builder đổi sang 2.5; lỗ 1.65 và 2.05 cách nhau 15.04")):
    dong("mua", "thanh truyền thép không gỉ", B[p]["kich_thuoc_mm"], n(p), 2, "M2", [p], w, None, n(p)+2, "cái", lk, g+"; hỏi giá đơn nhỏ nhất", "đợt 2")
BALL = loc(lambda r: "bi Ø3.0" in r["kich_thuoc_mm"]); assert n(*BALL) == 8
for p in BALL: dong("mua", "chốt bi, bi Ø3.0, chân trơn Ø1.6", B[p]["kich_thuoc_mm"], n(p), 2, "M2", [p], "hỏi Lâm Phát hoặc Cơ khí Gia An Phú", None, n(p)+2, "cái", "https://lamphat.vn/gia-cong-phay-cnc-tien-cnc-tphcm/", "chưa có xưởng nào xác nhận tiện được chân 1.6; loại bán cho xe mô hình có ren nên không dùng", "đợt 2")
dong("mua", "chốt bậc", B["link_pin"]["kich_thuoc_mm"], n("link_pin"), 2, "M2", ["link_pin"], "hỏi cùng xưởng tiện chốt bi", None, n("link_pin")+2, "cái", "https://lamphat.vn/gia-cong-phay-cnc-tien-cnc-tphcm/", "đo lỗ đĩa servo thật rồi mới tiện; có thể bỏ nếu builder đổi lỗ knee_link", "đợt 2")
dong("mua", "ống vuông inox 304", "10 x 10 x 1", n("stand_tube"), "cắt 1 mét", "M2", ["stand_tube"], "Inox Đạt Phát", 30000, 1, "mét", "https://inoxdatphat.vn/hop-inox-vuong-304-10x10", "đo ống thật (góc bo, đường hàn bên trong) trước khi in chỗ cắm; chiều dài thật chờ thiết kế giá đỡ", "đợt 1", "m_datphat")
# ---- điện
for a in (("mạch nối servo Bus Servo Adapter (A)", "cổng USB và cổng nối tiếp", 2, 0, "ProE, TP. HCM", 390000, 2, "cái", "https://www.proe.vn/bus-servo-adapter-a", "một mạch cho STS và HL, một mạch cho SC09; mua 1 cái trước. Không cấp 12 V vào mạch này: điện đi thẳng tới servo", "1 cái ở đợt 1, 1 cái ở đợt 2", "s_proe_bsa"),
          ("nguồn kín 12 V 5 A để thử", "đầu tròn 5.5", 1, 0, "Thế Giới IC", 94620, 1, "cái", "https://www.thegioiic.com/nguon-adapter-12v-5a-dau-dc-5-5x2-5mm-dai-1m-co-led-kem-day-nguon-ac", "dùng cho vài servo khi thử", "đợt 1", "s_tgic_ad"),
          ("mạch hạ áp 20 A", "chỉnh ra 6.0 V", 2, 0, "Thế Giới IC", 98040, 2, "cái", "https://www.thegioiic.com/mach-giam-ap-20a-300w", "chỉnh 6.0 V và đo trước khi cắm servo; một mạch cho chân và hông, một mạch cho thân trên", "đợt 1", "s_tgic_20a"),
          ("mạch điều khiển ESP32-S3", "có hai cổng nối tiếp", 1, 0, "Thế Giới IC", 170772, 1, "cái", "https://www.thegioiic.com/esp32-s3-devkitc-n8r2-mach-phat-trien-wifi-bluetooth", "", "đợt 2", "s_tgic_s3"),
          ("nguồn Mean Well LRS-150-12", "12 V 12.5 A", 1, 0, "Potech", 394200, 1, "cái", "https://store.potech.vn/san-pham/nguon-meanwell-lrs-150-12-150w-12v-12-5a/", "đầu 220 V để hở: hộp kín, nối đất, nhờ thợ điện", "đợt 2", "s_potech"),
          ("tụ 2200 uF 16 V", "10 x 20.5", 2, 2, "Thế Giới IC", 2280, 4, "cái", "https://www.thegioiic.com/tu-hoa-2200uf-16v-10x20-5mm-xuyen-lo", "", "đợt 2", "s_tgic_cap"),
          ("cầu chì dẹt 5 A", "32 V", 5, 5, "Thế Giới IC", 1140, 10, "cái", "https://www.thegioiic.com/cau-chi-xe-may-o-to-mau-cam-ato-blade-5a-32v", "hai chân, hai tay, thân; thêm hai cầu chì 10 A ở gốc, chưa có giá", "đợt 2", "s_tgic_fuse")):
    m, cd, can, du, noi, gia, goi, dv, lk, ghi, dot, tr = a; dong("mua", m, cd, can, du, "điện", [], noi, gia, goi, dv, lk, ghi, dot, tr)
dong("mua", "dây silicon 18 AWG, phích 5264, hộp cầu chì, công tắc, mạch chặn quá áp", "", "chưa tính", "", "điện", [], "hỏi Thế Giới IC, Hshop", None, "", "", "", "chưa tìm giá; dây chưa có trong mô hình", "đợt 2")
# ---- mảnh nhựa nên đổi sang kim loại
for t, ps, mat, ghi in ((1, ["ankle_hub_out", "ankle_hub_in"], "đồng thau, tiện", "bạc lục giác 5.0, lỗ 3.1, có rãnh bên trong"), (2, ["hip_flange"], "nhôm, phay CNC", "1 trái, 1 phải, hai bản vẽ khác nhau"), (3, ["spacer_pitch", "spacer_roll"], "nhôm, tiện", "ống Ø8.8, lỗ 6.4, dài 9.9 và 13.1"), (4, ["t_crunch_flange"], "nhôm, phay CNC", "cùng bản vẽ với t_waist_flange, t_shoulder_flange, a_roll_flange")):
    dong("nâng cấp", f"thứ tự {t}: {mat}", " / ".join(B[p]["kich_thuoc_mm"] for p in ps), n(*ps), 0, "R2, nên đổi sang kim loại", ps, "hỏi Lâm Phát", None, "", "", "https://lamphat.vn/gia-cong-phay-cnc-tien-cnc-tphcm/", ghi+"; làm sau khi mẫu nhựa đã lắp thử. Giá hướng dẫn trên trang: tiện 50000 đến 200000, phay 100000 đến 500000 đồng một chi tiết", "đợt 3")

# ---- tự kiểm
ms = [x for r in R if r["loai"] in ("mua", "cắt") for x in r["_m"]]; muc = [x for x, r in B.items() if r["nhom"] in ("M1", "M2", "S")]
assert sorted(ms) == sorted(muc) and len(muc) == 84, (set(ms) ^ set(muc), len(ms), len(muc))
assert sum(r["so_can"] for r in R if r["loai"] == "cắt" and "chốt trơn" in r["mon"]) == 97
for r in R:
    if r["_m"] and r["loai"] != "cắt": assert r["so_can"] == n(*r["_m"]), r["mon"]
    if r["loai"] == "mua" and r["_m"] and isinstance(r["du_phong"], int): assert r["so_goi_mua"] == r["so_can"]+r["du_phong"], r["mon"]
loi = [e for r in R if r["_trang"] for e in kiem(r["mon"], [r["_trang"]], [str(r["_gia"])])]; assert not loi, loi
assert "27.00" in open(os.path.join(H, "../../../../env/cache/print-study/verify2/s_mic.txt"), encoding="utf8").read()
COT = "loai mon quy_cach_mm so_can du_phong nhom dung_cho_manh mua_o_dau gia_da_thay so_goi_mua thanh_tien_dong ngay_xem link dot_mua luu_y".split()
OUT = os.path.join(UP, "mua-kim-loai-servo.csv")
with open(OUT, "w", encoding="utf-8-sig", newline="") as f: w = csv.DictWriter(f, COT, extrasaction="ignore"); w.writeheader(); w.writerows(R)
W = list(csv.DictReader(open(OUT, encoding="utf-8-sig", newline=""))); assert len(W) == len(R)
tien = lambda f: sum(int(r["thanh_tien_dong"]) for r in W if r["thanh_tien_dong"] and f(r))
T = dict(so_dong=len(W), goi_chot=tien(lambda r: "chốt inox" in r["mon"]), kim_loai_da_co_gia=tien(lambda r: r["nhom"][0] == "M"), dien_da_co_gia=tien(lambda r: r["nhom"] == "điện"), scs=tien(lambda r: "SC09" in r["mon"] and r["nhom"] == "S"), sts=tien(lambda r: "STS3032, mã" in r["mon"]),
         chua_co_gia=[r["mon"]+" "+r["quy_cach_mm"] for r in W if r["loai"] == "mua" and r["gia_da_thay"] == "chưa có giá"], cay_dung={str(k): v for k, v in xep.items()}, dot1=2*590000+3*27*USD+tien(lambda r: r["dot_mua"] == "đợt 1")+390000)
json.dump(T, open(os.path.join(H, "tien.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1); print("Đạt: 84 loại mảnh kim loại và servo, mỗi loại đúng một lần; 97 chốt; mọi giá khớp trang đã lưu"); print(json.dumps(T, ensure_ascii=False, indent=1))

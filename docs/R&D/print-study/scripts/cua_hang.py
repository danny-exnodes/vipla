"""Bảng nhà cung cấp cho báo cáo 19. Địa chỉ, điện thoại, giá được so bằng mã với bản lưu các trang web ngày 24/12/2026
(env/cache/print-study/verify1 và verify2; thư mục này không nằm trong kho). Chạy: python cua_hang.py > bảng.
Mỗi dòng: tên, địa chỉ, điện thoại, trang web, mua gì, giá đã thấy, lưu ý, trang lưu, đoạn địa chỉ phải có trên trang."""
import os, re, html, json, glob, unicodedata
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, "../../../..")); C = os.path.join(ROOT, "env/cache/print-study"); NGAY = "24/12/2026"

def doc(key):
    f = [p for d in ("verify1/txt", "verify1/html", "verify1", "verify2") for e in ("txt", "html", "json") for p in glob.glob(os.path.join(C, d, f"{key}.{e}"))]
    assert f, f"không có bản lưu của trang {key}"
    s = " \n ".join(open(p, encoding="utf8", errors="ignore").read() for p in f)
    if f[0].endswith(".json"): return s
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), s).replace("\\/", "/")
    return unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", " ", s)))
def so(s): return {re.sub(r"[.,]", "", re.sub(r"[.,](\d{1,2}|0+)$", "", t)) for t in re.findall(r"\d[\d.,]*\d|\d", s)} | {re.sub(r"[.,]", "", t) for t in re.findall(r"\d[\d.,]*\d", s)}
def phang(s): return re.sub(r"[\s,.\-:]+", " ", s.lower())
def kiem(ten, trang, gia=(), dt=(), dc=()):
    s = " \n ".join(doc(k) for k in trang); S = so(s); D = [re.sub(r"\D", "", t) for t in re.findall(r"\d[\d .\-()/]{6,}\d", s)]; F = phang(s)
    return [f"{ten}: giá {g} không thấy trên {trang}" for g in gia if g not in S] + [f"{ten}: số {t} không thấy" for t in dt if not any(t in d for d in D)] + [f"{ten}: địa chỉ '{a}' không thấy" for a in dc if phang(a) not in F]

T = {
"may": ("Máy in, resin, sợi nhựa", [
 ("Meme 3D", "28 Đường số 57 TML, P. Cát Lái; phòng trưng bày thứ hai: 496 Lê Thị Riêng, P. Thới An", "0963 033 309 (Cát Lái); 0866 533 309 (Thới An)", "https://www.meme3d.com/san-pham/may-in-3d-resin-elegoo-saturn-4-ultra-16k-lcd/",
  "Máy Elegoo Saturn 4 Ultra 16K, máy rửa và sấy, resin Jamghe ABS Art Engineer, màng đáy khay, sợi PETG", "Saturn 4 Ultra 16K 13.500.000 đồng, gồm VAT, còn hàng; Mercury XS 4.000.000, hoặc 3.500.000 khi mua kèm máy resin; Jamghe 280.000 một lít; 5 màng 750.000; PETG từ 120.000 một cuộn",
  "Mua được gần đủ ở một chỗ. Trang resin: https://www.meme3d.com/san-pham/nhua-in-3d-resin-abs-jamghe-engineering-like/", "meme_contact meme_saturn meme_mercury meme_washcat meme_abs meme_fep meme_petg", ["28 Đường số 57 TML", "496 Lê Thị Riêng"]),
 ("3D CoreTech", "338/7 Bình Trị Đông, P. Bình Trị Đông, Q. Bình Tân (văn phòng)", "0983 553 768", "https://3dcoretech.com.vn/san-pham/may-in-3d-resin-uniformation-gk3-16k/", "Máy resin UniFormation GK3 16K, có thể thay cho Saturn", "17.500.000 đồng, trang ghi còn hàng", "Bản GK3 Pro dùng ánh sáng 385 nm: phải chọn resin hợp", "core_contact core_gk3", ["338/7 Bình Trị Đông"]),
 ("3DThinking", "Số 9, Đường D20, Khu Phố 6, P. Phước Long B, Thủ Đức (chi nhánh)", "1900 7451; 0938 245 599", "https://3dthinking.vn/san-pham/nhua-in-3d-resin-phrozen-onyx-impact-plus/", "Resin rất dai Phrozen Onyx Impact Plus, để so với Jamghe", "2.850.000 đồng một kg, còn hàng; Nylon-Green Tough 1.750.000", "Hỏi hàng nằm ở TP. HCM hay Hà Nội", "think_contact think_onyx think_nylon", ["Đường D20"]),
 ("NGE 3D Printers Services", "292 Ung Văn Khiêm, Phường 25, Q. Bình Thạnh", "094 144 0951", "https://nge.vn/en/product/nhua-in-3d-esun-hard-tough-resin-cung-dai-nhu-abs-0-5kg-1kg-chai/", "Resin eSUN Hard-Tough", "520.000 đến 1.044.000 đồng cho 0,5 đến 1 kg, chưa VAT", "Trang không ghi độ giãn đứt: hỏi bảng số liệu", "nge_home nge_hard", ["292 Ung Van Khiem"]),
 ("MSPORT", "46E Trần Đình Xu, P. Cầu Ông Lãnh", "0817 068 068", "https://msport.vn/may-in-3d-bambu-lab-a1/", "Máy in sợi nhựa Bambu Lab, chỉ khi cần làm đồ gá và đế", "A1 5.679.000 đồng; A1 mini 5.299.000; P2S 15.499.000", "Trang ghi giá để tham khảo: hỏi giá thật", "msport_bambu msport_a1 msport_p2s", ["46E Trần Đình Xu"]),
]),
"dichvu": ("Dịch vụ in thuê", [
 ("In Mô Hình 3D (Madman Studios)", "D11/13B Quách Điêu, xã Vĩnh Lộc (Bình Chánh), hẹn trước qua Zalo", "0384 544 448", "https://inmohinh3d.com/bao-gia/", "In tấm thử bằng resin dai; sơn mô hình; in bột nylon", "Resin 3.500 đến 5.000 đồng một gam; nylon 12.000 đến 18.000 một gam; sơn 250.000 đến 1.500.000 một mô hình",
  "Đã làm robot cao 40 cm hơn 45 mảnh giáp. Mặc định có chà nhám: phải dặn không chà chốt và lỗ", "inmo_price inmo_fig inmo_contact", ["D11/13B"]),
 ("Trutech Manufacturing", "58/6 Võ Văn Hát, KP Phước Hiệp, P. Long Trường (Thủ Đức)", "0962 918 178", "https://trutech-mfg.com.vn/bang-gia-dich-vu-in-3d/", "In tấm thử thứ hai để so; in bột nylon", "Resin kỹ thuật 5.500 đến 7.500 đồng một ml; nylon 8.000 đến 12.000 một cm3", "Bảng giá gọi loại này là resin chịu nhiệt, không ghi là resin dai: hỏi rõ tên resin và máy", "trutech_price trutech_sla trutech_sls", ["58/6"]),
 ("3DMaker", "77A-77B Hiệp Bình, P. Hiệp Bình, Thủ Đức; 40 Đường số 23, P. Bình Phú", "0899 465 868; 0387 798 308", "https://www.3dmaker.vn/products/dich-vu-in-3d-resin-sla", "In vài mảnh lớn để so; sơn theo mã màu", "Từ 150.000 đồng một mảnh dưới 5 cm", "Sai số hãng nêu 0,1 mm, tính tiền theo mảnh: không hợp với 370 mảnh nhỏ", "maker_contact maker_sla", ["77A-77B", "40 Đường số 23"]),
 ("Tiệm 3D", "61 Đường Số 1, KP 2, P. Linh Tây, Thủ Đức, liên hệ trước khi đến", "0384 844 730", "https://tiem3d.com/bang-gia/", "In resin nét cao, sơn", "Resin 8K 8.000 đến 12.000 đồng một gam; sơn 100.000 đến 500.000 một món", "Giá cao nhất trong nhóm; chưa ghi có resin dai", "tiem_price tiem_contact", ["61 Đường Số 1"]),
 ("MOHINH3D", "Trang chỉ ghi Thủ Đức, không có số nhà", "0376 415 131", "https://mohinh3d.org/in-3d-resin/", "In resin giống ABS loại dai", "4.500 đến 6.500 đồng một gam", "Số liệu rõ nhất: sai số 0,1 mm, thành mỏng nhất 0,6 mm. Hỏi địa chỉ trước khi trả tiền", "mohinh_resin", ["Thủ Đức"]),
 ("CT3D Group", "40 Đường 23, Phường 10, Quận 6; các xưởng khác ở Tam Bình, Linh Trung", "0975 008 728; 0888 799 938", "https://in3d.edu.vn/cong-nghe/bang-gia-in-3d-theo-yeu-cau-2026/", "In bột nylon trên máy HP, chỉ khi resin nứt", "Từ 11.200 đồng một gam; đơn nhỏ nhất 2.500.000", "Các trang ghi số nhà khác nhau: gọi trước", "ct3d_price ct3d_main ct3d_info ct3d_contact ct3d_scan", ["Quận 6"]),
 ("GN3D Studio", "142 Liên Khu 5-6, P. Bình Tân", "096 999 9973", "https://gn3dstudio.com/bang-gia-in-3d", "In sợi nhựa: đồ gá, mẫu xem hình, lõi đế", "PETG 1.000 đồng một gam cộng 8.000 một giờ máy; PLA 900 một gam", "Không gồm phí giao hàng", "gn3d", ["142 Liên Khu 5-6"]),
 ("Good Gearz", "143 Hồng Lạc, P. Bảy Hiền", "0363 516 019", "https://goodgearz.com/bang-gia-in-3d/", "In sợi nhựa: đồ gá, mẫu xem hình", "PLA hoặc PETG 1.200 đến 1.800 đồng một gam; đơn nhỏ nhất 70.000", "Nhận in một món", "goodgearz", ["143 Hồng Lạc"]),
]),
"servo": ("Servo và điện", [
 ("ProE (Điện tử ProE)", "Lô C1, Tòa nhà Lý Thường Kiệt, Đường Lý Thường Kiệt, P.7, Q.11 (góc Vĩnh Viễn)", "0938 946 849", "https://www.proe.vn/sc09-servo", "SC09 (thay cho SCS0009), mạch nối servo; hỏi đặt hộ STS3032 và HL-3606", "SC09 590.000 đồng; mạch Bus Servo Adapter (A) 390.000", "Trang không cho biết còn hàng hay không: gọi trước", "s_proe_sc09 s_proe_bsa", ["Lý Thường Kiệt"]),
 ("Thế Giới IC", "939/1A Kha Vạn Cân, P. Linh Xuân", "(028) 2205 6688; 0972 924 961", "https://www.thegioiic.com/", "Nguồn 12 V, mạch hạ áp, mạch ESP32-S3, tụ, cầu chì", "Mạch hạ áp 20 A 98.040 đồng; ESP32-S3 170.772; nguồn 12 V 5 A 94.620; tụ 2.280; cầu chì 1.140", "SC09 ở đây 256.500 nhưng đã hết. Tên hàng ghi 8,4 V là sai với hãng: chỉ dùng 6 V", "s_tgic_home s_tgic_20a s_tgic_s3 s_tgic_ad s_tgic_cap s_tgic_fuse s_tgic_sc09", ["939/1A"]),
 ("Potech", "350/33/10/9B Quốc Lộ 1, KP 4, P. An Phú Đông", "0947 662 016", "https://store.potech.vn/san-pham/nguon-meanwell-lrs-150-12-150w-12v-12-5a/", "Nguồn Mean Well LRS-150-12", "394.200 đồng, gồm VAT, chưa phí giao", "Đầu 220 V để hở: phải đặt trong hộp kín, nhờ thợ điện đấu", "s_potech", ["350/33/10/9B"]),
 ("Hshop (Điện tử Bảo Anh)", "269/20 Lý Thường Kiệt, P. Phú Thọ", "028 6670 4455", "https://hshop.vn/mach-phat-trien-mke-k01-esp32-s3-dev-kit", "Mạch ESP32-S3, nguồn nhỏ", "ESP32-S3 235.000 đồng; nguồn 12 V 3 A 85.000", "Không thấy bán servo Feetech", "s_hshop s_hshop_s3 s_hshop_ad", ["269/20 Lý Thường Kiệt"]),
 ("Thế Giới Module", "148 Đại Lộ 3, P. Phước Bình, Thủ Đức", "0778 009 879; 0354 285 833", "https://thegioimodule.com/mach-giam-ap-buck-dc-dc-20a-300w-co-chinh-dong", "Mạch hạ áp 20 A, nguồn thứ hai", "135.000 đồng, còn hàng", "Không có bảo vệ khi cắm ngược cực", "s_tgmod", ["148 Đại Lộ 3"]),
]),
"kimloai": ("Chốt, ổ bi, dây, ống", [
 ("Mecsu", "B28-29/I Đường số 2B, KCN Vĩnh Lộc, P. Bình Hưng Hòa B, Q. Bình Tân", "1800 8137", "https://mecsu.vn/chot-dinh-vi-inox-304-iso2338-d3x25/i/310912", "Bốn gói chốt inox trơn Ø1,5, Ø2, Ø3, Ø4", "Ø3 x 25 (25 cái) 163.350 đồng; Ø2 x 10 (25 cái) 108.000; Ø4 x 35 (10 cái) 126.360; Ø1,5 x 25 (25 cái) 118.800", "Hai gói sau giao sau khoảng 7 ngày. Giao miễn phí từ 1.000.000 đồng", "m_mecsu m_mecsu_d3x25 w_mec1 w_mec2 m_mecsu_d4x35", ["B28"]),
 ("robotstore.vn", "24/1A Đường 102, P. Tăng Nhơn Phú A, Thủ Đức", "0901 122 122; 028 3730 9879", "https://robotstore.vn/vong-bi-684z-4x9x4", "Ổ bi 684 cỡ 4 x 9 x 4", "7.000 đồng một cái", "Trang ghi 684Z, có thể chỉ che một mặt: hỏi loại ZZ", "m_robotstore", ["24/1A"]),
 ("PLB Việt Nam, chi nhánh Vĩnh Cường", "51-53 Tạ Uyên, P. Chợ Lớn", "0888 200 800", "https://plb.vn/cua-hang-bac-dan-ta-uyen-chi-nhanh-vinh-cuong", "Hỏi ổ bi 684ZZ; phố Tạ Uyên có nhiều tiệm cơ khí", "chưa có giá", "Trang không ghi có sẵn 684ZZ", "m_plb", ["51-53 Tạ Uyên"]),
 ("Lưới Thép Phan Lương", "91 Nguyễn Thi, Phường 13, Quận 5", "0902 779 395; 0932 779 395", "https://luoithepphanluong.com/day-inox-304-201-hang-cung-dan-hoi-chuan-lo-xo-day-du-size-theo-yeu-cau", "Dây inox lò xo Ø1,0, Ø1,2, Ø1,6; hỏi bán vài mét", "185.000 đồng một kg, giá cũ, chưa rõ cho cỡ nào", "Chỉ cần chưa đến 1 mét mỗi cỡ", "m_phanluong", ["91 Nguyễn Thi"]),
 ("Kim loại Hồng Kim", "76/6D/13 Đường Bình Chiểu, P. Bình Chiểu, Thủ Đức", "0987 578 771; 086 234 8918", "https://nikeninox.com/san-pham/day-soi-thep-dan-hoi", "Dây thép lò xo 0,1 đến 4 mm, có bán lẻ", "chưa có giá", "Nguồn thứ hai cho dây Ø1,0, Ø1,2, Ø1,6", "m_niken", ["76/6D/13"]),
 ("Pianocare.vn", "Block A, Chung cư Hausneo, đường số 11, P. Phú Hữu, Thủ Đức", "trang không hiện đủ số", "https://pianocare.vn/danh-muc/phu-tung-linh-kien-dan-piano/day-dan-piano/", "Dây đàn piano Ø1,0", "Từ 165.000 đồng", "Cỡ 1,2 đã hết", "m_piano", ["Hausneo"]),
 ("Inox Đạt Phát", "120 Phan Văn Hớn, P. Đông Hưng Thuận", "0905 342 026 (Zalo)", "https://inoxdatphat.vn/hop-inox-vuong-304-10x10", "Ống vuông inox 10 x 10 x 1 cho giá đỡ, cắt lẻ", "Khoảng 30.000 đồng một mét; cây 6 mét 140.000", "Hàng đã cắt không đổi trả", "m_datphat", ["120 Phan Văn Hớn"]),
 ("Dụng Cụ Sáng Tạo", "134 Lương Ngọc Quyến, P5, Gò Vấp", "0961 556 545", "https://www.dungcusangtao.com/mui-khoan-hss-6542.html", "Mũi khoan nhỏ; thân mũi khoan Ø1,6 có thể cắt làm chốt để thử", "Mũi 1,6: 50.000 đồng 10 cái", "Trang ghi độ cứng khá thấp: chưa chắc đủ cứng cho chốt chịu lực", "m_sangtao", ["134 Lương Ngọc Quyến"]),
]),
"giacong": ("Cắt, tiện, phay kim loại", [
 ("OTP", "74/2 ấp 4, xã Bà Điểm", "0706 304 316; 0985 112 185", "https://otp.com.vn/cat-cnc-laser-kim-loai/", "Cắt laser sáu thanh truyền, nhận số ít", "chưa có giá", "Sai số trang nêu 0,1 mm. Chỉ cắt viền, lỗ nhỏ khoan sau", "m_otp", ["74/2"]),
 ("Trương Gia Thiện", "11/2 Đ. Liên Khu 5-6, Khu phố 9, Bình Tân", "0905 551 633", "https://trangtriduongpho.com.vn/dich-vu-cat-laser-thep-tam-tai-hcm/", "Cắt laser thép tấm, nhận vài cái", "Thép 1 mm 3.600 đồng một mét cắt; 2 mm 3.800", "Bản đồ trên trang lại chỉ Đà Nẵng: gọi hỏi địa chỉ trước", "m_tgt", ["11/2"]),
 ("An Thạnh Phú", "Đường NE3, khu phố 5, P. Chánh Phú Hòa (Bình Dương cũ)", "0334 499 359", "https://anthanhphu.com/cat-day-edm/", "Cắt dây tia lửa điện cho bốn thanh truyền nhỏ, làm luôn lỗ", "chưa có giá", "Nhận một cái, sai số trang nêu 0,005 mm, lỗ nhỏ nhất 0,5 mm; tiện chỉ từ Ø6 trở lên", "m_atp m_atp2", ["NE3"]),
 ("Khuôn mẫu Nhân Lộc Phát", "84/1/37 Tây Lân, P. Bình Tân", "0911 114 512; 0902 517 458", "https://khuonmaulocphat.com/San-pham/dich-vu-gia-cong-cat-day-edm-chinh-xac-nhan-loc-phat-ad147.html", "Cắt dây tia lửa điện, gần hơn", "chưa có giá", "Sai số trang nêu 0,01 mm", "m_nlp", ["84/1/37"]),
 ("Lâm Phát", "14 Võ Hữu Lợi, Ấp 6, xã Lê Minh Xuân", "0932 638 632; 0939 051 094", "https://lamphat.vn/gia-cong-phay-cnc-tien-cnc-tphcm/", "Hỏi tiện chốt bi, bạc đồng, ống cách; phay mặt bích nhôm", "Tiện 50.000 đến 200.000 đồng một chi tiết; phay 100.000 đến 500.000, giá hướng dẫn", "Chưa ghi đường kính nhỏ nhất: hỏi có tiện được Ø1,6 không", "m_lamphat", ["14 Võ Hữu Lợi"]),
 ("Cơ khí Gia An Phú", "Đường Văn Tiến Dũng, xã Hưng Long, không có số nhà", "0937 200 476", "https://cokhitphcm.vn/dich-vu-tien-phay-cnc-tphcm-gia-cong-chinh-xac-gia-re/", "Hỏi tiện, nhận một cái", "chưa có giá", "Sai số trang nêu 0,03 mm, hơi lớn cho chốt bi", "m_gap", ["Văn Tiến Dũng"]),
]),
"son": ("Sơn và decal", [
 ("BoHobbyStore", "Chung cư Lavita Charm, Đường số 01, P. Thủ Đức, không có số căn", "0889 367 005", "https://bohobbystore.com/", "Sơn lót, sơn trắng, bóng, sơn màu kim loại và vàng", "Mr. Surfacer 1500 85.000 đồng; Shork trắng 59.500, bóng 63.750; Jumpwind kim loại 59.500", "Giá đã giảm 15 %, đến 2/1. Gọi trước khi đến", "bohobby bohobby_contact bo1 bo2 bo3 bo4 bo5", ["Lavita Charm"]),
 ("GundamGDC", "Hẻm 17 Tam Bình, Thủ Đức, không có số nhà", "0342 952 312; 0981 313 335", "https://gundamchat.com/", "Sơn lót trắng B511, bóng B522", "220.000 đồng; 230.000 đồng, trang ghi còn hàng", "Hỏi hàng ở TP. HCM hay Hà Nội", "gdc gdc1 gdc2", ["Tam Bình"]),
 ("LIB Gunpla", "275 Phan Đình Phùng, P.15, Phú Nhuận", "0767 302 186", "https://www.lib-gunpla.vn/collections/100202-top-coat-son-phu", "Lớp phủ gốc nước Premium Top Coat", "200.000 đồng", "Bộ súng phun và sơn lót đang hết", "lib_top lib_1000 lib_home", ["275 Phan Đình Phùng"]),
 ("MIKE Sơn Mô Hình", "Lê Văn Duyệt, P. Gia Định, không có số nhà", "0977 859 697; 0938 218 171", "https://mikesonmohinh.com/", "Sơn pha sẵn Raditz, dung dịch pha sơn", "Sơn 121.900 đồng; dung dịch 261.000", "Súng phun và máy nén đang hết", "mike mike_contact", ["Lê Văn Duyệt"]),
 ("Tem Nước", "20 Võ Văn Vân, Vĩnh Lộc B, Bình Chánh", "0974 749 665", "https://temnuoc.com/in-decal-nuoc-hcm/", "In decal nước từ một tờ A4", "chưa có giá", "Hỏi mực trắng và vàng", "temnuoc temnuoc_home", ["Võ Văn Vân, Vĩnh Lộc B"]),
 ("Decal Nước", "60 Hà Huy Giáp, Thạnh Lộc, Quận 12", "0936 101 883", "https://decalnuoc.com/", "In decal nước, mực kim loại", "chưa có giá", "Có làm cho mô hình Gundam", "decalnuoc decal_contact", ["60 Hà Huy Giáp"]),
 ("In Phi Vân", "1340 Lê Đức Thọ, P. An Hội Đông", "0909 586 014; 0828 659 639", "https://inphivan.com/in-decal-truot-nuoc-tai-ho-chi-minh-theo-yeu-cau-cam-ket-mau-sac-sac-net/", "In decal nước mực vàng, bạc", "chưa có giá", "Xin tờ mẫu thử trên mảnh đã sơn", "inphivan inphivan_contact", ["1340 Lê Đức Thọ"]),
]),
"de": ("Đế trưng bày", [
 ("Xưởng cắt khắc laser Hy Huy", "302 Lê Trọng Tấn, Tây Thạnh, Tân Phú", "096 295 7895", "https://catkhaclaser.com/cat-laser-mica-tphcm/", "Cắt đế mica hoặc gỗ, nhận một cái", "Mica 5 mm 12.000 đến 18.000 đồng một mét cắt; 8 mm 18.000 đến 25.000; chưa gồm vật liệu", "Hỏi đầu tiên khi làm đế", "hyhuy hyhuy_contact", ["302 Lê Trọng Tấn"]),
 ("Khởi Mộc", "54B Bình Phú, P. Tam Bình", "0964 825 252", "https://khoimoc.com/gia-cong-mica/", "Đế và hộp mica trong", "Hộp mica 120.000 đến 800.000 đồng tuỳ cỡ, chưa VAT", "Hộp ghép bằng keo", "khoimoc khoimoc_contact khoi_price", ["54B Bình Phú"]),
 ("CNC Yên Thành", "G8/29 Trần Văn Giàu, xã Bình Lợi (Bình Chánh)", "08 6669 1668", "https://cncyenthanh.com/cat-cnc-go", "Đế gỗ phay", "chưa có giá", "Nhận số ít", "yenthanh yen_contact", ["G8/29"]),
]),
"ngoai": ("Ngoài TP. Hồ Chí Minh, chỉ cho món trong thành phố không có", [
 ("Feetech (hãng làm servo, Thâm Quyến)", "2 Floor, No. 60, Puxia Road, Henggang Town, Longgang, Thâm Quyến, Trung Quốc", "nhắn qua trang", "https://www.made-in-china.com/showroom/fitec88/product-detailVjZxBEdAnpWD/China-Feetech-Sts3032-Micro-Size-4-5-Kg-High-Precision-Coreless-All-Metal-Robot-Servo-Serial-Bus-Servo.html", "STS3032; hỏi luôn HL-3606-C001, SCS0009, đĩa kim loại", "STS3032 27 đô la Mỹ, mua ít nhất 3 cái", "Ghi rõ mã ST-3032-C001. Chưa thấy phí gửi về Việt Nam", "s_mic", ["Puxia Road"]),
 ("Waveshare (Trung Quốc)", "không ghi", "nhắn qua trang", "https://www.waveshare.com/sc09-servo.htm", "SC09, mạch nối servo", "SC09 8,99 đô la Mỹ; từ 4 cái 8,31", "Chưa thấy phí gửi về Việt Nam", "s_ws_sc09", []),
 ("MLAB", "Số 30F9, Ngõ 104 Lê Thanh Nghị, P. Bạch Mai, Hà Nội", "024 3623 1170; 0984 058 846", "https://mlab.com.vn/serial-bus-servo-driver-board-integrates-servo-power-supply-and-control-circuit-applicable-for-stsc-series-serial-bus-servos-mlab-com-vn", "Mạch Bus Servo Adapter (A)", "190.000 đồng, chưa VAT", "Hàng đặt trước, không có sẵn", "s_mlab", ["Lê Thanh Nghị"]),
 ("S-zero Spectral Hobby", "88 Trần Quý Cáp, Đống Đa, Hà Nội", "0876 732 479", "https://spectral-hobby.com/decal-dan-mo-hinh-van-carbon-pattern-tamiya-detail-up-water-sticker", "Decal vân carbon Tamiya", "220.000 đồng một tờ", "Chỉ còn mã 12682; ba mã kia đã hết", "spectral_decal", ["88 Trần Quý Cáp"]),
]),
}
KHONG_LUU = {"NGE 3D Printers Services"}                # trang chặn việc lưu tự động; hai giá đã đọc lại bằng công cụ đọc web ngày 24/12/2026
def gia_so(t):                                        # các số tiền trong ô giá: có dấu chấm ngăn nghìn; giá đô la có dấu phẩy
    return [x.replace(".", "") for x in re.findall(r"\d{1,3}(?:\.\d{3})+", t)] + [x.replace(",", "") for x in re.findall(r"\b\d,\d\d\b", t)]+([ "900"] if "PLA 900" in t else [])
def bang(k):
    L = ["| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |", "|---|---|---|---|---|---|---|---|"]
    return "\n".join(L+[f"| [{n}]({w}) | {d} | {p} | {m} | {g} | {NGAY} | đã mở | {l} |" for n, d, p, w, m, g, l, *_ in T[k][1]])
def tu_kiem():
    loi = []; dem = [0, 0, 0]
    for k, (_, q) in T.items():
        for n, d, p, w, m, g, l, tr, dc in q:
            G = [] if n in KHONG_LUU else gia_so(g+" "+(l if "256.500" in l else "")); P = [re.sub(r"\D", "", x) for x in p.split(";")] if re.search(r"\d", p) else []
            P = [re.sub(r"^84", "0", x) for x in P if x]; dem[0] += len(G); dem[1] += len(P); dem[2] += len(dc); loi += kiem(n, tr.split(), G, P, dc)
    return loi, dem
if __name__ == "__main__":
    loi, dem = tu_kiem(); print("\n".join(loi) or "không có lỗi"); print("giá không so được bằng mã:", ", ".join(KHONG_LUU)); print(f"đã so {dem[0]} giá, {dem[1]} số điện thoại, {dem[2]} địa chỉ của {sum(len(q) for _, q in T.values())} nơi")

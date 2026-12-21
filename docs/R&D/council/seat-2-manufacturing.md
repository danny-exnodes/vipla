> Báo cáo nguyên văn của một ghế hội đồng (2026-12-21), trích bằng mã từ bản ghi phiên. Là ý kiến tư vấn, chưa được Danny duyệt. Kết luận chung: ../03-council-review.md

# Báo cáo ghế DFM / sản xuất: kiến trúc ba lớp cho VPII Tusker

Chỉ đọc, không sửa file nào. Bước boot và checkpoint Serena bị bỏ qua vì lệnh giao cấm ghi memory. Ký hiệu: **[BC]** = có trong tài liệu dự án, **[NĐ]** = nhận định của tôi, chưa đo.

## 1. Ngân sách bề dày

Chồng từ mặt concept vào trong: thành L3 + khe L3–L2 + thành L2 + khe L2–khung.

| Phương án | Phép tính | Tổng | Lề 2,0 | Lề 3,5 |
|---|---|---|---|---|
| Tối thiểu lý thuyết (thành 0,8) | 0,8 + 0,05 + 0,8 + 0,3 | 1,95 | dư 0,05 | vừa |
| Khả thi nếu sửa bước làm sạch lưới | 1,0 + 0,1 + 1,2 + 0,3 | 2,6 | thiếu 0,6 | dư 0,9 |
| Theo quy trình hiện tại (thành 1,4) | 1,4 + 0,1 + 1,4 + 0,3 | 3,2 | thiếu 1,2 | dư 0,3 |

- **Thành mỏng không in được với quy trình hiện tại.** Thành thiết kế 1,4 mm đo ra p1 = 0,80, p5 = 1,02, trung vị 1,27 mm [BC `vpii/verify.json`], tức p1 mất 0,6 mm. Thiết kế 0,8 mm sẽ ra p1 khoảng 0,2 mm [NĐ].
- **Tấm phẳng mỏng là hình xấu nhất cho MSLA.** Tấm mỏng cong, bản dày hơn in trên đỡ dày thì phẳng [BC ảnh `runners/29`, tôi đã xem]. Vì vậy L2 "phẳng trơn" phải ≥ 1,2 mm và có gân hoặc độ cong [NĐ].
- **Trụ chốt L3→L2 không vừa trên hộp servo.** Chốt Ø2 cần lỗ sâu 2,0 + da 0,5 = 2,5 mm, trong khi L2 chỉ dày 1,2 mm, nên trụ thò vào trong 1,3 mm. Độ sâu cần: 1,0 + 0,1 + 2,5 + 0,3 = **3,9 mm > 3,5**. Số này khớp với ngưỡng 3,8 mm của dự án cho trụ chốt Ø3 [BC `resin/REPORT.md`].

**Chỗ nào vừa:**
- Khung là mô-đun servo cộng thanh Ø10–12, không phải vỏ kín; đầu cột bắt giáp nằm sâu 8,5 mm dưới mặt giáp [BC]. Vùng thanh nối (ngực, hông, thân đùi, thân ống chân) vì thế nhiều khả năng đủ sâu cho ba lớp có chốt [NĐ, chưa có bản đồ độ sâu].
- 18/24 mô-đun còn lề 3,5 mm: ba lớp vừa, nhưng không có chỗ cho trụ chốt.
- 6 mô-đun chỉ đạt lề 2,0 mm (cổ chân gập, khuỷu, cổ tay, hai bên) [BC `modules_fit.md`]: không vừa.
- Thanh nối được cắt ở concept co 1,8 mm [BC], chỉ dư 0,1 mm so với 1,7 mm hiện dùng.

**Cái phải nhượng:** không nới lề khung, vì sẽ mất độ vừa của mô-đun và trần 93,5 %. Thay vào đó:
- **Vùng < 2,6 mm:** hai lớp. L3 thành mảnh khảm lắp từ mặt trong qua cửa sổ L2, bề dày chồng vẫn 1,7 mm.
- **Vùng 2,6–3,9 mm:** L3 ngồi trên L2 bằng ngàm hoặc khảm, không chốt.
- **Vùng ≥ 3,9 mm:** ba lớp có chốt.

## 2. Cộng dồn dung sai và chuẩn L2↔L3

Giả định ±0,1 mm mỗi nguồn sai số [NĐ]. Bằng chứng nền: lỗ 7 mm in ra 6,89 (−1,6 %), có bù ra 7,03 (+0,4 %) [BC]. Trên mảnh 100 mm, +0,4 % là 0,4 mm, nên sai số tỉ lệ lớn hơn khe chốt (0,05 mm bán kính).

| Cách định chuẩn L3 | Nguồn sai số của khe L3–L2 | Xấu nhất | RSS |
|---|---|---|---|
| Lên L2 | vị trí lỗ trên L2, khe chốt, mép L3 (3) | 0,3 | 0,1·√3 = 0,17 |
| Thẳng lên khung qua cửa sổ | L2: lỗ khung, khe, lỗ L2, mép; L3: lỗ khung, khe, mép (7) | 0,7 | 0,1·√7 = 0,26 |

- **Định chuẩn L3 lên L2.** Mắt nhìn khe tương đối L3–L2, và cách này cho khe đều hơn. Kit thật cũng cắm mảnh nhỏ vào mảnh mang trước, rồi mảnh mang mới lên khung [BC ảnh MG 3.0 tr.16 và PGU tr.41, tôi đã xem].
- **Ngoại lệ: mảnh nặng hoặc chìa xa** (ngà 175 mm, vòm vai) bắt thẳng lỗ lục giác của khung qua cửa sổ L2. Bằng chứng: chốt nhỏ gánh pháo nặng bị nứt ở Ruling [BC].
- **Khe nhìn thấy:** danh định 0,3 mm làm đường chia tấm, mép chồng bậc 0,8 mm để không nhìn xuyên. Khe thực 0,3 ± 0,17 mm [NĐ].

**Chuẩn giao diện đề xuất** [NĐ, phải qua mẫu thử]:

| Loại | Áp dụng | Giữ bằng |
|---|---|---|
| A, mô-đun 15–60 mm | Phần lớn L3 | 2 chốt liền thân trên L3 (1 lục giác 2,0 + 1 tròn Ø2,0, dài 2,0, bo chân 0,3); 3 chốt không thẳng hàng nếu > 40 mm |
| B, khảm màu < 15 mm | Dải vàng, đĩa, gân | Bị nhốt: vành 0,6 × 0,8 mm nằm trong bậc ở mặt trong L2, bị L2 kẹp khi ấn lên khung. Không chốt |
| C, nặng hoặc chìa | Ngà, vai | 2–3 chốt lục giác 3,0 thẳng vào khung + 1 chốt kim loại |

- **Chống lắp nhầm trái/phải:** bước chốt 8,0 mm bên phải, 9,0 mm bên trái, cộng số khắc ở mặt trong.
- **Chốt liền thân thay chốt rời cho L3.** Quy tắc "chốt in nằm" đến từ tiêu chuẩn FDM (`snap-fit.md`). Chốt rời Ø2 quá nhỏ để cầm, và khuôn ép cũng làm chốt liền.
- **Vì sao nhốt mảnh khảm:** viền mỏng giữ bằng ma sát "bay ra" trên kit thật [BC ảnh Zhao Yun `05`, tôi đã xem].

## 3. Số mảnh, bàn in, thời gian

Các số dưới là ước lượng của tôi, trừ số "hiện tại" lấy từ `plates.json`.

| | Hiện tại | Ba lớp không giới hạn | Ba lớp có trần |
|---|---|---|---|
| Mảnh giáp | 42 | 42 + (2–4)×42 = 126–210 | L2 ≤ 32, L3 ≤ 56, tổng ≤ 88 |
| Chốt rời | ~80 | ~80 + 170–340 | ~80 (L3 chốt liền) |
| Bàn giáp / giờ in | 7 / 14,9 h | 11–12 / ~19 h | 9–10 / ~17,5 h |
| Gỡ đỡ + chà (2,5 phút/mảnh) | 1,75 h | 5–9 h | 3,7 h |
| Lắp giáp | ~1 h | 2,5–3,5 h | ~1,5 h |

- **Giờ in:** bàn chốt cao 44,3 mm in 1,42 h [BC], tức 0,032 h/mm. Bàn L3 cao ~25 mm ≈ 0,8 h. Thêm 3 bàn (trắng, carbon, vàng) ≈ +2,5 h.
- **Khối lượng:** nếu L2 xuống 1,2 mm và L3 phủ 40 % diện tích ở 1,0 mm thì (1,2 + 0,4×1,0)/1,4 = 1,14. Giáp tăng từ 356 g lên ~406 g, trong khi mỗi chân đã 54–58 g so với mức 45 g cũ [BC].
- **Quy tắc gộp:** mảnh L3 chỉ tồn tại riêng khi khác màu hoặc chuyển động. Chi tiết cùng màu làm nổi/chìm ngay trên L2 (nổi ≥ 0,1, khắc ≥ 0,4 mm [BC]). Mảnh < 12 mm cùng màu gộp vào mảnh bên cạnh.
- **Gộp ngay:** bốn mảnh vai, hai mảnh bắp tay trên.

## 4. Runner cho bộ ba lớp

**Thứ tự nhóm:** màu (mỗi lần in một resin) → lớp → pha lắp và vùng cơ thể; phải đánh số trước, trái ngay sau. Kit thật nhóm theo màu, không theo lớp [BC].

| Mục trong danh sách thiếu | Đề xuất [NĐ] |
|---|---|
| 1. Cuống | Cuống dưới ở mặt trong. Thanh Ø1,2 thu về cổ Ø0,5 × 0,5 mm; 2 cuống cho mảnh ≤ 30 mm, thêm 1 mỗi 40 mm, đặt đối xứng |
| 2. Tiết diện runner | Thanh tròn Ø3, khung kín; giá đỡ chỉ chạm runner và cuống |
| 3. Đánh số | Biển chữ = màu + lớp (S = L2, D = L3, H = phụ kiện), thẻ số từng mảnh, hậu tố R/L, số khắc ở mặt trong mảnh |
| 4. Hướng in | Bỏ "một mặt nằm bàn". Vỏ nghiêng 30–70°, đỡ ở mặt trong, sấy UV khi còn trên đỡ. Ngà in gần đứng |
| 5. Cộng dồn lớp | Mục 2 và mẫu thử số 5 |
| 6. Hai chốt Ø3 mỗi mảnh | Thay bằng loại A/B/C |
| 7. Chống nhầm | Bước chốt 8/9 mm |
| 8. Runner phụ kiện | Runner H dùng chung mọi kit: chốt lục giác 3,0, chốt nối Ø2, dư 15 %; chốt kim loại đóng túi |
| 9. Pha lắp | Khung → L2 kèm khảm loại B → L3 loại A → loại C; mỗi runner ghi pha |

**Vỏ L2 lớn không cần runner.** Với resin, runner chỉ để cầm, đánh số và giữ cứng mảnh nhỏ [BC]. Chỉ L3 và phụ kiện nên nằm trên runner; L2 in trực tiếp trên đỡ, số khắc ở mặt trong.

## 5. Vật liệu

| Hạng mục | Vật liệu | Căn cứ |
|---|---|---|
| Khung | Resin cứng-dai | [NĐ] |
| Bánh răng m0,5 | Nên mua POM hoặc đồng | Răng resin mẻ [BC] |
| L2 | Kiểu ABS-like dai | Phải uốn nhẹ khi cài, thành mỏng [NĐ] |
| L3 loại A | Cùng resin dai với L2 | Chốt liền thân, resin cứng giòn [BC] |
| L3 loại B | Resin cứng nét cao | Không chịu uốn [NĐ] |
| Chốt rời | Resin dẻo ma sát thấp | µ tĩnh 0,32 so với 0,77, resin cứng giật cục [BC] |
| Trục bản lề, chốt dẫn rãnh | Đồng Ø0,8–1,0, lỗ 0,9 | [BC] |
| Ổ xoay bắp tay | Bạc POM mua sẵn | [BC] |
| Nam châm | Chỉ cho nắp bảo trì (pin, mạch) | Phải nhốt cơ khí vì cấm keo [NĐ] |

**Sơn:** lót + màu + bóng ước 60–100 µm mỗi mặt [NĐ]. Hai mặt ghép cộng lại 120–200 µm, lớn hơn khe 50 µm. Quy tắc:
- Che mọi lỗ, chốt và mặt tựa trước khi sơn.
- Ưu tiên resin pha màu, chỉ phủ bóng.
- Mặt ghép buộc phải sơn thì cộng 0,1 mm khe.

Bằng chứng: sơn làm kẹt khớp ở Genesis và làm lỏng lỗ chốt ở Aurora [BC].

## 6. Mẫu thử in trước

| # | Mẫu | Đo gì | Đạt khi |
|---|---|---|---|
| 1 | Thanh 50/100 mm theo X, Y, Z + bảng phơi sáng | Hệ số co | ±0,1 mm trên 100 mm sau bù |
| 2 | Thang lỗ lục giác 3,00–3,30 (bước 0,02) × chốt, ba hướng in | Khe thực | Ấn tay 5–15 N, rút ≥ 3 N, không nứt sau 20 lần, kiểm lại sau 7 ngày |
| 3 | Thang chốt 2,0: lỗ 2,00–2,20, sâu 1,2/2,0/2,5 | Giao diện L3 | Như #2, rút ≥ 1 N |
| 4 | Tấm 60×30 dày 0,8/1,0/1,2/1,4, phẳng và cong R40, nghiêng 0/30/70° | Cong vênh, p1 thực | Võng ≤ 0,15 mm sau 7 ngày |
| 5 | Khối chồng 40×40: 4 cột khung + L2 + 2 L3 + 1 khảm, cao 2,0/2,6/3,2/3,9 | Khe và bậc | Khe 0,3 ± 0,15; bậc ≤ 0,15; lắc không rơi |
| 6 | Khảm nhốt, vành 0,5/0,6/0,8 | Giữ không chốt | Không tuột, vành không gãy |
| 7 | Cổ cuống 0,3–0,8 trên runner Ø3 | Sống qua rửa và sấy | Không rụng; bẻ sạch, vết ≤ 0,2 mm |
| 8 | Bộ #2 sau lót + màu + bóng, có và không che | Bề dày màng | Bản có che giữ nguyên độ chặt |
| 9 | Ngàm dày 0,8/1,0/1,2, dài 6/8 mm | Biến dạng cho phép | 20 lần không nứt |
| 10 | Ray trượt khe 0,10/0,15/0,20 + chốt đồng 1,0 | Chỉ khi L2 thật sự trượt | 200 chu kỳ không kẹt |

Tất cả in trên đúng máy và đúng resin của farm; cả hai hiện vẫn là `?` [BC].

## Kết luận

**Chấp nhận có sửa đổi.** Ba lớp đồng đều toàn thân không khả thi: quy trình hiện tại cần 3,2 mm, có chốt cần 3,9 mm, trong khi lề là 2,0–3,5 mm. Khả thi nếu "ba lớp" là quy tắc theo vùng độ sâu, và L2 là mảnh mang tĩnh. Ảnh sưu tầm không cho thấy L2 nào của Motor Nuclear trượt [BC `LAYER-NOTES`]; chỗ trượt chỉ nên ở gối và khuỷu theo spec đồng trục.

**Năm khuyến nghị, xếp theo giá trị/công:**
1. **In bộ mẫu thử #1–#5** (một bàn, khoảng 2 giờ). Cần Danny cho phép in mẫu thử trước mốc 90 %, vì mốc này đang chặn mọi bản in.
2. **Sinh bản đồ độ sâu bằng mã** (mặt concept tới bao khung, p5 và p50 theo khâu) để phân vùng 2 lớp / 3 lớp. Hiện chưa có.
3. **Dùng chuẩn giao diện A/B/C**, định chuẩn L3 lên L2, khảm nhốt cho mảnh nhỏ.
4. **Đặt trần ≤ 88 mảnh giáp**, chi tiết cùng màu làm nổi trên L2, L3 chốt liền thân.
5. **Sửa bước làm sạch voxel** để p1 không mất 0,6 mm. Đây là điều kiện để dùng thành 1,0–1,2 mm.

**Chưa chắc:**
- Máy, resin và hệ số co thực. Mọi con số ±0,1 mm là giả định.
- Phân bố độ sâu thực theo vùng.
- Bề dày màng sơn.
- Kit của Danny có L2 trượt thật hay không; cần xem kit thật.
- Servo có chịu thêm khoảng 50 g giáp hay không.
- **Số liệu dự án mâu thuẫn nhau:**
  - `vpii/verify.json` ghi "cần keo: không" và tiêu chí 3 đạt, trong khi báo cáo 2026-12-20 ghi 9 mảnh cần keo và `style.json` vẫn đặt `allow_glue: true`.
  - Khe chốt có ba giá trị: 0,2 mm (`style.json`), 0,05 mm bán kính (lỗ 3,1 / chốt 3,0), 0,1 mm (`resin-production.md`).
  - Khe giáp–khung có hai giá trị: 0,3 mm (`style.json`) và 0,6 mm (`resin-production.md`).

**File liên quan:**
- `D:\Projects\Danny\en-gunpla\docs\vipla\frames\VPII\modules_fit.md`
- `D:\Projects\Danny\en-gunpla\docs\vipla\armors\Tusker\vpii\verify.json`
- `D:\Projects\Danny\en-gunpla\docs\vipla\armors\Tusker\vpii\style.json`
- `D:\Projects\Danny\en-gunpla\docs\vipla\armors\Tusker\vpii\plates\plates.json`
- `D:\Projects\Danny\en-gunpla\docs\vipla\standards\resin-production.md`
- `D:\Projects\Danny\en-gunpla\docs\vipla\standards\snap-fit.md`
- `D:\Projects\Danny\en-gunpla\docs\R&D\figures\runners\RUNNER-NOTES.md`
- `D:\Projects\Danny\en-gunpla\docs\R&D\figures\layers\LAYER-NOTES.md`
> Báo cáo nguyên văn của một ghế hội đồng (2026-12-21), trích bằng mã từ bản ghi phiên. Là ý kiến tư vấn, chưa được Danny duyệt. Kết luận chung: ../03-council-review.md

# Báo cáo ghế Sản phẩm / Thiết kế công nghiệp — kiến trúc ba lớp cho VPII Tusker

Nhãn: **[THẤY]** tôi nhìn ảnh; **[NGUỒN]** tài liệu dự án nói; **[NHẬN ĐỊNH]** ý kiến của tôi. Chỉ đọc, không sửa hay ghi gì.

## Kết luận trước

**Chấp nhận có sửa đổi.** Ba lớp là đúng hướng, nhưng thứ tự và vai trò lớp 2–3 của đề xuất không khớp với bằng chứng lẫn concept Tusker. Lớp giữa nên là lớp nền tối màu, có chi tiết cơ khí, mang luôn giáp khớp. Lớp ngoài là các tấm vỏ trắng trơn, chia nhiều tấm. Chi tiết màu là các điểm nhấn nhỏ. Ba lớp cũng không chữa được nguyên nhân gốc của vẻ "ống bo tròn": đích so sánh hiện là một khối 3D đã mất chi tiết.

## 1. Ba lớp giải quyết được gì

| Vấn đề | Ba lớp có giải quyết không | Lý do |
|---|---|---|
| Giống concept | Không trực tiếp | [NGUỒN] 86,0 % đo so với khối Hunyuan3D đã mất gần hết chi tiết cơ khí, không so với ảnh 2D. Thêm lớp lên một đích sai vẫn sai. |
| Dáng "ống" | Một phần | [THẤY] Render là khối cơ bắp trơn, mép cắt rách ở đùi, hông, vai, không có đường chia tấm. Chia vỏ thành nhiều tấm có khe lộ nền sẽ sửa được; lớp trượt phẳng thì không. |
| Thiếu chi tiết cơ khí | Có, nếu chi tiết nằm ở lớp nền | [THẤY] Concept: vỏ trắng rất trơn, chi tiết nằm ở phần đen giữa các vỏ (bụng, cột sống, sau gối, đĩa khớp). |
| Tách màu không sơn | Có | [THẤY] Váy Lu Bu: tấm mang đen, viền vàng, gai bạc, đá đỏ, mỗi màu một chi tiết. |
| Khe khớp | Không phải do "lớp trượt" | [NGUỒN] Spec 2026-12-20 (mặt đồng trục + mảnh nửa góc) đã là lời giải. [THẤY] Chụp gối vàng trong `knee_side.png` hoạt động. |

Hai phản biện chính:

- **Chồng chi tiết lên vỏ trắng đi ngược concept đã chọn.** [NGUỒN] Vòng 8, Danny yêu cầu vỏ "láng, liền, ít đường chia" kiểu composite hàng không. [NHẬN ĐỊNH] Phủ nhiều mô-đun lên vỏ sẽ ra phong cách Lu Bu, không phải Tusker.
- **Không đủ chiều sâu cho ba lớp ở mọi nơi.** [NGUỒN] Khung đặt trong concept co vào 2,0 mm (vỏ 1,4 + khe 0,3). [NHẬN ĐỊNH] Nền + khe + vỏ + chi tiết nổi cần khoảng 3,5–4,5 mm. Hoặc bề mặt khung tự đóng vai lớp nền, hoặc phải sinh lại khung với độ co theo vùng.

Bằng chứng ủng hộ việc đảo lớp:

- [THẤY] JiHu-II: thân trong đen có chi tiết đồng/bạc, vỏ xanh trơn bên ngoài.
- [THẤY] Moshow Bontenmaru: tấm xanh rời nhau, lộ khối xám đậm có điểm cam.
- [THẤY] PGU pha giàn: lớp tối, bạc, đỏ dưới giáp.
- [THẤY] Ngựa Zhao Yun và chân Ao Bing: vỏ trắng lớn, xám lộ qua khe, đá xanh và mào vàng chèn vào. Đây là mẫu gần bảng màu Tusker nhất.
- [NGUỒN] Không ảnh Motor Nuclear nào cho thấy lớp trơn trượt trên khung.

## 2. Định nghĩa lại các lớp

| Mã | Tên Việt | Vai trò | Màu | Thuộc về |
|---|---|---|---|---|
| L0 `FRAME` | Khung | Chịu lực, servo | Xám súng | Đời khung |
| L1 `BASE` | Giáp nền | Lớp cơ khí tối: gân, lá sách, cáp giả; mang **giáp khớp** (`JOINT`: mặt đồng trục, mảnh nửa góc). Ở chỗ mỏng, chính bề mặt khâu khung được tạc làm nền | Đen carbon mờ | Đời khung (chuẩn) |
| L2 `SHELL` | Giáp vỏ | 2–4 tấm mỗi khâu, trơn bóng, khe lộ nền 0,6–1,0 mm đặt theo đường chia của concept | Trắng, hai tông | Mật danh |
| L3 `ACCENT` | Điểm nhấn | Nẹp vàng, đĩa khớp, kính cảm biến, hai ngà; gắn vào vỏ hoặc nền, không gắn thẳng vào khung | Vàng, trong | Mật danh |

- **Motif voi** chỉ nằm ở L2 và L3: hai ngà là chi tiết chủ đạo. [THẤY] Trong render, ngà là lá mỏng dựng sau lưng; concept là lưỡi gốm dày ôm cẳng tay. Đây là chỗ lệch nhận diện lớn nhất. L1 phải trung tính để dùng lại cho mật danh khác.
- **Tư thế đứng** [NHẬN ĐỊNH]: vỏ chiếm khoảng 65–70 % diện tích nhìn thấy, nền 20–25 % (bụng, cổ, cột sống, sau gối, khe giữa tấm), điểm nhấn 5–8 %, khung gần 0.
- **Tư thế gập**: vỏ không động; giáp khớp của L1 lộ thêm; không thấy servo. [THẤY] Hiện servo vai lộ rõ và có que chìa ra ở cổ chân, vai.

## 3. Giá trị nền tảng

Nên biến L1 thành giao diện chuẩn của mỗi đời khung. Việc này khớp `naming.md` (số đi theo khung).

Cần chuẩn hoá:
- lưới điểm bắt có mã định danh, cả trên khung lẫn trên mặt ngoài L1;
- một kiểu chốt lục giác 3,1, có khoá chống lắp nhầm trái/phải;
- bản đồ vùng theo khâu;
- bao tối đa của L2 (lấy từ vùng cấm đã tính) và bao tối thiểu để che khung;
- ngân sách khối lượng từng vùng;
- quy ước tên chi tiết.

Lợi ích [NHẬN ĐỊNH]:
- Che khe khớp và kiểm 290 tư thế làm một lần cho mỗi đời khung. Mật danh mới chỉ kiểm bao tĩnh và khối lượng.
- L1 in hàng loạt, tồn kho chung.
- Bán được "bộ đổi giáp" chỉ gồm L2 và L3.

Rủi ro:
- [NGUỒN] Khung VPII sinh từ chính khối Tusker, nên dáng nền nghiêng về Tusker. [THẤY] Một giáp kiểu khối nặng như v06 chỉ đắp ra ngoài được, không thu vào được.
- [NGUỒN] Hai tầng chốt cộng dồn dung sai; kit tham chiếu coi đây là lỗi lắp chính.
- Khối lượng tăng: [NGUỒN] giáp hiện ~356 g, khớp gập ngực đã sát giới hạn servo.
- Thời gian in tăng: [NGUỒN] giáp hiện 7 bàn, 14,9 giờ.
- Chuẩn hoá quá sớm sẽ khoá sai. Nên chốt chuẩn sau một mẫu thử thật.

## 4. Trải nghiệm lắp và phân khúc

**Số chi tiết.** [NGUỒN] Hiện 42 mảnh giáp; PGU 662 chi tiết ở 300 mm; Lu Bu 738. [NHẬN ĐỊNH] Resin không có lợi thế ép phun: mỗi chi tiết là một lần gỡ giá đỡ. Mục tiêu 150–220 chi tiết giáp; trên 250 là quá nhiều ở phân khúc này.

**Lắp sẵn tại xưởng:** khung, servo, bánh răng, dây, đã cân chỉnh (vai trò của "khung hợp kim lắp sẵn"); nên lắp sẵn cả mảnh nửa góc có chốt rãnh.

**Các pha lắp, mỗi pha là một trạng thái trưng bày được (kiểu PGU):**
1. Khung (từ xưởng).
2. Giáp nền và giáp khớp, toàn màu tối.
3. Giáp vỏ.
4. Điểm nhấn và hai ngà.

**Sách hướng dẫn:** mở đầu bằng sơ đồ runner; runner chia theo màu rồi theo vùng cơ thể; mỗi pha một màu chủ đạo; trái/phải cạnh nhau.

**Phân bổ lớp theo vùng:**

| Mức | Vùng |
|---|---|
| Đủ L1–L3 | Đùi, ống chân, cẳng tay (đế ngà), ngực trước, hông và váy, vai |
| L1 + vài tấm | Bụng (concept vốn là carbon), bắp tay, lưng và cột sống, bàn chân |
| Một lớp + điểm nhấn | Đầu, cổ, bàn tay (nhẹ nhất, vì giới hạn servo ngực) |

**Cỡ mô-đun** [NHẬN ĐỊNH]: điểm nhấn cạnh dài tối thiểu 12 mm, thường 20–40 mm; tấm vỏ 60–110 mm; thành tối thiểu 1,2 mm. [NGUỒN] Viền mỏng của Zhao Yun "dễ bay": điểm nhấn nên bị kẹp giữa hai tấm hoặc dùng chốt lục giác, không dùng chốt ma sát nhỏ.

## 5. Màu và vật liệu

[NGUỒN] Hiện có ba màu: trắng, carbon, vàng. Đề xuất năm màu resin và một loại trong:

| Màu | Lớp | Ghi chú |
|---|---|---|
| Trắng ấm bóng | L2 chính | |
| Trắng xám lạnh | L2 phụ (tấm trong đùi, lưng, gót) | [NGUỒN] PGU Nu dùng 3 trắng, 2 đen để tránh phẳng ở cỡ lớn. [THẤY] Ngựa Zhao Yun dùng xám nhạt dưới trắng. |
| Đen carbon mờ | L1 | |
| Xám súng | L0, cơ khí khớp | |
| Vàng | L3 | Đai hông, nẹp cẳng tay, đĩa gối, đế ngà. Giữ dưới ~8 % diện tích |
| Trong màu khói/hổ phách | L3 | Kính cảm biến trên mũ |

Lưu ý: [NGUỒN] hãng Trung Quốc dùng runner sơn sẵn cho vàng/bạc. [NHẬN ĐỊNH] Resin pha màu vàng dễ ra màu mù tạt. "Người lắp không sơn" có thể vẫn cần xưởng phủ kim loại cho runner vàng; cần Danny quyết.

## 6. Thước đo thành công

1. **Khớp theo màu so với đích đã tạc lại.** Mỗi tia nhìn phải trúng đúng vị trí (≤ 2 mm) và đúng lớp màu của concept. Mốc ≥ 85 %.
2. **Lộ khung theo tư thế.** Tỉ lệ tia trúng L0/servo trên 8 hướng × 290 tư thế: ≤ 2 % khi đứng, ≤ 8 % ở tư thế xấu nhất; không có tia xuyên qua thân.
3. **Mật độ chi tiết.** Chiều dài cạnh (gờ, khe, ranh màu) trên mỗi cm² nhìn thấy, so với mật độ cạnh của ảnh concept cùng góc; tỉ số 0,7–1,3. Kèm mảng trơn lớn nhất không vượt concept.
4. **Chất lượng đường chia.** Số đoạn mép rách (góc ngoặt > 60° ngoài đường thiết kế) bằng 0. Thước đo hiện tại không phạt lỗi này.
5. **Khả năng lắp.** Số chi tiết, lực rút điểm nhấn (N), khối lượng theo vùng so với ngân sách, 0 keo, giờ lắp.

## Năm khuyến nghị, xếp theo giá trị / công sức

1. **Sửa đích trước.** Tạc lại đường chia tấm và bản đồ màu lên khối concept; thay mép cắt rách bằng đường nối thiết kế. Không cần lớp mới mà đổi hẳn vẻ ngoài.
2. **Làm L1 bằng thứ đã có.** Tạc cơ khí lên bề mặt khâu khung và giáp khớp, in màu tối; không tốn thêm chiều sâu.
3. **Chia vỏ 2–4 tấm mỗi khâu,** có khe lộ nền, hai tông trắng, điểm nhấn vàng kẹp giữa; làm lại hai ngà cho đúng concept.
4. **Mẫu thử một chân** (đùi, gối, ống chân) đủ ba lớp, in thật. Đo dung sai cộng dồn, khối lượng, lực giữ, giờ lắp trước khi làm toàn thân.
5. **Sau mẫu thử mới viết chuẩn giao diện L1** và sinh lại khung với độ co theo vùng nếu cần.

## Điều tôi chưa chắc

- Kit thật của Danny có lớp trơn trượt hay không: ảnh không chứng minh; cần ảnh hoặc video từ kit trong tay.
- Chiều sâu thật giữa khung và mặt concept theo từng vùng: tôi chỉ có con số co 2,0 mm, chưa có bản đồ.
- Resin trắng bóng và vàng không sơn trông ra sao; máy in và loại resin của farm còn `?`.
- Servo có chịu thêm khối lượng không; phân khúc và giá chưa quyết (`platform/tiers.md`).
- Các ngưỡng số ở mục 4–6 là nhận định, chưa đo.
- **Chưa xem hết tài liệu được giao:**
  - Ảnh tham chiếu: đã nhìn Lu Bu 02 và 03, JiHu-II 03, Moshow 02, PGU 03, Zhao Yun 04, Ao Bing 01. Phần còn lại (gồm toàn bộ ảnh Bandai RG/MG) dựa vào LAYER-NOTES.
  - `02-japanese-kits-mechanism-teardown.md`: chỉ lướt qua tìm kiếm.
  - `01-frame-armor-joint-research.md`: đọc 170 dòng đầu.
  - `docs/vipla/standards`: chỉ đọc `naming.md` và `armor-design-methods.md`.
  - `docs/vipla/brand`: chỉ thấy danh sách file logo, chưa mở.
  - Hai file GIF chuyển động chưa xem.
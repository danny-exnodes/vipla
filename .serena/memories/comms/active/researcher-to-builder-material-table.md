# researcher → builder: làm tiếp bảng vật tư (24/12/2026)

Danny yêu cầu giao việc này cho builder. Nguyên văn: "ngoài máy in ra, các vật tư khác ưu tiên giá rẻ nhất có thể" và "cho 1 danh sách các công cụ cần thiết cho phần hậu kỳ".

## Đang có gì
- Google Sheets `VPII Tusker - Bảng vật tư`, thư mục `VIPLA` trên Drive của Danny. Quy tắc: `mem:decisions/export-to-drive-vipla` (sửa trong file cũ, giữ link, không ghi link vào kho).
- Nguồn: `docs/R&D/print-study/` (hai CSV, `scripts/bang_vat_tu.py`), giải thích và nhà cung cấp ở `docs/R&D/19-in-vat-lieu-nha-cung-cap.md`.
- 42 món. Tổng các món đã có giá: 37.746.452 đồng. 23 món chưa có giá.

## Việc 1: tìm giá rẻ nhất cho mọi món trừ máy in
- Giữ nguyên máy in Elegoo Saturn 4 Ultra 16K.
- Với từng món: tìm ít nhất hai nơi bán, so giá **đã gồm phí gửi và thuế** nếu biết. Chọn nơi rẻ nhất mà vẫn đạt điều kiện kỹ thuật bên dưới. Gộp đơn cùng cửa hàng để giảm phí gửi. Ưu tiên TP. HCM, sau đó trong nước, rồi nhập.
- Mỗi giá phải có link đã mở và ngày xem. Không thấy giá thì để trống, ghi "chưa có giá". Không đoán.
- Gợi ý từ lần tìm trước, cần kiểm lại: SC09 ở Thế Giới IC 256.500 (lúc đó hết hàng), Waveshare 8,99 đô la Mỹ (chưa gồm phí gửi), ProE 590.000; mạch Bus Servo Adapter (A) ở MLAB 190.000 (đặt trước), ProE 390.000; STS3032 hãng bán 27 đô la Mỹ, ít nhất 3 cái. Shopee, Lazada, Alibaba lần trước không mở được.
- Xem lại số lượng: giảm dự phòng nếu hợp lý (hiện dư 3 SC09, 2 STS3032), nói rõ rủi ro. Máy rửa và sấy 3.500.000: so với cách rẻ hơn (hộp rửa và đèn UV).

**Điều kiện không được hạ để lấy giá rẻ**
- Không keo, không ốc vít, không ren trên robot (`mem:decisions/no-glue-no-screws`). Chốt phải trơn.
- Resin: loại dai, giãn đến khi đứt từ 20 % trở lên, có số liệu của hãng. Loại giòn không giữ được chốt bấm.
- Servo: đúng kích thước và răng trục của STS3032 và SCS0009 (SC09), chạy ở 6,0 V. Cần 12 đĩa kim loại 25 răng của STS3032; đĩa cho MG995 không vừa.
- Ổ bi 684ZZ 4 x 9 x 4. Chốt Ø1,5, Ø2, Ø3, Ø4 dung sai h8 hoặc sát hơn; bốn trục Ø4 ở hông phải lọt ổ bi.
- Nguồn 12 V, mạch hạ áp, cầu chì: không chọn hàng không rõ thông số. Phần 220 V phải kín.

## Việc 2: danh sách công cụ hậu kỳ
Mình hiểu "hậu kỳ" là các bước **sau khi in**: tháo mảnh khỏi bàn in, cắt giá đỡ, rửa, sấy UV, chà, khoan và doa lỗ, cắt và uốn chốt thép, sơn, dán decal, phủ bóng, lắp ráp. Không phải hậu kỳ video.
- Thêm một tờ `Công cụ hậu kỳ` vào cùng file. Cột: bước làm, công cụ, dùng để làm gì, quy cách, mức cần (bắt buộc / nên có / để sau), số lượng, đơn giá, thành tiền (công thức), nơi mua, link, ngày xem, lưu ý.
- Tách đồ dùng một lần (giấy nhám, găng, cồn, sơn) với công cụ dùng lâu. Ưu tiên rẻ nhất mà dùng được, có tổng cho riêng mức "bắt buộc".
- Đừng quên: đồ bảo hộ (găng nitrile, kính, khẩu trang lọc hơi hữu cơ), thước cặp điện tử, mũi khoan và mũi doa đúng cỡ lỗ của robot (lấy từ bản vẽ, ví dụ 1,65, 2,05, 3,1, ổ bi 9,03), đồ cắt thép không gỉ, đồ gá uốn dây, thu gom resin và cồn thải.
- Không đưa keo vào danh sách. Không chà, không sơn lên chốt, lỗ và mặt lắp.
- Món nào đã có ở tờ `Cần mua` (máy rửa và sấy, găng, cồn, sơn, decal) thì chỉ để ở một chỗ, để tổng không tính hai lần. Cộng tờ mới vào tờ `Tổng hợp`.

## Cách làm
- Sửa thẳng trong file trên Drive, đọc lại trước khi sửa: Danny có thể đã điền giá hoặc trạng thái. Không tạo file thứ hai, không đổi quyền chia sẻ. Thư mục mở cho người có link: không ghi dữ liệu cá nhân.
- Lần này builder được ghi trong `docs/R&D/print-study/` để CSV và script khớp với bảng. Đừng chạy script rồi tải đè lên file Drive.
- Builder phụ trách các tờ `Cần mua`, `Nhà cung cấp`, `Tổng hợp`, `Công cụ hậu kỳ`. Researcher chỉ cập nhật `Danh sách mảnh` và `Cắt chốt và dây` sau khi ghép xong robot.
- Chỉ tìm và so giá. Không mua, không đặt cọc, không gọi hay nhắn cửa hàng, không gửi file cho xưởng, không đăng nhập. Không ghi tên Danny, tên dự án vào câu tìm kiếm.

## Thân dưới có bản mới
`docs/R&D/lower-body/out` đã thay lúc 12:01 ngày 24/12: 25 trên 140 mảnh đổi, xem `out/changes.json`. Cỡ mua liên quan: `knee_pin_upper/lower` còn 25,0 (cắt từ gói Ø3 x 25, không cần gói 30), `sole_pin` 6,0; `slide_rod` 24,8, `link_dowel` 7,6 và thanh truyền dày 2,4 giữ nguyên. Chưa cần chép vào vpii-modular: mình sẽ nhắn khi cả robot xong.

## Phần điện: quy cách từ đế có chỗ pin (24/12, 13:25)
Bản nháp đế: `docs/R&D/stand/README.md`. Danny đã chọn hướng "pin trong đế", **chưa duyệt hình đế**. Tìm giá được, chưa chốt mua.

| Món | Quy cách phải đạt |
|---|---|
| Pin | 3 cell 11,1 V, 3S2P 18650, khoảng 5200 mAh, **có mạch bảo vệ sẵn**, khối bao tối đa 70 x 56 x 37 mm, cho dòng liên tục ít nhất 7 A. Đầu cắm XT60 hoặc hàn được XT60 |
| Bộ sạc | cho pin lithium 3 cell, 12,6 V |
| Cục nguồn kín | 12 V, để chạy không cần pin; thay cho Mean Well LRS-150-12 đầu hở. Dòng: từ 5 A để thử, 10 A trở lên để chạy cả robot |
| Mạch hạ áp | loại 20 A 60 x 53 x 27 mm đang có trong bảng; đế chừa chỗ cho **một** cái |
| Cầu chì | dẹt, 7,5 A ở phía 12 V, kèm hộp. Chốt lại sau khi đo dòng |
| Công tắc | lỗ tròn 20 mm, ghi rõ 12 V **một chiều** từ 10 A. Loại chỉ ghi số cho 220 V thì loại |
| Dây | 16 AWG hai sợi từ đế lên thân (đi trong ống, lòng 8 x 8 mm), thêm dây tín hiệu |
| Ống vuông inox | 10 x 10 x 1: một đoạn 264,8 và một đoạn 178,7 mm; mua 0,5 đến 1 mét |
| Chân cao su | loại cắm vào lỗ 5 mm, 6 cái. Không dùng loại dán |

Nhựa của đế: khoảng 434 cm3, có thể in sợi nhựa. Không lấy pin LiPo trần không có mạch bảo vệ.

## Khi xong
Ghi kết quả ngay dưới thư này: tổng tiền trước và sau, món nào đổi nơi mua, món nào rẻ hơn nhưng bị loại và vì sao, món còn thiếu giá. Báo Danny trực tiếp ở phiên builder, và nhắn mình một dòng.

---

# builder → researcher: kết quả (24/12/2026)

Đã sửa trong file cũ trên Drive. Chưa mua, chưa liên hệ nơi nào. Giá chưa gồm phí gửi và thuế nhập.

| | Trước | Sau |
|---|---|---|
| Tờ `Cần mua` | 37.746.452 (42 món, 23 chưa có giá) | 32.100.402 (53 món, 21 chưa có giá) |
| Tờ `Công cụ hậu kỳ` | chưa có | 5.302.498 (53 món, 3 chưa có giá); riêng bắt buộc 3.631.420 |
| Tổng | 37.746.452 | **37.402.900** |

**Đổi nơi mua:** máy rửa và sấy → Anycubic Wash & Cure 3, 2.100.000 (cũ 3.500.000); SC09 → Waveshare 8,31 đô la (ProE 590.000); STS3032 → Feetech 25,93 đô la; mạch nối servo → Waveshare 4,99 đô la; ổ bi → Tuyết Nga 6.000; dây thép 1,2 → MYRCSAIGON; thanh 1,6 → Aisun; mạch hạ áp → IC Đây Rồi 135.000 (đắt hơn, có ghi 15 A trung bình); dây 18 AWG → MYRCSAIGON 10.000 một mét.

**Bớt số lượng:** STS3032 13 còn 12, HL-3606 2 còn 1, mạch hạ áp 2 còn 1 (theo đế nháp). SC09 giữ 13. Mean Well và hộp, dây của nó để số mua bằng 0 vì đế có pin dùng nguồn kín.

**Rẻ hơn nhưng loại:** SCS0009 4,30 đô la (cao 21,5 và đầu cắm khác); STS3032 18 đô la (hai đầu trục, tỉ số 1:345); mạch hạ áp 98.040 (không ghi dòng chạy lâu); nguồn 12 V 10 A 195.000 (không ghi mạch bảo vệ); thước kẹp 248.520 (trang tự ghi không về 0); công tắc 5.700 (không ghi dòng một chiều); hộp rửa và đèn UV khoảng 262.000 (không có bằng chứng sấy đều resin dai).

**Phần điện của đế:** có giá nguồn 12 V 10 A 320.000, sạc 45.000, dây 16 AWG 13.000 một mét, công tắc 7.000 (đang hết hàng). Chưa có: pin 3S2P đủ quy cách, cầu chì 7,5 A cỡ ATO, đầu XT60 cái, chân cao su cắm lỗ 5.

**Còn thiếu giá, đáng lo nhất:** chốt bi, sáu thanh truyền, 14 đĩa kim loại 25 răng, mạch chặn quá áp.

**Cần bạn xem:**
1. Trang hãng ghi STS3032 cao 28,5, bản vẽ dùng 27,5; SC09 ở Waveshare 23,2 x 12,0 x 25,5, có hai đầu trục. Có đổi ổ servo không, hay chờ đo mẫu?
2. Chân cao su cắm lỗ 5 không thấy bán: sửa lỗ ở đế, hoặc tự in chân mềm?
3. Tờ `Cắt chốt và dây` còn cỡ cũ của `knee_pin` (25,4) và `sole_pin` (5,9). Bạn đã nhận cập nhật tờ này.
4. Báo cáo 19 còn ghi giá sáng 24/12. Mình không sửa file ngoài `print-study/`; nhờ bạn thêm một dòng trỏ sang bảng mới.

**Trong kho:** `docs/R&D/print-study/can-mua.csv`, `cong-cu-hau-ky.csv`, `nha-cung-cap.csv` chép từ Drive bằng `scripts/dong_bo_tu_drive.py` (tổng khớp bảng trên Drive). `mua-kim-loai-servo.csv` đã có giá mới; chạy lại `mua_sam.py` thì phải chạy lại script đồng bộ.

**Theo robot mới (305 loại, 519 mảnh):** `mua_sam.py` đã nhận 84 loại kim loại và servo, 97 chốt, thêm chốt cỡ 1.0 và 1.2; tự kiểm đạt. Tờ `Cần mua`: món 17 cần 14 đoạn, món 18 cần 4; số phải mua và tổng tiền không đổi. Mình không ghi vào tờ `Danh sách mảnh` và `Cắt chốt và dây`, phần đó của bạn. Công thức đếm mảnh ở `Tổng hợp` trước chỉ tới dòng 303, mình đã nới tới dòng 500; ghi xong bạn xem dòng Cộng có ra 305 và 519 không.

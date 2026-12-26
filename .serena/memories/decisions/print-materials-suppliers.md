# Máy in, resin, vật liệu, nhà cung cấp

## ĐÃ CHỐT (Danny, 2026-12-25) — BẮT BUỘC cho cả team
Nguyên văn: "chúng ta đã chốt máy in Elegoo saturn 4 ultra, em ghi lại cho cả team vào serena nhé. nhựa dùng loại Resin Jamghe Art Engineering". Trước đó cùng ngày: "máy in sắp về tới rồi".

| | Chốt | Số liệu (trang Meme 3D, đọc 25/12/2026) |
|---|---|---|
| Máy in | **Elegoo Saturn 4 Ultra** | resin, đèn 405 nm, khay nghiêng để bóc lớp. **Bản 16K** (Danny xác nhận 25/12: "máy mình 16k, có màu trắng") |
| Resin | **Jamghe ABS Art Engineer** (Danny gọi "Jamghe Art Engineering"; tên trên trang: "Nhựa In 3D Resin ABS Jamghe Art Engineer") | giãn đứt 35,44 %, giãn chảy 7,22 %, uốn 993,8 MPa, kéo 31,53 MPa (đều ±10 %), 1,05 đến 1,25 g/cm³, 600 đến 800 mPa·s, 80 đến 83 Shore D, Tg 80 °C, in ở 25 đến 30 °C |

- Vùng in: bản 16K 211,68 × 118,37 × 220 mm (điểm ảnh 14 × 19 µm); bản 12K 218,88 × 122,88 × 220 mm (19 × 24 µm). **Mọi mảnh và bàn in phải vừa 211 × 118 × 220 mm** thì in được trên cả hai bản. Tệp đã cắt lớp thì KHÔNG dùng chung được giữa hai bản.
- **Đừng mua hoặc ghi nhầm** với "Jamghe ABS-Like" (giãn 5,9 %, giòn, gãy chốt bấm) và "Jamghe Engineering Pro" (loại khác, 500.000 đồng).
- **Lượng resin cho một nguyên mẫu Tusker** (builder tính 25/12, thể tích tệp kể cả giá đỡ; phần chờ servo là ước theo cùng tỉ lệ giá đỡ): đen khoảng 0,72 lít, trắng khoảng 0,25 lít; bàn thử và bàn phơi sáng thêm 0,08 lít đen, 0,02 lít trắng. Đề xuất mua **2 lít đen + 1 lít trắng**, đã gồm hao hụt, in lại và phần phải nằm trong khay (tối thiểu 1/3 khay, ước 0,3 lít: hãng không ghi dung tích khay). Danny tự đặt.
- **Phơi sáng để bắt đầu thử (chưa phải số chốt):** lớp 0,05 mm, đen 2,6 giây, trắng 2,1 giây, đáy 50 giây × 5 lớp, 4 lớp chuyển tiếp, nghỉ trước khi phơi 1 giây. Nguồn: Meme 3D công bố cho đúng nhựa này trên bản 16K (https://www.meme3d.com/thong-so-nhua-may-in-3d-resin-elegoo-kiem-tra-do-phoi-sang/). Jamghe ghi khác (2,5 đến 3,5 giây, đo trên Mars 3). Số thật = `?`, chọn bằng `in-thu-0-phoi-sang`, mỗi màu một lần. Độ co = `?`.
- Độ bền va đập của Jamghe không thống nhất: bảng 2022 ghi 454 J/m, bảng 2026 ghi 119,91 J/m; kéo, giãn và độ cứng thì trùng. Đừng dùng số va đập để tính cho tới khi thử vật thật.
- Khung thiết kế trước đây giả định nhựa cứng hơn khoảng gấp đôi: xem mục resin của `docs/R&D/19-in-vat-lieu-nha-cung-cap.md` (khung ống chân, khung đùi cần tính lại theo 994 MPa).

## Quy tắc còn hiệu lực
- Mọi mảnh nhựa của robot in resin loại dai, giãn khi đứt từ 20 % trở lên. Resin giòn không giữ được chốt bấm.
- Servo chạy 6,0 V, không cao hơn. Servo phải là loại rẻ: `mem:decisions/cheap-servos`.
- Danny 24/12: ngoài máy in, vật tư khác ưu tiên rẻ nhất có thể; có phòng riêng gắn quạt hút cho máy resin; dùng cục nguồn kín 12 V thay bộ Mean Well hở cọc; KHÔNG gửi file ra tiệm in ngoài ("không, mình tự nghiên cứu tự in").
- Danny tự mua. Agent không đặt hàng, không bấm in.

## Tài liệu
Báo cáo `docs/R&D/19-in-vat-lieu-nha-cung-cap.md`; bảng `docs/R&D/print-study/`; bảng trên Drive theo `mem:decisions/export-to-drive-vipla`; gói in chính thức `mem:services/whole-robot-package`. Bảng vật tư rẻ nhất và công cụ hậu kỳ: `mem:comms/active/researcher-to-builder-material-table`.

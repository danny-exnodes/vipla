# Chân đủ giáp cử động được: khoét trước, giáp trượt sau — 2026-12-23

> Mô hình 3D chân trái, chưa in. Bản đầy đủ: `leg-sliding/RESULT.md`. Ảnh: `leg-sliding/motion/poses.png`, `leg-sliding/build/out/compare-{full,side2,back}.png`. Quyết định của Danny: `leg-straight/DECISIONS.md` mục 10–14.

## 1. Trả lời
**Chân đủ giáp đạt góc tối thiểu ở mọi hướng, kể cả khi gối và cổ chân cùng chuyển động.** Hai chương trình viết riêng đều không thấy chỗ nào chạm hay mất khe.

| Hướng | Trước, bắt đầu chạm | Nay dùng được | Bắt đầu chạm | Mục tiêu | Tối thiểu |
|---|---|---|---|---|---|
| Gập gối | 19,4° | **90°** | 91,3° | 100° | 90° |
| Gối ngửa | 0,7° | **3°** | 6,9° | 3–5° (tự đặt) | – |
| Mũi chân lên / xuống | 0,4 / 0,7° | **18 / 18°** | 19,4 / 19,3° | 20° | 18° |
| Nghiêng ra / vào | 2,0 / 2,9° | **9 / 9°** | 11,2 / 11,1° | 10° | 9° |

## 2. Cách làm
- **Sau gối:** khoét mép trắng sau đùi cao thêm 3–5 mm, bỏ phần giữa của tấm đen cong.
- **Trước gối:** `front_plate` trượt xuống 11,9 mm trên hai thanh thép, dây thép từ khối gối kéo. Đây là mảnh trượt duy nhất; không lò xo, không thêm servo.
- **Cổ chân:** chỉ khoét và hạ mép trên tấm mu bàn chân tối đa 1,45 mm.

## 3. Cái giá ở tư thế đứng
Mặt trước giảm tối đa 0,1 điểm. Cạnh bên giảm 0,33 điểm viền, vượt mức 0,3 tự đặt. Mặt sau giảm 1,2–1,3 điểm màu: sau gối thấy khoang hở và khung.

## 4. Giới hạn
- Gần như không còn dư, không có chốt chặn: phần mềm phải khoá gối −3 đến 90°, cổ chân ±18° và ±9°.
- Servo gối 1,30 lần ở 6 V; 0,99 ở 4,8 V nên phải dùng 6 V. Chưa tính ma sát.
- `front_plate` có thể kẹt nếu thanh dẫn khô hoặc nhám; thử đầu tiên khi in. `knee_drum_out` còn chỗ mỏng.
- Phải sơn đen các chi tiết khung ở cổ chân (danh sách trong `leg-sliding/build/RESULT.md`).
- Chưa thử: in, độ bền, dây điện, độ rơ, chân phải, hông.

## 5. Đầu vào cho bước giáp trượt
`leg-sliding/OPEN-FOR-SLIDING.md`: 17 chỗ, xếp theo mức dễ thấy. Gối 100° cần mép trắng và tấm đen sau đùi trượt được; mũi chân lên 20° cần tấm mu bàn chân chìm được.
Hai hướng đã thử và số đo của chúng nằm ở thư mục tạm của phiên, phần chính đã chép vào `leg-sliding/studies/`.

## 6. Thời gian từng bước (lấy từ nhật ký chạy)
| Bước | Giờ | Phút | Trong đó chờ lệnh máy |
|---|---|---|---|
| Thử gối 1 | 07:25–09:26 | 121 | 106 |
| Thử gối 2 (song song) | 07:25–08:50 | 85 | 63 |
| Thử cổ chân 1 (song song) | 07:25–09:04 | 98 | 86 |
| Thử cổ chân 2 (song song) | 07:25–08:17 | 51 | 34 |
| Dựng gối theo yêu cầu cũ, dừng giữa chừng | 09:26–09:59 | 33 | 24 |
| Đổi yêu cầu, chạy lại hai lần | 09:59–10:02 | 3 | – |
| Dựng gối | 10:02–10:59 | 57 | 51 |
| Dựng cổ chân (song song) | 10:02–12:00 | 118 | 109 |
| Ghép | 12:01–13:49 | 108 | 100 |
| Kiểm tra độc lập | 13:49–14:12 | 23 | 19 |
| Sửa và viết báo cáo | 14:12–14:18 | 6 | 4 |
| **Tổng** | **07:25–14:18** | **413** | |

"Chờ lệnh máy" gồm cả lúc lệnh chạy nền và lúc xem ảnh. Lệnh lâu nhất khoảng 10 phút.

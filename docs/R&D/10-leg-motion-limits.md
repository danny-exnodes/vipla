# Góc mở tối đa của chân, tư thế gốc là đứng thẳng — 2026-12-22

> Mô phỏng trên máy tính, chân trái, hình học `leg-straight/build/out` sau khi sửa hông. Chưa in, chưa thử tải. Bản đầy đủ: `leg-straight/motion/RESULT.md`; ảnh `leg-straight/motion/limits.png`, `combined.png`.

> **Cập nhật 23/12:** khung đã sửa, các góc dưới đây là của khung cũ. Số mới: báo cáo 11. Kết quả cũ lưu ở `leg-straight/motion/before-2026-12-23/`.

## 1. Trả lời
**Chân hiện tại gần như chưa cử động được.** Đủ giáp thì mọi hướng ở gối và cổ chân đều chạm trong vòng 5°. Khung trần cũng kẹt sớm, nên phải sửa khung trước khi làm giáp trượt.

| Góc bắt đầu chạm | Cơ cấu cho phép | Khung và servo | Thêm lớp trong | Đủ giáp |
|---|---|---|---|---|
| Gập gối | 124,8° | 15,4° | 11,6° | 4,5° |
| Gối ngửa quá thẳng | 44,0° | 11,1° | 0,9° | 0,5° |
| Mũi chân lên | 36,0° | 3,0° | 0,4° | 0,4° |
| Mũi chân xuống | 56,9° | 10,9° | 0,7° | 0,7° |
| Nghiêng ra ngoài | 92,9° | 11,3° | 2,0° | 2,0° |
| Nghiêng vào trong | 24,7° | 2,1° | 2,1° | 2,1° |

Nếu phải giữ khe 0,3 mm (hoặc khe thiết kế ở chỗ vốn hẹp hơn) thì chân đủ giáp chỉ còn 0,1–0,4°. Hông chưa có góc dùng được vì chưa có khung chậu.

## 2. Chỗ cản
- **Gối, khung:** thanh kéo chạm xương đùi. Gọt khoảng 0,4 mm³ là gập tới 30°; cặp khung kế tiếp chạm ở khoảng 114°. Bánh răng dẫn kém khi quá 100°.
- **Gối, vỏ:** `knee_skirt` chạm vỏ ống chân trước. Cắt khuất bên trong thì tới 22°; tới 29° thì lộ 1,5 mm².
- **Cổ chân:** thanh đẩy trên là mảnh khung chạm đầu tiên ở cả bốn hướng. Cắt gọt không đủ, phải thiết kế lại.

## 3. Servo (chỉ tính trọng lượng chân, 223 g)
Gối dư 1,19 lần ở 6 V và thiếu ở 4,8 V. Cổ chân dư hơn 5 lần nhưng kém chính xác: độ rơ servo làm bàn chân lệch 0,7–1,5°. Hông dùng một STS3032 kéo trực tiếp thì thiếu lực khi chân đưa ngang (0,56 lần).

## 4. Độ tin cậy
Một chương trình viết riêng khớp 46 cặp chạm trong 0,31°. Lần kiểm này tìm ra hai giới hạn gối bị ghi quá rộng; bảng trên là số đã sửa. Chưa thử: dung sai in, dây điện, độ rơ khi chuyển động, đủ giáp với cả ba góc cùng lúc, độ bền sau khi gọt.

## 5. Bước sau (đề xuất, chờ Danny)
1. Sửa khung: chỗ thanh kéo gối, thiết kế lại cụm đẩy cổ chân; giữ nguyên hình ngoài.
2. Mô phỏng lại.
3. Khung chậu và servo hông.
4. Giáp trượt; danh sách yêu cầu ở `leg-straight/motion/RESULT.md`.

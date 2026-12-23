# Lắp hai thanh đẩy cổ chân

> **Đã được thay thế ngày 23/12/2026.** Cụm đẩy cổ chân đã thiết kế lại. Các góc, khoảng hạ và số vướng của bản 22/12 chỉ đúng cho thanh cũ (99,93 và 64,61 mm). **Không dùng cho chân hiện tại.** `rod.py`, `rod2.py`, `rod3.py` giữ lại để tra cứu, viết cho hình cũ.

Thứ tự đang dùng nằm trong `../build/build_order.py`, kết quả ở `../build/out/build-order.json`. Các bước này đã thử với mọi mảnh xung quanh, chỉ trên mô hình 3D.

| Bước | Cách lắp | Vướng (mm³) |
|---|---|---|
| Thanh dưới, đầu servo | Bấm vào tay quay trên bàn, xoay tay quay −20°, đẩy cả cụm dọc trục servo rồi xoay về | dưới 0,05 |
| Thanh trên, đầu servo | Luồn thanh qua `servo_clamp_mid` **trước khi vặn chén phía bàn chân**. Lắp kẹp, tay quay và thanh thành một cụm, sau đó mới lắp `servo_clamp_top` | dưới 0,05 |
| Đưa cụm cổ chân lên | Từ dưới lên, hai thanh lệch ngang 2,25 mm, dừng khi còn thấp hơn vị trí cuối 4 mm | dưới 0,05 |
| Đầu bàn chân | Đẩy ngang thanh trên rồi thanh dưới để bấm vào bi, sau đó nâng cụm lên 4 mm | dưới 0,05 với các mảnh khác |

- Riêng bốn lần bấm chén vào bi có chồng khoảng 0,06 mm³ giữa chén và bi. Đó là khớp bấm có chủ ý.
- Chiều dài mới giữa hai tâm bi: thanh trên 85,75 mm, thanh dưới 62,99 mm. Tay quay 9,4 mm.
- **Khó thao tác:** vòng cổ chân chắn đường đẩy thẳng vào chén. Dụng cụ 0,8 mm chỉ vào được khi nghiêng từ 41° (thanh trên) và 64° (thanh dưới).

Chưa thử: chỗ cho ngón tay, lực bấm thật, bản in.

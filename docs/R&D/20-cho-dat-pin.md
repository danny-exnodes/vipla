# 20. Chỗ đặt pin (24/12/2026)

Danny hỏi robot có chỗ đặt pin không. Đây là lượt đo nhanh trên bản cả robot 299 loại mảnh, tư thế đứng thẳng. Chưa thiết kế, chưa thử tư thế cử động, dây chưa có trong mô hình.

## Kết quả

Không có chỗ trống sẵn cho viên pin nào. Mỗi ô dưới đây là vị trí ít vướng nhất, và phần thể tích của hộp pin đang bị mảnh khác chiếm.

| Cỡ pin (mm) | Để nguyên robot | Nếu khoét được `t_chest_core` |
|---|---|---|
| 57 x 31 x 17 (pin 2 cell cỡ 850 mAh) | 13 % | 10 đến 12 % |
| 66 x 37 x 19 (hai viên 18650 cạnh nhau) | 17 % | 13 % |
| 66 x 19 x 19 (một viên 18650) | 9 % | 4 % |

Hai vùng đáng làm tiếp:

1. **Ngực trên, hai bên và sau servo cổ** (z khoảng 380 đến 398). Vướng `t_chest_core`, `t_neck_yaw_servo`, `t_neck_sleeve`, ống ở lưng. Cả vùng nằm trên một khối, không có khớp cắt ngang.
2. **Sau giáp bụng** (z khoảng 313 đến 344). Vướng `t_abdomen_core`, `t_chest_core`, `t_waist_filler`. Vùng này nằm ngang khớp gập bụng, nên đặt pin ở đây sẽ làm giảm góc gập.

## Điện

- STS3032: điện áp 4,8 đến 6 V, chạy không tải 0,15 A, kẹt cứng 1,2 A ở 6 V (trang người bán). Chưa có số dòng của SC09.
- Pin 2 cell là 7,4 V nên vẫn cần mạch hạ áp 6 V. Mạch này cũng cần chỗ, chưa đo.
- Ước tính thô: 12 servo STS3032 chạy không tải tốn khoảng 11 W. Pin 850 mAh có 6,3 Wh, dùng được khoảng ba phần tư, nên chạy dưới nửa giờ. Pin 5000 mAh (37 Wh) khoảng 2,5 giờ. Chưa tính 10 servo nhỏ và lúc giữ tải.

**Danny đã chọn (24/12): tạm thời đặt pin trong đế.** Bản vẽ: [`stand/README.md`](stand/README.md).

## Hướng đề xuất

Đặt pin và mạch hạ áp trong **đế trưng bày**, dây đi trong ống vuông 10 x 10 x 1 của giá đỡ. Robot không phải sửa. Đế chưa được thiết kế. Nếu cần robot chạy khi nhấc khỏi giá thì thiết kế lại khung ngực cho vùng 1.

Pin phải tháo ra được để sạc, có mạch bảo vệ và cầu chì, không ép chặt trong ngực kín.

Mã đo: [`battery-study/`](battery-study/).

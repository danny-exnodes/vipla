# Việc cho researcher khi sửa mẫu theo SG90

Chờ: Danny mua SG90 mẫu và đo xong (`mem:decisions/cheap-servos`). Sửa mẫu một lần, gộp luôn các chỗ builder báo ngày 2026-12-24. Nguồn: cuối thư `mem:comms/active/researcher-to-builder-whole-robot` và `docs/vipla/armors/Tusker/whole-robot/check/whole.json`.

- Ổ servo khoảng 30 loại mảnh, bánh răng ở gối, hông, vai, bụng. Danh sách: `docs/R&D/servo-re/out/vua.json`.
- `waist_horn` là đĩa kim loại mua, phải khoan bốn lỗ Ø1,6 cho `t_waist_wires`; phần chồng 16 mm³ đã khai trong mẫu. SG90 không có đĩa này nên chỗ nối phải vẽ lại.
- Hốc kín rất nhỏ trong `t_chest_core`.
- Hốc đọng resin: `servo_lock` (−42,9; 15,7; 194,9) 4,2 mm³; `stand_plug` (0; −30,4; 255,3) 3,0 mm³.
- Mỏng dưới 0,3 mm: `front_cover`, `ankle_ring_inn`, `hip_well`, `belt_liner`, `slide_stop`.
- 20 loại phải đặt giá đỡ gần mặt ghép: đổi hướng chốt nếu được. Danh sách trong thư của builder.
- `build-order.json`: 15 bước có ngàm mà không ghi ngàm bám mảnh nào; 16 bước thiếu mảnh trong `against`.

Xong thì gửi builder kèm `changes.json`, vì builder sinh lại cả gói in từ đó.

## Hai khe trong quy tắc `avoid` còn lại (builder đo 24/12, 17:05; chưa sửa)
Số liệu đầy đủ: cuối `mem:comms/active/researcher-to-builder-whole-robot`. Phải xong trước khi robot chạy nhiều khớp cùng lúc.
- **Khe C:** ngả người (crunch tới −25), tay đưa hết ra sau, khuỷu gập ra trước: `a_hand` chạm `thigh_shell_outer` 40 mm³. Builder đã thử hộp shoulder_pitch −20…−12, shoulder_roll 0…5, elbow 35…70: hết chạm.
- **Khe D:** cúi người, chân gần thẳng, khuỷu gập ra sau: chạm 39 mm³. Chưa thử hộp nào.
- Vì sao em bỏ sót (đọc lại mã 24/12, 18:15): `hunt.py` gieo điểm đầu trong khoảng `BOX` hẹp hơn `limits_deg`; sau đó mới đi dần, được phép ra tới giới hạn khớp nhưng ít khi tới. Bốn khớp hẹp: crunch từ −12 (giới hạn −25), shoulder_roll tới 25 (81), arm_twist −5…30 (−45…45), elbow từ −60, thỉnh thoảng −80 (−90). Sửa `BOX` theo `limits_deg` cho cả bốn, không chỉ crunch, rồi dò lại toàn bộ; vẫn giữ phần gieo dày quanh dáng đứng.
- `hunt.py` chỉ dò tay trái với chân trái, bên phải để dang ra. Khe D builder tìm thấy ở bên phải: khi dò lại phải thử cả hai bên, vì waist_yaw làm hai bên không như nhau.

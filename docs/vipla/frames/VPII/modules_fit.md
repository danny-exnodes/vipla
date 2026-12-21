# VPII — độ vừa của mô-đun khớp (bước 3)

Vùng được phép: concept co vào 3.5 mm (cột "vừa"); cột "vỏ mỏng" là co vào 2.0 mm.
Cột "chồng": phần mô-đun lấn vào khối quét (trong tầm góc của các tư thế mẫu) của mô-đun khác: đây là ước lượng thận trọng (quét đối xứng, cả khối mô-đun); kết luận va chạm cuối cùng do `frame_check.py` mô phỏng 134 tư thế.
Đạt khi ≥ 95% thể tích mô-đun nằm trong concept co 2.0 mm (vỏ giáp mỏng nhất: thành 1,4 + khe 0,3) và chồng ≤ 5 %. Cột "vừa" (lề 3,5) cho biết chỗ còn đủ dày cho trụ chốt của giáp.
Kích thước servo theo người bán; trục ra, horn, ổ đỡ là giả định (`tools/frame/modules.py`).
Bên trái là ảnh gương bên phải. `remote` = servo dời vào khâu cha/con, truyền bằng bánh răng hoặc trục nối.

| # | Khớp | Servo | Mô-đun | Vừa | Vỏ mỏng | Chồng | Dịch tâm | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| 1 | hip_roll_R | STS3032 | direct | 99.6% | 100.0% | 0.0% | 4.0 |  |
| 2 | hip_roll_L | STS3032 | direct | 99.8% | 100.0% | 0.0% | 4.0 |  |
| 3 | hip_pitch_R | STS3032 | direct | 100.0% | 100.0% | 0.0% | 10.8 |  |
| 4 | hip_pitch_L | STS3032 | direct | 99.3% | 100.0% | 0.0% | 10.8 |  |
| 5 | knee_R | STS3032 | remote | 100.0% | 100.0% | 0.0% | 0.0 | servo trong khâu cha, cách 40.0 mm, chuỗi 5 bánh răng m0,5 Ø12 tỉ số 1; đặt tại khớp chỉ vừa 86% |
| 6 | knee_L | STS3032 | remote | 100.0% | 100.0% | 0.0% | 0.0 | servo trong khâu cha, cách 40.0 mm, chuỗi 5 bánh răng m0,5 Ø12 tỉ số 1; đặt tại khớp chỉ vừa 86% |
| 7 | ankle_pitch_R | SCS0009 | remote | 94.1% | 98.4% | 0.0% | 0.0 | servo trong khâu cha, cách 59.0 mm, chuỗi 6 bánh răng m0,5 Ø12 tỉ số 1; đặt tại khớp chỉ vừa 70% |
| 8 | ankle_pitch_L | SCS0009 | remote | 92.4% | 98.0% | 0.0% | 0.0 | servo trong khâu cha, cách 59.0 mm, chuỗi 6 bánh răng m0,5 Ø12 tỉ số 1; đặt tại khớp chỉ vừa 70% |
| 9 | ankle_roll_R | SCS0009 | direct | 99.0% | 100.0% | 0.0% | 11.3 |  |
| 10 | ankle_roll_L | SCS0009 | direct | 98.8% | 99.9% | 0.0% | 11.3 |  |
| 11 | waist_yaw | STS3032 | direct | 100.0% | 100.0% | 0.0% | 0.0 |  |
| 12 | crunch | STS3032 | direct | 100.0% | 100.0% | 0.0% | 0.0 |  |
| 13 | neck_yaw | SCS0009 | direct | 99.9% | 100.0% | 0.0% | 0.0 |  |
| 14 | neck_pitch | SCS0009 | remote | 100.0% | 100.0% | 0.0% | 0.0 | servo trong khâu con, cách 20.0 mm, chuỗi 3 bánh răng m0,5 Ø12 tỉ số 1; đặt tại khớp chỉ vừa 73% |
| 15 | sh_pitch_R | STS3032 | direct | 100.0% | 100.0% | 0.3% | 7.2 |  |
| 16 | sh_pitch_L | STS3032 | direct | 100.0% | 100.0% | 0.3% | 7.2 |  |
| 17 | sh_roll_R | STS3032 | direct | 99.5% | 100.0% | 0.1% | 8.9 |  |
| 18 | sh_roll_L | STS3032 | direct | 99.5% | 100.0% | 0.1% | 8.9 |  |
| 19 | ua_yaw_R | None | passive | 98.7% | 100.0% | 0.0% | 12.8 | ổ xoay bị động có ma sát, không servo (chỉnh tay) |
| 20 | ua_yaw_L | None | passive | 97.1% | 99.9% | 0.0% | 12.8 | ổ xoay bị động có ma sát, không servo (chỉnh tay) |
| 21 | elbow_R | SCS0009 | remote | 93.9% | 97.5% | 0.1% | 0.0 | servo trong khâu con, cách 40.0 mm, chuỗi 5 bánh răng m0,5 Ø12 tỉ số 1; chọn sẵn (khớp gập tầm rộng) |
| 22 | elbow_L | SCS0009 | remote | 94.1% | 97.7% | 0.1% | 0.0 | servo trong khâu con, cách 40.0 mm, chuỗi 5 bánh răng m0,5 Ø12 tỉ số 1; chọn sẵn (khớp gập tầm rộng) |
| 23 | wrist_R | SCS0009 | remote | 94.1% | 98.4% | 0.2% | 2.0 | servo trong khâu cha, cách 29.0 mm, trục nối + cặp bánh răng lệch tâm; đặt tại khớp chỉ vừa 88% |
| 24 | wrist_L | SCS0009 | remote | 92.6% | 97.8% | 0.2% | 2.0 | servo trong khâu cha, cách 29.0 mm, trục nối + cặp bánh răng lệch tâm; đặt tại khớp chỉ vừa 88% |

**Đạt 24/24 khớp** (lề 2.0 mm); 18/24 còn đủ lề 3.5 mm.

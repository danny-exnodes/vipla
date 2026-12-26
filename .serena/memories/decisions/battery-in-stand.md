# Pin đặt trong đế trưng bày (Danny, 2026-12-24)

Danny: "tạm thời làm theo hướng pin trong đế. em cho lên bản thiết kế đế luôn đi". Chữ "tạm thời" là của Danny: hướng này có thể đổi lại.

**Vì sao không để trong thân:** đã đo trên bản 299 loại mảnh, không có chỗ trống sẵn cho viên pin nào. Vùng đỡ vướng nhất là ngực trên quanh servo cổ, phải khoét khung ngực. Số đo: `docs/R&D/20-cho-dat-pin.md`.

**Số liệu cho đế (đo trên `snapshots/4-chin`, 2.446 tư thế):**
- Robot nặng khoảng 1,2 kg (tính, chưa cân). Trọng tâm khi đứng: y = -2, z = 248; khi cử động y từ -20 đến +29.
- Mũi chân xuống thấp nhất z = -23. Đứng yên thì chân ở z = 0, nên mặt đế phải thấp hơn khoảng 27 mm khi cho cử động; khi trưng bày cần bục kê dưới chân.
- Chân co ra sau tới y = -176 và lấn qua giữa hai chân, nên trụ đỡ phải đứng sau y = -183. Tay đưa ra sau có thể chạm thanh ngang: cần thêm luật cấm tư thế.
- Ống vuông 10 x 10 x 1 cắm sau chậu (x = 0, z = 250) giữ nguyên. Trong ống còn 8 x 8 mm cho dây.
- `pelvis_frame` có vách mỏng ở y khoảng -2 đến 0 chặn đầu ống: phải khoét lỗ thì dây mới vào được thân. **ĐÃ khoét tối 24/12** (19:12): lỗ 8 x 8 mm, rộng bằng lòng ống nên không phụ thuộc loại servo, còn gờ 1 mm chặn ống. Mã: `hip-pelvis/build/frame_pelvis.py`; bài kiểm: `hip-pelvis/build/wire_check.py`; hình: `stand/pictures/wire-opening.png` (đều trong `docs/R&D`).

**Danny duyệt hình đế (24/12/2026, khoảng 17:50):** "anh duyệt tất cả 4 ý em nhá", trả lời câu "Anh có duyệt hình đế trưng bày không?". Bản hiện hành là bản nháp 2 (chạc ba `post_fork`); builder gửi kèm hình bản 2 trong tin báo ngay sau đó, nếu Danny nói khác thì theo Danny. Việc còn lại của researcher (lỗ luồn dây đã xong): đầu nối dây, khay mạch, đưa ba khoảng cấm tư thế tay vào quy tắc, kiểm lại với robot mới nhất, rồi bàn giao mẫu cho builder làm bản vẽ in. Chưa có lời cho in.

**Điện:** pin 3 cell khoảng 11 V hoặc cục nguồn kín 12 V, mỗi lúc chỉ cắm một nguồn; mạch hạ áp ra 6,0 V; cầu chì; công tắc. Pin tháo ra ngoài để sạc.

**Bản nháp 2 (15:11, 24/12):** Danny: "phần đế em nên thiết kế kiểu chạc 3, thêm 1 thanh nâng chéo chứ không góc vuông sẽ dễ gãy". Khuỷu vuông `post_elbow` thay bằng `post_fork`, một khối in liền có thanh chéo 45 độ, cạnh 103 mm. Hai ống thép không đổi. 990 tư thế cả người và 4.500 tư thế tay không chạm. Lỗ dây ở khung chậu, đầu nối dây, khay mạch: chờ chốt servo (`mem:decisions/cheap-servos`).

**Bản nháp 1 của đế xong 13:05, 24/12:** `docs/R&D/stand/README.md` (bản vẽ, file STL ở `out/stl`, đồ cần mua). Đế 276 x 200 x 46 mm, 434 cm3 nhựa, pin 3S2P 18650 có mạch bảo vệ tối đa 70 x 56 x 37 mm. Đã thay bằng bản nháp 2 ở trên. Chưa in.
- Khi robot ở trên đế, phần mềm cần thêm ba khoảng cấm tư thế tay (ghi trong README của đế). Chưa đưa vào `kinematics.json`.
- Trước khi cho chân cử động phải nhấc hai bục kê `foot_riser` ra.
- Phải kiểm lại với robot có đệm vai, cột sống, kiếm mới. Áp dụng `mem:decisions/no-glue-no-screws`.

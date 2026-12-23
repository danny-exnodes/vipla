# Giao cho builder: chân đứng thẳng với khung mới (23/12/2026)

Danny đã cho phép giao. Chỉ là mô hình 3D: chưa in, chưa thử tải. **Thư mục `leg-straight/` là bản giao và không sửa nữa**; giáp trượt làm riêng ở `../leg-sliding/`.

## Đọc theo thứ tự
1. `DECISIONS.md`: quyết định của Danny.
2. `../11-leg-frame-redesign.md`: khung mới, góc trước và sau.
3. `build/RESULT.md`: chi tiết, thứ tự lắp, chỗ yếu, danh sách tệp đổi.
4. `motion/RESULT.md`: giới hạn góc và các cặp chạm.
5. `build/out/stl/` (112 khối), `build/out/kinematics.json`, `build/out/build-order.json`, `build/out/insert-path.json`.

Không dùng bảng số trong báo cáo 08. Báo cáo 10 là của khung cũ.

## Đổi so với bản giao 22/12
- **33 STL của khung** (gối 14, cổ chân 18, `shin_bone`): danh sách ở cuối `build/RESULT.md`.
- **6 STL của đùi và hông:** `thigh_shell_outer`, `thigh_carbon_front`, `thigh_inner_black`, `hip_well`, `thigh_slot`, `knee_arch`.
- Số khối và tên khối giữ nguyên. Dễ nhất là chép lại toàn bộ `build/out`.
- Thanh kéo gối 40,25 mm; thanh cổ chân 85,75 và 62,99 mm; tay quay cổ chân 9,4 mm.
- Thứ tự bấm thanh đẩy cổ chân đã đổi; cách ghi ngày 22/12 không dùng được nữa.

## Giới hạn góc
| | Chỉ khung và servo | Đủ giáp như hiện tại |
|---|---|---|
| Gối | −5° đến +100° | 0 đến 13° |
| Cổ chân gập | ±20° | không chạy |
| Cổ chân nghiêng | ±10° | không chạy |

Góc mục tiêu là giả định của researcher. Không có chốt chặn cơ khí, phần mềm phải giới hạn.

## Chưa chốt, đừng khoá theo
- **Lớp che quanh gối và cổ chân:** sẽ đổi vì giáp trượt (`knee_skirt`, `knee_drum_*`, `knee_barrel*`, `knee_post_*`, `knee_arch`, `knee_cap*`, `ankle_column`, `ankle_core`, `ankle_disc_*`, `foot_core`, `instep_plate`; có thể cả mép vỏ ống chân và đùi). Khung có thể đổi nhẹ theo.
- **Hông:** trục cao khoảng 246 mm là giả định; servo hông, trục dang, trục xoay và khung chậu chưa thiết kế.
- **Chưa có nguồn mua** tay quay kim loại 20 răng có bi 3 mm ở 9,4 mm, và chén bi POM 3 mm.
- Vòng `ankle_core` phải mài khoảng 0,25 mm mới vào vỏ ống chân, và có chỗ mỏng dưới 0,4 mm.

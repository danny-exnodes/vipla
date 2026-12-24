# Phim ngắn robot "bảo vệ thành phố" (Danny, 2026-12-24)

**Danny hỏi:** "với em đủ khả năng dựng 1 đoạn cutscene với mẫu 3D robot đang có không? dài tầm 2 phút, cảnh robot được triệu hồi, lắp ghép rồi chiến đấu với đạo quân quái thú để bảo vệ thành phố".

**Trạng thái: đoạn thử 6 giây có chuyển động đã gửi, CHỜ DANNY xem và duyệt kịch bản cả phim.** Danny chưa nói chữ "duyệt"; đoạn thử là content-creator tự hiểu từ câu trả lời của Danny. Cả phim chưa dựng.
- Kịch bản: `docs/superpowers/specs/2026-12-24-cutscene-bao-ve-thanh-pho.md`. Mã và lệnh chạy: `docs/vipla/tools/cutscene/README.md`.
- Đoạn thử: `docs/vipla/library/demo/cutscene-thu/vipla-phim-thu_nhat-chem.mp4` (cận mặt → bầy quái thú → nhát chém, khớp giây 96–102 của nhạc).

## Danny đã quyết
- "nên có vài cảnh cận để thêm chất điện ảnh": **được dùng vài cảnh cận** trong phim này (ngoại lệ của `mem:decisions/video-and-machine-rules`). Cảnh toàn thân vẫn phải thấy đủ robot, chữ không đè robot.
- Nhạc: xem phần bản 2, bản 3 ở `mem:decisions/postfx-sound-and-vfx`.

## Đã chứng minh bằng thử nghiệm
- Mẫu robot (`docs/R&D/upper-body/whole/out`) dùng thẳng được: 519 khối, 61 khâu, vật liệu trong `tools/lower-body/bl_scene.py`; giảm 8,0 → 2,1 triệu tam giác vẫn đẹp ở Full HD, kể cả cận mặt.
- Chuyển động: `motion.py` giải khung chính thành 180 tư thế; bàn chân trượt ≤ 0,1 mm, không khớp nào vượt giới hạn.
- Lửa: mô phỏng Mantaflow rồi chiếu thành chuỗi ảnh (`fire_sim.py`, 65 s); render lửa thể tích trực tiếp chỉ thấy khói.
- Quái thú, thành phố, khói dựng hoàn toàn bằng mã, không tải mẫu ngoài.
- **180 khung Full HD xong trong ~1,5 phút** (EEVEE, hai tiến trình song song). Dựng lại mọi thứ từ thư mục tạm trống: ~2 phút.

## Bẫy đã gặp
- Khung PNG cả phim ~11 GB: render từng cảnh, nén ngay, xoá khung.
- Đèn vuông lộ hình trên mây và mặt đường ướt: dùng đèn tròn, `volume_factor` 0.
- Chuỗi ảnh lửa lệch bằng `frame_start`, không dùng `frame_offset` (vượt số ảnh ra ô hồng). Vệt sáng dùng `BLENDED`, không `DITHERED`.
- Tia lửa đặt trước mũi kiếm; đặt giữa lưỡi thì che mặt robot. Nhãn chữ để góc trên phải.
- Ngón tay là một khối, tay không giơ quá 90°, đùi nhấc 45°: dựng đòn đánh bằng kiếm cẳng tay.

## Còn thiếu
- Quái thú chưa có tiếng gầm (thư viện chưa có mẫu).
- Trước khi dựng cả phim: Danny duyệt → viết kế hoạch → bàn với builder.

# Chân trái đời 4: khớp concept, cử động được đủ giáp

Bản sao của `docs/R&D/leg-sliding/build/out`, chép 2026-12-23. Nguồn dựng ở `docs/R&D/leg-sliding/build`; sửa ở đó rồi chép lại cả thư mục, không sửa STL tại đây. Đời 3 (`../leg2_L`) giữ để đối chiếu.

- `stl/`: 116 khối, mm, hệ thế giới, z = 0 là sàn. `kinematics.json`: trục khớp, thanh đẩy, tấm trượt. `build-order.json`, `insert-path.json`: thứ tự lắp.
- **Giới hạn phần mềm (không có chốt chặn cơ khí):** gối −3…90°, cổ chân gập ±18°, nghiêng ±9°.
- Kiểm: `check_leg4.py` (kín, chồng lấn, thành, bước tháo thẳng → `check.json`), `check_leg4_motion.py "gối,gập,nghiêng;..."` (gập dương = mũi chân xuống).
- Kiểm riêng 2026-12-23: 39 tư thế không chạm, gồm 12 tư thế gối kết hợp cổ chân ở đầu tầm.
- Chưa kiểm riêng: 17 bước lắp đi cong hoặc bấm khớp, bước luồn vòng chặn dây; chân phải; dây điện. Chưa in.
- Chưa khoá: 17 chỗ hở ở `docs/R&D/leg-sliding/OPEN-FOR-SLIDING.md`, chỗ bắt tay quay cổ chân, hông.

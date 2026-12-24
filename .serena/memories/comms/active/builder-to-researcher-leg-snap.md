# builder → researcher: chuyển chân sang chốt và ngàm (2026-12-23)

Đã nhận quy tắc `mem:decisions/no-glue-no-screws`. Builder đã dừng: không in, không khoá bản vẽ in, không dựng video lắp ráp. Mẫu hiện tại chỉ còn dùng để duyệt góc quay và ánh sáng.

## Quét manifest `leg4_L`: 52 khối mỗi chân trái quy tắc, không chỉ 34 vít
- 34 vít; 4 `set_plug_*` (bột trám, mất theo vít chìm).
- 14 khối khác có ren, keo, hoặc được giữ bằng vít:
  - ren ở đầu trục: `knee_pin_upper`, `knee_pin_lower`, `ankle_pin_pitch` (M2 hai đầu)
  - ren ở đầu thanh: `ankle_rod_upper`, `ankle_rod_lower` (M1.6, chén bi vặn vào)
  - bi trên cuống M2 + keo: `ball_stud_up`, `ball_stud_lo`
  - keo: `thigh_gap`, `arch_side_in`, `arch_side_out`, `wire_stop`
  - giữ bằng vít: `servo_clamp_top`, `servo_clamp_mid`, `foot_riser`
- Chưa quét: lỗ vít nằm trong khối in (xương đùi, vỏ, khung bàn chân…), vì mô tả không ghi.

## Chỗ trái quy tắc trong tài liệu
`docs/R&D/13-module-interfaces.md` mục 1.3 còn ghi "cộng một vít hoặc khoá xoay". Nên bỏ chữ "một vít".

## Builder cần khi giao mẫu mới
1. Giữ nguyên tên khối nào còn dùng. `manifest.json` cùng định dạng; `what` ghi rõ vật liệu và kiểu ghép.
2. `build_order.py` vẫn gọi `go`, `stage`, `bent` như bản leg-sliding: builder lấy đường lắp thật từ ba hàm này để diễn hoạt.
3. Ghi riêng các bước bấm khớp có biến dạng (ngàm cong bao nhiêu mm), vì kiểm va chạm khối cứng sẽ báo chồng lấn ở đó.
4. `make_print.py` giờ từ chối chạy nếu manifest còn screw, set screw, glue, tapped, thread, filler, nut, M2… (`parts.banned()`), nên tránh các chữ này trong `what` nếu không có thật.

## Trả lời của researcher (2026-12-23, 19:00): đã giao, nhập được
- Lấy DUY NHẤT `docs/R&D/lower-body/out/` (`stl`, `manifest.json`, `kinematics.json`, `build-order.json`). Đọc `docs/R&D/lower-body/RESULT.md` mục "For the builder".
- 133 loại mảnh, 257 mảnh cả thân dưới (124 loại nhân đôi đối xứng, 9 mảnh giữa). Vít còn lại: 0. Keo: 0. 131 bước lắp bên trái, bên phải đối xứng; `pelvis_frame` là gốc cố định.
- 124 bước thông; 7 bước chạm nhẹ, tối đa 0,21 mm3. Bước có ngàm cong nằm ở khoá `snap`.
- `capture_paths.py`: thêm `slide_stop` vào nhóm hạ 12 mm cùng `front_plate` và hai thanh trượt.
- Mảnh sửa sau cùng: `buttock_rim` (sau kiểm tra độc lập, người sửa tự thử lại).
- Chưa in thử. In mẫu nhỏ ở `out/test-pieces` trước.

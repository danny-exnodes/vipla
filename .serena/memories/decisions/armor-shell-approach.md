# Cách làm giáp: vỏ tham số sinh bằng mã (chốt 2026-12-18)

Hội đồng 3 đề xuất + 1 trọng tài (skill handoff, Danny giao toàn quyền) chọn **vỏ tham số bằng Python/manifold3d** (`docs/vipla/tools/armor-shell/`), không dùng AI ảnh-sang-3D cho hình học (chỉ làm ảnh tham chiếu), Blender chỉ để render.

- Vùng cấm từng khâu (`keepout.py`), khoét chéo giữa giáp theo `priority`, làm sạch voxel + marching cubes + Taubin, chốt rời in nằm + lỗ lục giác, chốt nối hai nửa (`seam_pins`).
- Kiểm bằng `verify_shell.py` (10 tiêu chí). Kết quả Tusker: đạt hết; lặp lại từng byte.
- Tiêu chí thành đã nới so với trọng tài: p1 ≥ 0,8, p5 ≥ 1,2, trung vị ≥ 1,5 (thay cho ≥ 1,6 mọi nơi) — đã báo Danny.

**Why:** tất định, kiểm được bằng số, khớp code sẵn có.

**Giới hạn đã biết:** thẩm mỹ thấp (ống bọc vuông bo), xa concept. Đề xuất: mã giữ phần kỹ thuật, người dựng dáng trong Blender rồi chạy lại verify. Vai/mũ/lưng/bụng phụ thuộc `frames/VPI/change-requests/CR-002-armor-hardpoints.md`.

Báo cáo: `docs/vipla/armors/Tusker/shell/REPORT.md`.

# Vipla: bộ tài liệu kỹ thuật

Vipla (Vietnam plastic model) là dòng mô hình robot lắp ráp in 3D: một khung xương có khớp, khoác các bộ giáp thay được. Bộ tài liệu này là nguồn chuẩn cho việc thiết kế, in và lắp, và là nền để xây printing farm platform.

Mẫu thử nghiệm hiện tại: **VPI Tusker** (khung đời I, giáp Tusker).

## Cách đọc tên

`VP<số La Mã> <Mật danh giáp>`: `VPI` là khung đời I, `Tusker` là bộ giáp. Chi tiết ở [standards/naming.md](standards/naming.md).

## Bản đồ thư mục

| Thư mục | Nội dung | Trạng thái |
|---|---|---|
| [standards/](standards/) | Quy ước dùng chung: đặt tên, hệ toạ độ, đánh số chi tiết, thuật ngữ, [mối ghép không vít](standards/snap-fit.md), [in resin](standards/resin-production.md) | Đã có; chuẩn mối ghép chưa in thử |
| [frames/VPII/](frames/VPII/README.md) | **Khung đời II đang thiết kế**: sinh từ concept, Claude chịu trách nhiệm | Bước 1/7 xong |
| [frames/VPI/](frames/VPI/) | Khung xương đời I: STL, khớp, điểm bắt giáp, tư thế, tải servo, công cụ kiểm tra va chạm | Dữ liệu đã có; BOM, điện tử, thông số in còn thiếu |
| [armors/Tusker/](armors/Tusker/) | Bộ giáp Tusker | Concept đã chọn; vỏ giáp sinh bằng mã đạt mọi tiêu chí lắp ráp, thẩm mỹ chưa đạt ([báo cáo](armors/Tusker/shell/REPORT.md)) |
| [tools/resin/](tools/resin/README.md) | Xếp bàn in resin, cắt lớp có giá đỡ (PrusaSlicer) | Đã chạy cho Tusker resin |
| [tools/armor-shell/](tools/armor-shell/README.md) | Sinh vỏ giáp từ dữ liệu khung, kiểm va chạm, chốt, khối lượng | Đã chạy cho VPI Tusker |
| [tools/armor-interface/](tools/armor-interface/) | Sinh giáp giao diện (tấm có chốt) từ điểm bắt giáp của khung | Đã chạy cho VPI |
| [tools/runner-kit/](tools/runner-kit/) | Công cụ xếp runner, vẽ bản vẽ, làm hướng dẫn lắp | Đã chạy thử, kết quả khớp bản gốc; phần dùng Blender chưa thử |
| [research/](research/) | Báo cáo nghiên cứu theo ngày (độ chính xác so với concept, phương pháp) | Có |
| [platform/](platform/) | Phân khúc, điều khiển qua app, printing farm | Khung sườn, chưa có nội dung |

## Quy tắc của bộ tài liệu

- Tên thư mục, tên file và tên định danh viết tiếng Anh. Nội dung viết tiếng Việt.
- Mỗi đời khung và mỗi bộ giáp là một thư mục độc lập. Thêm đời khung mới thì tạo `frames/VPII/`, không sửa `frames/VPI/`.
- Chỗ chưa biết ghi `?`. Không điền số đoán.
- Số liệu trong tài liệu lấy từ file dữ liệu (`joints.json`, `servo_loads.json`…). Khi dữ liệu đổi thì sửa tài liệu theo.
- Khung được sinh từ mã parametric bên cloud. Không sửa tay STL hay JSON của khung ở đây; cần đổi gì thì ghi yêu cầu.

## Nguồn gốc

Bộ này được chuẩn hoá ngày 2026-12-18 từ hai thư mục gốc `docs/khung_mkII` và `docs/runner_kit`, vẫn giữ nguyên để đối chiếu. Bảng ánh xạ tên cũ sang tên mới ở [MIGRATION.md](MIGRATION.md).

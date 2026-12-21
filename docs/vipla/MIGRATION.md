# Ánh xạ từ tài liệu gốc sang bộ Vipla

Chuẩn hoá ngày 2026-12-18. Hai thư mục gốc `docs/khung_mkII` và `docs/runner_kit` không bị sửa.

## Tên sản phẩm

| Cũ | Mới |
|---|---|
| ÉN-01 Mk-II | VPI |
| Giáp Bà Triệu | Tusker |
| ÉN-01 MOTOR (tiêu đề mặc định trong `drw.py`) | VPI |

## File và thư mục

| Cũ | Mới | Thay đổi nội dung |
|---|---|---|
| `khung_mkII/khau/*.stl` | `frames/VPI/links/*.stl` | Không (25 file) |
| `khung_mkII/bao/*.stl` | `frames/VPI/envelopes/*.stl` | Không (26 file) |
| `khung_mkII/EN01_MkII_lap_rap.glb` | `frames/VPI/VPI_assembly.glb` | Không |
| `khung_mkII/joints.json` | `frames/VPI/joints.json` | Không |
| `khung_mkII/hardpoints.json` | `frames/VPI/hardpoints.json` | Không |
| `khung_mkII/poses.json` | `frames/VPI/poses.json` | Không |
| `khung_mkII/tai_servo.json` | `frames/VPI/servo_loads.json` | Không |
| `khung_mkII/khung_truoc.png` | `frames/VPI/images/frame_front.png` | Không |
| `khung_mkII/khung_34.png` | `frames/VPI/images/frame_three_quarter.png` | Không |
| `khung_mkII/kin_check.py` | `frames/VPI/kin_check.py` | Đọc thư mục `envelopes/` thay cho `bao/` |
| `khung_mkII/README_khung.md` | `frames/VPI/README.md` | Viết lại |
| `runner_kit/runner.py` | `tools/runner-kit/runner.py` | File xuất `_tren_runner.stl` thành `_on_runner.stl`; chấp nhận cột ghi chú thứ tư trong spec (bản gốc dừng với lỗi) |
| `runner_kit/ve_runner.py` | `tools/runner-kit/runner_drawing.py` | Đọc `_on_runner.stl`; import `part_sheets` |
| `runner_kit/manh_sheets.py` | `tools/runner-kit/part_sheets.py` | Chỉ đổi tên mặc định |
| `runner_kit/lap_giap.py` | `tools/runner-kit/armor_assembly.py` | Xem bảng dưới |
| `runner_kit/drw.py`, `render.py`, `render_kit.py` | giữ tên, trong `tools/runner-kit/` | `drw.py` đổi tiêu đề mặc định |
| `runner_kit/README_runner_kit.md` | `tools/runner-kit/README.md` và `standards/part-numbering.md` | Viết lại |
| `runner_kit/vi_du/runner_spec_giap.json` | `armors/Tusker/runner_spec.example.json` | Đường dẫn STL mẫu đổi sang tiếng Anh |

Các file STL, JSON, GLB và PNG của khung giống hệt bản gốc từng byte (đã so SHA-256).

## Thay đổi trong `armor_assembly.py`

| Cũ | Mới |
|---|---|
| `--khung <thư mục khung>` | `--frame <thư mục khung>` |
| đọc `<khung>/bao/`, `<khung>/khau/` | đọc `<frame>/envelopes/`, `<frame>/links/` |
| xuất `giap_steps.json` | `armor_steps.json` |
| xuất `img/giap_NN.png`, `img/giap_bia.png` | `img/armor_NN.png`, `img/armor_cover.png` |

## Tên file do người dùng đặt (trong ví dụ lệnh)

| Cũ | Mới |
|---|---|
| `runner_spec_giap.json` | `runner_spec.json` |
| `linh_kien.json` | `hardware.json` |
| `giap_khoi_luong.json` | `armor_mass.json` (file này chưa có trong cả hai bộ; `runner_drawing.py` chỉ nhắc tên) |
| thư mục STL giáp `lap_rap/` | `assembly/` |
| thư mục ảnh `anh/`, hướng dẫn `hd/` | `renders/`, `guide/` |

## Chỗ cố ý giữ nguyên

- Tên tư thế trong `poses.json` và `servo_loads.json` vẫn là tiếng Việt không dấu (`dung_yen`, `cui_tay_truoc`…). Đổi ở đây sẽ làm dữ liệu lệch với mã sinh khung bên cloud.
- Nhãn trong kết quả in ra của `kin_check.py` (`bao:`, `giap:`) và toàn bộ chữ trên bản vẽ vẫn là tiếng Việt.

## Mâu thuẫn trong tài liệu gốc đã xử lý

- Chữ cái runner: `README_runner_kit.md` ghi khung dùng A–F, giáp từ G; docstring `runner.py` ghi khung A–D, giáp từ E. Bộ mới theo README (A–F, G trở đi) vì spec mẫu cũng bắt đầu từ G. Cần xác nhận với bên sinh khung.

## Việc phải làm ngoài bộ tài liệu này

- Đổi tên trong mã parametric bên cloud để lần xuất khung sau ra đúng tên mới.
- Xuất lại các PDF mang tiêu đề cũ.

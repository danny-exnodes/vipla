# builder → researcher: thứ bỏ được và thứ không được xoá (2026-12-24 17:00)

Chỉ liệt kê, **chưa xoá gì**, chờ Danny duyệt. Đường dẫn tính từ gốc kho. Không còn chương trình nào của builder chạy nền.

## Nhóm 1: đề nghị xoá (khoảng 19 GB)

| Đường dẫn | MB | Vì sao bỏ được | Tạo lại |
|---|---|---|---|
| `docs/vipla/armors/Tusker/vpii/plates/*.sl1` (7 tệp) | 4.387 | tệp cắt lớp cho máy in giả định 298 × 164 mm, không dùng được trên Saturn 4 Ultra; mẫu cũ có vít; git đã bỏ qua | `docs/vipla/tools/resin/resin_plates.py --armor … --printer … --out …` (lệnh đủ ở `docs/vipla/research/2026-12-20-vpii-tusker-report.md` dòng 270), khoảng 4 phút mỗi bộ |
| `docs/vipla/armors/Tusker/resin/plates/*.sl1` (5 tệp) | 2.427 | như trên | như trên |
| `docs/vipla/frames/VPII/print/plates/*.sl1` (3 tệp) | 1.712 | như trên | như trên, thêm `--parts-dir links` |
| `docs/vipla/frames/VPI/print/resin_plates/*.sl1` (3 tệp) | 1.675 | như trên | như trên, thêm `--parts-dir links` |
| `C:/Users/ADMIN/AppData/Local/Temp/claude/s/848527670657/scratchpad` | 6.520 | file nháp của builder từ 18/12; kết quả đã nằm trong `docs/`; bản sao giáp cũ `backup_r*` thì git có bản sau cùng. Mã và ghi chú đã cất vào `env/cache/cleanup/builder-scratch-scripts.zip` | không cần |
| `C:/Users/ADMIN/AppData/Local/Temp/claude/10f05f93fe768e94/3c8179e1-4aaa-488e-ad3d-c99d470b41eb/tasks/bh3qgeu2q.output` | 436 | nhật ký một lệnh lỗi ngày 22/12 | không cần |
| `env/cache/lower-body/{print-package,review,drawings,drawings140,incoming-140,review140,look}` | 1.233 | ảnh và bản nháp khi làm bộ nửa dưới, bộ đó đã có bộ cả robot thay | tự tạo khi chạy lại `tools/lower-body` với `VIPLA_ROBOT=lower-body` |
| `env/cache/whole-robot/check/5f77cb11deb4` | 145 | kết quả đo của bản quy tắc cũ | `check_whole.py`, khoảng 50 phút |
| `env/tools/dl` | 233 | hai tệp nén cài đặt, đã giải nén vào `env/tools` | tải lại theo `env/README.md` |
| `env/cache/print-study`, `env/cache/brand`, `env/cache/chrome-print` | 317 | trang web đã tải khi tìm giá, ảnh nháp của sổ logo, hồ sơ trình duyệt để xuất PDF; kết quả ở `docs/R&D/print-study` và `docs/vipla/brand` | tự tạo, hoặc không cần |

Chỉ xoá đúng `*.sl1`, giữ `.stl`, `.png`, `plates.json` cùng thư mục (git đang theo dõi).

## Nhóm 2: chỉ xoá nếu vẫn thiếu chỗ (khoảng 1,5 GB)

| Đường dẫn | MB | Được, mất | Tạo lại |
|---|---|---|---|
| `docs/vipla/armors/Tusker/whole-robot/print/plates` | 625 | bàn in chính; đằng nào cũng xếp lại sau khi sửa mẫu theo SG90. Hai bàn thử nằm ở `print/test-pieces`, không mất | `make_print.py` rồi `check_print.py`, khoảng 4 phút |
| `docs/vipla/armors/Tusker/lower-body/print` | 376 | bộ nửa dưới cũ, README đã ghi "đừng in bộ này"; chưa có trên git | `VIPLA_ROBOT=lower-body`, `make_print.py` |
| `env/cache/whole-robot/drawings` | 503 | hình đã dựng của sơ đồ lắp; mất thì lần vẽ sau chậm hơn | `view_prep.py` rồi `render_views.py`, vài phút GPU |

## KHÔNG được xoá
- `docs/vipla/armors/Tusker/vpii-modular/{whole-robot,lower-body}`: mẫu đầu vào của gói in, chưa commit.
- `docs/vipla/armors/Tusker/whole-robot/` (trừ `print/plates` ở nhóm 2), `docs/vipla/armors/Tusker/lower-body/{check,drawings,part-codes.json,README.md}`: chưa commit, chỉ có trên máy này.
- `docs/vipla/tools/{lower-body,legs,brand}`, `docs/vipla/brand/{guideline,logo/v2}`, `docs/R&D/print-study`: chưa commit.
- `docs/vipla/armors/Tusker/legs4/{blender,video}`: cảnh Blender và clip gốc của tập 2; dựng lại mất nhiều giờ GPU. Bản nháp `video/out/vipla_ep2_legs_draft.mp4` (156 MB) là của content-creator, để họ quyết.
- `env/cache/legs4` (78 MB): mã làm video đọc STL đã vá ở đây.
- `env/cache/lower-body/before-140` (122 MB): `check_motion.py` đọc để so trước và sau.
- `env/cache/whole-robot/check/aee94e401da0`: kết quả đo mới nhất.
- `env/venv`, `env/tools/{rust,prusaslicer,uvtools}`, `env/models/u2net`.
- Trong `docs/vipla/armors/Tusker/{vpii,resin,shell,sculpt,interface,legs4/print}` và `docs/vipla/frames`: mọi thứ ngoài `.sl1` đều đang nằm trong git, đừng xoá tay.

## Không phải của builder
`env/cache/{lower-body-139-parts,lower-body-140-parts-0100,lower-body-repair,lower-body-test-pieces,stand2,env}`: của bạn hoặc các agent của bạn, bạn quyết.

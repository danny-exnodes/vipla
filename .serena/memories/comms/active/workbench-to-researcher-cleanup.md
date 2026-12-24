# workbench → researcher: thứ bỏ được và thứ không được xoá (2026-12-24 16:40)

Chỉ liệt kê, chưa xoá gì. Dung lượng đo lúc 16:35. Đường dẫn tính từ gốc kho.

**Cập nhật 16:55:** hai lượt đã xong, danh sách dưới đây dùng được ngay khi Danny duyệt. `close` nay chỉ còn báo cáo nhỏ, không cần xoá. Thêm: `env/cache/workbench/*-light-6767f60f-*`, `*-light-bea8a458-*`, `*-light-d7c6bc77-*` (1.830 tệp, khoảng 34 MB theo kích thước tệp) là hình nhẹ của ba bản mã cũ, không gì đọc nữa; giữ `*-light-f5b3ce7a-*`.

## Bỏ được sau khi Danny duyệt

| Đường dẫn | MB | Vì sao bỏ được | Tạo lại |
|---|---|---|---|
| `env/cache/workbench/*.npz` | khoảng 410 | hình đã đọc sẵn của các cụm, chỉ để mở nhanh | tự tạo khi chạy `wb.py check` hoặc `serve` |
| `env/cache/workbench/pairs.sqlite*` | khoảng 60 | kết quả từng cặp mảnh đã tính | tự tính lại; lần kiểm tra đầu mất vài phút thay vì vài giây |
| `env/cache/workbench/steps`, `stress` | 5 | kết quả bước lắp và độ bền đã tính | tự tính lại |
| `env/cache/workbench/t3_*.py` (7 tệp) | dưới 1 | mã thử lẻ ngày 23/12, không ai dùng; chưa rõ phiên nào tạo | không cần |
| `env/cache/workbench-sdd/{fix-core,fix-escape,s1,s2,t-core*,t-escape,t-page}` | khoảng 55 | mã thử của các lượt sửa và thử độc lập | không cần; kết quả nằm trong `final-*-report.md` |
| `env/cache/workbench-sdd/*-shots` | khoảng 32 | ảnh nháp của trang xem | ảnh dùng thật ở `docs/R&D/workbench/shots/` |
| `env/cache/workbench-sdd/close` | 44 | kho đo tốc độ, chỉ bỏ sau lượt đo cuối | `close/r4.sh` |
| `C:/Users/ADMIN/AppData/Local/Temp/wb-*`, `wbt-*`, `wbprof*.py` | khoảng 55 | thư mục tạm của bài thử | tự tạo khi chạy bài thử |

Xoá `*.npz` và `pairs.sqlite` khi trang xem ở cổng 8777 đang mở thì trang sẽ lỗi: tắt trang trước, hoặc để nguyên hai thứ này.

## KHÔNG được xoá
- `env/cache/workbench/reference/` (88 MB): bộ thân dưới 23/12 18:51 mà bài thử dựa vào. Không có lệnh nào tạo lại được.
- `env/cache/workbench/snapshots`, `builds`, `imports`, `exports`: bản người dùng lưu hoặc sửa tay.
- `env/cache/workbench-sdd/ui/` (65 MB): bản thiết kế lại giao diện, CHƯA đưa vào `docs/`. Mất là mất việc.
- `env/cache/workbench-sdd/public/`: cửa chỉ xem của link công khai.
- `env/cache/workbench-sdd/progress.md`, `final-*.md`, `ui-brief.md`: sổ việc và báo cáo.
- `docs/R&D/workbench/` cả thư mục: chưa commit, chỉ có một bản trên máy này.

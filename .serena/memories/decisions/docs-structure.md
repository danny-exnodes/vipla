# Cấu trúc bộ tài liệu Vipla (chốt 2026-12-18, Danny)

Bộ chuẩn nằm ở `docs/vipla/`. Hai thư mục gốc `docs/khung_mkII` và `docs/runner_kit` là tài liệu đối chiếu: **không sửa**.

- Tổ chức theo sản phẩm: `standards/`, `frames/VPI/`, `armors/Tusker/`, `tools/runner-kit/`, `platform/`.
- Tên file/thư mục/định danh tiếng Anh; nội dung tiếng Việt.
- Chỗ chưa biết ghi `?`. Số liệu trong README sinh từ file JSON bằng mã, không gõ tay.
- Đời khung mới = thư mục mới (`frames/VPII/`), không sửa đời cũ.
- Ánh xạ tên cũ → mới: `docs/vipla/MIGRATION.md`. Tên sản phẩm: `mem:decisions/naming-convention`.

**Why:** Danny muốn bộ tài liệu hoàn toàn mới, chuẩn hoá, làm nền cho printing farm platform; giữ gốc để so.

**Giữ nguyên có chủ ý:** tên tư thế tiếng Việt trong `poses.json`/`servo_loads.json` (phải đổi đồng bộ với mã cloud).

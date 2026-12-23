# H6: đối chiếu các thông số tài liệu lệch nhau (2026-12-21)

Nguồn yêu cầu: `docs/R&D/03-council-review.md` §2, chuyển qua phiên researcher (Danny cho phép). Đã kiểm bằng mã và tệp cấu hình.

| Điểm lệch được nêu | Thực tế trong mã / dữ liệu | Kết luận | Đã sửa |
|---|---|---|---|
| Khe chốt 0,2 mm (style.json) / 0,05 mm / 0,1 mm | `pins.gap` = 0,2 là **khe giữa đầu trụ chốt và mặt khung**, không phải khe lắp. Khe lắp: lỗ lục giác 3,1 với chốt 3,0 = 0,05 mỗi phía. 0,1 mm trong `resin-production.md` là **khe giữa hai mảnh ghép** (`SEAM`) | Ba con số là ba khe khác nhau, không mâu thuẫn; tài liệu ghi thiếu tên | Bảng §2 `standards/resin-production.md` tách đủ 4 loại khe |
| Khe giáp – khung 0,3 (style.json) / 0,6 (resin-production.md) | make_shell dùng `gap` của từng khâu trong style (0,3); 0,6 chỉ là mặc định khi style không ghi | Tài liệu cũ | Sửa `resin-production.md` thành 0,3 (bộ Tusker VPII) |
| `allow_glue: true` trong khi verify ghi không cần keo | Cờ quy trình: make_shell giữ tạm mảnh chưa có chốt (đánh dấu "CẦN KEO") để `pin_fix.py` thêm chốt; `verify_shell.py` tiêu chí 3 đánh trượt mọi mảnh còn "CẦN KEO". Bộ giáp giao ra không dùng keo | Không phải keo trong sản phẩm; tên cờ dễ hiểu lầm | Ghi chú tại đây; đổi tên cờ khi sửa make_shell lần tới |
| 134 tư thế (báo cáo) / 290 (spec) | `verify_shell.py` (giáp × giáp) chạy 134 tư thế của `poses.json`; `frame_check.py --dense --caps` (khung × khung × mảnh gối) chạy 290 | Hai phép kiểm khác nhau, spec ghi gộp | Vòng dựng tới: chạy thêm verify giáp trên bộ 290 tư thế |

Còn mở: khe 0,3 mm và 0,05 mm chưa được xác nhận bằng bản in (máy in đang đặt mua) → mẫu thử H4.

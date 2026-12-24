# Bàn thợ (workbench): bộ kiểm tra và trang xem cụm robot

Nơi ở: `docs/R&D/workbench/` (`README.md` cách dùng, `SPEC.md` yêu cầu, `RESULT.md` số đo và giới hạn). Trạng thái 2026-12-24 16:40: chạy được, mọi lỗi "đạt sai" đã tìm thấy đều đã sửa; lõi đã chốt, 1.161 bài thử đạt; giao diện mới xong bản đầu, chờ Danny duyệt, xem `mem:checkpoint/workbench-2026-12-24`. **Kiểm tra nhanh báo OK không nói gì về lực servo** (không tìm tư thế nặng nhất): phải chạy `--full`. Dòng cuối `OK, but N ways run into parts…` nghĩa là có bước lắp đi xuyên mảnh mà tệp cụm không khai: phải đọc NOT TESTED. Trang cho người ngoài: `mem:decisions/workbench-public-page`.

## Dùng
- `wb.py check <thư mục cụm> [--full] [--json tệp] [--jobs n]`: mã trả về 0 không thấy lỗi, 1 có lỗi, 2 không kết luận được.
- `wb.py serve <thư mục cụm> [--port 8777]`: trang xem 3D ở 127.0.0.1. `wb.py least`: bảng góc nhỏ nhất. `wb.py notes`: ghi chú từ trang.
- Chỉ đọc thư mục cụm; mọi thứ ghi ra nằm ở `env/cache/workbench/` (giới hạn 600 MB). `env/cache/workbench/reference/` là bộ mẫu của bài thử, **không xoá**.
- Bài thử: pytest với `--basetemp` ngoài kho, và `node --test` cho tệp `.mjs`. `test_wrong_ok.py` tự mở 6 tiến trình.

## Điều cần biết
- `OK` chỉ nghĩa là không thấy lỗi trong những gì đã thử. Luôn đọc mục NOT TESTED.
- Bộ này gộp cả thân trên (crunch, cổ, tay, avoid, least_angle). Bản sao ở `docs/R&D/upper-body/tools/wb/` là bản cũ, còn các lỗi C1-C7, F1, F2 dưới đây; chủ của nó tự quyết lúc nào chuyển sang.
- Không kiểm: in thật, độ dày thành (chưa có trong `check`), `bend_mm` và biến dạng của ngàm là số tệp khai.

## Bài học (các kiểu "đạt sai" đã gặp)
- **Trả lời từ bộ nhớ phải cho cùng kết luận với tính từ đầu.** F1: hỏi mảnh chặn cũ trước nên không bao giờ thử cặp mảnh cùng rơi ra. Nhớ sự kiện (mảnh này chặn chỗ này), không nhớ kết luận.
- **Chốt khít đặt nghiêng** (khe 0,01-0,02 mm) từng bị báo giữ được vì chỉ thử 10 hướng (F2). Hướng nào chưa xét rõ thì báo "not proven", không báo "holds".
- **Tên mảnh hay tên khớp không được âm thầm quyết định điều gì** (hip_pitch đếm ngược, flange đi theo đùi, knee chỉ thử một đầu khoảng góc).
- **Cái gì bị bỏ qua, đi theo hay không tính được thì báo cáo phải nêu tên.** Khoá lạ hoặc mâu thuẫn trong tệp cụm thì từ chối kèm lý do.
- **Người thử phải khác người dựng.** Bài thử của người dựng đều đạt trong khi thử độc lập tìm ra 9 lỗi nặng, thử lại sau khi sửa tìm thêm 5.
- **Lưới góc thưa giấu va chạm thật.** Thử cặp khớp cách 15° thay vì tới 30° lộ ra hai đế giày chạm nhau 18 mm³ ở bộ mẫu cũ. Vật chắn hẹp hơn lưới vẫn lọt; báo cáo ghi bước góc lớn nhất.
- Máy tắt đột ngột lúc 09:42 ngày 24/12 khi đang chạy nặng, nguyên nhân chưa rõ. Giữ tối đa 8 tiến trình cho cả nhóm việc.

Báo cáo từng lượt: `env/cache/workbench-sdd/final-*-report.md` (chỉ có trên máy này).

# Quy tắc dựng video và dùng máy (Danny)

## Video (2026-12-21, sau khi xem showreel bản đầu)
Nguyên văn: "nên đảm bảo toàn bộ video đều show đầy đủ 100% kích thước của robot lẫn concept mà không cắt mất chi tiết nào".
- Robot, cụm đang lắp và ảnh concept luôn nằm trọn trong khung; không cắt cận, không phóng quá khung. Chữ ở cột riêng, không đè lên robot.
- Video chân (`docs/vipla/armors/Tusker/legs4/video/`): cột chữ bên trái 31 % bề ngang; `build_blend.py` tự tính khoảng cách máy quay để không cắt hình.

## Kiểu lắp ráp (2026-12-23)
Nguyên văn: "thể hiện từng chi tiết module nhỏ, xong ráp từ từ vào ấy. làm được thêm effect, vfx, sfx nữa thì càng hay, giống phim bom tấn transformer".
- Dựng bằng `build_cine.py` (hình), `check_cine.py` (kiểm mọi khung: không cắt hình, không chạm sàn, mảnh đã đóng nằm yên), `cine_sound.py` (tiếng, tổng hợp bằng mã), `cine_post.py` (loé sáng, chữ, mã hoá).
- Danny duyệt 2026-12-23: bullet time; lấp lỗ vít trống trên hình (chỉ hình, không phải tệp in); hai câu đọc E2-08b, E2-08c; đưa cả tập về nền tối.
- Góp ý bố cục, nguyên văn: "nên cho các phần module rời xa nhau ra hơn, hiện tại ở gần quá nên có đoạn phần module bay phía trước che mất phần khung xương đang lắp ráp". Quy tắc rút ra: mảnh chờ không chồng lên cụm đang ráp trên hình và nằm phía sau trục; mảnh bay vào vòng phía sau, trừ mảnh phải lắp từ phía trước. Hàm `spread()` trong `build_cine.py`; đo bằng `check_occlusion.py`.
- 2026-12-23, sau bản xem trước, Danny bỏ kiểu máy quay tự xoay 360°, nguyên văn: "chúng ta sẽ vẽ 1 bản vẽ mesh blue-print cho toàn bộ cái chân, giữ cố định góc máy, khi thực hiện lắp ráp ở đâu, thìch cho camera di chuyển và zoom vào đoạn đấy. như vậy vừa điện ảnh, vừa giải quyết luôn vấn đề khi chạy cảnh lắp ráp mặt sau chân sẽ không thấy". Đoạn lắp ráp vì vậy được phóng vào chỗ đang ráp (ngoại lệ của quy tắc hiện đủ 100 %).
- Danny cho làm video với mẫu còn vít, ẩn vít trên hình ("trên video không thấy được mấy chỗ đó"). Chỉ áp dụng cho video; gói in và bản vẽ vẫn theo `mem:decisions/no-glue-no-screws`. Câu "Không một con vít" trong lời đọc tập 2: Danny quyết giữ, dù mẫu đang chiếu còn vít ẩn (`legs4/video/kich-ban.md`, mục "Chuyện vít"). Quyết định này chỉ cho tập 2; tập sau nếu lời khác với mẫu đang chiếu thì hỏi lại Danny.

## Dùng máy (2026-12-23)
Nguyên văn: "ưu tiên cho builder và content-creator dùng GPU, tránh đụng vào CPU gây xung đột researcher."
- Dựng hình bằng Cycles OptiX, mã hoá bằng NVENC.
- Mức builder tự đặt: tối đa 2 tiến trình CPU, ưu tiên thấp (`parts.low()`); Blender `-t 4`.
- Ổ D còn ~5,8 GB, ổ C ~34 GB (đo 2026-12-23): khung PNG tạm để trên C, xoá sau khi mã hoá.

# Checkpoint: content-creator — 2026-12-24 (cập nhật 21:20, đủ để phiên trống làm tiếp)

## Đang ở đâu
- Phim ngắn "Bảo vệ thành phố": Danny xem clip phố 2 (H3, 2K) và nói **"mức này tạm ổn"**, chê người trên phố mặc giống nhau và không thấy biểu cảm; **chốt 24 hình/giây**.
- **Yêu cầu mới nhất của Danny (21:20):** cho xem thử hai phân đoạn: (1) robot **lắp ghép**, (2) robot **múa võ kungfu Trung Hoa**. "mấy đoạn có chuyển động như này rất quan trọng, anh cần test mức độ điện ảnh và khả năng đạo diễn". Đang làm.
- Cả phim 2 phút vẫn chưa được duyệt. Nhạc phim bản 4 đã duyệt.

## Đã làm hôm nay
- Tập 2: Danny đã đăng. Bộ hậu kỳ, thư viện âm thanh, nhạc logo bản C, nhạc phim bốn bản: `mem:decisions/postfx-sound-and-vfx`.
- Phim: bản Cycles và clip H3 đầu bị chê; tìm ra nguyên nhân, đọc repo hướng dẫn Danny gửi, viết lại lời, dựng hai clip phố, làm công cụ nâng 2K theo quy trình của Danny. Tất cả bài học và số đo: `mem:decisions/cutscene-robot-film`.
- Mẫu robot cho phim bỏ ống đỡ của đế; quái bỏ sừng má, thêm hai sừng lớn; cú chém chậm hơn (không khớp nào vượt giới hạn, đã đọc kết quả giải).

## Bước tiếp theo
1. Lắp ghép: `phim.py … E` (mảnh bay vào đúng thứ tự lắp thật), đan với H3.
2. Kungfu: dựng động tác trong giới hạn khớp bằng `motion.py`, làm previs, đưa H3 (khung đầu Qwen + video tham chiếu).
3. Cú chém: khung đầu từ khối tạm có xe và người đúng cỡ (`h3/khung-chem.txt`), rồi H3.
4. Gửi bảng cảnh cả phim để Danny duyệt; nói rõ điều kiện giấy phép H3 trước khi đăng công khai.

## Câu hỏi còn treo với Danny
- `h_visor` trong mẫu in có làm thành kính đen bóng không (chưa giao builder)?
- Cảnh sương che bàn chân robot có tính là "hiện đủ robot" không?

## Tệp (chưa commit)
- `docs/vipla/tools/cutscene/`: sửa `phim.py`, `robot.py`, `beast.py`, `nhat-chem.json`; mới `h3/` (`may.py`, `h3.py`, `nang2k.py`, các tệp lời `.txt`). README chưa có mục khối tạm → Qwen → H3 → 2K.
- Hình và clip: `env/cache/cutscene/h3/` (git bỏ qua). Thư mục tạm `<scratchpad>/film2`: mất thì dựng lại theo README của `tools/cutscene`.
- `docs/vipla/library/`, `docs/vipla/tools/postfx/`: xong, chờ commit.

## Đang chạy
- ComfyUI ở cổng 8188 do phiên này bật, xong việc phải tắt. Một việc GPU nặng một lúc (khoá `gpu_run.py`).

## Lời dặn của Danny còn hiệu lực
- Hiện đủ robot (trừ vài cảnh cận trong phim ngắn), chữ không đè robot. Không nói robot đã in hay tự đi được; ghi "3D SIMULATION · NOT PRINTED YET" và ghi rõ hình AI. Miệng robot là kính đen, không phát sáng.
- Cài đặt chỉ trong `en-gunpla/env/`; ổ D giữ ≥ 6 GB; tải tệp phải hỏi trước. Bàn với builder trước khi ghép phim.

## Rủi ro
- Agent không nghe được và không xem được phim đang chạy, chỉ xem từng khung và đo; Danny là người chấm.
- `docs/vipla/library/` chưa commit: mất là phải làm lại.

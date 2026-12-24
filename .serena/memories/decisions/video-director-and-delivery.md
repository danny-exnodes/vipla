# Đạo diễn video và cách giao tệp lớn cho Danny (2026-12-23/24)

Cách dựng, đo tiếng, lỗi khi làm phim: xem `mem:decisions/assembly-video-workflow`, không chép lại ở đây.

## Ai quyết phần nào
Danny, 2026-12-23, nói về tập 2: "giao toàn bộ cho em làm đạo diễn, không cần hỏi anh. lưu ý trao đổi với bên builder nhé không tự ý làm 1 mình sẽ bị nhầm lẫn".
- Content-creator tự quyết nhịp, hình, lời, chữ, cách ghép; phải bàn với builder trước khi ghép.
- Cách hiểu của content-creator: quyền này không gồm đăng ra ngoài, xoá dữ liệu người khác, in, dịch vụ trả tiền. Danny nói câu này cho tập 2; áp dụng cho tập sau là suy ra.
- Bài đăng Facebook: Danny muốn "ngắn gọn súc tích thôi, như văn nói cho gần gũi". Danny tự đăng.

## Giao tệp lớn cho Danny
| Cách | Giới hạn đã gặp |
|---|---|
| Gửi thẳng trong phiên (SendUserFile) | tối đa 30 MiB mỗi tệp. 169 giây: 720p H.264 `-cq 30 -maxrate 1300k` ra 21 MB; 1080p phải dùng HEVC khoảng 1180 kbit/s |
| Kết nối Google Drive | khoảng 7 MB mỗi tệp |
| Đường hầm nhanh Cloudflare | 23/12 thử 5 lần, tên miền không lên DNS; ngày 11/12 còn dùng được; nguyên nhân `?` |
| ngrok | dùng được, Danny đã tải bản 278 MB. Trình duyệt hiện trang cảnh báo, bấm "Visit Site" |

Khi mở đường hầm:
1. Máy chủ chỉ phục vụ đúng một tệp, nghe ở 127.0.0.1, đường dẫn khác trả 404.
2. Kiểm tra cổng đúng là máy chủ của mình (mã 200, đúng số byte, gốc trả 404) TRƯỚC khi mở. Ngày 23/12 một phiên khác đã chiếm cổng 8791 vừa bỏ trống và đường hầm trỏ nhầm vào đó; link chưa kịp hoạt động nên không lộ gì.
3. Đặt giờ tự tắt; tắt ngay khi Danny báo đã tải. Không in mã xác thực ngrok.
4. Claude Code có thể tự tắt tiến trình nền khi máy thiếu bộ nhớ (đã gặp sáng 24/12). Mở lại thì ngrok đổi địa chỉ, phải gửi link mới.

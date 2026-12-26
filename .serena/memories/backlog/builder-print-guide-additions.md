# Backlog (builder): bổ sung sách "Hướng dẫn in 3D"

**Danny, 25/12/2026:** được đề nghị bổ sung ngay thì trả lời "chưa cần, ghi nhớ việc này vào serena". Chỉ làm khi Danny bảo. Nên làm trước khi in bàn chính, gộp một lần với số thật để Danny chỉ phải thay tệp trên Drive một lần.

Sách: `docs/vipla/tools/resin/make_guide.py` → `whole-robot/drawings/VPII-Tusker-print-guide.pdf` (24 trang, bản trên Drive giống hệt).

## Cần thêm
0. **Quan trọng nhất: hộp thoại "Model ... is damaged. Perform automatic repair?" thì chọn `Skip`, không chọn `Repair`.** Repair xoá các mảnh nhỏ rời: 25/12/2026 bàn chân trái 11 mảnh còn 8 (mất H48, H50, H52), Danny tự tìm ra. Sau khi mở tệp phải đếm mảnh so với sơ đồ trước khi Slice.
1. **Phần mềm trên MacBook** (Danny cắt lớp bằng MacBook, đã vướng thật ở các chỗ này):
   - Cài CHITUBOX bản macOS (kéo vào Applications), mở khoá ở Privacy & Security nếu bị chặn.
   - Chỗ chỉnh thông số: `Slice Setting` góc dưới phải → thẻ `Print`, `Advance`; thẻ `Machine` chỉ để đối chiếu 15120 × 6230 và 211,68 × 118,37 × 220.
   - Hai nút Save: góc trên trái chỉ lưu dự án; nút xanh góc dưới phải, hiện sau khi Slice, mới xuất `.ctb` hoặc `.goo`.
   - Chép qua USB rồi Eject; trên máy in bỏ qua tệp bắt đầu bằng `._`.
   - Hình đã khoanh: `env/cache/whole-robot/in-thu/thong-so-1.png`, `thong-so-2.png`, `xuat-tep.png` (gốc là ảnh của CHITUBOX và Elegoo, chụp trên Windows; nên thay bằng ảnh chụp máy của Danny).
2. **Phiếu riêng cho từng bàn trong 12 bàn chính:** ảnh có mã, màu, lượng resin, số lớp, mảnh dễ gãy, mặt phải gọt (cột `chan_tren_mat_ghep` trong `supports.csv`), gỡ giá đỡ trước hay sau khi sấy. Hiện chỉ có trang 17 chung cho cả 12 bàn.
3. **Nhắc rõ ở trang 11:** `in-thu-0` phải chạy từ `Tool` › `Resin calibration`; in từ mục `Print` thì tám miếng phơi như nhau.
4. **Số thật** sau khi thử: thời gian phơi đen và trắng, thời gian chiếu đèn, giờ in, chỗ nút tạm dừng, độ vừa của chốt.
5. **Đã thấy trên máy thật (ảnh của Danny, 25/12/2026):**
   - Màn hình đang in: hàng nút dưới cùng, từ trái qua: thanh chỉnh, tạm dừng (hai vạch), dừng hẳn (ô vuông), đồng hồ. Thay cho chỗ `?` ở trang 10.
   - Màn hình này hiện phơi lớp thường và lớp đáy của tệp: nhìn đó để biết thông số đã vào tệp chưa.
   - Print mode ghi `Fast` và `Standard`, không phải `slow` (trang 6).
   - Phần mềm trên MacBook có nút `Save Sliced File`, `Network Transmission`, ô `Wait Before Cure`, `Wait Before Release`, `Wait After Release`: khác tên trong bảng trang 9, giống Elegoo SatelLite. Hỏi Danny đang dùng phần mềm nào rồi viết theo đúng phần mềm đó. Danny sửa thông số xong thì tệp in nhận đúng số.
   - Giờ in thật: 1736 lớp, máy báo 5 giờ 21 phút ở chế độ Standard, khoảng 11 giây một lớp (ước lượng cũ trong `plates.json` là 5,6 giây).

Xong thì xoá memory này và báo Danny thay bản trên Drive.

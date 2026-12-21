# Kịch bản showreel: VIPLA – VPII TUSKER (bản 2, Danny viết lại)

Ngày 2026-12-21. Lời đọc: Danny. Biên tập và kiểm số: Claude. Trạng thái: **đã duyệt, đã dựng bản chỉ có lời đọc.**

Nguồn số liệu: `docs/vipla/research/2026-12-20-vpii-tusker-report.md`, `2026-12-19-fidelity-90.md`.
Lời đọc dùng để sinh giọng: `docs/vipla/showreel/vo-lines.json` (nguồn chuẩn; bảng dưới chép lại để đọc).

## Thông số

- Thể loại: Cinematic Engineering Story. 16:9, 1920×1080, 30 fps. Nền tối, chữ trắng, điểm nhấn vàng.
- Độ dài: mục tiêu của Danny 90–92 giây. Lời bản 2 dài hơn: ước 100 giây tiếng nói ở 4 âm tiết/giây (xem "Chờ xác nhận" 1).
- Chữ trên màn hình: tiếng Anh (theo bản của Danny).
- Giọng: VieNeu-TTS v3 Turbo, chạy trên máy. Mẫu nghe thử ở `docs/vipla/showreel/audition/`.
- Chỉ dùng tư liệu có sẵn trong `docs/vipla/`. Logo VIPLA: concept ở `docs/vipla/brand/logo/`.

## Phân cảnh

Mốc giây là của bản 90–92 giây; khi dựng, mốc đi theo độ dài thật của từng câu đọc.

| # | Giây | Hình | Lời đọc | Chữ trên màn hình |
|---|---|---|---|---|
| 1 Khởi đầu | 0–6 | Cận cảnh concept Tusker đã chọn | Có một ý tưởng rất đơn giản: nếu đã vẽ được một con robot đẹp như thế này… tại sao không thử làm cho nó chuyển động thật? | VIPLA · VPII TUSKER |
| 2 Tìm ra hình dáng | 6–18 | Bản v01, các concept chạy nhanh, dừng ở bản cuối | Ban đầu, AI còn vẽ cả một cái đầu voi lên bộ giáp. Nghe cũng thú vị đấy! Nhưng để ra được Tusker hôm nay, chúng tôi đã phải thử đi thử lại gần năm mươi phiên bản. Cuối cùng, chọn một thiết kế trắng bóng, bụng carbon, với hai chiếc ngà dài như kiếm. | v01 → v09 · ~50 CONCEPTS |
| 3 Vấn đề đầu tiên | 18–29 | Concept đối chiếu giáp đầu tiên trên khung VPI, bản đồ xanh/đỏ | Rồi đến lúc biến bản vẽ thành thứ có thể lắp ráp. Bộ giáp đầu tiên đạt đủ cả mười tiêu chí kỹ thuật. Nghe có vẻ ổn, đúng không? Nhưng khi đặt cạnh concept… nó chỉ giống được 47 phần trăm. | 10/10 TECHNICAL CRITERIA · 47% MATCH |
| 4 Đụng giới hạn | 29–40 | Zoom vùng đỏ ở vai, tay, bàn chân | Chúng tôi thử sửa tiếp. Rồi thử thêm. Nhưng có một vấn đề: dù chỉnh thế nào, độ tương đồng cũng không thể vượt qua 81 phần trăm. Lúc này mới nhận ra… vấn đề không nằm ở bộ giáp. Chính cái khung robot ban đầu đã quá lớn so với thiết kế. | 81% – THE LIMIT |
| 5 Thay đổi cách tiếp cận | 40–54 | Khối 3D, bộ xương, mô-đun khớp, khung VPII | Vậy là phải làm lại cách tiếp cận. Thay vì có khung robot rồi mới tìm cách mặc giáp cho nó, lần này chúng tôi làm ngược lại: lấy concept làm gốc, rồi để mã tự tính toán và xây dựng bộ khung bên trong. / 22 servo, 33 bánh răng, 267 vị trí bắt giáp. Tất cả được tính toán từ cùng một mô hình. | 22 SERVOS · 33 GEARS · 267 MOUNTING HOLES |
| 6 Kiểm chứng chuyển động | 54–64 | Chuỗi chuyển động, các tư thế | Và rồi đến phần thú vị nhất: cho robot thử chuyển động trước cả khi in ra. Hàng trăm tư thế được mô phỏng. Không có va chạm nào. | **290** POSES · 0 COLLISIONS |
| 7 Hoàn thiện thiết kế | 64–83 | Sáu vòng giáp, tám góc nhìn, bản vẽ, bàn in | Bộ giáp trải qua sáu vòng hoàn thiện. Từ 62, lên 72, rồi 82… và cuối cùng đạt 86 phần trăm tương đồng. Một thiết kế gồm 42 mảnh, cùng toàn bộ bản vẽ kỹ thuật để chuẩn bị chế tạo. | 62% → 72% → 82% → 86% / 42 ARMOR PARTS · 16 A3 DRAWINGS · 10 PRINT BEDS |
| 8 Kết thúc | 83–92 | Concept và render cạnh nhau, rồi logo VIPLA | Chưa có bản in vật lý. Nhưng chúng tôi đã có một thiết kế đạt 86 phần trăm, đang tiến tới cổng 90 phần trăm, với giới hạn kỹ thuật hiện tại là 93,5. / Một ý tưởng bắt đầu từ hình ảnh. Một bộ máy được xây dựng bằng mã. Và một con robot đang dần trở thành hiện thực. | 86% → 90% GATE → 93.5% CEILING / VIPLA |

## Claude đã sửa so với bản Danny gửi

- Cảnh 6: `294 POSES` → `290 POSES`. Báo cáo ghi 290 tư thế ("hai trăm chín mươi tư thế" ở bản 1 đọc nhầm thành 294).
- Cảnh 8: thay câu "Đó là Tusker. Một ý tưởng, được biến thành kỹ thuật… bằng mã." bằng câu kết ba tầng Danny đề xuất.

## Danny đã chốt (2026-12-21)

- Độ dài theo lời đọc (bản dựng: 106,9 giây), không cắt lời.
- Giữ nguyên lời thoại, kể cả "Chúng tôi thử sửa tiếp. Rồi thử thêm." ở cảnh 4.
- Giọng Hải Đăng (VieNeu-TTS v3 Turbo).
- Logo "s1001": Claude hiểu là hướng a (lục giác), `brand/logo/vipla-logo_a_s1001_v01.png`. `?` Danny chưa nói rõ hướng.
- Nhạc chèn sau. Điểm cắt đặt theo lưới 128 BPM; mốc ở `docs/vipla/showreel/out/timeline.json`.

Chú thích 9 mảnh dán keo: Danny chưa trả lời; bản dựng để một dòng chữ nhỏ ở cảnh 7 (đề xuất của Claude).

Dựng bằng `docs/vipla/tools/showreel/make_showreel.py`.

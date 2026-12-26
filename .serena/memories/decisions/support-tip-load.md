# Quyết định (builder): đầu chân đỡ phải to hơn, đo bằng lực bóc

**Chứng cứ (bàn chân trái, in 25/12/2026, resin đen Jamghe ABS, phơi 2,6 giây):** vỏ gót G14 rơi khỏi giá đỡ ở cao độ 22,75 mm trong 31,0 mm, cụt mép dưới; các mảnh khác in xong tới 82 mm. Danny thấy qua việc giáp hở khi lắp.

**Thước đo:** diện tích lớp đang bóc chia cho tổng diện tích đầu chân đỡ (mm²/mm²), lấy lớp nặng nhất. G14: 50 (12 đầu chân), rơi ngay sau đỉnh. Bảy mảnh in xong: 20 đến 39. H48, H50, H52 không tính vì bị nút Repair xoá trước khi in (`mem:decisions/slicer-skip-repair`). Chỉ có một mảnh rơi làm mốc, nên ngưỡng thật nằm đâu đó giữa 39 và 50.

**Mức nhận từ nay: không quá 30.** Công cụ: `env/cache/whole-robot/chan-phai/tai_chan.py <tên bàn>`.

**Cách sửa cho bàn chân phải:** `env/cache/whole-robot/chan-phai/manh.py` ghi đè `supports.py`: bán kính đầu chân 0,28 mm (cũ 0,20), trên mặt ghép 0,21 (cũ 0,15), 7 mm² mỗi đầu (cũ 10), đầu nặng nhất 14 (cũ 20). Đổi lại: vết chân to hơn một chút, phải gọt kỹ hơn.

**Chưa làm:** 12 bàn chính (`docs/vipla/tools/lower-body/supports.py`, `print/plates-supported/`) vẫn dùng đầu chân cũ. Phải đo và dựng lại trước khi Danny in bàn chính, sau khi bàn đen chân phải cho thấy đầu chân mới giữ được.

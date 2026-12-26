# Tệp in chân phải nhìn xuyên thấu: kế hoạch

> Làm tuần tự trong phiên builder (superpowers:executing-plans); cuối cùng một lượt kiểm độc lập. Danny đã duyệt thiết kế và bảo chuẩn bị tệp (26/12/2026), không hỏi lại từng bước.

**Goal:** các bàn in một màu, chỉ chân phải, đã có giá đỡ và qua kiểm cắt lớp, gửi Danny từng màu theo thứ tự đen → trong suốt → trắng.
**Architecture:** lấy mảnh và hướng in từ `print/plates` (kể cả bàn chờ servo), giá đỡ từ `supports.one` trên mảnh trái rồi lật gương, xếp dày theo hình chiếu thật, cắt lớp và dò lỗi bằng `check_supports.one`.
**Spec:** `docs/superpowers/specs/2026-12-26-tusker-chan-phai-xuyen-thau-design.md`

## Global Constraints
- Không sửa `docs/R&D`, mẫu của researcher, các bàn chính thức, `supports.py`, `check_supports.py`. Mã và kết quả nằm trong `env/cache/whole-robot/chan-phai/` (git bỏ qua). Không commit.
- Không keo, không ốc. Ưu tiên CPU thấp, tối đa 2 tiến trình tính.
- Bàn 211,68 × 118,37 × 220 mm; lớp 0,05 mm; tệp `chan-phai-<màu>-<số>.stl`.

## Review Focus
1. Mảnh bị lật nhầm bên (trái thay vì phải): so từng mảnh trên bàn với `print/stl/*_R.stl`, sai lệch < 0,003 mm.
2. Thiếu hoặc thừa mảnh: tập khối trên các bàn một màu đúng bằng danh sách trong `mau.py`.
3. Mảnh chờ servo (chưa từng có giá đỡ) còn chỗ chưa đỡ hoặc giá đỡ ăn vào chốt: `fails` rỗng, xem hình.
4. Món gộp vẫn là hai khối rời, hoặc trục giả không quay được trong lỗ: đếm khối = 1, đo khe theo từng cỡ.
5. Món gộp vướng đường lắp: thử lại bước 1, 3, 4, 18, 22, 23, 39, 40 với hình mới.

## Task 1: đen
- [ ] `manh.py`: `lay(khoi: list[str]) -> list[dict]` trả mảnh phải ở hướng in, khối đặc kèm giá đỡ; lưu đệm.
- [ ] `ban.py <màu>`: xếp dày, ghi STL, cắt lớp, dò lỗi, đối chiếu mục 1 và 2 của Review Focus; in ĐẠT hoặc KHÔNG ĐẠT.
- [ ] Chạy cho 16 mảnh đen, thêm giá chống; xem hình; gửi Danny.
## Task 2: trong suốt
- [ ] 38 mảnh; bàn đầu nhỏ, gồm mẫu khớp T14 T31 T33 T38 T40 T41 T43 T50 T67; gửi Danny.
## Task 3: trắng
- [ ] `gia.py`: 3 servo giả trục tròn đặc; tay quay gối + `link_pin`; hai tay quay cổ chân + chốt bi; `foot_riser` + hai chốt bi. Mỗi tay quay in nhiều cỡ lỗ (bước 0,02 mm) để chọn cái vừa chặt, có dấu cỡ.
- [ ] Thử đường lắp, giá đỡ, xếp bàn, kiểm; gửi Danny. Kèm mẫu uốn dây cổ chân bên phải tỉ lệ 1:1.
## Task 4: kiểm độc lập, ghi Serena, trả lời Danny

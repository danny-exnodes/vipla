# Gói in và sơ đồ lắp ghép cả robot (builder)

Mã: `docs/vipla/tools/lower-body/` (tên cũ, dùng cho cả robot). Ra: `docs/vipla/armors/Tusker/whole-robot/`. Lệnh sinh lại: `README.md` ở đó. Mẫu đầu vào: `docs/vipla/armors/Tusker/vpii-modular/whole-robot` (chép nguyên từ `docs/R&D/upper-body/whole/out`).

## Bản đồ mã
- `VIPLA_ROBOT` = `whole-robot` (mặc định) hoặc `lower-body` (bộ nửa dưới cũ).
- `parts.py` tên, mã, nhóm, vật liệu; `orient.py` hướng in; `make_print.py` STL, bàn, danh sách; `test_pieces.py` hai bàn thử; `buy_list.py` danh sách mua; `check_print.py` kiểm, phải in `ĐẠT`.
- `view_prep.py` → `render_views.py` (Blender) → `make_drawings.py` (`--book assembly`, `--book parts` chạy song song được).
- `texts.py` lời lắp nửa dưới; `upper.py` nửa trên: `HOLD` (mảnh chưa cho in và lý do), `STAGE` (công đoạn), `WAY` (hướng đưa vào). Hai tệp này viết tay: mẫu đổi thì phải đọc lại.
- `check_whole.py` kiểm độc lập (khối, tĩnh, chuyển động, 292 bước lắp, chỗ khó in). Bộ nhớ tạm theo mã băm của mẫu, dừng rồi chạy lại là làm tiếp.
- `pdf2png.ps1 -pdf <đường dẫn Windows> -out <thư mục> -width N -pages "1,3"`: xem lại PDF thành ảnh.
- `pdf_light.py <vào> <ra>`: bản PDF nhẹ (ảnh nén lại) để đưa lên Drive; mức nén đã dùng ghi trong README của gói. Sau khi nén, đổi cả hai bản ra ảnh rồi so từng tờ.

## Bài học
- Mã mảnh trong `part-codes.json` đã cấp thì không đổi, không cấp lại.
- Chỉ đổi lời hoặc `HOLD`: chạy `make_print.py`, `check_print.py`, rồi hai cuốn; khỏi dựng lại hình.
- Chỉ đổi `kinematics.json`: gói in không phải sinh lại; chép tệp rồi chạy `check_whole.py` các bước `self arms edge combo hunt report`. Nếu quy tắc chỉ siết thêm thì chép kết quả các bước `part static single step legstep wall pocket` sang thư mục mã băm mới, khỏi đo lại.
- **Bốc tư thế ngẫu nhiên không đủ để kết luận hết va chạm:** 6.800 tư thế không thấy gì trong khi phép dò xuôi dốc (`hunt`) thấy ngay. Luôn chạy `hunt`, và luôn có nhóm đối chứng với quy tắc cũ. Tầm góc khi dò phải bằng đúng `limits_deg` (researcher bỏ sót vì chỉ dò `crunch` từ −12, trong khi giới hạn là −25).
- Quy tắc dạng hộp dễ hở ở khe giữa hai hộp (chân gần thẳng: hip_roll dưới 1, hip_pitch −1 đến 1, knee dưới 30).
- `min_gap` của manifold3d quá chậm với các mảnh này; dùng đám mây điểm và cây tìm điểm gần nhất.

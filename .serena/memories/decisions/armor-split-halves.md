# Giáp ôm khung: chia hai nửa, che đường ghép (BẮT BUỘC, Danny 2026-12-23)

**Lời Danny, nguyên văn:** "không ổn. nếu để nguyên ống chân như vậy rất khó lắp vào khung xương, nên làm như cách của gundam, ống chân chia làm 2 nửa ghép vào 2 bên khung xương, phần mép nối chúng ta sẽ tách các mảng giáp nhỏ nằm phía trên, rồi ghép đè lên che vết. phần vết nào lộ ra, mà bản concept không có, thì cho phép nâng cấp bằng cách tạo thêm 1 mảnh giáp màu carbon thật thẩm mỹ, để ghép vào che vừa đúng đoạn ghép đó."

## Quy tắc
1. Vỏ ống chân chia **hai nửa**, ốp vào **hai bên** khung xương. Không dùng vỏ liền phải luồn khung vào.
2. Đường ghép được che bằng **mảng giáp nhỏ tách riêng, ghép đè lên trên**.
3. Đoạn đường ghép còn lộ mà concept không có nét ở đó: **được phép thêm một mảnh giáp màu carbon**, đẹp, vừa khít đoạn ghép.
4. Vẫn theo `mem:decisions/no-glue-no-screws`.

**Vì sao:** vỏ liền rất khó lắp vào khung; hai nửa thì lắp trực tiếp, dễ hiểu và dễ tháo như bộ kit.

**Thay thế:** thiết kế `shin_shell` một khối, khung luồn từ trên xuống (leg-straight, leg-snap, lower-body tới 19:00 ngày 2026-12-23).

## Mở rộng cho mọi cụm: được tự thêm giáp phụ lớp ngoài cùng (Danny, 2026-12-23)
**Nguyên văn, nói trực tiếp với researcher:** "concept là ảnh đẹp, nhưng nó chưa phỏng đoán được các mối ghép nằm đâu, nên trong quá trình làm, anh cho phép tụi em đưa ý tưởng thêm cho các mảnh giáp phụ, năm lớp ngoài cùng, mục đích che đi các đường mối ghép nhiều nhất có thể. học cách làm của gundam nhé"

- Áp dụng cho cả robot, không chỉ ống chân. Concept không cho biết mối ghép nằm đâu, nên không coi việc thiếu nét trong concept là lý do để hở mối ghép.
- Được tự đề xuất mảnh giáp phụ ở lớp ngoài cùng, mục đích che được nhiều đường ghép nhất. Học nguyên tắc của Gundam, không chép hình mảnh của Bandai.
- Cách hiểu của researcher (chưa phải lời Danny): ưu tiên đặt mối ghép vào nét hoặc ranh giới màu có sẵn trước, còn lộ mới thêm mảnh; phần không liên quan mối ghép vẫn theo concept; điểm khớp concept ghi riêng phần do mảnh thêm.

## Cách làm đã được duyệt, áp dụng cho cả mô hình (Danny, 2026-12-23)
**Nguyên văn:** "duyệt, thậm chí bản mới còn đẹp hơn, có điểm nhấn hơn. cho phép ghi lại kiến thức và cách làm này, áp dụng cho cả mô hình"
- Mẫu: ống chân `docs/R&D/shin-halves/`. Các bước, cách tạo hình và số liệu: `docs/R&D/17-split-armour-and-cover-pieces.md`.
- Tóm tắt: khung xong trước; vỏ hai nửa ốp ngang; đường ghép nằm dưới mảnh giáp ngoài cùng; mảnh đó khoá hai nửa bằng chốt vào mỗi bên và là điểm nhấn, nối tiếp nét có sẵn, đổi vật liệu ở chỗ gặp nhau.
- Điểm màu cả chân 89,4 % được duyệt vì phần giảm do mảnh che; ghi riêng phần này khi chấm điểm.
- `ankle_column` cũng chia đôi (Danny đồng ý).

## Bài học kỹ thuật (2026-12-23, researcher)
- Chốt xẻ trên mặt nghiêng: đo chiều dài lò xo trên STL, không tin số lý thuyết. Đo thành quanh lỗ chốt ở mọi hướng. Mảnh lộ ngoài dùng lưới 0,2 mm. Mảnh nhỏ cần ba chốt không thẳng hàng và chỗ cạy. Chi tiết: `docs/R&D/17-split-armour-and-cover-pieces.md`.

## Suy ra cho mảnh khác (đề xuất của builder, chưa phải lời Danny)
Mảnh giáp nào khép kín quanh khung (ví dụ `ankle_core`) nên được xét theo cùng quy tắc.

## Gợi ý chỗ che ở ống chân (builder, nhìn từ ảnh so concept)
- **Trước, phần dưới:** concept đã có nét viền một tấm ống chân, từ dưới gối xuống cổ chân. Tách tấm này thành mảnh riêng, đè lên đường ghép: không thêm nét mới.
- **Trước, phần trên:** từ mép trên tấm đó tới chữ V đen dưới gối còn lộ một đoạn ngắn: mảnh carbon mới.
- **Sau, phần dưới:** `calf_strip` (carbon, có trong concept) lắp từ ngoài, đè lên đường ghép.
- **Sau, phần trên:** từ mũi `calf_strip` tới khuyết sau gối còn lộ một đoạn ngắn: kéo dài mũi carbon hoặc mảnh carbon mới.

## Ảnh hưởng
- Researcher sửa mẫu: `mem:comms/active/builder-to-researcher-shin-halves`.
- Video lắp ráp dừng dựng bản cuối tới khi có mẫu mới: `mem:decisions/leg-video-blueprint`.

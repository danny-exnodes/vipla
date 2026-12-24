# 15. Chân không vít, không keo

23/12/2026. Chỉ là mô hình máy tính: chưa in, chưa bấm thử, chưa chịu tải.
Bản gốc tiếng Anh, đầy đủ số liệu: [`leg-snap/RESULT.md`](leg-snap/RESULT.md). Bảng mọi mối ghép: [`leg-snap/CONNECTIONS.md`](leg-snap/CONNECTIONS.md).

## Kết quả
Từ dưới hông trở xuống không còn vít, ren, đai ốc, bột trám hay keo. Bốn vít ở chỗ nối hông cũng đã bỏ khi gộp với cụm hông: xem [`16-lower-body-merged.md`](16-lower-body-merged.md).

| | Bản trước (`leg-sliding`) | Bản này |
|---|---|---|
| Số khối mỗi chân | 116 | 94 |
| Vít | 34 | 4 (ở hông) |
| Gối | −3° đến 90° | như cũ |
| Cổ chân | 18° lên/xuống, 9° nghiêng | như cũ |
| Lực dư servo gối, 6 V | 1,30 lần | 1,37 lần |
| Khối lượng | 221 g | 214 g |
| Dáng ngoài | – | lệch tối đa 0,01 điểm |

## Cách giữ
- **Servo:** vỏ servo nằm khít trong hốc xương, thành hốc chịu lực xoay; tấm trượt hoặc kẹp bấm chỉ giữ cho khỏi tuột.
- **Tay quay servo:** bám vào răng trục, có chi tiết chặn cách 0,15 mm phía trước nên không tuột ra được trong mô hình.
- **Trục khớp:** chốt thép trơn, bị chi tiết bên cạnh nhốt lại.
- **Thanh đẩy cổ chân:** dây thép uốn, đầu chén bấm vào bi.
- **Giáp:** chốt ép, chốt chẻ có vấu, ngàm.

## Kiểm tra độc lập tìm ra hai lỗi lớn, đã sửa
1. Vành của chốt chẻ không chui lọt lỗ. Nay chỉ còn hai vấu ở phía uốn được; thử cả 26 chốt: uốn thì qua, để tự nhiên thì giữ. Phần sửa này chưa có người kiểm tra thứ hai.
2. Đầu chốt trắng lộ ở khoeo gối đen: đã cắt chìm và để màu đen.

## Cần in thử trước cả chân
Mẫu nhỏ nằm trong `leg-snap/build/out/test-pieces`. Thứ tự:
1. Thanh thử răng tay quay cổ chân. Hình răng đang là **giả định**, phải đo trục SCS0009 thật.
2. Chốt chẻ: độ biến dạng tính ra tới 3,9 %, giới hạn đặt ra 4 %, gần như không còn dư.
3. Chén bi: có chỗ mỏng dưới 0,6 mm.
4. Chốt ép và thanh trượt: chỉ giữ bằng ma sát, nhựa có thể giãn dần.

Cần nhựa dai kiểu ABS, độ giãn khi đứt từ 20 % trở lên; nhựa thường giòn sẽ gãy ngàm.

## Thời gian từng bước (giờ máy)

| Bước | Bắt đầu – xong | Phút |
|---|---|---|
| Đổi mối ghép đùi, gối và ống chân, bàn chân (song song) | 14:44 – 15:56 | 72 |
| Ghép hai nửa, thử | 15:57 – 16:34 | 37 |
| Kiểm tra độc lập | 16:34 – 16:55 | 21 |
| Sửa và viết kết quả | 16:55 – 17:18 | 23 |
| **Tổng** | 14:44 – 17:18 | **154** |

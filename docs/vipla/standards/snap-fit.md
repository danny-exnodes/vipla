# Mối ghép không vít (kiểu mô hình lắp ráp)

Trạng thái: **đề xuất, chưa in thử**. Mọi kích thước dưới đây là giá trị khởi điểm cho in FDM đầu phun 0,4 mm; phải chốt lại bằng mẫu thử ở mục 5 trên đúng máy và đúng nhựa của farm.

## 1. Vì sao không chép nguyên mối ghép của mô hình ép phun

Mô hình ép phun dùng nhựa dẻo dai, khuôn chính xác cỡ vài phần trăm mm và chi tiết đồng nhất mọi hướng. In FDM khác ở ba điểm, và cả ba đều quyết định hình dạng mối ghép:

| Khác biệt | Hệ quả thiết kế |
|---|---|
| Chi tiết yếu theo hướng tách lớp | Chốt và ngàm phải nằm ngang trên bàn in, hoặc tách thành chốt rời |
| Sai số lỗ và trục cỡ 0,1–0,2 mm, đổi theo máy và nhựa | Mối ghép phải chịu được sai số: chốt xẻ rãnh, lỗ nhiều cạnh |
| PLA giòn và bị rão khi chịu ép lâu | Mối ghép ma sát bằng PLA lỏng dần; chỗ cần giữ lâu phải dùng ống lót mềm hoặc nhựa khác |

## 2. Các kiểu mối ghép

| Mã | Kiểu | Dùng cho | Tháo lại được |
|---|---|---|---|
| `P` | Chốt tròn ấn vào lỗ | Ghép hai nửa khâu, gắn giáp vào khung | Vài lần |
| `PS` | Chốt xẻ rãnh (hai nửa chốt bóp vào nhau) | Như `P`, ở chỗ cần tháo lắp nhiều | Nhiều lần |
| `PC` | Ống lót mềm (polycap) kẹp giữa hai nửa khâu, trục cứng xoay bên trong | Khớp chỉnh tay cần giữ tư thế | Nhiều lần |
| `BJ` | Khớp cầu trong ổ có xẻ rãnh | Cổ, cổ tay, cổ chân của bản không servo | Nhiều lần |
| `HP` | Bản lề có trục rời | Váy giáp, nắp mở | Có |
| `CL` | Ngàm đàn hồi (cantilever) | Nắp pin, nắp che mạch | Nhiều lần, nếu không dùng PLA |
| `TS` | Rãnh trượt chữ T hoặc đuôi én | Chi tiết chịu lực kéo, giữ servo | Có |

## 3. Kích thước khởi điểm

| Thông số | Giá trị | Ghi chú |
|---|---|---|
| Chốt `P` | Ø3,0, dài 4,5 | Trùng quy ước hiện có của khung (lỗ `D3.1x5`) |
| Lỗ cho chốt `P` | Ø3,1, sâu 5 | Đã dùng trên khung VPI; độ chặt thực tế `?` |
| Lỗ nhiều cạnh thay cho lỗ tròn | Lục giác, khoảng cách hai cạnh đối = Ø chốt | Chốt chỉ chạm 6 đường, dễ ấn và ít nứt hơn lỗ tròn |
| Rãnh xẻ của chốt `PS` | Rộng 0,8, sâu 2/3 chiều dài chốt | |
| Vát đầu chốt và miệng lỗ | 0,4 × 45° | Dẫn hướng, tránh mép "chân voi" của lớp đầu |
| Khe giữa hai mặt trượt quay | 0,2 mỗi bên | |
| Khe giữa hai mặt ghép cố định | 0,1 mỗi bên | |
| Trục rời cho `HP` | Đoạn sợi nhựa in Ø1,75, lỗ Ø1,9 | Tận dụng vật tư sẵn có của farm; thay cho trục Ø2 mã `V5` |
| Thành quanh lỗ chốt | Tối thiểu 1,6 (4 đường in) | |

## 4. Quy tắc thiết kế

1. **Chốt chỉ giữ cho hai nửa khép lại, không chịu tải.** Mô-men của khớp phải truyền qua thành hốc và gờ ăn khớp giữa hai nửa. Nếu tháo hết chốt mà mối ghép vẫn truyền được lực theo hướng làm việc thì thiết kế đúng.
2. **Chốt nằm ngang khi in.** Chốt đứng trên bàn in gãy theo lớp. Không xoay được thì dùng chốt rời (in nằm, hoặc đoạn sợi nhựa).
3. **Mỗi mảnh ít nhất hai chốt** để chống xoay; ba chốt không thẳng hàng nếu mảnh dài hơn 40 mm.
4. **Chỗ cần ma sát lâu dài dùng ống lót `PC`**, in bằng TPU, không dựa vào PLA ép PLA.
5. **Ngàm `CL` không in bằng PLA** nếu phải mở nhiều lần; dùng PETG.
6. **Mọi mối ghép phải tháo được mà không phá chi tiết**: chừa khe nạy 1 × 3 mm ở mép ghép.
7. **Không cần support bên trong lỗ và hốc.** Lỗ nằm ngang lớn hơn Ø6 dùng dạng giọt nước.

## 5. Mẫu thử dung sai (làm trước khi sửa khung)

Một tấm thử nhỏ, in lại mỗi khi đổi máy, đổi nhựa hoặc đổi cuộn:

| Phần | Nội dung | Kết quả cần ghi |
|---|---|---|
| Dải lỗ tròn | Ø3,00 đến Ø3,30, bước 0,05, in đứng và in nằm | Lỗ nào giữ chốt Ø3 chặt vừa tay, lỗ nào xoay trơn |
| Dải lỗ lục giác | Cùng dải | Như trên |
| Chốt | Ø3,0 đặc, Ø3,0 xẻ rãnh, in nằm và in đứng | Chốt đứng gãy ở lực nào |
| Ống lót TPU | Lỗ Ø2,8 đến Ø3,0 cho trục Ø3 | Mô-men giữ, có lỏng sau 50 lần xoay không |
| Khớp cầu | Cầu Ø6, ổ Ø6,0 đến Ø6,3 | Ổ nào ấn vào được và giữ được |
| Ngàm | Dày 1,0 / 1,2 / 1,6, móc 0,6 | Gãy sau bao nhiêu lần mở (PLA và PETG) |

Kết quả ghi vào `frames/VPI/print-settings.md`, mục dung sai lắp ghép. Tấm thử này chưa được dựng.

## 6. Vật liệu

| Vai trò | Đề xuất | Lý do |
|---|---|---|
| Khâu khung, giáp | PLA (đang dùng để ước khối lượng) hoặc PETG | `?` chưa chốt |
| Ống lót `PC`, ổ khớp cầu | TPU 95A | Giữ ma sát, không rão như PLA |
| Ngàm `CL` | PETG | Chịu uốn lặp |

Thêm TPU nghĩa là thêm một runner riêng (một runner một màu, một loại nhựa) và farm cần máy in được TPU.

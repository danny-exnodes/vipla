# Thân dưới đã gộp: chân, hông, chậu thành một bộ không vít, không keo (2026-12-23)

Bản gốc tiếng Anh, đầy đủ số liệu: [`lower-body/RESULT.md`](lower-body/RESULT.md). Mô hình máy tính, **chưa in thử**.

**Cập nhật 23:35:** ống chân và vòng ốp cổ chân đã chia đôi, ốp vào sau khi ráp xong khung; các số dưới đây là của bản này.

**Cập nhật 24/12, 01:05:** đã gộp mũi kim loại sau đùi và nắp lưng hông (Danny duyệt).

**Cập nhật 24/12, 02:15:** builder kiểm độc lập và tìm ra bảy lỗi mà các lượt kiểm trước bỏ sót; đã sửa, xem mục "Bảy lỗi builder tìm ra". Builder chưa kiểm lại bản sửa.

## Kết quả
- **140 loại mảnh, 271 mảnh cho cả thân dưới. 0 vít, 0 ren, 0 keo.** So với bản 139 mảnh lúc 23:07: thêm 1 mảnh, đổi 13 mảnh, 126 mảnh giữ nguyên; danh sách kèm lý do ở `out/changes.json`.
- **138 bước lắp** cho bên trái, bên phải đối xứng: khung trước, giáp sau. 133 bước thông hoàn toàn; 5 bước chạm nhẹ trong chân, tối đa 0,22 mm³.
- Không va chạm trong giới hạn góc dưới đây. Khớp concept cả chân: đường viền 96,6 %, màu 88,8 % (90,8 % nếu coi mảnh giáp thêm là vỏ trắng). Vùng hông: 95,9 % và 67,7 % (69,4 % nếu coi nắp hông là trắng). Danny đã duyệt hai mảnh này cùng điểm số đó.

| Khớp | Giới hạn | Bắt đầu chạm |
|---|---|---|
| Hông trước / sau | 45° / 10° | 49° / 12° |
| Hông ra / vào | 20° / 5° | 24° / 5,9° |
| Gối gập / duỗi quá | 90° / 1° | 90,7° / 5,2° |
| Mũi chân lên / xuống | 18° / 18° | 19,4° / 19,3° |
| Nghiêng bàn chân | 9° mỗi bên | 11,1° |
| Xoay eo | 30° mỗi bên | 35° |

**Khi gập gối, hông phải dang ra để hai bàn chân không chạm nhau.** Mỗi chân tự giữ góc dang tối thiểu theo gối và hông của chính nó, chân kia ở tư thế nào cũng được. Ví dụ gối 90°, hông thẳng: dang ít nhất 8°. Bảng đủ ở `lower-body/RESULT.md` và khoá `own_side_smallest_roll` trong `out/kinematics.json`; thử 903 cặp tư thế, không chạm, khe nhỏ nhất 0,5 mm. Trung bình mất 8,3 % tầm nghiêng hông. Không có chốt chặn cứng, phần mềm phải giữ các giới hạn này.

Lực servo ở 6 V, chỗ yếu nhất: gối 1,36 lần (4,8 V chỉ còn 1,04), gập hông 1,67, dang hông 2,15, cổ chân 9,3.

## Kiểm tra độc lập tìm ra một lỗi lớn, đã sửa
Vỏ mông có thể tuột ra mà ngàm không cần cong. Ngàm cũ chỉ móc 0,12 mm, bằng đúng độ rơ. Nay là lưỡi lò xo móc 0,65 mm; phép tìm đường 0,05 mm một bước tìm ra lối thoát của mảnh cũ nhưng không tìm thấy ở mảnh mới. Khi cho mảnh vừa dịch vừa xoay, phép tìm dừng ở 30.000 vị trí nên chưa phải chứng minh trọn vẹn.

## Bảy lỗi builder tìm ra (24/12), đã sửa

| Lỗi | Cách sửa |
|---|---|
| Hai bàn chân đâm nhau khi cổ chân cũng xoay, vì bảng góc cũ chỉ tính cổ chân thẳng | Bảng mới cho từng chân, đúng với mọi góc cổ chân |
| Bảng cũ không nói gì khi hai gối cong gần bằng nhau | Bảng mới không phụ thuộc chân kia |
| Hông nghiêng vào chạm ở 5,9°, tài liệu ghi 9° | Sửa số; giới hạn vẫn 5°, khe còn 0,46 mm |
| Theo thứ tự lắp cũ, thanh đẩy cổ chân trên chỉ luồn được khi vừa đẩy vừa xoay khoảng 90–110°, gần như không có khe hở | Đổi thứ tự; 2 mm cuối của mọi bước nay thử từng 0,1 mm |
| `knee_barrel_gap` có hai gờ mỏng 0,1 mm dọc mép rãnh | Bỏ gờ; khe quanh ống gối nhìn từ sau rộng hơn chút (5,5 mm²) |
| `link_dowel` dài 7,45 trên file, 7,6 trong danh sách | Cả hai là 7,6 mm |
| Mảnh hông và chậu không ghi loại nhựa | Ghi rõ nhựa dai |

Sửa thêm: `roll_cover` trượt được 5–7 mm, nay có lưỡi lò xo giữ. Năm mảnh có màng mỏng bên trong đã được gọt; chỗ mỏng dưới 0,3 mm giảm 55–90 %, chưa hết.

## Ống chân hai nửa: lỗi do kiểm độc lập tìm ra, đã sửa
- Thành khung cạnh lỗ chốt chỉ còn 0,07 mm; nay ít nhất 0,6 mm.
- Chốt xẻ của mũi sau bắp chân: thân mảnh lấp mất gốc khe xẻ, nên biến dạng thật là 6,1 % chứ không phải 3,4 %. Nay khe thông tới gốc, chiều dài lò xo được đo thẳng trên file STL; cao nhất 3,42 % (giới hạn 4 %).
- Viền mảnh che bị răng cưa vì lưới thô; nay dùng lưới 0,2 mm như ảnh đã duyệt.

## Còn yếu hoặc chưa thử
- Gối chỉ dư 0,7° sau mốc 90°, hông nghiêng vào chỉ dư 0,9°: phần mềm phải chặn đúng.
- `knee_cap`, `knee_disc_out`, `knee_disc_in`, `knee_link_bar`, `knee_barrel` chỉ giữ bằng chốt ép, chưa có ngàm.
- Ảnh, điểm khớp concept và lực servo chưa tính lại sau lần sửa 02:15 (chín mảnh, thay đổi dưới 70 mm³).
- `rear_plate` (tấm sau chậu) **đã có ngàm thật**: một lưỡi lò xo móc vào khối của `pelvis_frame` (móc 0,55 mm, biến dạng 0,47 %). Đổi lại, muốn tháo tấm này phải tháo bụng trước. Lưỡi sơn đen, nhìn từ sau và trên 10 độ trở lên thì thấy một phần.
- Khe cạy của mũi sau đùi nằm sau đầu mũi, thò lưỡi mỏng từ dưới lên; ngang tầm mắt chỉ thấy khoảng 1 %.
- `servo_lock` ở gối chịu lực xoay của servo trước tiên; độ bền chưa tính kỹ.
- Hình răng trục servo cổ chân là giả định, phải đo servo thật.
- Dây điện, chỗ cho ngón tay, độ bền và độ bám thật của ngàm.
- Chưa dựng lại toàn bộ chân từ đầu bằng một lệnh.

## Thời gian từng bước

| Bước | Bắt đầu – xong | Phút |
|---|---|---|
| Gộp, sửa chốt giáp hông, thử | 17:18 – 18:03 | 45 |
| Kiểm tra độc lập | 18:03 – 18:27 | 24 |
| Sửa vỏ mông, viết kết quả | 18:27 – 18:51 | 24 |
| **Tổng** | 17:18 – 18:51 | **93** |

Ống chân hai nửa (cùng ngày):

| Bước | Phút |
|---|---|
| Hình dáng để duyệt | 49 |
| Hoàn thiện ống chân; cùng lúc chia vòng cổ chân, rà đường ghép | 27 |
| Gộp vào thân dưới | 29 |
| Kiểm độc lập, làm ảnh | 20 |
| Sửa lỗi, kiểm lại | 45 |
| Sửa phần khuất, kiểm lần hai | 49 |
| **Tổng thời gian máy làm** | **219** |

Mũi sau đùi và nắp lưng hông (đêm 23–24/12):

| Bước | Phút |
|---|---|
| Hoàn thiện chốt, gộp, kiểm | 50 |
| Kiểm độc lập (dựng lại từ đầu, đo lại chốt, thử tuột) | 19 |
| Sửa bảy lỗi builder tìm ra | 69 |
| **Tổng** | **138** |

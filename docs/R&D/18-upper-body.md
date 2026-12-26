# Thân trên: ngực, bụng, tay, đầu, đã nối với thân dưới (2026-12-24)

Bản gốc tiếng Anh, đầy đủ số liệu: [`upper-body/whole/RESULT.md`](upper-body/whole/RESULT.md). Mô hình máy tính, **chưa in thử**. Đang chờ Danny xem hình dáng.

## Kết quả
- Cả robot: **296 loại mảnh, 510 mảnh rời, khoảng 1,2 kg** kể cả servo (ước tính). Trong đó thân dưới 140 loại mảnh; 25 loại đã sửa cho dễ in.
- **0 vít, 0 ren, 0 keo.** Mọi liên kết là chốt xẻ, chìa gài, vòng khoá xoay một phần tư, chân lò xo, chốt thép trơn. Ngàm biến dạng dưới 4 %.
- Khung lắp trước, giáp ốp sau. Bốn cụm rời: ngực kèm bụng, hai tay, đầu. Mỗi cụm cắm vào cụm kế bằng mặt bích và một vòng khoá.
- 22 servo cho cả robot. Khớp xoay bắp tay không có servo, vặn bằng tay.

| Khớp | Giới hạn | Mục tiêu |
|---|---|---|
| Vai trước / sau | 90° / 20° | đạt |
| Vai dang ngang | 81° | 90° (thiếu 10 %) |
| Bắp tay xoay | 45° mỗi bên | đạt, vặn tay |
| Khuỷu gập trước / sau | 70° / 90° | đạt |
| Cổ tay xoay | 90° mỗi bên | đạt |
| Gập bụng cúi / ngửa | 25° / 15° | đạt |
| Đầu quay | 60° mỗi bên | đạt |
| Đầu cúi / ngẩng | 18° / 20° khi quay đến 40°; cúi 14–15° khi quay hết 60° | cúi 20° (thiếu 10 %) |

## Đầu theo phương án A (24/12, 23:30)
Danny chọn phương án A (lời chọn do phiên builder chuyển lại). Đã dựng lại đầu trong mẫu nghiên cứu:
- **Bỏ 10 loại mảnh:** ống bên tai trái cùng nắp và hai đế, hai thanh thép nhỏ dưới kính, hai miếng vàng trên kính, hai que ở cổ. Hai mảnh ống vẫn giữ trong `upper-body/head/pieces/h-face-ear-barrel/`, đã tắt.
- **Thêm 1 loại mảnh:** tấm má đen bên trái (`h_neck_plate`), đối xứng với má phải, che khoá khớp gật. Muốn mở khoá thì rút tấm này ra trước.
- Kính liền một mặt trơn, hai bên đầu giống nhau, viền dưới tấm gáy thẳng.
- Khác ảnh chuẩn hai chỗ nhỏ: mảng vàng sau tai là hình tam giác gọn để má không chạm khi gật; chân cổ có một vòng trơn dưới các gân.
- Góc quay và góc gật giữ nguyên.

## Cằm và ống trắng dưới cằm (24/12, 07:00)
Danny chỉ ra: ống trắng đầu vàng dưới cằm trong concept là **vũ khí gắn trên vai**, không phải phần của đầu. Researcher đã hiểu sai và gắn nó vào cằm. Đã sửa:
- Bỏ hai mảnh của ống và các lỗ cắm trên cằm. Hai mảnh cũ còn ở `upper-body/head/pieces/h-face-mouth/`; vũ khí vai chưa thiết kế.
- Dựng lại ba mảnh cằm theo số đo trên ảnh: hàm trắng kéo xuống thấp hơn, tấm vàng dẹt hơn và vát sau, ô cửa trên hàm màu kim loại.
- Đầu cúi được nhiều hơn khi quay: cúi 14–15° khi quay hết 60° (trước chỉ 3–9°).

## Nắp vai, cột sống, kiếm (24/12, trưa)
- **Nắp vai là một mảnh liền**, không còn đường ghép. Nó quay trên hai chốt thép 1,2 mm, mỗi chốt được ba gân nhỏ trong lỗ giữ chặt và không tuột vào trong được. Khi tay dang ra, một con lăn trên bắp tay chạy trong rãnh và nâng nắp lên theo (0,68 độ cho mỗi độ dang).
- **Cột sống** có thêm tấm nền đen có múi phía sau và hai dây mảnh màu đồng, nên không còn đứt ở eo.
- **Kiếm chia hai phần** (99 và 101 mm), nối bằng một chuôi dài 11,5 mm có mặt phẳng chống xoay và một lưỡi bấm. Phần mũi tháo ra thay riêng được.
- **Sửa cho dễ in:** bịt khe quá hẹp, dày thêm chỗ mỏng. Thân dưới 25 loại mảnh, thân 18, tay 16, đầu 11.

## Cách làm đã chọn
Ba phương án, một agent chấm: "contracts" 32 điểm, "frame-first" 27, "skin-first" 24. Lý do chọn: chỉ phương án này đã thử quay các khớp; vị trí servo của nó vẫn đúng khi agent chấm đo lại. Nội dung: khoá trục, servo và chỗ nối trước, rồi ba nhóm làm song song. Chi tiết: [`upper-body/PLAN.md`](upper-body/PLAN.md).

## Kiểm tra
- Bộ kiểm tra của kho, bản đầy đủ, trên trạng thái cuối (có nắp vai, cột sống, kiếm mới, lỗ luồn dây ở khung chậu; 21:20 ngày 24/12): 3.317 tư thế không va chạm, 1.373 tư thế khác bị quy tắc loại ra. **Còn một lỗi: servo gập bụng quá tải** (xem dưới). Không va chạm, không có bước lắp bị kẹt.
- 150 tư thế ngẫu nhiên với đầu quay và cúi hết cỡ: đầu và cằm không chạm gì. Chỉ có kẹp xoay bắp tay cọ rãnh 0,13 mm³, đã biết từ trước.
- Hai agent kiểm độc lập (hình khối và chuyển động) trước khi sửa cằm: tìm ra chốt thép tuột được, ngàm hỏng, sáu kiểu va chạm trong vùng được phép. Đã sửa hoặc đặt quy tắc; trả lời từng mục: [`upper-body/checks/answers.md`](upper-body/checks/answers.md).
- Hai agent độc lập kiểm lần nữa sau khi thay nắp vai, cột sống, kiếm (13:18 đến 13:42 ngày 24/12): ba chốt thép của nắp vai giữ quá yếu, một quy tắc cấm tư thế phải rộng hơn. Đã sửa cả hai và chạy lại bộ kiểm tra bản đầy đủ. Từng mục cũng ở `answers.md`.
- Kiểm lại sau khi sửa cằm: 161 chốt xẻ đều dưới 4 %, không cái nào hỏng; không mảnh nào chồng nhau khi đứng yên ngoài các chỗ ép đã khai báo; chốt thép trượt nhiều nhất 0,3 mm.

## Chỗ còn yếu
1. **Servo gập bụng quá tải:** cần tới 2,24 kg·cm, định mức 1,5, khi ngửa 15° và hai tay cùng đưa ra sau, khuỷu gập ngược 90°. Tư thế giữ lâu được: `upper-body/whole/loads.json`.
2. **Tay và lưỡi dao có thể đâm vào chân, lưng, giá đỡ.** Có 26 quy tắc cấm tư thế, phần mềm phải giữ. Đi thẳng giữa hai tư thế được phép vẫn có thể cắt qua tư thế cấm; chưa có phần mềm tìm đường.
3. **Còn một chỗ chạm trong vùng được phép:** bàn tay chạm đĩa gối ngoài 2,3 mm³ khi chân nâng 45° và dang 20°. Cách tránh: giữ khuỷu trên −14° khi nâng chân.
4. Ba vòng khoá có thể khó với tới bằng ngón tay. Chỉ in thử mới biết.
5. Chưa biết khổ in của máy. Máy đang nhắm tới là Saturn 4 Ultra (211 × 118 × 220 mm); mảnh dài nhất nay là 126 mm.

## Chỗ chưa giống concept
Đường viền khớp 91,7 %, màu 73,2 % (từ 24/12/2026 Danny bỏ mốc 90 % cho bản nháp: điểm chỉ để theo dõi, không chặn việc in). Riêng đầu 88,5 % và 68,5 %. Bỏ vũ khí vai làm điểm thấp đi (trước 90,6 % và 70,9 %) vì vũ khí vẫn có trong ảnh concept. Những chỗ thấy rõ:
- Khuỷu là trống đen to hơn concept.
- Hai bên bụng còn trống và tối.
- Khe tối sau gáy, thấy servo.
- Dải vàng bên phải mũ thiếu phần dưới, vì ổ đỡ cổ đứng đúng chỗ đó.
- Vũ khí trên vai chưa có.

Chỗ khung lộ ra khi cử động, để làm giáp trượt sau: [`upper-body/OPEN-FOR-SLIDING.md`](upper-body/OPEN-FOR-SLIDING.md).

## Thời gian từng bước (đêm 23–24/12)

| Bước | Xong lúc |
|---|---|
| Duyệt và giao quyền | 23:45 |
| Khoá thông số chung | 01:03 |
| Ba khung và bộ vỏ ngoài | 01:55 |
| Khung ghép với chân, kiểm chuyển động | 02:26 |
| Dừng vì hết hạn mức sử dụng 5 giờ | 03:07–04:08 |
| Robot đủ giáp, bản đầu | 05:41 |
| Hai lượt kiểm độc lập, sửa, ghép lần cuối | 06:54 |
| Sửa cằm theo Danny | 07:26 |

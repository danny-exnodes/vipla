# 14. Cụm hông và khung chậu

23/12/2026. Chỉ là mô hình máy tính: chưa in, chưa lắp, chưa chịu tải thật.
Bản gốc tiếng Anh, đầy đủ số liệu: [`hip-pelvis/RESULT.md`](hip-pelvis/RESULT.md).

## Kết quả
Cụm hông là một cụm riêng. Mỗi chân cắm vào hông bằng hai chốt thép và một vòng khóa xoay một phần tư vòng. Tháo lắp chân được khi giáp vẫn gắn đủ. Trong cụm hông không có vít, ren hay keo.

| Động tác | Mục tiêu (tạm đặt) | Đạt | Chạm lần đầu |
|---|---|---|---|
| Đưa chân ra trước | 45° | 45° | 49° |
| Đưa chân ra sau | 10° | 10° | 12° |
| Dang ra ngoài | 20° | 20° | 24° |
| Khép vào trong | 5° | 5° | 9° |
| Xoay eo | – | 30° mỗi bên | khoảng 35° |

- Bốn servo STS3032 cho hông (mỗi bên hai), một servo cho eo. Ở 6 V, lực dư thấp nhất 1,67 lần (đưa trước) và 2,14 lần (dang), chưa tính ma sát.
- Giá đỡ: ống vuông kim loại 10 × 10 mm cắm từ phía sau, có lẫy bấm.
- **Giới hạn phải đặt trong phần mềm:** khi cả hai gối cùng gập 60–90°, hai bàn chân có thể chạm nhau. Chân phải dang ra, nhiều nhất 13° mỗi bên khi gối 90° và hông đưa ra sau 10°.

## So với concept (vùng chậu, một robot cứng)

| Ảnh | Đường bao | Màu |
|---|---|---|
| Chếch trước (ảnh chuẩn) | 91,7 % | 38,6 % |
| Ngang | 97,8 % | 82,9 % |
| Sau | 98,3 % | 86,9 % |

Điểm màu ở ảnh chuẩn thấp vì trong ảnh này chậu nằm lệch 11,6 mm sang một bên so với hai chân; robot đối xứng không làm theo được. Nếu bù phần lệch đó, điểm màu là 81,1 %. Mục tiêu 88 % chưa đạt.

Ảnh sau cho thấy hai chân sát vào hơn khoảng 5 mm mỗi bên. Quyết định: giữ thế đứng theo ảnh chuẩn và nới giáp mông vào trong 3–5 mm để che khe đen. Đã làm xong 17:06: khe từ 6–10 mm còn 3,2–5,4 mm, điểm màu ảnh sau từ 78,8 % lên 86,9 %, góc quay không giảm.

## Kiểm tra độc lập
Người kiểm tra tính lại bằng cách riêng, 484 tư thế: góc quay và lực khớp với kết quả. Ba lỗi lớn được tìm thấy:
1. Khóa servo eo có thể trượt ra: đã thêm ngàm.
2. Khe đen phía sau: đã nới giáp mông, xem trên.
3. Đã ghép với bản chân không vít: xem [`16-lower-body-merged.md`](16-lower-body-merged.md).

## Chưa làm, chưa thử
- Độ bền của chi tiết hông. Chốt tay quay 1,6 mm cần thép tôi cứng (ước tính tay).
- Dây điện, chỗ cho ngón tay và dụng cụ, độ vững của giá đỡ, lực bấm của ngàm.
- `roll_cover` không có ngàm riêng, do đai hông giữ.
- Những chỗ đã cắt để dành cho giáp trượt: [`hip-pelvis/OPEN-FOR-SLIDING.md`](hip-pelvis/OPEN-FOR-SLIDING.md).

## Thời gian từng bước (giờ máy)

| Bước | Bắt đầu – xong | Phút |
|---|---|---|
| Đọc concept phần chậu | 14:34 – 14:50 | 16 |
| Chọn cách dẫn động (song song) | 14:34 – 14:52 | 18 |
| Dựng khung | 14:52 – 15:35 | 43 |
| Dựng giáp (song song) | 14:52 – 15:45 | 53 |
| Ghép và thử chỗ cắm | 15:45 – 16:21 | 36 |
| Kiểm tra độc lập | 16:21 – 16:31 | 10 |
| Sửa và viết kết quả | 16:31 – 16:39 | 9 |
| Nới giáp mông | 16:41 – 17:06 | 25 |
| **Tổng** | 14:34 – 17:06 | **152** |

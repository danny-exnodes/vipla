# Chân phải Tusker nhìn xuyên thấu: thiết kế bản in thử

Trạng thái: **DANNY ĐÃ DUYỆT** (26/12/2026: "anh duyệt in theo kế hoạch em nói, chuẩn bị file in nhé").

## Danny muốn gì
In thử cả chân phải, từ hông xuống bàn chân: giáp ngoài trong suốt để nhìn thấy bên trong, khung xương đen, phần cơ khí liên quan chuyển động trắng. Danny đã mua resin trắng, trong suốt, đen.

## Các cách đã cân nhắc
| Cách | Được | Mất |
|---|---|---|
| **A. In ngay, servo là khối giả** (đề xuất) | thử được độ khớp cả chân, có chân trưng bày | 14 loại mảnh (59 cm³, kể cả hai xương chính) phải in lại khi đổi SG90 |
| B. Chờ SG90 rồi mới in | in một lần | chưa biết khi nào có, chưa học được gì về độ khớp |
| C. Chỉ in 62 mảnh không vướng servo | không in lại | không có xương, không lắp thành chân được |

## Chia màu (danh sách máy đọc: `env/cache/whole-robot/chan-phai/mau.py`)
- Trong suốt, 38 mảnh: mọi mảnh giáp ngoài, gồm cả các mảnh vốn sơn carbon, vàng, xám.
- Đen, 16 mảnh: `thigh_bone`, `shin_bone`, `foot_base`, đế giày, các then và kẹp giữ servo, ổ ở đầu ống chân. Răng gối liền trên hai xương nên cũng đen.
- Trắng, 31 mảnh: khối gối và chi tiết trên khối gối, khớp cổ chân, `foot_riser`, tấm trượt, tay quay, chén bi, 3 servo giả, đĩa servo gối, `knee_link`, `link_dowel`, 3 chốt đế.
- Kim loại, 8 món: 2 trục gối và 2 trục cổ chân (Ø3), 2 thanh đẩy cổ chân (dây Ø1,2), 2 ray trượt (Ø1,5). Bỏ `slide_wire`.

## Phải làm mới hoặc sửa (chỉ cho bản trưng bày, không đụng mẫu của researcher)
1. Mọi tệp cho bên phải: lật gương; dây cổ chân phải uốn ngược chiều bên trái.
2. Giá đỡ cho 14 loại mảnh chờ servo và cho mọi món in thế: chưa từng có.
3. Servo giả: trục khít ma sát với tay quay, lấp lỗ trục. Cửa sổ khoảng 0,01 đến 0,03 mm đường kính nên in thẳng mỗi tay quay tám cỡ lỗ (trục + 0,00 đến 0,21 mm, đánh dấu bằng số chấm), Danny chọn cái vừa. Không gắn chết: bước 22, 45 đến 51, 76, 95 đến 100 cần khớp quay được.
4. Gộp: đĩa servo gối với `link_pin` (lấp lỗ để thành một khối); hai tay quay cổ chân với chốt bi; `foot_riser` với hai chốt bi (in hai cái, một dự phòng). Thêm ba ray trượt in Ø1,35 phòng khi chưa mua được thép.
5. Giá chống nhỏ, trong suốt, 3 mảnh (đế, cột, tay đỡ hông), cắm vào đúng mặt nối hông: đứng thẳng thì trọng tâm chỉ cách mép trong đế 1,2 đến 1,6 mm. Chân chỉ trưng bày ở tư thế đứng thẳng.
6. Bàn in một màu, chỉ chân phải; giá đỡ của mảnh trong suốt cố tránh mặt ngoài.

## Thứ tự in
Đen (đang có trong khay) → lau kỹ → trong suốt → lau nhẹ → trắng. In xong hẳn một màu, kể cả bản dự phòng, rồi mới đổi.
- Phơi bắt đầu (shop công bố cho đúng nhựa trên bản 16K): đen 2,6 s, trong suốt 1,9 s, trắng 2,1 s; đáy 50 s × 5. Mỗi màu một lần `in-thu-0` qua Tool > Resin calibration.
- Trong suốt: in thêm các mẫu khớp có sẵn T14 T31 T33 T38 T40 T41 T43 T50 T67 trước khi in vỏ lớn.
- Năm bàn: `den-1`, `trong-1` (mảnh thấp và mẫu khớp), `trong-2` (vỏ lớn), `trong-3` (giá chống), `trang-1`. Số lớp, giờ, ml: `ban.py kiem <màu>`.

## Xong khi
Chân lắp thành khối bằng chốt và ngàm, không keo; đứng được với giá chống; nhìn qua giáp thấy servo giả, khớp gối, khớp cổ chân; ghi lại độ khớp từng loại chốt cho bản SG90.

## Chưa biết
Loại resin trong suốt Danny đã mua; độ khớp thật (chờ kết quả bàn chân trái); loại đèn UV; sơn bóng có làm nứt nhựa này không (thử trên một mảnh dư); dây Ø1,2 có uốn gắt được như hình vẽ không.

Số đo và nguồn: `env/cache/whole-robot/chan-phai/nghien-cuu/`.

# CR-001: khung VPI lắp không vít

| | |
|---|---|
| Ngày | 2026-12-18 |
| Người yêu cầu | Danny |
| Gửi tới | Bên giữ mã parametric sinh khung (cloud) |
| Trạng thái | Nháp, chờ Danny duyệt |
| Chuẩn áp dụng | [../../../standards/snap-fit.md](../../../standards/snap-fit.md) |

## 1. Mục tiêu

Người mua lắp khung VPI bằng tay như lắp mô hình: ấn chốt, không cần tua vít, trừ những con vít mà servo bắt buộc phải có.

## 2. Hiện trạng

Rút từ dữ liệu bàn giao; phần không có trong dữ liệu ghi `?`.

- 24 khớp, mỗi khớp một servo (12 STS3032, 12 SCS0009). Khớp `crunch` qua bánh răng tỉ số 2,0.
- Trường `kind` trong `joints.json` chia khớp làm bốn loại: U (15 khớp), B (5), D (3), G (1). Đoán theo hình: U là càng chữ U ôm hai đầu servo, B là mâm xoay có ổ bi, D là gắn thẳng lên trục servo, G là truyền bánh răng. **Cần bên cloud xác nhận.**
- Mỗi khâu là một file STL in liền khối.
- Ảnh khung cho thấy đĩa horn bắt bằng bốn vít nhỏ quanh một vít tâm.
- Danh mục vít hiện dùng (loại, số lượng, vị trí): `?`. Đây là số liệu gốc để đo kết quả của CR này.
- 18 điểm bắt giáp là lỗ mồi vít M2, nằm trên 9 khâu, mỗi khâu 2 lỗ: `ankle_R/L`, `hipyoke_R/L`, `neck`, `shyoke_R/L`, `uarm_R/L`. Các khâu này không có lỗ chốt nào.

## 3. Yêu cầu

| # | Yêu cầu | Mối ghép | Ghi chú |
|---|---|---|---|
| R1 | Thân servo được giữ bằng hốc ôm khít, không bắt vít tai servo | Khâu tách hai nửa, khép bằng chốt `P`/`PS`; hoặc rãnh trượt `TS` có nắp chặn | Mô-men phản lực của servo truyền qua thành hốc, không qua chốt |
| R2 | Đĩa horn nằm trong hốc có khoá hình (theo biên dạng horn) thay cho bốn vít quanh | Hốc khoá hình | Mô-men truyền qua biên dạng |
| R3 | Giữ lại vít tâm horn, một vít mỗi servo | Vít | Xem mục 4 |
| R4 | Đầu bị động của càng chữ U dùng trục in liền ấn vào ổ | Chốt `P` hoặc trục có ổ bi | Thay cho vít trục |
| R5 | 18 lỗ mồi M2 bắt giáp đổi thành lỗ chốt `D3.1x5` | Chốt `P` | Nếu thành khâu không đủ dày cho lỗ sâu 5 thì báo lại khâu nào |
| R6 | Nắp pin và nắp mạch mở bằng tay | Ngàm `CL` | Vị trí pin và mạch: `?` |
| R7 | Mọi mối ghép tháo được để thay servo | Khe nạy theo chuẩn | |
| R8 | Giữ nguyên tâm quay, trục, tầm quay và 233 lỗ chốt hiện có | — | Để giáp đang thiết kế không phải làm lại |

Tách khâu thành hai nửa làm số mảnh in tăng lên khoảng gấp đôi (hiện 25 khâu), nên runner của khung phải xếp lại.

## 4. Những con vít nên giữ, và vì sao

| Vít | Đề xuất | Lý do |
|---|---|---|
| Vít tâm horn (24 con) | Giữ | Then hoa trục servo quá nhỏ để in FDM cho khít; không có vít thì horn tuột dần khi khớp đảo chiều liên tục |
| Vít của bộ bánh răng `crunch` | `?` | Khớp này đã quá mô-men định mức (hệ số an toàn 0,93 khi chưa có giáp); không nên đổi mối ghép ở đây trước khi xử lý tải |
| Vít bắt mạch điều khiển | `?` | Phụ thuộc loại mạch |

Nếu muốn bỏ cả vít tâm horn thì phải thử riêng: horn ấn chặt trong hốc khoá hình, hai nửa khâu chặn horn theo phương dọc trục.

## 5. Tiêu chí nghiệm thu

1. Lắp trọn khung chỉ dùng tua vít cho các con vít liệt kê ở mục 4; đếm số vít trước và sau.
2. Chạy đủ 134 tư thế trong `poses.json` trên khung thật, không mối ghép nào bung hoặc hở.
3. Khớp `hip_pitch` và `sh_pitch` (tải lớn nhất sau `crunch`) giữ tải 10 phút ở tư thế nặng nhất mà hai nửa khâu không tách.
4. Tháo và lắp lại một servo 5 lần, chốt không gãy.
5. `joints.json` và `hardpoints.json` mới: tâm quay và trục không đổi; chỉ 18 điểm bắt giáp đổi loại lỗ.
6. Bàn giao lại đủ bộ file như hiện có, cùng tên theo quy ước Vipla.

## 6. Thứ tự làm đề xuất

1. In tấm thử dung sai (mục 5 của chuẩn) để chốt kích thước lỗ và chốt.
2. Làm thử một chi: cẳng chân phải (`shin_R` + khớp `knee_R`, servo STS3032, kiểu U). Đây là kiểu khớp phổ biến nhất (15 trên 24).
3. Thử tải chi đó. Đạt thì áp dụng cho các khớp kiểu U còn lại, rồi B, D.
4. `crunch` làm sau cùng, cùng lúc với việc xử lý quá tải.

## 7. Câu hỏi mở

| Câu hỏi | Trả lời |
|---|---|
| Mã parametric có đưa về repo này được không, hay mọi thay đổi đều qua yêu cầu | Không đưa về (Danny, 2026-12-18). Mọi thay đổi khung đi qua CR này |
| "Khớp nối như Gundam" có bao gồm một bản khung **không servo**, khớp ma sát chỉnh tay (ống lót, khớp cầu) không | Không. Chỉ thay cách lắp ghép, giữ servo (Danny, 2026-12-18) |
| Servo có trục phụ phía sau để làm đầu bị động không, hay đầu bị động là trục in | ? |
| Danh mục vít hiện tại | ? |

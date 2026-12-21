# CR-003: khung VPI in resin

| | |
|---|---|
| Ngày | 2026-12-19 |
| Người yêu cầu | Danny (mục tiêu: bản in hoàn hảo cho khung và giáp, in resin) |
| Gửi tới | Bên giữ mã parametric sinh khung (cloud) |
| Trạng thái | Nháp, chờ Danny duyệt |

## 1. Đã thử

Cắt lớp cả 25 khâu cho máy MSLA khổ lớn (giả định), giá đỡ tự động bằng PrusaSlicer: 3 bàn, ~1 026 ml resin kể cả giá đỡ, ~7,4 giờ in (ước). Kết quả ở `print/resin_plates/`. Kiểm từng file STL bằng mã (độ kín, số khối, thành mỏng nhất đo bằng tia):

| Khâu | Phát hiện | Mức |
|---|---|---|
| `pelvis` | 1 cạnh không đa tạp (lưới vẫn đọc được, cắt lớp được) | Nhẹ: nên sửa ở mã sinh |
| `shin_R`, `shin_L` | Mỗi file gồm **2 khối rời**: ống chân (z 66–150) và một khối 5,4 cm³ ở z 37–66 không nối vào ống chân | Cần xác nhận: cố ý là hai chi tiết, hay thiếu phần nối |
| `abdomen` | Có chỗ dày chỉ ~0,5 mm (vùng x ±17,5, y ±8, z 314–330, quanh trục gập ngực) | Resin dai in được nhưng dễ gãy; nên ≥ 1,0 mm |
| `neck`, `uarm_R/L`, `thigh_R/L` | Thành mỏng nhất 0,8–1,0 mm | Chấp nhận được với resin dai |

## 2. Yêu cầu

| # | Yêu cầu |
|---|---|
| R1 | Sửa cạnh không đa tạp của `pelvis` |
| R2 | Trả lời về khối rời trong `shin_R/L`; nếu là hai chi tiết thì xuất hai file riêng |
| R3 | Nâng chỗ mỏng 0,5 mm ở `abdomen` lên ≥ 1,0 mm, hoặc cho biết đó là chi tiết chức năng (răng, lò xo) cần giữ |
| R4 | Cho biết dung sai lắp ổ bi, trục servo và vít mà khung đang dùng, để chỉnh bù co ngót resin (thường cần thử) |

## 3. Tiêu chí nghiệm thu

Mọi file khâu kín, một khối (trừ khi cố ý), thành ≥ 1,0 mm; `resin_plates.py --parts-dir` chạy không lỗi.

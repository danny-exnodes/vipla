# CR-004: sinh khung từ concept ("concept trước, khung sau")

| | |
|---|---|
| Ngày | 2026-12-19 |
| Người yêu cầu | Danny (mục tiêu: bản in ≥ 90 % giống concept trước khi in) |
| Gửi tới | Bên giữ mã parametric sinh khung (cloud) |
| Trạng thái | Nháp, chờ Danny duyệt |
| Cơ sở | [Nghiên cứu ≥ 90 %](../../../research/2026-12-19-fidelity-90.md) |

## 1. Lý do

Với khung VPI hiện tại, giáp cứng tối đa đạt ~83 % độ chính xác nhìn thấy so với concept Tusker. Nguyên nhân chính là khung lộ ra ngoài khối concept: 54–68 % mặt khung ở vai, bắp tay, bàn tay, bàn chân lộ ra ngoài, sâu 6–16 mm. Chuyển động chỉ tốn thêm ~2 %.

## 2. Yêu cầu

| # | Yêu cầu |
|---|---|
| R1 | Mã sinh khung nhận thêm đầu vào **vùng được phép**: khối STL (khối concept co vào 3,5 mm), do bên giáp cung cấp |
| R2 | Ở tư thế đứng (mọi khớp 0°), toàn bộ bao của mọi khâu (`envelopes/`) nằm trong vùng được phép |
| R3 | Giữ chiều cao, tâm các khớp tương ứng với khối concept (bên giáp cung cấp vị trí khớp mong muốn trên concept); servo vẫn là STS3032 và SCS0009 |
| R4 | Điểm bắt giáp: lỗ chốt `D3.1x5` theo danh sách vị trí và pháp tuyến do bên giáp cung cấp (sinh từ mảnh giáp); tối thiểu 2 lỗ cho mỗi mảnh; không lỗ nào bị khâu khác quét qua 134 tư thế |
| R5 | Bàn giao như hiện nay (links, envelopes, joints, hardpoints, poses, servo_loads), kèm báo cáo phần trăm bao khâu nằm trong vùng được phép |

## 3. Tiêu chí nghiệm thu

1. 100 % bao khâu nằm trong vùng được phép ở tư thế đứng.
2. Chạy chuỗi giáp hiện có trên khung mới: `visual_accuracy_bl.py` ≥ 90 % qua 134 tư thế, `verify_shell.py` đạt mọi tiêu chí.
3. Cử động: giữ tầm quay hiện có của 24 khớp, hoặc ghi rõ khớp nào phải giảm và giảm bao nhiêu.

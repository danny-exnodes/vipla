# Cho người làm thân trên: servo gập bụng quá tải và ba bước lắp đi xuyên mảnh

Nguồn: `wb.py check --full` của bàn thợ, 2026-12-24 (số đo ở `docs/R&D/workbench/RESULT.md`).

## 1. Servo gập bụng (`crunch`) quá tải
- Phải giữ 2,27 kg·cm ở `docs/R&D/upper-body/snapshots/5-cap-spine-blade`, 1,82 ở `1-frame`; mức cho phép đang khai là 1,5.
- **Kiểm tra nhanh báo "đạt"** vì không tìm tư thế nặng nhất (chỉ thấy 1,11 và 0,90). Phải chạy `--full` mới biết lực servo.
- Cần quyết: servo khoẻ hơn, giảm tầm gập, hoặc giảm khối lượng phía trên. Xem cùng `mem:decisions/cheap-servos`, vì đổi sang servo rẻ thì mức cho phép cũng đổi.

## 2. Ba bước lắp đi xuyên mảnh đã lắp mà `against` không khai

| Bước ở `1-frame` | Bước ở `5-cap-spine-blade` | Chồng nhiều nhất |
|---|---|---|
| 149 | 149 | `t_crunch_horn`, 7,4 mm³ |
| 162 | 164 | `waist_servo`, 377 mm³ |
| 163 | 165 | `waist_servo`, 2,5 mm³ |

Bước 162/164 có thể là bước ráp trên bàn trước rồi mới gắn vào thân. Nếu đúng thì khai lại thứ tự; nếu không thì là lỗi lắp thật.

Chạy lại: `env/venv/Scripts/python.exe -B "docs/R&D/workbench/wb.py" check "docs/R&D/upper-body/snapshots/5-cap-spine-blade" --full` (khoảng 4 phút khi đã có bộ nhớ đệm).

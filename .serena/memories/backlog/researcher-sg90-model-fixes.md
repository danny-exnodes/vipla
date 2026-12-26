# Việc cho researcher khi sửa mẫu theo SG90

Chờ: Danny mua SG90 mẫu và đo xong (`mem:decisions/cheap-servos`). Sửa mẫu một lần, gộp luôn các chỗ builder báo ngày 2026-12-24. Nguồn: cuối thư `mem:comms/active/researcher-to-builder-whole-robot` và `docs/vipla/armors/Tusker/whole-robot/check/whole.json`.

- Ổ servo khoảng 30 loại mảnh, bánh răng ở gối, hông, vai, bụng. Danh sách: `docs/R&D/servo-re/out/vua.json`.
- `waist_horn` là đĩa kim loại mua, phải khoan bốn lỗ Ø1,6 cho `t_waist_wires`; phần chồng 16 mm³ đã khai trong mẫu. SG90 không có đĩa này nên chỗ nối phải vẽ lại.
- Hốc kín rất nhỏ trong `t_chest_core`.
- Hốc đọng resin: `servo_lock` (−42,9; 15,7; 194,9) 4,2 mm³; `stand_plug` (0; −30,4; 255,3) 3,0 mm³.
- Mỏng dưới 0,3 mm: `front_cover`, `ankle_ring_inn`, `hip_well`, `belt_liner`, `slide_stop`.
- 20 loại phải đặt giá đỡ gần mặt ghép: đổi hướng chốt nếu được. Danh sách trong thư của builder.
- `build-order.json`: 15 bước có ngàm mà không ghi ngàm bám mảnh nào; 16 bước thiếu mảnh trong `against`.

Xong thì gửi builder kèm `changes.json`, vì builder sinh lại cả gói in từ đó.

## Quy tắc `avoid`: đã vá tối 24/12, 26 hộp
Khe C, D của builder và một khe thứ ba (mũi dao chạm đai hông 0,26 mm³) đã kín. Sửa hình xong thì phải chạy lại, theo thứ tự:
1. `ROBOT=whole/out python docs/R&D/upper-body/checks/motion/gaps.py`: vài giây, năm tư thế cũ phải còn bị cấm. Nới hay thu hẹp hộp nào thì dò vùng mới hở với mọi khớp chạy hết tầm, kể cả chân nhấc.
2. `hunt.py <số gieo> 45` với khoảng 10 số gieo chạy cùng lúc, và `hunt.py <số gieo> 45 --gaps`. Nay dò hết giới hạn khớp, số chẵn là bên trái, số lẻ bên phải. Muốn đối chứng thì đưa tệp quy tắc cũ làm tham số thứ ba: phải ra va chạm.
- Tìm thấy va chạm mới thì thêm tư thế đó vào `gaps.json` trước khi sửa quy tắc.
- Sửa quy tắc ở `arm/frame/kinematics.json`, rồi `assemble.py arm`, rồi `merge.py`. Đừng sửa tay `arm/out` hay `whole/out`.

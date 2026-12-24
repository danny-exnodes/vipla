# Hai chân VPII Tusker: bản in, Blender, video

> **Đã có bản thay thế để in: [`../lower-body`](../lower-body/README.md)** (không vít, không keo, kèm hông và khung chậu). Thư mục này giữ lại cho phần video.

> **TẠM DỪNG (2026-12-23). KHÔNG IN bất kỳ tệp nào trong `print/`.** Danny chốt: không ốc vít, không keo, mọi liên kết bằng chốt và ngàm (`mem:decisions/no-glue-no-screws`). Mẫu chân đang nằm ở đây còn 34 vít, 4 chỗ trám và 14 khối có ren hoặc keo mỗi bên. Researcher đang đổi sang chốt ở `docs/R&D/leg-snap/`; có mẫu mới thì sinh lại toàn bộ thư mục này.

| Thư mục | Có gì | Dùng được chưa |
|---|---|---|
| `print/` | STL hai chân, 7 bàn, danh sách in, danh sách mua | Không. Theo mẫu có vít. `make_print.py` từ chối chạy khi mẫu còn vít, ren hoặc keo |
| `drawings/` | trống | Chưa làm, chờ mẫu mới |
| `blender/…-tach-lop.blend` | tách lớp hai chân | Chỉ xem dáng và bố cục; lớp vít sẽ bỏ |
| `blender/…-lap-rap.blend` | 140,8 giây: tách lớp, lắp ráp, chuyển động | Dùng S01, S11, S12; S02–S10 được thay bằng `bom-tan` |
| `blender/…-bom-tan.blend` | 69,2 giây: lắp ráp trên bản vẽ blueprint, hai chân, vít ẩn, lỗ vít lấp trên hình | Dùng cho video. Vỏ ống chân liền một khối, khác mẫu in sau này (hai nửa). Mốc: `video/cine-events.json` |
| `blender/…-bullet-time.blend` | 20,9 giây: nổ tung, thời gian đứng lại, máy quay lần lượt vào ba servo | Thay 118 khung đầu của `bom-tan`. Số trên bảng: `video/servo-panels.json` |
| `video/clips/` | clip đã xuất (không đưa lên git) | `lap-rap-*` 95,23 giây, mốc ở `video/assembly-events.json`; `mo-dau` (S01) 6 giây, `ket-va-sua` 30,5 giây, `chuyen-dong` (S11) 16 giây, `ket-thuc` (S12) 10 giây, bốn clip này không có tiếng |
| `blender/…-ket-va-sua.blend` | 30,5 giây: gối và mũi chân kẹt, ba chỗ sửa, nhìn từ sau | Dùng cho video |
| `video/kich-ban.md` | kịch bản nháp | Phần lắp ráp chờ |

## Sinh lại khi có mẫu mới
Chép mẫu vào `../vpii-modular/leg4_L` (STL, `manifest.json`, `kinematics.json`, `build-order.json`), rồi trong `docs/vipla/tools/legs/`:
1. `parts.py`: thêm tên khối mới; `banned()` phải rỗng.
2. `capture_paths.py` (đọc `build_order.py` của researcher) → `plan_video.py`: viết lại danh sách bước và chú thích. Số bước trong `CUT`, `BASE` và các bước 34, 81 của `build_blend.py` cũng phải đổi theo.
3. `prep_meshes.py`, `prep_motion.py`, `fill_holes.py` (chỉ khi mẫu còn lỗ vít), `blueprint_lines.py`, `build_blend.py -- video`, `build_blend.py -- layers`. Đoạn bom tấn: `build_blend.py -- cine` → `check_cine.py`, `check_shots.py`, `check_occlusion.py` → `render_frames.py` → `cine_sound.py` → `cine_post.py`. Bullet time: `build_blend.py -- bullet` (`build_bullet.py`); cảnh tông tối: `build_blend.py -- canh` → `cine_events.py` (ghép mốc) trước khi làm tiếng. Cảnh kẹt và sửa: `prep_fix.py` → `build_blend.py -- fix`. Dựng cảnh này phải thêm `--fresh` cho `render_frames.py`, nếu không vùng tô đỏ thành đen sau vài trăm khung.
4. `make_print.py`; `render_all.py <thư mục tạm trên ổ C>` (GPU).
